"""Verify the Test34 Studio archive. Reuse its native build and dependency gates."""
import importlib.util, io, json, os, shutil, subprocess, sys, zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("build33",here.parent/"test33/build.py")
b=importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
base=b.base
from build import work,src,pkg,digest,require,verify,safe,entry,canonical
folder=b.folder=base.folder=work/"Test35 Studio"
parent="3108db1678ced75587dac94b500253ac423d4154b12b99ab457cef8f90875463"
inner="119a4cf1d1c07ab4e0e66aee0376a08956c04095c0d756a4afe4481825360533"

def unpack():
    path=work/"parent34.zip"
    with path.open("xb") as out:
        subprocess.run(["gh","api","repos/Griggelor/Qwen4-Rulith/actions/artifacts/17277195672/zip"],stdout=out,check=True)
    require(digest(path.read_bytes())==parent,"outer digest")
    with zipfile.ZipFile(path) as z:
        name=pkg.NAME.replace("27.2","34")
        require(z.namelist()==[name],"outer inventory")
        raw=z.read(name)
    require(digest(raw)==inner,"inner digest")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        old=z.read("portable-manifest.json")
        m=json.loads(old)
        require(m["test_id"]=="Test34" and len(m["files"])==588 and len(z.namelist())==589,"inventory")
        folder.mkdir()
        for rel,r in m["files"].items():
            data=z.read(rel)
            verify(data,r)
            f=folder/safe(rel)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)
        (folder/"licenses/test34-manifest.json").write_bytes(old)
    print("Test34 PASS",inner)

def package():
    prev=json.loads((work/"source34.json").read_bytes())["files"]
    info=json.loads((work/"source35.json").read_bytes())
    new=info["files"]
    pinned=json.loads((folder/"licenses/test34-source.json").read_bytes())["files"]
    require(prev==pinned,"Test34 source drift")
    require({p for p in new if prev.get(p)!=new[p]}==set(info["test35_delta"]), "source scope")
    for p,r in new.items(): verify((src/p).read_bytes(),r)
    binary=(folder/"hip"/base.dll).read_bytes()
    require(all(x in binary for x in (b"Q4R_FAMILY33",b"Q4R_GATE32",b"Q4R_RESULT32",b"Q4R_LOOKUP32",b"Q4R_WIDE34",b"Q4R_CHOICE34",b"Q4R_AUTO35")),"diagnostics")
    shutil.copyfile(work/"source35.json",folder/"licenses/test35-source.json")
    shutil.copyfile(here/"START_HIER.txt",folder/"START_HIER.txt")
    core=(folder/"hip/llama.dll").read_bytes()
    require(b"Q4R_NANO34" in core and b"Q4R_NANO_GATHER34" in core and b"Q4R_NANO_STORE34" in core,"graph markers")
    require(b"Q4R_NANO34" in (folder/"hip/llama-common.dll").read_bytes(),"draft marker")
    require(all(tag in core for tag in (b"Q4R_CROP35", b"Q4R_GRAPH35", b"Q4R_PHASE35",
            b"Q4R_NANO_CROP35", b"Q4R_MUSE_CROP35")), "missing Test35 core")
    require(b"Q4R_MUSE35" in (folder/"hip/llama-common.dll").read_bytes(), "missing Muse selector")
    checks=pkg.qualify(folder)
    records={p.relative_to(folder).as_posix():entry(p,"Test35") for p in folder.rglob("*") if p.is_file()}
    old=json.loads((folder/"licenses/test34-manifest.json").read_bytes())["files"]
    changed={k for k in old if old[k]["sha256"]!=records[k]["sha256"]}
    needed={"hip/"+base.dll,"hip/llama-common.dll","hip/llama.dll","START_HIER.txt"}
    require(needed<=changed<=needed|{"hip/mtmd.dll"},"unexpected payload delta")
    require(set(records)-set(old)=={"licenses/test34-manifest.json","licenses/test35-source.json"},"inventory")
    manifest=canonical(dict(test_id="Test35",package_commit=os.environ["GITHUB_SHA"],
        sources=dict(parent=inner,source="licenses/test35-source.json"),checks=checks,files=records,experimental=True))
    archive=work/pkg.NAME.replace("27.2","35")
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel in sorted(records):z.write(folder/rel,rel)
        z.writestr("portable-manifest.json",manifest)
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist())==len(records)+1 and z.read("portable-manifest.json")==manifest,"archive")
        for rel,r in records.items():verify(z.read(rel),r)
    print("Test35 archive PASS",len(records),entry(archive,"Test35"))

if __name__=="__main__":
    if sys.argv[1]=="unpack":unpack()
    else:
        b.compile_server()
        os.chdir(base.ROOT)
        package()
