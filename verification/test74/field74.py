"""Single-slot Nano. Audit counters and match individual replay observations to server spans."""
from collections import Counter
import json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test73'))
import field73,series73,gpu73
from series73 import require, nums

COUNTS='direct capture replay ready busy r1 r2 r3 r4 d2h sync superseded'.split()
MODES={(1,0):'Fast',(0,0):'Base',(0,1):'Markers',(0,2):'Timing'}
def fields(body):
    pairs=re.findall(r'\b(\w+)=(\S+)',body)
    require(len(pairs)==len(dict(pairs)))
    return dict(pairs)
def unsigned(f,keys):
    row=nums(f,keys)
    require(min(row)>=0)
    return row

def evidence(lines):
    marks=[]
    spans=[]
    steps={}
    finished=set()
    excluded=set()
    mode=None
    seen=Counter()
    gpu=0
    other=0
    for raw in lines:
        s=field73.ANSI.sub('',raw)
        m=field73.TAG.search(s)
        if not m: continue
        tag=m[1]
        if tag in ('GPU62','GRAPH63R6','SAMPLE73'):
            gpu+=int(tag=='GPU62')
            require(mode==(0,2))
        if tag not in ('TEST74','COMPLETE63','OPTION63','REPLAY74','OTHER74','SPAN63R6','STEP72','END68','BLOCK68','PP68','VETO74'): continue
        f=fields(s[m.end():])
        if tag=='VETO74':raise ValueError('incompatible controls')
        if tag in ('BLOCK68','PP68') and f.get('pair',f.get('phase')) in ('1','2'):
            excluded.add(f['req'])
        if tag=='OPTION63' and f.get('key')=='Q4R_GPU62':
            require(nums(f,'matched inherited')==(1,0))
            seen[tag]+=1
        elif tag=='COMPLETE63':
            require(nums(f,'permitted timeline_override')==(1,0))
            seen[tag]+=1
        elif tag=='TEST74':
            require(mode is None and f['profile']=='Fast')
            mode=nums(f,'query metrics')
            require(mode in MODES and nums(f,'requested active base inherited_query inherited_metrics')==
                    (1,1,int(mode==(0,0)),0,0))
        elif tag=='END68':
            if nums(f,'cancelled truncated restores replay')==(0,0,0,0):finished.add(f['req'])
        elif tag=='STEP72':
            key=(f['req'],f['round'])
            require(key not in steps)
            if f['mapped']=='1': steps[key]=unsigned(f,'width')[0]+1
        elif tag=='SPAN63R6':
            a,b,n=unsigned(f,'begin_us end_us rows')
            require(b>=a)
            spans.append((a,b,f['phase'],(f['req'],f['round']),n,f['status']))
        elif tag=='OTHER74':
            require(nums(f,'query metrics')==mode)
            total=unsigned(f,'graphs')[0]
            require(total>other)
            other=total
        elif tag=='REPLAY74':
            require(mode and nums(f,'query metrics')==mode)
            phase,n,t=unsigned(f,'phase rows tick_us')
            require(phase<=2 and 1<=n<=4)
            c=dict(zip(COUNTS,unsigned(f,' '.join(COUNTS))))
            require(sum(c['r'+str(i)] for i in range(1,5))==c['replay'])
            require(c['ready']+c['busy']==c['replay']*mode[0])
            require(c['d2h']+c['sync']+c['superseded']==c['replay']-int(phase==2))
            prev=marks[-1][3] if marks else Counter()
            require(all(c[k]>=prev[k] for k in COUNTS))
            require(not marks or t>=marks[-1][2])
            name=COUNTS[phase]
            require(c[name]>prev[name] and (c[name]<=3 or c[name]%64==0))
            if phase==2: require(c['r'+str(n)]>prev['r'+str(n)])
            marks.append((phase,n,t,c))
    require(mode and seen==Counter(OPTION63=1,COMPLETE63=1))
    by=Counter()
    # The log records sparse cumulative snapshots. Attribute only the one
    # event that produced a snapshot. Never allocate its entire delta.
    active=[]
    spans.sort()
    j=0
    for phase,n,t,_ in marks:
        if phase!=2:continue
        while j<len(spans) and spans[j][0]<=t:
            active.append(spans[j])
            j+=1
        active=[w for w in active if w[1]>=t]
        if len(active)!=1:
            by['ambiguous' if active else 'outside']+=1
            continue
        _,_,kind,key,rows,status=active[0]
        if key[0] in excluded or key[1]=='0' or kind!='target' or status!='0' or key[0] not in finished or rows!=n or steps.get(key)!=n:
            by['unconfirmed']+=1
            continue
        by['target']+=1
    return dict(profile=MODES[mode],snapshots=len(marks),observed_minimum=marks[-1][3] if marks else {},
                attributed_snapshots=dict(by),other_minimum=other,readbacks_logged=gpu,
                timing_sample_observed=bool(gpu),marker_execution_verified=False)

def audit(lines):
    lines=list(lines)
    host=field73.summarize(lines)
    try:
        ev=evidence(lines)
        require(host['status']!='INVALID')
        ok=host['status']=='OBSERVED' and host['build_verified'] and ev['attributed_snapshots'].get('target',0)>0
        if ev['profile']=='Timing':
            trace=gpu73.audit(lines)
            require(trace['status']!='INVALID')
            ev['marker_execution_verified']=trace['status']=='OBSERVED'
            if not ev['marker_execution_verified']:ok=False
        return dict(status='OBSERVED' if ok else 'INCOMPLETE',host=host['status'],groups=host['groups'],**ev,
                    quality_and_speed_proven=False)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return dict(status='INVALID',quality_and_speed_proven=False)

def run(lines):
    lines=list(lines)
    ev=audit(lines)
    require(ev['status']=='OBSERVED')
    info=series73.parse(lines)
    require(info['label']=='Fast')
    info['label']=ev['profile']
    return info

def compare(runs):
    require(len(runs)>=6 and len(runs)%2==0)
    require(len({x['fingerprint'] for x in runs})==len(runs))
    labels={x['label'] for x in runs}
    cases={frozenset(('Base','Fast')):('Base','Fast','query'),
           frozenset(('Base','Markers')):('Base','Markers','instrumentation'),
           frozenset(('Markers','Timing')):('Markers','Timing','readback_and_logging')}
    baseline,variant,contrast=cases[frozenset(labels)]
    first=runs[0]
    for x in runs:
        require(all(x[k]==first[k] for k in ('geometry','settings','observers','calibrations')))
        require([r[2] for r in x['rows']]==[r[2] for r in first['rows']])
    a,b=[],[]
    for i in range(0,len(runs),2):
        x,y=runs[i:i+2]
        require(x['label']!=y['label'] and (x['label']==first['label'])==(i//2%2==0))
        if x['label']!=baseline:x,y=y,x
        a.append(series73.metrics(x['rows']))
        b.append(series73.metrics(y['rows']))
    deltas={}
    for k in a[0]:
        obj=series73.measurement([x[k] for x in a],[x[k] for x in b])
        obj['baseline']=obj.pop('fast')
        deltas[k]=obj
    return dict(contrast=contrast,baseline=baseline,alternative=variant,pairs=len(a),observations=deltas,
                same_tokens_verified=False,quality_and_speed_proven=False)

if __name__=='__main__':
    try:
        files=sys.argv[1:]
        if not files:sys.exit('Usage: python field74.py LOG [LOG ...]')
        def load(p):
            with Path(p).open(encoding='utf-8-sig',errors='replace') as f:
                return audit(f) if len(files)==1 else run(f)
        out=load(files[0]) if len(files)==1 else compare([load(p) for p in files])
    except (KeyError,TypeError,ArithmeticError,OSError,ValueError):
        sys.exit('Incomplete, invalid or incomparable logs')
    print(json.dumps(out,indent=2,sort_keys=True,allow_nan=False))
    sys.exit(0 if out.get('status','OBSERVED')=='OBSERVED' else 1)
