"""Aggregate Test45 numeric markers only. Use one raw server log per profile."""
import collections
import json
from pathlib import Path
import re
import sys

sources=('AR','MTP','DFlash2','exact','lexicon','phrase','skipgram','counter','consensus')
bands=('1-512','513-2048','2049-8192','8193-32768','32769-131072','131073+')
marker=re.compile(r'\bQ4R_(SEARCH|ROUTE|DISTANCE)45\s+((?:[a-z]+=[0-9]+(?:\s+|$))+)')

def summarize(lines):
    lookup=collections.Counter()
    groups=collections.defaultdict(collections.Counter)
    distance=collections.defaultdict(collections.Counter)
    requests=0
    for line in lines:
        m=marker.search(line)
        if not m: continue
        kind,data=m.groups()
        row={key:int(n) for key,n in re.findall(r'([a-z]+)=([0-9]+)',data)}
        if kind=='SEARCH':
            if not {'calls','us','skipped','skip','counter','consensus','restores'}<=row.keys():
                raise ValueError('incomplete search record')
            lookup.update(row)
            requests+=1
            continue
        if not 0<=row['kept']<=row['offered'] or not row['rounds'] or row['us']<=0:
            raise ValueError('invalid round totals')
        if kind=='DISTANCE':
            distance[bands[row.pop('bin')]].update(row)
        else:
            source,width=row.pop('source'),row.pop('requested')
            if not (0<=source<len(sources) and 0<=width<=7 and ((source==0)==(width==0))
                    and row['offered']<=width*row['rounds'] and row['emitted']>=row['rounds']):
                raise ValueError('invalid width or output total')
            groups[(source,width)].update(row)
    if not groups: raise ValueError('no completed Test45 rounds')
    total=sum(groups.values(),collections.Counter())
    def measure(v):
        info=dict(v)
        info['accepted_fraction']=v['kept']/v['offered'] if v['offered'] else None
        info['round_share']=v['rounds']/total['rounds']
        if v['emitted']: info['us_per_output_token']=v['us']/v['emitted']
        return info
    return dict(search_reports=requests,search=dict(lookup),measured_cycles=measure(total),
        by_source_width=[dict(source=sources[i],width=w,**measure(v)) for (i,w),v in sorted(groups.items())],
        exact_copy_distance={k:measure(distance[k]) for k in bands if k in distance})

if __name__=='__main__':
    with Path(sys.argv[1]).open(encoding='utf-8',errors='replace') as f:
        print(json.dumps(summarize(f),indent=2))
