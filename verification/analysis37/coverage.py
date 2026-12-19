"""Run after staging Test37. Arguments are staged engine root and C++17 compiler."""
from pathlib import Path
import subprocess
import sys
import tempfile
import re

def paired(previous,current):
    """Public prose proxy, preserving case. No model tokenizer or private chats."""
    ids={}
    def words(title):
        body=(Path(__file__).resolve().parents[2]/"docs"/(title+".md")).read_text(encoding="utf-8")
        # Exclude Markdown link targets, keep labels and literal punctuation.
        body=re.sub(r"\]\([^)\n]+\)","]",body)
        return [ids.setdefault(w,len(ids)+1) for w in re.findall(r"\w+|[^\s\w]",body)]
    prior=[]
    for title in previous:
        prior+=words(title)+[-1]
    target=words(current)
    return " ".join(map(str,[len(prior),len(target)]+prior+target))+"\n"

root=Path(sys.argv[1]).resolve()
server=(root/"tools/server/server-context.cpp").read_text(encoding="utf-8")
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp)
    (t/"lookup.inc").write_text(server[server.index("struct q4r_lookup32 {"):server.index("struct server_slot {")],encoding="utf-8")
    exe=t/"coverage.exe"
    subprocess.run([sys.argv[2],"-std=c++17","-O2","-I",str(t),"-I",str(root/"common"),str(Path(__file__).with_suffix(".cpp")),"-o",str(exe)],check=True)
    cases=paired(["TEST34_STUDIO","TEST35_STUDIO"],"TEST36_STUDIO")
    cases+=paired(["TEST35_RESULTS","TEST36_PLAN"],"TEST36")
    subprocess.run([str(exe)],input=cases,text=True,check=True)
