"""Build + Phase 1 size read-back + independent exported look lint. Nonzero on any failure."""
import argparse, hashlib, json, pathlib, subprocess, sys
from look_lint import check
ROOT=pathlib.Path(__file__).resolve().parents[2]

def build(binary,piece,era,seed,path):
    result=subprocess.run([str(binary),'stillwater','build',piece,str(path),'--era',era,'--seed',seed],capture_output=True,text=True)
    lint=subprocess.run([str(binary),'stillwater','lint',piece,str(path)],capture_output=True,text=True) if result.returncode==0 else None
    look=check(path) if result.returncode==0 else {'passed':False,'errors':[result.stderr]}
    receipt=json.loads(path.with_suffix('.receipt.json').read_text()) if result.returncode==0 else {}
    return dict(piece=piece,era=era,seed=seed,build_exit=result.returncode,size_lint_exit=lint.returncode if lint else None,size_lint=lint.stdout.strip() if lint else '',measured_size_m=receipt.get('bounding_box_m',{}).get('size'),look=look,passed=result.returncode==0 and lint.returncode==0 and look['passed'])

def main():
    p=argparse.ArgumentParser();p.add_argument('output',type=pathlib.Path);p.add_argument('--binary',type=pathlib.Path,default=ROOT/'target/release/sculta.exe');args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    pieces=json.loads((ROOT/'library/stillwater/catalogue.json').read_text());eras=json.loads((ROOT/'library/stillwater/eras.json').read_text())
    results=[]
    for era in eras:
        for piece in pieces:
            row=build(args.binary,piece['name'],era['era'],era['house']+'-230',args.output/(piece['name']+'-'+era['era']+'.glb'))
            results.append(row);print(row['piece'],row['era'],'PASS' if row['passed'] else 'FAIL',flush=True)
    rolls=[]
    for run in ['roll-a','roll-b']:
        folder=args.output/run;folder.mkdir(exist_ok=True);receipts=[]
        for piece in pieces:
            row=build(args.binary,piece['name'],'1950s','H3-230',folder/(piece['name']+'.glb'))
            if not row['passed']: raise RuntimeError(row)
            receipts.append(json.loads((folder/(piece['name']+'.receipt.json')).read_text()))
        raw=(json.dumps(receipts,sort_keys=True,indent=2)+'\n').encode(); (folder/'house.receipt.json').write_bytes(raw)
        rolls.append(dict(run=run,sha256=hashlib.sha256(raw).hexdigest(),receipts=receipts))
    same=rolls[0]['receipts']==rolls[1]['receipts']
    evidence=dict(sweep=results,off_size=sum(r['size_lint_exit']!=0 for r in results),rolls=rolls,identical_receipts=same,passed=all(r['passed'] for r in results) and same)
    (args.output/'verification.json').write_text(json.dumps(evidence,indent=2)+'\n')
    return 0 if evidence['passed'] else 3
if __name__=='__main__': sys.exit(main())
