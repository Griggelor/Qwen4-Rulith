"""Reconcile synthetic Test72 probe stdout with the preceding 15-process matrix."""
import json,re,runpy,sys
from collections import Counter,defaultdict
from pathlib import Path
from field72 import parse,ROUTES
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test71'))
previous=runpy.run_path(str(here.parent/'test71/field_fixture.py'))['audit']

def audit(lines):
    lines=list(lines)
    old=previous(lines)
    jobs=[]
    totals=Counter()
    byroute=defaultdict(Counter)
    for line in lines:
        if 'Q4R_LOAD72 options=' in line:
            assert 'Q4R_LOAD72 options=1 mode=none env=0' in line
            jobs.append(defaultdict(list))
        m=re.search(r'Q4R_(STEP72|COPY72|MTP72|MTP72_ARM|COPY72_ARM|TRACK71|END68) (.+)',line)
        if not m: continue
        tag,body=m.groups()
        items=re.findall(r'\b(\w+)=(\S+)',body)
        f=dict(items)
        assert len(items)==len(f)
        row=parse(tag,f)
        jobs[-1][tag].append((int(f['req']),row))
    assert len(jobs)==old['processes']
    for j in jobs:
        ends=dict(j['END68'])
        assert len(ends)==len(j['END68'])
        maps=defaultdict(Counter)
        seen=set()
        for req,x in j['STEP72']:
            key=req,x['round']
            assert req in ends and key not in seen and x['mapped']
            seen.add(key)
            route=ROUTES[x['route']]
            maps[req,route,x['width']].update(rounds=1,target_us=x['target_us'],us=x['us'],**{'n'+str(x['keep']):1})
            byroute[route].update(rounds=1,offered=x['width'],accepted=x['keep'])
        for req,z in j['TRACK71']:
            b=maps.pop((req,z['route'],z['width']))
            assert b['us']==sum(z[k+'_us'] for k in ('pre','target','post'))
            assert all(b[k]==z[k] for k in ('rounds','target_us','n0','n1','n2','n3','n4','n5'))
        assert not maps
        ids={r for r,z in j['COPY72']}
        assert ids=={r for r,z in j['MTP72']}<=set(ends) and len(ids)==len(j['COPY72'])==len(j['MTP72'])
        for tag in ('COPY72','MTP72'):
            for req,z in j[tag]:
                totals[tag+'_reports']+=1
                totals.update({tag+'_'+key:value for key,value in z.items()})
                if tag=='COPY72':
                    assert z['weak']==sum(a['rounds'] for rid,a in j['COPY72_ARM'] if req==rid)+sum(z[k] for k in ('mtp','mixed','invalid'))
            for req,z in j[tag+'_ARM']:
                assert req in ids
                totals[tag+'_observations']+=z['rounds']
    assert sum(z['rounds'] for z in byroute.values())==old['totals']['rounds']
    return dict(cpu_only=True,prior=old,load_none=len(jobs),verified_by_route=dict(byroute),counters=dict(totals))
if __name__=='__main__':print(json.dumps(audit(sys.stdin),sort_keys=True,indent=2))
