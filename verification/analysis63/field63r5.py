"""Recheck one R5 field recording locally. Emit only numeric aggregates and fixed labels."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'test63' / 'metrics'))
import analyze
import vision_r4

HOST = 'c3d33f9418e625fb537e0fd6c2991222dc70a63d'


def check(ok):
    if not ok:
        raise ValueError('field signature mismatch')


def records(lines, marker):
    return [dict(re.findall(r'\b(\w+)=([^\s]+)', line.split(marker, 1)[1]))
            for line in lines if marker in line]


def verify(lines):
    a = analyze.summarize(lines, HOST)
    v = vision_r4.summary(lines)
    r = a['requests']
    check(a['variant'] == 'Complete' and a['observed']['option_summary_consistent']
          and 'Q4R_AUTO_PP63R3' in a['options63'] and a['round63_accounting'] == 'MATCH')
    check([x['gen'] for x in r] == [727, 89, 274, 431, 590, 1106, 762])
    check([x['image_rows'] for x in r] == [0, 7017, 0, 0, 0, 0, 91])
    ends = records(lines, 'Q4R_END55 ')
    check(len(ends) == 7 and all(x['clean_end'] and not x['restores']
          and e['stop'] == '1' and e['cancelled'] == e['replay'] == '0'
          and int(e['stream_through']) == x['gen'] for x, e in zip(r, ends)))
    check(not v['counts'].get('malformed') and v['rows'] == dict(
        gpu_checked=1805, cpu_retry_checked=5303, target_status_ok=7108))
    check(v['failures'] == [dict(route='gpu', rows=857, row=413, col=0, nan=3072, inf=0)])
    p = v['pixtral']
    check([x['stage'] for x in p] == ['graph', 'down_in', 'down_out'] * 11)
    check([x['backend'] for x in p[::3]] == ['hip'] * 3 + ['cpu'] * 7 + ['hip'])
    check(all(x['nonfinite'] == 0 for x in p[1::3]))
    check([x['nonfinite'] for x in p[2::3]] == [0, 0, 4096] + [0] * 8)
    check(p[7]['first_patch'] == 1634 and p[7]['overflow_f16'] == 2 and p[7]['max_abs'] == 66650)
    check(p[10]['first_patch'] == 1769 and p[10]['overflow_f16'] == 1)
    retry, = v['retry_events']
    check(retry['ok'] == retry['chunks'] == 1)
    events = records(lines, 'Q4R_IMAGE57 ')
    check([x['phase'] for x in events] == ['encode', 'decode'] * 10)
    check(all(x['status'] == '0' and int(x['us']) > 0 for x in events))
    carry = records(lines, 'Q4R_CARRY63R3 phase=image ')
    sizes = [857] * 7 + [509, 509, 91]
    check([int(x['rows']) for x in events[1::2]] == sizes == [int(x['rows']) for x in carry])
    check(all(x['equal'] == '1' and int(x['actual']) + 1 == int(y['pos_end'])
              for x, y in zip(carry, events[1::2])))
    enc = [int(x['us']) for x in events[::2]]
    dec = [int(x['us']) for x in events[1::2]]
    cpu = retry['us'] + sum(enc[3:9])  # includes CPU model load
    pp = round(r[1]['pp_ms'] * 1000)
    rem = pp - cpu - sum(enc[:3]) - sum(dec[:9])
    check(rem > 0)
    # Exclude the short chat. Graph classes are sampled independently of round accounting.
    start = next(i for i, l in enumerate(lines) if 'Q4R_END55 ' in l)
    rounds = records(lines[start+1:], 'Q4R_ROUND63 ')
    check(len(rounds) == 1510 and all(x['offered'] == '3' and x['source'] == '1'
          and x['rows'] == '4' and x['replay'] == '0' for x in rounds))
    histogram = [sum(x['accepted'] == str(i) for x in rounds) for i in range(4)]
    check(sum(histogram) == 1510 and sum(i*n for i, n in enumerate(histogram)) == 1736)
    # Select by node count and row count together.
    samples = [x for x in records(lines[start+1:], 'Q4R_GPU62 ') if 'first_rows' in x]
    means = {}
    for rows, nodes, expected in [(4, 1481, 24), (1, 55, 69)]:
        group = [x for x in samples if int(x['first_rows']) == rows and int(x['nodes']) == nodes
                 and x['invalid'] == x['limited'] == '0']
        check(len(group) == expected)
        means[f'{rows}x{nodes}'] = dict(count=expected, **{
            k: round(sum(float(x[k]) for x in group) / expected, 2)
            for k in ('span_us', 'dense_us', 'moe_us', 'head_us', 'index_us', 'fa_us')})
    long = r[1:]
    return dict(status='OBSERVATIONS_ONLY', clean_answers=len(r), image_carries=len(carry),
                history=dict(cached=r[1]['cached'], fresh=r[1]['pp'], pp_us=pp,
                             pp_tps=round(r[1]['pp_tps'], 2), hip_encode_us=sum(enc[:3]),
                             retry_inclusive_us=retry['us'], cpu_following_us=sum(enc[3:9]),
                             cpu_share_pct=round(100*cpu/pp, 2), decode_us=sum(dec[:9]),
                             remaining_us=rem),
                long_answers=dict(accepted_per_round_0_to_3=histogram,
                                  generated=sum(x['gen'] for x in long),
                                  accepted=sum(x['accepted'] for x in long),
                                  drafted=sum(x['drafted'] for x in long), **analyze.rates(long)),
                last=dict(encode_us=enc[-1], decode_us=dec[-1], **{k: r[-1][k] for k in
                          ('cached', 'pp', 'gen', 'verifies', 'accepted', 'drafted', 'ctx', 'tg_tps')}),
                sample_means=means)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Expected one private R5 server log')
    try:
        with open(sys.argv[1], encoding='utf-8-sig', errors='replace') as f:
            print(json.dumps(verify(f.readlines()), indent=2, allow_nan=False))
    except (OSError, KeyError, ValueError, IndexError, StopIteration, OverflowError):
        raise SystemExit('Cannot verify R5 recording') from None
