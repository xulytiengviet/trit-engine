// Local integration adapters. Only user-supplied, trusted SDKs and loopback HTTP.
import { readFile } from "node:fs/promises";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";
import vm from "node:vm";
import { canonicalIR, ORACLE_SHA } from "../docs/vnt/core.mjs";
export async function loadOracle(path){
 const bytes=await readFile(path);if(createHash("sha256").update(bytes).digest("hex")!==ORACLE_SHA)throw Error("oracle SHA-256 mismatch");
 const box={};vm.runInNewContext(bytes.toString("utf8"),box,{timeout:3000});const o=box.CVNSSConverter;
 if(o?.VERSION!=="5.0.0-audit-safe"||!o.selfTest().ok)throw Error("oracle self-test failed");return o;
}
export async function loadG2P(root){
 const {phoneme}=await import(pathToFileURL(resolve(root,"js/b27.mjs")).href);
 if(typeof phoneme!=="function")throw Error("B27-G2P SDK contract mismatch");return phoneme;
}
export function phonemeIR(ir,phoneme){
 // Preserve whitespace/punctuation; unknown ASCII words and foreign segments are explicit.
 const segments=ir.cvss.match(/[A-Za-z]+|[^A-Za-z]+/g)??[];
 return { ...ir, phonemes:segments.map(code=>/^[A-Za-z]+$/.test(code)?{code,phone:phoneme(code),status:"candidate"}:{code,phone:null,status:"separator-or-unsupported"}).map(x=>x.status==="candidate"?{...x,status:x.phone===null?"unresolved":"default-reading"}:x)};
}
function portURL(port,path){if(!Number.isInteger(port)||port<1||port>65535)throw Error("invalid port");return "http://127.0.0.1:"+port+path}
async function response(r){if(!r.ok)throw Error("provider HTTP "+r.status);return r}
export async function orbiqTTS(ir,{port=8080,model="drama-3",signal}={}){
 if(!ir?.cqn)throw Error("empty CQN");const r=await response(await fetch(portURL(port,"/v1/audio/speech"),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({model,input:ir.cqn,response_format:"wav",temperature:.5}),signal:signal??AbortSignal.timeout(120000)}));
 const data=new Uint8Array(await r.arrayBuffer());if(data.length<44||String.fromCharCode(...data.slice(0,4))!=="RIFF"||String.fromCharCode(...data.slice(8,12))!=="WAVE")throw Error("provider did not return WAV");return data;
}
export async function openAICompatibleASR(audio,{port=8001,model,oracle,signal}={}){
 if(!model||!oracle||!(audio instanceof Uint8Array)||audio.length>25*1024*1024)throw Error("model, verified oracle and <=25 MiB WAV required");
 const form=new FormData();form.append("file",new Blob([audio],{type:"audio/wav"}),"audio.wav");form.append("model",model);form.append("language","vi");form.append("response_format","json");
 const r=await response(await fetch(portURL(port,"/v1/audio/transcriptions"),{method:"POST",body:form,signal:signal??AbortSignal.timeout(120000)}));const j=await r.json();
 if(typeof j.text!=="string")throw Error("provider response missing text");return canonicalIR(oracle,j.text,"cqn");
}
