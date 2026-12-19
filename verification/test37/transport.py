"""Compare the two Muse optimizations separately on the isolated Windows pair."""
import os
from pathlib import Path
import tempfile
import sys
import re
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"test36"))
import mixed
from muse_pair import run, generate_draft

if os.environ.get("TEST36_TINY_CONTRACT")!="1":
    raise ValueError("isolated synthetic DLL required")
exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    data,offset=mixed.generate(root/"muse.gguf")
    mixed.binary(root/"muse.gguf",data,offset,0)
    generate_draft(root/"draft.gguf")
    target=run(exe,root,False,True)
    baseline=None
    for pack,anchor in ((0,0),(1,0),(1,1)):
        os.environ.update(Q4R_MUSE_PACK37=str(pack),Q4R_MUSE_ANCHOR37=str(anchor))
        stats=[]
        outputs=run(exe,root,True,True,stats=stats)
        log=(root/"pair.log").read_text(encoding="utf-8",errors="replace")
        for line in log.splitlines():
            if "Q4R_MUSE_PACK37" in line or "Q4R_MUSE_ANCHOR37" in line:
                print("transport",line,flush=True)
        if f"Q4R_MUSE_PACK37 admitted=1 enabled={pack}" not in log:
            raise RuntimeError("incorrect selector admission")
        actual="Q4R_MUSE_PACK37 active=1 rows=4 width=20 padded=64 transfers=1" in log
        if actual!=bool(pack):
            raise RuntimeError("incorrect selector transfer")
        skipped="Q4R_MUSE_ANCHOR37 skipped=1 rows=4 projected=3" in log
        if skipped!=bool(anchor):
            raise RuntimeError("incorrect anchor projection")
        if baseline is None: baseline=stats
        if outputs!=target or stats!=baseline or not all(0<a<d and v>0 for d,a,v in stats):
            raise RuntimeError("changed mixed continuation or verifier outcomes")
        print("Test37 transport PASS",pack,anchor,stats,flush=True)
