"""Read the successful CPU job log locally. Output only bounded aggregate counters."""
from pathlib import Path
import collections,json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'analysis49'))
from reconcile import parse,require

def verdict(lines):
    lines=[re.sub(r'^\S+Z ','',s.rstrip()) for s in lines]
    begin=lines.index('CASE default')
    end=lines.index('CASE sampled-explicit-seed',begin)
    reports=parse(lines[begin:end])
    require(len(reports)==16,'expected 16 greedy controls')
    sums=collections.Counter()
    for r in reports:
        for k in ('offered','kept','proposals','rounds','generated','outside_timed_rounds','copies','exact'):
            sums[k]+=r.get(k,0)
    require(sums['generated']==512,'bad output coverage')
    rows=[list(map(int,l.split()[1:])) for l in lines if re.fullmatch(r'BRANCH52 (?:\d+ ){6}\d+',l)]
    require(rows and all(ok and 0<=a<=w and 0<=b<=w and chosen==int(b>a) and width==(max(a,b) or w)
                         for ok,w,a,b,chosen,width,us in rows),'bad branch result')
    require(any(r[4] for r in rows),'missing branch switch')
    marks=['PASS Test53 graph, target tokens and five vetoes','PASS server fork, B selected','PASS prefill graph and greedy parity',
           'PASS changed prefix, removal, interrupted stream and restart parity',
           'PASS restart reuse, edited suffix, cold parity, corruption fallback and opt-out controls',
           'PASS CPU GGUF load incoai','PASS CPU GGUF load skeggsguy','PASS sampled-explicit-seed exclusion']
    for m in marks: require(any(l.startswith(m) for l in lines),'missing '+m)
    restored=sum('Q4R_DISK52 restored 2048 tokens' in l for l in lines)
    require(restored==2,'expected two distinct restarts')
    hits=[list(map(int,m.groups())) for l in lines for m in re.finditer(
        r'Q4R_NPU52_CALLBACK mode=cpu-control k=(\d+) m=(\d+) n=(\d+) executed=1 exact=(\d+) fallback=(\d+)',l)]
    require(hits and all(e+f==1 for k,m,n,e,f in hits),'invalid projection result')
    new=[int(e) for line in lines for e in re.findall(r"Q4R_NPU53_GRAPH mode=cpu-control phase=verify rows=\d+ cols=\d+ exact=([01])",line)]
    require(new,"missing Test53 graph execution")
    return dict(control_requests=len(reports),totals=sums,branch_calls=len(rows),alternative_won=sum(r[4] for r in rows),
                disk_restarts_with_2048=restored,cpu_projection_calls=len(hits),cpu_projection_fallbacks=sum(x[-1] for x in hits),
                checked53=len(new),mismatch53=new.count(0),actual_npu='NOT_RUN',actual_flash_trio='NOT_RUN',studio='NOT_RUN')
if __name__=='__main__':
    print(json.dumps(verdict(Path(sys.argv[1]).read_text(encoding='utf-8-sig',errors='replace').splitlines()),indent=2))
