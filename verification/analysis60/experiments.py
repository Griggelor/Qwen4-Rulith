#!/usr/bin/env python3
"""Private, loopback-only Test60 experiments with aggregate measurements."""
import argparse
import copy
import json
import math
import os
import statistics
import socket
import subprocess
import sys
import report
from device import confirmed_vram
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

VARIANTS = {
    'vram': [('gpu', {}), ('vram_off', {'Q4R_VRAM59':'0'}), ('test59_off', {'Q4R_TEST59':'0'})],
    'nano': [('default', {}), ('lookup_off', {'Q4R_LOOKUP32':'0'}), ('target', {}),
             ('guard_shadow', {'Q4R_REPEAT58_SHADOW':'1'})],
    'flash': [('default', {}), ('rollback', {'Q4R_TEST58':'0'}),
              ('vision_off', {'Q4R_VISION57':'0'}), ('width_off', {'Q4R_WIDTH58':'0'}),
              ('budget_off', {'Q4R_BUDGET58':'0'})] +
             [('width%d' % n, {'Q4R_WIDTH58_FIXED':str(n)}) for n in (0,1,2,3)],
    'muse': [('default', {}), ('rollback', {'Q4R_TEST58':'0'}),
             ('width2', {'Q4R_MUSE58_FIXED':'2'}), ('width3', {'Q4R_MUSE58_FIXED':'3'}),
             ('pause_off', {'Q4R_PAUSE43':'0'}),
             ('trace_off', {'Q4R_MUSE57_TRACE':'0'}),
             ('fence', {'Q4R_MUSE57_TRACE':'1', 'Q4R_MUSE57_FENCE':'1'})],
}

for family in ('nano','muse','flash'):
    VARIANTS[family].append(('baseline59',{'Q4R_TEST60':'0'}))
VARIANTS['nano'] += [('nano'+str(w),{'Q4R_NANO60_WIDTH':str(w)}) for w in (1,2,3)]
VARIANTS['nano'] += [('prefill_trace',{'Q4R_NANO_PREFILL60':'1','Q4R_NANO60_TRACE':'1'}),
                     ('pair54',{'Q4R_NANO_PAIR54':'1'}),('w1',{'Q4R_NANO_PAIR54':'1','Q4R_NANO_W1_60':'1'})]
VARIANTS['flash'] += [('dual59',{'Q4R_FLASH60':'0'}),('images59',{'Q4R_FLASH_VISION60':'0'})]
VARIANTS['muse'] += [('cost_off',{'Q4R_MUSE60_COST':'0'}),('tool_view',{'Q4R_TOOL60':'1'})]

def check(ok, message):
    if not ok:
        raise ValueError(message)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError('redirect blocked')

def read_counters(pipe, output):
    # Drain continuously. Never store or echo the process log, even on failure.
    try:
        output.extend(report.parse(line.decode('utf-8',errors='replace') for line in pipe if b'Q4R_' in line))
    except Exception:
        output.clear()
        for _ in pipe: pass
    finally:
        pipe.close()

def route_check(runs,name,expected):
    if len(runs)!=1 or not runs[0]['test59']: return 'wrong_build_or_incomplete'
    r=runs[0]
    if not r['test60'] or r.get('enabled60')!=int(name!='baseline59'): return 'wrong_test60_state'
    requests=r['requests']
    if len(requests)!=expected or any(x['outcome']!='finished' for x in requests):
        return 'stopped_or_incomplete'
    if any(x.get('route_counts_match') is False for x in requests): return 'counters_differ'
    if name in ('gpu','vram_off','test59_off'):
        gate=r.get('admission59',{})
        load=r.get('load',{})
        active=int(name=='gpu')
        if gate.get('requested')!=active or r.get('vram59',{}).get('vram')!=active:
            return 'switch_unconfirmed'
        if gate.get('gpu')!=active: return 'placement_ineligible'
        if active:
            if not confirmed_vram(r): return 'gpu_pair_unconfirmed'
        elif r.get('effective_pre_source59')!='legacy58':
            return 'legacy_gate_unconfirmed'
        if load.get('mode') not in ('dual','mtp') or load.get('mode')!=r.get('owner'):
            return 'load_unconfirmed'
        if load.get('mode')=='mtp' and load.get('fallback')!='budget':
            return 'unexpected_fallback'
        if any(p.get('active') for p in r.get('pressure59',[])): return 'under_pressure'
        if load.get('mode')=='dual':
            switches=[x.get('switch',{}) for x in requests]
            if any(z.get('mode') not in ('mtp','dual') or z.get('pressure')!=0 for z in switches):
                return 'mode_unconfirmed'
            for x,z in zip(requests,switches):
                if z['mode']=='mtp' and not z.get('image'): return 'unexpected_mtp'
                if z['mode']=='dual' and z.get('image')!=0: return 'unexpected_dual'
            owners={e.get('owner') for x in requests if x['switch']['mode']=='dual'
                    for e in x.get('examples',[]) if e.get('proposed',0)>0}
            if not {1,2}.issubset(owners): return 'missing_proposals'
    if name in ('nano1','nano2','nano3'):
        w=int(name[-1]); gate=r.get('nano60',{})
        if gate.get('active')!=1 or gate.get('fixed')!=w: return 'nano_not_admitted'
        counts=r.get('choice_blocks60',[0,0,0])
        if not counts[w-1] or sum(counts)!=counts[w-1]: return 'width_not_isolated'
    if name=='prefill_trace':
        return 'trace_only' if r.get('prefill60',{}).get('dispatch') else 'dispatch_unconfirmed'
    if name in ('pair54','w1'):
        marker='w1_60' if name=='w1' else 'pair54'
        if r.get(marker,{}).get('enqueue')!=1: return 'enqueue_unconfirmed'
        if name=='pair54' and r.get('w1_60'): return 'wrong_w1_variant'
        return 'enqueue_only'
    if name=='tool_view' and not r.get('last_tool60',{}).get('selected'): return 'no_tool_proposals'
    if name=='cost_off' and r.get('last_muse60',{}).get('cost')!=0: return 'cost_switch_unconfirmed'
    if name=='images59' and r.get('last_vision60',{}).get('active')!=0: return 'media_switch_unconfirmed'
    if name=='dual59' and (not any(x.get('switch',{}).get('mode')=='dual' for x in requests) or
                            any(x.get('flash60') for x in requests)): return 'dual_switch_unconfirmed'
    if name=='target' and (r['owner']!='target' or any(x['end']['drafted'] for x in requests)):
        return 'target_not_confirmed'
    if name=='lookup_off' and not all(x.get('gate32',{}).get('lookup')==0 for x in requests):
        return 'lookup_veto_unconfirmed'
    if name.startswith('width') and name[-1].isdigit():
        width=int(name[-1])
        if not any((x.get('width58',{}).get('fixed')==width and x['width58'].get('active')) or
                   (x.get('muse58',{}).get('fixed')==width and x['muse58'].get('policy')) for x in requests):
            return 'width_policy_inactive'
        measured=[z for x in requests for z in x['routes'] if z['name'] in ('mtp','dflash2')]
        if width==0:
            if measured or not any(z['name']=='target' for x in requests for z in x['routes']):
                return 'direct_steps_unconfirmed'
        elif not measured or any(z.get('requested')!=width for z in measured):
            return 'fixed_width_not_observed_or_capped'
    if name=='width_off' and not any(x.get('width58',{}).get('active')==0 for x in requests):
        return 'width_veto_unconfirmed'
    if name=='budget_off' and ('budget58' in r or 'budget' not in r):
        return 'budget_veto_unconfirmed'
    if name=='trace_off' and (r['owner']!='dflash2' or r['muse']):
        return 'trace_veto_unconfirmed'
    if name=='pause_off' and not all(x.get('muse58',{}).get('pause')==0 and
            not x.get('pause43',{}).get('skipped',0) for x in requests):
        return 'pause_veto_unconfirmed'
    if name=='vision_off' and not any(x.get('vision',{}).get('route')==0 for x in requests):
        return 'vision_veto_unconfirmed'
    if name=='fence' and not any(x.get('fenced') for x in r['muse']):
        return 'fence_unconfirmed'
    if name=='guard_shadow' and not all(x.get('guard58',{}).get('shadow') for x in requests):
        return 'guard_unconfirmed'
    if name=='rollback' and r.get('enabled58'): return 'rollback_unconfirmed'
    return 'complete'

def request_json(opener, url, payload=None, timeout=30):
    data = None if payload is None else json.dumps(payload, allow_nan=False).encode()
    req = Request(url, data, {'Content-Type':'application/json'})
    with opener.open(req, timeout=timeout) as response:
        return json.load(response)

def finite_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0

def load_sequence(path):
    if path:
        with open(path, encoding='utf-8') as f: data = json.load(f)
    else:
        data = [{'model':'local', 'messages':[{'role':'user','content':'Count from one to five.'}],
                 'temperature':0.6, 'max_tokens':256}]
    check(isinstance(data, list) and data, 'request file must contain a nonempty JSON array')
    for item in data:
        check(isinstance(item, dict) and isinstance(item.get('messages'), list) and item['messages'], 'invalid chat request')
        check(item.get('stream', False) is False, 'streaming is not supported')
        check(finite_number(item.get('temperature', 0)), 'invalid temperature')
        if 'seed' in item: check(isinstance(item['seed'], int) and not isinstance(item['seed'], bool), 'invalid seed')
    return data

def eligible(request):
    # Absence of an explicit temperature is server-dependent, not a greedy guarantee.
    return request.get('temperature') == 0 and isinstance(request.get('seed'), int) and not isinstance(request.get('seed'), bool)

def response_info(response):
    check(isinstance(response, dict) and isinstance(response.get('choices'), list) and response['choices'], 'invalid response')
    c = response['choices'][0]
    check(isinstance(c, dict) and isinstance(c.get('message'), dict), 'missing response message')
    usage = response.get('usage', {})
    check(isinstance(usage, dict), 'invalid usage')
    counts = {}
    for name in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
        if name in usage:
            check(finite_number(usage[name]) and int(usage[name]) == usage[name], 'invalid token count')
            counts[name] = usage[name]
    if len(counts) == 3:
        check(counts['total_tokens'] == counts['prompt_tokens'] + counts['completion_tokens'], 'inconsistent usage')
    timings = response.get('timings', {})
    check(isinstance(timings, dict), 'invalid timings')
    safe = {}
    for key in ('cache_n','prompt_n','prompt_ms','predicted_n','predicted_ms','draft_n','draft_n_accepted'):
        if key in timings:
            check(finite_number(timings[key]), 'invalid timing or counter')
            safe[key] = timings[key]
    if 'draft_n' in safe and 'draft_n_accepted' in safe:
        check(safe['draft_n_accepted'] <= safe['draft_n'], 'invalid draft acceptance')
    # Kept only in memory; no hashes, text, tool arguments, or paths in reports.
    return (c['message'], c.get('finish_reason')), counts, safe

def run_sequence(opener, base, sequence, timeout):
    results=[]
    for request in sequence:
        t=time.perf_counter()
        response=request_json(opener, base+'/v1/chat/completions', request, timeout)
        elapsed=(time.perf_counter()-t)*1000
        value, usage, timings=response_info(response)
        results.append((value, {'wall_ms':round(elapsed,3), 'usage':usage, 'timings':timings}))
    return results

def run(args):
    check(args.repeats >= 1 and args.timeout > 0, 'invalid repeats or timeout')
    sequence=load_sequence(args.requests)
    check(args.command, 'supply server command after --')
    command=args.command[1:] if args.command[0] == '--' else args.command
    check(command, 'missing server command')
    if args.family=='nano':
        check(not any(x.split('=')[0] in ('--spec-type','-md','--model-draft','--spec-draft-model') for x in command),
              'Nano matrix manages --spec-type and draft selection')
    check(not any(x.split('=')[0] in ('--host','--port','-p') for x in command),
          'diagnostic runner manages loopback host and port')
    variants=VARIANTS[args.family]
    if args.variant:
        variants=[z for z in variants if z[0] in args.variant]
        check(len(variants)==len(set(args.variant)), 'unknown variant')
    opener=build_opener(ProxyHandler({}),NoRedirect())
    refs={}
    samples={}
    for repeat in range(args.repeats):
        order=variants if repeat % 2 == 0 else list(reversed(variants))
        for name, changes in order:
            env={k:v for k,v in os.environ.items() if not k.upper().startswith(('Q4R_','STRIX_','LLAMA_','GGML_','NEMO_'))}
            env.update(changes)
            cmd=command + (['--spec-type','none'] if args.family == 'nano' and name == 'target' else [])
            # A fresh OS-selected port also avoids TIME_WAIT between variants.
            with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as probe:
                probe.bind(('127.0.0.1',0))
                port=probe.getsockname()[1]
            cmd+=['--host','127.0.0.1','--port',str(port)]
            base='http://127.0.0.1:'+str(port)
            counters=[]; measured=[]
            proc=subprocess.Popen(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            reader=threading.Thread(target=read_counters,args=(proc.stdout,counters),daemon=True)
            reader.start()
            try:
                start=time.perf_counter()
                while True:
                    check(proc.poll() is None, 'server exited during startup')
                    try:
                        request_json(opener,base+'/health',timeout=2)
                        break
                    except (OSError, ValueError):
                        if time.perf_counter()-start > args.timeout: raise TimeoutError('server startup timeout')
                        time.sleep(.2)
                load_ms=(time.perf_counter()-start)*1000
                for phase in ('cold','warm'):
                    results=run_sequence(opener,base,sequence,args.timeout)
                    for index,(value,metrics) in enumerate(results):
                        comparison='not_eligible'
                        if eligible(sequence[index]):
                            if index not in refs: refs[index]=copy.deepcopy(value); comparison='reference'
                            else: comparison='equal' if value == refs[index] else 'different'
                        row={'family':args.family,'variant':name,'repeat':repeat,'phase':phase,'request_index':index,
                             'load_ms':round(load_ms,3),'comparison':comparison,**metrics}
                        measured.append(row)

            finally:
                if proc.poll() is None: proc.terminate()
                try: proc.wait(timeout=15)
                except subprocess.TimeoutExpired: proc.kill(); proc.wait()
                reader.join(timeout=10)
            check(not reader.is_alive(), 'server stream did not close')
            evidence=route_check(counters,name,len(measured))
            for order_index,row in enumerate(measured):
                row['route_check']=evidence
                if evidence=='complete':
                    r=counters[0]
                    req=r['requests'][order_index]
                    row['loaded']=r['owner']
                    row['mode']=req.get('switch',{}).get('mode',r['owner'])
                print(json.dumps(row,allow_nan=False),flush=True)
                if evidence=='complete':
                    samples.setdefault((name,row['phase'],row['request_index'],row['loaded'],row['mode']),[]).append(row['wall_ms'])
            print(json.dumps({'variant':name,'repeat':repeat,'server':counters},allow_nan=False),flush=True)
    for (name,phase,index,loaded,mode), values in samples.items():
        print(json.dumps({'variant':name,'phase':phase,'request_index':index,'loaded':loaded,'mode':mode,'median_wall_ms':statistics.median(values),
                          'range_wall_ms':max(values)-min(values),'runs':len(values)}),flush=True)

def self_test():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_GET(self): self.reply({'status':'ok'})
        def do_POST(self):
            data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            self.reply({'choices':[{'message':{'role':'assistant','content':'fixture'},'finish_reason':'stop'}],
                        'usage':{'prompt_tokens':2,'completion_tokens':1,'total_tokens':3},
                        'timings':{'cache_n':0,'prompt_n':2,'prompt_ms':1,'predicted_n':1,'predicted_ms':2}})
        def reply(self,obj):
            raw=json.dumps(obj).encode(); self.send_response(200); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
    try:
        seq=load_sequence(None); check(not eligible(seq[0]), 'sampled fixture eligibility')
        check(eligible({'temperature':0,'seed':1937}), 'fixture eligibility')
        import io
        out=[]
        read_counters(io.BytesIO(b'Q4R_TEST60 build=private enabled=1\nQ4R_TEST59 experimental=1 vram=1\nQ4R_TEST58 enabled=1\nQ4R_TEST55 build=private\nQ4R_ENGINE55 owner=mtp slots=1\n'
                                 b'Q4R_GATE32 lookup=0\nQ4R_REQUEST gen=2 accepted=0 drafted=0 verifies=0 restores=0\n'
                                 b'Q4R_END55 gen=2 accepted=0 drafted=0 verifies=0 restores=0 stop=1\n'),out)
        check(route_check(out,'lookup_off',1)=='complete' and 'private' not in json.dumps(out),'counter evidence')
        check(route_check(out,'target',1)=='target_not_confirmed','route check')
        vram=report.parse('''Q4R_TEST60 build=private enabled=1
Q4R_TEST59 experimental=1 vram=1
Q4R_TEST55 build=private
Q4R_VRAM59 phase=pre ok=1 reason=ok
Q4R_ADMISSION59 requested=1 gpu=1 legacy58=0
Q4R_MEMORY58 admit=0 device_mib=17000
Q4R_PLACEMENT59 owner=mtp ok=1
Q4R_PLACEMENT59 owner=dflash2 ok=1
Q4R_VRAM59 phase=pair ok=1 reason=ok
Q4R_LOAD56 mode=dual
Q4R_ENGINE55 owner=dual slots=1
Q4R_MODE56 mode=dual image=0 pressure=0
Q4R_DUAL_CYCLE owner=1 width=1 proposed=1
Q4R_DUAL_CYCLE owner=2 width=2 proposed=2
Q4R_REQUEST gen=2 accepted=0 drafted=3 verifies=2 restores=0
Q4R_END55 gen=2 accepted=0 drafted=3 verifies=2 restores=0 stop=1'''.splitlines())
        check(route_check(vram,'gpu',1)=='complete','GPU route')
        v=vram[0]
        v['requests'][0]['examples'].pop()
        check(route_check(vram,'gpu',1)=='missing_proposals','idle pair')
        v['placement59']['mtp']['ok']=0
        check(route_check(vram,'gpu',1)=='gpu_pair_unconfirmed','wrong placement')
        check(route_check(vram,'vram_off',1)=='switch_unconfirmed','missing rollback')
        old=report.parse('''Q4R_TEST60 build=private enabled=1
Q4R_TEST59 experimental=1 vram=0
Q4R_TEST55 build=private
Q4R_ADMISSION59 requested=0 gpu=0 legacy58=0
Q4R_LOAD56 mode=mtp fallback=budget
Q4R_ENGINE55 owner=mtp slots=1
Q4R_REQUEST gen=2 accepted=0 drafted=0 verifies=0 restores=0
Q4R_END55 gen=2 accepted=0 drafted=0 verifies=0 restores=0 stop=1'''.splitlines())
        check(route_check(old,'vram_off',1)=='complete','legacy budget fallback')
        check(route_check(old,'gpu',1)=='switch_unconfirmed','wrong default')
        old[0]['load']['fallback']='placement'
        check(route_check(old,'test59_off',1)=='unexpected_fallback','failure mislabeled as budget')
        q=out[0]['requests'][0]
        q['width58']={'fixed':0,'active':1}
        q['routes']=[{'name':'target'}]
        check(route_check(out,'width0',1)=='complete','direct route evidence')
        q['routes'].append({'name':'mtp','requested':1})
        check(route_check(out,'width0',1)=='direct_steps_unconfirmed','stray proposals')
        check(route_check(out,'budget_off',1)=='budget_veto_unconfirmed','missing legacy decision')
        check(not eligible({'temperature':0}), 'missing seed must not qualify')
        result=run_sequence(build_opener(ProxyHandler({}),NoRedirect()), 'http://127.0.0.1:%d'%server.server_port,seq,5)
        check(result[0][1]['usage']['total_tokens']==3, 'fixture counts')
        try: response_info({'choices':[{'message':{}}], 'usage':{'prompt_tokens':1,'completion_tokens':1,'total_tokens':3}})
        except ValueError: pass
        else: raise ValueError('bad counts accepted')
    finally: server.shutdown(); server.server_close(); thread.join()
    print('PASS offline HTTP fixture, eligibility, GPU vs legacy admission, proposals, fallbacks and counter checks')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--family',choices=VARIANTS)
    p.add_argument('--variant',action='append')
    p.add_argument('--requests',type=Path)
    p.add_argument('--repeats',type=int,default=3)
    p.add_argument('--timeout',type=int,default=1800)
    p.add_argument('command',nargs=argparse.REMAINDER)
    args=p.parse_args()
    try:
        if args.self_test: self_test()
        else:
            check(args.family is not None, 'choose --family')
            run(args)
    except (ValueError, OSError, TimeoutError, json.JSONDecodeError):
        # Never echo exception text: HTTP/server errors can contain private payloads or paths.
        print('Local experiment stopped. Inspect configuration and server privately.',file=sys.stderr)
        sys.exit(1)
if __name__ == '__main__': main()
