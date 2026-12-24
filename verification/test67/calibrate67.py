"""Generate measured P3 costs from homogeneous text-only PP_TIME67 samples."""
from collections import defaultdict
import re,statistics,sys
pattern=re.compile(r'Q4R_PP_TIME67 first=(\d+) last=(\d+) rows=(\d+) final=([01]) us=(\d+)(?!\d)')
def profile(lines,min_samples=3):
    buckets=defaultdict(list)
    for line in lines:
        match=pattern.search(line)
        if not match: continue
        first,last,n,final,us=map(int,match.groups())
        if not (1<=n<=2048 and last-first+1==n and 0<us<=99999999): continue
        buckets[n,final].append(us)
    costs={k:round(statistics.median(v)) for k,v in buckets.items() if len(v)>=min_samples}
    if (2048,0) not in costs: raise ValueError('Missing nonterminal 2048 baseline')
    if not any(k[1] for k in costs): raise ValueError('Missing terminal measurements')
    if len(costs)>400: raise ValueError('Narrow workload to a single context band')
    return ','.join(f'{n}:{costs.get((n,0),0)}:{costs.get((n,1),0)}' for n in sorted({k[0] for k in costs}))
def test():
    samples=[f'Q4R_PP_TIME67 first=1 last={n} rows={n} final={flag} us={us}'
        for n,flag in [(2048,0),(512,1),(1024,1),(1536,0)] for us in (210,9999999,190)]
    samples+=['Q4R_PP_TIME67 first=1 last=1 rows=2048 final=0 us=1']*10
    assert profile(samples)=='512:0:210,1024:0:210,1536:210:0,2048:210:0'
    for b in ([],samples[:3],samples[1:]):
        try: profile(b)
        except ValueError: continue
        raise AssertionError('missing reference')
    print('PASS67 measured medians, invalid rows, minimum sample count')
if __name__=='__main__':
    if sys.argv[1:] == ['--self-test']: test()
    else: print('Q4R_PP_COST67='+profile(sys.stdin))
