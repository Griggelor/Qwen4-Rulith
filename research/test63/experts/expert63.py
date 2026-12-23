"""E0 offline aggregation. Never logs or returns expert identities."""
from collections import Counter


def summarize(rows):
    """Aggregate 1..4 rows of exactly ten integer expert IDs in [0, 512)."""
    if not isinstance(rows, (list, tuple)) or not 1 <= len(rows) <= 4:
        raise ValueError('expected 1..4 rows')
    counts = Counter()
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) != 10:
            raise ValueError('expected exactly 10 routes per row')
        for expert in row:
            if type(expert) is not int or not 0 <= expert < 512:
                raise ValueError('expert id out of range')
            counts[expert] += 1
    hist = [0] * (len(rows)*10 + 1)
    for multiplicity in counts.values():
        hist[multiplicity] += 1
    return {'tokens': len(rows), 'routes': sum(counts.values()),
            'unique_experts': len(counts), 'multiplicity_histogram': hist}
