// Compile the actual R6 predicate against a minimal tensor model.
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <cassert>
#include <initializer_list>
enum { GGML_OP_MUL_MAT=3, GGML_TENSOR_FLAG_OUTPUT=4, GGML_TYPE_F32=0, GGML_PREC_F32=10 };
struct ggml_tensor {
    int op=3,flags=4,type=0,prec=10;
    const char *name="ffn_out-29";
    int ne[2]={2048,3328};
    ggml_tensor *src[2]={};
    bool matrix=true,contiguous=true;
};
static int ggml_get_op_params_i32(const ggml_tensor *t,int){return t->prec;}
static bool ggml_is_matrix(const ggml_tensor *t){return t->matrix;}
static bool ggml_is_contiguous(const ggml_tensor *t){return t->contiguous;}
#include "pixtral.cuh"
int main() {
    ggml_tensor w,x,y;
    w.ne[0]=x.ne[0]=6144;
    w.ne[1]=2048;
    y.src[0]=&w;
    y.src[1]=&x;
    assert(q4r_down63r6(&y));
    for (int n : {352, 1984, 3328}) {
        x.ne[1]=y.ne[1]=n;
        assert(q4r_down63r6(&y));
    }
    for (auto *t : {&w,&x,&y}) {
        t->type=1; assert(!q4r_down63r6(&y)); t->type=0;
        t->matrix=false; assert(!q4r_down63r6(&y)); t->matrix=true;
        t->contiguous=false; assert(!q4r_down63r6(&y)); t->contiguous=true;
        for (auto &v:t->ne) { ++v; assert(!q4r_down63r6(&y)); --v; }
    }
    x.flags=0; assert(!q4r_down63r6(&y)); x.flags=4;
    y.flags=0; assert(!q4r_down63r6(&y)); y.flags=4;
    y.prec=0; assert(!q4r_down63r6(&y)); y.prec=10;
    y.name="ffn_out-28"; assert(!q4r_down63r6(&y)); y.name="ffn_out-29";
    setenv("Q4R_PIXTRAL_F32_R6","0",1); assert(!q4r_down63r6(&y));
    setenv("Q4R_PIXTRAL_F32_R6","1",1); assert(q4r_down63r6(&y));
    x.ne[1]=y.ne[1]=1; assert(!q4r_down63r6(&y));
}
