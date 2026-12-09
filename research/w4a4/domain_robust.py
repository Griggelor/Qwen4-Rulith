"""Independent multi-domain W4A4 calibration, with explicit abstention.

Only synthetic matrices in CI. Shared weights, independently generated fit,
selection and evaluation rows. Domain-aware selection is not model quality.
"""
import argparse,json
from pathlib import Path
import numpy as np
from calibrate import quantize,dot,sqnorm,metrics,layout_bytes
from rescale_study import fit_group,evaluate_group

GROUPS=(16,32,64,128)
BUDGETS=(0.,.125,.25,.5,1.)
# Fixed demonstration threshold on selection relative squared error, not
# a model-quality acceptance limit. Never tune from held-out outcomes.
DEMO_LIMIT=.001
SCALE_MARGIN=.05
MAX_DOMAIN_REGRESSION=.02

def sample(rng,domain,n,k):
    a=rng.normal(0,1,(n,k)).astype(np.float32)
    if domain=="outlier_a":
        a[:,::17]*=12
        a[::9,5::29]*=8
    elif domain=="outlier_b":
        a[:,8::19]*=9
        a[::7,3::23]*=6
    elif domain=="unseen":
        a[:,11::13]*=10
        a[::5,7::31]*=7
    elif domain!="normal":raise ValueError("unknown synthetic domain")
    return a

def synthetic(seed):
    rng=np.random.default_rng(seed)
    w=rng.normal(0,.1,(64,256)).astype(np.float32)
    w[:,::17]*=3
    fit={};select={};held={}
    for name in ("normal","outlier_a","outlier_b"):
        fit[name]=sample(rng,name,16,256)
        select[name]=sample(rng,name,16,256)
        held[name]=sample(rng,name,64,256)
    held["unseen"]=sample(rng,"unseen",64,256)
    return w,fit,select,held

def loss(ref,value):
    num=sqnorm(value.astype(np.float64)-ref)
    den=sqnorm(ref)
    return num/den if den else (0. if num==0 else float("inf"))

def choose_group(w,fit,select,robust):
    names=tuple(sorted(select))
    if not names or tuple(sorted(fit))!=names:raise ValueError("fit/selection domains differ")
    base,scaled=fit_group(w,np.concatenate([fit[n] for n in names],axis=0))
    refs={n:select[n]@w.T for n in names}
    def losses(x):return [loss(refs[n],evaluate_group(x,select[n])) for n in names]
    baseline=losses(base);candidate=losses(scaled)
    # No held-out rows. Abstain from any domain regression above margin,
    # even if pooled loss is better. Nonfinite/zero objective guarded.
    use=bool(np.any(scaled["scale"]!=1) and np.isfinite(baseline+candidate).all()
        and max(baseline)>0 and max(candidate)<(1-SCALE_MARGIN)*max(baseline)
        and (not robust or all(b<=a*(1+MAX_DOMAIN_REGRESSION) for a,b in zip(baseline,candidate))))
    return scaled if use else base,use

def robust_order(errors,deltas,denominators):
    """Minimax normalized full-output residual across selection domains."""
    if len(errors)!=len(deltas) or not errors:raise ValueError("empty group residuals")
    d=len(denominators)
    if not d or any(not np.isfinite(x) or x<=0 for x in denominators):
        raise ValueError("nonzero finite selection reference required")
    if any(len(x)!=d for x in (*errors,*deltas)):
        raise ValueError("domain counts differ")
    residual=[sum((x[i] for x in errors),np.zeros_like(errors[0][i],dtype=np.float64)) for i in range(d)]
    order=[];remaining=set(range(len(errors)))
    while remaining:
        def score(j):
            v=[sqnorm(residual[i]+deltas[j][i])/denominators[i] for i in range(d)]
            return max(v),sum(v)/d,j
        j=min(remaining,key=score)
        for i in range(d):residual[i]+=deltas[j][i]
        remaining.remove(j);order.append(j)
    return order

def fit_policy(w,fit,select,g,robust):
    """No held-out argument: freeze all group choices and precision budgets."""
    if w.ndim!=2 or w.shape[1]%g or g not in GROUPS:raise ValueError("invalid geometry")
    m,k=w.shape;ng=k//g;names=tuple(sorted(select))
    if not names or set(fit)!=set(select):raise ValueError("domain mismatch")
    for a in (*fit.values(),*select.values()):
        if a.ndim!=2 or a.shape[1]!=k or not 8<=len(a)<=128 or not np.isfinite(a).all():
            raise ValueError("invalid bounded calibration tensor")
    if not np.isfinite(w).all() or m*k>2**20 or 2*ng*m*sum(len(a) for a in select.values())*8>128*1024**2:
        raise ValueError("research workspace bound")
    refs=[np.zeros((len(select[n]),m),np.float32) for n in names]
    frozen=[];err=[];delta=[]
    for j in range(ng):
        sl=slice(j*g,(j+1)*g);ww=w[:,sl]
        chosen,use=choose_group(ww,{n:fit[n][:,sl] for n in names},{n:select[n][:,sl] for n in names},robust)
        w8,s8=quantize(ww,8);frozen.append((chosen,use,w8,s8))
        errors=[];deltas=[]
        for i,n in enumerate(names):
            aa=select[n][:,sl];ref=aa@ww.T;refs[i]+=ref
            low=evaluate_group(chosen,aa)
            q,s=quantize(aa,8);high=dot(w8,s8,q,s)
            errors.append(low.astype(np.float64)-ref)
            deltas.append(high.astype(np.float64)-low)
        err.append(errors);delta.append(deltas)
    order=robust_order(err,delta,[sqnorm(x) for x in refs])
    counts=sorted(set(int(round(ng*b)) for b in BUDGETS))
    budgets=[set(order[:c]) for c in counts]
    policy=dict(group=g,order=order,scaled_groups=sum(z[1] for z in frozen),
                alphas=[z[0]["alpha"] for z in frozen],counts=counts,protected=budgets,frozen=frozen)
    # Gate on actual original-order FP32 selection evaluation, not the
    # FP64 greedy ranking surrogate. Fall back explicitly, never label
    # an unqualified low-bit arm as passing.
    selection=evaluate(w,select,policy)
    passing=[i for i,v in enumerate(selection) if all(x["relative_mse"] is not None and x["relative_mse"]<=DEMO_LIMIT for x in v.values())]
    policy["selected_index"]=passing[0] if passing else len(counts)-1
    policy["selection_pass"]=bool(passing)
    policy["selection"]=selection
    return policy

def evaluate(w,domains,policy):
    g=policy["group"];ng=w.shape[1]//g
    out=[{} for _ in policy["counts"]]
    for name,a in sorted(domains.items()):
        if a.ndim!=2 or a.shape[1]!=w.shape[1] or not 1<=len(a)<=128 or not np.isfinite(a).all():
            raise ValueError("invalid evaluation tensor")
        ref=np.zeros((len(a),len(w)),np.float32);sums=[np.zeros_like(ref) for _ in out]
        for j,(chosen,use,w8,s8) in enumerate(policy["frozen"]):
            sl=slice(j*g,(j+1)*g);aa=a[:,sl];ref+=aa@w[:,sl].T
            low=evaluate_group(chosen,aa);q,s=quantize(aa,8);high=dot(w8,s8,q,s)
            for i,wide in enumerate(policy["protected"]):sums[i]+=high if j in wide else low
        for dst,value in zip(out,sums):dst[name]=metrics(ref,value)
    return out

def study(w,fit,select,held,groups=GROUPS):
    result=[]
    for g in groups:
        if w.shape[1]%g:continue
        row=dict(group=g,groups=w.shape[1]//g,policies={})
        for name,fd,sd,robust in (
            ("single_outlier",{"outlier_a":fit["outlier_a"]},{"outlier_a":select["outlier_a"]},False),
            ("multi_domain",fit,select,True)):
            p=fit_policy(w,fd,sd,g,robust)
            ev=evaluate(w,held,p)
            budgets=[]
            for i,c in enumerate(p["counts"]):
                active=sum(z[1] and j not in p["protected"][i] for j,z in enumerate(p["frozen"]))
                layout=layout_bytes(len(w),max(map(len,held.values())),w.shape[1],g,c)
                extra=2*w.shape[1] if active else 0
                budgets.append(dict(protected=c,protected_fraction=c/row["groups"],active_scaled_groups=active,
                    weight_bits_including_channel_scales=8*(layout["weight_bytes"]+extra)/w.size,
                    selection=p["selection"][i],held_out=ev[i]))
            row["policies"][name]=dict(order=p["order"],alphas=p["alphas"],scaled_groups=p["scaled_groups"],
                selected_index=p["selected_index"],selection_pass=p["selection_pass"],budgets=budgets)
        result.append(row)
    return dict(state="SYNTHETIC_MULTIDOMAIN_ONLY",selection_demo_relative_mse_limit=DEMO_LIMIT,groups=result,
        limitations=["Shared weights; separate generated fit, selection and held-out rows; unseen domain excluded from all decisions.",
            "Multi-domain has more calibration rows than single-domain; not an equal-data efficiency comparison.",
            "Minimax selection and a fixed demonstration gate do not establish robustness to unseen model activations.",
            "Fallback to all8 when no selection budget passes; selection_pass remains false if even all8 fails.",
            "Synthetic matrix error and nominal bytes only; no real model quality or GPU throughput."])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    result=dict(schema=1,studies=[study(*synthetic(seed)) for seed in (1608,1609,1610)])
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print("Q4R_DOMAIN_ROBUST_COMPLETE synthetic_only=1")
if __name__=="__main__":main()
