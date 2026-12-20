#include "ggml-cpu.h"
#include "projection53.h"
#include <cassert>
#include <limits>
using namespace q4r53;

// Vary native storage, input and shape. Each verification returns the original
// tensor even if scalar and quantized dot products have different rounding.
static void exercise(ggml_type type) {
    auto backend = ggml_backend_cpu_init();
    assert(backend);
    auto ctx=ggml_init({8*1024*1024,nullptr,true});
    const int k=128, width=256, rows=32;
    auto w=ggml_new_tensor_2d(ctx,type,k,width);
    auto x=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,k,rows);
    auto storage=ggml_backend_alloc_ctx_tensors(ctx,backend);
    assert(storage);
    std::vector<float> wf(k*width);
    for(size_t i=0;i<wf.size();++i) wf[i]=float(int((i*3)%11)-5)/7;
    assert(ggml_quantize_chunk(type,wf.data(),w->data,0,width,k,nullptr)==ggml_nbytes(w));
    auto sched=ggml_backend_sched_new(&backend,nullptr,1,512,false,false);
    std::shared_ptr<state> s;
    for(int j=0;j<4;++j) {
        ggml_backend_sched_reset(sched);
        for(int i=0;i<rows*k;++i) ((float*)x->data)[i]=float((i+j)%9-4);
        auto g=ggml_new_graph_custom(ctx,64,false);
        auto full=ggml_mul_mat(ctx,w,x);
        auto goldctx=ggml_init({1024*1024,nullptr,false});
        auto ref=ggml_mul_mat(goldctx,w,x);
        auto gold=ggml_new_graph_custom(goldctx,64,false);
        ggml_build_forward_expand(gold,ref);
        assert(ggml_graph_compute_with_ctx(goldctx,gold,1)==GGML_STATUS_SUCCESS);
        if(s) {
            s->reset();
            s->gate.next = j==1 ? phase::verify : phase::split;
        }
        setenv("Q4R_NPU53",j==2?"cpu-fault":"cpu",1);
        auto result=build(s,ctx,g,sched,backend,backend,w,x,full,j==3?rows:1);
        if (j==3) assert(s->built==phase::baseline && s->w.empty());
        ggml_build_forward_expand(g,result);
        assert(ggml_backend_sched_graph_compute(sched,g)==GGML_STATUS_SUCCESS);
        assert(!std::memcmp(result->data,ref->data,ggml_nbytes(ref)));
        if(j==1) {
            assert(s->w.size()==k*64);
            s->x[0]=std::numeric_limits<float>::quiet_NaN();
            assert(!s->project());
        }
        s->complete(true,100);
        if (j==2) assert(s->gate.next==phase::disabled);
        ggml_free(goldctx);
    }
    s.reset(); ggml_backend_sched_free(sched); ggml_backend_buffer_free(storage);
    ggml_backend_free(backend); ggml_free(ctx);
    printf("PASS %s reference preservation, native recovery, shape reset, nonfinite veto\n",ggml_type_name(type));
}
int main() {
    exercise(GGML_TYPE_F16);
    exercise(GGML_TYPE_Q8_0);
    exercise(GGML_TYPE_Q4_0);
    policy p;
    for(int i=0;i<6;++i) p.observe(true,100,false,false);
    for(int i=0;i<16;++i) p.observe(true,90,false,false);
    assert(p.next==phase::baseline);
    for(int i=0;i<3;++i) p.observe(true,100,false,false);
    assert(p.next==phase::verify);
    p.observe(false,100,false,false);
    assert(p.next==phase::disabled);
    puts("PASS periodic requalification and veto");
}
