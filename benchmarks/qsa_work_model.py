"""Logical work/byte accounting for pinned QSA wave32 and paired scorers.

Not DRAM traffic or GPU timings. Actual block keys and query rows, never
infer either from allocated or occupied context. Pair geometry only.
"""
import argparse,json
from pathlib import Path

def ceildiv(a,b):return (a+b-1)//b

def visibility(starts,tails):
    # The source compares tail_sh[t] > starts[b]. All stores remain,
    # even masked scores (-inf). Count query register loads shared by
    # either visible key in each adjacent pair.
    valid=sum(t>s for t in tails for s in starts)
    active_pairs=sum(any(t>s for s in starts[i:i+2]) for t in tails for i in range(0,len(starts),2))
    return valid,active_pairs

def estimate(nb,nq,*,starts=None,tails=None):
    if type(nb) is not int or type(nq) is not int or not 8192<=nb<=65536 or not 1<=nq<=4:
        raise ValueError("paired QSA geometry requires 8192..65536 actual keys and 1..4 query rows")
    if (starts is None)!=(tails is None):raise ValueError("both visibility arrays or neither")
    if starts is None:
        valid,pairs=nb*nq,ceildiv(nb,2)*nq
        scenario="ALL_VISIBLE_HYPOTHESIS"
    else:
        if len(starts)!=nb or len(tails)!=nq or any(type(x) is not int or not -2**31<=x<2**31 for v in (starts,tails) for x in v):
            raise ValueError("invalid visibility geometry")
        valid,pairs=visibility(starts,tails)
        scenario="SUPPLIED_VISIBILITY_ONLY"
    query_vector_bytes=4*128*4 # four heads, 128 FP32 elements per head
    def arm(keys_per_wave,active):
        groups=ceildiv(nb,8*keys_per_wave)
        # Unique logical inputs per wave, not per-lane memory transactions.
        # Pair source aliases key1 to key0 at an odd last key; separate
        # explicit load expressions could be eliminated by compiler/cache.
        return dict(workgroups=groups,waves_launched=8*groups,
            waves_with_keys=ceildiv(nb,keys_per_wave),
            key_payload_unique_bytes=nb*128*2,
            odd_final_key_alias_load_expression_bytes=128*2 if keys_per_wave==2 and nb%2 else 0,
            row_start_index_payload_bytes=nb*8,
            staged_query_bytes=groups*nq*query_vector_bytes,
            staged_tail_bytes=groups*nq*4,
            visible_query_lds_read_expression_bytes=active*query_vector_bytes,
            score_output_bytes=nb*nq*4,
            visible_scores=valid,masked_scores=nb*nq-valid,
            lane_madd_expressions=valid*4*2*2*32,
            wave_butterfly_stage_expressions=valid*4*2*5)
    single,pair=arm(1,valid),arm(2,pairs)
    return dict(schema=1,state="QSA_LOGICAL_WORK_ONLY",scenario=scenario,block_keys=nb,query_rows=nq,
        visible_scores=valid,active_pair_query_groups=pairs,wave32=single,pair=pair,
        query_stage_bytes_saved=single["staged_query_bytes"]-pair["staged_query_bytes"],
        query_lds_read_expression_bytes_saved=single["visible_query_lds_read_expression_bytes"]-pair["visible_query_lds_read_expression_bytes"],
        topk_logical_interface=dict(k=512,score_input_once_bytes=nb*nq*4,selected_index_output_bytes=nq*512*4,
            row_block_items=ceildiv(nb,1024),tie_scan_items_gate_possible=ceildiv(nb,1024)>=16),
        limitations=["Source-level logical expression counts for admitted single-sequence layouts only; not DRAM bytes, issued instructions or timing.",
                     "Query bytes repeated across groups may hit cache. Lane-broadcast indices, coalescing, register reuse and compiler optimization not modeled.",
                     "Top-K interface counts one logical input pass and selected indices; actual radix/selection work and ties depend on values.",
                     "No QSA attention/gather/KV traffic, graph replay frequency, model layer count, occupancy or GPU speedup inferred."])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--keys",type=int,required=True);p.add_argument("--queries",type=int,required=True)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    with a.out.open("x",encoding="utf-8") as f:json.dump(estimate(a.keys,a.queries),f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
