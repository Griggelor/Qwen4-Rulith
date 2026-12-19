"""Attest Test34, verify the upstream Muse graph, and apply the Test35 delta."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
src = Path(sys.argv[1]).resolve()
prior = json.loads(Path("work/source34.json").read_bytes())
files = prior["files"]
muse = "src/models/muse-glimmer.cpp"
targets = ["src/models/nemochonk.cpp", "src/models/models.h", "src/llama-context.cpp",
           muse, "common/speculative.cpp", "tools/server/server-context.cpp"]
headers = ["src/phase35.h", "common/auto35.h", "common/muse35.h"]


def record(path):
    raw = (src/path).read_bytes()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


for p, item in files.items():
    if record(p) != item:
        raise ValueError("Test34 input drift " + p)
if record(muse)["sha256"] != "a0f5a1a7af75e96fb5509b1cba99bb99226a310e172fbd3ccc628486eecf966d":
    raise ValueError("upstream Muse graph drift")
if not (set(targets) - {muse}) <= files.keys():
    raise ValueError("unattested Test34 input")
patch = (here/"engine.patch").read_bytes().replace(b"\r\n", b"\n")
for prefix in ("--- a/", "+++ b/"):
    if [line[6:] for line in patch.decode().splitlines() if line.startswith(prefix)] != targets:
        raise ValueError("unexpected patch scope")
subprocess.run(["git", "apply", "--whitespace=error", "-"], input=patch, cwd=src, check=True)
for path in headers:
    with (src/path).open("xb") as out:
        out.write((here/Path(path).name).read_bytes().replace(b"\r\n", b"\n"))
delta = targets + headers
files.update({p:record(p) for p in delta})
prior["test35_delta"] = delta
Path("work/source35.json").write_text(json.dumps(prior, sort_keys=True, indent=2)+"\n", encoding="utf-8")
print("Test35 staged", delta)
