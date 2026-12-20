"""CPU intervals and width economics from single-slot Studio logs, no prompt export."""
from collections import defaultdict
import json
from pathlib import Path
import re
import sys
from evidence41 import analyze

def require(test):
    if not test:
        raise ValueError('inconsistent log')

def windows(lines):
    first=True
    all_windows=[]
    def stream():
        nonlocal first
        for line in lines:
            if 'Q4R_REQUEST ' in line:
                first=False
            if first and 'Q4R_SERVER_WINDOW ' in line:
                raw=line.split('Q4R_SERVER_WINDOW ',1)[1]
                nums=re.findall(r'([a-z_]+)=(\d{1,18})(?=\s|$)',raw)
                w={k:int(v) for k,v in nums}
                require(set(w)==set('schema passes rows wall_us draft_us decode_us catchup_us sample_us gap_us'.split()))
                require(w['schema']==1 and len(w)==len(nums) and w['wall_us']>0 and w['passes']>0)
                all_windows.append(w)
            yield line
    summary=analyze(stream())
    require(not summary['exclude_timing41'])
    rs=summary['requests']
    require(rs and not rs[0]['cached'])
    # Limit the classification to the first response to avoid bridging idle periods.
    # This is a conservative filter, not an assertion of GPU time attribution.
    def report(group):
        if not group:
            return None
        sums={k:sum(r[k] for r in group) for k in group[0] if k!='schema'}
        sums['windows']=len(group)
        sums['ms_per_pass']=round(sums['wall_us']/1000/sums['passes'],4)
        for k in ('decode','draft','catchup','sample','gap'):
            sums[k+'_pct']=round(100*sums[k+'_us']/sums['wall_us'],3)
        return sums
    chunks=[r for r in all_windows if r['passes']==1 and r['rows']>=512 and not r['draft_us']]
    gen=[r for r in all_windows if r['passes']>=25 and 2*r['passes']<=r['rows']<=4*r['passes']
         and r['draft_us']>0 and r['gap_us']<=100000]
    return dict(first_prompt=rs[0]['pp'], first_verifies=rs[0]['verifies'], chunks=report(chunks),
                generate=report(gen), other_windows=len(all_windows)-len(gen)-len(chunks)),rs

def widths(requests):
    bins=defaultdict(list)
    for r in requests:
        require(r['accounting']=='balanced' and r['restores']==0)
        for part in r['rounds']:
            if part['source'] in ('lookup','lexicon','phrase','dflash2','mtp'):
                bins[(part['source'],part['width'])].append(part)
    out={}
    for (source,width),parts in sorted(bins.items()):
        s={k:sum(r[k] for r in parts) for k in ('rounds','offered','kept','through_us')}
        require(s['through_us'] and s['offered']==width*s['rounds'] and s['rounds'])
        for k in ('reached','hit'):
            s[k]=[sum(r[k][i] for r in parts) for i in range(min(3,width))]
        s['ms_per_round']=round(s['through_us']/1000/s['rounds'],4)
        s['yield_per_round']=round(1+s['kept']/s['rounds'],5)
        s['through_accept_tps']=round(1e6*(s['rounds']+s['kept'])/s['through_us'],4)
        out.setdefault(source,{})[width]=s
        if width==3:
            # At stable early positions, a fourth proposal can only help on a
            # full three-hit prefix. Do not extrapolate conditional hit[2]/reach[2].
            n,kept,full=s['rounds'],s['kept'],s['hit'][2]
            s['full_prefix_pct']=round(100*full/n,3)
            s['extra_ms_at_break_even']= {
                str(p):round((s['through_us']/1000/n)*(p/100)*full/(n+kept),4)
                for p in (50,70,90,100)}
    return out

def summary(requests):
    # Compute ratios of totals. The first token of each response is already
    # charged to prefill. Require complete, non-replayed speculative turns.
    require(requests and all(r['gen']>=1 and r['verifies']>0 and not r['restores']
            and r['gen']-1==r['accepted']+r['verifies'] for r in requests))
    t={k:round(sum(r[k] for r in requests),4) for k in ('pp','gen','pp_ms','gen_ms','verifies','accepted')}
    t['count']=len(requests)
    t['timed']=t['gen']-t['count']
    require(t['pp_ms']>0 and t['gen_ms']>0)
    t['active_s']=round((t['pp_ms']+t['gen_ms'])/1000,6)
    t['prefill_tps']=round(1000*t['pp']/t['pp_ms'],5)
    t['decode_tps']=round(1000*t['timed']/t['gen_ms'],5)
    t['end_to_end_ms_per_round']=round(t['gen_ms']/t['verifies'],6)
    t['yield_per_round']=round(t['timed']/t['verifies'],6)
    if all(r.get('lookup') for r in requests):
        t['exact']={k:sum(r['lookup'][k] for r in requests) for k in ('verified','drafted','accepted')}
    if all(r.get('chat37') for r in requests):
        t['chat']={k:sum(r['chat37'][k] for r in requests)
                   for k in ('lex_verified','lex_draft','lex_keep','phrase_verified','phrase_draft','phrase_keep')}
    return t

if __name__=='__main__':
    if len(sys.argv)<2:
        raise SystemExit('Pass one or more logs of the same model family')
    try:
        labels=[]
        requests=[]
        for path in sys.argv[1:]:
            with Path(path).open(encoding='utf-8',errors='replace') as f:
                intervals,rr=windows(f)
            intervals.update(initial=summary(rr[:1]),session=summary(rr))
            labels.append(intervals)
            requests.extend(rr)
        have_bins=all(r['accounting']=='balanced' and not r['restores'] for r in requests)
        print(json.dumps(dict(processes=labels,total=summary(requests),through_accept=widths(requests) if have_bins else None),indent=2))
    except (OSError,ValueError,KeyError):
        raise SystemExit('Incomplete, invalid or diagnostic log')
