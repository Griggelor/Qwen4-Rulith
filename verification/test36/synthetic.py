"""Recompile only the DFlash contract for a synthetic, non-distributable test.

Called AFTER building and auditing the production ZIP. Never writes to that
archive or portable directory. The compiled test DLL is confined to the build
tree and a disposable copy. No switch for this exists in the shipped engine.
"""
from pathlib import Path
import shutil
import subprocess


def fixture(build, env, src, folder, ninja, dll):
    def edit(text, old, new):
        if text.count(old)!=1:
            raise ValueError("fixture source drift " + old)
        return text.replace(old, new)

    head = src/"common/muse35.h"
    spec = src/"common/speculative.cpp"
    saved = spec.read_bytes()
    contract = head.read_text(encoding="utf-8")
    # Substitute shapes in an isolated header with the same predicates.
    for old, new in [
        ("2, 14, 26, 38, 50", "0, 1, 2, 3, 3"),
        ("target_layers == 52", "target_layers == 4"), ("target_embd == 6656", "target_embd == 64"),
        ("target_heads == 32", "target_heads == 4"), ("draft_embd == 6656", "draft_embd == 64"),
        ("draft_heads == 32", "draft_heads == 4"), ("draft_kv_heads == 8", "draft_kv_heads == 2"),
        ("c.block == 16", "c.block == 4"), ("c.top_k == 16", "c.top_k == 4"),
        ("target_vocab == 202048", "target_vocab == 272"), ("mask == 201818", "mask == 3"),
    ]:
        contract=edit(contract,old,new)
    temp_header = head.with_name("test36_tiny_only.h")
    modified = edit(saved.decode(), '#include "muse35.h"', '#include "test36_tiny_only.h"')
    modified = edit(modified, 'meta_is("dflash.selector_rank", "256")','meta_is("dflash.selector_rank", "8")')
    modified = edit(modified, "Q4R_MUSE35 version=1 admitted=1", "TEST_ONLY_36 Q4R_MUSE35 version=1 admitted=1")
    if temp_header.exists():
        raise ValueError("test-only header already exists")
    try:
        temp_header.write_bytes(contract.encode())
        spec.write_bytes(modified.encode())
        subprocess.run([str(ninja),"-C",str(build),"-f","server.ninja","-j","3","llama-common"],env=env,check=True)
        lib = (build/"bin/llama-common.dll").read_bytes()
        if b"TEST_ONLY_36" not in lib or b"TEST_ONLY_36" in (folder/"hip/llama-common.dll").read_bytes():
            raise ValueError("synthetic isolation failed")
        dest=folder.parent/"synthetic36"
        # The portable launcher verifies its sibling rocBLAS bundle even in
        # CPU mode. Keep the exact directory layout and isolate the test DLL.
        shutil.copytree(folder, dest)
        if not (dest/".kpack").is_dir():
            raise ValueError("isolated launcher missing sibling runtime")
        (dest/"hip/llama-common.dll").write_bytes(lib)
        if not (dest/"hip"/dll).is_file():
            raise ValueError("missing server")
    finally:
        spec.write_bytes(saved)
        temp_header.unlink(missing_ok=True)
