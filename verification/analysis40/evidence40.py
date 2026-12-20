"""Sanitize one single-slot server log. Preserve Test39 speed denominators."""
import importlib.util
import json
from pathlib import Path
import re
import sys

path = Path(__file__).resolve().parents[1] / 'analysis39/evidence39.py'
spec = importlib.util.spec_from_file_location('legacy39', path)
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
TAG = re.compile(r'\bQ4R_(CONTEXT40|PREFILL40|PREFIX40|MUSE40_PLAN|MUSE40_G5_LAUNCH|MUSE40_PAIR_LAUNCH|MUSE40_DOWN_LAUNCH|N5_ROUTE_CANDIDATE|N5_ROUTE_REUSE|N5_DISPATCH|N5B_GROUPED|GDP40|TLAR40|REQUEST)\b')
FIELD = re.compile(r'(?:^|\s)([A-Za-z_][A-Za-z0-9_]*)=([^\s]+)')
SHAPE = (512, 1024, 2048)
TILES = (64, 96, 128)


def require(ok):
    if not ok:
        raise ValueError('inconsistent observation')


def analyze(lines, *, tlar_models=('muse', 'nano')):
    config, prefixes, launches, shadows, plans = [], [], [], [], []
    bad = requests = 0
    trace = False
    current = None
    def stream():
        nonlocal bad, requests, trace, current
        for line in lines:
            m = TAG.search(line)
            if not m:
                yield line
                continue
            tag = m[1]
            pairs = FIELD.findall(line[m.end():])
            values = dict(pairs)
            def numbers(keys):
                out = {}
                for key in keys.split():
                    s = values[key]
                    require(re.fullmatch(r'[0-9]{1,18}', s) or (key == 'common' and s == '-1'))
                    out[key] = int(s)
                return out
            def symbol(key, allowed):
                require(values[key] in allowed)
                return values[key]
            def model():
                return symbol('model', ('muse', 'nano'))
            try:
                require(len(values) == len(pairs))
                if tag == 'REQUEST':
                    requests += 1
                elif tag == 'CONTEXT40':
                    x = numbers('prefix')
                    require(x['prefix'] <= 1)
                    config.append(dict(model=model(), **x))
                elif tag == 'PREFILL40':
                    x = numbers('muse nano pair store g5_up g5_down n5 gdp trace')
                    require(max(x.values()) <= 1 and x['muse'] + x['nano'] == 1)
                    trace |= bool(x['trace'])
                    config.append(x)
                elif tag == 'PREFIX40':
                    x = numbers('enabled text resident input common reused scan_us')
                    require(max(x['enabled'], x['text']) <= 1 and x['reused'] <= x['input'])
                    require(x['common'] <= min(x['input'], x['resident']))
                    # Cache shifts can move chunks beyond the initial common prefix.
                    prefixes.append(x)
                elif tag == 'MUSE40_PLAN':
                    x = numbers('rows prior requested chosen accepted eligible_count applied_count')
                    require(x['rows'] in SHAPE and x['requested'] in TILES and x['accepted'] <= 1)
                    require(x['chosen'] == (x['requested'] if x['accepted'] else x['prior']))
                    plans.append(dict(direction=symbol('direction', ('up', 'down')), **x))
                elif tag.startswith('MUSE40_'):
                    x = numbers('rows launches' if tag == 'MUSE40_DOWN_LAUNCH' else 'rows tile launches')
                    require(x['rows'] in SHAPE and x['launches'] and x.get('tile',8) in range(8, 129, 8))
                    if tag == 'MUSE40_G5_LAUNCH':
                        require(x['tile'] in TILES)
                        x['direction'] = symbol('direction', ('up', 'down'))
                    launches.append(dict(kind=tag, **x))
                elif tag in ('N5_DISPATCH', 'N5B_GROUPED'):
                    trace = True
                    x = numbers('J tokens K M')
                    require(dict(zip(SHAPE, (16, 48, 64))).get(x['tokens']) == x['J'])
                    require((x['K'], x['M']) in ((768, 4096), (4096, 768)))
                    if tag == 'N5B_GROUPED':
                        require(x['K'] == 4096 and values['launch'] == '1')
                    else:
                        x['layout'] = symbol('layout', ('compact', 'rect'))
                    launches.append(dict(kind=tag, **x))
                elif tag == 'N5_ROUTE_CANDIDATE':
                    trace = True
                    x = numbers('index tokens same_ids')
                    require(x['same_ids'] <= 1 and re.fullmatch(r'[0-9]{1,4}(,[0-9]{1,4}){5}',values['ops']))
                    x['ops'] = list(map(int,values['ops'].split(',')))
                    launches.append(dict(kind=tag, **x))
                elif tag == 'N5_ROUTE_REUSE':
                    trace = True
                    x = numbers('launch tokens experts picks packed')
                    require(x['tokens'] in SHAPE and x['packed'] <= 1 and x['launch'] == 1)
                    require(x['experts'] == 512 and x['picks'] == 10)
                    launches.append(dict(kind=tag, **x))
                elif tag == 'GDP40':
                    x = numbers('tokens heads')
                    require(x['tokens'] >= 96 and x['tokens'] % 3 == 0 and x['heads'] > 0)
                    require(('executed' in values) != ('dispatch' in values))
                    device = 'executed' in values
                    require(values['executed' if device else 'dispatch'] == '1')
                    trace |= device
                    launches.append(dict(kind=tag, device=device, **x))
                elif tag == 'TLAR40':
                    if 'model' in values:
                        require(current is None)
                        current = dict(model=symbol('model', tlar_models), variants=[], **numbers('searches collisions search_us ingest_us'))
                    else:
                        x = numbers('variant offered first false_first prefix complete incomplete target draft text replay')
                        require(current is not None and x['variant'] == len(current['variants']))
                        require(x['offered'] == x['complete'] + x['incomplete'] <= current['searches'])
                        require(x['complete'] <= x['first'] + x['false_first'] <= x['offered'])
                        require(x['first'] <= x['prefix'] <= 3 * x['first'])
                        require(x['first'] == sum(x[k] for k in ('target', 'draft', 'text', 'replay')))
                        current['variants'].append(x)
                        if len(current['variants']) == 4:
                            shadows.append(current)
                            current = None
            except (KeyError, ValueError):
                bad += 1
            yield line
    s = old.analyze(stream())
    s['malformed'] += bad
    s['incomplete'] |= current is not None
    s['observations40'] = dict(config=config, prefixes=prefixes, plans=plans,
                               launch_samples=launches, shadows=shadows, diagnostic_trace=trace)
    s['exclude_timing40'] = bool(s['exclude_timing39'] or not requests or trace or s['malformed'] or s['incomplete'])
    return s


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Pass one single-slot process log')
    try:
        with Path(sys.argv[1]).open(encoding='utf-8', errors='replace') as f:
            print(json.dumps(analyze(f), indent=2, allow_nan=False))
    except (OSError, ValueError):
        raise SystemExit('Unreadable or invalid log')
