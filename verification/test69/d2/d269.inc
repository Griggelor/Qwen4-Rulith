// Only called by the single-slot Nano split MTP draft. The target never enters here.
#include <cstdlib>
#if defined(__SSE2__) || defined(_M_X64)
#include <emmintrin.h>
#endif
namespace q4r_d269 {

static int mode() {
    const char * requested=std::getenv("Q4R_D269");
    if (!requested) return 0;
    for (const char * name:{"Q4R_TEST69","Q4R_TEST68","Q4R_PROFILE","Q4R_MTP29"}) {
        const char * v=std::getenv(name);
        if (v && std::strcmp(v,"1")) return 0;
    }
    if (std::getenv("STRIX_FAST_SAMPLE_CHECK") || std::getenv("STRIX_FAST_SAMPLE") ||
        std::getenv("Q4R_EXPERIMENTAL_MTP2_DEFER_HROW")) return 0;
    return !std::strcmp(requested,"1") ? 1 : !std::strcmp(requested,"check") ? 2 : 0;
}

// A finite-only certificate, strictly decreasing through the first excluded rank.
// Every skipped vector passes the exponent test and cannot raise the threshold.
// Any exceptional value (including valid -inf masks) returns to the original guard.
static bool rank(const float * logits,int n,llama_token_data * out) {
    if (!logits || n<11) return false;
    float v[11];
    int ids[11], used=0;
    for (int i=0;i<n;++i) {
#if defined(__SSE2__) || defined(_M_X64)
        if (used==11 && !(i&7)) {
            const __m128 threshold=_mm_set1_ps(v[10]);
            const auto abs_mask=_mm_set1_epi32(0x7fffffff);
            const auto max_bits=_mm_set1_epi32(0x7f7fffff);
            while (i<=n-8) {
                const auto a=_mm_loadu_ps(logits+i), b=_mm_loadu_ps(logits+i+4);
                const auto aa=_mm_and_si128(_mm_castps_si128(a),abs_mask);
                const auto ab=_mm_and_si128(_mm_castps_si128(b),abs_mask);
                const auto bad=_mm_or_si128(_mm_cmpgt_epi32(aa,max_bits),_mm_cmpgt_epi32(ab,max_bits));
                if (_mm_movemask_epi8(bad)) return false;
                if (_mm_movemask_ps(_mm_or_ps(_mm_cmpgt_ps(a,threshold),_mm_cmpgt_ps(b,threshold)))) break;
                i+=8;
            }
            if (i==n) break;
        }
#endif
        const float x=logits[i];
        uint32_t bits;
        static_assert(sizeof(bits)==sizeof(x),"binary32");
        std::memcpy(&bits,&x,sizeof(bits));
        if ((bits&0x7f800000u)==0x7f800000u) return false;
        if (used==11 && !(x>v[10])) continue;
        int j=used==11 ? 10 : used++;
        while (j && v[j-1]<x) {
            v[j]=v[j-1]; ids[j]=ids[j-1]; --j;
        }
        v[j]=x; ids[j]=i;
    }
    for (int j=0;j<10;++j) if (!(v[j]>v[j+1])) return false;
    for (int j=0;j<10;++j) out[j]={ids[j],v[j],0.f};
    return true;
}

enum path { full=0, compact=1, raw=2 };
enum reason { ok=0, chain=1, metadata=2, values=3, disabled=4 };

struct row {
    llama_token_data buf[10];
    llama_token_data_array candidates{};
    path route=full;
    reason why=disabled;
    size_t count=0;
    llama_token token=LLAMA_TOKEN_NULL;
    void prepare(common_sampler * smpl,llama_context * ctx,int idx,const float * logits,
                 size_t n,bool backend) {
        count=n;
        why=metadata;
        if (!logits || (backend && n!=10) || (!backend && n!=262144) ||
              llama_get_sampled_probs_ith(ctx,idx) || llama_get_sampled_token_ith(ctx,idx)!=LLAMA_TOKEN_NULL) return;
        auto * sampler=common_sampler_get(smpl);
        // Only the original unretuned draft chain is eligible. The optional
        // sole bias is the vocabulary suppress list from common_sampler_init.
        const int len=llama_sampler_chain_n(sampler);
        why=chain;
        if ((len!=2 && len!=3) ||
                std::strcmp(llama_sampler_name(llama_sampler_chain_get(sampler,len-1)),"dist") ||
                std::strcmp(llama_sampler_name(llama_sampler_chain_get(sampler,len-2)),"top-k") ||
                (len==3 && std::strcmp(llama_sampler_name(llama_sampler_chain_get(sampler,0)),"logit-bias"))) return;
        if (backend) {
            why=metadata;
            if (llama_get_sampled_candidates_count_ith(ctx,idx)!=10) return;
            const auto * ids=llama_get_sampled_candidates_ith(ctx,idx);
            if (!ids) return;
            // Deliberately keep the device order, even for equal logits.
            for (int j=0;j<10;++j) buf[j]={ids[j],logits[j],0.f};
            candidates={buf,10,-1,false};
            route=compact;
        } else {
            // Leave all biases to the existing code, including vocabulary masks.
            if (len!=2) return;
            why=values;
            if (!rank(logits,int(n),buf)) return;
            candidates={buf,10,-1,true};
            route=raw;
        }
        why=ok;
    }
    void apply(llama_sampler * sampler) {
        // Compact input runs all original operations. Raw input has already
        // executed an exact top-k and has no bias, so only dist remains.
        llama_sampler_apply(route==raw ? llama_sampler_chain_get(sampler,1) : sampler,&candidates);
        GGML_ASSERT(candidates.selected>=0 && size_t(candidates.selected)<candidates.size);
        token=candidates.data[candidates.selected].id;
        if (!candidates.sorted) {
            std::sort(candidates.data,candidates.data+candidates.size,
                    [](const llama_token_data & a,const llama_token_data & b){return a.p>b.p;});
            for (size_t j=0;j<candidates.size;++j) {
                if (candidates.data[j].id==token) { candidates.selected=j; break; }
            }
            candidates.sorted=true;
        }
    }
    bool matches(const llama_token_data_array * ref,llama_token selected) const {
        if (!ref || ref->size!=candidates.size || token!=selected) return false;
        for (size_t j=0;j<ref->size;++j) {
            const auto & a=ref->data[j], &b=candidates.data[j];
            if (a.id!=b.id || std::memcmp(&a.logit,&b.logit,sizeof(float)) || std::memcmp(&a.p,&b.p,sizeof(float))) return false;
        }
        return true;
    }
    void report(int mode,bool equal) const {
        static std::atomic<bool> seen[3][5]{};
        if (equal && seen[int(route)][int(why)].exchange(true,std::memory_order_relaxed)) return;
        const char * names[]={"ok","chain","metadata","values","disabled"};
        std::fprintf(stderr,"Q4R_D269 path=%s count=%zu check=%d equal=%d deferred=%d reason=%s\n",
            route==raw ? "raw" : route==compact ? "compact" : "fallback",count,
            int(mode==2 && route!=full),int(equal && mode==2 && route!=full),int(mode==1 && route!=full),names[int(why)]);
    }
};
}
