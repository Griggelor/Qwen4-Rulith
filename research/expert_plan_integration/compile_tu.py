"""Compile original then candidate full MMVQ TU using exact pinned recipe configure.

CI-only: bounded build diagnostics, hashes and optional model-free local-runtime
smoke. No model, GPU, package/export or portable release.
"""
import argparse,hashlib,importlib.util,json,os,subprocess
from collections import deque
from pathlib import Path
from stage import stage,SOURCE,BASE,digest

CANDIDATE="5d29cf6091d50e5c54169fdc27db359ba5e49b40899b124e4b8044875107bc03"
class StopAfterObjects(Exception):pass

def file_record(path):
    if not path.is_file() or path.is_symlink() or path.stat().st_size==0:
        raise ValueError("missing/empty build artifact: "+path.name)
    with path.open("rb") as f:
        return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,"sha256").hexdigest())

def run_bounded(command,log,env,cwd=None):
    with log.open("xb") as f:
        result=subprocess.run(command,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT)
    # Successful logs can exceed the connector's 64 MiB limit. Keep the
    # raw log on runner, return only hash, size and bounded failure tail.
    with log.open("rb") as f:
        info=dict(bytes=log.stat().st_size,sha256=hashlib.file_digest(f,"sha256").hexdigest(),exit=result.returncode)
    print("Q4R_DIRECT_SCAN_BUILD_LOG "+log.name+" "+json.dumps(info,sort_keys=True),flush=True)
    if result.returncode:
        tail=deque(maxlen=50)
        with log.open(encoding="utf-8",errors="replace") as f:
            for line in f:tail.append("".join(c for c in line if c.isprintable())[:1200])
        for line in tail:print(line,flush=True)
        result.check_returncode()
    return info

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--recipe",type=Path,required=True)
    p.add_argument("--link-server",action="store_true")
    p.add_argument("--reference-runtime",type=Path)
    p.add_argument("--evidence",type=Path)
    a=p.parse_args()
    if a.reference_runtime and not a.link_server:p.error("runtime smoke requires server link")
    if a.evidence and a.evidence.exists():raise FileExistsError("new evidence path required")
    root=a.recipe.resolve()
    spec=importlib.util.spec_from_file_location("q4r_pinned_bootstrap",root/"bootstrap/bootstrap.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    original=m.run
    expected=["cmake","--build",m.BUILD,"--target","llama-server","llama-quantize","llama-bench","llama-perplexity"]
    report=dict(schema=1,scope="DIRECT_SCAN_RESEARCH_BUILD_ONLY",physical_gpu="NOT_RUN",
        model="NOT_RUN",portable_release=False,project_commit=os.environ.get("GITHUB_SHA"),
        original_source_sha256=BASE,candidate_source_sha256=CANDIDATE,default="OFF",build_logs={})
    called=False
    def run(cmd,cwd=None,label="",env=None):
        nonlocal called
        if list(cmd)!=expected:
            if label=="ninja":raise ValueError("pinned build command drift")
            return original(cmd,cwd=cwd,label=label,env=env)
        if called or not env or digest((Path(m.TREE)/SOURCE).read_bytes())!=BASE:
            raise ValueError("exact replay or compiler environment absent")
        called=True
        ninja=root/"toolchain/ninja.exe"
        listing=subprocess.check_output([str(ninja),"-C",m.BUILD,"-t","targets","all"],env=env,text=True,encoding="utf-8",errors="replace")
        targets=[line.rsplit(": ",1)[0] for line in listing.splitlines() if ": " in line]
        targets=[t for t in targets if t.replace("\\","/").endswith("/mmvq.cu.obj")]
        if len(targets)!=1 or "/ggml-hip.dir/" not in targets[0].replace("\\","/"):
            raise ValueError("require one actual HIP MMVQ object target")
        obj=Path(m.BUILD)/targets[0]
        if obj.exists():raise ValueError("original object must not preexist")
        command=[str(ninja),"-C",m.BUILD,"-j","1",targets[0]]
        report["build_logs"]["original"]=run_bounded(command,root/"direct-scan-original.log",env,cwd)
        report["original_object"]=file_record(obj)
        print("Q4R_DIRECT_SCAN_ORIGINAL_TU PASS",flush=True)
        stage(Path(m.TREE))
        if digest((Path(m.TREE)/SOURCE).read_bytes())!=CANDIDATE:
            raise ValueError("reviewed schema-3 candidate source drift")
        # Remove the old object so the new source must actually compile.
        obj.unlink()
        report["build_logs"]["candidate"]=run_bounded(command,root/"direct-scan-candidate.log",env,cwd)
        report["candidate_object"]=file_record(obj)
        if report["candidate_object"]["sha256"]==report["original_object"]["sha256"]:
            raise ValueError("candidate object unchanged")
        print("Q4R_DIRECT_SCAN_CANDIDATE_TU PASS physical_gpu=NOT_RUN",flush=True)
        if a.link_server:
            bin=Path(m.BUILD)/"bin"
            if any((bin/name).exists() for name in ("llama-server.exe","ggml-hip.dll")):
                raise ValueError("link outputs must not preexist")
            report["build_logs"]["link"]=run_bounded(
                ["cmake","--build",m.BUILD,"--target","llama-server"],root/"direct-scan-link.log",env,cwd)
            report["linked"]={name:file_record(bin/name) for name in ("llama-server.exe","ggml-hip.dll")}
            # The final link may recompile the object; bind the actual final
            # object identity too, and ensure the staged source survived.
            report["linked_object"]=file_record(obj)
            if (report["linked_object"]["sha256"]==report["original_object"]["sha256"]
                    or digest((Path(m.TREE)/SOURCE).read_bytes())!=CANDIDATE):
                raise ValueError("final link source/object identity drift")
            print("Q4R_DIRECT_SCAN_SERVER_LINK PASS "+json.dumps(report["linked"],sort_keys=True),flush=True)
            if a.reference_runtime:
                from smoke_runtime import smoke
                report["runtime_smoke"]=smoke(a.reference_runtime.resolve(),bin,root/"direct-scan-smoke-runtime")
                for name,record in report["linked"].items():
                    if report["runtime_smoke"]["own_binaries"][name]!=record:
                        raise ValueError("smoke identity differs from linked output")
        raise StopAfterObjects()
    m.run=run
    try:
        try:m.build()
        except StopAfterObjects:pass
        else:raise RuntimeError("pinned MMVQ object gate not executed")
    finally:m.run=original
    if not called:raise RuntimeError("native build was not executed")
    if a.evidence:
        a.evidence.parent.mkdir(parents=True,exist_ok=True)
        with a.evidence.open("x",encoding="utf-8") as f:
            json.dump(report,f,indent=2,sort_keys=True);f.write("\n")
    print("Q4R_DIRECT_SCAN_BUILD_EVIDENCE PASS physical_gpu=NOT_RUN",flush=True)

if __name__=="__main__":main()
