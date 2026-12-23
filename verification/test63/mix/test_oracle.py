"""Exact rational linear rejection oracle, including delta proposals."""
from fractions import Fraction as F


def output(p, q):
    assert sum(p.values()) == sum(q.values()) == 1
    ids = set(p) | set(q)
    p = {i: p.get(i, F(0)) for i in ids}
    q = {i: q.get(i, F(0)) for i in ids}
    residual = {i: max(F(0), p[i] - q[i]) for i in ids}
    mass = sum(residual.values())
    rejected = sum(max(F(0), q[i] - p[i]) for i in ids)
    assert rejected == mass
    return {i: min(p[i], q[i]) + (rejected * residual[i] / mass if mass else 0) for i in ids}


def test_cases():
    cases = [
        ({0:F(1,2),1:F(1,2)}, {0:F(1),1:F(0)}),  # forced correction
        ({0:F(1)}, {1:F(1)}),  # disjoint and proposed id absent from target
        ({0:F(1,3),1:F(2,3)}, {0:F(1,3),1:F(2,3)}),
        ({'EOS':F(1,5), 1:F(4,5)}, {'EOS':F(1)}),
        ({0:F(1,10**12),1:F(1)-F(1,10**12)}, {0:F(1)}),
    ]
    for p,q in cases:
        assert output(p,q) == {i:p.get(i,F(0)) for i in p.keys() | q.keys()}
    # Reusing an ID in a second position is a new conditional draw, not a
    # license to reuse the first position's target or proposal probabilities.
    assert output({0:F(1,4),1:F(3,4)}, {0:F(1)})[0] == F(1,4)
    assert output({0:F(3,4),1:F(1,4)}, {0:F(1)})[0] == F(3,4)

if __name__ == '__main__':
    test_cases()
