"""Private single-process Nano trace -> aggregate counters. No text, IDs, paths or absolute ticks."""
import json
import re
import sys
from bisect import bisect_right
from collections import Counter, defaultdict

TAG = re.compile(r'(?<![=\w])Q4R_(ADMIT66|DICT66|WIDTH66|PERF66|ROUND36|ROUND63|END64|END55|IMAGE64|SPAN63R6|GRAPH63R6|GPU62)\s+(.*)')
PERF = 'batches rows outputs guard_us nextn_us hidden_us logits_us other_us dense saved_getters no_output'
DICT = 'rows prompt text cuts probes matches short long collisions skipped verified offered kept repairs seed_us search_us'


def check(ok):
    if not ok:
        raise ValueError('incomplete or inconsistent Nano counters')


def uint(s):
    check(re.fullmatch(r'[0-9]{1,20}', s))
    return int(s)


def numbers(d, names):
    return {k: uint(d[k]) for k in names.split()}


def unique(table, key, item):
    check(key not in table)
    table[key] = item


def gpu_groups(spans, graphs, gpu, rounds):
    # A sampled HIP readback inside a unique host window is an observation.
    # It does not show exclusive kernel execution or the cost of a full round.
    spans.sort()
    check(all(a[1] <= b[0] for a, b in zip(spans, spans[1:])))
    starts = [s[0] for s in spans]
    matched = defaultdict(Counter)
    dropped = Counter(unpaired=len(graphs.keys() ^ gpu.keys()))
    for i in sorted(graphs.keys() & gpu.keys()):
        tick, rows = graphs[i]
        n, nodes, invalid, head, span = gpu[i]
        if invalid or n != rows or not 0 <= head <= span or span <= 0:
            dropped['invalid'] += 1
            continue
        pos = bisect_right(starts, tick)-1
        if pos < 0 or not spans[pos][0] < tick < spans[pos][1]:
            dropped['outside_window'] += 1
            continue
        _, _, phase, req, rd, size, status = spans[pos]
        r = rounds.get(req, {}).get(rd)
        if status or not r or phase not in ('target','draft') or size != r['offered'] + (phase == 'target'):
            dropped['other_window'] += 1
            continue
        key = (phase, r['source'], r['offered'], nodes, n)
        matched[key].update(samples=1, head_us=head, span_us=span)
    return dict(discarded=dict(dropped), samples=[
        dict(phase=p, source=s, width=w, nodes=k, first_rows=n, samples=c['samples'],
             mean_head_us=round(c['head_us']/c['samples'], 2),
             mean_graph_us=round(c['span_us']/c['samples'], 2),
             head_percent=round(100*c['head_us']/c['span_us'], 2))
        for (p,s,w,k,n), c in sorted(matched.items())])


def summarize(lines, baseline65=False):
    rounds, ends, totals = defaultdict(dict), {}, {}
    admitted, widths, dictionaries, perf, images = {}, {}, {}, defaultdict(dict), defaultdict(Counter)
    graphs, gpu, spans = {}, {}, []
    timed = defaultdict(Counter)
    startup = pending = None
    for line in lines:
        match = TAG.search(line)
        if not match:
            continue
        tag, body = match.groups()
        items = re.findall(r'\b(\w+)=(\S+)', body)
        d = dict(items)
        check(len(d) == len(items))

        def n(k):
            return uint(d[k])

        if tag == 'ROUND36':
            # Aggregated from pre_decode to verifier decision. Never add nested
            # GPU windows or divide by offered tokens to estimate wall TG.
            src = {'target':0,'mtp':1,'lookup':2}.get(d['source'])
            check(src is not None)
            w = n('width')
            check(w <= (0,3,5)[src] and n('rounds')>0 and n('offered')==w*n('rounds')
                  and n('kept')<=n('offered'))
            timed[src,w].update(numbers(d,'rounds offered kept through_us'))
        elif tag == 'GRAPH63R6':
            unique(graphs, n('sample'), (n('tick_us'), n('first_rows')))
        elif tag == 'GPU62':
            def duration(k):
                check(re.fullmatch(r'\d{1,15}(?:\.\d{1,8})?', d[k]))
                return float(d[k])
            unique(gpu, n('sample'), (n('first_rows'), n('nodes'), n('invalid') or n('limited'),
                                      duration('head_us'), duration('span_us')))
        elif tag == 'SPAN63R6':
            check(d['phase'] in ('target','draft','carry','verify') and n('begin_us') <= n('end_us'))
            spans.append((n('begin_us'),n('end_us'),d['phase'],n('req'),n('round'),n('rows'),n('status')))
        elif tag == 'WIDTH66' and 'req' not in d:
            check(startup is None)
            startup = numbers(d, 'split_q8 auto admitted rollback fixed')
            check(max(n('auto'),n('admitted')) <= n('split_q8') <= 1)
        elif tag == 'END55':
            check(pending is not None and not n('replay') and not n('restores') and not n('cancelled'))
            unique(totals, pending, numbers(d, 'gen drafted accepted verifies'))
            pending = None
        else:
            req = n('req')
            if tag == 'ROUND63':
                r = numbers(d, 'source offered accepted following rows')
                check(not n('replay') and n('accepted') <= n('offered') <= 32 and
                      n('following') == n('accepted')+1 and n('rows') == n('offered')+1 and
                      n('source') <= 2 and (n('source') == 0) == (n('offered') == 0))
                unique(rounds[req], n('round'), r)
            elif tag == 'END64':
                check(pending is None and not n('cancelled') and not n('truncated'))
                unique(ends, req, numbers(d, 'rounds guard_us'))
                pending = req
            elif tag == 'PERF66':
                x = numbers(d, PERF)
                check(d['phase'] in ('pp','tg') and n('batches') > 0 and n('rows') >= n('outputs') and
                      n('guard_us') == sum(n(k) for k in ('nextn_us','hidden_us','logits_us','other_us')) and
                      n('dense') + n('no_output') <= n('batches') and
                      n('dense') <= n('saved_getters') <= 2*n('dense'))
                unique(perf[req], d['phase'], x)
            elif tag in ('ADMIT66', 'WIDTH66'):
                flags = 'dict shadow' if tag == 'ADMIT66' else 'eligible'
                check(n('media') <= 7 and max(numbers(d,flags+' sampled seeded').values()) <= 1)
                unique(admitted if tag == 'ADMIT66' else widths, req, numbers(d,flags+' media sampled seeded'))
            elif tag == 'DICT66':
                x = numbers(d,DICT+' cap shadow')
                x['mtp'] = tuple(uint(v) for v in d['mtp'].split(','))
                check(n('prompt') <= min(n('rows'),n('text')) and n('short')+n('long') <= n('matches') <= n('probes')
                      and n('verified')+n('skipped') <= n('matches') and not n('repairs'))
                unique(dictionaries,req,x)
            elif tag == 'IMAGE64':
                check(d['event']=='batch' and max(n('gpu'), n('rescued'), n('ok')) <= 1)
                images[req].update(batches=1, gpu=n('gpu'), rescued=n('rescued'), failed=1-n('ok'), chunks=n('chunks'))

    check(ends and ends.keys()==totals.keys() and rounds.keys() <= ends.keys())
    check((admitted.keys() | widths.keys() | images.keys() | perf.keys()) <= ends.keys())
    check(dictionaries.keys() == {r for r,a in admitted.items() if a['dict']})
    if baseline65:
        check(not (startup or admitted or dictionaries or perf or widths))
    else:
        check(startup and perf.keys()==ends.keys())
        if startup['admitted']:
            check(widths.keys()==ends.keys())
    by_width, by_media, by_perf = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    summary = Counter()
    for req, end in ends.items():
        events, t = rounds[req], totals[req]
        check(len(events)==end['rounds'] and sorted(events)==list(range(1,len(events)+1)))
        check(t['drafted']==sum(r['offered'] for r in events.values()) and
              t['accepted']==sum(r['accepted'] for r in events.values()) and
              t['verifies']==sum(r['offered']>0 for r in events.values()) and
              t['gen']==1+sum(r['following'] for r in events.values()))
        summary.update(t)
        summary.update(requests=1, rounds=len(events), guard_us=end['guard_us'])
        if not baseline65:
            check(sum(x['guard_us'] for x in perf[req].values())==end['guard_us'])
        for phase, x in perf[req].items():
            by_perf[phase].update(x)
        if req in widths and req in admitted:
            check(all(widths[req][k]==admitted[req][k] for k in ('media','seeded','sampled')))
        state = admitted.get(req, widths.get(req, {}))
        m = state.get('media')
        media = {None:'unknown',0:'text',1:'image'}.get(m,'other')
        c = by_media[media]
        c.update(requests=1, width_eligible=widths.get(req,{}).get('eligible',0),
                 dict_admitted=state.get('dict',0), seeded=state.get('seeded',0))
        c.update({'image_'+k:v for k,v in images[req].items()})
        mtp, copy = Counter(), Counter()
        for r in events.values():
            src, w = r['source'], r['offered']
            row = dict(rounds=1,offered=w,accepted=r['accepted'],following=r['following'])
            by_width[media,src,w].update(row)
            if src==1:
                mtp[w]+=1
            elif src==2:
                copy.update(row)
        if req in dictionaries:
            x = dictionaries[req]
            check(x['shadow']==state['shadow'] and (not x['shadow'] or not copy))
            check((x['verified'],x['offered'],x['kept'])==(copy['rounds'],copy['offered'],copy['accepted']))
            check(x['mtp']==tuple(mtp[w] for w in range(1,4)) and sum(x['mtp'])==sum(mtp.values()))
            c.update({'dict_'+k:x[k] for k in DICT.split()})
            c.update(dict_shadow=x['shadow'])
    cost = []
    if timed:
        truth = defaultdict(Counter)
        for (_,src,w),row in by_width.items():
            truth[src,w].update(rounds=row['rounds'],offered=row['offered'],kept=row['accepted'])
        check(timed.keys()==truth.keys())
        for (src,w),r in sorted(timed.items()):
            check(all(r[k]==truth[src,w][k] for k in ('rounds','offered','kept')))
            cost.append(dict(source=src,width=w,**r,
                yield_per_round=round(1+r['kept']/r['rounds'],4),
                ms_per_following=round(r['through_us']/(1000*(r['rounds']+r['kept'])),4)))
    return dict(status='CONSISTENT_COUNTS',through_verification=cost, totals=dict(summary), startup=startup,
                media={k:dict(v) for k,v in by_media.items()}, guard={k:dict(v) for k,v in by_perf.items()},
                widths=[dict(media=m,source=s,width=w,**c) for (m,s,w),c in sorted(by_width.items())],
                gpu_readbacks=gpu_groups(spans,graphs,gpu,rounds))


if __name__ == '__main__':
    try:
        check(len(sys.argv)==2 or (len(sys.argv)==3 and sys.argv[1]=='--baseline65'))
        with open(sys.argv[-1],encoding='utf-8-sig',errors='replace') as f:
            print(json.dumps(summarize(f,len(sys.argv)==3),indent=2,allow_nan=False))
    except (ValueError, KeyError, OSError, OverflowError):
        sys.exit('BLOCKED: missing, inconsistent, truncated, cancelled or replayed telemetry')
