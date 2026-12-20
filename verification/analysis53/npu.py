"""Aggregate Test53 counters from a single local run. Never echo log content."""
from collections import Counter
import json,re,sys

row=re.compile(r'Q4R_NPU53_GRAPH mode=(cpu-control|vitis) phase=(baseline|verify|split) '
               r'rows=(\d+) cols=(\d+) exact=(-1|0|1) hit=([01]) prepare_us=(\d+) '
               r'worker_us=(\d+) wait_us=(\d+) graph_us=(\d+) next=(baseline|verify|split|disabled)\b')

def summarize(lines):
    phases=Counter()
    sizes=Counter()
    times=Counter()
    modes=set()
    failures=checked=recovered=cache_hits=disabled=0
    ready=None
    for line in lines:
        if 'Q4R_NPU53_PROVIDER ' in line:
            m=re.search(r'Q4R_NPU53_PROVIDER vitis_ready=([01]) cpu_fallback=0\b',line)
            if not m: raise ValueError('incomplete provider record')
            ready=bool(int(m[1]))
        if 'Q4R_NPU53_RECOVER native_tile=1' in line: recovered+=1
        if 'Q4R_NPU53_GRAPH ' not in line: continue
        m=row.search(line)
        if not m: raise ValueError('incomplete graph record')
        mode,phase=m[1],m[2]
        modes.add(mode)
        if len(modes)>1: raise ValueError('mixed controls and production')
        n,c,exact,hit,prep,worker,wait,elapsed=map(int,m.groups()[2:10])
        if n<16 or n>512 or (mode=='vitis' and n%8): raise ValueError('invalid rows')
        if (phase=='baseline' and c) or (phase!='baseline' and c not in ((64,128) if mode=='vitis' else (32,64,128))):
            raise ValueError('invalid columns')
        if (phase=='verify')!=(exact>=0) or (exact==0 and m[11]!='disabled'):
            raise ValueError('inconsistent reference evidence')
        phases[phase]+=1
        sizes[f'{phase}/{n}x{c}']+=1
        times[phase]+=elapsed
        if phase=='verify':
            failures+=int(not exact)
            checked+=1
        if phase!='baseline': cache_hits+=hit
        disabled+=int(m[11]=='disabled')
    return dict(mode=next(iter(modes),'unobserved'),vitis_registered=ready,graphs=phases,
                shapes=sizes,graph_us_total=times,checks=checked,failed_checks=failures,
                native_recovery_attempts=recovered,session_hit_flags=cache_hits,disable_events=disabled,
                physical_execution='NOT_ESTABLISHED',end_to_end_speedup='NOT_ESTABLISHED')

if __name__=='__main__':
    with open(sys.argv[1],encoding='utf-8-sig',errors='replace') as stream:
        print(json.dumps(summarize(stream),indent=2,sort_keys=True))
