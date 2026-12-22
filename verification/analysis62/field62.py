"""Reproduce the three Nano runs. Only structured numeric aggregates leave this process."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys
from qualify import summarize, require

HERE = Path(__file__).resolve().parent
PIN, = json.loads((HERE/'artifacts.json').read_bytes())
NAMES = {'base_or_external':'Studio', 'PP':'Nano-PP', 'MTP':'Nano-MTP'}

def events(text, tag):
    for line in re.findall(r'\bQ4R_'+tag+r' ([^\r\n]+)',text):
        yield {key:int(value) for key,value in re.findall(r'(\w+)=(\d+)(?=\s|$)',line)}

def rate(value, elapsed_ms):
    require(elapsed_ms>0)
    return round(1000*value/elapsed_ms, 3)

def trial(text):
    report=summarize(text.splitlines(),PIN['commit'])
    require(report['model']=='Nano' and not report['diagnostic'])
    name=NAMES[report['variant']]
    obs=report['observed']
    require(obs['enabled']==1 and obs['ubatch']==obs['batch']==2048)
    require(obs['table']==obs['sampled_table']==obs['dense_seen']==1)
    require(not obs.get('topk_dispatch_seen',0))
    require(obs['active']==obs['table_opt_in']==int(name=='Nano-MTP'))
    require(obs.get('gather_dispatch_seen',0)==int(name=='Nano-PP'))
    require(name=='Studio' or obs['launcher_requested']==1)
    rows=report['requests']
    require(all(r['clean_end'] for r in rows) and not report['issues_seen'])
    results=re.findall(r'\bQ4R_TOOL61 [^\r\n]*?\bresult=(\w+)',text)
    require(results==['validated']*(len(rows)-1)+['text'])
    require(report['counts']['released']==len(rows)-1)
    require(all(r['clone_skipped']==(r['verifies'] if name=='Nano-MTP' else 0) for r in rows))
    require(all(r['verifies']+r['accepted']==r['gen']-1 for r in rows))
    require(all(b['cached']==a['ctx'] for a,b in zip(rows,rows[1:])))
    require(all(text.count(k)==len(rows) for k in ('temp = 0.600','top_p = 0.950','top_k = 20,','min_p = 0.000','presence_penalty = 1.500')))
    require('42/42 layers to GPU' in text and 'Radeon 8060S' in text)
    require('K (f16)' in text and 'V (f16)' in text)
    require(re.search(r'type q8_0:\s+414 tensors',text) and re.search(r'type mxfp4:\s+58 tensors',text))
    cold=rows[0]
    require(cold['cached']==0 and cold['pp']==134073)
    body=text.split('Q4R_REQUEST',1)[0]
    images=[(int(pos),int(n)) for n,pos in re.findall(r'Q4R_IMAGE57 phase=decode rows=(\d+) pos_start=(\d+)',body)]
    require(len(images)==cold['new_images']==9)
    require(sorted(n for _,n in images)==[509]*2+[857]*7)
    def media(phase):
        parts=re.findall(r'Q4R_IMAGE57 phase='+phase+r' .*?us=(\d+) status=0',body)
        require(len(parts)==len(images))
        return round(sum(map(int,parts))/1e6,6)
    enc,dec=media('encode'),media('decode')
    points={int(n):float(t) for n,t in re.findall(r'prompt processing, n_tokens =\s*(\d+).*?t =\s*([\d.]+) s',body)}
    intervals={}
    for lo,hi in ((6144,20480),(34816,59392),(121186,127330)):
        require(not any(a<hi and a+b>lo for a,b in images))
        intervals[f'{lo}-{hi}']=rate(hi-lo,1000*(points[hi]-points[lo]))
    graphs=[v for v in events(body,'NANO34') if v['rows']==2048 and v['draft']==0]
    small=[v for v in events(text,'NANO34') if v['draft']==0 and 2<=v['rows']<=4 and v['idx']]
    require(graphs and small)
    require(all(v['idx']==8 and v['compact']==8 and not v['fused'] for v in small))
    def counts(vs):
        return dict(samples=len(vs),mask=sum(v['mask']>0 for v in vs),
            fused=sum(v['fused']>0 for v in vs),compact=sum(v['compact']>0 for v in vs))
    timing=[v for v in events(text,'SERVER_WINDOW') if v['rows']<=512 and v['draft_us']>0 and
            v['gap_us']<50000 and 2950000<=v['wall_us']<=3300000]
    require(timing)
    windows=dict(samples=len(timing))
    for k in ('decode','draft','catchup','sample'):
        windows[k+'_pct']=round(100*sum(v[k+'_us'] for v in timing)/sum(v['wall_us'] for v in timing),3)
    by=defaultdict(Counter)
    for w,n,x,y,t in re.findall(r'Q4R_ROUND36 source=mtp width=(\d+) rounds=(\d+) offered=(\d+) kept=(\d+) through_us=(\d+)',text):
        require(int(w) in (1,2,3) and int(x)==int(w)*int(n))
        by[w].update(rounds=int(n),offered=int(x),accepted=int(y),through_us=int(t))
    def total(k):return sum(r[k] for r in rows)
    for k,f in [('rounds','verifies'),('offered','drafted'),('accepted','accepted')]:
        require(sum(v[k] for v in by.values())==total(f))
    out=total('gen')-len(rows)
    widths={}
    for w,v in by.items():
        widths[w]=dict(**v,ms_round=round(v['through_us']/1000/v['rounds'],3),
                       through_tps=rate(v['rounds']+v['accepted'],v['through_us']/1000))
    data=dict(answers=len(rows),tool_released=report['counts']['released'],
              following_prefix_hits=len(rows)-1,first_pp=cold['pp'],pp_ms=cold['pp_ms'],pp_tps=cold['pp_tps'],
              first_tg_tps=cold['tg_tps'],first_gen=cold['gen'],last_ctx=rows[-1]['ctx'],
              image_rows=sum(b for a,b in images),encode_s=enc,image_decode_s=dec,
              callback_s_included=report['counts']['image_callback_us_inclusive']/1e6,
              remaining_pp_s=round(cold['pp_ms']/1000-enc-dec,6),
              interval_tps_approx=intervals,pp_2048_target_samples=counts(graphs),
              small_target_samples=counts(small),dispatch_seen=obs.get('gather_dispatch_seen',0),
              table_regulator=obs['active'],windows=windows,widths=widths,following_tokens=out,
              gen_ms=round(total('gen_ms'),3),tg_tps=rate(out,total('gen_ms')),verifies=total('verifies'),
              ms_round=round(total('gen_ms')/total('verifies'),3),output_per_round=round(out/total('verifies'),5),
              accepted=total('accepted'),drafted=total('drafted'),clone_skipped=total('clone_skipped'),
              accepted_pct=round(100*total('accepted')/total('drafted'),3),
              repeat_or_invalid_tool_events=sum(report['counts'].get(k,0) for k in ('repeat_events','invalid_tool_events')),
              actual_tool_effect='NOT_VERIFIED')
    return name,images,data

def compare(logs):
    require(len(logs)==3)
    trials=[trial(t) for t in logs]
    require({n for n,_,_ in trials}==set(NAMES.values()))
    require(all(images==trials[0][1] for _,images,_ in trials))
    data={n:v for n,_,v in trials}
    base,pp,mtp=(data[k] for k in NAMES.values())
    diff=dict(seconds_saved=round((base['pp_ms']-pp['pp_ms'])/1000,6),
              pp_gain_pct=round(100*(base['pp_ms']/pp['pp_ms']-1),3),
              pp_duration_reduction_pct=round(100*(1-pp['pp_ms']/base['pp_ms']),3),
              outside_image_phases_s=round(base['remaining_pp_s']-pp['remaining_pp_s'],6),
              mtp_tg_delta_pct=round(100*(mtp['following_tokens']*base['gen_ms']/(base['following_tokens']*mtp['gen_ms'])-1),3))
    return dict(build=PIN['commit'],rates='single observations',matched_media_geometry=True,runs=data,comparison=diff)

if __name__=='__main__':
    try:
        require(len(sys.argv)==4)
        logs=[Path(f).read_text(encoding='utf-8-sig',errors='replace') for f in sys.argv[1:]]
        print(json.dumps(compare(logs),indent=2,sort_keys=True))
    except (OSError,ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,OverflowError):
        sys.exit('Expected three complete matching Test62 Nano process logs, one per configuration.')
