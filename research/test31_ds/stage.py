"""Reproduce the DS31-only delta on the pinned Test27.2 llama.cpp tree."""
from pathlib import Path
import hashlib, json, sys

base=Path(__file__).parent
root=Path(sys.argv[1])
def sha(b): return hashlib.sha256(b).hexdigest()
def one(s,a,b):
    if s.count(a)!=1: raise ValueError("anchor "+a)
    return s.replace(a,b)
def read(p,h):
    raw=(root/p).read_bytes()
    if sha(raw)!=h:raise ValueError("base mismatch "+p)
    return raw.decode()
def inc(f): return (base/f).read_text(encoding="utf-8").rstrip()
cpp="src/llama-moe-cache.cpp"
hdr="src/llama-moe-cache.h"
ctx="src/llama-context.cpp"
s=read(cpp,"d0f0676efffc1eabd828b0d498d7065117bc40237952066b09b1e7a30c4c707f")
h=read(hdr,"36a6da47dd1af238b7a07ec0a856e55ee4569c8acd572a1469398594c144f8a0")
c=read(ctx,"877df2aa498ca2d906df830dfbec101bd07f1979e2bc30a0352ec637e9e0c0a4")
helper="""static bool ds31_on(const llama_model & model) {
    const char * flag=std::getenv("Q4R_DS31");
    return model.arch==LLM_ARCH_DEEPSEEK41 && (!flag || !std::strcmp(flag,"1"));
}

"""
s=one(s,"struct moe_cache_reader {",inc("seed.inc")+"\n\n"+helper+"struct moe_cache_reader {")
a=s.index("    static constexpr int32_t n_threads = 8;")
b=s.index("#ifdef _WIN32",a)
s=s[:a]+"""    const int32_t n_threads;
    const size_t slot_size;
    const int32_t n_slots;

"""+s[b:]
a="moe_cache_reader(const llama_model & model, const std::vector<ggml_backend_t> & backends) {"
s=one(s,a,a[:-1]+""":
        n_threads(ds31_on(model) && backends.size()==1 ? 16 : 8),
        slot_size(n_threads==16 ? 1048576u : 2097152u), n_slots(4*n_threads) {""")
a="    ggml_context_ptr ctx_views;"
s=one(s,a,a+"\n\n"+inc("warm.inc"))
a="                    if (reader->stages.empty()) {"
s=one(s,a,r"""                    enabled31=ds31_on(model) && cache_backends.size()==1 && !reader->stages.empty() &&
                              !trace && n_zero==0;
                    if (model.arch==LLM_ARCH_DEEPSEEK41) {
                        LLAMA_LOG_INFO("Q4R_DS31 enabled=%d workers=%d piece_kib=%zu\n",
                            int(enabled31),reader->n_threads,reader->slot_size/1024);
                    }
"""+a)
a="    void upload(group & g) {"
s=one(s,a,a+"\n        seed31.clear();")
a="    void download(group & g) {"
s=one(s,a,a+"\n        seed31.clear();")
a="        const int32_t il      = it->second.first;"
s=one(s,a,"        seed31.clear();\n"+a)
api="""    void begin31();
    void end31();
    void warm31(ggml_backend_t backend, const ggml_tensor * w, ggml_tensor * src,
                const ggml_tensor * idx, const std::vector<int32_t> & data);
"""
h=one(h,"    void flush_uploads(ggml_backend_t backend);","    void flush_uploads(ggml_backend_t backend);\n"+api)
s+=r"""
void llama_moe_cache::warm31(ggml_backend_t backend, const ggml_tensor * w, ggml_tensor * src,
                            const ggml_tensor * idx, const std::vector<int32_t> & data) {
    pimpl->warm31(backend,w,src,idx,data);
}
void llama_moe_cache::begin31() {
    auto & x=*pimpl;
    x.seed31.clear();
    x.rows31=0;
    if (!x.enabled31) return;
    x.copied31=x.stats_copy.bytes;
    x.read31=x.reader->bytes;
    x.tensors31=x.seeded31=x.tail31=0;
    x.start31=ggml_time_us();
}
void llama_moe_cache::end31() {
    auto & x=*pimpl;
    x.seed31.clear();
    if (!x.rows31 || !x.enabled31) return;
    LLAMA_LOG_INFO("Q4R_DS31_IO rows=%lld tensors=%zu seeded=%zu tail_seeded=%zu direct_mib=%.2f reused_mib=%.2f submit_ms=%.2f\n",
        (long long)x.rows31,x.tensors31,x.seeded31,x.tail31,double(x.reader->bytes-x.read31)/1048576.,
        double(x.stats_copy.bytes-x.copied31)/1048576.,double(ggml_time_us()-x.start31)/1000.);
}
"""
a="    auto status = ggml_backend_sched_graph_compute_async(sched.get(), gf);"
c=one(c,a,"    if (moe_cache) moe_cache->begin31();\n"+a+"\n    if (moe_cache) moe_cache->end31();")
a="        lctx->moe_cache->flush_uploads(backend);"
c=one(c,a,a+"\n        lctx->moe_cache->warm31(backend,src,dst,ids,st.ids_data);")
out={cpp:s,hdr:h,ctx:c}
for p,t in out.items(): (root/p).write_bytes(t.encode())
extract=s[s.index("struct moe_cache_lru {"):s.index("\n};",s.index("struct moe_cache_lru {"))+3]
(root.parent/"lru.inc").write_bytes(extract.encode())
record={p:sha(t.encode()) for p,t in out.items()}
(root.parent/"delta31.json").write_text(json.dumps(record,sort_keys=True),encoding="ascii")
print("DeepSeek Test31 source",record)
