import unittest,tempfile,json
from pathlib import Path
import torch
from core.generative import Tokenizer,Transformer,Engine
class Tests(unittest.TestCase):
    def test_tokenizer(self):
        t=Tokenizer.fit(['clean water']); self.assertEqual(t.decode(t.encode('clean water')),'clean water'); self.assertEqual(t.encode('unknown'),[1])
    def test_causal(self):
        m=Transformer(20,dim=16,heads=4,layers=2).eval(); a,w=m(torch.tensor([[2,4,5]]),True); b,_=m(torch.tensor([[2,4,6]])); self.assertTrue(torch.allclose(a[:,:2],b[:,:2],atol=1e-5)); self.assertEqual(float(w[0,0,0,1].detach()),0)
    def test_training(self):
        with tempfile.TemporaryDirectory() as d:
            e=Engine(d); e.corpus.write_text(json.dumps([f'Example document number {i} contains reviewed text.' for i in range(12)])); r=e.train(2,True); self.assertEqual(r['status'],'COMPLETED'); self.assertTrue(e.checkpoint.exists()); self.assertEqual(e.generate('example',3)['status'],'GENERATED'); self.assertEqual(e.attention('example')['status'],'OK')
    def test_shutdown(self):
        with tempfile.TemporaryDirectory() as d:
            e=Engine(d,lambda:True); self.assertEqual(e.train(1,True)['status'],'STOPPED'); self.assertEqual(e.generate('hello')['status'],'STOPPED')
    def test_confirmation(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): Engine(d).train(1)
    def test_privacy(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): Engine(d,private=lambda s:True).generate('hello')
if __name__=='__main__': unittest.main(verbosity=2)
