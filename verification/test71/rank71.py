"""Install the optional dense draft rank scan after Test70."""
from pathlib import Path

here = Path(__file__).resolve().parent

# Keep one implementation of the arithmetic and emit only the ISA selected
# at compile time. No additional compiler switches or runtime ISA assumption.
def _simd(bits):
    p = '_mm256' if bits == 256 else '_mm'
    return f'''constexpr int lanes71={bits//32};
using f71=__m{bits};
using i71=__m{bits}i;
static inline int reject71(const float * x,f71 threshold) {{
    const auto a={p}_loadu_ps(x), b={p}_loadu_ps(x+lanes71);
    const auto c={p}_loadu_ps(x+2*lanes71), d={p}_loadu_ps(x+3*lanes71);
    // Shift away the sign. Each high byte now holds exactly one exponent.
    // Unsigned byte maxima preserve every exponent 255, including sNaN.
    const auto expbyte=[](f71 v) {{ return {p}_slli_epi32({p}_castps_si{bits}(v),1); }};
    const i71 ab={p}_max_epu8(expbyte(a),expbyte(b));
    const i71 cd={p}_max_epu8(expbyte(c),expbyte(d));
    const i71 mask={p}_set1_epi32(-16777216);
    const auto high={p}_and_si{bits}({p}_max_epu8(ab,cd),mask);
    if ({p}_movemask_epi8({p}_cmpeq_epi32(high,mask))) return -1;
    const auto mx={p}_max_ps({p}_max_ps(a,b),{p}_max_ps(c,d));
    return {p}_movemask_ps(''' + (
        '_mm256_cmp_ps(mx,threshold,_CMP_GT_OQ)' if bits == 256 else '_mm_cmpgt_ps(mx,threshold)'
    ) + ''');
}
'''

def transform(s,fixture=False):
    signature='static bool rank(const float * logits,int n,llama_token_data * out) {'
    marker='enum path { full=0, compact=1, raw=2 };'
    include='#include <emmintrin.h>\n#endif\nnamespace q4r_d269 {'
    prior=(here.parent/'test69/d2/d269.inc').read_text(encoding='utf8')
    baseline=prior[prior.index(signature):prior.index(marker)]
    if s.count(include)!=1 or s.count(baseline+marker)!=1:
        raise ValueError('rank71 Test70 dense rank drift')
    s=s.replace(include,'#if defined(__AVX2__)\n#include <immintrin.h>\n#endif\n'+include)
    a=baseline.index('#if defined(__SSE2__)')
    b=baseline.index('        const float x=logits[i];',a)
    # Share the original insertion, scalar checks and final strict comparison.
    fast=(baseline[:a]+'''        if (used==11 && i%block71==0) {
#if defined(__AVX2__)
            const auto threshold=_mm256_set1_ps(v[10]);
#else
            const auto threshold=_mm_set1_ps(v[10]);
#endif
            while (i<=n-block71) {
                const int mask=reject71(logits+i,threshold);
                if (mask<0) return false;
                if (mask) break; // replay this entire block in the original order
                i+=block71;
            }
            if (i==n) break;
        }
'''+baseline[b:]).replace('bool rank(','bool rank71(')
    code=baseline.replace('bool rank(','bool rank70(')+'''#if defined(__SSE2__) || defined(_M_X64)
#if defined(__AVX2__)
constexpr const char * isa71="avx2";
'''+_simd(256)+'''#else
constexpr const char * isa71="sse2";
'''+_simd(128)+'''#endif
constexpr int block71=4*lanes71;
'''+fast+'''#endif

'''+signature+r'''
#if defined(__SSE2__) || defined(_M_X64)
    static const bool enabled=[]() {
        const char * requested=std::getenv("Q4R_RANK71");
        const char * trial=std::getenv("Q4R_TEST71");
        return requested && !std::strcmp(requested,"1") && (!trial || !std::strcmp(trial,"1"));
    }();
    if (enabled) {
        static const int reported=std::fprintf(stderr,"Q4R_RANK71 impl=%s block=%d count=%d\n",isa71,block71,n);
        (void)reported;
        return rank71(logits,n,out);
    }
#endif
    return rank70(logits,n,out);
}

'''
    return s.replace(baseline+marker,code+marker)
