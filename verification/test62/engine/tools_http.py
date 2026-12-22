"""Synthetic Studio pending-call budget requests against a real CPU server.

Usage: python verification/test38/fixture.py verification/test62/engine/tools_http.py SERVER TEMPLATE
"""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'test61'))
import native_calls as fixture

if not __debug__:
    raise RuntimeError('Assertions required')


def pending_messages(n, grouped):
    # Mirrors the message shapes in Studio #24800, not the running client.
    calls = [{'id': 'synthetic_%d' % i, 'type': 'function',
              'function': {'name': 'fixture_read', 'arguments': '{"index":%d}' % i}}
             for i in range(n)]
    contents = [json.dumps(calls)] if grouped else [json.dumps(call) for call in calls]
    return [{'role': 'user', 'content': 'Synthetic pending call budget.'}] + [
        {'role': 'assistant', 'content': text} for text in contents]


def check_rejection(status, text, label):
    assert status == 400, (label, status)
    error = json.loads(text)
    assert 'Cannot have 2 or more assistant messages' in json.dumps(error), label


def exercise(url):
    for n in range(1, 6):
        for grouped in (False, True):
            status, text = fixture.post(url, '/apply-template',
                                        {'messages': pending_messages(n, grouped)})
            label = ('grouped' if grouped else 'old', n)
            if not grouped and n >= 2:
                check_rejection(status, text, label)
            else:
                assert status == 200 and isinstance(json.loads(text)['prompt'], str), (label, status)
            print('BUDGET62', label[0], n, status, flush=True)

    messages = pending_messages(2, False)
    status, text = fixture.post(url, '/v1/chat/completions',
                                {'model': 'synthetic', 'messages': messages,
                                 'max_tokens': 8, 'stream': False})
    check_rejection(status, text, 'chat')
    print('GENERATION62 chat', status, flush=True)

    # Responses input messages have a different contract. Its adapter merges
    # consecutive output messages before the common chat parser sees them.
    responses_input = [dict(message, **({'type': 'message'} if message['role'] == 'assistant' else {}))
                       for message in messages]
    status, text = fixture.post(url, '/v1/responses',
                                {'model': 'synthetic', 'input': responses_input,
                                 'max_output_tokens': 8, 'stream': False})
    assert status == 200 and isinstance(json.loads(text).get('output'), list), ('responses', status)
    print('GENERATION62 responses merged', status, flush=True)

    # Replay a longer valid tool history, then append the same invalid suffix.
    history = [{'role': 'user', 'content': 'Synthetic tool history.'}]
    for i in range(10):
        call_id = 'history_%d' % i
        history.extend([
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'type': 'function', 'id': call_id,
                 'function': {'name': fixture.NAME, 'arguments': fixture.ARGS}}]},
            {'role': 'tool', 'tool_call_id': call_id, 'name': fixture.NAME, 'content': '{"ok":true}'},
            {'role': 'user', 'content': 'Continue.'},
        ])
    status, text = fixture.post(url, '/apply-template', {'messages': history, 'tools': fixture.TOOLS})
    assert status == 200 and isinstance(json.loads(text)['prompt'], str), ('history', status)
    status, text = fixture.post(url, '/apply-template',
                                {'messages': history + pending_messages(2, False)[1:], 'tools': fixture.TOOLS})
    check_rejection(status, text, 'history invalid suffix')
    print('HISTORY62 valid and invalid suffix', flush=True)


def run(exe, template):
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        fixture.generate(root / 'nano.gguf')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        url = 'http://127.0.0.1:' + str(port)
        env = {k: v for k, v in os.environ.items() if not k.startswith(
            ('LLAMA_', 'GGML_', 'Q4R_', 'STRIX_', 'HIP_', 'NEMO_', 'GH_TOKEN', 'GITHUB_TOKEN'))}
        env.update(Q4R_PROFILE='0', PATH=str(exe.parent) + os.pathsep + env.get('PATH', ''))
        cmd = [str(exe), '-m', 'nano.gguf', '--host', '127.0.0.1', '--port', str(port),
               '--device', 'none', '-ngl', '0', '-np', '1', '-c', '4096', '-b', '256', '-ub', '256',
               '--threads', '2', '--no-warmup', '--fit', 'off', '--flash-attn', 'on',
               '--spec-type', 'none', '--load-mode', 'none', '-lv', '4', '--jinja',
               '--chat-template-file', str(template)]
        with (root / 'server.log').open('w+b') as log:
            proc = subprocess.Popen(cmd, cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT)
            try:
                for _ in range(160):
                    if proc.poll() is not None:
                        raise RuntimeError('server exited before health check')
                    try:
                        with urlopen(url + '/health', timeout=2) as res:
                            if res.status == 200:
                                break
                    except OSError:
                        pass
                    time.sleep(.25)
                else:
                    raise RuntimeError('server health timeout')
                exercise(url)
            finally:
                proc.terminate()
                proc.wait(timeout=45)
                log.seek(0)
                rows = [line[line.index('Q4R_HTTP62'):] for line in
                        log.read().decode(errors='replace').splitlines() if 'Q4R_HTTP62' in line]
            # Count only the privacy-preserving marker, never print the raw server log.
            for route, count in (('template', 5), ('chat', 1), ('responses', 0)):
                matches = [r for r in rows if 'route=' + route + ' ' in r and
                           'reason=consecutive_assistant' in r and 'action=reject' in r]
                assert len(matches) == count, (route, len(matches), count)
            assert len(rows) == 6, len(rows)
            print('PASS62 pending shapes and route markers: template=5 chat=1 responses=0', flush=True)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: tools_http.py SERVER TEMPLATE')
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
