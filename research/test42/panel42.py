"""Opt-in paired Muse MMQ on complete RDNA 3.5 tiles, after the Test42 marker edit."""
from pathlib import Path

BASE = Path("ggml/src/ggml-cuda")
MMQ, HEADER = BASE/"mmq.cu", BASE/"panel42.cuh"
INSERT = "// overrides the src1 precision requested by the graph,"
LAUNCH = """            ne1, J_best};
        ggml_cuda_mul_mat_q_switch_type(ctx, args, stream, prec_src1);"""
PAIRED = """            ne1, J_best};
#if defined(GGML_USE_HIP)
        if (src0_b && dst_b && !muse40_g5_accepted &&
            panel42::run(ctx, args, stream, src0_b, dst_b, cc, prec_src1, fallback, smpbo)) return;
#endif
        ggml_cuda_mul_mat_q_switch_type(ctx, args, stream, prec_src1);"""


def stage(root: Path) -> list[str]:
    path = Path(root)/MMQ
    src = path.read_text(encoding="utf-8")
    target = Path(root)/HEADER
    marker = "if (ne11==512 || ne11==1024 || ne11==2048) muse40::pair_launched"
    if target.exists() or "panel42" in src or any(src.count(s) != 1 for s in (INSERT, LAUNCH, marker)):
        raise ValueError("Muse42 prefill input drift")
    config = (path.parent/"mmq-config-rdna3-5.cuh").read_text(encoding="utf-8")
    if config.count("CASE(GGML_TYPE_Q4_K, 128, 2,  64, 128, GGML_CUDA_MMQ_SRAM_LAYOUT_Q8_1, MMQ_ITER_K, false, false);") != 1:
        raise ValueError("Muse42 prefill configuration drift")
    result = src.replace(INSERT, '#include "panel42.cuh"\n\n'+INSERT).replace(LAUNCH, PAIRED)
    target.write_bytes(Path(__file__).with_name(HEADER.name).read_text(encoding="utf-8").encode())
    path.write_bytes(result.encode())
    return [MMQ.as_posix(), HEADER.as_posix()]
