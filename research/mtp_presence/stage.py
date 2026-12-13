"""Independent, unshipped proposal experiment on the attested Test20 source."""
from pathlib import Path
import hashlib
import sys

HERE = Path(__file__).resolve().parent

def read(name):
    return (HERE/name).read_text().rstrip("\n")

def stage(engine):
    plans = {
        "common/sampling.h": [("bool common_sampler_spec_supported(const struct common_sampler * gsmpl);",
            "void q4r_presence_snapshot(const common_sampler *, const llama_model *, std::vector<llama_token> &);\n"
            "bool common_sampler_spec_supported(const struct common_sampler * gsmpl);")],
        "common/sampling.cpp": [("bool common_sampler_spec_supported(const struct common_sampler * gsmpl) {",
            read("snapshot.inc")+"\n\nbool common_sampler_spec_supported(const struct common_sampler * gsmpl) {")],
        "common/speculative.h": [("    float   qscale = 1.0f;",
            "    float   qscale = 1.0f;\n    std::vector<llama_token> q4r_recent;")],
        "common/speculative.cpp": [
            ('#include "speculative.h"', '#include "speculative.h"\n#include "q4r_presence.hpp"\n#include <atomic>\n#include <cstdio>'),
            ("                    id = common_sampler_spec_draw_q(cur_p, sp.temp, sp.top_k, sp.top_p, sp.min_p, sp.qscale, *sp.rng,\n"
             "                            sp.q->emplace_back());",read("proposal.inc"))],
        "tools/server/server-context.cpp": [("                            slot.spec_sample.rng = &slot.spec_draft_rng;",
            read("capture.inc")+"\n                            slot.spec_sample.rng = &slot.spec_draft_rng;")],
    }
    header=engine/"common/q4r_presence.hpp"
    if header.exists():
        raise ValueError("header collision")
    writes={header:read(header.name)+"\n"}
    for path, edits in plans.items():
        raw=(engine/path).read_bytes().decode()
        out=raw
        for a,b in edits:
            if out.count(a)!=1:
                raise ValueError("anchor "+path+" "+a[:72])
            out=out.replace(a,b)
        replay=out
        for a,b in reversed(edits):
            if replay.count(b)!=1:
                raise ValueError("inverse "+path)
            replay=replay.replace(b,a)
        if replay!=raw:
            raise ValueError("reconstruction "+path)
        writes[engine/path]=out
    for path,s in writes.items():
        path.write_bytes(s.encode())
        print(path.name,hashlib.sha256(s.encode()).hexdigest())

def extract(engine, output):
    h=(engine/"include/llama.h").read_text()
    s=(engine/"common/sampling.cpp").read_text()
    a=h.index("typedef struct llama_token_data {")
    b=h.index("} llama_token_data_array;",a)+len("} llama_token_data_array;")
    x=s.index("static size_t spec_draw(")
    y=s.index("// STRIX_SPEC_SAMPLING_STATS=1",x)
    code=s[x:y]
    if code.count("llama_token common_sampler_spec_draw_q(")!=1 or code.count("static size_t spec_select(")!=1:
        raise ValueError("unexpected verifier")
    output.write_text(h[a:b]+"\n"+code)

if __name__=="__main__":
    root=Path(sys.argv[1])
    stage(root)
    extract(root,Path(sys.argv[2]))
