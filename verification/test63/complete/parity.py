"""Cross-check deterministic generated sequences across the unpacked variants."""
from pathlib import Path
import json
import sys
import tempfile

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'test44'))
sys.path.insert(0,str(here))
from build import FLAGS,require
PROFILES={'Complete':FLAGS}
import nano

def compare():
    with tempfile.TemporaryDirectory() as temp:
        model=Path(temp)/'nano.gguf'
        nano.generate(model)
        reference=None
        for profile in ['Studio', *PROFILES]:
            exe=(Path(profile)/'hip/llama-server.exe').resolve()
            results=nano.run(exe,model,3,'f16',True)
            log,=model.parent.glob('*.log')
            text=log.read_text(encoding='utf-8',errors='replace')
            meta=json.loads((Path(profile)/'portable-manifest.json').read_bytes())
            require('Q4R_TEST63 build='+meta['build_id']+' experimental=1 enabled=1' in text,'build marker')
            if profile=='Studio':
                require('Q4R_VARIANT63 ' not in text,'unexpected variant')
                reference=results
            else:
                marker=f'Q4R_VARIANT63 profile={profile} set={len(PROFILES[profile])-1} requested=1'
                require(marker in text,'variant not requested')
                require(results==reference,'cold or warm output mismatch '+profile)
            if profile=='Complete':
                require('Q4R_COMPLETE63 permitted=1 timeline_override=0 diagnostic=1' in text,'candidate marker')
                for k in FLAGS:
                    inherited=int(k=='Q4R_RUNTIME_LOG')
                    require(f'Q4R_OPTION63 key={k} inherited={inherited} matched=1' in text,'option '+k)
                require('Q4R_MEMORY63 phase=0 ' in text and 'Q4R_MEMORY63 phase=1 ' in text,'trace missing')
            else:
                require('Q4R_MEMORY63 ' not in text and 'Q4R_ROUND63 ' not in text,'unexpected trace')
            require('Q4R_INDEX63 dispatch=' not in text and 'Q4R_GATHER63 dispatch=' not in text,'unexpected HIP path')
            print('PASS CPU parity with Studio',profile,'requests',len(results))
if __name__=='__main__': compare()
