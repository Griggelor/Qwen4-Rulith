"""Direct source extraction. Emulate only the documented HIP primitives, never claim GPU execution."""
from pathlib import Path
import tempfile, subprocess, sys
here=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve()/'ggml/src/ggml-cuda'
def part(name,start,end):
    s=(src/name).read_text()
    i=s.index(start)
    return s[i:s.index(end,i)]
def extract():
    s=part('ggml-cuda.cu','static bool q4r_nano_overlap54(', '\n#endif')
    s+='\n'+part('screen54-shadow.cuh','struct q4r_screen54_result','static void q4r_screen54_shadow')
    s+='\n'+part('lightning-indexer.cu','struct indexer_layout','template <typename K>')
    # One host loop per barrier phase. Threads reconverge before testing visibility.
    block=part('lightning-indexer.cu','    if (s.prune54) {','    __shared__ half2 query_tile')
    if block.count('__syncthreads();')!=2: raise ValueError('barrier contract')
    block=block.replace('__shared__ int visible;', 'int visible=-1; for (int tid=0;tid<128;tid++) {')
    block=block.replace('__syncthreads();','} for (int tid=0;tid<128;tid++) {',1)
    block=block.replace('__syncthreads();','} for (int tid=0;tid<128;tid++) { const int col=kfirst+tid%64;',1)
    block=block.replace('return;','continue;')+'}\n'
    s+='\nvoid prune(indexer_layout s,const char *mask,char *dst,int qfirst,int kfirst,int stream) {\n'+block+'}\n'
    rank=part('topk-moe.cu','        int rank = 0;\n        for (int j = 0; j < 512;', '    } else if (e < 32)')
    s+='void rank_host(const float *keys, const float *probs,int *selected,float *values){for(int e=0;e<512;e++){const float key=keys[e],p=probs[e];\n'+rank+'}}\n'
    return s
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    (p/'production.inc').write_text(extract())
    exe=p/'test'
    subprocess.run(['g++','-std=c++17','-O1','-Wall','-Wextra','-fsanitize=undefined','-fno-sanitize-recover=all',
                    '-I'+str(p),here/'kernel_host.cpp','-o',exe],check=True)
    subprocess.run([exe],check=True)
