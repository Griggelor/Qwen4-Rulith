// Test61g: transient raw logits producer; run only through matrix.py logits.
#include "llama.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
int main(int argc, char ** argv) {
    if (argc != 7) { std::fprintf(stderr, "usage: probe MODEL TOKENS BATCH UBATCH GPU_LAYERS SEED\n"); return 2; }
    const int count=std::atoi(argv[2]), batch=std::atoi(argv[3]), ubatch=std::atoi(argv[4]);
    const int gpu=std::atoi(argv[5]); unsigned int seed=(unsigned int)std::strtoul(argv[6], nullptr, 10);
    if (count < 1 || batch < 1 || ubatch < 1 || ubatch > batch || count > 32768) return 2;
    llama_backend_init();
    auto mp=llama_model_default_params(); mp.n_gpu_layers=gpu;
    auto * model=llama_model_load_from_file(argv[1], mp);
    if (!model) return 3;
    auto cp=llama_context_default_params(); cp.n_ctx=count+32; cp.n_batch=batch; cp.n_ubatch=ubatch;
    auto * ctx=llama_init_from_model(model, cp); if (!ctx) return 3;
    int vocab=llama_vocab_n_tokens(llama_model_get_vocab(model)); if (vocab < 128) return 3;
    // Fixed generated token IDs, independent of tokenizer and shape; no prompt or external input.
    std::vector<llama_token> ids(count);
    for (auto & id : ids) { seed=1664525u*seed+1013904223u; id=32+(seed % (vocab-32)); }
    std::printf("%u %u %u %d\n",llama_n_ctx(ctx),llama_n_batch(ctx),llama_n_ubatch(ctx),vocab);
    for (int i=0;i<count;i+=batch) {
        int n=std::min(batch,count-i); auto b=llama_batch_get_one(ids.data()+i,n);
        if (llama_decode(ctx,b) != 0) return 4;
        auto * logits=llama_get_logits_ith(ctx,-1); if (!logits) return 4;
        for (int j=0;j<vocab;j++) std::printf(j ? " %.9g" : "%.9g", (double)logits[j]);
        std::printf("\n");
    }
    llama_free(ctx); llama_model_free(model); llama_backend_free(); return 0;
}
