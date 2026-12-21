#!/usr/bin/env python3
"""Private, loopback-only Test58 experiment runner; never prints request or response text."""
import argparse
import copy
import json
import math
import os
import statistics
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener

VARIANTS = {
    'nano': [('default', {}), ('lookup_off', {'Q4R_LOOKUP32':'0'}), ('target', {})],
    'flash': [('default', {}), ('rollback', {'Q4R_TEST58':'0'})] +
             [('width%d' % n, {'Q4R_WIDTH58_FIXED':str(n)}) for n in (1,2,3)],
    'muse': [('default', {}), ('rollback', {'Q4R_TEST58':'0'}),
             ('width2', {'Q4R_MUSE58_FIXED':'2'}), ('width3', {'Q4R_MUSE58_FIXED':'3'}),
             ('pause_off', {'Q4R_PAUSE43':'0'}),
             ('trace', {'Q4R_MUSE57_TRACE':'1'}),
             ('fence', {'Q4R_MUSE57_TRACE':'1', 'Q4R_MUSE57_FENCE':'1'})],
}

def check(ok, message):
    if not ok:
        raise ValueError(message)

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
                 'temperature':0, 'seed':1937, 'max_tokens':64}]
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
    u=urlsplit(args.url)
    check(u.scheme == 'http' and u.hostname in ('127.0.0.1','localhost','::1') and not u.username and not u.password and not u.query and not u.fragment and u.path in ('','/'), 'URL must be a loopback HTTP origin')
    check(args.repeats >= 1 and args.timeout > 0, 'invalid repeats or timeout')
    sequence=load_sequence(args.requests)
    check(args.command, 'supply server command after --')
    command=args.command[1:] if args.command[0] == '--' else args.command
    check(command, 'missing server command')
    check('--spec-type' not in command or args.family != 'nano', 'Nano matrix manages --spec-type; omit it from the command')
    variants=VARIANTS[args.family]
    opener=build_opener(ProxyHandler({}))
    base=args.url.rstrip('/')
    refs={}
    samples={}
    for repeat in range(args.repeats):
        order=variants if repeat % 2 == 0 else list(reversed(variants))
        for name, changes in order:
            env={k:v for k,v in os.environ.items() if not k.upper().startswith(('Q4R_','STRIX_','LLAMA_','GGML_','NEMO_'))}
            env.update(changes)
            cmd=command + (['--spec-type','none'] if args.family == 'nano' and name == 'target' else [])
            # Refuse to send private requests to a pre-existing listener.
            with socket.socket(socket.AF_INET6 if ':' in u.hostname else socket.AF_INET) as probe:
                try:
                    probe.bind((u.hostname, u.port or 80))
                except OSError:
                    raise ValueError('loopback port unavailable')
            # Server output can contain private content. Discard rather than retaining a log.
            with open(os.devnull, 'wb') as sink:
                proc=subprocess.Popen(cmd, env=env, stdout=sink, stderr=sink)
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
                            print(json.dumps(row,allow_nan=False),flush=True)
                            samples.setdefault((name,phase,index),[]).append(metrics['wall_ms'])
                finally:
                    if proc.poll() is None: proc.terminate()
                    try: proc.wait(timeout=15)
                    except subprocess.TimeoutExpired: proc.kill(); proc.wait()
    for (name,phase,index), values in samples.items():
        print(json.dumps({'variant':name,'phase':phase,'request_index':index,'median_wall_ms':statistics.median(values),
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
        seq=load_sequence(None); check(eligible(seq[0]), 'fixture eligibility')
        check(not eligible({'temperature':0}), 'missing seed must not qualify')
        result=run_sequence(build_opener(ProxyHandler({})), 'http://127.0.0.1:%d'%server.server_port,seq,5)
        check(result[0][1]['usage']['total_tokens']==3, 'fixture counts')
        try: response_info({'choices':[{'message':{}}], 'usage':{'prompt_tokens':1,'completion_tokens':1,'total_tokens':3}})
        except ValueError: pass
        else: raise ValueError('bad counts accepted')
    finally: server.shutdown(); server.server_close(); thread.join()
    print('PASS offline HTTP fixture, eligibility and counter checks')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--family',choices=VARIANTS)
    p.add_argument('--url',default='http://127.0.0.1:8080')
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
        print('FAIL: local experiment stopped; inspect configuration and server privately.',file=sys.stderr)
        sys.exit(1)
if __name__ == '__main__': main()
