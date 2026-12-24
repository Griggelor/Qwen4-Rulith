"""Synthetic source-independent Test73 logging contracts and counterexamples."""
import json
from pathlib import Path
import unittest
from field73 import summarize, audit73

OLD='Q4R_TEST71 profile=Fast requested=1 base=0 active=1 p1=1 p2=1 decode=1 copy=1 rank=1 pair=1 track=1'
CFG='Q4R_TEST72 profile=Fast requested=1 base=0 active=1 gdp=1 moe=1 copy=1 mtp=1 track=1 grid=0 dict=1 fixed=0 load_options=1'
LOAD='Q4R_LOAD72 options=1 mode=none env=0'
PIN=Path(__file__).with_name('server.json')
BUILD='Q4R_TEST63 build='+(json.loads(PIN.read_bytes())['commit'] if PIN.is_file() else 'a'*40)
LEGACY=['Q4R_'+tag+' profile=Fast requested=1' for tag in ('RADEON67','TEST68','TEST69','TEST70')]
CUR='Q4R_TEST73 profile=Fast requested=1 base=0 active=1 gdp=1 copy=1 mtp=1'
OFF='Q4R_TEST73 profile=Fast requested=1 base=0 active=0 gdp=0 copy=0 mtp=0'
MTP='Q4R_MTP73 req=1 enabled=1 pairs=0 proposed=0 selected=0 overridden=0 pure=0 selected72=0 overridden72=0 pure72=0'
COPY='Q4R_COPY73 req=1 eligible=1 probes=0 ready=0 changed=0 w2=0 w3=0 w5=1'
HEADER=[OLD,CFG,CUR,LOAD,BUILD]
BODY=[
    'Q4R_INPUT64 req=1 files=0 tool_results=1',
    'Q4R_ADMIT66 req=1 dict=1 shadow=0 sampled=1 seeded=0',
    'Q4R_STEP72 req=1 round=1 route=0 width=1 keep=1 match=0 depth=16384 mapped=1 us=22 target_us=14',
    'Q4R_ROUND63 req=1 round=1 offered=1 accepted=1 following=2 source=1 rows=2 ctx=16385 replay=0',
    'Q4R_STEP72 req=1 round=2 route=1 width=5 keep=2 match=7 depth=16386 mapped=1 us=41 target_us=31',
    'Q4R_ROUND63 req=1 round=2 offered=5 accepted=2 following=3 source=2 rows=6 ctx=16388 replay=0',
    'Q4R_ROUND63 req=1 round=3 offered=0 accepted=0 following=1 source=0 rows=1 ctx=16389 replay=0',
    'Q4R_ROUND68 req=1 route=mtp width=1 rounds=1 kept=1 zero=0 full=1 us=22',
    'Q4R_TRACK71 req=1 route=mtp width=1 rounds=1 mapped=1 pre_us=6 target_us=14 post_us=2 n0=0 n1=1 n2=0 n3=0 n4=0 n5=0',
    'Q4R_ROUND68 req=1 route=short width=5 rounds=1 kept=2 zero=0 full=0 us=41',
    'Q4R_TRACK71 req=1 route=short width=5 rounds=1 mapped=1 pre_us=7 target_us=31 post_us=3 n0=0 n1=0 n2=1 n3=0 n4=0 n5=0',
    'Q4R_YIELD70 req=1 enabled=1 weak=1 declined=0',
    'Q4R_COPY71 req=1 enabled=1 learned=0',
    'Q4R_COPY72 req=1 enabled=1 weak=1 probes=0 changed=0 declined=0 mtp=0 mixed=0 invalid=0 stored=0 before=0 late=0 across=0',
    'Q4R_COPY72_ARM req=1 band=1 width=5 rounds=1 kept=2 us=41 p1=1 p2=1 p3=0 p4=0 p5=0',
    'Q4R_MTP72 req=1 enabled=1 compared=0 changed=0 sparse=1 filtered=0',
    'Q4R_MTP72_ARM req=1 band=0 width=1 rounds=1 steps=2 us=22',
    COPY,MTP,
    'Q4R_DICT66 req=1 verified=1 offered=5 kept=2 repairs=0 shadow=0',
    'Q4R_END68 req=1 prompt=16383 gen=7 draft=6 accepted=3 pp_us=130000 tg_us=90 restores=0 replay=0 cancelled=0 truncated=0 media=0 cached=0',
    'slot release: id 0 | task 1 | Q4R_END55 gen=7 drafted=6 accepted=3 verifies=2 restores=0 replay=0 cancelled=0 stream_through=7 stop=1',
]


def replace(rows,a,b):
    assert any(a in row for row in rows)
    return [s.replace(a,b) for s in rows]


class Tests(unittest.TestCase):
    def test_copy_and_mtp_thresholds(self):
        # Eleven valid copies, one pending choice. The pair is (2,3) only.
        cfg=dict(active=1,copy=1,mtp=1)
        data=dict(COPY72=dict(enabled=1,changed=6,probes=5,invalid=1),
                  COPY72_ARM={(0,2):dict(rounds=2),(0,3):dict(rounds=3),(0,5):dict(rounds=6)},
                  COPY73=dict(eligible=11,w2=2,w3=3,w5=6,ready=1,changed=1,probes=4),
                  MTP72=dict(enabled=1,sparse=3,changed=1),
                  MTP72_ARM={(1,2):dict(rounds=9),(1,3):dict(rounds=8),(2,1):dict(rounds=10)},
                  MTP73=dict(enabled=1,pairs=3,proposed=2,selected=1,overridden=1,pure=1,
                             selected72=0,overridden72=1,pure72=0))
        audit73(data,cfg)
        for tag,field,value in [
            ('COPY72','invalid',0),('COPY72','probes',6),('COPY72','changed',4),
            ('COPY73','eligible',12),('COPY73','w2',3),('COPY73','ready',2),('COPY73','changed',2),
            ('MTP73','enabled',0),('MTP73','pairs',4),('MTP73','proposed',3),('MTP73','selected',2),
            ('MTP73','overridden',0),('MTP73','pure',2),('MTP73','pure72',1),('MTP73','overridden72',0)]:
            with self.subTest(tag=tag,field=field),self.assertRaises(ValueError):
                audit73({**data,tag:{**data[tag],field:value}},cfg)
        for tag,old,new in [('COPY72_ARM',(0,2),(1,2)),('MTP72_ARM',(1,2),(0,2))]:
            grouped=data[tag].copy()
            grouped[new]=grouped.pop(old)
            with self.assertRaises(ValueError):
                audit73({**data,tag:grouped},cfg)

    def test_controls(self):
        inactive='Q4R_TEST72 profile=Fast requested=1 base=0 active=0 gdp=0 moe=0 copy=0 mtp=0 track=0 grid=0 dict=1 fixed=0 load_options=1'
        old='Q4R_TEST71 profile=Fast requested=1 base=0 active=0 p1=0 p2=0 decode=0 copy=0 rank=0 pair=0 track=0'
        body=[z for z in BODY if z.split()[0] in ('Q4R_INPUT64','Q4R_ADMIT66','Q4R_ROUND63','Q4R_ROUND68','Q4R_DICT66','Q4R_END68','slot')]
        r=summarize(replace([old,inactive,OFF,BUILD],'Fast','Control')+body)
        self.assertEqual((r['status'],r['variant']),('OBSERVED','Control'),r)
        check='Q4R_CHECK73 path=gdp rows=3 equal=1 gdp72=1 gdp70=1 reference=1 disabled=0'
        r=summarize(replace(HEADER,'Fast','Check')+[check]+BODY)
        self.assertEqual((r['status'],r['variant'],r['checks']),('OBSERVED','Check',1))
        for bad in [check.replace('gdp72=1','gdp72=0'),check.replace('disabled=0','disabled=1'),
                    'Q4R_GDP73 mismatch=1 reference=1 disabled=1 fallback=private_ZZ']:
            r=summarize(HEADER+[bad]+BODY)
            self.assertEqual(r['status'],'INVALID')
            self.assertNotIn('private_ZZ',json.dumps(r))

    def test_pins_and_redaction(self):
        bad=HEADER+[MTP.replace('pairs=0','pairs=private_ZZ')]+BODY
        r=summarize(bad)
        self.assertEqual(r['status'],'INVALID')
        self.assertNotIn('private_ZZ',json.dumps(r))
        self.assertIn('invalid_MTP73',r['invalid'])
        if PIN.is_file():
            r=summarize(replace(HEADER,BUILD,'Q4R_TEST63 build='+'f'*40)+BODY)
            self.assertIn('wrong_build',r['invalid'])

    def test_rounds(self):
        r=summarize(iter(HEADER+BODY))
        self.assertEqual(r['status'],'OBSERVED',r)
        self.assertEqual(r['groups']['timed'],dict(requests=1,rounds=3,serial=1,verified_steps=6,
            generated=7,draft=6,accepted=3,steps72=2,mapped=2,round_us=63,target_us=45,tg_us=90,generated_after_first=6,generated_per_s=66666.6667))
        self.assertEqual(r['requests'][0]['copy_arms'][0]['kept'],2)

    def test_mutations(self):
        for a,b in [('ctx=16385','ctx=16386'),('round=2','round=1'),('source=2','source=1'),
            ('following=3','following=2'),('rows=6','rows=3'),('match=7','match=8'),('keep=1','keep=0'),
            ('us=41 target','us=40 target'),('target_us=31 post','target_us=30 post'),('n2=1','n2=0'),
            ('full=0','full=1'),('width=1 rounds=1 kept=1','width=1 rounds=1 kept=0'),
            ('mapped=1 pre','mapped=0 pre'),('pre_us=7','pre_us=6'),('p1=1 p2=1 p3=0','p1=1 p2=0 p3=1'),
            ('us=41 p1','us=40 p1'),('p5=0','p5=1'),('band=1','band=0'),('band=0','band=1'),
            ('steps=2','steps=1'),('steps=2 us=22','steps=2 us=21'),('compared=0','compared=0 compared=0'),
            ('filtered=0','filtered=1'),('changed=0','changed=1'),('probes=0','probes=2'),('stored=0','stored=1'),
            ('invalid=0','invalid=1'),('verifies=2','verifies=1'),('drafted=6','drafted=5'),
            ('task 1','task 2'),('seeded=0','seeded=1'),('target_us=14','target_us=-1')]:
            with self.subTest(mutation=a):
                self.assertNotEqual(summarize(HEADER+replace(BODY,a,b))['status'],'OBSERVED')

    def test_missing_and_duplicate(self):
        for i in range(len(HEADER+BODY)):
            items=HEADER+BODY
            with self.subTest(row=i):
                self.assertNotEqual(summarize(items[:i]+items[i+1:])['status'],'OBSERVED')
                self.assertEqual(summarize(items[:i+1]+items[i:])['status'],'INVALID')

    def test_modes(self):
        for tag,group in [('Q4R_BLOCK68 req=1 pair=2','calibration'),('Q4R_PP68 req=1 phase=1','calibration'),
                          ('Q4R_CHECK72 equal=1','check'),('Q4R_JIT69 req=1 shadow=1 rounds=3 us=8','with_observer')]:
            with self.subTest(mode=group):
                r=summarize(HEADER+BODY[:-2]+[tag]+BODY[-2:])
                self.assertEqual(list(r['groups']),[group],r)
        self.assertEqual(list(summarize(replace(HEADER,'Fast','Check')+BODY)['groups']),['check'])
        self.assertEqual(summarize(HEADER+['Q4R_CHECK72 equal=0']+BODY)['status'],'INVALID')
        r=summarize(HEADER+BODY+[s.replace('req=1','req=2').replace('task 1','task 2') for s in BODY[:-1]])
        self.assertEqual((r['status'],len(r['requests']),r['excluded']),('INCOMPLETE',1,{'missing_end':1}))

    def test_failure(self):
        for a,b in [('stop=1','stop=0'),('cancelled=0','cancelled=1'),('restores=0','restores=1'),
                    ('truncated=0','truncated=1'),('stream_through=7','stream_through=6')]:
            r=summarize(HEADER+replace(BODY,a,b))
            self.assertFalse(r['groups'])
            self.assertEqual(r['status'],'INCOMPLETE')
        self.assertEqual(summarize(HEADER+['Q4R_ERROR64 req=1 context=1']+BODY)['status'],'INVALID')
        self.assertEqual(summarize(HEADER+['Q4R_CANCEL64 req=1 active=1']+BODY)['excluded'],{'cancelled':1})

    def test_base_override(self):
        cfg='Q4R_TEST72 profile=Fast requested=1 base=1 active=0 gdp=0 moe=0 copy=0 mtp=0 track=0 grid=0 dict=1 fixed=0 load_options=1'
        old=[s for s in BODY if '72' not in s and '73' not in s]
        r=summarize(LEGACY+[OLD,cfg,OFF,BUILD]+old)
        self.assertEqual((r['status'],r['variant']),('OBSERVED','Test72-Base'),r)
        self.assertEqual(summarize([OLD,cfg,OFF,BUILD]+BODY)['status'],'INVALID')
        self.assertEqual(summarize([OLD,cfg,OFF,LOAD]+old)['status'],'INVALID')
        self.assertEqual(summarize([OLD.replace('base=0','base=1'),cfg,OFF]+old)['status'],'INVALID')
        for change in [('requested=1','requested=0'),('base=1','base=0'),('gdp=0','gdp=1')]:
            self.assertEqual(summarize(LEGACY+[OLD,cfg.replace(*change),OFF,BUILD]+old)['variant'],'Override')
        self.assertEqual(summarize(replace(HEADER,'mode=none','mode=mmap')+BODY)['variant'],'Override')
        self.assertEqual(summarize(replace(HEADER,'options=1','options=2')+BODY)['notices']['duplicate_load_options'],1)
        self.assertEqual(summarize([OLD,CFG,CUR,LOAD.replace('options=1','options=2')]+BODY)['status'],'INVALID')

    def test_studio(self):
        inherited=['Q4R_INHERITED67 key=LLAMA_MMB','Q4R_INHERITED67 key=LLAMA_TRUNK_DECODE_Q6K']
        studio=LEGACY[-1]+' mmb=1 q6=0'
        r=summarize(inherited+[studio]+HEADER+BODY)
        self.assertEqual((r['status'],r['variant'],r['studio_mmb_q6']),('OBSERVED','Fast',True))
        bare=LEGACY[-1]+' mmb=-1 q6=-1'
        r=summarize([bare]+HEADER+BODY)
        self.assertEqual((r['variant'],r['studio_mmb_q6']),('Fast',False))
        for lines in (inherited+[bare],inherited[:1]+[studio],inherited+[studio.replace('q6=0','q6=1')],
                      [studio.replace('mmb=1','mmb=-1')],inherited+[studio,'Q4R_INHERITED67 key=private_ZZ']):
            report=summarize(lines+HEADER+BODY)
            self.assertEqual(report['variant'],'Override')
            self.assertNotIn('private_ZZ',json.dumps(report))

    def test_grid(self):
        wide='Q4R_P271 enqueue=1 rows=2048 base_grid=320 up_grid=96 down_grid=192 check=0'
        short='Q4R_P271 enqueue=1 rows=1024 base_grid=160 up_grid=48 down_grid=96 check=0'
        r=summarize(replace(HEADER,'grid=0','grid=1')+[wide,short]+BODY)
        self.assertEqual((r['status'],r['variant']),('OBSERVED','Grid'),r)
        self.assertEqual(summarize(HEADER+[wide]+BODY)['status'],'INVALID')

    def test_nodict(self):
        rows=[BODY[0],BODY[3],BODY[5].replace('source=2','source=1'),BODY[6],*BODY[-2:]]
        r=summarize([OLD,CFG.replace('dict=1','dict=0'),CUR,LOAD,BUILD]+rows)
        self.assertEqual((r['status'],r['variant']),('OBSERVED','NoDict'),r)
        self.assertFalse(r['requests'][0]['coverage'])
        self.assertEqual(r['requests'][0]['verified_steps'],6)
        self.assertEqual(summarize([OLD,CFG.replace('dict=1','dict=0'),CUR,LOAD,BUILD]+BODY)['status'],'INVALID')

    def test_fixed(self):
        rows=BODY[:11]+[MTP.replace('enabled=1','enabled=0'),'Q4R_COPY72 req=1 enabled=0 weak=0 probes=0 changed=0 declined=0 mtp=0 mixed=0 invalid=0 stored=0 before=0 late=0 across=0',
                      'Q4R_MTP72 req=1 enabled=0 compared=0 changed=0 sparse=0 filtered=0']+BODY[-3:]
        r=summarize(replace(HEADER,'fixed=0','fixed=1')+rows)
        self.assertEqual((r['status'],r['variant']),('OBSERVED','MTP1'),r)
        self.assertEqual(summarize(replace(HEADER,'fixed=0','fixed=1')+BODY)['status'],'INVALID')

    def test_shadow(self):
        rows=BODY[:11]+[MTP.replace('enabled=1','enabled=0'),'Q4R_COPY72 req=1 enabled=0 weak=0 probes=0 changed=0 declined=0 mtp=0 mixed=0 invalid=0 stored=0 before=0 late=0 across=0',
                      'Q4R_MTP72 req=1 enabled=0 compared=0 changed=0 sparse=0 filtered=0']+BODY[-3:]
        for a,b in [('shadow=0','shadow=1'),('route=1','route=0'),('width=5','width=3'),('offered=5','offered=3'),('rows=6','rows=4'),('draft=6','draft=4'),('drafted=6','drafted=4'),('match=7','match=0'),('source=2','source=1'),
                    ('route=short','route=mtp'),('verified=1 offered=3 kept=2','verified=0 offered=0 kept=0')]:
            rows=replace(rows,a,b)
        r=summarize(HEADER+rows)
        self.assertEqual((r['status'],list(r['groups'])),('OBSERVED',['shadow']),r)

    def test_alternate(self):
        common=BODY[0:11]+BODY[-3:]
        common=replace(HEADER,'copy=1 mtp=1','copy=0 mtp=0')+common
        for route,code,match in [('long',2,8),('mixed',3,4)]:
            rows=replace(common,'route=1','route='+str(code))
            rows=replace(rows,'route=short','route='+route)
            rows=replace(rows,'match=7','match='+str(match))
            if route=='mixed':
                for a,b in [('source=2','source=1'),('width=5','width=3'),('offered=5','offered=3'),('rows=6','rows=4'),('draft=6','draft=4'),('drafted=6','drafted=4')]:
                    rows=replace(rows,a,b)
                rows=replace(rows,'verified=1 offered=3 kept=2','verified=0 offered=0 kept=0')
                rows.insert(-2,'Q4R_MIX67 req=1 shadow=0 mixed=1 prefix=1 prefix_kept=1 tail=2 kept=1')
            r=summarize(rows)
            self.assertEqual(r['status'],'OBSERVED',r)
            self.assertEqual(len(r['requests'][0]['distribution']),2)

    def test_privacy(self):
        secret='untrusted_ZZ'
        for items in (HEADER+[secret]+BODY,[OLD,CFG+' local='+secret,LOAD]+BODY,
                      [OLD,CFG.replace('Fast',secret),LOAD]+BODY,
                      HEADER+['Q4R_CHECK'+secret+' x=y x=y']+BODY):
            self.assertNotIn(secret,json.dumps(summarize(items)))

    def test_consensus(self):
        rows=replace(HEADER,'copy=1 mtp=1','copy=0 mtp=0')+BODY[:11]+BODY[-3:]
        for a,b in [('route=1','route=4'),('match=7','match=3'),('route=short','route=consensus'),
                    ('width=5','width=2'),('offered=5','offered=2'),('rows=6','rows=3'),
                    ('kept=2 zero=0 full=0','kept=2 zero=0 full=1'),('draft=6','draft=3'),('drafted=6','drafted=3')]:
            rows=replace(rows,a,b)
        self.assertEqual(summarize(rows)['status'],'INCOMPLETE')
        rows.insert(-2,'Q4R_DICT68 req=1 verified=1 offered=2 kept=2')
        self.assertEqual(summarize(rows)['status'],'OBSERVED')
        rows[-3]=rows[-3].replace('kept=2','kept=1')
        self.assertEqual(summarize(rows)['status'],'INVALID')

    def test_runtime_failure(self):
        self.assertEqual(summarize(HEADER+BODY+['GGML_ABORT .'])['status'],'INVALID')
        self.assertEqual(summarize(HEADER+BODY+[BUILD])['status'],'INVALID')
        self.assertEqual(summarize(HEADER+replace(BODY,'tg_us=90','tg_us=62'))['status'],'INVALID')
        self.assertEqual(summarize(HEADER+replace(BODY,'ctx=16389','ctx=16390'))['status'],'INVALID')

    def test_unmapped(self):
        items=replace(BODY,'mapped=1 us=22 target_us=14','mapped=0 us=22 target_us=-1')
        items=replace(items,'mapped=1 pre_us=6 target_us=14 post_us=2','mapped=0 pre_us=0 target_us=0 post_us=0')
        r=summarize(HEADER+items)
        self.assertEqual(r['notices']['unmapped_steps'],1)
        self.assertEqual(r['groups']['timed']['target_us'],31)


if __name__=='__main__':
    unittest.main()
