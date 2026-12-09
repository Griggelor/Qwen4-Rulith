"""Synthetic compact scaled-WMMA fixtures; no model inputs or private data."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import numpy as np
from calibrate import quantize,weight_search,pack4,dot,sqnorm,metrics,CLIPS

HEADER=struct.Struct("<8s7I32s")
MAGIC=b"Q4RWMMA1"

def prepare(m,n,k,g,seed):
    if m%16 or n%16 or k%g or g not in (16,32,64,128):
        raise ValueError("WMMA-aligned fixture geometry required")
    rng=np.random.default_rng(seed)
    w=rng.normal(0,.1,(m,k)).astype(np.float32)
    cal=rng.normal(0,1,(16,k)).astype(np.float32)
    a=rng.normal(0,1,(n,k)).astype(np.float32)
    for x in (cal,a):
        x[:,::17]*=12
        x[::9,5::29]*=8
    w[:,::17]*=3
    # Bind all variants to the exact same synthetic float32 operands and
    # calibration split; no private data can enter this generator.
    ident=hashlib.sha256()
    for x in (w,cal,a):ident.update(x.astype("<f4",copy=False).tobytes())
    ng=k//g;rows=[];scores=[]
    ref=np.zeros((n,m),dtype=np.float32)
    for i in range(ng):
        sl=slice(i*g,(i+1)*g);ww,cc,aa=w[:,sl],cal[:,sl],a[:,sl]
        rc=cc@ww.T;ref+=aa@ww.T
        w8,s8=quantize(ww,8);c8,cs8=quantize(cc,8);a8,as8=quantize(aa,8)
        w4,s4=weight_search(ww,np.mean(cc**2,axis=0,dtype=np.float64).astype(np.float32))
        best_clip=1.;best_loss=float("inf")
        for clip in (1.,)+CLIPS[:-1]:
            q,s=quantize(cc,4,clip);loss=sqnorm(dot(w4,s4,q,s)-rc)
            if loss<best_loss:best_clip,best_loss=clip,loss
        a4,as4=quantize(aa,4,best_clip)
        scores.append(best_loss-sqnorm(dot(w8,s8,c8,cs8)-rc))
        rows.append((w4,s4,a4,as4,w8,s8,a8,as8))
    return rows,ref,ident.digest(),sorted(range(ng),key=lambda j:(-scores[j],j))

def write_case(path,m,n,k,g,prepared,protected):
    rows,ref,ident,ranked=prepared;ng=len(rows)
    if not 0<=protected<=ng:raise ValueError("invalid mixed group budget")
    wide=set(ranked[:protected]);small=[j for j in range(ng) if j not in wide];large=sorted(wide)
    mapping=np.empty(ng,dtype="<i4")
    for i,j in enumerate(small):mapping[j]=i
    for i,j in enumerate(large):mapping[j]=-1-i
    def payload(groups,index,size,packed):
        if not groups:return b""
        a=np.stack([rows[j][index] for j in groups],axis=1)
        if a.shape!=(size,len(groups),g):raise AssertionError("payload geometry")
        return (pack4(a) if packed else a).tobytes()
    # Row-major compact group index; 4-bit values use adjacent nibbles.
    blobs=[payload(small,0,m,True),payload(small,2,n,True),
           payload(large,4,m,False),payload(large,6,n,False)]
    ws=np.stack([rows[j][5 if j in wide else 1][:,0] for j in range(ng)],axis=1).astype("<f2")
    ass=np.stack([rows[j][7 if j in wide else 3][:,0] for j in range(ng)],axis=1).astype("<f2")
    got=np.zeros_like(ref)
    for j,row in enumerate(rows):
        if j in wide:got+=dot(row[4],row[5],row[6],row[7])
        else:got+=dot(row[0],row[1],row[2],row[3])
    raw=HEADER.pack(MAGIC,m,n,k,g,ng,len(small),len(large),ident)+mapping.tobytes()+b"".join(blobs)+ws.tobytes()+ass.tobytes()
    with path.open("xb") as f:f.write(raw)
    return dict(shape=[m,n,k],group=g,protected=protected,groups=ng,fixture_bytes=len(raw),
                payload_bytes=sum(map(len,blobs)),scale_bytes=ws.nbytes+ass.nbytes,map_bytes=mapping.nbytes,
                source_sha256=ident.hex(),sha256=hashlib.sha256(raw).hexdigest(),
                synthetic_held_out_error=metrics(ref,got))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",required=True,type=Path)
    p.add_argument("--small",action="store_true",help="quick host development fixture")
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    shapes=[(32,32,128,16)] if a.small else [(640,32,2560,32),(2560,32,640,32)]
    report=[]
    for i,(m,n,k,g) in enumerate(shapes):
        prepared=prepare(m,n,k,g,1505+i)
        for label,count in (("w4a4",0),("mixed25",int(round(k/g*.25))),("w8a8",k//g)):
            name=f"shape{i}-{label}.bin"
            report.append(dict(name=name,**write_case(a.out/name,m,n,k,g,prepared,count)))
    with (a.out/"synthetic-fixtures.json").open("x",encoding="utf-8") as f:
        json.dump(dict(schema=1,state="SYNTHETIC_PACKED_LAYOUT_ONLY",cases=report),f,indent=2,allow_nan=False);f.write("\n")
    print("Q4R_SCALED_WMMA_FIXTURES",len(report))

if __name__=="__main__":main()
