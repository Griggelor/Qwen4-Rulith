#!/usr/bin/env python3
"""CPU Q8 prefill parity and graph dispatch on generated Test44 Nano weights."""
import importlib.util
import json
import os
import re
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

nano = load('nano44', ROOT / 'verification/test44/nano.py')
fixture = load('fixture38', ROOT / 'verification/test38/fixture.py')

def run(exe, model, flag, override=None):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(
        ('Q4R_', 'STRIX_', 'LLAMA_', 'GGML_', 'NEMO_', 'HIP_', 'HSA_', 'ROCBLAS_'))}
    env.update(Q4R_NANO34='1', Q4R_NANO_Q849=str(flag), Q4R_NANO_TRACE34='1')
    if override:
        env.update(override)
    cmd = [str(exe), '-m', str(model), '--port', str(port), '--host', '127.0.0.1',
           '--device', 'none', '-ngl', '0', '-c', '512', '-np', '1', '-b', '128',
           '-ub', '128', '--no-warmup', '--fit', 'off', '--flash-attn', 'on',
           '--threads', '2', '-lv', '5', '-ctk', 'q8_0', '-ctv', 'q8_0', '--spec-type', 'none']
    log_path = model.parent / ('run-%s-%s.log' % (flag, next(iter(override or {'none': 0}))))
    with log_path.open('w+b') as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env)
        try:
            url = 'http://127.0.0.1:%d' % port
            for _ in range(240):
                nano.require(proc.poll() is None, 'server exited')
                try:
                    with urlopen(url + '/health', timeout=1) as response:
                        if response.status == 200: break
                except OSError: pass
                time.sleep(.25)
            else: raise RuntimeError('health timeout')
            prompt = [1] + list(range(259,269))*14
            body = json.dumps({'prompt': prompt, 'n_predict': 24, 'ignore_eos': True,
                               'cache_prompt': False, 'temperature': 0.0, 'return_tokens': True}).encode()
            with urlopen(Request(url + '/completion', body, {'Content-Type': 'application/json'}), timeout=120) as response:
                result = json.load(response)
            nano.require(len(result.get('tokens', [])) == 24, 'missing output tokens')
        finally:
            proc.terminate()
            proc.wait(timeout=20)
            log.flush()
            log.seek(0)
            # The verbose stream may contain arbitrary decoded token bytes.
            # Only ASCII diagnostic markers are consumed below.
            data = log.read().decode('utf-8',errors='replace')
        lines = [line for line in data.splitlines() if 'Q4R_NANO_Q849 graph=' in line]
        # GGML INFO maps to server TRACE=4. Keep both construction and
        # post-compute markers and distinguish prefill from small decode.
        graphs=[line.split('Q4R_NANO34 on=')[1] for line in data.splitlines()
                if 'Q4R_NANO34 on=' in line]
        rows=[{k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)} for line in graphs]
        large=[r for r in rows if r.get('rows',0)>6 and r.get('idx',0)>0 and not r.get('draft')]
        print('Q849 flag',flag,'override',override,'construction',len(lines),'completed',large,flush=True)
        nano.require(large and all(g['gpu']==0 and g['cpu']>0 and not g['fused'] for g in large),
                     'missing completed target CPU prefill')
        nano.require(any(g['compact'] for g in large)==bool(flag and not override),
                     'unexpected post-compute compact attention')
        nano.require(bool(lines) == bool(flag and not override), 'unexpected Q849 graph dispatch')
        return result['tokens']

def main():
    nano.require(len(sys.argv) == 2, 'usage: q8.py /absolute/path/to/llama-server')
    exe = Path(sys.argv[1])
    nano.require(exe.is_absolute() and exe.is_file(), 'absolute server path required')
    with fixture.FixtureDirectory(prefix='test49-q8-') as tmp:
        model = Path(tmp) / 'nano.gguf'
        nano.generate(model)
        reference = run(exe, model, 0)
        for setting in (None, {'Q4R_PROFILE':'0'}, {'Q4R_COMPAT45':'1'}):
            nano.require(run(exe, model, 1, setting) == reference, 'Q8 token parity failed')
    print('PASS CPU generated Nano Q8 prefill graph and greedy parity; HIP NOT_RUN')

if __name__ == '__main__': main()
