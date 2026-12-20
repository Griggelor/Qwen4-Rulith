"""Inspect shipped SGEMM candidate metadata. Cannot identify a runtime dispatch."""
import hashlib
from io import BytesIO
import sys
import zipfile
import msgpack

PIN = "948dbc9c6e8f5009603c3c4ef543fe2bf7962efa937385986b50a2d2a94ab336"
BASE = "hip/rocblas/library/gfx1151/TensileLibrary_Type_SS_Contraction_l_Alik_Bljk_Cijk_Dijk"
LIBS = {"hip/rocblas.dll": ["ROCBLAS_LAYER","ROCBLAS_LOG_BENCH_PATH","ROCBLAS_VERBOSE_TENSILE_ERROR"],
        "hip/amdhip64_7.dll": ["AMD_SERIALIZE_KERNEL"],
        "hip/ggml-base.dll": ["GGML_SCHED_UMA_RING"]}


def inner(filename):
    with zipfile.ZipFile(filename) as z:
        names = z.namelist()
        if len(names) != 1 or not names[0].endswith(".zip"):
            raise ValueError("use the original GitHub archive")
        return z.read(names[0])


def inspect(current, old=None):
    if hashlib.sha256(current).hexdigest() != PIN:
        raise ValueError("wrong Test43 package")
    result = {}
    with zipfile.ZipFile(BytesIO(current)) as z:
        for lib, keys in LIBS.items():
            data = z.read(lib)
            if not all(key.encode() in data for key in keys):
                raise ValueError(lib)
            result[lib] = hashlib.sha256(data).hexdigest()
        for suffix in ("", "_fallback"):
            path = BASE + suffix + "_gfx1151.dat"
            payload = z.read(path)
            result[path] = hashlib.sha256(payload).hexdigest()
            records = msgpack.unpackb(payload,strict_map_key=False)["solutions"]
            for row in records:
                m = row["sizeMapping"]
                print("fallback" if suffix else "device", row["index"],
                      m["macroTile"],m["workGroup"],m["globalSplitU"])
    if old is not None:
        if hashlib.sha256(old).hexdigest() != "792cc88fd62e781c3ae91cfaf4c1d44bfc496efa2076798077629d0b47de58e3":
            raise ValueError("wrong Test40 package")
        with zipfile.ZipFile(BytesIO(old)) as z:
            for name in result:
                if name != "hip/ggml-base.dll" and hashlib.sha256(z.read(name)).hexdigest() != result[name]:
                    raise ValueError("different HIP/BLAS file " + name)
            print("Earlier HIP runtime, rocBLAS and both SS TN catalogs match.")


if __name__ == "__main__":
    if len(sys.argv) not in (2,3):
        sys.exit("Pass the outer Test43 ZIP and optionally the outer Test40 ZIP.")
    inspect(inner(sys.argv[1]), inner(sys.argv[2]) if len(sys.argv)==3 else None)
