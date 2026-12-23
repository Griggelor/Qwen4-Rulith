#pragma once
#include "../../src/llama-ext.h"
#include <cstdint>
#include <cstdlib>
#include <cstdio>
#include <cstring>

// Bit classification survives the release build's floating point assumptions.
// Only raw target outputs are checked here, never grammar-masked probabilities.
static inline uint32_t q4r_magnitude63r3(const float * v) {
    uint32_t b;
    static_assert(sizeof(b)==sizeof(float), "binary32");
    std::memcpy(&b,v,sizeof b);
    return b & 0x7fffffffu;
}
static inline bool q4r_values63r3(const float * p,int n) {
    if (!p || n<=0) return false;
    uint32_t bad=0;
    for (int i=0;i<n;++i) bad |= uint32_t(q4r_magnitude63r3(p+i)>=0x7f800000u);
    return bad==0;
}
static inline bool q4r_hidden63r3(llama_context * ctx,const common_batch & batch,const char * phase) {
    const int n=batch.size();
    if (n<=0) return true;
    const int w=llama_model_n_embd_out(llama_get_model(ctx));
    // Target NextN is unmasked in pure MTP. Check the final bound before dense access.
    const float * rows=llama_get_embeddings_nextn(ctx);
    if (!rows || w<=0 || llama_get_embeddings_nextn_ith(ctx,n-1)!=rows+size_t(n-1)*w) {
        std::fprintf(stderr,"Q4R_HIDDEN63R3 phase=%s rows=%d invalid_layout=1\n",phase,n);
        return false;
    }
    const char * flag=std::getenv("Q4R_TRACE63");
    const bool log=flag && !std::strcmp(flag,"1");
    for (int i=0;i<n;++i) {
        const float * row=rows+size_t(i)*w;
        if (!q4r_values63r3(row,w)) {
            int nan=0,inf=0;
            for (int j=0;j<w;++j) {
                const auto a=q4r_magnitude63r3(row+j);
                nan+=a>0x7f800000u;
                inf+=a==0x7f800000u;
            }
            std::fprintf(stderr,"Q4R_HIDDEN63R3 phase=%s rows=%d start=%d first_bad_row=%d pos=%d width=%d nan=%d inf=%d ok=0\n",
                    phase,n,int(batch.tokens.front().pos[0]),i,int(batch.tokens[i].pos[0]),w,nan,inf);
            return false;
        }
    }
    if (log && (n>4 || !std::strcmp(phase,"image") || !(batch.tokens.back().pos[0]%256)))
        std::fprintf(stderr,"Q4R_HIDDEN63R3 phase=%s rows=%d start=%d last=%d width=%d ok=1\n",
                     phase,n,int(batch.tokens.front().pos[0]),int(batch.tokens.back().pos[0]),w);
    return true;
}

// Compare the carried row byte-for-byte before accepting the next prompt chunk.
// Do not inspect unrelated speculative implementations or masked draft rows.
static inline bool q4r_carry63r3(llama_context * ctx, common_speculative * spec,
        const common_batch & batch, const char * phase) {
    if (batch.size()<=0 || !common_speculative_q4r_pure_mtp(spec)) return true;
    const auto & t=batch.tokens.back();
    const int w=llama_model_n_embd_out(llama_get_model(ctx));
    std::vector<uint8_t> data;
    llama_pos pos=-1;
    const float * row=llama_get_embeddings_nextn_ith(ctx,batch.size()-1);
    const bool present=common_speculative_get_state(spec,t.seq_id,data) &&
        data.size()==sizeof(pos)+size_t(w)*sizeof(float);
    if (present) std::memcpy(&pos,data.data(),sizeof(pos));
    const bool ok=present && row && pos==t.pos[0] &&
        !std::memcmp(data.data()+sizeof(pos),row,size_t(w)*sizeof(float));
    const char * flag=std::getenv("Q4R_TRACE63");
    if (!ok || (flag && !std::strcmp(flag,"1")))
        std::fprintf(stderr,"Q4R_CARRY63R3 phase=%s rows=%d expected=%d actual=%d equal=%d\n",
                     phase,batch.size(),int(t.pos[0]),int(pos),int(ok));
    return ok;
}
