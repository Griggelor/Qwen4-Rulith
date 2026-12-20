"""Probe the actual Windows launcher with synthetic metadata, without model inference."""
from pathlib import Path
import os, re, subprocess, sys, tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'portable'))
from profile_probe import gguf_fixture,write_fixture
exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    flash=gguf_fixture(root/'flash.gguf','flash',123)
    other=gguf_fixture(root/'other.gguf','q8',7)
    muse=write_fixture(root/'muse.gguf',{'general.architecture':'muse-glimmer',
        'muse-glimmer.block_count':52,'muse-glimmer.embedding_length':6656})
    nano=write_fixture(root/'nano.gguf',{'general.architecture':'nemochonk',
        'nemochonk.block_count':41,'nemochonk.nextn_predict_layers':1,
        'nemochonk.embedding_length':3072,'nemochonk.expert_count':512,'nemochonk.expert_used_count':10})
    cases=[(flash,{},'flash match depth prefix'),(muse,{},'muse match depth pause muse_adapt prefix'),
           (nano,{},'nano mask q8 match depth pause nano46 prefix'),(other,{},''),
           (nano,{'Q4R_NANO_MASK49':'0','Q4R_MATCH49':'0'},'nano q8 depth pause nano46 prefix'),
           (nano,{'Q4R_PROFILE':'0'},''),(flash,{'Q4R_TEST53':'0'},''),(muse,{'Q4R_COMPAT45':'1'},''),
           (flash,{'Q4R_PERF_AUTO':'0'},'')]
    for f,settings,expected in cases:
        env={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','LLAMA_','STRIX_','GGML_'))}
        env.update(Q4R_PERF_PROBE_ONLY='1',**settings)
        r=subprocess.run([exe,'--model',f,'--n-gpu-layers','1','--parallel','1'],env=env,cwd=root,
                         capture_output=True,text=True,errors='replace',timeout=60)
        log=r.stdout+r.stderr
        found=[l.split('Q4R_PROFILE53 ')[1] for l in log.splitlines() if 'Q4R_PROFILE53 ' in l]
        if r.returncode or len(found)!=1: raise RuntimeError((r.returncode,found,log[-600:]))
        values=dict(re.findall(r'(\w+)=(-?\d+)',found[0]))
        enabled={k for k,v in values.items() if v=='1' and k!='active'}
        if enabled!=set(expected.split()) or values['active']!=str(int(bool(expected))):
            raise AssertionError((expected,values))
        print('PASS PROFILE53',f.stem,settings,found[0],flush=True)
