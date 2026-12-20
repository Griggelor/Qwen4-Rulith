"""One single-slot process at a time. Never export free text, token IDs, paths or filenames."""
from pathlib import Path
from collections import Counter
import importlib.util, json, re, sys

path=Path(__file__).resolve().parents[1]/'analysis38/evidence38.py'
spec=importlib.util.spec_from_file_location('legacy38',path)
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
REASONS='disabled no_completion replay config cache text slot resident no_append prefix inactive band sampled cap truncated consumed'.split()
GRAPH=set('disabled no_active other_slot_active compatible ubatch outputs samplers sampler_data sampler_output nextn_layer mtp_share embedding_layer graph_flags'.split())
MARK=re.compile(r'\bQ4R_(MUSE39_LIMIT|MUSE39_LEARN|MUSE_CHAT39|NANO39|NANO38|PREFILL39|GRAPH_REUSE39|MUSE_STORE39|REQUEST)\b')
# Emit only known classes. A timeline may include paths, optional tensor
# names and fused chain labels. Never echo the original key or arbitrary text.
OP=re.compile(r'GPU_TIMELINE:\s+([A-Z_0-9]+)(?::[^@ ]+)?@(\d{1,12})/(-?\d{1,12}).{0,800}?\s+(\d{1,9}) x\s+(-?[\d.]{1,18}) us\s+-?[\d.]+ us each\s+-?[\d.]+%')
def operation(name,m,k):
    if name=='MUL_MAT' and (m,k) in ((19968,6656),(6656,19968)): return 'muse_ffn'
    if name=='MUL_MAT_ID' and (m,k) in ((768,4096),(4096,768)): return 'nano_expert'
    return name if name in ('MUL_MAT','MUL_MAT_ID','FLASH_ATTN_EXT','GATED_DELTA_NET','GET_ROWS','SET_ROWS','SOFT_MAX','ROPE') else 'other'

def ratio(t,ms):
    return round(1000*t/ms,3) if ms>0 else None

def summary(requests):
    pp=sum(q['pp'] for q in requests)
    cached=sum(q['cached'] for q in requests)
    ms=sum(q['pp_ms'] for q in requests)
    return dict(n=len(requests),new_tokens=pp,cached=cached,pp_ms=round(ms,3),
                new_tps=ratio(pp,ms),decode_tps=ratio(sum(q['gen']-1 for q in requests),sum(q['gen_ms'] for q in requests)))

def analyze(lines):
    bad=0
    trace=False
    config=[]
    active=[]
    widths=[]
    learn=[]
    graph=Counter()
    pending=[]
    admissions=[]
    ready=[]
    timelines=[]
    scope=None
    points=[]
    intervals=[]
    def stream():
        nonlocal bad,trace,pending,scope,points
        for line in lines:
            m=re.match(r'^(\d{1,6})\.(\d{2})\.(\d{3})\.(\d{3}) .*?llama_server: listening on ',line)
            if m:
                a,b,c,d=map(int,m.groups())
                ready.append(round(60*a+b+c/1e3+d/1e6,6))
            if 'GPU_TIMELINE:' in line:
                trace=True
                m=OP.search(line)
                if m and scope is not None:
                    try:
                        name=operation(m[1],int(m[2]),int(m[3]))
                        bucket=scope['by_class'].setdefault(name,dict(calls=0,us=0.0))
                        bucket['calls']+=int(m[4])
                        bucket['us']=round(bucket['us']+float(m[5]),2)
                    except (ValueError,OverflowError): bad+=1
                elif not m:
                    scope=None
                m=re.search(r'GPU_TIMELINE: \[(\d{1,9}) rows\] (\d{1,9}) graphs, a graph: span (\d{1,14}) us, dispatches (\d{1,9}), their sum (-?\d{1,14}) us',line)
                if m:
                    r,n,span,dispatches,total=map(int,m.groups())
                    scope=dict(rows=r,n=n,span_us=span,dispatches=dispatches,sum_us=total,by_class={})
                    timelines.append(scope)
            m=re.search(r'prompt processing, n_tokens =\s*(\d{1,10}), progress = [\d.]+, t =\s*(\d{1,9}\.\d+) s /',line)
            if m:
                points.append((int(m[1]),float(m[2])))
            m=MARK.search(line)
            if m:
                name=m[1]
                rest=line[m.end():]
                data=dict(base.PAIR.findall(rest))
                def row(fieldlist): return base.fields(data,fieldlist)
                try:
                    if name=='REQUEST':
                        admissions.append(pending)
                        # Consecutive progress differences only. The first
                        # cumulative reading can count still outstanding work.
                        windows=[]
                        for (a,t),(b,u) in zip(points,points[1:]):
                            if b>a and u>t:
                                windows.append(dict(delta_tokens=b-a,delta_s=round(u-t,4)))
                        intervals.append(windows)
                        points=[]
                        pending=[]
                    elif name=='MUSE_CHAT39':
                        x=row('enabled sampled shadow')
                        if max(x.values())>1: raise ValueError
                        pending.append(dict(chat=x))
                    elif name=='NANO39' or (name=='NANO38' and 'reset' in data and 'reason' in data):
                        r=int(data['reason'])
                        if r>=65536: raise ValueError
                        stage='launch' if name=='NANO39' else 'reset'
                        if stage=='reset' and int(data['prior']) and r!=0: raise ValueError
                        pending.append(dict(stage=stage,mask=r,blocked=[k for i,k in enumerate(REASONS) if r&(1<<i)]))
                    elif name=='MUSE39_LIMIT':
                        x=row('raw_runtime runtime sync runtime_updated raw_table table adaptive chosen')
                        if max(x[k] for k in ('sync','runtime_updated','adaptive'))>1: raise ValueError
                        for k in ('runtime','table'):
                            if x[k]!=x['raw_'+k] and not (x['sync'] and x['raw_'+k]==3 and x[k]==4 and
                                    (k!='runtime' or not x['runtime_updated'])): raise ValueError
                        if x['chosen']>min(x['runtime'],x['table'],7 if x['adaptive'] else 15): raise ValueError
                        widths.append(x)
                    elif name=='MUSE39_LEARN':
                        x=row('chosen offered yield us samples')
                        if not (1<=x['offered']<=x['chosen']<=7 and 1<=x['yield']<=x['offered']+1 and x['samples']<=24):
                            raise ValueError
                        learn.append(x)
                    elif name=='GRAPH_REUSE39':
                        trace=True
                        g=re.search(r'\bfamily=(muse|dflash|nano)\b',rest)
                        why=re.search(r'\breason=(\S+)',rest)
                        x=row('draft rows outputs reused')
                        if not g or not why or max(x['draft'],x['reused'])>1: raise ValueError
                        reason=why[1] if why[1] in GRAPH else 'input'
                        if (reason=='compatible')!=bool(x['reused']): raise ValueError
                        graph[(g[1],x['draft'],x['rows'],reason)]+=1
                    elif name=='PREFILL39':
                        x=row('nano muse mmb_requested mmb_added trace_requested')
                        if sum((x['nano'],x['muse']))!=1 or max(x.values())>1: raise ValueError
                        if x['mmb_added'] and not (x['nano'] and x['mmb_requested']): raise ValueError
                        trace |= bool(x['trace_requested'] or 'trace_env=1' in rest)
                        config.append(x)
                    elif name=='MUSE_STORE39':
                        x=row('active rows')
                        if x['active']!=1 or x['rows']<1: raise ValueError
                        active.append(x['rows'])
                except (KeyError,ValueError): bad+=1
            yield line
    s=base.analyze(stream())
    req=s['requests']
    s['malformed']+=bad+int(len(admissions)!=len(req) or len(ready)>1 or len(config)>1)
    s['incomplete']|=bool(pending or points)
    for tl in timelines:
        calls=sum(x['calls'] for x in tl['by_class'].values())
        micros=sum(x['us'] for x in tl['by_class'].values())
        tl['balanced']=bool(tl['n']>0 and tl['sum_us']>0 and calls==tl['dispatches'] and
                abs(micros-tl['sum_us'])<=1+.06*calls)
    for q,events,w in zip(req,admissions,intervals):
        q['progress39']=w
        q['events39']=events
        q['muse_chat_verified39']=bool(q['muse_draft_observed'] and q['chat_draft_observed'] and
                any(e.get('chat',{}).get('enabled') and not e['chat']['shadow'] for e in events))
    s['exclude_timing39']=bool(s['exclude_timing38'] or trace or s['malformed'] or s['incomplete'])
    if s['malformed'] or s['incomplete']:
        for q in req: q['muse_chat_verified39']=False
    s['observations39']=dict(ready_from_process_s=ready,config=config,store_rows=active,
            cold=summary([q for q in req if not q['cached']]),warm=summary([q for q in req if q['cached']]),
            limits=widths,learning=learn,diagnostic_trace=trace,timelines=timelines,
            graph_samples=[dict(family=f,draft=d,rows=r,reason=w,n=v) for (f,d,r,w),v in sorted(graph.items())])
    return s

if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('Pass one single-slot process log')
    try:
        with Path(sys.argv[1]).open(encoding='utf-8',errors='replace') as f:
            print(json.dumps(analyze(f),indent=2))
    except OSError: raise SystemExit('Log unreadable')
