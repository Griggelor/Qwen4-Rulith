"""Attest the Test38 input, then apply only the bounded Test39 delta."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
src = Path(sys.argv[1]).resolve()
prior = json.loads(Path("work/source38.json").read_bytes())
files = prior["files"]
targets = ['common/lex37.h', 'common/nano38.h', 'common/speculative.cpp', 'common/speculative.h', 'src/llama-context.cpp', 'src/llama-graph.cpp', 'src/llama-graph.h', 'src/models/muse-glimmer.cpp', 'tools/server/server-context.cpp', 'tools/server/server.cpp']
headers = ['tools/server/muse39.h']

def record(path):
    raw = (src/path).read_bytes()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


for p, item in files.items():
    if record(p) != item:
        raise ValueError("Test38 input drift " + p)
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
prior["test39_delta"] = delta
Path("work/source39.json").write_text(json.dumps(prior, sort_keys=True, indent=2)+"\n", encoding="utf-8")
print("Test39 staged", delta)
