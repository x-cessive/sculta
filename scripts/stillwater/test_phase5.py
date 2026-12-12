"""Acceptance/rejection tests using actual GLBs and Blender, no mock geometry."""
import unittest, pathlib, json, subprocess, os
from phase5 import WORK,ROOT,BIN,BLENDER,ENV
class Gates(unittest.TestCase):
 def call(self,*args): return subprocess.run([str(x) for x in args],capture_output=True,text=True,env=ENV)
 def test_off_lock_is_rejected(self):
  p=self.call(BIN,'stillwater','lint','dresser',WORK/'phase5-draft.glb')
  self.assertEqual(p.returncode,3); self.assertIn('FAIL dresser',p.stdout)
 def test_wrong_receipt_is_rejected(self):
  receipt=json.loads((WORK/'phase5-conditioned.receipt.json').read_text()); receipt['sha256']='0'*64
  bad=WORK/'phase5-evidence/tampered.receipt.json'; bad.write_text(json.dumps(receipt))
  p=self.call(BLENDER,'-b','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',ROOT/'scripts/stillwater/phase5_blender.py','--','gate',WORK/'phase5-conditioned.glb','dresser',bad,WORK/'phase5-evidence/should-not-pass.json')
  self.assertNotEqual(p.returncode,0)
 def test_open_draft_is_rejected(self):
  obj=WORK/'phase5-evidence/open.obj'; obj.write_text('v 0 0 0\nv 1 0 1\nv 0 1 0\nf 1 2 3\n')
  script=WORK/'phase5-evidence/open-export.py'; glb=WORK/'phase5-evidence/open.glb'
  script.write_text("import bpy\nbpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)\nbpy.ops.wm.obj_import(filepath="+repr(str(obj))+")\nbpy.ops.export_scene.gltf(filepath="+repr(str(glb))+",export_format='GLB')\n")
  p=self.call(BLENDER,'-b','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',script); self.assertEqual(p.returncode,0,p.stderr)
  p=self.call(BLENDER,'-b','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',ROOT/'scripts/stillwater/phase5_blender.py','--','condition',glb,'dresser',WORK/'phase5-evidence/rejected.glb')
  self.assertNotEqual(p.returncode,0); self.assertIn('not watertight',p.stderr+p.stdout)
if __name__=='__main__': unittest.main()
