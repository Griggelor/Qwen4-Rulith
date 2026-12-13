"""Explicit insertion-only merge of two independently native-qualified dispatchers.
No fuzzy merge. Both original candidates and exact inverse projections required.
"""
ANCHORS={
    "include":'#include "ggml-backend-impl.h"\n',
    "dispatch":"static int ggml_cuda_try_fuse(ggml_backend_cuda_context * cuda_ctx, ggml_cgraph * cgraph, int i) {",
    "hc":"    // gated_delta_net -> cpy: scatter recurrent-state snapshots into the cache\n",
    "gdn":"    if (ggml_cuda_can_fuse(cgraph, i, { GGML_OP_UNARY, GGML_OP_MUL }, { GGML_UNARY_OP_SILU }) ||",
    "scheduler":"    const bool disable_fusion = ggml_cuda_fusion_disabled();\n",
}
OWNERS={
    "R1":{("include","after"),("dispatch","before"),("hc","before"),("scheduler","after")},
    "R2":{("include","after"),("dispatch","before"),("gdn","before"),("scheduler","after")},
}
def split(source,anchors,order):
    parts=[];pos=0
    for name in order:
        anchor=anchors[name]
        if source.count(anchor)!=1:raise ValueError("anchor not unique: "+name)
        i=source.index(anchor)
        if i<pos:raise ValueError("anchor order changed")
        parts.append(source[pos:i]);pos=i+len(anchor)
    parts.append(source[pos:])
    return parts
def insertions(base,cand,anchors,order):
    before=split(base,anchors,order);after=split(cand,anchors,order);out={}
    for i,(a,b) in enumerate(zip(before,after)):
        if a==b:continue
        if not a or b.count(a)!=1:raise ValueError("not unique insertion-only interval")
        j=b.index(a);prefix=b[:j];suffix=b[j+len(a):]
        if prefix:
            if i==0:raise ValueError("unexpected leading addition")
            out[(order[i-1],"after")]=prefix
        if suffix:
            if i==len(order):raise ValueError("unexpected trailing addition")
            out[(order[i],"before")]=suffix
    return out
def render(base,anchors,order,maps):
    parts=split(base,anchors,order);out=[parts[0]]
    for i,name in enumerate(order):
        out.extend(m.get((name,"before"),"") for m in maps)
        out.append(anchors[name])
        out.extend(m.get((name,"after"),"") for m in maps)
        out.append(parts[i+1])
    return "".join(out)
def compose(base,r1,r2,anchors=ANCHORS):
    order=sorted(anchors,key=lambda k:base.index(anchors[k]))
    maps=[]
    for name,cand in (("R1",r1),("R2",r2)):
        m=insertions(base,cand,anchors,order)
        if set(m)!=OWNERS[name] or render(base,anchors,order,[m])!=cand:
            raise ValueError("candidate ownership or reconstruction differs: "+name)
        maps.append(m)
    combined=render(base,anchors,order,maps)
    combined_map=insertions(base,combined,anchors,order)
    if set(combined_map)!=set(maps[0])|set(maps[1]):
        raise ValueError("unexpected merged insertion inventory")
    for k in combined_map:
        if combined_map[k] != maps[0].get(k,"")+maps[1].get(k,""):
            raise ValueError("shared insertion order differs")
    for i in range(2):
        projected={k:v for k,v in ((k,combined_map[k][:-len(maps[1][k])] if i==0 and k in maps[1] else
                  combined_map[k][len(maps[0][k]):] if i==1 and k in maps[0] else combined_map[k]) for k in maps[i])}
        if projected!=maps[i] or render(base,anchors,order,[projected])!=(r1,r2)[i]:
            raise ValueError("independent inverse projection failed")
    return combined
