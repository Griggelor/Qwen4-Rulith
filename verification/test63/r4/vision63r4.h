#pragma once
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <algorithm>
#include <cmath>
#include <string>
#include <limits>
#include <memory>
#include <vector>

// The server owns the primary projector. Each Nano request may lazily own
// one CPU context. Its batch must die before this context or its input chunks.
namespace q4r_vision63r4 {
inline bool flag(const char * name, bool fallback=false) {
    const char * v=std::getenv(name);
    return v ? !std::strcmp(v,"1") : fallback;
}

// Optional operator probe. Asking for an evaluation callback changes scheduling,
// so normal runs leave it off. Never copy or print user content to the log.
inline bool probe(ggml_tensor * t,bool ask,void *) {
    if (ask) return t->op==GGML_OP_IM2COL || t->op==GGML_OP_FLASH_ATTN_EXT;
    if (t->op!=GGML_OP_IM2COL && t->op!=GGML_OP_FLASH_ATTN_EXT) return true;
    const char * op=t->op==GGML_OP_IM2COL ? "im2col" : "flash";
    const auto n=ggml_nelements(t);
    const bool single=t->type==GGML_TYPE_F32;
    if (!ggml_is_contiguous(t) || (!single && t->type!=GGML_TYPE_F16)) {
        std::fprintf(stderr,"Q4R_VISION63R4 stage=op op=%s type=%d checked=0\n",op,int(t->type));
        return true;
    }
    alignas(8) unsigned char block[16384];
    const size_t size=single ? 4 : 2;
    int64_t first=-1;
    for (int64_t start=0;start<n && first<0;) {
        const size_t count=std::min(size_t(n-start),sizeof(block)/size);
        ggml_backend_tensor_get(t,block,size_t(start)*size,count*size);
        for (size_t i=0;i<count;++i) {
            uint32_t bits=0;
            std::memcpy(&bits,block+size*i,size);
            const uint32_t mask=single ? 0x7f800000u : 0x7c00u;
            if ((bits&mask)==mask) { first=start+int64_t(i); break; }
        }
        start+=int64_t(count);
    }
    std::fprintf(stderr,"Q4R_VISION63R4 stage=op op=%s type=%d checked=1 elements=%lld first_bad=%lld\n",
                 op,int(t->type),(long long)n,(long long)first);
    return true;
}

struct state {
    std::string path;
    mtmd_context_params params{};
    mtmd::context_ptr cpu;
    bool sticky=false;
    bool compared=false;
    void finish() {
        cpu.reset();
        sticky=compared=false;
    }
    mtmd_context * fallback(const llama_model * model) {
        if (!cpu) {
            auto p=params;
            p.use_gpu=false;
            p.device=nullptr;
            p.flash_attn_type=LLAMA_FLASH_ATTN_TYPE_DISABLED;
            p.warmup=false;
            p.progress_callback=nullptr;
            p.progress_callback_user_data=nullptr;
            p.cb_eval=nullptr;
            p.cb_eval_user_data=nullptr;
            const auto start=ggml_time_us();
            cpu.reset(mtmd_init_from_file(path.c_str(),model,p));
            std::fprintf(stderr,"Q4R_VISION63R4 stage=load route=cpu_retry fa=off ok=%d us=%lld\n",
                    int(bool(cpu)),(long long)(ggml_time_us()-start));
        }
        return cpu.get();
    }
};

inline bool inspect(const float * data,size_t n,int width,size_t idx,const char * route) {
    const char * prefix="Q4R_VISION63R4 stage=predecode";
    if (!data || !n || width<=0 || n>SIZE_MAX/sizeof(float)/size_t(width)) {
        std::fprintf(stderr,"%s route=%s idx=%zu rows=%zu width=%d ok=0 invalid_layout=1\n",
                prefix,route,idx,n,width);
        return false;
    }
    for (size_t i=0;i<n;++i) {
        const float * row=data+i*size_t(width);
        if (q4r_values63r3(row,width)) continue;
        int col=-1,nan=0,inf=0;
        for (int j=0;j<width;++j) {
            const uint32_t m=q4r_magnitude63r3(row+j);
            if (m>=0x7f800000u && col<0) col=j;
            nan+=m>0x7f800000u;
            inf+=m==0x7f800000u;
        }
        std::fprintf(stderr,"%s route=%s idx=%zu rows=%zu width=%d ok=0 first_bad_row=%zu col=%d nan=%d inf=%d\n",
                prefix,route,idx,n,width,i,col,nan,inf);
        return false;
    }
    std::fprintf(stderr,"%s route=%s idx=%zu rows=%zu width=%d ok=1\n",prefix,route,idx,n,width);
    return true;
}

struct input {
    const mtmd_input_chunk * chunk;
    size_t idx;
};

// mtmd_init_from_file checks projector width against llama_model_n_embd_inp.
// mtmd checks the complete output length and every chunk's slice internally.
inline bool check_batch(mtmd_batch * batch,const std::vector<input> & items,int width,const char * route) {
    for (const auto & item:items) {
        if (!inspect(mtmd_batch_get_output_embd(batch,item.chunk),
                     mtmd_input_chunk_get_n_tokens(item.chunk),width,item.idx,route)) return false;
    }
    return !items.empty();
}

// No retry after target submission. A failed batch is never a cache hit.
// Preserve the original immutable preprocessed chunks, order, and offsets.
inline bool resolve(state & s, const llama_model * model, mtmd::batch_ptr & batch,
                    const std::vector<input> & items,int status) {
    const int width=llama_model_n_embd_inp(model);
    const bool gpu=s.params.use_gpu && !s.sticky;
    const char * route=gpu ? "gpu" : s.sticky ? "cpu_retry" : "cpu";
    const bool ok=!status && batch && check_batch(batch.get(),items,width,route);
    if (status) std::fprintf(stderr,"Q4R_VISION63R4 stage=encode route=%s status=%d ok=0\n",route,status);
    const bool compare=ok && gpu && !s.compared && flag("Q4R_VISION_AB63R4");
    if (ok && !compare) return true;
    if (!ok) batch.reset();
    if (!gpu || items.empty() || !flag("Q4R_VISION_RETRY63R4",true)) return false;
    s.compared=true;
    const auto t=ggml_time_us();
    bool valid=false;
    try {
        auto * cpu=s.fallback(model);
        mtmd::batch_ptr retry;
        if (cpu) retry.reset(mtmd_batch_init(cpu));
        bool added=bool(retry);
        for (const auto & item:items) {
            if (!added || mtmd_batch_add_chunk(retry.get(),item.chunk)!=0) { added=false; break; }
        }
        valid=added && mtmd_batch_encode(retry.get())==0 &&
                check_batch(retry.get(),items,width,compare ? "cpu_compare" : "cpu_retry");
        if (valid && compare) {
            double peak=0,sum=0;
            size_t count=0;
            for (const auto & item:items) {
                const auto * a=mtmd_batch_get_output_embd(batch.get(),item.chunk);
                const auto * b=mtmd_batch_get_output_embd(retry.get(),item.chunk);
                const size_t n=mtmd_input_chunk_get_n_tokens(item.chunk)*size_t(width);
                for (size_t i=0;i<n;++i) {
                    const double diff=double(a[i])-double(b[i]);
                    peak=std::max(peak,std::abs(diff));
                    sum+=diff*diff;
                }
                count+=n;
            }
            std::fprintf(stderr,"Q4R_VISION63R4 stage=compare values=%zu max_abs=%.9g rms=%.9g\n",
                         count,peak,std::sqrt(sum/double(count)));
        }
        if (valid && !compare) {
            batch=std::move(retry);
            s.sticky=true;
        }
    } catch (const std::exception &) {
        valid=false;
    }
    std::fprintf(stderr,"Q4R_VISION63R4 stage=%s chunks=%zu ok=%d sticky=%d us=%lld\n",
            compare ? "compare_end" : "retry",items.size(),int(valid),int(s.sticky),(long long)(ggml_time_us()-t));
    if (!s.sticky) s.cpu.reset();
    return ok || valid;
}
} // namespace q4r_vision63r4
