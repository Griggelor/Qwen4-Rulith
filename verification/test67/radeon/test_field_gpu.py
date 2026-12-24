"""Private-log audit tests. Inputs are synthetic counters with no user content."""
import unittest
import json
from field_gpu import summarize

P1 = 'Q4R_P1_67 enqueue=1 rows=512 grids=1 tile=128 check=1'
P2 = 'Q4R_P2_67 enqueue=1 rows=512 pitch=64 lds=16384 short_lds=8192 check=1'
W1 = 'Q4R_E67 enqueue=1 route=w1 rows=3 slots=30 stride=10 check=1'
W2 = W1.replace('w1','w2')
GDP = 'Q4R_GDP67 rows=4 quantizations=1 offsets=0,3072,12288 stride=16896 parallel=1 checked=1'
INDEX = 'Q4R_INDEX67 parts=2 filter=1 rows=4 cols=134073 checked=1 candidate_bytes=65536'
HEAD = 'Q4R_HEAD67 enqueued=1 mode=2 bits=2 rows=262144 candidates=262144 native_draw=1'
H_OK = 'Q4R_HEAD67 check=1 sparse=0 winner=1 raw_mass=1.00000000 mismatches=0'
Q_OK = 'Q4R_CHECK67 route=qkv rows=512 values=8650752 equal=1'
CHECK = 'Q4R_RADEON67 profile=Check'


def timing(task, ms, tokens, gen):
    header = '0.00.123.456 I slot print_timing: id 0 | task %d | ' % task
    return [header+x for x in [
        f'prompt eval time = {ms:.2f} ms / {tokens} tokens (0.50 ms per token, {1000*tokens/ms:.2f} tokens per second)',
        f'       eval time = 2000.00 ms / {gen} tokens (25.00 ms per token, {(gen-1)/2:.2f} tokens per second)',
        f'      total time = {ms+2000:.2f} ms / {tokens+gen} tokens',
        f'Q4R_END64 req={task} cancelled=0 truncated=0',
        f'Q4R_END55 gen={gen} restores=0 replay=0 cancelled=0']]


class TestField(unittest.TestCase):
    def test_check(self):
        lines = [CHECK, 'Q4R_TRIAL67 requested=check graphs=off require_per_kernel_evidence=1',
            P1,P2,W1,W2,HEAD,GDP,INDEX,H_OK,Q_OK,
            'Q4R_INDEX67 parts=1 filter=1 rows=1 cols=131072 checked=1 candidate_bytes=0',
            'Q4R_CHECK67 route=w1 rows=3 values=122880 equal=1',
            'Q4R_CHECK67 route=w2 rows=3 values=23040 equal=1',
            'Q4R_CHECK67 route=paired rows=512 values=3932160 equal=1']
        r = summarize(lines+timing(101,1000,2000,81))
        self.assertFalse(r['invalid'])
        self.assertEqual(r['no_start_marker'],[])
        self.assertEqual(r['no_complete_comparison'],[])
        self.assertTrue(r['diagnostic_only'])
        self.assertEqual(r['paths']['P2']['equal_markers'],1)
        self.assertEqual(r['paths']['P1']['equal_shapes'],[512])
        self.assertEqual(r['modes']['index_split_filtered'],1)
        self.assertEqual(r['modes']['gdp_parallel'],1)

    def test_profile_is_not_execution(self):
        for name in ('Check','Fast','Prefill'):
            r = summarize(['Q4R_RADEON67 profile='+name])
            self.assertIn('P1',r['no_start_marker'])
            self.assertIn('P2',r['no_start_marker'])
        r = summarize([CHECK,P1,P1.replace('512','1024'),Q_OK])
        self.assertEqual(r['paths']['P1']['missing_check_shapes'],[1024])
        self.assertIn('P1',r['no_complete_comparison'])
        self.assertIn('P2',r['no_start_marker'])
        r = summarize(['Q4R_RADEON67 profile=Prefill',P1[:-1]+'0'])
        self.assertEqual(r['no_start_marker'],['P2'])
        self.assertFalse(r['diagnostic_only'])
        self.assertEqual(r['no_complete_comparison'],['P1','P2'])

    def test_rates(self):
        a,b = timing(3412567,1000,2000,81),timing(3412568,3000,3000,41)
        for profile in ('Fast','Prefill','Unmarked'):
            r = summarize(([] if profile=='Unmarked' else ['Q4R_RADEON67 profile='+profile])+
                          [P1[:-1]+'0']+a[:1]+b+a[1:])
            self.assertEqual(r['profile'],profile)
            self.assertFalse(r['diagnostic_only'])
            self.assertEqual(r['server_timings']['pp_tps'],1250.)
            self.assertEqual(r['server_timings']['tg_tps'],30.)
            self.assertNotIn('341256',json.dumps(r))
        self.assertTrue(summarize(['Q4R_TRIAL67 requested=check graphs=off'])['diagnostic_only'])

    def test_abort_fallback(self):
        private='PRIVATE_SENTINEL'
        r=summarize([CHECK,'Q4R_HEAD67 fallback=1 reason='+private,
                     'Q4R_INDEX67 mismatch=1 disabled=1 reference=1',
                     'Q4R_GDP67 mismatch=1 disabled=1 reference=1',
                     'Q4R_CHECK67 route='+private+' rows=3 values=1 equal=0',
                     'Q4R_HEAD67 check=1 sparse=0 winner=1 mismatches=1']+timing(1,1000,2000,81))
        self.assertIsNone(r['server_timings'])
        self.assertNotIn(private,json.dumps(r))
        self.assertEqual(r['fallbacks'],dict(head=1,INDEX67=1,GDP67=1))
        for line in (P1+' rows=512',INDEX.replace('65536','8'),GDP.replace('16896','0'),
                     W1.replace('30','33'),Q_OK[:-1]+'0',Q_OK.replace('8650752','5'),
                     'GGML_ABORT',CHECK,'Q4R_RADEON67 profile=Unknown'):
            self.assertTrue(summarize([CHECK,line])['invalid'])
        self.assertTrue(summarize(['Q4R_RADEON67 profile=Fast',Q_OK])['invalid'])

    def test_partial(self):
        a=timing(123,1000,2000,81)
        for lines in (a[:-1],a[1:],a[:1]+a,
                      [s.replace('cancelled=0','cancelled=1') for s in a],
                      [s.replace('truncated=0','truncated=1') for s in a],
                      [s.replace('40.00 tokens','40.50 tokens') for s in a]):
            self.assertIsNone(summarize(lines)['server_timings'])

    def test_modes(self):
        for profile in ('Parallel','Shadow','Shortlist'):
            r=summarize([f'Q4R_RADEON67 profile={profile} requested=1 graphs_off=1 costs_present=0'])
            self.assertFalse(r['invalid'])
            self.assertEqual(r['diagnostic_only'],profile=='Shadow')
        for name in ('Control','Prefill','Fast'):
            self.assertTrue(summarize([f'Q4R_RADEON67 profile={name} requested=0 graphs_off=0 costs_present=0'])['invalid'])
        self.assertTrue(summarize(['Q4R_RADEON67 profile=Control',P1[:-1]+'0'])['invalid'])

    def test_pairing(self):
        from compare import compare
        def report(name,ms,n=4096,flags=None):
            begin=f'Q4R_RADEON67 profile={name} requested=1 graphs_off=0 costs_present=0'
            starts=[] if name=='Control' else [s[:-1].replace('512','2048')+'0' for s in (P1,P2)]
            return summarize([begin]+(starts if flags is None else flags)+timing(101,ms,n,81))
        a,b=report('Control',2500),report('Prefill',2000)
        self.assertEqual(compare([a,b,b,a,a,b])['median_pp_rate_change_pct'],25.)
        for bad in ([a,b]*2,[a,a]*3,[a,report('Prefill',2000,4097)]*3,
                    [a,report('Prefill',2000,flags=[])]*3,
                    [a,report('Prefill',2000,flags=['Q4R_INHERITED67 key=X'])]*3):
            with self.assertRaises(ValueError):
                compare(bad)

    def test_plan(self):
        plan='Q4R_PP67 start=0 remain=2560 safe=1 profile=1 plan=1536 actual_limit=2048'
        r=summarize([plan,plan.replace('2048','1536')])
        self.assertEqual(r['p3']['changed_limit'],1)
        self.assertEqual(r['p3']['proposed_change'],2)
        self.assertTrue(summarize([plan.replace('safe=1','safe=0')])['invalid'])


if __name__=='__main__':
    unittest.main()
