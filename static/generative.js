'use strict';
const $=id=>document.getElementById(id), csrf=document.querySelector('meta[name="csrf-token"]').content;
async function api(path,data){const opts={credentials:'same-origin',cache:'no-store'};if(data!==undefined)Object.assign(opts,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify(data)});const r=await fetch(path,opts);if(r.status===401||r.redirected){location.href='/login';throw Error('Session expired');}const j=await r.json();if(!r.ok)throw Error(j.message||j.status);return j;}
function bind(id,fn){$(id).onclick=async()=>{ $(id).disabled=true;try{await fn();}catch(e){$('notice').textContent=e.message;}finally{$(id).disabled=false;}};}
function chart(h){const c=$('loss').getContext('2d');c.clearRect(0,0,600,180);if(!h?.length)return;const max=Math.max(1,...h.flatMap(x=>[x.train_loss,x.validation_loss]));for(const [key,color] of [['train_loss','#2dd4bf'],['validation_loss','#fbbf24']]){c.strokeStyle=color;c.beginPath();h.forEach((x,i)=>{const a=20+i*560/Math.max(1,h.length-1),b=160-x[key]/max*140;i?c.lineTo(a,b):c.moveTo(a,b);});c.stroke();}c.fillStyle='#94a3b8';c.fillText('Training (teal) / validation (gold)',20,12);}
async function status(){const j=await api('/api/generative/status');$('status').textContent=JSON.stringify(j,null,2);chart(j.history);}
bind('train',async()=>{if(confirm('Reviewed corpus? Replace existing model by training from scratch?')){await api('/api/generative/train',{steps:Number($('steps').value),confirm:true});await status();}});
bind('generate',async()=>{
    const count=Number($('count').value);
    const temperature=Number($('temp').value);

    if(!Number.isInteger(count)||count<1||count>80){
        throw Error('Maximum new tokens must be an integer between 1 and 80.');
    }

    if(!Number.isFinite(temperature)||temperature<0.1||temperature>2){
        throw Error('Temperature must be between 0.1 and 2.');
    }

    $('notice').textContent='';
    $('output').textContent='Generating...';

    try{
        const result=await api('/api/generative/generate',{
            prompt:$('prompt').value,
            count:count,
            temperature:temperature,
            knowledge:$('knowledge').checked
        });

        $('output').textContent=JSON.stringify(result,null,2);
    }catch(e){
        $('output').textContent='Generation failed.';
        throw e;
    }
});
bind('attention',async()=>{const j=await api('/api/generative/attention',{prompt:$('prompt').value});if(j.status!=='OK')throw Error(j.status);const c=$('heat').getContext('2d'),n=j.tokens.length,s=480/n;c.clearRect(0,0,640,640);c.font='10px sans-serif';for(let i=0;i<n;i++){c.fillStyle='#94a3b8';c.fillText(j.tokens[i].slice(0,15),0,120+i*s+s/2);c.save();c.translate(120+i*s+s/2,110);c.rotate(-Math.PI/2);c.fillText(j.tokens[i].slice(0,15),0,0);c.restore();for(let k=0;k<n;k++){c.fillStyle=`rgba(45,212,191,${j.weights[0][i][k]})`;c.fillRect(120+k*s,120+i*s,s-1,s-1);}}});
bind('stop',async()=>{await api('/api/shutdown',{});$('output').textContent='STOPPED';await status();});bind('resume',async()=>{if(confirm('Resume intelligence?'))await api('/api/resume',{confirm:true});await status();});status().catch(e=>$('notice').textContent=e.message);setInterval(()=>status().catch(()=>{}),5000);
