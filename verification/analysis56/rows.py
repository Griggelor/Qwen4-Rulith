"""Execute the staged accepted-row queue, overwriting target buffers between cycles."""
from pathlib import Path
import tempfile, subprocess, sys
source=(Path(sys.argv[1])/'common/speculative.cpp').read_text()
methods=source[source.index('bool common_speculative_pair_driver_result::defer56_aligned'):
               source.index('bool common_speculative_pair_driver_result::configure_cold_ring_prefill')]
unit=r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <memory>
#include <vector>
#include <cstdio>
using llama_pos=int;
constexpr int LLAMA_PROCESS_TYPE_DECODE=3;
int64_t ggml_time_us() { static int64_t t=10; return t+=10; }
struct context {
    int pos=-1, ub=3, fail=-1;
    float src[5][8*7]={};
    std::vector<float> rows;
};
int q4r_pair_pos_max(context *c) {return c->pos;}
int llama_n_batch(context *) {return 64;}
int llama_n_ubatch(context *c) {return c->ub;}
void llama_synchronize(context*) {}
const float *llama_get_embeddings_layer_inp(context *c,uint32_t k) {
    return int(k)==c->fail?nullptr:c->src[k];
}
struct common_speculative_impl_draft_dflash {
    uint32_t target_layer_ids_n=5, n_embd_tgt=7, n_embd_enc=35;
    int target_layer_ids[5]={2,0,4,1,3};
};
struct holder {
    std::vector<std::unique_ptr<common_speculative_impl_draft_dflash>> impls;
    holder(){impls.emplace_back(new common_speculative_impl_draft_dflash);}
};
struct feature {float *data;size_t rows,width;};
struct common_batch {
    context *c;
    int count=0;
    common_batch(context *c):c(c){}
    void add_embd(feature a,const llama_pos *p,int seq,bool out) {
        assert(a.rows==1 && a.width==35 && seq==0 && !out);
        assert(p[0]==c->pos+count+1 && p[1]==p[0] && p[2]==p[0] && p[3]==0);
        ++count;
        c->rows.insert(c->rows.end(),a.data,a.data+a.width);
    }
    common_batch &get(){return *this;}
};
int llama_process(context *c,int op,common_batch &b) {
    assert(op==LLAMA_PROCESS_TYPE_DECODE && b.count>0 && b.count<=c->ub);
    if(c->fail==c->pos+1) return -1;
    c->pos+=b.count; return 0;
}
struct common_speculative_pair_driver_result {
    context tgt,df,*ctx_tgt_=&tgt;
    holder owner,*dflash_=&owner;
    int checkpoint_next_pos_=0,defer56_first_=-1;
    std::vector<float> defer56_features_;
    bool defer56_enabled_=true;
    struct {size_t captured_rows=0,flushed_rows=0,flushes=0,flush_us=0,pending_rows=0,peak_rows=0;} defer56_stats_;
    context *dflash_context() const {return const_cast<context*>(&df);}
    bool defer56_aligned(int) const;
    bool defer56_flush();
    bool defer56_capture(size_t);
};
''' + methods + r'''
int main(){
    for (int ub: {1,3,7,32,64}) {
        common_speculative_pair_driver_result p;
        p.df.ub=ub;
        std::vector<float> expected;
        for(int step=0;step<1000;step++) {
            const int count=(step*7)%8+1;
            for(int k=0;k<5;k++) for(int i=0;i<56;i++) p.tgt.src[k][i]=step*1000+k*100+i;
            for(int i=0;i<count;i++) for(int k:{2,0,4,1,3}) for(int d=0;d<7;d++)
                expected.push_back(step*1000+k*100+7*i+d);
            assert(p.defer56_capture(count));
            p.checkpoint_next_pos_+=count;
            std::memset(p.tgt.src,0,sizeof(p.tgt.src));
            assert(p.defer56_aligned(p.checkpoint_next_pos_));
            if(step%43==0) assert(p.defer56_flush());
            assert(p.defer56_stats_.peak_rows<=32);
        }
        assert(p.defer56_flush() && p.df.rows==expected && p.defer56_features_.empty());
        assert(p.defer56_stats_.captured_rows==4500 && p.defer56_stats_.flushed_rows==4500);
        assert(p.defer56_stats_.peak_rows==32 && p.defer56_stats_.flush_us==p.defer56_stats_.flushes*10);
    }
    common_speculative_pair_driver_result a,b,c;
    assert(!a.defer56_capture(0) && !a.defer56_capture(9));
    a.tgt.fail=4; assert(!a.defer56_capture(2));
    b.df.fail=3; assert(b.defer56_capture(8) && !b.defer56_flush());
    assert(!b.defer56_aligned(8));
    c.df.ub=0; assert(c.defer56_capture(1) && !c.defer56_flush());
    std::puts("PASS 22500 exact deferred rows, reordered layers, split flushes, overwritten buffers, missing rows and failed decode");
}
'''
with tempfile.TemporaryDirectory() as d:
    unit_path=Path(d)/'rows.cpp'
    unit_path.write_text(unit)
    out=Path(d)/'rows'
    subprocess.run(['g++','-std=c++17','-O1','-fsanitize=undefined','-fno-sanitize-recover=all',unit_path,'-o',out],check=True)
    subprocess.run([out],check=True)
