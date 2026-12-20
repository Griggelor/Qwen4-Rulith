"""Exercise the actual MTP HTTP driver with an isolated, tiny Nano shape."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test44'))
import nano

work=Path('work').resolve()
src=work/'rulith/src/llama.cpp/tools/server/server-context.cpp'
out=work/'cpu'
temp=work/'nano45'
shutil.copytree(work/'reference',temp)
saved=src.read_bytes()
needle=b'        return q4r33::identify(arch,llama_model_n_layer(model)'
assert saved.count(needle)==1
try:
    src.write_bytes(saved.replace(needle,b'''        if (!strcmp(arch,"nemochonk") && llama_model_n_embd(model)==128 &&
                llama_vocab_n_tokens(llama_model_get_vocab(model))==272) {
            SRV_INF("%s","TEST_ONLY_NANO45 admission\\n");
            return q4r33::nano;
        }
'''+needle))
    subprocess.run(['ninja','-C',out,'-j','3','llama-server-impl'],check=True)
    name='llama-server-impl.dll'
    assert b'TEST_ONLY_NANO45' in (out/'bin'/name).read_bytes()
    assert b'TEST_ONLY_NANO45' not in (work/'reference/hip'/name).read_bytes()
    shutil.copyfile(out/'bin'/name,temp/'hip'/name)
finally:
    src.write_bytes(saved)
exe=temp/'hip/llama-server.exe'
with tempfile.TemporaryDirectory() as d:
    model=Path(d)/'binary.gguf'
    nano.generate(model,True)
    baseline=nano.run(exe,model,0,'f16',True,False)
    popen=subprocess.Popen
    for mode in ('0','1'):
        def launch(*args,**kw):
            kw['env'].update(Q4R_REALTIME45=mode)
            return popen(*args,**kw)
        with patch.object(subprocess,'Popen',launch):
            result=nano.run(exe,model,5,'f16',True,True)
        assert result==baseline,'greedy parity'
        log=next(Path(d).glob('*depth5*.log')).read_text(encoding='utf-8',errors='replace')
        assert 'TEST_ONLY_NANO45' in log
        assert ('Q4R_REALTIME45 active=1 model=1' in log)==(mode=='1')
        assert ('Q4R_ROUTE45 source=1 ' in log)==(mode=='1')
        print('PASS isolated Nano MTP parity, realtime='+mode)
