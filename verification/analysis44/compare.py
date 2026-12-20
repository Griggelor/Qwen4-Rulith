"""Compile the Test43 reference mask and compare synthetic position metadata."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"source mismatch for {path.name}")
    return data.decode().replace("\r\n", "\n")


def extract(text, start, end):
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError("ambiguous anchor")
    a = text.index(start)
    b = text.index(end, a)
    return text[a:b]


def compare(stage, compiler):
    kv = pinned(stage / "src/llama-kv-cache.cpp",
                "e8491f906000630465af14fbf0d1b04e39d966316701491aaa2d0eedd252e587")
    hp = pinned(stage / "src/llama-hparams.h",
                "8ffc34eb8d8e64cf130962088f8793e43acac1fcf11286e432fb70b46df551e8")
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        (tmp/"mask.inc").write_text(extract(kv, "struct args_set_input_kq_mask {",
              "template<typename T, bool causal, bool swa, bool is_2d>\nstatic void set_input_kq_mask_impl"))
        (tmp/"window.inc").write_text(extract(hp, "static bool is_masked_swa(", "bool use_mrope() const;"))
        exe = tmp / "compare"
        subprocess.run([compiler, "-std=c++17", "-Wall", "-Wextra", "-Werror", "-O2",
                        "-fsanitize=undefined", "-fno-sanitize-recover=all", "-I", str(tmp),
                        str(Path(__file__).with_name("compare.cpp")), "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("Pass the Test43 engine source root and optionally the C++ compiler.")
    compare(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) == 3 else "g++")
