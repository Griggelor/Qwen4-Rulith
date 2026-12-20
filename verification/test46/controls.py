"""Exercise Test46 controls using only the isolated synthetic Muse CPU build.

Run through test38/fixture.py; never use the synthetic admission build for real models.
Each case starts a fresh server because Q4R configuration may be cached.
"""
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'test36'))
import mixed

if not __debug__ or os.environ.get('TEST36_TINY_CONTRACT') != '1':
    raise RuntimeError('requires assertions and the isolated synthetic contract')


def run(exe, root, pair, settings, temperature=0.0, seed=None):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    cmd = [str(exe), '-m', str(root / 'muse.gguf'), '--port', str(port),
           '--host', '127.0.0.1', '--device', 'none', '-ngl', '0', '-c', '256',
           '-np', '1', '-b', '128', '-ub', '128', '--no-warmup', '--fit', 'off',
           '--flash-attn', 'off', '--threads', '2', '-lv', '5']
    if pair:
        cmd += ['--model-draft', str(root / 'draft.gguf'), '--spec-type', 'draft-dflash2',
                '--spec-draft-n-max', '3', '--spec-draft-n-min', '1']
    else:
        cmd += ['--spec-type', 'none']
    # Prevent an enclosing CI job or developer shell from contaminating a case.
    env = {k: v for k, v in os.environ.items() if not k.startswith('Q4R_') and k != 'STRIX_SPEC_QSCALE'}
    env.update(Q4R_REALTIME45='1', Q4R_MUSE_CHAT39='1', Q4R_MUSE35_TRACE='1',
               Q4R_PHASE35='1', Q4R_MUSE_ROWS36='1', Q4R_MUSE_COPY_SKIP36='1')
    env.update(settings)
    outputs = []
    log_path = root / 'server.log'
    with log_path.open('w+b') as log:
        proc = subprocess.Popen(cmd, cwd=root, stdout=log, stderr=subprocess.STDOUT, env=env)
        try:
            ready = False
            for _ in range(200):
                if proc.poll() is not None:
                    break
                try:
                    with urlopen(url + '/health', timeout=1) as response:
                        if response.status == 200:
                            ready = True
                            break
                except OSError:
                    pass
                time.sleep(.25)
            if not ready:
                raise RuntimeError('server did not become ready')
            for prompt in ([1] + list(range(259, 269)) * 8,
                           [1] + list(range(259, 269)) * 8 + [270, 271, 267]):
                body = {'prompt': prompt, 'n_predict': 32, 'ignore_eos': True,
                        'cache_prompt': True, 'temperature': temperature, 'return_tokens': True}
                if seed is not None:
                    body['seed'] = seed
                with urlopen(Request(url + '/completion', json.dumps(body).encode(),
                                     {'Content-Type': 'application/json'}), timeout=120) as response:
                    result = json.load(response)
                tokens = result.get('tokens', [])
                if len(tokens) != 32:
                    raise RuntimeError('wrong output length: ' + repr(result))
                outputs.append(tokens)
            time.sleep(.5)
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=20)
            log.seek(0)
            data = log.read().decode('utf-8', errors='replace')
            for line in data.splitlines():
                if any(marker in line for marker in ('Q4R_CONTROL46', 'Q4R_REALTIME45',
                        'Q4R_ROUTE45', 'Q4R_SEARCH45', 'Q4R_TLAR40', 'Q4R_REQUEST', 'TEST_ONLY_36')):
                    print(line, flush=True)
            if proc.returncode and not outputs:
                print(data[-8000:], flush=True)
    return outputs, data


def check(exe):
    if not exe.is_file():
        raise FileNotFoundError(exe)
    with tempfile.TemporaryDirectory(prefix='controls46-') as tmp:
        root = Path(tmp)
        data, offset = mixed.generate(root / 'muse.gguf')
        mixed.binary(root / 'muse.gguf', data, offset, 0)
        mixed.generate_draft(root / 'draft.gguf')
        target, _ = run(exe, root, False, {})
        cases = [
            ('default', {}, 3, 1, 1, False),
            ('coupled', {'Q4R_COPY43': '0', 'Q4R_TLAR40': '1'}, 2, 1, 1, True),
            ('invalid-independent', {'Q4R_COPY43_MAX': '8'}, 2, 1, 1, False),
            ('short', {'Q4R_COPY42': '0'}, 1, 1, 1, True),
            ('off', {'Q4R_LOOKUP32': '0'}, 0, 0, 0, False),
            ('independent-three', {'Q4R_COPY43_MAX': '3'}, 3, 1, 1, False),
            ('shadow', {'Q4R_SHADOW32': '1'}, 3, 1, 1, False),
            ('exact-only', {'Q4R_EXACT_ONLY44': '1'}, 3, 1, 0, False),
        ]
        for name, settings, mode, dictionary, advanced, require_copy in cases:
            print('CASE', name, flush=True)
            tokens, log = run(exe, root, True, settings)
            assert tokens == target, name + ': greedy token mismatch'
            assert 'TEST_ONLY_36 Q4R_MUSE35' in log, name + ': wrong build'
            assert len(re.findall(r'Q4R_CONTROL46 mode=' + str(mode) + r'\b', log)) >= 2, name + ': incorrect control mode'
            shadow = int(settings.get('Q4R_SHADOW32') == '1')
            marker = f'Q4R_REALTIME45 active=1 model=2 dict={dictionary} advanced={advanced} shadow={shadow}'
            assert log.count(marker) >= 2, name + ': incorrect admission'
            routes = re.findall(r'Q4R_ROUTE45 source=(\d+) requested=\d+ rounds=(\d+) offered=(\d+)', log)
            assert routes, name + ': no executed routing'
            if require_copy:
                assert any(source == '3' and int(offered) > 0 for source, _, offered in routes), name + ': no dictionary candidate offered'
            if not dictionary or shadow:
                assert not any(source in ('3', '4', '5', '6', '7', '8') for source, _, _ in routes), name + ': dictionary candidate reached verification'
            if name == 'exact-only':
                assert not any(source in ('4', '5', '6', '7', '8') for source, _, _ in routes), name + ': advanced candidate reached verification'
            print('PASS', name, 'greedy parity and actual routing', flush=True)
        # Explicit sampling seeds must exclude realtime admission even when the
        # legacy sampled controls are opted in. Sampling tokens are not compared.
        print('CASE sampled-explicit-seed', flush=True)
        _, log = run(exe, root, True, {'Q4R_PAUSE43': '1', 'Q4R_MUSE39_ADAPT': '1', 'Q4R_DRAFT42': '1'},
                     temperature=0.8, seed=12345)
        assert len(re.findall(r'Q4R_REALTIME45 active=0\b', log)) >= 2, 'seeded sampling admitted realtime'
        assert 'Q4R_CONTROL46' not in log, 'seeded sampling reached active controls'
        print('PASS sampled-explicit-seed exclusion', flush=True)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: controls.py /path/to/isolated/llama-server.exe')
    check(Path(sys.argv[1]).resolve())
