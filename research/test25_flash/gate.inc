// Flash-Next uses the same FP16 block keys as Qwen4. Expert storage
// identifies the route only. Never read or convert the expert payload.
namespace q4r_flash25 {
static bool shape(int layers,int width,int heads,int kv,int experts,int picks,
                  int index_dim,int index_heads,int ratio,int budget) {
    return layers==48 && width==2560 && heads==24 && kv==2 && experts==512 && picks==10 &&
           index_dim==128 && index_heads==4 && ratio==4 && budget==2048;
}
static int kind(ggml_type t) {
    if (ggml_is_exl3(t)) return 2;
    switch(t) {
        case GGML_TYPE_Q4_0: case GGML_TYPE_Q4_1: case GGML_TYPE_Q4_K:
        case GGML_TYPE_IQ4_NL: case GGML_TYPE_IQ4_XS: return 3;
        default: return 0;
    }
}
template<class Layers> static int family(const Layers & layers) {
    int detected=0;
    for(int j=0;j<48;++j) {
        const auto & l=layers[j];
        for (auto * t : {l.ffn_down_exps,l.ffn_gate_up_exps,l.ffn_gate_exps,l.ffn_up_exps}) {
            if (!t) continue;
            const int k=kind(t->type);
            if (k==2) return 2;  // EXL3 may include auxiliary GGUF tensors
            if (k==3) detected=3;
        }
    }
    return detected;
}
static bool decode(int il,int streams,int sequences,int queries,int64_t blocks,
                   bool offload,bool scalar,bool cached) {
    return il>=0 && il<48 && streams==1 && sequences==1 && queries>=1 && queries<=4 &&
           blocks>=8192 && blocks<=65536 && offload && scalar && !cached;
}
}
