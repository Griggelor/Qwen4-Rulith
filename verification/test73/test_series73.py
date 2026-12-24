"""Synthetic alternation, path evidence, privacy and drift counterexamples."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import shutil

from test_field73 import OLD,CFG,LOAD,BUILD,BODY,replace,CUR,OFF,MTP,COPY
from series73 import parse,compare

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
GDP='Q4R_GDP73 rows=2 enqueue=1 check=0 capture=1 calls=1 grids=1 groups=2112 pair=2'
PREV='Q4R_GDP70 rows=2 enqueue=1 check=0 capture=1 calls=1 grids=1'
GRID='Q4R_P271 enqueue=1 rows=2048 base_grid=320 up_grid=48 down_grid=96 check=0'


def fixture(name='Fast',us=90):
    cfg=CFG
    cur=CUR
    pre=list(PRE)
    run=list(RUNTIME)
    body=list(BODY[1:])
    marker=[GDP,GRID]
    if name=='Test72-Base':
        cfg='Q4R_TEST72 profile=Fast requested=1 base=1 active=0 gdp=0 moe=0 copy=0 mtp=0 track=0 grid=0 dict=1 fixed=0 load_options=1'
        cur=OFF
        body=[z for z in body if '72' not in z and '73' not in z]
        marker=[PREV,GRID]
    elif name=='Test73-Base':
        cur=OFF.replace('base=0','base=1')
        body=[z for z in body if '73' not in z]
        marker=[GDP.replace('GDP73','GDP72'),GRID]
    elif name=='QKV72':
        cur=CUR.replace('gdp=1','gdp=0')
        marker=[GDP.replace('GDP73','GDP72'),GRID]
    elif name=='Copy72':
        cur=CUR.replace('copy=1','copy=0')
        body.remove(COPY)
    elif name=='MTP72':
        cur=CUR.replace('mtp=1','mtp=0')
        body.remove(MTP)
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
        body=[s.replace('enabled=1','enabled=0').replace('weak=1','weak=0') for s in body if not ('COPY72' in s or 'MTP72' in s or s==COPY)]
        body[-2:-2]=['Q4R_COPY72 req=1 enabled=0 weak=0 probes=0 changed=0 declined=0 mtp=0 mixed=0 invalid=0 stored=0 before=0 late=0 across=0',
                     'Q4R_MTP72 req=1 enabled=0 compared=0 changed=0 sparse=0 filtered=0']
    body=replace(body,'prompt=16383','prompt=2048')
    body=replace(body,'cached=0','cached=14335')
    body=replace(body,'tg_us=90','tg_us='+str(us))
    return LEGACY+[cfg,cur]+([] if name=='Test72-Base' else [LOAD])+[BUILD]+run+pre+marker+body


def switched():
    # Keep zero on purpose. One serial anchor, 17 pure MTP rounds (2/3),
    # 11 complete short copies (5/2/3), all observations in band one.
    rows=fixture()
    rows=rows[:rows.index(BODY[1])+1]
    rows.append('Q4R_ROUND63 req=1 round=1 offered=0 accepted=0 following=1 source=0 rows=1 ctx=16384 replay=0')
    widths=[2]*8+[3]*8+[2]+[5]*6+[2,3,2,3,3]
    for i,w in enumerate(widths,2):
        route=int(i>=19)
        elapsed={2:20,3:10,5:30}[w] if route else 10*w
        rows.extend([
            f'Q4R_STEP72 req=1 round={i} route={route} width={w} keep=0 match={4*route} depth={16383+i} mapped=1 us={elapsed} target_us=8',
            f'Q4R_ROUND63 req=1 round={i} offered={w} accepted=0 following=1 source={route+1} rows={w+1} ctx={16383+i} replay=0'])
    arms=[]
    for route,w,n,us in [('mtp',2,9,180),('mtp',3,8,240),('short',5,6,180),('short',2,2,40),('short',3,3,30)]:
        row=f'req=1 route={route} width={w} rounds={n}'
        rows.append(f'Q4R_ROUND68 {row} kept=0 zero={n} full=0 us={us}')
        rows.append(f'Q4R_TRACK71 {row} mapped={n} pre_us={us-8*n} target_us={8*n} post_us=0 n0={n} n1=0 n2=0 n3=0 n4=0 n5=0')
        part=f'req=1 band=1 width={w} rounds={n}'
        arms.append(f'Q4R_MTP72_ARM {part} steps={n} us={us}' if route=='mtp' else
                    f'Q4R_COPY72_ARM {part} kept=0 us={us} p1=0 p2=0 p3=0 p4=0 p5=0')
    return rows+arms+[
        'Q4R_YIELD70 req=1 enabled=1 weak=11 declined=0',
        'Q4R_COPY71 req=1 enabled=1 learned=0',
        'Q4R_COPY72 req=1 enabled=1 weak=11 probes=4 changed=5 declined=0 mtp=0 mixed=0 invalid=0 stored=0 before=0 late=0 across=0',
        'Q4R_COPY73 req=1 eligible=11 probes=4 ready=1 changed=1 w2=2 w3=3 w5=6',
        'Q4R_MTP72 req=1 enabled=1 compared=0 changed=0 sparse=3 filtered=0',
        'Q4R_MTP73 req=1 enabled=1 pairs=1 proposed=1 selected=1 overridden=0 pure=1 selected72=0 overridden72=0 pure72=0',
        'Q4R_DICT66 req=1 verified=11 offered=43 kept=0 repairs=0 shadow=0',
        'Q4R_END68 req=1 prompt=2048 gen=30 draft=85 accepted=0 pp_us=130000 tg_us=800 restores=0 replay=0 cancelled=0 truncated=0 media=0 cached=14335',
        'slot release: id 0 | task 1 | Q4R_END55 gen=30 drafted=85 accepted=0 verifies=28 restores=0 replay=0 cancelled=0 stream_through=30 stop=1']


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path(__file__).resolve().parent
        if not (cls.root/'server.json').is_file():
            # The pre-export CI has no pinned server yet. Isolate synthetic
            # identity, including CLI subprocesses. Never touch the real pin.
            tmp=tempfile.TemporaryDirectory()
            cls.addClassCleanup(tmp.cleanup)
            destination=Path(tmp.name)
            for name in ('field73.py','series73.py'):
                shutil.copyfile(cls.root/name,destination/name)
            (destination/'server.json').write_text(json.dumps({'commit':'a'*40}))
            cls.root=destination
            override=patch('field73.__file__',str(cls.root/'field73.py'))
            override.start()
            cls.addClassCleanup(override.stop)

    def test_unverified_build(self):
        with tempfile.TemporaryDirectory() as d,patch('field73.__file__',str(Path(d)/'field73.py')):
            with self.assertRaises(ValueError):
                parse(fixture())
        with self.assertRaises(ValueError):
            parse(replace(fixture(),BUILD,'Q4R_TEST63 build='+'f'*40))

    def test_variants(self):
        for name in ('Test72-Base','Test73-Base','QKV72','Copy72','MTP72','NoDict','MTP1','MTP2','MTP3','Grid'):
            with self.subTest(variant=name):
                a,b=parse(fixture()),parse(fixture(name,91))
                report=compare([a,b])
                self.assertEqual(report['alternative'],name)
                self.assertEqual(report['comparison'],'single_switch' if name in ('Copy72','QKV72','MTP72','Grid') else 'bundle')
                self.assertFalse(report['performance_approved'])
                self.assertFalse(report['quality_verified'])
                self.assertFalse(report['minimum_pairs'])
                self.assertEqual(report['load_mode_matched'],name!='Test72-Base')
                self.assertEqual(report['pairs_with_path_signal'],int(name in ('Grid','QKV72','NoDict','Test72-Base','Test73-Base')))

    def test_rollback_limits(self):
        for name,extra in [('Copy72',COPY),('MTP72',MTP),('QKV72',GDP),('Test73-Base',MTP)]:
            with self.subTest(name=name),self.assertRaises(ValueError):
                parse(fixture(name)[:-2]+[extra]+fixture(name)[-2:])
        for lines in (replace(fixture('Copy72'),'gdp=1 copy=0','gdp=0 copy=0'),
                      replace(fixture('Test73-Base'),'base=1 active=0','base=0 active=0'),
                      replace(fixture(),'gdp=1 copy=1 mtp=1','gdp=1 copy=1 mtp=0'),
                      replace(fixture(),'calls=1','calls=3')):
            with self.assertRaises(ValueError):
                parse(lines)

    def test_signal_scope(self):
        a,b=parse(fixture()),parse(fixture('QKV72',91))
        self.assertEqual(compare([a,b])['pairs_with_path_signal'],1)
        other=parse(replace(fixture('QKV72',91),'GDP72 rows=2','GDP72 rows=4'))
        self.assertEqual(compare([a,other])['pairs_with_path_signal'],0)
        # A warm-up enqueue outside the timed requests is insufficient.
        a=parse([GDP]+[s for s in fixture() if s!=GDP])
        self.assertEqual(compare([a,b])['pairs_with_path_signal'],0)
        for variant,decision,mutation in [('Copy72','copy73_changed',('ready=1 changed=1','ready=1 changed=0')),
                                           ('MTP72','mtp73_pure',('pure=1 selected72','pure=0 selected72'))]:
            a,b=parse(switched()),parse(fixture(variant,91))
            if variant=='Copy72':
                with self.assertRaises(ValueError):
                    parse(replace(switched(),*mutation))
            else:
                self.assertEqual(compare([parse(replace(switched(),*mutation)),b])['pairs_with_path_signal'],0)
            r=compare([a,b])
            self.assertEqual(r['pairs_with_path_signal'],1)
            self.assertEqual(r['signals_per_pair'][0]['fast'][decision],1)
            self.assertEqual(r['comparison'],'single_switch')

    def test_alternation(self):
        rows=[parse(fixture('Fast' if fast else 'Copy72',us)) for fast,us in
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
            parse(replace(fixture('Copy72'),'mtp=1 track=1','mtp=0 track=1'))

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
        b=parse(fixture('QKV72',99))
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
                    studio(fixture('Copy72'))+['Q4R_OVERRIDE67 key=Q4R_GDP73']):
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
        a,b=multi('Fast',101),multi('Copy72',94)
        report=compare([a,b])
        self.assertEqual((report['requests_per_run'],report['calibration_exclusions_per_run']),(1,1))
        self.assertEqual(report['metrics']['tg_us']['paired_deltas'],[-7])
        self.assertTrue(report['observer_present'])
        both=compare([multi('Fast',101,False),multi('Copy72',94,False)])
        self.assertEqual(both['requests_per_run'],2)
        self.assertEqual(both['metrics']['tg_us']['paired_deltas'],[-14])
        self.assertEqual(both['metrics']['tg_per_s']['fast']['median'],round(12000000/202,5))
        for drift in [multi('Copy72',94,False),multi('Copy72',94,True,False)]:
            with self.assertRaises(ValueError):
                compare([a,drift])

    def test_field_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'zzz_private_name'
            for mode,status in [('good','OBSERVED'),('cut','INCOMPLETE'),('wrong','INVALID')]:
                rows=switched()
                if mode=='cut':
                    rows.pop()
                if mode=='wrong':
                    rows=replace(rows,'selected72=0','selected72=1')
                p.write_text('\n'.join(['zzz_private_content']+rows),encoding='utf-8-sig')
                proc=subprocess.run([sys.executable,'-B',self.root/'field73.py',p],capture_output=True,timeout=10)
                self.assertNotIn(b'zzz_private',proc.stdout+proc.stderr)
                result=json.loads(proc.stdout)
                self.assertEqual((proc.returncode,result['status']),(int(mode!='good'),status))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            paths=[Path(d)/('zzz_private_'+str(i)) for i in (0,1)]
            for p,lines in zip(paths,[fixture('NoDict',99),fixture()]):
                p.write_text('\n'.join(['zzz_private_raw']+lines),encoding='utf-8-sig')
            for files,code in [(paths,0),([paths[0],paths[0]],1),([paths[0],Path(d)/'zzz_private_absent'],1)]:
                run=subprocess.run([sys.executable,'-B',self.root/'series73.py',*files],capture_output=True,text=True)
                self.assertEqual(run.returncode,code,run.stderr)
                self.assertNotIn('zzz_private',run.stdout+run.stderr)
                if not code:
                    self.assertEqual(json.loads(run.stdout)['alternative'],'NoDict')


if __name__=='__main__':
    unittest.main()
