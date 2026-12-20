"""Run the offline TLAR-inspired ablation against an assembled Test39 engine."""
from pathlib import Path
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "analysis38"))
from sources import stream


def main():
    src = Path(sys.argv[1]).resolve()
    server = (src / "tools/server/server-context.cpp").read_text(encoding="utf-8")
    a, b = "struct q4r_lookup32 {", "struct server_slot {"
    if server.count(a) != 1 or server.count(b) != 1 or server.index(a) >= server.index(b):
        raise ValueError("lookup scope")
    cases = stream(["TEST34_STUDIO", "TEST35_STUDIO"], "TEST36_STUDIO")
    cases += stream(["TEST35_RESULTS", "TEST36_PLAN"], "TEST36")
    cases += stream(["TEST38_RESULTS", "TEST39"], "TEST39_PREFILL")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "lookup.inc").write_text(server[server.index(a):server.index(b)], encoding="utf-8")
        exe = tmp / "tlar_probe.exe"
        subprocess.run([sys.argv[2], "-std=c++17", "-O2", "-I", str(tmp), "-I", str(src / "common"),
                        str(here / "tlar_probe.cpp"), "-o", str(exe)], check=True)
        subprocess.run([str(exe)], input=cases, text=True, check=True)


if __name__ == "__main__":
    main()
