"""One Studio launcher. Extend the pinned Test70 selector, keeping its controls."""
from pathlib import Path
import json,os,struct,subprocess as sp,sys,tempfile
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test70'))
import launcher70
prior=launcher70.prior
from portable import digest,require,pe
pin=json.loads((here.parent/'test70/complete.json').read_bytes())

options71=r'''
    const bool base71=folder68==L"Test71-Base" && !env(L"Q4R_RADEON67");
    const bool on71=on70 && !base71 && permitted63(L"Q4R_TEST71");
    if (on71) {
        option(L"Q4R_P171",L"1");
        option(L"Q4R_P271",L"1");
        option(L"Q4R_DECODE71",L"1");
        option(L"Q4R_COPY71",L"1");
        option(L"Q4R_RANK71",L"1");
        option(L"Q4R_PAIR71",L"1");
        option(L"Q4R_TRACK71",L"1");
    }
    std::fprintf(stderr,"Q4R_TEST71 profile=%ls requested=%d base=%d active=%d p1=%d p2=%d decode=%d copy=%d rank=%d pair=%d track=%d\n",
        name.c_str(),int(matched==total),int(base71),int(on71),yes68(L"Q4R_P171"),yes68(L"Q4R_P271"),
        yes68(L"Q4R_DECODE71"),yes68(L"Q4R_COPY71"),yes68(L"Q4R_RANK71"),yes68(L"Q4R_PAIR71"),yes68(L"Q4R_TRACK71"));
'''

def source(m):
    code,options=launcher70.source(m)
    s=code.decode().replace('Test70-Check','Test71-Check').replace('Test70-Control','Test71-Control')
    # Test71-Base retains the complete Test70 Fast profile.
    s=prior.replace_once(s,'\n}\n}\n\nint wmain(',options71+'\n}\n}\n\nint wmain(')
    return s.encode(),options

def compile_wrapper(m):
    code,options=source(m)
    Path('options63.h').write_bytes(options)
    Path('launcher71.cpp').write_bytes(code)
    sp.run(['cl.exe','/nologo','/std:c++17','/MT','/utf-8','/W4','/WX','/O2','/EHsc','/D_CRT_SECURE_NO_WARNINGS',
        '/I'+str(prior.src),'launcher71.cpp','/Fe:launcher71.exe','/link','/Brepro','/INCREMENTAL:NO'],check=True)

def validate(m,image,sha):
    require(set(pe(image)[0])=={'kernel32.dll'} and b'Q4R_TEST71 profile=' in image,'wrapper PE')
    code,options=source(m)
    m['variant'].update(launcher_source=sha,launcher_cpp=digest(code),options_sha256=digest(options),
        base_launcher=pin['launcher'],base_archive=pin['digest'],radeon_profile='Fast',
        check_folder='Test71-Check',control_folder='Test71-Control',baseline_folder='Test71-Base',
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
            print('PASS71',expected)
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

        enabled='p1=1 p2=1 decode=1 copy=1 rank=1 pair=1 track=1'
        disabled='p1=0 p2=0 decode=0 copy=0 rank=0 pair=0 track=0'
        new='Q4R_TEST71 profile=Fast requested=1 base=0 active=1 '+enabled
        probe(f,new)
        probe(f,'Q4R_TEST71 profile=Fast requested=1 base=0 active=0 '+disabled,Q4R_TEST71='0')
        probe(f,'Q4R_TEST71 profile=Fast requested=1 base=0 active=0 '+disabled,Q4R_TEST70='0')
        for key in ('P171','P271','DECODE71','COPY71','RANK71','PAIR71','TRACK71'):
            probe(f,'Q4R_TEST71 profile=Fast requested=0',**{'Q4R_'+key:'0'})
        for name,expected in [('Check','Check requested=1 base=0 active=1 '+enabled),('Base','Fast requested=1 base=1 active=0 '+disabled),('Control','Control requested=1 base=0 active=0 '+disabled)]:
            moved=f.rename('Test71-'+name)
            try:
                probe(moved,'Q4R_TEST71 profile='+expected)
                if name=='Base': probe(moved,current)
                if name=='Check': probe(moved,'Q4R_TEST70 profile=Check requested=1 base=0 active=1 media=1 observer=1 yield=1 d2=2')
                probe(moved,new,Q4R_RADEON67='Fast')
            finally:
                moved.rename(f)
if __name__=='__main__':
    files=prior.base()
    manifest=json.loads(files[prior.manifest])
    compile_wrapper(manifest)
    files[prior.exe]=Path('launcher71.exe').read_bytes()
    validate(manifest,files[prior.exe],os.environ['GITHUB_SHA'])
    for k,data in files.items():
        p=prior.dest/k
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
    probes()
