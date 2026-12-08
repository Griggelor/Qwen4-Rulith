"""Exercise the exact new staging API against a fake context."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
spec=json.loads((root/"instrumentation/dflash_context.json").read_bytes())
src="\n".join(e["after"] for e in spec["edits"])
fn=re.search(r"void llama_get_embeddings_layer_inp_batch\([^\n]+\n.*?\n\}",src,re.S).group(0)
harness="""#include <cassert>
#include <cstdint>
#include <cstdio>
#define GGML_ASSERT assert
struct llama_context {
    int syncs=0, reads=0;
    float data[40]={};
    void synchronize(){++syncs;}
    const float *get_embeddings_layer_inp(uint32_t lid){assert(lid<40);++reads;return &data[lid];}
};
"""+fn+"""
int main(){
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
