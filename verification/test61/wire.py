"""Disposable synthetic response-reader injection for Windows CPU CI only."""
import json, os, socket, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError

here=Path(__file__).resolve().parent
def prepare(src):
    p=src/'tools/server/server-queue.cpp'
    s=p.read_text(encoding='utf-8')
    tag='                result->update(states[idx]);'
    assert s.count(tag)==1
    # Keep real HTTP routes, template, result state, PEG and serializers.
    # Only replace the synthetic model's output immediately before the reader.
    s=s.replace(tag,r'''                if (const char * mode=std::getenv("Q4R_FIXTURE61_ONLY")) {
                    const std::string variant(mode);
                    const std::string good=R"([TOOL_CALLS]home-assistant__write_sensor[ARGS]{"formula":"2 * x + 3"})";
                    const std::string bad=R"([TOOL_CALLS]home-assistant__write_sensor[ARGS]{"formula":"x)";
                    const std::string text=variant=="mixed"?good+bad:variant=="cut"?bad:good;
                    const size_t n=states[idx].generated_text.size();
                    if (auto * part=dynamic_cast<server_task_result_cmpl_partial*>(result.get())) {
                        if (!part->is_begin && !part->is_progress)
                            part->content=common_chat_input(n==0?text.substr(0,20):n==20?text.substr(20):"");
                    }
                    if (auto * last=dynamic_cast<server_task_result_cmpl_final*>(result.get())) {
                        last->content=common_chat_input(text.substr(n));
                        last->stop=variant=="limit"?STOP_TYPE_LIMIT:STOP_TYPE_EOS;
                    }
                }
'''+tag)
    p.write_text(s,encoding='utf-8')


def request(url, route, stream, valid):
    spec={'name':'home-assistant__write_sensor','description':'Update one synthetic formula.',
          'parameters':{'type':'object','properties':{'formula':{'type':'string'}},'required':['formula']}}
    body={'model':'synthetic','stream':stream,'temperature':0,'max_tokens':4,'parallel_tool_calls':True}
    if route=='chat':
        body.update(messages=[{'role':'user','content':'Change the formula.'}],tools=[{'type':'function','function':spec}])
        path='/v1/chat/completions'
    else:
        body.update(input='Change the formula.',tools=[dict(spec,type='function')])
        path='/v1/responses'
    try:
        with urlopen(Request(url+path,json.dumps(body).encode(),{'Content-Type':'application/json'}),timeout=60) as res:
            data=res.read().decode()
    except HTTPError as e:
        if e.code!=422 or valid or stream:
            print('Unexpected HTTP status',route,stream,e.code,e.read()[:300])
            raise
        data=e.read().decode()
    if not stream:
        r=json.loads(data)
        if not valid:
            assert r['error']['code']=='invalid_tool_call' and not r.get('output') and not r.get('choices')
        return r
    events=[json.loads(line[5:]) for line in data.splitlines() if line.startswith('data:') and line[5:].strip()!='[DONE]']
    if not valid:
        assert 'invalid_tool_call' in data and '"tool_calls"' not in data and 'response.completed' not in data
        assert 'function_call_arguments' not in data and '"function_call"' not in data
        if route=='responses':
            assert events[-1]['type']=='response.failed'
            return events[-1]['response']
        return events[-1]
    if route=='responses':
        assert events[-1]['type']=='response.completed'
        deltas=[e['delta'] for e in events if e['type']=='response.function_call_arguments.delta']
        assert len(deltas)==1 and json.loads(deltas[0])=={'formula':'2 * x + 3'}
        return events[-1]['response']
    choices=[c for e in events for c in e.get('choices',[])]
    calls=[tc for c in choices for tc in c['delta'].get('tool_calls',[])]
    assert len(calls)==1 and choices[-1]['finish_reason']=='tool_calls' and calls[0]['id']
    return {'choices':[{'finish_reason':'tool_calls','message':{'tool_calls':calls}}]}


def serve(root,exe,variant,records):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url='http://127.0.0.1:'+str(port)
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_'))}
    env.update(Q4R_FIXTURE61_ONLY=variant,Q4R_PROFILE='0',PATH=str(exe.parent)+os.pathsep+env.get('PATH',''))
    cmd=[str(exe),'-m','nano.gguf','--host','127.0.0.1','--port',str(port),'--device','none','-ngl','0',
         '-np','1','-c','2048','-b','256','-ub','256','--threads','2','--no-warmup','--fit','off',
         '--flash-attn','on','--spec-type','none','--load-mode','none','-lv','4',
         '--jinja','--chat-template-file','fixture.jinja']
    with (root/'server.log').open('w+b') as log:
        proc=subprocess.Popen(cmd,cwd=root,stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            for _ in range(160):
                if proc.poll() is not None: raise RuntimeError('server exit')
                try:
                    with urlopen(url+'/health',timeout=2) as res:
                        if res.status==200: break
                except OSError: pass
                time.sleep(.25)
            else: raise RuntimeError('health timeout')
            for stream in (False,True):
                for route in ('chat','responses'):
                    print('WIRE61',variant,route,stream,flush=True)
                    r=request(url,route,stream,variant=='good')
                    records.write(json.dumps(dict(case=variant,route=route,valid=variant=='good',response=r))+'\n')
        finally:
            proc.terminate();proc.wait(timeout=45);log.seek(0)
            rows=log.read().decode(errors='replace').splitlines()
            for row in rows:
                if 'Q4R_TOOL61' in row or 'error' in row.lower() or 'failed' in row.lower(): print(row[-240:])
        assert len([r for r in rows if 'Q4R_TOOL61' in r])==4


def main():
    if sys.argv[1]=='prepare':
        prepare(Path(sys.argv[2]));return
    sys.path.insert(0,str(here.parent/'test44'))
    import nano
    exe=Path(sys.argv[2]).resolve()
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        nano.generate(root/'nano.gguf')
        if sys.argv[1]=='logits':
            cases=[(2048,n) for n in (64,32,65,128,256,512,1024,2048)]
            cases.extend((n,64) for n in (64,128,256,512,1024))
            for batch,n in cases:
                run=[sys.executable,str(here/'matrix.py'),'logits','--reference',str(exe),'--candidate',str(exe),
                     '--model',str(root/'nano.gguf'),'--ref-batch','2048','--batch',str(batch),'--tokens','2048','--ref-ubatch','64',
                     '--ubatch',str(n),'--atol','0.001','--rtol','0.001']
                p=subprocess.run(run,capture_output=True,text=True,timeout=240)
                print('LOGITS61',n,p.returncode,p.stdout[-1500:],p.stderr[-250:],flush=True)
                if p.returncode not in (0,1) or not p.stdout.strip(): raise RuntimeError('no comparison')
                report=json.loads(p.stdout)
                if (report['nonfinite_values'] or report['outside_tolerance'] or report['top1_equal']!=1
                        or report['top5_set_equal']!=1 or report['compared_prefix_lengths']!=[2048]
                        or report['candidate_effective']['batch']!=batch or report['candidate_effective']['ubatch']!=n):
                    raise RuntimeError('unexpected synthetic result or shape')
            return
        (root/'fixture.jinja').write_bytes(Path(sys.argv[3]).read_bytes())
        with (root/'records.jsonl').open('w',encoding='utf-8') as out:
            for mode in ('good','cut','limit','mixed'): serve(root,exe,mode,out)
        subprocess.run([sys.executable,str(here/'mcp61.py'),'--records',str(root/'records.jsonl')],check=True)
        print('PASS61 wire and persisted readback')
if __name__=='__main__': main()
