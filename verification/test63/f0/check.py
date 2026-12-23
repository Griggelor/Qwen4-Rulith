"""Read-only TensorFold metadata preflight. Never opens a checkpoint in Studio."""
import json, math, sys, hashlib, re
from pathlib import Path
HERE=Path(__file__).parent
REV='58774b4a72a121a0ed1dfdb33de1504649b11a3f'
LFS='7c0a4ac72bc969c3dcef2f78ad68e23997580f71423c361c5f7cb50af8c071e1'
CONFIG='2e7da728c699d63ec70df78eb96647f78b66127209450f143bbd6351e3669045'
def require(cond):
    if not cond: raise ValueError('unsupported Nano draft record')

def expected():
    h=3072
    shapes={'fc.weight':[h,5*h], 'norm.weight':[h], 'hidden_norm.weight':[h],
            'candidate_selector.hidden_projection.weight':[256,h],
            'candidate_selector.predecessor_codebook':[262144,256],
            'candidate_selector.successor_codebook':[262144,256]}
    layer={'input_layernorm.weight':[h], 'post_attention_layernorm.weight':[h],
           'self_attn.q_norm.weight':[128], 'self_attn.k_norm.weight':[128],
           'self_attn.q_proj.weight':[h,h], 'self_attn.k_proj.weight':[1024,h],
           'self_attn.v_proj.weight':[1024,h], 'self_attn.o_proj.weight':[h,h],
           'mlp.up_proj.weight':[12288,h], 'mlp.gate_proj.weight':[12288,h],
           'mlp.down_proj.weight':[h,12288]}
    for part in ('attention_conv','mlp_conv'):
        layer[part+'.base_kernel']=[2,4,h]
        layer[part+'.kernel_projection.weight']=[1536,h]
    for i in range(5):
        for key,dims in layer.items(): shapes[f'layers.{i}.{key}']=dims
    return shapes

def verify(data):
    require(data['REVISION']==REV+' LICENSE "other"' and data['CONFIG_SHA256']==CONFIG)
    require(data['WEIGHT_METADATA']=='1843449008 '+LFS)
    cfg=data['CONFIG']
    required={'architectures':['DFlash2DraftModel'],'num_attention_heads':24,'num_hidden_layers':5,
              'num_key_value_heads':8,'vocab_size':262144,'draft_vocab_size':262144,
              'head_dim':128,'hidden_size':3072,'intermediate_size':12288,'num_target_layers':40,
              'sliding_window':4096,'layer_types':['sliding_attention']*4+['full_attention'],
              'no_rope_layers':[4],'is_causal':False,'dtype':'bfloat16',
              'dflash_config':{'block_size':16,'conv_group_size':16,'conv_kernel_size':4,
                 'mask_token_id':999,'selector_rank':256,'selector_top_k':32,
                 'tap_mode':'block_readout','target_layer_ids':[0,10,19,29,39]}}
    require(all(cfg[k]==v for k,v in required.items()))
    tensors=data['TENSORS']
    shapes=expected()
    require(len(tensors)==81 and tensors.keys()==shapes.keys())
    size=0
    for name in sorted(tensors,key=lambda key:tensors[key]['data_offsets'][0]):
        t=tensors[name]
        require(t['dtype']=='BF16' and t['shape']==shapes[name])
        end=size+2*math.prod(shapes[name])
        require(t['data_offsets']==[size,end])
        size=end
    require(8<1843449008-size<=65536)
    return dict(schema='PASS', tensors=len(tensors), parameters=size//2, payload_bytes=size,
                header_and_prefix_bytes=1843449008-size, weights='NOT_RUN', tokenizer='NOT_RUN',
                redistribution='BLOCKED', active_loader='BLOCKED', runtime='NOT_RUN')

def main():
    data=json.loads((HERE/'metadata.json').read_bytes())
    result=verify(data)
    if len(sys.argv)>1:
        require(len(sys.argv)==3)
        config,weights=map(Path,sys.argv[1:])
        require(config.stat().st_size<=65536 and weights.stat().st_size==1843449008)
        cfg=config.read_bytes()
        require(hashlib.sha256(cfg).hexdigest()==CONFIG and json.loads(cfg)==data['CONFIG'])
        with weights.open('rb') as src:
            n=int.from_bytes(src.read(8),'little')
            require(n+8==result['header_and_prefix_bytes'])
            tensors=json.loads(src.read(n))
            tensors.pop('__metadata__',None)
            require(tensors==data['TENSORS'])
            src.seek(0)
            require(hashlib.file_digest(src,'sha256').hexdigest()==LFS)
        result['weights']='PASS'
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':
    try: main()
    except (OSError,ValueError,TypeError,KeyError,IndexError):
        sys.exit('BLOCKED: unsupported or incomplete TensorFold inputs')
