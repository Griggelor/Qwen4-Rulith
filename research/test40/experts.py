"""Install the opt-in Nano N5 matched compact/rectangular experiment."""
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
CUDA = Path('ggml/src/ggml-cuda')


def _once(s, old, new, name):
    if s.count(old) != 1:
        raise ValueError(f'{name}: expected exactly one anchor, found {s.count(old)}')
    return s.replace(old, new, 1)


def apply(src: Path) -> list[str]:
    src = Path(src)
    hpath, cpath, configpath = (src / CUDA / p for p in
                                 ('mmq.cuh', 'mmq.cu', 'mmq-config-rdna3-5.cuh'))
    h, c, config = (p.read_text(encoding='utf-8') for p in (hpath, cpath, configpath))
    if (src / CUDA / 'experts40.h').exists():
        raise ValueError('experts40.h already exists')
    # The descriptor encoding and consumer are reused verbatim. Reject source
    # drift in the invariants on which the planner/launcher agreement depends.
    invariants = (
        (h, 'const int j = forced ? forced : mean_rows <= 12 ? 16 : mean_rows <= 32 ? 48 : mean_rows <= 64 ? 64 : 128;'),
        (h, 'const int max_descriptors = (args.ncols_dst + J - 1) / J + args.nchannels_y;'),
        (h, 'build_mmq_routed_descriptors<J><<<1, MMQ_ROUTED_MAX_EXPERTS, 0, stream>>>\n                (args.expert_bounds, descriptors.get(), args.nchannels_y, max_descriptors);'),
        (h, 'const int descriptor_blocks = (args.ncols_dst + J - 1) / J;'),
        (c, 'if (ids && fork_compact_shape(src0->type, fallback, cc, true,'),
    )
    for content, anchor in invariants:
        if content.count(anchor) != 1:
            raise ValueError(f'N5 invariant drift: {anchor}')
    for j in (16, 48, 64):
        if not re.search(r'CASE\(GGML_TYPE_MXFP4,[^\n]*,\s*' + str(j) +
                         r', GGML_CUDA_MMQ_SRAM_LAYOUT_Q8_1, MMQ_ITER_K, false, false\);', config):
            raise ValueError(f'missing MXFP4 tile {j}')
    h = _once(h, '#include "common.cuh"\n', '#include "common.cuh"\n#include "experts40.h"\n', 'include')
    h = _once(h, '    if (fork_compact_supported(args, fallback, cc)) {\n', '''    const bool n5_candidate = q4r_n5_shape40(args.type_x, fallback, cc,
        args.ids_dst != nullptr && args.expert_bounds != nullptr, prec_src1 == GGML_PREC_Q8,
        args.nchannels_x, args.nchannels_y, args.nsamples_x, args.nsamples_y,
        args.ncols_max, args.ncols_dst, args.ncols_x, args.nrows_x);
    const bool n5_selected = n5_candidate && args.J_best == fork_compact_j(args.ncols_dst, args.nchannels_y) &&
        config.type != GGML_TYPE_COUNT && !config.stream_k &&
        mmq_get_nbytes_shared(config, cc) <= ggml_cuda_info().devices[id].smpbo;
    if (fork_compact_supported(args, fallback, cc) || (n5_selected && q4r_n5_mode40() > 0)) {
''', 'launcher')
    h = _once(h, '''        mul_mat_q_routed_compact<type, J, fallback, prec_src1><<<compact_grid, block_dims, nbytes_shared, stream>>>
''', '''        mul_mat_q_routed_compact<type, J, fallback, prec_src1><<<compact_grid, block_dims, nbytes_shared, stream>>>
''', 'compact launch')
    h = _once(h, '''             channel_ratio_fd, args.stride_channel_x, sample_ratio_fd, args.stride_sample_x);
        return;
''', '''             channel_ratio_fd, args.stride_channel_x, sample_ratio_fd, args.stride_sample_x);
        if (n5_selected && q4r_n5_trace40()) {
            CUDA_CHECK(cudaGetLastError());
            fprintf(stderr, "Q4R_N5_DISPATCH layout=compact J=%d tokens=%lld K=%lld M=%lld\\n",
                J, (long long) args.ncols_max, (long long) args.ncols_x, (long long) args.nrows_x);
        }
        return;
''', 'compact diagnostic')
    h = _once(h, '''    if (!config.stream_k) {
        mul_mat_q<type, J, fallback, prec_src1><<<block_nums_xy_tiling, block_dims, nbytes_shared, stream>>>
''', '''    if (!config.stream_k) {
        mul_mat_q<type, J, fallback, prec_src1><<<block_nums_xy_tiling, block_dims, nbytes_shared, stream>>>
''', 'rect launch')
    h = _once(h, '''             ntx_fd);
        return;
''', '''             ntx_fd);
        if (n5_selected && q4r_n5_mode40() < 0 && q4r_n5_trace40()) {
            CUDA_CHECK(cudaGetLastError());
            fprintf(stderr, "Q4R_N5_DISPATCH layout=rect J=%d tokens=%lld K=%lld M=%lld\\n",
                J, (long long) args.ncols_max, (long long) args.ncols_x, (long long) args.nrows_x);
        }
        return;
''', 'rect diagnostic')
    c = _once(c, '''        for (int J = 8; J <= 128 && ntiles_J_best > 1; J += 8) {
''', '''        // Both N5 layouts use this same width before allocation and padding.
        if (ids && q4r_n5_shape40(src0->type, fallback, cc, true, prec_src1 == GGML_PREC_Q8,
                ne02, ne02, ne03, ne13, ne12, ne12*ids->ne[0], ne00, ne01)) {
            const int j = fork_compact_j(ne12*ids->ne[0], ne02);
            const ggml_cuda_mmq_config config = ggml_cuda_mmq_get_config(src0->type, j, fallback, cc, prec_src1);
            if (config.type != GGML_TYPE_COUNT && !config.stream_k && mmq_get_nbytes_shared(config, cc) <= smpbo) {
                J_best = j;
                nthreads_best = config.nthreads;
                ntiles_J_best = 1;
            }
        }

        for (int J = 8; J <= 128 && ntiles_J_best > 1; J += 8) {
''', 'planner')
    # All checks finish before changing any staged file.
    hpath.write_bytes(h.encode('utf-8'))
    cpath.write_bytes(c.encode('utf-8'))
    (src / CUDA / 'experts40.h').write_bytes((HERE / 'experts40.h').read_bytes().replace(b'\r\n', b'\n'))
    return [(CUDA / name).as_posix() for name in ('mmq.cuh', 'mmq.cu', 'experts40.h')]
