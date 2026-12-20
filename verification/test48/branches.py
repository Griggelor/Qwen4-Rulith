#!/usr/bin/env python3
"""Offline two-prefix reference verifier against independently replayed target contexts."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'test44'))
import nano

VOCAB = 272


class Target:
    def __init__(self, url):
        self.url = url
        self.calls = self.prompt_tokens = self.output_tokens = 0

    def generate(self, prompt, count):
        body = json.dumps({'prompt': prompt, 'n_predict': count, 'ignore_eos': True,
                           'cache_prompt': False, 'temperature': 0.0,
                           'return_tokens': True}).encode()
        req = Request(self.url + '/completion', body, {'Content-Type': 'application/json'})
        with urlopen(req, timeout=120) as response:
            result = json.load(response)
        tokens = result['tokens']
        if len(tokens) != count or result.get('timings', {}).get('cache_n') != 0:
            raise RuntimeError('unexpected completion length or non-cold request')
        self.calls += 1
        self.prompt_tokens += len(prompt)
        self.output_tokens += len(tokens)
        return tokens


def verify(target, prompt, branches, budget, stop=None):
    """Score each branch from cold replay, choose longest (first on tie), emit correction.

    This is an oracle/reference algorithm: each proposal token costs one separate
    target request, and there is no shared KV tree or batched verification.
    """
    if type(budget) is not int or budget < 0 or len(branches) != 2:
        raise ValueError('invalid budget or branch count')
    if any(not isinstance(b, list) or any(type(t) is not int or not 0 <= t < VOCAB for t in b)
           for b in branches):
        raise ValueError('invalid branch token')
    if budget == 0:
        return [], [0, 0], None
    scores = []
    for branch in branches:
        prefix = []
        for token in branch[:budget]:
            actual = target.generate(prompt + prefix, 1)[0]
            if token != actual:
                break
            prefix.append(token)
            if token == stop:
                break
        scores.append(len(prefix))
    winner = 0 if scores[0] >= scores[1] else 1
    emitted = branches[winner][:scores[winner]]
    if len(emitted) < budget and (not emitted or emitted[-1] != stop):
        emitted += target.generate(prompt + emitted, 1)
    return emitted, scores, winner


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def main(exe):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        model = root / 'nano.gguf'
        nano.generate(model, True)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        url = 'http://127.0.0.1:' + str(port)
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(
            ('Q4R_', 'STRIX_', 'LLAMA_', 'GGML_', 'NEMO_', 'HIP_', 'HSA_', 'ROCBLAS_'))}
        env['PATH'] = str(exe.parent) + os.pathsep + env.get('PATH', '')
        cmd = [str(exe), '-m', str(model), '--port', str(port), '--host', '127.0.0.1',
               '--device', 'none', '-ngl', '0', '-c', '512', '-np', '1', '-b', '128',
               '-ub', '128', '--no-warmup', '--fit', 'off', '--threads', '2',
               '--spec-type', 'none']
        with (root / 'server.log').open('w+b') as log:
            proc = subprocess.Popen(cmd, cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT)
            try:
                for _ in range(240):
                    if proc.poll() is not None:
                        raise RuntimeError('server exited: ' + str(proc.returncode))
                    try:
                        with urlopen(url + '/health', timeout=1) as response:
                            if response.status == 200:
                                break
                    except OSError:
                        pass
                    time.sleep(.25)
                else:
                    raise RuntimeError('server health timeout')
                target = Target(url)
                prompt = [1] + list(range(259, 269)) * 2
                ref = target.generate(prompt, 8)
                baseline = (target.calls, target.prompt_tokens, target.output_tokens)
                def wrong(t):
                    return 259 if t != 259 else 260
                cases = [
                    ('partial', [ref[:2] + [wrong(ref[2])], ref[:1] + [wrong(ref[1])]], 5, None, [2, 1], 0, 3),
                    ('second', [[wrong(ref[0])], ref[:2] + [wrong(ref[2])]], 5, None, [0, 2], 1, 3),
                    ('tie', [ref[:1] + [wrong(ref[1])], ref[:1] + [wrong(ref[1])]], 5, None, [1, 1], 0, 2),
                    ('empty', [[], []], 5, None, [0, 0], 0, 1),
                    ('budget', [ref[:5], ref[:5]], 2, None, [2, 2], 0, 2),
                    ('stop', [ref[:5], ref[:5]], 5, ref[0], [1, 1], 0, 1),
                    ('zero', [ref[:2], ref[:2]], 0, None, [0, 0], None, 0),
                ]
                for name, branches, budget, stop, scores, winner, length in cases:
                    before = target.calls
                    result, got_scores, got_winner = verify(target, prompt, branches, budget, stop)
                    check((got_scores, got_winner, len(result)) == (scores, winner, length), name + ' accounting')
                    check(result == ref[:length], name + ' parity')
                    if name == 'zero':
                        check(target.calls == before, 'zero budget made request')
                    print('PASS', name, 'scores', got_scores, 'winner', got_winner,
                          'emitted', len(result), 'calls', target.calls - before, flush=True)
                for bad in ([[-1], []], [[VOCAB], []], [[True], []], [[], [], []]):
                    before = target.calls
                    try:
                        verify(target, prompt, bad, 3)
                    except ValueError:
                        pass
                    else:
                        raise AssertionError('invalid branch accepted')
                    check(target.calls == before, 'invalid branch made request')
                # Continue across rounds using synthetic proposals constructed from
                # the independent greedy reference; verify the entire continuation.
                output = []
                while len(output) < len(ref):
                    rest = ref[len(output):]
                    proposed = [rest[:2] + ([wrong(rest[2])] if len(rest) > 2 else []),
                                [wrong(rest[0])]]
                    emitted, _, _ = verify(target, prompt + output, proposed, len(rest))
                    check(bool(emitted), 'no progress')
                    output += emitted
                check(output == ref, 'multi-round greedy parity')
                print('PASS invalid and multi-round parity', flush=True)
                print('WORK baseline calls/prompt_tokens/output_tokens', *baseline, flush=True)
                print('WORK experimental calls/prompt_tokens/output_tokens',
                      target.calls-baseline[0], target.prompt_tokens-baseline[1],
                      target.output_tokens-baseline[2], flush=True)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                try:
                    proc.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=20)
                if proc.returncode not in (0, 1, 15, -15):
                    log.seek(0)
                    print(log.read().decode('utf-8', errors='replace')[-3000:], flush=True)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: branches.py <llama-server.exe>')
    main(Path(sys.argv[1]).resolve())
