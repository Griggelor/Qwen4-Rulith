"""Pinned actual context-only ngram-cache draft_one/begin and cache algorithms."""
from extract_ngram import get,COMMIT,REPO
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dense_q8"))
from extract_helpers import function
def main():
    lock=json.loads((Path(__file__).resolve().parents[2]/"source-lock.json").read_text())
    if lock["engine"]["commit"]!=COMMIT or lock["engine"]["url"]!="https://github.com/"+REPO+".git":
        raise ValueError("source lock drift")
    h=get("common/ngram-cache.h","6e7cfea966dfb4847ac9a03932c58504c3ad88ef")
    src=get("common/ngram-cache.cpp","419a0ebc9833bde8e660dd582ae0c0273924066a")
    spec=get("common/speculative.cpp","b48abc0239bc4be548b4ab74fcdb2925c0249ac6")
    lic=get("LICENSE","286907c5bae532cf7d3ca0e57888c7bdbde56eb8")
    a=spec.index("struct common_speculative_impl_ngram_cache :")
    b=spec.index("struct common_speculative {",a)
    wrapper=spec[a:b]
    body=[function(wrapper,"struct seq_info"),function(wrapper,"void begin("),function(wrapper,"void draft_one(")]
    pre="""#pragma once
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cinttypes>
#include <cstdio>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>
using llama_token=int32_t;
using llama_tokens=std::vector<llama_token>;
using llama_seq_id=int32_t;
constexpr llama_token LLAMA_TOKEN_NULL=-1;
static int64_t ggml_time_ms(){return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
#define GGML_ASSERT(x) do {if(!(x))throw std::runtime_error("cache assertion");}while(0)
#define LOG_DBG(...) ((void)0)
struct common_speculative_draft_params {const llama_tokens* prompt; llama_token id_last; llama_tokens* result;};
"""
    methods="\n".join(body).replace(" override","")
    # struct seq_info extraction has no trailing semicolon; leave the original
    # method bodies intact and add only host container/constructor.
    methods=methods.replace("ngram_cache_static;\n    }","ngram_cache_static;\n    };",1)
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
    (out/"upstream_cache.hpp").write_text(
        "/*\n"+lic+"\n*/\n"+pre+h[h.index("#define LLAMA_NGRAM_MIN"):h.index("// Save an ngram cache")]+
        src[src.index("void common_ngram_cache_update("):src.index("void common_ngram_cache_save(")]+
        "\nstruct CacheBoundary {uint16_t n_draft=8;\n"+methods.split("void begin(",1)[0]+
        "\nstd::vector<seq_info> sinfos=std::vector<seq_info>(1);\nvoid begin("+methods.split("void begin(",1)[1]+"\n};\n#undef LOG_DBG\n#undef GGML_ASSERT\n",encoding="utf-8")
    print("Q4R_NGRAM_CACHE_SOURCE PASS blobs=4")
if __name__=="__main__":main()
