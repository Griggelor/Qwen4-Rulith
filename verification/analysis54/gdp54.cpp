// Build against the patched ggml-base. Tests production graph and alias guards.
#include "ggml-cuda/q4r-gdp54.cuh"
#include <cstdio>
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "failed line %d: %s\n", __LINE__, #x); return 1; } } while (0)

int main() {
    CHECK(q4r_gdp54_on("1") && !q4r_gdp54_on(nullptr) && !q4r_gdp54_on("") &&
          !q4r_gdp54_on("0") && !q4r_gdp54_on("1x") && !q4r_gdp54_on(" 1"));
    for (int rows : {1, 2, 3, 4, 5, 64, 7359, 32768, 32769}) {
        auto * c = ggml_init({2u << 20, nullptr, true});
        auto * graph = ggml_new_graph_custom(c, 32, false);
        auto * x = ggml_new_tensor_2d(c, GGML_TYPE_F32, 1536, rows);
        auto * z = ggml_dup_tensor(c, x);
        auto * w = ggml_new_tensor_1d(c, GGML_TYPE_F32, 64);
        auto * gate = ggml_set_name(ggml_silu(c, z), "q4r_nano_gdp54_gate");
        auto * v = ggml_mul(c, x, gate);
        auto * norm = ggml_rms_norm(c, ggml_reshape_3d(c, v, 64, 24, rows), 1e-6f);
        auto * out = ggml_mul(c, ggml_reshape_2d(c, norm, 1536, rows), w);
        ggml_build_forward_expand(graph, out);
        CHECK(graph->n_nodes == 6);
        CHECK(!q4r_gdp54_match(graph, 0, false, false));
        CHECK(q4r_gdp54_match(graph, 0, true, false) == (rows <= 4));
        CHECK(q4r_gdp54_match(graph, 0, false, true) == (rows > 4 && rows <= 32768));
        if (rows <= 4) {
            auto match = [&]() { return q4r_gdp54_match(graph, 0, true, true); };
            CHECK(match());
            ggml_set_name(gate, "other");
            CHECK(!match());
            ggml_set_name(gate, "q4r_nano_gdp54_gate");
            norm->flags |= GGML_TENSOR_FLAG_OUTPUT;
            CHECK(!match());
            norm->flags &= ~GGML_TENSOR_FLAG_OUTPUT;
            w->ne[0] = 32;
            CHECK(!match());
            w->ne[0] = 64;
            x->type = GGML_TYPE_F16;
            CHECK(!match());
            x->type = GGML_TYPE_F32;
            ggml_set_op_params_f32(norm, 0, -1.0f);
            CHECK(!match());
            ggml_set_op_params_f32(norm, 0, 1e-6f);
            CHECK(match());
            float storage[3 * 6144 + 64];
            x->data = storage;
            z->data = storage + 6144;
            w->data = storage + 3 * 6144;
            out->data = storage + 2 * 6144;
            CHECK(q4r_gdp54_storage(graph, 0));
            out->data = x->data;
            CHECK(q4r_gdp54_storage(graph, 0));
            out->data = z->data;
            CHECK(q4r_gdp54_storage(graph, 0));
            out->data = storage + 1;
            CHECK(!q4r_gdp54_storage(graph, 0));
            out->data = w->data;
            CHECK(!q4r_gdp54_storage(graph, 0));
            ggml_build_forward_expand(graph, ggml_sqr(c, v));
            CHECK(!match());
        }
        ggml_free(c);
    }
    puts("PASS GDP54 real GGML graph, row gates, guards and alias cases (host only)");
}
