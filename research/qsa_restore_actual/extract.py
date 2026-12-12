"""Extract actual Test18 restore and active-block methods; no runtime modifications."""
import argparse,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"expert_plan_integration"))
from stage import replay,function,digest
SOURCE="src/llama-memory-hybrid-idx.cpp"
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    root=a.engine.resolve()
    target=root/SOURCE
    original=target.read_text(encoding="utf-8")
    old=function(original,"int64_t llama_memory_hybrid_idx_context::qsa_active_blocks(")
    old=old.replace("::qsa_active_blocks(","::original_active_blocks(",1)
    replay(root)
    s=target.read_text(encoding="utf-8")
    names=("static bool hybrid_idx_restored_needs_ranking(",
           "static int64_t hybrid_idx_active_cell_bound(",
           "void llama_memory_hybrid_idx::state_read(",
           "int64_t llama_memory_hybrid_idx_context::qsa_active_blocks(")
    parts=[function(s,n) for n in names]
    if "hybrid_idx_active_cell_bound(cells.seq_cell_count(s), p0, p1)" not in parts[-1]:
        raise ValueError("actual bound call missing")
    if "mem_idx->state_read_sinfo" not in parts[-2] or "hybrid_idx_restored_needs_ranking" not in parts[-2]:
        raise ValueError("actual restore hook missing")
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:f.write("\n\n".join(parts+[old])+"\n")
    print("Q4R_RESTORE_ACTUAL_EXTRACT PASS source_sha256="+digest(target.read_bytes())+
          " methods=5 patched_source_only=1 physical_gpu=NOT_RUN")
if __name__=="__main__":main()
