"""Independent W4A4 calibration research for gfx1151. Not a GGUF converter.

Input is one local weight matrix and separate calibration/evaluation activations.
No model download, no raw tensors persisted by this program, no engine changes.
The prototype's FP16 scales and signed linear codes are not Q4_K/IQ4/EXL3.
"""
import argparse
import hashlib
import json
from pathlib import Path
import math
import zipfile
import numpy as np

GROUPS=(16,32,64,128)
CLIPS=(0.50,0.625,0.75,0.875,1.0)
MAX_ELEMS=8*1024*1024
MAX_INPUT_BYTES=128*1024**2
BUDGETS=(0.0,0.125,0.25,0.5,1.0)

def validate(w,cal,held):
    for a in (w,cal,held):
        if not isinstance(a,np.ndarray) or a.ndim!=2 or a.dtype not in (np.float16,np.float32,np.float64):
            raise ValueError("two-dimensional floating-point arrays required")
        if not a.size or a.size>MAX_ELEMS or not np.isfinite(a).all() or np.max(np.abs(a))>1000:
            raise ValueError("empty, oversized or nonfinite/out-of-bound tensor")
    if w.shape[1]!=cal.shape[1] or w.shape[1]!=held.shape[1] or w.shape[1]%16 or w.shape[1]>8192:
        raise ValueError("K must match and be WMMA16-aligned")
    if w.shape[0]>8192 or not 8<=cal.shape[0]<=1024 or not 8<=held.shape[0]<=1024 or w.shape[0]*max(cal.shape[0],held.shape[0])>MAX_ELEMS:
        raise ValueError("bounded representative matrix and at least eight held/calibration rows required")
    # Reject direct overlap and exact duplicate data. Cannot establish true
    # corpus independence from bytes; caller must use held-out samples.
    if np.shares_memory(cal,held) or (cal.shape==held.shape and np.array_equal(cal,held)):
        raise ValueError("separate calibration and evaluation data required")

def quantize(a,bits,clip=1.0,importance=None):
    """Signed integer group-wise linear quantization with stored FP16 scale.

    Uses symmetric positive scale and signed code [-8,7] / [-128,127].
    Round-to-nearest-even; NOT a recreation of native GGUF quantizers.
    """
    if bits not in (4,8) or not 0<clip<=1:
        raise ValueError("invalid quantization parameters")
    a=np.asarray(a,dtype=np.float32)
    qmin,qmax=-(1<<(bits-1)),(1<<(bits-1))-1
    # Asymmetric integer endpoints, positive scale; handle zero and tiny
    # groups explicitly and measure error after the stored-scale rounding.
    bound=np.maximum(np.maximum(a.max(axis=-1,keepdims=True),0)/qmax,
                     np.maximum(-a.min(axis=-1,keepdims=True),0)/(-qmin))
    stored=(bound*clip).astype(np.float16)
    stored=np.where((stored==0)&(bound>0),np.nextafter(np.float16(0),np.float16(1)),stored).astype(np.float16)
    scale=stored.astype(np.float32)
    q=np.clip(np.rint(a/np.where(scale==0,1.0,scale)),qmin,qmax).astype(np.int8)
    q=np.where(scale==0,0,q).astype(np.int8)
    return q,stored

def reconstruct(q,s):
    return q.astype(np.float32)*s.astype(np.float32)

def weight_search(w,importance):
    # Per output row, only calibration activations provide the diagonal
    # input importance. No evaluation values may influence the selection.
    best_q,best_s=quantize(w,4)
    err=lambda q,s:np.sum((w-reconstruct(q,s))**2*importance,axis=1)
    best=err(best_q,best_s)
    for clip in CLIPS[:-1]:
        q,s=quantize(w,4,clip)
        loss=err(q,s)
        mask=loss<best
        best_q[mask]=q[mask];best_s[mask]=s[mask];best[mask]=loss[mask]
    return best_q,best_s

def dot(qw,sw,qa,sa):
    # Integer accumulation followed by group scale epilogue, matching the
    # arithmetic contract of the proposed WMMA path (within one group).
    i=qa.astype(np.int32)@qw.astype(np.int32).T
    return i.astype(np.float32)*(sa.astype(np.float32)*sw.astype(np.float32).T)

def sqnorm(x):
    return float(np.sum(np.square(x.astype(np.float64)),dtype=np.float64))

def metrics(ref,got):
    error=got-ref
    norm=sqnorm(ref)
    rms=math.sqrt(sqnorm(error)/error.size)
    den=math.sqrt(norm*sqnorm(got))
    cosine=float(np.sum(ref.astype(np.float64)*got.astype(np.float64))/den) if den else None
    return dict(relative_mse=sqnorm(error)/norm if norm else None,rmse=rms,
                max_abs=float(np.max(np.abs(error))),cosine=max(-1,min(1,cosine)) if cosine is not None else None)

def pack4(q):
    if q.dtype!=np.int8 or q.shape[-1]%2 or np.any(q < -8) or np.any(q>7):
        raise ValueError("signed nibble input required")
    u=q.astype(np.uint8)&15
    return u[...,0::2]|(u[...,1::2]<<4)

def unpack4(p):
    p=np.asarray(p,dtype=np.uint8)
    u=np.empty(p.shape[:-1]+(2*p.shape[-1],),dtype=np.int8)
    u[...,0::2]=(p&15).astype(np.int8)
    u[...,1::2]=(p>>4).astype(np.int8)
    return np.where(u>=8,u-16,u).astype(np.int8)

def layout_bytes(m,n,k,g,protected):
    groups=k//g
    if not 0<=protected<=groups:raise ValueError("invalid protection count")
    q4=groups-protected
    # Compact separated 4/8-bit payloads, FP16 scale per row/group and
    # one signed int32 group map per tensor, shared by W and A. Does NOT
    # include padding/allocation/activation quantizer workspace.
    weight=m*(q4*(g//2)+protected*g+2*groups)
    activation=n*(q4*(g//2)+protected*g+2*groups)
    return dict(weight_bytes=weight,activation_bytes=activation,map_bytes=4*groups,
                weight_bits_per_value=8*weight/(m*k))

def study_group(w,cal,held,g):
    if w.shape[1]%g:raise ValueError("group does not divide K")
    m,k=w.shape;n=held.shape[0];nc=cal.shape[0];ng=k//g
    ref_c=np.zeros((nc,m),dtype=np.float32);ref_e=np.zeros((n,m),dtype=np.float32)
    variants=("w8a8","w4a8","w4a4_plain","w4a4_calibrated")
    sum_c={v:np.zeros_like(ref_c) for v in variants}
    sum_e={v:np.zeros_like(ref_e) for v in variants}
    # First pass scores the group-local benefit of keeping W8A8 rather
    # than calibrated W4A4. No held-out contribution to score or clipping.
    # Retain only one group at a time; recompute protected deltas later.
    scores=[];clips=[]
    for group in range(ng):
        sl=slice(group*g,(group+1)*g)
        ww,cc,ee=w[:,sl],cal[:,sl],held[:,sl]
        rc=cc@ww.T;re=ee@ww.T
        ref_c+=rc;ref_e+=re
        w8,s8=quantize(ww,8);c8,cs8=quantize(cc,8);e8,es8=quantize(ee,8)
        w4,s4=quantize(ww,4);c4,cs4=quantize(cc,4);e4,es4=quantize(ee,4)
        wc,ws=weight_search(ww,np.mean(cc**2,axis=0,dtype=np.float64).astype(np.float32))
        if not np.array_equal(unpack4(pack4(wc)),wc):
            raise AssertionError("packed signed nibble mismatch")
        cal8=dot(w8,s8,c8,cs8);eval8=dot(w8,s8,e8,es8)
        best_clip=1.;best_loss=float("inf");best_c=None
        for clip in (1.,)+CLIPS[:-1]:
            q,s=quantize(cc,4,clip)
            val=dot(wc,ws,q,s)
            loss=sqnorm(val-rc)
            if loss<best_loss:
                best_clip,best_loss,best_c=clip,loss,val
        qe,se=quantize(ee,4,best_clip)
        best_e=dot(wc,ws,qe,se)
        rows_c=(cal8,dot(w4,s4,c8,cs8),dot(w4,s4,c4,cs4),best_c)
        rows_e=(eval8,dot(w4,s4,e8,es8),dot(w4,s4,e4,es4),best_e)
        for v,x,y in zip(variants,rows_c,rows_e):
            sum_c[v]+=x;sum_e[v]+=y
        clips.append(best_clip)
        scores.append(best_loss-sqnorm(cal8-rc))
    # Rank by calibration loss reduction, then group index for ties.
    # Each group costs the same extra bytes for this tensor.
    ranked=sorted(range(ng),key=lambda j:(-scores[j],j))
    counts=sorted(set(int(round(ng*b)) for b in BUDGETS))
    if counts[0]!=0 or counts[-1]!=ng:raise AssertionError("mixed budget endpoints")
    protections={c:set(ranked[:c]) for c in counts}
    mix_c={c:np.zeros_like(ref_c) for c in counts}
    mix_e={c:np.zeros_like(ref_e) for c in counts}
    for group in range(ng):
        sl=slice(group*g,(group+1)*g)
        ww,cc,ee=w[:,sl],cal[:,sl],held[:,sl]
        w8,s8=quantize(ww,8);c8,cs8=quantize(cc,8);e8,es8=quantize(ee,8)
        wc,ws=weight_search(ww,np.mean(cc**2,axis=0,dtype=np.float64).astype(np.float32))
        c4,cs4=quantize(cc,4,clips[group]);e4,es4=quantize(ee,4,clips[group])
        x8,y8=dot(w8,s8,c8,cs8),dot(w8,s8,e8,es8)
        x4,y4=dot(wc,ws,c4,cs4),dot(wc,ws,e4,es4)
        # Original K-group accumulation order, rather than adding deltas
        # after all groups (which would alter float reduction rounding).
        for c in counts:
            x,y=(x8,y8) if group in protections[c] else (x4,y4)
            mix_c[c]+=x;mix_e[c]+=y
    assert np.array_equal(mix_e[0],sum_e["w4a4_calibrated"])
    assert np.array_equal(mix_e[ng],sum_e["w8a8"])
    return dict(group_size=g,groups=ng,variants={
                    v:dict(calibration=metrics(ref_c,sum_c[v]),held_out=metrics(ref_e,sum_e[v]))
                    for v in variants},
                mixed=[dict(protected_groups=c,protected_fraction=c/ng,
                            protected_group_ids=sorted(protections[c]),
                            nominal_layout=layout_bytes(m,n,k,g,c),
                            calibration=metrics(ref_c,mix_c[c]),held_out=metrics(ref_e,mix_e[c]))
                       for c in counts],
                clip_histogram={str(c):clips.count(c) for c in sorted(set(clips))},
                w4_calibration_score_positive_groups=sum(s>0 for s in scores))

def study(w,cal,held):
    validate(w,cal,held)
    w,cal,held=(np.asarray(a,dtype=np.float32) for a in (w,cal,held))
    result=[study_group(w,cal,held,g) for g in GROUPS if w.shape[1]%g==0]
    return dict(state="RESEARCH_LAYER_ERROR_ONLY",shape={"M":w.shape[0],"K":w.shape[1],
                    "calibration_rows":cal.shape[0],"held_out_rows":held.shape[0]},groups=result,
                limitations=["Not a GGUF codec, no real model quality or GPU throughput measured.",
                             "FP16 scales, integer group dot and FP32 group sum; this is a distinct format.",
                             "Calibrated using diagonal activation energy and per-group clipping; mixed ranking is a heuristic, not a global optimum.",
                             "Held-out tensor error does not establish perplexity, coding or generation quality.",
                             "Reported layout excludes alignment, allocation and quantizer costs.",
                             "No weights, activation values, output values, prompts or local paths persisted. Protected group IDs are research metadata; keep real-model reports private."])

def synthetic(seed,outliers):
    rng=np.random.default_rng(seed)
    w=rng.normal(0,0.1,(64,256)).astype(np.float32)
    cal=rng.normal(0,1,(64,256)).astype(np.float32)
    held=rng.normal(0,1,(64,256)).astype(np.float32)
    if outliers:
        # Fixed feature outliers and independent token outliers. Same
        # distribution across splits, no shared observations.
        for a in (cal,held):
            a[:,::17]*=12
            a[::9,5::29]*=8
        w[:,::17]*=3
    return w,cal,held

def load_private(path):
    if path.stat().st_size>MAX_INPUT_BYTES:
        raise ValueError("input archive too large")
    with zipfile.ZipFile(path) as z:
        entries=z.infolist()
        if len(entries)!=3 or {e.filename for e in entries}!={"weights.npy","calibration.npy","evaluation.npy"} or sum(e.file_size for e in entries)>MAX_INPUT_BYTES:
            raise ValueError("exact bounded NPZ tensor inventory required")
    with np.load(path,allow_pickle=False) as z:
        return tuple(z[k] for k in ("weights","calibration","evaluation"))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument("--synthetic",action="store_true")
    source.add_argument("--private-npz",type=Path)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    if a.synthetic:
        result=dict(schema=1,source="SYNTHETIC_ONLY",normal=study(*synthetic(1502,False)),
                    outlier=study(*synthetic(1503,True)))
    else:
        with a.private_npz.open("rb") as f: identity=hashlib.file_digest(f,"sha256").hexdigest()
        result=dict(schema=1,source="PRIVATE_LAYER_SAMPLE",source_sha256=identity,
                    sample=study(*load_private(a.private_npz)))
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print("Q4R_W4A4_CALIBRATION_COMPLETE",result["source"])

if __name__=="__main__":main()
