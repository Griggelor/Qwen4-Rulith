"""Transport, isolation and failure paths with a mock backend. No GPU."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"portable"))
from profile_probe import write_fixture

def main(binaries):
    with tempfile.TemporaryDirectory(prefix="q4r 27 ü ") as tmp:
        root=Path(tmp)
        hip=root/"hip"
        hip.mkdir()
        exe=hip/"llama-server.exe"
        shutil.copyfile(binaries/"q4r-profile-launcher.exe",exe)
        (hip/"q4r-profile.txt").write_text("auto-mtp\n")
        shutil.copyfile(binaries/"q4r-pathfix.exe",hip/"q4r-pathfix.exe")
        ds=root/"ds41"
        catalog=ds/"rocblas/library/gfx1151/TensileLibrary_lazy_gfx1151.dat"
        catalog.parent.mkdir(parents=True)
        catalog.touch()
        pack=root/".kpack/blas_lib_gfx1151.kpack"
        pack.parent.mkdir()
        pack.touch()
        shutil.copyfile(binaries/"q4r-pathfix.exe",ds/"llama-server.exe")
        env={k:v for k,v in os.environ.items() if not k.startswith(("Q4R_","LLAMA_","STRIX_","GGML_"))}
        def check(args,code,ds_route,expected=None):
            p=subprocess.run([exe,*args],capture_output=True,env=env,timeout=30,encoding="utf-8")
            assert p.returncode==code,(p.returncode,p.stderr)
            if code!=17:return
            assert ("Q4R_DS27 " in p.stderr)==ds_route
            assert ("Q4R_TEST26_PROFILE " in p.stderr)!=ds_route
            assert ("FLAG=" in p.stdout)!=ds_route
            actual=[bytes.fromhex(line[4:]).decode("utf-16-be") for line in p.stdout.splitlines() if line.startswith("ARG=")]
            assert actual==(args if expected is None else expected),actual
        model=root/"unrelated name.gguf"
        write_fixture(model,{"general.name":"other","general.architecture":"deepseek41"})
        extra=["--load-mode","mmap","--lazy-mode","on","--parallel","1","--cpu-moe"]
        args=["--model",str(model),"--spec-type","draft-dspark","--model-draft","a b ü.gguf","--moe-cache-mib","2048",
              "--api-key",'a"b',"--alias","",r"c:\a b\\"]
        check(args,17,True,args+extra)
        check(["--model="+str(model),"--help","--moe-cache-mib=auto"],17,True,
              ["--model",str(model),"--help","--moe-cache-mib","0"]+extra)
        check(["-m",str(model),"--version"],17,True,["-m",str(model),"--version"]+extra)
        pack.unlink()
        check(args,125,True)
        decoy=root/"DeepSeek-V4.1-Flash-1214-UD-Q2_K_XL.gguf"
        write_fixture(decoy,{"general.name":"deepseek41","general.architecture":"qwen4exp"})
        check(["-m",str(decoy)],17,False)
        check(["-m",str(decoy),"--model-draft",str(model)],17,False)
        check(["--help"],17,False)
        print("DS27 Windows transport PASS")
if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
