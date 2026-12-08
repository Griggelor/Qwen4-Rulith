"""Resolve the Windows LLVM OpenMP runtime for a local packaging audit only."""
import os
from pathlib import Path

OPENMP = "libomp140.x86_64.dll"
SUBDIR = "Microsoft.VC143.OpenMP.LLVM"


def resolve_openmp(vs_redist, program_roots=None):
    """Return (path, origin, audit_only). Never use PATH or System32 as a source."""
    p = vs_redist(OPENMP, SUBDIR)
    if p:
        p = Path(p)
        if p.is_file() and not any(part.lower() == "debug_nonredist" for part in p.parts):
            return p, "VS redistributable candidate", False

    if program_roots is None:
        program_roots = [Path(os.environ[key]) for key in
                         ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432")
                         if os.environ.get(key)]
    pattern = ("Microsoft Visual Studio/2022/*/VC/Redist/MSVC/*/"
               "debug_nonredist/x64/" + SUBDIR + "/" + OPENMP)
    candidates = set()
    for root in program_roots:
        for path in Path(root).glob(pattern):
            version = path.parents[3].name
            if path.is_file() and all(part.isdigit() for part in version.split(".")):
                candidates.add(path)

    if not candidates:
        return None, "OpenMP runtime not found", False
    # Prefer the highest numeric toolset version, with deterministic tie breaking.
    p = max(candidates, key=lambda x: (
        tuple(int(v) for v in x.parents[3].name.split(".")), str(x).lower(), str(x)))
    return p, "VS debug_nonredist (audit only): " + p.parents[3].name, True


def staging_state(problems, audit_only):
    if problems:
        return "INCOMPLETE"
    return "STAGED_AUDIT_ONLY" if audit_only else "STAGED_NOT_RELEASED"
