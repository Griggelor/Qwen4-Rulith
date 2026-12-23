"""Static AMDGPU analysis of the hash-pinned Studio DLL. Linux, LLVM 19, msgpack."""
import ctypes as c
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
import zipfile
import msgpack

HERE=Path(__file__).parent
def check(cond):
    if not cond: raise ValueError('unexpected build or AMDGPU object')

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
        # Decode the WMMA sites independently. LLVM 19 cannot decode every
        # other gfx1151 instruction from this ROCm toolchain. Do not infer
        # instruction boundaries by skipping over undecodable operations.
        sites=[]
        check(len(code)%4==0)
        for i in range(0,len(code)-7,4):
            if code[i+1:i+4]!=bytes.fromhex("4040cc"): continue
            n=decode(ctx,c.byref(raw,i),len(code)-i,address+i,out,len(out))
            check(n==8 and out.value.decode().strip().split()[0]=="v_wmma_f32_16x16x16_f16")
            sites.append(i)
        check(sites and all(b-a>=8 for a,b in zip(sites,sites[1:])))
        return sites
    return inspect

def parse(dll):
    objs=[]
    for hit in re.finditer(b'\x7fELF\x02\x01',dll):
        start=hit.start()
        if struct.unpack_from('<H',dll,start+18)[0]!=224: continue
        off=struct.unpack_from('<Q',dll,start+40)[0]
        stride,num=struct.unpack_from('<HH',dll,start+58)
        if stride!=64 or not num or start+off+stride*num>len(dll): continue
        obj=dll[start:start+off+stride*num]
        if b'q4r63_index_packed' in obj: objs.append((obj,off,num))
    (obj,off,num),=objs
    sections=[struct.unpack_from('<IIQQQQIIQQ',obj,off+i*64) for i in range(num)]
    def read(sec):
        b=obj[sec[4]:sec[4]+sec[5]]
        check(len(b)==sec[5])
        return b
    note,=[read(s) for s in sections if s[1]==7]
    n,d,t=struct.unpack_from('<III',note)
    check(t==32 and note[12:12+n]==b'AMDGPU\0')
    offset=12+((n+3)&~3)
    metadata=msgpack.unpackb(note[offset:offset+d],raw=False)
    check(metadata['amdhsa.target'].endswith('-gfx1151'))
    kernels={k['.name']:k for k in metadata['amdhsa.kernels']}
    dy,=[s for s in sections if s[1]==11]
    strings=read(sections[dy[6]])
    inspect=llvm()
    results={}
    for name,kind,_,idx,start,length in struct.iter_unpack('<IBBHQQ',read(dy)):
        if kind&15!=2: continue
        sym=strings[name:strings.index(0,name)].decode()
        if 'q4r63_index_packed' not in sym and 'qsa_indexer_wmma16_keyreg' not in sym: continue
        section=sections[idx]
        pos=start-section[3]
        code=read(section)[pos:pos+length]
        check(len(code)==length and length>0)
        sites=inspect(code,start)
        key=('packed' if 'q4r63_index' in sym else 'reference')+('_f16' if '__half' in sym else '_f32')
        k=kernels[sym]
        check(key not in results and k['.wavefront_size']==32)
        results[key]=dict(code_bytes=length, aligned_wmma_sites=len(sites),
                          v_wmma_f32_16x16x16_f16_offsets=sites,
                          **{n:k['.'+n] for n in ('wavefront_size','group_segment_fixed_size','private_segment_fixed_size',
                             'vgpr_count','sgpr_count','vgpr_spill_count','sgpr_spill_count','uses_dynamic_stack')})
    check(len(results)==4)
    return dict(target=metadata['amdhsa.target'],object_sha256=sha256(obj).hexdigest(),
                hip_sha256=sha256(dll).hexdigest(),kernels=results,device_execution='NOT_RUN', full_disassembly='NOT_VERIFIED')

if __name__=='__main__':
    expected=json.loads((HERE/'native.json').read_bytes())['ggml-hip.dll']
    with zipfile.ZipFile(sys.argv[1]) as z:
        check(z.getinfo('hip/ggml-hip.dll').file_size==expected['bytes'])
        data=z.read('hip/ggml-hip.dll')
    check(sha256(data).hexdigest()==expected['sha256'])
    print(json.dumps(parse(data),indent=2,sort_keys=True))
