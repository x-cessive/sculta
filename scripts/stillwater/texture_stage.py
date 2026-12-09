"""Free local diffuse -> Materialize GPU maps -> roughness -> Blender proof stage."""
import argparse, hashlib, json, pathlib, subprocess
from PIL import Image, ImageOps

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=pathlib.Path);p.add_argument('--materialize',required=True,type=pathlib.Path);p.add_argument('--blender',required=True,type=pathlib.Path);p.add_argument('--glb',required=True,type=pathlib.Path);p.add_argument('--output',required=True,type=pathlib.Path);args=p.parse_args()
    maps=args.output/'phase2-materialize';maps.mkdir(parents=True,exist_ok=True)
    diffuse=maps/'wood_diff_1k.png'
    with Image.open(args.source) as im: im.convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS).save(diffuse)
    result=subprocess.run([str(args.materialize),str(diffuse),'-o',str(maps),'-v'],capture_output=True,text=True)
    (maps/'materialize-run.log').write_text(result.stdout+result.stderr)
    if result.returncode: raise RuntimeError('Materialize failed: '+result.stderr)
    with Image.open(maps/'wood_diff_1k_smoothness.png') as im: ImageOps.invert(im.convert('L')).save(maps/'wood_rough_1k.png')
    for kind,suffix in [('normal','nor'),('metallic','metal'),('ao','ao')]:
        with Image.open(maps/('wood_diff_1k_'+kind+'.png')) as im:
            if im.size!=(1024,1024):raise RuntimeError('wrong resolution')
            im.save(maps/('wood_'+suffix+'_1k.png'))
    provenance=dict(source=str(args.source),source_sha256=hashlib.sha256(args.source.read_bytes()).hexdigest(),resolution=1024,roughness='1 - smoothness (8-bit)',maps={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in maps.glob('*.png')})
    (maps/'texture-receipt.json').write_text(json.dumps(provenance,indent=2)+'\n')
    result=subprocess.run([str(args.blender),'--background','--factory-startup','--python-exit-code','1','--python',str(pathlib.Path(__file__).with_name('render_proof.py')),'--',str(args.glb),str(maps),str(args.output)],capture_output=True,text=True)
    (args.output/'phase2-blender.log').write_text(result.stdout+result.stderr)
    if result.returncode:raise RuntimeError('Blender failed: '+result.stderr)
if __name__=='__main__':main()
