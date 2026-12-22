// Real GGML CPU operations and strides, independent of the HIP device guard.
#include "ggml.h"
#include "ggml-cpu.h"
#include "prefill62.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <vector>
static void check(bool ok, const char *what) {
    if (!ok) { std::fprintf(stderr,"FAIL %s\n",what); std::abort(); }
}
static void run(int64_t cells, int64_t rows) {
    constexpr int64_t k=2048, dim=128, heads=4;
    const auto plan=prefill62::plan(rows,cells,k,16);
    check(plan.group<rows && plan.band>0,"planner");
    auto * ctx=ggml_init({size_t(768)<<20,nullptr,false});
    check(ctx!=nullptr,"arena");
    auto * graph=ggml_new_graph(ctx);
    auto * mask=ggml_new_tensor_2d(ctx,GGML_TYPE_F16,cells,rows);
    auto * keys=ggml_new_tensor_3d(ctx,GGML_TYPE_F16,dim,1,cells);
    auto * q=ggml_new_tensor_3d(ctx,GGML_TYPE_F32,dim,heads,rows);
    auto * w=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,heads,rows);
    std::mt19937 rng(62);
    auto value=[&](){return float(int(rng()%33)-16)/32.f;};
    for (int64_t i=0;i<ggml_nelements(keys);++i) ((ggml_fp16_t *)keys->data)[i]=ggml_fp32_to_fp16(value());
    for (auto * t : {q,w})
        for (int64_t i=0;i<ggml_nelements(t);++i) ((float *)t->data)[i]=value();
    for (int64_t i=0;i<rows;++i) {
        const int64_t past=i%37==0 ? 0 : i%19==0 ? 47 : cells-rows+i;
        for (int64_t j=0;j<cells;++j) {
            const bool visible=j<past && (j+7*i)%13 && j%97;
            ((ggml_fp16_t *)mask->data)[i*cells+j]=ggml_fp32_to_fp16(visible?0.f:-INFINITY);
        }
    }
    auto index=[&](int64_t start,int64_t len){
        auto * m=ggml_view_2d(ctx,mask,cells,len,mask->nb[1],start*mask->nb[1]);
        auto * a=ggml_view_2d(ctx,w,heads,len,w->nb[1],start*w->nb[1]);
        auto * b=ggml_view_3d(ctx,q,dim,heads,len,q->nb[1],q->nb[2],start*q->nb[2]);
        return ggml_top_k(ctx,ggml_lightning_indexer(ctx,b,keys,a,m),k);
    };
    auto * full=index(0,rows);
    ggml_build_forward_expand(graph,full);
    struct part { int64_t start,len; ggml_tensor * ids,*vis,*fallback; };
    std::vector<part> parts;
    int groups=0;
    for (int64_t i=0;i<rows;i+=plan.group) {
        ++groups;
        const int64_t count=std::min(plan.group,rows-i);
        auto * outer=index(i,count);
        for (int64_t j=0;j<count;j+=plan.band) {
            const int64_t start=i+j,len=std::min(plan.band,count-j);
            auto * ids=ggml_view_2d(ctx,outer,k,len,outer->nb[1],j*outer->nb[1]);
            auto * m=ggml_view_2d(ctx,mask,cells,len,mask->nb[1],start*mask->nb[1]);
            auto * m3=ggml_view_3d(ctx,m,1,cells,len,m->nb[0],m->nb[1],0);
            auto * v=ggml_get_rows(ctx,m3,ids);
            auto * vis=ggml_cast(ctx,ggml_reshape_4d(ctx,v,k,1,1,len),GGML_TYPE_F16);
            auto * fallback=ggml_top_k_mask(ctx,m,ids,nullptr,nullptr,nullptr);
            ggml_build_forward_expand(graph,vis);
            ggml_build_forward_expand(graph,fallback);
            parts.push_back({start,len,ids,vis,fallback});
        }
    }
    check(ggml_graph_compute_with_ctx(ctx,graph,3)==GGML_STATUS_SUCCESS,"compute");
    const auto * ref=(int32_t *)full->data;
    std::vector<ggml_fp16_t> dense(cells);
    int64_t checked=0;
    for (const auto & p : parts) {
        check(!std::memcmp(ref+p.start*k,p.ids->data,p.len*k*sizeof(int32_t)),"ordered ids");
        for (int64_t r=0;r<p.len;++r) {
            std::fill(dense.begin(),dense.end(),ggml_fp32_to_fp16(-INFINITY));
            for (int64_t t=0;t<k;++t) {
                const int32_t id=ref[(p.start+r)*k+t];
                check(id>=0 && id<cells,"bounds");
                dense[id]=((ggml_fp16_t *)mask->data)[(p.start+r)*cells+id];
                check(((ggml_fp16_t *)p.vis->data)[r*k+t]==dense[id],"selected visibility");
                ++checked;
            }
            check(!std::memcmp(dense.data(),(ggml_fp16_t *)p.fallback->data+r*cells,cells*sizeof(ggml_fp16_t)),"dense fallback");
        }
    }
    check(checked==rows*k,"coverage");
    std::printf("PASS GGML CPU cells=%lld rows=%lld groups=%d bands=%zu ordered_ids=%lld mask_cells=%lld\n",
            (long long)cells,(long long)rows,groups,parts.size(),(long long)checked,(long long)(cells*rows));
    ggml_free(ctx);
}
int main() { ggml_cpu_init(); run(8192,449); run(131072,133); }
