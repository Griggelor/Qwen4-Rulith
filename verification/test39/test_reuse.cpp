#include "llama-graph.h"
#include <cassert>
#include <cstring>
int main() {
    llm_graph_params a{};
    a.ubatch.n_tokens = a.ubatch.n_seq_tokens = 5;
    a.ubatch.n_seqs = a.ubatch.n_seqs_unq = 1;
    auto b = a;
    auto check = [&](bool expected, const char * expected_reason) {
        const char * reason = nullptr;
        assert(a.allow_reuse(b) == expected);
        assert(a.allow_reuse(b, &reason) == expected);
        assert(reason && std::strcmp(reason, expected_reason) == 0);
    };
    check(true, "compatible");
    b.ubatch.n_tokens = 7; check(false, "ubatch"); b = a;
    b.n_outputs = 1; check(false, "outputs"); b = a;
    b.cparams.nextn_layer_offset++; check(false, "nextn_layer"); b = a;
    b.cparams.mtp_share_reuse = !a.cparams.mtp_share_reuse; check(false, "mtp_share"); b = a;
    b.cparams.causal_attn = !a.cparams.causal_attn; check(false, "graph_flags"); b = a;
    b.ubatch.b_equal_seqs = a.ubatch.b_equal_seqs = 1;
    check(false, "ubatch");
}
