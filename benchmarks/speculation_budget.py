"""Speculation cycle budget and bounded observed sample aggregation.

Conditional acceptance by position is a hypothetical input, never inferred
from aggregate draft acceptance. Observed dual-cycle markers sample only
the first three committed cycles per arm/request, not the whole session.
"""
import math
from collections import defaultdict,Counter
from runtime_evidence import context_band

TARGETS=(50,60,80)

def budget(conditional,*,ar_ms,verify_ms,draft_ms,other_ms):
    if not isinstance(conditional,(list,tuple)) or not 1<=len(conditional)<=7:
        raise ValueError("one to seven conditional prefix probabilities")
    if any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=1 for x in conditional):
        raise ValueError("invalid conditional probability")
    costs=(ar_ms,verify_ms,draft_ms,other_ms)
    if any(type(x) not in (int,float) or not math.isfinite(x) or x<0 for x in costs) or ar_ms<=0 or verify_ms<=0:
        raise ValueError("invalid cycle costs")
    survival=1.;expected=0.;distribution=[]
    for p in conditional:
        distribution.append(survival*(1-p));survival*=p;expected+=survival
    distribution.append(survival)
    emitted=1+expected # ordinary full nonterminal verifier cycle
    total=verify_ms+draft_ms+other_ms
    if not math.isfinite(total):raise ValueError("nonfinite cycle")
    rate=1000*emitted/total
    if not math.isfinite(rate):raise ValueError("nonfinite rate")
    return dict(schema=1,state="HYPOTHETICAL_CYCLE_BUDGET_ONLY",width=len(conditional),
        accepted_prefix_distribution=distribution,expected_accepted=expected,expected_emitted=emitted,
        expected_rejected=len(conditional)-expected,cycle_ms=total,ar_ms=ar_ms,illustrative_net_tps=rate,
        illustrative_speedup=rate/(1000/ar_ms),break_even_cycle_ms=emitted*ar_ms,
        break_even_extra_ms=emitted*ar_ms-verify_ms,
        target_cycle_ms={str(t):emitted*1000/t for t in TARGETS},
        limitations=["Assumes fixed full proposals, exact prefix acceptance probabilities, one target bonus/correction, no terminal/cancel/truncation.",
                     "All costs supplied as cycle wall time components; include inactive-drafter maintenance and rollback. No measured model or GPU performance."])

class DualCycleEvidence:
    def __init__(self):self.groups=defaultdict(Counter)
    def consume(self,owner,width,proposed,accepted,emitted,ctx,us):
        key=(context_band(ctx),owner,width)
        g=self.groups[key]
        g.update(samples=1,proposed=proposed,accepted=accepted,emitted=emitted,wall_us=us,
                 empty_proposal=int(owner!=0 and proposed==0),short_proposal=int(owner!=0 and 0<proposed<width))
    def summary(self):
        rows=[]
        for (band,owner,width),g in sorted(self.groups.items()):
            rows.append(dict(context_start_upper_bound=band,owner=owner,width=width,**g,
                weighted_sampled_output_tps=1e6*g["emitted"]/g["wall_us"],
                sample_acceptance_fraction=g["accepted"]/g["proposed"] if g["proposed"] else None,
                mean_emitted_per_sample=g["emitted"]/g["samples"],
                mean_cycle_ms=g["wall_us"]/g["samples"]/1000,
                mean_target_cycle_budget_ms={str(t):1000*g["emitted"]/g["samples"]/t for t in TARGETS}))
        return dict(state="BOUNDED_COMMITTED_CYCLE_SAMPLES_ONLY",groups=rows,
            limitations=["Native marker samples first three committed cycles per arm per request; group totals are not full-run counters or representative samples.",
                         "ctx is cycle-start position (first), unlike final/progress context-end bands.",
                         "Wall time includes native cycle bookkeeping, not isolated GPU kernel times. No scheduler ranking, cross-mode parity or speedup claim.",
                         "Duplicate/copied logs and multiple sessions can mix samples. No raw text or paths."])
