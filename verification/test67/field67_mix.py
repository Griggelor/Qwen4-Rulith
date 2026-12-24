"""One private Test67 trace. Keep Test66 checks, partition MTP-led rounds by actual origin."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test66'))
import field66
from field66 import check, numbers, uint, unique

MARK=re.compile(r'(?<![=\w])Q4R_(CHAIN67|MIX67|ROUND63|ADMIT66)\s+(.*)')
FLAGS='enabled shadow adaptive recycle rejected'
TOTAL='mixed prefix prefix_kept reached tail kept recycled rejected_offers'
MORE=('probes1 probes2 hits1 hits2 declines shortened direct_declines confirmed rejects '
      'collisions evicted layout_probes layout_hits repeats cycles')
SOURCES={1:'suffix',2:'confirmed',3:'rejected'}


def summarize(lines):
    chains={}
    reports={}
    admitted={}
    rounds={}
    def read():
        for line in lines:
            yield line
            match=MARK.search(line)
            if not match:
                continue
            tag,body=match.groups()
            parts=re.findall(r'\b(\w+)=(\S+)',body)
            d=dict(parts)
            check(len(d)==len(parts))
            req=uint(d['req'])
            if tag=='MIX67':
                v=numbers(d,' '.join([FLAGS,TOTAL,MORE,'after']))
                check(max(v[k] for k in FLAGS.split())<=1 and v['after']<=2)
                check(v['hits1']<=v['probes1'] and v['hits2']<=v['probes2'])
                check(v['layout_hits']<=v['layout_probes']<=v['repeats']+v['cycles'])
                check(not v['shadow'] or not (v['mixed'] or v['direct_declines']))
                check(not v['rejected'] or v['recycle'])
                check(v['recycle'] or not (v['confirmed'] or v['recycled'] or v['evicted'] or v['collisions']))
                check(v['rejected'] or not (v['rejects'] or v['rejected_offers']))
                check(v['adaptive'] or not (v['declines'] or v['shortened'] or v['direct_declines']))
                check(v['after']!=1 or not v['probes2'])
                check(v['after']!=2 or not v['probes1'])
                unique(reports,req,v)
            elif tag=='ADMIT66':
                unique(admitted,req,numbers(d,'dict shadow media sampled seeded'))
            else:
                key=(req,uint(d['round']))
                if tag=='CHAIN67':
                    unique(chains,key,numbers(d,'requested prefix tail kept origin match through_us'))
                else:
                    unique(rounds,key,numbers(d,'source offered accepted following'))

    base=field66.summarize(read())
    check(reports and reports.keys()<=admitted.keys() and chains.keys()<=rounds.keys())
    size=defaultdict(Counter)
    truth=defaultdict(Counter)
    total=Counter()
    for key,r in rounds.items():
        req=key[0]
        if key in chains:
            check(req in reports and r['source']==1)
            row=chains[key]
            p,t,a,o=(row[k] for k in ('prefix','tail','kept','origin'))
            check(p in (1,2) and t in (1,2) and r['offered']==p+t<=row['requested']<=3)
            check(r['accepted']==a and reports[req]['after'] in (0,p))
            check(o in SOURCES and 4<=row['match']<=32 and (o==1 or (t==1 and row['match']==8)))
            prefix_kept=min(p,a)
            reached=int(a>=p)
            kept=max(0,a-p)
            truth[req].update(mixed=1,prefix=p,prefix_kept=prefix_kept,reached=reached,
                              tail=t,kept=kept,recycled=int(o==2),rejected_offers=int(o==3))
            truth[req]['after'+str(p)]+=1
            shape=('mixed_'+SOURCES[o],p,t)
            size[shape].update(prefix_kept=prefix_kept,tail_kept=kept,tail_reached=reached,
                               draft_to_accept_us=row['through_us'])
        else:
            shape=(('target','mtp','direct')[r['source']],r['offered'] if r['source']==1 else 0,
                   r['offered'] if r['source']==2 else 0)
        size[shape].update(rounds=1,offered=r['offered'],accepted=r['accepted'],following=r['following'])
    for req,v in reports.items():
        a=admitted[req]
        check(a['dict'] and a['sampled'] and not a['seeded'] and a['shadow']<=v['shadow'])
        check(all(truth[req][k]==v[k] for k in TOTAL.split()))
        check(all(truth[req]['after'+i]<=v['hits'+i] for i in ('1','2')))
        check(v['declines']+v['mixed']<=v['hits1']+v['hits2'])
        total.update({k:v[k] for k in (MORE+' '+TOTAL).split()})
        total.update(requests=1,observers=v['shadow'],adaptive_requests=v['adaptive'])
    base['mix67']=dict(counters=dict(total),shapes=[
        dict(source=s,prefix=p,tail=t,**x) for (s,p,t),x in sorted(size.items())])
    return base


if __name__=='__main__':
    try:
        check(len(sys.argv)==2)
        with open(sys.argv[1],encoding='utf-8-sig',errors='replace') as f:
            print(json.dumps(summarize(f),indent=2,allow_nan=False))
    except (ValueError, KeyError, OSError, OverflowError):
        sys.exit('BLOCKED: missing, inconsistent, truncated, cancelled or replayed telemetry')
