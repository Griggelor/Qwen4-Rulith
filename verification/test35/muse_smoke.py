"""Synthetic Muse Glimmer target-only, paired CPU HTTP smoke for Test35.

Usage: python muse_smoke.py /path/to/packaged/llama-server.exe
Synthetic F32 weights; no model, tokenizer, assistant or performance claims.
"""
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


def string(value):
    value = value.encode('utf-8')
    return struct.pack('<Q', len(value)) + value


def kv(name, kind, value):
    def scalar(item):
        if kind == 8:
            return string(item)
        return struct.pack('<' + {4: 'I', 5: 'i', 6: 'f', 7: '?'}[kind], item)
    if isinstance(value, list):
        return string(name) + struct.pack('<IIQ', 9, kind, len(value)) + b''.join(map(scalar, value))
    return string(name) + struct.pack('<I', kind) + scalar(value)


def generate(path):
    width, hidden, heads, kv_heads, layers = 64, 128, 4, 2, 4
    vocab = ['<unk>', '<s>', '</s>'] + [f'<0x{i:02X}>' for i in range(256)] + list('abcdefghijklm')
    meta = [
        ('general.architecture', 8, 'muse-glimmer'), ('general.name', 8, 'Test35 synthetic'),
        ('tokenizer.ggml.model', 8, 'llama'), ('tokenizer.ggml.tokens', 8, vocab),
        ('tokenizer.ggml.scores', 6, [0.0] * len(vocab)),
        ('tokenizer.ggml.token_type', 5, [2, 3, 3] + [6] * 256 + [1] * 13),
        ('tokenizer.ggml.bos_token_id', 4, 1), ('tokenizer.ggml.eos_token_id', 4, 2),
        ('tokenizer.ggml.unknown_token_id', 4, 0),
    ]
    for key, value in {
        'context_length': 256, 'block_count': layers, 'embedding_length': width,
        'feed_forward_length': hidden, 'attention.head_count': heads,
        'attention.head_count_kv': kv_heads, 'attention.key_length': width // heads,
        'attention.value_length': width // heads, 'attention.sliding_window': 16,
        'rope.dimension_count': width // heads,
    }.items():
        meta.append(('muse-glimmer.' + key, 4, value))
    for key, value in {'attention.layer_norm_rms_epsilon': 1e-5,
                       'logit_scale': 1.0, 'rope.freq_base': 10000.0,
                       'rope.freq_base_swa': 10000.0}.items():
        meta.append(('muse-glimmer.' + key, 6, value))
    tensors = []
    def add(name, *shape):
        tensors.append((name + '.weight', shape))
    add('token_embd', width, len(vocab))
    add('output_norm', width)
    add('output', width, len(vocab))
    for i in range(layers):
        def layer(name, *shape):
            add(f'blk.{i}.{name}', *shape)
        for name in ('attn_norm', 'post_attention_norm', 'ffn_norm', 'post_ffw_norm'):
            layer(name, width)
        for name in ('attn_q_norm', 'attn_k_norm'):
            layer(name, width // heads)
        for name, out in (('attn_q', width), ('attn_k', width * kv_heads // heads),
                          ('attn_v', width * kv_heads // heads), ('attn_output', width),
                          ('attn_gate', width), ('ffn_gate', hidden), ('ffn_up', hidden)):
            layer(name, width, out)
        layer('ffn_down', hidden, width)
    header = b'GGUF' + struct.pack('<IQQ', 3, len(tensors), len(meta)) + b''.join(kv(*m) for m in meta)
    payload = bytearray()
    rng = random.Random(35)
    for name, shape in tensors:
        header += string(name) + struct.pack('<I', len(shape))
        header += b''.join(struct.pack('<Q', n) for n in shape) + struct.pack('<IQ', 0, len(payload))
        count = math.prod(shape)
        values = [1.0] * count if 'norm.weight' in name else [rng.uniform(-0.06, 0.06) for _ in range(count)]
        payload += struct.pack('<%df' % count, *values)
        payload += bytes(-len(payload) % 32)
    path.write_bytes(header + bytes(-len(header) % 32) + payload)


def run(exe, model, batch, crop, phase):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    cmd = [str(exe), '-m', str(model), '--port', str(port), '--host', '127.0.0.1',
           '--device', 'none', '-ngl', '0', '-c', '256', '-np', '1', '-b', '128', '-ub', str(batch),
           '--no-warmup', '--fit', 'off', '--flash-attn', 'off', '--threads', '2', '-lv', '5',
           '--spec-type', 'none']
    env = dict(os.environ, Q4R_MUSE_CROP35=str(crop), Q4R_PHASE35=str(phase))
    tag = f'ub{batch}-crop{crop}-phase{phase}'
    print('START', tag, flush=True)
    with (model.parent / (tag + '.log')).open('w+b') as log:
        proc = subprocess.Popen(cmd, cwd=model.parent, stdout=log, stderr=subprocess.STDOUT, env=env)
        try:
            for _ in range(160):
                if proc.poll() is not None:
                    raise RuntimeError(f'{tag}: server exited {proc.returncode}')
                try:
                    with urlopen(url + '/health', timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    pass
                time.sleep(.25)
            else:
                raise RuntimeError(f'{tag}: health timeout')
            outputs = []
            # Cross the local window twice, then reuse a prefix with a changed suffix.
            prompts = [[1] + list(range(259, 269)) * 8,
                       [1] + list(range(259, 269)) * 8 + [270, 271, 267]]
            for prompt in prompts:
                body = json.dumps({'prompt': prompt, 'n_predict': 16, 'ignore_eos': True,
                                   'cache_prompt': True, 'temperature': 0.0, 'return_tokens': True}).encode()
                with urlopen(Request(url + '/completion', body, {'Content-Type': 'application/json'}), timeout=90) as response:
                    result = json.load(response)
                tokens = result.get('tokens', [])
                if len(tokens) != 16:
                    raise RuntimeError(f'{tag}: wrong output length: {result!r}')
                outputs.append(tokens)
            time.sleep(.2)
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=20)
            log.seek(0)
            data = log.read().decode(errors='replace')
            print(data[-2500:], flush=True)
    if not re.search(r'Q4R_GRAPH35\s+family=muse\b', data):
        raise RuntimeError(tag + ': Muse graph trace missing')
    if crop:
        crops = [(int(a), int(b)) for a, b in re.findall(r'Q4R_CROP35\s+active=1\s+rows=(\d+)\s+kept=(\d+)', data)]
        if not any(a > b > 0 for a, b in crops):
            raise RuntimeError(tag + ': active crop with rows > kept > 0 missing')
    print('DONE', tag, 'tokens', outputs, flush=True)
    return outputs


def check(exe):
    if not exe.is_file():
        raise FileNotFoundError(exe)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        model = root / 'muse.gguf'
        generate(model)
        try:
            ref = run(exe, model, 128, 0, 0)
            for batch, crop, phase in ((128, 1, 0), (32, 0, 0), (32, 1, 1)):
                if run(exe, model, batch, crop, phase) != ref:
                    raise RuntimeError(f'greedy token mismatch: ub={batch}, crop={crop}, phase={phase}')
        finally:
            # Windows server mappings can outlive a terminated wrapper briefly.
            for file in root.iterdir():
                deadline = time.monotonic() + 15
                while True:
                    try:
                        file.unlink()
                        break
                    except PermissionError:
                        if time.monotonic() >= deadline:
                            raise
                        time.sleep(.05)
    print('Test35 synthetic Muse target paired CPU HTTP PASS', flush=True)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python muse_smoke.py /path/to/llama-server.exe')
    check(Path(sys.argv[1]).resolve())
