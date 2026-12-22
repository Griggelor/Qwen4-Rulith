import json
import unittest
from qualify import summarize

START="""general.architecture = nemochonk
Q4R_TEST62 build=pinned enabled=1
Q4R_ENGINE55 slots=1 batch=2048 ubatch=2048
Q4R_NANO62 admission=bounded table=1 sampled_table=1 qscale=0 table_opt_in=1 active=1
"""
END="""Q4R_REQUEST schema=1 ctx=131328 cached=0 pp=131072 gen=257 drafted=300 accepted=156 verifies=100 pp_ms=65536 gen_ms=5120 clone_kept=5 clone_skipped=95 restores=0
Q4R_END55 gen=257 drafted=300 accepted=156 verifies=100 restores=0 replay=0 stream_through=257 cancelled=0 stop=1
"""
PP="Q4R_VARIANT62 profile=PP requested=1 set=1\n"
MTP="Q4R_VARIANT62 profile=MTP requested=1 set=1\n"
GATHER="Q4R_NANO_PREFILL62 dispatch=1 cells=65536 k=2048\n"
DRAFT="Q4R_NANO62 execution requested=2 proposed=2 source=mtp replay=0\n"
def report(s): return summarize(s.splitlines(),'pinned')
def screen(s): return report(s)['requests'][0]['rate_screen']
class Controls(unittest.TestCase):
    def test_exact(self):
        r=report(START+END)
        self.assertEqual((r['requests'][0]['pp_tps'],r['requests'][0]['tg_tps']),(2000,50))
        self.assertEqual(r['external_effect'],'NOT_VERIFIED')
        self.assertEqual(screen(START+END),'MET')
        self.assertEqual(screen(START+END.replace('5120','5120.001')),'BELOW')
        self.assertEqual(screen(START+END.replace('65536','65536.001')),'BELOW')
        self.assertEqual(screen(START+END.replace('cached=0 pp=131072','cached=2048 pp=129024')),'UNQUALIFIED')
    def test_dispatch(self):
        for prefix,proof in ((PP,GATHER),(MTP,DRAFT)):
            self.assertEqual(screen(prefix+START+proof+END),'MET')
            self.assertEqual(screen(prefix+START+END),'UNQUALIFIED')
            self.assertEqual(screen(prefix+START+END+proof+END),'UNQUALIFIED')
            self.assertEqual(screen(prefix.replace('requested=1','requested=0')+START+proof+END),'UNQUALIFIED')
    def test_noise(self):
        for line in ['Q4R_REPEAT58 event=1','Q4R_TOPK62 mismatch=1',
                     'Q4R_HTTP62 route=template action=reject','Q4R_TOPK62 dispatch=1 checked=1',
                     'Q4R_GPU62 limited=1 invalid=0','Q4R_TOOL61 raw_valid=1 parsed=0 released=0 result=invalid',
                     'Q4R_END55 cancelled=1','Q4R_IMAGE62 rows=48 spec_us=31 status=1']:
            self.assertEqual(screen(START+line+'\n'+END),'UNQUALIFIED')
    def test_consistency(self):
        for s in [START+START+END, START+END.splitlines()[0], START+END.replace('ctx=131328','ctx=130000'),
                  START+END.replace('5120','nan'), START.replace('pinned','other')+END,START+END.replace('kept=5','kept=6')]:
            with self.assertRaises(ValueError): report(s)
    def test_no_content(self):
        data=report(START+'private-text\nQ4R_TOOL61 raw_valid=1 parsed=1 released=1 result=validated extra=private-text\n'+END)
        self.assertNotIn('private-text',json.dumps(data))
        self.assertEqual(data['counts']['released'],1)

if __name__=='__main__': unittest.main()
