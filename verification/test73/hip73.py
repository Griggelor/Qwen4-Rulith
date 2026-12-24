"""One loop hint on the verified Test72 GDP, with independent tracing and validation."""
from pathlib import Path
import hashlib,json,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test72'))
import gdp72
pins=json.loads((here.parent/'test72/hip.json').read_bytes())['hip72']

def once(s,a,b):
    if s.count(a)!=1: raise ValueError('Test73 source drift '+a[:72])
    return s.replace(a,b)

KERNEL=once(once(gdp72.KERNEL,'q4r72_gdp','q4r73_gdp'),'#pragma unroll 2','#pragma unroll 1')
GATE='''    static const bool short73=q4r67_trial("Q4R_TEST73") && q4r67_trial("Q4R_GDP73");
    static std::atomic<bool> bad73{false};
    const bool run73=run72 && short73 && !bad73.load();'''
CHECK=r'''        if(run73) {
            const bool valid72=!memcmp(pair.data(),b.data(),size*sizeof(float));
            const bool valid70=!memcmp(previous.data(),b.data(),size*sizeof(float));
            const bool fail73=different || !valid72 || !valid70;
            static std::atomic<bool> checked73[5]{};
            if(fail73 || !checked73[t].exchange(true))
                fprintf(stderr,"Q4R_CHECK73 path=gdp rows=%d equal=%d gdp72=%d gdp70=%d reference=1 disabled=%d\n",
                        t,int(!different),int(valid72),int(valid70),int(fail73));
            if(fail73) {
                bad73.store(true);
                if(!valid72) bad72.store(true);
                if(!valid70) bad.store(true);
                fprintf(stderr,"Q4R_GDP73 mismatch=1 reference=1 disabled=1 fallback=%s\n",
                        !valid70 ? "native" : !valid72 ? "gdp70" : "gdp72");
                return true;
            }
        }'''
def transform(s):
    s=once(s,gdp72.KERNEL,gdp72.KERNEL+KERNEL)
    a='    const bool run72=run70 && pair72 && !bad72.load();'
    s=once(s,a,a+'\n'+GATE)
    s=once(s,'(run72 ? 2*size : size)','(run73 ? 3*size : run72 ? 2*size : size)')
    a='            q4r72_gdp<n><<<stride/8,dim3(32,4),0,stream>>>(Q,K,V,a,y);'
    s=once(s,a,'''            if(run73) {
                q4r73_gdp<n><<<stride/8,dim3(32,4),0,stream>>>(Q,K,V,a,y);
                if(check) {
                    CUDA_CHECK(cudaGetLastError());
                    q4r72_gdp<n><<<stride/8,dim3(32,4),0,stream>>>(Q,K,V,a,y+2*size);
                }
            } else {
    '''+a+'''
            }''')
    a='        static std::atomic<unsigned> seen72[5]{};'
    b='    } else if(run70) {\n        const auto launch70'
    prior=a+s.split(a)[1].split(b)[0]
    def indent(t):return ''.join('    '+x for x in t.splitlines(True))
    s=once(s,prior,'        if(run73) {\n'+indent(prior.replace('seen72','seen73').replace('Q4R_GDP72','Q4R_GDP73'))+
           '        } else {\n'+indent(prior)+'        }\n')
    s=once(s,'q4r70_interval(run72 ? 15','q4r70_interval(run73 ? 16 : run72 ? 15')
    a='        std::vector<float> previous(run72 ? size : 0);'
    s=once(s,a,a+'''
        std::vector<float> pair(run73 ? size : 0);
        if(run73) CUDA_CHECK(cudaMemcpyAsync(pair.data(),y+2*size,size*sizeof(float),cudaMemcpyDeviceToHost,stream));''')
    a='        if(run72) {\n            const bool same70='
    return once(s,a,CHECK+' else '+a.lstrip())

def dispatch(s):
    s=once(s,'"pair_down","gdp72"};', '"pair_down","gdp72","gdp73"};')
    return once(s,' : "Q4R_SAMPLE72",computes',' : path<16 ? "Q4R_SAMPLE72" : "Q4R_SAMPLE73",computes')

def record(b):
    return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())

def install(src):
    todo={}
    for unit,op in [('ggml-cuda.cu',dispatch),('mmvq.cu',transform)]:
        path='ggml/src/ggml-cuda/'+unit
        b=(src/path).read_bytes()
        if pins[path]!=record(b): raise ValueError('Test72 HIP source drift '+path)
        out=op(b.decode()).encode()
        if out==b: raise ValueError('missing change '+path)
        todo[path]=out
    for path,b in todo.items():(src/path).write_bytes(b)
    return {path:record(b) for path,b in todo.items()}
