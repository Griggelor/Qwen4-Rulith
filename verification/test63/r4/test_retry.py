"""Compile the production R4 gate with a deterministic fake projector backend.
No fault injection in the packaged binary. See vision_http.py for real mtmd tests.
"""
from pathlib import Path
import tempfile, os, subprocess as sp
here=Path(__file__).resolve().parent
health=(here.parent/'r3/health63r3.h').read_text(encoding='utf-8')
guard=health[health.index('static inline uint32_t q4r_magnitude'):health.index('static inline bool q4r_hidden')]
src=r"""
#include <cassert>
#include <memory>
#include <vector>
#include <cstring>
#include <cstdint>
#include <cstdlib>
#include <string>
enum { GGML_OP_IM2COL, GGML_OP_FLASH_ATTN_EXT, GGML_TYPE_F16, GGML_TYPE_F32, LLAMA_FLASH_ATTN_TYPE_DISABLED };
struct ggml_tensor { int op,type; int64_t n; void *data; };
bool ggml_is_contiguous(ggml_tensor *) { return true; }
int64_t ggml_nelements(ggml_tensor * t) { return t->n; }
void ggml_backend_tensor_get(ggml_tensor * t,void * p,size_t start,size_t n) {
    std::memcpy(p,static_cast<unsigned char *>(t->data)+start,n);
}
struct llama_model {};
struct mtmd_context_params {
    bool use_gpu=true, warmup=true;
    int flash_attn_type=123;
    void *device=nullptr, *progress_callback=nullptr, *progress_callback_user_data=nullptr;
    void *cb_eval=nullptr,*cb_eval_user_data=nullptr;
};
struct mtmd_context { int count=0; ~mtmd_context(){ assert(count==0); } };
struct mtmd_input_chunk { size_t n; int id; };
struct mtmd_batch {
    std::vector<const mtmd_input_chunk*> items;
    std::vector<std::vector<float>> values;
    mtmd_context * owner=nullptr;
    ~mtmd_batch() { if (owner) --owner->count; }
};
namespace mtmd {
    using context_ptr=std::unique_ptr<mtmd_context>;
    using batch_ptr=std::unique_ptr<mtmd_batch>;
}
static int loads=0, encodes=0, mode=0;
int64_t ggml_time_us() { return 0; }
int llama_model_n_embd_inp(const llama_model *) { return 32; }
size_t mtmd_input_chunk_get_n_tokens(const mtmd_input_chunk * c){return c->n;}
mtmd_context * mtmd_init_from_file(const char * path,const llama_model *,mtmd_context_params p){
    ++loads;
    assert(!p.use_gpu && !p.device && !p.warmup && !p.cb_eval && !p.progress_callback);
    assert(p.flash_attn_type==LLAMA_FLASH_ATTN_TYPE_DISABLED && !std::strcmp(path,"same.gguf"));
    return mode==1 ? nullptr : new mtmd_context;
}
mtmd_batch * mtmd_batch_init(mtmd_context * owner){
    auto * b=new mtmd_batch;
    b->owner=owner;
    if (owner) ++owner->count;
    return b;
}
int mtmd_batch_add_chunk(mtmd_batch * b,const mtmd_input_chunk * c){
    if (mode==2 && b->owner && c->id==2) return 1;
    b->items.push_back(c); return 0;
}
static void corrupt(float * p){ uint32_t v=0x7fc00001; std::memcpy(p,&v,4); }
int mtmd_batch_encode(mtmd_batch * b){
    if (b->owner) ++encodes;
    for (auto * item:b->items) b->values.emplace_back(item->n*32,float(item->id+(b->owner?10:0)));
    if (mode==4 && b->owner) corrupt(&b->values.back().back());
    return (mode==3 && b->owner) ? 1 : 0;
}
float * mtmd_batch_get_output_embd(mtmd_batch * b,const mtmd_input_chunk * c) {
    for (size_t i=0;i<b->items.size();++i) if(b->items[i]==c) return b->values.at(i).data();
    return nullptr;
}
@HEALTH@
#include "vision63r4.h"
void env(const char * name,const char * value) {
#ifdef _WIN32
    _putenv_s(name,value);
#else
    setenv(name,value,1);
#endif
}
int main(){
    using namespace q4r_vision63r4;
    mtmd_input_chunk a{857,1},b{509,2};
    const std::vector<input> items={{&a,41545},{&b,51000}};
    llama_model model;
    for (mode=0;mode<10;++mode) {
        state s;
        s.path="same.gguf";
        s.params.use_gpu=mode!=6;
        env("Q4R_VISION_AB63R4",mode==7?"1":"0");
        env("Q4R_VISION_RETRY63R4",mode==8?"0":"1");
        mtmd::batch_ptr batch(mtmd_batch_init(nullptr));
        loads=encodes=0;
        for(auto item:items) assert(!mtmd_batch_add_chunk(batch.get(),item.chunk));
        assert(!mtmd_batch_encode(batch.get()));
        if (mode<5 || mode==6 || mode==8) corrupt(&batch->values[1][32*3+13]);
        const bool ok=resolve(s,&model,batch,items,mode==9 ? 1:0);
        const bool recovered=mode==0 || mode==9;
        assert(ok==(recovered || mode==5 || mode==7));
        assert(loads==(mode==5 || mode==6 || mode==8 ? 0:1));
        assert(encodes<=1 && s.sticky==recovered);
        if (!ok) assert(!batch);
        if (ok) {
            assert(batch->items.size()==2 && batch->items[0]==&a && batch->items[1]==&b);
            assert(batch->values[0][0]==(recovered?11:1));
            assert(batch->values[1][32*3+13]==(recovered?12:2));
        }
        if (recovered) {
            const int prior=encodes;
            corrupt(&batch->values[0].back());
            assert(!resolve(s,&model,batch,items,0) && !batch && encodes==prior);
        }
        batch.reset(); s.finish();
        assert(!s.cpu && !s.sticky);
    }
    uint16_t halfs[]={0x3c00,0x7c00};
    ggml_tensor t{GGML_OP_IM2COL,GGML_TYPE_F16,2,halfs};
    assert(probe(&t,true,nullptr) && probe(&t,false,nullptr));
    std::vector<float> z(8200,1.0f);
    corrupt(&z.back());
    t={GGML_OP_FLASH_ATTN_EXT,GGML_TYPE_F32,8200,z.data()};
    assert(probe(&t,false,nullptr));
}
"""
with tempfile.TemporaryDirectory() as d:
    cpp=Path(d)/'retry.cpp'
    exe=cpp.with_suffix('.exe')
    cpp.write_text(src.replace('@HEALTH@',guard),encoding='utf8')
    args=['cl','/nologo','/O2','/fp:fast','/EHsc','/std:c++17','/I'+str(here),str(cpp),'/Fe:'+str(exe)] if os.name=='nt' else ['c++','-O3','-ffast-math','-std=c++17','-I'+str(here),str(cpp),'-o',str(exe)]
    sp.run(args,cwd=d,check=True)
    log=sp.run([exe],cwd=d,check=True,text=True,stderr=sp.PIPE).stderr
    for marker in ('first_bad_row=3 col=13 nan=1 inf=0','first_bad=1\n','first_bad=8199\n','stage=compare values=','retry chunks=2 ok=1 sticky=1'):
        assert marker in log,marker
    print('R4_RETRY_PASS 10 cases, two blocks, load/add/encode/finiteness, veto, comparison and operator probes')
