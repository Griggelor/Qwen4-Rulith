"""Complete-grid evidence for separate dense-full, dense-packed, lossless and i8 probes.

One process/fixture per log. No hardware authentication, throughput projection
or promotion. Reject historical dense-full 96-cell schema deliberately.
"""
import argparse,json,math,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion
from dense_fabric_report import DENSE,timing
from expert_plan_report import NUM

SMALL={(k,m,1,p,a) for k,m in ((352,8192),(640,2560),(1024,2048)) for p in (0,3) for a in range(3)}
FULL=DENSE|SMALL
TIMES=r" min_us=("+NUM+r") median_us=("+NUM+r") max_us=("+NUM+r") parity=PASS"
PREFIX=r" K=(\d{1,6}) M=(\d{1,6})"
BYTES=r" raw_bytes=(\d{1,10}) encoded_bytes=(\d{1,10})"
FULL_RE=re.compile(r"Q4R_DENSE_FULL_CELL"+PREFIX+r" C=([1-4]) pad=([03]) arm=([0-2]) unroll_ref=([01]) small_k_ref=([01])"+TIMES)
VER_RE=re.compile(r"Q4R_Q8_VERIFIER_CELL"+PREFIX+r" tile_blocks=(\d{1,4}) C=([1248]) arm=([0-2])"+BYTES+TIMES)
I8_RE=re.compile(r"Q4R_Q8_I8_CELL"+PREFIX+r" C=([5-8]) pad=([03]) arm=([0-3])"+BYTES+TIMES)
PACKED_RE=re.compile(r"Q4R_DENSE_PACKED_CELL"+PREFIX+r" tile_blocks=(\d{1,4}) C=([1-4]) pad=([03]) arm=([0-2]) unroll_ref=([01]) small_k_ref=([01])"+BYTES+TIMES)
PACKED={(c,p,a) for c in range(1,5) for p in (0,3) for a in range(3)}
VER={(c,a) for c in (1,2,4,8) for a in range(3)}
I8={(c,p,a) for c in range(5,9) for p in (0,3) for a in range(4)}
SPECS={
 "dense_full":("Q4R_DENSE_FULL_",FULL_RE,FULL,("original","reuse_one_wave","reuse_four_waves"),114),
 "dense_packed":("Q4R_DENSE_PACKED_",PACKED_RE,PACKED,("raw_original","packed_per_column","packed_reuse"),24),
 "verifier":("Q4R_Q8_VERIFIER_",VER_RE,VER,("raw_reuse","packed_per_column","packed_reuse"),12),
 "i8":("Q4R_Q8_I8_",I8_RE,I8,("raw_four_waves","packed_four_waves","raw_two_waves","packed_two_waves"),32),
}

def fixture_geometry(k,m,t,raw,encoded):
    if k not in (256,512,1024,2048,8192) or not 1<=m<=65536:
        raise ValueError("invalid fixture geometry")
    blocks=m*(k//32)
    if blocks>4194304 or raw!=34*blocks or encoded<=0:
        raise ValueError("invalid fixture payload size")
    # Every tile occupies a positive multiple of 16 bytes, plus 8-byte
    # offsets including terminal. For i8 the tile size is not in the log:
    # only a conservative global bound is possible, never invent a value.
    if t is not None:
        if not 1<=t<=1024:raise ValueError("invalid tile size")
        tiles=(blocks+t-1)//t
        offsets=8*(tiles+1)
        full,tail=divmod(blocks,t)
        raw_limit=full*((1+34*t+15)//16)*16+(((1+34*tail+15)//16)*16 if tail else 0)
        if not 16*tiles<=encoded-offsets<=raw_limit or (encoded-offsets)%16:
            raise ValueError("invalid encoded tile stream accounting")
    elif not 32<=encoded<=blocks*64+24*(blocks+1):
        raise ValueError("invalid encoded fixture bound")
    return blocks

def compare(a,b):
    return dict(reference_over_candidate=a["median_us"]/b["median_us"],
                observed_range_relation="candidate_below" if b["max_us"]<a["min_us"] else
                 "candidate_above" if b["min_us"]>a["max_us"] else "overlap_or_touch")

def parse(lines,kind):
    prefix,pattern,expected,names,count=SPECS[kind]
    rows={};done=False;fixture=None;flags={}
    end=re.compile(re.escape(prefix)+r"COMPLETE cells="+str(count)+(r" blocks=(\d{1,10})" if kind!="dense_full" else ""))
    for line in lines:
        s=line.strip()
        # Do not silently accept concatenated runs of these probes.
        if not any(p[0] in s for p in SPECS.values()):continue
        if done or not s.startswith(prefix):raise ValueError("mixed or late probe marker")
        e=end.fullmatch(s)
        if e:
            if set(rows)!=expected or (kind!="dense_full" and int(e[1])!=fixture["blocks"]):
                raise ValueError("incomplete or inconsistent completion")
            done=True;continue
        m=pattern.fullmatch(s)
        if not m:raise ValueError("invalid probe marker")
        raw=m.groups()
        if kind=="dense_full":
            k,n,c,p,a,u,sk=map(int,raw[:7])
            key=(k,n,c,p,a)
            if (u,sk)!=(int(k>=2048 and n<=1024),int(c==1 and 320<k<=1024)):
                raise ValueError("incorrect pinned reference selection")
            flags[key[:-1]]=dict(unroll_ref=bool(u),small_k_ref=bool(sk))
            t=timing(raw[7:])
        else:
            k,n=map(int,raw[:2])
            if kind=="verifier":
                tile,c,a,rb,eb=map(int,raw[2:7]);key=(c,a);ts=7
            elif kind=="dense_packed":
                tile,c,p,a,u,sk,rb,eb=map(int,raw[2:10]);key=(c,p,a);ts=10
                if (u,sk)!=(int(k>=2048 and n<=1024),int(c==1 and 320<k<=1024)) or (320<k<=1024 and n%4):
                    raise ValueError("incorrect pinned packed reference geometry")
                flags[key[:-1]]=dict(unroll_ref=bool(u),small_k_ref=bool(sk))
            else:
                c,p,a,rb,eb=map(int,raw[2:7]);key=(c,p,a);tile=None;ts=7
            blocks=fixture_geometry(k,n,tile,rb,eb)
            f=dict(K=k,M=n,tile_blocks=tile,blocks=blocks,raw_bytes=rb,encoded_bytes=eb,
                   synthetic_net_saving=1-eb/rb)
            if fixture is not None and f!=fixture:raise ValueError("fixture changed between arms")
            fixture=f;t=timing(raw[ts:])
        if key not in expected or key in rows:raise ValueError("unexpected or duplicate cell")
        rows[key]=t
    if not done:raise ValueError("missing probe completion")
    groups=[]
    for key in sorted({k[:-1] for k in expected}):
        arms=[dict(name=name,**rows[key+(a,)]) for a,name in enumerate(names)]
        geometry=dict(zip(("K","M","width","pad") if kind=="dense_full" else
                          ("width","pad") if kind in ("i8","dense_packed") else ("width",),key))
        if kind in ("dense_full","dense_packed"):geometry.update(flags[key])
        # i8 isolates compression at equal wave count and wave count on raw.
        pairs=((0,1),(2,3),(0,2)) if kind=="i8" else ((0,1),(0,2),(1,2)) if kind=="dense_packed" else ((0,1),(0,2))
        comparisons=[dict(reference=names[a],candidate=names[b],**compare(arms[a],arms[b])) for a,b in pairs]
        groups.append(dict(**geometry,arms=arms,comparisons=comparisons))
    return dict(schema=1,state="SYNTHETIC_REVIEW_REQUIRED",kind=kind,complete_cells=len(rows),fixture=fixture,groups=groups,
                limitations=["Declared complete probe grid is not authenticated GPU evidence.",
                    "Dense-full/dense-packed/i8 timing includes activation quantization; verifier timing does not.",
                    "Synthetic bytes and timings do not establish actual model saving or inference performance.",
                    "Observed ranges are not confidence intervals. No cross-probe timing ranking or promotion."])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kind",choices=tuple(SPECS),required=True)
    p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    result=summarize_file(a.log,lambda lines:parse(lines,a.kind));require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
