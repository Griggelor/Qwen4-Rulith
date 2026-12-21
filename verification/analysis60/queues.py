"""Replay the three barrier phases of the production W1 kernel on the CPU."""
from pathlib import Path
import tempfile,subprocess,sys
cuda=Path(sys.argv[1]).resolve()/'ggml/src/ggml-cuda'
here=Path(__file__).resolve().parent
cu=(cuda/'mmq.cu').read_text(encoding='utf-8')
header=(cuda/'mmq.cuh').read_text(encoding='utf-8')
prefix=header[header.index('static __host__ __device__ int q4r_moe_descriptor_prefix'):]
prefix=prefix[:prefix.index('\n}')+2].replace('__host__ __device__ ','')
body=cu[cu.index('static __global__ void w1_lists60'):]
body=body[:body.index('\n}')+2].replace('__global__ ','').replace('__shared__ ','')
thread='const int e = int(threadIdx.x);'
loop='for (int e=0;e<512;++e) {'
assert body.count('__syncthreads();')==2 and body.count(thread)==1
body=body.replace(thread,loop).replace('__syncthreads();','}\n    '+loop)
body+='\n}\n'
# Use the independent reference in w1.cpp unchanged. Replace the separate
# host construction of the two queues with the extracted production code.
test=(here/'w1.cpp').read_text()
i=test.index('    b[cap]=total-s;')
j=test.index('    int old=0;')
test=test[:i]+"""
    int32_t bounds[513]{};
    for(int e=0;e<512;++e) bounds[e+1]=bounds[e]+hist[e];
    w1_lists60(bounds,b.data(),cap);
    int live=0;
"""+test[j:]
test=test.replace('static void check(',prefix+'\n'+body+'\nstatic void check(')
with tempfile.TemporaryDirectory() as name:
    cpp=Path(name)/'replay.cpp'
    exe=Path(name)/'replay'
    cpp.write_text(test,encoding='utf-8')
    subprocess.run(['g++','-std=c++17','-O1','-Wall','-Wextra','-Werror','-fsanitize=undefined,address',
                    '-fno-sanitize-recover=all','-no-pie','-I'+str(cuda),str(cpp),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
print('PASS extracted 512-thread W1 descriptor phases with sanitizer checks; no device execution')
