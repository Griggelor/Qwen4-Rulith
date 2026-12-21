// Build against ggml and ggml-cpu; exercises Nano's HC graph layouts with a
// deliberately non-symmetric, non-F32 stored mix and independent scalar oracle.
#include "ggml.h"
#include "ggml-cpu.h"
#include <cmath>
#include <cstdio>
#include <cstring>
#include <initializer_list>

static bool check(ggml_type type, int rows, int mode) {
    constexpr int H = 3, E = 5;
    ggml_init_params p{4*1024*1024, nullptr, false};
    ggml_context * c = ggml_init(p);
    auto * r = ggml_new_tensor_3d(c, GGML_TYPE_F32, E, H, rows);
    auto * x = ggml_new_tensor_2d(c, GGML_TYPE_F32, E, rows);
    auto * w = ggml_new_tensor_1d(c, type, H);
    auto * m = ggml_new_tensor_2d(c, type, H, H);
    const float weights[3] = {0.5f, -0.25f, 0.75f};
    // GGML mix is indexed [src, dst].
    const float mix[9] = {1, 2, 3, 4, 5, 6, 7, 8, 10};
    auto put = [&](ggml_tensor * t, const float * data, int n) {
        if (type == GGML_TYPE_F32) memcpy(t->data, data, n*sizeof(float));
        else if (type == GGML_TYPE_F16) for (int i=0; i<n; ++i) ((ggml_fp16_t*)t->data)[i] = ggml_fp32_to_fp16(data[i]);
        else for (int i=0; i<n; ++i) ((ggml_bf16_t*)t->data)[i] = ggml_fp32_to_bf16(data[i]);
    };
    put(w, weights, H); put(m, mix, H*H);
    for (int t=0;t<rows;t++) for (int i=0;i<E;i++) {
        ((float *)x->data)[t*E+i] = float(t*E+i+1)/8;
        for (int s=0;s<H;s++) ((float *)r->data)[(t*H+s)*E+i] = float(1+t*20+s*5+i)/16;
    }
    auto * wf = type == GGML_TYPE_F32 ? w : ggml_cast(c, w, GGML_TYPE_F32);
    auto * mf = type == GGML_TYPE_F32 ? m : ggml_cast(c, m, GGML_TYPE_F32);
    ggml_tensor * post;
    ggml_tensor * comb;
    if (mode == 0) { // direct weights, one token
        post = wf; comb = ggml_transpose(c, mf);
    } else if (mode == 1) { // static zero-stride broadcast
        post = ggml_view_2d(c, wf, H, 1, 0, 0); post->ne[1] = rows;
        comb = ggml_view_3d(c, mf, H, H, 1, mf->nb[0], 0, 0);
        comb->nb[0] = mf->nb[1]; comb->ne[2] = rows;
    } else { // materialized token weights
        post = ggml_reshape_2d(c, ggml_repeat_4d(c, ggml_reshape_3d(c,wf,H,1,1),H,1,rows,1),H,rows);
        comb = ggml_repeat_4d(c, ggml_reshape_3d(c,ggml_cont(c,ggml_transpose(c,mf)),H,H,1),H,H,rows,1);
    }
    auto * pre = ggml_dsv4_hc_pre(c, r, post);
    auto * out = ggml_dsv4_hc_post(c, x, r, post, comb);
    auto * gf = ggml_new_graph(c); ggml_build_forward_expand(gf, pre); ggml_build_forward_expand(gf, out);
    ggml_graph_compute_with_ctx(c, gf, 1);
    bool ok = true;
    for (int t=0;t<rows;t++) for (int i=0;i<E;i++) {
        float sum=0; for (int s=0;s<H;s++) sum+=((float*)r->data)[(t*H+s)*E+i]*weights[s];
        ok &= std::fabs(((float*)pre->data)[t*E+i]-sum)<1e-5f;
        for (int d=0;d<H;d++) {
            float y=((float*)x->data)[t*E+i]*weights[d];
            for(int s=0;s<H;s++) y+=((float*)r->data)[(t*H+s)*E+i]*mix[d*H+s];
            ok &= std::fabs(((float*)out->data)[(t*H+d)*E+i]-y)<1e-5f;
        }
    }
    printf("type=%s rows=%d mode=%d %s\n", ggml_type_name(type), rows, mode, ok ? "PASS" : "FAIL");
    ggml_free(c); return ok;
}
int main() {
    bool ok = true;
    for (auto type : {GGML_TYPE_F32, GGML_TYPE_F16, GGML_TYPE_BF16}) {
        ok &= check(type, 1, 0); ok &= check(type, 3, 1); ok &= check(type, 7, 2);
    }
    return ok ? 0 : 1;
}
