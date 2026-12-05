"""Microsoft BitNet CPU backend: pinned upstream checkout, official build and execution.
No conversion of VNT transport or arbitrary QAT JSON into GGUF.
"""
import argparse, collections, json, os, pathlib, platform, struct, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
LOCK = json.loads((HERE / "upstream.lock.json").read_text(encoding="utf-8"))
LIMIT = 128 * 1024 * 1024
WIDTH = {0:1,1:1,2:2,3:2,4:4,5:4,6:4,7:1,10:8,11:8,12:8}

class Header:
    def __init__(self, f, size):
        self.f, self.size = f, size
    def read(self, n):
        if n < 0 or self.f.tell()+n > min(LIMIT,self.size):
            raise ValueError("GGUF header truncated or exceeds inspection limit")
        b=self.f.read(n)
        if len(b)!=n: raise ValueError("truncated GGUF")
        return b
    def skip(self,n):
        if n<0 or self.f.tell()+n>min(LIMIT,self.size): raise ValueError("bad header length")
        self.f.seek(n,1)
    def u32(self): return struct.unpack("<I",self.read(4))[0]
    def u64(self): return struct.unpack("<Q",self.read(8))[0]
    def string(self,keep=True):
        n=self.u64()
        if not keep: self.skip(n);return None
        if n>1024*1024: raise ValueError("string too long")
        return self.read(n).decode("utf-8",errors="strict")
    def value(self,t,keep=False):
        if t==8: return self.string(keep)
        if t==9:
            sub,n=self.u32(),self.u64()
            if n>2_000_000: raise ValueError("array count limit")
            if sub==8:
                for _ in range(n): self.string(False)
            elif sub in WIDTH: self.skip(n*WIDTH[sub])
            else: raise ValueError("unsupported GGUF array type")
            return None
        if t not in WIDTH: raise ValueError("unsupported GGUF metadata type")
        if keep and t==4: return self.u32()
        self.skip(WIDTH[t]);return None

def inspect_model(path):
    path=pathlib.Path(path)
    size=path.stat().st_size
    with path.open("rb") as f:
        h=Header(f,size)
        if h.read(4)!=b"GGUF": raise ValueError("not a little-endian GGUF file")
        version=h.u32()
        if version not in (2,3): raise ValueError("unsupported GGUF version")
        nt,nk=h.u64(),h.u64()
        if not 0<nt<=200000 or nk>200000: raise ValueError("invalid tensor/metadata count")
        meta={}
        for _ in range(nk):
            key,t=h.string(),h.u32()
            keep=key in ("general.architecture","general.file_type","general.alignment")
            value=h.value(t,keep)
            if keep:
                if key in meta: raise ValueError("duplicate critical metadata")
                meta[key]=value
        if meta.get("general.architecture")!=LOCK["cpu"]["architecture"]:
            raise ValueError("only bitnet-b1.58 architecture accepted by this profile")
        alignment=meta.get("general.alignment",32)
        if type(alignment)!=int or alignment<=0 or alignment>4096 or alignment&(alignment-1):
            raise ValueError("invalid alignment")
        types=collections.Counter(); offsets=[];names=set()
        for _ in range(nt):
            name=h.string();nd=h.u32()
            if name in names or not 1<=nd<=4: raise ValueError("invalid tensor descriptor")
            names.add(name)
            dims=[h.u64() for _ in range(nd)]
            if any(d==0 for d in dims): raise ValueError("zero tensor dimension")
            typ,off=h.u32(),h.u64()
            if off%alignment: raise ValueError("unaligned tensor")
            types[typ]+=1;offsets.append(off)
        start=(f.tell()+alignment-1)//alignment*alignment
        if len(set(offsets))!=len(offsets) or any(start+o>=size for o in offsets):
            raise ValueError("invalid tensor offsets")
        if not types[LOCK["cpu"]["ggml_tensor_type_i2_s"]]:
            raise ValueError("no I2_S tensors (type 36 in pinned fork)")
    return {"path":str(path.resolve()),"architecture":meta["general.architecture"],"gguf_version":version,"file_type":meta.get("general.file_type"),"tensor_types":dict(types),"size_bytes":size,"check":"header preflight only; official loader must validate tensor payloads"}

def run(args,cwd=None):
    return subprocess.run([str(x) for x in args],cwd=cwd,check=True)
def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()
def verify_checkout(root):
    if git(root,"rev-parse","HEAD")!=LOCK["commit"]: raise ValueError("BitNet HEAD differs from pinned commit")
    sub=root/"3rdparty"/"llama.cpp"
    if git(sub,"rev-parse","HEAD")!=LOCK["llama_cpp_commit"]: raise ValueError("llama.cpp submodule differs from pin")
    # setup_env may generate headers. Report local changes instead of claiming pristine build.
    dirty=git(root,"status","--porcelain","--untracked-files=no")
    if dirty: print("WARNING: tracked upstream changes:\n"+dirty,file=sys.stderr)
def checkout(root):
    if root.exists(): verify_checkout(root);return
    root.parent.mkdir(parents=True,exist_ok=True)
    run(["git","clone","--no-checkout",LOCK["upstream"],root])
    run(["git","checkout","--detach",LOCK["commit"]],root)
    run(["git","submodule","update","--init","--recursive"],root)
    verify_checkout(root)

def gpu_command(root, checkpoint_dir, chat=False, sampling=False):
    """Return official upstream GPU command, separate from I2_S GGUF."""
    gpu=root/"gpu"
    if not gpu.is_dir() or not (gpu/"generate.py").is_file(): raise ValueError("GPU upstream not present")
    if not (gpu/"tokenizer.model").is_file(): raise ValueError("missing upstream GPU tokenizer.model")
    ck=checkpoint_dir.resolve()
    for name in ("model_state_fp16.pt","model_state_int2.pt"):
        p=ck/name
        if not p.is_file() or p.stat().st_size==0: raise ValueError("missing converted GPU checkpoint: "+name)
    return [sys.executable,"generate.py",str(ck),"--interactive",*(["--chat_format"] if chat else []),*(["--sampling"] if sampling else [])]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=pathlib.Path,default=HERE.parent.parent/"external"/"BitNet")
    s=p.add_subparsers(dest="op",required=True)
    s.add_parser("checkout")
    s.add_parser("gpu-test")
    a=s.add_parser("gpu-infer");a.add_argument("checkpoint_dir",type=pathlib.Path);a.add_argument("--chat",action="store_true");a.add_argument("--sampling",action="store_true")
    a=s.add_parser("inspect");a.add_argument("model",type=pathlib.Path)
    a=s.add_parser("prepare");a.add_argument("model_dir",type=pathlib.Path)
    for op in ("infer","serve","bench"):
        a=s.add_parser(op);a.add_argument("model",type=pathlib.Path)
        a.add_argument("--threads",type=int,default=4);a.add_argument("--tokens",type=int,default=128)
        if op=="bench": a.add_argument("--prompt-tokens",type=int,default=128)
        else:
            a.add_argument("--ctx",type=int,default=2048)
            if op=="infer": a.add_argument("--prompt",required=True);a.add_argument("--conversation",action="store_true")
            else: a.add_argument("--port",type=int,default=8091)
    a=p.parse_args();root=a.root.resolve()
    if a.op=="inspect": print(json.dumps(inspect_model(a.model),indent=2));return
    if a.op=="checkout": checkout(root);return
    verify_checkout(root)
    if a.op=="gpu-test":
        run([sys.executable,"test.py"],root/"gpu");return
    if a.op=="gpu-infer":
        run(gpu_command(root,a.checkpoint_dir,a.chat,a.sampling),root/"gpu");return
    if a.op=="prepare":
        directory=a.model_dir.resolve()
        if not directory.is_dir(): raise ValueError("download model directory first")
        run([sys.executable,"setup_env.py","-md",directory,"-q","i2_s"],root)
        print(json.dumps(inspect_model(directory/LOCK["cpu"]["model_filename"]),indent=2));return
    if not 1<=a.threads<=256 or not 1<=a.tokens<=32768: raise ValueError("invalid thread/token count")
    model=a.model.resolve()
    print(json.dumps(inspect_model(model),indent=2),file=sys.stderr)
    if a.op=="bench":
        if not 1<=a.prompt_tokens<=32768: raise ValueError("invalid prompt tokens")
        run([sys.executable,"utils/e2e_benchmark.py","-m",model,"-t",a.threads,"-n",a.tokens,"-p",a.prompt_tokens],root);return
    if not 128<=a.ctx<=32768 or a.tokens>a.ctx: raise ValueError("invalid context")
    common=["-m",model,"-t",a.threads,"-n",a.tokens,"-c",a.ctx]
    if a.op=="infer":
        run([sys.executable,"run_inference.py",*common,"-p",a.prompt,*(["-cnv"] if a.conversation else [])],root)
    else:
        if not 1024<=a.port<=65535: raise ValueError("invalid port")
        run([sys.executable,"run_inference_server.py",*common,"--host","127.0.0.1","--port",a.port],root)
if __name__=="__main__":
    try: main()
    except (OSError,ValueError,subprocess.CalledProcessError) as e:
        print(str(e),file=sys.stderr);sys.exit(1)
