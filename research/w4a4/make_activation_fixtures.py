"""Synthetic raw activation sidecars for exact dynamic pack + WMMA research."""
import argparse,hashlib,json,struct
from pathlib import Path
import numpy as np
from calibrate import quantize,dot,sqnorm
from selective_precision import fit_choices,split_calibration
from make_scaled_fixtures import write_case

ACT_HEADER=struct.Struct("<8s4I32s")
ACT_MAGIC=b"Q4RACT01"

def prepare(m,n,k,g,seed):
    if m%16 or n%16 or k%g or g not in (16,32,64,128):
        raise ValueError("WMMA-aligned fixture geometry")
    rng=np.random.default_rng(seed)
    w=rng.normal(0,.1,(m,k)).astype(np.float32)
    cal=rng.normal(0,1,(32,k)).astype(np.float32)
    a=rng.normal(0,1,(n,k)).astype(np.float32)
    for x in (cal,a):
        x[:,::17]*=12;x[::9,5::29]*=8
    w[:,::17]*=3
    # Zero and tiny row groups exercise scale-zero/subnormal behavior.
    a[0,:]=0;a[1,:g]=1e-8
    ident=hashlib.sha256()
    for x in (w,cal,a):ident.update(x.astype("<f4",copy=False).tobytes())
    ident=ident.digest();fit,selection=split_calibration(cal)
    ng=k//g;rows=[];scores=[];clips=[];scales=[]
    ref=np.zeros((n,m),np.float32)
    for j in range(ng):
        sl=slice(j*g,(j+1)*g);ww,ff,ss,aa=w[:,sl],fit[:,sl],selection[:,sl],a[:,sl]
        _,_,chosen,_=fit_choices(ww,ff,ss)
        w4,s4=chosen["w"],chosen["ds"]
        scale=chosen["scale"].astype(np.float32);clip=chosen["clip"]
        a4,as4=quantize(aa/scale,4,clip)
        c4,cs4=quantize(ss/scale,4,clip)
        w8,s8=quantize(ww,8);a8,as8=quantize(aa,8);c8,cs8=quantize(ss,8)
        rc=ss@ww.T;ref+=aa@ww.T
        scores.append(sqnorm(dot(w4,s4,c4,cs4)-rc)-sqnorm(dot(w8,s8,c8,cs8)-rc))
        rows.append((w4,s4,a4,as4,w8,s8,a8,as8))
        clips.append(clip);scales.extend(chosen["scale"])
    return (rows,ref,ident,sorted(range(ng),key=lambda j:(-scores[j],j))),a,np.asarray(clips,dtype="<f4"),np.asarray(scales,dtype="<f2")

def write_activation(path,n,k,g,source,a,clips,scales):
    if a.shape!=(n,k) or clips.shape!=(k//g,) or scales.shape!=(k,):
        raise ValueError("activation sidecar geometry")
    raw=ACT_HEADER.pack(ACT_MAGIC,n,k,g,k//g,source)+a.astype("<f4").tobytes()+clips.astype("<f4").tobytes()+scales.astype("<f2").tobytes()
    with path.open("xb") as f:f.write(raw)
    return dict(name=path.name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                source_sha256=source.hex(),raw_activation_bytes=a.nbytes,channel_scale_bytes=scales.nbytes,clip_bytes=clips.nbytes)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",required=True,type=Path);p.add_argument("--small",action="store_true");a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    shapes=[(32,16,128,16)] if a.small else [(640,32,2560,32),(2560,32,640,16)]
    report=[]
    for i,(m,n,k,g) in enumerate(shapes):
        prep,raw,clips,scales=prepare(m,n,k,g,1605+i)
        side=write_activation(a.out/f"shape{i}-activation.bin",n,k,g,prep[2],raw,clips,scales)
        cases=[]
        for label,count in (("w4a4",0),("mixed25",int(round(k/g*.25))),("w8a8",k//g)):
            name=f"shape{i}-{label}.bin"
            cases.append(dict(name=name,**write_case(a.out/name,m,n,k,g,prep,count)))
        report.append(dict(sidecar=side,cases=cases))
    with (a.out/"activation-fixtures.json").open("x",encoding="utf-8") as f:
        json.dump(dict(schema=1,state="SYNTHETIC_ACTIVATION_PACK_ONLY",shapes=report),f,indent=2,allow_nan=False);f.write("\n")
    print("Q4R_DYNAMIC_ACTIVATION_FIXTURES",len(report)*4)

if __name__=="__main__":main()
