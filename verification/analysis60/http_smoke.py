#!/usr/bin/env python3
"""Synthetic HTTP regression; see README for server setup. No request or response text is printed."""
import argparse
import json
import urllib.error
import urllib.request

p = argparse.ArgumentParser()
p.add_argument('--url', default='http://127.0.0.1:8080/v1/chat/completions')
p.add_argument('--mode', choices=['default', 'recover', 'off'], required=True)
a = p.parse_args()

calls = [{'id': 'test_a', 'type': 'function', 'function': {'name': 'demo', 'arguments': '{}'}},
         {'id': 'test_b', 'type': 'function', 'function': {'name': 'demo', 'arguments': '{}'}}]
history = [{'role': 'user', 'content': 'Use the tool.'},
           {'role': 'assistant', 'content': None, 'tool_calls': calls},
           {'role': 'tool', 'tool_call_id': 'test_a', 'content': 'one'},
           {'role': 'tool', 'tool_call_id': 'test_b', 'content': 'two'},
           {'role': 'assistant', 'content': 'Done.'}]
placeholder = {'role': 'assistant', 'content': ''}

def request(messages, **extra):
    body = {'messages': messages, 'temperature': 0, 'seed': 42, 'max_tokens': 8, **extra}
    req = urllib.request.Request(a.url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()

def check(name, condition):
    if not condition:
        raise AssertionError(name)
    print(name + ': PASS')

status, output = request(history + [placeholder])
check('candidate status', status == (200 if a.mode == 'recover' else 400))
if a.mode == 'recover':
    base_status, base = request(history)
    check('equivalent implicit continuation', base_status == 200 and
          json.loads(output)['choices'][0]['message'] == json.loads(base)['choices'][0]['message'])
    s, data = request(history + [placeholder], stream=True)
    check('stream completes', s == 200 and b'data: [DONE]' in data)
    s, _ = request(history + [{'role': 'user', 'content': 'Continue.'}])
    check('follow-up accepted', s == 200)

missing = history[:3] + history[4:] + [placeholder]
s, _ = request(missing)
check('missing tool result rejected', s == 400)
duplicate = history[:3] + [history[2]] + history[4:] + [placeholder]
s, _ = request(duplicate)
check('duplicate result rejected', s == 400)
metadata = history + [{**placeholder, 'name': 'unexpected'}]
s, _ = request(metadata)
check('placeholder metadata rejected', s == 400)
s, _ = request(history + [placeholder], continue_final_message=False)
check('explicit continuation flag retains rejection', s == 400)
