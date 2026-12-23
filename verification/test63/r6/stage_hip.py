"""Only the Test63 HIP module is rebuilt. Match the retained R5 graph."""
from pathlib import Path
import hashlib

here = Path(__file__).resolve().parent
unit = 'ggml/src/ggml-cuda/ggml-cuda.cu'
base = 'a588f3141a091e9509d1df1dec83f19ea2d3ae9f28e661642dd003c8a8757d1e'


def apply(src):
    path = src / unit
    if hashlib.sha256(path.read_bytes()).hexdigest() != base:
        raise ValueError('HIP input drift')
    s = path.read_text(encoding='utf-8')

    def edit(old, new):
        nonlocal s
        if s.count(old) != 1:
            raise ValueError('HIP anchor ' + old[:45])
        s = s.replace(old, new)

    # Use the existing explicit F32 implementation before any F16 splitting.
    marker = 'static void ggml_cuda_mul_mat(ggml_backend_cuda_context & ctx, const ggml_tensor * src0, const ggml_tensor * src1, ggml_tensor * dst) {'
    edit(marker, (here/'pixtral.cuh').read_text(encoding='utf-8') + '\n' + marker)
    marker = '    if (!strcmp(dst->name, "glim.reference")'
    edit(marker, r'''    if (q4r_down63r6(dst)) {
        const bool eligible = ggml_cuda_mmb_supported_mm(src0,src1,dst);
        const char * split = getenv("LLAMA_MMB_F32SPLIT");
        const char * mmb = getenv("LLAMA_MMB");
        const char * blas = getenv("GGML_CUDA_CUBLAS_COMPUTE_TYPE");
        ggml_cuda_mul_mat_cublas_impl<GGML_TYPE_F32>(ctx,src0,src1,dst);
        fprintf(stderr,"Q4R_HIP63R6 route=sgemm_f32 k=6144 m=2048 patches=%lld lhs=0 rhs=0 dst=0 mmb_eligible=%d mmb=%d split=%d blas_override=%d\n",
                (long long)ne11,int(eligible),mmb ? int(atoi(mmb)!=0) : 0,
                split ? atoi(split) : 0,int(blas!=nullptr));
        return;
    }

''' + marker)
    marker = '    if (ggml_cuda_fusion_disabled()) {'
    edit(marker, '    if (q4r_down63r6(cgraph->nodes[i])) return 0;\n' + marker)

    # Top-k IDs can be a strided view. Never flatten across padded rows.
    edit('q4r_experts63(const int32_t * ids, int rows, uint64_t * result)',
         'q4r_experts63(const int32_t * ids, int rows, size_t stride, uint64_t * result)')
    edit('        const int id=ids[i];\n        if (unsigned(id)>=512u) continue;',
         '        const int id=ids[(i/10)*stride+i%10];\n        if (unsigned(id)>=512u) continue;')
    edit('            if (ids[j]!=id) continue;', '            if (ids[(j/10)*stride+j%10]!=id) continue;')
    edit('!ids->data || !ggml_is_contiguous(ids)) return;',
         '!ids->data || ids->nb[0]!=4 || ids->nb[1]<40 || ids->nb[1]%4) return;')
    edit('ids->data,int(ids->ne[1]),','ids->data,int(ids->ne[1]),ids->nb[1]/4,')
    # The 40-layer target can exceed 32 observed matrices. Keep separate storage.
    for a,b in [('expert63>=32','expert63>=48'), ('STRIX_TL_MAX-32+g_strix_tl_cur','STRIX_TL_MAX-48+g_strix_tl_cur'),
                ('STRIX_TL_MAX-(q4r_timeline62()?32:0)','STRIX_TL_MAX-(q4r_timeline62()?48:0)'),
                ('uint64_t info[32]={};','uint64_t info[48]={};'), ('STRIX_TL_MAX-32,c.expert63','STRIX_TL_MAX-48,c.expert63'),
                ('c.keys.size()+3>=STRIX_TL_MAX-32','c.keys.size()+3>=STRIX_TL_MAX-48')]:
        edit(a,b)
    # Complete samples both long prefill and short graphs. Independent row
    # counters prevent cyclic one-row draft/target starvation.
    edit(' || (q4r_timeline62()==2 && c.rows>=64)', '')
    edit('    if (++computes % every != 0) {', '''    ++computes;
    static unsigned by_rows[10]={};
    const int64_t rows63=it->second.rows;
    const unsigned bucket63=rows63>=512 ? 9 : rows63>=8 ? 8 : rows63>0 ? unsigned(rows63) : 0;
    const bool due63 = q4r_timeline62()==2 ?
        ((by_rows[bucket63]++ % (bucket63==9 ? 8u : 64u))==0) : computes % every==0;
    if (!due63) {''')
    edit('        double sums[15]={};','''        double sums[15]={};
        std::map<std::string,std::pair<unsigned,double>> products63;''')
    edit('            sums[bin]+=double(ts[j+2]-ts[j+1])*us;', '''            if (bin==7 || bin==8 || bin==4) {
                auto & p=products63[name.substr(0,name.find(" "))];
                ++p.first;
                p.second+=double(ts[j+2]-ts[j+1])*us;
            }
            sums[bin]+=double(ts[j+2]-ts[j+1])*us;''')
    edit('        if (sample<512 || sample%64==0)\n            fprintf(stderr,"Q4R_GPU62', r'''        if (sample<512 || sample%64==0) {
            fprintf(stderr,"Q4R_GRAPH63R6 graph=%d sample=%u first_rows=%lld experts=%d tick_us=%lld\n",
                    computes,sample,(long long)c.rows,c.expert63,(long long)ggml_time_us());
            for (const auto & p : products63) {
                fprintf(stderr,"Q4R_PRODUCT63R6 graph=%d sample=%u shape=%s count=%u raw_us=%.2f\n",
                        computes,sample,p.first.c_str(),p.second.first,p.second.second);
            }
        }
        if (sample<512 || sample%64==0)
            fprintf(stderr,"Q4R_GPU62''')
    path.write_bytes(s.encode())
    return dict(bytes=len(s.encode()), sha256=hashlib.sha256(s.encode()).hexdigest())
