"""Local aggregate audit of Test61 agent and original Rulith field controls.

Pass agent, original Flash, original Muse, Test61 Flash, previous Test61 Nano.
Outputs numeric aggregates only. The originals have no Q4R telemetry.
"""
import contextlib
import io
import re
import sys
from collections import Counter
from pathlib import Path

import field

ORIGINAL = 'b11973-04b4b8072'


def read(path):
    return Path(path).read_text(encoding="utf-8", errors="replace")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def stamp(line):
    m, s, ms, us = map(int, line.split()[0].split('.'))
    return (60 * m + s) * 1000000 + 1000 * ms + us


def audit(data):
    with contextlib.redirect_stdout(io.StringIO()):
        return field.audit(data.splitlines())


def timing_original(data, arch, path, count, aborted):
    require('build ' + ORIGINAL in data and 'Q4R_REQUEST' not in data, 'build')
    require(re.search(r'general.architecture\s+str\s+= (\S+)', data)[1] == arch, 'model')
    kinds = re.findall(r"adding speculative implementation '([^']+)'", data)
    require(kinds == [path], 'speculative strategy')
    for key, wanted in [('n_ctx', 262144), ('n_seq_max', 1), ('n_batch', 2048), ('n_ubatch', 2048)]:
        require(int(re.search(r'\b' + key + r'\s+=\s*(\d+)', data)[1]) == wanted, key)
    for s in ('top_k = 20,', 'top_p = 0.950,', 'min_p = 0.000,', 'temp = 0.600', 'presence_penalty = 1.500'):
        require(data.count(s) == count + aborted, 'sampler')
    require(data.count('cancel task, id_task') == aborted, 'cancellation')
    require(data.count('stop processing: n_tokens') == count + aborted, 'end count')
    seen = re.findall(r'task\s+(\d+) \|\s+(prompt )?eval time =\s*([\d.]+) ms /\s*(\d+) tokens', data)
    require(len(seen) == 2 * count, 'timing count')
    rows = []
    for (p, pp, p_ms, fresh), (g, tg, g_ms, gen) in zip(seen[::2], seen[1::2]):
        require(p == g and pp and not tg, 'request pairing')
        rows.append(dict(pp=int(fresh), pp_ms=float(p_ms), gen=int(gen), gen_ms=float(g_ms)))
    print(arch, 'completed', rows, 'cancelled', aborted)
    print('weighted TG', round(1000 * sum(r['gen']-1 for r in rows)/sum(r['gen_ms'] for r in rows), 3))
    return rows


def cycles(name, rows):
    def total(k):
        return sum(r[k] for r in rows)
    rounds, tokens = total('verifies'), total('gen') - len(rows)
    require(rounds + total('accepted') == tokens and total('drafted') == rounds * 3, 'cycle identity')
    yield_per_cycle = tokens / rounds
    print(name, len(rows), 'pp fresh/s/rate', total('pp'), round(total('pp_ms')/1000, 3),
          round(1000*total('pp')/total('pp_ms'), 3), 'gen/s/rate', total('gen'),
          round(total('gen_ms')/1000, 3), round(1000*tokens/total('gen_ms'), 3),
          'rounds', rounds, 'yield', round(yield_per_cycle, 4), 'ms/round', round(total('gen_ms')/rounds, 3),
          'ms allowed at 50/70', [round(1000 * yield_per_cycle / rate, 3) for rate in (50, 70)],
          'upper rate at unchanged ms and perfect 3/3', round(4000 * rounds/total('gen_ms'), 3))


def pending_errors(calls, grouped):
    # Synthetic budget-count shape only. A single assistant message per
    # waiting call before #24800, one combined message for nonempty tails after.
    return sum((int(n > 0) if grouped else n) >= 2 for n in range(calls))


def nano_shape(data, rows, begin):
    hits = re.findall(r'Q4R_ROUND36 source=mtp .*? hit=([\d,]+)', data)
    require(len(hits) == len(rows), 'round records')
    suffix = rows[begin:]
    rounds = sum(r['verifies'] for r in suffix)
    total_ms = sum(r['gen_ms'] for r in suffix)
    pos = [sum(column) for column in zip(*(map(int, s.split(',')) for s in hits[begin:]))]
    require(sum(pos) == sum(r['accepted'] for r in suffix), 'position sum')
    print('positions', pos, 'break-even ms/round under unchanged hits',
          [round((rounds + sum(pos[:i])) * total_ms / rounds / (rounds + sum(pos)), 3)
           for i in (1, 2, 3)])
    for size in (4, 2048):
        samples = [dict(re.findall(r'(\w+)=(\d+)', line)) for line in data.splitlines()
                   if f'Q4R_NANO34 on=1 draft=0 rows={size} ' in line]
        require(samples and all(int(s['fused']) == 0 for s in samples), 'unexpected graph')
        if size == 4:
            require(all(s['compact'] == '8' and s['mask'] == '0' for s in samples), 'compact')
        else:
            require(all(s['mask'] == s['idx'] and s['compact'] == '0' for s in samples), 'masked')
        print('graph rows', size, 'samples', len(samples), 'max score MiB',
              max(int(s['score_max_bytes']) for s in samples)/2**20)


def roles(data, rows, label):
    groups = list(re.finditer(r'Q4R_TOOL61 seq=(\d+) [^\n]*?released=(\d+) result=(\w+)', data))
    require(len(groups) == len(rows), 'tool sequence')
    totals = Counter()
    pattern = []
    for idx, group in enumerate(groups):
        require(int(group[1]) == idx + 1 and group[3] in ('validated', 'text'), 'tool end')
        n = int(group[2])
        between = data[group.end():groups[idx+1].start() if idx+1 < len(groups) else len(data)]
        rejected = between.count('reason=consecutive_assistant')
        require(rejected == between.count('"code":400') == between.count('Cannot have 2 or more assistant'), '400 pair')
        require(rejected == pending_errors(n, False) == max(n-2, 0), 'old cost-count fingerprint')
        require(pending_errors(n, True) == 0, 'new cost-count model')
        totals[n, rejected] += 1
        pattern.append(n)
    require(data.count('"code":400') == sum(k[1]*v for k,v in totals.items()), 'unassigned 400')
    print(label, 'calls', sum(pattern), 'counts', pattern, 'groups by (calls,400)', sorted(totals.items()),
          'observed rejects', data.count('"code":400'), 'synthetic grouped rejects', 0)
    return pattern


def flash_images(data):
    # Same visible start/end markers on both builds, not Q4R-only counters.
    markers, delay, decoded = [], [], []
    start = None
    for line in data.split('prompt eval time =', 1)[0].splitlines():
        if 'encoding mtmd batch from idx' in line:
            require(start is None, 'duplicate encode')
            start = stamp(line)
            index = int(re.search(r'idx = (\d+)', line)[1])
        if 'decoding image batch 1/1' in line:
            require(start is not None, 'decode without start')
            middle = stamp(line)
            markers.append((index, int(re.search(r'n_tokens_batch = (\d+)', line)[1])))
        if 'image decoded (batch 1/1)' in line:
            require(start is not None and start < middle < stamp(line), 'image sequence')
            delay.append(middle - start)
            decoded.append(stamp(line) - middle)
            start = None
    require(len(markers) == len(delay) == 9 and start is None, 'image count')
    print('Flash marks', markers, 'start-to-batch/batch-to-end/all s',
          [round(t/1e6, 4) for t in (sum(delay), sum(decoded), sum(delay+decoded))])
    return markers, sum(delay+decoded)/1e6


def agent_images(data, rows):
    groups, stats = [], Counter()
    for part in data.split('Q4R_REQUEST ')[:-1]:
        fields = re.findall(r'Q4R_IMAGE57 phase=(encode|decode) (?:chunks|rows)=(\d+) [^\n]*?us=(\d+) status=0', part)
        require(len(fields) == part.count('Q4R_IMAGE57') and
                [k for k,_,_ in fields] == ['encode','decode'] * (len(fields)//2), 'image pairs')
        groups.append(len(fields)//2)
        for k, size, us in fields:
            stats[k] += int(us)
            if k == 'decode':
                stats['rows'] += int(size)
    require(len(groups) == len(rows), 'image groups')
    print('agent images', groups, dict(stats))
    cycles('image increments', [r for r,g in zip(rows, groups) if g])
    cycles('no new image', [r for r,g in zip(rows, groups) if not g])


def mtp_waits(earlier):
    # Between the first and second completed requests, after the cancellation.
    part = earlier.split('Q4R_REQUEST ')[1]
    points = [tuple(map(float, s)) for s in re.findall(
        r'MTP_PROC n=(\d+) batch_add=[\d.]+ get_h=([\d.]+) shift=[\d.]+ dft_decode=([\d.]+)', part)]
    require([p[0] for p in points] == [2048]*60 + [1391], 'MTP coverage')
    for lo,hi in [(0,15),(15,30),(30,45),(45,60),(60,61),(0,61)]:
        print('MTP group', lo+1, hi, 'rows, get_h ms, dft_decode ms',
              [round(sum(column),1) for column in zip(*points[lo:hi])])


def main(agent, original, muse, flash, earlier):
    rows = audit(agent)
    old = audit(earlier)
    flash_rows = audit(flash)
    require((len(rows), len(old), len(flash_rows)) == (22, 4, 10), 'field cohort')
    require(rows[0]['cached'] == 0 and all(p['ctx'] == r['cached'] for p,r in zip(rows,rows[1:])), 'prefixes')
    require(agent.count('prompt continues it') == 21, 'prefix count')
    for data in (agent, earlier):
        require(data.count('Q4R_NANO61 switches') == 1 and
                data.count('qscale_set=0 slots_set=1 sampled_slots_set=1') == 1 and
                data.count('Q4R_NANO61 admission active=0') == 1, 'admission')
    require(agent.count('Q4R_REPEAT58') == 0 and agent.count('cancel task, id_task') == 0, 'abort or repeat')
    require(sum(r['pp']+r['gen']-1 for r in rows) == rows[-1]['ctx'], 'residency')
    calls = roles(agent, rows, 'agent')
    prior_calls = roles(earlier, old, 'previous')
    require(len([n for n in calls if n]) == 21 and sum(calls) == 54 and
            prior_calls == [0,1,3,0], 'tool cohort')
    cycles('all', rows)
    for lo,hi in ((0,5),(5,13),(13,22)):
        cycles('turns %d-%d' % (lo+1,hi), rows[lo:hi])
    cycles('prior, 126-143k input', old[1:])
    cycles('prior, 220k input', old[:1])
    agent_images(agent, rows)
    print('per turn: seq, final context, fresh, PP seconds, gen, TG/s, calls')
    for i, (r, n) in enumerate(zip(rows,calls)):
        print(i+1, r['ctx'], r['pp'], round(r['pp_ms']/1000,3), r['gen'], round(1000*(r['gen']-1)/r['gen_ms'],2), n)
    nano_shape(agent, rows, 0)
    nano_shape(earlier, old, 1)
    mtp_waits(earlier)
    controls = timing_original(original, 'qwen4exp', 'ngram-mod', 2, 1)
    timing_original(muse, 'muse-glimmer', 'draft-dflash', 1, 0)
    a, sa = flash_images(original)
    b, sb = flash_images(flash)
    require(a == b and controls[0]['pp'] == flash_rows[0]['pp'] == 126247, 'Flash geometry')
    print('PP outside image marks s', round(controls[0]['pp_ms']/1000-sa, 4),
          round(flash_rows[0]['pp_ms']/1000-sb, 4))


if __name__ == '__main__':
    if len(sys.argv) != 6:
        sys.exit('Expected five local logs in documented order')
    main(*(read(path) for path in sys.argv[1:]))
