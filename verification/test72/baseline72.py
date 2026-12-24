"""Re-audit the private Test71 reference, emitting only aggregated counters.
No prediction of later path choices. Request totals ignore order, depth changes
and rejected trials, hence are only upper bounds on available observations.
"""
from pathlib import Path
import json,re,sys
from collections import Counter,defaultdict
import gpu72
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'analysis71'))
import session

def audit(lines):
    lines=list(lines)
    old=session.audit(lines)
    new=gpu72.audit(lines)
    assert not new['invalid'] and not new['build_verified'] and new['status']=='INCOMPLETE'
    assert new['calibrations']==old['calibration_replies']
    assert new['assigned']==sum(a['samples'] for a in old['gpu'].values())
    assert new['graph_records']==new['assigned']+sum(old['skipped'].values())
    groups={}
    for k,v in old['gpu'].items():
        merged=Counter()
        for key,b in new['groups_us'].items():
            if key.split('/')[1]==k:merged.update(b)
        assert v['samples']==merged['samples']
        for field in ('head','dense','moe'):
            assert round(100*merged[field]/merged['span'],2)==v['sampled_share_pct'][field]
        groups[k]=dict(graphs=v['samples'],raw_us={x:round(merged[x],2) for x in ('span','head','dense','moe','w1','w2')})
    mtp=defaultdict(Counter)
    weak={}
    for line in lines:
        if 'Q4R_ROUND68 req=' in line or 'Q4R_YIELD70 req=' in line:
            f=dict(re.findall(r'\b(\w+)=(\w+)',line))
            if f.get('route')=='mtp':mtp[f['req']][int(f['width'])]+=int(f['rounds'])
            elif 'weak' in f:weak[f['req']]=int(f['weak'])
    assert len(mtp)==len(weak)==new['eligible']
    return dict(reference='Test71 Fast',scope='diagnostic_including_calibration',test72_execution=False,
        replies=new['eligible'],calibrations=new['calibrations'],graphs=new['graph_records'],
        assigned=new['assigned'],skipped=new['skips'],phases=groups,
        requests_with_8_or_more_per_mtp_width=sum(min(a[i] for i in (1,2,3))>=8 for a in mtp.values()),
        requests_with_more_than_6_weak_full_offers=sum(n>6 for n in weak.values()),
        weak_offers=sum(weak.values()))
if __name__=='__main__':
    with open(sys.argv[1],encoding='utf-8-sig',errors='replace') as f: r=audit(f)
    print(json.dumps(r,sort_keys=True,indent=2))
