"""Execute guard expressions extracted from each separately patched Rulith tree."""
from pathlib import Path
import tempfile,sys,subprocess
root=Path(sys.argv[1])
s=(root/"tools/server/server-context.cpp").read_text()
def extract(s,start,stop):
    assert s.count(start)==1
    i=s.index(start)
    return s[i:s.index(stop,i)]
if sys.argv[2]=="01-sampler-rollback":
    body=extract(s,"const bool can_trim = ctx_tgt_seq_rm_type","GGML_ASSERT(spec_i_batch.size() == n_draft + 1)")
    check=extract(s[s.index("const bool can_trim = ctx_tgt_seq_rm_type"):],"const bool use_ckpt_tgt =\n                    ctx_tgt_seq_rm_type","// check for partial draft acceptance")
    program=r"""
#include <cassert>
#include <memory>
#include <cstddef>
enum { COMMON_CONTEXT_SEQ_RM_TYPE_PART, COMMON_CONTEXT_SEQ_RM_TYPE_RS, COMMON_CONTEXT_SEQ_RM_TYPE_FULL, OTHER };
using common_sampler_ptr=std::unique_ptr<int>;
struct Slot { bool spec_is_replay; common_sampler_ptr smpl; };
static int * common_sampler_clone(int *) {return new int(1);}
static size_t llama_n_rs_seq(size_t n) {return n;}
int main() {
 for(int ctx_tgt_seq_rm_type=0;ctx_tgt_seq_rm_type<4;++ctx_tgt_seq_rm_type)
 for(size_t ctx_tgt=0;ctx_tgt<=32;++ctx_tgt)
 for(size_t n_draft=1;n_draft<=32;++n_draft)
 for(bool replay : {false,true}) {
    Slot slot{replay,{}};
    """+body+r"""
    assert(bool(smpl_save)==(replay || ctx_tgt_seq_rm_type>1 ||
           (ctx_tgt_seq_rm_type==1 && n_draft>ctx_tgt)));
    for(size_t n_rollback=0;n_rollback<=n_draft;n_rollback++) {
        """+check+r"""
        assert(!use_ckpt_tgt || !n_rollback || smpl_save);
    }
 }
}"""
else:
    cpp=(root/"common/speculative.cpp").read_text()
    guard=extract(cpp,"bool common_speculative_needs_prompt(","void common_speculative_free(")
    assert ".prompt" not in extract(cpp,"struct common_speculative_impl_draft_mtp :", "struct common_speculative_impl_ngram_simple")
    body=extract(s,"if (common_speculative_needs_prompt(spec.get()))","const bool spec_reject = slot.use_spec_rejection();")
    program=r"""
#include <cassert>
#include <memory>
#include <vector>
enum { OTHER, COMMON_SPECULATIVE_TYPE_DRAFT_MTP };
struct Impl { int type; };
struct common_speculative { std::vector<std::unique_ptr<Impl>> impls; };
struct History {
    int calls=0;
    std::vector<int> get_text_tokens() { ++calls; return {1,2,3}; }
};
struct Slot { struct Prompt {History tokens;} prompt; std::vector<int> spec_prompt{9}; };
"""+guard+r"""
int main() {
    assert(common_speculative_needs_prompt(nullptr));
    for(int count=0;count<=3;count++) for(int mask=0;mask<8;mask++) {
        auto spec=std::make_unique<common_speculative>();
        for(int i=0;i<count;i++) spec->impls.emplace_back(new Impl{(mask>>i)&1});
        Slot slot;
        """+body+r"""
        bool skip=count==1 && (mask&1);
        assert(slot.prompt.tokens.calls==!skip);
        assert(slot.spec_prompt==(skip ? std::vector<int>{}:std::vector<int>{1,2,3}));
    }
}"""
with tempfile.TemporaryDirectory() as d:
    exe=Path(d)/"guard"
    subprocess.run(["g++","-x","c++","-std=c++17","-include","initializer_list","-fsanitize=undefined",
                    "-fno-sanitize-recover=all","-o",str(exe),"-"],input=program,text=True,check=True)
    subprocess.run([exe],check=True)
print(sys.argv[2],"guard replay PASS")
