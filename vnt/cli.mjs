import {readFile,writeFile} from "node:fs/promises";import {loadOracle,loadG2P,phonemeIR,orbiqTTS,openAICompatibleASR} from "./bridge.mjs";import {canonicalIR} from "../docs/vnt/core.mjs";
const [op,oraclePath,...args]=process.argv.slice(2);
try{
 if(!oraclePath)throw Error("usage: node vnt/cli.mjs ir|g2p|tts|asr converter.js ...");
 const oracle=await loadOracle(oraclePath);
 if(op==="ir"){const [source,...text]=args;console.log(JSON.stringify(canonicalIR(oracle,text.join(" "),source),null,2))}
 else if(op==="g2p"){const [root,...text]=args;console.log(JSON.stringify(phonemeIR(canonicalIR(oracle,text.join(" ")),await loadG2P(root)),null,2))}
 else if(op==="tts"){const [port,out,...text]=args;await writeFile(out,await orbiqTTS(canonicalIR(oracle,text.join(" ")),{port:Number(port)}),{flag:"wx"});console.log("WAV written; CQN adapter baseline")}
 else if(op==="asr"){const [port,model,audio]=args;console.log(JSON.stringify(await openAICompatibleASR(await readFile(audio),{port:Number(port),model,oracle}),null,2))}
 else throw Error("unknown command");
}catch(e){console.error(e.message);process.exitCode=1}
