import unittest
from fractions import Fraction
from candidates_r6 import (Shadow, bucket, mixed, pattern_counts, WINDOW, CACHE_SLOTS,
                           CANDIDATES, MAX_COUNT)
from reference import Proposal, State, verify_chain

class ShadowTests(unittest.TestCase):
    def test_segmented_lookup_and_boundaries(self):
        s = Shadow(); pattern = tuple(range(16)); s.confirm(pattern + (90,91,92) + pattern)
        self.assertEqual(s.lookup(), ((90,91,92),16))
        self.assertEqual(s.lookup(1), ((90,),16))
        for boundary in ('role','media','tool','thought','rewind','reset','slot'):
            with self.subTest(boundary=boundary):
                s.boundary(); s.confirm(pattern)
                self.assertEqual(s.lookup(), ((),0))
        with self.assertRaises(ValueError): s.lookup(0)
        with self.assertRaises(ValueError): s.confirm((True,))
        s.confirm(range(WINDOW+10)); self.assertEqual(len(s.history), WINDOW)

    def test_cache_isolation_collisions_and_counting(self):
        s = Shadow(); key = tuple(range(8)); s.confirm(key)
        s.observe(key, [10,10,11], True); s.observe(key,[11,12],False)
        self.assertEqual(s.candidates(key), ((10,1,0),(11,1,1)))
        self.assertEqual(s.candidates(key,True), ((11,1,1),(10,1,0),(12,0,1)))
        s.observe(key,[13,14],True)
        self.assertLessEqual(len(s.cache[bucket(key)][1]),CANDIDATES)
        # Find two distinct keys mapping to the same fixed slot.
        seen = {}; pair = None
        for i in range(CACHE_SLOTS+1):
            k = (0,0,0,0,0,0,0,i); b = bucket(k)
            if b in seen: pair=(seen[b],k); break
            seen[b]=k
        self.assertIsNotNone(pair)
        a,b = pair
        s.boundary(); s.confirm(a); s.observe(a,[77],True)
        s.confirm(b); s.observe(b,[88],True)
        self.assertEqual(s.candidates(b),((88,1,0),))
        s.confirm(a); self.assertEqual(s.candidates(a),())
        self.assertLessEqual(len(s.cache),CACHE_SLOTS)
        with self.assertRaises(ValueError): s.observe(a,[1,2,3,4,5],True)
        with self.assertRaises(ValueError): s.candidates(b)
        s.boundary(); s.confirm(a); self.assertEqual(s.candidates(a),())

    def test_two_slots_and_cache_invalidation(self):
        a, b = Shadow(), Shadow()
        key = tuple(range(8))
        for slot in (a, b): slot.confirm(key)
        a.observe(key, [10], True); b.observe(key, [20], False)
        self.assertEqual(a.candidates(key), ((10,1,0),))
        self.assertEqual(b.candidates(key, True), ((20,0,1),))
        prepared = a.prepare([(9,)])[0]
        a.observe(key, [10], True); a.confirm([9])
        self.assertEqual(a.consume(prepared), ())
        a.boundary()
        self.assertEqual(b.candidates(key, True), ((20,0,1),))

    def test_saturated_counter(self):
        s=Shadow(); k=tuple(range(8)); s.confirm(k); s.observe(k,[10],True)
        s.cache[bucket(k)][1][10][0]=MAX_COUNT
        s.observe(k,[10],True)
        self.assertEqual(s.candidates(k)[0][1],MAX_COUNT)

    def test_async_exact_confirm_and_stale(self):
        s=Shadow(); prefix=tuple(range(8)); s.confirm(prefix+(8,9,10,99)+prefix[:-1])
        a,b=s.prepare([(7,), (42,)])
        self.assertEqual(a.continuation,(8,9,10))
        s.confirm([7]); self.assertEqual(s.consume(a),(8,9,10)); self.assertEqual(s.consume(a),()); self.assertEqual(s.consume(b),())
        old=s.prepare([(5,)])[0]; s.boundary(); s.confirm([5]); self.assertEqual(s.consume(old),())
        old=s.prepare([(6,)])[0]; s.confirm([6,7]); self.assertEqual(s.consume(old),())
        with self.assertRaises(ValueError): s.prepare([(1,), (2,), (3,)])

    def test_never_return_current_query_or_future(self):
        s=Shadow(); s.confirm(range(8)); self.assertEqual(s.lookup(),((),0))
        s.confirm(range(8)); self.assertEqual(s.lookup(),((),0))
        s=Shadow(); s.confirm(range(7)); p=s.prepare([(7,)])[0]
        self.assertEqual(p.continuation,())

    def test_mixed_and_each_rejection(self):
        for count in (1,2):
            p=tuple(Proposal(i,'mtp',((i,Fraction(1)),)) for i in range(count))
            chain=mixed(p,[8,9,10]); self.assertEqual(len(chain),3)
            for matches in range(4):
                draws=[x.token for x in chain[:matches]]+[99]+[99]*(3-matches)
                state,out,pending,reason=verify_chain(State(),chain,draws)
                self.assertEqual(len(out),matches+1)
                self.assertEqual(reason,'bonus' if matches==3 else 'mismatch')
                self.assertEqual(state.kv,tuple(x.token for x in chain[:matches]))
        with self.assertRaises(ValueError): mixed([],[])
        with self.assertRaises(ValueError): mixed([Proposal(1,'text',((1,Fraction(1)),))],[])

    def test_patterns_only_with_explicit_guards(self):
        seq=[1,1,2,1,2]
        self.assertEqual(pattern_counts(seq)['repeat'],0)
        self.assertEqual(pattern_counts(seq,safe_text=True,numeric_values=[1,2,3])['numeric'],0)
        x=pattern_counts(seq,safe_text=True,numeric_values=[1,2,3],tokenizer_validated=True)
        self.assertEqual(x,{'repeat':1,'cycle':1,'numeric':1})

if __name__ == '__main__': unittest.main()
