"""Exact pinned ngram map and mod (including mod lifecycle methods), isolated host."""
from extract_ngram import get, COMMIT, REPO
import json
from pathlib import Path
import sys

def main():
    lock=json.loads((Path(__file__).resolve().parents[2]/"source-lock.json").read_text())
    if lock["engine"]["commit"]!=COMMIT or lock["engine"]["url"]!="https://github.com/"+REPO+".git":
        raise ValueError("source lock drift")
    h=get("common/ngram-map.h","97608ef170f25783ba78347ebb63b50c4d2e638f")
    src=get("common/ngram-map.cpp","d1cb4519f2248d20772f917cea7c8578ddf89975")
    mh=get("common/ngram-mod.h","7af92e9dde4a10ec088cf1612f1881b869cfac02")
    mc=get("common/ngram-mod.cpp","1b5a09a5eb65da8d7c588f41050e6920ccd50979")
    spec=get("common/speculative.cpp","b48abc0239bc4be548b4ab74fcdb2925c0249ac6")
    lic=get("LICENSE","286907c5bae532cf7d3ca0e57888c7bdbde56eb8")
    a=spec.index("struct common_speculative_impl_ngram_mod :")
    b=spec.index("struct common_speculative_impl_ngram_cache :",a)
    mod=spec[a:b].strip()
    if "mod(params.ngram_mod.n_match, 4*1024*1024)" not in mod or "sinfo.n_low >= 5" not in mod:
        raise ValueError("mod lifecycle drift")
    # Keep exact algorithms and original methods; only substitute host types,
    # disabled logs and abort exception. No inference backend or llama linkage.
    pre="""#pragma once
#include <algorithm>
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <sstream>
#include <stdexcept>
#include <vector>
using llama_token=int32_t;
using llama_tokens=std::vector<llama_token>;
using llama_seq_id=int32_t;
template<class... A> inline void q4r_unused_log(A&&...) {}
#define Q4R_LOG(...) do { if(false) q4r_unused_log(__VA_ARGS__); } while(0)
#define LOG_DBG(...) Q4R_LOG(__VA_ARGS__)
#define LOG_INF(...) Q4R_LOG(__VA_ARGS__)
#define SPC_TRC(...) Q4R_LOG(__VA_ARGS__)
#define SPC_WRN(...) Q4R_LOG(__VA_ARGS__)
#define GGML_ABORT(...) throw std::runtime_error("upstream ngram abort")
"""
    adapter="""enum {COMMON_SPECULATIVE_TYPE_NGRAM_MOD};
struct common_params_speculative_ngram_mod { int n_match=16, n_max=8, n_min=1; };
struct common_params_speculative { common_params_speculative_ngram_mod ngram_mod; };
struct common_batch {};
struct common_speculative_draft_params {
    const llama_tokens* prompt=nullptr; llama_token id_last=0;
    llama_tokens* result=nullptr; bool drafting=true;
};
using common_speculative_draft_params_vec=std::vector<common_speculative_draft_params>;
struct common_speculative_impl {
    uint32_t n_seq;
    common_speculative_impl(int,uint32_t n,int):n_seq(n){}
    virtual ~common_speculative_impl()=default;
    virtual void begin(llama_seq_id,const llama_tokens&)=0;
    virtual bool process(const common_batch&)=0;
    virtual void draft(common_speculative_draft_params_vec&)=0;
    virtual void accept(llama_seq_id,uint16_t,bool)=0;
};
"""
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
    parts=[h[h.index("// n-gram simple\n"):],
           src[src.index("// prime number used"):],
           mh[mh.index("//\n// common_ngram_mod"):],
           mc[mc.index("common_ngram_mod::common_ngram_mod"):],
           adapter,mod]
    (out/"upstream_other.hpp").write_text("/*\n"+lic+"\n*/\n"+pre+"\n".join(parts)+"\n#undef Q4R_LOG\n#undef LOG_DBG\n#undef LOG_INF\n#undef SPC_TRC\n#undef SPC_WRN\n#undef GGML_ABORT\n",encoding="utf-8")
    print("Q4R_NGRAM_OTHER_SOURCE PASS blobs=6")
if __name__=="__main__":main()
