"""Offline, single-slot Test65/Test69 comparison. Emit aggregate numbers only.

Use one server process per input. The first request with nine files must also
be the first to process images, with no cached image rows. Compare geometry,
not prompt identity. No model or GPU required.
"""
import json
import re
import sys
from collections import defaultdict
from decimal import Decimal
from statistics import median

MARKER = re.compile(r'(?<![=\w])Q4R_(INPUT64|REQUEST|LIMIT64|SPAN63R6|BLOCK64|IMAGE64|IMAGE57)\s+')
FIELD = re.compile(r'\b(\w+)=(\S+)')
FULL = 2048


def require(condition):
    if not condition:
        raise ValueError('incomplete or incompatible observations')


def records(lines):
    events = defaultdict(list)
    for line in lines:
        match = MARKER.search(line)
        if not match:
            continue
        kind = match[1]
        pairs = FIELD.findall(line[match.end():])
        fields = dict(pairs)
        require(len(fields) == len(pairs))
        if kind == 'SPAN63R6' and (fields['phase'] != 'target' or fields['round'] != '0'):
            continue
        if kind == 'IMAGE57' and fields['phase'] != 'decode':
            continue
        if kind == 'IMAGE64' and fields['event'] != 'batch':
            continue
        events[kind].append(fields)
    return events


def numbers(row, *keys):
    return tuple(int(row[key]) for key in keys)


def inspect_run(lines):
    data = records(lines)
    inputs, totals = data['INPUT64'], data['REQUEST']
    require(len(inputs) == len(totals) and len({i['req'] for i in inputs}) == len(inputs))
    # REQUEST has no request ID. Check the positional join against token counts.
    for i, t in zip(inputs, totals):
        pp, cached, gen, ctx = numbers(t, 'pp', 'cached', 'gen', 'ctx')
        require(pp + cached == int(i['entries']) == ctx - gen + 1 and gen > 0)
    candidates = [p for p, row in enumerate(inputs) if row['files'] == '9']
    require(candidates and all(i['files'] == '0' for i in inputs[:candidates[0]]))
    p = candidates[0]
    entry, total = inputs[p], totals[p]
    req = entry['req']

    def select(key):
        return [r for r in data[key] if r['req'] == req]

    limit, = select('LIMIT64')
    n, cached = numbers(total, 'pp', 'cached')
    text, media, ubatch = numbers(limit, 'text', 'media', 'ubatch')
    require(ubatch == FULL and n + cached == text + media == int(limit['entries']))
    require(total['restores'] == '0')
    spans, blocks = select('SPAN63R6'), select('BLOCK64')
    require(len(spans) == len(blocks) > 0)
    last_end = 0
    durations = {}
    for span, block in zip(spans, blocks):
        start, last, size = numbers(block, 'start', 'last', 'rows')
        begin, finish = numbers(span, 'begin_us', 'end_us')
        g0, g1, end = numbers(block, 'guard_begin', 'guard_end', 'end')
        require(span['status'] == '0' and size == int(span['rows']) == last - start + 1)
        require(0 < size <= FULL and last_end <= begin < finish <= g0 <= g1 <= end)
        require((start, size) not in durations)
        durations[start, size] = end - begin
        last_end = end
    # IMAGE57 lacks a request ID. Require unique, matching absolute positions.
    batches = select('IMAGE64')
    require(len(batches) == 9 and batches == data['IMAGE64'][:9])
    require(len(data['IMAGE57']) == len(data['IMAGE64']))
    images = []
    encode = decode = 0
    for batch, image in zip(batches, data['IMAGE57'][:9]):
        start, stop, size = numbers(image, 'pos_start', 'pos_end', 'rows')
        require(numbers(batch, 'gpu', 'ok', 'rescued', 'chunks') == (1, 1, 0, 1))
        require(image['status'] == '0' and start == int(batch['idx']) and stop - start == size > 0)
        require(int(batch['total_us']) > 0 and int(image['us']) > 0)
        images.append((start, size))
        encode += int(batch['total_us'])
        decode += int(image['us'])
    require(sum(s for _, s in images) == media)
    pos = cached
    for start, size in sorted([*durations, *images]):
        require(pos == start)
        pos += size
    require(pos == cached + n)
    us = Decimal(total['pp_ms']) * 1000
    require(us.is_finite() and us == int(us) and us >= sum(durations.values()) + encode + decode)
    signature = numbers(entry, 'body_bytes', 'messages', 'rendered_bytes', 'entries')
    return (signature, cached, n, images, list(durations)), durations, encode, decode, int(us)


def compare(first, second):
    old, new = inspect_run(first), inspect_run(second)
    require(old[0] == new[0])
    result = []
    for geometry, times, encode, decode, pp in (old, new):
        full = {k: v for k, v in times.items() if k[1] == FULL}
        require(full)
        bins = defaultdict(list)
        for (start, _), v in full.items():
            bins[start // 32768].append(v)
        result.append(dict(
            new_rows=geometry[2], full=len(full), tails=len(times)-len(full),
            full_us=sum(full.values()), tail_us=sum(times.values())-sum(full.values()),
            image_batch_us=encode, image_decode_us=decode,
            other_us=pp-encode-decode-sum(times.values()), pp_us=pp,
            full_by_32k={k: dict(count=len(v), median_us=median(v)) for k, v in bins.items()},
        ))
    return result


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit('Usage: python paired.py EARLIER_LOG LATER_LOG')
    try:
        with open(sys.argv[1], encoding='utf-8', errors='replace') as a, \
             open(sys.argv[2], encoding='utf-8', errors='replace') as b:
            print(json.dumps(compare(a, b), indent=2))
    except (OSError, KeyError, ValueError, ArithmeticError):
        sys.exit('INCOMPATIBLE: check completeness, order, matching positions and counts.')
