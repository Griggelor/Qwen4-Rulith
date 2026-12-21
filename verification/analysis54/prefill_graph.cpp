// One source for CPU reference and gfx1151. CPU never pretends to execute HIP.
#include "ggml-alloc.h"
#ifdef PROBE54_HIP
#include "ggml-cuda.h"
#else
#include "ggml-cpu.h"
#endif
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <algorithm>
#define ENSURE(x) do { if (!(x)) { fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x); std::exit(1); } } while(0)
template<class T> void put(ggml_tensor * t,const std::vector<T> & v) {
    ENSURE(ggml_nbytes(t)==v.size()*sizeof(T));
    ggml_backend_tensor_set(t,v.data(),0,ggml_nbytes(t));
}
static std::vector<float> get(ggml_tensor * t) {
    ENSURE(t->type==GGML_TYPE_F32);
    std::vector<float> v(ggml_nelements(t));
    ggml_backend_tensor_get(t,v.data(),0,ggml_nbytes(t));
    return v;
}
static void check(ggml_backend_t b,int n,int width,ggml_type cache) {
    const int cells=2*width+1;
    auto * c=ggml_init({4u<<20,nullptr,true});
    auto * g=ggml_new_graph_custom(c,128,false);
    auto * qi=ggml_new_tensor_3d(c,GGML_TYPE_F32,128,4,n);
    auto * ki=ggml_new_tensor_3d(c,cache==GGML_TYPE_F16?GGML_TYPE_F16:GGML_TYPE_F32,128,1,cells);
    auto * wi=ggml_new_tensor_2d(c,GGML_TYPE_F32,4,n);
    auto * mi=ggml_new_tensor_2d(c,GGML_TYPE_F16,cells,n);
    auto * a=ggml_lightning_indexer(c,qi,ki,wi,mi);
    auto * z=ggml_lightning_indexer(c,qi,ki,wi,mi);
    ggml_set_name(z,"nano.index54");
    ggml_build_forward_expand(g,a);
    ggml_build_forward_expand(g,z);
    auto * k=ggml_new_tensor_3d(c,cache,256,1,cells);
    auto * v=ggml_dup_tensor(c,k);
    auto * ids=ggml_new_tensor_1d(c,GGML_TYPE_I32,width*n);
    auto * vis=ggml_new_tensor_4d(c,GGML_TYPE_F16,width,1,1,n);
    auto * q=ggml_new_tensor_4d(c,GGML_TYPE_F32,256,1,4,n);
    auto * fa=ggml_flash_attn_ext_gather(c,q,k,v,vis,ids,1.0f/16);
    ggml_set_name(fa,"nano.gather54");
    auto * picked=ggml_get_rows(c,ggml_reshape_2d(c,v,256,cells),ids);
    ggml_build_forward_expand(g,picked);
#ifdef PROBE54_HIP
    ENSURE(ggml_backend_supports_op(b,fa) && ggml_backend_supports_op(b,z));
    ggml_build_forward_expand(g,fa);
#endif
    auto * buf=ggml_backend_alloc_ctx_tensors(c,b);
    ENSURE(buf);
    put(qi,std::vector<float>(128*4*n,0.125f));
    put(wi,std::vector<float>(4*n,0.25f));
    put(q,std::vector<float>(256*4*n,0.25f));
    std::vector<float> key(cells*128);
    for (int j=0;j<cells;j++) std::fill_n(key.data()+128*j,128,float(j%9-4)/8);
    if (ki->type==GGML_TYPE_F16) {
        std::vector<ggml_fp16_t> h(key.size());
        ggml_fp32_to_fp16_row(key.data(),h.data(),key.size());
        put(ki,h);
    } else put(ki,key);
    std::vector<ggml_fp16_t> mask(cells*n,0xfc00), selected(width*n,0xfc00);
    std::vector<int32_t> rows(width*n);
    for (int r=0;r<n;r++) {
        for(int j=0;j<cells;j++) if ((j<=r+128 && (j+r)%7) || (r==n-1 && j==cells-1)) mask[r*cells+j]=0;
        for(int j=0;j<width;j++) rows[r*width+j]=(cells-1+37*r-2*j+cells)%cells;
        selected[r*width+(r*7)%width]=0;
    }
    put(mi,mask); put(ids,rows); put(vis,selected);
    std::vector<float> data(256*cells);
    for(size_t j=0;j<data.size();j++) data[j]=float(int((j*13+j/256)%251)-125)/128;
    std::vector<unsigned char> packed(ggml_nbytes(v));
    ENSURE(ggml_quantize_chunk(cache,data.data(),packed.data(),0,cells,256,nullptr)==packed.size());
    put(v,packed); put(k,packed);
    ENSURE(ggml_backend_graph_compute(b,g)==GGML_STATUS_SUCCESS);
    ggml_backend_synchronize(b);
    auto ref=get(a), test=get(z), bank=get(picked);
    ENSURE(!memcmp(ref.data(),test.data(),ref.size()*sizeof(float)));
    for (int i=0;i<cells*n;i++) {
        const float expect=mask[i] ? -INFINITY : std::max(0.f,16*key[(i%cells)*128]);
        ENSURE(test[i]==expect);
    }
    for (int i=0;i<width*n;i++) {
        float unpacked[256];
        ggml_get_type_traits(cache)->to_float(packed.data()+rows[i]*v->nb[2],unpacked,256);
        for(int j=0;j<256;j++) ENSURE(bank[i*256+j]==unpacked[j]);
    }
#ifdef PROBE54_HIP
    auto out=get(fa);
    for(int r=0;r<n;r++) for(int h=0;h<4;h++) for(int j=0;j<256;j++) {
        const float expected=bank[(r*width+(r*7)%width)*256+j];
        ENSURE(std::abs(out[(r*4+h)*256+j]-expected)<0.002f);
    }
#endif
    printf("PASS row selection + masked indexer rows=%d cells=%d k=%d type=%s\n",n,cells,width,ggml_type_name(cache));
    ggml_backend_buffer_free(buf);
    ggml_free(c);
}
int main() {
#ifdef PROBE54_HIP
    for(auto * key:{"GGML_CUDA_DISABLE_GRAPHS","STRIX_FA_GATHER_CHECK","Q4R_NANO54_TRACE"})
        ENSURE(std::getenv(key) && !strcmp(std::getenv(key),"1"));
    auto * b=ggml_backend_cuda_init(0);
#else
    auto * b=ggml_backend_cpu_init();
#endif
    ENSURE(b);
    for (auto cache:{GGML_TYPE_F16,GGML_TYPE_Q8_0}) {
        check(b,7,256,cache); check(b,17,512,cache); check(b,33,2048,cache);
    }
    ggml_backend_free(b);
#ifdef PROBE54_HIP
    puts("PASS HIP gather and indexer numerical checks. Require six trace markers each.");
#else
    puts("PASS CPU reference only. HIP NOT_RUN.");
#endif
}
