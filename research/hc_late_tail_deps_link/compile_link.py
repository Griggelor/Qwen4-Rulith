"""Compile actual original/candidate dispatcher, optional full link and CI-local version smoke."""
import argparse,importlib.util,json,os,re,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"hc_late_tail_deps"))
from stage_deps import stage_deps,SOURCE,BASE,digest
from compile_tu import run_bounded,file_record
CANDIDATE="96312f12e98e42278ea6f0cfdb919accb9662da3814dd423a3490c741533c695"
class StopAfterObjects(Exception):pass

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--recipe",type=Path,required=True)
    p.add_argument("--expected-candidate",required=True)
    p.add_argument("--link-server",action="store_true")
    p.add_argument("--reference-runtime",type=Path)
    p.add_argument("--evidence",type=Path)
    a=p.parse_args()
    if a.expected_candidate!=CANDIDATE:raise ValueError("exact qualified candidate source digest required")
    if a.reference_runtime and not a.link_server:p.error("runtime smoke requires server link")
    if a.evidence and a.evidence.exists():raise FileExistsError("new evidence path required")
    report=dict(schema=1,scope="HC_LATE_TAIL_DEPS_RESEARCH_BUILD_ONLY",physical_gpu="NOT_RUN",model="NOT_RUN",
        portable_release=False,project_commit=os.environ.get("GITHUB_SHA"),original_source_sha256=BASE,
        candidate_source_sha256=CANDIDATE,default="OFF",build_logs={})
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
        if a.link_server:
            bin=Path(m.BUILD)/"bin"
            names=("llama-server.exe","ggml-hip.dll")
            if any((bin/name).exists() for name in names):raise ValueError("link outputs must not preexist")
            report["build_logs"]["link"]=run_bounded(["cmake","--build",m.BUILD,"--target","llama-server"],root/"hc-late-tail-deps-link.log",env,cwd)
            report["linked"]={name:file_record(bin/name) for name in names}
            report["linked_object"]=file_record(obj)
            if report["linked_object"]["sha256"]==before["sha256"] or digest(src.read_bytes())!=CANDIDATE:
                raise ValueError("final link source/object identity drift")
            print("Q4R_HC_LATE_TAIL_DEPS_SERVER_LINK PASS "+json.dumps(report["linked"],sort_keys=True),flush=True)
            if a.reference_runtime:
                from smoke_deps import smoke
                report["runtime_smoke"]=smoke(a.reference_runtime.resolve(),bin,root/"hc-late-tail-deps-smoke-runtime")
                for name,record in report["linked"].items():
                    if report["runtime_smoke"]["own_binaries"][name]!=record:
                        raise ValueError("smoke identity differs from linked output")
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
