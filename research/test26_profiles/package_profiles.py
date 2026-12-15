"""Derive complete preselected profile packages from the exact qualified Test26 parent.

All original DLLs, kernel packs, licenses and PathFix bytes remain unchanged.
Actual Windows PE, hostile-path, and 50 native synthetic-header checks precede
archive creation. This is diagnostic packaging, not GPU or Studio validation.
"""
import argparse,copy,hashlib,json,os,re,shutil,stat,subprocess,sys,tempfile,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"portable"))
from package_portable import safe,sha,verify,entry,check_pe,smoke_environment
from profile_probe import probe_native
from test05_pathfix import LAUNCHER

EXE="hip/llama-server.exe"
CHILD="hip/q4r-pathfix.exe"
CONFIG="hip/q4r-profile.txt"
PARENT_MANIFEST="licenses/profile-parent-manifest.json"
WRAPPER_NOTICE="licenses/profile-wrapper-provenance.json"
ALLOWED={"auto-mtp": False}
SOURCE_FILES=("launcher.cpp","profiles.hpp","CMakeLists.txt","test_policy.cpp","fixture.cpp","test_native.py")
def read(path):return json.loads(path.read_text(encoding="utf-8-sig"))
def canonical(obj):return (json.dumps(obj,indent=2,sort_keys=True,ensure_ascii=True)+"\n").encode()
def archive_id(path):
    with path.open("rb") as f:return {"sha256":hashlib.file_digest(f,"sha256").hexdigest(),"bytes":path.stat().st_size}
def validate_pin(pin):
    if (pin["schema"]!=1 or pin["profiles"]!=list(ALLOWED)
        or pin["base_workflow"]!=".github/workflows/windows-test26-portable.yml"
        or pin["launcher_workflow"]!=".github/workflows/test26-profile-launcher.yml"
        or pin["base_artifact"]!="Qwen4-Rulith_Portable_gfx1151_Test26"
        or pin["base_member"]!=pin["base_artifact"]+".zip"):
        raise ValueError("unexpected source pin")
    for k in ("base_commit","engine_commit","launcher_commit"):
        if not re.fullmatch(r"[0-9a-f]{40}",pin[k]):raise ValueError("invalid commit")
    if not re.fullmatch(r"[0-9a-f]{64}",pin["source_sha256"]):raise ValueError("invalid source hash")
    for k in ("base_run","launcher_run"):
        if type(pin[k]) is not int or pin[k]<=0:raise ValueError("invalid run")
def unpack_parent(outer,identity,pin,inner,root):
    validate_pin(pin)
    if (type(identity["id"]) is not int or identity["id"]<=0 or type(identity["bytes"]) is not int
        or not 0<identity["bytes"]<=512*1024**2
        or not re.fullmatch(r"[0-9a-f]{64}",identity["sha256"])
        or archive_id(outer)!={k:identity[k] for k in ("bytes","sha256")}):
        raise ValueError("outer archive identity mismatch")
    with zipfile.ZipFile(outer) as z:
        if z.namelist()!=[pin["base_member"]] or not 0<z.infolist()[0].file_size<=512*1024**2:
            raise ValueError("outer inventory mismatch")
        with z.open(pin["base_member"]) as src,inner.open("xb") as dst:shutil.copyfileobj(src,dst)
    with zipfile.ZipFile(inner) as z:
        infos=z.infolist()
        names=[x.filename for x in infos]
        if len(names)!=len(set(n.lower() for n in names)) or sum(x.file_size for x in infos)>768*1024**2:
            raise ValueError("parent inventory limit")
        for x in infos:
            safe(x.filename)
            if x.is_dir() or stat.S_ISLNK(x.external_attr>>16):raise ValueError("unsafe parent member")
        raw=z.read("portable-manifest.json")
        m=json.loads(raw)
        if (m.get("test_id")!="Test26" or m.get("state")!="PATHFIX_WINDOWS_SMOKE_PASS_NOT_GPU_TESTED"
            or m.get("engine_commit")!=pin["engine_commit"] or m.get("package_commit")!=pin["base_commit"]
            or m.get("gpu_test")!="NOT_RUN" or m.get("version_smoke",{}).get("state")!="PASS"
            or m.get("version_smoke",{}).get("hostile_catalog_override") is not True
            or m.get("profile_probe",{}).get("state")!="NATIVE_HEADER_PROFILE_PROBE_PASS"
            or len(m["profile_probe"]["cases"])!=50):
            raise ValueError("parent qualification identity mismatch")
        if set(names)!=set(m["files"])|{"portable-manifest.json"} or {CHILD,CONFIG,PARENT_MANIFEST,WRAPPER_NOTICE}&set(names):
            raise ValueError("parent file inventory mismatch")
        need={EXE,"hip/llama-server-impl.dll","hip/ggml-hip.dll",".kpack/blas_lib_gfx1151.kpack",
              "hip/rocblas/library/gfx1151/TensileLibrary_lazy_gfx1151.dat",
              "licenses/portable-policy.json","licenses/original-runtime-contract.json","START_HIER.txt"}
        if not need<=set(names):raise ValueError("missing mandatory runtime")
        policy=json.loads(z.read("licenses/portable-policy.json"))
        if (policy.get("test_id")!="Test26" or policy.get("engine_commit")!=pin["engine_commit"]
            or policy.get("research_source_sha256")!=pin["source_sha256"]
            or policy.get("artifact_id")!=m.get("engine_artifact")):
            raise ValueError("parent engine source mismatch")
        if m["pathfix"]["launcher_sha256"]!=LAUNCHER["sha256"]:raise ValueError("PathFix provenance mismatch")
        verify(z.read(EXE),LAUNCHER)
        root.mkdir()
        for rel,e in m["files"].items():
            data=z.read(rel);verify(data,e)
            path=root/safe(rel);path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as f:f.write(data)
    return raw,m,archive_id(inner)

def stage_profile(base,manifest_raw,manifest,profile,wrapper,wrapper_record,root,parent):
    if profile not in ALLOWED:raise ValueError("unknown profile")
    if archive_id(wrapper)!={k:wrapper_record[k] for k in ("sha256","bytes")}:
        raise ValueError("wrapper identity mismatch")
    shutil.copytree(base,root)
    records=copy.deepcopy(manifest["files"])
    (root/EXE).rename(root/CHILD)
    records[CHILD]=records.pop(EXE)
    def write(rel,data,origin):
        p=root/safe(rel);p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:f.write(data)
        records[rel]=entry(p,origin)
    write(EXE,wrapper.read_bytes(),"new native profile wrapper")
    write(CONFIG,(profile+"\n").encode(),"fixed isolated profile identifier")
    write(PARENT_MANIFEST,manifest_raw,"exact qualified Test26 parent manifest")
    write(WRAPPER_NOTICE,canonical(wrapper_record),"profile wrapper source/compiler and scope record")
    old_guide=(root/"START_HIER.txt").read_bytes()
    write("licenses/profile-parent-guide.txt",old_guide,"original operator guide")
    (root/"START_HIER.txt").unlink()
    write("START_HIER.txt",(
        "Qwen4-Rulith Test26 - isoliertes Diagnoseprofil "+profile+"\n\n"
        "ZIP komplett in einen eigenen Ordner entpacken, in Studio den Ordner hip waehlen. "
        ".kpack muss neben hip bleiben. Kein Skript, keine Installation, keine globale Umgebungsvariable. "
        "Das Profil ist fest vorbelegt. Nicht mit anderen Profilen oder dem bestehenden Backend vermischen. "
        "Zuerst Flash-Next EXL3 in einem langen Einzelchat mit mehr als 32k belegten Tokens testen. "
        "Ein Bild senden und anschliessend Text generieren lassen. MTP mit maximal 3 Vorschlaegen fuer Flash-Next oder wie bisher 2 fuer Qwen4 verwenden. Auto-MTP nutzt nur die verfuegbaren Tiefen. Kein DFlash dazu laden. "
        "Dasselbe Profil unterstuetzt Flash-Next Q4 GGUF und Qwen4 Q8_0. Der Text-Cache bleibt aktiv. "
        "family=2 steht fuer EXL3, family=3 fuer Q4 und family=1 fuer Qwen4 Fresh-Score. "
        "Bei abweichenden F16-Werten bleibt die jeweilige Schicht auf dem bisherigen Rechenweg. "
        "Bei Konflikt mit bereits gesetzten Experimentvariablen bricht der Starter ab.\n\n"
        "Q4R_TEST26_PROFILE belegt nur die Auswahl, nicht die GPU-Aktivierung. "
        "Q4R_POOL25_CHECK meldet den Vergleich, Q4R_POOL25_RUN den Einsatz. Q4R_ADAPT meldet die gewaehlte Tiefe. SCORE26 und MASK26 pruefen die neuen Rechenwege. Ein normales Serverlog reicht. "
        "Native Start-/Headerpruefung ist kein echter Modell-/GPU-Test. Test25 als Rueckfall behalten.\n").encode(),
        "profile operator guide")
    # Prove exact preserved payload, including every DLL, kpack and license.
    for rel,e in manifest["files"].items():
        if rel=="START_HIER.txt":continue
        dst=CHILD if rel==EXE else rel
        if records[dst]!=e:raise ValueError("original record drift")
        verify((root/safe(dst)).read_bytes(),e)
    data=copy.deepcopy(manifest)
    data.update(state="PROFILE_STAGED_NOT_GPU_TESTED",files=records,profile=profile,
                profile_graphs_off=ALLOWED[profile],profile_parent=parent,
                profile_wrapper=wrapper_record,gpu_test="NOT_RUN",
                parent_version_smoke=data.pop("version_smoke"),parent_profile_probe=data.pop("profile_probe"))
    return data

def smoke(root,data):
    contract=read(root/"licenses/original-runtime-contract.json")
    data["pe"]=check_pe(root/"hip",set(contract["external_imports"]))
    env=smoke_environment(os.environ)
    env["ROCBLAS_TENSILE_LIBPATH"]=str(root.resolve()/"deliberately-invalid-external")
    exe=(root/EXE).resolve()
    with tempfile.TemporaryDirectory(prefix="q4r-profile smoke ") as cwd:
        r=subprocess.run([str(exe),"--version"],cwd=cwd,env=env,capture_output=True,text=True,errors="replace",timeout=60)
    marker=f"Q4R_TEST26_PROFILE schema=1 selected={data['profile']} graphs_off={int(data['profile_graphs_off'])}"
    if (r.returncode or marker not in r.stderr or "version:" not in r.stdout+r.stderr
        or "Q4R_ROCBLAS_PATH schema=1 local=1 replaced=1" not in r.stderr):
        raise RuntimeError("actual PathFix/profile version smoke failed")
    data["version_smoke"]={"state":"PASS","profile_selection":True,"hostile_catalog_override":True}
    probes=probe_native(exe,env,moe=True,runtime=True,pair=True,integer=True,lowbit=True,embedded=True)
    if len(probes["cases"])!=50:raise ValueError("missing native profile cases")
    data["profile_probe"]=probes
    data["state"]="PROFILE_WRAPPER_WINDOWS_SMOKE_PASS_NOT_GPU_TESTED"
    data["limitations"]+=["New process wrapper and renamed PathFix child; actual Studio launch/cancel NOT_RUN",
                          "Selection does not prove GPU kernel dispatch or quality; no performance measurement"]

def finalize(root,data,archive):
    if data["state"]!="PROFILE_WRAPPER_WINDOWS_SMOKE_PASS_NOT_GPU_TESTED":
        raise ValueError("native profile smoke required")
    with (root/"portable-manifest.json").open("xb") as f:f.write(canonical(data))
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for p in sorted(root.rglob("*")):
            if p.is_file():z.write(p,p.relative_to(root).as_posix())
    with zipfile.ZipFile(archive) as z:
        if len(z.namelist())!=len(set(z.namelist())) or set(z.namelist())!=set(data["files"])|{"portable-manifest.json"}:
            raise ValueError("profile archive inventory mismatch")
        for rel,e in data["files"].items():verify(z.read(rel),e)
        if z.read("portable-manifest.json")!=canonical(data):raise ValueError("profile manifest mismatch")
    return archive_id(archive)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("outer","identity","pin","wrapper","wrapper-record","work","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    if os.name!="nt":raise ValueError("actual Windows qualification required")
    pin,ident,wr=read(a.pin),read(a.identity),read(a.wrapper_record)
    validate_pin(pin)
    if (wr.get("project_commit")!=pin["launcher_commit"] or wr.get("compiler")!=pin["compiler"]
        or wr.get("fixture_run")!=pin["launcher_run"] or wr.get("runtime")!="MSVC Release /MT"
        or set(wr.get("sources",{}))!=set(SOURCE_FILES)):
        raise ValueError("wrapper source or compiler mismatch")
    if a.work.exists() or a.out.exists():raise FileExistsError("new work and output required")
    a.work.mkdir(parents=True);a.out.mkdir(parents=True)
    raw,m,inner=unpack_parent(a.outer,ident,pin,a.work/"parent.zip",a.work/"base")
    parent={"run":pin["base_run"],"commit":pin["base_commit"],"artifact":ident,"inner":inner,"manifest_sha256":sha(raw)}
    result={}
    for profile in pin["profiles"]:
        root=a.work/profile
        d=stage_profile(a.work/"base",raw,m,profile,a.wrapper,wr,root,parent)
        smoke(root,d)
        name="Qwen4-Rulith_Portable_gfx1151_Test26-"+profile+".zip"
        result[profile]={"archive":name,**finalize(root,d,a.out/name),"manifest":d}
        shutil.rmtree(root)
        print("Q4R_PROFILE_PACKAGE PASS profile="+profile+" gpu=NOT_RUN studio=NOT_RUN",flush=True)
    (a.out/"profile-audit.json").write_bytes(canonical(result))
if __name__=="__main__":main()
