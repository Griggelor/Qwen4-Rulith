"""Audit CI-only HTTP logs. Never use a private log as the test fixture."""
from collections import Counter
import json,re,sys,runpy
from pathlib import Path
from field69 import summarize

def audit(lines):
    logs=[]
    for line in lines:
        if 'Q4R_GATE68 split=' in line:logs.append([])
        if logs and re.search(r'Q4R_(?:GATE68|ADMIT66|DICT6[68]|MIX67|ROUND68|CHAIN67|END68|END55|JIT69|D269) ',line):
            logs[-1].append(line)
    prior=Path(__file__).resolve().parents[1]/'test68/field_fixture.py'
    result=runpy.run_path(str(prior))['audit'](x for p in logs for x in p)
    total=Counter()
    stops=Counter()
    modes=Counter()
    for lines in logs:
        r=summarize(lines)
        assert not r['invalid'],r['invalid']
        # The unmodified Test67 launcher is intentional.
        a=r['test69']['observer']
        assert a['included_requests']==a['observed_requests']
        total.update({k:v for k,v in a['totals'].items() if k!='us'})
        stops.update(a['stops'])
        for d in r['test69']['draft_markers']:
            if d['path']=='compact':
                assert d['equal']==d['check']
                modes['check' if d['check'] else 'fast']+=1
            else:
                assert d['path']=='fallback' and d['reason']=='disabled'
                modes['fallback']+=1
    assert sum(stops.values())==138 and set(stops)<=set(('none','solver'))
    assert total['tested'] and total['added'] and total['rejected']
    assert modes['check'] and modes['fast'] and modes['fallback']
    result.update(observation=dict(total),observer_exit=dict(stops),draft_markers=dict(modes))
    return result
if __name__=='__main__':print(json.dumps(audit(sys.stdin),sort_keys=True,indent=2))
