import unittest
import campaign as c
from test_analyze import BUILD,log

def record(variant):
    rows=list(log(gen=512,pp=131072,ms=10000))
    rows[2:2]=[f'Q4R_TEST62 build={BUILD} enabled=1',f'Q4R_VARIANT63 profile={variant} requested=1',
        'Q4R_NANO_PREFILL62 dispatch=1','Q4R_MTP62 dense=1',
        f'Q4R_NANO62 admission=bounded active={int(variant=="Duo")} table=1 sampled_table=1 table_opt_in={int(variant=="Duo")} qscale=0',
        'Q4R_NANO62 execution proposed=1 source=mtp replay=0']
    if variant=='Duo': rows.insert(3,'Q4R_NANO60_CHOICE width=2 cap=3')
    elif variant!='PP': rows.insert(3,'Q4R_'+variant.upper()+'63 dispatch=1')
    return dict(report=c.analyze.summarize(rows,BUILD), private=dict({k:'SECRET' for k in c.KEYS},
        context_capacity=262144, media_count_and_geometry=0, seed_status='adaptive_default'),
        checks={k:True for k in 'loaded fresh_slot no_resume no_truncation no_retry no_spill no_loop parity_checked task_correct unchanged_except_profile'.split()},
        measurements={'ttft_ms':45,'peak_bytes':5000})

class Campaign(unittest.TestCase):
    def test_isolated(self):
        for name in c.PROFILE:
            result=c.compare([record('PP'),record(name)]*3,BUILD)
            self.assertNotIn('SECRET',str(result))
            self.assertTrue(result['more_pairs_if_overlap'])
            self.assertEqual(result['status'],'UNQUALIFIED')
            self.assertEqual(result['same_run_threshold_counts']['2000_50'],3)
            self.assertEqual(result['same_run_threshold_counts']['2500_100'],0)
    def test_mismatch(self):
        for section,k,v in [('private','seed_status','changed'),('checks','no_spill',False),
                            ('report','diagnostic',True),('report','variant','PP'),('measurements','ttft_ms',None)]:
            data=[record(x) for x in ('PP','Duo')*3]
            data[-1][section][k]=v
            with self.assertRaises(ValueError): c.compare(data,BUILD)
    def test_require_proof(self):
        data=[record(x) for x in ('PP','Index')*3]
        data[-1]['report']['requests'][0]['route_seen_by_end']['index63_dispatch_seen']=False
        with self.assertRaises(ValueError): c.compare(data,BUILD)
    def test_lexicon_and_fenced(self):
        rows=list(log())
        rows[3:3]=['Q4R_ROUND36 source=lexicon width=1 rounds=2 offered=2 kept=1 through_us=20',
            'Q4R_ROUND36 source=target width=0 rounds=1 offered=0 kept=0 through_us=30',
            'Q4R_MTP62 fenced=1 target_wait_us=2 get_us=1 draft_submit_us=4 draft_wait_us=7 copy_us=3']
        result=c.analyze.summarize(rows,BUILD)
        self.assertTrue(result['diagnostic'])
        self.assertEqual(result['source_accounting'],'MATCH')
        self.assertEqual(result['counts']['fenced_draft_wait_us'],7)
