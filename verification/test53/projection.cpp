#include "ggml-cpu.h"
#include "projection53.h"
#include <cassert>
#include <cstdlib>
using namespace q4r53;
int main() {
    setenv("Q4R_NPU53","cpu",1);
    assert(requested());
    for (auto v: {"Q4R_TEST53","Q4R_PROFILE","Q4R_COMPAT45","Q4R_NPU52"}) {
        setenv(v,std::strcmp(v,"Q4R_COMPAT45") ? "0":"1",1); assert(!requested()); unsetenv(v);
    }
    policy p;
    for(int i=0;i<6;++i) p.observe(true,100,false,true);
    assert(p.next==phase::split);
    for(int i=0;i<4;++i) p.observe(true,70,false,true);
    assert(p.cols==128 && p.next==phase::verify);
    for(int i=0;i<3;++i) p.observe(true,100,false,true);
    assert(p.next==phase::split);
    for(int i=0;i<3;++i) p.observe(true,120,false,true);
    assert(p.next==phase::disabled);
    p={};
    for(int i=0;i<6;++i) p.observe(true,100,true,true);
    assert(p.next==phase::disabled);
    p={}; p.observe(false,100,false,true); assert(p.next==phase::disabled);
    auto backend = ggml_backend_cpu_init();
    assert(backend);
    auto ctx=ggml_init({16*1024*1024,nullptr,true});
    int k=32, width=256, rows=32;
    auto w=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,k,width);
    auto x=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,k,rows);
    auto storage=ggml_backend_alloc_ctx_tensors(ctx,backend); assert(storage);
    for(int i=0;i<width*k;++i) ((float*)w->data)[i]=float(i%7-3);
    for(int i=0;i<rows*k;++i) ((float*)x->data)[i]=float(i%9-4);
    auto sched=ggml_backend_sched_new(&backend,nullptr,1,512,false,false);
    std::shared_ptr<state> s;
    auto goldctx=ggml_init({4*1024*1024,nullptr,false});
    auto ref=ggml_mul_mat(goldctx,w,x);
    auto gold=ggml_new_graph_custom(goldctx,64,false);
    ggml_build_forward_expand(gold,ref);
    assert(ggml_graph_compute_with_ctx(goldctx,gold,1)==GGML_STATUS_SUCCESS);
    for(int j=0;j<6;++j) {
        ggml_backend_sched_reset(sched);
        ggml_backend_sched_set_tensor_backend(sched,w,backend);
        ggml_backend_sched_set_tensor_backend(sched,x,backend);
        auto g=ggml_new_graph_custom(ctx,64,false);
        auto full=ggml_mul_mat(ctx,w,x);
        if (s) {
            s->reset(); s->gate.next=j==1 || j==4 ? phase::verify : phase::split;
            if (j==3) s->gate.cols=128;
            if (j==4) s->w[0]+=1;
            if (j==5) setenv("Q4R_NPU53","cpu-fault",1);
        }
        auto result=build(s,ctx,g,sched,backend,backend,w,x,full,1);
        ggml_build_forward_expand(g,result);
        bool original=false; int native_cols=0;
        for(int i=0;i<ggml_graph_n_nodes(g);++i) {
            auto t=ggml_graph_node(g,i);
            original|=t==full;
            if (t->op==GGML_OP_MUL_MAT) native_cols+=int(t->ne[0]);
        }
        assert(original==(s->built!=phase::split));
        if (!original) assert(native_cols==width-s->gate.cols);
        assert(ggml_backend_sched_graph_compute(sched,g)==GGML_STATUS_SUCCESS);
        assert(!std::memcmp(result->data,ref->data,ggml_nbytes(ref)));
        if(j) assert(s->exact==(j<4));
        s->complete(true,100);
        if(j>=4) assert(s->gate.next==phase::disabled);
    }
    s.reset();
    ggml_free(goldctx); ggml_backend_buffer_free(storage); ggml_backend_sched_free(sched); ggml_backend_free(backend); ggml_free(ctx);
    puts("PASS scheduler split 64/128, no full matmul, exact merge, mismatch, native recovery and policy");
}
