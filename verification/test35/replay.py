"""Build the policy tests against the staged headers and server functions."""
from pathlib import Path
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
src = Path(sys.argv[1]).resolve()
text = (src/"tools/server/server-context.cpp").read_text(encoding="utf-8")
start = text.index("namespace q4r_auto28 {")
end = text.index("\nconstexpr int HTTP_POLLING_SECONDS", start)
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    (out/"policy_replay.inc").write_text(text[start:end], encoding="utf-8")
    for test in ("test_auto", "test_muse"):
        binary = out/(test+".exe")
        subprocess.run([sys.argv[2], "-std=c++17", "-O2", "-I", str(out), "-I", str(src/"common"),
                        str(here/(test+".cpp")), "-o", str(binary)], check=True)
        subprocess.run([str(binary)], check=True)
        print(test, "PASS")
