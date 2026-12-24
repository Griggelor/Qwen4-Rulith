"""Read the pinned gfx1151 ELF and report the P2/E2 candidates and controls."""
from pathlib import Path
import argparse, json, re, struct, sys, zipfile
import msgpack
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test67'))
from isa67 import llvm, sha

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
        if not any(x in obj for x in (b'q4r67_expert',b'q4r68_lists',b'q4r69_')): continue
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
            if not any(t in sym for t in ('q4r69_','q4r67_w2','q4r67_expert','q4r68_lists','mxfp4_up_pack')): continue
            sec=sections[idx]
            pos=start-sec[3]
            code=section_bytes(sec)[pos:pos+length]
            require(sec[2]&4 and pos>=0 and len(code)==length and length>0 and sym not in results,'code range or duplicate')
            k=kernels[sym]
            fields=('wavefront_size','group_segment_fixed_size','private_segment_fixed_size',
                    'vgpr_count','sgpr_count','vgpr_spill_count','sgpr_spill_count','max_flat_workgroup_size')
            results[sym]=dict(code_bytes=length,sha256=sha(code),aligned_sites=inspect(code,start),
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
        key,=[k for k in kernels if tag in k]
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
    return dict(hip=pin,target='gfx1151',device_execution='NOT_RUN',pairs=rows,kernels=kernels)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('--pin',type=Path,default=here/'hip.json')
    args=parser.parse_args()
    print(json.dumps(analyze(args.archive,args.pin),indent=2,sort_keys=True))
