"""One local, numeric-only report per Test64 server process. Never emit raw text."""
import json,re,sys
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test63/metrics'))
import analyze, r6_trace, vision_r6, vision_r4
from analyze import number

def check(ok):
    if not ok: raise ValueError('inconsistent numeric telemetry')

def report(lines):
    logs=[s for s in lines if 'Q4R_' in s or 'general.architecture' in s]
    # Only the checked-in native pin can identify this build. A mixed process
    # or missing final response may still supply a partial failure diagnosis.
    build_file=Path(__file__).with_name('server.json')
    audit={'status':'INCOMPLETE'}
    if build_file.exists():
        expected=json.loads(build_file.read_bytes())['commit']
        try:
            a=analyze.summarize(logs,expected)
            check(a['model']=='Nano' and a['variant']=='Complete' and a['observed'].get('test63_enabled')==1)
            audit={k:a[k] for k in ('rates','round63_accounting','all_rounds63','issues_seen','observed','status')}
            audit['workloads']=[]
            for item in a['requests']:
                audit['workloads'].append({k:item[k] for k in ('pp','cached','pp_ms','gen','gen_ms','pp_tps','tg_tps','image_rows','clean_end','p6_case')})
            samples=a['memory_samples_mib']
            audit['low_water_mib']={k:min((e[k] for e in samples if e[k] is not None),default=None) for k in
                ('host_free_mib','commit_free_mib','hip_free_mib')}
            audit['low_water_mib']['local']=min((e['local_budget_mib']-e['local_used_mib'] for e in samples
                if e['local_budget_mib'] is not None and e['local_used_mib'] is not None),default=None)
        except (ValueError,TypeError,KeyError,OverflowError,IndexError):
            audit={'status':'INCOMPLETE'}
    plans=Counter()
    for line in logs:
        m=re.search(r'\bQ4R_GATHER63\s+(.*)',line)
        if not m: continue
        d=dict(re.findall(r'\b(\w+)=([^\s]+)',m[1]))
        if 'materialized' not in d: continue
        asked,eligible,supported,materialized=(number(d,k,True) for k in ('requested','eligible','supported','materialized'))
        check(max(asked,eligible,supported,materialized)<=1 and supported+materialized==1)
        reason='direct' if supported else 'off_or_veto' if not asked else 'geometry' if not eligible else 'backend'
        check(d['reason']==reason)
        plans[reason]+=1
    inputs,limits,bank,totals,errors={},{},{},{},{}
    cancel=set()
    spans=defaultdict(list)
    pp=defaultdict(list)
    blocks=defaultdict(Counter)
    routes=defaultdict(Counter)
    rounds={}
    images=defaultdict(Counter)
    pending=set()
    seen=set()
    discarded=Counter()
    for line in logs:
        m=re.search(r'\bQ4R_(INPUT64|LIMIT64|END64|BANK64|IMAGE64|CANCEL64|ERROR64|BLOCK64|SPAN63R6|ROUND63)\s+(.*)',line)
        if not m: continue
        tag,body=m.groups()
        pairs=re.findall(r'\b(\w+)=([^\s]+)',body)
        d=dict(pairs)
        check(len(d)==len(pairs))
        def num(k): return number(d,k,True)
        def take(keys): return {k:num(k) for k in keys.split()}
        req=num('req')
        if tag=='INPUT64':
            check(req not in inputs)
            inputs[req]=take('body_bytes messages max_string tool_results tool_bytes rendered_bytes files entries tokenize_us')
        elif tag=='LIMIT64':
            check(req not in limits and num('text')+num('media')==num('entries') and num('split')<=1)
            limits[req]=take('entries text media task_tokens capacity split ubatch')
        elif tag=='ERROR64':
            check(num('context')<=1)
            errors[req]='context' if num('context') else 'other_error'
        elif tag=='CANCEL64':
            cancel.add(req)
        elif tag=='BANK64':
            check(req not in bank and num('top1')<=num('top4')<=num('matches')<=num('probes'))
            check(max(num('evicted'),num('repeat'),num('cycle'))<=num('probes'))
            bank[req]=take('probes matches top1 top4 evicted repeat cycle us')
        elif tag=='END64':
            check(req not in totals and max(num('cancelled'),num('truncated'))<=1)
            totals[req]=take('rounds guard_us clone_path_us skipped history_saved cancelled truncated')
            if num('cancelled'): cancel.add(req)
        elif tag=='IMAGE64':
            if d['event']=='reenter':
                check(req in pending and req not in seen)
                pending.remove(req)
                seen.add(req)
                images[req]['reentries']+=1
                continue
            check(d['event']=='batch' and num('chunks')>0)
            gpu,ok,rescued,waiting=map(num,('gpu','ok','rescued','pending'))
            check(max(gpu,ok,rescued,waiting)<=1 and waiting<=rescued<=min(ok,gpu))
            check(req not in pending and num('idx')>=0)
            if waiting:
                check(req not in seen)
                pending.add(req)
            if images[req]['reentries'] and not images[req]['returned']:
                check(gpu)
                images[req]['returned']=1
                images[req]['return_ok']=int(ok and not rescued)
            images[req].update(batches=1,chunks=num('chunks'),total_us=num('total_us'),
                               gpu_success=gpu*ok-rescued,rescues=rescued,cpu_direct=(1-gpu)*ok,failed=1-ok)
        elif tag=='SPAN63R6':
            a,b=num('begin_us'),num('end_us')
            check(a<=b and d['phase'] in ('target','carry','draft','verify'))
            entry=(d['phase'],a,b,num('rows'),num('status'))
            if num('round'): spans[req,num('round')].append(entry)
            else: pp[req].append(entry)
        elif tag=='BLOCK64':
            rows,start,last=num('rows'),num('start'),num('last')
            a,b,c=num('guard_begin'),num('guard_end'),num('end')
            check(a<=b<=c and rows>0 and last+1==start+rows)
            windows=pp.pop(req,[])
            if (len(windows)!=2 or [x[0] for x in windows]!=['target','carry'] or
                any(x[3]!=rows or x[4] for x in windows) or
                not windows[0][2]<=a<=b<=windows[1][1]<=windows[1][2]<=c):
                discarded['incomplete_blocks']+=1
                continue
            (_,t,u,_,_),(_,v,w,_,_)=windows
            blocks[start//32768,rows].update(count=1,positions=rows,target_us=u-t,guard_us=b-a,carry_us=w-v,wall_us=c-t)
        elif tag=='ROUND63':
            key=req,num('round')
            check(key not in rounds and key[1]>0 and num('source')<=2 and num('replay')<=1)
            check(num('accepted')<=num('offered')<=32)
            rounds[key]=take('source offered accepted following rows replay')
    check(inputs or limits or images or blocks or totals or bank)
    requests=[]
    for req in sorted(inputs.keys()|limits.keys()|images.keys()|totals.keys()|bank.keys()|errors.keys()|cancel):
        entry=dict(before=inputs.get(req),effective=limits.get(req),host=totals.get(req),shadow=bank.get(req),
                   projection=dict(images[req]),outcome=errors.get(req,'cancelled' if req in cancel else
                    'end_observed' if req in totals else 'unknown'))
        if req in limits:
            x=limits[req]
            entry['excess']=max(0,x['task_tokens']+x['split']-x['capacity'])
            if req in inputs: entry['entry_delta']=x['entries']-inputs[req]['entries']
        requests.append(entry)
    incomplete={req for req,e in totals.items() if e['rounds']!=sum(1 for k in rounds if k[0]==req)}
    for (req,idx),r in rounds.items():
        w=r['offered']
        seq=spans.pop((req,idx),[])
        if (req in incomplete or req in errors or req in cancel or req not in totals or totals[req]['truncated'] or idx>totals[req]['rounds']
            or r['source']!=1 or r['replay'] or not 1<=w<=3 or r['rows']!=w+1 or r['following']!=r['accepted']+1
            or [e[0] for e in seq]!=['draft','target','carry','verify']
            or any(t[4] or t[3]!=w+(t[0]!='draft') for t in seq)
            or any(a[2]>b[1] for a,b in zip(seq,seq[1:]))):
            discarded['incomplete_or_excluded_rounds']+=1
            continue
        z=routes[w]
        z.update(rounds=1,following=r['following'],accepted=r['accepted'],window_us=seq[-1][2]-seq[0][1])
        for phase,a,b,_,_ in seq: z[phase+'_us']+=b-a
        for k in range(1,w+1):
            z['reached_'+str(k)]+=r['accepted']>=k-1
            z['hit_'+str(k)]+=r['accepted']>=k
    discarded.update(unpaired_rounds=len(spans),unpaired_prefill=sum(map(len,pp.values())))
    try: vision=vision_r6.audit(logs)
    except (ValueError,TypeError,KeyError,OverflowError,IndexError):
        vision={'gpu_sequence':'NOT_CONFIRMED','quality':'NOT_RUN'}
    try:
        trace=r6_trace.summarize(logs)
        hot=sorted(trace['products'],key=lambda x:-x['raw_us'])[:15]
        gpu=dict(phase_totals=trace['phases'],products=hot,discarded=trace['discarded'],width=trace['width'])
        hist=defaultdict(Counter)
        for e in trace['experts']:
            hist[e['phase'],e['rows']].update({k:v for k,v in e.items() if k not in ('ordinal','phase','rows')})
        gpu['experts']=[dict(phase=p,rows=n,**d) for (p,n),d in sorted(hist.items())]
    except (ValueError,TypeError,KeyError,OverflowError,IndexError): gpu={'status':'BLOCKED'}
    return dict(status='OBSERVATIONS_ONLY',server=audit,gather_plans=plans,requests=requests,vision=vision,dispatch=vision_r4.summary(logs)['dispatch'],
                blocks=[dict(start_band=b*32768,rows=n,**d) for (b,n),d in sorted(blocks.items())],
                mtp=[dict(width=w,**d) for w,d in sorted(routes.items())],discarded=discarded,gpu=gpu)

if __name__=='__main__':
    try:
        check(len(sys.argv)==2)
        with open(sys.argv[1],encoding='utf-8-sig',errors='replace') as f:
            print(json.dumps(report(f),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,OverflowError,TypeError,IndexError):
        sys.exit('BLOCKED: missing or inconsistent Test64 telemetry')
