"""Offline R5. Attribute intervals between adjacent first phase starts in one request."""
from collections import Counter,defaultdict
from pathlib import Path
import re,sys,json
from field67_mix import summarize,check,uint,unique
tag=re.compile(r'\bQ4R_(ROUND63|SPAN63R6|CHAIN67)\s+(.*)')
def intervals(lines):
    rounds={};mix={};spans=defaultdict(dict)
    for line in lines:
        hit=tag.search(line)
        if not hit: continue
        name,body=hit.groups()
        d=dict(re.findall(r'(\w+)=(\S+)',body))
        req,rd=uint(d['req']),uint(d['round'])
        if not rd: continue
        key=req,rd
        if name=='SPAN63R6':
            a,b=uint(d['begin_us']),uint(d['end_us'])
            check(a<=b and uint(d['status'])==0)
            unique(spans[key],d['phase'],(a,b))
        if name=='CHAIN67':
            unique(mix,key,'mix/%d+%d/%d'%(uint(d['prefix']),uint(d['tail']),uint(d['origin'])))
        if name=='ROUND63':
            n,src,ctx=uint(d['offered']),uint(d['source']),uint(d['ctx'])
            check(not uint(d['replay']) and src<=2 and uint(d['rows'])==1+n)
            cell=sum(ctx>=threshold for threshold in (16384,65536,131072))
            unique(rounds,key,(cell,('ar','mtp','copy')[src]+'/'+str(n),uint(d['following'])))
    starts={}
    for key in rounds:
        v=spans[key]
        check('target' in v)
        starts[key]=min(a for a,b in v.values())
    samples=defaultdict(list)
    for (req,rd),(band,label,y) in sorted(rounds.items()):
        nextkey=req,rd+1
        if nextkey not in starts: continue
        key=req,rd
        check(max(b for a,b in spans[key].values())<=starts[nextkey] and starts[key]<starts[nextkey])
        shape=mix.get(key,label)
        switched=(shape!=mix.get(nextkey,rounds[nextkey][1]))
        samples[band,shape].append((y,starts[nextkey]-starts[key],switched))
    check(samples)
    return samples
def report(samples):
    result=[]
    for (band,shape),v in sorted(samples.items()):
        y,t,s=map(sum,zip(*v))
        row=dict(band=band,shape=shape,rounds=len(v),following=y,elapsed_us=t,
                switches=s,observed_tokens_per_s=1e6*y/t,us_per_following=t/y)
        for sw,label in [(False,'same'),(True,'switch')]:
            group=[dt for _,dt,changed in v if sw==changed]
            if group: row[label+'_us']=sum(group)/len(group)
        if len(v)>=12:
            cut=len(v)*2//3
            fit=lambda values:sum(y for y,t,_ in values)/sum(t for y,t,_ in values)
            row['holdout_relative_rate_error']=fit(v[:cut])/fit(v[cut:])-1.
        result.append(row)
    return dict(observed_only=True,rows=result)
def test():
    lines=[]
    for req in (1,2):
        for i in range(1,11):
            a=1000*i
            src=i%3; width=2 if i==4 else src
            lines.append(f'Q4R_SPAN63R6 phase=target req={req} round={i} begin_us={a} end_us={a+900} status=0')
            lines.append(f'Q4R_ROUND63 req={req} round={i} offered={width} source={src} ctx=131073 rows={1+width} following=1 replay=0')
            if i==4: lines.append(f'Q4R_CHAIN67 req={req} round=4 prefix=1 tail=1 origin=1')
    r=report(intervals(lines))['rows']
    assert len(r)==4 and sum(v['rounds'] for v in r)==18 and all(v['observed_tokens_per_s']==1000 for v in r)
    assert report({(0,'fixture'):[(1,100,False)]*18})['rows'][0]['holdout_relative_rate_error']==0
    for invalid in [lines[1:],lines+[lines[0]],[x.replace('end_us=1900 ','end_us=2100 ') for x in lines]]:
        try: intervals(invalid)
        except ValueError: continue
        raise AssertionError('missing or overlapping telemetry')
    print('PASS67 host interval grouping, boundaries, source changes and holdout')
if __name__=='__main__':
    if sys.argv[1:]==['--self-test']: test()
    else:
        lines=Path(sys.argv[1]).read_text(encoding='utf-8-sig',errors='replace').splitlines()
        summarize(lines) # validate entire trace before deriving costs
        print(json.dumps(report(intervals(lines)),indent=2))
