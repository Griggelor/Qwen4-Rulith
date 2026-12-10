"""Strict complete-grid evidence for the three-arm combined QSA pipeline.

Reference is the two *direct* prototype kernels, not the original GGML
nineteen-operation chain. Mutation evidence is declared by the probe.
"""
import argparse,json,math,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion
from expert_plan_report import NUM
from qsa_metadata_report import BLOCKS,WIDTH,PADDED

LINE=re.compile(r"Q4R_QSA_PIPELINE synthetic=1 pass=1 mutation_epochs=4 blocks=(8192|50000|65536) queries=([1-8]) style=([0-3]) replay=([01]) arm=([0-2]) median_ms=("+NUM+r") min_ms=("+NUM+r") max_ms=("+NUM+r")$")
EXPECTED={(nb,q,s,r,a) for nb in BLOCKS for q in range(1,9) for s in range(4) for r in range(2) for a in range(3)}
NAMES=("per_cell_then_metadata","grouped_then_metadata","grouped_combined")

def work(q,visible_blocks=None):
    if type(q) is not int or not 1<=q<=8:raise ValueError("invalid query count")
    total=q*512
    if visible_blocks is None:visible_blocks=total
    if type(visible_blocks) is not int or not 0<=visible_blocks<=total:raise ValueError("invalid visible block count")
    cells=total*4
    tail=q*3
    # Per-cell path always evaluates cell value in expanded_at; one block ID
    # and score expression per cell. Grouped path evaluates block and score
    # once, and only evaluates cell payload for visible blocks.
    a_exp=16*cells+8*tail
    b_exp=8*total+16*visible_blocks+4*cells+8*tail
    meta=4*q*WIDTH+6*q*PADDED
    # Combined path writes same selection; metadata no longer reads it.
    values=(a_exp+meta,b_exp+meta,b_exp+6*q*PADDED)
    return dict(queries=q,visible_blocks=visible_blocks,total_selected_blocks=total,
        logical_read_write_bytes=dict(zip(NAMES,values)),
        source_kernel_launches=dict(zip(NAMES,(2,2,1))),
        basis="SOURCE_EXPRESSION_COUNTS_ONLY_NO_DRAM_OR_GGML_DISPATCH_INFERENCE")

def parse(lines):
    rows={}
    for line in lines:
        if "Q4R_QSA_PIPELINE" not in line:continue
        m=LINE.fullmatch(line.strip())
        if not m:raise ValueError("invalid pipeline marker or missing mutation evidence")
        raw=m.groups();key=tuple(map(int,raw[:5]))
        if key not in EXPECTED or key in rows:raise ValueError("unexpected or duplicate pipeline cell")
        med,lo,hi=map(float,raw[5:])
        if not all(math.isfinite(x) and x>0 for x in (med,lo,hi)) or not lo<=med<=hi:
            raise ValueError("invalid pipeline timing interval")
        rows[key]=(med,lo,hi)
    if set(rows)!=EXPECTED:raise ValueError("incomplete pipeline timing grid")
    groups=[]
    for nb,q,s,r in sorted({k[:4] for k in EXPECTED}):
        ref=rows[nb,q,s,r,0]
        arms=[]
        for a,name in enumerate(NAMES):
            med,lo,hi=rows[nb,q,s,r,a]
            ratio=ref[0]/med
            if not math.isfinite(ratio):raise ValueError("nonfinite timing ratio")
            arms.append(dict(arm=name,median_ms=med,min_ms=lo,max_ms=hi,
                reference_over_arm_median_ratio=ratio,observed_range_relation="reference" if a==0 else
                    "arm_range_below_reference" if hi<ref[1] else "arm_range_above_reference" if lo>ref[2] else "overlap_or_touch"))
        groups.append(dict(block_keys=nb,queries=q,style=s,execution="graph_replay" if r else "direct",arms=arms,
            all_visible_logical_hypothesis=work(q),all_masked_logical_hypothesis=work(q,0)))
    return dict(schema=1,state="SYNTHETIC_QSA_PIPELINE_REVIEW_REQUIRED",complete_cells=len(rows),groups=groups,
        limitations=["Declared complete probe grid and four mutation epochs are not authenticated GPU evidence.",
            "Reference is direct per-cell expansion plus direct metadata, NOT original staged GGML.",
            "Actual visibility fraction, compiler code generation, cache traffic and full inference not measured by this report.",
            "Direct and graph replay remain separate; observed ranges are not confidence intervals."])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    result=summarize_file(a.log,parse);require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
