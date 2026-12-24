"""Inject errors into synthetic CI evidence only. No raw logs are committed."""
import sys,re
from reconcile73 import audit

def run(log):
    good=audit(log)
    assert good['extra73']['COPY73_eligible']==42
    replacements=[('Q4R_STEP72 req=0','Q4R_STEP72 req=9'),('Q4R_LOAD72 options=1','Q4R_LOAD72 options=2'),
        ('Q4R_STEP72 req=0 round=1 route=1','Q4R_STEP72 req=0 round=1 route=2'),
        ('Q4R_COPY72 req=0 enabled=0 weak=0','Q4R_COPY72 req=0 enabled=0 weak=1'),
        ('BEGIN73_COST',''),('END73_COST',''),('PASS73_COST',''),
        ('eligible=42 probes=','eligible=43 probes='),('pairs=0 proposed=0 selected=0','pairs=0 proposed=0 selected=1'),
        ('round=43 route=1 width=4','round=43 route=1 width=3')]
    for old,new in replacements:
        assert old in log,old
        try:audit(log.replace(old,new,1))
        except (ValueError,KeyError,AssertionError):continue
        raise AssertionError('counter injection was accepted: '+old)
    # Keep every histogram, sum and elapsed time per width intact. Swap
    # only which decision and cost appeared in rounds 11 and 14.
    prefix,tail=log.split('BEGIN73_COST')
    rows=[re.search(r'Q4R_STEP72 req=\d+ round='+str(i)+r' route=1 (.*)',tail) for i in (11,14)]
    a,b=[r[1] for r in rows]
    assert a!=b
    for r,value in reversed(list(zip(rows,(b,a)))):
        tail=tail[:r.start(1)]+value+tail[r.end(1):]
    try:audit(prefix+'BEGIN73_COST'+tail)
    except AssertionError:pass
    else:raise AssertionError('order swap was accepted')
    print('PASS73',len(replacements),'damaged synthetic logs and one sum-preserving order swap rejected')
if __name__=='__main__':run(sys.stdin.read())
