"""Run real HTTP on the disposable tiny-model admission build. No weight downloads."""
from pathlib import Path
import re,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'test62/engine'))
import tables

def main(exe):
    if not __debug__: raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        model=root/'nano.gguf'
        tables.generate(model)
        key=tables.nano.kv('nemochonk.context_length',4,512)
        data=model.read_bytes()
        assert data.count(key)==1
        model.write_bytes(data.replace(key,tables.nano.kv('nemochonk.context_length',4,4096)))
        tables.vision_fixture.tiny.W=128
        tables.vision_fixture.projector(root/'vision.gguf')
        for label,flags in [('off',{}),('veto',dict(Q4R_TRACE63='1',Q4R_NANO_MIX63='1',Q4R_TEST63='0')),
                            ('on',dict(Q4R_TRACE63='1',Q4R_NANO_MIX63='1'))]:
            tables.run(root,exe,label,dict(flags,Q4R_NANO_TABLE62='1',Q4R_NANO_PREFILL62='1'),True,3)
            log=(root/'trial.log').read_text(encoding='utf-8',errors='replace')
            assert re.search(r'Q4R_TEST63 build=[a-f0-9]{40} experimental=1 enabled='+str(int(label!='veto')),log)
            if label!='on':
                assert all(tag not in log for tag in ('Q4R_MEMORY63 ','Q4R_ROUND63 ','Q4R_MIX63 '))
                continue
            phases={int(p) for p in re.findall(r'Q4R_MEMORY63 phase=(\d+)',log)}
            rows=[tuple(map(int,m)) for m in re.findall(r'Q4R_ROUND63 req=\d+ round=(\d+) offered=(\d+) accepted=(\d+) following=(\d+) source=(\d+) rows=(\d+) ctx=\d+ replay=(\d+)',log)]
            totals=re.findall(r'Q4R_REQUEST schema=1 ctx=\d+ cached=\d+ pp=\d+ gen=(\d+) drafted=(\d+) accepted=(\d+) verifies=(\d+)',log)
            print('TRACE63 phases',sorted(phases),'rounds',len(rows),'totals',totals,'shadow_reports',log.count('Q4R_MIX63 '),flush=True)
            assert phases.issuperset({0,1,2,3,4}) and rows
            assert [r[0] for r in rows]==list(range(1,len(rows)+1))
            for _,offered,accepted,following,source,width,replay in rows:
                assert 0<=accepted<=offered<=3 and replay==0
                assert following==1+accepted and width==1+offered and source in (0,1,2)
            (gen,drafted,kept,verifies),=[tuple(map(int,t)) for t in totals]
            assert gen==96 and verifies==sum(r[1]>0 for r in rows)
            assert drafted==sum(r[1] for r in rows) and kept==sum(r[2] for r in rows)
            # A stop at n_predict can shorten the last confirmed group.
            assert gen-1<=sum(r[3] for r in rows)<=gen-1+rows[-1][2]
            assert all(x not in log for x in ('Q4R_INDEX63 dispatch=1','Q4R_GATHER63 dispatch=1','Q4R_EXPERT63 '))
    print('PASS CPU table + prefill profile, trace off, veto, round accounting, no GPU path')
if __name__=='__main__': main(Path(sys.argv[1]).resolve())
