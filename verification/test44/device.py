"""One Test44 server process per input. Export no raw messages or tensor names."""
from collections import Counter
import json
import re
import sys

KEYS = set('''Q4R_MEMORY43 Q4R_PREFILL33 Q4R_MUSE_WIDE44 Q4R_MUSE_MASK44
Q4R_NANO_SPARSE44 Q4R_NANO_PREFILL_GATHER44 Q4R_EXACT_ONLY44 Q4R_PHRASE44
Q4R_COPY43 Q4R_PAUSE43 GLIM_BLAS NEMO_STREAMS_GEMM NEMO_HC_UNFUSED
GGML_CUDA_DISABLE_GRAPHS Q4R_STEP44'''.split())
TAG = re.compile(r'\b(Q4R_(?:TEST44|OPTIONS44|STEP44|MASK44_LAUNCH|MASK44|NANO_SPARSE44|MEMORY43|BACKEND|REQUEST|COPY42|ROUND36|PAUSE43|HOST43|PREFILL43)|GLIM_WIDE44)\b')
PAIR = re.compile(r'\b([a-z0-9_]+)=([^\s]+)')
OPS = set('''MUL_MAT MUL_MAT_ID MUL ADD SCALE GET_ROWS SET_ROWS CONT CPY
FLASH_ATTN_EXT TOP_K_MASK GATED_DELTA_NET SSM_CONV LIGHTNING_INDEXER RMS_NORM
NORM ROPE SOFT_MAX UNARY GLU ARGSORT TOP_K CONCAT REPEAT'''.split())


def require(test):
    if not test:
        raise ValueError('inconsistent or incomplete Test44 telemetry')


def ints(pairs, names):
    fields = {}
    for key in names.split():
        require(re.fullmatch(r'[0-9]{1,20}',pairs[key]))
        fields[key]=int(pairs[key])
        require(fields[key]<2**64)
    return fields


def rate(n,ms):
    return round(1000*n/ms,3) if ms and n>0 else None


def analyze(lines):
    build = pending = last = start = copy = None
    opts, batches, masks, replies = {}, [], [], []
    sources, launches = Counter(), Counter()
    seen, timings = 0, True
    for line in lines:
        tag = TAG.search(line)
        if not tag:
            continue
        name=tag[1]
        pairs=PAIR.findall(line[tag.end():])
        d=dict(pairs)
        require(len(d)==len(pairs))
        if name=='Q4R_TEST44':
            require(not build and d['engine']=='e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944')
            require(re.fullmatch('[a-f0-9]{40}',d['build']))
            build=d['build']
        elif name=='Q4R_OPTIONS44':
            require(d['key'] in KEYS and d['key'] not in opts and d['state'] in ('-2','-1','0','1'))
            opts[d['key']]=int(d['state'])
        elif name=='Q4R_STEP44':
            timings=False
            if 'begin' in d:
                require(pending is None and re.fullmatch(r'\d{1,12}(,\d{1,12}){3}',d['ne']))
                pending=ints(d,'begin device')
                pending.update(shape=list(map(int,d['ne'].split(','))),op=d['op'] if d['op'] in OPS else 'other')
            else:
                e=ints(d,'done last device')
                require(pending and e['done']==pending['begin'] and e['device']==pending['device'] and e['last']>=e['done'])
                last=dict(pending,last=e['last'])
                pending=None
                seen+=1
        elif name=='Q4R_MEMORY43':
            require(d['model'] in ('muse','nano'))
            b=ints(d,'active limit requested_batch requested_ubatch batch ubatch ctx')
            require(0<b['ubatch']<=b['batch']<=b['requested_batch'] and b['ubatch']<=b['requested_ubatch'])
            require(b['active'] in (0,1) and (not b['active'] or b['batch']<=b['limit']))
            batches.append(dict(b,model=d['model']))
        elif name=='Q4R_MASK44':
            m=ints(d,'rows ops input_bytes expanded_bytes fa_gpu fa_cpu fa_other full')
            if m['ops']:
                require(m['ops']==1 and m['full']==1 and m['input_bytes']%4==0)
                require(m['expanded_bytes']==(m['input_bytes']//4-m['rows'])*m['rows']*2)
            masks.append(m)
        elif name=='GLIM_WIDE44':
            v=ints(d,'rows tile weight_conversions')
            require(v['rows'] in (4096,8192) and v['tile']==2048 and v['weight_conversions']==1)
            launches['muse_wide_'+str(v['rows'])]+=1
        elif name=='Q4R_MASK44_LAUNCH':
            ints(d,'device kv queries')
            launches['muse_mask']+=1
        elif name=='Q4R_NANO_SPARSE44' and d.get('active')=='1':
            launches['nano_sparse']+=1
        elif name=='Q4R_BACKEND' and d.get('route')=='fused_gather_tile' and d.get('gather_rows')=='1':
            launches['gather_tile']+=1
        elif name=='Q4R_PREFILL43' and d.get('mode')=='fenced_host':
            timings=False
        elif name=='Q4R_HOST43' and d['phase'] in ('prompt','first'):
            h=ints(d,'valid working private faults read written ckpt_bytes')
            if d['phase']=='prompt':
                start=h
            elif start:
                delta={k:h[k]-start[k] for k,bit in [('working',2),('private',2),('faults',2),('read',4),('written',4)]
                       if bit & h['valid'] & start['valid']}
                delta['ckpt_bytes']=h['ckpt_bytes']-start['ckpt_bytes']
                start=dict(delta=delta)
        elif name=='Q4R_COPY42':
            copy=ints(d,'cap wide wide_draft wide_keep')
            require(copy['wide_keep']<=copy['wide_draft']<=copy['cap']*copy['wide'] and copy['cap']<=7)
        elif name=='Q4R_ROUND36':
            source=d['source']
            if source not in ('target','mtp','dflash2','lookup','lexicon','phrase'):
                continue
            r=ints(d,'rounds offered kept through_us')
            require(r['kept']<=r['offered'])
            for k,v in r.items():
                sources[source+'_'+k]+=v
        elif name=='Q4R_REQUEST':
            r=ints(d,'pp cached gen ctx drafted accepted verifies restores')
            for k in ('pp_ms','gen_ms'):
                require(re.fullmatch(r'[0-9]{1,15}(?:\.[0-9]{1,6})?',d[k]))
                r[k]=float(d[k])
            require(r['accepted']<=r['drafted'])
            r.update(prefill_tps=rate(r['pp'],r['pp_ms']),decode_tps=rate(r['gen']-1,r['gen_ms']),
                     server_ms=round(r['pp_ms']+r['gen_ms'],3),sources=dict(sources),copy=copy,
                     prefill_host_delta=start.get('delta') if start else None)
            replies.append(r)
            start=copy=None
            sources.clear()
        elif name=='Q4R_PAUSE43':
            require(replies and 'pause' not in replies[-1])
            replies[-1]['pause']=ints(d,'offered first pauses skipped probes copies remaining')
    require(build)
    return dict(build=build,options=opts,batches=batches,mask_graphs=masks,launch_markers=dict(launches),
                steps_complete=seen,last_completed=last,last_unfinished=pending,requests=replies,
                exclude_timing=not timings or not replies or opts.get('Q4R_STEP44')==1 or
                               any(x['restores'] for x in replies))


if __name__=='__main__':
    try:
        print(json.dumps(analyze(sys.stdin),indent=2))
    except (ValueError, KeyError, TypeError, IndexError):
        sys.exit('Incomplete or inconsistent Test44 telemetry. Provide one process per log.')
