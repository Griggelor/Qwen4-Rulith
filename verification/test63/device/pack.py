"""Preserve all Studio files as an independently checked runtime for a model-free device test."""
import io,json,os,subprocess,sys,zipfile
from pathlib import Path
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src.parents[2]/'research/test63'))
from portable import digest,inventory,pe,require,closure

def main():
    pins,=json.loads(Path('verification/analysis63/artifacts.json').read_bytes())
    original=Path('63-package.zip')
    require(digest(original.read_bytes())==pins['package']['sha256'],'base package')
    with zipfile.ZipFile(original) as outer:
        inner,=inventory(outer)
        raw=outer.read(inner)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files={n:z.read(n) for n in inventory(z)}
    original_info=files.pop('portable-manifest.json')
    m=json.loads(original_info)
    require(m['build_id']==pins['commit'] and m['checks']['pe']==closure(files),'Studio identity')
    program='hip/q4r-index-check.exe'
    exe=Path('probe.exe').read_bytes()
    imports,_=pe(exe)
    require(set(imports)<=set(json.loads(files['licenses/original-runtime-contract.json'])['external_imports']),'external import')
    files[program]=exe
    files['licenses/Studio-manifest.json']=original_info
    files['licenses/Studio-start.txt']=files.pop('START_HIER.txt')
    files['START_HIER.txt']=(
        'Test63 model-free Nano index comparison. No Studio or model needed.\r\n'
        'Close Studio and other GPU workloads. Extract first. Start hip/q4r-index-check.exe.\r\n'
        'Requires AMD 8060S with at least 4 GiB free. Uses synthetic tensors. No benchmark.\r\n'
        'Leave .kpack in place. See verification/test63/device in the test63-strix branch.\r\n'
    ).encode('ascii')
    rec=dict(type='Test63-IndexCheck',source=os.environ['GITHUB_SHA'],engine=pins['commit'],
        runtime_zip=digest(raw),test_cpp=digest((src/'index.cpp').read_bytes()),static_imports=sorted(imports),
        gpu='NOT_RUN',files={k:dict(bytes=len(v),sha256=digest(v)) for k,v in sorted(files.items())})
    files['indexcheck-manifest.json']=(json.dumps(rec,indent=2,sort_keys=True)+'\n').encode()
    file=Path('Qwen4-Rulith_gfx1151_Test63-IndexCheck.zip')
    with zipfile.ZipFile(file,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for k,b in sorted(files.items()): z.writestr(k,b)
    with zipfile.ZipFile(file) as z:
        require(inventory(z)==set(files) and all(z.read(k)==b for k,b in files.items()),'file identity')
        z.extractall('check')
    subprocess.run([str((Path('check')/program).resolve()),'--cpu'],cwd='check/hip',timeout=120,check=True)
    print('DEVICE63',file.stat().st_size,digest(file.read_bytes()),digest(exe))
if __name__=='__main__': main()
