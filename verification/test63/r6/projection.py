"""Model-free real-shape test of the packaged GGML DLLs. CPU in CI, optional HIP on gfx1151."""
import ctypes as C
from pathlib import Path
import math
import os
import struct
import subprocess
import sys

K,M,T=6144,2048,3328
EDGES={0:65504., 1:65519., 2:65520., 3:-65520., 1634:66650., 1769:-65903.6328125, T-1:147456.}
P,I,S=C.c_void_p,C.c_int64,C.c_size_t


class Init(C.Structure):
    _fields_=[('size',S),('buf',P),('no_alloc',C.c_bool)]


def check(ok,why):
    if not ok:
        raise ValueError(why)


def trial(root,gpu,legacy=False):
    directory=os.add_dll_directory(str(root))
    base=C.CDLL(str(root/'ggml-base.dll'))
    def fn(name,args,ret=P,lib=base):
        f=getattr(lib,'ggml_'+name)
        f.argtypes,f.restype=args,ret
        return f
    if gpu:
        hip=C.CDLL(str(root/'ggml-hip.dll'))
        check(fn('backend_cuda_get_device_count',[],C.c_int,hip)()>0,'no HIP device')
        desc=C.create_string_buffer(256)
        fn('backend_cuda_get_device_description',[C.c_int,P,S],None,hip)(0,desc,256)
        check(b'8060S' in desc.value or b'gfx1151' in desc.value,'unverified device')
        free,total=S(),S()
        fn('backend_cuda_get_device_memory',[C.c_int,P,P],None,hip)(0,C.byref(free),C.byref(total))
        check(free.value>2**30,'insufficient reserve')
        backend=fn('backend_cuda_init',[C.c_int],P,hip)(0)
    else:
        cpu=C.CDLL(str(root/'ggml-cpu.dll'))
        backend=fn('backend_cpu_init',[],P,cpu)()
        check(backend,'no CPU backend')
        fn('backend_cpu_set_n_threads',[P,C.c_int],None,cpu)(backend,3)
    check(backend,'init backend')
    ctx=fn('init',[Init])(Init(16<<20,None,True))
    check(ctx,'context')
    buf=None
    try:
        tensor=fn('new_tensor_2d',[P,C.c_int,I,I])
        w=tensor(ctx,0,K,M)
        x=tensor(ctx,0,K,T)
        y=fn('mul_mat',[P,P,P])(ctx,w,x)
        check(fn('prec_set_acc',[P,C.c_int],C.c_bool)(y,10),'F32')
        for t in (x,y):
            fn('set_output',[P],None)(t)
        fn('set_name',[P,C.c_char_p])(y,b'ffn_out-29')
        gf=fn('new_graph',[P])(ctx)
        fn('build_forward_expand',[P,P],None)(gf,y)
        buf=fn('backend_alloc_ctx_tensors',[P,P])(ctx,backend)
        check(buf,'tensor buffer')
        upload=fn('backend_tensor_set',[P,P,S,S],None)
        # One exact power-of-two coefficient at channel 0 per output. Different
        # columns expose stride and row addressing errors.
        factors=(0.0625,-0.125,1.,-2.)
        weights=b''.join(struct.pack('<f',f)+bytes((K-1)*4) for f in factors)*(M//4)
        inputs=[EDGES.get(i,float(i%401-200)+.25) for i in range(T)]
        feed=b''.join(struct.pack('<f',f)+bytes((K-1)*4) for f in inputs)
        upload(w,weights,0,len(weights))
        upload(x,feed,0,len(feed))
        get=fn('backend_tensor_get',[P,P,S,S],None)
        out=C.create_string_buffer(M*T*4)
        for rep in range(2):
            check(fn('backend_graph_compute',[P,P],C.c_int)(backend,gf)==0,'compute')
            get(y,out,0,len(out))
            bad=mismatch=0
            for i,v in enumerate(inputs):
                expect=struct.pack('<4f',*(v*f for f in factors))*(M//4)
                row=out[4*M*i:4*M*(i+1)]
                if row!=expect:
                    check(legacy,'mismatch at patch '+str(i))
                    mismatch+=1
                    bad+=sum(not math.isfinite(f) for (f,) in struct.iter_unpack('<f',row))
            if legacy:
                print('R6_UNGUARDED_OBSERVATION',rep,'mismatching_rows',mismatch,'nonfinite',bad)
                continue
            print('R6_PROJECTION_PASS', 'hip' if gpu else 'cpu', rep, 'exact_values', M*T)
    finally:
        if buf:
            fn('backend_buffer_free',[P],None)(buf)
        fn('free',[P],None)(ctx)
        fn('backend_free',[P],None)(backend)
        directory.close()


if __name__=='__main__':
    check(os.name=='nt','Windows required')
    root=Path(sys.argv[1] if len(sys.argv)>1 else 'Complete/hip').resolve()
    mode=sys.argv[2] if len(sys.argv)>2 else 'cpu'
    if mode=='hip':
        # Isolate all environment changes and defeat cached process-local settings.
        for on,guard in [('0','1'),('1','1'),('1','0')]:
            env=dict(os.environ,LLAMA_MMB=on,LLAMA_MMB_F32SPLIT='2',STRIX_MMB_F32_MIN_T='9',
                     Q4R_PIXTRAL_F32_R6=guard,ROCBLAS_TENSILE_LIBPATH=str(root/'rocblas/library'),
                     HIPBLASLT_TENSILE_LIBPATH=str(root/'hipblaslt/library'))
            env.pop('GGML_CUDA_CUBLAS_COMPUTE_TYPE',None)
            result=subprocess.run([sys.executable,__file__,str(root),'legacy' if guard=='0' else 'device'],
                                  env=env,capture_output=True,timeout=180)
            if guard=='0':
                check(result.returncode==0 and b'Q4R_HIP63R6 route=' not in result.stderr and
                      result.stdout.count(b'R6_UNGUARDED_OBSERVATION')==2,'HIP control')
                for line in result.stdout.splitlines():
                    if line.startswith(b'R6_UNGUARDED_OBSERVATION'):
                        print(line.decode('ascii'))
                continue
            check(result.returncode==0 and result.stdout.count(b'R6_PROJECTION_PASS hip')==2,'HIP parity')
            check(b'Q4R_HIP63R6 route=sgemm_f32' in result.stderr and
                  b'mmb_eligible='+on.encode()+b' ' in result.stderr,'missing HIP dispatch')
            print('R6_HIP_PARITY_PASS mmb='+on)
    else:
        check(mode in ('cpu','device','legacy'),'invalid mode')
        trial(root,mode!='cpu',mode=='legacy')
