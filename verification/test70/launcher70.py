"""One Studio launcher. Extend the pinned Test69 selector, keeping its controls."""
from pathlib import Path
import json,os,struct,subprocess as sp,sys,tempfile
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test69'))
import launcher69
prior=launcher69.prior
from portable import digest,require,pe
pin=json.loads((here.parent/'test69/complete.json').read_bytes())

options70=r'''
    const bool base70=folder68==L"Test70-Base" && !env(L"Q4R_RADEON67");
    const bool on70=on69 && !base70 && permitted63(L"Q4R_TEST70") && (name==L"Fast" || check);
    if (on70) {
        option(L"Q4R_MEDIA70",L"1");
        option(L"Q4R_OBSERVE70",L"1");
        option(L"Q4R_YIELD70",L"1");
        option(L"Q4R_D270",check?L"check":L"1");
        option(L"Q4R_P170",L"1");
        option(L"Q4R_GDP70",L"1");
        option(L"Q4R_WIDE70",L"1");
    }
    const auto d70=env(L"Q4R_D270").value_or(L"");
    const auto bit70=[](const wchar_t *key) {
        const auto v=env(key);
        return !v?-1:*v==L"1"?1:*v==L"0"?0:-2;
    };
    std::fprintf(stderr,"Q4R_TEST70 profile=%ls requested=%d base=%d active=%d media=%d observer=%d yield=%d d2=%d p1=%d gdp=%d wide=%d mmb=%d q6=%d\n",
        name.c_str(),int(matched==total),int(base70),int(on70),yes68(L"Q4R_MEDIA70"),yes68(L"Q4R_OBSERVE70"),
        yes68(L"Q4R_YIELD70"),d70==L"check"?2:int(d70==L"1"),yes68(L"Q4R_P170"),yes68(L"Q4R_GDP70"),
        yes68(L"Q4R_WIDE70"),bit70(L"LLAMA_MMB"),bit70(L"LLAMA_TRUNK_DECODE_Q6K"));
'''

def source(m):
    code,options=launcher69.source(m)
    s=code.decode().replace('Test70-Check','Test70-Check').replace('Test70-Control','Test70-Control')
    # Test70-Base retains the complete Test69 Fast profile.
    s=prior.replace_once(s,'\n}\n}\n\nint wmain(',options70+'\n}\n}\n\nint wmain(')
    return s.encode(),options

def compile_wrapper(m):
    code,options=source(m)
    Path('options63.h').write_bytes(options)
    Path('launcher70.cpp').write_bytes(code)
    sp.run(['cl.exe','/nologo','/std:c++17','/MT','/utf-8','/W4','/WX','/O2','/EHsc','/D_CRT_SECURE_NO_WARNINGS',
        '/I'+str(prior.src),'launcher70.cpp','/Fe:launcher70.exe','/link','/Brepro','/INCREMENTAL:NO'],check=True)

def validate(m,image,sha):
    require(set(pe(image)[0])=={'kernel32.dll'} and b'Q4R_TEST70 profile=' in image,'wrapper PE')
    code,options=source(m)
    m['variant'].update(launcher_source=sha,launcher_cpp=digest(code),options_sha256=digest(options),
        base_launcher=pin['launcher'],base_archive=pin['digest'],radeon_profile='Fast',
        check_folder='Test70-Check',control_folder='Test70-Control',baseline_folder='Test70-Base',
        live_embedding_check=True,media_by_content=True,verification_costs=True,jit_shadow=True,draft_candidates=True,expert_spans=True,expert_stripes=True)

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
            print('PASS70',expected)
        f=prior.dest
        normal='Q4R_TEST69 profile=Fast requested=1 base=0 pack=1 stripe=1 d2=1 embedding=1 shadow=1'
        for kind in (0,1,8,12,14,30):probe(f,normal,gguf(kind))
        for bad in (gguf(37),gguf(width=1024),gguf(rows=256),gguf()[:-12]):
            probe(f,'d2=1 embedding=0 shadow=0',bad)
        probe(f,'Q4R_RADEON67_SKIP',Q4R_TEST68='0')
        probe(f,'base=0 pack=0 stripe=0 d2=0 embedding=1 shadow=0',Q4R_TEST69='0')
        for key in ('Q4R_DICT68','Q4R_PP68','Q4R_HIP68','Q4R_LOG68','Q4R_PACK69','Q4R_STRIPE69','Q4R_D269','Q4R_EMBED69','Q4R_JIT69'):
            probe(f,'Q4R_TEST69 profile=Fast requested=0',**{key:'0'})
        current='Q4R_TEST70 profile=Fast requested=1 base=0 active=1 media=1 observer=1 yield=1 d2=1 p1=1 gdp=1 wide=1'
        probe(f,current)
        probe(f,current+' mmb=1 q6=0',LLAMA_MMB='1',LLAMA_TRUNK_DECODE_Q6K='0')
        probe(f,'base=0 active=0 media=0 observer=0 yield=0 d2=0 p1=0 gdp=0 wide=0',Q4R_TEST70='0')
        for key in ('MEDIA70','OBSERVE70','YIELD70','D270','P170','GDP70','WIDE70'):
            probe(f,'Q4R_TEST70 profile=Fast requested=0',**{'Q4R_'+key:'0'})
        for name,expected in [('Check','Check requested=1 base=0 active=1 media=1 observer=1 yield=1 d2=2'),('Base','Fast requested=1 base=1 active=0 media=0 observer=0 yield=0 d2=0'),('Control','Control requested=1 base=0 active=0 media=0 observer=0 yield=0 d2=0')]:
            moved=f.rename('Test70-'+name)
            try:
                probe(moved,'Q4R_TEST70 profile='+expected)
                if name=='Base': probe(moved,normal)
                probe(moved,current,Q4R_RADEON67='Fast')
            finally:
                moved.rename(f)
if __name__=='__main__':
    files=prior.base()
    manifest=json.loads(files[prior.manifest])
    compile_wrapper(manifest)
    files[prior.exe]=Path('launcher70.exe').read_bytes()
    validate(manifest,files[prior.exe],os.environ['GITHUB_SHA'])
    for k,data in files.items():
        p=prior.dest/k
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
    probes()
