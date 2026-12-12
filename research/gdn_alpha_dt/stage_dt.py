"""Compose one default-off lifetime dependency on the exact linked GDN alpha source."""
import argparse,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"gdn_alpha_integration"))
from stage_alpha import stage_alpha,SOURCE,replay,once,digest
BASE="63e928e06380892f55b3de681a1b74470e154e7f8107da41a71189f6fb668360"
ANCHOR="    const bool disable_fusion = ggml_cuda_fusion_disabled();\n\n    if (!disable_fusion) {"
HEADER_ANCHOR="static bool q4r_try_gdn_alpha(ggml_backend_cuda_context&ctx,ggml_cgraph*g,int i){"
def stage_dt(tree,expected=None):
    target=tree/SOURCE
    raw=target.read_bytes()
    if digest(raw)!=BASE:raise ValueError("exact qualified alpha source required")
    s=raw.decode()
    head=(HERE/"dt_plan.hpp").read_text(encoding="utf-8")
    prefix='#pragma once\n#include "../gdn_alpha_integration/matcher.hpp"\n'
    if not head.startswith(prefix):raise ValueError("dt helper header drift")
    body=head[len(prefix):]
    hook=(HERE/"hook.inc").read_text(encoding="utf-8")
    out=once(s,HEADER_ANCHOR,body+"\n"+HEADER_ANCHOR)
    out=once(out,ANCHOR,ANCHOR.split("\n\n")[0]+"\n"+hook+"\n    if (!disable_fusion) {")
    if once(once(out,body+"\n"+HEADER_ANCHOR,HEADER_ANCHOR),
            ANCHOR.split("\n\n")[0]+"\n"+hook+"\n    if (!disable_fusion) {",ANCHOR)!=s:
        raise ValueError("dt-only composition roundtrip")
    sha=digest(out.encode())
    if expected is not None and sha!=expected:raise ValueError("source/native dt candidate digest differs")
    target.write_bytes(out.encode())
    print("Q4R_GDN_ALPHA_DT_STAGE PASS before="+BASE+" after="+sha+" roundtrip=PASS default=OFF physical_gpu=NOT_RUN",flush=True)
    return sha

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path,required=True)
    p.add_argument("--replay-test18",action="store_true")
    p.add_argument("--stage-dt",action="store_true")
    a=p.parse_args()
    if not(a.replay_test18 or a.stage_dt):p.error("explicit operation required")
    tree=a.engine.resolve()
    if a.replay_test18:
        replay(tree)
        stage_alpha(tree,BASE)
    if a.stage_dt:stage_dt(tree)
if __name__=="__main__":main()
