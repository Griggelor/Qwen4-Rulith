"""Install after the pinned R5 graph and R6 backend edits."""
from pathlib import Path
import hashlib

# Only tagged Pixtral products are permitted to take the dedicated route.
# op_params[12] is unused by MUL_MAT at this pin. No tensor-name matching.
policy = r'''
#include <cstdlib>
#include <cstring>
static inline bool q4r_pix65(const clip_model & model) {
    const auto & h = model.hparams;
    const char * on = std::getenv("Q4R_PIXTRAL65");
    if (model.proj_type != PROJECTOR_TYPE_PIXTRAL || !model.mm_patch_merger_w ||
        h.n_merge != 2 || !model.mm_2_w || (on && !std::strcmp(on,"0"))) return false;
    const char * test_shape65 = std::getenv("Q4R_TEST34_SMALL");
    return (h.n_embd==2048 && model.mm_2_w->ne[1]==3072 && h.n_layer==30) ||
           (h.n_embd==32 && model.mm_2_w->ne[1]==128 && h.n_layer==1 && test_shape65 && !std::strcmp(test_shape65,"1"));
}
'''
loader = r'''
        const bool pix65 = q4r_pix65(model);
        if (pix65) {
            // The pinned Flash Attention casts both K and V to IEEE half.
            ctx_clip.flash_attn_type = CLIP_FLASH_ATTN_TYPE_DISABLED;
            int converted=0, native=0, wide=0;
            for (auto * t : tensors_to_load) {
                if (ggml_is_vector(t)) continue;
                auto * w = ggml_get_tensor(ctx_clip.ctx_data.get(), t->name);
                if (t->type == GGML_TYPE_F16) {
                    // Same scalar size and strides. The original GGUF metadata
                    // still describes the bytes on disk for the read below.
                    w->type=GGML_TYPE_BF16;
                    ++converted;
                } else if (t->type == GGML_TYPE_BF16) ++native;
                else if (t->type == GGML_TYPE_F32) ++wide;
                else throw std::runtime_error("Nano BF16 requires floating-point projector matrices");
            }
            std::fprintf(stderr,"Q4R_PROJECTOR65 native_bf16=%d converted_f16=%d source_f32=%d attention=bf16_gemm acc=f32\n",
                         native,converted,wide);
        }
'''
read = r'''if (pix65 && t->type==GGML_TYPE_F16 && cur->type==GGML_TYPE_BF16) {
                        // Bounded scratch, one conversion per load, including the CPU retry.
                        constexpr size_t block=262144;
                        std::vector<ggml_fp16_t> half(block);
                        std::vector<float> wide(block);
                        std::vector<ggml_bf16_t> bf(block);
                        const size_t count=size_t(ggml_nelements(cur));
                        for (size_t i=0;i<count;i+=block) {
                            const size_t n=std::min(block,count-i);
                            if (!fin.read(reinterpret_cast<char *>(half.data()),n*sizeof(half[0])))
                                throw std::runtime_error("incomplete F16 Pixtral matrix");
                            ggml_fp16_to_fp32_row(half.data(),wide.data(),n);
                            ggml_fp32_to_bf16_row(wide.data(),bf.data(),n);
                            ggml_backend_tensor_set(cur,bf.data(),i*sizeof(bf[0]),n*sizeof(bf[0]));
                        }
                    } else '''
patch = r'''    ggml_tensor * inp = nullptr;
    if (q4r_pix65(model)) {
        // Standard conv2d uses F16 im2col for F32 kernels. Flatten patches
        // explicitly, with weights on the left as for the other projections.
        auto * w = model.patch_embeddings_0;
        auto * p = ggml_im2col(ctx0,w,inp_raw,patch_size,patch_size,0,0,1,1,true,GGML_TYPE_F32);
        auto * a = ggml_reshape_2d(ctx0,w,p->ne[0],n_embd);
        auto * b = ggml_reshape_2d(ctx0,p,p->ne[0],n_patches*n_batch);
        inp = ggml_reshape_3d(ctx0,build_mm(a,b),n_embd,n_patches,n_batch);
    } else {
        @ORIGINAL@
    }
'''
mark = r'''    if (q4r_pix65(model)) {
        int count=0;
        for (int i=0;i<ggml_graph_n_nodes(gf);++i) {
            auto * t=ggml_graph_node(gf,i);
            GGML_ASSERT(t->op!=GGML_OP_FLASH_ATTN_EXT);
            if (t->op!=GGML_OP_MUL_MAT) continue;
            GGML_ASSERT(t->src[0]->type==GGML_TYPE_BF16 && t->src[1]->type==GGML_TYPE_F32);
            GGML_ASSERT(ggml_prec_set_acc(t,GGML_PREC_F32));
            GGML_ASSERT(ggml_prec_set_src(t,GGML_PREC_BF16,1));
            t->op_params[12]=0x50697841;
            ++count;
        }
        std::fprintf(stderr,"Q4R_GRAPH65 matrices=%d layers=%d operands=bf16 acc=f32\n",count,int(n_layer));
    }
'''
guard = r'''static bool q4r_bf65(const ggml_tensor * t) {
    return t->op==GGML_OP_MUL_MAT && t->op_params[12]==0x50697841 &&
           t->op_params[0]==GGML_PREC_F32 && t->op_params[3]==GGML_PREC_BF16;
}
'''
route = r'''    if (q4r_bf65(dst)) {
        GGML_ASSERT(src0->type==GGML_TYPE_BF16 && src1->type==GGML_TYPE_F32 && dst->type==GGML_TYPE_F32);
        // BF16 x BF16, HIPBLAS_COMPUTE_32F. Ignore generic BLAS and MMB overrides.
        ggml_cuda_mul_mat_cublas_impl<GGML_TYPE_BF16>(ctx,src0,src1,dst);
        if ((dst->flags & GGML_TENSOR_FLAG_OUTPUT) || (ne12>1 && ggml_cuda_env_flag("Q4R_VISION65_TRACE")))
            fprintf(stderr,"Q4R_HIP65 route=bf16 acc=f32 k=%lld m=%lld rows=%lld heads=%lld final=%d\n",
                    (long long)ne00,(long long)ne01,(long long)ne11,(long long)ne12,
                    int((dst->flags & GGML_TENSOR_FLAG_OUTPUT)!=0));
        return;
    }
'''

def apply(src,overlay,proof,records):
    root=src/'tools/mtmd'
    def edit(path,changes,key):
        s=path.read_text(encoding='utf8')
        for old,new in changes:
            if s.count(old)!=1: raise ValueError('Test65 anchor: '+old[:90])
            s=s.replace(old,new)
        b=s.encode()
        path.write_bytes(b)
        proof['output'][key]=hashlib.sha256(b).hexdigest()
        if path==src/overlay.unit:
            records[key]=dict(bytes=len(b),sha256=proof['output'][key])
    def mt(name,changes): edit(root/name,changes,name)
    a='struct clip_graph_pixtral : clip_graph {'
    mt('models/models.h',[(a,policy+a)])
    old='''    ggml_tensor * inp = ggml_conv_2d(ctx0, model.patch_embeddings_0, inp_raw, patch_size, patch_size, 0, 0, 1, 1);
    inp = ggml_reshape_3d(ctx0, inp, n_patches, n_embd, n_batch);
    inp = ggml_cont(ctx0, ggml_transpose(ctx0, inp));
'''
    data='        // load data\n        {\n            std::vector<uint8_t> read_buf;'
    host='if (ggml_backend_buft_is_host(buft)) {\n                        // for the CPU and Metal'
    qk='        ggml_tensor * kq = ggml_mul_mat(ctx0, k, q);'
    mt('clip.cpp',[(data,loader+data),(host,read+host),
       (old,patch.replace('@ORIGINAL@',old.strip().replace('ggml_tensor * inp','inp').replace('\n','\n    '))),
       (qk,'''        if (q4r_pix65(model)) {
            k = ggml_cast(ctx0,ggml_cont(ctx0,k),GGML_TYPE_BF16);
            v = ggml_cast(ctx0,v,GGML_TYPE_BF16);
            q = ggml_cont(ctx0,q);
        }
'''+qk)])
    a='    bool down = w == model.mm_2_w;'
    mt('models/pixtral.cpp',[(a,'''    if (q4r_pix65(model)) {
        auto * lhs = w->type==GGML_TYPE_BF16 ? w : ggml_cast(ctx0,w,GGML_TYPE_BF16);
        auto * result = ggml_mul_mat(ctx0,lhs,x);
        if (last) { ggml_set_output(x); ggml_set_output(result); }
        return result;
    }
'''+a),('    return gf;',mark+'    return gf;'),('#include <cstdlib>','#include <cstdio>\n#include <cstdlib>')])
    a='static bool q4r_down63r6('
    b='    if (q4r_down63r6(dst)) {'
    c='    if (q4r_down63r6(cgraph->nodes[i])) return 0;'
    edit(src/overlay.unit,[(a,guard+a),(b,route+b),(c,'    if (q4r_bf65(cgraph->nodes[i])) return 0;\n'+c)],overlay.unit)
