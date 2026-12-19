"""Exercise synthetic Muse/DFlash2 CPU pairing; no real-model or GPU claim.

Usage: python verification/test36/muse_pair.py /path/to/llama-server[.exe]
Default expects production rejection of the tiny pair. Set TEST36_TINY_CONTRACT=1
only for a separately compiled test server with the synthetic admission contract.
Never use that server for actual models or ship it.
"""
import importlib.util
import json
import math
import os
import random
import re
import socket
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import Request, urlopen

spec = importlib.util.spec_from_file_location('muse_smoke', Path(__file__).resolve().parents[1] / 'test35' / 'muse_smoke.py')
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


def generate_draft(path):
    width, hidden, layers, vocab_n = 64, 128, 5, 272
    vocab = ['<unk>', '<s>', '</s>'] + [f'<0x{i:02X}>' for i in range(256)] + list('abcdefghijklm')
    meta = [('general.architecture', 8, 'dflash'), ('general.name', 8, 'Test36 synthetic draft'),
            ('tokenizer.ggml.model', 8, 'llama'), ('tokenizer.ggml.tokens', 8, vocab),
            ('tokenizer.ggml.scores', 6, [0.0] * vocab_n),
            ('tokenizer.ggml.token_type', 5, [2, 3, 3] + [6] * 256 + [1] * 13),
            ('tokenizer.ggml.bos_token_id', 4, 1), ('tokenizer.ggml.eos_token_id', 4, 2),
            ('tokenizer.ggml.unknown_token_id', 4, 0), ('tokenizer.ggml.mask_token_id', 4, 3),
            ('dflash.target_layers', 5, [0, 1, 2, 3, 3]),
            ('dflash.attention.causal', 7, False), ('dflash.sample_from_anchor', 7, True),
            ('dflash.attention.layer_norm_rms_epsilon', 6, 1e-5),
            ('dflash.rope.freq_base', 6, 10000.0)]
    for key, value in {'context_length': 256, 'block_count': layers, 'embedding_length': width,
                       'feed_forward_length': hidden, 'attention.head_count': 4,
                       'attention.head_count_kv': 2, 'attention.key_length': 16,
                       'attention.value_length': 16, 'rope.dimension_count': 16,
                       'block_size': 4, 'conv_kernel_size': 2, 'conv_group_size': 16,
                       'selector_rank': 8, 'selector_top_k': 4}.items():
        meta.append(('dflash.' + key, 4, value))
    tensors = []
    def add(name, *shape):
        tensors.append((name, shape))
    add('fc.weight', width * 5, width)
    add('enc.output_norm.weight', width)
    add('output_norm.weight', width)
    add('selector_predecessor.weight', 8, vocab_n)
    add('selector_successor.weight', 8, vocab_n)
    add('selector_hidden.weight', width, 8)
    for i in range(layers):
        def layer(name, *shape):
            add(f'blk.{i}.{name}', *shape)
        for name in ('attn_norm.weight', 'ffn_norm.weight'):
            layer(name, width)
        for name in ('attn_q_norm.weight', 'attn_k_norm.weight'):
            layer(name, 16)
        for name, out in (('attn_q.weight', 64), ('attn_k.weight', 32), ('attn_v.weight', 32),
                          ('attn_output.weight', 64), ('ffn_gate.weight', 128), ('ffn_up.weight', 128)):
            layer(name, width, out)
        layer('ffn_down.weight', hidden, width)
        for prefix in ('attn', 'ffn'):
            layer(prefix + '_conv_base', width, 2, 2)
            layer(prefix + '_conv_proj.weight', width, 16)
    header = b'GGUF' + struct.pack('<IQQ', 3, len(tensors), len(meta)) + b''.join(smoke.kv(*m) for m in meta)
    payload = bytearray()
    rng = random.Random(36)
    for name, shape in tensors:
        header += smoke.string(name) + struct.pack('<I', len(shape))
        header += b''.join(struct.pack('<Q', n) for n in shape) + struct.pack('<IQ', 0, len(payload))
        count = math.prod(shape)
        vals = [1.0] * count if 'norm.weight' in name else [rng.uniform(-0.06, 0.06) for _ in range(count)]
        payload += struct.pack('<%df' % count, *vals)
        payload += bytes(-len(payload) % 32)
    path.write_bytes(header + bytes(-len(header) % 32) + payload)


def run(exe, root, pair, expected_success, direct=True, skip=True, stats=None):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    cmd = [str(exe), '-m', str(root / 'muse.gguf'), '--port', str(port), '--host', '127.0.0.1',
           '--device', 'none', '-ngl', '0', '-c', '256', '-np', '1', '-b', '128', '-ub', '128',
           '--no-warmup', '--fit', 'off', '--flash-attn', 'off', '--threads', '2', '-lv', '5']
    if pair:
        cmd += ['--model-draft', str(root / 'draft.gguf'), '--spec-type', 'draft-dflash2' if direct else 'draft-dflash',
                '--spec-draft-n-max', '3', '--spec-draft-n-min', '1']
    else:
        cmd += ['--spec-type', 'none']
    label = 'pair' if pair else 'target'
    env = dict(os.environ, Q4R_MUSE35_TRACE='1', Q4R_PHASE35='1', Q4R_MUSE_ROWS36=str(int(direct)), Q4R_MUSE_COPY_SKIP36=str(int(skip)))
    outputs = []
    with (root / (label + '.log')).open('w+b') as log:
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
            if expected_success:
                if not ready:
                    raise RuntimeError(label + ': server did not become ready')
                for prompt in ([1] + list(range(259, 269)) * 8,
                               [1] + list(range(259, 269)) * 8 + [270, 271, 267]):
                    body = json.dumps({'prompt': prompt, 'n_predict': 32, 'ignore_eos': True,
                                       'cache_prompt': True, 'temperature': 0.0, 'return_tokens': True}).encode()
                    with urlopen(Request(url + '/completion', body, {'Content-Type': 'application/json'}), timeout=120) as response:
                        result = json.load(response)
                    tokens = result.get('tokens', [])
                    if len(tokens) != 32:
                        raise RuntimeError(label + ': wrong output length')
                    outputs.append(tokens)
                time.sleep(.5)
            elif ready:
                raise RuntimeError('explicit incompatible pair silently became healthy')
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=20)
            log.seek(0)
            data = log.read().decode(errors='replace')
            # Startup markers may be outside the log tail. Preserve them in
            # memory for the assertions and show only scoped synthetic evidence.
            print(data[-5200:], flush=True)
            print("Fixture", label, "direct", direct, "skip", skip, flush=True)
            for line in data.splitlines():
                if any(mark in line for mark in ("Q4R_MUSE36", "Q4R_MUSE35 block_rows", "Q4R_REQUEST", "Q4R_ROUND36", "Q4R_TOTAL36", "TEST_ONLY_36")):
                    print("CHECK", line, flush=True)
    if pair and not expected_success:
        if 'Q4R_MUSE35: incompatible Muse 1.5 DFlash2 text pair or configuration' not in data:
            raise RuntimeError('pair failed before the expected admission guard')
    if pair and expected_success:
        if "TEST_ONLY_36 Q4R_MUSE35" not in data or f"history_skip={int(skip)} " not in data:
            raise RuntimeError("incorrect isolated driver or Muse history path")
        if f"Q4R_MUSE36 borrowed={int(direct)} " not in data:
            raise RuntimeError("incorrect Muse feature path")
        if not re.search(r'Q4R_MUSE35\s+version=1\s+admitted=1\b', data):
            raise RuntimeError('missing pair admission')
        if not re.search(r'Q4R_MUSE35\s+block_rows=[1-9]\d*\b', data):
            raise RuntimeError('missing actual draft block')
        requests = re.findall(r'Q4R_REQUEST[^\n]*\bdrafted=(\d+)\s+accepted=(\d+)\s+verifies=(\d+)', data)
        if len(requests)!=2 or not all(int(a) > 0 and int(c) > 0 for a, b, c in requests):
            raise RuntimeError('missing drafted/verifies in completed requests')
        if stats is not None:
            stats.extend(tuple(map(int, row)) for row in requests)
        if "Q4R_MUSE36 schema=1 required=1 active=1" not in data or "Q4R_ROUND36 source=dflash2" not in data:
            raise RuntimeError("no verified DFlash2 source")
        if 'failed to initialize speculative decoding context' in data:
            raise RuntimeError('speculative initialization failed')
    return outputs


def check(exe):
    if not exe.is_file():
        raise FileNotFoundError(exe)
    tiny = os.environ.get('TEST36_TINY_CONTRACT') == '1'
    with tempfile.TemporaryDirectory(prefix='pair36-') as tmp:
        root = Path(tmp)
        smoke.generate(root / 'muse.gguf')
        generate_draft(root / 'draft.gguf')
        target = run(exe, root, False, True)
        paired = run(exe, root, True, tiny)
        if tiny:
            legacy = run(exe, root, True, True, direct=False, skip=False)
            old_rows = run(exe, root, True, True, direct=False, skip=True)
            if legacy != target or old_rows != target:
                raise RuntimeError('reference paths differ from target')
        if tiny and target != paired:
            raise RuntimeError('greedy continuation differs between target-only and draft')
    print('PASS: synthetic ' + ('G2 execution and greedy parity' if tiny else 'production incompatible pair rejection'), flush=True)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python verification/test36/muse_pair.py /path/to/llama-server[.exe]')
    check(Path(sys.argv[1]).resolve())
