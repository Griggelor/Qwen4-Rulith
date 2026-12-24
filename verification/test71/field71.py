"""Sanitized single-process analysis on top of Test70, with independent Test71 evidence."""
from collections import Counter,defaultdict
from pathlib import Path
import sys,json,re
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test70'))
import field70
require=field70.require
old=field70.field69.old
TAG=re.compile(r'(?<![=\w])Q4R_(TEST71|DIST71|COPY71|RANK71|PAIR71|TRACK71|DECODE71|COMPARE71|P171|P271|BITS71|SAMPLE71|GRAPH63R6|ROUND68|CHECK67|END68|JIT69)\s+(.*)')
ROUTES='mtp short long mixed consensus'
PATHS='direct_qkv queue pair_up pair_down'

def summarize(lines):
    cfg,rank,graphs,samples,ends={},{},{},{},{}
    copy,pairs,jit,phases,rounds={},{},{},{},{}
    decisions,checks,notes,errors=Counter(),Counter(),Counter(),Counter()
    costs={}
    closed,cancelled=set(),set()
    timeline=old.Timeline()
    def parse(tag,body):
        fields=re.findall(r'\b(\w+)=(\S+)',body)
        f=dict(fields)
        require(len(f)==len(fields))
        def pick(name,values):
            require(f[name] in values.split())
            return f[name]
        def num(key,limit=2**63-1):
            require(re.fullmatch(r'[0-9]{1,19}',f[key]) and int(f[key])<=limit)
            return int(f[key])
        def many(keys,limit=2**63-1):return {k:num(k,limit) for k in keys.split()}
        def flag(k):return num(k,1)
        if tag=='TEST71':
            require(not cfg)
            cfg.update(profile=pick('profile','Fast Base Control Check Parallel Shadow Shortlist Prefill'),
                       **many('requested base active p1 p2 decode copy rank pair track',1))
            require(not (cfg['active'] and cfg['base']))
        elif tag=='DIST71':
            key=pick('owner','other strix retune'),pick('path','compact raw fallback')
            t=many('rows fetch_us select_us sample_us late_us')
            require(t['rows'] and (key not in costs or all(costs[key][k]<=v for k,v in t.items())))
            costs[key]=t
        elif tag=='RANK71':
            isa=pick('impl','sse2 avx2')
            require(not rank and num('count')==262144 and num('block')==(16 if isa=='sse2' else 32))
            rank.update(impl=isa,**many('block count'))
        elif tag in ('P171','P271','DECODE71'):
            n=num('rows',4096)
            require(flag('enqueue'))
            check=flag('check')
            info={}
            if tag=='P271':
                route='queue'
                b=(10*n+63)//64
                require(n>=17 and num('base_grid')==b and num('up_grid')==min(b,48) and num('down_grid')==min(b,96))
                info=many('base_grid up_grid down_grid')
                count=1
            else:
                count=num('calls')
                require(count>0 and not count&(count-1))
                info=many('capture',1)
                require(not (check and info['capture']))
                if tag=='P171':
                    route='direct_qkv'
                    require(n>=512 and num('tile')==(128 if n%512 else 256) and num('mmb')==3)
                    info.update(many('tile mmb'))
                else:
                    route='pair_up' if pick('route','w1 w2')=='w1' else 'pair_down'
                    require(2<=n<=4 and num('pair')==2 and num('groups')==(512 if route=='pair_up' else 96))
                    info.update(many('groups pair'))
            key=(route,n,check,tuple(info.items()))
            decisions[key]=max(decisions[key],count)
        elif tag in ('BITS71','COMPARE71','CHECK67'):
            n=num('rows',4096)
            require(flag('equal'))
            if tag=='BITS71':
                require(n>=512 and flag('reference'))
                route='direct_qkv'
            elif tag=='COMPARE71':
                route='pair_up' if pick('route','w1 w2')=='w1' else 'pair_down'
                require(2<=n<=4 and flag('previous') and num('values')==n*10*(4096 if route=='pair_up' else 768))
            else:
                if f.get('route') not in ('paired','w1','w2'):return
                route='native_'+f['route']
            checks[route,n]+=1
        elif tag=='GRAPH63R6':
            graphs[num('graph'),num('sample')]=num('first_rows')
        elif tag=='SAMPLE71':
            k=(num('graph'),num('sample'),pick('path',PATHS))
            require(k not in samples and num('count') and re.fullmatch(r'[0-9]{1,15}\.\d{2}',f['raw_us']))
            samples[k]=(pick('mode','direct capture replay'),num('first_rows'),num('count'),float(f['raw_us']))
        else:
            req=num('req')
            if tag=='END68':
                require(req not in ends)
                ends[req]=many('truncated restores replay cancelled prompt cached gen media pp_us tg_us')
            elif tag=='JIT69':
                jit[req]=many('rounds stop candidates')
            elif tag=='COPY71':
                c=many('enabled learned matched rerouted trimmed skipped expired cleared')
                require(req not in copy and (flag('enabled') or not any(c.values())))
                require(c['matched']==c['rerouted']+c['trimmed']+c['skipped'])
                require(c['cleared']+c['expired']<=c['learned'])
                copy[req]=c
            elif tag=='PAIR71':
                p=many('rounds eligible added stop')
                p.update(many('fitted budget single',1))
                if p['single']:require(p['rounds']==1 and not (p['eligible'] or p['fitted'] or p['stop']))
                require(req not in pairs and p['added']<=p['eligible']<=p['rounds']<=48)
                pairs[req]=p
            else:
                n=num('width',5)
                k=(req,pick('route',ROUTES),n)
                require(n>0 and num('rounds')>0)
                if tag=='ROUND68':
                    require(k not in rounds)
                    rounds[k]=many('rounds kept zero full us')
                else:
                    bins=[num('n'+str(j)) for j in range(6)]
                    t=many('rounds mapped pre_us target_us post_us')
                    require(k not in phases and sum(bins)==t['rounds'] and not any(bins[n+1:]))
                    require(t['mapped']<=t['rounds'] and (t['mapped'] or not any(t[j+'_us'] for j in ('pre','target','post'))))
                    phases[k]=dict(t,bins=bins)
    def stream():
        for raw in lines:
            line=old.gpu.ANSI.sub('',raw)
            if 'Q4R_END55 ' in line:
                task=old.gpu.TASK.search(line)
                if task:closed.add(int(task[1]))
            if 'Q4R_CANCEL64 ' in line:
                hit=re.search(r'Q4R_CANCEL64 .*?\breq=(\d{1,19})\b',line)
                if hit:cancelled.add(int(hit[1]))
            m=TAG.search(line)
            if m:
                try:parse(*m.groups())
                except (KeyError,ValueError,ArithmeticError):errors['invalid_'+m[1]]+=1
            if 'key=Q4R_GPU62 ' not in line:timeline.feed(line)
            yield line
    base=field70.summarize(stream())
    if base['status']=='INVALID':return base
    prior=base['test70']['config']
    if not cfg:
        notes['missing_test71']+=1
        if base['status']=='OBSERVED':base['status']='INCOMPLETE'
    if cfg and prior and (cfg['profile']!=prior['profile'] or (cfg['active'] and not prior['active'])):
        errors['profile_conflict71']+=1
    if cfg and not cfg['requested']:notes['overrides71']+=1
    if cfg.get('base') and (decisions or costs or rank or phases or pairs or any(c['enabled'] for c in copy.values())):
        errors['unexpected_base71']+=1
    snapshots=[]
    for v in base['test70']['proposal_snapshots']:
        key=v['owner'],v['path']
        c=costs.pop(key,None)
        if c is None:
            if cfg.get('track'):notes['missing_proposal_times']+=1
        elif c['rows']!=v['rows']:notes['partial_proposal_times']+=1
        elif not v['continued'] and c['late_us']:errors['unexpected_hidden_cost']+=1
        else:snapshots.append(dict(v,**c))
    if costs:notes['orphan_proposal_times']+=len(costs)
    valid={}
    for req,end in ends.items():
        if (req not in closed or req in cancelled or end['gen']<=1 or not end['tg_us'] or
            not (end['cached'] if not end['prompt'] else end['pp_us'])):continue
        if any(end[k] for k in ('truncated','restores','replay','cancelled')):continue
        row={k:end[k] for k in ('prompt','cached','gen','media')}
        row['phases']=[]
        if req in copy:row['copy']=copy[req]
        if req in pairs:
            row['pair']=pairs[req]
            if req not in jit:notes['missing_observer']+=1
            elif (any(pairs[req][k]!=jit[req][k] for k in ('rounds','stop')) or
                bool(pairs[req]['single'])!=(jit[req]['candidates']==1)):errors['observer_disagreement']+=1
        valid[req]=row
    for (req,route,n),t in phases.items():
        if req not in valid:continue
        key=req,route,n
        if key not in rounds:
            notes['orphan_phase']+=1
            continue
        r=rounds[key]
        bins=t['bins']
        kept=sum(i*x for i,x in enumerate(bins))
        elapsed=sum(t[k+'_us'] for k in ('pre','target','post'))
        if (r['rounds']!=t['rounds'] or kept!=r['kept'] or bins[0]!=r['zero'] or bins[n]!=r['full']
            or elapsed>r['us'] or (t['mapped']==r['rounds'] and elapsed!=r['us'])):
            errors['round_disagreement']+=1
            continue
        if r['rounds']!=t['mapped']:notes['partial_phase']+=1
        valid[req]['phases'].append(dict(route=route,width=n,**t,kept=kept,us=r['us'],
            survival=[sum(bins[j:]) for j in range(1,n+1)],us_per_step=round(r['us']/(r['rounds']+kept),2)))
    for req,row in valid.items():
        data=row['phases']
        if not data:continue
        total=Counter()
        for rec in data:
            total.update({k:rec[k] for k in ('rounds','kept','mapped','pre_us','target_us','post_us','us')})
        covered=total['rounds']+total['kept']
        # The correction/bonus is one verified step. A draw past a stop
        # condition need not reach the caller. Never equate it to emitted text.
        full=(total['rounds']==total['mapped'] and not any(k[0]==req and k not in phases for k in rounds))
        row['verification']=dict(total,complete_mapping=full,verified_steps=covered,output_steps=row['gen']-1,
            tg_us=ends[req]['tg_us'],us_per_verified_step=round(total['us']/covered,3),
            target_share=round(total['target_us']/total['us'],6) if full and total['us'] else None)
    if cfg.get('track'):
        for k in rounds.keys()-phases.keys():
            if k[0] in valid:notes['missing_phase']+=1
    totals=defaultdict(Counter)
    bucket=defaultdict(list)
    for (g,i,path),(mode,n,count,us) in samples.items():
        if (graphs.get((g,i))!=n or i in timeline.bad or i not in timeline.raw or
            i not in timeline.frames or timeline.raw[i][0]!=n):
            notes['unmatched_gpu71']+=1
        else:bucket[i].append((path,mode,n,count,us))
    windows=sorted(timeline.windows)
    cursor=0
    active=[]
    for tick,i in sorted((timeline.frames[i][0],i) for i in bucket):
        while cursor<len(windows) and windows[cursor][0]<=tick:
            active.append(windows[cursor])
            cursor+=1
        active=[w for w in active if w[1]>=tick]
        if len(active)!=1 or active[0][4] or active[0][2] not in valid:
            notes['unassigned_gpu71']+=1
            continue
        for path,mode,n,count,us in bucket[i]:
            totals[path,mode,n,active[0][3]].update(intervals=count,raw_us=us,samples=1)
    paths={k[0] for k in decisions}
    if 'direct_qkv' in paths:base['notices'].pop('mmb_not_seen',None)
    if 'pair_down' in paths:base['notices'].pop('stripe_unobserved',None)
    for feature,path in [('p1','direct_qkv'),('p2','queue'),('decode','pair_up'),('decode','pair_down')]:
        if cfg.get(feature) and path not in paths:notes[path+'_not_seen']+=1
    if cfg.get('rank') and not rank:notes['dense_rank_not_seen']+=1
    if cfg.get('copy') and not any(x.get('copy',{}).get('enabled') for x in valid.values()):notes['copy71_not_seen']+=1
    if cfg.get('pair') and not any(x.get('pair',{}).get('added') for x in valid.values()):notes['pair71_not_seen']+=1
    dispatch=[]
    for (path,n,c,x),calls in decisions.items():
        need={'direct_qkv':[path],'queue':['native_paired'],'pair_up':[path,'native_w1'],'pair_down':[path,'native_w2']}[path]
        equal=bool(c and all((p,n) in checks for p in need))
        if c and not equal:notes['missing_reference71']+=1
        if not c and not any(k==path and rows==n for k,m,rows,ph in totals):notes[path+'_without_sample']+=1
        dispatch.append(dict(path=path,rows=n,check=c,equal_markers=equal,reported_calls=calls,**dict(x)))
    if errors:return dict(status='INVALID',invalid=dict(errors),notices=dict(notes))
    base['notices'].update(notes)
    exclude=base['test70']['timing']=='exclude_check' or any(k[2] for k in decisions) or bool(checks)
    base['test71']=dict(config=cfg,rank=rank,proposal_snapshots=snapshots,timing='exclude_check' if exclude else 'observed',
        requests=list(valid.values()),dispatch=dispatch,
        sampled=[dict(path=k,mode=m,first_rows=n,phase=p,**v) for (k,m,n,p),v in totals.items()])
    return base

if __name__=='__main__':
    if len(sys.argv)!=2:sys.exit('Usage: python field71.py LOG')
    try:
        with Path(sys.argv[1]).open(encoding='utf-8-sig',errors='replace') as f:report=summarize(f)
    except OSError:sys.exit('Unreadable log')
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))
    if report['status']!='OBSERVED':sys.exit(1)
