"""Diagnostic audit of a complete Test71 Fast session, including PP calibration turns.

No raw lines or user content in the output. This deliberately does not relax the
timing exclusions in field68 or the A/B rules in series71. Only single-slot
traces with one emitted step per verification plus the accepted prefix qualify.
"""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'test71'))
from field71 import old, summarize

MARK = re.compile(r'(?<![=\w])Q4R_(TEST63|INPUT64|ROUND63|END68|END55)\s+(.*)')
DIRECT = {'short', 'long', 'consensus'}


def check(condition):
    if not condition:
        raise ValueError('incomplete or inconsistent Fast data')


def audit_one(row, trace):
    """Match independently recorded round events to route/width histograms."""
    n = len(trace)
    check(n > 0 and n == row['verification_rounds'])
    observed = Counter()
    for pos, event in enumerate(trace, 1):
        source, width, kept = (event[k] for k in ('source', 'offered', 'accepted'))
        check(event['round'] == pos and not event['replay'] and event['rows'] == width + 1)
        check(source in (1, 2) and 0 <= kept <= width <= 5 and event['following'] == 1 + kept)
        observed[source, width, kept] += 1
    expected = Counter()
    direct = mixed = offered = accepted = elapsed = 0
    for p in row['phases']:
        w, k, m = p['width'], p['kept'], p['rounds']
        check(m == p['mapped'] == sum(p['bins']) and 1 <= w <= 5)
        check(k == sum(i * count for i, count in enumerate(p['bins'])))
        check(p['us'] == p['pre_us'] + p['target_us'] + p['post_us'])
        for i, count in enumerate(p['bins']):
            if count:
                check(i <= w)
                expected[2 if p['route'] in DIRECT else 1, w, i] += count
        if p['route'] in DIRECT:
            direct += k
        elif p['route'] == 'mixed':
            mixed += k
        offered += m * w
        accepted += k
        elapsed += p['us']
    check(observed == expected and offered == row['draft'] and accepted == row['accepted'])
    check(accepted + n == row['generated'] - 1 and 0 < elapsed <= row['tg_us'])
    check(direct == row['direct_kept'])
    for keys, included in [('direct', DIRECT), ('consensus_subset', {'consensus'})]:
        data = row['dictionary'][keys]
        phases = [p for p in row['phases'] if p['route'] in included]
        check(data['verified'] == sum(p['rounds'] for p in phases))
        check(data['offered'] == sum(p['width'] * p['rounds'] for p in phases))
    m = row['dictionary']['mixed']
    chain = [p for p in row['phases'] if p['route'] == 'mixed']
    check(m['mixed'] == sum(p['rounds'] for p in chain))
    check(m['prefix'] + m['tail'] == sum(p['width'] * p['rounds'] for p in chain))
    check(mixed == row['dictionary']['mixed']['prefix_kept'] + row['mixed_kept'])
    check(row['consensus_kept'] == sum(p['kept'] for p in row['phases'] if p['route'] == 'consensus'))


def group(rows):
    check(rows)
    def total(key):
        return sum(r[key] for r in rows)
    stats = {k: total(k) for k in ('generated', 'draft', 'accepted', 'tg_us',
                                   'direct_kept', 'mixed_kept', 'verification_rounds')}
    steps = stats['generated'] - len(rows)
    phase = Counter()
    routes = defaultdict(Counter)
    for r in rows:
        for p in r['phases']:
            target = routes[p['route'] + '_' + str(p['width'])]
            for k in ('rounds', 'kept', 'us', 'pre_us', 'target_us', 'post_us'):
                target[k] += p[k]
            for i, count in enumerate(p['bins']):
                target['n' + str(i)] += count
            for k in ('pre_us', 'target_us', 'post_us'):
                phase[k] += p[k]
    phase['outside_us'] = stats['tg_us'] - sum(phase.values())
    for item in routes.values():
        item['us_per_step'] = round(item['us'] / (item['rounds'] + item['kept']), 3)
    return dict(stats, replies=len(rows), steps=steps, tps=round(steps * 1e6 / stats['tg_us'], 5),
                dictionary_kept=stats['direct_kept'] + stats['mixed_kept'], phases=phase, routes=routes)


def audit(stream):
    timeline = old.Timeline()
    ids, ends, builds, emitted = [], [], [], []
    individual = defaultdict(list)

    def watch():
        for raw in stream:
            line = old.gpu.ANSI.sub('', raw)
            if 'key=Q4R_GPU62 ' not in line:
                timeline.feed(line)
            m = MARK.search(line)
            if m:
                pairs = re.findall(r'\b(\w+)=(\S+)', m[2])
                data = dict(pairs)
                check(len(data) == len(pairs))
                if m[1] == 'TEST63':
                    if 'build' in data:
                        builds.append(data['build'])
                elif m[1] == 'END55':
                    check(data['stop'] == '1' and data['stream_through'] == data['gen'])
                    emitted.append(int(data['gen']))
                else:
                    req = int(data['req'])
                    if m[1] == 'INPUT64':
                        ids.append(req)
                    elif m[1] == 'END68':
                        ends.append(req)
                    else:
                        keys = 'round source offered accepted following rows replay'.split()
                        individual[req].append({k: int(data[k]) for k in keys})
            yield line

    report = summarize(watch())
    check(report['status'] == 'OBSERVED' and not report['interrupted'] and not report['invalid'])
    v = report['test71']
    cfg = v['config']
    check(cfg['profile'] == 'Fast' and all(cfg[k] for k in ('requested', 'active', 'track')))
    check(v['timing'] == 'observed' and not report['excluded'])
    pin = json.loads((ROOT / 'test71/server.json').read_bytes())['commit']
    check(builds == [pin] and ids == ends and len(ids) == len(set(ids)) and set(ids) == set(individual))
    rows = report['per_request']
    check(len(ids) == len(rows) == len(v['requests']) and emitted == [r['generated'] for r in rows])
    for req, row, detail in zip(ids, rows, v['requests']):
        check((row['processed'], row['cached'], row['generated'], row['tg_us']) ==
              (detail['prompt'], detail['cached'], detail['gen'], detail['verification']['tg_us']))
        check(detail['verification']['complete_mapping'])
        row['phases'] = detail['phases']
        row['has_media'] = detail['media']
        audit_one(row, individual[req])
    groups = {'all': group(rows)}
    for flag, name in enumerate(('text', 'media_history')):
        subset = [r for r in rows if r['has_media'] == flag]
        if subset:
            groups[name] = group(subset)
    check(groups['all']['dictionary_kept'] == report['dictionary']['combined_kept'])
    windows = timeline.report(set(ids))
    return dict(scope='diagnostic_including_calibration', groups=groups,
                calibration_replies=sum(r['group'] == 'tail_calibration' for r in rows),
                gpu=windows['sampled_graphs'], skipped=windows['skips'])


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python session.py TEST71_LOG')
    try:
        with open(sys.argv[1], encoding='utf-8-sig', errors='replace') as f:
            print(json.dumps(audit(f), sort_keys=True, indent=2, allow_nan=False))
    except (OSError, KeyError, ValueError, ArithmeticError, IndexError, TypeError):
        sys.exit('INCOMPATIBLE: check build, profile, stream completion, phase and round coverage.')
