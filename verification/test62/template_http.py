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

from templates import EVAL, SAVE, CASES, FULL, PATCHED, EXPANDED, arguments, effect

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

# Synthetic Studio-style name and a stress case for oMLX #6647. In each
# catalog a shorter name is also valid. A dropped prefix must fail the test.
QUALIFIED = [('mcp__0123456789abcdef__' + SAVE,), ('mcp__home-', 'assistant__' + SAVE)]

# Both variants use the same schema with an optional response-content flag.
# Metadata is optional here. Never assume a live server merges it.
STATE_ONLY = {'patch_balance': PATCHED['balance'], 'patch_threshold': EXPANDED}
PATCH_CONFIG = dict(FULL_SCHEMA['properties']['config'], required=['state'])
PATCH_SCHEMA = dict(FULL_SCHEMA, required=['helper_type', 'helper_id', 'action', 'config'],
                    properties=dict(FULL_SCHEMA['properties'], config=PATCH_CONFIG,
                                    MandatoryBPS={'type': 'boolean', 'default': True}))
PATCH_TOOLS = [TOOLS[0], dict(type='function', function=dict(FULL_TOOLS[1]['function'],
                                                          parameters=PATCH_SCHEMA))]


def payload(name, kind, omit_flag=False):
    if kind not in STATE_ONLY:
        assert not omit_flag
        return arguments(name, kind)
    base = arguments(name, FULL)
    if omit_flag:
        del base['MandatoryBPS']
    return dict(base, helper_id='ref_' + kind, config={'state': STATE_ONLY[kind]})


def order_case(label):
    """Same data within each pair, only the serialization order varies."""
    props = PATCH_SCHEMA['properties']
    if label in ('key_before', 'key_after'):
        # Reproduce the first synthetic catalog, where the receipt was required.
        schema = dict(PATCH_SCHEMA, required=PATCH_SCHEMA['required'] + ['BestPracticeKey'])
        args = payload(SAVE, 'patch_balance')
        if label == 'key_before':
            args['MandatoryBPS'] = args.pop('MandatoryBPS')
    else:
        # Reduced property sequence from the public helper signature. This is
        # not a capture of Studio's effective tools/list.
        assert label in ('declared_order', 'action_early')
        keys = ['helper_type', 'helper_id', 'config', 'action', 'MandatoryBPS', 'BestPracticeKey']
        schema = dict(PATCH_SCHEMA, required=['helper_type'], properties={k:props[k] for k in keys})
        args = payload(SAVE, 'patch_balance', True)
        if label == 'action_early':
            keys.insert(1, keys.pop(3))
        args = {k:args[k] for k in keys if k in args}
    tools = [TOOLS[0], dict(type='function', function=dict(FULL_TOOLS[1]['function'], parameters=schema))]
    return args, tools


def probe_order(url, label):
    args, tools = order_case(label)
    bias = {str(259+i):100.0 - 12*i for i in range(6)}
    bias['2'] = 20.0
    body = dict(model='synthetic', tools=tools, stream=False, parallel_tool_calls=False,
                messages=[dict(role='user', content='Run the synthetic tool check.')],
                temperature=0.6, top_p=0.95, min_p=0, seed=7, top_k=20,
                max_tokens=9, logit_bias=bias, repeat_last_n=6, repeat_penalty=4.0)
    status, data = fixture.post(url, '/v1/chat/completions', body)
    if status == 200:
        tool, received = extract(data, False)
        assert tool == SAVE and args == received
        assert 'MandatoryBPS' not in args or received['MandatoryBPS'] is False
    else:
        assert label in ('key_after', 'action_early') and status == 422, (label, status)
        assert 'invalid_tool_call' in data and '"tool_calls"' not in data
    print('ORDER', label, status, flush=True)
    return status


def catalog(name, kind, parts):
    if kind in STATE_ONLY:
        assert name == SAVE and not parts
        return PATCH_TOOLS
    if not parts:
        return FULL_TOOLS if kind == FULL else TOOLS
    assert (name, kind) == (SAVE, FULL)
    full = ''.join(parts)
    shorter = full.rsplit('-', 1)[-1] if '-' in full else name
    assert full != shorter and full.endswith(shorter)
    return [dict(type='function', function=dict(FULL_TOOLS[1]['function'], name=key))
            for key in (shorter, full)]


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


def exercise(url, name, kind, depth, parts, omit_flag):
    tools = catalog(name, kind, parts)
    expected = ''.join(parts) if parts else name
    for i, piece in enumerate(fixture.PIECES, 259):
        status, body = fixture.post(url, '/detokenize', dict(tokens=[i]))
        assert status == 200 and strict_json(body)['content'] == piece
    count = len(fixture.PIECES)
    bias = {str(259+i):100.0 - 12*i for i in range(count)}
    bias['2'] = 20.0
    for streaming in (False, True):
        for limit in [*range(3 + len(parts or (name,)), count+1), count+3]:
            body = dict(model='synthetic', tools=tools, stream=streaming, parallel_tool_calls=False,
                        messages=[dict(role='user', content='Run the synthetic tool check.')],
                        temperature=0.6, top_p=0.95, min_p=0, seed=7, top_k=20,
                        max_tokens=limit, logit_bias=bias if kind == FULL or kind in STATE_ONLY else fixture.BIAS)
            if kind in STATE_ONLY:
                # Inside an open JSON string, already emitted, high-bias pieces
                # such as the tool name are legal content. Keep the synthetic
                # six-piece sequence ordered only for these two fixtures.
                assert count == len(set(fixture.PIECES)) == 6
                body.update(repeat_last_n=count, repeat_penalty=4.0)
            status, data = fixture.post(url, '/v1/chat/completions', body)
            if limit <= count:
                # After the header or even with closed JSON, a length stop is not a commit.
                assert status == (200 if streaming else 422), (limit, status)
                assert 'invalid_tool_call' in data and '"tool_calls"' not in data
                continue
            assert status == 200, (name, kind, depth, status)
            tool, args = extract(data, streaming)
            assert tool == expected, (expected, tool, streaming, depth)
            assert args == payload(name, kind, omit_flag)
            if kind in STATE_ONLY:
                if omit_flag:
                    assert 'MandatoryBPS' not in args
                else:
                    assert args['MandatoryBPS'] is False
                continue  # Transport only. Do not invent a form or a readback.
            # Only the exact match maps to the synthetic local action.
            assert effect(name, kind, args) == ('evaluated' if name == EVAL else 'persisted')
    if depth:
        status, data = fixture.post(url, '/completion', dict(prompt='control', n_predict=32,
                                                            temperature=0, ignore_eos=True))
        assert status == 200 and strict_json(data)['timings'].get('draft_n', 0) > 0


def run(exe, template, name, kind, depth, parts=(), *, omit_flag=False, probe=None):
    fields = order_case(probe)[0] if probe else payload(name, kind, omit_flag)
    args = json.dumps(fields, separators=(',', ':'))
    split = args.index(':"{%') + 1
    fixture.PIECES = ['[TOOL_CALLS]', *(parts or (name,)), '[ARGS]', args[:split], args[split:]]
    if kind in STATE_ONLY:
        # Stop exactly before the first subtraction or just after the last.
        state = STATE_ONLY[kind]
        assert state.count(' - ') == (4 if kind == 'patch_balance' else 3)
        end = args.index('"BestPracticeKey":')
        if kind == 'patch_balance':
            cut = args.index(' - ', split, end) + 1
            assert args[cut] == '-'
        else:
            cut = args.rindex(' - ', split, end) + 2
            assert args[cut - 1] == '-'
        fixture.PIECES[-1:] = [args[split:cut], args[cut:]]
    elif kind == FULL:
        # Interrupt at three points, including after state and device metadata
        # but before the Boolean and the rotating confirmation stand-in.
        cut = args.index('"MandatoryBPS":') + len('"MandatoryBPS":')
        fixture.PIECES[-1:] = [args[split:cut], args[cut:]]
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
        print('START', ''.join(parts) or name, kind, depth, 'omit_flag', omit_flag, flush=True)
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
                if probe:
                    outcome = probe_order(url, probe)
                else:
                    exercise(url, name, kind, depth, parts, omit_flag)
            finally:
                server.terminate()
                server.wait(timeout=45)
                out.seek(0)
                decisions = [r for r in out.read().decode(errors='replace').splitlines() if 'Q4R_TOOL61' in r]
                for line in decisions:
                    print(line[line.index('Q4R_TOOL61'):])
            if probe:
                assert len(decisions) == 1
                assert ('released=1 result=validated' if outcome == 200 else 'released=0') in decisions[0]
                return
            blocked = 6 if kind == FULL or kind in STATE_ONLY else 4
            assert len(decisions) == blocked + 2
            assert sum('released=1 result=validated' in r for r in decisions) == 2
            assert sum('released=0 result=interrupted' in r for r in decisions) == blocked


if __name__ == '__main__':
    for action, target in CASES:
        for mtp in (0, 3):
            run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), action, target, mtp)
    for parts in QUALIFIED:
        for mtp in (0, 3):
            run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), SAVE, FULL, mtp, parts)
    for kind in STATE_ONLY:
        for mtp in (0, 3):
            for omit in (False, True):
                run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), SAVE, kind, mtp,
                    omit_flag=omit)
    print('PASS 148 controlled calls: 4 previews, 20 persisted in isolated stores, '
          '16 exact state-only updates (transport only), 108 interrupted')
    for pair in [('key_before', 'key_after'), ('declared_order', 'action_early')]:
        (left, cat1), (right, cat2) = map(order_case, pair)
        assert left == right and list(left) != list(right)
        assert json.dumps(cat1) == json.dumps(cat2)
        for label in pair:
            run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), SAVE, 'patch_balance', 0,
                probe=label)
