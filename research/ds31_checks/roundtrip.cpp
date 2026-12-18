// Host memory stands in for device storage. Test the actual staging and hit
// functions with non-packed IDs, fragmented sources and corrupted readback.
// No HIP or SSD timing is inferred from this fixture.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <cstdio>
#include <unordered_map>
#include <vector>
#define GGML_ASSERT assert
#define GGML_ABORT(x) std::abort()
#define LLAMA_LOG_INFO std::printf
#include "lru.inc"
#include "../test31_ds/seed.inc"
constexpr int GGML_TYPE_I32=1;
using ggml_backend_t=int;
struct ggml_tensor {
    int type=0;
    int64_t ne[4]={8,4,384,1};
    size_t nb[4]={1,8,32,12288};
    uint8_t * buffer=nullptr;
};
struct Context {
    ggml_tensor views[2];
    int i=0;
    Context * get(){return this;}
};
static void ggml_reset(Context * c){c->i=0;}
static bool ggml_is_contiguous(ggml_tensor * t){return t->nb[2]==32;}
static size_t ggml_nbytes(const ggml_tensor * v){return v->ne[2]*v->nb[2];}
static ggml_tensor * ggml_view_3d(Context * c,ggml_tensor * src,int64_t,int64_t,int64_t n,size_t,size_t,size_t off){
    assert(c->i<2 && off+n*src->nb[2]<=ggml_nbytes(src));
    auto & v=c->views[c->i++];
    v=*src;
    v.buffer+=off;
    v.ne[2]=n;
    return &v;
}
static void ggml_backend_view_init(ggml_tensor *){}
static void ggml_backend_synchronize(int){}
static void ggml_backend_tensor_copy_async(int,int,ggml_tensor * a,ggml_tensor * b){
    assert(ggml_nbytes(a)==ggml_nbytes(b));
    std::memcpy(b->buffer,a->buffer,ggml_nbytes(a));
}
static bool fault=false;
static void ggml_backend_tensor_get(ggml_tensor * v,uint8_t * data,size_t off,size_t size){
    assert(off+size<=ggml_nbytes(v));
    std::memcpy(data,v->buffer+off,size);
    if(fault){data[0]^=1;fault=false;}
}
struct mock {
    struct binding { int il,ip; };
    struct group {
        bool host=true;
        int id=0,n_slots=160;
        std::vector<int> layers{0};
        std::vector<ggml_tensor *> banks;
        std::vector<std::array<int,2>> scale_rows{{0,0}};
        moe_cache_lru lru;
        struct {bool dev_newer=false,host_newer=false;} dev;
    } groups[1];
    struct {int ig=0;std::vector<ggml_tensor *> experts;} layers[1];
    struct {int backend=1;} devices[1];
    struct {bool ok=true;} io,*reader=&io;
    struct {size_t hits=0,bytes=0;} stats_copy;
    Context ctx_views;
    int n_zero=0;
    bool trace=false,borrowed=false;
    bool is_borrowed(int) const {return borrowed;}
    std::unordered_map<const ggml_tensor *,binding> bindings;
#include "../test31_ds/warm.inc"
#include "hit.inc"
};
int main(){
    for(int rows:{63,128,2048,8192}) for(int mode=0;mode<7;++mode) {
        mock m;
        m.enabled31=true;
        auto & g=m.groups[0];
        g.lru.init(1,384,g.n_slots);
        std::vector<int32_t> slots(384,g.n_slots);
        g.lru.slot_map[0]=slots.data();
        ggml_tensor bank[3],source[3],tmp[3],idx;
        idx.type=GGML_TYPE_I32;
        idx.ne[0]=6;idx.ne[1]=rows;idx.ne[2]=1;
        idx.nb[0]=4;idx.nb[1]=48;
        std::vector<int32_t> ids(rows*12,-1);
        std::vector<bool> used(384);
        for(int t=0;t<rows;t++)for(int j=0;j<6;j++){
            const int e=(t*17+j*31)%384;
            ids[t*12+j]=e;
            used[e]=true;
        }
        std::vector<uint8_t> bytes[3],cache[3],output[3];
        for(int ip=0;ip<3;ip++) {
            bytes[ip].resize(384*32);cache[ip].resize(g.n_slots*32);output[ip].resize(384*32);
            for(size_t i=0;i<bytes[ip].size();i++) bytes[ip][i]=uint8_t(i*13+i/32+ip*41);
            bank[ip].ne[2]=g.n_slots;
            bank[ip].buffer=cache[ip].data();
            source[ip].buffer=bytes[ip].data();
            tmp[ip].buffer=output[ip].data();
            m.bindings[&source[ip]]={0,ip};
            m.layers[0].experts.push_back(&source[ip]);
            g.banks.push_back(&bank[ip]);
        }
        if(mode==1) g.scale_rows[0][1]=1;
        if(mode==2) g.dev.dev_newer=true;
        if(mode==3) m.borrowed=true;
        if(mode==4) ids[0]=-1;
        if(mode==5) m.n_zero=1;
        fault=mode==6;
        for(int ip:{1,0,2}){
            m.warm31(1,&source[ip],&source[ip],&idx,ids);
            if(ip!=2)assert(!g.lru.n_filled);
        }
        if(rows<64 || mode) {
            assert(!g.lru.n_filled && !g.dev.host_newer);
            if(mode==6 && rows>=64)assert(!m.enabled31);
            continue;
        }
        assert(g.dev.host_newer && m.checked31==7 && m.seeded31==150);
        for(int ip=0;ip<3;ip++){
            for(int e=0;e<384;){
                if(!used[e]) {++e;continue;}
                int n=int(m.copy_experts(1,&source[ip],&tmp[ip],e,383));
                if(!n){std::memcpy(output[ip].data()+32*e,bytes[ip].data()+32*e,32);n=1;}
                assert(!std::memcmp(output[ip].data()+32*e,bytes[ip].data()+32*e,32*n));
                e+=n;
            }
        }
        assert(m.stats_copy.hits==450 && m.stats_copy.bytes==450*32);
        std::printf("PASS rows=%d slots=%zu projection hits=%zu\n",rows,m.seeded31,m.stats_copy.hits);
    }
}
