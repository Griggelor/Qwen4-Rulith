"""Restart, exact-prefix reuse, cold parity and corruption fallback on synthetic Nano."""
from pathlib import Path
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'test44'))
import nano

exe = Path(sys.argv[1]).resolve()


def start(root, model, directory, port, logname):
    env = {k: v for k, v in os.environ.items() if not k.startswith(('Q4R_', 'STRIX_', 'GGML_', 'LLAMA_'))}
    env.update(Q4R_DISK52='1', Q4R_DISK52_DIR=str(directory), Q4R_NANO_MASK49='1')
    env['PATH'] = str(exe.parent) + os.pathsep + env.get('PATH', '')
    cmd = [str(exe), '-m', str(model), '--port', str(port), '--host', '127.0.0.1',
           '--device', 'none', '-ngl', '0', '-c', '3072', '-np', '1', '-b', '192', '-ub', '192',
           '--cache-ram', '0', '--no-warmup', '--fit', 'off', '--threads', '2',
           '--flash-attn', 'on', '-lv', '5', '--spec-type', 'none']
    log = (root / logname).open('w+b')
    proc = subprocess.Popen(cmd, cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT)
    url = 'http://127.0.0.1:' + str(port)
    for _ in range(240):
        nano.require(proc.poll() is None, 'server exited during startup')
        try:
            with urlopen(url + '/health', timeout=1) as r:
                if r.status == 200:
                    return proc, log, url
        except OSError:
            pass
        time.sleep(.25)
    proc.terminate()
    proc.wait(timeout=20)
    log.close()
    raise RuntimeError('health timeout')


def stop(proc, log):
    if proc.poll() is None:
        proc.terminate()
    proc.wait(timeout=20)
    log.seek(0)
    data = log.read().decode('utf-8', errors='replace')
    log.close()
    for line in data.splitlines():
        if 'Q4R_DISK52' in line:
            print(line, flush=True)
    return data


def completion(url, tokens, cache):
    payload = json.dumps(dict(prompt=tokens, n_predict=12, ignore_eos=True, cache_prompt=cache,
                              temperature=0., return_tokens=True)).encode()
    with urlopen(Request(url + '/completion', payload, {'Content-Type': 'application/json'}), timeout=180) as r:
        result = json.load(r)
    nano.require(len(result['tokens']) == 12, 'missing output tokens')
    print('cache_prompt', cache, 'cache_n', result['timings']['cache_n'], flush=True)
    return result


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    model = root / 'nano.gguf'
    directory = root / 'disk'
    directory.mkdir()
    nano.generate(model)
    src = model.read_bytes()
    old = nano.kv('nemochonk.context_length', 4, 512)
    nano.require(src.count(old) == 1, 'fixture drift')
    model.write_bytes(src.replace(old, nano.kv('nemochonk.context_length', 4, 3072)))
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    common = [1] + list(range(259, 269)) * 207
    original = common + [270] * 230
    edited = common + [271] * 200

    proc, log, url = start(root, model, directory, port, 'save.log')
    try:
        completion(url, original, True)
    finally:
        save_log = stop(proc, log)
    nano.require('Q4R_DISK52 saved 2048 tokens' in save_log, 'full checkpoint not saved')
    files = list(directory.glob('q4r52-*.bin'))
    nano.require(bool(files), 'checkpoint file missing')

    proc, log, url = start(root, model, directory, port, 'restore.log')
    try:
        restored = completion(url, edited, True)
        cold = completion(url, edited, False)
    finally:
        restore_log = stop(proc, log)
    nano.require('Q4R_DISK52 restored 2048 tokens' in restore_log, 'restart did not restore checkpoint')
    nano.require(restored['timings']['cache_n'] >= 2048, 'restart reused too few tokens')
    nano.require(cold['timings']['cache_n'] == 0, 'cold control reused tokens')
    nano.require(restored['tokens'] == cold['tokens'], 'restart output differs from cold output')

    for path in directory.glob('q4r52-*.bin'):
        data = bytearray(path.read_bytes())
        nano.require(len(data) > 128, 'short checkpoint')
        data[-1] ^= 0x80
        path.write_bytes(data)
    proc, log, url = start(root, model, directory, port, 'corrupt.log')
    try:
        fallback = completion(url, edited, True)
    finally:
        corrupt_log = stop(proc, log)
    nano.require('Q4R_DISK52 restored' not in corrupt_log, 'corrupt checkpoint restored')
    nano.require(fallback['timings']['cache_n'] == 0, 'corrupt checkpoint reused')
    nano.require(fallback['tokens'] == cold['tokens'], 'corrupt fallback differs from cold output')
    print('PASS restart reuse, edited suffix, cold parity and corruption fallback', flush=True)
