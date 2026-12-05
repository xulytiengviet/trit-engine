import {test} from "node:test";import assert from "node:assert/strict";import {createServer} from "node:http";import {once} from "node:events";import {bitnetChat} from "./bitnet.mjs";
test("BitNet HTTP adapter contract, no model inference",async()=>{
 let mode="ok";const ir={version:"vnt-ir/1",cqn:"Tôi yêu tiếng Việt",cvss:"fixture"};
 const server=createServer(async(req,res)=>{try{let body="";for await(const c of req)body+=c;const j=JSON.parse(body);assert.equal(req.url,"/v1/chat/completions");assert.equal(j.messages[0].content,ir.cqn);assert.equal(j.stream,false);if(mode==="bad"){res.statusCode=503;res.end();return}res.setHeader("Content-Type","application/json");res.end(JSON.stringify(mode==="empty"?{}:{model:"fixture",choices:[{message:{content:"Xin chào"}}],usage:{completion_tokens:2}}))}catch(e){res.statusCode=500;res.end()}});
 server.listen(0,"127.0.0.1");await once(server,"listening");
 try{const port=server.address().port;const x=await bitnetChat(ir,{port,model:"fixture"});assert.equal(x.answer,"Xin chào");assert.equal(x.representation,"cqn-bridge");assert.equal(x.outputIR,null);mode="bad";await assert.rejects(bitnetChat(ir,{port,model:"fixture"}),/503/);mode="empty";await assert.rejects(bitnetChat(ir,{port,model:"fixture"}),/missing/);await assert.rejects(bitnetChat(ir,{port:0,model:"fixture"}),/invalid/)}finally{server.close();await once(server,"close")}
});
