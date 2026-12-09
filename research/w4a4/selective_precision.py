"""Calibration/selection/evaluation separated mixed precision research.

Group-local fits are trained on the fit split, then frozen. Independent
selection rows gate rescaling and rank INT8 protection. Held-out rows
are only evaluated after all decisions. No native model format or GPU
performance claim.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from calibrate import (validate,quantize,dot,sqnorm,metrics,layout_bytes,
                       synthetic,GROUPS,BUDGETS)
from rescale_study import fit_group,evaluate_group

SCALE_MARGIN=.05
MAX_SPLIT_ELEMENTS=4*1024*1024
MAX_RESIDUAL_BYTES=128*1024**2

def split_calibration(cal):
    if cal.shape[0]<16:
        raise ValueError("at least 16 independent calibration rows required")
    # Interleaved to reduce sensitivity to contiguous corpus ordering.
    # Independence of actual corpus samples is still caller's obligation.
    return cal[::2].copy(),cal[1::2].copy()

def fit_choices(w,fit,select):
    base,scaled=fit_group(w,fit)
    ref=select@w.T
    b=evaluate_group(base,select);s=evaluate_group(scaled,select)
    eb,es=sqnorm(b-ref),sqnorm(s-ref)
    # Strict improvement (including zero-reference cases), and nontrivial
    # scale vector. No evaluation tensor or data enters this function.
    use=bool(np.any(scaled["scale"]!=1) and eb>0 and es<(1-SCALE_MARGIN)*eb)
    return base,scaled,scaled if use else base,use

def mixed_order(errors,deltas):
    """Greedy full-output residual replacement in FP64 for selection only."""
    if len(errors)!=len(deltas) or not errors:raise ValueError("invalid residuals")
    shape=errors[0].shape
    if any(x.shape!=shape for x in (*errors,*deltas)):
        raise ValueError("residual shapes differ")
    residual=np.zeros(shape,np.float64)
    for x in errors:residual+=x
    # Every candidate has the same incremental W/A payload bytes.
    # Use delta norm + cross term, including cancellation with all
    # previously selected groups. Re-evaluate the residual after each.
    norms=[sqnorm(x) for x in deltas]
    remaining=set(range(len(deltas)));order=[]
    while remaining:
        j=min(remaining,key=lambda i:(norms[i]+2*float(np.sum(residual*deltas[i],dtype=np.float64)),i))
        residual+=deltas[j];remaining.remove(j);order.append(j)
    return order

def study_group(w,fit,select,held,g):
    m,k=w.shape;ng=k//g;n=held.shape[0]
    if k%g:raise ValueError("group alignment")
    # Bound stored FP64 errors and deltas. Real large-layer experiments
    # need chunked/streamed selection, not unbounded O(G*N*M) memory.
    if 2*ng*select.shape[0]*m*8>MAX_RESIDUAL_BYTES:
        raise ValueError("selection residual workspace exceeds research limit")
    frozen=[];err=[];delta=[];scaled_count=0;local_scores=[]
    for j in range(ng):
        sl=slice(j*g,(j+1)*g);ww,ff,ss=w[:,sl],fit[:,sl],select[:,sl]
        base,scaled,chosen,use=fit_choices(ww,ff,ss)
        scaled_count+=use
        w8,s8=quantize(ww,8);a8,sa8=quantize(ss,8)
        ref=ss@ww.T
        low=evaluate_group(chosen,ss);high=dot(w8,s8,a8,sa8)
        lo=low.astype(np.float64)-ref;hi=high.astype(np.float64)-ref
        err.append(lo);delta.append(high.astype(np.float64)-low)
        local_scores.append(sqnorm(lo)-sqnorm(hi))
        frozen.append((base,scaled,chosen,use,w8,s8))
    ranked=sorted(range(ng),key=lambda j:(-local_scores[j],j))
    greedy=mixed_order(err,delta)
    counts=sorted(set(int(round(ng*b)) for b in BUDGETS))
    policies={name:{c:set(order[:c]) for c in counts}
              for name,order in (("local",ranked),("full_residual",greedy))}
    # All choices have been frozen. Held-out data may only enter below.
    refs=[np.zeros((x.shape[0],m),np.float32) for x in (select,held)]
    variants={v:[np.zeros_like(x) for x in refs]
              for v in ("w8a8","base_fit_only","ungated_rescaled","gated")}
    mixes={name:{c:[np.zeros_like(x) for x in refs] for c in counts} for name in policies}
    for j,(base,scaled,chosen,use,w8,s8) in enumerate(frozen):
        sl=slice(j*g,(j+1)*g);ww=w[:,sl]
        for i,data in enumerate((select,held)):
            a=data[:,sl];refs[i]+=a@ww.T
            a8,sa8=quantize(a,8);high=dot(w8,s8,a8,sa8)
            lo=evaluate_group(chosen,a)
            vals=(high,evaluate_group(base,a),evaluate_group(scaled,a),lo)
            for mode,value in zip(variants,vals):variants[mode][i]+=value
            for name,budgets in mixes.items():
                for c,dst in budgets.items():dst[i]+=high if j in policies[name][c] else lo
    def report(x):return dict(selection=metrics(refs[0],x[0]),held_out=metrics(refs[1],x[1]))
    for name in mixes:
        assert np.array_equal(mixes[name][0][1],variants["gated"][1])
        assert np.array_equal(mixes[name][ng][1],variants["w8a8"][1])
    out={}
    for name,budgets in mixes.items():
        out[name]=[]
        for c,x in budgets.items():
            protected=policies[name][c]
            # One full channel-scale vector if any active rescaled group
            # remains. Conservative allocation, no free activation scaling.
            active=sum(z[3] and j not in protected for j,z in enumerate(frozen))
            extra=2*k if active else 0
            layout=layout_bytes(m,n,k,g,c)
            layout.update(extra_channel_scale_bytes=extra,
                          weight_bits_including_channel_scales=8*(layout["weight_bytes"]+extra)/(m*k),
                          active_scaled_groups=active,
                          extra_activation_divides_upper_bound=n*k if active else 0)
            out[name].append(dict(protected_groups=c,protected_fraction=c/ng,
                                  protected_group_ids=sorted(protected),layout=layout,**report(x)))
    return dict(group_size=g,groups=ng,scaled_groups=scaled_count,
                selected_alphas=[z[2]["alpha"] for z in frozen],
                local_order=ranked,residual_order=greedy,
                variants={v:report(x) for v,x in variants.items()},mixed=out)

def study(w,cal,held,groups=GROUPS):
    validate(w,cal,held)
    if max(w.size,cal.size,held.size,w.shape[0]*max(cal.shape[0],held.shape[0]))>MAX_SPLIT_ELEMENTS:
        raise ValueError("research study geometry limit")
    if not groups or any(g not in GROUPS for g in groups):raise ValueError("invalid group sizes")
    w,cal,held=(np.asarray(x,dtype=np.float32) for x in (w,cal,held))
    fit,select=split_calibration(cal)
    return dict(state="RESEARCH_LAYER_ERROR_ONLY",shape=[w.shape[0],w.shape[1],fit.shape[0],select.shape[0],held.shape[0]],
                scale_margin=SCALE_MARGIN,groups=[study_group(w,fit,select,held,g) for g in groups if w.shape[1]%g==0],
                limitations=["Fit and selection use disjoint rows; only selection chooses protection and rescaling. No held-out influence.",
                             "Fit-only baseline uses same training rows as alternatives; not directly comparable to previous full-calibration study.",
                             "Full-residual greedy ranking uses FP64 selection surrogate, final reported metrics replay FP32 group order.",
                             "Selection overfitting and distribution shift remain possible; no real model quality or GPU throughput established.",
                             "No actual GGUF conversion. Layout excludes padding and runtime quantizer cost."])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    w,c,h=synthetic(1503,True)
    shifted=h.copy();shifted[:,::17]/=12;shifted[:,8::19]*=9
    result=dict(schema=1,source="SYNTHETIC_ONLY",normal=study(*synthetic(1502,False)),
                outlier=study(w,c,h),shift=study(w,c,shifted))
    # Exact same choices under held-out shift, not just similar scores.
    for x,y in zip(result["outlier"]["groups"],result["shift"]["groups"]):
        for key in ("selected_alphas","local_order","residual_order"):
            if x[key]!=y[key]:raise AssertionError("held-out leakage")
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print("Q4R_SELECTIVE_PRECISION_COMPLETE SYNTHETIC_ONLY")

if __name__=="__main__":main()
