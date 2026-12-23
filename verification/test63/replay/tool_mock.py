"""Synthetic local-only mock; request bodies are never logged or executed as Jinja."""
import json
import sqlite3

TOOL = 'ha-config-set-helper'


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError('duplicate key')
        out[key] = value
    return out


def parse_call(name, payload):
    if name != TOOL:
        raise ValueError('tool name')
    obj = json.loads(payload, object_pairs_hook=_unique)
    if type(obj) is not dict or set(obj) != {'request_id', 'action', 'enabled', 'config'}:
        raise ValueError('schema')
    if type(obj['request_id']) is not str or not obj['request_id'] or obj['action'] != 'update':
        raise ValueError('request id or action')
    if type(obj['enabled']) is not bool:
        raise ValueError('enabled type')
    config = obj['config']
    if type(config) is not dict or set(config) != {'state'} or type(config['state']) is not str:
        raise ValueError('config')
    return obj


class MockStore:
    def __init__(self, path):
        self.path = path

    def initialize(self):
        with sqlite3.connect(self.path) as db:
            db.execute('CREATE TABLE helper (id TEXT PRIMARY KEY, body TEXT, enabled INTEGER, unit TEXT, revision INTEGER)')
            db.execute('CREATE TABLE receipts (id TEXT PRIMARY KEY, payload TEXT)')
            db.execute('INSERT INTO helper VALUES (?, ?, ?, ?, ?)', ('target', 'old', 1, 'W', 0))
            db.execute('INSERT INTO helper VALUES (?, ?, ?, ?, ?)', ('neighbor', 'untouched', 0, 'V', 0))

    def read(self):
        with sqlite3.connect(self.path) as db:
            return db.execute('SELECT * FROM helper ORDER BY id').fetchall()

    def call(self, name, payload, fault=None):
        obj = parse_call(name, payload)
        canonical = json.dumps(obj, sort_keys=True, ensure_ascii=False)
        with sqlite3.connect(self.path) as db:
            seen = db.execute('SELECT payload FROM receipts WHERE id=?', (obj['request_id'],)).fetchone()
            if seen:
                if seen[0] != canonical:
                    raise ValueError('id reused for different update')
                return {'success': True, 'replayed': True}
            if fault == 'false_success':
                return {'success': True, 'replayed': False}
            changed = db.execute('UPDATE helper SET body=?, enabled=?, revision=revision+1 WHERE id=?',
                                 (obj['config']['state'], int(obj['enabled']), 'target')).rowcount
            if changed != 1:
                raise RuntimeError('target missing')
            db.execute('INSERT INTO receipts VALUES (?, ?)', (obj['request_id'], canonical))
        return {'success': True, 'replayed': False}
