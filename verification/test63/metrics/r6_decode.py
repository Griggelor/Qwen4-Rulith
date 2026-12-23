#!/usr/bin/env python3
"""Offline-R6-Diagnose; gibt ausschließlich aggregierte Zahlen aus, keine Logzeilen."""
import argparse
from collections import defaultdict
import json
import math
import re
import statistics
import sys

TAG = re.compile(r'\bQ4R_(ROUND36|REQUEST|GPU62)\s+([^\r\n]*)')
FIELD = re.compile(r'(\w+)=([^\s]+)')
INT = re.compile(r'\d{1,18}\Z')
NUM = re.compile(r'\d{1,18}(?:\.\d{1,9})?\Z')


def number(d, key, integer=True):
    value = d[key]
    if not (INT if integer else NUM).fullmatch(value):
        raise ValueError('ungueltiges Zahlenfeld')
    x = int(value) if integer else float(value)
    if not math.isfinite(x):
        raise ValueError('ungueltiges Zahlenfeld')
    return x


def divide(a, b):
    return a / b if b else None


def context_band(n):
    if n < 4096: return '0-4095'
    if n < 32768: return '4096-32767'
    if n < 131072: return '32768-131071'
    return '131072+'


def summarize(lines):
    pending = None
    requests = []
    gpu = defaultdict(list)
    discarded = 0
    for line in lines:
        m = TAG.search(line)
        if not m: continue
        tag, body = m.groups()
        d = dict(FIELD.findall(body))
        n = lambda k: number(d, k)
        if tag == 'ROUND36':
            if pending is not None or d.get('source') != 'mtp':
                raise ValueError('mehrdeutige Quellen oder Runden')
            width, rounds, offered, kept = (n(k) for k in ('width', 'rounds', 'offered', 'kept'))
            if not 1 <= width <= 3 or not rounds or offered != width * rounds:
                raise ValueError('ungueltige Rundenbilanz')
            def vector(key):
                v = d[key].split(',')
                if len(v) != width or any(not INT.fullmatch(x) for x in v):
                    raise ValueError('ungueltiger Tiefenzaehler')
                return [int(x) for x in v]
            reached, hit = vector('reached'), vector('hit')
            if reached[0] != rounds or any(hit[i] > reached[i] for i in range(width)) or any(reached[i] != hit[i-1] for i in range(1, width)) or sum(hit) != kept:
                raise ValueError('widerspruechliche Tiefenzaehler')
            pending = dict(width=width, rounds=rounds, offered=offered, kept=kept,
                           reached=reached, hit=hit, through_us=n('through_us'))
        elif tag == 'REQUEST':
            if pending is None: raise ValueError('Anfrage ohne MTP-Bilanz')
            gen, verifies, drafted, accepted, ctx, cached, pp = (n(k) for k in ('gen','verifies','drafted','accepted','ctx','cached','pp'))
            ms = number(d, 'gen_ms', False)
            if not gen or not ms or gen-1 != accepted+verifies or (verifies, drafted, accepted) != (pending['rounds'], pending['offered'], pending['kept']) or ctx != cached + pp + gen - 1 or not accepted <= gen - 1 <= (pending['width'] + 1) * verifies:
                raise ValueError('widerspruechliche Anfragebilanz')
            pending.update(following=gen-1, gen_ms=ms, start_context=cached+pp)
            requests.append(pending)
            pending = None
        elif 'invalid' in d and 'limited' in d:
            if n('invalid') or n('limited'):
                discarded += 1
                continue
            # Nur beobachtete Graphform, keine behauptete Rolle oder Rundenzuordnung.
            shape = (n('first_rows'), n('nodes'))
            sample = {k: number(d, k, False) for k in ('span_us','head_us','index_us','topk_us','moe_us','w1_us','w2_us')}
            gpu[shape].append(sample)
    if pending is not None: raise ValueError('unvollstaendige Anfrage')
    if not requests: raise ValueError('keine auswertbaren Anfragen')
    if len({r['width'] for r in requests}) != 1: raise ValueError('gemischte Breiten')
    def aggregate(rs):
        width = rs[0]['width']
        rounds = sum(r['rounds'] for r in rs)
        hit = [sum(r['hit'][i] for r in rs) for i in range(width)]
        reached = [sum(r['reached'][i] for r in rs) for i in range(width)]
        following = sum(r['following'] for r in rs)
        ms = sum(r['gen_ms'] for r in rs)
        y = following / rounds
        c = ms / rounds
        # Gleicher Rundensatz und dieselben ersten Treffer nur als Projektion.
        widths = []
        for w in range(width+1):
            projected_y = y - sum(hit[w:]) / rounds
            widths.append(dict(width=w, prefix_y_proxy=projected_y,
                               break_even_ms=c * projected_y / y if y else None))
        return dict(requests=len(rs), rounds=rounds, following=following, generation_ms=ms,
                    Y=y, C_ms=c, TG_tps=1000*following/ms,
                    offered=sum(r['offered'] for r in rs), accepted=sum(hit),
                    not_accepted=sum(r['offered'] for r in rs)-sum(hit),
                    rejected_at_reached=sum(reached)-sum(hit),
                    offered_but_not_reached=sum(r['offered'] for r in rs)-sum(reached),
                    through_ms=sum(r['through_us'] for r in rs)/1000,
                    max_full_y=1+width, full_y_gap=1+width-y,
                    depths=[dict(depth=i+1, reached=reached[i], hit=hit[i],
                                 reach_per_round=reached[i]/rounds,
                                 hit_per_round=hit[i]/rounds,
                                 hit_given_reached=divide(hit[i],reached[i])) for i in range(width)],
                    prefix_projection=widths)
    groups = defaultdict(list)
    for r in requests: groups[context_band(r['start_context'])].append(r)
    # Aggregation by shape only. Categories overlap and are not additive.
    gpu_summary = []
    for (rows, nodes), samples in sorted(gpu.items()):
        gpu_summary.append(dict(first_rows=rows, nodes=nodes, samples=len(samples),
            median_ms={k[:-3]: statistics.median(x[k] for x in samples)/1000 for k in samples[0]}))
    return dict(status='UNQUALIFIED', total=aggregate(requests),
                context_at_generation_start={k: aggregate(v) for k,v in sorted(groups.items())},
                gpu_by_observed_shape=gpu_summary, gpu_discarded=discarded,
                notes=['Praefixprojektion ist kein gemessener Gegenlauf',
                       'GPU-Form ist keine Rollen- oder Rundenkorrelation'])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('log')
    args = ap.parse_args()
    try:
        with open(args.log, encoding='utf-8', errors='replace') as f: result = summarize(f)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, KeyError, ValueError):
        print('Auswertung fehlgeschlagen: ungueltiges oder unvollstaendiges Log', file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
