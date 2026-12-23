"""One diagnostic profile from the same audited native Test63 export."""
import json
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'variants'))
import pack
from portable import digest, inventory, require, closure

# No externally inherited value is replaced. No forced timing fences.
FLAGS = dict(Q4R_NANO_PREFILL62='1', Q4R_NANO_TABLE62='1',
             Q4R_NANO_INDEX63='1', Q4R_NANO_GATHER63='1',
             Q4R_RUNTIME_LOG='1', Q4R_TRACE63='1', Q4R_NANO60_TRACE='1',
             Q4R_GPU62='2', Q4R_NANO_EXPERT63='1', Q4R_NANO_MIX63='1')

def main():
    # Reuse the validated source/PE checks, wrapper, process tests and ZIP
    # comparison. This temporary build never runs the six-profile job.
    pack.PROFILES={'Complete':FLAGS}
    pack.here=HERE
    pack.build()
    folder=Path('Complete')
    info=folder/'START_HIER.txt'
    info.write_bytes(('Test63-Nano-Complete | Windows x64 | HIP gfx1151\r\n'
        'Einmal in einen neuen Ordner entpacken. In Unsloth Studio hip waehlen.\r\n'
        '.kpack daneben belassen. Keine Installation oder zusaetzlichen Dateien.\r\n'
        'Nur dieses Paket mit dem bisherigen Nano-Langchat testen.\r\n'
        'Experiment mit ausfuehrlicher Diagnose im Serverlog. Keine GPU-Freigabe.\r\n'
        'Keine produktiven Schreibtests. Private Logdaten lokal behalten.\r\n'
        'Bei Problemen wieder den bisherigen Engine-Ordner waehlen.\r\n').encode('ascii'))
    manifest=folder/'portable-manifest.json'
    m=json.loads(manifest.read_bytes())
    m['variant'].update(diagnostic=True, single_archive=True, gpu_timeline='short_graphs_sampled')
    m['files'][info.name]=pack.index(info.read_bytes())
    manifest.write_bytes((json.dumps(m,indent=2,sort_keys=True)+'\n').encode())
    verify(folder)

def verify(folder):
    base=Path('Studio')
    expected={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()}
    files={f.relative_to(folder).as_posix():f.read_bytes() for f in folder.rglob('*') if f.is_file()}
    require(len(expected)==335 and set(files)==expected,'portable layout')
    diff={n for n,b in files.items() if b!=(base/n).read_bytes()}
    require(diff=={'START_HIER.txt','portable-manifest.json','hip/llama-server.exe'},'delivery delta')
    raw=files.pop('portable-manifest.json')
    m=json.loads(raw)
    require(m['files']=={n:pack.index(b) for n,b in files.items()},'delivery inventory')
    require(closure(files)==m['checks']['pe'],'delivery PE closure')
    require(m['variant']['defaults']==FLAGS and m['variant']['diagnostic'],'complete settings')
    print('COMPLETE63',digest(raw),digest(files['hip/llama-server.exe']),len(files)+1,flush=True)

if __name__=='__main__':
    if len(sys.argv)==1: main()
    elif sys.argv[1:]==['verify']: verify(Path('Complete'))
    else: raise SystemExit(2)
