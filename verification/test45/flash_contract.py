#!/usr/bin/env python3
"""Compile the production Flash admission block with model API test doubles."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]) if len(sys.argv)>1 else Path('work/rulith/src/llama.cpp')
src = (root / 'common/speculative.cpp').read_text()
start = src.index('        const bool flash_shape =')
end = src.index('        // The metadata architecture', start)
block = src[start:end]
harness = r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>
#define SPC_INF(...) ((void)0)
enum common_speculative_type { COMMON_SPECULATIVE_TYPE_NONE, COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH, OTHER };
struct Model { int layers, embd, heads, kv, vocab, mask; std::map<std::string,std::string> meta; };
int llama_model_n_layer(const Model *m) { return m->layers; }
int llama_model_n_head(const Model *m) { return m->heads; }
int llama_model_n_head_kv(const Model *m) { return m->kv; }
const Model * llama_model_get_vocab(const Model *m) { return m; }
int llama_vocab_n_tokens(const Model *m) { return m->vocab; }
int window=2048;
int llama_model_q4r_dflash_ring_window(const Model *) { return window; }
int llama_vocab_mask(const Model *m) { return m->mask; }
bool q4r_muse35_vocab_equal(const Model *a, const Model *b) { return a->vocab == b->vocab; }
int llama_model_meta_val_str(const Model *m, const char *k, char *out, size_t n) {
 auto i=m->meta.find(k); if(i==m->meta.end()) return -1;
 std::strncpy(out,i->second.c_str(),n); out[n-1]=0; return int(i->second.size());
}
struct Params { std::vector<common_speculative_type> types = {COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH}; };
bool admit(Model target, Model draft, std::vector<int32_t> taps, int seq=1, int block_size=8,
 int selector_top_k=16, bool causal_attn=false, std::string feature="", bool dspark=false, bool dflash2=true,
 Params params={}) {
 const Model *model_tgt=&target, *model_dft=&draft;
 int n_embd_tgt=target.embd, n_embd_dec=draft.embd, n_seq=seq;
 bool qwen4_family=true, is_dflash2=dflash2, is_dspark=dspark, q4r_flash45=false;
 uint32_t target_layer_ids_n=taps.size(); const int32_t *target_layer_ids=taps.data();
 int feature_len=feature.empty() ? -1 : int(feature.size()); char target_feature[32]={};
 std::strncpy(target_feature,feature.c_str(),sizeof(target_feature)-1);
 try {
''' + block + r'''
 } catch(const std::runtime_error &) { return false; }
 return q4r_flash45;
}
int main() {
 Model t{48,2560,24,2,248320,0,{}};
 Model d{5,2560,32,8,248320,248077,{{"general.architecture","dflash"},
 {"dflash.attention.causal","false"},{"dflash.conv_kernel_size","2"},
 {"dflash.conv_group_size","16"},{"dflash.selector_rank","256"}}};
 std::vector<int32_t> taps{6,16,26,36,46};
 assert(admit(t,d,taps)); assert(admit(t,d,taps,1,8,16,false,"stream_mean"));
 assert(!admit(t,d,{5,15,25,35,45})); assert(!admit(t,d,taps,2));
 assert(!admit(t,d,taps,1,16)); assert(!admit(t,d,taps,1,8,8));
 assert(!admit(t,d,taps,1,8,16,true)); assert(!admit(t,d,taps,1,8,16,false,"hc_mixed"));
 assert(!admit(t,d,taps,1,8,16,false,"",true));
 assert(!admit(t,d,taps,1,8,16,false,"",false,false));
 window=1024; assert(!admit(t,d,taps)); window=2048;
 auto x=d; x.mask=0; assert(!admit(t,x,taps));
 x=d; x.meta.erase("dflash.selector_rank"); assert(!admit(t,x,taps));
 x=d; x.heads=31; assert(!admit(t,x,taps));
 auto y=t; y.layers=40; assert(!admit(y,d,taps));
 Params p; p.types.push_back(OTHER); assert(!admit(t,d,taps,1,8,16,false,"",false,true,p));
}
'''
assert 'common_speculative_q4r_flash45(spec)' in src
assert 'dp.n_max <= params.n_max' in src
assert 'ggml_is_exl3(output->type)' in (root / 'src/models/dflash.cpp').read_text()
with tempfile.TemporaryDirectory() as tmp:
    cpp=Path(tmp)/'flash.cpp'; exe=Path(tmp)/'flash'; cpp.write_text(harness)
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',str(cpp),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
print('Flash admission, negative controls and EXL3 guard: PASS')
