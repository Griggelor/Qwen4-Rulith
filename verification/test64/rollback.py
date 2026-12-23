"""Check the staged sampler-copy guard against the actual target restore predicate."""
from pathlib import Path
import subprocess,sys,tempfile
src=Path(sys.argv[1]).read_text(encoding="utf-8")
def extract(a,b):
 i=src.index(a)
 return src[i:src.index(b,i)]
s=extract('static bool q4r_need_sampler_clone','// Owner diagnostics')
src=src[src.index('const uint32_t n_rollback = slot.spec_draft.size()'):] 
r=extract('const bool use_ckpt_tgt =\n                    ctx_tgt_seq_rm_type == COMMON_CONTEXT_SEQ_RM_TYPE_FULL ||','// check for partial draft acceptance')
code='''#include <cassert>
#include <cstdio>
#include <cstddef>
#include <cstdint>
enum common_context_seq_rm_type { COMMON_CONTEXT_SEQ_RM_TYPE_PART, COMMON_CONTEXT_SEQ_RM_TYPE_RS, COMMON_CONTEXT_SEQ_RM_TYPE_FULL, COMMON_CONTEXT_SEQ_RM_TYPE_NO, UNKNOWN };
unsigned llama_n_rs_seq(unsigned n){return n;}
'''+s+'''
int main(){
unsigned cases=0,skips=0;
for(int type=0;type<5;type++)for(unsigned ctx_tgt=0;ctx_tgt<=8;ctx_tgt++)
for(unsigned n_draft=1;n_draft<=8;n_draft++)for(unsigned replay=0;replay<=1;replay++)
for(unsigned enabled=0;enabled<=1;enabled++)for(unsigned accepted=1;accepted<=n_draft+1;accepted++) {
auto ctx_tgt_seq_rm_type=common_context_seq_rm_type(type);
const bool keep=q4r_need_sampler_clone(enabled,replay,ctx_tgt_seq_rm_type,n_draft,ctx_tgt);
const unsigned n_rollback=n_draft+1-accepted;
'''+r+'''
if (!keep) {
  ++skips;
  assert(!replay && enabled && type<2 && !use_ckpt_tgt);
  assert(type==0 || n_rollback<=ctx_tgt);
}
++cases;
}
std::printf("PASS %u combinations, %u skipped safely\\n",cases,skips);
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'control.cpp'
    p.write_text(code,encoding='utf-8')
    exe=p.with_suffix('.out')
    subprocess.run(['g++','-O2','-Wall','-Wextra','-Werror','-std=c++17','-fsanitize=undefined','-fno-sanitize-recover=all',str(p),'-o',str(exe)],check=True)
    subprocess.run([exe],check=True)
