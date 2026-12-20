"""Sanitize one single-slot Studio log. Distinguish activation from measured use."""
import importlib.util
import json
from pathlib import Path
import re
import sys

path = Path(__file__).resolve().parents[1] / 'analysis40/evidence40.py'
spec = importlib.util.spec_from_file_location('legacy40', path)
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
TAGS = re.compile(r'\bQ4R_(FLASH_CHAT41|FLASH_INDEX41|GATE32|REQUEST|TLAR40)\b')
PAIR = re.compile(r'(?:^|\s)([A-Za-z_][A-Za-z0-9_]*)=([^\s]+)')


def fields(text, keys, binary=False):
    pairs = PAIR.findall(text)
    raw = dict(pairs)
    if len(raw) != len(pairs) or set(raw) != set(keys.split()):
        raise ValueError
    pattern = '[01]' if binary else '[0-9]{1,18}'
    if not all(re.fullmatch(pattern, x) for x in raw.values()):
        raise ValueError
    return {k:int(v) for k,v in raw.items()}


def analyze(lines, *, expect_flash=False, copy_requests=None):
    markers, indexes, seen_gates = [], [], []
    pending = index = gate = None
    bad = shadow_count = 0

    def stream():
        nonlocal pending, index, gate, bad, shadow_count
        for line in lines:
            m = TAGS.search(line)
            if m:
                tag, tail = m[1], line[m.end():]
                try:
                    if tag == 'FLASH_CHAT41':
                        if pending is not None or gate is not None:
                            raise ValueError
                        pending = fields(tail, 'schema active lex phrase suffix projector shadow', True)
                        if pending['schema'] != 1 or (not pending['active'] and
                                any(pending[k] for k in ('lex','phrase','suffix'))):
                            raise ValueError
                    elif tag == 'GATE32':
                        if gate is not None:
                            raise ValueError
                        gate = dict(PAIR.findall(tail)).get('shadow','-')
                    elif tag == 'FLASH_INDEX41':
                        if index is not None or not pending or not pending['active'] or gate is None:
                            raise ValueError
                        index = fields(tail, 'builds visited media barriers')
                        if not (index['media'] <= index['barriers'] <= index['visited']
                                and 12*index['builds'] <= index['visited']
                                and bool(index['builds']) == bool(index['visited'])):
                            raise ValueError
                    elif tag == 'REQUEST':
                        markers.append(pending)
                        indexes.append(index)
                        seen_gates.append(gate)
                        pending = index = gate = None
                    elif tag == 'TLAR40' and dict(PAIR.findall(tail)).get('model') == 'flash':
                        # send_final_response follows the current request's timing report.
                        if not markers or not markers[-1] or not markers[-1]['active']:
                            raise ValueError
                        shadow_count += 1
                except (KeyError, ValueError):
                    bad += 1
            yield line

    s = base.analyze(stream(), tlar_models=('muse','nano','flash'))
    tagged = any(markers) or expect_flash
    incomplete = pending is not None or index is not None or gate is not None
    if len(markers) != len(s['requests']):
        bad += 1
    if expect_flash and not any(markers):
        incomplete = True
    for request_index, (q, marker, idx, gate_shadow) in enumerate(zip(s['requests'], markers, indexes, seen_gates)):
        if not marker:
            if tagged and gate_shadow is not None:
                incomplete = True
            continue
        try:
            def check(ok):
                if not ok:
                    raise ValueError
            active = bool(marker['active'])
            gate32 = q['gate']
            check(gate32 and str(marker['shadow']) == gate_shadow)
            copy = copy_requests is not None and request_index < len(copy_requests) and copy_requests[request_index]
            check(not active or (gate32['lookup']==1 and (gate32['rate']==1 or (copy and gate32['rate']==0))))
            check(active == (idx is not None))
            check(bool(q['chat37']) == bool(marker['lex'] or marker['phrase']))
            if q['chat37']:
                check(all(q['chat37'][k] == marker[k] for k in ('lex','phrase','shadow')))
            if gate32['lookup']:
                check(q['totals'] and q['lookup'])
                check(q['accounting'] in ('balanced','replay'))
                check(q['totals']['second'] == marker['suffix'])
                lk = q['lookup']
                check(lk['searches'] >= lk['matches'] >= lk['verified'])
                check(not marker['shadow'] or lk['verified']==0)
                for k, field in (('rounds','verified'),('offered','drafted'),('kept','accepted')):
                    check(sum(r[k] for r in q['rounds'] if r['source']=='lookup') == lk[field])
                for r in q['rounds']:
                    if r['source'] in ('lookup','lexicon','phrase'):
                        check(1 <= r['width'] <= (7 if r['source']=='lookup' and copy else 2 if r['source']=='phrase' else 3))
                if active and not idx['builds']:
                    check(lk['verified']==0 and not q.get('chat_draft_observed'))
            else:
                check(not q['lookup'] and not active)
        except (KeyError, ValueError, TypeError):
            bad += 1
    if shadow_count != sum(x['model']=='flash' for x in s['observations40']['shadows']):
        incomplete = True
    if shadow_count > sum(bool(m and m['active']) for m in markers):
        bad += 1
    s['malformed'] += bad
    s['incomplete'] |= incomplete
    s['observations41'] = dict(flash_chat=markers, flash_index=indexes, legacy_missing_marker=not any(markers))
    s['exclude_timing41'] = bool(s['exclude_timing40'] or bad or s['incomplete'])
    if s['exclude_timing41']:
        for q in s['requests']:
            q['chat_draft_observed'] = False
    return s


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    parser.add_argument('--expect-flash', action='store_true',
                        help='Reject a log without the Test41 Flash Auto-MTP marker')
    args = parser.parse_args()
    try:
        with args.log.open(encoding='utf-8', errors='replace') as f:
            report = analyze(f, expect_flash=args.expect_flash)
        print(json.dumps(report, indent=2, allow_nan=False))
        if report['exclude_timing41']:
            raise SystemExit(2)
    except (OSError, ValueError):
        raise SystemExit('Unreadable or invalid log')
