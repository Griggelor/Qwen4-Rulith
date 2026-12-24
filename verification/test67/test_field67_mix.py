"""Anonymous synthetic markers only."""
import json
import unittest
from field67_mix import summarize
from test_field66 import RUN

CHAIN='Q4R_CHAIN67 req=123456 round=1 requested=3 prefix=1 tail=1 kept=1 origin=1 match=4 through_us=42\n'
REPORT=('Q4R_MIX67 req=123456 enabled=1 shadow=0 after=1 adaptive=0 recycle=1 rejected=0 '
        'probes1=3 probes2=0 hits1=1 hits2=0 mixed=1 prefix=1 prefix_kept=1 reached=1 tail=1 kept=0 '
        'declines=0 shortened=0 direct_declines=0 confirmed=12 rejects=0 collisions=1 evicted=0 recycled=0 '
        'rejected_offers=0 layout_probes=1 layout_hits=1 repeats=1 cycles=0\n')


class Mix(unittest.TestCase):
    def test_partition(self):
        data=summarize((RUN+CHAIN+REPORT).splitlines())
        self.assertNotIn('123456',json.dumps(data))
        self.assertNotIn('PRIVATE',json.dumps(data))
        counts=data['mix67']['counters']
        self.assertEqual((counts['kept'],counts['reached']),(0,1))
        rows=data['mix67']['shapes']
        self.assertEqual([x['source'] for x in rows],['direct','mixed_suffix','target'])
        self.assertEqual(sum(x['offered'] for x in rows),data['totals']['drafted'])

    def test_observer(self):
        row=REPORT.replace('shadow=0','shadow=1').replace('mixed=1 prefix=1 prefix_kept=1 reached=1 tail=1',
            'mixed=0 prefix=0 prefix_kept=0 reached=0 tail=0')
        data=summarize((RUN+row).splitlines())['mix67']
        self.assertEqual(data['counters']['observers'],1)
        self.assertEqual([x['source'] for x in data['shapes']],['direct','mtp','target'])

    def test_bank(self):
        for i,k in ((2,'recycled'),(3,'rejected_offers')):
            r=REPORT.replace(k+'=0',k+'=1').replace('rejected=0','rejected=1').replace('rejects=0','rejects=2')
            c=CHAIN.replace('origin=1 match=4',f'origin={i} match=8')
            self.assertEqual(summarize((RUN+c+r).splitlines())['mix67']['counters'][k],1)

    def test_failed_checks(self):
        for a,b in [('requested=3','requested=1'),('match=4','match=3'),('match=4','match=33'),
                    ('mixed=1','mixed=0'),('hits1=1','hits1=0'),('shadow=0 after','shadow=1 after'),
                    ('origin=1','origin=3'),('probes2=0','probes2=1'),('reached=1','reached=0'),
                    ('through_us=42','through_us=oops'),('replay=0','replay=1'),
                    ('rejected=0','rejected=2'),('adaptive=0','adaptive=2'),('after=1','after=2'),
                    ('layout_hits=1','layout_hits=3'),('prefix_kept=1','prefix_kept=2'),
                    (CHAIN,''),(CHAIN,CHAIN+CHAIN),(REPORT,''),(REPORT,REPORT+REPORT)]:
            with self.subTest(a=a), self.assertRaises((ValueError,KeyError)):
                summarize((RUN+CHAIN+REPORT).replace(a,b).splitlines())

if __name__=='__main__': unittest.main()
