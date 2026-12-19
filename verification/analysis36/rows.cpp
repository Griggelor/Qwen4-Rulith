// Linux host unit test against the staged src/llama-batch.cpp. From engine root,
// compile this file and src/llama-batch.cpp together with g++ and these options:
// -std=c++17 -Iggml/include -Iinclude -Isrc -Icommon -Iggml/src -Isrc/models
// -fsanitize=address,undefined -fno-sanitize=vptr -fno-sanitize-recover=all
// -fno-omit-frame-pointer -no-pie -ffunction-sections -fdata-sections -Wl,--gc-sections
// The isolated objects omit model RTTI and the full runtime. The Windows HTTP
// tests exercise the linked runtime with real batch allocation and decoding.
#include "llama-batch.h"
#include "muse36.h"
#include <cassert>
#include <cstdio>
int main() {
    float rows[80]{};
    llama_batch_ext b(4,20,20,1,nullptr,272,1);
    llama_batch_ext multi(4,20,20,2,nullptr,272,1);
    llama_batch_ext mrope(4,20,20,1,nullptr,272,4);
    llama_batch_ext enc(4,5,20,1,nullptr,272,1);
    assert(!llama_muse36_features(nullptr,rows,4,20,81));
    for(auto * p : {&multi,&mrope,&enc}) assert(!llama_muse36_features(p,rows,4,20,81));
    assert(!llama_muse36_features(&b,nullptr,4,20,81));
    assert(!llama_muse36_features(&b,rows,4,20,-1));
    assert(!llama_muse36_features(&b,rows,4,20,INT32_MAX-1));
    assert(!llama_muse36_features(&b,rows,5,20,81));
    assert(!llama_muse36_features(&b,rows,0,20,81));
    assert(!llama_muse36_features(&b,rows,4,19,81));
    assert(llama_muse36_features(&b,rows,4,20,81));
    assert(b.muse_rows36==rows && b.embd.empty() && b.tokens.size()==4 && b.n_embd==20);
    for(int i=0;i<4;i++) {
        const auto & t=b.tokens[i];
        assert(t.has_embd && t.id==LLAMA_TOKEN_NULL && !t.has_state && t.embd_off==i*20 && t.pos[0]==81+i);
        assert(t.seq_ids.size()==1 && *t.seq_ids.begin()==0 && !t.output);
    }
    b.clear();
    assert(!b.muse_rows36 && b.tokens.empty() && b.n_embd==0);
    puts("Muse feature view guards, offsets, flags, lifetime PASS");
}
