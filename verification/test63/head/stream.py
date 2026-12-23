#!/usr/bin/env python3
"""Bounded-memory Q8_0 proposal-only CPU oracle; no GPU or inference integration."""
import argparse
import json
from pathlib import Path
import time
import numpy as np

BLOCK = 32

class Source:
    def __init__(self, q=None, scales=None, rows=0, cols=0, block_rows=256):
        self.q, self.scales = q, scales
        self.rows, self.cols = q.shape if q is not None else (rows, cols)
        self.block_rows = block_rows
        if min(self.rows,self.cols,block_rows) < 1 or self.cols % BLOCK:
            raise ValueError('invalid dimensions')
        if q is not None and (q.dtype != np.int8 or q.ndim != 2 or scales.shape != (self.rows,self.cols//BLOCK) or not np.issubdtype(scales.dtype,np.floating)):
            raise ValueError('invalid Q8_0 arrays')
    def blocks(self):
        for start in range(0,self.rows,self.block_rows):
            end=min(start+self.block_rows,self.rows)
            if self.q is None:
                # Recreate exactly the same synthetic block on every pass.
                rng=np.random.default_rng(630000+start)
                q=rng.integers(-127,128,(end-start,self.cols),dtype=np.int8)
                scales=rng.uniform(.001,.01,(end-start,self.cols//BLOCK)).astype(np.float32)
            else:
                q=self.q[start:end]
                scales=self.scales[start:end]
            if not np.isfinite(scales).all() or np.any(scales < 0): raise ValueError('invalid scales')
            yield start,q,scales


def decode(q, scales):
    # Float32 intermediate bounds memory; scores accumulated in float64 below.
    return (q.reshape(len(q),-1,BLOCK).astype(np.float32) * scales[:,:,None]).reshape(q.shape)


def ranks(scores, ids):
    return np.lexsort((ids,-scores))


def filtered(scores, ids, temperature, top_k, top_p, min_p):
    """Explicit order: temperature, top-k, top-p (inclusive boundary), min-p, normalize."""
    if len(scores)==0: raise ValueError('empty candidates')
    inds=ranks(scores,ids)
    if top_k: inds=inds[:min(top_k,len(inds))]
    logits=scores[inds]/temperature
    weights=np.exp(logits-np.max(logits))
    weights/=weights.sum()
    if top_p < 1:
        keep=np.searchsorted(np.cumsum(weights),top_p,side='left')+1
        inds,weights=inds[:keep],weights[:keep]
        weights/=weights.sum()
    if min_p:
        keep=weights >= weights.max()*min_p
        inds,weights=inds[keep],weights[keep]
        weights/=weights.sum()
    return ids[inds],weights


def run(source, query, present, *, mode='sign_selected', columns=1536, local=8, group=2048, cap=2048,
        temperature=1., penalty=0., top_k=0, top_p=1., min_p=0.):
    if mode not in ('sign_selected','sign_full','two_bit_full') or min(columns,local,group,cap)<1:
        raise ValueError('configuration')
    if (query.shape != (source.cols,) or not np.isfinite(query).all() or not np.isfinite([temperature,penalty,top_p,min_p]).all()
        or temperature<=0 or penalty<0 or top_k<0 or not 0<top_p<=1 or not 0<=min_p<=1): raise ValueError('parameters')
    if present.ndim!=1 or not np.issubdtype(present.dtype,np.integer) or np.any(present<0) or np.any(present>=source.rows): raise ValueError('presence')
    present=np.unique(present)
    x=np.asarray(query,dtype=np.float64)
    ids=np.arange(source.rows,dtype=np.int64)
    tick=time.perf_counter()
    energy=np.zeros(source.cols,dtype=np.float64)
    if mode=='sign_selected':
        for _,q,s in source.blocks():
            w=decode(q,s).astype(np.float64)
            energy += np.einsum('ij,ij->j',w,w)
        selected=np.lexsort((np.arange(source.cols),-energy))[:min(columns,source.cols)]
    else:
        selected=np.arange(source.cols)
    energy_ms=(time.perf_counter()-tick)*1000
    full=np.empty(source.rows,dtype=np.float64)
    approx_scores=np.empty(source.rows,dtype=np.float64)
    tick=time.perf_counter()
    for start,q,s in source.blocks():
        w=decode(q,s)
        end=start+len(q)
        full[start:end]=np.einsum('ij,j->i',w,x,dtype=np.float64)
        ws=w[:,selected]
        pad=(-len(selected))%BLOCK
        wb=np.pad(ws,((0,0),(0,pad))).reshape(len(q),-1,BLOCK)
        mask=np.pad(np.ones(len(selected),dtype=np.float32),(0,pad)).reshape(-1,BLOCK)
        if mode in ('sign_selected','sign_full'):
            scale=np.sum(np.abs(wb)*mask,axis=2,keepdims=True)/np.sum(mask,axis=1)[None,:,None]
            proxy=np.where(wb>=0,scale,-scale)
        else:
            scale=np.max(np.abs(wb),axis=2,keepdims=True)
            norm=wb/np.where(scale==0,1,scale)
            # Equal-distance ties select the lower grid value.
            proxy=np.where(norm<=-2/3,-1,np.where(norm<=0,-1/3,np.where(norm<=2/3,1/3,1))).astype(np.float32)*scale
        proxy=proxy.reshape(len(q),-1)[:,:len(selected)]
        approx_scores[start:end]=np.einsum('ij,j->i',proxy,x[selected],dtype=np.float64)
    full[present]-=penalty
    approx_scores[present]-=penalty
    first_ms=(time.perf_counter()-tick)*1000
    tick=time.perf_counter()
    chosen=[]
    for start in range(0,source.rows,group):
        rowids=ids[start:start+group]
        chosen.extend(rowids[ranks(approx_scores[rowids],rowids)[:local]])
    chosen=np.asarray(chosen,dtype=np.int64)
    chosen=chosen[ranks(approx_scores[chosen],chosen)[:cap]]
    shortlist_ms=(time.perf_counter()-tick)*1000
    tick=time.perf_counter()
    # Independent second read and complete Q8_0 rescoring, without materializing w.
    rescored=np.empty(len(chosen),dtype=np.float64)
    for start,q,s in source.blocks():
        mask=(chosen>=start)&(chosen<start+len(q))
        if mask.any():
            w=decode(q[chosen[mask]-start],s[chosen[mask]-start])
            rescored[mask]=np.einsum('ij,j->i',w,x,dtype=np.float64)-penalty*np.isin(chosen[mask],present)
    if not np.allclose(rescored,full[chosen],rtol=1e-12,atol=1e-10): raise ValueError('rescore mismatch')
    rescore_ms=(time.perf_counter()-tick)*1000
    pids,p=filtered(full,ids,temperature,top_k,top_p,min_p)
    qids,q=filtered(rescored,chosen,temperature,top_k,top_p,min_p)
    pfull=np.zeros(source.rows,dtype=np.float64); pfull[pids]=p
    qfull=np.zeros(source.rows,dtype=np.float64); qfull[qids]=q
    fullbest=ids[ranks(full,ids)[0]]
    return {'state':'CPU_PROPOSAL_ORACLE','gpu':'NOT_RUN','sampler_contract':'NOT_VERIFIED',
        'shape':[source.rows,source.cols], 'block_rows':source.block_rows,'mode':mode,'selected_columns':len(selected),
        'local':local,'group':group,'cap':cap,'candidates':len(chosen),
        'filters':{'order':'temperature_top_k_top_p_min_p','temperature':temperature,'top_k':top_k,'top_p':top_p,'min_p':min_p,'presence_penalty':penalty},
        'full_argmax_recalled':bool(np.any(chosen==fullbest)),
        'rescored_argmax_matches':bool(chosen[ranks(rescored,chosen)[0]]==fullbest),
        'reference_mass_covered_before_shortlist_filters':float(pfull[chosen].sum()),
        'reference_mass_covered_after_shortlist_filters':float(pfull[qids].sum()),
        'sum_min_filtered_reference_vs_shortlist':float(np.minimum(pfull,qfull).sum()),
        'rescore_matches_full':True, 'cpu_ms':{'energy_pass':energy_ms,'full_and_proxy_pass':first_ms,'selection':shortlist_ms,'rescore_pass':rescore_ms}}


def main():
    p=argparse.ArgumentParser(description='Block-streamed Q8_0 CPU proposal oracle')
    p.add_argument('--q',help='private int8 .npy matrix, memory mapped')
    p.add_argument('--scales',help='private float .npy block scales, memory mapped')
    p.add_argument('--query',help='private float .npy vector')
    p.add_argument('--present',help='optional private int .npy IDs')
    p.add_argument('--rows',type=int,default=1024); p.add_argument('--cols',type=int,default=128)
    p.add_argument('--block-rows',type=int,default=256)
    p.add_argument('--mode',choices=('sign_selected','sign_full','two_bit_full'),default='sign_selected')
    p.add_argument('--columns',type=int,default=1536); p.add_argument('--local',type=int,default=8)
    p.add_argument('--group',type=int,default=2048); p.add_argument('--cap',type=int,default=2048)
    p.add_argument('--temperature',type=float,default=1.); p.add_argument('--penalty',type=float,default=0.)
    p.add_argument('--top-k',type=int,default=0); p.add_argument('--top-p',type=float,default=1.); p.add_argument('--min-p',type=float,default=0.)
    a=p.parse_args()
    try:
        supplied=[bool(a.q),bool(a.scales),bool(a.query)]
        if any(supplied) and not all(supplied): raise ValueError('all arrays required')
        if all(supplied):
            q=np.load(a.q,mmap_mode='r',allow_pickle=False); s=np.load(a.scales,mmap_mode='r',allow_pickle=False)
            query=np.load(a.query,mmap_mode='r',allow_pickle=False)
            source=Source(q,s,block_rows=a.block_rows)
        else:
            source=Source(rows=a.rows,cols=a.cols,block_rows=a.block_rows)
            query=np.random.default_rng(64).normal(size=source.cols).astype(np.float32)
        present=np.load(a.present,mmap_mode='r',allow_pickle=False) if a.present else np.array([],dtype=np.int64)
        result=run(source,query,present,mode=a.mode,columns=a.columns,local=a.local,group=a.group,cap=a.cap,
                   temperature=a.temperature,penalty=a.penalty,top_k=a.top_k,top_p=a.top_p,min_p=a.min_p)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,ValueError,TypeError,KeyError,OverflowError,MemoryError):
        p.exit(2,'Invalid or unsupported input; no input contents or paths printed.\n')

if __name__=='__main__': main()
