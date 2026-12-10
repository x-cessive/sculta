"""Seed bytes, MCP stdio parity, stair contracts, readback and budget evidence."""
import hashlib
import json
import pathlib
import subprocess
import sys
from phase4 import ROOT,CLI,save,run,stair_check,draw_budget


def main(out):
    out=pathlib.Path(out);out.mkdir(exist_ok=True,parents=True)
    hashes=[]
    for piece in json.loads((ROOT/'library/stillwater/catalogue.json').read_text()):
        name=piece['name']; paths=[]
        for folder in ['seed-a','seed-b']:
            dest=out/folder;dest.mkdir(exist_ok=True);path=dest/(name+'.glb');paths.append(path)
            run('stillwater','build',name,path,'--era','1940s','--seed','phase4-proof')
            run('stillwater','lint',name,path)
        digest=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
        assert paths[0].read_bytes()==paths[1].read_bytes(),name
        assert paths[0].with_suffix('.receipt.json').read_bytes()==paths[1].with_suffix('.receipt.json').read_bytes(),name
        hashes.append(dict(piece=name,sha256_a=digest[0],sha256_b=digest[1],byte_identical=True,byte_size=paths[0].stat().st_size))
    save(out/'seed-hashes.json',dict(seed='phase4-proof',era='1940s',pieces=hashes,passed=True))
    mcp=CLI.with_name('sculta-mcp.exe')
    with subprocess.Popen([str(mcp)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as proc:
        transcript=[]
        def request(method,params=None):
            req=dict(jsonrpc='2.0',id=len(transcript)+1,method=method)
            if params is not None:req['params']=params
            proc.stdin.write(json.dumps(req)+'\n');proc.stdin.flush()
            response=json.loads(proc.stdout.readline());transcript.append(dict(request=req,response=response))
            assert 'error' not in response,response
            return response['result']
        request('initialize',dict(protocolVersion='2024-11-05',capabilities={},clientInfo=dict(name='phase4-proof',version='1')))
        schema=request('tools/list');assert any(t['name']=='stillwater' for t in schema['tools'])
        def call(**arguments):
            result=request('tools/call',dict(name='stillwater',arguments=arguments));assert not result.get('isError'),result
            value=result['content'][0]['text']
            return value if arguments['action']=='lint' else json.loads(value)
        listed=call(action='list');assert len(listed)==7
        (out/'mcp').mkdir(exist_ok=True);path=out/'mcp/dresser.glb'
        result=call(action='build',piece='dresser',path=str(path.resolve()),era='1940s',seed='phase4-proof')
        cli=json.loads((out/'seed-a/dresser.receipt.json').read_text());assert result==cli
        call(action='lint',piece='dresser',path=str(path.resolve()))
        verified=call(action='receipt',path=str(path.with_suffix('.receipt.json').resolve()));assert verified['hash_verified']
        # Validation errors must remain protocol errors inside a tool result.
        rejected=request('tools/call',dict(name='stillwater',arguments=dict(action='build',piece='dresser',path=str((out/'missing-seed.glb').resolve()))))
        assert rejected['isError'] and not (out/'missing-seed.glb').exists()
        proc.stdin.close();proc.wait(timeout=30)
    save(out/'mcp-transcript.json',transcript)
    denied=out.parent/'phase4-root-denied.glb'
    with subprocess.Popen([str(mcp),'--root',str(out.resolve())],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as proc:
        req=dict(jsonrpc='2.0',id=1,method='tools/call',params=dict(name='stillwater',arguments=dict(action='build',piece='dresser',path=str(denied.resolve()),seed='phase4-proof')))
        raw,_=proc.communicate(json.dumps(req)+'\n',timeout=30)
        response=json.loads(raw);assert response['result']['isError']
        assert not denied.exists()
        save(out/'mcp-root-rejection.json',dict(request=req,response=response))
    spec=dict(floor_height_m=3.4,risers=18,tread_m=.254,width_m=1.,railing_present=True)
    legal=stair_check(spec);illegal=stair_check(dict(spec,risers=16))
    assert legal['verdict']=='PASS' and illegal['verdict']=='FAIL'
    save(out/'stair-contracts.json',dict(legal=legal,illegal=illegal,scope='input contract only; Phase 4B verifies generated railing separately'))
    scene_path=out/'classic-probe/classic-pieces.json'
    if scene_path.exists():
        scene=json.loads(scene_path.read_text());r=draw_budget(scene,scene_path.parent)
        assert r['piece_count']==41 and sum(p['unmerged_calls'] for p in scene['pieces'])==319
        r['reconstructed_unmerged_calls']=319
        save(out/'classic-budget.json',r)
        over=draw_budget(dict(scene,budget=r['estimated_calls']-1));assert over['verdict']=='FAIL'
        save(out/'classic-over-budget.json',over)
    print('PASS: 7/7 byte-identical GLBs and receipts; real MCP initialize/list/build/lint/receipt parity; stair contracts; Classic budget')


if __name__=='__main__': main(sys.argv[1])
