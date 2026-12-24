"""Test73, based on the frozen Test72 audit. One process, single-slot Nano. Output contains no raw log lines or request IDs.

Run python field73.py LOG. This is a coverage and consistency check, not a
speed qualification. GPU dispatch and replay evidence are audited separately.
"""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys

ROUTES = ('mtp', 'short', 'long', 'mixed', 'consensus')
PROFILES = 'Fast Check Control Base Parallel Shadow Shortlist Prefill'.split()
ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')
TAG = re.compile(r'(?<![=\w])Q4R_([A-Z0-9_]+)\b')
TASK = re.compile(r'\btask\s+(\d{1,19})\s*\|')
SWITCHES={'gdp':'QKV72','copy':'Copy72','mtp':'MTP72'}
SCHEMA = {
    'TEST73':'profile requested base active gdp copy mtp',
    'MTP73':'enabled pairs proposed selected overridden pure selected72 overridden72 pure72',
    'COPY73':'eligible probes ready changed w2 w3 w5',
    'TEST72':'profile requested base active gdp moe copy mtp track grid dict fixed load_options',
    'TEST71':'profile requested base active p1 p2 decode copy rank pair track',
    'LOAD72':'options mode env',
    'INPUT64':'tool_results files',
    'ADMIT66':'dict shadow sampled seeded',
    'DICT66':'verified offered kept repairs shadow',
    'MIX67':'shadow mixed prefix prefix_kept tail kept',
    'COPY71':'enabled learned',
    'DICT68':'verified offered kept',
    'YIELD70':'enabled weak declined',
    'JIT69':'shadow rounds us',
    'STEP72':'round route width keep match depth mapped us target_us',
    'COPY72':'enabled weak probes changed declined mtp mixed invalid stored before late across',
    'COPY72_ARM':'band width rounds kept us p1 p2 p3 p4 p5',
    'MTP72':'enabled compared changed sparse filtered',
    'MTP72_ARM':'band width rounds steps us',
    'ROUND63':'round offered accepted following source rows ctx replay',
    'ROUND68':'route width rounds kept zero full us',
    'TRACK71':'route width rounds mapped pre_us target_us post_us n0 n1 n2 n3 n4 n5',
    'CANCEL64':'active', 'ERROR64':'context', 'BLOCK68':'pair', 'PP68':'phase',
    'END68':'prompt gen draft accepted pp_us tg_us restores replay cancelled truncated media cached',
    'END55':'gen drafted accepted verifies restores replay stop stream_through cancelled',
}
FLAGS = set('requested base active gdp moe track grid dict env enabled shadow sampled seeded replay cancelled truncated media rank pair decode'.split())


def check(ok):
    if not ok:
        raise ValueError()


def number(value):
    check(re.fullmatch(r'[0-9]{1,19}', value))
    return int(value)


def parse(tag, f):
    row = {}
    for key in SCHEMA[tag].split():
        v = f[key]
        if key == 'profile':
            check(v in PROFILES)
        elif key == 'mode':
            check(v in ('none','auto','mmap','mlock','mmap+mlock','dio','unknown'))
        elif key == 'route' and tag != 'STEP72':
            check(v in ROUTES)
        elif key in ('target_us','fixed') and v == '-1':
            v = -1
        else:
            v = number(v)
            if (key in FLAGS and tag != 'BLOCK68') or (tag.startswith('TEST') and key not in ('fixed','load_options')):
                check(v <= 1)
        row[key] = v
    if tag == 'TEST72':
        check(row['fixed']<=3 and not (row['base'] and row['active']))
    if tag == 'STEP72':
        r,w,k,m = (row[x] for x in ('route','width','keep','match'))
        check(r<5 and 1<=w<=(3,5,5,3,2)[r] and k<=w and row['round'] and row['depth'])
        check((m==0,4<=m<8,8<=m<=32,m<=32,m==3)[r])
        check(row['mapped']<=1 and row['us']>0)
        check(0<=row['target_us']<=row['us'] if row['mapped'] else row['target_us']==-1)
    if tag in ('COPY72','MTP72','MTP73') and not row['enabled']:
        check(not any(row.values()))
    if tag.endswith('_ARM'):
        n,w = row['rounds'],row['width']
        check(row['band']<4 and n>0 and n<=row['us']<=1999999*n)
        if tag=='COPY72_ARM':
            p=[row['p'+str(j)] for j in range(1,6)]
            check(w in (2,3,5) and n>=p[0] and p==sorted(p,reverse=True))
            check(sum(p)==row['kept'] and not any(p[w:]))
        else:
            check(1<=w<=3 and n<=row['steps']<=n*(w+1))
    return row


class Missing(Exception):
    pass


def need(ok):
    if not ok:
        raise Missing()


def audit73(r,current):
    # release() always reports requested widths when the dictionary is on,
    # including disabled fixed-width runs. Copies report only when admitted.
    for key in ('copy','mtp'):
        parent=r.get(key.upper()+'72')
        child=r.get(key.upper()+'73')
        armed=current['active'] and current[key] and parent is not None
        if not armed or (key=='copy' and not parent['enabled']):
            check(child is None)
            continue
        need(child is not None)
        arms=r.get(key.upper()+'72_ARM',{})
        counts=Counter({k:v['rounds'] for k,v in arms.items()})
        seen=sum(counts.values())
        if key=='mtp':
            check(child['enabled']==parent['enabled'])
            check(child['selected']+child['overridden']==child['proposed']<=child['pairs']<=parent['sparse'])
            check(child['selected72']+child['overridden72']==parent['changed'])
            check(child['pure']<=child['selected'] and child['pure72']<=child['selected72'])
            check(child['pure']+child['pure72']<=seen)
            if child['pairs']:
                # Only the final histogram is available. The third arm can
                # reach 8 later. The pair need not include width one.
                possible=sum(max(0,sum(counts[b,w] for w in (1,2,3))-16)
                             for b in range(4) if sum(counts[b,w]>=8 for w in (1,2,3))>=2)
                check(any(sum(counts[b,w]>=8 for w in (1,2,3))>=2 for b in range(4)))
                check(child['pure']<=possible)
        else:
            for w in (2,3,5):
                check(child['w'+str(w)]==sum(counts[b,w] for b in range(4)))
            check(child['eligible']==seen>=child['ready']+child['probes'])
            check(child['changed']<=child['ready'])
            check(child['w3']<=child['changed']+child['probes'])
            # Invalid or pending decisions affect only the older counters.
            extra=parent['changed']-child['changed']-child['probes']
            check(0<=parent['probes']-child['probes']<=extra<=parent['invalid'])
            ready=probes=0
            for b in range(4):
                two,three,five=(counts[b,w] for w in (2,3,5))
                check(not three or five>=6)
                if five>=6:
                    probes+=two+three+five-6
                    if min(two,three)>=2:
                        ready+=two+three+five-10
            check(child['ready']<=ready and child['ready']+child['probes']<=probes)


def audit(r,cfg,prior,current):
    end,close=r['END68'],r['END55']
    for k in ('gen','accepted','restores','replay','cancelled'):
        check(end[k]==close[k])
    check(end['draft']==close['drafted'] and end['accepted']<=end['draft'])
    need('INPUT64' in r)
    trace=r.get('ROUND63',{})
    need(trace)
    check(list(trace)==list(range(1,len(trace)+1)))
    drafted={i:t for i,t in trace.items() if t['offered']}
    previous=None
    for t in trace.values():
        w,k=t['offered'],t['accepted']
        check(k<=w<=5 and t['rows']==w+1 and t['following']==k+1 and not t['replay'])
        check(t['source'] in (1,2) if w else t['source']==0)
        if previous is not None:
            check(t['ctx']==previous+k+1)
        previous=t['ctx']
    check(len(drafted)==close['verifies'] and sum(t['offered'] for t in drafted.values())==end['draft'])
    check(sum(t['accepted'] for t in drafted.values())==end['accepted'])
    verified=len(trace)+end['accepted']
    need(verified>=end['gen']-1)
    a=r.get('ADMIT66',{})
    on=bool(a.get('dict'))
    if on:
        check(cfg['dict'] and a['sampled'] and not a['seeded'])
        need('DICT66' in r)
        check(a['shadow']==r['DICT66']['shadow'] and not r['DICT66']['repairs'])
        if a['shadow']:
            check(not r['DICT66']['offered'] and not r.get('MIX67',{}).get('mixed'))
    else:
        check(not any(k in r for k in ('DICT66','MIX67','STEP72','TRACK71','ROUND68','COPY72','MTP72')))
        need(a or not cfg['dict'] or not cfg['active'])
    phases,totals,events=r.get('TRACK71',{}),r.get('ROUND68',{}),r.get('STEP72',{})
    track=bool(on and cfg['active'] and cfg['track'] and prior['track'])
    if not track:
        check(not events)
    else:
        need(events.keys()==drafted.keys())
    if on:
        need(totals or not drafted)
        if prior['track']:
            need(totals.keys()==phases.keys())
        else:
            check(not phases)
    actual=Counter()
    for t in drafted.values():
        actual[t['source'],t['offered'],t['accepted']]+=1
    expected=Counter()
    groups=defaultdict(list)
    bands=defaultdict(list)
    distribution=defaultdict(Counter)
    for i,t in events.items():
        ref=trace[i]
        route,w,k=ROUTES[t['route']],t['width'],t['keep']
        check((ref['offered'],ref['accepted'],ref['ctx'])==(w,k,t['depth']+k))
        check(ref['source']==(1 if route in ('mtp','mixed') else 2))
        groups[route,w].append(t)
        # The anchor is appended between selection and target verification.
        b=sum(t['depth']>n for n in (16384,65536,131072))
        bands[route,b,w].append(t)
        bucket=distribution[route,b,w,t['match']]
        bucket.update(rounds=1,kept=k,us=t['us'],mapped=t['mapped'],target_us=max(0,t['target_us']))
    if track:
        check(groups.keys()==totals.keys())
    elapsed=mapped=target=0
    direct=Counter()
    for (route,w),x in totals.items():
        n=x['rounds']
        check(1<=w<=(3,5,5,3,2)[ROUTES.index(route)] and n>0 and x['us']>=n)
        check(x['zero']+x['full']<=n and x['full']*w<=x['kept']<=n*w)
        elapsed+=x['us']
        if route in ('short','long','consensus'):
            direct.update(verified=n,kept=x['kept'],offered=n*w)
        if not prior['track']:
            continue
        p=phases[route,w]
        bins=[p['n'+str(j)] for j in range(6)]
        check(n==p['rounds']==sum(bins) and not any(bins[w+1:]))
        check(x['kept']==sum(j*v for j,v in enumerate(bins)) and bins[0]==x['zero'] and bins[w]==x['full'])
        cost=p['pre_us']+p['target_us']+p['post_us']
        check(p['mapped']<=n and cost<=x['us'] and (p['mapped'] or not cost))
        check(p['mapped']<n or cost==x['us'])
        mapped+=p['mapped']
        target+=p['target_us']
        for j,v in enumerate(bins):
            expected[1 if route in ('mtp','mixed') else 2,w,j]+=v
        if track:
            rows=groups[route,w]
            check([sum(t['keep']==j for t in rows) for j in range(6)]==bins)
            check(x['us']==sum(t['us'] for t in rows))
            check(p['mapped']==sum(t['mapped'] for t in rows))
            check(p['target_us']==sum(t['target_us'] for t in rows if t['mapped']))
    if on:
        check(elapsed<=end['tg_us'])
        check(sum(x['rounds'] for x in totals.values())==len(drafted))
        check(sum(w*x['rounds'] for (_,w),x in totals.items())==end['draft'])
        check(sum(x['kept'] for x in totals.values())==end['accepted'])
        check(all(r['DICT66'][k]==direct[k] for k in ('verified','kept','offered')))
        if prior['track']:
            check(actual==expected)
        consensus=[(w,z) for (name,w),z in totals.items() if name=='consensus']
        need('DICT68' in r or not consensus)
        if 'DICT68' in r:
            check(r['DICT68']==dict(verified=sum(z['rounds'] for _,z in consensus),
                  offered=sum(w*z['rounds'] for w,z in consensus),kept=sum(z['kept'] for _,z in consensus)))
        mixed=[(w,z) for (name,w),z in totals.items() if name=='mixed']
        m=r.get('MIX67',Counter())
        need(m or not mixed)
        check(m['mixed']==sum(z['rounds'] for _,z in mixed))
        check(m['prefix']+m['tail']==sum(w*z['rounds'] for w,z in mixed))
        check(m['prefix_kept']+m['kept']==sum(z['kept'] for _,z in mixed))
    for tag,route in [('COPY72','short'),('MTP72','mtp')]:
        arms=r.get(tag+'_ARM',{})
        state=r.get(tag)
        if not (cfg['active'] and cfg[tag[:-2].lower()] and on):
            check(state is None and not arms)
            continue
        need(state is not None)
        if not state['enabled']:
            check(not arms)
            continue
        check(not cfg['fixed'] and not a['shadow'] and not r.get('MIX67',{}).get('shadow'))
        need('YIELD70' in r)
        check(r['YIELD70']['enabled'])
        seen=sum(z['rounds'] for z in arms.values())
        if tag=='COPY72':
            need('COPY71' in r)
            check(r['COPY71']['enabled'] and state['stored']==r['COPY71']['learned'])
            check(state['stored']<=sum(z['rounds']-z['full'] for (name,_),z in totals.items() if name=='long'))
            check(state['declined']==r['YIELD70']['declined'] and state['weak']==r['YIELD70']['weak'])
            check(max(state['probes'],state['changed'])<=state['weak']-state['declined'])
            check(state['mtp']+state['mixed']<=state['declined']<=state['mtp']+state['mixed']+state['invalid'])
            check(seen+state['mtp']+state['mixed']+state['invalid']==state['weak'])
            for name in ('mtp','mixed'):
                check(state[name]<=sum(z['rounds'] for (kind,_),z in totals.items() if kind==name))
        else:
            check(state['changed']<=state['compared'])
            if state['compared']:
                check(any(min(arms.get((i,w),{}).get('rounds',0) for w in (1,2))>=8 for i in range(4)))
            check(seen+state['filtered']==sum(z['rounds'] for (kind,_),z in totals.items() if kind=='mtp'))
        for (b,w),arm in arms.items():
            n=arm['rounds']
            if track:
                data=bands[route,b,w]
                check(n<=len(data))
                if tag=='MTP72' and not state['filtered']:
                    check(n==len(data))
                for k,v in [('us',arm['us']),('keep',arm.get('kept',arm.get('steps',0)-n))]:
                    values=sorted(t[k] for t in data)
                    check(sum(values[:n])<=v<=sum(values[-n:]))
                if tag=='COPY72':
                    for j in range(1,w+1):
                        possible=sum(t['keep']>=j for t in data)
                        check(possible-len(data)+n<=arm['p'+str(j)]<=possible)
            else:
                check((route,w) in totals)
        for w in range(1,6):
            sub=[z for (_,width),z in arms.items() if width==w]
            if sub:
                x=totals[route,w]
                check(all(sum(z[k] for z in sub)<=x[k] for k in ('rounds','us')))
                check(sum(z.get('kept',z.get('steps',0)-z['rounds']) for z in sub)<=x['kept'])
    audit73(r,current)
    return dict(copy73=r.get('COPY73'),mtp73=r.get('MTP73'),rounds=len(trace),serial=len(trace)-len(drafted),verified_steps=verified,
                generated=end['gen'],stream_through=close['stream_through'],draft=end['draft'],
                accepted=end['accepted'],tg_us=end['tg_us'],pp_us=end['pp_us'],prompt=end['prompt'],
                steps72=len(events),mapped=mapped,round_us=elapsed,target_us=target,
                measured_rounds=sum(x['rounds'] for x in totals.values()),
                phases=list(phases.values()),coverage=bool(phases and mapped==len(drafted)),
                distribution=[dict(route=route,band=b,width=w,match=m,**v)
                              for (route,b,w,m),v in sorted(distribution.items())],
                copy=r.get('COPY72'),mtp=r.get('MTP72'),copy_arms=list(r.get('COPY72_ARM',{}).values()),
                mtp_arms=list(r.get('MTP72_ARM',{}).values()),routes=list(totals.values()))


def summarize(lines):
    global_rows,requests={},defaultdict(dict)
    errors,notes,excluded=Counter(),Counter(),Counter()
    checks=calibrations=gpu72=0
    gpu=Counter()
    override=False
    inherited=set()
    studio=None
    build=None
    for raw in lines:
        line=ANSI.sub('',raw)
        found=TAG.search(line)
        if 'GGML_ASSERT' in line or 'GGML_ABORT' in line:
            errors['runtime_failure']+=1
        if not found:
            continue
        tag=found[1]
        if tag=='OVERRIDE67':
            override=True
            continue
        if tag=='INHERITED67':
            key=re.findall(r'\bkey=(\S+)',line)
            if len(key)!=1 or key[0] not in ('LLAMA_MMB','LLAMA_TRUNK_DECODE_Q6K') or key[0] in inherited:
                override=True
            else:
                inherited.add(key[0])
            continue
        if tag=='TEST63' and 'build=' in line:
            identity=re.findall(r'\bbuild=([0-9a-f]{40})(?=\s|$)',line)
            if build is not None or len(identity)!=1:
                errors['invalid_build']+=1
            else:
                build=identity[0]
            continue
        if tag not in SCHEMA and tag not in ('RADEON67','TEST68','TEST69','TEST70','P271','IMAGE64') and not tag.startswith(('CHECK','COMPARE','BITS','MOE','GDP','DECODE','SAMPLE','P1_','P2_','P171','TILE')):
            continue
        fields=re.findall(r'\b(\w+)=(\S+)',line[found.end():])
        f=dict(fields)
        try:
            check(len(fields)==len(f))
            if tag.startswith(('CHECK','COMPARE','BITS')) or f.get('check')=='1':
                checks+=1
                check(f.get('equal','1')=='1')
            if tag in ('GDP70','GDP72','GDP73','CHECK73'):
                gpu[tag]+=1
                check('mismatch' not in f and f.get('disabled','0')=='0')
                if tag=='CHECK73':
                    check(f['path']=='gdp' and 2<=number(f['rows'])<=4 and f['disabled']=='0')
                    check(all(f[k]=='1' for k in ('equal','gdp72','gdp70','reference')))
                if tag=='GDP73':
                    check(2<=number(f['rows'])<=4 and f['check'] in ('0','1') and f['capture'] in ('0','1'))
                    check(f['groups']=='2112' and f['pair']=='2' and f['enqueue']==f['grids']=='1')
                    calls=number(f['calls'])
                    check(calls and not (calls & (calls-1)))
            if tag in ('MOE72','GDP72','CHECK72','SAMPLE72'):
                gpu72+=1
            if tag in ('RADEON67','TEST68','TEST69','TEST70'):
                check(tag not in global_rows and f['profile'] in PROFILES and f['requested'] in ('0','1'))
                global_rows[tag]={'profile':f['profile']}
                override |= f['requested']=='0' or f.get('inherited')=='1'
                if tag=='RADEON67':
                    override |= f.get('costs_present')=='1' or (f['profile']=='Fast' and f.get('graphs_off')=='1')
                if tag=='TEST70':
                    override |= f.get('base')=='1' or (f['profile']=='Fast' and f.get('active')=='0')
                    # In Studio these two values are inherited together, while
                    # the standalone launcher can leave both absent. Never pool them.
                    mode=(f.get('mmb','-1'),f.get('q6','-1'))
                    studio=mode==('1','0')
                    override |= not studio and mode!=('-1','-1')
                    checks+=int(f.get('d2')=='2')
                continue
            if tag=='P271':
                n,b,u,d=(number(f[k]) for k in ('rows','base_grid','up_grid','down_grid'))
                check(f['enqueue']=='1' and f['check'] in ('0','1'))
                check(17<=n<=4096 and b==(10*n+63)//64)
                wide=global_rows.get('TEST72',{})
                factor=2 if n==2048 and all(wide.get(k) for k in ('grid','active','moe')) else 1
                check((u,d)==(min(b,48*factor),min(b,96*factor)))
                continue
            if tag=='IMAGE64':
                if f['event']=='batch':
                    check(f['ok']=='1')
                    if f['rescued']=='1' or f['gpu']=='0':
                        requests[number(f['req'])]['fallback']=True
                continue
            if tag not in SCHEMA:
                continue
            row=parse(tag,f)
            if tag in ('TEST73','TEST72','TEST71','LOAD72'):
                check(tag not in global_rows and not requests)
                if tag=='TEST73':
                    check('TEST72' in global_rows and (not row['active'] or row['profile'] in ('Fast','Check')))
                global_rows[tag]=row
                continue
            task=TASK.search(line[:found.start()])
            req=number(f['req']) if 'req' in f else number(task[1]) if task and tag=='END55' else None
            check(req is not None and (not task or number(task[1])==req))
            r=requests[req]
            check('END55' not in r or tag=='CANCEL64')
            if tag in ('BLOCK68','PP68'):
                if row.get('pair',row.get('phase')) in (1,2):
                    r['calibration']=True
                continue
            if tag in ('ROUND63','STEP72','TRACK71','ROUND68','MTP72_ARM','COPY72_ARM'):
                items=r.setdefault(tag,{})
                key=row['round'] if 'round' in row else (row.get('band',row.get('route')),row['width'])
                check(key not in items)
                items[key]=row
            else:
                check(tag not in r)
                r[tag]=row
        except (ValueError,KeyError,ArithmeticError):
            errors['invalid_'+tag if tag in SCHEMA else 'invalid_auxiliary']+=1

    current=global_rows.get('TEST73',{})
    cfg=global_rows.get('TEST72',{})
    prior=global_rows.get('TEST71',{})
    load=global_rows.get('LOAD72')
    missing=False
    pin=Path(__file__).with_name('server.json')
    if not build:
        notes['missing_build']+=1
        missing=True
    elif pin.is_file():
        try:
            if json.loads(pin.read_bytes())['commit']!=build:
                errors['wrong_build']+=1
        except (OSError,ValueError,TypeError,KeyError):
            errors['unreadable_pin']+=1
    else:
        notes['unverified_build']+=1
    if inherited and (not studio or len(inherited)!=2):
        override=True
    variant='unknown'
    if not cfg or not prior or not current:
        notes['missing_profile']+=1
        missing=True
    else:
        if any(z.get('profile',cfg['profile'])!=cfg['profile'] for z in global_rows.values()):
            errors['conflicting_profiles']+=1
        if cfg['active'] and (not prior['active'] or prior['base']):
            errors['inactive_parent']+=1
        if not cfg['active'] and (gpu72 or load or any(any(k in r for k in ('STEP72','COPY72','MTP72')) for r in requests.values())):
            errors['inactive_execution']+=1
        enabled=sum(cfg[k] for k in ('track','copy','mtp','gdp','moe'))
        prior_fast=all(prior[k] for k in ('active','requested','p1','p2','decode','copy','rank','pair','track')) and not prior['base']
        override |= not cfg['requested'] or not prior['requested']
        if cfg['base']:
            if cfg['active'] or cfg['profile']!='Fast' or prior['base'] or not prior['active']:
                errors['invalid_base']+=1
            elif enabled or cfg['grid'] or not cfg['dict'] or cfg['fixed'] or not prior_fast:
                override=True
            variant='Test72-Base'
        elif cfg['profile']=='Control':
            variant='Control'
            override |= bool(enabled or cfg['active'])
        else:
            override |= not cfg['active'] or enabled!=5 or (cfg['profile']=='Fast' and not prior_fast)
            custom=[name for active,name in ((cfg['grid'],'Grid'),(not cfg['dict'],'NoDict'),
                                             (cfg['fixed'],'MTP'+str(cfg['fixed']))) if active]
            override |= len(custom)>1 or cfg['fixed']<0
            variant=custom[0] if custom else cfg['profile']
        if cfg['active'] and cfg['track'] and not load:
            missing=True
            notes['missing_load72']+=1
        if load and not cfg['track']:
            errors['inactive_load']+=1
        if load:
            if load['options']!=cfg['load_options']:
                errors['load_options_conflict']+=1
            if load['env'] or load['mode']!='none':
                override=True
                notes['load_override']+=1
        if cfg['load_options']>1:
            notes['duplicate_load_options']+=1
        override |= not current['requested']
        off=[label for key,label in SWITCHES.items() if not current[key]]
        if current['active']:
            if current['base'] or not cfg['active']:
                errors['invalid_parent73']+=1
            if off:
                override |= len(off)!=1 or variant!='Fast'
                variant=off[0]
        elif current['base']:
            if not cfg['active'] or cfg['profile']!='Fast':
                errors['invalid_base73']+=1
            override |= variant!='Fast' or len(off)!=3
            variant='Test73-Base'
        else:
            override |= variant not in ('Test72-Base','Control') or len(off)!=3
        expected='GDP70'
        if cfg['active'] and cfg['gdp']:
            expected='GDP73' if current['active'] and current['gdp'] else 'GDP72'
        if any(gpu[k] and k!=expected for k in ('GDP70','GDP72','GDP73')) or (gpu['CHECK73'] and expected!='GDP73'):
            errors['unexpected_gdp']+=1
        if override:
            variant='Override'
        if (cfg['base'] or current['base']) and (not prior_fast or not all(k in global_rows for k in ('RADEON67','TEST68','TEST69','TEST70'))):
            notes['baseline_not_confirmed']+=1
            missing=True
            variant='Override' if override else 'unknown'
    rows=[]
    groups=defaultdict(Counter)
    for r in requests.values():
        end,close=r.get('END68'),r.get('END55')
        reason=None
        if 'ERROR64' in r:
            errors['server_error']+=1
            reason='server_error'
        elif 'CANCEL64' in r or (end and end['cancelled']) or (close and close['cancelled']):
            reason='cancelled'
        elif not end or not close:
            reason='missing_end'
        elif any(end[k] for k in ('restores','truncated','replay')):
            reason='restore_truncation_or_replay'
        elif not close['stop'] or close['stream_through']!=end['gen']:
            reason='stream_unconfirmed'
        elif end['gen']<=1 or not end['tg_us'] or not (end['pp_us'] if end['prompt'] else end['cached']):
            reason='empty_phase'
        elif not cfg or not prior or not current:
            reason='missing_profile'
        if reason:
            excluded[reason]+=1
            continue
        try:
            row=audit(r,cfg,prior,current)
        except Missing:
            excluded['missing_evidence']+=1
            continue
        except (KeyError,ValueError,ArithmeticError):
            errors['accounting_conflict']+=1
            excluded['inconsistent']+=1
            continue
        calibration=bool(r.get('calibration'))
        calibrations+=calibration
        shadow=bool(cfg['profile']=='Shadow' or any(r.get(k,{}).get('shadow') for k in ('ADMIT66','MIX67')))
        observer=bool(r.get('JIT69',{}).get('shadow'))
        diagnostic=bool(checks or cfg['profile']=='Check')
        group=('check' if diagnostic else 'calibration' if calibration else 'shadow' if shadow else
               'fallback' if r.get('fallback') else 'override' if override else
               'seeded' if r.get('ADMIT66',{}).get('seeded') else
               'with_observer' if observer else 'timed')
        row.update(group=group,calibration=calibration,shadow=shadow,observer=observer,check=diagnostic)
        if row['mapped']<row['steps72']:
            notes['unmapped_steps']+=row['steps72']-row['mapped']
        if row['generated']-1!=row['verified_steps']:
            notes['verified_output_difference']+=1
        if not row['coverage']:
            notes['no_complete_phase_mapping']+=1
        rows.append(row)
        groups[group].update(requests=1,**{k:row[k] for k in ('rounds','serial','verified_steps','generated',
                             'draft','accepted','steps72','mapped','round_us','target_us','tg_us')})
        if not row['mapped']:
            row['target_us']=None
        if not row['measured_rounds']:
            row['round_us']=None
    if variant=='Test73-Base' and not any(row['steps72'] and row['copy'] and row['copy']['enabled'] and
                                          row['mtp'] and row['mtp']['enabled'] for row in rows):
        notes['baseline_not_executed']+=1
        missing=True
    if variant=='Test72-Base' and not any(r.get('YIELD70',{}).get('enabled') and
             r.get('COPY71',{}).get('enabled') and r.get('TRACK71') for r in requests.values()):
        notes['baseline_not_executed']+=1
        missing=True
    for group in groups.values():
        group['generated_after_first']=group['generated']-group['requests']
        group['generated_per_s']=round(group['generated_after_first']*1e6/group['tg_us'],4)
        if not group['mapped']:
            group['target_us']=None
        if not group['round_us']:
            group['round_us']=None
    status='INVALID' if errors else 'INCOMPLETE' if missing or excluded or not rows else 'OBSERVED'
    return dict(status=status,invalid=dict(errors),notices=dict(notes),excluded=dict(excluded),
                config=cfg,config73=current,gpu_markers=dict(gpu),prior=prior,variant=variant,load=load,requests_seen=len(requests),
                studio_mmb_q6=studio,
                build_verified=bool(build and pin.is_file() and not errors),
                calibrations=calibrations,checks=checks,groups=dict(groups),requests=rows,
                device_qualification='NOT_ESTABLISHED')


if __name__=='__main__':
    if len(sys.argv)!=2:
        sys.exit('Usage: python field73.py LOG')
    try:
        with Path(sys.argv[1]).open(encoding='utf-8-sig',errors='replace') as source:
            report=summarize(source)
    except OSError:
        sys.exit('Unreadable log')
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))
    sys.exit(0 if report['status']=='OBSERVED' else 1)
