"""Generate two independent tiny targets and execute the isolated verifier."""
import os,subprocess,sys,tempfile
from pathlib import Path
verify=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(verify/'test44'),str(verify/'test36')]
import nano
import mixed

folder=Path('package/hip').resolve()
env={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','STRIX_','GGML_','LLAMA_'))}
env['PATH']=str(folder)+os.pathsep+env.get('PATH','')
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    nano.generate(root/'nano.gguf')
    data,off=mixed.generate(root/'muse.gguf')
    mixed.binary(root/'muse.gguf',data,off,0)
    codes=[]
    for model in ('muse','nano'):
        print('BEGIN',model,flush=True)
        codes.append(subprocess.run([folder/'fork.exe',root/(model+'.gguf')],cwd=folder,env=env,timeout=140).returncode)
    nano.require(codes==[0,0],f'branch verification failed {codes}')
