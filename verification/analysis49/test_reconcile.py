"""Numerical controls only; no server texts needed."""
from reconcile import parse

source="""Q4R_CONTROL46 mode=2 pause=0 muse=0 fit=0 limit=7 compat=0 lex=1 phrase=1 suffix=1
Q4R_REALTIME45 active=1 model=2 dict=1 advanced=0 shadow=0 flash_df=0
Q4R_REQUEST gen=5 drafted=3 accepted=2 verifies=1
Q4R_SEARCH45 calls=2 us=77 skipped=0 skip=0 counter=0 consensus=0 restores=0
Q4R_ROUTE45 source=0 requested=0 rounds=1 offered=0 kept=0 emitted=1 us=18
Q4R_ROUTE45 source=3 requested=3 rounds=1 offered=3 kept=2 emitted=3 us=83
Q4R_TLAR40 model=muse searches=1
"""
source+=''.join(f'Q4R_TLAR40 variant={i} offered=1 complete=1 incomplete=0\n' for i in range(4))
assert parse(source.splitlines())[0]['exact']==1
cases=[('shadow=0','shadow=1'),('mode=2','mode=0'),('source=3','source=6'),('accepted=2','accepted=1'),
       ('offered=3','offered=4'),('complete=1','complete=0'),('variant=3','variant=2'),
       ('source=3','source=1'),('limit=7','limit=2'),('calls=2','calls=0'),('Q4R_REQUEST','MISSING'),('verifies=1','verifies=2'),('gen=5','gen=3')]
for old,new in cases:
    try: parse(source.replace(old,new).splitlines())
    except (ValueError,KeyError): pass
    else: raise AssertionError((old,new))
print('PASS valid request and',len(cases),'invalid cases')
