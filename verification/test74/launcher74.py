"""Test74 Studio launcher. Preserve Test73 selectors and argument forwarding."""
from pathlib import Path
import json,os,struct,subprocess as sp,sys,tempfile
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test73'))
import launcher73
prior=launcher73.prior
from portable import digest,require,pe
pin=json.loads((here.parent/'test73/complete.json').read_bytes())

options74=r'''
    // Explicit debugging settings keep their original meaning. Do not mix
    // repeated dispatches, legacy traces or graph vetoes with the experiment.
    const bool manual74=env(L"STRIX_REPEAT") || env(L"STRIX_REPEAT_FILE") ||
        env(L"STRIX_GPU_TIMELINE") || env(L"STRIX_AB") || env(L"GGML_CUDA_DISABLE_GRAPHS") ||
        env(L"STRIX_SKIP_OPS") || env(L"STRIX_SKIP_NODES") || env(L"Q4R_GPU62")!=L"2";
    const bool fast74=on73 && name==L"Fast" && !graphs67 && !manual74;
    if(manual74) std::fprintf(stderr,"Q4R_VETO74 external_graph_controls=1\n");
    const bool base74=folder72 && folder68==L"Test74-Base";
    const bool markers74=folder72 && folder68==L"Test74-Markers";
    const bool timing74=folder72 && folder68==L"Test74-Timing";
    const auto query74=env(L"Q4R_QUERY74");
    const auto metrics74=env(L"Q4R_METRICS74");
    if(query74 && *query74!=L"0" && *query74!=L"1") fail("invalid_query74");
    if(metrics74 && *metrics74!=L"0" && *metrics74!=L"1" && *metrics74!=L"2") fail("invalid_metrics74");
    if(!fast74 && (query74.value_or(L"0")!=L"0" || metrics74.value_or(L"0")!=L"0"))
        fail("profile_conflict74");
    option(L"Q4R_QUERY74",fast74 && !base74 && !markers74 && !timing74 ? L"1" : L"0");
    if(!manual74) option(L"Q4R_METRICS74",fast74 && timing74 ? L"2" : fast74 && markers74 ? L"1" : L"0");
    const int level74=env(L"Q4R_METRICS74")==L"2" ? 2 : yes68(L"Q4R_METRICS74");
    std::fprintf(stderr,"Q4R_TEST74 profile=%ls requested=%d base=%d active=%d query=%d metrics=%d inherited_query=%d inherited_metrics=%d\n",
        name.c_str(),int(matched==total),int(base74),int(fast74),yes68(L"Q4R_QUERY74"),level74,
        int(query74.has_value()),int(metrics74.has_value()));
'''

def source(m):
    code,options=launcher73.source(m)
    require(digest(code)=='c5714da3d4109c78435229541ba35666e7b52bce54eb1f556846c7765e8f4933','Test73 selector pin')
    s=code.decode()
    for label in ('Check','Control','Grid','NoDict','MTP1','MTP2','MTP3','QKV72','Copy72','MTP72'):
        test='folder68==L"Test73-'+label+'"'
        s=prior.replace_once(s,test,'('+test+' || '+test.replace('Test73','Test74')+')')
    s=prior.replace_once(s,'\n}\n}\n\nint wmain(',options74+'\n}\n}\n\nint wmain(')
    return s.encode(),options

def compile_wrapper(m):
    code,options=source(m)
    Path('options63.h').write_bytes(options)
    Path('launcher74.cpp').write_bytes(code)
    sp.run(['cl.exe','/nologo','/std:c++17','/MT','/utf-8','/W4','/WX','/O2','/EHsc','/D_CRT_SECURE_NO_WARNINGS',
        '/I'+str(prior.src),'launcher74.cpp','/Fe:launcher74.exe','/link','/Brepro','/INCREMENTAL:NO'],check=True)

def validate(m,image,sha):
    require(set(pe(image)[0])=={'kernel32.dll'} and b'Q4R_TEST74 profile=' in image,'wrapper PE')
    code,options=source(m)
    m['variant'].update(launcher_source=sha,launcher_cpp=digest(code),options_sha256=digest(options),
        base_launcher=pin['launcher'],base_archive=pin['digest'],radeon_profile='Fast',
        check_folder='Test74-Check',control_folder='Test74-Control',baseline_folder='Test74-Base',
        markers_folder="Test74-Markers",timing_folder="Test74-Timing",
        live_embedding_check=True,media_by_content=True,verification_costs=True,jit_shadow=True,draft_candidates=True,expert_spans=True,expert_stripes=True)

def probes():
    launcher73.probes()
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_','NEMO_','GH_TOKEN','GITHUB_TOKEN'))}
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'probe 74.gguf'
        def string(b):return struct.pack('<Q',len(b))+b
        data=b'GGUF'+struct.pack('<IQQ',3,0,3)+string(b'general.architecture')+struct.pack('<I',8)+string(b'nemochonk')
        for k,n in [(b'block_count',40),(b'embedding_length',3072)]:
            data+=string(b'nemochonk.'+k)+struct.pack('<II',4,n)
        path.write_bytes(data+b'\0'*(-len(data)%32))
        def probe(folder,expected,**override):
            p=sp.run([(folder/prior.exe).resolve(),'--model',path,'--version'],cwd=d,env=dict(env,**override),
                     stdout=sp.PIPE,stderr=sp.STDOUT,timeout=30)
            require(p.returncode==(125 if expected.startswith('error=') else 0) and expected.encode() in p.stdout,str(p.stdout[-1800:]))
            print('PASS74',expected)
        f=prior.dest
        prefix='Q4R_TEST74 profile=Fast requested=1 base=0 active=1 '
        default=prefix+'query=1 metrics=0 inherited_query=0 inherited_metrics=0'
        probe(f,default)
        probe(f,prefix.replace('requested=1','requested=0')+'query=0 metrics=2 inherited_query=1 inherited_metrics=1',
              Q4R_QUERY74='0',Q4R_METRICS74='2')
        probe(f,default.replace('inherited_query=0','inherited_query=1'),Q4R_QUERY74='1')
        for flag in ('STRIX_REPEAT','STRIX_REPEAT_FILE','STRIX_GPU_TIMELINE','STRIX_AB','GGML_CUDA_DISABLE_GRAPHS','STRIX_SKIP_OPS','STRIX_SKIP_NODES','Q4R_GPU62'):
            if flag=='GGML_CUDA_DISABLE_GRAPHS':
                # The inherited Test26 graph guard also blocks startup itself.
                probe(f,'error=inherited_graph_conflict',**{flag:'1'})
            else:
                probe(f,'Q4R_VETO74 external_graph_controls=1',**{flag:'1'})
                probe(f,'active=0 query=0 metrics=0',**{flag:'1'})
            probe(f,'error=profile_conflict74',Q4R_QUERY74='1',**{flag:'1'})
        probe(f,'error=invalid_query74',Q4R_QUERY74='2')
        probe(f,'error=invalid_metrics74',Q4R_METRICS74='01')
        for key in ('TEST70','TEST71','TEST72','TEST73'):
            probe(f,prefix.replace('active=1','active=0')+'query=0 metrics=0',**{'Q4R_'+key:'0'})
        for label in ('Base','Markers','Timing','Check','Control','Grid','NoDict','MTP1','MTP2','MTP3','QKV72','Copy72','MTP72'):
            moved=f.rename('Test74-'+label)
            try:
                if label in ('Check','Control'):
                    probe(moved,f'Q4R_TEST74 profile={label} requested=1 base=0 active=0 query=0 metrics=0')
                    probe(moved,'error=profile_conflict74',Q4R_QUERY74='1')
                    probe(moved,'error=profile_conflict74',Q4R_METRICS74='1')
                elif label in ('Base','Markers','Timing'):
                    mode=('Base','Markers','Timing').index(label)
                    probe(moved,prefix.replace('base=0','base='+str(int(mode==0)))+f'query=0 metrics={mode}')
                    probe(moved,'query=1 metrics=0 inherited_query=1 inherited_metrics=1',Q4R_QUERY74='1',Q4R_METRICS74='0')
                else:
                    probe(moved,default)
                    probe(moved,{'Grid':' grid=1 dict=1 fixed=0','NoDict':' grid=0 dict=0 fixed=0',
                        'QKV72':'gdp=0 copy=1 mtp=1','Copy72':'gdp=1 copy=0 mtp=1','MTP72':'gdp=1 copy=1 mtp=0'}.get(label,' grid=0 dict=1 fixed='+label[-1]))
                probe(moved,default,Q4R_RADEON67='Fast')
            finally:
                moved.rename(f)
if __name__=='__main__':
    files=prior.base()
    manifest=json.loads(files[prior.manifest])
    compile_wrapper(manifest)
    files[prior.exe]=Path('launcher74.exe').read_bytes()
    validate(manifest,files[prior.exe],os.environ['GITHUB_SHA'])
    for k,data in files.items():
        p=prior.dest/k
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
    probes()
