"""Offline diagnostic for a complete Test74 Fast session. Emits aggregates only."""
from collections import defaultdict
from itertools import groupby
from pathlib import Path
from statistics import median
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'test74'))
import field74
from field74 import require


def transitions(sequences):
    # Exclude first run of each request. Require all three observations.
    result = {}
    groups = defaultdict(list)
    for seq in sequences:
        for index, (width, group) in enumerate(groupby(seq, key=lambda x: x[0])):
            durations = [us for _, us in group]
            if index and width in (2, 3, 4) and len(durations) >= 3:
                groups[width].append(durations[:3])
    for width, triples in sorted(groups.items()):
        result[width] = dict(count=len(triples), medians_us=list(map(median, zip(*triples))),
                             first_slower=sum(a > c for a, b, c in triples),
                             median_first_minus_third_us=median(a-c for a, b, c in triples),
                             first_two_minus_twice_third_us=sum(a+b-2*c for a, b, c in triples))
    return result


def audit(lines):
    lines = list(lines)
    report = field74.audit(lines)
    require(report['status'] == 'OBSERVED' and report['profile'] == 'Fast')
    host = field74.field73.summarize(lines)
    spans, steps, ends = {}, {}, {}
    for line in lines:
        match = re.search(r'(?<![=\w])Q4R_(END68|SPAN63R6|STEP72)\s+', line)
        if not match:
            continue
        row = field74.fields(line[match.end():])
        req = int(row['req'])
        if match[1] == 'END68':
            require(req not in ends)
            ends[req] = tuple(int(row[k]) for k in ('prompt', 'gen', 'tg_us'))
            continue
        key = req, int(row['round'])
        if match[1] == 'SPAN63R6':
            if row['phase'] == 'target' and key[1]:
                duration = int(row['end_us']) - int(row['begin_us'])
                require(key not in spans and duration > 0 and row['status'] == '0')
                spans[key] = int(row['rows']), duration
        else:
            require(key not in steps and row['mapped'] == '1')
            steps[key] = int(row['width']) + 1
    rows = host['requests']
    ids = list(ends)
    require(len(ids) == len(rows) and len(ids) > 1)
    for req, row in zip(ids, rows):
        require(ends[req] == (row['prompt'], row['generated'], row['tg_us']))
        require(row['coverage'] and row['rounds'] == row['mapped'])
    require(rows[0]['prompt'] == 6001 and rows[1]['prompt'] == 113322)
    expected = {(req, i) for req, row in zip(ids, rows) for i in range(1, row['rounds']+1)}
    require(set(spans) == set(steps) == expected and all(steps[k] == spans[k][0] for k in steps))
    sequences, clean = [], []
    for req, row in zip(ids[1:], rows[1:]):
        seq = [spans[req, i] for i in range(1, row['rounds']+1)]
        sequences.append(seq)
        if not row['calibration']:
            clean.append(seq)
    return dict(long_including_calibration=transitions(sequences),
                long_excluding_calibration=transitions(clean))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python width.py TEST74_FAST_LOG')
    try:
        with open(sys.argv[1], encoding='utf-8-sig', errors='replace') as stream:
            print(json.dumps(audit(stream), indent=2))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, IndexError):
        sys.exit('Incomplete or incompatible session.')
