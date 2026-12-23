"""Pin and extend the Pixtral graph only. Keep the R4 host and original HIP DLLs."""
from pathlib import Path
import hashlib

pins={
    'clip.cpp':'6e76cdb6c515dcce6ffbf61ffd4959a0206e654c6dff7ca45c0f63807d580e02',
    'models/models.h':'ec2ff81e6e306dbded3db4fb7fc41fa037c5784343c25e400b909fc382ffa5df',
    'models/pixtral.cpp':'cae02d2f2edf0a625afac954ff1aabcba3ad66488a0728c90dced8584a3666eb',
}

# ggml-org/llama.cpp e1c548b6be9366e4186d13419877fcdf4cf3e9aa
# requests BF16 accumulation for Pixtral. The pinned CPU kernel also packs
# activations to the weight type, regardless of accumulation preference.
policy=r'''#include <cstdlib>
#include <cstring>

bool clip_graph_pixtral::wide63() const {
    if (proj_type != PROJECTOR_TYPE_PIXTRAL || !model.mm_patch_merger_w || hparams.n_merge != 2) return false;
    const char * test = std::getenv("Q4R_TEST34_SMALL");
    return (n_embd == 2048 && n_mmproj_embd == 3072 && n_layer == 30) ||
           (n_embd == 32 && n_mmproj_embd == 128 && n_layer == 1 && test && !std::strcmp(test,"1"));
}

ggml_tensor * clip_graph_pixtral::build_mm(ggml_tensor * w, ggml_tensor * x) const {
    if (!wide63()) return clip_graph::build_mm(w,x);
    const bool last = !model.layers.empty() && w == model.layers.back().ff_down_w;
    bool down = w == model.mm_2_w;
    for (const auto & layer : model.layers) {
        if (w == layer.ff_down_w) { down = true; break; }
    }
    // Preserve the activation range across the F16 weight boundary on CPU
    // and HIP. Only the current matrix is widened. The GGUF stays untouched.
    auto * lhs = down && w->type == GGML_TYPE_F16 ? ggml_cast(ctx0,w,GGML_TYPE_F32) : w;
    auto * result = ggml_mul_mat(ctx0,lhs,x);
    ggml_prec_set_acc(result,down ? GGML_PREC_F32 : GGML_PREC_BF16);
    if (last) {
        // Retain these two buffers for a post-compute range audit. Avoid
        // per-layer synchronization and never emit image or tensor contents.
        ggml_set_output(x);
        ggml_set_output(result);
    }
    return result;
}

'''

diagnostic=r'''    if (ctx->proj_type()==PROJECTOR_TYPE_PIXTRAL && !model.layers.empty()) {
        const int il = int(model.layers.size())-1;
        const auto suffix = std::string("-")+std::to_string(il);
        auto * down = ggml_graph_get_tensor(gf,("ffn_out"+suffix).c_str());
        if (down && down->op==GGML_OP_MUL_MAT && (down->flags & GGML_TENSOR_FLAG_OUTPUT)) {
            const auto * w = model.layers.back().ff_down_w;
            std::fprintf(stderr,"Q4R_PIXTRAL63R5 stage=graph backend=%s grid_x=%d grid_y=%d layers=%d weight=%d lhs=%d rhs=%d\n",
                ggml_backend_name(ctx->backend),pos_w/2,pos_h/2,il+1,w ? int(w->type) : -1,
                int(down->src[0]->type),int(down->src[1]->type));
            auto audit = [&](const char * name, const ggml_tensor * t) {
                if (!t || !(t->flags & GGML_TENSOR_FLAG_OUTPUT) || t->type!=GGML_TYPE_F32 || !ggml_is_contiguous(t)) {
                    std::fprintf(stderr,"Q4R_PIXTRAL63R5 stage=%s checked=0\n",name);
                    return;
                }
                std::vector<uint32_t> buf(262144);
                const size_t count = size_t(ggml_nelements(t));
                size_t above=0,overflow=0,invalid=0;
                long long first=-1;
                uint32_t peak=0;
                for (size_t start=0; start<count; start+=buf.size()) {
                    const auto n=std::min(count-start,buf.size());
                    ggml_backend_tensor_get(t,buf.data(),start*4,n*4);
                    for (size_t i=0; i<n; ++i) {
                        const uint32_t bits=buf[i]&0x7fffffffu;
                        if (bits>=0x7f800000u) { ++invalid; continue; }
                        peak=std::max(peak,bits);
                        above+=bits>0x477fe000u; // 65504
                        if (bits>=0x477ff000u) { // 65520 rounds to Inf in IEEE half
                            ++overflow;
                            if (first<0) first=static_cast<long long>((start+i)/size_t(t->ne[0]));
                        }
                    }
                }
                float max_abs=0;
                std::memcpy(&max_abs,&peak,4);
                std::fprintf(stderr,"Q4R_PIXTRAL63R5 stage=%s checked=1 elements=%zu max_abs=%.9g above_f16=%zu overflow_f16=%zu nonfinite=%zu first_patch=%lld\n",
                    name,count,double(max_abs),above,overflow,invalid,first);
            };
            audit("down_in",down->src[1]);
            audit("down_out",down);
        }
    }

'''

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def apply(src):
    root=src/'tools/mtmd'
    def patch(name, edits):
        p=root/name
        if sha(p)!=pins[name]: raise ValueError('input drift: '+name)
        s=p.read_text(encoding='utf-8')
        for old,new in edits:
            if s.count(old)!=1: raise ValueError('anchor: '+old[:60])
            s=s.replace(old,new)
        p.write_bytes(s.encode())
    anchor='struct clip_graph_pixtral : clip_graph {'
    patch('models/models.h',[(anchor,anchor+'''
    bool wide63() const;
    ggml_tensor * build_mm(ggml_tensor * w, ggml_tensor * x) const override;''')])
    anchor='ggml_cgraph * clip_graph_pixtral::build() {'
    patch('models/pixtral.cpp',[(anchor,policy+anchor),(
'''        ggml_tensor * tok = ggml_new_tensor_3d(ctx0, tmp->type, n_embd_text, 1, p_y);
        tok = ggml_scale(ctx0, tok, 0.0); // clear the tensor
        tok = ggml_add(ctx0, tok, model.token_embd_img_break);''',
'''        // A zero scale reads the leaf; stale NaNs survive multiplication by zero.
        ggml_tensor * separator = model.token_embd_img_break;
        if (separator->type != tmp->type) separator = ggml_cast(ctx0,separator,tmp->type);
        ggml_tensor * tok = ggml_repeat_4d(ctx0,separator,n_embd_text,1,p_y,1);''')])
    anchor='    // the last node is the embedding tensor, code2wav has no out_embd'
    patch('clip.cpp',[(anchor,diagnostic+anchor)])
    return {k:sha(root/k) for k in pins}
