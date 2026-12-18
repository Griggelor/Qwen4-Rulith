"""Exercise the actual staged server timer, reset, probe and chooser methods."""
from pathlib import Path
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parents[2]
src=Path(sys.argv[1]).resolve()
server=(src/"tools/server/server-context.cpp").read_text(encoding="utf-8")
def section(start,end):
    if server.count(start)!=1:
        raise ValueError(start)
    a=server.index(start)
    return server[a:server.index(end,a)]

body=section("    struct spec_adapt_t {","    // Model-scoped Test03")
body+=section("    void q4r_single_reset(","    bool add_bos_token = true;")
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    (d/"staged.inc").write_text(body,encoding="utf-8")
    cmd=[sys.argv[2],"-std=c++17","-O2","-I",str(d),"-I",str(src/"common"),"-I",str(root/"research"),
         str(Path(__file__).with_name("replay.cpp")),"-o",str(d/"run.exe")]
    subprocess.run(cmd,check=True)
    subprocess.run([str(d/"run.exe")],check=True)
