"""Reconcile the Windows fixture log, preserving the Test72 matrix intact."""
from collections import Counter,defaultdict
from pathlib import Path
import json,re,sys
from replay_cost import replay
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test72'))
from field_fixture import audit as previous

def split(lines):
    jobs=[]
    for line in lines:
        if 'Q4R_LOAD72 options=' in line:
            assert 'Q4R_LOAD72 options=1 mode=none env=0' in line
            jobs.append(defaultdict(list))
        m=re.search(r'Q4R_(STEP72|COPY72|MTP72|COPY73|MTP73|MTP72_ARM|COPY72_ARM|END68) (.+)',line)
        if not m:continue
        tag,body=m.groups()
        items=re.findall(r'\b(\w+)=(\S+)',body)
        row={k:int(v) for k,v in items}
        assert len(row)==len(items)
        jobs[-1][tag].append(row)
    return jobs

def validate(jobs):
    total=Counter()
    for j in jobs:
        def unique(tag):
            m={z['req']:z for z in j[tag]}
            assert len(m)==len(j[tag])
            return m
        end=unique('END68')
        a,b,c,d=map(unique,('COPY72','MTP72','COPY73','MTP73'))
        assert a.keys()==b.keys()==d.keys() and set(a)<=set(end)
        assert set(c)=={i for i in a if a[i]['enabled']}
        for i,x in c.items():
            assert min(x.values())>=0
            assert x['eligible']==x['w2']+x['w3']+x['w5']>=x['probes']+x['ready']
            assert x['changed']<=x['ready'] and x['changed']+x['probes']<=a[i]['changed']
            for w in (2,3,5):
                assert x['w'+str(w)]==sum(t['rounds'] for t in j['COPY72_ARM'] if t['req']==i and t['width']==w)
        for i,x in d.items():
            assert min(x.values())>=0 and x['enabled']==b[i]['enabled']
            assert b[i]['sparse']>=x['pairs']>=x['proposed']==x['selected']+x['overridden']
            assert x['pure']<=x['selected'] and x['pure72']<=x['selected72']
            assert x['selected72']+x['overridden72']==b[i]['changed']
        for tag in ('COPY73','MTP73'):
            total[tag+'_reports']+=len(j[tag])
            for x in j[tag]:
                total.update({tag+'_'+key:v for key,v in x.items() if key!='req'})
    return dict(total)

def audit(log):
    assert log.count('BEGIN73_COST')==log.count('END73_COST')==log.count('PASS73_COST')==1
    base,tail=log.split('BEGIN73_COST')
    tail,rest=tail.split('END73_COST')
    assert not split(rest.splitlines())
    matrix=base.splitlines()
    old=previous(matrix)
    main=split(matrix)
    assert len(main)==15 and old['prior']['totals']['requests']==161
    additional=split(tail.splitlines())
    extra,=additional
    counters=validate(additional)
    pure,weak=extra['END68']
    assert pure['req']!=weak['req'] and not any(r['cancelled'] or r['truncated'] for r in (pure,weak))
    request=[]
    for e in pure,weak:
        steps=[r for r in extra['STEP72'] if r['req']==e['req']]
        assert steps and all(r['mapped'] and 0<=r['keep']<=r['width'] and 0<=r['target_us']<=r['us'] for r in steps)
        assert len(set(r['round'] for r in steps))==len(steps)
        assert sum(r['width'] for r in steps)==e['draft']
        assert sum(r['keep'] for r in steps)==e['accepted']
        arms=[r for r in extra['MTP72_ARM'] if r['req']==e['req']]
        for arm in arms:
            parts=[r for r in steps if not r['route'] and r['width']==arm['width']]
            assert arm['rounds']==len(parts) and arm['steps']==sum(1+r['keep'] for r in parts)
            assert arm['us']==sum(r['us'] for r in parts)
        # Starting from the first output, each weak verification keeps one
        # token and adds a bonus. The final rows with budget 4 and 2 bypass
        # the five-token chooser, even if width 2 also occurs earlier.
        complete=steps
        if e==weak:
            assert len(steps)==44 and all(r['route']==1 and r['keep']==1 and r['match']==4 for r in steps)
            assert [r['width'] for r in steps[-2:]]==[4,2]
            assert [r['width'] for r in steps[:10]]==[5]*6+[2,3,2,3]
            complete=steps[:-2]
            proof=replay(complete)
            assert proof['regular']==counters['COPY73_ready']
            assert len(proof['changes'])==counters['COPY73_changed']
            assert len(proof['probes'])==counters['COPY73_probes']
            assert len(complete)==counters['COPY73_eligible']
        else:
            assert all(not r['route'] and not r['keep'] for r in steps)
        for arm in extra['COPY72_ARM']:
            if arm['req']!=e['req']: continue
            parts=[r for r in complete if r['route']==1 and r['width']==arm['width'] and 4<=r['match']<8]
            assert arm['rounds']==len(parts) and arm['kept']==sum(r['keep'] for r in parts)
            assert arm['us']==sum(r['us'] for r in parts)
            for i in range(1,6):assert arm['p'+str(i)]==sum(r['keep']>=i for r in parts)
        request.append(dict(rounds=len(steps),routes=dict(Counter(str(r['route'])+'/'+str(r['width']) for r in steps)),
                            pure_observations=sum(r['rounds'] for r in arms),draft=e['draft'],kept=e['accepted']))
    assert all(r['req'] in (pure['req'],weak['req']) for r in extra['STEP72'])
    assert 'PASS73_COST pure_req=%d weak_req=%d pure_observations=%d weak_observations=%d'%(
        pure['req'],weak['req'],request[0]['pure_observations'],counters['COPY73_eligible']) in tail
    return dict(cpu_only=True,prior_matrix=old,matrix73=validate(main),replay=proof,extra73=counters,tasks=request)

if __name__=='__main__':print(json.dumps(audit(sys.stdin.read()),indent=2,sort_keys=True))
