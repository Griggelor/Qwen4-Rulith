"""Run after test31_ds/stage.py. Extract the actual cache-hit routine."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
s=(root/"src/llama-moe-cache.cpp").read_text()
a=s.index("    int64_t copy_experts(")
b=s.index("\n    bool copy(",a)
(root.parent/"hit.inc").write_text(s[a:b])
