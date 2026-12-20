"""Install the opt-in N5b W2 descriptor-prefix experiment after experts.py."""
from pathlib import Path

PATH = Path('ggml/src/ggml-cuda/mmq.cuh')


def apply(src: Path) -> list[str]:
    path = Path(src) / PATH
    source = path.read_text(encoding='utf-8')
    anchor = '        const bool grouped=q4r_moe_scan_shape(cc,args.nchannels_y,q4r_moe_scan_enabled());\n'
    replacement = '''        // N5b reuses the already implemented deterministic grouped prefix for
        // this W2 call alone. The route and all buffers stay scoped to the call.
        static const bool n5b_requested = [] {
            const char * e = getenv("Q4R_N5B_GROUPED");
            return e && e[0] == '1' && e[1] == '\\0';
        }();
        const bool n5b_grouped = n5b_requested && n5_selected && q4r_n5_mode40() == 2;
        const bool grouped=q4r_moe_scan_shape(cc,args.nchannels_y,q4r_moe_scan_enabled()) || n5b_grouped;
'''
    if source.count(anchor) != 1 or source.count('const bool n5_selected = n5_candidate') != 1:
        raise ValueError('N5b expects exactly one Test39 scan and staged N5a launcher')
    source = source.replace(anchor, replacement, 1)
    anchor = '''            CUDA_CHECK(cudaGetLastError());
            static const bool check=[] {
'''
    replacement = '''            CUDA_CHECK(cudaGetLastError());
            if (n5b_grouped && q4r_n5_trace40()) {
                fprintf(stderr, "Q4R_N5B_GROUPED launch=1 J=%d tokens=%lld K=%lld M=%lld\\n",
                        J, (long long) args.ncols_max, (long long) args.ncols_x, (long long) args.nrows_x);
            }
            static const bool check=[] {
'''
    if source.count(anchor) != 1:
        raise ValueError('N5b grouped descriptor launch drift')
    source = source.replace(anchor, replacement, 1)
    path.write_bytes(source.encode('utf-8'))
    return [PATH.as_posix()]
