"""Compile the production placement and budget methods against synthetic device records on Linux."""
from pathlib import Path
import subprocess, sys, tempfile
src=Path(sys.argv[1]).resolve()
srv=src/'tools/server'
server=(srv/'server-context.cpp').read_text(encoding='utf-8')
ctx=(src/'src/llama-context.cpp').read_text(encoding='utf-8')

def extract(text, start, end):
    if text.count(start)!=1: raise ValueError('unexpected source '+start)
    pos=text.index(start)
    return text[pos:text.index(end,pos)]

model_check=extract(ctx,'extern "C" LLAMA_API bool llama_q4r_weights59(', '\n#endif')
methods=extract(server,'    q4r_memory59::Monitor monitor59;', '\n#endif')
code=r'''
#include "memory59.h"
#include <cassert>
#include <cstdio>
#include <vector>
#include <string>
#include <utility>
#define LLAMA_API
#define SRV_INF std::printf
enum { CPU, GGML_BACKEND_DEVICE_TYPE_GPU, GGML_BACKEND_DEVICE_TYPE_IGPU, LLAMA_SPLIT_MODE_LAYER };
struct Dev { const char * reg; int type; };
using ggml_backend_dev_t=Dev *;
Dev a{"ROCm",GGML_BACKEND_DEVICE_TYPE_IGPU}, b{"ROCm",GGML_BACKEND_DEVICE_TYPE_GPU}, cpu{"CPU",CPU};
std::vector<Dev *> devices{&cpu,&a};
size_t ggml_backend_dev_count() { return devices.size(); }
Dev * ggml_backend_dev_get(size_t n) { return devices.at(n); }
int ggml_backend_dev_type(Dev * d) { return d->type; }
Dev * ggml_backend_dev_backend_reg(Dev * d) { return d; }
const char * ggml_backend_reg_name(Dev * d) { return d->reg; }
const char * ggml_backend_dev_description(Dev * d) { return d->reg; }
struct Buffer { Dev * dev; bool host; };
struct Tensor { Buffer * buffer; };
struct llama_model {
    struct { unsigned n_layer_all=1; } hparams;
    Dev * output=&a, * layer=&a, * device=&a;
    Tensor * tok_embd=nullptr;
    std::vector<std::pair<std::string,Tensor *>> tensors_by_name;
    Dev * dev_output() const { return output; }
    Dev * dev_layer(unsigned) const { return layer; }
};
int llama_model_n_devices(const llama_model *) { return 1; }
Dev * llama_model_get_device(const llama_model * m,int) { return m->device; }
Buffer * ggml_backend_buffer_get_type(Buffer * b) { return b; }
bool ggml_backend_buft_is_host(Buffer * b) { return b->host; }
Dev * ggml_backend_buft_get_device(Buffer * b) { return b->dev; }
struct llama_memory_breakdown_data { uint64_t model,context,compute; };
struct llama_context {
    llama_model m;
    std::vector<std::pair<Buffer *,llama_memory_breakdown_data>> records;
};
const llama_model * llama_get_model(const llama_context * c) { return &c->m; }
const auto & llama_get_memory_breakdown(const llama_context * c) { return c->records; }
struct llama_model_tensor_buft_override { const char * pattern; };
struct Draft {
    int n_gpu_layers=-1;
    std::vector<Dev *> devices;
    std::vector<llama_model_tensor_buft_override> tensor_buft_overrides;
};
struct Params {
    struct { Draft draft; } speculative;
    std::vector<Dev *> devices;
    bool no_kv_offload=false, no_op_offload=false;
    int split_mode=LLAMA_SPLIT_MODE_LAYER;
};
namespace q4r_memory59 {
struct Monitor {
    Local sample{};
    void open(const char *) {}
    void reset() { sample={}; }
    Local read() { return sample; }
};
}
''' +model_check+ r'''
struct Server {
    Params params_base;
    const llama_model * model_tgt=nullptr;
''' +methods+r'''
};
int main(){
    using namespace q4r_memory59;
    Server s;
    llama_context ctx;
    s.model_tgt=&ctx.m;
    auto & p=s.params_base;
    auto & d=p.speculative.draft;
    devices.push_back(&b);
    assert(!s.full59());
    devices.pop_back();
    d.devices={&b,nullptr}; assert(!s.full59());
    d.devices={&a,nullptr};
    p.no_kv_offload=true; assert(!s.full59()); p.no_kv_offload=false;
    d.n_gpu_layers=49; assert(!s.full59()); d.n_gpu_layers=-1;
    d.tensor_buft_overrides={{"custom"}}; assert(!s.full59());
    d.tensor_buft_overrides={{nullptr}};
    a.reg="other"; assert(!s.full59()); a.reg="ROCm";
    assert(s.full59() && s.gpu59==&a);
    Buffer input{&cpu,true}, local{&a,false}, other{&b,false}, pinned{&a,true};
    Tensor emb{&input}, weight{&local};
    ctx.m.tok_embd=&emb;
    ctx.m.tensors_by_name={{"emb",&emb},{"weight",&weight}};
    ctx.records={{&local,{100,100,100}}, {&input,{10,0,20}}};
    auto ok=[&](){return s.placement59("mtp",&ctx);};
    assert(ok());
    ctx.records[1].second.context=1; assert(!ok()); ctx.records[1].second.context=0;
    ctx.m.output=&b; assert(!ok()); ctx.m.output=&a;
    ctx.m.layer=&cpu; assert(!ok()); ctx.m.layer=&a;
    weight.buffer=&input; assert(!ok());
    weight.buffer=&pinned; assert(!ok());
    weight.buffer=&other; assert(!ok());
    weight.buffer=nullptr; assert(!ok()); weight.buffer=&local;
    ctx.m.device=&b; assert(!ok()); ctx.m.device=&a;
    ctx.m.tensors_by_name.erase(ctx.m.tensors_by_name.begin());
    ctx.m.tok_embd=nullptr;
    ctx.records[1].second.model=0;
    assert(s.placement59("dflash2",&ctx));
    q4r_memory58::Input now{};
    now.host={3*GiB,32*GiB}; now.device={17*GiB,96*GiB};
    s.need59=11365ull<<20; s.input59=GiB;
    s.monitor59.sample={96*GiB,79*GiB,true};
    assert(s.check59("pre",now,false,true).ok && s.local59);
    now.host.free_bytes=2*GiB; now.device.free_bytes=3*GiB;
    assert(s.check59("pair",now,true,true).ok);
    s.monitor59.sample={};
    const auto lost=s.check59("end",now,true,true);
    assert(!lost.ok && !std::strcmp(lost.reason,"local_lost"));
    s.reset59();
    assert(!s.gpu59 && !s.need59 && !s.input59 && !s.local59);
    std::puts("PASS production methods with mock devices, mixed weights, KV spill, input, lost budget and reset");
}
'''
with tempfile.TemporaryDirectory() as name:
    path=Path(name)
    (path/'test.cpp').write_text(code,encoding='utf-8')
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-fsanitize=undefined',
                    '-fno-sanitize-recover=all','-I'+str(srv),path/'test.cpp','-o',path/'test'],check=True)
    subprocess.run([path/'test'],check=True)
