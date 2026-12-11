"""Explicit serial-cycle scenarios for the 50/60/80 output t/s targets.

No automatic conversion of GPU timeline categories, synthetic kernel timings
or context length into per-token latency. Components must be mutually
exclusive cycle-wall contributions supplied as hypothetical inputs.
"""
import argparse,json,math
from pathlib import Path
from speculation_budget import budget,TARGETS
from expert_payload import project,q8_bytes,SHAPES,EXPERTS,LAYERS

STAGES=("qsa","attention_other","moe_routed","dense_ple","hc_gdn","draft","restore","other")
def numeric(x,lo,hi):
    return type(x) in (int,float) and math.isfinite(x) and lo<=x<=hi

def evaluate(*,stage_ms,conditional,verify_rows,speedups=None):
    if not isinstance(stage_ms,dict) or set(stage_ms)!=set(STAGES) or any(
            not numeric(v,0,1e6) for v in stage_ms.values()):
        raise ValueError("supply every disjoint cycle component, finite and nonnegative")
    if not isinstance(conditional,(list,tuple)) or len(conditional)>7 or any(
            not numeric(p,0,1) for p in conditional):
        raise ValueError("invalid conditional acceptance")
    if type(verify_rows) is not int or not 1<=verify_rows<=8:
        raise ValueError("explicit target verification rows required")
    if not conditional and (verify_rows!=1 or stage_ms["draft"]!=0):
        raise ValueError("AR scenario uses one target row and no draft cost")
    if speedups is None:speedups={}
    if not isinstance(speedups,dict) or not set(speedups)<=set(STAGES) or any(
            not numeric(v,.001,1000) for v in speedups.values()):
        raise ValueError("invalid explicit component speedup")
    total=math.fsum(stage_ms.values())
    if not total>0:raise ValueError("positive cycle wall time required")
    if conditional:
        # Only prefix survival arithmetic reused here. The budget helper's
        # required AR reference is not interpreted as an observed AR rate.
        emitted=budget(conditional,ar_ms=total,verify_ms=total,draft_ms=0,other_ms=0)["expected_emitted"]
    else:emitted=1.0
    candidate={k:stage_ms[k]/speedups.get(k,1) for k in STAGES}
    cand_total=math.fsum(candidate.values())
    if not math.isfinite(cand_total) or cand_total<=0:
        raise ValueError("invalid candidate cycle")
    rows=[]
    for target in TARGETS:
        deadline=1000*emitted/target
        deficit=max(0.,total-deadline)
        required=[]
        for k in STAGES:
            cost=stage_ms[k];remaining=math.fsum(v for j,v in stage_ms.items() if j!=k)
            # If already on target no acceleration required. Otherwise the
            # limit (zero component time) must strictly beat the deadline
            # for a finite speedup to suffice.
            if deficit==0:state="ALREADY_WITHIN_BUDGET";factor=1.
            elif remaining>=deadline or cost==0:state="NO_FINITE_SINGLE_STAGE_SOLUTION";factor=None
            else:
                state="FINITE_SINGLE_STAGE_SOLUTION"
                factor=cost/(deadline-remaining)
                if not math.isfinite(factor):raise ValueError("nonfinite required speedup")
            required.append(dict(stage=k,baseline_ms=cost,other_ms=remaining,
                maximum_fraction_of_deficit_removed=min(1.,cost/deficit) if deficit else None,
                single_stage_required_speedup=factor,state=state))
        rows.append(dict(target_output_tps=target,allowed_cycle_ms=deadline,
            baseline_deficit_ms=deficit,baseline_cycle_reduction_fraction=deficit/total,
            candidate_deficit_ms=max(0.,cand_total-deadline),
            candidate_within_hypothetical_budget=cand_total<=deadline,
            single_stage_requirements=required))
    per_expert=sum(q8_bytes(SHAPES[x])//EXPERTS for x in ("gate","up","down"))
    payload=project([per_expert]*LAYERS,widths=(verify_rows,))["scenarios"][0]
    # Explicit row count is an independent scenario input, not inferred
    # from occupied context, proposed tokens or prefix acceptance.
    logical=dict(target_rows_per_cycle=verify_rows,expected_emitted=emitted,
         no_reuse_bytes_per_output=payload["no_reuse_logical_bytes"]/emitted,
         perfect_in_batch_min_bytes_per_output=payload["perfect_in_batch_reuse_min_bytes"]/emitted,
         uniform_independent_bytes_per_output=payload["uniform_expected_unique_payload_bytes"]/emitted,
         perfect_in_batch_max_bytes_per_output=payload["perfect_in_batch_reuse_max_bytes"]/emitted)
    result=dict(schema=1,state="HYPOTHETICAL_SERIAL_CYCLE_BUDGET_ONLY",
        conditional_prefix_probabilities=list(conditional),expected_emitted=emitted,
        baseline=dict(stage_ms=stage_ms,cycle_ms=total,output_tps=1000*emitted/total),
        candidate=dict(stage_ms=candidate,cycle_ms=cand_total,output_tps=1000*emitted/cand_total,
                       speedup=total/cand_total),
        targets=rows,logical_routed_payload=logical,
        limitations=["Disjoint serial cycle-wall costs and speedups are hypothetical; no overlapping stage sums, no GPU timeline auto-attribution.",
                     "Same full nonterminal proposal width, acceptance and target rows in baseline and candidate. No terminal/cancel/truncation or changing routing modeled.",
                     "Explicit target rows are not proposed or accepted tokens; no context-to-QSA geometry inference.",
                     "Routed Q8 expert payload is logical weight traffic only. Uniform routing is hypothetical and excludes shared/attention/PLE/draft and actual cache/DRAM behavior.",
                     "Not a model performance prediction, hardware qualification, or automatic scheduler selection."])
    # Avoid exposing infinities from extreme but formally finite inputs.
    json.dumps(result,allow_nan=False)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scenario",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    if a.scenario.stat().st_size>64*1024:raise ValueError("scenario too large")
    obj=json.loads(a.scenario.read_text(encoding="utf-8"))
    if not isinstance(obj,dict):raise ValueError("scenario object required")
    result=evaluate(**obj)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
