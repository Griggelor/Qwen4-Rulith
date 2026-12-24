"""Exact rational replay for the one-correct-token HTTP task, independent of the C++."""
from fractions import Fraction

def replay(rows):
    # Every width kept just the first token. Both yield estimates thus give
    # exactly two steps. The only possible distinction is the measured time.
    samples={k:[] for k in (2,3,5)}
    old={2:[],5:[]}
    def avg(a):
        return Fraction(sum(a),len(a))
    def faster(a,b):return 20*a<19*b
    flips=[]
    probes=[]
    refresh=0
    legal=0
    regular=0
    direct=0
    for i,r in enumerate(rows,1):
        assert r['round']==i and r['keep']==1 and r['route']==1 and r['match']==4
        # The old rule suppresses exceptionally slow measurements.
        base=5
        if len(old[5])>=6:
            direct+=1
            if direct%8 and (len(old[2])<4 or faster(avg(old[2]),avg(old[5]))):
                base=2
        selected=base
        probe=False
        if len(samples[5])>=6:
            if min(len(samples[2]),len(samples[3]))<2:
                selected=min((2,3),key=lambda w:len(samples[w]))
                probe=True
            else:
                legal+=1
                if legal%16==0:
                    selected=(5,3,2)[refresh%3]
                    refresh+=1
                    probe=base!=selected
                if not probe:
                    regular+=1
                    # Compare exact fractions, excluding one extreme at
                    # either end against a change. No future rows enter.
                    ref=sorted(samples[base])
                    limit=Fraction(19,20)*avg(ref[:-1])
                    for w in (2,3,5):
                        if w==base or not faster(avg(samples[w]),avg(ref)): continue
                        stress=avg(sorted(samples[w])[1:])
                        if stress<limit:
                            selected=w
                            limit=stress
        assert r['width']==selected,(i,r['width'],selected)
        if selected!=base:
            (probes if probe else flips).append([i,base,selected])
        us=r['us']
        assert 0<us<2000000
        samples[selected].append(us)
        if selected in old:
            a=old[selected]
            if len(a)<4 or us<=3*avg(a):
                if len(a)<32:a.append(us)
                else:a[:]=[(31*avg(a)+us)/32]*32
    return dict(replayed=len(rows),regular=regular,changes=flips,probes=probes)
