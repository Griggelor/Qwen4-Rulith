"""Launch a clean CPU-only server using synthetic weights and a tool-aware template."""
from pathlib import Path
import os, socket, subprocess, sys, tempfile, time
from urllib.request import urlopen
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test44'))
import nano
exe=Path(sys.argv[1]).resolve()
template="""{% for m in messages %}{{ '<|' + m.role + '|>' }}{% if m.tool_calls is defined %}{% for c in m.tool_calls %}{{ c.id }} {{ c.function.name }} {{ c.function.arguments | tojson }}{% endfor %}{% endif %}{% if m.tool_call_id is defined %}{{ m.tool_call_id }}{% endif %}{% if m.content is string %}{{ m.content }}{% endif %}{{ '<|end|>' }}{% endfor %}{% if add_generation_prompt %}{{ '<|assistant|>' }}{% endif %}"""
def test(root,mode):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url='http://127.0.0.1:'+str(port)
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_'))}
    env.update(Q4R_PROFILE='0',PATH=str(exe.parent)+os.pathsep+env.get('PATH',''))
    if mode!='default': env['Q4R_TEST60_RECOVER']='1'
    if mode=='off': env['Q4R_TEST60']='0'
    cmd=[str(exe),'-m','nano.gguf','--host','127.0.0.1','--port',str(port),'--device','none','-ngl','0',
         '-np','1','-c','512','-b','256','-ub','256','--threads','2','--no-warmup','--fit','off',
         '--flash-attn','on','--spec-type','none','--load-mode','none','-lv','4',
         '--jinja','--chat-template-file','fixture.jinja','--prefill-assistant']
    with (root/'server.log').open('w+b') as log:
        proc=subprocess.Popen(cmd,cwd=root,stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            for _ in range(160):
                if proc.poll() is not None: raise RuntimeError('server exit '+str(proc.returncode))
                try:
                    with urlopen(url+'/health',timeout=2) as r:
                        if r.status==200: break
                except OSError: pass
                time.sleep(.25)
            else: raise RuntimeError('health timeout')
            subprocess.run([sys.executable,str(here/'http_smoke.py'),'--url',url+'/v1/chat/completions','--mode',mode],check=True)
        finally:
            proc.terminate();proc.wait(timeout=45)
            log.seek(0)
            rows=log.read().decode(errors='replace').splitlines()
            for row in rows:
                if 'Q4R_TEST60 action=' in row or 'error' in row.lower() or 'failed' in row.lower():
                    print(row[-200:])
        events='\n'.join(rows)
        assert ('Q4R_TEST60 action=reject' in events)==(mode!='off')
        assert ('Q4R_TEST60 action=continue_prior_text' in events)==(mode=='recover')
        print('PASS tool handling',mode,flush=True)
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    nano.generate(root/'nano.gguf')
    (root/'fixture.jinja').write_text(template,encoding='utf-8')
    for mode in ('default','recover','off'): test(root,mode)
