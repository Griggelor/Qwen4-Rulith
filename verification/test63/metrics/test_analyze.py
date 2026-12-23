import io
import unittest
import analyze as a

BUILD = 'a' * 40

def log(gen=4, cached=0, pp=8, verifies=2, ms=50):
    ctx = cached + pp + gen - 1
    yield 'general.architecture nemochonk\n'
    yield f'Q4R_TEST63 build={BUILD} enabled=1\n'
    yield 'Q4R_ENGINE55 slots=1 batch=2048 ubatch=2048\n'
    yield f'Q4R_REQUEST gen={gen} drafted=2 accepted=1 verifies={verifies} restores=0 ctx={ctx} cached={cached} pp={pp} clone_kept={verifies} clone_skipped=0 pp_ms=20 gen_ms={ms}\n'
    yield f'Q4R_END55 cancelled=0 gen={gen} drafted=2 accepted=1 verifies={verifies} restores=0 stream_through={gen} stop=1 replay=0\n'

class AnalysisTests(unittest.TestCase):
    def test_field62_reference(self):
        r = a.rates([{'gen':2827,'verifies':1321,'gen_ms':91021.545}] + [{'gen':1,'verifies':0,'gen_ms':0}] * 6)
        self.assertAlmostEqual(r['Y'], 2826/1321)
        self.assertAlmostEqual(r['C_ms'], 68.904, places=3)
        self.assertAlmostEqual(r['TG_tps'], 31.05, places=2)
    def test_short_zero_and_cache(self):
        r = a.summarize(log(gen=1, cached=12, verifies=0, ms=0), BUILD)
        self.assertEqual(r['rates']['following_tokens'], 0)
        self.assertIsNone(r['rates']['Y'])
        self.assertIsNone(r['rates']['TG_tps'])
        self.assertIsNone(r['rates']['ttft_ms'])
        self.assertEqual(r['requests'][0]['cached'], 12)
        self.assertEqual(r['status'], 'UNQUALIFIED')
    def test_round63_and_private_data(self):
        rows = list(log())
        rows.insert(3, 'Q4R_ROUND63 req=827 round=1 source=1 offered=1 accepted=1 following=2 rows=2 ctx=55\n')
        rows.insert(4, 'Q4R_ROUND63 req=827 round=2 source=2 offered=1 accepted=0 following=1 rows=2 ctx=55\n')
        rows.insert(5, 'Q4R_MEMORY63 phase=3 rows=2048 host_free_mib=-1 commit_free_mib=42 hip_free_mib=-1 local_budget_mib=81000 local_used_mib=76000 note=hello\n')
        result = a.summarize(rows, BUILD)
        self.assertEqual(result['round63_accounting'], 'MATCH')
        self.assertEqual(result['memory_samples_mib'][0]['host_free_mib'], None)
        self.assertNotIn('827', str(result))
        self.assertNotIn('hello', str(result))
    def test_dual_markers_and_gpu_fields(self):
        rows = list(log())
        rows.insert(2, f'Q4R_TEST62 build={BUILD} enabled=1\n')
        rows.insert(4, 'Q4R_MIX63 schema=1 depth=1 attempts=3 hits=2 agrees=1\n')
        rows.insert(5, 'Q4R_MIX63 schema=1 depth=1 attempts=5 hits=3 agrees=2\n')
        rows.insert(6, 'Q4R_GPU62 invalid=0 limited=0 index_us=1 topk_us=0 mask_us=0 fa_us=0 moe_us=8 gdn_us=0 other_us=0 head_us=3 w1_us=2 w2_us=4 span_us=10\n')
        result = a.summarize(rows, BUILD)
        self.assertEqual(result['p0_gpu_diagnostic']['raw_sample_us']['w1_us'], 2)
        self.assertTrue(result['diagnostic'])
        self.assertEqual(result['mix63_cumulative_by_depth'][1]['attempts'], 5)
        rows.insert(2, f'Q4R_TEST62 build={BUILD} enabled=1\n')
        with self.assertRaises(ValueError): a.summarize(rows, BUILD)
    def test_bad_round_and_incomplete(self):
        rows = list(log())
        rows.insert(3, 'Q4R_ROUND63 req=1 round=1 source=1 offered=1 accepted=2 following=1 rows=2 ctx=0\n')
        with self.assertRaises(ValueError): a.summarize(rows, BUILD)
        with self.assertRaises(ValueError): a.summarize(list(log())[:-1], BUILD)
    def test_diagnostics(self):
        rows=list(log())
        rows[3:3]=['Q4R_VARIANT63 profile=Trace set=5 requested=1 matched=5',
            'Q4R_EXPERT63 graph=123 ordinal=0 rows=2 u=13 valid=1 m1=6 m2=7 m3=0 m4=0 m5=0 m6=0 m7=0 m8=0',
            'Q4R_EXPERT63 graph=124 ordinal=0 rows=1 u=13 valid=1 m1=6 m2=7 m3=0 m4=0 m5=0 m6=0 m7=0 m8=0',
            'Q4R_INDEX63 dispatch=1 rows=4 cells=131072','Q4R_GATHER63 supported=1 requested=1',
            'Q4R_IMAGE62 rows=7017 status=0 spec_us=500']
        r=a.summarize(rows,BUILD)
        self.assertEqual(r['expert63_by_rows']['2']['unique_total'],13)
        self.assertEqual(r['counts']['expert_discarded'],1)
        self.assertEqual(r['requests'][0]['image_rows'],7017)
        self.assertIn('index63_dispatch_seen',r['observed'])
        self.assertNotIn('gather63_dispatch_seen',r['observed'])
        self.assertTrue(r['diagnostic'])
    def test_zero_and_direct(self):
        rows=list(log(gen=5))
        rows[1]=rows[1].replace('enabled=1','enabled=0')
        rows.insert(2,f'Q4R_TEST62 build={BUILD} enabled=1')
        self.assertEqual(a.summarize(rows,BUILD)['observed']['enabled'],0)
        rows=list(log(gen=5))
        rows[3:3]=['Q4R_ROUND63 req=91 round=1 source=1 offered=1 accepted=1 following=2 rows=2 ctx=55 replay=0',
                   'Q4R_ROUND63 req=91 round=2 source=2 offered=1 accepted=0 following=1 rows=2 ctx=57 replay=0',
                   'Q4R_ROUND63 req=91 round=3 source=0 offered=0 accepted=0 following=1 rows=1 ctx=58 replay=0']
        r=a.summarize(rows,BUILD)
        self.assertEqual(r['all_rounds63']['Y'],4/3)
        self.assertEqual(r['round63_sources']['direct']['rounds'],1)
        self.assertEqual(r['rates']['rounds'],2)
        del rows[4]
        self.assertIsNone(a.summarize(rows,BUILD)['all_rounds63'])
    def test_complete_and_grouped_rounds(self):
        rows = list(log(gen=5))
        rows[3:3] = ['Q4R_VARIANT63 profile=Complete set=8 requested=1 matched=8',
            'Q4R_ROUND63 req=987654 round=1 source=1 offered=1 accepted=1 following=2 rows=2 ctx=55 replay=0',
            'Q4R_ROUND63 req=987654 round=2 source=2 offered=1 accepted=0 following=1 rows=2 ctx=131072 replay=0',
            'Q4R_ROUND63 req=987654 round=3 source=0 offered=0 accepted=0 following=1 rows=1 ctx=58 replay=0']
        r = a.summarize(rows, BUILD)
        self.assertEqual(r['variant'], 'Complete')
        self.assertTrue(r['diagnostic'])
        self.assertEqual(r['status'], 'UNQUALIFIED')
        self.assertEqual(r['observed']['launcher_matched'], 8)
        self.assertEqual(r['round63_accounting'], 'MATCH')
        groups = {(g['source'], g['width'], g['context_band']): g for g in r['round63_groups']}
        self.assertEqual(groups[('model', 1, '0-4095')]['accepted'], 1)
        self.assertEqual(groups[('copy', 1, '131072+')]['following'], 1)
        self.assertEqual(groups[('direct', 0, '0-4095')]['rounds'], 1)
        self.assertNotIn('987654', str(r))
        del rows[4]
        self.assertEqual(a.summarize(rows, BUILD)['round63_accounting'], 'INCOMPLETE_OR_MISMATCH')
        self.assertEqual(a.summarize(rows, BUILD)['status'], 'UNQUALIFIED')

    def test_complete_is_diagnostic_without_samples(self):
        rows = list(log())
        rows.insert(3, 'Q4R_VARIANT63 profile=Complete set=0 requested=0 matched=2')
        r = a.summarize(rows, BUILD)
        self.assertTrue(r['diagnostic'])
        self.assertEqual(r['round63_groups'], [])
        self.assertEqual(r['round63_accounting'], 'NOT_OBSERVED')
        self.assertEqual(r['status'], 'UNQUALIFIED')

    def test_auto_prefill_option(self):
        keys = (a.OPTIONS63 - {'Q4R_NANO_PREFILL62'}) | {'Q4R_AUTO_PP63R3'}
        rows = [f'Q4R_OPTION63 key={k} inherited=0 matched=1' for k in sorted(keys)]
        rows += ['Q4R_VARIANT63 profile=Complete set=10 requested=1 matched=10',
                 'Q4R_COMPLETE63 permitted=1 timeline_override=0 diagnostic=1'] + list(log())
        r = a.summarize(rows, BUILD)
        self.assertTrue(r['observed']['option_summary_consistent'])
        self.assertNotIn('Q4R_NANO_PREFILL62', r['options63'])
        self.assertEqual(r['status'], 'UNQUALIFIED')
        self.assertFalse(a.summarize(rows[1:], BUILD)['observed']['option_summary_consistent'])

    def test_prefill_option_collision(self):
        for keys in [('Q4R_NANO_PREFILL62', 'Q4R_AUTO_PP63R3'),
                     ('Q4R_AUTO_PP63R3', 'Q4R_NANO_PREFILL62'),
                     ('Q4R_AUTO_PP63R3', 'Q4R_AUTO_PP63R3')]:
            markers = [f'Q4R_OPTION63 key={k} inherited=0 matched=1' for k in keys]
            with self.assertRaisesRegex(ValueError, 'option'):
                a.summarize(markers + list(log()), BUILD)

    def test_complete_real_markers(self):
        rows=list(log())
        opts=[f'Q4R_OPTION63 key={key} inherited=0 matched=1' for key in sorted(a.OPTIONS63)]
        rows[0:0]=opts+['Q4R_VARIANT63 profile=Complete set=10 requested=1 matched=10',
            'Q4R_COMPLETE63 permitted=1 timeline_override=0 diagnostic=1',
            'Q4R_NANO_PREFILL62 candidate layer=9 group=0 band=0 bytes=0 reason=guard_or_budget',
            'Q4R_NANO_PREFILL62 graph layer=9 start=0 rows=32 backend=supported',
            'Q4R_GATHER63 layer=9 rows=4 cells=4096 requested=1 eligible=1 supported=1 materialized=0 reason=direct']
        r=a.summarize(rows,BUILD)
        self.assertTrue(r['observed']['option_summary_consistent'])
        self.assertEqual(r['graph_reports63']['pp_guard_or_budget'],1)
        self.assertEqual(r['graph_reports63']['gather_supported'],1)
        self.assertNotIn('gather63_dispatch_seen',r['observed'])
        self.assertNotIn('gather_dispatch_seen',r['observed'])
        self.assertFalse(a.summarize(rows[1:],BUILD)['observed']['option_summary_consistent'])
        with self.assertRaises(ValueError):
            a.summarize(['Q4R_OPTION63 key=PRIVATE inherited=1 matched=0']+rows,BUILD)
    def test_complete_veto(self):
        rows=['Q4R_VARIANT63 profile=Complete set=0 requested=0 matched=0',
              'Q4R_COMPLETE63 permitted=0 timeline_override=1 diagnostic=1']+list(log())
        r=a.summarize(rows,BUILD)
        self.assertTrue(r['observed']['option_summary_consistent'])
        self.assertEqual(r['observed']['timeline_override'],1)
        self.assertTrue(r['diagnostic'])
        self.assertEqual(r['options63'],{})
    def test_pairs_range(self):
        result = a.pairs([{'a':{'pp_tps':x},'b':{'pp_tps':x+2}} for x in (1,2,3)])
        self.assertEqual(result['metrics']['pp_tps']['delta_b_minus_a'], [2,2,2])
        self.assertEqual(result['metrics']['pp_tps']['a_median'], 2)
        self.assertTrue(result['minimum_three_pairs'])
        self.assertEqual(result['matching_inputs_and_alternation'], 'NOT_VERIFIED')

if __name__ == '__main__': unittest.main()
