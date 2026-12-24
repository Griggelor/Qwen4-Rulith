"""Descriptive prefill comparison for repeated independent cold runs, one request per log."""
import json, statistics, sys
from pathlib import Path
from field_gpu import summarize

def need(ok,message):
    if not ok:
        raise ValueError(message)

def compare(reports):
    need(len(reports)>=6 and len(reports)%2==0,'use at least three Control/Prefill pairs')
    pairs=[]
    for i in range(0,len(reports),2):
        a,b=reports[i:i+2]
        if a['profile']=='Prefill':
            a,b=b,a
        need((a['profile'],b['profile'])==('Control','Prefill'),'each pair needs Control and Prefill')
        for r in (a,b):
            need(not any(r[k] for k in ('diagnostic_only','invalid','fallbacks','excluded','p3')),
                 'incomplete, diagnostic, overridden or failed run')
            need(r['notices']=={'launcher_settings':1},'unconfirmed profile or external settings')
            need(r['server_timings'] and r['server_timings']['requests']==1,'one complete measurement per log')
            need(not r['no_start_marker'],'both P1 and P2 must be observed')
        t,u=a['server_timings'],b['server_timings']
        sizes=(t['processed'],t['decode_steps'])
        need(sizes==(u['processed'],u['decode_steps']),'different prompt or generation sizes')
        need(sizes[0]>=2048,'use at least one full block')
        for path in ('P1','P2'):
            need(2048 in b['paths'][path]['start_shapes'],'missing 2048 dispatch')
        if pairs:
            need(sizes==pairs[0]['sizes'],'different workload across pairs')
        pairs.append(dict(sizes=sizes,control_pp_ms=t['pp_ms'],prefill_pp_ms=u['pp_ms'],
                          rate_change_pct=round(100*(t['pp_ms']/u['pp_ms']-1),3)))
    changes=[p['rate_change_pct'] for p in pairs]
    return dict(pairs=pairs,median_pp_rate_change_pct=statistics.median(changes),
                range_pct=[min(changes),max(changes)],device_qualification='NOT_ESTABLISHED',
                requires_external_match=['prompt content','cache state','sampling','model and settings','output parity'])

if __name__=='__main__':
    try:
        reports=[]
        for path in sys.argv[1:]:
            with Path(path).open(encoding='utf-8-sig',errors='replace') as f:
                reports.append(summarize(f))
        print(json.dumps(compare(reports),indent=2))
    except OSError:
        sys.exit('BLOCKED: unreadable log')
    except ValueError as exc:
        sys.exit('BLOCKED: '+str(exc))
