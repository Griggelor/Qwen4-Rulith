"""Launch production Windows binary with small GGUF headers. No real weights required."""
from pathlib import Path
import os,subprocess,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'portable'))
from profile_probe import gguf_fixture,write_fixture
exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    target=write_fixture(root/'flash.gguf',{'general.architecture':'qwen4exp',
        'qwen4exp.block_count':48,'qwen4exp.embedding_length':2560,
        'qwen4exp.attention.head_count':24,'qwen4exp.attention.head_count_kv':2,
        'qwen4exp.expert_count':512,'qwen4exp.expert_used_count':10})
    mtp=gguf_fixture(root/'mtp head.gguf','flash',15,1)
    bad=gguf_fixture(root/'bad.gguf','flash','bad')
    nano=write_fixture(root/'nano.gguf',{'general.architecture':'nemochonk',
        'nemochonk.block_count':41,'nemochonk.nextn_predict_layers':1,
        'nemochonk.embedding_length':3072,'nemochonk.expert_count':512,'nemochonk.expert_used_count':10})
    def probe(f,settings,*opts):
        env={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','LLAMA_','STRIX_','GGML_'))}
        env.update(Q4R_PERF_PROBE_ONLY='1',**settings)
        r=subprocess.run([exe,'--model',f,'--n-gpu-layers','1','--parallel','1',*opts],env=env,cwd=root,
                         capture_output=True,text=True,errors='replace',timeout=60)
        log=r.stdout+r.stderr
        if r.returncode or 'Q4R_TEST55 build=' not in log: raise RuntimeError(log[-1000:])
        return log
    def require(log,*words):
        for w in words:
            if w not in log: raise AssertionError((w,log[:2300]))
        print('PASS PROFILE55',*words)
    require(probe(target,{}),'selected=mtp','Q4R_PROFILE53 active=1 nano=0 muse=0 flash=1','route=1')
    require(probe(target,{},'--mmproj',str(bad)),'projector=1','flash=1','selected=mtp')
    require(probe(target,{'Q4R_TEST55':'0'}),'Q4R_PROFILE53 active=0','Q4R_PERF_AUTO schema=1 family=0')
    require(probe(bad,{}),'Q4R_PROFILE53 active=0')
    require(probe(nano,{}),'Q4R_PROFILE54 active=1 mtp=1 sparse=1 router=1 gdp=1 direct=1 prune=1 pair=1 tail=1')
    require(probe(nano,{'Q4R_TEST54':'0','Q4R_ROUTE55':'0'}),'Q4R_PROFILE54 active=0','route=0')
    require(probe(nano,{'Q4R_TEST55':'0'}),'Q4R_PROFILE54 active=0')
    require(probe(nano,{'Q4R_NANO_PAIR54':'0'}),'pair=0 tail=1','Q4R_FEATURE55 key=Q4R_NANO_PAIR54 source=environment requested=1 configured=0')
    if 'selected=mtp' in probe(target,{},'--spec-type','none'): raise AssertionError('explicit none')
    require(probe(target,{},'-md',str(mtp),'--spec-type','draft-mtp','--spec-type','draft-dflash2',
        '--spec-draft-model',str(bad)),'explicit_pair=1 mtp=1 approved_sidecar=0 dual=0')
