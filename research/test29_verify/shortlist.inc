// Input is the full unmodified float row. No output written on failure.
// At most 64 distinct tokens can lose score. The 85th block maximum
// bounds the 21st penalized logit below, even if all 64 affected ids
// land in the highest blocks. Retain every tie at that threshold.
namespace q4r_verify29 {
constexpr int blocks=160, width=1552, vocab=blocks*width;
template<class C, class Penalty>
static bool select(const float * logits, int count, Penalty penalty, C * result) {
    if (!logits || count!=vocab) return false;
    float maxima[blocks];
#if defined(__SSE2__)
    __m128 bad=_mm_setzero_ps();
#endif
    for(int i=0;i<blocks;++i) {
        const float * row=logits+width*i;
#if defined(__SSE2__)
        __m128 a=_mm_set1_ps(-INFINITY), b=a;
        for(int j=0;j<width;j+=8) {
            __m128 x=_mm_loadu_ps(row+j), y=_mm_loadu_ps(row+j+4);
            bad=_mm_or_ps(bad,_mm_cmpunord_ps(x,y));
            a=_mm_max_ps(a,x);
            b=_mm_max_ps(b,y);
        }
        a=_mm_max_ps(a,b);
        a=_mm_max_ps(a,_mm_movehl_ps(a,a));
        maxima[i]=_mm_cvtss_f32(_mm_max_ss(a,_mm_shuffle_ps(a,a,1)));
#else
        float v=-INFINITY;
        for(int j=0;j<width;++j) {
            if(std::isnan(row[j])) return false;
            v=std::max(v,row[j]);
        }
        maxima[i]=v;
#endif
    }
#if defined(__SSE2__)
    if(_mm_movemask_ps(bad)) return false;
#endif
    for(float v:maxima) if(v==INFINITY) return false;
    auto greater=[](float a,float b){return a>b;};
    std::nth_element(maxima,maxima+84,maxima+blocks,greater);
    const float floor=maxima[84];
    if(!std::isfinite(floor)) return false;
    C tmp[1024];
    int n=0;
#if defined(__SSE2__)
    const __m128 f=_mm_set1_ps(floor);
#endif
    for(int i=0;i<count;i+=8) {
#if defined(__SSE2__)
        const __m128 x=_mm_cmpge_ps(_mm_loadu_ps(logits+i),f);
        const __m128 y=_mm_cmpge_ps(_mm_loadu_ps(logits+i+4),f);
        if(!_mm_movemask_ps(_mm_or_ps(x,y))) continue;
#endif
        for(int j=i;j<i+8;++j) if(logits[j]>=floor) {
            if(n==1024) return false;
            tmp[n++]={j,logits[j],0.0f};
        }
    }
    if(n<85) return false;
    penalty(tmp,n);
    std::partial_sort(tmp,tmp+21,tmp+n,[](const C & a,const C & b){return a.logit>b.logit;});
    if(!(tmp[20].logit>=floor)) return false;
    for(int i=0;i<20;++i) if(!(tmp[i].logit>tmp[i+1].logit)) return false;
    std::copy_n(tmp,20,result);
    return true;
}
}
