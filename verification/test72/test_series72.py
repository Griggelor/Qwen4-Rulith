"""Synthetic alternation, path evidence, privacy and drift counterexamples."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

from test_field72 import OLD,CFG,LOAD,BUILD,BODY,replace
from series72 import parse,compare

LEGACY=[
    'Q4R_RADEON67 profile=Fast requested=1 graphs_off=0 costs_present=0',
    'Q4R_TEST68 profile=Fast requested=1 pp=1 hip=1 dict=1 log=1 inherited=0',
    'Q4R_TEST69 profile=Fast requested=1 base=0 pack=1 stripe=1 d2=1 embedding=1 shadow=1 inherited=0',
    'Q4R_TEST70 profile=Fast requested=1 base=0 active=1 media=1 observer=1 yield=1 d2=1 p1=1 gdp=1 wide=1 mmb=-1 q6=-1',
    OLD]
RUNTIME=[
    'Q4R_GATE68 split=1 head=1 pure=1 mtp_only=1 owner=1 dual=0 draft=1 synth=0 single=1 offload=1 bounds=1 overrides=1 table=1 copy=1',
    'Q4R_WIDTH66 split_q8=1 auto=1 admitted=1 rollback=5 fixed=0',
    'Q4R_PROFILE schema=1 ctx=262144 batch=2048 ubatch=2048 kv_k=8 kv_v=8 draft_k=1 draft_v=1 gpu_layers=99 draft_max=3 mmproj=0 slots=1 mtp_only=1 adapt=0 history=0 master=1 qsa_env=-1 gather_env=-1 share_env=-1 mtp_qsa_env=-1',
    'Q4R_ENGINE55 owner=mtp projector=0 slots=1 batch=2048 ubatch=2048 n_min=0 n_max=3']
PRE=[
    BODY[0]+' entries=16383 messages=5 body_bytes=1000 rendered_bytes=900',
    'Q4R_WIDTH66 req=1 eligible=1 media=0 sampled=1 seeded=0',
    'Q4R_LIMIT64 req=1 entries=16383 text=16383 media=0 task_tokens=16383 capacity=262144 split=1 ubatch=2048',
    'Q4R_CTX63R3 prompt_entries=16383 capacity=262144 output_limit=512 prompt_overflow=0 batch_overflow=0',
    'Q4R_BLOCK64 req=1 start=14335 last=16382 rows=2048 output=1',
    'Q4R_BLOCK68 req=1 first=14335 last=16382 rows=2048 final=1 us=600 sync=0 pair=0']
GDP='Q4R_GDP72 rows=2 enqueue=1 check=0 capture=1 calls=1 grids=1 groups=2112 pair=2'
PREV='Q4R_GDP70 rows=2 enqueue=1 check=0 capture=1 calls=1 grids=1'
GRID='Q4R_P271 enqueue=1 rows=2048 base_grid=320 up_grid=48 down_grid=96 check=0'


def fixture(name='Fast',us=90):
    cfg=CFG
    pre=list(PRE)
    run=list(RUNTIME)
    body=list(BODY[1:])
    marker=[GDP,GRID]
    if name=='Test72-Base':
        cfg='Q4R_TEST72 profile=Fast requested=1 base=1 active=0 gdp=0 moe=0 copy=0 mtp=0 track=0 grid=0 dict=1 fixed=0 load_options=1'
        body=[z for z in body if '72' not in z]
        marker=[PREV,GRID]
    elif name.endswith('-off'):
        key=name.split('72')[0].lower()
        cfg=cfg.replace('requested=1','requested=0').replace(key+'=1',key+'=0')
        body=[z for z in body if 'Q4R_'+key.upper()+'72' not in z]
        if key=='gdp':
            marker=[PREV,GRID]
    elif name=='Grid':
        cfg=cfg.replace('grid=0','grid=1')
        marker=[GDP,GRID.replace('up_grid=48 down_grid=96','up_grid=96 down_grid=192')]
    elif name=='NoDict':
        cfg=cfg.replace('dict=1','dict=0')
        run=replace(run,'split=1','split=0')
        body=[s.replace('source=2','source=1') for s in body if 'ROUND63' in s or 'END' in s]
        pre=pre[:-1]
    elif name.startswith('MTP'):
        cfg=cfg.replace('fixed=0','fixed='+name[-1])
        run=replace(run,'fixed=0','fixed='+name[-1])
        body=[s.replace('enabled=1','enabled=0').replace('weak=1','weak=0') for s in body if not ('COPY72' in s or 'MTP72' in s)]
        body[-2:-2]=['Q4R_COPY72 req=1 enabled=0 weak=0 probes=0 changed=0 declined=0 mtp=0 mixed=0 invalid=0 stored=0 before=0 late=0 across=0',
                     'Q4R_MTP72 req=1 enabled=0 compared=0 changed=0 sparse=0 filtered=0']
    body=replace(body,'prompt=16383','prompt=2048')
    body=replace(body,'cached=0','cached=14335')
    body=replace(body,'tg_us=90','tg_us='+str(us))
    if name.endswith('-off'):
        run.append('Q4R_OVERRIDE67 key=Q4R_'+name.split('-')[0])
    return LEGACY+[cfg]+([] if name=='Test72-Base' else [LOAD])+[BUILD]+run+pre+marker+body


class Tests(unittest.TestCase):
    def test_variants(self):
        for name in ('Test72-Base','GDP72-off','COPY72-off','MTP72-off','NoDict','MTP1','MTP2','MTP3','Grid'):
            with self.subTest(variant=name):
                a,b=parse(fixture()),parse(fixture(name,91))
                report=compare([a,b])
                self.assertEqual(report['alternative'],name)
                self.assertFalse(report['performance_approved'])
                self.assertFalse(report['quality_verified'])
                self.assertFalse(report['minimum_pairs'])
                self.assertEqual(report['load_mode_matched'],name!='Test72-Base')
                self.assertEqual(report['pairs_with_path_signal'],int(name in ('Grid','GDP72-off','COPY72-off','NoDict','Test72-Base')))

    def test_alternation(self):
        rows=[parse(fixture('Fast' if fast else 'COPY72-off',us)) for fast,us in
              [(1,100),(0,91),(0,92),(1,102),(1,104),(0,93)]]
        report=compare(rows)
        self.assertTrue(report['minimum_pairs'])
        self.assertEqual(report['metrics']['tg_us']['paired_deltas'],[-9,-10,-11])
        self.assertEqual(report['metrics']['tg_us']['delta']['median'],-10)
        self.assertTrue(report['metrics']['pp_us']['ranges_overlap'])
        self.assertFalse(report['metrics']['tg_us']['ranges_overlap'])
        self.assertFalse(report['causal_claim'])
        self.assertEqual(compare(rows[::-1])['metrics']['tg_us']['paired_deltas'],[-11,-10,-9])
        for bad in [[],rows[:1],rows[:3],rows[:2]*2,[rows[0],rows[3]],
                    [rows[0],rows[1],rows[3],rows[2]],rows[:2]+[parse(fixture('Grid',95)),rows[3]]]:
            with self.assertRaises(ValueError):
                compare(bad)

    def test_exclusions(self):
        for a,b in [('Fast','Check'),('fixed=0','fixed=-1'),('graphs_off=0','graphs_off=1'),
              ('owner=mtp','owner=dual'),('sampled=1','sampled=0'),('seeded=0','seeded=1'),
              ('mode=none','mode=mmap'),('load_options=1','load_options=2'),
              ('sync=0','sync=1'),('inherited=0','inherited=1'),('mtp_only=1','mtp_only=0'),
              ('pp=1 hip=1','pp=0 hip=1'),('kv_k=8','kv_k=?'),('width=1 keep=1','width=2 keep=1'),
              ('stream_through=7','stream_through=6'),('pair=0','pair=1'),('requested=1','requested=0'),
              ('p1=1 p2=1 decode=1','p1=1 p2=1 decode=0')]:
            with self.subTest(changed=a),self.assertRaises((ValueError,KeyError)):
                parse(replace(fixture(),a,b))
        with self.assertRaises(ValueError):
            parse(replace(fixture('COPY72-off'),'mtp=1 track=1','mtp=0 track=1'))

    def test_pairs_with_drift(self):
        a=parse(fixture())
        for s,t in [('kv_k=8','kv_k=1'),('output_limit=512','output_limit=511'),
                    ('messages=5','messages=4'),('stop=1','stop=2'),('rendered_bytes=900','rendered_bytes=890')]:
            with self.subTest(changed=s),self.assertRaises(ValueError):
                compare([a,parse(replace(fixture('Grid',95),s,t))])
        b=parse(['unrelated private text']+fixture())
        self.assertEqual(a['fingerprint'],b['fingerprint'])

    def test_missing_evidence(self):
        a=parse([s for s in fixture() if s!=GDP])
        b=parse(fixture('GDP72-off',99))
        report=compare([a,b])
        self.assertEqual(report['pairs_with_path_signal'],0)
        self.assertFalse(report['gpu_execution_verified'])
        self.assertFalse(report['performance_approved'])

    def test_studio(self):
        def studio(lines):
            return ['Q4R_INHERITED67 key=LLAMA_MMB','Q4R_INHERITED67 key=LLAMA_TRUNK_DECODE_Q6K']+replace(
                lines,'mmb=-1 q6=-1','mmb=1 q6=0')
        a=parse(studio(fixture()))
        b=parse(studio(fixture('Test72-Base',95)))
        self.assertFalse(compare([a,b])['load_mode_matched'])
        with self.assertRaises(ValueError):
            compare([a,parse(fixture('Test72-Base',95))])
        for bad in (studio(fixture())[1:],studio(fixture())+['Q4R_INHERITED67 key=unrelated'],
                    replace(studio(fixture('COPY72-off')),'key=Q4R_COPY72','key=Q4R_GDP72')):
            with self.assertRaises(ValueError):
                parse(bad)

    def test_duplicate_loader(self):
        marker='I load_tensors: loading model tensors, this can take a while... (load_mode = none)'
        a=[s.replace('options=1','options=2') for s in fixture()]
        b=[s.replace('options=1','options=2') for s in fixture('Test72-Base',95)]
        r=compare([parse(a+[marker]*2),parse(b+[marker]*2)])
        self.assertTrue(r['duplicate_load_options'] and r['load_mode_matched'])
        self.assertFalse(r['performance_approved'])
        for bad in (a,b,a+[marker],b+[marker]*3,a+[marker,marker.replace('none','mmap')]):
            with self.assertRaises(ValueError):parse(bad)
        with self.assertRaises(ValueError):
            compare([parse(a+[marker]*2),parse(fixture('Test72-Base',95)+[marker]*2)])

    def test_multiturn(self):
        def multi(label,us,calibration=True,observer=True):
            rows=fixture(label,us)
            index=next(i for i,s in enumerate(rows) if 'Q4R_INPUT64 ' in s)
            second=[s.replace('req=1','req=2').replace('task 1','task 2') for s in rows[index:]]
            if observer:
                second.insert(-2,'Q4R_JIT69 req=2 shadow=1 rounds=2 us=4 stop=0')
            if calibration:
                rows=replace(rows,'sync=0 pair=0','sync=1 pair=1')
            return parse(rows+second)
        a,b=multi('Fast',101),multi('COPY72-off',94)
        report=compare([a,b])
        self.assertEqual((report['requests_per_run'],report['calibration_exclusions_per_run']),(1,1))
        self.assertEqual(report['metrics']['tg_us']['paired_deltas'],[-7])
        self.assertTrue(report['observer_present'])
        both=compare([multi('Fast',101,False),multi('COPY72-off',94,False)])
        self.assertEqual(both['requests_per_run'],2)
        self.assertEqual(both['metrics']['tg_us']['paired_deltas'],[-14])
        self.assertEqual(both['metrics']['tg_per_s']['fast']['median'],round(12000000/202,5))
        for drift in [multi('COPY72-off',94,False),multi('COPY72-off',94,True,False)]:
            with self.assertRaises(ValueError):
                compare([a,drift])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            paths=[Path(d)/('zzz_private_'+str(i)) for i in (0,1)]
            for p,lines in zip(paths,[fixture('NoDict',99),fixture()]):
                p.write_text('\n'.join(['zzz_private_raw']+lines),encoding='utf-8-sig')
            for files,code in [(paths,0),([paths[0],paths[0]],1),([paths[0],Path(d)/'zzz_private_absent'],1)]:
                run=subprocess.run([sys.executable,'-B',Path(__file__).with_name('series72.py'),*files],capture_output=True,text=True)
                self.assertEqual(run.returncode,code,run.stderr)
                self.assertNotIn('zzz_private',run.stdout+run.stderr)
                if not code:
                    self.assertEqual(json.loads(run.stdout)['alternative'],'NoDict')


if __name__=='__main__':
    unittest.main()
