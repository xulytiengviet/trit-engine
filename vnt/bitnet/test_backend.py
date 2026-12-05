import pathlib, struct, tempfile, unittest
from backend import inspect_model, LOCK

def u32(x): return struct.pack("<I",x)
def u64(x): return struct.pack("<Q",x)
def string(s):
    b=s.encode();return u64(len(b))+b
def fixture(arch="bitnet-b1.58",typ=36,offset=0):
    data=b"GGUF"+u32(3)+u64(1)+u64(2)
    data+=string("general.architecture")+u32(8)+string(arch)
    data+=string("general.alignment")+u32(4)+u32(32)
    data+=string("blk.0.attn_q.weight")+u32(2)+u64(128)+u64(128)+u32(typ)+u64(offset)
    return data+b"\0"*((-len(data))%32)+b"\0"*4096
class Preflight(unittest.TestCase):
    def check(self,data):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"fixture.gguf";p.write_bytes(data);return inspect_model(p)
    def test_metadata(self):
        self.assertEqual(self.check(fixture())["tensor_types"],{36:1})
    def test_wrong_arch(self):
        with self.assertRaisesRegex(ValueError,"architecture"):self.check(fixture("llama"))
    def test_wrong_dtype(self):
        with self.assertRaisesRegex(ValueError,"I2_S"):self.check(fixture(typ=0))
    def test_offset(self):
        with self.assertRaisesRegex(ValueError,"offset"):self.check(fixture(offset=999999*32))
    def test_truncation(self):
        with self.assertRaises(ValueError):self.check(fixture()[:30])
    def test_json_not_gguf(self):
        with self.assertRaises(ValueError):self.check(b'{"trits":[-1,0,1]}')
if __name__=="__main__":unittest.main()
