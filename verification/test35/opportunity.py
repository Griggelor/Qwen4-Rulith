"""Offline screening only. No engine settings are changed and no log text is emitted."""
import argparse
import json
import math
from pathlib import Path
import re
from statistics import median

from summarize import NUM, measured, REQUEST


def budget(rows, seconds, goal=500.0):
    """Minimum removable time, assuming the rest of the workload is unchanged."""
    if rows <= 0 or seconds <= 0 or goal <= 0 or not math.isfinite(seconds + goal):
        raise ValueError
    needed = max(0.0, seconds - rows / goal)
    return dict(observed_pp=rows/seconds, target_pp=goal, save_s=needed,
                min_share_if_eliminated=needed/seconds,
                min_share_if_doubled=2*needed/seconds)


def expert_grid(rows=2048, experts=512, used=10, tile=48):
    """Per output-row tile, conditional on the routed, non-stream-K MMQ path."""
    if not (0 < used <= experts and rows > 0 and tile > 0):
        raise ValueError
    assignments = rows*used
    grid = experts*((rows+tile-1)//tile)
    lower = (assignments+tile-1)//tile
    # For every expert ceil(n/J) <= (n + J - 1)/J, including empty experts.
    upper = min(grid, assignments, (assignments+experts*(tile-1))//tile)
    return dict(rows=rows, tile=tile, assignments=assignments, rectangular=grid,
                useful_min=lower, useful_max=upper,
                early_exit_fraction_min=1-upper/grid)


def shape_examples():
    """Logical counts for the documented reference shapes, not GPU estimates."""
    rows, chunk, hidden, layers = 25274, 2048, 3072, 40
    full, last = divmod(rows, chunk)
    assert 32 <= last < chunk
    # Two FP32 products at each attention write. Exclude FFN writes.
    products = rows * hidden * 3 * layers * 2 * 4
    return dict(
        nano=dict(full_zero_output_batches=full, last_rows=last,
                  conditional_grids=[expert_grid(tile=t) for t in (32,48,64)],
                  final_rows_avoided_if_eligible=last-1,
                  fraction_of_block_rows=(last-1)/(rows*layers),
                  fp32_attn_product_writes_before_crop_GiB=products/2**30,
                  gdp_live_padded_MiB=32*24*128*128*4/2**20,
                  gdp_live_rectangular_MiB=32*24*128*64*4/2**20),
        muse=dict(taps_MiB_per_2048=2048*5*6656*4/2**20,
                  padded_selector_bytes=16*6656*4,
                  useful_selector_bytes=15*(16+16**2)*4,
                  last_7_of_15_skipped_logit_cells=(15-8)*202048,
                  full_history_bytes_at_128K=131072*4))


def sample(text, mode):
    """Require one completed cold text request per supplied server process."""
    if re.search(r'Q4R_PHASE35\b|\bfenced=1\b|failed to initialize speculative decoding context|'
                 r'Q4R_MUSE35: incompatible|decoding image batch', text):
        raise ValueError
    requests = list(re.finditer(r'\bQ4R_REQUEST\b([^\n]*)', text))
    if len(requests) != 1:
        raise ValueError
    request = requests[0]
    row = measured(dict(NUM.findall(request[1])), REQUEST)
    if row['cached'] or row['pp'] <= 0 or row['pp_ms'] <= 0 or row['gen'] < 2 or row['gen_ms'] <= 0:
        raise ValueError
    if row['accepted'] > row['drafted']:
        raise ValueError
    before = text[:request.start()]
    if mode.startswith('muse-'):
        if re.search(r'Q4R_(?:NANO34 on=1|GRAPH35 family=nano) draft=0\b', text) or not re.search(
                r'Q4R_GRAPH35 family=muse draft=0\b', before):
            raise ValueError
        admission = bool(re.search(r'Q4R_MUSE35 version=1 admitted=1\b', before))
        if admission != (mode == 'muse-dflash'):
            raise ValueError
        if admission and not re.search(r'Q4R_MUSE35 block_rows=\d+ offered=\d+ cap=', before):
            raise ValueError
    elif mode.startswith('nano-'):
        if re.search(r'Q4R_GRAPH35 family=muse draft=0\b|Q4R_MUSE35 version=1 admitted=1',text) or not re.search(
                r'Q4R_(?:NANO34 on=1|GRAPH35 family=nano) draft=0\b', before):
            raise ValueError
        if mode == 'nano-mtp' and not re.search(r'Q4R_FAMILY33 family=nano matched=1 embedded=1\b', before):
            raise ValueError
    else:
        raise ValueError
    if mode.endswith('-plain'):
        if row['drafted'] or row['verifies'] or re.search(r'Q4R_FAMILY33 family=nano matched=1 embedded=1\b', before):
            raise ValueError
    elif not row['drafted'] or not row['verifies']:
        raise ValueError
    return row


def compare(pair_rows, goal=500.0):
    """Paired differences for repeated, independently matched cold runs."""
    if len(pair_rows) < 3:
        raise ValueError
    differences = []
    sizes = set()
    for a, b in pair_rows:
        sizes.update((r['pp'], r['gen']) for r in (a, b))
        if len(sizes) != 1:
            raise ValueError
        differences.append((a['pp_ms']-b['pp_ms'], a['gen_ms']-b['gen_ms']))
    rows, outputs = sizes.pop()
    def summary(data):
        return dict(median_ms=median(data), min_ms=min(data), max_ms=max(data),
                    positive_pairs=sum(v > 0 for v in data))
    pp = [x for x, _ in differences]
    gen = [y for _, y in differences]
    # One common output length. Extrapolation only, assuming constant per-token cost.
    per_token = median(gen) / (outputs-1)
    first_cost = -median(pp)
    crossing = first_cost / per_token if first_cost > 0 and per_token > 0 else None
    return dict(pairs=len(pair_rows), fresh_rows=rows, timed_outputs=outputs-1,
                reference_budget=budget(rows, median(a['pp_ms'] for a, _ in pair_rows)/1000, goal),
                prompt_saved=summary(pp), generation_saved=summary(gen),
                engine_sum_saved=summary([x+y for x,y in differences]),
                extra_prefill_break_even_timed_tokens=crossing)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = ('nano-plain','nano-mtp','muse-plain','muse-dflash')
    parser.add_argument('--modes', nargs=2, choices=modes)
    parser.add_argument('--pair', nargs=2, action='append', metavar=('REFERENCE','CANDIDATE'))
    parser.add_argument('--goal', type=float, default=500.0)
    args = parser.parse_args()
    if not args.pair and not args.modes:
        result = dict(test34=budget(25274,86.404439,args.goal), shapes=shape_examples())
    else:
        if not args.modes or not args.pair or args.modes[0].split('-')[0] != args.modes[1].split('-')[0]:
            raise ValueError
        pairs = []
        seen = set()
        for files in args.pair:
            pair = []
            for name, mode in zip(files,args.modes):
                path = Path(name).resolve()
                if path in seen:
                    raise ValueError
                seen.add(path)
                pair.append(sample(path.read_text(encoding="utf-8", errors="replace"), mode))
            pairs.append(pair)
        result = compare(pairs,args.goal)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, OverflowError):
        raise SystemExit("Ineligible input. Check modes, draft evidence, timing, matched lengths and independent pairs.")
