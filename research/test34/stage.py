"""Layer a checked, narrow Nano change over the attested Test33 tree."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
src = Path(sys.argv[1]).resolve()
prior = json.loads(Path("work/source33.json").read_bytes())
files = prior["files"]
targets = ["src/models/nemochonk.cpp", "src/models/models.h", "src/llama-context.cpp",
           "common/speculative.cpp", "tools/server/server-context.cpp"]
headers = ["src/nano34.h", "common/nano34.h"]

def record(path):
    raw = (src/path).read_bytes()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())

for p, item in files.items():
    if record(p) != item:
        raise ValueError("Test33 input drift " + p)
patch = (here/"nano.patch").read_bytes().replace(b"\r\n", b"\n")
if [line[6:] for line in patch.decode().splitlines() if line.startswith("+++ b/")] != targets:
    raise ValueError("unexpected patch scope")
if not set(targets) <= files.keys():
    raise ValueError("unattested input")
# The Windows runner may check out the inherited model source as CRLF.
model = src/targets[0]
model.write_bytes(model.read_bytes().replace(b"\r\n", b"\n"))
subprocess.run(["git","apply","--whitespace=error","-"],input=patch,cwd=src,check=True)
for path in headers:
    with (src/path).open("xb") as out:
        out.write((here/"nano34.h").read_bytes().replace(b"\r\n", b"\n"))
delta = targets + headers
files.update({p:record(p) for p in delta})
prior["test34_delta"] = delta
Path("work/source34.json").write_text(json.dumps(prior,sort_keys=True,indent=2)+"\n",encoding="utf-8")
print("Test34 staged",delta)
