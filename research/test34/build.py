"""Verify the Test33 Studio archive. Reuse its native build and dependency gates."""
import importlib.util, io, json, os, shutil, subprocess, sys, zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("build33",here.parent/"test33/build.py")
b=importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
base=b.base
from build import work,src,pkg,digest,require,verify,safe,entry,canonical
folder=b.folder=base.folder=work/"Test34 Studio"
parent="b45c160e8599cd11e7bdc8ae5f43edf1443f6ec79d665b9bf60b28b81d0db462"
inner="de87b5c4d6ddf728b13be6b04cb79aa48091aae14f5b2f26eeb9af7e8b255c67"

def unpack():
    path=work/"parent33.zip"
    with path.open("xb") as out:
        subprocess.run(["gh","api","repos/Griggelor/Qwen4-Rulith/actions/artifacts/17254502598/zip"],stdout=out,check=True)
    require(digest(path.read_bytes())==parent,"outer digest")
    with zipfile.ZipFile(path) as z:
        name=pkg.NAME.replace("27.2","33")
        require(z.namelist()==[name],"outer inventory")
        raw=z.read(name)
    require(digest(raw)==inner,"inner digest")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        old=z.read("portable-manifest.json")
        m=json.loads(old)
        require(m["test_id"]=="Test33" and len(m["files"])==586 and len(z.namelist())==587,"inventory")
        folder.mkdir()
        for rel,r in m["files"].items():
            data=z.read(rel)
            verify(data,r)
            f=folder/safe(rel)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)
        (folder/"licenses/test33-manifest.json").write_bytes(old)
    print("Test33 PASS",inner)

def package():
    prev=json.loads((work/"source33.json").read_bytes())["files"]
    info=json.loads((work/"source34.json").read_bytes())
    new=info["files"]
    pinned=json.loads((folder/"licenses/test33-source.json").read_bytes())["files"]
    require(prev==pinned,"Test33 source drift")
    require({p for p in new if prev.get(p)!=new[p]}==set(info["test34_delta"]), "source scope")
    for p,r in new.items(): verify((src/p).read_bytes(),r)
    binary=(folder/"hip"/base.dll).read_bytes()
    require(all(x in binary for x in (b"Q4R_FAMILY33",b"Q4R_GATE32",b"Q4R_RESULT32",b"Q4R_LOOKUP32",b"Q4R_WIDE34",b"Q4R_CHOICE34")),"diagnostics")
    shutil.copyfile(work/"source34.json",folder/"licenses/test34-source.json")
    shutil.copyfile(here/"START_HIER.txt",folder/"START_HIER.txt")
    core=(folder/"hip/llama.dll").read_bytes()
    require(b"Q4R_NANO34" in core and b"Q4R_NANO_GATHER34" in core and b"Q4R_NANO_STORE34" in core,"graph markers")
    require(b"Q4R_NANO34" in (folder/"hip/llama-common.dll").read_bytes(),"draft marker")
    checks=pkg.qualify(folder)
    records={p.relative_to(folder).as_posix():entry(p,"Test34") for p in folder.rglob("*") if p.is_file()}
    old=json.loads((folder/"licenses/test33-manifest.json").read_bytes())["files"]
    changed={k for k in old if old[k]["sha256"]!=records[k]["sha256"]}
    needed={"hip/"+base.dll,"hip/llama-common.dll","hip/llama.dll","START_HIER.txt"}
    require(needed<=changed<=needed|{"hip/mtmd.dll"},"unexpected payload delta")
    require(set(records)-set(old)=={"licenses/test33-manifest.json","licenses/test34-source.json"},"inventory")
    manifest=canonical(dict(test_id="Test34",package_commit=os.environ["GITHUB_SHA"],
        sources=dict(parent=inner,source="licenses/test34-source.json"),checks=checks,files=records,experimental=True))
    archive=work/pkg.NAME.replace("27.2","34")
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel in sorted(records):z.write(folder/rel,rel)
        z.writestr("portable-manifest.json",manifest)
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist())==len(records)+1 and z.read("portable-manifest.json")==manifest,"archive")
        for rel,r in records.items():verify(z.read(rel),r)
    print("Test34 archive PASS",len(records),entry(archive,"Test34"))

if __name__=="__main__":
    if sys.argv[1]=="unpack":unpack()
    else:
        b.compile_server()
        os.chdir(base.ROOT)
        package()
