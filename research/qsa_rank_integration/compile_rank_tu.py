"""Actual original and rank-candidate full HIP expand.cu objects, research only."""
import argparse,importlib.util,json,subprocess
from pathlib import Path
from stage_rank import stage_rank,SOURCE,BLOB,git_blob,digest
from compile_tu import run_bounded,file_record
class StopAfterObjects(Exception):pass

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--recipe",type=Path,required=True)
    a=p.parse_args();root=a.recipe.resolve()
    spec=importlib.util.spec_from_file_location("q4r_pinned_bootstrap",root/"bootstrap/bootstrap.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    original=m.run
    expected=["cmake","--build",m.BUILD,"--target","llama-server","llama-quantize","llama-bench","llama-perplexity"]
    def run(cmd,cwd=None,label="",env=None):
        if list(cmd)!=expected:
            if label=="ninja":raise ValueError("pinned build command drift")
            return original(cmd,cwd=cwd,label=label,env=env)
        src=Path(m.TREE)/SOURCE
        if not env or git_blob(src.read_bytes())!=BLOB:
            raise ValueError("exact replay or compiler environment absent")
        ninja=root/"toolchain/ninja.exe"
        listing=subprocess.check_output([str(ninja),"-C",m.BUILD,"-t","targets","all"],env=env,text=True,encoding="utf-8",errors="replace")
        targets=[line.rsplit(": ",1)[0] for line in listing.splitlines() if ": " in line]
        targets=[t for t in targets if t.replace("\\","/").endswith("/expand.cu.obj")]
        if len(targets)!=1 or "/ggml-hip.dir/" not in targets[0].replace("\\","/"):
            raise ValueError("require one actual HIP expand object")
        obj=Path(m.BUILD)/targets[0]
        if obj.exists():raise ValueError("original object must not preexist")
        cmd=[str(ninja),"-C",m.BUILD,"-j","1",targets[0]]
        run_bounded(cmd,root/"qsa-rank-original.log",env,cwd)
        before=file_record(obj)
        print("Q4R_QSA_RANK_ORIGINAL_TU PASS "+json.dumps(before,sort_keys=True),flush=True)
        stage_rank(Path(m.TREE))
        obj.unlink()
        run_bounded(cmd,root/"qsa-rank-candidate.log",env,cwd)
        after=file_record(obj)
        if before["sha256"]==after["sha256"]:raise ValueError("candidate object unchanged")
        print("Q4R_QSA_RANK_CANDIDATE_TU PASS "+json.dumps(after,sort_keys=True)+" physical_gpu=NOT_RUN",flush=True)
        raise StopAfterObjects()
    m.run=run
    try:
        try:m.build()
        except StopAfterObjects:return
        raise RuntimeError("pinned expansion object gate not executed")
    finally:m.run=original
if __name__=="__main__":main()
