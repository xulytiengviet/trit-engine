import assert from "node:assert/strict";import {createServer} from "node:http";import {once} from "node:events";import {phonemeIR,orbiqTTS,openAICompatibleASR} from "./bridge.mjs";import {wav} from "../docs/vnt/core.mjs";import {inferQAT} from "../docs/vnt/neural.mjs";
const ir={cqn:"Tôi yêu",cvss:"Toiy iwy ???"};
const p=phonemeIR(ir,c=>c.toLowerCase()==="toiy"?"t̪ˈoj":null);
assert.equal(p.phonemes[0].phone,"t̪ˈoj");assert.equal(p.phonemes[2].status,"unresolved");
const oracle={VERSION:"5.0.0-audit-safe",selfTest:()=>({ok:true}),convert:x=>({cqn:x,cvn:"fixture",cvss:"fixture"})}; // MOCK, not actual converter
const server=createServer(async(req,res)=>{try{const chunks=[];for await(const c of req)chunks.push(c);if(req.url==="/v1/audio/speech"){const data=JSON.parse(Buffer.concat(chunks));assert.equal(data.input,ir.cqn);res.setHeader("Content-Type","audio/wav");res.end(wav(Int16Array.of(0,12)))}else if(req.url==="/v1/audio/transcriptions"){assert.match(req.headers["content-type"],/multipart/);res.setHeader("Content-Type","application/json");res.end(JSON.stringify({text:"Tôi yêu"}))}else{res.statusCode=404;res.end()}}catch(e){res.statusCode=500;res.end(e.message)}});
server.listen(0,"127.0.0.1");await once(server,"listening");
try{const port=server.address().port;assert.equal((await orbiqTTS(ir,{port})).length,48);assert.equal((await openAICompatibleASR(wav(Int16Array.of(0)),{port,model:"fixture",oracle})).cqn,"Tôi yêu")}finally{server.close();await once(server,"close")}
const mock={schema:"vnt-qat/1",layers:[{shape:[24,8],scale:1,trits:Array(192).fill(0),bias:Array(24).fill(0)},{shape:[3,24],scale:1,trits:Array(72).fill(0),bias:[0,0,1]}]};assert.equal(inferQAT(mock,Array(8).fill(0)).trit,1);
console.log("PASS: G2P unresolved contract, mock loopback TTS/ASR HTTP and QAT inference");
