#!/usr/bin/env python3
"""Summarize manually recorded Test61h runs. Input is one JSON object per line."""
import argparse
import collections
import json
import math
import sys

REQUIRED = ('pair', 'variant', 'order', 'workload', 'config', 'correct', 'total_s', 'peak_mib', 'routes')

def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x >= 0

def analyze(records, baseline, candidate):
    groups = collections.defaultdict(list)
    bins = collections.defaultdict(lambda: collections.Counter())
    for r in records:
        if any(k not in r for k in REQUIRED):
            raise ValueError('missing required run field')
        if r['variant'] not in (baseline, candidate) or r['order'] not in (1, 2):
            raise ValueError('invalid variant or order')
        if r['correct'] not in ('pass', 'fail', 'unknown') or not isinstance(r['config'], dict):
            raise ValueError('invalid correctness or config')
        if not isinstance(r['workload'], str) or not r['workload'] or not isinstance(r['pair'], (str, int)):
            raise ValueError('invalid workload or pair')
        if not number(r['total_s']) or not number(r['peak_mib']) or not isinstance(r['routes'], list):
            raise ValueError('invalid time, memory, or routes')
        groups[(r['workload'], str(r['pair']))].append(r)
        for route in r['routes']:
            dims = ('active', 'source', 'width', 'probe', 'image')
            vals = ('rounds', 'offered', 'kept', 'emitted', 'us')
            if any(k not in route for k in dims + vals):
                raise ValueError('missing route field')
            if route['active'] not in (0, 1) or route['image'] not in (0, 1) or route['probe'] not in ('yes', 'no', 'unknown'):
                raise ValueError('invalid route dimensions')
            if any(not isinstance(route[k], int) or isinstance(route[k], bool) or route[k] < 0 for k in ('source', 'width') + vals):
                raise ValueError('invalid route counters')
            if route['kept'] > route['offered']:
                raise ValueError('kept exceeds offered')
            key = (r['workload'], r['variant']) + tuple(route[k] for k in dims)
            bins[key].update({k: route[k] for k in vals})
    pairs = []
    per_workload = collections.defaultdict(list)
    # Require the declared order to match the actual consecutive input records.
    for i in range(0, len(records), 2):
        pair_records = records[i:i + 2]
        if (len(pair_records) != 2 or
                (pair_records[0]['workload'], str(pair_records[0]['pair'])) !=
                (pair_records[1]['workload'], str(pair_records[1]['pair'])) or
                [r['order'] for r in pair_records] != [1, 2]):
            raise ValueError('records must be adjacent pairs in execution order')
    for (workload, pair), runs in groups.items():
        if len(runs) != 2 or {r['variant'] for r in runs} != {baseline, candidate} or {r['order'] for r in runs} != {1, 2}:
            raise ValueError(f'{workload}/{pair}: expected both variants in distinct order')
        a, b = (next(r for r in runs if r['variant'] == v) for v in (baseline, candidate))
        if a['config'] != b['config']:
            raise ValueError(f'{workload}/{pair}: shared configs differ')
        result = {'workload': workload, 'pair': pair, 'first': min(runs, key=lambda x:x['order'])['variant'],
                  'baseline_s': a['total_s'], 'candidate_s': b['total_s'], 'delta_s': b['total_s'] - a['total_s'],
                  'baseline_peak_mib': a['peak_mib'], 'candidate_peak_mib': b['peak_mib'],
                  'baseline_correct': a['correct'], 'candidate_correct': b['correct']}
        pairs.append(result)
        per_workload[workload].append(result)
    summaries = []
    for workload, items in per_workload.items():
        # Pair identifiers need not sort chronologically; input order defines the run order.
        first = [x['first'] for x in items]
        alternating = all(first[i] != first[i-1] for i in range(1, len(first)))
        summaries.append({'workload': workload, 'pairs': len(items), 'alternating': alternating,
                          'minimum_met': len(items) >= 3 and alternating,
                          'baseline_correct': dict(collections.Counter(x['baseline_correct'] for x in items)),
                          'candidate_correct': dict(collections.Counter(x['candidate_correct'] for x in items)),
                          'baseline_total_s': sum(x['baseline_s'] for x in items),
                          'candidate_total_s': sum(x['candidate_s'] for x in items)})
    routes = []
    for key, counts in sorted(bins.items()):
        row = dict(zip(('workload', 'variant', 'active', 'source', 'width', 'probe', 'image'), key))
        row.update(counts)
        row['emitted_per_s'] = counts['emitted'] * 1e6 / counts['us'] if counts['us'] else None
        routes.append(row)
    return {'pairs': pairs, 'summary': summaries, 'routes': routes}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input', help='JSONL records, in pair execution order')
    p.add_argument('--baseline', required=True)
    p.add_argument('--candidate', required=True)
    args = p.parse_args()
    if args.baseline == args.candidate:
        p.error('variants must differ')
    try:
        with open(args.input, encoding='utf-8') as f:
            records = [json.loads(line) for line in f if line.strip()]
        if not records:
            raise ValueError('empty input')
        print(json.dumps(analyze(records, args.baseline, args.candidate), indent=2, allow_nan=False))
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as e:
        print(f'error: {e}', file=sys.stderr)
        return 2
    return 0

if __name__ == '__main__':
    sys.exit(main())
