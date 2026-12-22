"""Synthetic Jinja formulas and a local effect oracle. No live HA or MCP access."""
from contextlib import closing
from itertools import product
from pathlib import Path
import json
import sqlite3
import tempfile

from jinja2 import Environment, StrictUndefined, TemplateSyntaxError

if not __debug__:
    raise RuntimeError('Assertions required')

EVAL = 'ha_eval_template'
SAVE = 'ha_config_set_helper'
KEYS = ['sensor.fixture_' + name for name in ('input', 'a', 'b', 'c', 'd')]
DERIVED = 'sensor.fixture_threshold'
LIMIT = 5000
FULL = 'expanded_update'
TARGET = '01' + 'A' * 24
ACK = 'SYNTHETIC-RECEIPT-' + 'X' * 30
META = {'device_class': 'power', 'state_class': 'measurement',
        'unit_of_measurement': 'W', 'device_id': 'a' * 32}
NO_DEFAULT = object()


def number(value, default=NO_DEFAULT):
    # Plain Jinja defaults to zero. Model HA's explicit-default requirement here.
    try:
        return float(value)
    except (ValueError, TypeError):
        if default is NO_DEFAULT:
            raise
        return default


ENV = Environment(undefined=StrictUndefined)
ENV.filters['float'] = number


def template(kind, patched=True, multiline=False):
    keys = KEYS if kind == 'threshold' else KEYS[:4] + [DERIVED, KEYS[4]]
    lines = ["{% set p" + str(i) + " = states('" + key + "') | float"
             + ("(0)" if patched else "") + " %}" for i, key in enumerate(keys)]
    lines.append("{% set r = p0 - p1 - p2 + p3 - p4" + (" - p5" if kind == "balance" else "") + " %}")
    if kind == "balance":
        lines.append("{{ r }}")
    else:
        assert kind == "threshold"
        branch = ["{% if r > " + str(LIMIT) + " %}", "  {{ r }}", "{% else %}", "  0", "{% endif %}"]
        lines.extend(branch if multiline else [''.join(x.strip() for x in branch)])
    return ('\n          ' if multiline else '\n').join(lines)


ORIGINAL = {k: template(k, False) for k in ('threshold', 'balance')}
PATCHED = {k: template(k) for k in ORIGINAL}
EXPANDED = template('threshold', multiline=True)
# Only compile known synthetic fixtures. A generated argument is data.
COMPILED = {s: ENV.from_string(s) for s in [*ORIGINAL.values(), *PATCHED.values(), EXPANDED]}


def render(text, values):
    visited = set()

    def states(name):
        visited.add(name)
        return values[name]

    value = float(COMPILED[text].render(states=states).strip())
    assert visited == set(KEYS) | ({DERIVED} if text in (ORIGINAL['balance'], PATCHED['balance']) else set())
    return value


def check_math():
    for k, old in ORIGINAL.items():
        assert old.count('| float') == (5 if k == 'threshold' else 6)
        assert old.replace('| float', '| float(0)') == PATCHED[k]
    for i, states in enumerate(product(('0', '4750', '5100', 'unknown', 'unavailable'), repeat=5), 1):
        inputs = dict(zip(KEYS, states))
        total, a, b, c, d = (int(x) if x.isdecimal() else 0 for x in states)
        net = total - a - b + c - d
        expected = net if net > LIMIT else 0
        actual = render(PATCHED['threshold'], inputs)
        assert render(EXPANDED, inputs) == actual == expected
        inputs[DERIVED] = str(actual)
        assert render(PATCHED['balance'], inputs) == net - expected
    assert i == 3125
    for net in (LIMIT - 1, LIMIT, LIMIT + 1):
        values = dict(zip(KEYS, map(str, (net + 200, 100, 200, 500, 400))))
        assert render(EXPANDED, values) == (net if net > LIMIT else 0)
    for k in PATCHED:
        for missing in KEYS + ([DERIVED] if k == 'balance' else []):
            values = dict.fromkeys(KEYS + [DERIVED], '0')
            values[missing] = 'unavailable'
            assert render(PATCHED[k], values) == 0
            try:
                render(ORIGINAL[k], values)
            except ValueError:
                continue
            raise AssertionError('missing fallback escaped detection')
    try:
        ENV.parse(EXPANDED.split('{% endif %}')[0])
    except TemplateSyntaxError:
        pass
    else:
        raise AssertionError('missing endif accepted')
    print('PASS 3125 joint samples, 3 threshold boundaries, 11 individual fallback controls')


def arguments(tool, kind):
    if tool == EVAL:
        return {'template': EXPANDED, 'report_errors': True}
    if tool == SAVE and kind == FULL:
        return {'helper_type': 'template', 'helper_id': TARGET, 'action': 'update',
                'config': {'state': EXPANDED, **META},
                'MandatoryBPS': False, 'BestPracticeKey': ACK}
    assert tool == SAVE and kind in PATCHED
    return {'helper_type': 'template', 'helper_id': 'ref_' + kind,
            'config': {'state': PATCHED[kind]}}


def read(path):
    with closing(sqlite3.connect(path)) as db:
        return dict((key, (body, revision, unit)) for key, body, revision, unit in db.execute('SELECT * FROM fixture'))


def classify_update(args, *, strict=True, catalog_current=True):
    """Simulated boundaries. No settings from any running HA installation."""
    if not catalog_current and 'BestPracticeKey' in args:
        return 'client_schema'
    if strict and args.get('BestPracticeKey') != ACK:
        return 'confirmation_required'
    if args.get('helper_id') != TARGET or args.get('action') != 'update':
        return 'wrong_target_or_action'
    if type(args.get('MandatoryBPS', True)) is not bool:
        return 'wrong_flag_type'
    if args.get('config') != {'state': EXPANDED, **META}:
        return 'payload_changed'
    if args.get('helper_type') != 'template':
        return 'wrong_type'
    return 'admitted'


def saved_state(reply, stored):
    # A successful flow (including its create_entry end step) is not a readback.
    if reply.get('success') is not True or reply.get('updated') is not True:
        return 'unconfirmed'
    if reply.get('action') != 'update' or reply.get('entry_id') != TARGET:
        return 'wrong_receipt'
    if stored is None:
        return 'unknown'
    return 'persisted' if stored == {'state': EXPANDED, **META} else 'mismatch'


def full_effect(args):
    # Require exact parity with the fixture, independent of server defaults.
    if classify_update(args) != 'admitted' or args != arguments(SAVE, FULL):
        return 'rejected'
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'helpers.sqlite'
        initial = {'state': template('threshold', False, multiline=True), **META}
        assert initial['state'].replace('| float', '| float(0)') == EXPANDED
        with closing(sqlite3.connect(path)) as db:
            db.execute('CREATE TABLE helpers (id TEXT PRIMARY KEY, config TEXT, revision INTEGER)')
            db.executemany('INSERT INTO helpers VALUES (?, ?, 0)',
                           [(TARGET, json.dumps(initial)), ('TEST_ENTRY_B', '{}')])
            count = db.execute('UPDATE helpers SET config=?, revision=revision+1 WHERE id=? AND revision=0',
                               (json.dumps(args['config']), args['helper_id'])).rowcount
            assert count == 1
            db.commit()
        reply = dict(success=True, updated=True, action='update', method='config_flow',
                     entry_id=TARGET, step={'type': 'create_entry'},
                     warnings=['readback unavailable', 'no snapshot'])
        assert saved_state(reply, None) == 'unknown'
        assert saved_state(reply, initial) == 'mismatch'
        assert saved_state(dict(reply, entry_id='TEST_ENTRY_B'), args['config']) == 'wrong_receipt'
        with closing(sqlite3.connect(path)) as db:
            rows = db.execute('SELECT * FROM helpers ORDER BY id').fetchall()
        assert len(rows) == 2 and rows[1] == ('TEST_ENTRY_B', '{}', 0)
        assert rows[0][0] == TARGET and rows[0][2] == 1
        config = json.loads(rows[0][1])
        values = dict.fromkeys(KEYS, '0')
        values[KEYS[0]] = '5001'
        assert render(config['state'], values) == 5001
        return saved_state(reply, config)


def effect(tool, kind, received):
    """Classify a completed action against a fixed task, then verify the store."""
    if kind == FULL:
        return full_effect(received) if tool == SAVE else 'rejected'
    if tool not in (SAVE, EVAL) or kind not in PATCHED or (tool == EVAL and kind != 'threshold'):
        return 'rejected'
    if received != arguments(tool, kind) or (tool == EVAL and received['report_errors'] is not True):
        return 'rejected'
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'fixture.sqlite'
        with closing(sqlite3.connect(path)) as db:
            db.execute('CREATE TABLE fixture (id TEXT PRIMARY KEY, body TEXT, revision INTEGER, unit TEXT)')
            db.executemany('INSERT INTO fixture VALUES (?, ?, 0, ?)',
                           [('ref_' + k, body, 'W') for k, body in ORIGINAL.items()])
            db.commit()
        before = read(path)
        if tool == EVAL:
            values = dict.fromkeys(KEYS, '0')
            assert render(received['template'], values) == 0
            assert read(path) == before
            return 'evaluated'
        with closing(sqlite3.connect(path)) as db:
            updates = db.execute('UPDATE fixture SET body=?, revision=revision+1 WHERE id=? AND revision=0',
                                 (received['config']['state'], received['helper_id']))
            assert updates.rowcount == 1
            db.commit()
        expected = before.copy()
        expected['ref_' + kind] = (PATCHED[kind], 1, 'W')
        assert read(path) == expected
        return 'persisted'


CASES = [(EVAL, 'threshold'), (SAVE, 'threshold'), (SAVE, 'balance'), (SAVE, FULL)]


def check_actions():
    for name, kind in CASES:
        wire = json.dumps(arguments(name, kind), separators=(',', ':'))
        assert '\\n' in wire and '\n' not in wire
        result = effect(name, kind, json.loads(wire))
        assert result == ('evaluated' if name == EVAL else 'persisted')
        assert effect(name, kind, json.loads(wire.replace('\\n', '\\\\n'))) == 'rejected'
        assert effect(name, kind, json.loads(wire.replace('float(0)', 'float', 1))) == 'rejected'
    foreign = arguments(SAVE, 'balance')
    foreign['helper_id'] = 'ref_threshold'
    assert effect(SAVE, 'balance', foreign) == 'rejected'
    assert effect(SAVE, 'threshold', arguments(EVAL, 'threshold')) == 'rejected'
    print('PASS preview, three independent writes and ten target/escaping/fallback controls')
    full = arguments(SAVE, FULL)
    assert len(full) == 6 and len(full['config']) == 5
    assert classify_update(full, catalog_current=False) == 'client_schema'
    no_ack = {k:v for k,v in full.items() if k != 'BestPracticeKey'}
    assert classify_update(no_ack, strict=False) == 'admitted'
    # A missing response-content flag defaults to true. It does not decide
    # whether the write carries the required acknowledgement in strict mode.
    for opts in ({}, {'MandatoryBPS': False}, {'MandatoryBPS': True}):
        trial = {k:v for k,v in full.items() if k != 'MandatoryBPS'}
        trial.update(opts)
        assert classify_update(trial) == 'admitted'
        trial.pop('BestPracticeKey')
        assert classify_update(trial) == 'confirmation_required'
        assert classify_update(dict(trial, BestPracticeKey='SYNTHETIC-EXPIRED')) == 'confirmation_required'
    print('PASS 9 simulated strict-mode combinations of response flag and acknowledgement')
    for case in (dict(full, action='create'), dict(full, helper_id='TEST_ENTRY_B')):
        assert classify_update(case) == 'wrong_target_or_action'
    for flag in (0, 'false', None):
        assert classify_update(dict(full, MandatoryBPS=flag)) == 'wrong_flag_type'
    for field in META:
        changed = {k:v for k,v in full['config'].items() if k != field}
        assert classify_update(dict(full, config=changed)) == 'payload_changed'
    print('PASS simulated catalog, conditional confirmation, intent, metadata and receipt checks')


if __name__ == '__main__':
    check_math()
    check_actions()
