// Local Microsoft BitNet llama-server adapter; explicit bridge, not a native CVNSS model.
import { canonicalIR } from "../docs/vnt/core.mjs";
const text=(s)=>typeof s==="string"&&s.length>0&&s.length<=16384;
export async function bitnetChat(ir,{port=8091,model,maxTokens=128,temperature=0.2,signal,oracle}={}){
 if(!ir||ir.version!=="vnt-ir/1"||!text(ir.cqn)||!text(model)||!Number.isInteger(port)||port<1024||port>65535||!Number.isInteger(maxTokens)||maxTokens<1||maxTokens>4096||!Number.isFinite(temperature)||temperature<0||temperature>2)throw Error("invalid BitNet request");
 const r=await fetch("http://127.0.0.1:"+port+"/v1/chat/completions",{
  method:"POST",redirect:"error",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({model,messages:[{role:"user",content:ir.cqn}],max_tokens:maxTokens,temperature,stream:false}),signal:signal??AbortSignal.timeout(120000)
 });
 if(!r.ok)throw Error("BitNet HTTP "+r.status);
 const j=await r.json(),answer=j.choices?.[0]?.message?.content;
 if(!text(answer))throw Error("missing or oversized generated text");
 return {schema:"vnt-bitnet-result/1",backend:"local-chat-http",representation:"cqn-bridge",model:j.model??model,answer,outputIR:oracle?canonicalIR(oracle,answer,"cqn"):null,usage:j.usage??null};
}
