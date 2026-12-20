"""N5 scheduling experiment. Synthetic IDs only. No GPU timing or model data."""
from random import Random
from collections import Counter
import itertools

J0={512:16,1024:48,2048:64}
BINS={512:(16,32),1024:(16,32),2048:(48,64)}
LANES={16:64,32:64,48:128,64:128,80:128,96:128,112:128,128:128}

def synthetic(n,rng,hot):
    # Distinct top-10 IDs per position. A nonuniform case sends four picks
    # to 1/8 of the experts. Neither distribution is fitted to the user.
    if hot:
        return [rng.sample(range(64),4)+rng.sample(range(64,512),6) for _ in range(n)]
    return [rng.sample(range(512),10) for _ in range(n)]

def ordered(routes):
    queues=[[] for _ in range(512)]
    for i,ids in enumerate(routes):
        if len(set(ids))!=10 or len(ids)!=10 or min(ids)<0 or max(ids)>=512:
            raise ValueError('bad route')
        for k,expert in enumerate(ids):
            queues[expert].append(i*10+k)
    return queues

def dispatch(queues,bins,check=False):
    # A full panel can be followed by a narrower remainder. Each descriptor
    # owns a disjoint interval of exactly one expert's sorted rows.
    descriptors={j:[] for j in bins}
    for expert,rows in enumerate(queues):
        for start in range(0,len(rows),max(bins)):
            valid=min(max(bins),len(rows)-start)
            j=next(j for j in sorted(bins) if j>=valid)
            descriptors[j].append((expert,start,valid))
    padded=groups=panels=0
    if check:
        out=[None]*sum(map(len,queues))
    for j,d in descriptors.items():
        padded+=len(d)*j
        # W1 and W2 have 4096 and 768 output rows. Counts exclude empty
        # descriptors and are not the physical launch grid.
        groups+=len(d)*((4096+768)//LANES[j])
        panels+=len(d)
        if check:
            for e,start,valid in d:
                assert 0<valid<=j
                for row in queues[e][start:start+valid]:
                    assert out[row] is None
                    out[row]=e
    if check:
        assert all(out[row]==e for e,rows in enumerate(queues) for row in rows)
    return padded,panels,groups

def run(repeats=32):
    rng=Random(410041)
    for n,hot in itertools.product((512,1024,2048),(False,True)):
        costs=Counter()
        for trial in range(repeats):
            q=ordered(synthetic(n,rng,hot))
            for variant,bins in [('same',(J0[n],)),('two',BINS[n]),('all',tuple(LANES))]:
                padded,panels,groups=dispatch(q,bins,trial==0)
                assert padded>=n*10
                for name,val in zip(('pad','panels','groups'),(padded,panels,groups)):
                    costs[variant,name]+=val
        print(n,'hot' if hot else 'uniform')
        for variant in ('same','two','all'):
            def change(metric):
                return round(100*(costs[variant,metric]/costs['same',metric]-1),2)
            print(variant,'util_pct',round(100*n*10*repeats/costs[variant,'pad'],2),
                  'delta_pct (rows, panels, active groups)',*[change(x) for x in ('pad','panels','groups')])

def extreme():
    # Verify both the panel boundaries and the inverse permutation.
    for n in (1,15,16,17,31,32,33,47,48,49,63,64,65,127,128,129,1215,2048):
        q=ordered([list(range(10))]*n)
        for bins in (*BINS.values(),tuple(LANES)):
            dispatch(q,bins,True)
    for bad in ([1]*10,list(range(9)),list(range(9))+[512],[-1]+list(range(9))):
        try:
            ordered([bad])
        except ValueError:
            continue
        raise AssertionError('unsafe route')

if __name__=='__main__':
    extreme()
    run()
