"""CPU references for routed occupancy, Q8 payload masks and GDP layout.

Input values must be actual per-route observations or explicit synthetic fixtures.
Counts describe work shapes, not latency or numerical equivalence.
"""
from collections import Counter, defaultdict
import json
import sys


def uint(x, name, maximum=None):
    if type(x) is not int or x < 0 or (maximum is not None and x > maximum):
        raise ValueError(f'invalid {name}')
    return x


def tile_counts(counts, tile):
    """One count per expert, including zero; exact full/partial tile occupancy."""
    uint(tile, 'tile')
    if not tile or not counts:
        raise ValueError('empty counts or zero tile')
    full = partial = occupied = capacity = 0
    remainders = Counter()
    for count in counts:
        uint(count, 'count')
        q, r = divmod(count, tile)
        full += q
        partial += bool(r)
        if r:
            remainders[r] += 1
        occupied += count
        capacity += (q + bool(r)) * tile
    return {'experts': len(counts), 'active_experts': sum(c > 0 for c in counts),
            'routes': occupied, 'full_tiles': full, 'partial_tiles': partial,
            'partial_remainder_histogram': dict(sorted(remainders.items())),
            'tile_slots': capacity, 'unused_slots': capacity - occupied}


def payload_masks(values, group):
    """Nonzero int8 payload indices grouped into contiguous groups per Q8_1 block."""
    if group not in (2, 16, 32) or not values or len(values) % 32:
        raise ValueError('payload must be nonempty complete Q8_1 blocks')
    for v in values:
        if type(v) is not int or not -128 <= v <= 127:
            raise ValueError('invalid signed int8')
    return tuple(any(values[i:i+group]) for i in range(0, len(values), group))


def mxfp4_zero_guard(block, kqs, weight_exponent, scale_half_bits):
    """The four 32-bit words tested in mmvq.cu, with its finite-scale guards.

    kqs is the 32-bit-word offset into one 32-byte payload. Equal zero bytes
    correspond to OR of the four int words being zero, independent of byte order.
    This predicate alone does not establish output bit parity.
    """
    payload_masks(block, 32)
    if len(block) != 32 or kqs not in (0, 2):
        raise ValueError('expected one block and kqs 0 or 2')
    uint(weight_exponent, 'weight exponent', 255)
    uint(scale_half_bits, 'scale bits', 65535)
    selected = [block[4*(kqs+w)+b] for w in (0, 1, 4, 5) for b in range(4)]
    return not any(selected) and weight_exponent <= 239 and scale_half_bits & 0x7c00 != 0x7c00


def route_analysis(routes, rows, experts=512, tile=16):
    """Rows: one actual Q8_1 byte vector per token, routes: expert IDs per token.

    Duplicate routes are counted as distinct assignments; mask union deduplicates
    their shared token payload. All rows must have the same complete block count.
    """
    uint(experts, 'experts')
    if not experts or not routes or len(routes) != len(rows):
        raise ValueError('rows/routes mismatch')
    if not rows[0] or len(rows[0]) % 32:
        raise ValueError('invalid payload width')
    width = len(rows[0])
    memberships = defaultdict(list)
    counts = [0] * experts
    for token, (route, row) in enumerate(zip(routes, rows)):
        if not isinstance(route, list) or not route or len(row) != width:
            raise ValueError('invalid routes or payload shape')
        payload_masks(row, 32)
        for expert in route:
            uint(expert, 'expert', experts - 1)
            counts[expert] += 1
            memberships[expert].append(token)
    groups = {}
    for g in (2, 16, 32, 'paired_16'):
        if g == 'paired_16':
            masks = [tuple(bool(row[b+i] or row[b+i+16])
                           for b in range(0, width, 32) for i in range(16)) for row in rows]
            group_count = width // 2
        else:
            masks = [payload_masks(row, g) for row in rows]
            group_count = width // g
        assigned_nonempty = sum(sum(masks[t]) for ids in memberships.values() for t in ids)
        union_nonempty = 0
        union_possible = 0
        union_hist = Counter()
        for ids in memberships.values():
            union = [any(masks[t][i] for t in ids) for i in range(group_count)]
            n = sum(union)
            union_nonempty += n
            union_possible += len(union)
            union_hist[n] += 1
        groups[str(g)] = {'per_assignment_nonempty': assigned_nonempty,
                          'per_assignment_possible': sum(counts) * group_count,
                          'per_expert_union_nonempty': union_nonempty,
                          'per_expert_union_possible': union_possible,
                          'expert_union_nonempty_histogram': dict(sorted(union_hist.items()))}
    return {'counts_by_expert': counts, 'multiplicity_histogram': dict(sorted(Counter(c for c in counts if c).items())),
            'tile': tile_counts(counts, tile), 'payload_width': width, 'groups': groups}


def gdp_layout(h, d, v, r, tokens, element_bytes, input_width, q8_block_bytes):
    """Logical contiguous Q/K/V concat and potential packed-input storage sizes.

    h=groups, d=state width/group, v=value width/group, r=updates.
    Not actual tensor strides, dispatch, traffic, or evidence of repeated packing.
    """
    vals = (h, d, v, r, tokens, element_bytes, input_width, q8_block_bytes)
    if any(type(x) is not int or x <= 0 for x in vals) or input_width % 32:
        raise ValueError('invalid dimensions')
    q, k, value = h*d, h*d*r, h*v*r
    channels = q+k+value
    packed = (input_width // 32) * q8_block_bytes * tokens
    return {'q_elements': q, 'k_elements': k, 'v_elements': value,
            'q_offset_bytes': 0, 'k_offset_bytes': q*element_bytes,
            'v_offset_bytes': (q+k)*element_bytes,
            'token_stride_bytes': channels*element_bytes,
            'output_bytes': channels*tokens*element_bytes,
            'packed_input_once_bytes': packed, 'packed_input_thrice_bytes': 3*packed}


def main():
    if len(sys.argv) != 1:
        raise SystemExit('Pass JSON on stdin; fields routes, rows, optional experts and tile')
    try:
        obj = json.load(sys.stdin)
        result = route_analysis(obj['routes'], obj['rows'], obj.get('experts', 512), obj.get('tile', 16))
        print(json.dumps(result, indent=2))
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        raise SystemExit('Invalid input') from None

if __name__ == '__main__':
    main()
