"""Read the pinned gfx1151 ELF and report the Test73 QKV, GDP, expert kernels and controls."""
from pathlib import Path
import argparse, json, re, struct, zipfile
import msgpack
here=Path(__file__).resolve().parent
from collections import Counter
import ctypes as c
import hashlib

def sha(buf):
    return hashlib.sha256(buf).hexdigest()

def llvm():
    lib=c.CDLL('libLLVM-19.so')
    for component in ('TargetInfo','Target','TargetMC','Disassembler'):
        getattr(lib,'LLVMInitializeAMDGPU'+component)()
    ptr,sz=c.c_void_p,c.c_size_t
    create=lib.LLVMCreateDisasmCPU
    create.argtypes=[c.c_char_p,c.c_char_p,ptr,c.c_int,ptr,ptr]
    create.restype=ptr
    ctx=create(b'amdgcn-amd-amdhsa',b'gfx1151',None,0,None,None)
    require(ctx,'cannot initialize gfx1151 decoder')
    decode=lib.LLVMDisasmInstruction
    decode.argtypes=[ptr,ptr,c.c_uint64,c.c_uint64,ptr,sz]
    decode.restype=sz
    def inspect(code,address):
        raw=c.create_string_buffer(code)
        out=c.create_string_buffer(1024)
        counts=Counter()
        sites=[]
        loads=Counter()
        for i in range(0,len(code),4):
            n=decode(ctx,c.byref(raw,i),len(code)-i,address+i,out,len(out))
            if n==8:
                op=out.value.decode().strip().split()[0]
                if re.fullmatch(r'v_(?:dot4_i32_|wmma_i32_|wmma_f32_)\w+',op):
                    counts[op]+=1
                    sites.append(i)
                if op.startswith(('global_load','flat_load','buffer_load','scratch_load','scratch_store')):
                    loads[op]+=1
                    sites.append(i)
        require(all(b-a>=8 for a,b in zip(sites,sites[1:])), 'overlapping instructions')
        return dict(sorted(counts.items())),dict(aligned_load_sites=dict(sorted(loads.items())))
    return inspect

def require(cond,why):
    if not cond:
        raise ValueError(why)

def scan(dll):
    # Only the matching target, note, symbol, section and executable code.
    # Record LLVM's statically decodable sites, never dynamic instruction counts.
    inspect=llvm()
    results={}
    for hit in re.finditer(rb'\x7fELF\x02\x01',dll):
        base=hit.start()
        if struct.unpack_from('<H',dll,base+18)[0]!=224: continue
        off=struct.unpack_from('<Q',dll,base+40)[0]
        stride,num=struct.unpack_from('<HH',dll,base+58)
        if stride!=64 or not num or base+off+64*num>len(dll): continue
        obj=dll[base:base+off+64*num]
        if not any(x in obj for x in (b'q4r73_',b'q4r72_',b'q4r71_',b'q4r70_',b'mmb_dense_kernel',b'q4r67_expert',b'q4r68_lists',b'q4r69_')): continue
        sections=list(struct.iter_unpack('<IIQQQQIIQQ',obj[off:]))
        def section_bytes(s):
            data=obj[s[4]:s[4]+s[5]]
            require(len(data)==s[5],'section size')
            return data
        notes=[section_bytes(s) for s in sections if s[1]==7]
        if len(notes)!=1: continue
        note=notes[0]
        n,d,t=struct.unpack_from('<III',note)
        if t!=32 or note[12:12+n]!=b'AMDGPU\0': continue
        p=12+((n+3)&~3)
        info=msgpack.unpackb(note[p:p+d],raw=False)
        if not info['amdhsa.target'].endswith('-gfx1151'): continue
        kernels={k['.name']:k for k in info['amdhsa.kernels']}
        syms,=[s for s in sections if s[1]==11]
        names=section_bytes(sections[syms[6]])
        for name,kind,_,idx,start,length in struct.iter_unpack('<IBBHQQ',section_bytes(syms)):
            if kind&15!=2: continue
            sym=names[name:names.index(0,name)].decode()
            if sym not in kernels: continue
            if not any(t in sym for t in ('q4r73_','q4r72_','q4r71_','q4r70_','mmb_dense_kernelILi128ELi256ELi64ELi64ELi1E','mmb_dense_kernelILi128ELi128ELi32ELi64ELi1E','q4r69_','q4r67_w2','q4r67_expert','q4r68_lists','mxfp4_up_pack')): continue
            sec=sections[idx]
            pos=start-sec[3]
            code=section_bytes(sec)[pos:pos+length]
            require(sec[2]&4 and pos>=0 and len(code)==length and length>0 and sym not in results,'code range or duplicate')
            k=kernels[sym]
            fields=('wavefront_size','group_segment_fixed_size','private_segment_fixed_size',
                    'vgpr_count','sgpr_count','vgpr_spill_count','sgpr_spill_count','max_flat_workgroup_size')
            sites,linear=inspect(code,start)
            results[sym]=dict(code_bytes=length,sha256=sha(code),aligned_sites=sites,**linear,
                              **{x:k.get('.'+x) for x in fields})
    return results

def analyze(path,pin_path):
    pin=json.loads(pin_path.read_bytes())['images']['ggml-hip.dll']
    with zipfile.ZipFile(path) as z:
        entry,=[f for f in z.infolist() if f.filename in ('hip/ggml-hip.dll','ggml-hip.dll')]
        require(entry.file_size==pin['bytes'],'size')
        dll=z.read(entry)
    require(sha(dll)==pin['sha256'],'digest')
    kernels=scan(dll)
    def lookup(tag):
        matches=[k for k in kernels if tag in k]
        require(len(matches)==1,'missing or duplicate '+tag)
        key,=matches
        return key
    rows={}
    pairs=[('list','q4r68_lists','q4r69_lists')]
    for short,name in enumerate(('long','short')):
        pairs.append(('w1_'+name,f'mxfp4_up_packILb{short}ELb1E',f'q4r69_upILb{short}E'))
        pairs.append(('w2_'+name,f'q4r67_w2ILb{short}ELb1E',f'q4r69_downILb{short}E'))
    for cap in (2,4):
        pairs.append(('decode_'+str(cap),f'q4r67_expertILi{cap}ELb1E',f'q4r69_stripesILi{cap}ELb1E'))
    for label,base,trial in pairs:
        control,candidate=lookup(base),lookup(trial)
        for key in (control,candidate):
            require(kernels[key]['wavefront_size']==32,'unexpected wave size')
            if label.startswith('decode_'):
                require(any('dot4' in op for op in kernels[key]['aligned_sites']),'missing dot op sites')
            elif label!='list':
                require(any('wmma' in op for op in kernels[key]['aligned_sites']),'missing matrix op sites')
        rows[label]=dict(control=control,candidate=candidate)
    new=dict(mmb=lookup('q4r70_mmb_qkv'),compare=lookup('q4r70_bits'),
             mmb128=lookup('mmb_dense_kernelILi128ELi128ELi32ELi64ELi1E'),
             mmb256=lookup('mmb_dense_kernelILi128ELi256ELi64ELi64ELi1E'))
    for t in (2,3,4):
        new['gdp'+str(t)]=lookup(f'q4r70_gdpILi{t}E')
    for path,symbol in new.items():
        rec=kernels[symbol]
        require(rec['wavefront_size']==32,'unexpected wave size '+path)
        size=128 if path.startswith('gdp') else 256
        require(rec['max_flat_workgroup_size']>=size,'insufficient group limit '+path)
        if path.startswith('mmb'):
            require(any('wmma_f32' in op and 'bf16' in op for op in rec['aligned_sites']),'missing BF16 WMMA '+path)
        elif path.startswith('gdp'):
            require(any('dot4' in op for op in rec['aligned_sites']),'missing GDP dot op '+path)
    selected={}
    for b in (0,1):
        selected['direct'+str(b)]=lookup(f'q4r71_mmb_qkvILb{b}E')
        for side in ('up','down'):
            selected[side+str(b)]=lookup(f'q4r71_{side}ILb{b}E')
        for cap in (2,4):
            selected[f'dual{cap}_{b}']=lookup(f'q4r71_dualILi{cap}ELb{b}E')
    for key,symbol in selected.items():
        rec=kernels[symbol]
        dual=key.startswith('dual')
        require(rec['wavefront_size']==32 and rec['max_flat_workgroup_size']>=(128 if dual else 256),'launch metadata '+key)
        opcode='dot4' if dual else 'wmma_f32' if key.startswith('direct') else 'wmma_i32'
        require(any(opcode in op and (opcode!='wmma_f32' or 'bf16' in op) for op in rec['aligned_sites']),'missing '+opcode+' '+key)
    candidate={str(t):lookup(f'q4r72_gdpILi{t}E') for t in (2,3,4)}
    for t,symbol in candidate.items():
        rec=kernels[symbol]
        require(rec['wavefront_size']==32 and rec['max_flat_workgroup_size']>=128,'GDP72 launch '+t)
        require(any('dot4' in op for op in rec['aligned_sites']),'GDP72 dot4 '+t)
    short73={str(t):lookup(f'q4r73_gdpILi{t}E') for t in (2,3,4)}
    for t,symbol in short73.items():
        rec=kernels[symbol]
        require(rec['wavefront_size']==32 and rec['max_flat_workgroup_size']>=128,'GDP73 launch '+t)
        require(any('dot4' in op for op in rec['aligned_sites']),'GDP73 dot4 '+t)
    return dict(hip=pin,paths73=short73,paths72=candidate,paths71=selected,target='gfx1151',device_execution='NOT_RUN',paths70=new,pairs=rows,kernels=kernels)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('--pin',type=Path,default=here/'hip.json')
    args=parser.parse_args()
    print(json.dumps(analyze(args.archive,args.pin),indent=2,sort_keys=True))
