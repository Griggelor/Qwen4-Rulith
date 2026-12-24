"""One single-slot process. Audit sampled GPU work, never extrapolate to throughput.
The output contains aggregates only. Run field73.py as the independent host audit.
"""
from pathlib import Path
from collections import Counter,defaultdict
import re,sys,json
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test68'))
from timeline68 import Timeline,guard
TAGS=re.compile(r'(?<![=\w])Q4R_(GRAPH63R6|SPAN63R6|GPU62|SAMPLE7[0123]|END68|END55|BLOCK64|STEP72|ROUND63|GDP7[023]|MOE72|CHECK7[23]|TEST63|TEST7[23]|CHECK67|COMPARE71|CHECK70|BITS71|ERROR64|CANCEL64|BLOCK68)\s+(.*)')
PATHS={'SAMPLE70':'mixed mmb mmq pack gdp w1 w2 stripes vision serial parallel'.split(),
       'SAMPLE71':'direct_qkv queue pair_up pair_down'.split(),'SAMPLE72':['gdp72'],'SAMPLE73':['gdp73']}
ROUTES=('mtp','short','long','mixed','consensus')

def num(v):
    guard(re.fullmatch(r'[0-9]{1,19}',v))
    return int(v)
def us(v):
    guard(re.fullmatch(r'[0-9]{1,15}(?:\.[0-9]{1,6})?',v))
    return float(v)
def add(b,k,**items): b[k].update(items)
def dump(b):return {k:{x:round(y,3) for x,y in sorted(v.items())} for k,v in sorted(b.items())}

def read_experts(f,enqueue,census,pending,wide):
    n=lambda k:num(f[k])
    side,phase,rows=f['route'],f['phase'],n('rows')
    pp=phase=='prefill'
    guard(side in ('w1','w2') and phase in ('prefill','decode') and n('check') in (0,1))
    guard(17<=rows<=4096 if pp else 1<=rows<=6)
    key=f'{phase}/{side}/{rows}'
    x=32 if side=='w1' else 6
    y=min((rows*10+63)//64,(48 if x==32 else 96)*(2 if wide and rows==2048 else 1))
    if 'enqueue' in f:
        guard(n('enqueue')==1 and n('calls').bit_count()==1 and n('capture') in (0,1))
        if pp:
            guard(n('wide')==int(wide and rows==2048) and n('grid')==y)
            route='grid'+str(y)
        elif 'native' in f:
            guard(n('native')==1 and n('check')==0)
            route='native'
        else:
            guard(2<=rows<=4 and n('pair') in (0,1))
            guard(n('grid')==(4096 if x==32 else 768)//(8 if n('pair') else 4))
            route='pair' if n('pair') else 'prior'
        add(enqueue,key+'/'+route,records=1,captures=n('capture'),checks=n('check'))
        return
    guard(n('check')==1)
    if 'list' in f:
        kind=f['list']
        guard(pp and kind in ('long','short') and kind not in pending[key])
        h=[n('j'+str(i)) for i in (16,32,48,64)]
        tiles,live,slots=n('tiles'),n('live'),n('slots')
        guard(tiles==sum(h) and slots==sum((i+1)*16*v for i,v in enumerate(h)))
        guard(0<=n('full')<=h[3] and slots-15*(tiles-n('full'))<=live<=slots-h[3]+n('full'))
        guard((h[:2] if kind=='long' else h[2:])==[0,0])
        last=1+(tiles-1)%y if tiles else 0
        guard((n('groups'),n('busy'),n('passes'),n('last_groups'))==
              (x*y,x*min(tiles,y),(tiles+y-1)//y,x*last))
        pending[key][kind]=live
        add(census,key+'/'+kind,records=1,tiles=tiles,full=n('full'),live=live,slots=slots,
            groups=x*y,busy=x*min(tiles,y),passes=n('passes'),last_groups=n('last_groups'),list_us=us(f['list_us']))
        return
    r,d,m,t=n('routes'),n('distinct'),n('multi'),n('repeated')
    guard(r==rows*10 and 1<=d<=min(r,512) and t==r-d and m<=min(d,t) and bool(m)==bool(t))
    if pp:
        guard(set(pending[key])=={'long','short'} and sum(pending[key].values())==r)
        del pending[key]
    else:
        h=[n('h'+str(i)) for i in range(1,5)]
        j=n('jobs')
        guard(2<=rows<=4 and j==sum(h) and r==sum((i+1)*v for i,v in enumerate(h)))
        guard(j>=d and n('weight_reuse')==r-j and (rows!=2 or h[2:]==[0,0]))
        guard(n('groups')%r==0 and n('groups')//r in ((512,1024) if x==32 else (96,192)))
        guard(n('busy')*r==n('groups')*j)
        add(census,key,jobs=j,busy=n('busy'),groups=n('groups'),weight_reuse=r-j,**{'h'+str(i+1):v for i,v in enumerate(h)})
    add(census,key,records=1,routes=r,distinct=d,multi=m,repeated=t)

def build_pin():
    pin=here/'server.json'
    return json.loads(pin.read_bytes())['commit'] if pin.is_file() else None

def audit(lines):
    tl=Timeline()
    errors,skips,checks=Counter(),Counter(),Counter()
    enqueue,census,groups,paths=(defaultdict(Counter) for _ in range(4))
    evidence=defaultdict(Counter)
    graph,marks,steps,rounds,done,closed={},defaultdict(dict),{},{},{},{}
    bad,calibration=set(),set()
    pending=defaultdict(dict)
    windows=[]
    waiting=defaultdict(list)
    pp_depth={}
    cfg=build=None
    wide=False
    activation={}
    expected=None
    nodes={}
    checked=set()
    submitted=set()
    seen_calls=set()
    for line in lines:
        match=TAGS.search(line)
        if not match:continue
        tag,body=match.groups()
        items=re.findall(r'\b(\w+)=(\S+)',body)
        f=dict(items)
        n=lambda k:num(f[k])
        try:
            guard(len(items)==len(f))
            if tag=='TEST63':
                guard(build is None and re.fullmatch('[a-f0-9]{40}',f['build']))
                build=f['build']
            elif tag in ('TEST72','TEST73'):
                guard(tag not in activation and f['profile'] in 'Fast Check Control Parallel Shadow Shortlist Prefill'.split())
                guard(cfg in (None,f['profile']))
                cfg=f['profile']
                keys='requested base active gdp copy mtp'
                if tag=='TEST72':keys+=' grid moe track dict'
                flags={k:n(k) for k in keys.split()}
                guard(all(v in (0,1) for v in flags.values()))
                guard(not flags['active'] or (not flags['base'] and cfg in ('Fast','Check')))
                if tag=='TEST72':
                    wide=all(n(k)==1 for k in ('active','grid','moe'))
                else:
                    prev=activation['TEST72']
                    guard(not flags['active'] or prev['active'])
                    guard(not flags['base'] or (prev['active'] and cfg=='Fast'))
                    pair=prev['active'] and prev['gdp']
                    expected='gdp73' if pair and flags['active'] and flags['gdp'] else 'gdp72' if pair else 'gdp'
                activation[tag]=flags
            elif tag in ('GRAPH63R6','GPU62','SPAN63R6'):
                tl.feed(line)
                if tag=='GRAPH63R6':
                    guard(n('sample') not in graph)
                    graph[n('sample')]=n('graph')
                elif tag=='GPU62' and 'nodes' in f:
                    nodes[n('sample')]=n('nodes')
                elif tag=='SPAN63R6':
                    rid,seq,phase,a,b,rows=n('req'),n('round'),f['phase'],n('begin_us'),n('end_us'),n('rows')
                    guard(phase in ('target','draft','verify','carry') and b>=a)
                    if not seq and phase=='target': waiting[rid].append(len(windows))
                    windows.append((a,b,rid,seq,phase,rows,n('status')))
            elif tag=='BLOCK64':
                rid=n('req')
                ids=waiting.pop(rid,[])
                # The guard starts AFTER target submission. A timestamp inside the
                # guard cannot be used to identify a target GPU interval.
                if len(ids)==1:
                    w=windows[ids[0]]
                    if w[1]<=n('guard_begin')<=n('guard_end')<=n('end') and w[5]==n('rows') and n('start')+w[5]==n('last')+1:
                        pp_depth[ids[0]]=n('start')
                    else:skips['block_geometry']+=1
                else:skips['block_sequence']+=1
            elif tag=='BLOCK68':
                if n('pair'): calibration.add(n('req'))
            elif tag=='END68':
                rid=n('req')
                guard(rid not in done)
                done[rid]=n('gen')
                if any(n(k) for k in ('restores','replay','cancelled','truncated')):bad.add(rid)
            elif tag=='END55':
                rid=num(re.search(r'\btask (\d+)\s*\|',line)[1])
                guard(rid not in closed)
                closed[rid]=n('gen')
                if not n('stop') or n('cancelled') or n('stream_through')!=n('gen'):bad.add(rid)
            elif tag in ('CANCEL64','ERROR64'):bad.add(n('req'))
            elif tag in ('STEP72','ROUND63'):
                key=n('req'),n('round')
                if tag=='ROUND63':
                    guard(key not in rounds and n('offered')+1==n('rows') and n('accepted')<=n('offered') and n('ctx')>=n('accepted'))
                    rounds[key]=(n('rows'),n('ctx')-n('accepted'),n('accepted'),n('source'))
                    if n('replay'):bad.add(key[0])
                else:
                    if 'TEST72' in activation:guard(activation['TEST72']['active'] and activation['TEST72']['track'])
                    guard(key not in steps and n('route')<len(ROUTES) and n('width')<=5 and n('keep')<=n('width'))
                    if n('mapped')!=1: bad.add(key[0])
                    steps[key]=(n('width')+1,n('depth'),n('keep'),ROUTES[n('route')],n('match'))
            elif tag.startswith('SAMPLE'):
                i=n('sample')
                guard(f['mode'] in ('direct','capture','replay') and f['path'] in PATHS[tag] and n('count')>0)
                guard(f['path'] not in marks[i])
                if cfg=='Check':guard(f['mode']=='direct')
                if expected and f['path'] in ('gdp73','gdp72','gdp'):guard(f['path']==expected)
                add(evidence,f['path'],observed=1,observed_intervals=n('count'))
                marks[i][f['path']]=(n('graph'),n('first_rows'),f['mode'],n('count'),us(f['raw_us']))
            elif tag=='MOE72':
                if 'TEST72' in activation:
                    guard(activation['TEST72']['active'] and activation['TEST72']['moe'])
                read_experts(f,enqueue,census,pending,wide)
            elif tag in ('GDP70','GDP72','GDP73','CHECK72','CHECK73') or (tag=='CHECK70' and f.get('path')=='gdp'):
                path='gdp' if tag.endswith('70') else 'gdp'+tag[-2:]
                shape=n('rows')
                guard(shape in (2,3,4) and expected in (None,path) and 'mismatch' not in f)
                key=path+'/'+str(shape)
                if tag.startswith('GDP'):
                    call=key,n('calls')
                    guard(n('enqueue')==1 and n('calls').bit_count()==1 and call not in seen_calls)
                    guard(n('check') in (0,1) and n('capture') in (0,1) and not (n('check') and n('capture')))
                    guard(cfg!='Check' or n('check')==1)
                    guard(n('grids')==1)
                    if path!='gdp':guard((n('groups'),n('pair'))==(2112,2))
                    seen_calls.add(call)
                    if n('check'):submitted.add(key)
                    add(enqueue,key,records=1,captures=n('capture'),checks=n('check'))
                else:
                    guard(f['path']=='gdp' and key not in checked and n('equal')==n('reference')==1)
                    if path!='gdp':
                        prior='gdp72' if tag=='CHECK73' else 'previous_native'
                        guard(n('disabled')==0 and n('gdp70')==n(prior)==1)
                    checked.add(key)
                    checks[key]+=1
            else:
                guard(n('equal')==1)
                shape=n('rows')
                route=f.get('route',f.get('path','default'))
                # Preserve only an enumerated route, never echo a free-form name.
                if route not in ('w1','w2','paired','mmb','gdp','default'):route='other'
                if tag=='COMPARE71':guard(n('previous')==1 and route in ('w1','w2') and 2<=shape<=4)
                checks[f'{tag}/{route}/{shape}']+=1
        except (ValueError,TypeError,KeyError,IndexError,OverflowError):
            errors[tag]+=1
            if tag.startswith('SAMPLE') and re.fullmatch(r'[0-9]{1,19}',f.get('sample','')): tl.bad.add(n('sample'))
    if expected:
        for path in ('gdp','gdp72','gdp73'):
            if path in evidence or any(k.startswith(path+'/') for k in enqueue):
                if path!=expected:errors['wrong_path']+=1
                if cfg=='Check' and not any(k.startswith(path+'/') for k in checked):errors['unchecked_path']+=1
    if submitted!=checked:errors['check_coverage']+=len(submitted^checked)
    if pending:errors['unfinished_lists']+=len(pending)
    for k,v in steps.items():
        if rounds.get(k,())[:3]!=v[:3]:
            errors['step_round']+=1
            bad.add(k[0])
    for k in tl.bad:
        if k in graph:skips['invalid_interval']+=1
    errors.update({k:v for k,v in tl.skips.items() if k.startswith('malformed') or k=='duplicate'})
    skips.update(tl.skips)
    eligible={r for r,g in done.items() if closed.get(r)==g and g>0}-bad
    ordered=sorted(range(len(windows)),key=lambda i:windows[i][0])
    active=[]
    cursor=assigned=0
    for tick,i,first in sorted((v[0],k,v[1]) for k,v in tl.frames.items()):
        if i in tl.bad:continue
        if i not in tl.raw or first!=tl.raw[i][0]:skips['missing_gpu']+=1; continue
        while cursor<len(ordered) and windows[ordered[cursor]][0]<=tick:
            active.append(ordered[cursor])
            cursor+=1
        active=[j for j in active if tick<=windows[j][1]]
        if len(active)!=1:skips['overlap' if active else 'outside']+=1; continue
        j=active[0]
        a,b,r,s,phase,rows,status=windows[j]
        if status or r not in eligible:skips['excluded']+=1; continue
        raw=tl.raw[i][1]
        m=marks.get(i,{})
        modes={z[2] for z in m.values()}
        # q4r70_interval collapses multiple marks at one node to one mixed entry.
        if (i in nodes and sum(z[3] for z in m.values())>nodes[i]) or sum(z[4] for z in m.values())>raw['span']+.005*(len(m)+1)+1e-8:
            errors['interval_budget']+=1
            continue
        if len(modes)>1 or any(g!=graph.get(i) or fr!=first or t>raw['span']+.02 for g,fr,_,_,t in m.values()):
            errors['interval_identity']+=1
            continue
        mode=next(iter(modes),'unknown')
        route='unknown'
        if s:
            if (r,s) not in rounds:skips['round_missing']+=1; continue
            width,depth,keep,src=rounds[r,s]
            if phase=='target' and rows!=width:errors['target_width']+=1; continue
            if (r,s) in steps:
                _,_,_,route,hits=steps[r,s]
                if hits:route+='/'+('strong' if hits>=8 else 'weak' if hits>=4 else 'other')
            else:route={0:'other',1:'mtp_or_mixed',2:'copy'}.get(src,'unknown')
            depth=max(0,depth-1)
        else:
            width=rows
            depth=pp_depth.get(j)
        band=str(depth//32768) if depth is not None else 'unknown'
        category='calibration' if r in calibration else 'normal'
        key=f'{category}/{"tg" if s else "pp"}_{phase}/band{band}/rows{width}/{route}/{mode}'
        add(groups,key,samples=1,**raw)
        assigned+=1
        for path,(_,_,_,count,elapsed) in m.items():
            add(evidence,path,assigned=1,assigned_intervals=count)
            add(paths,key+'/'+path,samples=1,intervals=count,raw_us=elapsed)
    skips['orphan_marks']+=len(marks.keys()-tl.frames.keys())
    skips['orphan_gpu']+=len(tl.raw.keys()-tl.frames.keys())
    for k,v in evidence.items():
        v['unassigned']=v['observed']-v['assigned']
        v['unassigned_intervals']=v['observed_intervals']-v['assigned_intervals']
    try:pin=build_pin()
    except (OSError,ValueError,TypeError,KeyError):
        errors['unreadable_pin']+=1
        pin=None
    pinned=bool(pin and pin==build)
    if cfg and build and pin and not pinned:errors['wrong_build']+=1
    activation['expected_gdp']=expected
    return dict(activation=activation,status='INVALID' if errors else 'OBSERVED' if expected and pinned and assigned else 'INCOMPLETE',
        profile=cfg,build_verified=pinned,eligible=len(eligible),calibrations=len(calibration),invalid=dict(errors),
        graph_records=len(graph),assigned=assigned,skips=dict(+skips),checks=dict(checks),enqueue=dump(enqueue),
        path_coverage=dump(evidence),expert_check=dump(census),groups_us=dump(groups),path_subsets_us=dump(paths),speed_qualified=False)

if __name__=='__main__':
    with open(sys.argv[1],encoding='utf-8-sig',errors='replace') as f:report=audit(f)
    print(json.dumps(report,indent=2,sort_keys=True))
    sys.exit(int(report['status']!='OBSERVED'))
