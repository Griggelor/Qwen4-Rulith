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
        shutil.copyfile(binaries/"q4r-pathfix.exe",ds/"q4r-ds41.exe")
        direct=ds/"llama-server.exe"
        shutil.copyfile(exe,direct)
        env={k:v for k,v in os.environ.items() if not k.startswith(("Q4R_","LLAMA_","STRIX_","GGML_"))}
        def check(args,code,ds_route,expected=None,server=exe,header=None):
            p=subprocess.run([server,*args],capture_output=True,env=env,timeout=30,encoding="utf-8")
            assert p.returncode==code,(p.returncode,p.stderr)
            selector="ds41" if server==direct else "hip"
            route="reject" if ds_route is None else "ds41" if ds_route else "rulith"
            marker=f"Q4R_ROUTER27 schema=1 revision=27.2 route={route} selector={selector}"
            assert marker in p.stderr,p.stderr
            if header:assert marker+" header="+header in p.stderr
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
        for opt in ("--version","--help","--list-devices"):
            check([opt],17,True,[opt]+extra,direct,"no_model")
        shard=root/"example-00001-of-00007.gguf"
        write_fixture(shard,{"general.architecture":"deepseek41","split.count":7})
        for server in (exe,direct):
            items=["-m",str(shard),"--mmproj","projector.gguf","--help"]
            check(items,17,True,items+extra,server,"ds41")
        shard.unlink()
        check(items,17,True,items+extra,direct,"unresolved")
        check(items,17,False,header="unresolved")
        env["LLAMA_ARG_MODEL"]=str(model)
        check(["--help"],17,True,["--help"]+extra,exe,"ds41")
        del env["LLAMA_ARG_MODEL"]
        explicit=["-m",str(model),"--batch-size=2048","--ubatch-size=512","--moe-cache-mib=0"]
        check(explicit,17,True,["-m",str(model),"--batch-size","2048","--ubatch-size","512",
                               "--moe-cache-mib","0"]+extra,direct,"ds41")
        pack.unlink()
        check(args,125,True)
        decoy=root/"DeepSeek-V4.1-Flash-1214-UD-Q2_K_XL.gguf"
        write_fixture(decoy,{"general.name":"deepseek41","general.architecture":"qwen4exp"})
        check(["-m",str(decoy)],125,None,server=direct,header="other")
        check(["-m",str(decoy)],17,False,header="other")
        check(["-m",str(decoy),"--model-draft",str(model)],17,False)
        check(["--help"],17,False)
        print("DS27 Windows transport PASS")
if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
