"""Verify the Test37 Studio archive. Reuse its native build and dependency gates."""
import importlib.util, io, json, os, shutil, subprocess, sys, zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("build33",here.parent/"test33/build.py")
b=importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
base=b.base
from build import work,src,pkg,digest,require,verify,safe,entry,canonical
folder=b.folder=base.folder=work/"Test38 Studio"
parent="7a115a339a62e5279b342cd3db970a4a8d05d769fd391711d5aaead3f9e0ed70"
inner="add7e33c9ac15e13fbacdb47e56f9bc98871b757a01e59af7725bed9a74e2990"

def unpack():
    path=work/"parent37.zip"
    with path.open("xb") as out:
        subprocess.run(["gh","api","repos/Griggelor/Qwen4-Rulith/actions/artifacts/17326865356/zip"],stdout=out,check=True)
    require(digest(path.read_bytes())==parent,"outer digest")
    with zipfile.ZipFile(path) as z:
        name=pkg.NAME.replace("27.2","37")
        require(z.namelist()==[name],"outer inventory")
        raw=z.read(name)
    require(digest(raw)==inner,"inner digest")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        old=z.read("portable-manifest.json")
        m=json.loads(old)
        require(m["test_id"]=="Test37" and len(m["files"])==594 and len(z.namelist())==595,"inventory")
        folder.mkdir()
        for rel,r in m["files"].items():
            data=z.read(rel)
            verify(data,r)
            f=folder/safe(rel)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)
        (folder/"licenses/test37-manifest.json").write_bytes(old)
    print("Test37 PASS",inner)

def package():
    prev=json.loads((work/"source37.json").read_bytes())["files"]
    info=json.loads((work/"source38.json").read_bytes())
    new=info["files"]
    pinned=json.loads((folder/"licenses/test37-source.json").read_bytes())["files"]
    require(prev==pinned,"Test37 source drift")
    require({p for p in new if prev.get(p)!=new[p]}==set(info["test38_delta"]), "source scope")
    for p,r in new.items(): verify((src/p).read_bytes(),r)
    binary=(folder/"hip"/base.dll).read_bytes()
    require(all(x in binary for x in (b"Q4R_FAMILY33",b"Q4R_GATE32",b"Q4R_RESULT32",b"Q4R_LOOKUP32",b"Q4R_WIDE34",b"Q4R_CHOICE34",b"Q4R_AUTO35",b"Q4R_NANO36",b"Q4R_TOTAL36",b"Q4R_ROUND36",b"Q4R_MUSE36")),"diagnostics")
    shutil.copyfile(work/"source38.json",folder/"licenses/test38-source.json")
    shutil.copyfile(here/"START_HIER.txt",folder/"START_HIER.txt")
    core=(folder/"hip/llama.dll").read_bytes()
    require(b"Q4R_NANO34" in core and b"Q4R_NANO_GATHER34" in core and b"Q4R_NANO_STORE34" in core,"graph markers")
    require(b"Q4R_NANO34" in (folder/"hip/llama-common.dll").read_bytes(),"draft marker")
    require(all(tag in core for tag in (b"Q4R_CROP35", b"Q4R_GRAPH35", b"Q4R_PHASE35",
            b"Q4R_NANO_CROP35", b"Q4R_MUSE_CROP35", b"inkling2", b"Q4R_NANO_STORE_HEAD36", b"Q4R_SHAPE36")), "missing Test38 core")
    require(all(x in (folder/"hip/llama-common.dll").read_bytes() for x in (b"Q4R_MUSE35",b"Q4R_MUSE36 borrowed=")), "missing Muse selector")
    require(b"Q4R_CHAT37" in binary and b"Q4R_MUSE_PACK37 active=1" in core and
            b"Q4R_MUSE_ANCHOR37" in core, "missing Test38 code")
    require(b"TEST_ONLY_36" not in (folder/"hip/llama-common.dll").read_bytes(),"test-only DLL")
    require(all(x in binary for x in (b"Q4R_NANO38",b"Q4R_MUSE38_LIMIT",b"Q4R_LEX38")), "Test38 server markers")
    require(b"Q4R_PHASE38" in core and b"Q4R_MUSE38_PREFIX" in core, "Test38 graph markers")
    require(b"Q4R_MAX38" in (folder/"hip/llama-common.dll").read_bytes(), "Test38 parser marker")
    checks=pkg.qualify(folder)
    records={p.relative_to(folder).as_posix():entry(p,"Test38") for p in folder.rglob("*") if p.is_file()}
    old=json.loads((folder/"licenses/test37-manifest.json").read_bytes())["files"]
    changed={k for k in old if old[k]["sha256"]!=records[k]["sha256"]}
    needed={"hip/"+base.dll,"hip/llama-common.dll","hip/llama.dll","START_HIER.txt"}
    require(needed<=changed<=needed|{"hip/mtmd.dll"},"unexpected payload delta")
    require(set(records)-set(old)=={"licenses/test37-manifest.json","licenses/test38-source.json"},"inventory")
    manifest=canonical(dict(test_id="Test38",package_commit=os.environ["GITHUB_SHA"],
        sources=dict(parent=inner,source="licenses/test38-source.json"),checks=checks,files=records,experimental=True))
    archive=work/pkg.NAME.replace("27.2","38")
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel in sorted(records):z.write(folder/rel,rel)
        z.writestr("portable-manifest.json",manifest)
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist())==len(records)+1 and z.read("portable-manifest.json")==manifest,"archive")
        for rel,r in records.items():verify(z.read(rel),r)
    print("Test38 archive PASS",len(records),entry(archive,"Test38"))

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
            for p,r in json.loads((work/"source38.json").read_bytes())["files"].items():
                verify((src/p).read_bytes(),r)
            print("Isolated synthetic server prepared, all production sources verified")
