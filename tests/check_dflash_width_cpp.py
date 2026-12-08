"""Compile the exact short-block width helper; no inference claims."""
import json
import re
import subprocess
import tempfile
from pathlib import Path
root = Path(__file__).resolve().parents[1]
spec = json.loads((root/"instrumentation/mtp_history.json").read_bytes())
matches = [re.search(r"static int32_t q4r_dflash_width\([^}]+\}",e["after"]) for e in spec["edits"]]
code, = [m.group(0) for m in matches if m]
harness = """#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
""" + code + """
int main() {
    int cases = 0;
    for (int configured=1;configured<=7;++configured)
        for (int cap=-1;cap<=8;++cap)
            for (int min=0;min<=configured;++min)
                for (int flags=0;flags<8;++flags) {
                    const bool eligible = flags & 1, requested = flags & 2;
                    const float temp = flags & 4 ? 0.7f : 0.0f;
                    const int got = q4r_dflash_width(configured,cap,min,eligible,requested,temp);
                    assert(got>=1 && got<=configured);
                    if (!eligible || !requested || temp!=0 || cap<=0 || cap<min) assert(got==configured);
                    else assert(got==std::min(configured,cap));
                    ++cases;
                }
    printf("%d width/guard cases passed (helper only, no GPU)\\n",cases);
}
"""
with tempfile.TemporaryDirectory() as t:
    s, exe = Path(t)/"test.cpp", Path(t)/"test"
    s.write_text(harness)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror",str(s),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
