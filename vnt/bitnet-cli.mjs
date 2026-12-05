import { loadOracle } from "./bridge.mjs";
import { canonicalIR } from "../docs/vnt/core.mjs";
import { bitnetChat } from "./bitnet.mjs";
const [converter,port,model,source,...parts]=process.argv.slice(2);
try{
 if(!converter||!port||!model||!["cqn","cvn","cvss"].includes(source)||!parts.length)throw Error("usage: node vnt/bitnet-cli.mjs converter.js 8091 model cqn|cvn|cvss prompt");
 const oracle=await loadOracle(converter),ir=canonicalIR(oracle,parts.join(" "),source);
 console.log(JSON.stringify(await bitnetChat(ir,{port:Number(port),model,oracle}),null,2));
}catch(e){console.error(e.message);process.exitCode=1}
