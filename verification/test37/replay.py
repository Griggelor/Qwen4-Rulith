"""Build the request-local predictors against the actual staged lookup governor."""
from pathlib import Path
import subprocess
import sys
import tempfile

here=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve()
text=(src/"tools/server/server-context.cpp").read_text(encoding="utf-8")
with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)
    (out/"lookup.inc").write_text(text[text.index("struct q4r_lookup32 {"):text.index("struct server_slot {")],encoding="utf-8")
    for test in ("test_lex37","test_chat37","test_muse37"):
        binary=out/(test+".exe")
        subprocess.run([sys.argv[2],"-std=c++17","-O2","-I",str(out),"-I",str(src/"src"),"-I",str(src/"include"),
                        "-I",str(src/"common"),"-I",str(src/"ggml/include"),str(here/(test+".cpp")),"-o",str(binary)],check=True)
        subprocess.run([str(binary)],check=True)
        print(test,"PASS")
