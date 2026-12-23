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


def bf(v):
    u=struct.unpack('<I',struct.pack('<f',v))[0]
    return struct.pack('<H',(u+0x7fff+((u>>16)&1))>>16)

def rounded(v):
    return struct.unpack('<f',bytes(2)+bf(v))[0]

class TensorHead(C.Structure):
    # ggml_tensor prefix at the pinned x64 ABI.
    _fields_=[('type',C.c_int),('buf',P),('ne',I*4),('nb',S*4),('op',C.c_int),('params',C.c_int32*16)]

def batch(fn,backend,gpu,k,m,n):
    # Score and value products, distinct head/row/column signals, two
    # compute passes. The host checks both strides and BF16 input rounding.
    ctx=fn('init',[Init])(Init(16<<20,None,True))
    buf=None
    h=16
    try:
        tensor=fn('new_tensor_3d',[P,C.c_int,I,I,I])
        w=tensor(ctx,30,k,m,h)
        x=tensor(ctx,0,k,n,h)
        y=fn('mul_mat',[P,P,P])(ctx,w,x)
        check(fn('prec_set_acc',[P,C.c_int],C.c_bool)(y,10),'F32')
        check(fn('prec_set_src',[P,C.c_int,C.c_int],C.c_bool)(y,15,1),'BF16')
        head=TensorHead.from_address(y)
        check(list(head.ne)==[m,n,h,1] and head.params[0]==10 and head.params[3]==15,'ABI')
        head.params[12]=0x50697841
        gf=fn('new_graph',[P])(ctx)
        fn('build_forward_expand',[P,P],None)(gf,y)
        buf=fn('backend_alloc_ctx_tensors',[P,P])(ctx,backend)
        check(buf,'batch allocation')
        up=fn('backend_tensor_set',[P,P,S,S],None)
        get=fn('backend_tensor_get',[P,P,S,S],None)
        def weight(i,j): return (1 if j%2==0 else -1)*2.**((i+3*j)%7-3)
        wbytes=b''.join(bf(weight(i,j))+bytes(2*(k-1)) for i in range(h) for j in range(m))
        up(w,wbytes,0,len(wbytes))
        result=C.create_string_buffer(4*m*n*h)
        for rep in range(2):
            vals=[(-1 if rep else 1)*(66650. if i==4 and j==3 else 97*i+j+.25) for i in range(h) for j in range(n)]
            data=b''.join(struct.pack('<f',v)+bytes(4*(k-1)) for v in vals)
            up(x,data,0,len(data))
            check(fn('backend_graph_compute',[P,P],C.c_int)(backend,gf)==0,'compute batch')
            get(y,result,0,len(result))
            expected=b''.join(struct.pack('<'+str(m)+'f',*(rounded(v)*weight(idx//n,j) for j in range(m))) for idx,v in enumerate(vals))
            check(result.raw==expected,'batch stride or BF16 rounding')
        print('BF65_BATCH_PASS','hip' if gpu else 'cpu',k,m,n,h,'values_per_pass',m*n*h,flush=True)
    finally:
        if buf: fn('backend_buffer_free',[P],None)(buf)
        fn('free',[P],None)(ctx)

def trial(root,gpu):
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
    batch(fn,backend,gpu,128,80,80)
    batch(fn,backend,gpu,80,128,80)
    ctx=fn('init',[Init])(Init(16<<20,None,True))
    check(ctx,'context')
    buf=None
    try:
        tensor=fn('new_tensor_2d',[P,C.c_int,I,I])
        w=tensor(ctx,30,K,M)
        x=tensor(ctx,0,K,T)
        y=fn('mul_mat',[P,P,P])(ctx,w,x)
        check(fn('prec_set_acc',[P,C.c_int],C.c_bool)(y,10),'F32')
        check(fn('prec_set_src',[P,C.c_int,C.c_int],C.c_bool)(y,15,1),'BF16')
        h=TensorHead.from_address(y)
        check(list(h.ne)==[M,T,1,1] and h.params[0]==10 and h.params[3]==15,'tensor ABI')
        h.params[12]=0x50697841
        for t in (x,y):
            fn('set_output',[P],None)(t)
        fn('set_name',[P,C.c_char_p])(y,b'independent_projection')
        gf=fn('new_graph',[P])(ctx)
        fn('build_forward_expand',[P,P],None)(gf,y)
        buf=fn('backend_alloc_ctx_tensors',[P,P])(ctx,backend)
        check(buf,'tensor buffer')
        upload=fn('backend_tensor_set',[P,P,S,S],None)
        # Three columns check range and strides. The fourth adds 256
        # sub-ULP contributions to 1.0. FP32 keeps the exact 1.5 result.
        # All final values are exactly representable even with BF16 writeback.
        factors=(0.0625,-0.125,-2.)
        probes=b''.join(bf(f)+bytes((K-1)*2) for f in factors)
        summed=bf(0.)+bf(1.)+bf(2.**-9)*256+bytes((K-258)*2)
        weights=(probes+summed)*(M//4)
        inputs=[EDGES.get(i,float(i%401-200)+.25) for i in range(T)]
        tail=struct.pack('<f',1.)*257+bytes((K-258)*4)
        feed=b''.join(struct.pack('<f',f)+tail for f in inputs)
        upload(w,weights,0,len(weights))
        upload(x,feed,0,len(feed))
        get=fn('backend_tensor_get',[P,P,S,S],None)
        out=C.create_string_buffer(M*T*4)
        for rep in range(2):
            check(fn('backend_graph_compute',[P,P],C.c_int)(backend,gf)==0,'compute')
            get(y,out,0,len(out))

            for i,v in enumerate(inputs):
                expect=struct.pack('<4f',*(rounded(v)*f for f in factors),1.5)*(M//4)
                row=out[4*M*i:4*M*(i+1)]
                check(row==expect,'mismatch at patch '+str(i))
            print('BF65_PROJECTION_PASS', 'hip' if gpu else 'cpu', rep, 'exact_values', M*T)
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
        for on in ('0','1'):
            env=dict(os.environ,LLAMA_MMB=on,Q4R_VISION65_TRACE='1',LLAMA_MMB_BF16W=on,LLAMA_MMB_F32SPLIT='2',
                     GGML_CUDA_CUBLAS_COMPUTE_TYPE='f16',ROCBLAS_TENSILE_LIBPATH=str(root/'rocblas/library'),
                     HIPBLASLT_TENSILE_LIBPATH=str(root/'hipblaslt/library'))
            result=subprocess.run([sys.executable,__file__,str(root),'device'],env=env,capture_output=True,timeout=180)
            check(result.returncode==0 and result.stdout.count(b'BF65_PROJECTION_PASS hip')==2,'HIP parity')
            check(b'Q4R_HIP65 route=bf16 acc=f32' in result.stderr,'missing HIP dispatch')
            check(result.stdout.count(b'BF65_BATCH_PASS hip')==2,'HIP batches')
            for k,m in [(128,80),(80,128)]:
                check(f'Q4R_HIP65 route=bf16 acc=f32 k={k} m={m} rows=80 heads=16 final=0'.encode() in result.stderr,'attention dispatch')
            print('BF65_HIP_PARITY_PASS mmb='+on)
    else:
        check(mode in ('cpu','device'),'invalid mode')
        trial(root,mode=='device')
