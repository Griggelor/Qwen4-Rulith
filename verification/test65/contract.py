"""Compile the production filter, graph marking and dispatch, with a stub for HIP BLAS."""
import os,subprocess,tempfile
from pathlib import Path
import vision

code=r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#define GGML_ASSERT(x) assert(x)
enum { PROJECTOR_TYPE_PIXTRAL=2, GGML_OP_MUL_MAT=3, GGML_OP_FLASH_ATTN_EXT=4,
       GGML_PREC_F32=10, GGML_PREC_BF16=15, GGML_TYPE_BF16=30, GGML_TYPE_F32=0,
       GGML_TENSOR_FLAG_OUTPUT=1 };
struct ggml_tensor {
    int op=3, type=0, flags=0;
    int op_params[16]={};
    int ne[2]={6144,3072};
    ggml_tensor * src[2]={};
};
struct clip_model {
    struct { int n_merge=2, n_embd=2048, n_layer=30; } hparams;
    int proj_type=2;
    ggml_tensor *mm_patch_merger_w=nullptr, *mm_2_w=nullptr;
};
using graph=std::vector<ggml_tensor>;
int ggml_graph_n_nodes(graph *g) { return int(g->size()); }
ggml_tensor * ggml_graph_node(graph *g,int i) {return &g->at(i);}
bool ggml_prec_set_src(ggml_tensor*t,int p,int i){t->op_params[2+i]=p;return true;}
bool ggml_prec_set_acc(ggml_tensor*t,int p){t->op_params[0]=p;return true;}
bool ggml_cuda_env_flag(const char*){return false;}
static int submitted=0;
template<int T>
void ggml_cuda_mul_mat_cublas_impl(int,ggml_tensor*,ggml_tensor*,ggml_tensor*) {
    static_assert(T==GGML_TYPE_BF16,"incorrect dispatch"); ++submitted;
}
''' + vision.policy + vision.guard + '''
void mark(graph *gf,const clip_model& model){
    const int n_layer=model.hparams.n_layer;
''' + vision.mark + '''
}
void execute(ggml_tensor * dst){
    int ctx=0,ne00=64,ne01=128,ne11=1,ne12=16;
    auto *src0=dst->src[0],*src1=dst->src[1];
''' + vision.route + '''
}
int main(){
    clip_model m;
    ggml_tensor w,x;
    w.type=30;
    assert(!q4r_pix65(m));
    m.mm_2_w=m.mm_patch_merger_w=&w;
    graph g(275);
    for(auto &t:g){ t.src[0]=&w;t.src[1]=&x;execute(&t); }
    g.back().op=1;
    assert(submitted==0);
    for(int i=0;i<4;i++){
        int &v=i==0?m.proj_type:i==1?m.hparams.n_merge:i==2?m.hparams.n_layer:m.hparams.n_embd;
        ++v; mark(&g,m); --v;
        assert(!q4r_bf65(&g[0]));
    }
    ++w.ne[1];assert(!q4r_pix65(m));--w.ne[1];
    mark(&g,m);
    for(auto &t:g)execute(&t);
    if(!std::strcmp(std::getenv("Q4R_PIXTRAL65"),"0")){assert(submitted==0);return 0;}
    assert(submitted==274);
    for(int i:{0,3,12}){ggml_tensor t=g[0];++t.op_params[i];execute(&t);}
    assert(submitted==274);
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'check.cpp'
    p.write_text(code)
    exe=Path(d)/'check.exe'
    args=['cl','/nologo','/std:c++17','/EHsc',str(p),'/Fe:'+str(exe)] if os.name=='nt' else ['c++','-std=c++17','-Wall','-Werror',str(p),'-o',str(exe)]
    subprocess.run(args,cwd=d,check=True)
    for switch in ('0','1'):
        subprocess.run([exe],env=dict(os.environ,Q4R_PIXTRAL65=switch),check=True)
    print('GRAPH65_CONTRACT_PASS scope=1 unmarked=0 marked=274 veto=0')
