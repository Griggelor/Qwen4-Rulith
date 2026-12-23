"""Apply the experimental indexer patch to the pinned engine tree."""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def apply(root: Path) -> None:
    path = root / 'ggml/src/ggml-cuda/lightning-indexer.cu'
    text = path.read_text(encoding='utf-8')
    marker = '// Q4R63_PACKED_INDEXER_BEGIN'
    if marker in text:
        raise ValueError('Q4R63 indexer already applied')
    anchor = '\nstatic bool supports_indexer4(int device, const ggml_tensor * dst) {'
    dispatch = '    if (k->type==GGML_TYPE_F32) {\n        ggml_cuda_kernel_launch(qsa_indexer_wmma16_keyreg<float>'
    if text.count(anchor) != 1 or text.count(dispatch) != 1:
        raise ValueError('unexpected pinned indexer source: patch anchors missing or ambiguous')
    header = (HERE / 'packed63.cuh').read_text(encoding='utf-8')
    text = text.replace(anchor, '\n' + marker + '\n' + header + '\n// Q4R63_PACKED_INDEXER_END\n' + anchor, 1)
    patch = '''    if (q4r63_index_enabled(ctx.device, dst)) {
        if (k->type==GGML_TYPE_F32) {
            ggml_cuda_kernel_launch(q4r63_index_packed<float>,launch,(const char*)q->data,(const char*)k->data,(const char*)w->data,(const char*)m->data,(char*)dst->data,s);
        } else {
            ggml_cuda_kernel_launch(q4r63_index_packed<half>,launch,(const char*)q->data,(const char*)k->data,(const char*)w->data,(const char*)m->data,(char*)dst->data,s);
        }
        CUDA_CHECK(cudaGetLastError());
        q4r63_index_launches.fetch_add(1, std::memory_order_relaxed);
        return;
    }
'''
    text = text.replace(dispatch, patch + dispatch, 1)
    path.write_text(text, encoding='utf-8')
