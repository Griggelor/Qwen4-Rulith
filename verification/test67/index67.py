"""Install exact split/merge on the tagged Nano indexer. Reuse the pinned radix digit selection."""
from pathlib import Path
here=Path(__file__).resolve().parent
def install(src):
    path=src/'ggml/src/ggml-cuda/top-k.cu'
    s=path.read_text(encoding='utf-8')
    begin=s.index('        uint32_t prefix = 0, pmask = 0, desired = (uint32_t) k, eq_total = 0;',s.index('bool BOUND62 = false'))
    end=s.index('        // everything above the threshold',begin)
    radix=s[begin:end]
    assert radix.count('key[j] != 0 &&')==1
    radix=radix.replace('key[j] != 0 &&','j*BLOCK+tid<n && key[j]>=lo &&')
    body=(here/'index67.cuh').read_text(encoding='utf-8').replace('// @RADIX67@',radix)
    a='// strixllama: top_k_rows end'
    b='    if (top_k_use_small_kernel(ncols, nrows, k)) {'
    assert s.count(a)==s.count(b)==1 and 'q4r_index67(' not in s
    s=s.replace(a,a+'\n'+body).replace(b,'''    if (src0->op==GGML_OP_LIGHTNING_INDEXER && !strcmp(dst->name,"nano.top62") &&
            ggml_is_contiguous(dst) && q4r_index67(pool,src0_d,dst_d,ncols,nrows,k,stream)) return;
'''+b)
    path.write_bytes(('#include <algorithm>\n'+s).encode())
