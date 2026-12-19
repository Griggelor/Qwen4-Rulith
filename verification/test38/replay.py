"""Compile policy tests and the actual server learner from the staged sources."""
from pathlib import Path
import subprocess
import sys
import tempfile

here=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve()
text=(src/"tools/server/server-context.cpp").read_text(encoding="utf-8")
def part(a,b):
    if text.count(a)!=1: raise ValueError(a)
    start=text.index(a)
    return text[start:text.index(b,start)]
with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)
    (out/"lookup.inc").write_text(part("struct q4r_lookup32 {","struct server_slot {"),encoding="utf-8")
    (out/"staged.inc").write_text(part("    struct spec_adapt_t {","    // Model-scoped Test03")+
        part("    void q4r_single_reset(","    bool add_bos_token = true;"),encoding="utf-8")
    sim=(here.parent/"test34/replay.cpp").read_text(encoding="utf-8")
    sim=sim.replace('struct Task { int id=1; } work;', '''bool truncated=false;
    struct Task { int id=1; struct { struct { unsigned seed=LLAMA_DEFAULT_SEED; } sampling; } params; } work;''')
    sim=sim.replace("q4r_single_reset(slots[0]);","q4r_single_reset(slots[0],top);")
    pre='#define LLAMA_DEFAULT_SEED 0xffffffffu\n#include "nano38.h"\n'
    (out/"controller.cpp").write_text(pre+sim.split('int main(){')[0]+(here/'learner.inc').read_text(encoding='utf-8'),encoding='utf-8')
    (out/"wide.cpp").write_text(pre+sim,encoding="utf-8")
    tests=[here/(name+".cpp") for name in ("test_nano38","test_muse38","test_phase38","test_arg38","test_lex38","test_chat38")]
    for test in tests+[here.parent/"test37/test_lex37.cpp",here.parent/"test37/test_muse37.cpp",out/"wide.cpp",out/"controller.cpp"]:
        binary=out/(test.stem+".exe")
        flags=["-Wl,/STACK:33554432"] if sys.platform=="win32" else []
        cmd=[sys.argv[2],"-std=c++17","-O2",*flags]
        for inc in (out,src,src/"src",src/"include",src/"common",src/"tools/server",src/"ggml/include",here.parents[1]/"research"):
            cmd+=["-I",str(inc)]
        subprocess.run(cmd+[str(test),"-o",str(binary)],check=True)
        subprocess.run([str(binary)],check=True)
        print(test.stem,"PASS")
