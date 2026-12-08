"""Compile the exact compact row mapping against all 1–7 proposal widths."""
import json
import re
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
spec = json.loads((root/"instrumentation/dflash_anchor.json").read_bytes())
matches = [re.search(r"static int64_t q4r_dflash_selector_row\([^}]+\}",e["after"])
           for e in spec["edits"]]
code, = [m.group(0) for m in matches if m]
harness = """#include <cassert>
#include <cstdint>
#include <cstdio>
#include <initializer_list>
""" + code + """
int main() {
    for (int64_t rows=2; rows<=8; ++rows) {
        for (bool compact : {false,true}) {
            const int64_t source_rows = rows - (compact ? 1 : 0);
            for (int64_t pos=1; pos<rows; ++pos) {
                const auto row = q4r_dflash_selector_row(pos,compact);
                assert(row >= 0 && row < source_rows);
                assert(row + (compact ? 1 : 0) == pos);
                if (pos > 1) {
                    const auto prev = q4r_dflash_selector_row(pos-1,compact);
                    assert(prev+1 == row);
                }
            }
        }
    }
    puts("14 width/layout cases passed (row mapping only, no GPU)");
}
"""
with tempfile.TemporaryDirectory() as t:
    s, exe = Path(t)/"test.cpp", Path(t)/"test"
    s.write_text(harness)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror",str(s),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
