"""Mutation checks on the non-exported CPU job log, passed via stdin."""
import sys
from field_fixture import audit

def run(log):
    good=audit(log.splitlines())
    assert good['prior']['totals']['rounds']>0
    for old,new in [('Q4R_STEP72 req=0','Q4R_STEP72 req=9'),('Q4R_LOAD72 options=1','Q4R_LOAD72 options=2'),
                    ('Q4R_STEP72 req=0 round=1 route=1','Q4R_STEP72 req=0 round=1 route=2'),
                    ('Q4R_COPY72 req=0 enabled=0 weak=0','Q4R_COPY72 req=0 enabled=0 weak=1')]:
        assert old in log
        try:audit(log.replace(old,new,1).splitlines())
        except (ValueError,KeyError,AssertionError):continue
        raise AssertionError('counter injection was accepted')
    print('PASS72 four synthetic log mutations')
if __name__=='__main__':run(sys.stdin.read())
