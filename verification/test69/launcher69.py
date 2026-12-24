"""One Studio launcher. Extend the pinned Test68 selector, keeping its controls."""
from pathlib import Path
import json,os,struct,subprocess as sp,sys,tempfile
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test68'))
import launcher68
prior=launcher68.prior
from portable import digest,require,pe
pin=json.loads((here.parent/'test68/complete.json').read_bytes())

# The C++ row getter aborts on unsupported tensor types. Check the first
# shard's table using its original open handle. Never read a tensor here.
inspect=r'''
    bool supported69(uint64_t tensors) {
        if (tensors>65536) return false;
        for (uint64_t i=0;i<tensors;++i) {
            const auto key69=str();
            const auto dims69=get<uint32_t>();
            if (dims69<1 || dims69>4) return false;
            uint64_t shape69[4]={};
            for (uint32_t j=0;j<dims69;++j) shape69[j]=get<uint64_t>();
            const auto kind69=get<uint32_t>();
            (void)get<uint64_t>();
            if (key69!="token_embd.weight") continue;
            if (dims69!=2 || shape69[0]!=3072 || shape69[1]!=262144) return false;
            switch(kind69) {
                case 0: case 1: case 2: case 3: case 6: case 7: case 8:
                case 10: case 11: case 12: case 13: case 14: case 30: return true;
                default: return false;
            }
        }
        return false;
    }
'''
options69=r'''
    const bool base69=folder68==L"Test69-Base" && !env(L"Q4R_RADEON67");
    const bool on69=!base69 && permitted63(L"Q4R_TEST69");
    if (on69 && !control) option(L"Q4R_PACK69",L"1");
    if (on69 && (name==L"Fast" || check)) {
        option(L"Q4R_STRIPE69",L"1");
        option(L"Q4R_D269",check?L"check":L"1");
        if (embed69) {
            option(L"Q4R_EMBED69",L"1");
            option(L"Q4R_JIT69",L"1");
        }
    }
    const auto d69=env(L"Q4R_D269").value_or(L"");
    const bool inherited69=env(L"Q4R_RADEON67").has_value();
    std::fprintf(stderr,"Q4R_TEST69 profile=%ls requested=%d base=%d pack=%d stripe=%d d2=%d embedding=%d shadow=%d inherited=%d\n",
        name.c_str(),int(matched==total),int(base69),yes68(L"Q4R_PACK69"),yes68(L"Q4R_STRIPE69"),
        d69==L"check"?2:int(d69==L"1"),int(embed69),yes68(L"Q4R_EMBED69") && yes68(L"Q4R_JIT69") ? 1:0,int(inherited69));
'''

def source(m):
    code,options=launcher68.source(m)
    replace=prior.replace_once
    s=code.decode().replace('Test68-Check','Test69-Check').replace('Test68-Control','Test69-Control')
    s=replace(s,'namespace radeon67 {','namespace radeon67 {\nstatic bool embed69=false;')
    s=replace(s,'    bool nano() {',inspect+'\n    bool nano() {')
    s=replace(s,'        (void)get<uint64_t>();\n        const auto n=get<uint64_t>();',
              '        const auto count69=get<uint64_t>();\n        const auto n=get<uint64_t>();')
    a='        return arch && dim==3072u &&'
    s=replace(s,a,'''        if (arch && dim==3072u && blocks==40u && head.value_or(0)==0) {
            try { embed69=supported69(count69); } catch(...) { embed69=false; }
        }
'''+a)
    s=replace(s,'\n}\n}\n\nint wmain(',options69+'\n}\n}\n\nint wmain(')
    return s.encode(),options

def compile_wrapper(m):
    code,options=source(m)
    Path('options63.h').write_bytes(options)
    Path('launcher69.cpp').write_bytes(code)
    sp.run(['cl.exe','/nologo','/std:c++17','/MT','/utf-8','/W4','/WX','/O2','/EHsc','/D_CRT_SECURE_NO_WARNINGS',
        '/I'+str(prior.src),'launcher69.cpp','/Fe:launcher69.exe','/link','/Brepro','/INCREMENTAL:NO'],check=True)

def validate(m,image,sha):
    require(set(pe(image)[0])=={'kernel32.dll'} and b'Q4R_TEST69 profile=' in image,'wrapper PE')
    code,options=source(m)
    m['variant'].update(launcher_source=sha,launcher_cpp=digest(code),options_sha256=digest(options),
        base_launcher=pin['launcher'],base_archive=pin['digest'],radeon_profile='Fast',
        check_folder='Test69-Check',control_folder='Test69-Control',baseline_folder='Test69-Base',
        jit_shadow=True,draft_candidates=True,expert_spans=True,expert_stripes=True)

def probes():
    prior.probes('Fast')
    def string(b):return struct.pack('<Q',len(b))+b
    def gguf(kind=8,width=3072,rows=262144):
        data=b'GGUF'+struct.pack('<IQQ',3,2,3)+string(b'general.architecture')+struct.pack('<I',8)+string(b'nemochonk')
        for k,n in [(b'block_count',40),(b'embedding_length',3072)]:
            data+=string(b'nemochonk.'+k)+struct.pack('<II',4,n)
        for k in (b'output.weight',b'token_embd.weight'):
            data+=string(k)+struct.pack('<IQQIQ',2,width,rows,kind,0)
        return data
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_','NEMO_','GH_TOKEN','GITHUB_TOKEN'))}
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'probe 69.gguf'
        def probe(folder,expected,data=None,**override):
            path.write_bytes(gguf() if data is None else data)
            p=sp.run([(folder/prior.exe).resolve(),'--model',path,'--version'],cwd=d,env=dict(env,**override),
                     stdout=sp.PIPE,stderr=sp.STDOUT,timeout=30)
            require(p.returncode==0 and expected.encode() in p.stdout,str(p.stdout[-1400:]))
            print('PASS69',expected)
        f=prior.dest
        normal='Q4R_TEST69 profile=Fast requested=1 base=0 pack=1 stripe=1 d2=1 embedding=1 shadow=1'
        for kind in (0,1,8,12,14,30):probe(f,normal,gguf(kind))
        for bad in (gguf(37),gguf(width=1024),gguf(rows=256),gguf()[:-12]):
            probe(f,'d2=1 embedding=0 shadow=0',bad)
        probe(f,'Q4R_RADEON67_SKIP',Q4R_TEST68='0')
        probe(f,'base=0 pack=0 stripe=0 d2=0 embedding=1 shadow=0',Q4R_TEST69='0')
        for key in ('Q4R_DICT68','Q4R_PP68','Q4R_HIP68','Q4R_LOG68','Q4R_PACK69','Q4R_STRIPE69','Q4R_D269','Q4R_EMBED69','Q4R_JIT69'):
            probe(f,'Q4R_TEST69 profile=Fast requested=0',**{key:'0'})
        for name,expected in [('Check','Check requested=1 base=0 pack=1 stripe=1 d2=2'),('Base','Fast requested=1 base=1 pack=0 stripe=0 d2=0'),('Control','Control requested=1 base=0 pack=0 stripe=0 d2=0')]:
            moved=f.rename('Test69-'+name)
            try:
                probe(moved,'Q4R_TEST69 profile='+expected)
                probe(moved,normal+' inherited=1',Q4R_RADEON67='Fast')
            finally:
                moved.rename(f)
if __name__=='__main__':
    files=prior.base()
    manifest=json.loads(files[prior.manifest])
    compile_wrapper(manifest)
    files[prior.exe]=Path('launcher69.exe').read_bytes()
    validate(manifest,files[prior.exe],os.environ['GITHUB_SHA'])
    for k,data in files.items():
        p=prior.dest/k
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
    probes()
