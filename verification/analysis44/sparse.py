"""Replay two shape predicates. No HIP dispatch, weights or GPU timings."""
from hashlib import sha1
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def lines(path, blob):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    actual = sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    if actual != blob:
        raise ValueError(f"source differs from the documented revision in {path.name}")
    return data.decode().splitlines()


def run(engine):
    cuda = engine / "ggml/src/ggml-cuda"
    common = lines(cuda / "common.cuh", "b589e1fe03f009e12625d1206c32e7a128c3dc25")
    kernel = lines(cuda / "fattn.cu", "7eb4934557768fc894d2bd4b964acedc002ac73a")
    nano = lines(ROOT / "research/test34/nano34.h", "190dfb75a4c15b82d62f31861e9ecfeca9812e6c")
    delta = lines(ROOT / "research/test36/engine.patch", "66837a964f041fcf2221801dfe085b16fb4b918c")
    # Line ranges are bound to the four Git blobs above. Compile only the
    # scalar selector, architecture checks and the two local shape guards.
    selector = "\n".join(common[56:57] + common[62:92] + kernel[358:448])
    local = "\n".join(nano[17:26] + [line[1:] for line in delta[559:562]])
    cpp = r"""
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
struct ggml_tensor {
    int64_t ne[4] = {};
    const ggml_tensor * src[10] = {};
    int32_t op_params[8] = {};
};
int ggml_get_op_params_i32(const ggml_tensor * t, int i) { return t->op_params[i]; }
""" + selector + "\n" + local + r"""
int main() {
    const int cc = GGML_CUDA_CC_OFFSET_AMD + 0x1151;
    assert(GGML_CUDA_CC_IS_RDNA3_5(cc) && GGML_CUDA_CC_IS_RDNA3(cc));
    int n = 0, accepted = 0, gathered = 0;
    for (int cells : {2048,4096,6144,7168,7359,7424,7680,8192,16384,32768,65536,100352,131072,262144}) {
        for (int rows : {1,2,4,6,8,16,128,512,1024,1215,2048,4096,8192}) {
            ggml_tensor q{{256,rows,16,1}}, k{{256,cells,1,1}}, mask{{cells,rows,1,1}}, dst{};
            dst.src[0] = &q;
            dst.src[1] = &k;
            dst.src[3] = &mask;
            auto probe = [&]() { return ggml_cuda_flash_attn_ext_tile_shall_use_sparse(cc, &dst, 256, 256); };
            assert(!probe());
            dst.op_params[4] = 2048;
            const bool sparse = probe();
            assert(sparse == (cells >= 8192 || (cells >= 4096 && rows*2048 <= 4*cells)));
            dst.src[5] = &mask;
            assert(!probe());
            dst.src[5] = nullptr;
            dst.src[3] = nullptr;
            assert(!probe());
            const bool compact_path = compact_unsliced(rows, cells, 2048, strip(rows, cells));
            assert(compact_path == (rows <= 6 && cells >= 4096 && cells >= rows*2048));
            gathered += compact_path;
            accepted += sparse;
            ++n;
        }
    }
    assert(n == 182);
    std::printf("PASS shapes=%d upstream_predicate=%d local_shape_guard=%d\n", n, accepted, gathered);
}
"""
    with tempfile.TemporaryDirectory() as work:
        exe = Path(work) / "sparse-check"
        subprocess.run(["g++", "-x", "c++", "-std=c++17", "-Wall", "-Wextra", "-Werror",
                        "-O2", "-fsanitize=undefined", "-fno-sanitize-recover=all",
                        "-o", str(exe), "-"], input=cpp, text=True, check=True)
        subprocess.run([exe], check=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pass the llama.cpp checkout at e922afc6eaafefa3aafe1ef5a806643171b46841.")
    run(Path(sys.argv[1]))
