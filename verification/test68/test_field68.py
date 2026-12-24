"""Privacy, accounting and incomplete-run regressions. All data are synthetic."""
from field68 import summarize
import json
import unittest

START=['Q4R_RADEON67 profile=Fast requested=1 graphs_off=0 costs_present=0',
       'Q4R_TEST68 profile=Fast requested=1 pp=1 hip=1 dict=1','Q4R_GATE68 split=1 head=1 pure=1 mtp_only=1 owner=1 dual=0 draft=1 synth=0 single=1 offload=1 bounds=1 overrides=1 table=1 copy=1']
P1=['Q4R_P1_67 enqueue=1 rows=2048 grids=1 tile=128 check=0',
    'Q4R_TILE68 path=p1 rows=2048 state=enqueue reason=swizzle check=0 group=4 storage=0']
P2=['Q4R_P2_67 enqueue=1 rows=2048 pitch=64 lds=16384 short_lds=8192 check=0',
    'Q4R_TILE68 path=p2 rows=2048 state=enqueue reason=scan check=0 group=0 storage=982']
COPY=['Q4R_ADMIT66 req=1 dict=1 shadow=0 sampled=1 seeded=0 media=0',
      'Q4R_DICT66 req=1 rows=4096 prompt=4021 text=4141 cuts=2 probes=42 matches=8 short=4 long=2 collisions=12 skipped=3 verified=5 offered=20 kept=15 repairs=0 cap=5 shadow=0 seed_us=63 search_us=8 mtp=2,4,8',
      'Q4R_MIX67 req=1 enabled=1 shadow=0 after=0 adaptive=1 recycle=1 rejected=0 probes1=13 probes2=10 hits1=3 hits2=2 mixed=4 prefix=6 prefix_kept=5 reached=3 tail=5 kept=3 declines=1 shortened=0 direct_declines=1 confirmed=52 rejects=0 collisions=1 evicted=0 recycled=1 rejected_offers=0 layout_probes=1 layout_hits=1 repeats=1 cycles=0',
      'Q4R_PERF66 req=1 phase=pp batches=2 rows=4096 outputs=1 guard_us=110 nextn_us=95 hidden_us=10 logits_us=4 other_us=1 dense=1 saved_getters=1 no_output=1']
PLAN='Q4R_PP68 req=1 start=0 remain=2560 safe=1 mode=1 phase=2 base_n=1 trial_n=0 base_us=0 trial_us=0 plan=1536 actual_limit=1536 reason=0'
BLOCKS=['Q4R_BLOCK68 req=1 first=0 last=1535 rows=1536 final=0 us=752000 sync=1 pair=2',
        'Q4R_BLOCK68 req=1 first=1536 last=2559 rows=1024 final=1 us=512000 sync=1 pair=2']


def end(req=1,prompt=4096,gen=81,pp_us=2048000,tg_us=2000000,cached=0,media=0,cancelled=0):
    return [f'Q4R_END68 req={req} prompt={prompt} gen={gen} draft=45 accepted=23 pp_us={pp_us} tg_us={tg_us} restores=0 replay=0 cancelled={cancelled} truncated=0 media={media} cached={cached}',
            f'slot release: id 0 | task {req} | Q4R_END55 gen={gen} drafted=45 accepted=23 restores=0 replay=0 cancelled={cancelled}']


class TestField68(unittest.TestCase):
    def test_summary(self):
        r=summarize(iter(START+P1+P2+COPY+end()))
        self.assertEqual(r['status'],'OBSERVED')
        self.assertFalse(r['notices'])
        self.assertEqual(r['dictionary']['combined_kept'],18)
        self.assertEqual(r['dictionary']['mixed_reach'],.75)
        self.assertEqual(r['dictionary']['direct_acceptance'],.75)
        self.assertEqual(r['dictionary']['mixed_acceptance'],.6)
        self.assertEqual(r['guard_us_by_phase']['pp']['nextn_us'],95)
        self.assertEqual(r['timings']['text_fresh']['pp_tps'],2000)
        self.assertEqual(r['timings']['text_fresh']['tg_tps'],40)
        self.assertEqual(r['tiles'][1]['storage'],982)
        self.assertEqual(r['device_qualification'],'NOT_ESTABLISHED')

    def test_phases(self):
        r=summarize(START+end()+end(2,8192,101,2048000,2000000)+end(3,cached=1024)+
                    end(4,media=1)+end(5,131072,512)+end(6,cancelled=1))
        self.assertEqual(set(r['timings']),{'text_fresh','text_reuse','media','text_131072'})
        self.assertEqual(r['timings']['text_fresh']['pp_tps'],3000)
        self.assertEqual(r['timings']['text_fresh']['tg_tps'],45)
        self.assertEqual(r['excluded'],{'cancelled':1})
        self.assertEqual(r['interrupted'][0]['prompt'],4096)

    def test_full_cache_keeps_generation_and_copy(self):
        for elapsed in (0,165):
            r=summarize(START+COPY+end(prompt=0,cached=16,pp_us=elapsed)+end(2,cached=16))
            self.assertFalse(r['excluded'])
            self.assertIsNone(r['timings']['text_cached']['pp_tps'])
            self.assertEqual(r['timings']['text_cached']['tg_tps'],40)
            self.assertEqual(r['timings']['text_reuse']['pp_tps'],2000)
            self.assertEqual(r['dictionary']['combined_kept'],18)
        r=summarize(START+end()+end(2)[:-1])
        self.assertEqual(r['timings']['text_fresh']['requests'],1)
        self.assertEqual(r['excluded'],dict(missing_end55=1))

    def test_request_copy_outcomes(self):
        fixed="Q4R_ADMIT66 req=2 dict=0 shadow=0 sampled=1 seeded=1 media=0"
        r=summarize(START+COPY+end()+[fixed]+end(2)+end(3))
        self.assertEqual(r['dictionary']['outcomes'],dict(accepted=1,fixed_seed=1,admission_unknown=1))
        self.assertEqual(r['per_request'][0]['dictionary']['mixed']['kept'],3)
        self.assertFalse(r['per_request'][1]['dictionary']['mixed'])
        for expected,record in [
                ('no_copy_accepted',COPY[1].replace('kept=15','kept=0')),
                ('matched_no_offer',COPY[1].replace('offered=20 kept=15','offered=0 kept=0').replace('verified=5','verified=0')),
                ('no_match', 'Q4R_DICT66 req=1 rows=40 prompt=38 text=56 cuts=1 probes=18 matches=0 short=0 long=0 collisions=1 skipped=0 verified=0 offered=0 kept=0 repairs=0 shadow=0 seed_us=1 search_us=1')]:
            r=summarize(START+[COPY[0],record]+end())
            self.assertFalse(r['invalid'])
            self.assertEqual(r['dictionary']['outcomes'],{expected:1})

    def test_guardrails(self):
        for log in (START,START+end()[:-1],end(),START+end(cancelled=1),START+end(gen=1),
                    START+COPY,START+end()+['Q4R_ADMIT66 req=2 dict=1 shadow=0 sampled=1 seeded=0 media=1']):
            self.assertEqual(summarize(log)['status'],'INCOMPLETE')
        for bad in [START,COPY+COPY, ['Q4R_TEST68 profile=Unknown'],[end()[0]],
                    [P1[1].replace('swizzle','private')],['HIP error: private'],
                    [COPY[1].replace('kept=15','kept=22')],[COPY[1].replace('kept=15','kept=15 kept=15')],
                    [COPY[2].replace('reached=3','reached=0')],[COPY[3].replace('nextn_us=95','nextn_us=99')],
                    ['Q4R_IMAGE64 event=batch req=1 gpu=1 rescued=0 ok=0 chunks=9 total_us=150']]:
            r=summarize(START+end()+bad)
            self.assertEqual(r['status'],'INVALID',r['invalid'])
            self.assertFalse(r['timings'])
        r=summarize(START+[end()[0].replace('accepted=23','accepted=22'),end()[1]])
        self.assertEqual(r['invalid'],dict(end_conflict=1))

    def test_consensus(self):
        x='Q4R_DICT68 req=1 active=1 probes=14 agree=3 verified=3 offered=5 kept=2 misses=2 stopped=1 ambiguous=3 collisions=1'
        r=summarize(START+COPY+[x]+end())
        self.assertEqual(r['dictionary']['consensus_acceptance'],.4)
        self.assertEqual(r['dictionary']['combined_kept'],18)
        self.assertFalse(r['invalid'])
        for bad in (x.replace('agree=3','agree=2'),x.replace('offered=5','offered=7'),
                    x.replace('kept=2','kept=7'),x.replace('probes=14','probes=2')):
            self.assertTrue(summarize(START+COPY+[bad]+end())['invalid'])

    def test_media_and_tools(self):
        image=['Q4R_IMAGE64 req=1 event=batch idx=0 gpu=1 rescued=1 ok=1 chunks=9 total_us=200000',
               'Q4R_IMAGE64 req=1 event=reenter idx=1']
        tools=['Q4R_INPUT64 req=2 tool_results=2 files=0 tokenize_us=444']
        r=summarize(START+image+tools+end(media=1)+end(2,cached=1024))
        self.assertEqual(set(r['timings']),{'media','tools_reuse'})
        self.assertEqual(r['images']['reentries'],1)
        self.assertEqual(r['notices']['image_rescue'],1)
        self.assertEqual(r['inputs']['tool_results'],2)
        for err in ['Q4R_TARGET63R3 invalid hidden state','Q4R_ERROR64 req=1 context=1 type=8',
                    'Q4R_HIDDEN63R3 phase=pp rows=1 first_bad_row=1 ok=0']:
            self.assertTrue(summarize(START+end()+[err])['invalid'])

    def test_planner(self):
        r=summarize(START+[PLAN]+BLOCKS+end(prompt=2560))
        self.assertIn('tail_calibration',r['timings'])
        self.assertEqual(r['p3']['synchronized_pairs'],dict(explore_pairs=1,explore_us=1264000))
        r=summarize(START+[PLAN]+BLOCKS[:1]+end(prompt=2560))
        self.assertIn('incomplete_pair',r['notices'])
        self.assertFalse(r['p3']['synchronized_pairs'])
        apply=PLAN.replace('phase=2','phase=3').replace('base_n=1 trial_n=0 base_us=0 trial_us=0',
                                                         'base_n=3 trial_n=3 base_us=100 trial_us=95')
        self.assertEqual(summarize(START+[apply]+end())['p3']['plans']['apply'],1)
        for bad in [PLAN.replace('safe=1','safe=0'),PLAN.replace('mode=1','mode=2'),
                    apply.replace('trial_us=95','trial_us=96'),BLOCKS[1].replace('sync=1','sync=0')]:
            self.assertTrue(summarize(START+[bad]+end())['invalid'])

    def test_privacy(self):
        secret='PRIVATE_SENTINEL'
        r=summarize(START+end(743894322)+['Q4R_TILE68 path='+secret+' rows=2048',
            'Q4R_TEST68 profile='+secret,secret,'Q4R_OVERRIDE67 key='+secret])
        self.assertNotIn(secret,json.dumps(r))
        self.assertNotIn('743894322',json.dumps(r))

    def test_kernel_evidence(self):
        check=[s.replace('Fast','Check').replace('graphs_off=0','graphs_off=1').replace('check=0','check=1')
               for s in START+P1+P2]
        r=summarize(check+end())
        self.assertIn('p1_missing_check',r['notices'])
        self.assertTrue(r['gpu']['diagnostic_only'])
        self.assertEqual(summarize(START+end())['tiles'],[])
        r=summarize(START+['Q4R_TILE68 path=p1 rows=16 state=bypass reason=shape check=0 group=0 storage=0']+end())
        self.assertIn('missing_p1_test68',r['notices'])
        self.assertEqual(r['tiles'][0]['state'],'bypass')
        equal=['Q4R_CHECK67 route=qkv rows=2048 values=34603008 equal=1',
               'Q4R_CHECK67 route=paired rows=2048 values=15728640 equal=1']
        self.assertFalse(summarize(check+equal+end())['invalid'])
        self.assertIn('P2_mismatch',summarize(check+equal+[equal[1][:-1]+'0']+end())['invalid'])


if __name__=='__main__':
    unittest.main()
