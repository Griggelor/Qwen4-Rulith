"""I3 scalar reference. Only prior IDs cross steps. The score domain is uint32."""
import unittest
from test_index63 import bits, ordered_bits, selected


def filter_step(values,k,stride,capacity,current,previous=None):
    if k<=0 or stride<=0 or capacity<0:
        raise ValueError('invalid shape')
    n=len(values)
    def full(reason,extra=0,visited=0):
        return selected(list(enumerate(values)), k), reason, extra+n+visited, 0
    if n<k:
        return full('short')
    ids=set(range(0,n,stride))
    if previous is not None:
        epoch,prior=previous
        if current!=epoch:
            return full('epoch')
        if any(type(i)!=int or not 0<=i<n for i in prior):
            return full('id')
        ids.update(prior)
    if len(ids)<k:
        return full('sample')
    # Re-read current scores even for previous winners. Retain equality.
    minimum=ordered_bits(selected([(i,values[i]) for i in ids],k)[-1][1])
    keep=[]
    for i,b in enumerate(values):
        if ordered_bits(b)>=minimum:
            if len(keep)==capacity:
                return full('capacity',len(ids),i+1)
            keep.append((i,b))
    return selected(keep,k),'filtered',n+len(ids),8*len(keep)


class Filter63(unittest.TestCase):
    def test_equal_keys_and_exceptional(self):
        for v in (bits(1.0),bits(-0.0),bits(0.0),0xffc00001,0x7fc00003):
            values=[v]*2051
            out,reason,count,size=filter_step(values,2048,1,2051,(1,0))
            self.assertEqual((reason,count,size),('filtered',4102,2051*8))
            self.assertEqual(out,list(enumerate(values[:2048])))
            self.assertEqual(filter_step(values,2048,1,2050,(1,0)),(out,'capacity',6153,0))

    def test_rescore_and_deduplicate(self):
        values=[bits(float(i)) for i in range(16)]
        expected=selected(list(enumerate(values)),4)
        self.assertEqual(filter_step(values,4,4,16,2,(2,[0,1,1,2,3])),(expected,'filtered',23,13*8))
        for prior,reason in [((1,[1]),'epoch'),((2,[-1]),'id'),((2,[16]),'id'),(None,'sample')]:
            self.assertEqual(filter_step(values,4,8,16,2,prior),(expected,reason,16,0))
        self.assertEqual(filter_step(values,32,1,1,2)[1],'short')

    def test_long_context(self):
        for n in (131071,131072,131073,134073):
            cases=[bits(float('-inf')),0x7fc00004,bits(-0.),bits(0.),0xff800005]
            scores=[cases[i%5] if i%53==0 else bits(float((i*97)%2017)) for i in range(n)]
            expected=selected(list(enumerate(scores)),2048)
            for prev in (None,((1,9),list(range(n-2048,n)))):
                actual,reason,count,size=filter_step(scores,2048,32,n,(1,9),prev)
                self.assertEqual(actual,expected)
                self.assertEqual(reason,'filtered')
                self.assertGreater(count,n)
                self.assertTrue(8*2048<=size<=n*8)
