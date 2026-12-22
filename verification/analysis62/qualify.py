"""Local Test62 counter summary. Never print prompt, arguments, IDs, lines or paths."""
from collections import Counter
import json
from pathlib import Path
import math
import re
import sys

KEYS = 'gen drafted accepted verifies restores'
NUMBER = re.compile(r'\d+(?:\.\d+)?\Z')
ENGINE = Path(__file__).with_name('artifacts.json')

def require(ok):
    if not ok:
        raise ValueError('incomplete or inconsistent single-server log')

def count(fields, name):
    s=fields[name]
    require(s.isascii() and s.isdigit() and len(s)<=18)
    return int(s)

def duration(fields,name):
    s=fields[name]
    require(NUMBER.fullmatch(s) and len(s)<=24)
    v=float(s)
    require(math.isfinite(v) and v>=0)
    return v

def summarize(lines, build):
    stats=Counter()
    bins=Counter()
    evidence=Counter()
    family=None
    variant='base_or_external'
    rows=[]
    request=None
    starts=engines=images=0
    for line in lines:
        if 'general.architecture' in line:
            f={'nemochonk':'Nano','qwen4exp':'Flash','muse-glimmer':'Muse'}.get(line.split()[-1])
            if f:
                require(family in (None,f))
                family=f
        m=re.search(r'\bQ4R_(\w+) (.*)',line)
        if not m: continue
        tag,body=m.groups()
        d=dict(re.findall(r'(\w+)=([^\s]+)',body))
        def n(k): return count(d,k)
        if tag=='VARIANT62':
            require(d['profile'] in ('PP','MTP') and variant=='base_or_external')
            variant=d['profile']
            evidence['launcher_requested']=n('requested')
        elif tag=='TEST62':
            starts+=1
            require(d.get('build')==build)
            evidence['enabled']=n('enabled')
        elif tag=='ENGINE55':
            engines+=1
            require(n('slots')==1)
            evidence.update({k:n(k) for k in ('batch','ubatch')})
        elif tag=='NANO62' and 'admission' in d:
            evidence.update({k:n(k) for k in ('table','sampled_table','table_opt_in','qscale','active')})
        elif tag=='NANO62' and 'proposed' in d:
            src=d['source']
            require(src in ('mtp','copy','lookup'))
            stats[src+'_execution_samples']+=1
            stats[src+'_sample_proposals']+=n('proposed')
        elif tag=='NANO60_CHOICE':
            require(1<=n('width')<=n('cap')<=3)
            stats['sampled_width_'+str(n('width'))]+=1
        elif tag=='NANO_PREFILL62' and n_if_present(d,'dispatch'):
            evidence['gather_dispatch_seen']=1
            evidence['first_gather_cells']=n('cells')
        elif tag=='TOPK62':
            if 'dispatch' in d:
                evidence['topk_dispatch_seen']=n('dispatch')
                evidence['topk_check']=n('checked')
            if 'mismatch' in d: stats['topk_mismatch']+=n('mismatch')
        elif tag=='HTTP62':
            require(d['route'] in ('chat','responses','template','other'))
            stats['rejected_'+d['route']]+=1
        elif tag=='MTP62':
            if 'dense' in d: evidence['dense_seen']=n('dense')
            if 'fenced' in d:
                stats['fenced_passes']+=1
                for name in ('target_wait_us','get_us','draft_submit_us','draft_wait_us','copy_us'):
                    stats[name]+=n(name)
        elif tag=='GPU62':
            stats['gpu_timing_samples']+=1
            if n('invalid') or n('limited'):
                stats['discarded_gpu_samples']+=1
                continue
            for name in ('index_us','topk_us','mask_us','fa_us','moe_us','gdn_us','other_us'):
                bins[name]+=duration(d,name)
        elif tag=='REPEAT58': stats['repeat_events']+=1
        elif tag=='TOOL61':
            stats['released']+=n('released')
            if d.get('result') not in ('validated','text') or not (n('raw_valid')==n('parsed')==n('released')):
                stats['invalid_tool_events']+=1
        elif tag=='IMAGE62':
            images+=1
            stats['image_callback_us_inclusive']+=n('spec_us')
            if n('status'): stats['image_errors']+=1
        elif tag=='REQUEST':
            require(request is None)
            request={k:n(k) for k in (KEYS+' ctx cached pp clone_kept clone_skipped').split()}
            request.update({k:duration(d,k) for k in ('pp_ms','gen_ms')})
            require(n('gen')>=1 and n('ctx')==n('cached')+n('pp')+n('gen')-1)
            require(n('accepted')<=n('drafted') and n('clone_kept')+n('clone_skipped')==n('verifies'))
        elif tag=='END55':
            if n('cancelled'):
                stats['cancelled']+=1
                request=None
                images=0
                continue
            require(request and all(n(k)==request[k] for k in KEYS.split()))
            r=request
            request=None
            require((r['pp']==0 or r['pp_ms']>0) and (r['gen']==1 or r['gen_ms']>0))
            r['pp_tps']=round(1000*r['pp']/r['pp_ms'],3) if r['pp_ms'] and r['pp'] else None
            r['tg_tps']=round(1000*(r['gen']-1)/r['gen_ms'],3) if r['gen_ms'] and r['gen']>1 else None
            r['gather_seen_before_end']=bool(evidence['gather_dispatch_seen'])
            r['mtp_sample_seen_before_end']=stats['mtp_execution_samples']>0
            r['new_images']=images
            images=0
            r['clean_end']=n('stream_through')==n('gen') and n('stop')==1 and not (n('restores') or n('replay'))
            rows.append(r)
    require(starts==engines==1 and family and rows and request is None)
    if images: stats['unassigned_image_chunks']+=images
    diagnostic=any(stats[k] for k in ('gpu_timing_samples','fenced_passes')) or bool(evidence['topk_check'])
    warnings=any(stats[k] for k in ('topk_mismatch','image_errors','cancelled','repeat_events',
                                     'invalid_tool_events','unassigned_image_chunks')) or any(s.startswith('rejected_') for s in stats)
    for r in rows:
        # Keep a single cold PP and its own TG together. No pooling of unrelated maxima.
        eligible=(family=='Nano' and not diagnostic and not warnings and r['clean_end'] and
                  r['cached']==0 and r['pp']==131072 and r['gen']>=257 and evidence['enabled']==1)
        eligible=eligible and evidence['batch']==evidence['ubatch']==2048
        if variant=='PP': eligible=eligible and r is rows[0] and evidence['launcher_requested']==1 and r['gather_seen_before_end']
        if variant=='MTP': eligible=eligible and r is rows[0] and evidence['launcher_requested']==1 and evidence['active']==1 and r['mtp_sample_seen_before_end']
        r['rate_screen']='UNQUALIFIED'
        if eligible:
            r['rate_screen']='MET' if r['pp_ms']<=65536 and r['gen_ms']<=20*(r['gen']-1) else 'BELOW'
    return dict(model=family,variant=variant,observed=dict(evidence),diagnostic=diagnostic,issues_seen=warnings,
                counts=dict(stats),raw_sample_us={k:round(v,2) for k,v in bins.items()},
                external_effect='NOT_VERIFIED',hardware_parity='NOT_VERIFIED',requests=rows)

def n_if_present(fields,key):
    return key in fields and count(fields,key)==1

if __name__=='__main__':
    try:
        require(len(sys.argv)==2)
        pins,=json.loads(ENGINE.read_bytes())
        with Path(sys.argv[1]).open(encoding='utf-8-sig',errors='replace') as f:
            print(json.dumps(summarize(f,pins['commit']),sort_keys=True,indent=2))
    except (OSError,ValueError,TypeError,KeyError,IndexError,OverflowError):
        sys.exit('Expected one complete UTF-8 single-slot Test62 process log and matching local build pins.')
