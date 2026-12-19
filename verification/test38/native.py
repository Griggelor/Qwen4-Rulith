"""Test the shipped argument parser and an isolated small mixed DFlash-2 pair."""
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"test36"))
import mixed
from muse_pair import run, generate_draft

if os.environ.get("TEST36_TINY_CONTRACT")!="1":
    raise ValueError("isolated small-pair contract required")
tiny,shipping=[Path(x).resolve() for x in sys.argv[1:]]
if tiny==shipping: raise ValueError("use distinct servers")

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    data,offset=mixed.generate(root/"muse.gguf")
    mixed.binary(root/"muse.gguf",data,offset,0)
    generate_draft(root/"draft.gguf")
    for policy,first,last,result in [("",4,3,3),("first",4,3,4),("first",4,0,0),("first",3,3,3)]:
        env=dict(os.environ,Q4R_PERF_PROBE_ONLY="1",Q4R_DUPLICATE_MAX38=policy)
        cmd=[str(shipping),"-m",str(root/"muse.gguf"),"--device","none","-ngl","0","-np","1",
             "--spec-type","draft-mtp","--spec-draft-n-min","0","--spec-draft-n-max",str(first),
             "--spec-draft-n-max",str(last),"-lv","5"]
        p=subprocess.run(cmd,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
        log=p.stdout.decode(errors="replace")
        marker=f"Q4R_MAX38 count=2 first={first} last={last} conflict={int(first!=last)} mtp=1 override={int(result!=last)} parsed={result}"
        if marker not in log or p.returncode!=0 or "Q4R_PERF_PROBE only=1" not in log:
            print(log[-1800:])
            raise RuntimeError("maximum precedence "+marker)
        print("Parser PASS",marker,flush=True)
    target=run(tiny,root,False,True)
    # Block stays four rows. Compare a hard limit of two with/without
    # prefix projection, and a one-token edge at the minimum.
    for cap in (2,1):
        previous=None
        for enabled in (0,1):
            os.environ.update(STRIX_SPEC_DRAFT_CAP=str(cap),Q4R_MUSE_PREFIX38=str(enabled),
                              Q4R_PHASE38=str(enabled))
            stats=[]
            out=run(tiny,root,True,True,stats=stats)
            log=(root/"pair.log").read_text(encoding="utf-8",errors="replace")
            for line in log.splitlines():
                if any(m in line for m in ("Q4R_MUSE38_","Q4R_PHASE38 ")): print("prefix",line,flush=True)
            active=f"Q4R_MUSE38_PREFIX rows=4 projected={cap} omitted={3-cap}" in log
            limit=re.search(rf"Q4R_MUSE38_LIMIT .*?initialized=3 runtime={cap} .*?chosen={cap}\b",log)
            if not limit or bool(enabled)!=active or f"block_rows=4 offered={cap} cap={cap}" not in log:
                raise RuntimeError("missing cap or projection")
            if ("Q4R_PHASE38 family=muse" in log)!=bool(enabled):
                raise RuntimeError("phase gates")
            if out!=target or (previous is not None and stats!=previous):
                raise RuntimeError("changed verified sequence or counters")
            if not all(0<a<d and v>0 and d<=v*cap for d,a,v in stats):
                raise RuntimeError("outcome or cap")
            previous=stats
            print("Test38 prefix PASS",cap,enabled,stats,flush=True)
