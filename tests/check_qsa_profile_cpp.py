"""Compile the exact QSA flag and family predicates, no GPU inference."""
import json
import re
import subprocess
import tempfile
from pathlib import Path
root = Path(__file__).resolve().parents[1]
spec = json.loads((root/"instrumentation/graph_trace.json").read_bytes())
src = "\n".join(e["after"] for e in spec["edits"])
helpers = []
for name in ("q4r_qsa_flag","q4r_qsa_family"):
    matches = re.findall(r"static bool "+name+r"\([^}]+\}",src)
    if len(matches) != 1:
        raise RuntimeError("expected exact helper "+name)
    helpers.extend(matches)
harness = """#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cstdio>
""" + "\n".join(helpers) + """
int main() {
    assert(q4r_qsa_family(40,2048,16,2,1,7));
    assert(!q4r_qsa_family(48,2560,24,2,1,7));
    assert(!q4r_qsa_family(40,2048,16,2,0,7));
    assert(!q4r_qsa_family(40,2048,16,2,1,15));
    assert(!q4r_qsa_family(40,2048,16,4,1,7));
    assert(!q4r_qsa_family(40,2048,16,2,1,UINT32_MAX));
    assert(q4r_qsa_flag(nullptr,true));
    assert(!q4r_qsa_flag(nullptr,false));
    assert(!q4r_qsa_flag("0",true));
    assert(q4r_qsa_flag("1",false));
    assert(!q4r_qsa_flag("bad",true));
    assert(q4r_qsa_flag("2",false)); // preserve upstream explicit atoi
    puts("12 exact QSA profile predicate cases passed (no GPU)");
}
"""
with tempfile.TemporaryDirectory() as t:
    s, exe = Path(t)/"test.cpp", Path(t)/"test"
    s.write_text(harness)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror",str(s),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
