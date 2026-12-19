"""Attest the Test35 input, then apply only the bounded Test36 delta."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
src = Path(sys.argv[1]).resolve()
prior = json.loads(Path("work/source35.json").read_bytes())
files = prior["files"]
targets = ["src/llama-vocab.cpp", "common/speculative.h", "common/speculative.cpp", "common/muse35.h",
           "tools/server/server-context.cpp", "src/nano34.h", "src/models/nemochonk.cpp"]
headers = ["common/nano36.h", "common/round36.h"]


def record(path):
    raw = (src/path).read_bytes()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


for p, item in files.items():
    if record(p) != item:
        raise ValueError("Test35 input drift " + p)
if not set(targets) <= files.keys() or set(headers) & files.keys():
    raise ValueError("unexpected source inventory")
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
prior["test36_delta"] = delta
Path("work/source36.json").write_text(json.dumps(prior, sort_keys=True, indent=2)+"\n", encoding="utf-8")
print("Test36 staged", delta)
