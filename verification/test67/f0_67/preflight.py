"""Read-only, offline Nano DFlash2 artifact inspection. No framework or remote code."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import argparse
import hashlib
import json
import math
import os
import struct
import sys

F0 = Path(__file__).resolve().parents[2] / "test63" / "f0"


def legacy(name):
    spec = spec_from_file_location("test63_" + name, F0 / (name + ".py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


contract = legacy("check")
r6 = legacy("state_r6")
SHAPES = contract.expected()
PIN = "bbae796232a037dcd077f06f41bc8581fab444bad0dcb218e7e88d61e142cc1a"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def parse(raw):
    def unique(pairs):
        record = dict(pairs)
        require(len(record) == len(pairs), "duplicate key")
        return record
    return json.loads(raw, object_pairs_hook=unique)


def canonical(record):
    return json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def inspect(record):
    result = contract.verify(record)
    require(hashlib.sha256(canonical(record)).hexdigest() == PIN, "metadata drift")
    require(r6.TAPS == (0, 10, 19, 29, 39) and r6.INPUTS == (1, 11, 20, 30, "readout")
            and r6.BLOCK == 16 and r6.WINDOWS == (4096,) * 4 + (16384,), "capture drift")
    result.update(tokenizer_files="NOT_RUN", projection_probe="NOT_RUN", device="NOT_RUN")
    return result


def metadata():
    record = parse((F0 / "metadata.json").read_bytes())
    inspect(record)
    return record


def check_stream(stream, record):
    info = inspect(record)
    prefix = info["header_and_prefix_bytes"]
    require(os.fstat(stream.fileno()).st_size == prefix + info["payload_bytes"], "wrong size")
    require(int.from_bytes(stream.read(8), "little") == prefix - 8, "wrong header length")
    header = parse(stream.read(prefix - 8))
    header.pop("__metadata__", None)
    require(canonical(header) == canonical(record["TENSORS"]), "wrong tensor table")
    stream.seek(0)
    require(hashlib.file_digest(stream, "sha256").hexdigest() == contract.LFS, "wrong weights")
    return prefix


def decode(raw):
    # BF16 little endian stored in the upper half of an IEEE-754 float.
    floats = bytearray(len(raw) * 2)
    floats[2::4], floats[3::4] = raw[::2], raw[1::2]
    values = struct.unpack("<%df" % (len(raw) // 2), floats)
    require(all(map(math.isfinite, values)), "nonfinite weights")
    return values


class MatrixReader:
    """Row-major safetensors [out,in] == contiguous GGML ne=[in,out]."""
    def __init__(self, stream, record, prefix):
        self.stream = stream
        self.tensors = record["TENSORS"]
        self.prefix = prefix

    def get(self, name, row=0):
        width = SHAPES[name][-1]
        begin, end = self.tensors[name]["data_offsets"]
        start = begin + 2 * width * row
        require(type(row) is int and row >= 0 and start + 2 * width <= end, "row bounds")
        self.stream.seek(self.prefix + start)
        raw = self.stream.read(2 * width)
        require(len(raw) == 2 * width, "short BF16 row")
        return decode(raw)

    def mul(self, name, x):
        height, width = SHAPES[name]
        require(len(x) == width, "input width")
        return tuple(math.fsum(a * b for a, b in zip(self.get(name, i), x)) for i in range(height))


def local(config, weights, record):
    require(config.stat().st_size <= 65536, "config size")
    raw = config.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == contract.CONFIG and
            canonical(parse(raw)) == canonical(record["CONFIG"]), "config mismatch")
    with weights.open("rb") as stream:
        prefix = check_stream(stream, record)
        reader = MatrixReader(stream, record, prefix)
        for key, shape in SHAPES.items():
            reader.get(key, 0)
            reader.get(key, math.prod(shape[:-1]) - 1)
        # Compare an actual FC product with a direct gather at all five tap boundaries.
        width = SHAPES["fc.weight"][1]
        points = tuple(range(0, width, 3072)) + (width - 1,)
        product = reader.mul("fc.weight", tuple(float(i in points) for i in range(width)))
        for i in range(len(product)):
            row = reader.get("fc.weight", i)
            require(product[i] == math.fsum(row[j] for j in points), "projection mismatch")


def compare_tokenizers(target, draft):
    """Sufficient file-level test for two identical HF fast tokenizer exports."""
    require(canonical(target) == canonical(draft), "different tokenizer exports")
    vocab = target["model"]["vocab"]
    if isinstance(vocab, list):  # unigram [piece, score]
        items = [(entry[0], i) for i, entry in enumerate(vocab)]
    else:
        items = list(vocab.items())
    items.extend((t["content"], t["id"]) for t in target.get("added_tokens", []))
    by_id, by_piece = {}, {}
    for piece, i in items:
        require(type(i) is int and 0 <= i < 262144 and isinstance(piece, str)
                and by_id.setdefault(i, piece) == piece and by_piece.setdefault(piece, i) == i,
                "invalid or ambiguous token mapping")
    require(len(by_id) == 262144, "incomplete ID space")


if __name__ == "__main__":
    try:
        table = metadata()
        result = inspect(table)
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("config", type=Path, nargs="?")
        parser.add_argument("weights", type=Path, nargs="?")
        parser.add_argument("--tokenizers", type=Path, nargs=2, metavar=("TARGET", "DRAFT"))
        args = parser.parse_args()
        require(bool(args.config) == bool(args.weights), "expected config and weights together")
        if args.tokenizers:
            compare_tokenizers(*(parse(path.read_bytes()) for path in args.tokenizers))
            result.update(tokenizer_files="PASS")
        if args.config:
            local(args.config, args.weights, table)
            result.update(weights="PASS", projection_probe="PASS")
        print(json.dumps(result, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, struct.error):
        sys.exit("BLOCKED: unsupported or incomplete local Nano inputs")
