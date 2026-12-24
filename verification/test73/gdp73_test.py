"""Simulate the paired kernel against GDP70. Exercise every Check fallback."""
from pathlib import Path
import tempfile,sys,subprocess as sp,os
import hip73
import gdp72_test as old
from hip73 import once
here=Path(__file__).resolve().parent

def run(unit=None):
    k=hip73.KERNEL
    assert k.replace('#pragma unroll 1','#pragma unroll 2').replace('q4r73_gdp','q4r72_gdp')==old.gdp72.KERNEL
    gate=old.hip70.GDP_CALL.split('    if(run70) {')[0]+old.gdp72.GATE+hip73.GATE
    trial=(here.parent/'test67/experts67_check.cuh').read_text(encoding='utf8')
    trial=trial[trial.index('static bool q4r67_trial'):trial.index('static bool q4r67_check')]
    graph='void graph_test(bool){}'
    if unit:
        s=unit.read_bytes().decode()
        for part in (k,old.gdp72.KERNEL,old.hip70.GDP,gate,trial,old.hip69.flag,hip73.CHECK,
                     'q4r70_interval(run73 ? 16 : run72 ? 15 : run70 ? 4 : overlap ? 10 : 9);',
                     'check ? (run73 ? 3*size : run72 ? 2*size : size) : 1',
                     'q4r72_gdp<n><<<stride/8,dim3(32,4),0,stream>>>(Q,K,V,a,y+2*size);',
                     'q4r73_gdp<n><<<stride/8,dim3(32,4),0,stream>>>(Q,K,V,a,y);',
                     'if(run73) CUDA_CHECK(cudaMemcpyAsync(pair.data(),y+2*size,size*sizeof(float),cudaMemcpyDeviceToHost,stream));'):
            assert s.count(part)==1,part[:80]
        s=unit.with_name('ggml-cuda.cu').read_bytes().decode()
        names=s.split('static const char * names70[]=',1)[1].split('};',1)[0].split(',')
        assert len(names)==17 and names[15:]==['"gdp72"','"gdp73"'] and 'path<16 ? "Q4R_SAMPLE72" : "Q4R_SAMPLE73"' in s
        a=s.index('static bool q4r_gdp67(')
        graph=old.GRAPH.replace('@FUNCTION@',s[a:s.index('\n}',a)+2]).replace('overlap,false)==72','overlap,false)==73')
    check='const bool failed=[&]()->bool{\n'+hip73.CHECK+'\nreturn false;'
    gate=once(gate,'    const bool run73=', '    bad73.store(disable);\n    const bool run73=')
    code=old.DRIVER
    for a,b in [('q4r72_gdp<n>','q4r73_gdp<n>'),('return run72 ?','return run73 ? 73 : run72 ?'),
                ('&& chosen!=67 ? 70 : 67','? (chosen==73 ? 72 : chosen) : 67'),
                ('previous(size);','previous(size),pair(size);\n    if(which&4) pair.back()=-0.0f;'),
                ('bool run72=true;','std::atomic<bool> bad73{false}; bool run73=true;'),
                ('bad72.load()==bool(which)','bad73.load()==bool(which) && bad72.load()==bool(which&4)'),
                ('i<4;++i) assert(compare72','i<8;++i) assert(compare72'),
                ('@KERNEL@',old.hip70.GDP+k),('@POLICY@',trial+old.hip69.flag),('@GATE@',gate),('@GRAPH@',graph),('@CHECK@',check)]:
        code=once(code,a,b)
    env={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','STRIX_','NEMO_','GGML_'))}
    fast=dict(Q4R_GDP67='1',Q4R_GDP70='1',Q4R_TEST72='1',Q4R_GDP72='1',Q4R_TEST73='1',Q4R_GDP73='1')
    cases=[(73,fast),(67,{}),(73,dict(fast,Q4R_TEST71='1'))]
    for key in ('Q4R_TEST73','Q4R_GDP73','Q4R_TEST72','Q4R_GDP72','Q4R_GDP70'):
        fallback=72 if key.endswith('73') else 70 if key.endswith('72') else 67
        cases.append((fallback,{k:v for k,v in fast.items() if k!=key}))
        for invalid in ('','0','01','yes'):
            cases.append((fallback,{**fast,key:invalid}))
    for key in ('Q4R_TEST67','Q4R_TEST68','Q4R_TEST69','Q4R_TEST70','Q4R_TEST71','STRIX_MMVQ_SK'):
        cases.append((70 if key=='Q4R_TEST71' else 67,{**fast,key:'0'}))
    graphs=[(False,{'Q4R_GDP67':'0'}),(False,{'Q4R_PROFILE':'0'}),
            (False,{'Q4R_COMPAT45':'1'}),(False,{'NEMO_QKV_PACK':'0'}),
            (False,{'STRIX_MMVQ_I8':'0'}),(False,{'STRIX_MMVQ_I8_CHECK':'0'}),
            (False,{'Q4R_NANO_CHECK67':'1'}),(True,{'Q4R_NANO_CHECK67':'1','GGML_CUDA_DISABLE_GRAPHS':'1'}),
            (False,{'Q4R_GDP_PARALLEL67':'1','GGML_CUDA_DISABLE_GRAPHS':'1'})]
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'probe.cpp'
        exe=path.with_suffix('')
        build=['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror','-Wno-unknown-pragmas',
               '-fsanitize=undefined','-fno-sanitize-recover=all','-ffp-contract=off',str(path),'-o',str(exe)]
        for mutate in (True,False):
            path.write_text('#define MUTATION\n'+once(code,'W[k+i*blocks]','W[k]') if mutate else code)
            sp.run(build,check=True,timeout=90)
            if not mutate:
                for expected,overrides in cases:
                    sp.run([exe,str(expected)],env={**env,**overrides},check=True,timeout=10)
                if unit:
                    for enabled,overrides in graphs:
                        sp.run([exe,'graph',str(int(enabled))],env={**env,**fast,**overrides},check=True,timeout=10)
            run=sp.run([exe],env={**env,**fast},check=True,timeout=90,stderr=sp.PIPE,text=True)
            if not mutate:
                for tag,n in [('Q4R_CHECK73',8),('equal=1 gdp72=1 gdp70=1 reference=1 disabled=0',1),
                              ('fallback=gdp72',1),('fallback=gdp70',2),('fallback=native',4)]:
                    assert run.stderr.count(tag)==n,run.stderr
            else: assert not run.stderr,run.stderr
    print('PASS73 GDP',len(cases),'policies, 152064 outputs, mutation and 8 Check outcomes, graph:',
          f'PASS (+{len(graphs)} veto/check cases)' if unit else 'NOT_RUN')

if __name__=='__main__': run(Path(sys.argv[1]) if len(sys.argv)>1 else None)
