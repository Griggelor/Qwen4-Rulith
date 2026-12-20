"""Summarize clean sessions of one model. Ratios of totals, not averages of rates."""
from pathlib import Path
import json
import sys
from evidence42 import analyze
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'analysis41'))
from windows41 import summary, widths


def economics(rows):
    out = {}
    for source, bins in widths(rows).items():
        if not bins:
            continue
        def rate(b):
            return 1e6*(b['rounds']+b['kept'])/b['through_us']
        for d, b in bins.items():
            b['acceptance_pct'] = round(100*b['kept']/b['offered'], 4)
            alternatives = [i for i in bins if i < d]
            if alternatives:
                short = max(alternatives, key=lambda i: rate(bins[i]))
                unit = b['through_us']/1e6/b['rounds']
                ref = rate(bins[short])*unit
                b.update(shorter=short, break_even_pct=round(100*(ref-1)/d, 4),
                         plus_3pct=round(100*(1.03*ref-1)/d, 4),
                         tps_if_30pct=round((1+0.30*d)/unit, 4))
        out[source] = bins
    return out


def session(lines):
    observed = analyze(lines)
    if observed['exclude_timing42']:
        raise ValueError('excluded run')
    rows = observed['requests']
    out = dict(total=summary(rows), host=observed['observations42'])
    # Older Flash logs lack per-source bins. Keep session times only.
    if all(r.get('rounds') and r['accounting'] == 'balanced' for r in rows):
        out['by_reply'] = [economics([r]) for r in rows]
        out['sources'] = economics(rows)
    return out, rows


def combine(streams):
    sessions = []
    rows = []
    for lines in streams:
        info, requests = session(lines)
        sessions.append(info)
        rows.extend(requests)
    result = dict(total=summary(rows), sessions=sessions)
    if all('sources' in s for s in sessions):
        result['sources'] = economics(rows)
    return result


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit('Pass logs of one model family')
    try:
        from contextlib import ExitStack
        with ExitStack() as stack:
            result = combine(stack.enter_context(Path(p).open(encoding='utf-8', errors='replace'))
                             for p in sys.argv[1:])
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, KeyError, TypeError, ValueError, ZeroDivisionError):
        raise SystemExit('Invalid or diagnostic session')
