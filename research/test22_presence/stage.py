"""Reproduce Test20 plus sampled MTP proposals, excluding the entire rank cache."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
MTP = RESEARCH / "mtp_presence"

def once(src, old, new):
    if src.count(old) != 1:
        raise ValueError("unexpected source anchor " + old[:80])
    result = src.replace(old, new)
    if result.count(new) != 1 or result.replace(new, old) != src:
        raise ValueError("irreversible edit")
    return result

def patch(tree):
    header = "q4r_presence_depth.hpp"
    target = tree / "common" / header
    if target.exists():
        raise ValueError("unexpected depth header")
    capture = (MTP / "capture.inc").read_text().rstrip()
    proposal = (MTP / "proposal.inc").read_text().rstrip()
    gate = capture[capture.index("                                if (params_base"):capture.rindex("\n                            }")]
    guarded = r'''                                const bool pure=common_speculative_q4r_pure_mtp(spec.get());
                                const int configured=common_speculative_n_max(spec.get());
                                const bool depth2=q4r_presence::depth_two(configured,n_draft_max);
                                if (pure && depth2 && params_base.n_parallel==1) {
                                    q4r_presence_snapshot(slot.smpl.get(),model_tgt,slot.spec_sample.q4r_recent);
                                }
                                const bool ready=slot.spec_sample.q4r_recent.size()==64;
                                static std::atomic<bool> reported[2]{};
                                if (!reported[ready].exchange(true,std::memory_order_relaxed)) {
                                    SRV_INF("Q4R_MTP_ADMISSION schema=1 initialized_mtp=%d depth2=%d snapshot=%d\n",
                                            int(pure),int(depth2),int(ready));
                                    SRV_INF("Q4R_MTP_LIMIT schema=1 configured=%d capacity=%d slots=%d\n",
                                            configured,int(n_draft_max),int(params_base.n_parallel));
                                }'''
    updated = once(capture, gate, guarded)
    draft = once(proposal, "params.n_max==2 && !dp.result_q &&\n                        dp.n_max==2",
                 "q4r_presence::depth_two(params.n_max,dp.n_max) &&\n                        !dp.result_q")
    for rel, old, new in [("tools/server/server-context.cpp",capture,updated),
                          ("common/speculative.cpp",proposal,draft)]:
        path = tree / rel
        raw = path.read_bytes().decode()
        anchor = '#include "speculative.h"'
        out = once(raw, anchor, anchor + '\n#include "' + header + '"')
        out = once(out, old, new)
        path.write_bytes(out.encode())
        # Compile these exact two snippets in the host regression fixture.
        (tree.parent / ("capture22.inc" if old==capture else "proposal22.inc")).write_bytes(new.encode())
    # Normalize the project checkout's CRLF on Windows before hashing engine sources.
    target.write_bytes((HERE / header).read_text(encoding="utf-8").encode("utf-8"))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", type=Path, required=True)
    tree = parser.parse_args().engine.resolve()
    subprocess.run([sys.executable, str(RESEARCH/"test20_fresh_score/stage.py"), "--engine", str(tree)], check=True)
    pins = json.loads((RESEARCH/"test21_cache/parent.json").read_bytes())
    for name, digest in pins.items():
        if hashlib.sha256((tree/name).read_bytes()).hexdigest() != digest:
            raise ValueError("Test20 parent drift " + name)
    subprocess.run([sys.executable, str(MTP/"stage.py"), str(tree), str(tree.parent/"sampler.inc")], check=True)
    patch(tree)

if __name__=="__main__":
    main()
