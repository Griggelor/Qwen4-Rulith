"""Attest the Test37 input, then apply only the bounded Test38 delta."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
src = Path(sys.argv[1]).resolve()
prior = json.loads(Path("work/source37.json").read_bytes())
files = prior["files"]
targets = ['common/arg.cpp', 'common/lex37.h', 'common/chat37.h', 'common/speculative.cpp', 'tools/server/server-context.cpp', 'src/llama-cparams.h', 'src/llama-graph.h', 'src/llama-context.h', 'src/llama-context.cpp', 'src/muse37.h', 'src/models/dflash.cpp']
headers = ['common/draftmax38.h', 'common/nano38.h', 'tools/server/muse38.h', 'src/phase38.h']

def record(path):
    raw = (src/path).read_bytes()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


for p, item in files.items():
    if record(p) != item:
        raise ValueError("Test37 input drift " + p)
# arg.cpp was unchanged in Test37. Pin the original bytes separately.
if record("common/arg.cpp")["sha256"] != "0cb9319c8d2901bc874976abac343eabe5b59a4f996148726970ee17ebb5da12":
    raise ValueError("pinned parser drift")
if not set(targets) - {"common/arg.cpp"} <= files.keys() or set(headers) & files.keys():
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
prior["test38_delta"] = delta
Path("work/source38.json").write_text(json.dumps(prior, sort_keys=True, indent=2)+"\n", encoding="utf-8")
print("Test38 staged", delta)
