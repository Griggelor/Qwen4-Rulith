"""Exercise Pixtral IMG_BREAK construction using the packaged ggml CPU runtime.

Run on Windows: python verification/test63/r5/test_break.py [Complete/hip]
The NaN-filled leaf models reused allocator memory; it is deliberately populated,
so the result is deterministic without relying on actual uninitialized reads.
"""
import ctypes as C
import math
import os
from pathlib import Path
import struct
import sys

hip = Path(sys.argv[1] if len(sys.argv) > 1 else 'Complete/hip').resolve()
if os.name != 'nt':
    raise SystemExit('This regression requires the Windows packaged ggml DLLs')
dll_directory = os.add_dll_directory(str(hip))
base = C.CDLL(str(hip / 'ggml-base.dll'))
cpu = C.CDLL(str(hip / 'ggml-cpu.dll'))
P = C.c_void_p
I = C.c_int64
S = C.c_size_t

class Init(C.Structure):
    _fields_ = [('mem_size', S), ('mem_buffer', P), ('no_alloc', C.c_bool)]

def api(lib, name, args, result=P):
    fn = getattr(lib, name)
    fn.argtypes, fn.restype = args, result
    return fn

init = api(base, 'ggml_init', [Init])
free = api(base, 'ggml_free', [P], None)
new1 = api(base, 'ggml_new_tensor_1d', [P, C.c_int, I])
new2 = api(base, 'ggml_new_tensor_2d', [P, C.c_int, I, I])
new3 = api(base, 'ggml_new_tensor_3d', [P, C.c_int, I, I, I])
data = api(base, 'ggml_get_data', [P])
reshape = api(base, 'ggml_reshape_3d', [P, P, I, I, I])
view2 = api(base, 'ggml_view_2d', [P, P, I, I, S, S])
scale = api(base, 'ggml_scale', [P, P, C.c_float])
add = api(base, 'ggml_add', [P, P, P])
repeat = api(base, 'ggml_repeat_4d', [P, P, I, I, I, I])
concat = api(base, 'ggml_concat', [P, P, P, C.c_int])
graph = api(base, 'ggml_new_graph', [P])
expand = api(base, 'ggml_build_forward_expand', [P, P], None)
compute = api(cpu, 'ggml_graph_compute_with_ctx', [P, P, C.c_int], C.c_int)

W, X, Y = 3072, 32, 26
ROW = W * 4
N = X * Y + Y - 1
F32 = 0  # GGML_TYPE_F32

# Unique, exactly representable token values make layout errors visible.
image = b''.join(struct.pack('<f', float(i + 1)) * W for i in range(X * Y))
break_row = b''.join(struct.pack('<f', float((i % 31) + 1) / 32) for i in range(W))
sentinel = struct.pack('<I', 0x7fc00000) * (W * Y)


def run(fixed):
    ctx = init(Init(96 * 1024 * 1024, None, False))
    if not ctx:
        raise RuntimeError('ggml_init failed')
    try:
        cur = new2(ctx, F32, W, X * Y)
        emb = new1(ctx, F32, W)
        C.memmove(data(cur), image, len(image))
        C.memmove(data(emb), break_row, len(break_row))
        tmp = reshape(ctx, cur, W, X, Y)
        if fixed:
            tok = repeat(ctx, emb, W, 1, Y, 1)
        else:
            leaf = new3(ctx, F32, W, 1, Y)
            C.memmove(data(leaf), sentinel, len(sentinel))
            tok = add(ctx, scale(ctx, leaf, 0.0), emb)
        joined = concat(ctx, tmp, tok, 1)
        out = view2(ctx, joined, W, N, ROW, 0)
        gf = graph(ctx)
        expand(gf, out)
        status = compute(ctx, gf, 1)
        if status != 0:
            raise RuntimeError(f'ggml graph compute failed: {status}')
        output = C.string_at(data(out), N * ROW)
        for y in range(Y):
            for x in range(X):
                index = y * (X + 1) + x
                actual = output[index * ROW:(index + 1) * ROW]
                expected = image[(y * X + x) * ROW:(y * X + x + 1) * ROW]
                if actual != expected:
                    raise AssertionError(f'image row changed at ({x}, {y}), token {index}')
            if y < Y - 1:
                index = y * (X + 1) + X
                actual = output[index * ROW:(index + 1) * ROW]
                if fixed:
                    if actual != break_row:
                        raise AssertionError(f'bad break row {y}, token {index}')
                elif not all(math.isnan(v[0]) for v in struct.iter_unpack('<f', actual)):
                    raise AssertionError(f'NaN did not propagate through broken break row {y}')
        print(('fixed' if fixed else 'broken') + f': checked {X * Y} image rows and {Y - 1} break rows; first break token {X}, last {N - X - 1}')
    finally:
        free(ctx)

run(False)
run(True)
print('PASS: NaN sentinel contaminates original expression; repeat produces exact break embeddings')
