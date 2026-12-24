"""Purely synthetic cost table. No device performance assertion."""
import random
from itertools import accumulate
from wide69 import choose,descriptor,decode
# At 32768 the old offset collides with live-1. Real P2 caps at 20480.
assert (32768<<9)==1<<24
for n in (2048,4096,5632):
    for first in range(n*10):
        for live in (1,min(64,n*10-first)):
            e=(first*17)%512
            assert decode(descriptor(e,first,live))==(e,first,live)
for fields in ((512,0,1),(3,-1,1),(0,0,65),(0,56319,2),(0,0,0)):
    try:descriptor(*fields)
    except ValueError:pass
    else:raise AssertionError(fields)
table={512:(9,0),1024:(16,0),2048:(30,0),4096:(53,64),4608:(60,96),5632:(67,128)}
def plan(rows,free=128,**kw):
    return choose(rows,table,free,capacity=5632,resident=True,**kw)
assert choose(4096,table,128,resident=True).lengths==(2048,2048)
assert choose(4096,table,128,capacity=5632).lengths==(2048,2048)
assert plan(4096,63).lengths==(2048,2048)
assert plan(4096,64).lengths==(4096,)
assert plan(5632).lengths==(5632,)
assert plan(5632,0).peak==0
assert plan(4608,text_only=False) is None
assert plan(2049) is None
assert plan(5632,checkpoints=(6144,)) is None
assert plan(5632,checkpoints=(512,)).lengths[0]==512
assert 5632 not in plan(6144,checkpoints=(5632,)).lengths
gen=random.Random(1151)
for _ in range(512):
    size=gen.randint(1,24)
    stops=set(512*gen.randint(1,size) for _ in range(gen.randrange(6)))
    free=gen.randrange(160)
    p=plan(size*512,free,checkpoints=stops)
    assert sum(p.lengths)==size*512 and stops<=set(accumulate(p.lengths))
    assert max(p.lengths[:-1],default=0)<=4096 and p.peak<=free
    assert p.us==sum(table[n][0] for n in p.lengths)
print('PASS69 wide descriptor, scratch, final-only, residency, 512 checkpoint plans (offline)')
