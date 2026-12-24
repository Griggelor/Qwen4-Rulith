"""Rebuild only the native Studio launcher. Keep the Test67 backend byte-identical."""
import json, os, struct, subprocess as sp, sys, tempfile, zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[2]
sys.path.insert(0,str(root/'verification/test63/variants'))
from pack import index, header, trial
from portable import digest, inventory, closure, pe, require
pin=json.loads((here.parent/'complete.json').read_bytes())
src=root/'research/test26_profiles'
dest=Path('Complete')
archive=Path('Test67-Nano-Complete.zip')
exe='hip/llama-server.exe'
manifest='portable-manifest.json'
note='START_HIER.txt'
descriptions={'Check':'Referenzvergleich, Graphen aus. Keine Zeitmessung.',
              'Control':'Kontrolle mit PAIR54 und W1_60, ohne P1/P2.',
              'Prefill':'PAIR54 und W1_60 plus P1/P2. Mit Control vergleichen.',
              'Fast':'P1/P2, E1/E2, GDP, voller Entwurfskopf und lange Indexauswahl.'}

def fetch():
    with archive.open('xb') as f:
        sp.run(['gh','api','repos/Griggelor/Qwen4-Rulith/actions/artifacts/'+str(pin['id'])+'/zip'],stdout=f,check=True)
    authenticate()

def authenticate():
    require(archive.stat().st_size==pin['size'] and digest(archive.read_bytes())==pin['digest'],'Test67 archive')

def base():
    authenticate()
    with zipfile.ZipFile(archive) as z:
        files={k:z.read(k) for k in inventory(z)}
    require(len(files)==335 and digest(files[exe])==pin['launcher'] and digest(files[manifest])==pin['manifest'],'base')
    return files

def replace_once(s,a,b):
    require(s.count(a)==1,'source marker '+a)
    return s.replace(a,b)

def source(profile,m):
    v=m['variant']
    for file,h in v['launcher_parents'].items():
        require(digest((src/file).read_text().encode())==h,file)
    parent=(root/'verification/test63/complete/main.cpp').read_text()
    require(digest(parent.encode())=='2c90d666ec6f42b70606081d25872a4403150254b2730003b884740b7a13905d','Complete')
    s=replace_once(parent,'#include "../../../research/test26_profiles/launcher.cpp"',(src/'launcher.cpp').read_text())
    s=replace_once(s,'static DWORD launch(){','static bool graphs67=false;\nstatic DWORD launch(){')
    s=replace_once(s,'if(!p)fail("profile_not_allowed");','''if(!p)fail("profile_not_allowed");
    Profile selected67=*p;
    if(graphs67) selected67.graphs_off=true;
    p=&selected67;''')
    s=replace_once(s,'int main() {',f'#define DEFAULT67 L"{profile}"\n'+(here/'select.hpp').read_text()+'\nint wmain(int argc,wchar_t **argv) {')
    s=replace_once(s,'select_variant63(); return','select_variant63(); radeon67::select(argc,argv); return')
    return s.encode(),header('Complete',v['defaults']).encode()

def assemble(files,profile,launcher,sha):
    m=json.loads(files[manifest])
    code,options=source(profile,m)
    require(set(pe(launcher)[0])==set(pe(files[exe])[0])=={'kernel32.dll'},'imports')
    out=dict(files)
    out[exe]=launcher
    title='Test67-Radeon-'+profile
    out[note]=('\r\n'.join([title+' | Experiment | Windows x64 | HIP gfx1151',descriptions[profile],
        'Studio schliessen, separat entpacken, hip waehlen, .kpack daneben belassen.',
        'Bisheriges Nano UD-Q4_K_XL, separater Q8_0-MTP-Kopf, BF16-Bildpfad mit FP32-Summen.',
        'Alte Testvariablen entfernen. Q4R_RADEON67 profile='+profile+' im Serverlog suchen.',
        'Check zuerst. Bei Abweichung abbrechen und Test67-Nano-Complete waehlen.',
        'Ein Slot, 2048er Batch und Microbatch, identischer frischer Text. Keine produktiven Schreibtests.',
        'Der Profilmarker allein belegt keine Ausfuehrung. Keine Freigabe auf Hardware.',''])).encode('ascii')
    m['variant'].update(name=title,radeon_profile=profile,experimental_gpu_default=profile!='Control',
        launcher_source=sha,launcher_cpp=digest(code),options_sha256=digest(options),
        base_launcher=pin['launcher'],base_archive=pin['digest'])
    m['checks']['pe']=closure(out)
    m['files']={k:index(v) for k,v in out.items() if k!=manifest}
    out[manifest]=(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()
    require({k for k in out if out[k]!=files[k]}=={exe,note,manifest},'delta')
    return out

def build(profile):
    files=base()
    m=json.loads(files[manifest])
    code,options=source(profile,m)
    Path('options63.h').write_bytes(options)
    Path('launcher67.cpp').write_bytes(code)
    sp.run(['cl.exe','/nologo','/std:c++17','/MT','/utf-8','/W4','/WX','/O2','/EHsc','/D_CRT_SECURE_NO_WARNINGS',
            '/I'+str(src),'launcher67.cpp','/Fe:launcher67.exe','/link','/Brepro','/INCREMENTAL:NO'],check=True)
    out=assemble(files,profile,Path('launcher67.exe').read_bytes(),os.environ['GITHUB_SHA'])
    for k,data in out.items():
        path=dest/k
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
    trial(dest,m['variant']['defaults'],'Complete')
    probes(profile)

def probes(profile):
    clean={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_','NEMO_','GH_TOKEN','GITHUB_TOKEN'))}
    def string(s):
        return struct.pack('<Q',len(s))+s
    def gguf(arch=b'nemochonk',blocks=40,head=0):
        meta=string(b'general.architecture')+struct.pack('<I',8)+string(arch)
        meta+=string(b'tokenizer.ggml.tokens')+struct.pack('<IIQ',9,8,2)+string(b'x')+string(b'yy')
        for k,v in [(b'block_count',blocks),(b'embedding_length',3072),(b'expert_count',512),(b'expert_used_count',10),(b'nextn_predict_layers',head)]:
            meta+=string(b'nemochonk.'+k)+struct.pack('<II',4,v)
        raw=b'GGUF'+struct.pack('<IQQ',3,0,7)+meta
        return raw+b'\0'*(-len(raw)%32)
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'nano probe.gguf'
        def run(data,marker,**env):
            path.write_bytes(data)
            p=sp.run([(dest/exe).resolve(),'-m',path,'--version'],cwd=d,env=dict(clean,**env),stdout=sp.PIPE,stderr=sp.STDOUT,timeout=30)
            require(marker.encode() in p.stdout and (p.returncode==125 if 'error=' in marker else p.returncode==0),str(p.stdout[-1800:]))
            print('PASS67',marker)
        skip='Q4R_RADEON67_SKIP'
        run(gguf(),f'Q4R_RADEON67 profile={profile} requested=1')
        run(gguf(blocks=41,head=1),f'Q4R_RADEON67 profile={profile} requested=1')
        for data in [gguf(b'other'),gguf(blocks=41),gguf()[:85],b'GGUF'+b'\xff'*100]: run(data,skip)
        for key in ['Q4R_PERF_AUTO','Q4R_PROFILE','Q4R_TEST67','Q4R_TEST63','Q4R_TEST62','Q4R_RADEON67']:
            run(gguf(),skip,**{key:'0'})
        run(gguf(),skip,Q4R_TRIAL67='check')
        for name,n in [('Fast',11),('Control',2),('Prefill',4),('Check',13),('Parallel',12),('Shadow',11),('Shortlist',11)]:
            off=int(name in ('Check','Shadow','Parallel','Shortlist'))
            run(gguf(),f'profile={name} requested=1 set={n} matched={n} total={n} graphs_off={off}',Q4R_RADEON67=name)
        run(gguf(),'profile=Fast requested=0',Q4R_RADEON67='Fast',Q4R_NANO_P2_67='0')
        run(gguf(),'error=check_conflict67',Q4R_RADEON67='Check',Q4R_NANO_P2_67='0')
        run(gguf(),'error=inherited_graph_conflict',Q4R_RADEON67='Fast',GGML_CUDA_DISABLE_GRAPHS='0')

def verify(files,profile,sha):
    require(files==assemble(base(),profile,files[exe],sha),'post-test mismatch')
    print('PASS67',profile,digest(files[exe]),digest(files[manifest]),len(files),flush=True)

if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='fetch': fetch()
    elif cmd=='build': build(sys.argv[2])
    elif cmd=='verify':
        verify({p.relative_to(dest).as_posix():p.read_bytes() for p in dest.rglob('*') if p.is_file()},sys.argv[2],os.environ['GITHUB_SHA'])
    else: raise SystemExit('fetch | build PROFILE | verify PROFILE')
