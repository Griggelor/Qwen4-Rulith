// Build real GGML graphs and run the actual backend's structural matcher.
// Input tensors stand in for the producer outputs. No GPU dispatch or timing.
#include "ggml-impl.h"
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <climits>
using half = uint16_t; // matcher only uses sizeof(half)
#include "native.inc"

static bool probe(int64_t n_blocks, int64_t n_query, int family25, bool enabled) {
    auto * ctx0 = ggml_init({size_t(192)*1024*1024, nullptr, false});
    if (!ctx0) return false;
    constexpr int64_t idx_dim=128, n_idx_h=4, n_stream=1, first=0;
    const int64_t n_tps=n_query, score_blocks=n_blocks;
    struct Params { int n_layer() const { return 48; } } hparams;
    const int il = 47;
    auto * pooled=ggml_new_tensor_3d(ctx0,GGML_TYPE_F32,idx_dim,n_blocks,1);
    auto * q=ggml_new_tensor_3d(ctx0,GGML_TYPE_F32,idx_dim,n_idx_h,n_query);
    auto * limits=ggml_new_tensor_1d(ctx0,GGML_TYPE_I32,n_blocks+n_query);
    struct Input { int flash26; ggml_tensor * fresh_rows; } x{family25,ggml_new_tensor_1d(ctx0,GGML_TYPE_I32,n_blocks)};
    auto * inp=&x;
    if (enabled) {
#include "fresh.inc"
    } else {
#include "original.inc"
    }
    auto * score_keys=pooled;
    ggml_tensor * score=nullptr;
#include "score.inc"
    auto * result=qwen4exp_apply_compact_visibility(ctx0,score,limits,n_blocks,first,n_query);
    auto * g=ggml_new_graph(ctx0);
    ggml_build_forward_expand(g,ggml_cont(ctx0,ggml_top_k(ctx0,result,2048)));
    int matches=0;
    for (int i=0;i<g->n_nodes;++i) {
        ggml_cuda_idx_dec_match m;
        if (!ggml_cuda_match_idx_score_dec(g,i,m)) continue;
        ++matches;
        if (std::strcmp(g->nodes[i]->name,family25==2?"q4r_fx26_2_47":"q4r_fx26_3_47") || !enabled || m.a.out!=result || m.a.rows!=inp->fresh_rows ||
            m.a.kb->op!=GGML_OP_CPY || std::strcmp(m.a.kb->name,"q4r_flash_f16") ||
            m.a.q!=score_query || m.a.q->ne[1]!=4*n_query ||
            std::strcmp(m.a.q->name,"q4r_qsa_query_target")) return false;
        // An extra consumer of the gather forbids eliminating its materialization.
        ggml_build_forward_expand(g,ggml_sqr(ctx0,g->nodes[i]));
        ggml_cuda_idx_dec_match second;
        if (ggml_cuda_match_idx_score_dec(g,i,second)) return false;
        break;
    }
    if (matches!=int(enabled)) {
        for (int i=0;i<g->n_nodes;++i)
            std::fprintf(stderr,"%d %s uses=%d\n",i,ggml_op_name(g->nodes[i]->op),ggml_node_get_use_count(g,i));
    }
    ggml_free(ctx0);
    return matches==int(enabled);
}
int main() {
    for (int blocks : {8192, 32064, 32768, 50000, 65536})
    for (int width : {1,2,3,4})
    for (int family : {2,3})
    for (bool enabled : {false,true}) {
        if (!probe(blocks,width,family,enabled)) {
            std::fprintf(stderr,"FAIL blocks=%d width=%d family=%d fresh=%d\n",blocks,width,family,enabled);
            return 1;
        }
    }
    std::puts("PASS structural GGML matcher only. 40 fresh, 40 original, 40 additional-reader controls");
}
