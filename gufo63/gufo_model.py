"""Resolve the documented NemoChonk Nano GGUF and build a local Gufo command.

Component names and options match Gufo v0.44.0's Nano extension manifest.
File existence is checked here; GGUF integrity is checked by Gufo at load time.
"""

from dataclasses import dataclass
from pathlib import Path

MODEL = "NemoChonk-Nano-95B-A7B-Preview-UD-Q4_K_XL-00001-of-00002.gguf"
SECOND = "NemoChonk-Nano-95B-A7B-Preview-UD-Q4_K_XL-00002-of-00002.gguf"
MTP = "mtp-NemoChonk-Nano-95B-A7B-Preview-Q8_0.gguf"
MMPROJ = "mmproj-BF16.gguf"


@dataclass(frozen=True)
class Components:
    model: Path
    mtp: Path
    mmproj: Path


def _file(path: Path, label: str) -> Path:
    path = path.expanduser().absolute()
    if not path.is_file() or path.suffix.lower() != ".gguf":
        raise ValueError(f"{label} must be an existing GGUF file: {path}")
    return path


def _one(paths, label):
    # Keep logical filenames when a Hub snapshot points at content-addressed blobs.
    found = list({p.resolve(): p.absolute() for p in paths if p.is_file()}.values())
    if not found:
        raise ValueError(f"Missing {label}; provide its explicit path.")
    if len(found) != 1:
        raise ValueError(f"Ambiguous {label}; provide its explicit path: " + ", ".join(map(str, sorted(found))))
    return found[0]


def resolve(model: str, mtp_model: str | None = None, mmproj: str | None = None) -> Components:
    """Resolve a Nano model directory or its first split and both sidecars.

    Stay inside the selected model repository. In particular never take a
    generically named vision projector from another model.
    """
    selected = Path(model).expanduser().absolute()
    if selected.is_dir():
        first = _one((selected / MODEL, selected / "UD-Q4_K_XL" / MODEL), "first Nano Q4_K_XL split")
    else:
        first = _file(selected, "Model")
        if first.name.lower() != MODEL.lower():
            raise ValueError("Select the first NemoChonk Nano UD-Q4_K_XL split.")
    _file(first.with_name(SECOND), "Second Nano split")

    folder = first.parent
    parent = folder.parent
    root = parent if folder.name.casefold() == "ud-q4_k_xl" else folder
    dirs = list(dict.fromkeys([folder, root, root / "MTP", root / "mmproj", root / "vision"]))

    def sidecar(explicit, name, label):
        return _file(Path(explicit), label) if explicit is not None else _one((d / name for d in dirs), label)

    parts = Components(first, sidecar(mtp_model, MTP, "MTP model"), sidecar(mmproj, MMPROJ, "vision projector"))
    paths = (parts.model, parts.model.with_name(SECOND), parts.mtp, parts.mmproj)
    if len({p.resolve() for p in paths}) != 4:
        raise ValueError("Model components must be four distinct files.")
    for path in paths:
        with path.open("rb") as f:
            if f.read(4) != b"GGUF":
                raise ValueError(f"Bad GGUF header: {path.name}")
    return parts


def command(exe, parts: Components, port: int, alias: str, context: int) -> list[str]:
    """Build an argv vector without a shell or public network listener."""
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("Port must be an integer from 1 to 65535.")
    if type(context) is not int or context <= 0:
        raise ValueError("Context must be a positive integer.")
    if not isinstance(alias, str) or not alias.strip():
        raise ValueError("A nonempty served model alias is required.")
    if not str(exe).strip():
        raise ValueError("A Gufo executable is required.")
    return [str(exe), "serve", "--host", "127.0.0.1", "--port", str(port),
            "llm", "--model", str(parts.model), "--served-model-name", alias,
            "--sessions", "1", "--context", str(context), "--speculative", "mtp",
            "--mtp-model", str(parts.mtp), "--mmproj", str(parts.mmproj)]
