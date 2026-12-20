"""Verify the Test38 Studio archive. Reuse its native build and dependency gates."""
import importlib.util, io, json, os, shutil, subprocess, sys, zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("build33",here.parent/"test33/build.py")
b=importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
base=b.base
from build import work,src,pkg,digest,require,verify,safe,entry,canonical
folder=b.folder=base.folder=work/"Test39 Studio"
parent="7b9bce0689b58b3fad0c21782a529bf6281493e87e216337c49c83cc7c0338db"
inner="6fa4af48b68a212d875ab373ed2801cf9ff5688aec7e7dbed81ee54062e03a75"

def unpack():
    path=work/"parent38.zip"
    with path.open("xb") as out:
        subprocess.run(["gh","api","repos/Griggelor/Qwen4-Rulith/actions/artifacts/17336557282/zip"],stdout=out,check=True)
    require(digest(path.read_bytes())==parent,"outer digest")
    with zipfile.ZipFile(path) as z:
        name=pkg.NAME.replace("27.2","38")
        require(z.namelist()==[name],"outer inventory")
        raw=z.read(name)
    require(digest(raw)==inner,"inner digest")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        old=z.read("portable-manifest.json")
        m=json.loads(old)
        require(m["test_id"]=="Test38" and len(m["files"])==596 and len(z.namelist())==597,"inventory")
        folder.mkdir()
        for rel,r in m["files"].items():
            data=z.read(rel)
            verify(data,r)
            f=folder/safe(rel)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)
        (folder/"licenses/test38-manifest.json").write_bytes(old)
    print("Test38 PASS",inner)

def package():
    prev=json.loads((work/"source38.json").read_bytes())["files"]
    info=json.loads((work/"source39.json").read_bytes())
    new=info["files"]
    pinned=json.loads((folder/"licenses/test38-source.json").read_bytes())["files"]
    require(prev==pinned,"Test38 source drift")
    require({p for p in new if prev.get(p)!=new[p]}==set(info["test39_delta"]), "source scope")
    for p,r in new.items(): verify((src/p).read_bytes(),r)
    binary=(folder/"hip"/base.dll).read_bytes()
    require(all(x in binary for x in (b"Q4R_FAMILY33",b"Q4R_GATE32",b"Q4R_RESULT32",b"Q4R_LOOKUP32",b"Q4R_WIDE34",b"Q4R_CHOICE34",b"Q4R_AUTO35",b"Q4R_NANO36",b"Q4R_TOTAL36",b"Q4R_ROUND36",b"Q4R_MUSE36")),"diagnostics")
    shutil.copyfile(work/"source39.json",folder/"licenses/test39-source.json")
    shutil.copyfile(here/"START_HIER.txt",folder/"START_HIER.txt")
    core=(folder/"hip/llama.dll").read_bytes()
    require(b"Q4R_NANO34" in core and b"Q4R_NANO_GATHER34" in core and b"Q4R_NANO_STORE34" in core,"graph markers")
    require(b"Q4R_NANO34" in (folder/"hip/llama-common.dll").read_bytes(),"draft marker")
    require(all(tag in core for tag in (b"Q4R_CROP35", b"Q4R_GRAPH35", b"Q4R_PHASE35",
            b"Q4R_NANO_CROP35", b"Q4R_MUSE_CROP35", b"inkling2", b"Q4R_NANO_STORE_HEAD36", b"Q4R_SHAPE36")), "missing Test39 core")
    require(all(x in (folder/"hip/llama-common.dll").read_bytes() for x in (b"Q4R_MUSE35",b"Q4R_MUSE36 borrowed=")), "missing Muse selector")
    require(b"Q4R_CHAT37" in binary and b"Q4R_MUSE_PACK37 active=1" in core and
            b"Q4R_MUSE_ANCHOR37" in core, "missing Test39 code")
    require(b"TEST_ONLY_36" not in (folder/"hip/llama-common.dll").read_bytes(),"test-only DLL")
    require(all(x in binary for x in (b"Q4R_NANO38",b"Q4R_MUSE38_LIMIT",b"Q4R_LEX38")), "Test39 server markers")
    require(b"Q4R_PHASE38" in core and b"Q4R_MUSE38_PREFIX" in core, "Test39 graph markers")
    require(b"Q4R_MAX38" in (folder/"hip/llama-common.dll").read_bytes(), "Test39 parser marker")
    require(all(x in binary for x in (b"Q4R_MUSE39_LEARN",b"Q4R_MUSE39_LIMIT",b"Q4R_MUSE_CHAT39",
            b"Q4R_PREFILL39",b"Q4R_NANO39")), "Test39 server markers")
    require(b"Q4R_GRAPH_REUSE39" in core and b"Q4R_MUSE_STORE39" in core, "Test39 graph markers")
    checks=pkg.qualify(folder)
    records={p.relative_to(folder).as_posix():entry(p,"Test39") for p in folder.rglob("*") if p.is_file()}
    old=json.loads((folder/"licenses/test38-manifest.json").read_bytes())["files"]
    changed={k for k in old if old[k]["sha256"]!=records[k]["sha256"]}
    needed={"hip/"+base.dll,"hip/llama-common.dll","hip/llama.dll","START_HIER.txt"}
    require(needed<=changed<=needed|{"hip/mtmd.dll"},"unexpected payload delta")
    require(set(records)-set(old)=={"licenses/test38-manifest.json","licenses/test39-source.json"},"inventory")
    manifest=canonical(dict(test_id="Test39",package_commit=os.environ["GITHUB_SHA"],
        sources=dict(parent=inner,source="licenses/test39-source.json"),checks=checks,files=records,experimental=True))
    archive=work/pkg.NAME.replace("27.2","39")
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel in sorted(records):z.write(folder/rel,rel)
        z.writestr("portable-manifest.json",manifest)
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist())==len(records)+1 and z.read("portable-manifest.json")==manifest,"archive")
        for rel,r in records.items():verify(z.read(rel),r)
    print("Test39 archive PASS",len(records),entry(archive,"Test39"))

if __name__=="__main__":
    if sys.argv[1]=="unpack":unpack()
    else:
        native = b.relink
        args = []
        def capture(build, env):
            native(build, env)
            args.append((Path(build).resolve(), env))
        b.relink = capture
        b.compile_server()
        os.chdir(base.ROOT)
        package()
        if sys.argv[1]=="build":
            sys.path.insert(0,str(here.parents[1]/"verification/test36"))
            from synthetic import fixture
            fixture(*args[0],src,folder,b.recipe/"toolchain/ninja.exe",base.dll)
            for p,r in json.loads((work/"source39.json").read_bytes())["files"].items():
                verify((src/p).read_bytes(),r)
            print("Isolated synthetic server prepared, all production sources verified")
