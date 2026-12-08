"""Offline admission for an independently measured, exact GPU+NPU split.

This does not run XRT, authenticate evidence or activate inference. It rejects
incomplete evidence and recommends only a follow-up hardware qualification.
Compare output columns (not split-K reductions) of one original Q8_0 product.
All durations are wall-clock from activation-ready to final GPU-visible output.
"""
import argparse
import json
import math
import re
import statistics
from pathlib import Path

IDENTITY=("engine_sha256","model_sha256","tensor_sha256","activation_sha256",
          "baseline_config_sha256","driver_sha256","npu_design_sha256")
REQUIRED_STAGES=("pack","submit","gpu","npu","sync","join")

def valid_hash(s):
    return isinstance(s,str) and re.fullmatch(r"[a-f0-9]{64}",s) is not None

def integer(v):
    return type(v) is int

def positive(v):
    return type(v) in (int,float) and 0<v<=1e9 and math.isfinite(v)

def nonnegative(v):
    return type(v) in (int,float) and 0<=v<=1e9 and math.isfinite(v)

def p90(values):
    return sorted(values)[math.ceil(.9*len(values))-1]

def evaluate(e):
    def blocked(reason):
        return {"schema":1,"state":"BLOCKED","reason":reason}
    if not isinstance(e,dict) or e.get("schema")!=1:
        return blocked("schema")
    if any(not valid_hash(e.get(k)) for k in IDENTITY):
        return blocked("missing exact identity")
    if e.get("architecture")!="gfx1151" or e.get("npu_arch")!="XDNA2" or e.get("weight_type")!="Q8_0":
        return blocked("unsupported target")
    if e.get("arithmetic")!="baseline_bitwise" or e.get("weight_codes_unchanged") is not True:
        return blocked("arithmetic not exact")
    if e.get("mode")!="prefill" or e.get("split_axis")!="output_columns":
        return blocked("unsupported partition")
    m,k,n,split=(e.get(v) for v in ("m","k","n","npu_columns"))
    if not all(integer(v) for v in (m,k,n,split)):
        return blocked("shape types")
    if not (128<=m<=4096 and 32<=k<=32768 and k%32==0 and 256<=n<=65536
            and 0<split<n and split%128==0 and (n-split)%128==0):
        return blocked("shape/alignment")
    # Require explicit adjacent ownership, complete non-overlapping outputs.
    if e.get("gpu_range")!=[0,n-split] or e.get("npu_range")!=[n-split,n]:
        return blocked("column ownership")
    if any(e.get(k) is not True for k in ("gpu_visible_output","coherence_checked","separate_output_owners",
                                         "synchronization_checked","no_context_switch","no_faults")):
        return blocked("missing coherence/synchronization evidence")
    extra,limit=e.get("peak_extra_bytes"),e.get("extra_byte_budget")
    if not integer(extra) or not integer(limit) or not 0<=extra<=limit<=512*1024**2:
        return blocked("memory budget")
    # Require raw candidate measurements, not estimated sums of overlapping
    # device timings. Durations include copies, packing and final visibility.
    runs=e.get("runs")
    if not isinstance(runs,list) or not 5<=len(runs)<=100:
        return blocked("need 5..100 paired trials")
    baseline=[];candidate=[];speeds=[]
    expected=None
    for run in runs:
        if not isinstance(run,dict) or run.get("fault") is not False:
            return blocked("fault or malformed trial")
        b,c=run.get("baseline_ms"),run.get("split_ms")
        if not positive(b) or not positive(c):
            return blocked("invalid end-to-end latency")
        h1,h2=run.get("baseline_output_sha256"),run.get("split_output_sha256")
        if not valid_hash(h1) or h1!=h2 or (expected is not None and h1!=expected):
            return blocked("bitwise output parity")
        expected=h1
        stages=run.get("stages_ms")
        if not isinstance(stages,dict) or set(stages)!=set(REQUIRED_STAGES) or not all(nonnegative(x) for x in stages.values()):
            return blocked("missing stage measurements")
        # At minimum, both devices executed; all measured individual stages
        # are bounded by the encompassing wall-clock interval.
        if not positive(stages["gpu"]) or not positive(stages["npu"]) or max(stages.values())>c:
            return blocked("inconsistent stage timing")
        baseline.append(b);candidate.append(c);speeds.append(b/c)
    mb,mc=statistics.median(baseline),statistics.median(candidate)
    speed=statistics.median(speeds)
    report={"schema":1,"state":"HARDWARE_FOLLOWUP_ONLY","trials":len(runs),
            "baseline_median_ms":mb,"split_median_ms":mc,"paired_median_speedup":speed,
            "baseline_p90_ms":p90(baseline),"split_p90_ms":p90(candidate),
            "npu_columns":split,"peak_extra_bytes":extra,
            "limitation":"Evidence is caller-supplied; not independently authenticated or a production admission."}
    if speed<1.05 or mc>mb/1.05 or p90(candidate)>p90(baseline):
        report.update(state="REJECT_PERFORMANCE",reason="less than 5% median gain or p90 regression")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("evidence",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    result=evaluate(json.loads(a.evidence.read_text(encoding="utf-8")))
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print(result["state"])

if __name__=="__main__":
    main()
