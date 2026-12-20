"""Numeric-only decode intervals for single-process, single-slot speculative logs.

The first progress counter includes the prefill token. Later counters and
window_us cover deltas. Unfinished runs may be inspected, never promoted.
"""
import json
import re
import sys

MARK = re.compile(r'\bQ4R_(DECODE_PROGRESS|REQUEST)\b')
TASK = re.compile(r'\bid\s+(\d+)\s*\|\s*task\s+(\d+)\s*\|\s*$')
FIELD = re.compile(r'\b(schema|gen|drafted|accepted|verifies|window_tokens|window_us)=(\S+)')
COUNTERS = ('gen', 'drafted', 'accepted', 'verifies')


def intervals(lines):
    sessions = []
    previous = {}
    finished = set()
    for line in lines:
        tag = MARK.search(line)
        if not tag:
            continue
        slot = TASK.search(line[:tag.start()])
        if not slot or slot[1] != '0' or slot[2] in finished:
            raise ValueError('expected one server and slot 0')
        task = slot[2]
        pairs = FIELD.findall(line[tag.end():])
        raw = dict(pairs)
        if (len(pairs) != len(raw) or raw.get('schema') != '1' or
                not all(re.fullmatch(r'[0-9]{1,18}', v) for v in raw.values())):
            raise ValueError('invalid numeric fields')
        progress = tag[1] == 'DECODE_PROGRESS'
        keys = set(COUNTERS) | {'schema'}
        if progress:
            keys |= {'window_us', 'window_tokens'}
        if set(raw) != keys:
            raise ValueError('missing or unexpected fields')
        if task not in previous:
            entry = dict(complete=False, windows=[])
            sessions.append(entry)
            previous[task] = (entry, (0, 0, 0, 0))
        entry, last = previous[task]
        values = tuple(int(raw[k]) for k in COUNTERS)
        generated, drafts, kept, rounds = (v - p for v, p in zip(values, last))
        timed = generated - int(last[0] == 0)
        if (min(drafts, kept, rounds) < 0 or kept > drafts or timed != kept + rounds):
            raise ValueError('requires balanced speculation counters')
        if not progress:
            entry['complete'] = True
            finished.add(task)
            continue
        us = int(raw['window_us'])
        if us <= 0 or generated <= 0 or generated != int(raw['window_tokens']):
            raise ValueError('invalid or missing interval')
        entry['windows'].append(dict(
            end_gen=values[0], window_us=us, timed=timed, drafts=drafts,
            accepted=kept, verifies=rounds, timed_tps=round(timed*1e6/us, 3),
            ms_per_verify=round(us/1000/rounds, 3) if rounds else None))
        previous[task] = entry, values
    return sessions


if __name__ == '__main__':
    try:
        print(json.dumps(intervals(sys.stdin), indent=2))
    except ValueError as exc:
        sys.exit(str(exc))
