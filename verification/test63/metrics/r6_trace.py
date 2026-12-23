"""Join sampled graph readbacks to exclusive R6 host windows, retaining no request IDs."""
import json
import re
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from analyze import number

TAG = re.compile(r'(?<![=\w])Q4R_(GRAPH63R6|EXPERT63|PRODUCT63R6|GPU62|SPAN63R6|ROUND63|HIP63R6|WIDTH63R6)\s+(.*)')
SHAPE = re.compile(r'MUL_MAT(?:_ID)?@\d{1,8}/\d{1,8}\Z')


def require(ok):
    if not ok:
        raise ValueError('inconsistent R6 telemetry')


def summarize(lines):
    times, graphs, gpu, rounds, shapes, dispatch = [], {}, {}, {}, defaultdict(dict), Counter()
    routes, expected = defaultdict(dict), {}
    width = None
    for line in lines:
        match = TAG.search(line)
        if not match:
            continue
        tag, body = match.groups()
        items = re.findall(r'\b(\w+)=([^\s]+)',body)
        d = dict(items)
        require(len(items)==len(d))
        def n(k):
            return number(d,k,True)
        if tag=='SPAN63R6':
            a,b,phase=n('begin_us'),n('end_us'),d['phase']
            require(a<=b and phase in ('target','draft','carry','verify'))
            times.append((a,b,phase,(n('req'),n('round')),n('rows'),n('status')))
        elif tag=='ROUND63':
            key=n('req'),n('round')
            require(key not in rounds and n('accepted')<=n('offered') and n('replay')<=1)
            rounds[key]=(n('source'),n('offered'),n('replay'))
        elif tag=='GRAPH63R6':
            sample=n('sample')
            require(sample not in graphs and n('experts')<=48)
            require(n('graph') not in expected)
            expected[n('graph')]=n('experts')
            graphs[sample]=(n('tick_us'),n('first_rows'),n('graph'))
        elif tag=='EXPERT63':
            graph,ordinal,rows,u=n('graph'),n('ordinal'),n('rows'),n('u')
            require(ordinal<48 and ordinal not in routes[graph])
            hist=tuple(n('m'+str(i)) for i in range(1,9))
            valid=(n('valid')==1 and 1<=rows<=8 and sum(hist)==u and not any(hist[rows:])
                   and sum(i*v for i,v in enumerate(hist,1))==rows*10)
            routes[graph][ordinal]=(valid,rows,hist,u)
        elif tag=='PRODUCT63R6':
            sample,shape=n('sample'),d['shape']
            require(SHAPE.fullmatch(shape) and sample in graphs and n('graph')==graphs[sample][2]
                    and shape not in shapes[sample] and n('count')>0)
            shapes[sample][shape]=(n('count'),number(d,'raw_us'))
        elif tag=='GPU62':
            sample=n('sample')
            require(sample not in gpu)
            gpu[sample]=(n('first_rows'),n('invalid') or n('limited'),number(d,'span_us'))
        elif tag=='WIDTH63R6':
            require(width is None and n('admitted')<=min(n('requested'),n('split_q8'))
                    and max(n('requested'),n('split_q8'))<=1)
            width={k:n(k) for k in ('split_q8','requested','admitted')}
        elif tag=='HIP63R6':
            require(d['route']=='sgemm_f32' and (n('k'),n('m'))==(6144,2048)
                    and n('patches')>=2 and n('lhs')==n('rhs')==n('dst')==0
                    and max(n('mmb'),n('mmb_eligible'),n('blas_override'))<=1)
            dispatch['submitted_or_captured']+=1
            dispatch['mmb_eligible']+=n('mmb_eligible')
            dispatch['split_at_least_two']+=int(n('split')>=2)
            dispatch['blas_override_present']+=n('blas_override')
    times.sort()
    require(all(t[1]<=u[0] for t,u in zip(times,times[1:])))
    starts=[t[0] for t in times]
    groups=defaultdict(Counter)
    products=defaultdict(Counter)
    experts=defaultdict(Counter)
    discarded=Counter()
    def classify(t):
        a,b,phase,key,rows,status=t
        if status:
            return None
        if key[1]==0:
            return 'prompt_'+phase if phase in ('target','carry') else None
        if key not in rounds:
            return None
        src,w,replay=rounds[key]
        if src>2 or w>32 or replay:
            return None
        if rows!=(w if phase=='draft' else w+1):
            return None
        return f'{phase}_source{src}_width{w}'
    for t in times:
        role=classify(t)
        if role:
            groups[role].update(windows=1,wall_us=t[1]-t[0])
        else:
            discarded['incomplete_windows']+=1
    for sample in sorted(set(graphs)|set(gpu)):
        if sample not in graphs or sample not in gpu:
            discarded['unpaired']+=1
            continue
        tick,rows,graph=graphs[sample]
        first,invalid,span=gpu[sample]
        if invalid or first!=rows:
            discarded['invalid']+=1
            continue
        pos=bisect_right(starts,tick)-1
        if pos<0 or tick<=times[pos][0] or tick>=times[pos][1] or not classify(times[pos]):
            discarded['unattributed']+=1
            continue
        role=classify(times[pos])
        groups[role].update(samples=1,raw_graph_us=span)
        entries=routes.get(graph,{})
        if set(entries)!=set(range(expected[graph])) or any(not v[0] for v in entries.values()):
            discarded['incomplete_experts']+=1
        else:
            for ordinal,(_,r,hist,u) in entries.items():
                group=experts[(role,r,ordinal)]
                group.update(samples=1,routes=10*r,unique_sum=u,repeat_routes=10*r-u)
                group.update({'m'+str(i):v for i,v in enumerate(hist,1)})
        for shape,(count,us) in shapes[sample].items():
            products[(role,shape)].update(samples=1,dispatches=count,raw_us=us)
    if routes.keys()-expected.keys():
        discarded['unpaired_expert_graphs']=len(routes.keys()-expected.keys())
    return dict(status='OBSERVATIONS_ONLY', width=width, vision_dispatch=dict(dispatch),
                experts=[dict(phase=k[0],rows=k[1],ordinal=k[2],**v) for k,v in sorted(experts.items())],
                discarded=dict(discarded), phases=dict(groups),
                products=[dict(phase=k[0],shape=k[1],**v) for k,v in sorted(products.items())])


if __name__=='__main__':
    try:
        require(len(sys.argv)==2)
        with open(sys.argv[1],encoding='utf-8-sig',errors='replace') as f:
            print(json.dumps(summarize(f),indent=2,allow_nan=False))
    except (ValueError,KeyError,OSError,OverflowError):
        sys.exit('BLOCKED: inconsistent or missing R6 telemetry')
