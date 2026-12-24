"""Inventory gfx1151 symbols and compiler resource metadata. No device claim."""
from pathlib import Path
import hashlib,json,re,struct,sys,zipfile
import msgpack
import ctypes as c
from collections import Counter
here=Path(__file__).resolve().parent
def sha(x): return hashlib.sha256(x).hexdigest()
def check(value):
    if not value: raise ValueError("LLVM site check")

def llvm():
    lib=c.CDLL('libLLVM-19.so')
    for component in ('TargetInfo','Target','TargetMC','Disassembler'):
        getattr(lib,'LLVMInitializeAMDGPU'+component)()
    ptr,sz=c.c_void_p,c.c_size_t
    create=lib.LLVMCreateDisasmCPU
    create.argtypes=[c.c_char_p,c.c_char_p,ptr,c.c_int,ptr,ptr]
    create.restype=ptr
    ctx=create(b'amdgcn-amd-amdhsa',b'gfx1151',None,0,None,None)
    check(ctx)
    decode=lib.LLVMDisasmInstruction
    decode.argtypes=[ptr,ptr,c.c_uint64,c.c_uint64,ptr,sz]
    decode.restype=sz
    def inspect(code,address):
        raw=c.create_string_buffer(code)
        out=c.create_string_buffer(1024)
        counts=Counter()
        sites=[]
        for i in range(0,len(code),4):
            n=decode(ctx,c.byref(raw,i),len(code)-i,address+i,out,len(out))
            if n==8:
                op=out.value.decode().strip().split()[0]
                if re.fullmatch(r'v_(?:dot4_i32_|wmma_i32_)\w+',op):
                    counts[op]+=1
                    sites.append(i)
        check(all(b-a>=8 for a,b in zip(sites,sites[1:])))
        return dict(sorted(counts.items()))
    return inspect

def scan(dll):
    decode=llvm()
    out={}
    for m in re.finditer(rb'\x7fELF\x02\x01',dll):
        a=m.start()
        if struct.unpack_from('<H',dll,a+18)[0]!=224: continue
        off=struct.unpack_from('<Q',dll,a+40)[0]
        stride,num=struct.unpack_from('<HH',dll,a+58)
        if stride!=64 or not num or a+off+stride*num>len(dll): continue
        obj=dll[a:a+off+stride*num]
        sections=[struct.unpack_from('<IIQQQQIIQQ',obj,off+i*64) for i in range(num)]
        def data(s):
            b=obj[s[4]:s[4]+s[5]]
            assert len(b)==s[5]
            return b
        notes=[data(s) for s in sections if s[1]==7]
        if len(notes)!=1: continue
        note=notes[0]
        n,d,t=struct.unpack_from('<III',note)
        if t!=32 or note[12:12+n]!=b'AMDGPU\0': continue
        p=12+((n+3)&~3)
        info=msgpack.unpackb(note[p:p+d],raw=False)
        if not info['amdhsa.target'].endswith('-gfx1151'): continue
        kernels={k['.name']:k for k in info['amdhsa.kernels']}
        syms,=[s for s in sections if s[1]==11]
        names=data(sections[syms[6]])
        for name,kind,_,idx,start,length in struct.iter_unpack('<IBBHQQ',data(syms)):
            if kind&15!=2: continue
            sym=names[name:names.index(0,name)].decode()
            if sym not in kernels: continue
            if not any(x in sym for x in ('q4r67_','q4r_partition67','q4r_head67',
                    'top_k_rows_cudaILi1024ELi128ELb0ELb0','mxfp4_up_packILb0ELb1',
                    'mul_mat_vec_qIL9ggml_type8ELi1ELb0ELb0ELb0ELb0ELb0')): continue
            pos=start-sections[idx][3]
            code=data(sections[idx])[pos:pos+length]
            assert pos>=0 and len(code)==length and length
            if sym in out:
                assert "q4r67_compare_bits" in sym and out[sym]["sha256"]==sha(code)
                out[sym]["instances"]=out[sym].get("instances",1)+1
                continue
            k=kernels[sym]
            fields=('wavefront_size','group_segment_fixed_size','private_segment_fixed_size',
                    'vgpr_count','sgpr_count','vgpr_spill_count','sgpr_spill_count','max_flat_workgroup_size')
            out[sym]=dict(code_bytes=length,sha256=sha(code),aligned_sites=decode(code,start),**{x:k.get('.'+x) for x in fields})
    return out
def analyze(path):
    pin=json.loads((here/'hip.json').read_bytes())['images']['ggml-hip.dll']
    with zipfile.ZipFile(path) as z:
        dll=z.read('hip/ggml-hip.dll' if 'hip/ggml-hip.dll' in z.namelist() else 'ggml-hip.dll')
    assert sha(dll)==pin['sha256'] and len(dll)==pin['bytes']
    results=scan(dll)
    for tag in ('q4r_partition67','q4r67_expert','q4r_head67','q4r67_qkv','q4r67_w2'):
        assert any(tag in s for s in results),tag
    assert all(r['wavefront_size']==32 for r in results.values())
    return dict(hip=pin,target='gfx1151',device_execution='NOT_RUN',kernels=results)
if __name__=='__main__': print(json.dumps(analyze(sys.argv[1]),indent=2,sort_keys=True))
