"""Compare every output row against Test64 and compare BF16 vs converted F16 on CPU."""
from projection import bf
import random, math, os, re, struct, sys, tempfile, zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test63/r4'))
import vision_http as fixture
from vision_http import nano

def finite_model(path, half, edge, scale, varied=False):
    # Shapes are GGML order. One block, nine variable matrices. Patch and merger sources stay F32.
    meta = [
        ('general.name', 8, 'synthetic Pixtral test'),
        ('clip.projector_type', 8, 'pixtral'),
        ('clip.has_vision_encoder', 7, True),
        ('clip.use_silu', 7, True),
        ('clip.vision.embedding_length', 4, 32),
        ('clip.vision.feed_forward_length', 4, 64),
        ('clip.vision.block_count', 4, 1),
        ('clip.vision.projection_dim', 4, 128),
        ('clip.vision.attention.head_count', 4, 2),
        ('clip.vision.attention.layer_norm_epsilon', 6, 1e-5),
        ('clip.vision.image_size', 4, edge),
        ('clip.vision.preproc_image_size', 4, edge),
        ('clip.vision.spatial_merge_size', 4, 2),
        ('clip.vision.patch_size', 4, 8),
        ('clip.vision.image_mean', 6, [0.5, 0.5, 0.5]),
        ('clip.vision.image_std', 6, [0.5, 0.5, 0.5]),
    ]
    tensors = {
        'v.patch_embd.weight': (8, 8, 3, 32),
        'v.norm_embd.weight': (32,),
        'v.blk.0.ln1.weight': (32,),
        'v.blk.0.ln2.weight': (32,),
        'v.blk.0.attn_q.weight': (32, 32),
        'v.blk.0.attn_k.weight': (32, 32),
        'v.blk.0.attn_v.weight': (32, 32),
        'v.blk.0.attn_out.weight': (32, 32),
        'v.blk.0.ffn_gate.weight': (32, 64),
        'v.blk.0.ffn_up.weight': (32, 64),
        'v.blk.0.ffn_down.weight': (64, 32),
        'mm.patch_merger.weight': (128, 32),
        'mm.input_norm.weight': (32,),
        'mm.1.weight': (32, 64),
        'mm.2.weight': (64, 128),
        'v.token_embd.img_break': (128,),
    }
    desc, payload = bytearray(), bytearray()
    for name, dims in tensors.items():
        payload.extend(bytes(-len(payload) % 32))
        desc += nano.string(name) + struct.pack('<I', len(dims))
        desc += b''.join(nano.u64(d) for d in dims)
        is_half = half if len(dims)==2 and name!='mm.patch_merger.weight' else 0
        desc += struct.pack('<I', int(is_half)) + nano.u64(len(payload))
        count = math.prod(dims)
        if 'ffn_down' in name:
            value = 2.0**-10
        elif 'ffn_up' in name or 'ffn_gate' in name:
            value = scale
        elif 'attn_' in name:
            value = 2.0**-8 if scale==1 else 0.0
        elif name.endswith('norm_embd.weight') or '.ln' in name:
            value = 1.0
        else:
            value = 0.01
        assert math.isfinite(value)
        if varied:
            # Dyadic coefficients isolate arithmetic from GGUF rounding.
            rng=random.Random(name)
            if len(dims)>1:
                step=2.**(-7 if 'patch' in name else -6)
                vals=[step*rng.choice((-4,-3,-1,1,2,4)) for _ in range(count)]
            else:
                vals=[1.0+rng.randint(-2,2)/32 for _ in range(count)]
                if 'img_break' in name:
                    vals=[0.0]*count
            for z in vals:
                payload += bf(z) if is_half==30 else struct.pack('<e' if is_half else '<f',z)
            continue
        payload += (bf(value) if is_half==30 else struct.pack('<e' if is_half else '<f',value)) * count
    header = b'GGUF' + struct.pack('<I', 3) + nano.u64(len(tensors)) + nano.u64(len(meta))
    header += b''.join(nano.kv(k, typ, val) for k, typ, val in meta) + desc
    path.write_bytes(header + bytes(-len(header) % 32) + payload)


def spot(width,height,target):
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))
    # One white 2x2 patch group activates both gates. All other pixels
    # are black. Preprocessing normalizes the two regions to +1 and -1.
    y0,x0=divmod(target,width//16+1)
    assert x0<width//16 and y0<height//16
    rows=b''.join(b'\0'+b''.join((b'\xff' if (x,y)==(x0,y0) else b'\0')*48
                       for x in range(width//16)) for y in range(height//16) for _ in range(16))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))



def run(folder, target, half, scale, fail):
    print('CASE',folder,target,half,scale,fail,flush=True)
    exe=Path(folder,'hip/llama-server.exe').resolve()
    fixture.projector=lambda path,bad,edge: finite_model(path,half,edge,scale)
    fixture.png=lambda width,height: spot(width,height,target)
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        os.environ['MTMD_DEBUG_EMBEDDINGS']='synthetic.bin'
        try:
            fixture.trial(exe,root,fail,False,512,416)
        finally:
            os.environ.pop('MTMD_DEBUG_EMBEDDINGS',None)
            log=(root/'server.log').read_text(encoding='utf8',errors='replace')
            for line in log.splitlines():
                if any(t in line for t in ('Q4R_PIXTRAL63R5','Q4R_GRAPH65','Q4R_PROJECTOR65')):
                    print(line,flush=True)
        b=(root/'synthetic.bin').read_bytes()
        assert struct.unpack_from('<ii',b)==(857,128)
        values=struct.unpack('<'+str(857*128)+'f',b[8:])
        invalid=[i for i in range(857) if any(not math.isfinite(v) for v in values[i*128:i*128+128])]
        if fail:
            assert invalid==[target],invalid[:20]
            assert all(math.isnan(x) for x in values[128*target:128*target+128])
            assert f'first_bad_row={target} col=0 nan=128 inf=0' in log
        else:
            assert not invalid,invalid[:20]
            assert values[128*target]>0 and values[0]<0
        if folder=='Complete':
            assert 'weight=30 lhs=30 rhs=0' in log
            assert 'Q4R_GRAPH65 matrices=13 layers=1 operands=bf16 acc=f32' in log
            assert f'Q4R_PROJECTOR65 native_bf16={9 if half==30 else 0} converted_f16={9 if half==1 else 0} source_f32=2' in log
            assert 'grid_x=32 grid_y=26' in log
            for tag in ('down_in','down_out'):
                line,=[v for v in log.splitlines() if 'Q4R_PIXTRAL63R5 stage='+tag+' ' in v]
                assert 'checked=1' in line and 'nonfinite=0' in line
                count=int(re.search(r'overflow_f16=(\d+)',line)[1])
                assert count==(256 if scale==12 and tag=='down_in' else 0),count
        return values


def varied_trial(folder,dtype):
    exe=Path(folder,'hip/llama-server.exe').resolve()
    fixture.projector=lambda path,bad,edge: finite_model(path,dtype,edge,1,True)
    # A non-square input and unequal RGB values expose patch transpositions.
    def pattern(w,h):
        def chunk(tag, d):
            return struct.pack('>I',len(d))+tag+d+struct.pack('>I',zlib.crc32(tag+d))
        rng=random.Random(651)
        raw=b''.join(bytes([0])+bytes(rng.randrange(256) for _ in range(3*w)) for _ in range(h))
        return (bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+
                chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
    fixture.png=pattern
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        os.environ['MTMD_DEBUG_EMBEDDINGS']='synthetic.bin'
        try:
            fixture.trial(exe,root,False,False,64,48)
        finally:
            os.environ.pop('MTMD_DEBUG_EMBEDDINGS',None)
        b=(root/'synthetic.bin').read_bytes()
        assert struct.unpack_from('<ii',b)==(14,128)
        values=struct.unpack('<'+str(14*128)+'f',b[8:])
        assert all(map(math.isfinite,values))
        assert values[:128]!=values[128:256]
        return values

def check_varied():
    ref=varied_trial('Old',0)
    native=varied_trial('Complete',30)
    assert native==varied_trial('Complete',1)
    mag=lambda a: math.sqrt(sum(x*x for x in a))
    err=mag([x-y for x,y in zip(native,ref)])/mag(ref)
    sim=sum(x*y for x,y in zip(native,ref))/(mag(native)*mag(ref))
    print('BF65_VARIED',len(ref),'relative_l2',err,'cosine',sim,flush=True)
    assert err<0.05 and sim>0.999

if __name__=='__main__':
    check_varied()
    for target,scale in [(3,12),(413,12),(449,12),(3,1)]:
        ref=run('Old',target,0,scale,False)
        native=run('Complete',target,30,scale,False)
        converted=run('Complete',target,1,scale,False)
        assert native==converted
        peak=max(map(abs,ref))
        delta=max(abs(x-y) for x,y in zip(native,ref))
        print('BF65_PNG',target,scale,'values',len(ref),'peak_ref',peak,'max_abs',delta,'relative_peak',delta/peak)
        assert delta <= 0.02*peak
        assert all(abs(x-y)<=0.02*abs(y)+1e-6 for x,y in zip(native,ref))
