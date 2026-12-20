"""Build the HIP backend from source, then link the Studio DLLs to this HIP."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import portable as p

def compile_candidate(build,env):
    # The Test33 partial link would otherwise reuse the old HIP image. Compile
    # every translation unit first, including the MMQ template instantiations.
    ninja = str(p.b.recipe/'toolchain/ninja.exe')
    def run(*args, capture=False):
        result = subprocess.run([ninja, '-C', str(build), *args], env=env, check=True,
                                stdout=subprocess.PIPE if capture else None,
                                text=True, errors='replace')
        return result.stdout
    targets=run('-t','targets','all',capture=True).splitlines()
    objects=[]
    for stem in ('ggml-cuda.cu','mmq.cu','mmvq.cu','gated_delta_net.cu','quantize.cu'):
        hits=[line.split(': ',1)[0] for line in targets if 'ggml-hip.dir' in line and
              line.split(': ',1)[0].replace('\\','/').endswith(('/'+stem+'.obj','/'+stem+'.o'))]
        p.require(len(hits)==1, 'HIP object inventory: '+stem+' '+str(hits))
        objects.extend(hits)
    print('Testing changed HIP units first',objects,flush=True)
    run('-j','3',*objects)
    # Compile server changes before the unchanged HIP translation units.
    server_objects=[line.split(': ',1)[0] for line in targets if
                    line.split(': ',1)[0].replace('\\','/').endswith(('/server-context.cpp.obj','/server-context.cpp.o'))]
    if len(server_objects)==1:
        run('-j','3',*server_objects)
    p.install_launcher(build,env)
    run('-j','3','ggml-hip')
    root=build/'bin'
    hip=root/'ggml-hip.dll'
    data=hip.read_bytes()
    markers=(b'Q4R_MUSE42_PREFILL_LAUNCH', b'Q4R_MUSE42_VERIFY_LAUNCH', b'Q4R_MUSE42_TAIL_LAUNCH', b'Q4R_MUSE42_CHECK',
             b'Q4R_MUSE40_DOWN_LAUNCH', b'Q4R_N5_ROUTE_REUSE', b'Q4R_N5_ROUTE_PACKED',
             b'Q4R_MUSE40_PAIR_LAUNCH', b'Q4R_MUSE40_G5_LAUNCH', b'Q4R_N5_DISPATCH',
             b'Q4R_N5B_GROUPED', b'Q4R_GDP40', b'STRIX_GPU_TIMELINE', b'LLAMA_MMB')
    for marker in markers: p.require(marker in data,'missing HIP marker '+repr(marker))
    print('New HIP image',len(data),p.digest(data),flush=True)
    dest=p.folder/'hip'/hip.name
    p.require(data!=dest.read_bytes(),'HIP unchanged')
    shutil.copyfile(hip,dest)
    # Reuse the proven import-library + dependency verification code. The
    # image linked into the new server is now exactly the one just built.
    native(build,env)
    p.require(dest.read_bytes()==data,'HIP drift at relink')
    server=(p.folder/'hip'/p.base.dll).read_bytes()
    for tag in (b'Q4R_TLAR40',b'Q4R_PREFIX40',b'Q4R_PREFILL40',b'Q4R_MUSE_CHAT39',
                b'Q4R_FLASH_CHAT41',b'Q4R_COPY42',b'Q4R_DRAFT42',b'Q4R_MUSE39_LIMIT',b'Q4R_NANO39',b'Q4R_REQUEST',b'Q4R_CHAT37'):
        p.require(tag in server,'missing server marker '+repr(tag))
    p.require(b'TEST_ONLY_36' not in (p.folder/'hip/llama-common.dll').read_bytes(),'isolated DLL')
    p.require(b'Q4R_MUSE_STORE39' in (p.folder/'hip/llama.dll').read_bytes(),'core drift')
    builds.append((build,env))

if __name__ == '__main__':
    if sys.argv[1]=='unpack':
        p.unpack()
    elif sys.argv[1]=='build':
        builds=[]
        native=p.b.relink
        p.b.relink=compile_candidate
        p.b.compile_server()
        os.chdir(p.base.ROOT)
        build,env=builds[0]
        p.package()
        sys.path.insert(0,str(p.base.ROOT/'verification/test36'))
        from synthetic import fixture
        fixture(build,env,p.src,p.folder,p.b.recipe/'toolchain/ninja.exe',p.base.dll)
        for name,record in json.loads((p.work/'source42.json').read_bytes())['files'].items():
            p.verify((p.src/name).read_bytes(),record)
        print('Test42 synthetic server isolated; production files verified',flush=True)
    else: raise SystemExit('unpack or build')
