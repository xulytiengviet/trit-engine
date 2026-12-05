"""Reproducible ternary QAT on synthetic aligned 3-PAM frames, not speech.
python vnt/train.py --steps 400 --out /tmp/vnt-model.json
"""
import argparse, json, math
from pathlib import Path
import torch
from torch import nn
import torch.nn.functional as F

class TritLinear(nn.Linear):
    def forward(self, x):
        scale = self.weight.detach().abs().mean().clamp_min(1e-8)
        q = (self.weight / scale).round().clamp(-1, 1) * scale
        return F.linear(x, self.weight + (q-self.weight).detach(), self.bias)

def data(n, seed):
    g = torch.Generator().manual_seed(seed)
    y = torch.randint(0,3,(n,),generator=g)
    gain = .7 + .6*torch.rand(n,1,generator=g)
    x = (y.float()[:,None]-1)*gain + .65*torch.randn(n,8,generator=g)
    return x,y

def main():
    p=argparse.ArgumentParser();p.add_argument("--steps",type=int,default=400);p.add_argument("--out",default="vnt-model.json");a=p.parse_args()
    if not 1<=a.steps<=10000: raise ValueError("steps out of range")
    torch.manual_seed(42);torch.set_num_threads(1)
    x,y=data(4096,11);t,z=data(2048,22)
    model=nn.Sequential(TritLinear(8,24),nn.ReLU(),TritLinear(24,3))
    opt=torch.optim.AdamW(model.parameters(),lr=.005)
    for step in range(a.steps):
        i=torch.randint(0,len(x),(128,));loss=F.cross_entropy(model(x[i]),y[i]);opt.zero_grad();loss.backward();opt.step()
    with torch.no_grad():
        pred=model(t).argmax(1);base=(t.mean(1).round().clamp(-1,1)+1).long()
        metrics={"seed":42,"steps":a.steps,"test_frames":len(z),"neural_accuracy":float((pred==z).float().mean()),"threshold_accuracy":float((base==z).float().mean()),"task":"synthetic 3-PAM; not Vietnamese ASR"}
        layers=[]
        for m in model:
            if isinstance(m,TritLinear):
                s=m.weight.abs().mean().clamp_min(1e-8);q=(m.weight/s).round().clamp(-1,1).to(torch.int8)
                layers.append({"shape":list(q.shape),"scale":float(s),"trits":q.flatten().tolist(),"bias":m.bias.tolist()})
        Path(a.out).write_text(json.dumps({"schema":"vnt-qat/1","metrics":metrics,"layers":layers},indent=2),encoding="utf-8")
        print(json.dumps(metrics))
if __name__=="__main__":main()
