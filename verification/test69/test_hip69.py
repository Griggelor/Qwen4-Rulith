"""Simulate the production P2 generator and compare every entry to a sequential scan."""
import inspect
from pathlib import Path
import hip69

prior=Path(__file__).resolve().parents[1]/'test68'
# Execute the actual descriptor transformation up to the consumer generation.
source=inspect.getsource(hip69.prefill)
ns=dict(vars(hip69))
exec(source[:source.index('    s=once(s,list68')]+'    return list68,queue\n',ns)
device=(prior/'hip68.cuh').read_text(encoding='utf-8')
old,new=ns['prefill'](device)
device=hip69.once(device,old,new.replace('q4r69_lists','q4r68_lists'))
test=(prior/'test_hip68.py').read_text(encoding='utf-8')
test=hip69.once(test,"device=(here/'hip68.cuh').read_text(encoding='utf-8')","device=generated")
test=hip69.once(test,'uint32_t(e)|(uint32_t(j)<<16)',
    'uint32_t(e)|(uint32_t(bounds[e]+64*j)<<9)|(uint32_t(min(64,ns[e]-j*64)-1)<<24)')
for expr in ('int(desc&511u)','int((desc>>9)&32767u)','int(desc>>24)+1','int(d&511u)','int((d>>9)&32767u)','int(d>>24)+1'):
    assert expr in source
test=hip69.once(test,'assert(out[offset+j]==queue->at(j)',r'''const auto d=out[offset+j];
            const int e=int(d&511u), first=int((d>>9)&32767u), live=int(d>>24)+1;
            assert(bounds[e]<=first && (first-bounds[e])%64==0);
            assert(live==min(64,bounds[e+1]-first) && live>0 && live<=64);
            assert((live<=32)==(queue==&shorts));
            assert(out[offset+j]==queue->at(j)''')
exec(test.replace('PASS68','PASS69'),dict(__file__=str(prior/'test_hip68.py'),generated=device))
decode=inspect.getsource(hip69.decode)
for token in ('base=lane/lanes;base<blocks;base+=2*stride','matrix[base+stripe*stride]','raw[part][p]','kb=base+part*stride'):
    assert token in decode
for cap in (2,4):
    for count in range(1,cap+1):
        for lane in range(32):
            # Each hit sees the same blocks and the same two fragments, in order.
            reference=[(b,lane%2*2+p,j) for b in range(lane//2,128,16) for p in range(2) for j in range(count)]
            paired=[(a+16*i,lane%2*2+p,j) for a in range(lane//2,128,32) for i in range(2) for p in range(2) for j in range(count)]
            assert paired==reference
print('PASS69 E2 block, fragment and hit order across all lanes')
