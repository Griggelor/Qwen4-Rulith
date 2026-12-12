"""Compose two default-off lifetime dependencies on the exact native late shared-tail source."""
import argparse,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hc_late_tail"))
from stage_tail import stage_tail,SOURCE,replay,once,digest
BASE="a1f739c70efb76c21e4c6f5a20640563a245a25e567859a212b02c27c9015854"
ANCHOR="    const bool disable_fusion = ggml_cuda_fusion_disabled();\n\n    if (!disable_fusion) {"
HEADER_ANCHOR="static bool q4r_try_hc_late_tail(ggml_backend_cuda_context&ctx,ggml_cgraph*g,int i){"
def stage_deps(tree,expected=None):
    target=tree/SOURCE
    raw=target.read_bytes()
    if digest(raw)!=BASE:raise ValueError("exact qualified late-tail source required")
    s=raw.decode()
    head=(HERE/"deps_plan.hpp").read_text(encoding="utf-8")
    prefix='#pragma once\n#include "../hc_late_tail/matcher.hpp"\n'
    if not head.startswith(prefix):raise ValueError("dependency helper header drift")
    body=head[len(prefix):]
    hook=(HERE/"hook.inc").read_text(encoding="utf-8")
    out=once(s,HEADER_ANCHOR,body+"\n"+HEADER_ANCHOR)
    out=once(out,ANCHOR,ANCHOR.split("\n\n")[0]+"\n"+hook+"\n    if (!disable_fusion) {")
    if once(once(out,body+"\n"+HEADER_ANCHOR,HEADER_ANCHOR),
            ANCHOR.split("\n\n")[0]+"\n"+hook+"\n    if (!disable_fusion) {",ANCHOR)!=s:
        raise ValueError("two-root composition roundtrip")
    sha=digest(out.encode())
    if expected is not None and sha!=expected:raise ValueError("source/native dependency candidate digest differs")
    target.write_bytes(out.encode())
    print("Q4R_HC_LATE_TAIL_DEPS_STAGE PASS before="+BASE+" after="+sha+" roundtrip=PASS default=OFF physical_gpu=NOT_RUN",flush=True)
    return sha

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path,required=True)
    p.add_argument("--replay-test18",action="store_true")
    p.add_argument("--stage-deps",action="store_true")
    a=p.parse_args()
    if not(a.replay_test18 or a.stage_deps):p.error("explicit operation required")
    tree=a.engine.resolve()
    if a.replay_test18:
        replay(tree)
        stage_tail(tree,BASE)
    if a.stage_deps:stage_deps(tree)
if __name__=="__main__":main()
