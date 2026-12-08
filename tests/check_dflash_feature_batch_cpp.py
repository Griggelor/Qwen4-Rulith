"""Exercise the exact new staging API against a fake context."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
spec=json.loads((root/"instrumentation/dflash_context.json").read_bytes())
src="\n".join(e["after"] for e in spec["edits"])
fn=re.search(r"void llama_get_embeddings_layer_inp_batch\([^\n]+\n.*?\n\}",src,re.S).group(0)
model_spec=json.loads((root/"instrumentation/qsa_model.json").read_bytes())
model_src="\n".join(e["after"] for e in model_spec["edits"])
ring=re.search(r"int32_t llama_model_q4r_dflash_ring_window\(.*?\n\}",model_src,re.S).group(0)
harness="""#include <cassert>
#include <cstdint>
#include <cstdio>
#define GGML_ASSERT assert
enum {LLM_ARCH_DFLASH,LLM_ARCH_OTHER,LLAMA_SWA_TYPE_STANDARD,LLAMA_SWA_TYPE_NONE};
struct llama_model {
    int arch=LLM_ARCH_DFLASH;
    struct {
        uint32_t n_layer_all=5,n_swa=2048;
        int swa_type=LLAMA_SWA_TYPE_STANDARD,dsv4_hc_mult=0,dflash_block_size=8,dflash_selector_top_k=16;
        int dflash_conv_kernel_size=2,dflash_conv_group_size=16,lilicorr_hidden_size=0;
        bool swa[5]={true,true,true,true,true};
        uint32_t n_layer()const{return n_layer_all;}
        bool is_swa(uint32_t i)const{return swa[i];}
    } hparams;
};
struct llama_context {
    int syncs=0, reads=0;
    float data[40]={};
    void synchronize(){++syncs;}
    const float *get_embeddings_layer_inp(uint32_t lid){assert(lid<40);++reads;return &data[lid];}
};
"""+fn+"\n"+ring+"""
int main(){
    llama_model model;assert(llama_model_q4r_dflash_ring_window(&model)==2048);
    assert(llama_model_q4r_dflash_ring_window(nullptr)==0);
    for(int f=0;f<14;++f){
        llama_model m;
        if(f<5)m.hparams.swa[f]=false;
        if(f==5)m.arch=LLM_ARCH_OTHER;
        if(f==6)m.hparams.n_layer_all=4;
        if(f==7)m.hparams.n_swa=4096;
        if(f==8)m.hparams.swa_type=LLAMA_SWA_TYPE_NONE;
        if(f==9)m.hparams.dsv4_hc_mult=1;
        if(f==10)m.hparams.dflash_block_size=16;
        if(f==11)m.hparams.dflash_selector_top_k=0;
        if(f==12)m.hparams.dflash_conv_kernel_size=3;
        if(f==13)m.hparams.lilicorr_hidden_size=1;
        assert(llama_model_q4r_dflash_ring_window(&m)==0);
    }
    llama_context ctx;
    int32_t lids[]={20,24,28,32,36};
    const float *rows[5]={};
    llama_get_embeddings_layer_inp_batch(&ctx,lids,5,rows);
    assert(ctx.syncs==1 && ctx.reads==5);
    for(int i=0;i<5;++i)assert(rows[i]==&ctx.data[lids[i]]);
    puts("DFlash2 feature view API: one sync, five exact layer views (test double)");
}
"""
with tempfile.TemporaryDirectory() as t:
    s,exe=Path(t)/"test.cpp",Path(t)/"test"
    s.write_text(harness)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror",str(s),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
