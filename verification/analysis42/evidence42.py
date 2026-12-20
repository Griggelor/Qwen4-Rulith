"""Validate numeric Test42 copy evidence for one single-slot server log."""
import argparse
import importlib.util
import json
from pathlib import Path
import re

path = Path(__file__).resolve().parents[1] / 'analysis41/evidence41.py'
spec = importlib.util.spec_from_file_location('legacy41', path)
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
hip_spec = importlib.util.spec_from_file_location('hip42', Path(__file__).with_name('hip42.py'))
hip = importlib.util.module_from_spec(hip_spec)
hip_spec.loader.exec_module(hip)
TAG = re.compile(r'\bQ4R_(COPY42|TOTAL36|REQUEST|AUTO35)\b')
PAIR = base.PAIR
KEYS = set('schema active cap long_hits chain_hits wide wide_draft wide_keep reach hit'.split())


def parse_copy(tail):
    pairs = PAIR.findall(tail)
    raw = dict(pairs)
    if len(raw) != len(pairs) or set(raw) != KEYS:
        raise ValueError('copy fields')
    nums = KEYS - {'reach', 'hit'}
    if any(not re.fullmatch(r'[0-9]{1,18}', raw[k]) for k in nums):
        raise ValueError('copy number')
    for key in ('reach', 'hit'):
        if not re.fullmatch(r'[0-9]{1,18}(?:,[0-9]{1,18}){3}', raw[key]):
            raise ValueError('copy positions')
    out = {k: int(raw[k]) for k in nums}
    out.update({k: list(map(int, raw[k].split(','))) for k in ('reach', 'hit')})
    if out['schema'] != 1 or out['active'] != 1 or out['cap'] > 7:
        raise ValueError('copy bounds')
    return out


def validate(copy, q):
    def require(ok):
        if not ok:
            raise ValueError('copy accounting')
    lookup = [r for r in q['rounds'] if r['source'] == 'lookup']
    for row in q['rounds']:
        if row['source'] in ('lookup', 'lexicon', 'phrase'):
            limit = (copy['cap'] if copy and row['source'] == 'lookup' else
                     2 if row['source'] == 'phrase' else 3)
            require(1 <= row['width'] <= limit)
    if not copy:
        return
    gate = q['gate']
    muse_chat = any((event.get('chat') or {}).get('enabled') == 1 for event in q.get('events39', []))
    require((gate is not None and gate['lookup'] == 1 and gate['rate'] in (0, 1)) or
            (gate is None and muse_chat))
    require(q['totals'] is not None and q['lookup'] is not None)
    require(q['accounting'] in ('balanced', 'replay'))
    wide = [r for r in lookup if 4 <= r['width'] <= 7]
    for key, source in (('wide', 'rounds'), ('wide_draft', 'offered'), ('wide_keep', 'kept')):
        require(copy[key] == sum(r[source] for r in wide))
    reach, hit = copy['reach'], copy['hit']
    require(reach[0] == sum(r['hit'][2] for r in wide))
    require(copy['wide_keep'] == sum(sum(r['hit']) for r in wide) + sum(hit))
    previous_hit = None
    for i, (reached, accepted) in enumerate(zip(reach, hit)):
        pos = i + 4
        capacity = sum(r['rounds'] for r in wide if r['width'] >= pos)
        require(accepted <= reached <= capacity)
        if previous_hit is not None:
            ended = sum(r['rounds'] for r in wide if r['width'] == pos - 1)
            require(max(0, previous_hit - ended) <= reached <= previous_hit)
        previous_hit = accepted


def analyze(lines, *, expect_copy=False, expect_flash=False):
    markers, copy_requests = [], []
    host = hip.Host()
    pending = None
    after_total = False
    bad = 0
    configured = initialized = None

    def stream():
        nonlocal pending, after_total, bad, configured, initialized
        for line in lines:
            try:
                host.observe(line)
            except ValueError:
                bad += 1
            m = TAG.search(line)
            if m:
                tag, tail = m[1], line[m.end():]
                try:
                    if tag == 'AUTO35' and 'stage=admission' in tail:
                        raw = dict(PAIR.findall(tail))
                        configured = int(raw['requested'])
                        initialized = int(raw['initialized'])
                    elif tag == 'TOTAL36':
                        if after_total:
                            raise ValueError('duplicate totals')
                        after_total = True
                    elif tag == 'COPY42':
                        if pending is not None or not after_total:
                            raise ValueError('copy marker order')
                        pending = parse_copy(tail)
                    elif tag == 'REQUEST':
                        markers.append(pending)
                        # Only the explicitly admitted Test42 request may relax
                        # Test41's Flash checks. Validation below remains decisive.
                        copy_requests.append(bool(pending))
                        pending = None
                        after_total = False
                except (KeyError, ValueError):
                    bad += 1
            yield line

    result = base.analyze(stream(), expect_flash=expect_flash, copy_requests=copy_requests)
    incomplete = pending is not None or after_total
    if len(markers) != len(result['requests']):
        bad += 1
    if expect_copy and not any(markers):
        incomplete = True
    for q, marker in zip(result['requests'], markers):
        try:
            muse_chat = any((event.get('chat') or {}).get('enabled') == 1 for event in q.get('events39', []))
            if expect_copy and ((q['gate'] and q['gate']['lookup']) or muse_chat) and not marker:
                incomplete = True
            validate(marker, q)
            if marker and configured is not None and initialized is not None and marker['cap'] > min(configured, initialized):
                raise ValueError('copy cap exceeds configured capacity')
            if marker and q['gate'] and q['gate']['rate'] == 0:
                if configured is None or initialized is None or min(configured, initialized) < 4:
                    raise ValueError('wide admission missing')
        except (KeyError, TypeError, ValueError):
            bad += 1
    result['malformed'] += bad
    result['incomplete'] |= incomplete
    result['observations42'] = dict(copy=markers, legacy_missing_marker=not any(markers), **host.report())
    result['exclude_timing42'] = bool(result['exclude_timing41'] or bad or result['incomplete'] or host.diagnostic)
    if result['exclude_timing42']:
        for q in result['requests']:
            q['chat_draft_observed'] = False
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    parser.add_argument('--expect-copy', action='store_true')
    parser.add_argument('--expect-flash', action='store_true')
    args = parser.parse_args()
    try:
        with args.log.open(encoding='utf-8', errors='replace') as f:
            report = analyze(f, expect_copy=args.expect_copy, expect_flash=args.expect_flash)
        print(json.dumps(report, indent=2, allow_nan=False))
        if report['exclude_timing42']:
            raise SystemExit(2)
    except (OSError, ValueError):
        raise SystemExit('Unreadable or invalid log')


if __name__ == '__main__':
    main()
