"""Exercise the unpacked Studio server with a generated vocabulary on loopback."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from templates import EVAL, SAVE, CASES, FULL, arguments, effect

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'test61'))
import native_calls as fixture
from mcp61 import strict_json

if not __debug__:
    raise RuntimeError('Assertions required')


def obj(props):
    return {'type': 'object', 'properties': props, 'required': list(props), 'additionalProperties': False}


STRING = {'type': 'string'}
# Representative schema subsets for testing only, not a production tool catalog.
SCHEMAS = {EVAL: obj({'template': STRING, 'report_errors': {'type': 'boolean'}}),
           SAVE: obj({'helper_type': STRING, 'helper_id': STRING, 'config': obj({'state': STRING})})}
TOOLS = [{'type': 'function', 'function': {'name': name, 'description': 'Synthetic fixture only',
                                           'parameters': spec}} for name, spec in SCHEMAS.items()]


# Extend the reduced test catalog only for the new update. Requiring all fields
# in this fixture is a test of preservation, not a claim about HA's live schema.
FULL_SCHEMA = obj({'helper_type': STRING, 'helper_id': STRING, 'action': STRING,
                   'config': obj({k: STRING for k in ('state', 'device_class', 'state_class',
                                                      'unit_of_measurement', 'device_id')}),
                   'MandatoryBPS': {'type': 'boolean'}, 'BestPracticeKey': STRING})
FULL_TOOLS = [TOOLS[0], {'type': 'function', 'function': {
    'name': SAVE, 'description': 'Synthetic update only', 'parameters': FULL_SCHEMA}}]


def extract(data, streaming):
    if streaming:
        events = [strict_json(line[5:]) for line in data.splitlines()
                  if line.startswith('data:') and line[5:].strip() != '[DONE]']
        assert events and all('error' not in e for e in events)
        choices = [c for e in events for c in e.get('choices', [])]
        calls = [t for c in choices for t in c['delta'].get('tool_calls', [])]
    else:
        choices = strict_json(data)['choices']
        assert len(choices) == 1
        calls = choices[0]['message']['tool_calls']
    assert choices[-1]['finish_reason'] == 'tool_calls' and len(calls) == 1
    assert calls[0]['id'] and calls[0]['type'] == 'function'
    fn = calls[0]['function']
    return fn['name'], strict_json(fn['arguments'])


def exercise(url, name, kind, depth):
    for i, piece in enumerate(fixture.PIECES, 259):
        status, body = fixture.post(url, '/detokenize', dict(tokens=[i]))
        assert status == 200 and strict_json(body)['content'] == piece
    count = len(fixture.PIECES)
    bias = {str(259+i):100.0 - 12*i for i in range(count)}
    bias['2'] = 20.0
    for streaming in (False, True):
        for limit in [*range(4, count+1), count+3]:
            body = dict(model='synthetic', tools=FULL_TOOLS if kind == FULL else TOOLS, stream=streaming, parallel_tool_calls=False,
                        messages=[dict(role='user', content='Run the synthetic tool check.')],
                        temperature=0.6, top_p=0.95, min_p=0, seed=7, top_k=20,
                        max_tokens=limit, logit_bias=bias if kind == FULL else fixture.BIAS)
            status, data = fixture.post(url, '/v1/chat/completions', body)
            if limit <= count:
                # After the header or even with closed JSON, a length stop is not a commit.
                assert status == (200 if streaming else 422), (limit, status)
                assert 'invalid_tool_call' in data and '"tool_calls"' not in data
                continue
            assert status == 200, (name, kind, depth, status)
            tool, args = extract(data, streaming)
            assert tool == name and args == arguments(name, kind)
            assert effect(tool, kind, args) == ('evaluated' if name == EVAL else 'persisted')
    if depth:
        status, data = fixture.post(url, '/completion', dict(prompt='control', n_predict=32,
                                                            temperature=0, ignore_eos=True))
        assert status == 200 and strict_json(data)['timings'].get('draft_n', 0) > 0


def run(exe, template, name, kind, depth):
    args = json.dumps(arguments(name, kind), separators=(',', ':'))
    split = args.index(':"{%') + 1
    fixture.PIECES = ['[TOOL_CALLS]', name, '[ARGS]', args[:split], args[split:]]
    if kind == FULL:
        # Interrupt at three points, including after state and device metadata
        # but before the Boolean and the rotating confirmation stand-in.
        cut = args.index('"MandatoryBPS":') + len('"MandatoryBPS":')
        fixture.PIECES[4:] = [args[split:cut], args[cut:]]
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        fixture.generate(root / 'nano.gguf')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        url = 'http://127.0.0.1:' + str(port)
        env = {k:v for k,v in os.environ.items() if not k.startswith(
            ('LLAMA_', 'GGML_', 'Q4R_', 'STRIX_', 'HIP_', 'NEMO_', 'GH_TOKEN', 'GITHUB_TOKEN'))}
        env.update(Q4R_PROFILE='0', PATH=str(exe.parent) + os.pathsep + env.get('PATH', ''))
        cmd = [str(exe), '-m', 'nano.gguf', '--host', '127.0.0.1', '--port', str(port),
               '--device', 'none', '-ngl', '0', '-np', '1', '-c', '4096', '-b', '256', '-ub', '256',
               '--threads', '2', '--no-warmup', '--fit', 'off', '--flash-attn', 'on',
               '--spec-type', 'draft-mtp' if depth else 'none', '--load-mode', 'none', '-lv', '4',
               '--jinja', '--chat-template-file', str(template)]
        if depth:
            cmd.extend(['--spec-draft-n-max', str(depth), '--spec-draft-n-min', '0'])
        print('START', name, kind, depth, flush=True)
        with (root / 'server.log').open('w+b') as out:
            server = subprocess.Popen(cmd, cwd=root, env=env, stdout=out, stderr=subprocess.STDOUT)
            try:
                for _ in range(160):
                    if server.poll() is not None:
                        raise RuntimeError('server exited')
                    try:
                        with urlopen(url + '/health', timeout=2) as res:
                            if res.status == 200:
                                break
                    except OSError:
                        pass
                    time.sleep(.25)
                else:
                    raise RuntimeError('server health timeout')
                exercise(url, name, kind, depth)
            finally:
                server.terminate()
                server.wait(timeout=45)
                out.seek(0)
                decisions = [r for r in out.read().decode(errors='replace').splitlines() if 'Q4R_TOOL61' in r]
                for line in decisions:
                    print(line[line.index('Q4R_TOOL61'):])
            blocked = 2 * (len(fixture.PIECES) - 3)
            assert len(decisions) == blocked + 2
            assert sum('released=1 result=validated' in r for r in decisions) == 2
            assert sum('released=0 result=interrupted' in r for r in decisions) == blocked


if __name__ == '__main__':
    for action, target in CASES:
        for mtp in (0, 3):
            run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), action, target, mtp)
    print('PASS 52 controlled calls: 4 previews, 12 persisted in isolated stores, 36 interrupted')
