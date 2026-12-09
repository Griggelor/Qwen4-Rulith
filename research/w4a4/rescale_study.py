"""Independent activation-aware diagonal rescaling research, not a model codec.

W' = W * s and A' = A / s cancel mathematically before quantization.
Per-group scale choices use calibration data only. FP16 channel scale
metadata and extra activation arithmetic are explicit costs, not free.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from calibrate import (validate,quantize,weight_search,dot,sqnorm,metrics,
                       reconstruct,synthetic,CLIPS,GROUPS,layout_bytes)

ALPHAS=(0.,.25,.5,.75,1.)
MAX_SCALE=16.
# Bounded synthetic or private matrix research; no inference integration.
MAX_STUDY_ELEMS=2*1024*1024

def channel_scale(w,a,alpha):
    if alpha is None:return np.ones(w.shape[1],dtype=np.float16)
    if alpha not in ALPHAS:raise ValueError("invalid exponent")
    wa=np.max(np.abs(w),axis=0).astype(np.float64)
    aa=np.max(np.abs(a),axis=0).astype(np.float64)
    # A channel with zero weights or zero calibration activation is not
    # evidence for aggressive rebalancing. Preserve its scale at one.
    good=(wa>0)&(aa>0)
    logs=np.zeros_like(wa)
    logs[good]=alpha*np.log(aa[good])-(1-alpha)*np.log(wa[good])
    if np.any(good):logs[good]-=np.mean(logs[good])
    return np.exp(np.clip(logs,-np.log(MAX_SCALE),np.log(MAX_SCALE))).astype(np.float16)

def fit_group(w,cal):
    ref=cal@w.T
    best=None
    for alpha in (None,)+ALPHAS:
        s=channel_scale(w,cal,alpha)
        sf=s.astype(np.float32)
        ws=w*sf;ac=cal/sf
        # The same calibration-weighted per-output-row fit as Test15.
        q,ds=weight_search(ws,np.mean(ac**2,axis=0,dtype=np.float64).astype(np.float32))
        for clip in (1.,)+CLIPS[:-1]:
            aq,asc=quantize(ac,4,clip)
            val=dot(q,ds,aq,asc)
            loss=sqnorm(val-ref)
            if best is None or loss<best["loss"]:
                best=dict(alpha=alpha,scale=s,w=q,ds=ds,clip=clip,loss=loss,cal_value=val)
        # Keep the no-rescaling arm with identical fitting/clip search.
        if alpha is None:base=best.copy()
    return base,best

def evaluate_group(fit,held):
    q,s=quantize(held/fit["scale"].astype(np.float32),4,fit["clip"])
    return dot(fit["w"],fit["ds"],q,s)

def study_group(w,cal,held,g):
    m,k=w.shape;n=held.shape[0];nc=cal.shape[0];ng=k//g
    if k%g:raise ValueError("invalid group")
    refs=[np.zeros((nc,m),np.float32),np.zeros((n,m),np.float32)]
    vals={mode:[np.zeros_like(x) for x in refs] for mode in ("w8a8","calibrated","rescaled")}
    choices=[];clips=[];scaled=0;worst_rel=0.
    for j in range(ng):
        sl=slice(j*g,(j+1)*g);ww,cc,ee=w[:,sl],cal[:,sl],held[:,sl]
        rc=cc@ww.T;re=ee@ww.T;refs[0]+=rc;refs[1]+=re
        w8,s8=quantize(ww,8);a8,sa8=quantize(cc,8);e8,se8=quantize(ee,8)
        vals["w8a8"][0]+=dot(w8,s8,a8,sa8);vals["w8a8"][1]+=dot(w8,s8,e8,se8)
        base,best=fit_group(ww,cc)
        # The selection may improve calibration group-local MSE, but
        # cancellation across groups or held-out shift can reverse it.
        assert best["loss"]<=base["loss"]
        for name,fit in (("calibrated",base),("rescaled",best)):
            vals[name][0]+=fit["cal_value"];vals[name][1]+=evaluate_group(fit,ee)
        choices.append(best["alpha"]);clips.append(best["clip"])
        sf=best["scale"].astype(np.float32)
        if np.any(sf!=1):scaled+=1
        # Before quantization, check the numerical effect of the diagonal
        # transform; FP32 operation ordering still matters.
        transformed=(ee/sf)@(ww*sf).T
        denom=sqnorm(re)
        if denom:worst_rel=max(worst_rel,sqnorm(transformed-re)/denom)
    scale_bytes=2*k if scaled else 0
    nominal=layout_bytes(m,n,k,g,0)
    return dict(group_size=g,groups=ng,scaled_groups=scaled,
                alpha_histogram={str(a):choices.count(a) for a in (None,)+ALPHAS},
                clip_histogram={str(c):clips.count(c) for c in CLIPS},
                max_prequant_group_relative_mse=worst_rel,
                extra_channel_scale_bytes=scale_bytes,
                worst_case_extra_activation_divides=n*k if scaled else 0,
                weight_bits_with_channel_scales=8*(nominal["weight_bytes"]+scale_bytes)/(m*k),
                variants={name:dict(calibration=metrics(refs[0],x[0]),held_out=metrics(refs[1],x[1]))
                          for name,x in vals.items()})

def study(w,cal,held):
    validate(w,cal,held)
    if max(w.size,cal.size,held.size,w.shape[0]*max(cal.shape[0],held.shape[0]))>MAX_STUDY_ELEMS:
        raise ValueError("rescale study exceeds bounded geometry")
    w,cal,held=(np.asarray(a,dtype=np.float32) for a in (w,cal,held))
    return dict(state="RESEARCH_LAYER_ERROR_ONLY",shape=[w.shape[0],w.shape[1],cal.shape[0],held.shape[0]],
                groups=[study_group(w,cal,held,g) for g in GROUPS if w.shape[1]%g==0],
                limitations=["Calibration-only per-group diagonal scale and clipping search; held-out data never chooses scales.",
                  "Model quality, speed, full inference, shared expert/router semantics not measured.",
                  "FP16 channel scale metadata and extra runtime activation scaling required; no assumed folding across graph boundaries.",
                  "No actual model conversion, no engine integration, no raw tensor values retained."])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    result=dict(schema=1,source="SYNTHETIC_ONLY",normal=study(*synthetic(1502,False)),
                outlier=study(*synthetic(1503,True)))
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print("Q4R_W4A4_RESCALE_COMPLETE SYNTHETIC_ONLY")
if __name__=="__main__":main()
