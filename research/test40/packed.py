"""N5b optional sorted intermediate rows, after the route lifetime checks."""
from pathlib import Path
from routes import once, CUDA

IOTA = r'''
// Only for the closed, single-stream Nano FFN. Extra entries protect the
// existing unconditional loads at tile boundaries. No new layout escapes W2.
static __global__ void q4r40_identity_rows(int32_t * rows, int count) {
    const int j = int(blockIdx.x * blockDim.x + threadIdx.x);
    if (j < count + 127) rows[j] = j < count ? j : 0;
}

'''

def apply(src: Path) -> list[str]:
    cp, hp, gp = [src / CUDA / p for p in ('mmq.cu', 'mmq.cuh', 'ggml-cuda.cu')]
    c, h, g = (p.read_text(encoding='utf-8') for p in (cp,hp,gp))
    h = once(h, 'int32_t * bounds; bool build; };',
             'int32_t * bounds; bool build; int32_t * identity; };', 'packed buffer')
    g = once(g, '    q4r_routes40_buffers route{inverse.get(),ordered.get(),bounds.get(),true};',
r'''    static const bool packed40=[] { const char * e=getenv("Q4R_N5_ROUTE_PACKED");
        return e && e[0]=='1' && e[1]=='\0'; }();
    ggml_cuda_pool_alloc<int32_t> identity(ctx->pool());
    if (packed40) identity.alloc(rows+127);
    q4r_routes40_buffers route{inverse.get(),ordered.get(),bounds.get(),true,identity.get()};''', 'packed choice')
    g = once(g, r'Q4R_N5_ROUTE_REUSE launch=1 tokens=%lld experts=512 picks=10\n",(long long)n',
             r'Q4R_N5_ROUTE_REUSE launch=1 tokens=%lld experts=512 picks=10 packed=%d\n",(long long)n,int(packed40)', 'packed diagnostic')
    anchor = 'static void ggml_cuda_mul_mat_q_impl('
    c = once(c, anchor, IOTA+anchor, 'packed rows')
    anchor = '    const size_t nbytes_src1_q8_1 = ne12*n_expert_used*ne10_padded * y_block_size/y_values_per_block + src1_q8_1_padding;'
    c = once(c, anchor, r'''    if (route && route->identity) {
        if (route->build) {
            // The normal sort has populated ordered, inverse and bounds.
            // Scatter W1 inputs by inverse. Write W1 output in expert order.
            const int count40 = (int) ne_get_rows;
            q4r40_identity_rows<<<(count40+127+255)/256, 256, 0, stream>>>(route->identity, count40);
            CUDA_CHECK(cudaGetLastError());
            ids_dst = route->identity;
        } else {
            // The elementwise chain preserves row order. Read W2 contiguously
            // and write through ordered to restore the graph's slot layout.
            GGML_ASSERT(!dedup_bcast && ne11 == 10 && nb12 == ne11 * nb11);
            ids_src1 = nullptr;
        }
    }

''' + anchor, 'packed input and output')
    for p,s in ((cp,c), (hp,h), (gp,g)):
        p.write_bytes(s.encode('utf-8'))
    return [p.relative_to(src).as_posix() for p in (cp,hp,gp)]
