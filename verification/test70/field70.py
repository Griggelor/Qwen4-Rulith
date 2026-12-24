"""One private Test70 process. Emit anonymous numeric observations, never log lines."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
import json,re,sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test69'))
import field69
require=field69.require
TAG=re.compile(r'(?<![=\w])Q4R_(TEST70|P170|GDP70|SAMPLE70|PACK70|CHECK70|EMBED70|MEDIA70|YIELD70|PP70|GATE70D|D270|DIST70|MISMATCH70|GRAPH63R6|SPAN63R6|BLOCK64|END68|JIT69|DICT66)\s+(.*)')
WIDE=re.compile(r'(?<![=\w])Q4R_(P2_67|TILE68|PACK69|CHECK67|INDEX67)\s+(.*)')
YIELD='enabled mtp choices changed weak trimmed declined armed windows offered kept breaks'
DRAFT='compact raw fallback'
ROUTES='mixed mmb mmq pack gdp w1 w2 stripes vision serial parallel'

def summarize(lines):
    faults,notes=Counter(),Counter()
    config,decisions,checks,dist={},Counter(),Counter(),{}
    signals,graphs,samples,orphans=[],{},{},Counter()
    request=defaultdict(dict)
    timeline=field69.old.Timeline()
    uses_check=False
    def parse(tag,body):
        nonlocal uses_check
        pairs=re.findall(r'\b(\w+)=(\S+)',body)
        f=dict(pairs)
        require(len(f)==len(pairs))
        def pick(name,choices):
            value=f[name]
            require(value in choices.split())
            return value
        def num(key,limit=2**63-1):
            value=f[key]
            require(re.fullmatch('[0-9]{1,19}',value) and int(value)<=limit)
            return int(value)
        def many(names,limit=2**63-1):
            return {k:num(k,limit) for k in names.split()}
        def flag(k):return num(k,1)
        if tag=='TEST70':
            require(not config)
            config.update(profile=pick('profile','Fast Base Control Check Parallel Shadow Shortlist Prefill'),
                          **many('requested base active media observer yield p1 gdp wide',1),d2=num('d2',2))
            for k in ('mmb','q6'):
                require(f[k] in ('-1','-2','0','1'))
                config[k]=int(f[k])
            require(not (config['base'] and config['active']))
            uses_check |= config['profile']=='Check' or config['d2']==2
        elif tag in ('P170','GDP70','PACK70'):
            rows=num('rows',32768)
            require(rows>0)
            check=flag('check')
            uses_check |= bool(check)
            if tag=='P170':
                route=pick('path','mmb mmq skip')
                reason=pick('reason','policy shape graph layout memory storage weights mixed capture fused native_mmq')
                require((route=='mmb')==(reason=='fused')==bool(flag('enqueue')))
                require((route=='mmq')==(reason=='native_mmq'))
                require(route!='mmb' or (num('mmb',3)==3 and rows in (512,1024,2048,4096)))
                extra=many('capture',1)
                extra.update(reason=reason,mmb=num('mmb',3))
            elif tag=='GDP70':
                require(2<=rows<=4 and flag('enqueue') and num('grids')==1)
                route='gdp'
                extra=many('capture',1)
            else:
                require(2048<rows<=4096 and flag('enqueue') and num('first_bits')==16)
                route='pack'
                extra=many('grid words')
                require(extra['grid']==(10*rows+63)//64)
                require(extra['words']==(extra['grid']+511)*(1+check)+2)
            key=(route,rows,check,tuple(extra.items()))
            calls=num('calls') if tag!='PACK70' else 1
            require(calls>0)
            decisions[key]=max(decisions[key],calls)
        elif tag=='CHECK70':
            uses_check=True
            path=pick('path','mmb gdp')
            require(flag('reference') and flag('equal'))
            rows=num('rows',4096)
            require(rows in ((512,1024,2048,4096) if path=='mmb' else (2,3,4)))
            checks[path,rows]+=1
        elif tag=='MISMATCH70':
            faults['proposal_or_rng_mismatch']+=1
        elif tag=='GRAPH63R6':
            k=(num('graph'),num('sample'))
            require(k not in graphs)
            graphs[k]=num('first_rows')
        elif tag=='SAMPLE70':
            mode=pick('mode','direct capture replay')
            key=(num('graph'),num('sample'),pick('path',ROUTES))
            require(key not in samples and num('count')>0)
            require(re.fullmatch(r'[0-9]{1,15}\.\d{2}',f['raw_us']))
            samples[key]=(mode,num('first_rows'),num('count'),float(f['raw_us']))
        elif tag=='GATE70D':
            signals.append(dict(reason=pick('reason','legacy profile model ok'),active=num('active',2),
                                **many('probabilistic backend',1)))
        elif tag in ('D270','DIST70'):
            owner=pick('owner','other strix retune')
            path=pick('path',DRAFT)
            check=flag('check')
            uses_check |= bool(check)
            if tag=='D270':
                why=pick('reason','ok values chain metadata disabled')
                require(flag('probabilistic') and flag('equal')==check)
                require(flag('deferred')+check==int(path!='fallback'))
                require((why=='ok')==(path!='fallback'))
                require(path!='compact' or num('count')==10)
                signals.append(dict(path=path,owner=owner,reason=why,check=check,count=num('count')))
            else:
                counters=many('rows q checked deferred continued')
                require(num('rows')>=num('q')>=num('checked'))
                require(num('rows')>=num('deferred')>=num('continued'))
                require(check or not num('checked'))
                require(not check or not num('deferred'))
                key=(owner,path)
                require(key not in dist or all(dist[key][k]<=v for k,v in counters.items()))
                dist[key]=dict(check=check,**counters)
        else:
            if tag=='SPAN63R6' and (f.get('phase')!='target' or f.get('round')!='0'):return
            obj=request[num('req')]
            if tag=='SPAN63R6':
                obj.setdefault('span',[]).append(many('rows begin_us end_us status'))
            elif tag=='BLOCK64':
                obj.setdefault('block',[]).append(many('start rows last guard_begin guard_end end output'))
            elif tag=='PP70':
                require(num('depth')==num('start')//32768)
                require(bool(flag('full'))==(num('rows') in (2048,4096)))
                obj.setdefault('pp',[]).append(many('start rows wait_us after_us output media_end'))
            else:
                require(tag not in obj)
                if tag=='YIELD70':
                    y=many(YIELD)
                    require(flag('enabled') or not any(y.values()))
                    require(y['changed']<=y['choices'] and y['trimmed']+y['declined']<=y['weak'])
                    require(y['kept']<=y['offered']==5*y['windows'] and y['windows']<=4*y['armed'])
                    obj[tag]=y
                elif tag=='MEDIA70':
                    m=many('projector valid observer',1)
                    m.update(many('input reused cached_rows new_rows last batch ubatch'))
                    if m['valid']:
                        require(bool(m['last'])==bool(m['cached_rows']+m['new_rows'])==bool(m['input']))
                        require(bool(m['reused'])==bool(m['cached_rows']))
                    obj[tag]=m
                elif tag=='EMBED70':
                    require(re.fullmatch(r'-1|[0-9]{1,5}',f['kind']))
                    obj[tag]=dict(kind=int(f['kind']),reason=num('reason',5),**many('observer header',1))
                    require(not (flag('observer') and num('reason')))
                elif tag=='DICT66':obj[tag]=many('offered kept')
                elif tag=='JIT69':obj[tag]=many('tested covered hits existing both extra us')
                else:obj[tag]=many('prompt cached gen media truncated restores replay cancelled')
    def stream():
        for raw in lines:
            line=field69.old.gpu.ANSI.sub('',raw)
            m=TAG.search(line)
            if m:
                try:parse(*m.groups())
                except (KeyError,ValueError,ArithmeticError):faults['invalid_'+m[1]]+=1
            # Legacy parsers define the narrow graph domain. Keep wider
            # diagnostics separate rather than clipping or renaming their shape.
            wide=WIDE.search(line)
            if wide:
                n=re.search(r'\brows=([0-9]{1,8})\b',wide[2])
                if n and int(n[1])>2048:
                    orphans[wide[1]]+=1
                    if int(n[1])>4096 or (wide[1]=='CHECK67' and not re.search(r'\bequal=1\b',wide[2])):
                        faults['unexpected_wide_shape_or_check']+=1
                    continue
            if 'key=Q4R_GPU62 ' in line:continue
            timeline.feed(line)
            yield line
    base=field69.summarize(stream())
    if not config:
        notes['missing_test70']+=1
        if base['status']=='OBSERVED':base['status']='INCOMPLETE'
    if config and base.get('config') and base['config']['profile']!=config['profile']:
        faults['profile_conflict70']+=1
    if config.get('base') and (decisions or checks or dist):faults['unexpected_base_route']+=1
    graph_totals,accepted_windows=defaultdict(Counter),set()
    groups=defaultdict(list)
    def metrics(v):
        complete=all(t[2] is not None for t in v)
        return dict(blocks=len(v),median_us=median(t[0] for t in v),elapsed_us=sum(t[0] for t in v),
                    positions=sum(t[1] for t in v),wait_us=sum(t[2] for t in v) if complete else None,
                    after_us=sum(t[3] for t in v) if complete else None)
    admitted=[]
    for req,obj in request.items():
        end=obj.get('END68')
        if not end or any(end[k] for k in ('truncated','restores','replay','cancelled')):
            notes['excluded_or_unfinished70']+=1
            continue
        m=obj.get('MEDIA70')
        if m and m['valid'] and (bool(end['media'])!=bool(m['input']) or m['cached_rows']>end['cached'] or
                m['new_rows']>end['prompt']):faults['media_disagreement']+=1
        if config.get('media') and not m:notes['unobserved_media_gate']+=1
        y=obj.get('YIELD70')
        if y and 'DICT66' in obj and any(y[k]>obj['DICT66'][k] for k in ('offered','kept')):
            faults['unaccounted_copy']+=1
        item={k:obj[k] for k in ('MEDIA70','EMBED70','YIELD70','JIT69') if k in obj}
        accepted_windows.add(req)
        item.update({k:end[k] for k in ('prompt','cached','gen','media')})
        admitted.append(item)
        spans,blocks,pp=[obj.get(k,[]) for k in ('span','block','pp')]
        if len(spans)!=len(blocks) or (pp and len(pp)!=len(blocks)):
            notes['incomplete_block_join']+=1
            continue
        local=defaultdict(list)
        prev=0
        for j,(a,b) in enumerate(zip(spans,blocks)):
            if (a['rows']!=b['rows'] or b['last']+1!=b['start']+b['rows'] or a['status'] or
                not prev<=a['begin_us']<a['end_us']<=b['guard_begin']<=b['guard_end']<=b['end'] or
                (pp and (any(pp[j][k]!=b[k] for k in ('start','rows','output')) or
                         pp[j]['wait_us']!=b['guard_end']-b['guard_begin'] or
                         pp[j]['after_us']>b['end']-b['guard_end'] or
                         (m and pp[j]['media_end']!=m['last'])))):
                faults['bad_block_join']+=1
                break
            prev=b['end']
            duration=b['end']-a['begin_us']
            kind=b['rows'] if b['rows'] in (2048,4096) else 0
            record=(duration,b['rows'],pp[j]['wait_us'] if pp else None,pp[j]['after_us'] if pp else None)
            groups[b['start']//32768,kind].append(record)
            local[kind].append(record)
        item['prefill']=[dict(full_rows=k,**metrics(v)) for k,v in sorted(local.items())]
    # A sampled route is nested in an existing GPU interval. Use only a
    # complete original sample. Never infer a host phase from first_rows.
    cursor=0
    windows=sorted(timeline.windows)
    active=[]
    by_id=defaultdict(list)
    for (g,i,path),(mode,rows,n,us) in samples.items():
        if (graphs.get((g,i))!=rows or i in timeline.bad or i not in timeline.raw or
                i not in timeline.frames or timeline.raw[i][0]!=rows):
            notes['unmatched_gpu_interval']+=1
            continue
        by_id[i].append((path,mode,rows,n,us))
    for tick,i in sorted((timeline.frames[i][0],i) for i in by_id):
        while cursor<len(windows) and windows[cursor][0]<=tick:
            active.append(windows[cursor])
            cursor+=1
        active=[w for w in active if w[1]>=tick]
        if len(active)!=1:
            notes['unassigned_gpu_phase']+=1
            continue
        _,_,req,phase,status=active[0]
        if status or req not in accepted_windows:
            notes['excluded_gpu_phase']+=1
            continue
        for path,mode,rows,n,us in by_id[i]:
            graph_totals[path,mode,rows,phase].update(intervals=n,raw_us=us,samples=1)
    if faults or base['status']=='INVALID':
        return dict(status='INVALID',invalid={**base.get('invalid',{}),**faults},notices=dict(notes))
    if any(p!='fallback' and v['q']>0 for (o,p),v in dist.items()):
        base['notices'].pop('d2_unobserved',None)
    elif dist:
        notes['no_optimized_proposals']+=1
    if config.get('d2') and not (dist or base['test69']['draft_markers']):notes['missing_draft_use70']+=1
    if config.get('p1') and not any(k[0]=='mmb' for k in decisions):notes['mmb_not_seen']+=1
    if config.get('gdp') and not any(k[0]=='gdp' for k in decisions):notes['gdp_not_seen']+=1
    if config.get('yield') and not any(o.get('YIELD70',{}).get('enabled') for o in admitted):
        notes['yield_not_enabled']+=1
    elif config.get('yield') and not any(o.get('YIELD70',{}).get('windows') for o in admitted):
        notes['no_continuation_window']+=1
    for (path,rows,check,_),count in decisions.items():
        if path not in ('mmb','gdp'):continue
        if check and (path,rows) not in checks:notes['missing_'+path+'_reference']+=1
        if not check and not any(p==path and n==rows for p,mode,n,phase in graph_totals):
            notes[path+'_without_matching_sample']+=1
    if config.get('observer') and not any(o.get('JIT69',{}).get('tested') for o in admitted):
        notes['observer_without_trials']+=1
    if config and not config['requested']:notes['overrides70']+=1
    base['notices'].update(notes)
    base['test70']=dict(config=config,timing='exclude_check' if uses_check else 'observed',
        requests=admitted,draft_markers=signals,legacy_wide_markers=dict(orphans),
        proposal_snapshots=[dict(owner=o,path=p,**v) for (o,p),v in dist.items()],
        dispatch=[dict(path=p,rows=n,check=c,reported_calls=v,**dict(x)) for (p,n,c,x),v in decisions.items()],
        comparisons=[dict(path=p,rows=n,markers=count) for (p,n),count in checks.items()],
        sampled=[dict(path=p,mode=m,first_rows=n,phase=phase,**v) for (p,m,n,phase),v in graph_totals.items()],
        prefill=[dict(depth32k=d,full_rows=n,**metrics(v))
                 for (d,n),v in sorted(groups.items())])
    return base

if __name__=='__main__':
    if len(sys.argv)!=2:sys.exit('Usage: python field70.py LOG')
    try:
        with Path(sys.argv[1]).open(encoding='utf-8-sig',errors='replace') as f:report=summarize(f)
    except OSError:sys.exit('Unreadable log')
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))
    if report['status']!='OBSERVED':sys.exit(1)
