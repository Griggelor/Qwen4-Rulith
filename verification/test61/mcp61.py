#!/usr/bin/env python3
"""Test61d: isolated synthetic JSON-RPC write/readback and client replay test.

This stdlib-only fixture uses a subprocess and a temporary SQLite store. It is not
an MCP implementation, Studio integration, a model test, or a Home Assistant
connection. Fault injection models lost receipts, false receipts, and volatile
writes. No external service, package script, credentials, or real device is used.

Default: run self-tests. --records PATH additionally checks JSONL final responses
from a synthetic Chat/Responses server probe, then executes accepted calls against
fresh local fixtures. Records: {case: str, valid: bool, route: chat|responses,
response: object}. Output contains counts and categories only, never raw records.
"""
import argparse
import json
import os
import sqlite3
import subprocess
import sys
import tempfile

NAME = 'home-assistant__write_sensor'
ARGS = {'formula': '2 * x + 3'}
INITIAL = 'x + 1'
NEIGHBOR = 'unchanged'


def serve(path):
    db = sqlite3.connect(path)
    db.execute('CREATE TABLE IF NOT EXISTS sensor (id INTEGER PRIMARY KEY, formula TEXT NOT NULL, neighbor TEXT NOT NULL, version INTEGER NOT NULL, commits INTEGER NOT NULL)')
    db.execute('INSERT OR IGNORE INTO sensor VALUES (1, ?, ?, 0, 0)', (INITIAL, NEIGHBOR))
    db.commit()
    runtime = None
    for line in sys.stdin:
        req = json.loads(line)
        method = req.get('method')
        params = req.get('params', {})
        result = None
        if method == 'read':
            formula, neighbor, version, commits = db.execute('SELECT formula, neighbor, version, commits FROM sensor WHERE id=1').fetchone()
            result = {'formula': formula, 'neighbor': neighbor, 'version': version, 'commits': commits, 'runtime': runtime}
        elif method == 'tools/call':
            if params.get('name') != NAME or params.get('arguments') != ARGS:
                result = {'receipt': 'rejected'}
            else:
                fault = params.get('fault', 'none')
                if fault == 'before':
                    result = {'receipt': 'uncertain'}
                elif fault == 'false_success':
                    result = {'receipt': 'success'}
                elif fault == 'volatile':
                    runtime = ARGS['formula']
                    result = {'receipt': 'success'}
                else:
                    db.execute('UPDATE sensor SET formula=?, version=version+1, commits=commits+1 WHERE id=1', (ARGS['formula'],))
                    db.commit()
                    result = {'receipt': 'uncertain' if fault == 'after' else 'success'}
        else:
            result = {'error': 'unknown_method'}
        print(json.dumps({'jsonrpc': '2.0', 'id': req.get('id'), 'result': result}), flush=True)
    db.close()


class Client:
    def __init__(self, path):
        self.path = path
        self.proc = None
        self.n = 0
        self.history = set()
        self.duplicates = 0
        self.writes = 0
        self.reads = 0
        self.start()

    def start(self):
        self.proc = subprocess.Popen([sys.executable, __file__, '--serve', self.path], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

    def stop(self):
        self.proc.stdin.close()
        if self.proc.wait(timeout=10) != 0:
            raise AssertionError('local service failed')
        self.proc.stdout.close()

    def rpc(self, method, params=None):
        self.n += 1
        self.proc.stdin.write(json.dumps({'jsonrpc': '2.0', 'id': self.n, 'method': method, 'params': params or {}}) + '\n')
        self.proc.stdin.flush()
        response = json.loads(self.proc.stdout.readline())
        assert response['jsonrpc'] == '2.0' and response['id'] == self.n
        return response['result']

    def read(self):
        self.reads += 1
        return self.rpc('read')

    def attempt(self, name, args, fault='none'):
        # Observe repeated calls separately from token generation. Read before any
        # retry, including when a previous reply claimed success; never replay blind.
        key = json.dumps([name, args], sort_keys=True)
        duplicate = key in self.history
        if duplicate:
            self.duplicates += 1
            current = self.read()
            if current['formula'] == ARGS['formula']:
                return 'already_persisted'
            if current['version'] != 0 or current['commits'] != 0 or current['neighbor'] != NEIGHBOR:
                return 'conflict'
        self.history.add(key)
        self.writes += 1
        return self.rpc('tools/call', {'name': name, 'arguments': args, 'fault': fault})['receipt']


def verify_persisted(client):
    client.stop()
    client.start()
    s = client.read()
    assert s == {'formula': ARGS['formula'], 'neighbor': NEIGHBOR, 'version': 1, 'commits': 1, 'runtime': None}
    # Evaluate only the fixed expected synthetic formula, not arbitrary input.
    assert [2 * x + 3 for x in (4, 0)] == [11, 3]
    return s


def scenario(fault):
    with tempfile.TemporaryDirectory(prefix='test61d-') as d:
        c = Client(os.path.join(d, 'test.sqlite'))
        try:
            initial = c.read()
            assert initial == {'formula': INITIAL, 'neighbor': NEIGHBOR, 'version': 0, 'commits': 0, 'runtime': None}
            assert [x + 1 for x in (4, 0)] == [5, 1]
            receipt = c.attempt(NAME, dict(ARGS), fault)
            assert receipt == ('uncertain' if fault in ('before', 'after') else 'success')
            observed = c.read()  # required even for a purported success
            if fault == 'after':
                assert observed['formula'] == ARGS['formula'] and observed['commits'] == 1
                assert c.attempt(NAME, dict(ARGS)) == 'already_persisted'
                assert c.writes == 1
            elif fault in ('before', 'false_success', 'volatile'):
                assert observed['formula'] == INITIAL and observed['commits'] == 0
                assert (observed['runtime'] == ARGS['formula']) == (fault == 'volatile')
                assert c.attempt(NAME, dict(ARGS)) == 'success'
                assert c.writes == 2
            else:
                assert observed['formula'] == ARGS['formula']
                assert c.attempt(NAME, dict(ARGS)) == 'already_persisted'
                assert c.writes == 1
            assert c.duplicates == 1
            verify_persisted(c)
        finally:
            c.stop()


def strict_json(raw):
    def pairs(items):
        out = {}
        for k, v in items:
            if k in out:
                raise ValueError('duplicate key')
            out[k] = v
        return out
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=lambda _: (_ for _ in ()).throw(ValueError('invalid number')))


def executable(route, response):
    """Return exact synthetic arguments only for a complete, unambiguous call."""
    try:
        if route == 'chat':
            choices = response['choices']
            if len(choices) != 1 or choices[0]['finish_reason'] != 'tool_calls':
                return None
            calls = choices[0]['message']['tool_calls']
            if len(calls) != 1 or calls[0].get('type') != 'function':
                return None
            call = calls[0]['function']
        elif route == 'responses':
            if response['status'] != 'completed':
                return None
            calls = [x for x in response['output'] if x.get('type') == 'function_call']
            if len(calls) != 1 or calls[0].get('status') != 'completed':
                return None
            call = calls[0]
        else:
            return None
        if call['name'] != NAME or not isinstance(call['arguments'], str):
            return None
        args = strict_json(call['arguments'])
        return args if args == ARGS and isinstance(args, dict) else None
    except (KeyError, TypeError, ValueError, IndexError, json.JSONDecodeError):
        return None


def records(path):
    counts = {'valid': 0, 'invalid': 0, 'failures': 0}
    with open(path, encoding='utf-8') as f:
        for line in f:
            try:
                record = strict_json(line)
                if not isinstance(record, dict) or set(record) != {'case', 'valid', 'route', 'response'} or not isinstance(record['case'], str) or type(record['valid']) is not bool or record['route'] not in ('chat', 'responses') or not isinstance(record['response'], dict):
                    raise ValueError('record shape')
                args = executable(record['route'], record['response'])
                expected = record['valid']
                counts['valid' if expected else 'invalid'] += 1
                if (args is not None) != expected:
                    counts['failures'] += 1
                elif args is not None:
                    with tempfile.TemporaryDirectory(prefix='test61d-record-') as d:
                        c = Client(os.path.join(d, 'test.sqlite'))
                        try:
                            assert c.attempt(NAME, args) == 'success'
                            verify_persisted(c)
                        finally:
                            c.stop()
            except (ValueError, TypeError, AssertionError, KeyError):
                counts['failures'] += 1
    if counts['valid'] + counts['invalid'] == 0:
        counts['failures'] += 1
    return counts


def selftest():
    for fault in ('none', 'before', 'after', 'false_success', 'volatile'):
        scenario(fault)
    # The service independently rejects bad target names and changed arguments.
    with tempfile.TemporaryDirectory(prefix='test61d-reject-') as d:
        c = Client(os.path.join(d, 'test.sqlite'))
        try:
            assert c.attempt('other', dict(ARGS)) == 'rejected'
            assert c.attempt(NAME, {'formula': 'x + 1'}) == 'rejected'
            assert c.attempt(NAME, {'formula': ARGS['formula'], 'extra': 1}) == 'rejected'
            assert c.read()['commits'] == 0
        finally:
            c.stop()
    good = json.dumps(ARGS)
    chat = {'choices': [{'finish_reason': 'tool_calls', 'message': {'tool_calls': [{'type': 'function', 'function': {'name': NAME, 'arguments': good}}]}}]}
    responses = {'status': 'completed', 'output': [{'type': 'function_call', 'status': 'completed', 'name': NAME, 'arguments': good}]}
    assert executable('chat', chat) == ARGS and executable('responses', responses) == ARGS
    for raw in ('{"formula":"2 * x + 3","formula":"2 * x + 3"}', '{"formula":"2 * x + 3","extra":1}', '{"formula":3}', '{"formula":'):
        chat['choices'][0]['message']['tool_calls'][0]['function']['arguments'] = raw
        assert executable('chat', chat) is None
    responses['status'] = 'incomplete'
    assert executable('responses', responses) is None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--serve', help=argparse.SUPPRESS)
    parser.add_argument('--records', help='synthetic final-response JSONL file')
    opts = parser.parse_args()
    if opts.serve:
        serve(opts.serve)
        return
    selftest()
    print('selftest: PASS (5 isolated fault scenarios; restart and readback)')
    if opts.records:
        counts = records(opts.records)
        print('records:', json.dumps(counts, sort_keys=True))
        if counts['failures']:
            sys.exit(1)


if __name__ == '__main__':
    main()
