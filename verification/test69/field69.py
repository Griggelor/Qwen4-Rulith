"""Private, one-process Test69 log. Emit only validated aggregates and anonymous rows."""
from collections import Counter
import json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test68'))
import field68 as old
require=old.require
TAG=re.compile(r'(?<![=\w])Q4R_(TEST69|JIT69|D269|PACK69|STRIPE69|END68|CANCEL64)\b(.*)')
STOP=('none','shape','empty','embedding','solver','exception')
STATS='rounds added rejected gaps tested covered hits existing both extra us'

def summarize(lines):
    cfg={}
    jit,ends={},{}
    cancels=set()
    kernels,draft=[],[]
    faults,notes=Counter(),Counter()
    def visit(tag,body):
        pairs=re.findall(r'\b(\w+)=(\S+)',body)
        d=dict(pairs)
        require(len(pairs)==len(d))
        def num(key,hi=2**63-1):
            value=d[key]
            require(old.gpu.NUM.fullmatch(value) and int(value)<=hi)
            return int(value)
        def many(keys,hi=2**63-1):
            return {k:num(k,hi) for k in keys.split()}
        if tag=='TEST69':
            require(not cfg and d['profile'] in old.gpu.PROFILES)
            cfg.update(profile=d['profile'],d2=num('d2',2),**many('requested base pack stripe embedding shadow inherited',1))
        elif tag in ('PACK69','STRIPE69'):
            rows=num('rows',2048)
            require(num('enqueue')==1)
            path='P2' if tag=='PACK69' else 'E2'
            record=dict(path=path,rows=rows,check=num('check',1))
            if path=='P2':
                grid=(rows*10+63)//64
                sizes={grid:min(rows*10,grid+511),grid+512:grid+512}
                require(rows>=17 and num('grid') in sizes and num('words')==sizes[num('grid')]*(1+record['check'])+2)
                record.update(many('grid words'))
            else:
                require(2<=rows<=4 and num('stripes')==2)
                record.update(stripes=2)
            kernels.append(record)
        elif tag=='D269':
            path,why=d['path'],d['reason']
            require(path in ('raw','compact','fallback') and why in ('ok','chain','metadata','values','disabled'))
            require((path=='fallback')==(why!='ok'))
            bits=many('check equal deferred',1)
            require(bits['check']+bits['deferred']==int(path!='fallback'))
            require(bits['equal']<=bits['check'])
            if path!='fallback':
                require(num('count')==(10 if path=='compact' else 262144))
            if bits['check']!=bits['equal']:faults['draft_mismatch']+=1
            draft.append(dict(path=path,reason=why,count=num('count'),**bits))
        elif tag=='END68':
            ends[num('req')]=many('gen prompt cached media pp_us tg_us restores truncated replay cancelled')
        elif tag=='CANCEL64':
            if 'req' in d:cancels.add(num('req'))
        elif tag=='JIT69':
            key=num('req')
            require(num('shadow')==1 and key not in jit)
            v=many(STATS)
            n=num('candidates',64)
            require(v['hits']<=v['covered']<=v['tested']<=v['rounds']<=48)
            require(v['both']<=v['existing']<=v['tested']-v['extra'] and v['hits']==v['both']+v['extra'])
            require(v['added']<=v['rounds'] and v['rejected']<=v['rounds'] and v['gaps']<=v['rounds'])
            require(n or not v['tested'])
            jit[key]=dict(candidates=n,stop=STOP[num('stop',5)],**v)
    def stream():
        for line in lines:
            m=TAG.search(old.gpu.ANSI.sub('',line))
            if m:
                try:visit(*m.groups())
                except (KeyError,ValueError,OverflowError):faults['invalid_'+m[1]]+=1
            yield line
    result=old.summarize(stream())
    if not cfg:
        notes['missing_test69']+=1
        if result['status']=='OBSERVED':result['status']='INCOMPLETE'
    elif result['config'] and result['config']['profile']!=cfg['profile']:
        faults['profile_conflict69']+=1
    if cfg and not cfg['requested']:notes['settings_overridden69']+=1
    for v in kernels:
        coverage=result['gpu']['paths'][v['path']]
        v['dispatch_marker']=v['rows'] in coverage['start_shapes']
        v['equal_marker']=bool(v['check'] and v['rows'] in coverage['equal_shapes'])
        if not v['dispatch_marker']:notes['unpaired_enqueue']+=1
        if v['check'] and not v['equal_marker']:notes['check_unconfirmed']+=1
    for name,key in [('pack','P2'),('stripe','E2')]:
        if cfg.get(name) and not any(v['path']==key for v in kernels):notes[name+'_unobserved']+=1
    if cfg.get('d2') and not any(v['path']!='fallback' for v in draft):notes['d2_unobserved']+=1
    if cfg.get('shadow') and not jit:notes['shadow_unobserved']+=1
    if cfg.get('base') and (jit or kernels or any(v['path']!='fallback' for v in draft)):faults['baseline_override']+=1
    result['invalid'].update(faults)
    result['notices'].update(notes)
    if faults:
        # Never pass legacy timings through on an invalid new marker.
        return dict(status='INVALID',invalid=result['invalid'],notices=result['notices'])
    data=dict(config=cfg,kernel_markers=kernels,draft_markers=draft,shadow_rows=[],prefix_cases=[])
    result['test69']=data
    if result['status']=='INVALID':return result
    totals=Counter()
    stops=Counter()
    # Match anonymous rows by the exact unrounded timings and dimensions.
    # A collision is not a request ID. Leave indistinguishable rows unassigned.
    by_shape={}
    for row in result['per_request']:
        signature=tuple(row[k] for k in ('generated','processed','cached','pp_us','tg_us'))
        by_shape[signature]=row if signature not in by_shape else None
    strata={}
    for key,v in jit.items():
        end=ends.get(key)
        ok=bool(end and key not in cancels and not any(end[k] for k in ('media','restores','truncated','cancelled','replay')) and
                end['gen']>1 and end['tg_us'] and (end['pp_us'] if end['prompt'] else end['cached']))
        stops[v['stop']]+=1
        item=dict(included=ok,**v)
        if ok:
            signature=tuple(end[k] for k in ('gen','prompt','cached','pp_us','tg_us'))
            match=by_shape.get(signature)
            if match is None:
                item['group']='ambiguous'
                result['notices']['ambiguous_observer']=result['notices'].get('ambiguous_observer',0)+1
            else:
                item.update(group=match['group'],copy_outcome=match['dictionary']['state'])
                match['observer']=dict(v)
            item['us_per_test']=old.fraction(v['us'],v['tested'])
            item['observer_us_over_tg_us']=old.fraction(v['us'],end['tg_us'])
            item['candidate_band']='empty' if not v['candidates'] else 'single' if v['candidates']==1 else 'multiple'
            group=(item['group'],item['candidate_band'])
            stats=strata.setdefault(group,Counter())
            stats.update(requests=1,tg_us=end['tg_us'])
            stats.update({k:v[k] for k in STATS.split()})
        data['shadow_rows'].append(item)
        if ok:totals.update({k:v[k] for k in STATS.split()})
    data['observer']=dict(observed_requests=len(jit),included_requests=sum(v['included'] for v in data['shadow_rows']),
        stops=dict(stops),totals=dict(totals),existing_only=totals['existing']-totals['both'],
        neither=totals['tested']-totals['existing']-totals['extra'],
        coverage=old.fraction(totals['covered'],totals['tested']),extra_fraction=old.fraction(totals['extra'],totals['tested']))
    data['observer']['groups']=[dict(group=g,candidate_band=b,**v,
        extra_fraction=old.fraction(v['extra'],v['tested']),
        coverage=old.fraction(v['covered'],v['tested']),
        observer_us_over_tg_us=old.fraction(v['us'],v['tg_us'])) for (g,b),v in sorted(strata.items())]
    if jit and not totals['tested']:result['notices']['shadow_no_predictions']=1
    # Describe shape only. Never infer greedy sampling, power, clock or comparable timing definitions.
    for r in result['per_request']:
        if r['group'] not in ('text_reuse','text_fresh') or r['generated']!=128 or r['processed']!=2048:continue
        for depth in (0,4096,8192,12288,16384,32768,65536,98304,131072,262144,524288,1000000,1048576):
            if (r['cached']==0 if not depth else abs(r['cached']-depth)<=max(32,depth//200)):
                data['prefix_cases'].append(dict(reference_depth=depth,**{k:r[k] for k in
                    ('processed','cached','generated','decode_steps','pp_tps','tg_tps')}))
    data['timing_mode']='check' if cfg.get('profile')=='Check' or any(v['check'] for v in draft+kernels) else (
        'base' if cfg.get('base') else 'observer' if jit else 'regular')
    return result

if __name__=='__main__':
    if len(sys.argv)!=2:sys.exit('Usage: python field69.py LOG')
    try:
        with Path(sys.argv[1]).open(encoding='utf-8-sig',errors='replace') as f:report=summarize(f)
    except OSError:sys.exit('Unreadable log')
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))
    if report['status']!='OBSERVED':sys.exit(1)
