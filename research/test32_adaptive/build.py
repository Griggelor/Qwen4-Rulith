"""Preserve the frozen Test31 portable and relink only HIP common and server."""
import io,json,os,shutil,subprocess,sys,zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"test30_rate"))
import build as base
from build import work,src,pkg,digest,require,verify,safe,entry,canonical

folder=base.folder=work/"Test32 Studio"
parent="0f9c398833491011c68a545397a003b58a78b3d0905390c723e5e47a2c0b48d0"
inner="5966faef96fcb2e2525f5aa8592df9fb496bd634c93a2bf79de0b367f27968fc"

def unpack():
    path=work/"parent31.zip"
    with path.open("xb") as out:
        subprocess.run(["gh","api","repos/Griggelor/Qwen4-Rulith/actions/artifacts/17208663998/zip"],stdout=out,check=True)
    require(digest(path.read_bytes())==parent,"outer digest")
    with zipfile.ZipFile(path) as z:
        name=pkg.NAME.replace("27.2","31")
        require(z.namelist()==[name],"outer inventory")
        raw=z.read(name)
    require(digest(raw)==inner,"inner digest")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        old=z.read("portable-manifest.json")
        m=json.loads(old)
        require(m["test_id"]=="Test31" and len(m["files"])==581 and len(z.namelist())==582,"inventory")
        folder.mkdir()
        for rel,r in m["files"].items():
            data=z.read(rel)
            verify(data,r)
            f=folder/safe(rel)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)
        (folder/"licenses/test31-manifest.json").write_bytes(old)
    print("Test31 PASS",inner)

def package():
    prev=json.loads((work/"source30.json").read_bytes())["files"]
    new=json.loads((work/"source32.json").read_bytes())["files"]
    pinned=json.loads((folder/"licenses/test30-source.json").read_bytes())["files"]
    require(prev==pinned,"Test30 source drift")
    require(new.keys()==prev.keys() and {p for p in new if prev[p]!=new[p]}==
            {"tools/server/server-context.cpp","common/speculative.h","common/speculative.cpp"},"source scope")
    for p,r in new.items(): verify((src/p).read_bytes(),r)
    binary=(folder/"hip"/base.dll).read_bytes()
    require(all(x in binary for x in (b"Q4R_GATE32",b"Q4R_RESULT32",b"Q4R_LOOKUP32")),"diagnostics")
    shutil.copyfile(work/"source32.json",folder/"licenses/test32-source.json")
    shutil.copyfile(here/"START_HIER.txt",folder/"START_HIER.txt")
    checks=pkg.qualify(folder)
    records={p.relative_to(folder).as_posix():entry(p,"Test32") for p in folder.rglob("*") if p.is_file()}
    old=json.loads((folder/"licenses/test31-manifest.json").read_bytes())["files"]
    require({k for k in old if old[k]["sha256"]!=records[k]["sha256"]}==
            {"hip/"+base.dll,"hip/llama-common.dll","START_HIER.txt"},"unexpected payload delta")
    require(set(records)-set(old)=={"licenses/test31-manifest.json","licenses/test32-source.json"},"inventory")
    manifest=canonical(dict(test_id="Test32",package_commit=os.environ["GITHUB_SHA"],
        sources=dict(parent=inner,source="licenses/test32-source.json"),checks=checks,files=records,experimental=True))
    archive=work/pkg.NAME.replace("27.2","32")
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel in sorted(records):z.write(folder/rel,rel)
        z.writestr("portable-manifest.json",manifest)
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist())==len(records)+1 and z.read("portable-manifest.json")==manifest,"archive")
        for rel,r in records.items():verify(z.read(rel),r)
    print("Test32 archive PASS",len(records),entry(archive,"Test32"))

if __name__=="__main__":
    if sys.argv[1]=="unpack":unpack()
    else:
        base.compile_server()
        os.chdir(base.ROOT)
        package()
