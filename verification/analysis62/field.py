"""Recompute the Test61 single-slot field report locally. Print counters only."""
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys

BUILD = 'fc32449e89b571897d2ba8a929ae02c1f3b5efa9'
FAMILIES = {'nemochonk':'Nano', 'qwen4exp':'Flash', 'muse-glimmer':'Muse'}
PROGRESS = re.compile(r'prompt processing, n_tokens =\s*(\d+),.*?t =\s*([\d.]+) s')
COLUMNS = 'ctx cached pp gen drafted accepted verifies restores clone_kept clone_skipped'


def check(ok):
    if not ok:
        raise ValueError('Inconsistent counters or unexpected log format')


def numbers(d, keys):
    return {k:int(d[k]) for k in keys.split()}


def totals(label, rows):
    if not rows:
        return
    def add(key):
        return sum(r[key] for r in rows)
    pp = add('pp_ms') / 1000
    tg = add('gen_ms') / 1000
    print(label, len(rows), 'pp', add('pp'), round(pp, 3), round(add('pp')/pp, 2),
          'gen', add('gen'), round(tg, 3), round((add('gen')-len(rows))/tg, 2),
          'accept', add('accepted'), add('drafted'), 'verify', add('verifies'),
          'clone kept/skipped', add('clone_kept'), add('clone_skipped'),
          'seconds', round(tg+pp, 3))


def audit(lines):
    family = None
    starts = engines = cancelled = rejects = repeats = sampler = penalty = 0
    rows, tools, points = [], [], []
    routes, widths, positions = (defaultdict(Counter) for _ in range(3))
    sums, media, nano = Counter(), Counter(), Counter()
    windows, graphs, wide, full = Counter(), Counter(), Counter(), Counter()
    current = None
    for line in lines:
        if family is None and 'general.architecture' in line:
            family = FAMILIES.get(line.split()[-1])
            check(family)
        if 'top_k = ' in line and 'temp = ' in line:
            check(all(item in line for item in ('top_k = 20,', 'top_p = 0.950,', 'min_p = 0.000,', 'temp = 0.600')))
            sampler += 1
        if 'presence_penalty = ' in line:
            check('presence_penalty = 1.500' in line)
            penalty += 1
        progress = PROGRESS.search(line)
        if progress:
            points.append((int(progress[1]), float(progress[2])))
        m = re.search(r'\bQ4R_(\w+) (.*)', line)
        if not m:
            continue
        tag, body = m.groups()
        d = dict(re.findall(r'(\w+)=([^\s]+)', body))
        def v(key):
            return int(d[key])
        if tag == 'TEST61' and 'build' in d:
            check(d['build'] == BUILD and v('enabled') == 1)
            starts += 1
        elif tag == 'ENGINE55':
            engines += 1
            check(v('slots') == 1 and v('batch') == v('ubatch') == 2048)
        elif tag == 'TEST60' and d.get('reason') == 'consecutive_assistant':
            rejects += 1
            print('rejected role sequence after', len(rows))
        elif tag == 'REPEAT58':
            repeats += 1
        elif tag == 'SERVER_WINDOW':
            # Only full prefill-only passes. Includes work before cancellations.
            if v('rows') == 2048 * v('passes') and v('draft_us') == 0 and v('gap_us') < 50000:
                full['n'] += 1
                full.update(numbers(d, 'rows wall_us decode_us catchup_us gap_us'))
            # Partial view of decode. Timing fields may overlap or include
            # queued work, so never add them up as separate GPU durations.
            if (v('rows') <= 512 and v('draft_us') > 0 and v('gap_us') < 50000
                    and 2950000 <= v('wall_us') <= 3300000):
                windows['n'] += 1
                windows.update(numbers(d, 'wall_us draft_us decode_us catchup_us sample_us gap_us'))
        elif tag == 'NANO34' and v('rows') == 2048 and not v('draft'):
            graphs[v('idx'), v('mask'), v('fa'), v('compact'), v('fused'), v('cpu')] += 1
        elif tag == 'NANO61':
            keys = ('active test60 embedded pure owner dual synthetic slots gpu bounds profile controls overrides'
                    if body.startswith('admission ') else 'qscale_set slots_set sampled_slots_set')
            print('admission/switches', numbers(d, keys))
        elif tag == 'VISION57':
            media.update(numbers(d, 'pure_mtp parked reused'))
        elif tag == 'IMAGE57':
            check(v('status') == 0 and d['phase'] in ('encode','decode'))
            media[d['phase']] += v('us')
            if d['phase'] == 'decode':
                media['images'] += 1
                media['rows'] += v('rows')
        elif tag == 'ROUND36' and family == 'Nano':
            check(d['source'] == 'mtp' and v('width') == 3)
            r = numbers(d, 'rounds offered kept')
            hits = list(map(int, d['hit'].split(',')))
            check(len(hits) == 3 and sum(hits) == v('kept'))
            for i, hit in enumerate(hits, 1):
                r['hit'+str(i)] = hit
            nano.update(r)
        elif tag == 'ROUTE45':
            values = numbers(d, 'rounds offered kept emitted us')
            source = v('source')
            check(0 <= source <= 8)
            if source >= 3:
                source = 3  # combine the different copy sources
                if v('requested') == 7:
                    wide.update(values)
            routes[source].update(values)
            widths[(source, v('requested'))].update(values)
            sums.update(values)
        elif tag == 'POSITION55':
            positions[min(3,v('source')), v('position')].update(numbers(d,'offered kept'))
        elif tag == 'REQUEST':
            check(current is None)
            current = numbers(d, COLUMNS)
            current.update({k:float(d[k]) for k in ('pp_ms','gen_ms')})
            check(v('cached')+v('pp')+v('gen')-1 == v('ctx'))
            check(v('clone_kept') + v('clone_skipped') == v('verifies'))
            check(0 <= v('accepted') <= v('drafted') and current['pp_ms'] > 0 and current['gen_ms'] > 0)
            if family == 'Nano':
                check(v('gen')-1 == v('verifies') + v('accepted'))
        elif tag == 'END55':
            if v('cancelled'):
                check(current is None and v('gen') == 0)
                cancelled += 1
                points.clear()
                media.clear()
                continue
            check(current and all(current[k] == v(k) for k in ('gen','drafted','accepted','verifies','restores')))
            check(v('stream_through') == v('gen') and v('restores') == v('replay') == 0 and v('stop') == 1)
            if family != 'Nano':
                check((sums['offered'],sums['kept'],sums['emitted']) == (v('drafted'),v('accepted'),v('gen')-1))
                check(sums['rounds'] == v('gen')-1-v('accepted'))
                sums.clear()
            if family == 'Flash':
                check(media['pure_mtp'] == media['parked'] == 1)
                if rows:
                    check(rows[-1]['ctx'] == current['cached'] and media['reused'] == 1)
            rows.append(current)
            print(family, len(rows), 'cached', current['cached'], 'media', dict(media))
            if wide:
                print('copy width 7', dict(wide))
                wide.clear()
            totals('request', [current])
            if len(points) > 5:
                # Interior intervals only. Counters are rounded and include queued work.
                anchors = [points[len(points)*i//4] for i in range(4)] + [points[-1]]
                print('fresh positions, cumulative seconds', anchors, 'interval rates',
                      [round((b[0]-a[0])/(b[1]-a[1]),1) for a,b in zip(anchors, anchors[1:])])
            points.clear()
            media.clear()
            current = None
        elif tag == 'TOOL61':
            tools.append(numbers(d, 'seq offered grammar marker raw_valid parsed released'))
            check(d['result'] in ('text','validated'))
            check(v('raw_valid') == v('parsed') == v('released'))
            check((d['result'] == 'validated') == (v('released') > 0))
    check(starts == engines == 1 and rows and current is None and sampler == penalty == len(rows) + cancelled)
    check(not sums and not media and not points)
    print(family, 'cancelled', cancelled, 'role rejects', rejects, 'repeat events', repeats)
    totals(family, rows)
    totals('following', rows[1:])
    print('full windows', dict(full))
    print('sampled windows', dict(windows))
    if graphs:
        print('prefill nodes (index, mask, fa, compact, fused, cpu)', dict(graphs))
    if family == 'Nano':
        check(len(tools) == len(rows) and nano['rounds'] == sum(r['verifies'] for r in rows))
        check(nano['offered'] == sum(r['drafted'] for r in rows) and nano['kept'] == sum(r['accepted'] for r in rows))
        print('mtp',dict(nano),'tool counters', tools)
    else:
        for src,counts in routes.items():
            for key in ('offered','kept'):
                check(counts[key] == sum(c[key] for (owner,_),c in positions.items() if owner == src))
    for label, group in [('routes',routes),('width',widths),('positions',positions)]:
        for key,d in sorted(group.items()):
            print(label,key,dict(d),round(1e6*d['emitted']/d['us'],2) if d['us'] else '')
    return rows


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit('Pass one or more complete Test61 field logs.')
    all_rows = []
    for path in sys.argv[1:]:
        with Path(path).open(encoding='utf-8',errors='replace') as stream:
            all_rows.extend(audit(stream))
    totals('series',all_rows)
