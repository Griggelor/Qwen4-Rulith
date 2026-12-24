"""Non-exported CI probe. Substitute the fixture shape and device only."""
import runpy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test66'))
import stage66

production=stage66.apply
def fixture(s):
    s=production(s)
    def replace_one(a,b):
        nonlocal s
        if s.count(a)!=1: raise RuntimeError(a)
        s=s.replace(a,b)
    # No extra code path in the delivered DLL. Q4R_TEST34_SMALL is also
    # needed by the original CPU fixture. No verifier/rollback change.
    replace_one('const bool nano33 = family33==q4r33::nano;',
                '''const bool nano33 = q4r63::flag("Q4R_TEST34_SMALL") &&
                llama_model_n_embd(model_tgt)==128 && params_base.n_gpu_layers==0;''')
    a=s.index('        char ft6[16]={};')
    b=s.index('        if (nano33 && q4r63::trace()) SRV_INF("Q4R_WIDTH63R6',a)
    block=s[a:b]
    start=block.index('        char ft6')
    stop=block.index('        split_dict66=')
    block=block[:start]+'''        const bool pair6=nano33 && head && head!=model_tgt &&
            llama_model_n_layer_nextn(head)==1 && llama_model_n_layer_nextn(model_tgt)==0 &&
            llama_model_n_embd_out(head)==llama_model_n_embd_out(model_tgt);
'''+block[stop:]
    if block.count('params_base.n_gpu_layers!=0')!=3: raise RuntimeError('device anchors')
    s=s[:a]+block.replace('params_base.n_gpu_layers!=0','params_base.n_gpu_layers==0')+s[b:]
    return s
if __name__=='__main__':
    stage66.fixture67=True
    stage66.apply=fixture
    runpy.run_path(str(Path(__file__).with_name('server.py')),run_name='__main__')
