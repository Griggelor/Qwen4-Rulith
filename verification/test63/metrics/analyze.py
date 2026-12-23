#!/usr/bin/env python3
"""Local, numeric-only summaries of Test62/63 server logs; never echo input lines."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re
import statistics
import sys

FIELD = re.compile(r'(\w+)=([^\s]+)')
TAG = re.compile(r'\bQ4R_(\w+)\s+([^\r\n]*)')
INTEGER = re.compile(r'[0-9]{1,18}\Z')
NUMBER = re.compile(r'[0-9]{1,18}(?:\.[0-9]{1,9})?\Z')
SOURCES = {'mtp', 'copy', 'lookup', 'target', 'dflash2', 'replay', 'restore', 'lexicon', 'phrase'}


OPTIONS63 = frozenset(("Q4R_NANO_PREFILL62 Q4R_NANO_TABLE62 Q4R_NANO_INDEX63 Q4R_NANO_GATHER63 "
                       "Q4R_RUNTIME_LOG Q4R_TRACE63 Q4R_NANO60_TRACE Q4R_GPU62 Q4R_NANO_EXPERT63 Q4R_NANO_MIX63").split())
# Complete R3+ requests automatic selection instead of forcing PP62.
OPTIONS63_AUTO = (OPTIONS63 - {'Q4R_NANO_PREFILL62'}) | {'Q4R_AUTO_PP63R3'}
OPTION_SCHEMAS = (OPTIONS63, OPTIONS63_AUTO)


def number(d, key, integer=False):
    value = d[key]
    if not (INTEGER if integer else NUMBER).fullmatch(value):
        raise ValueError('bad numeric field')
    n = int(value) if integer else float(value)
    if not math.isfinite(n):
        raise ValueError('bad numeric field')
    return n


def ratio(n, d):
    return n / d if d else None


def rates(rows):
    tokens = sum(r['gen'] - 1 for r in rows)
    rounds = sum(r['verifies'] for r in rows)
    ms = sum(r['gen_ms'] for r in rows)
    return {'answers': len(rows), 'following_tokens': tokens, 'rounds': rounds,
            'generation_ms': round(ms, 3), 'Y': ratio(tokens, rounds),
            'C_ms': ratio(ms, rounds), 'TG_tps': ratio(1000 * tokens, ms),
            'ttft_ms': None}


def summarize(lines, build):
    rows, current = [], None
    starts = Counter()
    engines = 0
    model = None
    variant = 'base_or_external'
    observed = {}
    options = {}
    planner = Counter()
    counts = Counter()
    sources = defaultdict(Counter)
    image_chunks = image_rows = 0
    direct = 0
    experts = defaultdict(Counter)
    rounds63 = defaultdict(Counter)
    round_groups = defaultdict(Counter)
    round_ids = set()
    memory = []
    mix63 = {}
    gpu_us = Counter()
    for line in lines:
        if 'general.architecture' in line:
            family = {'nemochonk': 'Nano', 'qwen4exp': 'Flash', 'muse-glimmer': 'Muse'}.get(line.split()[-1])
            if family:
                if model and model != family: raise ValueError('mixed models')
                model = family
        m = TAG.search(line)
        if not m: continue
        tag, body = m.groups()
        d = dict(FIELD.findall(body))
        n = lambda k: number(d, k, True)
        if tag in ('TEST62', 'TEST63'):
            starts[tag] += 1
            if starts[tag] > 1 or d.get('build') != build: raise ValueError('wrong or duplicate build')
            enabled = n('enabled')
            if enabled > 1: raise ValueError('invalid enabled')
            observed[tag.lower()+'_enabled'] = enabled
            observed['enabled'] = observed.get('test63_enabled', enabled)
        elif tag in ('VARIANT62', 'VARIANT63'):
            if d.get('profile') not in ('PP', 'MTP', 'Duo', 'Index', 'Gather', 'Trace', 'TracePP', 'Complete') or variant != 'base_or_external': raise ValueError('variant')
            variant = d['profile']
            observed['launcher_requested'] = n('requested')
            if variant == 'Complete':
                observed['launcher_set'] = n('set')
                observed['launcher_matched'] = n('matched')
                if observed['launcher_requested'] > 1:
                    raise ValueError('variant requested')
            if variant in ('Trace','TracePP','Complete'): counts['diagnostic'] += 1
        elif tag == 'OPTION63':
            counts['diagnostic'] += 1
            key = d['key']
            if (key in options or not any(options.keys() | {key} <= schema for schema in OPTION_SCHEMAS)
                    or n('matched')>1 or n('inherited')>1):
                raise ValueError('option')
            options[key] = dict(matched=n('matched'), inherited=n('inherited'))
        elif tag == 'COMPLETE63':
            counts['diagnostic'] += 1
            if 'permitted' in observed or n('diagnostic')!=1 or n('permitted')>1 or n('timeline_override')>1:
                raise ValueError('complete marker')
            observed.update(permitted=n('permitted'), timeline_override=n('timeline_override'))
        elif tag == 'ENGINE55':
            engines += 1
            if n('slots') != 1: raise ValueError('slots')
            observed.update({k: n(k) for k in ('batch', 'ubatch')})
        elif tag == 'NANO62' and 'admission' in d:
            observed.update({k: n(k) for k in ('table', 'sampled_table', 'table_opt_in', 'qscale', 'active')})
        elif tag == 'NANO62' and 'proposed' in d:
            src = d['source']
            if src not in ('mtp','copy','lookup'): raise ValueError('proposal source')
            if n('replay'): src='replay'
            counts[src+'_execution_samples'] += 1
            counts[src+'_sample_proposals'] += n('proposed')
        elif tag == 'NANO60_CHOICE':
            if not 1 <= n('width') <= n('cap') <= 3: raise ValueError('width')
            counts['adaptive_width_'+str(n('width'))] += 1
        elif tag == 'NANO_PREFILL62' and d.get('dispatch') == '1':
            observed['gather_dispatch_seen'] = 1
        elif tag == 'NANO_PREFILL62' and ('reason' in d or 'backend' in d):
            counts['diagnostic'] += 1
            if d.get('backend') == 'supported':
                planner['pp_supported'] += 1
            elif d.get('reason') in ('candidate','guard_or_budget','veto','backend_unsupported','cache_shape_or_type'):
                planner['pp_'+d['reason']] += 1
        elif tag == 'GATHER63' and 'materialized' in d:
            counts['diagnostic'] += 1
            for key in ('requested','eligible','supported','materialized'):
                if n(key)>1: raise ValueError('graph flag')
                planner['gather_'+key] += n(key)
            planner['gather_reports'] += 1
        elif tag == 'MTP62' and 'dense' in d:
            observed['dense_seen'] = n('dense')
        elif tag in ('INDEX63','GATHER63') and d.get('dispatch') == '1':
            observed[tag.lower()+'_dispatch_seen'] = 1
        elif tag == 'EXPERT63':
            counts['diagnostic'] += 1
            r, u, ok = n('rows'), n('u'), n('valid')
            hist = [n('m'+str(i)) for i in range(1,9)]
            if ok != 1 or not 1 <= r <= 8 or sum(hist) != u or sum(i*v for i,v in enumerate(hist,1)) != 10*r or any(hist[r:]):
                counts['expert_discarded'] += 1
            else:
                experts[r].update(samples=1, unique_total=u, routes=10*r)
                experts[r].update({'m'+str(i):v for i,v in enumerate(hist,1)})
        elif tag == 'GPU62':
            counts['diagnostic'] += 1
            if n('invalid') or n('limited'):
                counts['gpu_discarded'] += 1
            else:
                counts['gpu_valid'] += 1
                for k in ('index_us','topk_us','mask_us','fa_us','moe_us','gdn_us','other_us'):
                    gpu_us[k] += number(d, k)
                for k in ('head_us','dense_us','gather_us','copy_us','conv_us','norm_us','w1_us','w2_us','span_us'):
                    if k in d: gpu_us[k] += number(d, k)
        elif tag == 'MTP62' and 'fenced' in d:
            counts['diagnostic'] += 1
            for key in ('target_wait_us','get_us','draft_submit_us','draft_wait_us','copy_us'):
                counts['fenced_'+key] += n(key)
        elif tag == 'TOPK62':
            if 'dispatch' in d: observed['topk_dispatch_seen']=n('dispatch')
            if d.get('checked') == '1': counts['diagnostic'] += 1
            if 'mismatch' in d and n('mismatch'): counts['issues'] += 1
        elif tag in ('REPEAT58', 'HTTP62'):
            counts['issues'] += 1
        elif tag == 'IMAGE62':
            image_chunks += 1
            image_rows += n('rows')
            counts['image_callback_us_inclusive'] += n('spec_us')
            if n('status'): counts['issues'] += 1
        elif tag == 'TOOL61':
            released = n('released')
            counts['released'] += released
            if d.get('result') not in ('validated', 'text') or n('raw_valid') != n('parsed') or n('parsed') != released:
                counts['issues'] += 1
        elif tag == 'MIX63':
            schema, depth = n('schema'), n('depth')
            vals = {k:n(k) for k in ('attempts','hits','agrees')}
            if schema != 1 or depth not in (1,2) or not (vals['agrees'] <= vals['hits'] <= vals['attempts']):
                raise ValueError('mix accounting')
            if depth in mix63 and any(vals[k] < mix63[depth][k] for k in vals):
                raise ValueError('mix counter regressed')
            mix63[depth] = vals
            counts['diagnostic'] += 1
        elif tag == 'ROUND63':
            counts['diagnostic'] += 1
            req, rnd = n('req'), n('round')
            if (req, rnd) in round_ids: raise ValueError('duplicate round')
            round_ids.add((req, rnd))
            src = n('source')
            if src not in (0, 1, 2): raise ValueError('source')
            offered, accepted, following = (n(k) for k in ('offered', 'accepted', 'following'))
            if accepted > offered: raise ValueError('accepted')
            replay=n('replay') if 'replay' in d else 0
            if replay > 1: raise ValueError('replay')
            kind = 'replay' if replay else {0:'unknown', 1:'model', 2:'copy'}[src]
            if not offered and not replay:
                if src or following != 1 or n('rows') != 1: raise ValueError('direct round')
                direct += 1
                kind='direct'
            v = rounds63[kind]
            v.update(rounds=1, offered=offered, accepted=accepted, following=following,
                     target_rows=n('rows'))
            # Fixed context bands avoid exposing individual contexts or identifiers.
            ctx = n('ctx')
            band = ('0-4095' if ctx < 4096 else '4096-32767' if ctx < 32768 else
                    '32768-131071' if ctx < 131072 else '131072+')
            group = round_groups[(kind, offered, band)]
            group.update(rounds=1, offered=offered, accepted=accepted,
                         following=following, target_rows=n('rows'))
        elif tag == 'MEMORY63':
            def mem(k):
                if d[k] == '-1': return None
                return n(k)
            counts['diagnostic'] += 1
            sample={k:mem(k) for k in ('host_free_mib','commit_free_mib','hip_free_mib','local_budget_mib','local_used_mib')}
            if n('phase') > 6: raise ValueError('memory phase')
            memory.append(dict(sample,phase=n('phase'),rows=n('rows')))
        elif tag == 'ROUND36':
            source = d.get('source')
            if source not in SOURCES: continue
            width, rounds, offered, kept, us = (n(k) for k in ('width', 'rounds', 'offered', 'kept', 'through_us'))
            if (not width and source != 'target') or offered != width * rounds or kept > offered: raise ValueError('round accounting')
            sources[source].update(rounds=rounds, offered=offered, accepted=kept, through_us=us)
        elif tag == 'REQUEST':
            if current is not None: raise ValueError('overlap')
            current = {k: n(k) for k in 'gen drafted accepted verifies restores ctx cached pp clone_kept clone_skipped'.split()}
            current.update({k: number(d, k) for k in ('pp_ms', 'gen_ms')})
            r = current
            if (r['gen'] < 1 or r['ctx'] != r['cached'] + r['pp'] + r['gen'] - 1 or
                r['accepted'] > r['drafted'] or r['clone_kept'] + r['clone_skipped'] != r['verifies'] or
                (r['pp'] and not r['pp_ms']) or (r['gen'] > 1 and not r['gen_ms'])):
                raise ValueError('inconsistent request')
            r['image_chunks'], r['image_rows'] = image_chunks, image_rows
            image_chunks = image_rows = 0
        elif tag == 'END55':
            if n('cancelled'):
                counts['issues'] += 1
                current = None
                image_chunks = image_rows = 0
                continue
            if current is None or any(n(k) != current[k] for k in 'gen drafted accepted verifies restores'.split()):
                raise ValueError('inconsistent end')
            current['clean_end'] = n('stream_through') == n('gen') and n('stop') == 1 and not (n('restores') or n('replay'))
            if not current['clean_end']: counts['issues'] += 1
            current['pp_tps'] = ratio(1000 * current['pp'], current['pp_ms']) if current['pp'] else None
            current['tg_tps'] = ratio(1000 * (current['gen']-1), current['gen_ms']) if current['gen']>1 else None
            current['route_seen_by_end'] = {k:bool(observed.get(k)) for k in ('gather_dispatch_seen','index63_dispatch_seen','gather63_dispatch_seen')}
            current['route_seen_by_end']['mtp'] = counts['mtp_sample_proposals'] > 0
            # Mathematical budgets only, not a qualification decision.
            current['p6_budget_ms'] = {str(t): 1000 * current['pp'] / t for t in (2500, 3000)}
            current['p6_case'] = ('cold_text' if current['cached']==0 and current['pp']==131072 and current['image_chunks']==0 else
                                  'image_rows_match_only' if current['cached']==0 and current['pp']==134073 and current['image_chunks']>0 and current['image_rows']==7017 else 'other')
            rows.append(current)
            current = None
    if not starts or engines != 1 or not model or not rows or current is not None:
        raise ValueError('incomplete log')
    if image_chunks: counts['issues'] += 1
    if starts['TEST63'] and starts['TEST62'] and observed['test63_enabled'] > observed['test62_enabled']:
        raise ValueError('inconsistent master')
    if variant=='Complete':
        observed['option_summary_consistent'] = bool(
            'permitted' in observed and
            (set(options) in OPTION_SCHEMAS if observed['permitted'] else not options) and
            sum(1-item['inherited'] for item in options.values())==observed['launcher_set'] and
            sum(item['matched'] for item in options.values())==observed['launcher_matched'] and
            observed['launcher_requested']==int(observed['launcher_matched']==len(OPTIONS63)))
    source_totals = {k: dict(v) for k, v in sorted(sources.items())}
    sums = {k: sum(v[k] for src,v in sources.items() if src not in ('target','restore')) for k in ('rounds', 'offered', 'accepted')}
    expected = {'rounds': sum(r['verifies'] for r in rows), 'offered': sum(r['drafted'] for r in rows), 'accepted': sum(r['accepted'] for r in rows)}
    accounting = 'MATCH' if sources and sums == expected else ('INCOMPLETE_OR_MISMATCH' if sources else 'NOT_OBSERVED')
    r63_totals = {k: sum(v[k] for v in rounds63.values()) for k in ('rounds','offered','accepted','following')}
    r63_expected = dict(expected, following=sum(r['gen']-1 for r in rows))
    r63_expected['rounds'] += direct
    r63_accounting = 'MATCH' if rounds63 and r63_totals == r63_expected else ('INCOMPLETE_OR_MISMATCH' if rounds63 else 'NOT_OBSERVED')
    # Individual logs cannot prove matched inputs, repeated pairs, device parity or tool effect.
    return {'schema': 1, 'build': build, 'model': model, 'variant': variant,
            'status': 'UNQUALIFIED', 'qualification_reason': 'single_log_no_pair_or_correctness_evidence',
            'external_effect': 'NOT_VERIFIED', 'hardware_parity': 'NOT_VERIFIED',
            'options63': options, 'graph_reports63': dict(planner),
            'observed': observed, 'diagnostic': bool(counts['diagnostic']),
            'issues_seen': bool(counts['issues']), 'counts': dict(counts),
            'rates': rates(rows), 'requests': rows, 'sources': source_totals,
            'source_accounting': accounting, 'round63_sources': {k:dict(v) for k,v in sorted(rounds63.items())},
            'round63_accounting': r63_accounting,
            'round63_groups': [dict(source=src, width=width, context_band=band, **dict(v))
                               for (src, width, band), v in sorted(round_groups.items())],
            'memory_samples_mib': memory, 'mix63_cumulative_by_depth': mix63,
            'expert63_by_rows': {str(k):dict(v) for k,v in sorted(experts.items())},
            'all_rounds63': dict(rounds=r63_totals['rounds'],
                Y=ratio(r63_totals['following'],r63_totals['rounds']),
                C_ms=ratio(sum(r['gen_ms'] for r in rows),r63_totals['rounds'])) if r63_accounting == 'MATCH' else None,
            'p0_gpu_diagnostic': {'valid_samples': counts['gpu_valid'], 'discarded_samples': counts['gpu_discarded'],
                'raw_sample_us': dict(gpu_us), 'interpretation': 'exclusive_categories_may_overlap_in_time_w1_w2_are_within_moe_span_is_separate'},
            'p6': {'admission': 'NOT_VERIFIED', 'image_phase_accounting': 'NOT_VERIFIED',
                   'draft_work_accounting': 'NOT_VERIFIED', 'budgets_are_not_acceptance': True}}


def pairs(data):
    """Explicitly paired, already sanitized numeric observations; no arbitrary metadata echoed."""
    out = {}
    for key in ('ttft_ms', 'pp_tps', 'tg_tps', 'peak_bytes', 'errors', 'verified_task_ms'):
        values = []
        for pair in data:
            a, b = pair['a'].get(key), pair['b'].get(key)
            if isinstance(a, (int, float)) and not isinstance(a, bool) and isinstance(b, (int, float)) and not isinstance(b, bool) and math.isfinite(a) and math.isfinite(b) and a >= 0 and b >= 0:
                values.append((a, b))
        if values:
            aa, bb = zip(*values)
            out[key] = {'pairs': len(values), 'a_median': statistics.median(aa), 'b_median': statistics.median(bb),
                        'a_range': [min(aa), max(aa)], 'b_range': [min(bb), max(bb)],
                        'delta_b_minus_a': [b-a for a,b in values],
                        'ranges_overlap': max(min(aa), min(bb)) <= min(max(aa), max(bb))}
    return {'status': 'UNQUALIFIED', 'pairs': len(data), 'minimum_three_pairs': len(data) >= 3,
            'matching_inputs_and_alternation': 'NOT_VERIFIED', 'metrics': out}


def main():
    p = argparse.ArgumentParser(description='Offline numeric-only Test63 analysis')
    sub = p.add_subparsers(dest='command', required=True)
    log = sub.add_parser('log')
    log.add_argument('--build', required=True, help='expected 40-character build commit')
    log.add_argument('logfile')
    field = sub.add_parser('field62', help='recompute aggregate rates from field62.json')
    field.add_argument('jsonfile')
    comp = sub.add_parser('pairs')
    comp.add_argument('jsonfile')
    a = p.parse_args()
    try:
        if a.command == 'log':
            if not re.fullmatch(r'[0-9a-f]{40}', a.build): raise ValueError('build')
            with open(a.logfile, encoding='utf-8-sig', errors='replace') as f: result = summarize(f, a.build)
        else:
            with open(a.jsonfile, encoding='utf-8-sig') as f: data = json.load(f)
            if a.command == 'field62':
                result = {'status':'UNQUALIFIED', 'runs':{}}
                for name in ('Studio','Nano-PP','Nano-MTP'):
                    r = data['runs'][name]
                    tokens, rounds, ms = r['following_tokens'], r['verifies'], r['gen_ms']
                    if any(isinstance(v, bool) or not isinstance(v, (int,float)) or not math.isfinite(v) or v < 0 for v in (tokens,rounds,ms)):
                        raise ValueError('field62')
                    result['runs'][name] = {'following_tokens':tokens, 'rounds':rounds,
                        'generation_ms':ms, 'Y':ratio(tokens,rounds), 'C_ms':ratio(ms,rounds),
                        'TG_tps':ratio(1000*tokens,ms)}
            else:
                if not isinstance(data, list): raise ValueError('pairs')
                result = pairs(data)
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError, IndexError, OverflowError, json.JSONDecodeError):
        sys.exit('Incomplete, inconsistent or unsupported input; no raw log data printed.')


if __name__ == '__main__': main()
