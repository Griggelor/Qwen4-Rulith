"""Actual original/candidate HIP expand.cu objects and optional full link; research only."""
import argparse,importlib.util,json,os,subprocess
from pathlib import Path
from stage_rank import stage_rank,SOURCE,BLOB,git_blob,digest
from compile_tu import run_bounded,file_record
CANDIDATE="09c1d7c7cc6e94aba3ae00a043b34b7401a5f2e1cd12781d7d3ad82c29e71318"
class StopAfterObjects(Exception):pass

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--recipe",type=Path,required=True)
    p.add_argument("--link-server",action="store_true")
    p.add_argument("--evidence",type=Path)
    a=p.parse_args();root=a.recipe.resolve()
    if a.evidence and a.evidence.exists():raise FileExistsError("new evidence path required")
    report=dict(schema=1,scope="QSA_RANK_RESEARCH_BUILD_ONLY",physical_gpu="NOT_RUN",model="NOT_RUN",runtime_smoke="NOT_RUN",portable_release=False,project_commit=os.environ.get("GITHUB_SHA"),original_source_git_blob=BLOB,candidate_source_sha256=CANDIDATE,default="OFF",build_logs={})
    called=False
    spec=importlib.util.spec_from_file_location("q4r_pinned_bootstrap",root/"bootstrap/bootstrap.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    original=m.run
    expected=["cmake","--build",m.BUILD,"--target","llama-server","llama-quantize","llama-bench","llama-perplexity"]
    def run(cmd,cwd=None,label="",env=None):
        nonlocal called
        if list(cmd)!=expected:
            if label=="ninja":raise ValueError("pinned build command drift")
            return original(cmd,cwd=cwd,label=label,env=env)
        src=Path(m.TREE)/SOURCE
        if called or not env or git_blob(src.read_bytes())!=BLOB:
            raise ValueError("exact replay or compiler environment absent")
        called=True
        report["original_source_sha256"]=digest(src.read_bytes())
        ninja=root/"toolchain/ninja.exe"
        listing=subprocess.check_output([str(ninja),"-C",m.BUILD,"-t","targets","all"],env=env,text=True,encoding="utf-8",errors="replace")
        targets=[line.rsplit(": ",1)[0] for line in listing.splitlines() if ": " in line]
        targets=[t for t in targets if t.replace("\\","/").endswith("/expand.cu.obj")]
        if len(targets)!=1 or "/ggml-hip.dir/" not in targets[0].replace("\\","/"):
            raise ValueError("require one actual HIP expand object")
        obj=Path(m.BUILD)/targets[0]
        if obj.exists():raise ValueError("original object must not preexist")
        cmd=[str(ninja),"-C",m.BUILD,"-j","1",targets[0]]
        report["build_logs"]["original"]=run_bounded(cmd,root/"qsa-rank-original.log",env,cwd)
        before=report["original_object"]=file_record(obj)
        print("Q4R_QSA_RANK_ORIGINAL_TU PASS "+json.dumps(before,sort_keys=True),flush=True)
        stage_rank(Path(m.TREE))
        if digest(src.read_bytes())!=CANDIDATE:raise ValueError("reviewed rank candidate source drift")
        obj.unlink()
        report["build_logs"]["candidate"]=run_bounded(cmd,root/"qsa-rank-candidate.log",env,cwd)
        after=report["candidate_object"]=file_record(obj)
        if before["sha256"]==after["sha256"]:raise ValueError("candidate object unchanged")
        print("Q4R_QSA_RANK_CANDIDATE_TU PASS "+json.dumps(after,sort_keys=True)+" physical_gpu=NOT_RUN",flush=True)
        if a.link_server:
            bin=Path(m.BUILD)/"bin"
            names=("llama-server.exe","ggml-hip.dll")
            if any((bin/name).exists() for name in names):raise ValueError("link outputs must not preexist")
            report["build_logs"]["link"]=run_bounded(["cmake","--build",m.BUILD,"--target","llama-server"],root/"qsa-rank-link.log",env,cwd)
            report["linked"]={name:file_record(bin/name) for name in names}
            report["linked_object"]=file_record(obj)
            if report["linked_object"]["sha256"]==before["sha256"] or digest(src.read_bytes())!=CANDIDATE:
                raise ValueError("final link source/object identity drift")
            print("Q4R_QSA_RANK_SERVER_LINK PASS "+json.dumps(report["linked"],sort_keys=True),flush=True)
        raise StopAfterObjects()
    m.run=run
    try:
        try:m.build()
        except StopAfterObjects:pass
        else:raise RuntimeError("pinned expansion object gate not executed")
    finally:m.run=original
    if not called:raise RuntimeError("native build was not executed")
    if a.evidence:
        a.evidence.parent.mkdir(parents=True,exist_ok=True)
        with a.evidence.open("x",encoding="utf-8") as f:
            json.dump(report,f,indent=2,sort_keys=True);f.write("\n")
    print("Q4R_QSA_RANK_BUILD_EVIDENCE PASS physical_gpu=NOT_RUN",flush=True)
if __name__=="__main__":main()
