"""Stage a default-off compact suffix experiment ONLY in a disposable pinned engine checkout."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
HERE=Path(__file__).resolve().parent
ENGINE_BLOB="b48abc0239bc4be548b4ab74fcdb2925c0249ac6"
HEADERS=("suffix_index.hpp","compact_index.hpp","draft_boundary.hpp")
def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()
def once(s,old,new):
    if s.count(old)!=1:raise ValueError("candidate source anchor drift")
    return s.replace(old,new)
def transform(raw):
    if blob(raw)!=ENGINE_BLOB:raise ValueError("speculative.cpp blob drift")
    s=raw.decode("utf-8")
    a=s.index("struct common_speculative_impl_ngram_simple :")
    b=s.index("struct common_speculative_impl_ngram_map_k :",a)
    body=s[a:b]
    body=once(body,"    common_ngram_simple_config config;",
        "    common_ngram_simple_config config;\n"
        "    // Q4R research only: existing ngram-simple type, opt-in and deterministic draft boundary.\n"
        "    std::unique_ptr<q4r::DraftBoundary> compact_suffix;")
    body=once(body,'        SPC_TRC("%s", "adding speculative implementation \'ngram-simple\'\\n");',
        '''        const char * q4r_on = std::getenv("Q4R_EXPERIMENTAL_COMPACT_SUFFIX");
        if (q4r_on && std::strcmp(q4r_on, "1") == 0 &&
            n_seq > 0 && n_seq <= 256 && config.size_ngram >= 1 && config.size_ngram <= 64 &&
            config.size_mgram >= 1 && config.size_mgram <= 8) {
            try {
                compact_suffix = std::make_unique<q4r::DraftBoundary>(n_seq, 262144,
                    int(config.size_ngram), int(config.size_ngram), int(config.size_mgram));
            } catch (const std::bad_alloc &) {
                // Allocation failure keeps the original implementation.
            }
        }
        SPC_TRC("%s", "adding speculative implementation 'ngram-simple'\\n");''')
    body=once(body,"    void begin(llama_seq_id /*seq_id*/, const llama_tokens & /*prompt*/) override {\n        // noop\n    }",
        "    void begin(llama_seq_id seq_id, const llama_tokens & /*prompt*/) override {\n"
        "        if (compact_suffix) compact_suffix->reset(size_t(seq_id));\n    }")
    body=once(body,"            *dp.result = common_ngram_simple_draft(config, *dp.prompt, dp.id_last);",
        """            if (compact_suffix && dp.prompt && dp.result &&
                compact_suffix->draft(size_t(seq_id), dp.prompt, dp.pos0, dp.id_last, dp.n_max,
                    dp.sample != nullptr || dp.result_q != nullptr, *dp.result)) {
                continue;
            }
            *dp.result = common_ngram_simple_draft(config, *dp.prompt, dp.id_last);""")
    s=s[:a]+body+s[b:]
    s=once(s,'#include "ngram-mod.h"','#include "ngram-mod.h"\n#include "q4r_suffix/draft_boundary.hpp"\n#include <cstdlib>')
    return s.encode("utf-8")
def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--disposable-engine-checkout",type=Path,required=True)
    a=p.parse_args()
    root=a.disposable_engine_checkout.resolve()
    lock=json.loads((HERE.parents[1]/"source-lock.json").read_text())
    if git(root,"rev-parse","HEAD")!=lock["engine"]["commit"] or git(root,"status","--porcelain"):
        raise ValueError("require clean exact engine checkout")
    path=root/"common/speculative.cpp"
    target=root/"common/q4r_suffix"
    if target.exists():raise ValueError("candidate directory already exists")
    patched=transform(path.read_bytes())
    # No upstream checkout changes other than four explicitly listed files.
    target.mkdir()
    for name in HEADERS:shutil.copyfile(HERE/name,target/name)
    path.write_bytes(patched)
    print("Q4R_SUFFIX_STAGE PASS source_blob="+ENGINE_BLOB+" modified=1 new_headers=3 default=OFF")
if __name__=="__main__":main()
