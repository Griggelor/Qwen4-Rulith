"""Offline-only P2/P3 planning model for a future wide HIP specialization.

No capacity, memory cost or speed is inferred from Gufo. Every non-legacy
width requires an explicit measured total cost and an explicit scratch bound.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Plan:
    lengths: tuple
    us: int
    peak: int

def choose(rows,cost,free,checkpoints=(),*,resident=False,text_only=True,capacity=2048):
    """Model the LAST contiguous text segment. Positions are relative to its start.
    Require all retained checkpoints to be actual boundaries, even after an
    optional wide plan is shortened. Return None if the segment is unmodelled.
    cost[n]=(measured_us, additional_bytes). Keep unknown values unavailable.
    """
    if not text_only or not 1<=rows<=12288 or free<0:return None
    stops=sorted(set(checkpoints)|{rows})
    if not all(0<x<=rows for x in stops):return None
    allowed=tuple(n for n,(time,extra) in cost.items() if
        0<n<=min(capacity,5632 if resident else 2048) and time>0 and 0<=extra<=free)
    plan=Plan((),0,0)
    start=0
    for stop in stops:
        best={0:Plan((),0,0)}
        for end in range(1,stop-start+1):
            for n in allowed:
                if n>end or end-n not in best:continue
                if n>4096 and (stop!=rows or end!=stop-start):continue
                old=best[end-n]
                duration,extra=cost[n]
                prior=best.get(end)
                if prior and (prior.us,prior.peak,len(prior.lengths)) <= (old.us+duration,max(old.peak,extra),len(old.lengths)+1):continue
                best[end]=Plan(old.lengths+(n,),old.us+duration,max(old.peak,extra))
        part=best.get(stop-start)
        if part is None:return None
        plan=Plan(plan.lengths+part.lengths,plan.us+part.us,max(plan.peak,part.peak))
        start=stop
    return plan

def descriptor(expert,first,live):
    if not 0<=expert<512 or not 1<=live<=64 or not 0<=first<=56320-live:
        raise ValueError('invalid wide tile')
    return expert | (first<<9) | ((live-1)<<25)

def decode(word):
    if not 0<=word<2**31:raise ValueError('reserved bit')
    e,p,n=word&511,(word>>9)&65535,(word>>25)+1
    if descriptor(e,p,n)!=word:raise ValueError('tile')
    return e,p,n
