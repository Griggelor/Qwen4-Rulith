"""Logical Q8 routed-expert payload model, not measured DRAM traffic.

Exact pinned Qwen4 trunk geometry. Read GGUF directories, never requantize
or read weight values. Uniform independent routing is a hypothetical
reference, not the distribution of an actual model.
"""
import argparse,json,math,re
from pathlib import Path
from model_preflight import validated_directories
from run_matrix import gguf_shards

LAYERS=40
EXPERTS=256
PICKS=8
D=2048
F=512
NAME=re.compile(r"blk\.(\d+)\.ffn_(gate_up|gate|up|down)_exps\.weight")
SHAPES={"gate":(D,F,EXPERTS),"up":(D,F,EXPERTS),"down":(F,D,EXPERTS),
        "gate_up":(D,2*F,EXPERTS)}

def q8_bytes(dims):
    if dims[0]%32:raise ValueError("Q8 block alignment")
    return math.prod(dims)//32*34

def payload(tensors):
    layers={}
    for t in tensors:
        m=NAME.fullmatch(t["name"])
        if not m:continue
        layer=int(m[1]);role=m[2]
        if layer>=LAYERS:continue # appended MTP layers excluded
        if tuple(t["dims"])!=SHAPES[role] or t["type"]!=8 or t.get("q8_bytes")!=q8_bytes(SHAPES[role]):
            raise ValueError("not exact Q8 routed expert geometry")
        d=layers.setdefault(layer,{})
        if role in d:raise ValueError("duplicate routed expert tensor")
        d[role]=t["q8_bytes"]//EXPERTS
    if set(layers)!=set(range(LAYERS)):raise ValueError("incomplete trunk routed expert inventory")
    for d in layers.values():
        if set(d) not in ({"gate","up","down"},{"gate_up","down"}):
            raise ValueError("unexpected fused/separate routed experts")
    return [sum(layers[i].values()) for i in range(LAYERS)]

def project(per_layer,widths=(1,2,3,4,5,6,7,8),target=50.):
    if len(per_layer)!=LAYERS or any(type(x) is not int or x<=0 for x in per_layer):
        raise ValueError("invalid per-layer payload")
    if type(target) not in (int,float) or not math.isfinite(target) or target<=0:
        raise ValueError("invalid illustrative row rate")
    total=sum(per_layer);single=total*PICKS;rows=[]
    for b in widths:
        if type(b) is not int or not 1<=b<=32:raise ValueError("invalid verification width")
        # Expected union size when each query independently selects a
        # uniform random set of P distinct experts; linearity of expectation.
        expected=EXPERTS*(1-(1-PICKS/EXPERTS)**b)
        no_reuse=single*b
        upper=min(EXPERTS,PICKS*b)*total
        lower=single
        rows.append(dict(query_rows=b,expert_selection_occurrences=PICKS*b,
            distinct_experts_min=PICKS,distinct_experts_max=min(EXPERTS,PICKS*b),
            uniform_expected_distinct=expected,
            no_reuse_logical_bytes=no_reuse,
            perfect_in_batch_reuse_min_bytes=lower,
            perfect_in_batch_reuse_max_bytes=upper,
            uniform_expected_unique_payload_bytes=expected*total,
            uniform_expected_reuse_fraction=1-expected/(PICKS*b),
            maximum_reuse_fraction=1-lower/no_reuse,
            illustrative_uniform_payload_GB_s=expected*total/b*target/1e9))
    return dict(schema=1,state="LOGICAL_ROUTED_EXPERT_PAYLOAD_ONLY",layers=LAYERS,experts=EXPERTS,picks=PICKS,
                per_layer_expert_bytes=per_layer,one_target_row_routed_payload_bytes=single,
                illustrative_target_row_rate=target,one_row_payload_GB_s=single*target/1e9,scenarios=rows,
                limitations=["Routed Q8 expert weights only; excludes attention, shared experts, router, PLE, KV, activations, scales outside Q8 blocks, MTP/DFlash sidecars and other work.",
                    "Logical payload touched; not physical DRAM bytes. Caches, coalescing, repeated loads and kernel tiling may change traffic in either direction.",
                    "Uniform independent routing is a hypothetical comparison, not observed routing.",
                    "Query rows are target verification rows, not accepted output tokens. Speculation requires actual acceptance and verifier timing to estimate output t/s.",
                    "Header geometry only, not whole-file content identity, quality, loaded model or GPU performance."])
def inspect(model,target):
    entries,coverage=validated_directories(gguf_shards(model))
    if not entries[0][0].samefile(model):
        raise ValueError("selected model is not declared first shard")
    dirs=[t for _,_,d in entries for t in d["tensors"]]
    return dict(project(payload(dirs),target=target),source="LOCAL_GGUF_DIRECTORY_ONLY",
                declared_shard_coverage=coverage)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument("--model",type=Path);source.add_argument("--synthetic",action="store_true")
    p.add_argument("--target-rows",type=float,default=50.);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.synthetic:
        per_expert=sum(q8_bytes(SHAPES[x])//EXPERTS for x in ("gate","up","down"))
        result=dict(project([per_expert]*LAYERS,target=a.target_rows),source="PINNED_GEOMETRY_SYNTHETIC")
    else:result=inspect(a.model,a.target_rows)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print(result["state"])
if __name__=="__main__":main()
