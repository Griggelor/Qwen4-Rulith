"""Vergleiche je eine Test72-Variante mit Fast in tatsächlicher Laufreihenfolge.

python series72.py A.log B.log B2.log A2.log A3.log B3.log

Ein Prozess pro Datei. A und B dürfen vertauscht sein. Negative Zeitdifferenzen
bedeuten geringere Kosten der Variante gegenüber Fast. Kein Qualitätsnachweis.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
import sys

import field72

BASE='Test72-Base'
OFF={'gdp':'GDP72-off','copy':'COPY72-off','mtp':'MTP72-off'}
BUNDLES={BASE,'NoDict','MTP1','MTP2','MTP3'}
VARIANTS=BUNDLES | set(OFF.values()) | {'Grid','Fast'}
PROFILE='ctx batch ubatch kv_k kv_v draft_k draft_v gpu_layers draft_max mmproj slots mtp_only adapt history master qsa_env gather_env share_env mtp_qsa_env'
MARKERS=set(('TEST63 RADEON67 TEST68 TEST69 TEST70 TEST71 TEST72 LOAD72 PROFILE ENGINE55 '
             'GATE68 WIDTH66 INPUT64 LIMIT64 CTX63R3 BLOCK64 BLOCK68 IMAGE64 IMAGE57 END68 END55 '
             'ADMIT66 YIELD70 COPY71 JIT69 GDP70 GDP72 P271 INHERITED67 OVERRIDE67').split())


def require(test):
    if not test:
        raise ValueError('incompatible observations')


def nums(f,names):
    values=[]
    for name in names.split():
        require(re.fullmatch(r'-?[0-9]{1,19}',f[name]))
        values.append(int(f[name]))
    return tuple(values)


def variant(report):
    c=report['config']
    require(c['profile']=='Fast' and c['load_options']<=2)
    if c['base']:
        require(report['variant']==BASE)
        return BASE
    require(c['active'] and c['moe'] and c['track'] and c['fixed']>=0)
    flags=[label for k,label in OFF.items() if not c[k]]
    if not c['dict']: flags.append('NoDict')
    if c['grid']: flags.append('Grid')
    if c['fixed']: flags.append('MTP'+str(c['fixed']))
    require(len(flags)<=1)
    label=flags[0] if flags else 'Fast'
    if label in OFF.values():
        require(not c['requested'])
    else:
        require(c['requested'] and report['variant']==label)
    load=report['load']
    require(load and load['mode']=='none' and not load['env'])
    return label


def parse(stream):
    global_rows={}
    turns={}
    limits=[]
    closed=[]
    signals=Counter()
    inherited=set()
    overrides=[]
    tensor_modes=[]
    # Ignore unrelated lines (including names and timestamps) for duplicate detection.
    digest=sha256()

    def feed():
        for raw in stream:
            s=field72.ANSI.sub('',raw)
            if 'load_tensors: loading model tensors,' in s:
                parsed=re.search(r'\(load_mode = ([a-z+]+)\)\s*$',s)
                require(parsed and parsed[1]=='none')
                tensor_modes.append(parsed[1])
            m=field72.TAG.search(s)
            if not m or m[1] not in MARKERS:
                yield s
                continue
            tag=m[1]
            pairs=re.findall(r'\b(\w+)=(\S+)',s[m.end():])
            f=dict(pairs)
            require(len(f)==len(pairs))
            if tag=='INHERITED67':
                require(f['key'] in ('LLAMA_MMB','LLAMA_TRUNK_DECODE_Q6K') and f['key'] not in inherited)
                inherited.add(f['key'])
            if tag=='OVERRIDE67':
                overrides.append(f['key'])
            if tag in ('TEST63','RADEON67','TEST68','TEST69','TEST70','TEST71','TEST72','PROFILE','ENGINE55','GATE68') or (tag=='WIDTH66' and 'req' not in f):
                if tag!='TEST63' or 'build' in f:
                    require(tag not in global_rows)
                    global_rows[tag]=f
            elif tag=='CTX63R3':
                if 'output_limit' in f:
                    require(f['prompt_overflow']=='0' and f['batch_overflow']=='0')
                    limits.append(nums(f,'prompt_entries capacity output_limit'))
            elif tag in ('GDP72','GDP70'):
                require(nums(f,'enqueue check grids')==(1,0,1) and 2<=int(f['rows'])<=4)
                if tag=='GDP72':
                    require(nums(f,'groups pair')==(2112,2))
                signals[tag]+=1
            elif tag=='P271' and f['rows']=='2048':
                signals['grid'+f['up_grid']]+=1
            elif tag=='IMAGE57':
                require(int(f['status'])==0)
                if f['phase']=='decode':
                    task=field72.TASK.search(s[:m.start()])
                    require(task)
                    pos,last,n=nums(f,'pos_start pos_end rows')
                    require(last==pos+n and n>0)
                    turns[int(task[1])]['decode'].append((pos,n))
            elif tag=='END55':
                match=field72.TASK.search(s[:m.start()])
                require(match)
                closed.append(int(match[1]))
                turns[closed[-1]]['stop']=int(f['stop'])
            elif 'req' in f:
                req=field72.number(f['req'])
                if tag=='INPUT64':
                    require(req not in turns)
                    turns[req]=dict(blocks=[],images=[],decode=[],sync=False)
                t=turns[req]
                if tag=='BLOCK68':
                    pos,last,n,sync,pair,elapsed=nums(f,'first last rows sync pair us')
                    require(last==pos+n-1 and n>0 and elapsed>0)
                    t['sync'] |= bool(sync or pair)
                elif tag=='BLOCK64':
                    pos,last,n,output=nums(f,'start last rows output')
                    require(last==pos+n-1 and n>0 and output in (0,1))
                    t['blocks'].append((pos,n,output))
                elif tag=='IMAGE64':
                    if f['event']=='batch':
                        require(nums(f,'gpu rescued ok')==(1,0,1))
                        t['images'].append(nums(f,'idx chunks'))
                else:
                    require(tag not in t)
                    t[tag]=f
            if tag=='END68':
                digest.update(repr(nums(f,'gen draft accepted pp_us tg_us')).encode())
            yield s

    report=field72.summarize(feed())
    require(report['status']=='OBSERVED' and report['build_verified'] and not report['checks'])
    label=variant(report)
    c=report['config']
    # Studio can pass --load-mode twice. Require two actual none-mode tensor
    # loads in this case, and the same option and load counts in both runs.
    if c['load_options']==2:require(tensor_modes==['none','none'])
    g=global_rows
    for tag in ('RADEON67','TEST68','TEST69','TEST70','TEST71'):
        require(g[tag]['profile']=='Fast' and g[tag]['requested']=='1')
    require(nums(g['RADEON67'],'graphs_off costs_present')==(0,0))
    require(nums(g['TEST68'],'pp hip dict log inherited')==(1,1,1,1,0))
    require(nums(g['TEST69'],'base pack stripe d2 inherited')==(0,1,1,1,0))
    require(nums(g['TEST70'],'base active media observer yield d2 p1 gdp wide')==(0,1,1,1,1,1,1,1,1))
    mode=nums(g['TEST70'],'mmb q6')
    require(mode in ((1,0),(-1,-1)) and (not inherited or (mode==(1,0) and len(inherited)==2)))
    require(overrides==(['Q4R_'+label.split('-')[0]] if label in OFF.values() else []))
    require(nums(g['TEST71'],'base active p1 p2 decode copy rank pair track')==(0,1,1,1,1,1,1,1,1))
    require(nums(g['GATE68'],'split head pure mtp_only owner dual draft synth single offload bounds overrides table copy')==
            (c['dict'],1,1,1,1,0,1,0,1,1,1,1,1,1))
    require(nums(g['WIDTH66'],'split_q8 admitted fixed')==(1,1,c['fixed']))
    p,e=g['PROFILE'],g['ENGINE55']
    require(e['owner']=='mtp' and nums(e,'slots n_max')==(1,3))
    require(nums(p,'slots draft_max mtp_only')==(1,3,1) and int(p['gpu_layers'])!=0)
    require(nums(e,'batch ubatch projector')==nums(p,'batch ubatch mmproj'))
    require(not signals['GDP72'] or c['gdp'])
    require(not signals['grid96'] or label=='Grid')
    require(closed==list(turns) and len(limits)==len(turns)==len(report['requests']))
    rows=[]
    geometry=[]
    observers=[]
    for req,limit,row in zip(closed,limits,report['requests']):
        t=turns[req]
        inp=t['INPUT64']
        bound=t['LIMIT64']
        end=t['END68']
        shape=nums(inp,'entries files messages tool_results body_bytes rendered_bytes')
        size=shape[0]
        require(size==int(bound['entries'])==int(bound['text'])+int(bound['media']))
        require(size==int(end['prompt'])+int(end['cached'])==limit[0])
        require(limit[1]==int(bound['capacity'])==int(p['ctx']) and bound['ubatch']==p['ubatch'])
        require(row['generated']==int(end['gen']) and row['verified_steps']==row['generated']-1)
        require(not row['check'] and not row['shadow'] and row['group'] not in ('seeded','fallback'))
        require(nums(t['WIDTH66'],'eligible sampled seeded')==(1,1,0))
        if c['dict']:
            require(nums(t['ADMIT66'],'dict sampled seeded shadow')==(1,1,0,0))
            require(int(t['YIELD70']['enabled'])==int(t['COPY71']['enabled'])==int(not c['fixed']))
            require(row['coverage'])
            for field in ('copy','mtp'):
                if c[field]:
                    require(row[field]['enabled']==int(not c['fixed']))
                    if field=='copy': require(not row[field]['invalid'])
                    else: require(not row[field]['filtered'])
        else:
            require('ADMIT66' not in t and not row['routes'])
        if 'JIT69' in t:
            require(t['JIT69']['stop']=='0')
        calibration=row['calibration']
        if not int(end['media']):
            pos=int(end['cached'])
            for start,n,_ in t['blocks']:
                require(start==pos)
                pos+=n
            require(pos==size and not t['decode'] and not t['images'])
        geometry.append((shape,limit,nums(bound,'media task_tokens split'),nums(end,'cached prompt media'),
                         tuple(t['blocks']),tuple(t['images']),tuple(t['decode']),t['stop'],calibration))
        if calibration:
            continue
        require(not t['sync'])
        observers.append(row['observer'])
        for z in row['routes']:
            if z['route'] in ('short','long','consensus','mixed'):
                signals['dict']+=z['rounds']
            if z['route']=='mtp':
                signals['mtp_width'+str(z['width'])]+=z['rounds']
        for field in ('copy','mtp'):
            if row[field]:
                signals[field+'_changed']+=row[field]['changed']
        signals['full']+=sum(n==2048 for _,n,_ in t['blocks'])
        rows.append((row['prompt'],row['pp_us'],row['generated']-1,row['tg_us']))
    require(rows)
    settings=(g['TEST63']['build'],nums(p,PROFILE),nums(e,'n_min n_max'),nums(g['WIDTH66'],'auto rollback'),
              nums(g['TEST69'],'embedding shadow'),c['load_options'],mode,len(tensor_modes))
    return dict(label=label,load_options=c['load_options'],tensor_loads=len(tensor_modes),settings=settings,geometry=geometry,observers=observers,signals=signals,
                rows=rows,fingerprint=digest.digest(),calibrations=report['calibrations'])


def spread(values):
    return dict(low=min(values),median=median(values),high=max(values))


def measurement(fast,other):
    delta=[b-a for a,b in zip(fast,other)]
    return dict(fast=spread(fast),alternative=spread(other),delta=spread(delta),paired_deltas=delta,
                median_delta_pct=round(median([100*(b-a)/a for a,b in zip(fast,other)]),4) if min(fast)>0 else None,
                ranges_overlap=max(min(fast),min(other))<=min(max(fast),max(other)))


def metrics(rows):
    pp,pt,tg,tt=map(sum,zip(*rows))
    return dict(pp_us=pt,generated_after_first=tg,tg_us=tt,pp_plus_tg_us=pt+tt,
                tg_per_s=round(tg*1e6/tt,5),us_per_generated_step=round(tt/tg,5))


def signal(label,fast,alternative):
    # Evidence is deliberately limited to a signal. A GPU enqueue is not execution.
    a,b=fast['signals'],alternative['signals']
    if label==BASE:
        return bool(a['GDP72'] and b['GDP70'])
    if label=='GDP72-off':
        return bool(a['GDP72'] and b['GDP70'])
    if label=='Grid':
        return bool(a['grid48'] and b['grid96'] and a['full'] and b['full'])
    if label in ('COPY72-off','MTP72-off'):
        return bool(a[label.split('72')[0].lower()+'_changed'])
    if label=='NoDict':
        return bool(a['dict'])
    width=int(label[-1])
    return bool(b['mtp_width'+str(width)] and not any(b['mtp_width'+str(i)] for i in range(width+1,4))
                and any(a['mtp_width'+str(i)] for i in range(1,4) if i!=width))


def compare(runs):
    require(runs and len(runs)%2==0)
    labels={r['label'] for r in runs}
    require(labels<=VARIANTS and len(labels)==2 and 'Fast' in labels)
    label,=labels-{'Fast'}
    first=runs[0]
    require(len({r['fingerprint'] for r in runs})==len(runs))
    observers={}
    for r in runs:
        require(r['settings']==first['settings'] and r['geometry']==first['geometry'])
        require(len(r['rows'])==len(first['rows']) and r['calibrations']==first['calibrations'])
        require(observers.setdefault(r['label'],r['observers'])==r['observers'])
    if label!='NoDict':
        require(observers['Fast']==observers[label])
    fast,other=[],[]
    for i in range(0,len(runs),2):
        a,b=runs[i:i+2]
        require(a['label']!=b['label'] and ((a['label']==first['label'])==(i//2%2==0)))
        if b['label']=='Fast':
            a,b=b,a
        fast.append(a)
        other.append(b)

    def report(position=None):
        def read(r):
            return metrics(r['rows'] if position is None else [r['rows'][position]])
        x,y=list(map(read,fast)),list(map(read,other))
        return {key:measurement([v[key] for v in x],[v[key] for v in y]) for key in x[0]}

    totals=report()
    paths=sum(signal(label,a,b) for a,b in zip(fast,other))
    observer=any(any(v) for v in observers.values())
    return dict(status='DESCRIPTIVE_ONLY',reference='Fast',alternative=label,
                comparison='bundle' if label in BUNDLES else 'single_switch',
                pairs=len(fast),minimum_pairs=len(fast)>=3,requests_per_run=len(first['rows']),
                calibration_exclusions_per_run=first['calibrations'],observer_present=observer,
                observer_matched=observers['Fast']==observers[label],load_mode_matched=label!=BASE or first['tensor_loads']==2,
                duplicate_load_options=first['load_options']==2,confirmed_none_loads=first['tensor_loads'],
                pairs_with_path_signal=paths,metrics=totals,per_turn=[report(j) for j in range(len(first['rows']))],
                more_pairs_needed=len(fast)<3 or totals['tg_per_s']['ranges_overlap'] or totals['pp_us']['ranges_overlap'],
                content_verified=False,quality_verified=False,gpu_execution_verified=False,
                wall_clock_verified=False,performance_approved=False,causal_claim=False)


if __name__=='__main__':
    try:
        cases=[]
        for path in sys.argv[1:]:
            with Path(path).open(encoding='utf-8-sig',errors='replace') as source:
                cases.append(parse(source))
        print(json.dumps(compare(cases),sort_keys=True,indent=2,allow_nan=False))
    except (OSError,ValueError,TypeError,KeyError,ArithmeticError,IndexError):
        sys.exit('INCOMPATIBLE: verify pinned build, complete logs, settings, workloads and alternating order.')
