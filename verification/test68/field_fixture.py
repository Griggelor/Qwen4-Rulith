"""Audit synthetic probe job output. Input comprises only test counters, no model files."""
from collections import Counter
import json,re,sys
from field68 import summarize

def audit(lines):
    # The isolated shape probe uses the original Test67 launcher on a tiny CPU-only
    # GGUF. No RADEON67/TEST68 marker or HIP dispatch is expected in that process.
    batches=[]
    active=[]
    for line in lines:
        if 'Q4R_GATE68 split=' in line:
            if active: batches.append(active)
            active=[line]
        elif active and re.search(r'Q4R_(?:ADMIT66|DICT6[68]|MIX67|ROUND68|CHAIN67|END68|END55) ',line):
            active.append(line)
    if active: batches.append(active)
    assert len(batches)==12,len(batches)
    counts,classes,extra,outcomes=Counter(),Counter(),Counter(),Counter()
    for lines in batches:
        report=summarize(lines)
        assert not report['invalid'], report['invalid']
        assert not report['notices'].get('missing_end68') and not report['notices'].get('missing_end55')
        assert report['model_gates'][0]['offload']==0
        outcomes.update(report['dictionary']['outcomes'])
        counts.update(processes=1,requests=len(report['per_request'])+len(report['interrupted']))
        for v in report['per_request']:
            if v['group']=='text_cached':
                assert v['pp_tps'] is None and v['tg_tps']>0
                counts.update(fully_cached=1)
        for v in report['verified_rounds']:
            classes[v['route']]+=v['rounds']
        extra.update(report['dictionary']['consensus_subset'])
    assert counts['requests']==152 and counts['fully_cached']==9,counts
    assert classes['consensus']==2 and extra['offered']==extra['kept']==4,(classes,extra)
    assert outcomes==dict(accepted=138,fixed_seed=8,shadow=6),outcomes
    return dict(synthetic_only=True,outcomes=dict(outcomes),**counts,cost_coverage=dict(classes),consensus=dict(extra))
if __name__=='__main__':
    print(json.dumps(audit(sys.stdin),sort_keys=True,indent=2))
