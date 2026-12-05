// Inference for vnt/train.py exported two-layer QAT model; 8 aligned normalized samples.
import { dotTrit } from "./core.mjs";
export function inferQAT(model,x){
 if(model?.schema!=="vnt-qat/1"||model.layers?.length!==2||x.length!==8||Array.from(x).some(v=>!Number.isFinite(v)))throw Error("bad model/input");
 let a=Array.from(x);
 for(let i=0;i<2;i++){
  const l=model.layers[i], [m,n]=l.shape??[];
  if(n!==a.length||m!==[24,3][i]||l.trits?.length!==m*n||l.bias?.length!==m||!Number.isFinite(l.scale)||l.scale<=0||l.bias.some(v=>!Number.isFinite(v)))throw Error("bad layer");
  a=Array.from({length:m},(_,j)=>{const y=l.scale*dotTrit(l.trits.slice(j*n,(j+1)*n),a)+l.bias[j];return i===0?Math.max(0,y):y});
 }
 let k=0;for(let i=1;i<3;i++)if(a[i]>a[k])k=i;return {trit:k-1,logits:a};
}
