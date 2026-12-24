"""One portable Studio executable. No copied settings or persistent machine changes."""
from pathlib import Path
import json, os, sys, subprocess as sp
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test67/radeon'))
import build as prior
from portable import digest, require, pe

select=r'''
    // An explicit session value wins. A folder suffix is not interpreted.
    const std::wstring folder68=directory().parent_path().filename().wstring();
    const auto name=env(L"Q4R_RADEON67").value_or(
        folder68==L"Test68-Check" ? L"Check" : folder68==L"Test68-Control" ? L"Control" : DEFAULT67);
'''
settings=r'''
    const bool match67=matched==total;
    option(L"Q4R_LOG68",L"1");
    if (!control) option(L"Q4R_HIP68",L"1");
    if (name==L"Fast" || check) option(L"Q4R_DICT68",L"1");
    if (name==L"Fast" || name==L"Prefill") option(L"Q4R_PP68",L"1");
    const auto yes68=[](const wchar_t *key) {return int(env(key).value_or(L"")==L"1");};
    std::fprintf(stderr,"Q4R_TEST68 profile=%ls requested=%d pp=%d hip=%d dict=%d log=%d inherited=%d\n",
        name.c_str(),int(match67 && matched==total),yes68(L"Q4R_PP68"),yes68(L"Q4R_HIP68"),
        yes68(L"Q4R_DICT68"),yes68(L"Q4R_LOG68"),int(env(L"Q4R_RADEON67").has_value()));
'''

def source(m):
    code,options=prior.source('Fast',m)
    replace=prior.replace_once
    s=replace(code.decode(),'    const auto name=env(L"Q4R_RADEON67").value_or(DEFAULT67);',select)
    s=replace(s,'if (name==L"0" ||','if (name==L"0" || !permitted63(L"Q4R_TEST68") ||')
    s=replace(s,'\n}\n}\n\nint wmain(',settings+'\n}\n}\n\nint wmain(')
    return s.encode(),options

def compile_wrapper(m):
    code,options=source(m)
    Path('options63.h').write_bytes(options)
    Path('launcher68.cpp').write_bytes(code)
    sp.run(['cl.exe','/nologo','/std:c++17','/MT','/utf-8','/W4','/WX','/O2','/EHsc','/D_CRT_SECURE_NO_WARNINGS',
        '/I'+str(prior.src),'launcher68.cpp','/Fe:launcher68.exe','/link','/Brepro','/INCREMENTAL:NO'],check=True)

def validate(m,image,sha):
    require(set(pe(image)[0])=={'kernel32.dll'} and b'Q4R_TEST68 profile=' in image,'wrapper PE')
    code,options=source(m)
    m['variant'].update(launcher_source=sha,launcher_cpp=digest(code),options_sha256=digest(options),
        base_launcher=prior.pin['launcher'],base_archive=prior.pin['digest'],radeon_profile='Fast',
        check_folder='Test68-Check',control_folder='Test68-Control',adaptive_tail=True,consensus_suffix=3)

def probes():
    prior.probes('Fast')
    import struct,tempfile
    def st(b): return struct.pack('<Q',len(b))+b
    data=b'GGUF'+struct.pack('<IQQ',3,0,3)+st(b'general.architecture')+struct.pack('<I',8)+st(b'nemochonk')
    for k,n in [(b'block_count',40),(b'embedding_length',3072)]:
        data+=st(b'nemochonk.'+k)+struct.pack('<II',4,n)
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_','NEMO_','GH_TOKEN','GITHUB_TOKEN'))}
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'probe 68.gguf'
        path.write_bytes(data+b'\0'*(-len(data)%32))
        def probe(folder,expected,**override):
            p=sp.run([(folder/prior.exe).resolve(),'--model',path,'--version'],cwd=d,env=dict(env,**override),
                     stdout=sp.PIPE,stderr=sp.STDOUT,timeout=30)
            require(p.returncode==0 and expected.encode() in p.stdout,str(p.stdout[-1400:]))
            print('PASS68',expected)
        f=prior.dest
        probe(f,'Q4R_TEST68 profile=Fast requested=1 pp=1 hip=1 dict=1 log=1 inherited=0')
        probe(f,'Q4R_RADEON67_SKIP',Q4R_TEST68='0')
        for key in ('Q4R_DICT68','Q4R_PP68','Q4R_HIP68','Q4R_LOG68'):
            probe(f,'Q4R_TEST68 profile=Fast requested=0',**{key:'0'})
        for name,expected in [('Check','pp=0 hip=1 dict=1'),('Control','pp=0 hip=0 dict=0')]:
            moved=f.rename('Test68-'+name)
            try:
                probe(moved,'Q4R_TEST68 profile='+name+' requested=1 '+expected)
                probe(moved,'Q4R_TEST68 profile=Fast requested=1 pp=1 hip=1 dict=1 log=1 inherited=1',Q4R_RADEON67='Fast')
            finally:
                moved.rename(f)

if __name__=='__main__':
    files=prior.base()
    manifest=json.loads(files[prior.manifest])
    compile_wrapper(manifest)
    files[prior.exe]=Path('launcher68.exe').read_bytes()
    validate(manifest,files[prior.exe],os.environ['GITHUB_SHA'])
    for k,data in files.items():
        p=prior.dest/k
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
    probes()
