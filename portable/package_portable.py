"""Assemble a portable hip/ + sibling .kpack/ package from an audited engine artifact.

No engine recompilation. All ROCm/VC dependencies match the audited hashes.
The separately published LLVM OpenMP replaces the non-distributable VS copy.
"""
import argparse
import hashlib
import io
import json
import os
import re
import runpy
import shutil
import stat
import subprocess
import tarfile
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

OMP = "bin/hip/libomp140.x86_64.dll"
VC = {"msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"}
ROCM_DLLS = {"amd_comgr.dll", "amdhip64_7.dll", "hipblas.dll", "libhipblaslt.dll",
             "libtensilelite-host.dll", "origami.dll", "rocblas.dll", "rocm_kpack.dll", "rocsolver.dll"}
SDK_ASSET = re.compile(r"bin/hip/(rocblas|hipblaslt)/library/[A-Za-z0-9_./+-]+")
KPACK = re.compile(r"bin/\.kpack/(blas_lib|solver_lib)_gfx1151\.kpack")
OS_DLLS = {"kernel32.dll", "kernelbase.dll", "ntdll.dll", "advapi32.dll", "psapi.dll",
           "user32.dll", "shell32.dll", "ole32.dll", "version.dll", "msvcrt.dll", "ucrtbase.dll"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def entry(path, origin):
    with path.open("rb") as f:
        return {"sha256": hashlib.file_digest(f, "sha256").hexdigest(),
                "bytes": path.stat().st_size, "origin": origin}


def verify(data, expected):
    if len(data) != expected["bytes"] or sha(data) != expected["sha256"]:
        raise ValueError("size/hash mismatch")


def safe(rel):
    p = PurePosixPath(rel)
    if (p.as_posix() != rel or not p.parts or p.is_absolute()
            or any(x in (".", "..") or not re.fullmatch(r"[A-Za-z0-9_.+-]+", x)
                   or x.endswith(".") or re.match(r"(?i)^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)", x)
                   for x in p.parts)):
        raise ValueError("unsafe package path")
    return p


def layout(rel):
    p = safe(rel)
    if rel.startswith(("bin/hip/", "bin/.kpack/")):
        return PurePosixPath(*p.parts[1:])
    if rel.startswith("licenses/"):
        return p
    raise ValueError("unexpected payload path")


def source_for(rel, e, sdk, redist):
    p = safe(rel)
    if rel == OMP:
        raise ValueError("VS OpenMP must never be copied")
    if len(p.parts) == 3 and p.parts[:2] == ("bin", "hip"):
        if p.name in ROCM_DLLS and e["origin"] == "ROCm SDK":
            return sdk / "bin" / p.name
        if p.name in VC and e["origin"] == "VS redistributable":
            src = redist(p.name, "Microsoft.VC143.CRT")
            if src is None or "debug_nonredist" in str(src).lower():
                raise ValueError("missing ordinary VS redistributable")
            return Path(src)
    if SDK_ASSET.fullmatch(rel) and e["origin"] == "ROCm SDK kernel library":
        return sdk / "bin" / Path(*p.parts[2:])
    if KPACK.fullmatch(rel) and e["origin"] == "ROCm SDK kernel pack":
        return sdk / ".kpack" / p.name
    raise ValueError("unreviewed runtime component: " + rel)


def openmp(policy, package):
    import zstandard
    cfg = policy["openmp"]
    verify(package.read_bytes(), cfg)
    name = "llvm-openmp-22.1.8-h4fa8253_3"
    with zipfile.ZipFile(package) as z:
        def extract(archive, member, limit):
            # Select exact regular member; never extract a third-party tree.
            raw = zstandard.ZstdDecompressor().decompress(z.read(archive), max_output_size=32*1024**2)
            with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as t:
                selected = [m for m in t.getmembers() if m.name == member]
                if len(selected) != 1 or not selected[0].isfile() or selected[0].size > limit:
                    raise ValueError("unexpected OpenMP archive member")
                return t.extractfile(selected[0]).read()
        dll = extract("pkg-"+name+".tar.zst", "Library/bin/libomp.dll", 2*1024**2)
        license = extract("info-"+name+".tar.zst", "info/licenses/openmp/LICENSE.TXT", 128*1024)
    verify(dll, {"sha256":cfg["dll_sha256"],"bytes":cfg["dll_bytes"]})
    verify(license, {"sha256":cfg["license_sha256"],"bytes":cfg["license_bytes"]})
    return dll, license


def check_pe(hip, external):
    import pefile
    files = {p.name.lower():p for p in hip.iterdir() if p.suffix.lower() in (".exe",".dll")}
    imports, exports = {}, {}
    for name,p in files.items():
        pe = pefile.PE(str(p), fast_load=True)
        try:
            if pe.FILE_HEADER.Machine != 0x8664:
                raise ValueError("non-x64 PE: " + name)
            pe.parse_data_directories(directories=[0,1,13])
            deps = []
            for group in ("DIRECTORY_ENTRY_IMPORT","DIRECTORY_ENTRY_DELAY_IMPORT"):
                for d in getattr(pe,group,[]):
                    deps.append((d.dll.decode("ascii").lower(),
                                 [(i.name, i.ordinal) for i in d.imports]))
            imports[name] = deps
            symbols = getattr(getattr(pe,"DIRECTORY_ENTRY_EXPORT",None),"symbols",[])
            exports[name] = ({s.name for s in symbols if s.name},{s.ordinal for s in symbols})
        finally:
            pe.close()
    checked, system = 0,set()
    for name,deps in imports.items():
        for dll,syms in deps:
            if dll not in files:
                if (dll not in external and dll not in OS_DLLS
                        and not dll.startswith(("api-ms-win-","ext-ms-win-"))):
                    raise ValueError("missing local DLL: " + name + " -> " + dll)
                system.add(dll)
                continue
            names, ords = exports[dll]
            for symbol,ordinal in syms:
                if (symbol is not None and symbol not in names) or (symbol is None and ordinal not in ords):
                    raise ValueError("missing imported symbol: " + name + " -> " + dll + " " + str(symbol or ordinal))
                checked += 1
    return {"x64_pe_files":len(files),"local_import_symbols_checked":checked,
            "system_imports":sorted(system),"dynamic_loads":"NOT_FULLY_TESTED"}


def assemble(candidate, sdk_root, omp_package, policy, output, report, pathfix_archive=None):
    test_id = policy.get("test_id","Test02")
    if (test_id in ("Test06","Test08","Test09","Test10","Test11","Test12","Test13","Test14","Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26")) != (pathfix_archive is not None):
        raise ValueError("Test06/Test08/Test09/Test10/Test11/Test12/Test13/Test14/Test15/Test16/Test17/Test18/Test19/Test20/Test21/Test22/Test23/Test24/Test25/Test26 requires exact PathFix archive; historical packages must not be modified")
    if output.exists() or report.exists():
        raise FileExistsError("new output and report required")
    manifest_bytes = (candidate/"delivery-manifest.json").read_bytes()
    contract_bytes = (candidate/"runtime-contract.json").read_bytes()
    if sha(manifest_bytes) != policy["manifest_sha256"] or sha(contract_bytes) != policy["contract_sha256"]:
        raise ValueError("not the pinned engine artifact")
    manifest, contract = json.loads(manifest_bytes), json.loads(contract_bytes)
    deps = contract["local_dependencies"]
    if len(deps)!=265 or OMP not in deps or set(manifest["files"]) != {p.relative_to(candidate).as_posix()
            for p in candidate.rglob("*") if p.is_file()}-{"delivery-manifest.json"}:
        raise ValueError("unexpected artifact inventory")
    for rel,e in manifest["files"].items():
        verify((candidate/safe(rel)).read_bytes(),e)
    evidence = json.loads((candidate/"licenses/Q4R-LICENSE-EVIDENCE.json").read_bytes())
    # Independently pin actual SDK notice contents via the existing verified artifact.
    sdk = sdk_root/"toolchain/rocm-venv/Lib/site-packages/_rocm_sdk_devel"
    for rel,e in evidence["sdk_notice_candidates"].items():
        if entry(sdk.parent/safe(rel),"sdk")["sha256"] != e["sha256"]:
            raise ValueError("SDK notice drift: "+rel)
    redist = runpy.run_path(str(sdk_root/"tools/make_runtime_bundle.py"))["vs_redist"]
    sources = {}
    for rel,e in deps.items():
        if rel == OMP:
            if "debug_nonredist" not in e["origin"]:
                raise ValueError("unexpected original OpenMP origin")
            continue
        p = source_for(rel,e,sdk,redist)
        actual = entry(p,e["origin"])
        if actual != e:
            raise ValueError("audited dependency drift: "+rel)
        sources[rel]=p
    dll,license = openmp(policy,omp_package)
    output.mkdir(parents=True)
    records = {}
    def write(rel,data,origin):
        p = output/safe(rel)
        if p.exists():
            raise ValueError("duplicate output")
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
        records[rel]=entry(p,origin)
    for rel in sorted(manifest["files"]):
        if rel=="runtime-contract.json":
            continue
        dest=layout(rel).as_posix()
        write(dest,(candidate/rel).read_bytes(),"audited engine artifact")
    for rel,src in sources.items():
        dest=layout(rel).as_posix()
        write(dest,src.read_bytes(),deps[rel]["origin"])
        if records[dest]["sha256"]!=deps[rel]["sha256"]:
            raise ValueError("dependency changed during copy")
    write(layout(OMP).as_posix(),dll,"conda-forge LLVM OpenMP 22.1.8, renamed for import compatibility")
    write("licenses/LLVM-OpenMP-LICENSE.txt",license,"original conda-forge package notice")
    for name,r in policy["extra_notices"].items():
        data=r["text"].encode("utf-8")
        if hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=r["blob"]:
            raise ValueError("source notice identity mismatch")
        write("licenses/LICENSE-"+name+".txt",data,"contemporaneous TheRock source reference")
    write("licenses/portable-policy.json",json.dumps(policy,indent=2).encode(),"source and scope record")
    write("licenses/original-engine-manifest.json",manifest_bytes,"original engine provenance")
    write("licenses/original-runtime-contract.json",contract_bytes,"original CI dependency contract; OpenMP superseded")
    write("licenses/VC-redistribution.txt",b"Standard app-local Microsoft VC143 CRT redistributables: msvcp140.dll, vcruntime140.dll, vcruntime140_1.dll. See https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution . No debug_nonredist files included.\n","Microsoft VC redist scope")
    pathfix = {}
    if test_id in ("Test06","Test08","Test09","Test10","Test11","Test12","Test13","Test14","Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"):
        from pathfix_source import select_launcher
        binary, pathfix = select_launcher(pathfix_archive,records)
        rel = "hip/llama-server.exe"
        pathfix["original_launcher"] = records[rel]
        (output/rel).write_bytes(binary)
        records[rel] = entry(output/rel,"exact Test02-PathFix native launcher")
    release_note = diagnostic_release_note(test_id)
    write("START_HIER.txt",(
        f"Qwen4-Rulith - portabler Diagnose-Test {test_id}, Windows x64 / gfx1151\n\n"
        "ZIP komplett in einen neuen Ordner entpacken. In Unsloth Studio den Ordner hip "
        "(mit llama-server.exe) als Custom Backend waehlen. .kpack muss als Geschwisterordner "
        "neben hip erhalten bleiben. Keine Installation, kein SDK, keine Python-Skripte, "
        "keine Dateien aus dem alten Backend erforderlich. AMD-Grafiktreiber und vorhandenes Modell "
        "werden vorausgesetzt. Altes Backend unveraendert behalten.\n\n"
        + release_note + "Windows-Startpruefung im CI, "
        "kein echter gfx1151-Modelllauf. OpenMP aus frei veroeffentlichtem LLVM-Paket statt VS-Kopie. "
        "Siehe portable-manifest.json und licenses/.\n").encode(),"operator guide")
    pe = check_pe(output/"hip",set(contract["external_imports"]))
    report.parent.mkdir(parents=True,exist_ok=True)
    report.write_text(json.dumps({"schema":1,"state":"STAGED_NOT_GPU_TESTED",
        "test_id":test_id,"engine_artifact":policy["artifact_id"],"engine_commit":contract["project_commit"],
        "package_commit":os.environ.get("GITHUB_SHA"),"files":records,"pe":pe,
        **({"pathfix":pathfix} if pathfix else {}),
        "openmp_replacement":policy["openmp"],"gpu_test":"NOT_RUN",
        "limitations":["Normal and delay imports checked; dynamic loads not exhaustive",
                       "Requires compatible Windows and AMD GPU driver",
                       "Actual gfx1151 and Unsloth tests outstanding",
                       "LLVM OpenMP replacement not performance-equivalent until measured"]},indent=2),encoding="utf-8")


def diagnostic_release_note(test_id):
    """Version-specific operator guide; no hardware or activation claims."""
    if test_id not in ("Test02", "Test03", "Test04", "Test05", "Test06", "Test08", "Test09", "Test10", "Test11", "Test12", "Test13", "Test14", "Test15", "Test16", "Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"):
        raise ValueError("unsupported diagnostic delivery")
    release_note = (
        f"{test_id}: experimentelle MTP-Optimierungen werden nur bei passendem Qwen4-Q8-Modell "
        "und kompatiblem MTP-Kontext automatisch aktiviert. Standard-Serverlog enthaelt Q4R_PROFILE, "
        "Q4R_ADAPT und Q4R_MTP_COPY. Bei Problemen Test02 als Backend erneut auswaehlen. "
        "Keine Aussage zu Geschwindigkeit oder GPU-Stabilitaet.\n"
        if test_id in ("Test03", "Test04", "Test05", "Test06", "Test08", "Test09", "Test10", "Test11", "Test12", "Test13", "Test14", "Test15", "Test16", "Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26") else
        "Instrumentierte Referenzengine, keine Performanceoptimierung.\n")
    if test_id == "Test04":
        release_note += ("Test04 erweitert den Engine-Pfad fuer den separat bereitzustellenden RadixArk-Qwen4-DFlash2-Drafter. "
                         "Keine Drafter-Datei enthalten, kein automatisches DFlash2 oder DMTP. "
                         "Optionale DFlash2-Schnellpfade sind standardmaessig aus. "
                         "Unsloth-DFlash2-Auswahl und echter Modelllauf nicht validiert. "
                         "Standard-Log: Q4R_DFLASH_FEATURE, bei explizit aktiviertem Versuch auch Q4R_DFLASH_ADAPT, "
                         "Q4R_DFLASH_WIDTH und Q4R_DFLASH_ANCHOR.\n")
    if test_id in ("Test05","Test06","Test08","Test09"):
        release_note += (f"{test_id} enthaelt experimentelle QSA-, Q8-, PLE- und Dual-Draft-Pfade. "
                         "Zusaetzliche Schnellpfade und Dualadaptive sind standardmaessig aus. "
                         "Normales MTP bleibt nutzbar; DFlash2 erfordert einen separat passenden Drafter. "
                         "Dualadaptive ist ein Entwicklerexperiment fuer Text, einen Slot und Greedy; "
                         "kein automatisch kombinierter Draft und keine validierte Unsloth-Dual-Auswahl. "
                         "Keine Modell-, Drafter- oder NPU-Dateien enthalten. "
                         "Keine NPU-Runtime als Voraussetzung. GPU-Paritaet und Langkontextleistung offen.\n")
    if test_id in ("Test06","Test08","Test09"):
        release_note += (f"{test_id}: exakter Test02-PathFix Launcher, lokaler Tensile-Katalog vor DLL-Laden. "
                         "Beide ZIP-Ebenen entpacken; .kpack muss neben hip liegen. "
                         "PLE I/O-Pufferwiederverwendung, Hash und Restdaten sind opt-in; "
                         "Standardpfad aendert sich nur bei der sicheren Fehlerbereinigung. "
                         "Echte Modellleistung und Vision-Regressionspruefung offen.\n")
    if test_id in ("Test08","Test09"):
        release_note += (f"{test_id}: zusaetzlich QSA-Wave32-Decode und schmale Q8-Expert-Reuse-Kernel "
                         "fuer 2 bis 4 Tokens. Opt-in, keine GPU- oder Geschwindigkeitsvalidierung.\n")
    if test_id == "Test09":
        release_note += ("Test09: kleine PLE-Gathers mit wiederverwendbaren CPU-Puffern und "
                         "direktem Einzelworker-Pfad, Opt-in. Sichere Bereinigung gepufferter I/O-Fehler. "
                         "Keine gemessene Modellbeschleunigung.\n")
    if test_id in ("Test10","Test11","Test12","Test13","Test14","Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"):
        release_note += (f"{test_id}: exakter Test02-PathFix Launcher, vollstaendig entpacken; .kpack muss neben hip liegen. "
                         "Automatisches Performanceprofil fuer lokale Qwen4 Q8 und Flash-Next GGUF-Varianten. "
                         "Passende PLE- und QSA-Schnellpfade, Q8-Kernel und bereits ausgewaehlte kompatible Drafter "
                         "standardmaessig aktiviert; native Geometriepruefungen und explizite Einstellungen bleiben wirksam. "
                         "Q4R_PERF_AUTO=0 deaktiviert die automatischen Defaults; explizite Einstellungen bleiben wirksam. "
                         "Keine automatische Drafter-Datei, kein automatisches DMTP, keine NPU-Voraussetzung, "
                         "keine Aenderung von Sampling, Draft-Cap oder Quantisierung. "
                         "Keine GPU- oder Geschwindigkeitsvalidierung; experimenteller kumulativer Testkandidat.\n")
    if test_id in ("Test11","Test12","Test13","Test14","Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"):
        release_note += (f"{test_id}: zusaetzlich kompakte Flash-Next Gate/Up-MMQ fuer passende GGUF-Tensortypen "
                         "und gruppierter MoE-Descriptor-Scan fuer beide Modellfamilien; native Guards bleiben wirksam. "
                         "EXL3-Kernel unveraendert. Q4R_MOE_DEFAULTS protokolliert Konfiguration, nicht GPU-Ausfuehrung. "
                         "Keine gemessene Beschleunigung oder GPU-Paritaet.\n")
    if test_id in ("Test12","Test13","Test14","Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"):
        release_note += (f"{test_id}: vermeidet unnoetige Sampler-Kopien bei beweisbar begrenztem Rollback "
                         "und doppelte MoE-Descriptor-Initialisierung bei grossen Prefill-Batches. "
                         "Korrigiert lokale CLI-Auswahl fuer MTP/DFlash. Standardlogs Q4R_RUNTIME_DEFAULTS, "
                         "Q4R_SERVER_WINDOW, Q4R_DECODE_PROGRESS und Q4R_REQUEST enthalten numerische Diagnostik. "
                         "Q4R_RUNTIME_LOG=0 deaktiviert die Zusatzlogs; keine GPU-Synchronisation zur Messung. "
                         "Keine gemessene Beschleunigung oder GPU-Paritaet.\n")
    if test_id in ("Test13","Test14","Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"):
        release_note += (f"{test_id}: zusaetzlich zwei QSA-Blockkeys pro Wave32 fuer 8192 bis 65536 "
                         "Bloecke und 1 bis 4 Queries. Q4R_QSA_PAIR_DECODE=0 schaltet den neuen "
                         "Pfad ab; vorheriger Wave32-Pfad bleibt erhalten. Q4R_QSA_PAIR_DEFAULT "
                         "ist Konfiguration, Q4R_QSA_PAIR_DECODE ist Host-Dispatch. "
                         "Keine gemessene Beschleunigung oder GPU-Paritaet.\n")
    if test_id in ("Test14","Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"):
        release_note += (f"{test_id}: QSA-DPP-Wave32-Reduktion fuer beide Modellfamilien; "
                         "Flash-Next Q8_0 Expert-Reuse bei 2 bis 8 Tokens, 512 Experten, 10 Picks, "
                         "nur ungefusionierte 640/2560-Projektionen. Q4R_QSA_DPP=0 bzw. "
                         "Q4R_FLASH_Q8_REUSE=0 schalten neue Pfade einzeln ab. Keine INT4-Requantisierung, "
                         "keine Forschungsexe im Paket. Keine gemessene GPU-Beschleunigung.\n")
    if test_id in ("Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"):
        release_note += (f"{test_id}: Wiederverwendung nativer Q4_0/IQ4_NL/Q5_1/Q4_K Expert-Gewichtsfragmente "
                         "fuer kompatible ungefusionierte Flash-Next Kurzbaetze mit 2 bis 8 Tokens; "
                         "Q4_K nur K=2560. Q4R_FLASH_LOWBIT_REUSE=0 deaktiviert diesen Pfad. "
                         "Vorhandene GGUF-Quantisierung, Q8_1 Aktivierung und Skalen bleiben unveraendert. "
                         "Keine W4A4-Requantisierung und kein Forschungspayload. Keine GPU-Messung.\n")
    if test_id in ("Test16", "Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"):
        release_note += (f"{test_id}: experimenteller paralleler Top-K-Gleichstandsscan fuer kompatible "
                         "gfx1151-Zeilen, standardmaessig aus. Q4R_TOPK_TIE_SCAN=1 aktiviert nur den "
                         "separat qualifizierbaren Versuch; keine Aenderung der Auswahlreihenfolge. "
                         "Keine GPU-Messung, keine W4A4-Requantisierung.\n")
    if test_id == "Test26":
        release_note += ("Test26 prueft Auto-MTP, Flash-Scoring und die Attention-Maske. "
                         "Auto26, Fresh-Score, MTP-Presence und Pool25 sind im Basispaket standardmaessig AUS. "
                         "Test25 als Rueckfall behalten. ")
    if test_id == "Test25":
        release_note += ("Test25 prueft das Block-Pooling fuer Flash-Next und Qwen4. "
                         "Fresh-Score, MTP-Presence und Pool25 sind im Basispaket standardmaessig AUS. "
                         "Test24 als Rueckfall behalten. ")
    if test_id == "Test24":
        release_note += ("Test24 prueft die RMS-Rundung und verwendet Positionswinkel erneut. "
                         "Fresh-Score, MTP-Presence und Pool24 sind im Basispaket standardmaessig AUS. "
                         "Test22 als Rueckfall behalten. ")
    if test_id == "Test23":
        release_note += ("Test23 buendelt die Berechnung frischer QSA-Blockschluessel bis zur F16-Ausgabe. "
                         "Fresh-Score, MTP-Presence und Pool23 sind im Basispaket standardmaessig AUS. "
                         "Test22 als Rueckfall behalten. ")
    if test_id == "Test22":
        release_note += ("Test22 prueft zwei MTP-Vorschlaege bei groesserem Serverlimit. "
                         "Fresh-Score und MTP-Presence sind im Basispaket standardmaessig AUS. "
                         "Test22 enthaelt keinen Test21-Rank-Cache. Test20 als Rueckfall behalten. ")
    if test_id == "Test21":
        release_note += ("Test21 untersucht die Wiederverwendung von Blockschluesseln nach Bildern und MTP-Vorschlaege. "
                         "Neue Optionen sind im Basispaket standardmaessig AUS. Test20 als Rueckfall behalten. "
                         "Beim Profil rank-cache-check nur die numerische Pruefung bewerten. ")
    if test_id == "Test20":
        release_note += ("Test20 testet die QSA-Auswertung nach Bildern. Im Basispaket ist der neue Pfad standardmaessig AUS. "
                         "Die Profilpakete waehlen den Versuch separat aus. Test19 als Referenz behalten. "
                         "Den Lauf mit numerischem Vergleich nicht zur Geschwindigkeitsmessung verwenden. ")
    if test_id == "Test19":
        release_note += ("Test19 enthaelt die separat schaltbaren MTP-, MoE-, GDN-, QSA-, "
                         "Masken- und IndexShare-Experimente. Neue Experimente sind standardmaessig AUS. "
                         "Ein erfolgreicher Start prueft weder die Aktivierung noch die GPU-Paritaet "
                         "oder den Durchsatz. Zuerst gegen Test18 vergleichen. ")
    if test_id == "Test18":
        release_note += ("Test18 enthaelt den korrigierten QSA-Checkpoint-Restore, die explizite interne MTP-Profilaufnahme "
                         "und getrennte QSA-Auswahl-, Graph-, Matcher- und Score-Dispatch-Diagnose fuer Target und MTP. "
                         "Windows- und Header-Pruefungen sind keine reale GPU-Paritaet oder gemessene Beschleunigung. "
                         "Keine Aenderung der Modellgewichte.\n")
    if test_id == "Test17":
        release_note += ("Test17 ergaenzt Q4R_QSA_GRAPH und Q4R_QSA_SCORE_DISPATCH im normalen Serverlog. "
                         "Die Diagnose erfordert keine Startparameter oder Skripte. GPU-Test ausstehend.\n")
    return release_note


def smoke_environment(parent):
    # Windows os.environ keys are uppercase, including SYSTEMROOT.
    env={k.upper():v for k,v in parent.items()
         if not k.upper().startswith(("LLAMA_","GGML_","STRIX_","Q4R_","ROCM_","HIP_"))}
    system=Path(env["SYSTEMROOT"])
    env["PATH"]=os.pathsep.join([str(system/"System32"),str(system)])
    return env


def finalize(output,report,archive):
    # Smoke from a different working directory, with no SDK or prior engine PATH.
    import tempfile
    data=json.loads(report.read_text(encoding="utf-8"))
    env=smoke_environment(os.environ)
    pathfix = data.get("test_id") in ("Test06","Test08","Test09","Test10","Test11","Test12","Test13","Test14","Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26")
    if pathfix:
        if not data.get("pathfix"):
            raise ValueError("Test06/Test08/Test09/Test10/Test11/Test12/Test13/Test14/Test15/Test16/Test17/Test18/Test19/Test20/Test21/Test22/Test23/Test24/Test25/Test26 missing pinned PathFix provenance")
        env["ROCBLAS_TENSILE_LIBPATH"] = str(output.resolve()/"deliberately-invalid-external")
    with tempfile.TemporaryDirectory() as cwd:
        r=subprocess.run([str((output/"hip/llama-server.exe").resolve()),"--version"],
                         cwd=cwd,env=env,capture_output=True,text=True,errors="replace",timeout=60)
    if r.returncode or "version:" not in r.stdout+r.stderr:
        raise RuntimeError("portable version smoke failed: "+str(r.returncode))
    if pathfix and "Q4R_ROCBLAS_PATH schema=1 local=1 replaced=1" not in r.stderr:
        raise RuntimeError("Test06/Test08/Test09/Test10/Test11/Test12/Test13/Test14/Test15/Test16/Test17/Test18/Test19/Test20/Test21/Test22/Test23/Test24/Test25/Test26 hostile catalog override not corrected")
    if data.get("test_id") in ("Test10","Test11","Test12","Test13","Test14","Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"):
        from profile_probe import probe_native
        data["profile_probe"]=probe_native(output/"hip/llama-server.exe",env,moe=data["test_id"] in ("Test11","Test12","Test13","Test14","Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"),runtime=data["test_id"] in ("Test12","Test13","Test14","Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"),pair=data["test_id"] in ("Test13","Test14","Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"),integer=data["test_id"] in ("Test14","Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"),lowbit=data["test_id"] in ("Test15","Test16","Test17","Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"),embedded=data["test_id"] in ("Test18","Test19","Test20","Test21","Test22","Test23","Test24","Test25","Test26"))
    data["version_smoke"]={"state":"PASS","output":(r.stdout+r.stderr).strip()}
    if pathfix:
        data["version_smoke"]["hostile_catalog_override"] = True
    data["state"]="PATHFIX_WINDOWS_SMOKE_PASS_NOT_GPU_TESTED" if pathfix else "PORTABLE_DIAGNOSTIC_WINDOWS_SMOKE_PASS"
    (output/"portable-manifest.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
    if archive.exists():
        raise FileExistsError("new ZIP required")
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for p in sorted(output.rglob("*")):
            if p.is_file():
                z.write(p,p.relative_to(output).as_posix())
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None or set(z.namelist())!=set(data["files"])|{"portable-manifest.json"}:
            raise ValueError("archive inventory mismatch")
        for rel,e in data["files"].items():
            verify(z.read(rel),e)
    report.write_text(json.dumps(data,indent=2),encoding="utf-8")
    print("Portable package verified:",entry(archive,"portable diagnostic"))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--candidate",type=Path,required=True)
    p.add_argument("--sdk-root",type=Path,required=True)
    p.add_argument("--omp",type=Path,required=True)
    p.add_argument("--policy",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--pathfix-archive",type=Path)
    a=p.parse_args()
    assemble(a.candidate,a.sdk_root,a.omp,json.loads(a.policy.read_text(encoding="utf-8")),a.output,a.report,a.pathfix_archive)
    finalize(a.output,a.report,a.archive)


if __name__=="__main__":
    main()
