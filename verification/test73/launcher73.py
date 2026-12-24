"""One portable Studio launcher. Keep the prior job and argument forwarding."""
from pathlib import Path
import json,os,struct,subprocess as sp,sys,tempfile
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test72'))
import launcher72
prior=launcher72.prior
from portable import digest,require,pe
pin=json.loads((here.parent/'test72/complete.json').read_bytes())

options73=r'''
    const bool base73=folder72 && folder68==L"Test73-Base";
    const bool on73=on72 && !base73 && permitted63(L"Q4R_TEST73");
    if(base73 && yes68(L"Q4R_TEST73")) fail("base_conflict73");
    if(on73) {
        option(L"Q4R_TEST73",L"1");
        option(L"Q4R_GDP73",folder72 && folder68==L"Test73-QKV72" ? L"0" : L"1");
        option(L"Q4R_COPY73",folder72 && folder68==L"Test73-Copy72" ? L"0" : L"1");
        option(L"Q4R_MTP73",folder72 && folder68==L"Test73-MTP72" ? L"0" : L"1");
    }
    std::fprintf(stderr,"Q4R_TEST73 profile=%ls requested=%d base=%d active=%d gdp=%d copy=%d mtp=%d\n",
        name.c_str(),int(matched==total),int(base73),int(on73),yes68(L"Q4R_GDP73"),
        yes68(L"Q4R_COPY73"),yes68(L"Q4R_MTP73"));
'''

def source(m):
    code,options=launcher72.source(m)
    require(digest(code)=='39f31e13931aa351c6a49b9c5aa9edd361f8ca5036043ef022636f1e361a7701','Test72 selector pin')
    s=code.decode()
    for label in ('Check','Control','Grid','NoDict','MTP1','MTP2','MTP3'):
        s=prior.replace_once(s,'Test72-'+label,'Test73-'+label)
    s=prior.replace_once(s,'\n}\n}\n\nint wmain(',options73+'\n}\n}\n\nint wmain(')
    return s.encode(),options

def compile_wrapper(m):
    code,options=source(m)
    Path('options63.h').write_bytes(options)
    Path('launcher73.cpp').write_bytes(code)
    sp.run(['cl.exe','/nologo','/std:c++17','/MT','/utf-8','/W4','/WX','/O2','/EHsc','/D_CRT_SECURE_NO_WARNINGS',
        '/I'+str(prior.src),'launcher73.cpp','/Fe:launcher73.exe','/link','/Brepro','/INCREMENTAL:NO'],check=True)

def validate(m,image,sha):
    require(set(pe(image)[0])=={'kernel32.dll'} and b'Q4R_TEST73 profile=' in image,'wrapper PE')
    code,options=source(m)
    m['variant'].update(launcher_source=sha,launcher_cpp=digest(code),options_sha256=digest(options),
        base_launcher=pin['launcher'],base_archive=pin['digest'],radeon_profile='Fast',
        check_folder='Test73-Check',control_folder='Test73-Control',baseline_folder='Test73-Base',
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
            print('PASS73',expected)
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
        full='gdp=1 moe=1 copy=1 mtp=1 track=1'
        quiet='gdp=0 moe=0 copy=0 mtp=0 track=0'
        marker='Q4R_TEST72 profile=Fast requested=1 base=0 active=1 '+full
        probe(f,marker+' grid=0 dict=1 fixed=0 load_options=0')
        for key in ('Q4R_TEST72','Q4R_TEST71','Q4R_TEST70'):
            probe(f,'Q4R_TEST72 profile=Fast requested=1 base=0 active=0 '+quiet,**{key:'0'})
        for key in ('GDP72','MOE72','COPY72','MTP72','TRACK72'):
            probe(f,'Q4R_TEST72 profile=Fast requested=0 base=0 active=1 '+full.replace(key[:-2].lower()+'=1',key[:-2].lower()+'=0'),**{'Q4R_'+key:'0'})
        for name,tail in [('Grid','grid=1 dict=1 fixed=0'),('NoDict','grid=0 dict=0 fixed=0')]+[('MTP'+str(i),'grid=0 dict=1 fixed='+str(i)) for i in (1,2,3)]:
            moved=f.rename('Test73-'+name)
            try:
                probe(moved,marker+' '+tail)
                probe(moved,marker+' grid=0 dict=1 fixed=0',Q4R_RADEON67='Fast')
            finally:
                moved.rename(f)
        for name,expected in [('Check','Check requested=1 base=0 active=1 '+enabled),('Base','Fast requested=1 base=0 active=1 '+enabled),('Control','Control requested=1 base=0 active=0 '+disabled)]:
            moved=f.rename('Test73-'+name)
            try:
                probe(moved,'Q4R_TEST71 profile='+expected)
                if name=='Base':
                    probe(moved,current)
                    probe(moved,marker)
                if name=='Check': probe(moved,'Q4R_TEST72 profile=Check requested=1 base=0 active=1 '+full)
                if name=='Control': probe(moved,'Q4R_TEST72 profile=Control requested=1 base=0 active=0 '+quiet)
                probe(moved,marker,Q4R_RADEON67='Fast')
                if name=='Check': probe(moved,'Q4R_TEST70 profile=Check requested=1 base=0 active=1 media=1 observer=1 yield=1 d2=2')
                probe(moved,new,Q4R_RADEON67='Fast')
            finally:
                moved.rename(f)
        flags='gdp=1 copy=1 mtp=1'
        off='gdp=0 copy=0 mtp=0'
        prefix='Q4R_TEST73 profile=Fast requested=1 base=0 active=1 '
        probe(f,prefix+flags)
        for key in ('TEST70','TEST71','TEST72','TEST73'):
            probe(f,'Q4R_TEST73 profile=Fast requested=1 base=0 active=0 '+off,**{'Q4R_'+key:'0'})
        for label,key in [('QKV72','GDP'),('Copy72','COPY'),('MTP72','MTP')]:
            reduced=flags.replace(key.lower()+'=1',key.lower()+'=0')
            probe(f,prefix.replace('requested=1','requested=0')+reduced,**{'Q4R_'+key+'73':'0'})
            moved=f.rename('Test73-'+label)
            try:
                probe(moved,prefix+reduced)
                probe(moved,prefix+flags,Q4R_RADEON67='Fast')
                probe(moved,prefix.replace('requested=1','requested=0')+flags,**{'Q4R_'+key+'73':'1'})
            finally:
                moved.rename(f)
        for label,record in [('Test72-Base','Fast requested=1 base=0 active=0 '+off),
                             ('Test73-Base','Fast requested=1 base=1 active=0 '+off),
                             ('Test73-Check','Check requested=1 base=0 active=1 '+flags),
                             ('Test73-Control','Control requested=1 base=0 active=0 '+off)]:
            moved=f.rename(label)
            try:
                probe(moved,'Q4R_TEST73 profile='+record)
                if label=='Test72-Base':probe(moved,'Q4R_TEST72 profile=Fast requested=1 base=1 active=0 '+quiet)
                probe(moved,prefix+flags,Q4R_RADEON67='Fast')
            finally:
                moved.rename(f)
if __name__=='__main__':
    files=prior.base()
    manifest=json.loads(files[prior.manifest])
    compile_wrapper(manifest)
    files[prior.exe]=Path('launcher73.exe').read_bytes()
    validate(manifest,files[prior.exe],os.environ['GITHUB_SHA'])
    for k,data in files.items():
        p=prior.dest/k
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
    probes()
