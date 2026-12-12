"""Compile exact native late-tail and dependency candidate actual HIP dispatcher objects only."""
import argparse,importlib.util,json,os,re,subprocess
from pathlib import Path
from stage_deps import stage_deps,SOURCE,BASE,digest
from compile_tu import run_bounded,file_record
class StopAfterObjects(Exception):pass

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--recipe",type=Path,required=True)
    p.add_argument("--expected-candidate",required=True)
    p.add_argument("--evidence",type=Path)
    a=p.parse_args()
    if not re.fullmatch(r"[0-9a-f]{64}",a.expected_candidate):raise ValueError("exact source job digest required")
    if a.evidence and a.evidence.exists():raise FileExistsError("new evidence path required")
    report=dict(schema=1,scope="HC_LATE_TAIL_DEPS_TU_ONLY",physical_gpu="NOT_RUN",model="NOT_RUN",
        portable_release=False,project_commit=os.environ.get("GITHUB_SHA"),original_source_sha256=BASE,
        candidate_source_sha256=a.expected_candidate,default="OFF",build_logs={})
    root=a.recipe.resolve()
    spec=importlib.util.spec_from_file_location("q4r_pinned_bootstrap",root/"bootstrap/bootstrap.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    original=m.run
    expected=["cmake","--build",m.BUILD,"--target","llama-server","llama-quantize","llama-bench","llama-perplexity"]
    called=False
    def run(cmd,cwd=None,label="",env=None):
        nonlocal called
        if list(cmd)!=expected:
            if label=="ninja":raise ValueError("pinned build command drift")
            return original(cmd,cwd=cwd,label=label,env=env)
        src=Path(m.TREE)/SOURCE
        if called or not env or digest(src.read_bytes())!=BASE:raise ValueError("exact replay/compiler environment required")
        called=True
        ninja=root/"toolchain/ninja.exe"
        listing=subprocess.check_output([str(ninja),"-C",m.BUILD,"-t","targets","all"],env=env,text=True,encoding="utf-8",errors="replace")
        targets=[line.rsplit(": ",1)[0] for line in listing.splitlines() if ": " in line]
        targets=[t for t in targets if t.replace("\\","/").endswith("/ggml-cuda.cu.obj") and "/ggml-hip.dir/" in t.replace("\\","/")]
        if len(targets)!=1:raise ValueError("require one actual HIP dispatcher object")
        obj=Path(m.BUILD)/targets[0]
        if obj.exists():raise ValueError("original object must not preexist")
        command=[str(ninja),"-C",m.BUILD,"-j","1",targets[0]]
        report["build_logs"]["original"]=run_bounded(command,root/"hc-late-tail-deps-original.log",env,cwd)
        before=report["original_object"]=file_record(obj)
        print("Q4R_HC_LATE_TAIL_DEPS_ORIGINAL_TU PASS "+str(before),flush=True)
        stage_deps(Path(m.TREE),a.expected_candidate)
        obj.unlink()
        report["build_logs"]["candidate"]=run_bounded(command,root/"hc-late-tail-deps-candidate.log",env,cwd)
        after=report["candidate_object"]=file_record(obj)
        if before["sha256"]==after["sha256"] or digest(src.read_bytes())!=a.expected_candidate:
            raise ValueError("candidate object/source identity drift")
        print("Q4R_HC_LATE_TAIL_DEPS_CANDIDATE_TU PASS "+str(after)+" physical_gpu=NOT_RUN",flush=True)
        raise StopAfterObjects()
    m.run=run
    try:
        try:m.build()
        except StopAfterObjects:pass
        else:raise RuntimeError("actual dispatcher gate not executed")
    finally:m.run=original
    if not called:raise RuntimeError("native build was not executed")
    if a.evidence:
        a.evidence.parent.mkdir(parents=True,exist_ok=True)
        with a.evidence.open("x",encoding="utf-8") as f:
            json.dump(report,f,indent=2,sort_keys=True);f.write("\n")
    print("Q4R_HC_LATE_TAIL_DEPS_BUILD_EVIDENCE PASS physical_gpu=NOT_RUN",flush=True)
if __name__=="__main__":main()
