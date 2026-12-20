#include "llama.h"
#include "llama-ext.h"
#include <algorithm>
#include <cstdio>

int main(int argc, char ** argv) {
    if (argc != 2) return 1;
    llama_backend_init();
    auto p = llama_model_default_params();
    p.n_gpu_layers = 0;
    llama_model * m = llama_model_load_from_file(argv[1],p);
    if (!m) return 2;
    auto * vocab = llama_model_get_vocab(m);
    const int32_t taps[] = {6,16,26,36,46};
    const int32_t window = llama_model_q4r_dflash_ring_window(m);
    std::printf("Flash GGUF loaded, layers=%d width=%d heads=%d kv=%d selector=%d window=%d vocab=%d mask=%d\n",
        llama_model_n_layer(m),llama_model_n_embd(m),llama_model_n_head(m),llama_model_n_head_kv(m),
        llama_model_dflash_selector_top_k(m),window,llama_vocab_n_tokens(vocab),llama_vocab_mask(vocab));
    bool ok = llama_model_n_layer(m)==5 && llama_model_n_embd(m)==2560 &&
        llama_model_n_head(m)==32 && llama_model_n_head_kv(m)==8 &&
        llama_model_dflash_selector_top_k(m)==16 && window==2048 &&
        llama_model_target_layer_ids_n(m)==5 && llama_model_target_layer_ids(m) &&
        std::equal(taps,taps+5,llama_model_target_layer_ids(m)) &&
        llama_vocab_n_tokens(vocab)==248320 && llama_vocab_mask(vocab)==248077;
    llama_model_free(m);
    llama_backend_free();
    return ok ? 0 : 3;
}
