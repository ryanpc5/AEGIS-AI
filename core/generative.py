import json, math, os, re, time, random
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F

class Tokenizer:
    def __init__(self, tokens):
        self.tokens = list(tokens)
        if self.tokens[:4] != ['<pad>','<unk>','<bos>','<eos>'] or len(set(self.tokens)) != len(self.tokens) or len(self.tokens)>4096:
            raise ValueError('Invalid vocabulary')
        self.ids = {t:i for i,t in enumerate(self.tokens)}
    @staticmethod
    def split(text):
        return re.findall(r"\w+|[^\w\s]", text.lower())
    @classmethod
    def fit(cls, texts):
        from collections import Counter
        counts = Counter(t for s in texts for t in cls.split(s))
        return cls(['<pad>','<unk>','<bos>','<eos>']+[t for t,_ in counts.most_common(4092)])
    def encode(self,text):
        return [self.ids.get(t,1) for t in self.split(text)]
    def decode(self,ids):
        return re.sub(r'\s+([.,!?;:])',r'\1',' '.join(self.tokens[i] for i in ids if i not in (0,2,3)))

class Block(nn.Module):
    def __init__(self,d,heads):
        super().__init__(); self.n1=nn.LayerNorm(d); self.n2=nn.LayerNorm(d)
        self.attn=nn.MultiheadAttention(d,heads,batch_first=True)
        self.ff=nn.Sequential(nn.Linear(d,4*d),nn.GELU(),nn.Linear(4*d,d))
    def forward(self,x,mask,inspect=False):
        z=self.n1(x); a,w=self.attn(z,z,z,attn_mask=mask,need_weights=inspect,average_attn_weights=False)
        x=x+a; return x+self.ff(self.n2(x)),w

class Transformer(nn.Module):
    def __init__(self,vocab,dim=128,heads=4,layers=4,context=128):
        super().__init__(); self.context=context
        self.token=nn.Embedding(vocab,dim); self.position=nn.Embedding(context,dim)
        self.blocks=nn.ModuleList(Block(dim,heads) for _ in range(layers)); self.norm=nn.LayerNorm(dim)
    def forward(self,ids,inspect=False):
        t=ids.shape[1]; x=self.token(ids)+self.position(torch.arange(t,device=ids.device))
        mask=torch.ones(t,t,dtype=torch.bool,device=ids.device).triu(1)
        weights=None
        for i,b in enumerate(self.blocks): x,weights=b(x,mask,inspect and i==len(self.blocks)-1)
        return F.linear(self.norm(x),self.token.weight),weights

class Engine:
    def __init__(self, directory, stopped=lambda:False, private=lambda s:False):
        self.root=Path(directory); self.root.mkdir(parents=True,exist_ok=True)
        self.checkpoint=self.root/'model.pt'; self.corpus=self.root/'corpus.json'; self.stopped=stopped; self.private=private
        torch.set_num_threads(2)
    def documents(self):
        data=json.loads(self.corpus.read_text())
        if not isinstance(data,list) or not 10<=len(data)<=1000 or any(not isinstance(s,str) or not 20<=len(s)<=4000 or self.private(s) for s in data): raise ValueError('Corpus must contain 10–1000 reviewed, nonprivate documents of 20–4000 characters')
        if len(set(data))!=len(data): raise ValueError('Duplicate documents')
        return data
    def train(self,steps=100,confirm=False):
        if confirm is not True: raise ValueError('Confirmation required')
        if type(steps)!=int or not 1<=steps<=500: raise ValueError('Steps must be 1–500')
        if self.stopped(): return {'status':'STOPPED'}
        docs=self.documents(); random.Random(42).shuffle(docs); split=max(1,len(docs)//5); val,train=docs[:split],docs[split:]
        tok=Tokenizer.fit(train); torch.manual_seed(42); model=Transformer(len(tok.tokens)); opt=torch.optim.AdamW(model.parameters(),lr=.001)
        rng=random.Random(42); history=[]; deadline=time.monotonic()+180
        def batch(source):
            s=[2]+tok.encode(rng.choice(source))+[3]; start=rng.randrange(max(1,len(s)-128)); s=s[start:start+129]
            return torch.tensor([s[:-1]]),torch.tensor([s[1:]])
        for step in range(steps):
            if self.stopped(): return {'status':'STOPPED','history':history}
            if time.monotonic()>deadline: break
            model.train(); x,y=batch(train); logits,_=model(x); loss=F.cross_entropy(logits.flatten(0,1),y.flatten()); opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(model.parameters(),1); opt.step()
            if step==0 or (step+1)%10==0 or step+1==steps:
                model.eval()
                with torch.no_grad():
                    losses=[]
                    for doc in val[:20]:
                        ids=([2]+tok.encode(doc)+[3])[:129]; z,_=model(torch.tensor([ids[:-1]])); losses.append(F.cross_entropy(z.flatten(0,1),torch.tensor(ids[1:])).item())
                history.append({'step':step+1,'train_loss':loss.item(),'validation_loss':sum(losses)/len(losses)})
        if self.stopped(): return {'status':'STOPPED','history':history}
        if not history: return {'status':'TIME_LIMIT'}
        tmp=self.root/'model.tmp'; torch.save({'tokens':tok.tokens,'weights':model.state_dict(),'history':history},tmp); os.replace(tmp,self.checkpoint)
        return {'status':'COMPLETED' if step+1==steps else 'TIME_LIMIT','history':history,'parameters':sum(p.numel() for p in model.parameters()),'vocabulary':len(tok.tokens)}
    def load(self):
        if not self.checkpoint.exists(): raise ValueError('Train the model first')
        if self.checkpoint.stat().st_size>20_000_000: raise ValueError('Checkpoint too large')
        data=torch.load(self.checkpoint,map_location='cpu',weights_only=True); tok=Tokenizer(data['tokens']); model=Transformer(len(tok.tokens)); model.load_state_dict(data['weights']); model.eval(); return tok,model,data['history']
    @torch.no_grad()
    def generate(self,prompt,count=40,temperature=.8):
        if self.stopped(): return {'status':'STOPPED'}
        if not isinstance(prompt,str) or not 1<=len(prompt)<=500 or self.private(prompt): raise ValueError('Invalid or private prompt')
        if type(count)!=int or not 1<=count<=80 or type(temperature) not in (float,int) or not math.isfinite(temperature) or not .1<=temperature<=2: raise ValueError('Invalid generation settings')
        tok,model,_=self.load(); ids=[2]+tok.encode(prompt); generated=[]
        for _ in range(count):
            if self.stopped(): return {'status':'STOPPED'}
            logits,_=model(torch.tensor([ids[-128:]])); scores=logits[0,-1]/temperature; scores[:3]=-torch.inf; nxt=int(torch.multinomial(scores.softmax(-1),1))
            if nxt==3: break
            ids.append(nxt); generated.append(nxt)
        text=tok.decode(generated)
        if self.private(text): return {'status':'WITHHELD'}
        return {'status':'GENERATED','text':text,'verified':False}
    @torch.no_grad()
    def attention(self,prompt):
        if self.stopped(): return {'status':'STOPPED'}
        if not isinstance(prompt,str) or not 1<=len(prompt)<=500 or self.private(prompt): raise ValueError('Invalid prompt')
        tok,model,_=self.load(); ids=([2]+tok.encode(prompt))[-32:]; _,w=model(torch.tensor([ids]),True)
        return {'status':'OK','tokens':[tok.tokens[i] for i in ids],'weights':w[0].tolist()}
