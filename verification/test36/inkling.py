"""Synthetic Test36 inkling2 CPU HTTP tests; no model or hardware claims.

Usage: python verification/test36/inkling.py /path/to/packaged/llama-server.exe
The independently specified byte-level BPE expectations exercise exact IDs.
"""
import importlib.util
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen

spec = importlib.util.spec_from_file_location('muse_smoke', Path(__file__).resolve().parents[1] / 'test35' / 'muse_smoke.py')
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)

# GPT-2 byte-to-Unicode alphabet, in byte order.
def alphabet():
    visible = list(range(33, 127)) + list(range(161, 173)) + list(range(174, 256))
    result = {x: chr(x) for x in visible}
    for i, x in enumerate(x for x in range(256) if x not in result):
        result[x] = chr(256 + i)
    return [result[i] for i in range(256)]

BYTE = alphabet()
SPECIAL = ['<|begin_of_text|>', '<|end_of_text|>', '<|eot_id|>',
           '<|start_header_id|>', '<|end_header_id|>', '<|reserved_special_token_0|>']
EXTRA = ['ab', 'bc', 'cd', 'abc', 'bcd', 'Ġhello', 'hello', '12', '123', '!!']
VOCAB = SPECIAL + BYTE + EXTRA
IDS = {s: i for i, s in enumerate(VOCAB)}
TEMPLATE = ("<|begin_of_text|>{% for message in messages %}<|start_header_id|>{{ message['role'] }}"
            "<|end_header_id|>\n\n{{ message['content'] }}<|eot_id|>{% endfor %}"
            "{% if add_generation_prompt %}<|start_header_id|>assistant<|end_header_id|>\n\n{% endif %}")
# First merge bc wins over ab and cd on 'abcd'. 'abc' is a complete token
# but cannot be formed by these merges: ignore_merges must prefer it.
MERGES = ['b c', 'a b', 'c d', '1 2', '12 3', '! !']


def generate(path, pre, bos):
    original = smoke.kv
    extra = [('tokenizer.ggml.pre', 8, pre), ('tokenizer.ggml.merges', 8, MERGES),
             ('tokenizer.ggml.eot_token_id', 4, IDS['<|eot_id|>']),
             ('tokenizer.chat_template', 8, TEMPLATE)]
    if bos is not None:
        extra.append(('tokenizer.ggml.add_bos_token', 7, bos))
    def replace(name, kind, value):
        if name == 'tokenizer.ggml.model': value = 'gpt2'
        if name == 'tokenizer.ggml.tokens': value = VOCAB
        if name == 'tokenizer.ggml.scores': value = [0.0] * len(VOCAB)
        if name == 'tokenizer.ggml.token_type': value = [3] * 5 + [2] + [1] * (len(VOCAB) - len(SPECIAL))
        if name == 'tokenizer.ggml.bos_token_id': value = 0
        if name == 'tokenizer.ggml.eos_token_id': value = 1
        if name == 'tokenizer.ggml.unknown_token_id':
            value = 5
            return original(name, kind, value) + b''.join(original(*x) for x in extra)
        return original(name, kind, value)
    try:
        smoke.kv = replace
        smoke.generate(path)
    finally:
        smoke.kv = original
    data = bytearray(path.read_bytes())
    count = struct.unpack_from('<Q', data, 16)[0]
    struct.pack_into('<Q', data, 16, count + len(extra))
    path.write_bytes(data)


def raw(text):
    return [IDS[BYTE[b]] for b in text.encode('utf-8')]


def post(url, endpoint, body):
    req = Request(url + endpoint, json.dumps(body).encode(), {'Content-Type': 'application/json'})
    with urlopen(req, timeout=30) as response:
        return json.load(response)


def run(exe, model, pre, bos):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    cmd = [str(exe), '-m', str(model), '--port', str(port), '--host', '127.0.0.1',
           '--device', 'none', '-ngl', '0', '-c', '256', '-np', '1', '--no-warmup',
           '--fit', 'off', '--flash-attn', 'off', '--threads', '2', '--spec-type', 'none', '--jinja']
    log_path = model.with_suffix('.log')
    with log_path.open('w+b') as log:
        proc = subprocess.Popen(cmd, cwd=model.parent, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(160):
                if proc.poll() is not None:
                    if pre == 'test36-unknown':
                        log.flush(); log.seek(0)
                        assert "unknown pre-tokenizer type: 'test36-unknown'" in log.read().decode(errors='replace')
                        return
                    raise RuntimeError(f'{pre}: server exited {proc.returncode}')
                try:
                    with urlopen(url + '/health', timeout=1) as response:
                        if response.status == 200: break
                except OSError:
                    pass
                time.sleep(.25)
            else: raise RuntimeError(f'{pre}: health timeout')
            if pre == 'test36-unknown': raise AssertionError('unknown pre-tokenizer accepted')
            def tok(text, add=False, parse=True):
                return post(url, '/tokenize', {'content': text, 'add_special': add, 'parse_special': parse})['tokens']
            # Cases with no merge candidate preserve every byte, including multi-byte UTF-8.
            for s in [' xyz', '  xyz', '\txyz', '\r\n', 'üö', 'e\u0301', '🙂', '!?', '4']:
                got = tok(s)
                assert got == raw(s), (pre, repr(s), got, raw(s))
                assert post(url, '/detokenize', {'tokens': got})['content'] == s
            assert tok('abcd') == raw('a') + [IDS['bc']] + raw('d')
            assert tok('abc') == ([IDS['abc']] if pre == 'inkling2' else raw('a') + [IDS['bc']])
            assert tok('12') == [IDS['12']]
            assert tok('123') == [IDS['123']]
            assert tok('1234') == [IDS['123']] + raw('4')
            assert tok('!!') == [IDS['!!']]
            if pre == 'inkling2':
                assert tok('hello') == [IDS['hello']]
                assert tok(' hello') == [IDS['Ġhello']]
                assert tok('xyz', add=True) == ([0] if bos else []) + raw('xyz')
                for s in ('<|begin_of_text|>', '<|end_of_text|>', '<|eot_id|>'):
                    assert tok(s, parse=True) == [IDS[s]]
                    assert tok(s, parse=False) == raw(s), (s,tok(s, parse=False),raw(s))
                prompt = post(url, '/apply-template', {'messages': [{'role': 'user', 'content': 'xyz'},
                              {'role': 'assistant', 'content': 'hello'}, {'role': 'user', 'content': '4'}],
                              'add_generation_prompt': True})['prompt']
                expected = ('<|begin_of_text|><|start_header_id|>user<|end_header_id|>\n\nxyz<|eot_id|>'
                            '<|start_header_id|>assistant<|end_header_id|>\n\nhello<|eot_id|>'
                            '<|start_header_id|>user<|end_header_id|>\n\n4<|eot_id|>'
                            '<|start_header_id|>assistant<|end_header_id|>\n\n')
                # The renderer strips a literal leading BOS when the tokenizer
                # is configured to insert one. Check the actual server pipeline.
                rendered = expected.removeprefix(SPECIAL[0]) if bos else expected
                assert prompt == rendered, (repr(prompt), repr(rendered))
                ids = tok(prompt, add=True, parse=True)
                assert ids.count(IDS['<|eot_id|>']) == 3 and ids.count(IDS['<|start_header_id|>']) == 4
                assert ids.count(IDS['<|begin_of_text|>']) == 1 and IDS['<|end_of_text|>'] not in ids
            print('PASS', pre, 'bos=', bos, flush=True)
        finally:
            if proc.poll() is None: proc.terminate()
            proc.wait(timeout=20)
            log.flush(); log.seek(0)
            if sys.exc_info()[0] is not None:
                print(log.read().decode(errors='replace')[-6000:], flush=True)


def check(exe):
    if not exe.is_file(): raise FileNotFoundError(exe)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for i, (pre, bos) in enumerate([('inkling2', None), ('inkling2', True), ('inkling2', False),
                                        ('gpt-4o', None), ('test36-unknown', None)]):
            model = root / f'fixture{i}.gguf'
            generate(model, pre, bos)
            run(exe, model, pre, bos)
    print('Test36 synthetic inkling2 CPU HTTP PASS', flush=True)


if __name__ == '__main__':
    if len(sys.argv) != 2: raise SystemExit('usage: python inkling.py /path/to/llama-server.exe')
    check(Path(sys.argv[1]).resolve())
