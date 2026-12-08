"""Compile the exact profile decision code from the reviewed patch with test doubles.

This exercises the actual C++ policy without llama.cpp, a model or a GPU. It
does not replace the pinned native Windows HIP compile and hardware acceptance.
"""
import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "instrumentation"
spec = json.loads((ROOT / "single_adapt.json").read_text(encoding="utf-8"))
matches = [e["after"] for e in spec["edits"] if e["after"].startswith("    // Model-scoped Test03 profile.") and "void q4r_configure_profile(bool has_mmproj)" in e["after"]]
if len(matches) != 1:
    raise RuntimeError("expected one exact profile implementation")
code = matches[0]
for edit in spec["edits"]:
    if edit["before"] in code and edit["after"] not in code:
        if code.count(edit["before"]) != 1:
            raise RuntimeError("ambiguous profile fixture edit")
        code = code.replace(edit["before"], edit["after"])
if not code.startswith("    // Model-scoped Test03 profile."):
    raise RuntimeError("unexpected policy anchor")
harness = r"""
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

struct llama_model {
    const char * arch = "qwen4exp";
    const char * ftype = "7";
    const char * feature = "";
    int layers = 40, embd = 2048, heads = 16, kv_heads = 2, nextn = 1;
};
struct llama_context { const llama_model * model; };
const llama_model * llama_get_model(llama_context * c) { return c->model; }
int llama_model_meta_val_str(const llama_model * m, const char * key, char * buf, size_t n) {
    const char * value = strcmp(key, "general.architecture") == 0 ? m->arch :
        strcmp(key, "dflash.target_feature") == 0 ? m->feature : m->ftype;
    return snprintf(buf, n, "%s", value);
}
int llama_model_n_layer(const llama_model * m) { return m->layers; }
int llama_model_n_embd(const llama_model * m) { return m->embd; }
int llama_model_n_head(const llama_model * m) { return m->heads; }
int llama_model_n_head_kv(const llama_model * m) { return m->kv_heads; }
int llama_model_n_layer_nextn(const llama_model * m) { return m->nextn; }
uint32_t llama_n_ctx(llama_context *) { return 262144; }
uint32_t llama_n_batch(llama_context *) { return 2048; }
uint32_t llama_n_ubatch(llama_context *) { return 512; }
constexpr int COMMON_SPECULATIVE_TYPE_DRAFT_MTP = 7;
constexpr int COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH = 8;
constexpr uint32_t LLAMA_DEFAULT_SEED = 0xffffffffu;
struct spec_t { int n_max = 4; };
struct spec_ptr {
    spec_t value;
    bool active = true;
    explicit operator bool() const { return active; }
    spec_t * get() { return active ? &value : nullptr; }
};
int common_speculative_n_max(spec_t * p) { assert(p); return p->n_max; }
struct params_t {
    int n_parallel = 1, n_gpu_layers = 999, cache_type_k = 8, cache_type_v = 8;
    struct {
        std::vector<int> types = {COMMON_SPECULATIVE_TYPE_DRAFT_MTP};
        bool synthetic = false;
        bool has_synth() const { return synthetic; }
        struct { int cache_type_k = 1, cache_type_v = 1; } draft;
    } speculative;
};
#define SRV_INF(...) do { } while (false)
struct ProfileHarness {
    llama_model target, head;
    llama_context target_ctx{&target}, draft_ctx{&head};
    const llama_model * model_tgt = &target;
    llama_context * ctx_tgt = &target_ctx, * ctx_dft = &draft_ctx;
    params_t params_base;
    spec_ptr spec;
    bool upstream_adaptive = true;
    bool spec_adapt_on() const { return upstream_adaptive; }
""" + code + r"""
};
void reset_env() {
    for (const char * name : {"Q4R_PROFILE", "Q4R_SINGLE_ADAPT", "Q4R_MTP_NO_HISTORY_COPY", "Q4R_DFLASH_ADAPT"}) {
        unsetenv(name);
    }
}
void check(ProfileHarness & p, bool eligible, bool adapt, bool history, bool mmproj = false) {
    p.q4r_configure_profile(mmproj);
    assert(p.q4r_profile_eligible == eligible);
    assert(p.q4r_profile_adapt == adapt);
    assert(p.q4r_profile_history == history);
}
int main() {
    reset_env();
    { ProfileHarness p; check(p,true,true,true); }
    { ProfileHarness p; p.target.arch="other"; check(p,false,false,false); }
    { ProfileHarness p; p.target.ftype="2"; check(p,false,false,false); }
    { ProfileHarness p; p.target.layers=41; check(p,false,false,false); }
    { ProfileHarness p; p.target.kv_heads=4; check(p,false,false,false); }
    { ProfileHarness p; p.head.nextn=0; check(p,false,false,false); }
    { ProfileHarness p; p.head.ftype="2"; check(p,false,false,false); }
    { ProfileHarness p; p.ctx_dft=nullptr; check(p,false,false,false); }
    { ProfileHarness p; p.spec.active=false; check(p,false,false,false); }
    { ProfileHarness p; p.params_base.speculative.types={0}; check(p,false,false,false); }
    { ProfileHarness p; p.params_base.speculative.types.push_back(1); check(p,false,false,false); }
    { ProfileHarness p; p.params_base.speculative.synthetic=true; check(p,false,false,false); }
    { ProfileHarness p; p.params_base.n_parallel=2; check(p,false,false,false); }
    { ProfileHarness p; p.params_base.n_gpu_layers=0; check(p,false,false,false); }
    { ProfileHarness p; check(p,false,false,false,true); }
    { ProfileHarness p; p.upstream_adaptive=false; check(p,true,false,true); }
    { ProfileHarness p; p.spec.value.n_max=1; check(p,true,false,true); }
    setenv("Q4R_PROFILE","0",1);
    setenv("Q4R_SINGLE_ADAPT","1",1);
    setenv("Q4R_MTP_NO_HISTORY_COPY","1",1);
    { ProfileHarness p; check(p,true,false,false); }
    reset_env();
    setenv("Q4R_SINGLE_ADAPT","0",1);
    { ProfileHarness p; check(p,true,false,true); }
    reset_env();
    setenv("Q4R_MTP_NO_HISTORY_COPY","0",1);
    { ProfileHarness p; check(p,true,true,false); }
    reset_env();
    setenv("Q4R_PROFILE","invalid",1);
    { ProfileHarness p; check(p,true,false,false); }
    reset_env();
    setenv("Q4R_SINGLE_ADAPT","invalid",1);
    { ProfileHarness p; check(p,true,false,true); }
    reset_env();
    setenv("Q4R_SINGLE_ADAPT","1",1);
    setenv("Q4R_MTP_NO_HISTORY_COPY","1",1);
    { ProfileHarness p; p.target.arch="flash-next"; check(p,false,false,false); }
    reset_env();
    { ProfileHarness p; check(p,true,true,true); p.head.nextn=0; check(p,false,false,false); }
    reset_env();
    { ProfileHarness p; p.head.arch="dflash"; p.head.feature="hc_mixed";
      p.params_base.speculative.types={COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH};
      p.spec.value.n_max=7; check(p,false,false,false); assert(!p.q4r_dflash_adapt);
      setenv("Q4R_DFLASH_ADAPT","1",1); check(p,false,false,false); assert(p.q4r_dflash_adapt);
      p.head.feature="stream_mean"; check(p,false,false,false); assert(!p.q4r_dflash_adapt);
      p.head.feature="hc_mixed"; check(p,false,false,false,true); assert(!p.q4r_dflash_adapt);
      p.params_base.n_parallel=2; check(p,false,false,false); assert(!p.q4r_dflash_adapt);
      p.params_base.n_parallel=1; setenv("Q4R_PROFILE","0",1);
      check(p,false,false,false); assert(!p.q4r_dflash_adapt);
    }
    reset_env();
    assert(ProfileHarness::q4r_timed_adapt_allowed(0.0f,42));
    assert(!ProfileHarness::q4r_timed_adapt_allowed(0.7f,42));
    assert(ProfileHarness::q4r_timed_adapt_allowed(0.7f,LLAMA_DEFAULT_SEED));
    puts("24 original profile scenarios, 6 DFlash guards and 3 seed guards passed (C++ test doubles; no GPU)");
}
"""
with tempfile.TemporaryDirectory() as t:
    src, exe = Path(t) / "profile.cpp", Path(t) / "profile"
    src.write_text(harness, encoding="utf-8")
    subprocess.run([os.environ.get("CXX", "g++"), "-std=c++17", "-Wall", "-Wextra",
                    "-Werror", "-Wno-unused-parameter", str(src), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
