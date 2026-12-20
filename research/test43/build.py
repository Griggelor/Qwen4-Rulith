"""Relink the model, common and server DLLs against the exact Test42 GGML runtime."""
import json
import os
import sys
import portable as p


def compile_candidate(build,env):
    native(build,env)
    for name, markers in {
        p.base.dll: ('Q4R_HOST43', 'Q4R_CACHE43', 'Q4R_PAUSE43', 'Q4R_COPY43', 'Q4R_MEMORY43_SERVER',
                     'Q4R_COPY42', 'Q4R_DRAFT42', 'Q4R_FLASH_CHAT41', 'Q4R_REQUEST'),
        'llama-common.dll': ('Q4R_PREFILL43 phase=drafter_loop', 'Q4R_MUSE35'),
        'llama.dll': ('Q4R_MEMORY43_HOST', 'Q4R_COPY43 stage=reserve', 'Q4R_PREFILL43 phase=target_graph',
                      'Q4R_PREFILL43 phase=feature_transfer', 'Q4R_MUSE_STORE39'),
        'ggml-hip.dll': ('Q4R_MUSE42_VERIFY_LAUNCH', 'Q4R_MUSE40_PAIR_LAUNCH', 'Q4R_GDP40'),
    }.items():
        binary=(p.folder/'hip'/name).read_bytes()
        for marker in markers:
            p.require(marker.encode() in binary,name+' missing '+marker)
        p.require(b'TEST_ONLY_36' not in binary,'isolated test marker')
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
        for name,record in json.loads((p.work/'source43.json').read_bytes())['files'].items():
            p.verify((p.src/name).read_bytes(),record)
        print('Test43 synthetic server isolated; production files verified',flush=True)
    else: raise SystemExit('unpack or build')
