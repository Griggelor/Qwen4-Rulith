"""Find a real alternative continuation and verify the submitted branch on a synthetic server."""
import json, os, re, sys, tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test46'))
import controls

# The isolated output projection predicts only 259 or 260. Both anchors
# occur twice, with a stale candidate (267) in the newest occurrence.
# Use several prompts to exercise each possible winning token.
def exercise(exe,root,pair,env):
    send=controls.urlopen
    def request(req,*args,**kwargs):
        if not isinstance(req,str):
            body=json.loads(req.data)
            tok=259 if len(body['prompt'])==81 else 260
            key=list(range(261,266))
            body['prompt']=[1]+sum(([270]+key+[anchor,t,t,t] for t in (tok,267)
                                    for anchor in (259,260)),[])+[271]+key
            body['ignore_eos']=False
            body['cache_prompt']=False
            req.data=json.dumps(body).encode()
        return send(req,*args,**kwargs)
    with patch.object(controls,'urlopen',request):
        return controls.run(exe,root,pair,env)

exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    f=root/'muse.gguf'
    data,offset=controls.mixed.generate(f)
    controls.mixed.generate_draft(root/'draft.gguf')
    won=False
    for axis in (0,7,18,31,42,59):
        controls.mixed.binary(f,data,offset,axis)
        target,_=exercise(exe,root,False,{})
        trial,log=exercise(exe,root,True,{'Q4R_BRANCH52':'1'})
        assert trial==target, 'branch selection changed greedy output'
        rows=re.findall(r'Q4R_BRANCH52 ok=(\d+) width=(\d+) a=(\d+) b=(\d+) winner=(-?\d+) submitted=(\d+) us=(\d+)',log)
        for row in rows:
            ok,w,a,b,winner,submitted,us=map(int,row)
            print('BRANCH52',ok,w,a,b,winner,submitted,us,flush=True)
            assert ok and 0<=a<=w and 0<=b<=w and winner==int(b>a)
            assert submitted==(max(a,b) or w)
            won |= winner==1
        assert rows, 'no dual proposal evaluated'
        if won: break
    assert won, 'alternative never won'
    for env in ({},{'Q4R_COMPAT45':'1','Q4R_BRANCH52':'1'},
                {'Q4R_SHADOW32':'1','Q4R_BRANCH52':'1'},{'Q4R_LOOKUP32':'0','Q4R_BRANCH52':'1'}):
        test,log=exercise(exe,root,True,env)
        assert test==target and 'Q4R_BRANCH52 ok=' not in log,env
    print('PASS server fork, B selected, target parity, default, compat, shadow and lookup veto')
