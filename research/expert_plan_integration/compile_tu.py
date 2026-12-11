"""Compile original then candidate full MMVQ TU using exact pinned recipe configure."""
import argparse,importlib.util,subprocess
from pathlib import Path
from stage import stage,SOURCE,BASE,digest
class StopAfterObjects(Exception):pass
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--recipe",type=Path,required=True);p.add_argument("--link-server",action="store_true");a=p.parse_args()
    root=a.recipe.resolve()
    spec=importlib.util.spec_from_file_location("q4r_pinned_bootstrap",root/"bootstrap/bootstrap.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    original=m.run
    expected=["cmake","--build",m.BUILD,"--target","llama-server","llama-quantize","llama-bench","llama-perplexity"]
    def run(cmd,cwd=None,label="",env=None):
        if list(cmd)!=expected:
            if label=="ninja":raise ValueError("pinned build command drift")
            return original(cmd,cwd=cwd,label=label,env=env)
        if not env or digest((Path(m.TREE)/SOURCE).read_bytes())!=BASE:
            raise ValueError("exact replay or compiler environment absent")
        ninja=root/"toolchain/ninja.exe"
        listing=subprocess.check_output([str(ninja),"-C",m.BUILD,"-t","targets","all"],env=env,text=True,encoding="utf-8",errors="replace")
        targets=[line.rsplit(": ",1)[0] for line in listing.splitlines() if ": " in line]
        targets=[t for t in targets if t.replace("\\","/").endswith("/mmvq.cu.obj")]
        if len(targets)!=1:raise ValueError("require one actual HIP MMVQ object target")
        cmd=[str(ninja),"-C",m.BUILD,"-j","1",targets[0]]
        original(cmd,label="actual original Test18 MMVQ object",env=env)
        print("Q4R_DIRECT_SCAN_ORIGINAL_TU PASS",flush=True)
        stage(Path(m.TREE))
        original(cmd,label="actual default-off candidate MMVQ object",env=env)
        print("Q4R_DIRECT_SCAN_CANDIDATE_TU PASS physical_gpu=NOT_RUN",flush=True)
        if a.link_server:
            original(["cmake","--build",m.BUILD,"--target","llama-server"],label="actual candidate full server link",env=env)
            servers=list(Path(m.BUILD).rglob("llama-server.exe"))
            if len(servers)!=1 or not servers[0].is_file() or servers[0].stat().st_size==0:
                raise ValueError("require one linked candidate llama-server.exe")
            print("Q4R_DIRECT_SCAN_SERVER_LINK PASS sha256="+digest(servers[0].read_bytes())+" physical_gpu=NOT_RUN",flush=True)
        raise StopAfterObjects()
    m.run=run
    try:
        try:m.build()
        except StopAfterObjects:return
        raise RuntimeError("pinned MMVQ object gate not executed")
    finally:m.run=original
if __name__=="__main__":main()
