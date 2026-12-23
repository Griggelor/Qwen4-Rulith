"""Privacy-preserving, conservative analysis of R3-style server prefill logs.

Times between cache boundaries are wall intervals, not kernel timings. No prompts,
paths, device identifiers or task IDs are emitted.
"""
import json
import math
import re
import sys

STAMP = re.compile(r'^(\d+)\.(\d{2})\.(\d{3})\.(\d{3})\s')
KV = re.compile(r'\b(\w+)=([^\s]+)')

def stamp(line):
    m = STAMP.match(line)
    if not m:
        return None
    a, b, c, d = map(int, m.groups())
    return ((a * 60 + b) * 1000 + c) * 1000 + d

def data(line):
    return dict(KV.findall(line))

def integer(d, key):
    v = d.get(key, '')
    return int(v) if re.fullmatch(r'[0-9]{1,18}', v) else None

def coverage(blocks, start, end):
    """Half-open intervals; overlaps, out-of-range and gaps are not hidden."""
    if start is None or end is None or start > end:
        return {'status': 'unknown'}
    ordered = sorted((b['start'], b['end']) for b in blocks)
    cursor, gaps, overlap, outside = start, 0, 0, 0
    for a, b in ordered:
        outside += max(0, min(b, start) - a) + max(0, b - max(a, end))
        a, b = max(a, start), min(b, end)
        if a >= b:
            continue
        gaps += max(0, a - cursor)
        overlap += max(0, min(b, cursor) - a)
        cursor = max(cursor, b)
    gaps += max(0, end - cursor)
    return {'status': 'complete' if not (gaps or overlap or outside) else 'incomplete',
            'gap_rows': gaps, 'overlap_rows': overlap, 'outside_rows': outside}

def analyze(lines):
    requests, current = [], None
    for line in lines:
        t = stamp(line)
        m = re.search(r'new prompt,.*task\.n_tokens = (\d+)', line)
        if m:
            current = {'prompt_positions': int(m[1]), 'cached': None, 'blocks': [],
                       'intervals': [], 'image_encodes': [], 'image_decodes': [],
                       'retries': [], 'request': None, '_anchor': None, '_pending': [],
                       '_image': False, '_done': False, '_encode': None}
            requests.append(current)
            continue
        if current is None:
            continue
        r = current
        if 'Q4R_CTX63R3 prompt_entries=' in line:
            d = data(line)
            r['text_entries'] = integer(d, 'text_entries')
            r['media_entries'] = integer(d, 'media_entries')
        if 'Q4R_REQUEST ' in line:
            d = data(line)
            try:
                r['request'] = {'pp': int(d['pp']), 'cached': int(d['cached']),
                                'pp_ms': float(d['pp_ms'])}
                if min(r['request']['cached'], r['request']['pp']) < 0 or not math.isfinite(r['request']['pp_ms']) or r['request']['pp_ms'] <= 0:
                    r['request'] = None
            except (KeyError, ValueError):
                r['request'] = None
            r['_done'] = True
        if r['_done']:
            continue
        m = re.search(r'cached n_tokens = (\d+), memory_seq_rm', line)
        if m and t is not None:
            pos = int(m[1])
            if r['cached'] is None:
                r['cached'] = pos
            close_interval(r, pos, t)
        if 'Q4R_HIDDEN63R3 ' in line:
            d = data(line)
            phase = d.get('phase')
            a, last, rows, ok = (integer(d, k) for k in ('start', 'last', 'rows', 'ok'))
            if phase in ('text', 'image') and None not in (a, last, rows, ok) and rows > 0 and last-a+1 == rows and ok == 1:
                # Exclude decode-generation diagnostics beyond the input.
                if last < r['prompt_positions']:
                    block = {'phase': phase, 'start': a, 'end': last + 1, 'rows': rows}
                    r['blocks'].append(block)
                    r['_pending'].append(block)
                    if phase == 'image':
                        r['_image'] = True
        if 'Q4R_IMAGE57 ' in line:
            d = data(line)
            us, status = integer(d, 'us'), integer(d, 'status')
            if us is not None and status is not None:
                if d.get('phase') == 'encode':
                    event = {'us': us, 'status': status, 'route': 'unknown'}
                    r['image_encodes'].append(event)
                    r['_encode'] = event
                    r['_image'] = True
                elif d.get('phase') == 'decode':
                    r['image_decodes'].append({'us': us, 'status': status, 'rows': integer(d, 'rows')})
                    pos = integer(d, 'pos_end')
                    # Image end is a new timed boundary; the image window is not text PP.
                    if pos is not None and t is not None:
                        close_interval(r, pos, t)
        if 'Q4R_VISION63R4 stage=predecode' in line:
            d = data(line)
            if r['_encode'] is not None and d.get('route') in ('gpu', 'cpu', 'cpu_retry', 'cpu_compare'):
                # A failed GPU predecode followed by retry must remain a GPU encode.
                if r['_encode']['route'] == 'unknown':
                    r['_encode']['route'] = d['route']
        if 'Q4R_VISION63R4 stage=retry' in line:
            d = data(line)
            if integer(d, 'us') is not None:
                r['retries'].append({'us': integer(d, 'us'), 'ok': integer(d, 'ok'), 'sticky': integer(d, 'sticky')})
        if 'Q4R_CARRY63R3 phase=' in line and t is not None:
            d = data(line)
            end = integer(d, 'expected')
            if end is not None and integer(d, 'equal') == 1 and end + 1 == r['prompt_positions']:
                close_interval(r, end + 1, t)
    for r in requests:
        start = r['cached']
        end = r['prompt_positions']
        r['coverage'] = coverage(r['blocks'], start, end)
        rr = r['request']
        r['server_pp_per_s'] = round(rr['pp'] * 1000 / rr['pp_ms'], 3) if rr else None
        r['counter_consistent'] = (rr['cached'] == start and rr['pp'] == end - start) if rr and start is not None else None
        r['ttft_ms'] = None  # Neither request arrival nor first client-visible token is established.
        for k in list(r):
            if k.startswith('_'):
                del r[k]
    return {'schema': 1, 'status': 'observations_only', 'requests': requests}

def close_interval(r, pos, t):
    anchor = r['_anchor']
    if anchor is not None:
        a, at = anchor
        bs = r['_pending']
        exact = coverage(bs, a, pos)
        phase = 'text' if bs and all(b['phase'] == 'text' for b in bs) and not r['_image'] else 'mixed_or_image'
        elapsed = t - at
        if pos > a and elapsed > 0:
            r['intervals'].append({'start': a, 'end': pos, 'rows': pos-a, 'elapsed_ms': elapsed / 1000,
                                   'phase': phase, 'coverage': exact['status'],
                                   'effective_pp_per_s': round((pos-a)*1_000_000/elapsed, 3) if phase == 'text' and exact['status'] == 'complete' else None})
    r['_anchor'] = (pos, t)
    r['_pending'] = []
    r['_image'] = False

def main():
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python r6_prefill.py SERVER_LOG')
    try:
        with open(sys.argv[1], encoding='utf-8-sig', errors='replace') as f:
            print(json.dumps(analyze(f), indent=2, allow_nan=False))
    except (OSError,ValueError,OverflowError):
        raise SystemExit('Cannot read input') from None

if __name__ == '__main__':
    main()
