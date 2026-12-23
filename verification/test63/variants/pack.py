"""Build explicitly selected profile test launchers for an audited export."""
from pathlib import Path
import io, json, os, re, subprocess as sp, sys, zipfile
here = Path(__file__).resolve().parent
root = here.parents[2]
sys.path.insert(0,str(root/'research/test63'))
from portable import closure, digest, inventory, pe, require

def index(data):
    return {'bytes':len(data), 'sha256':digest(data)}

PROFILES={
    "PP": {
        "Q4R_NANO_PREFILL62": "1"
    },
    "Duo": {
        "Q4R_NANO_PREFILL62": "1",
        "Q4R_NANO_TABLE62": "1"
    },
    "Index": {
        "Q4R_NANO_PREFILL62": "1",
        "Q4R_NANO_INDEX63": "1"
    },
    "Gather": {
        "Q4R_NANO_PREFILL62": "1",
        "Q4R_NANO_GATHER63": "1"
    },
    "Trace": {
        "Q4R_NANO_PREFILL62": "1",
        "Q4R_TRACE63": "1",
        "Q4R_NANO_MIX63": "1",
        "Q4R_GPU62": "2",
        "Q4R_NANO_EXPERT63": "1"
    },
    "TracePP": {
        "Q4R_NANO_PREFILL62": "1",
        "Q4R_TRACE63": "1",
        "Q4R_GPU62": "1"
    }
}
def trial(folder, flags, name):
    exe=folder/'hip/llama-server.exe'
    count=len(flags)
    tests=[({},count,count),(flags,0,count),({'Q4R_TEST62':'0'},0,0),({'Q4R_TEST63':'0'},0,0)]
    tests.extend(({key:'0'},count-1,count-1) for key in flags)
    for override, changed, matched in tests:
        env=dict(os.environ)
        for key in {'Q4R_TEST62','Q4R_TEST63'} | {k for opts in PROFILES.values() for k in opts}:
            env.pop(key,None)
        env.update(override)
        p=sp.run([exe.resolve(),'--version'],cwd=folder,env=env,stdout=sp.PIPE,stderr=sp.STDOUT,timeout=60)
        marker=f'Q4R_VARIANT63 profile={name} set={changed} requested={int(count==matched)} matched={matched}'
        require(not p.returncode and marker.encode() in p.stdout, 'profile version/veto '+marker+' '+str(p.returncode))

def header(name, flags):
    assert re.fullmatch('[A-Za-z]+',name)
    assert all(re.fullmatch('Q4R_[A-Z0-9_]+',k) and v in ('1','2') for k,v in flags.items())
    pairs=','.join('{L"'+k+'",L"'+v+'"}' for k,v in flags.items())
    return f'constexpr char label63[]="{name}";\nconstexpr option63 options63[]={{'+pairs+'};\n'

def build():
    sha=os.environ['GITHUB_SHA']
    pins,=json.loads((root/'verification/analysis63/artifacts.json').read_bytes())
    original=Path('63-package.zip')
    require(digest(original.read_bytes())==pins['package']['sha256'],'base package')
    with zipfile.ZipFile(original) as outer:
        inner,=inventory(outer)
        raw=outer.read(inner)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        base={n:z.read(n) for n in inventory(z)}
        z.extractall("Studio")
    payload='hip/llama-server.exe'
    wrapper=json.loads(base['licenses/profile-wrapper-provenance.json'])
    # Test42 rebuilt the pinned Test26 sources. Its new image, retained
    # by Test43, has a different hash from the older Test26 binary.
    history=json.loads(base['licenses/test26-manifest.json'])['files'][payload]
    require(history['sha256']==wrapper['sha256'],'original Test26 provenance')
    for stage in (42,43):
        proof=json.loads(base[f'licenses/test{stage}-manifest.json'])['files'][payload]
        require(index(base[payload])=={k:proof[k] for k in ('bytes','sha256')},'base launcher identity')
    for f in ('launcher.cpp','profiles.hpp'):
        content=(root/'research/test26_profiles'/f).read_bytes().replace(b'\r\n',b'\n')
        require(digest(content)==wrapper['sources'][f],'original wrapper '+f)
    require(base['hip/q4r-profile.txt'].strip()==b'auto-mtp','profile')
    require('hip/q4r-pathfix.exe' in base,'path fix')
    for name,flags in PROFILES.items():
        options=header(name,flags).encode('ascii')
        Path('options63.h').write_bytes(options)
        output=Path('launcher'+name+'.exe')
        sp.run(['cl.exe','/nologo','/std:c++17','/MT','/utf-8','/W4','/WX','/O2','/EHsc','/D_CRT_SECURE_NO_WARNINGS',
                '/I'+str(Path.cwd()),str(here/'main.cpp'),'/Fe:'+str(output),
                '/link','/Brepro','/INCREMENTAL:NO'],check=True)
        changed=dict(base)
        changed[payload]=output.read_bytes()
        require(set(pe(changed[payload])[0])==set(pe(base[payload])[0])=={'kernel32.dll'},'profile imports')
        title='Test63-Nano-'+name
        changed['START_HIER.txt']=(
            title+' | Experimentelles Vergleichspaket fuer Windows x64, gfx1151\r\n'
            'In einen neuen Ordner entpacken. In Studio hip auswaehlen, .kpack daneben belassen.\r\n'
            'Setzt im Prozess bei fehlender Vorgabe '+', '.join(k+'='+v for k,v in flags.items())+'. Keine GPU-Freigabe.\r\n'
            'Mit Test63-Studio unter gleichen Bedingungen vergleichen. Keine produktiven Schreibtests.\r\n'
        ).encode('ascii')
        manifest=json.loads(changed.pop('portable-manifest.json'))
        require(manifest['build_id']==pins['commit'],'engine identity')
        manifest.update(variant=dict(name=title,defaults=flags,options_sha256=digest(options),launcher_source=sha,
            launcher_cpp=digest((here/'main.cpp').read_bytes()),base_inner=digest(raw),
            base_outer=pins['package']['sha256'],base_launcher=digest(base[payload]),launcher_parents={n:wrapper['sources'][n] for n in ('launcher.cpp','profiles.hpp')}))
        manifest['checks']['pe']=closure(changed)
        manifest['files']={n:index(b) for n,b in sorted(changed.items())}
        changed['portable-manifest.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
        target=Path('Qwen4-Rulith_Portable_gfx1151_'+title+'.zip')
        with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
            for n,b in sorted(changed.items()):
                z.writestr(n,b)
        with zipfile.ZipFile(target) as z:
            require(inventory(z)==set(base),'variant contents')
            delta={n for n in base if z.read(n)!=base[n]}
            require(delta=={payload,'START_HIER.txt','portable-manifest.json'},'variant delta')
            require(all(index(z.read(n))==m for n,m in manifest['files'].items()),'variant manifest')
            z.extractall(name)
        trial(Path(name),flags,name)
        print('VARIANT63',name,target.stat().st_size,digest(target.read_bytes()),digest(changed[payload]),flush=True)
if __name__=='__main__':
    build()
