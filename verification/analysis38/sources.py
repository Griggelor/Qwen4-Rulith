"""Reproduce the two public coverage probes with independent source controls."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

here=Path(__file__).resolve().parent
docs=here.parents[1]/"docs"

def stream(previous,current):
    # Same case-sensitive word and punctuation mapping as analysis37/coverage.py.
    ids={}
    def words(title):
        body=(docs/(title+".md")).read_text(encoding="utf-8")
        body=re.sub(r"\]\([^)\n]+\)","]",body)
        return [ids.setdefault(w,len(ids)+1) for w in re.findall(r"\w+|[^\s\w]",body)]
    prior=[]
    for title in previous: prior+=words(title)+[-1]
    target=words(current)
    return " ".join(map(str,[len(prior),len(target)]+prior+target))+"\n"

if __name__=="__main__":
    src=Path(sys.argv[1]).resolve()
    server=(src/"tools/server/server-context.cpp").read_text(encoding="utf-8")
    a,b="struct q4r_lookup32 {","struct server_slot {"
    if server.count(a)!=1 or server.count(b)!=1: raise ValueError("lookup scope")
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        (tmp/"lookup.inc").write_text(server[server.index(a):server.index(b)],encoding="utf-8")
        exe=tmp/"sources.exe"
        subprocess.run([sys.argv[2],"-std=c++17","-O2","-I",str(tmp),"-I",str(src/"common"),
                        str(here/"sources.cpp"),"-o",str(exe)],check=True)
        cases=stream(["TEST34_STUDIO","TEST35_STUDIO"],"TEST36_STUDIO")
        cases+=stream(["TEST35_RESULTS","TEST36_PLAN"],"TEST36")
        subprocess.run([str(exe)],input=cases,text=True,check=True)
