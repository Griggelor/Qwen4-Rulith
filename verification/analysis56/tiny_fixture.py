#!/usr/bin/env python3
"""Generate synthetic CPU-only Qwen4-shaped target, MTP and DFlash2 GGUFs.

These random F32 fixtures require a separately compiled test-only contract. They
are not production models and must never be shipped. Dimensions are deliberately
small; layout follows qwen4exp.cpp and the established Test36 DFlash fixture.
"""
import argparse
import math
from pathlib import Path
import random
import struct

W, H, HEADS, KV, LAYERS, HC, LR, EXP, FF = 256, 64, 4, 2, 5, 2, 32, 4, 128
VOCAB = ['<unk>', '<s>', '</s>'] + [f'<0x{i:02X}>' for i in range(256)] + list('abcdefghijklm')
TAPS = [0, 1, 2, 3, 4]

def s(v):
    b = v.encode('utf-8')
    return struct.pack('<Q', len(b)) + b

def kv(name, kind, value):
    def scalar(x):
        return s(x) if kind == 8 else struct.pack('<' + {4:'I', 5:'i', 6:'f', 7:'?'}[kind], x)
    if isinstance(value, list):
        return s(name) + struct.pack('<IIQ', 9, kind, len(value)) + b''.join(map(scalar, value))
    return s(name) + struct.pack('<I', kind) + scalar(value)

def meta_base(arch, name):
    return [('general.architecture',8,arch), ('general.name',8,name), ('general.file_type',4,0),
            ('tokenizer.ggml.model',8,'llama'), ('tokenizer.ggml.tokens',8,VOCAB),
            ('tokenizer.ggml.scores',6,[0.0]*len(VOCAB)),
            ('tokenizer.ggml.token_type',5,[2,3,3]+[6]*256+[1]*13),
            ('tokenizer.ggml.bos_token_id',4,1), ('tokenizer.ggml.eos_token_id',4,2),
            ('tokenizer.ggml.unknown_token_id',4,0)]

def write(path, meta, tensors, seed):
    header = b'GGUF' + struct.pack('<IQQ', 3, len(tensors), len(meta)) + b''.join(kv(*m) for m in meta)
    data = bytearray()
    rng = random.Random(seed)
    for name, shape in tensors:
        header += s(name) + struct.pack('<I',len(shape)) + b''.join(struct.pack('<Q',n) for n in shape)
        header += struct.pack('<IQ',0,len(data))
        count = math.prod(shape)
        if 'norm.weight' in name:
            vals = [1.0] * count
        elif name.endswith('ssm_a'):
            vals = [-1.0] * count
        else:
            vals = [rng.uniform(-0.06,0.06) for _ in range(count)]
        data += struct.pack('<%df' % count,*vals)
        data += bytes(-len(data) % 32)
    path.write_bytes(header + bytes(-len(header) % 32) + data)

def qwen(path, mtp):
    nall = LAYERS + int(mtp)
    meta = meta_base('qwen4exp', 'Test56 synthetic MTP' if mtp else 'Test56 synthetic target')
    cfg = {'context_length':256, 'block_count':nall, 'embedding_length':W,
           'feed_forward_length':FF*2, 'expert_count':EXP, 'expert_used_count':2,
           'expert_feed_forward_length':FF, 'expert_shared_feed_forward_length':FF,
           'attention.head_count':HEADS, 'attention.head_count_kv':KV,
           'attention.key_length':H, 'attention.value_length':H,
           'attention.indexer.head_count':2, 'attention.indexer.key_length':H,
           'attention.indexer.top_k':256, 'hyper_connection.count':HC, 'hyper_connection.low_rank':LR,
           'ssm.conv_kernel':4, 'ssm.inner_size':W, 'ssm.state_size':H,
           'ssm.time_step_rank':4, 'ssm.group_count':2,
           'full_attention_interval':2, 'rope.dimension_count':H}
    if mtp: cfg['nextn_predict_layers']=1
    meta += [('qwen4exp.'+k,4,v) for k,v in cfg.items()]
    meta += [('qwen4exp.rope.dimension_sections',4,[H//2,0,0,0]),
             ('qwen4exp.attention.layer_norm_rms_epsilon',6,1e-5)]
    tensors=[]
    def add(n,*dims): tensors.append((n+'.weight',dims))
    if not mtp:
        add('token_embd',W,len(VOCAB)); add('output',W,len(VOCAB))
        add('output_hc_norm',HC*W); add('output_hc_down',HC*W,LR); add('output_hc_up',LR,HC*W)
    for i in ([LAYERS] if mtp else range(LAYERS)):
        def a(n,*dims): add(f'blk.{i}.'+n,*dims)
        for p in ('hc_attn','hc_ffn'):
            a(p+'_norm',HC*W); a(p+'_down',HC*W,LR); a(p+'_up',LR,HC*W); a(p+'_inject',HC*W,HC)
        if not mtp and (i+1) % 2:
            # GDP recurrent cells plus an ordinary dense-attention layer: both
            # cache families participate in target state/rollback.
            key_dim=H*2; value_dim=H*4; conv_dim=key_dim*2+value_dim
            a('attn_qkv',W,conv_dim); a('attn_gate',W,value_dim)
            a('ssm_conv1d',4,conv_dim); tensors.append((f'blk.{i}.ssm_dt.bias',(4,)))
            tensors.append((f'blk.{i}.ssm_a',(4,)))
            a('ssm_beta',W,4); a('ssm_alpha',W,4); a('ssm_norm',H); a('ssm_out',value_dim,W)
        else:
            a('attn_q',W,H*HEADS*2); a('attn_k',W,H*KV); a('attn_v',W,H*KV)
            a('attn_output',H*HEADS,W); a('attn_q_norm',H); a('attn_k_norm',H)
            a('indexer.q_proj',W,2*H); a('indexer.k_proj',W,H)
            a('indexer.q_norm',H); a('indexer.k_norm',H)
        a('ffn_gate_inp',W,EXP); a('ffn_gate_exps',W,FF,EXP); a('ffn_up_exps',W,FF,EXP)
        a('ffn_down_exps',FF,W,EXP); a('ffn_gate_inp_shexp',W)
        a('ffn_gate_shexp',W,FF); a('ffn_up_shexp',W,FF); a('ffn_down_shexp',FF,W)
        if mtp:
            a('nextn.enorm',W); a('nextn.hnorm',HC*W); a('nextn.eh_proj',2*W,W)
            a('nextn.hc_head_norm',HC*W); a('nextn.hc_head_down',HC*W,LR); a('nextn.hc_head_up',LR,HC*W)
    write(path,meta,tensors,56 if not mtp else 57)

def dflash(path):
    meta=meta_base('dflash','Test56 synthetic DFlash2')
    meta += [('tokenizer.ggml.mask_token_id',4,3), ('dflash.target_layers',5,TAPS),
             ('dflash.attention.causal',7,False), ('dflash.sample_from_anchor',7,True),
             ('dflash.attention.layer_norm_rms_epsilon',6,1e-5), ('dflash.rope.freq_base',6,10000.0),
             ('dflash.attention.sliding_window_pattern',7,[True]*5)]
    cfg={'context_length':256,'block_count':5,'embedding_length':W,'feed_forward_length':128,
         'attention.head_count':4,'attention.head_count_kv':2,'attention.key_length':H,
         'attention.value_length':H,'rope.dimension_count':H,'attention.sliding_window':2048,
         'block_size':8,'conv_kernel_size':2,'conv_group_size':16,'selector_rank':8,'selector_top_k':4}
    meta += [('dflash.'+k,4,v) for k,v in cfg.items()]
    tensors=[]
    def a(n,*dims): tensors.append((n,dims))
    a('fc.weight',W*5,W); a('enc.output_norm.weight',W); a('output_norm.weight',W)
    a('selector_predecessor.weight',8,len(VOCAB)); a('selector_successor.weight',8,len(VOCAB))
    a('selector_hidden.weight',W,8)
    for i in range(5):
        def b(n,*dims): a(f'blk.{i}.'+n,*dims)
        for name in ('attn_norm.weight','ffn_norm.weight'): b(name,W)
        for name in ('attn_q_norm.weight','attn_k_norm.weight'): b(name,H)
        for name,out in (('attn_q.weight',W),('attn_k.weight',W//2),('attn_v.weight',W//2),
                         ('attn_output.weight',W),('ffn_gate.weight',128),('ffn_up.weight',128)):
            b(name,W,out)
        b('ffn_down.weight',128,W)
        for p in ('attn','ffn'):
            b(p+'_conv_base',W,2,2); b(p+'_conv_proj.weight',W,2*cfg['conv_kernel_size']*(W//cfg['conv_group_size']))
    write(path,meta,tensors,58)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('out',type=Path); args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    qwen(args.out/'target.gguf',False); qwen(args.out/'mtp.gguf',True); dflash(args.out/'dflash.gguf')
    print('Generated Test56 synthetic fixtures:', args.out)

if __name__ == '__main__': main()
