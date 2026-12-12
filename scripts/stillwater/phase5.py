"""Four independently runnable stages; all paths confined to the fork workspace."""
import argparse, json, pathlib, subprocess, sys, os, hashlib
ROOT=pathlib.Path(__file__).resolve().parents[2]; WORK=ROOT.parent
BIN=ROOT/'target/release/sculta.exe'; BLENDER=pathlib.Path('J:/Programs/Blender-4.2.14/blender-4.2.14-windows-x64/blender.exe')
ENV=os.environ.copy(); ENV.update(TEMP=str(WORK/'temp'),TMP=str(WORK/'temp'),PYTHONDONTWRITEBYTECODE='1',HF_HOME=str(WORK/'hf-cache'),TORCH_HOME=str(WORK/'torch-cache'),HF_HUB_DISABLE_IMPLICIT_TOKEN='1',U2NET_HOME=str(WORK/'u2net-cache'),XDG_CACHE_HOME=str(WORK/'cache'))
def inside(p):
 p=pathlib.Path(p).resolve(); assert p.is_relative_to(WORK), 'path outside workspace'; return p
def run(cmd,label):
 with (WORK/'phase5-evidence'/f'{label}.log').open('w',encoding='utf-8') as log:
  p=subprocess.run([str(x) for x in cmd],stdout=log,stderr=subprocess.STDOUT,text=True,env=ENV)
 if p.returncode: raise RuntimeError(f'{label}: exit {p.returncode}; see retained log')
def blender(*args): run([BLENDER,'--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',ROOT/'scripts/stillwater/phase5_blender.py','--',*args],args[0])
def main():
 p=argparse.ArgumentParser(); p.add_argument('stage',choices=['intake','draft','condition','gate']); p.add_argument('--intake',default=str(WORK/'intake')); p.add_argument('--adapter',choices=['triposr','stand-in'],default='triposr'); p.add_argument('--draft'); a=p.parse_args()
 intake=inside(a.intake); job=json.loads((intake/'job.json').read_text()); piece=job['piece']
 entry=next(x for x in json.loads((ROOT/'library/stillwater/catalogue.json').read_text()) if x['name']==piece)
 assert job['locked_size_m']==entry['size_m'], 'job lock differs from catalogue'
 image=inside(intake/job['image']); assert image.is_file()
 draft=inside(a.draft) if a.draft else WORK/'phase5-draft.glb'; output=WORK/'phase5-conditioned.glb'
 if a.stage=='intake':
  images=[x for x in intake.iterdir() if x.suffix.lower() in ['.png','.jpg','.jpeg']]; assert images==[image], 'exactly one input image required'
  print(json.dumps(dict(piece=piece,image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),locked=entry['size_m'])))
 elif a.stage=='draft':
  if a.adapter=='triposr':
   run([WORK/'phase5-venv/Scripts/python.exe',WORK/'TripoSR/run.py',image,'--device','cpu','--model-save-format','glb','--output-dir',WORK/'phase5-triposr'],'triposr-run')
   draft.write_bytes((WORK/'phase5-triposr/0/mesh.glb').read_bytes())
  else:
   code=(ROOT/'library/stillwater'/entry['definition']).read_text()
   code='\n'.join(line+' | scale(2, 3, 0.5) | subsurf(3, crease=true)' if ' = ' in line else line for line in code.splitlines())
   script=WORK/'phase5-evidence/stand-in.sculta'; script.write_text(code)
   run([BIN,'eval','--scene','--strict','--out',draft,script],'stand-in')
  (WORK/'phase5-evidence/draft-path.json').write_text(json.dumps(dict(adapter=a.adapter,image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),draft=str(draft))))
 elif a.stage=='condition':
  blender('condition',draft,piece,output)
  run([BIN,'inspect','--json',output],'conditioned-topology')
  topology=json.loads((WORK/'phase5-evidence/conditioned-topology.log').read_text())['invariants']
  assert topology['watertight'] and topology['consistent_winding'], 'Sculta readback topology fails'
  run([BIN,'stillwater','lint',piece,output],'size-lock')
  run([BIN,'stillwater','certify',piece,output],'receipt-preview')
 elif a.stage=='gate': blender('gate',output,piece,output.with_suffix('.receipt.json'),WORK/'phase5-evidence/gate.json')
if __name__=='__main__': main()

