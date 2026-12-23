import json,unittest
from field import report
I='Q4R_INPUT64 req=3753 body_bytes=840 messages=2 max_string=412 tool_results=1 tool_bytes=412 rendered_bytes=633 files=0 entries=508 tokenize_us=12'
L='Q4R_LIMIT64 req=3753 entries=512 text=512 media=0 task_tokens=512 capacity=512 split=1 ubatch=128'
A='Q4R_IMAGE64 req=3753 event=batch idx=77 chunks=1 gpu=1 rescued=1 pending=1 ok=1 total_us=20'
B='Q4R_IMAGE64 req=3753 event=reenter idx=90'
C='Q4R_IMAGE64 req=3753 event=batch idx=90 chunks=1 gpu=1 rescued=0 pending=0 ok=1 total_us=3'
E='Q4R_END64 req=3753 rounds=1 guard_us=1 clone_path_us=0 skipped=1 history_saved=90 cancelled=0 truncated=0'
R='Q4R_ROUND63 req=3753 round=1 source=1 offered=3 accepted=1 following=2 rows=4 replay=0'
T='Q4R_BLOCK64 req=3753 start=32768 last=34815 rows=2048 guard_begin=11 guard_end=15 end=28 output=0'
D='Q4R_BANK64 req=3753 probes=13 matches=6 top1=1 top4=3 evicted=0 repeat=2 cycle=0 us=1'
def span(phase,start,n=4,r=1):
    return f'Q4R_SPAN63R6 phase={phase} req=3753 round={r} rows={n} begin_us={start} end_us={start+9} status=0'
S=[span('draft',40,3),span('target',50),span('carry',60),span('verify',70)]
P=[span('target',1,2048,0),span('carry',17,2048,0)]
class TestField(unittest.TestCase):
    def test_limit(self):
        x=report([I,L,'Q4R_ERROR64 req=3753 context=1 type=5'])['requests'][0]
        self.assertEqual((x['entry_delta'],x['excess'],x['outcome']),(4,1,'context'))
    def test_protection(self):
        for log in ([I,I],[L+' text=9'],[D.replace('top4=3','top4=8')],[A,B,C,B],[B],[A,C],[L.replace('512','511',1)],[]):
            with self.assertRaises(ValueError):report(log)
    def test_reentry(self):
        x=report([A,B,C])['requests'][0]['projection']
        self.assertEqual((x['total_us'],x['return_ok'],x['rescues']),(23,1,1))
    def test_mtp(self):
        x=report(S+[R,E])['mtp'][0]
        self.assertEqual((x['hit_1'],x['reached_2'],x['reached_3'],x['window_us']),(1,1,0,39))
    def test_partial(self):
        for s in (S[:-1],S+S,S[::-1],S+['Q4R_CANCEL64 req=3753 active=1']):
            self.assertFalse(report(s+[E,R])['mtp'])
    def test_blocks(self):
        x=report(P+[T])['blocks'][0]
        self.assertEqual((x['guard_us'],x['target_us'],x['carry_us'],x['wall_us']),(4,9,9,27))
        self.assertFalse(report(P[:1]+[T,L])['blocks'])
    def test_private(self):
        out=json.dumps(report([I+' secret=private_string',L,D,'raw private_string']))
        self.assertNotIn('private_string',out)
        self.assertNotIn('3753',out)
    def test_missing(self):
        x=report([I])
        self.assertEqual(x['vision']['gpu_sequence'],'NOT_CONFIRMED')
        self.assertEqual(x['requests'][0]['outcome'],'unknown')
    def test_incomplete_rounds(self):
        self.assertFalse(report(S+[R,E.replace('rounds=1','rounds=2')])['mtp'])
    def test_gather(self):
        g='Q4R_GATHER63 requested=1 eligible=1 supported=0 materialized=1 reason=backend'
        self.assertEqual(report([I,g])['gather_plans'],{'backend':1})
        with self.assertRaises(ValueError):report([I,g.replace('backend','geometry')])
    def test_bands(self):
        y=report(P+[T,E])
        self.assertEqual(y['blocks'][0]['start_band'],32768)
        self.assertEqual(y['server']['status'],'INCOMPLETE')
