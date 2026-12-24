"""Offline CPU reference for online, per-response kernel ridge drafting.

Independent implementation, after Hammal, Zweigenbaum & Corro, arXiv:2612.35758v1,
sections 3-4 and 6.1. The auxiliary fixed-subset logit targets are our extension.
No runtime integration, model loader, conversation storage or user log inputs.
"""
from dataclasses import dataclass
import numpy as np


def matrix(x, width=None):
    a = np.asarray(x, dtype=np.float64)
    if a.ndim != 2 or not a.size or (width is not None and a.shape[1] != width):
        raise ValueError("matrix shape")
    if not np.isfinite(a).all():
        raise ValueError("nonfinite matrix")
    return a


def ids(tokens, size):
    a = np.asarray(tokens)
    if a.ndim != 1 or a.dtype.kind not in 'iu' or not len(a) or (a < 0).any() or (a >= size).any():
        raise ValueError("token range")
    return a


def energy(x):
    return np.einsum("ij,ij->i", x, x)


@dataclass(frozen=True)
class Scales:
    beta: float
    sigma2: float
    alpha: float

    @classmethod
    def calibrate(cls, hidden, prompt, embedding):
        # Statistics use the entire prompt, including rows later evicted from the fit.
        token_power = energy(embedding).mean()
        if token_power <= 0 or len(hidden) < 2:
            raise ValueError("insufficient prompt or empty embedding")
        beta = np.sqrt(energy(hidden).mean() / token_power)
        z = np.column_stack((hidden[:-1], beta * embedding[prompt[1:]]))
        sigma2 = energy(z - z.mean(axis=0)).mean()
        alpha = energy(z).mean()
        if min(beta, sigma2, alpha) <= 0 or not np.isfinite([beta, sigma2, alpha]).all():
            raise ValueError("degenerate calibration")
        return cls(beta, sigma2, alpha)

    def kernel(self, left, right):
        dot = left @ right.T
        dist2 = energy(left)[:, None] + energy(right)[None, :] - 2 * dot
        # Roundoff can make the distance to the very same vector slightly negative.
        return dot + self.alpha * np.exp(-np.maximum(dist2, 0) / (2 * self.sigma2))


def solve_spd(a, rhs):
    l = np.linalg.cholesky((a + a.T) / 2)
    return np.linalg.solve(l.T, np.linalg.solve(l, rhs))


class Draft:
    """One response. Parent and child inputs must be actual target activations.

    Optional score rows must contain true target logits on a fixed list of IDs,
    before temperature, penalties or other sampling transforms. For a single
    proposed token, scores_only avoids maintaining hidden-output coefficients.
    """
    def __init__(self, embedding, prompt, hidden, *, budget=None, ridge=100.,
                 shortlist=None, scores=None, scores_only=False):
        self.emb = matrix(embedding)
        vocab, self.h = self.emb.shape
        self.budget = 2 * self.h if budget is None else budget
        if type(self.budget) is not int or self.budget < 2 or not np.isfinite(ridge) or ridge <= 0:
            raise ValueError("budget or ridge")
        self.ridge = float(ridge)
        self.subset = None
        if shortlist is not None:
            self.subset = ids(shortlist, vocab).copy()
            if len(set(self.subset)) != len(self.subset):
                raise ValueError("duplicate shortlist ID")
            self.subset.flags.writeable = False
        elif scores_only:
            raise ValueError("empty shortlist")
        self.scores_only = scores_only
        prompt = ids(prompt, vocab)
        hidden = matrix(hidden, self.h)
        if len(hidden) != len(prompt):
            raise ValueError("prompt length")
        self.scales = Scales.calibrate(hidden, prompt, self.emb)
        start = max(1, len(prompt) - self.budget // 2)
        self.z = self._inputs(hidden[start-1:-1], prompt[start:])
        targets = self._outputs(hidden, scores)[start:]
        n = len(self.z)
        self.accepted = np.ones(n, dtype=bool)
        self.p = solve_spd(self.scales.kernel(self.z, self.z) + self.ridge*np.eye(n), np.eye(n))
        self.c = self.p @ targets

    def _inputs(self, parent, tokens):
        tokens = ids(tokens, len(self.emb))
        parent = matrix(parent, self.h)
        if len(tokens) != len(parent):
            raise ValueError("edge count")
        return np.column_stack((parent, self.scales.beta * self.emb[tokens]))

    def _outputs(self, child, scores):
        if self.subset is None:
            if scores is not None:
                raise ValueError("scores without shortlist")
            return child
        scores = matrix(scores, len(self.subset))
        if len(scores) != len(child):
            raise ValueError("score count")
        return scores if self.scores_only else np.column_stack((child, scores))

    def predict(self, parent, tokens):
        z = self._inputs(parent, tokens)
        result = self.scales.kernel(z, self.z) @ self.c
        if not np.isfinite(result).all():
            raise ValueError("nonfinite prediction")
        hidden = None if self.scores_only else result[:, :self.h]
        scores = None if self.subset is None else result[:, -len(self.subset):]
        return hidden, scores

    def verify(self, previous, parents, tokens, hidden, accepted, scores=None):
        """Learn after verification. Row 0 is the already sampled root.

        Other rows name a preceding parent row. accepted is a Boolean path
        including the root. A sampled bonus has no true feature yet and becomes
        the root of the next step. The caller must bind rows to the same context.
        """
        previous = matrix(previous, self.h)
        hidden = matrix(hidden, self.h)
        n = len(hidden)
        parents = np.asarray(parents)
        mask = np.asarray(accepted)
        if (len(previous) != 1 or parents.shape != (n,) or parents.dtype.kind != 'i'
                or parents[0] != -1 or mask.shape != (n,) or mask.dtype.kind != 'b' or not mask[0]):
            raise ValueError("root or path")
        last = 0
        for i in range(1, n):
            if not 0 <= parents[i] < i or (mask[i] and parents[i] != last):
                raise ValueError("not a verified path")
            if mask[i]:
                last = i
        parent = np.vstack((previous, hidden[parents[1:]]))
        new_z = self._inputs(parent, tokens)
        targets = self._outputs(hidden, scores)
        keep_mask = np.concatenate((self.accepted, mask))
        a = np.flatnonzero(keep_mask)[-(self.budget//2):]
        b = np.flatnonzero(~keep_mask)[-(self.budget-len(a)):]
        keep = np.sort(np.concatenate((a, b)))
        remove = np.setdiff1d(np.arange(len(keep_mask)), keep)
        # Block extension of the previous inverse and its fitted coefficients.
        cross = self.scales.kernel(self.z, new_z)
        top = self.p @ cross
        schur = self.scales.kernel(new_z, new_z) + self.ridge*np.eye(n) - cross.T @ top
        lift = np.vstack((top, -np.eye(n)))
        gain = solve_spd(schur, lift.T).T
        p = np.pad(self.p, ((0, n), (0, n))) + gain @ lift.T
        c = np.pad(self.c, ((0, n), (0, 0))) - gain @ (targets - cross.T @ self.c)
        # Evict from either FIFO. Form intermediates explicitly for auditability.
        if len(remove):
            columns = p[:, remove]
            gain = solve_spd(columns[remove], columns.T).T
            p -= gain @ columns.T
            c -= gain @ c[remove]
        p, c = p[np.ix_(keep, keep)], c[keep]
        if not np.isfinite(p).all() or not np.isfinite(c).all():
            raise ValueError("nonfinite update")
        self.z = np.vstack((self.z, new_z))[keep]
        self.accepted = keep_mask[keep]
        self.p, self.c = (p + p.T) / 2, c


def proposal(scores, subset, vocab, temperature):
    """Expand a draft distribution to the target vocabulary. Never filter p."""
    subset = ids(subset, vocab)
    x = matrix(scores, len(subset))
    if len(x) != 1 or len(set(subset)) != len(subset) or not np.isfinite(temperature) or temperature <= 0:
        raise ValueError("sampling configuration")
    weights = np.exp((x[0] - x.max()) / temperature)
    q = np.zeros(vocab)
    q[subset] = weights / weights.sum()
    q.flags.writeable = False
    return q


def verify_law(p, q):
    """Single-chain first-step contributions to the output distribution.

    The return values are per-ID acceptance probability, total rejection
    probability and the conditional correction distribution (or None).
    """
    p, q = np.asarray(p, dtype=float), np.asarray(q, dtype=float)
    if p.ndim != 1 or q.shape != p.shape:
        raise ValueError("distribution shape")
    for d in (p, q):
        if (d < 0).any() or not np.isfinite(d).all() or abs(d.sum()-1.) > 1e-12:
            raise ValueError("invalid distribution")
    retained = np.minimum(p, q)
    accept = np.divide(retained, q, out=np.zeros_like(p), where=q > 0)
    residual = p - retained
    remainder = residual.sum()
    return accept, remainder, residual / remainder if remainder > 0 else None


def state_bytes(h, budget, targets):
    """Persistent FP64 payload only, excluding temporary buffers and the model."""
    return 8 * budget * (2*h + budget + targets)
