import json, pathlib, struct, subprocess, tempfile, unittest
from look_lint import check, read_glb
ROOT=pathlib.Path(__file__).resolve().parents[2]
BIN=ROOT/'target/release/sculta.exe'

def write_glb(path,doc,data):
    j=json.dumps(doc,separators=(',',':')).encode();j+=b' '*((-len(j))%4)
    data+=b'\0'*((-len(data))%4)
    path.write_bytes(struct.pack('<III',0x46546c67,2,28+len(j)+len(data))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(data),0x004e4942)+data)

class LookTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.path=pathlib.Path(self.temp.name)/'dresser.glb'
        subprocess.run([str(BIN),'stillwater','build','dresser',str(self.path),'--era','modern','--seed','H6-test'],check=True,capture_output=True)
        self.doc,self.data=read_glb(self.path)
    def tearDown(self): self.temp.cleanup()
    def altered(self,doc,data=None):
        write_glb(self.path,doc,self.data if data is None else data);return check(self.path)
    def test_good(self): self.assertTrue(check(self.path)['passed'])
    def test_missing_uv_fails(self):
        del self.doc['meshes'][0]['primitives'][0]['attributes']['TEXCOORD_0']
        self.assertFalse(self.altered(self.doc)['passed'])
    def test_trim_texture_nested_fails(self):
        trim=next(m for m in self.doc['materials'] if m['name']=='trim_white')
        trim['extensions']={'TEST':{'normalTexture':{'index':0}}}
        self.assertIn('trim texture reference: trim_white',self.altered(self.doc)['errors'])
    def test_trim_colour_fails(self):
        next(m for m in self.doc['materials'] if m['name']=='trim_white')['pbrMetallicRoughness']['baseColorFactor']=[1,0,0,1]
        self.assertFalse(self.altered(self.doc)['passed'])
    def test_unknown_material_fails(self):
        self.doc['materials'][0]['name']='invented'
        self.assertFalse(self.altered(self.doc)['passed'])
    def test_double_uv_scale_fails(self):
        data=bytearray(self.data)
        for a in self.doc['accessors']:
            if a['type']!='VEC2':continue
            v=self.doc['bufferViews'][a['bufferView']];start=v.get('byteOffset',0)+a.get('byteOffset',0)
            for i in range(a['count']):
                at=start+i*v.get('byteStride',8);u,w=struct.unpack_from('<ff',data,at);struct.pack_into('<ff',data,at,u*2,w*2)
        self.assertFalse(self.altered(self.doc,bytes(data))['passed'])
    def test_world_scale_fails(self):
        for n in self.doc['nodes']:
            if 'mesh' in n:n['scale']=[2,1,1]
        self.assertFalse(self.altered(self.doc)['passed'])
    def test_unknown_era_fails(self):
        result=subprocess.run([str(BIN),'stillwater','build','dresser',str(self.path),'--era','bogus','--seed','a'],capture_output=True)
        self.assertNotEqual(result.returncode,0)
if __name__=='__main__':unittest.main()
