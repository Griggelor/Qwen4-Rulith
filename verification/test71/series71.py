"""Offline A/B audit for the nine-image prefill, no prompts or filenames in output."""
import hashlib,json,re,sys
from pathlib import Path
from statistics import median
from field71 import summarize,old
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'analysis69'))
from paired import inspect_run,require,FULL

def parse(stream):
    # Retain only structural counters, using the existing request and image join.
    rows=[]
    builds=[]
    def feed():
        for raw in stream:
            s=old.gpu.ANSI.sub('',raw)
            if 'Q4R_TEST63 build=' in s:
                builds.extend(re.findall(r'\bQ4R_TEST63 build=([a-f0-9]{40})\b',s))
            if re.search(r'\bQ4R_(?:INPUT64|REQUEST|LIMIT64|SPAN63R6|BLOCK64|IMAGE64|IMAGE57) ',s):
                rows.append(s)
            yield s
    r=summarize(feed())
    require(len(builds)==1 and r['status']=='OBSERVED' and not r['invalid'] and not r['interrupted'])
    cfg=r['test71']['config']
    prior=r['test70']['config']
    require(cfg['profile']=='Fast' and cfg['requested'] and prior['active'] and prior['requested'])
    require(r['test71']['timing']=='observed' and cfg['active']!=cfg['base'])
    require(all(cfg[k]==cfg['active'] for k in ('p1','p2','decode','copy','rank','pair','track')))
    geometry,blocks,images,decode,total=inspect_run(rows)
    full={k:u for k,u in blocks.items() if k[1]==FULL}
    require(full and min(full.values())>0)
    tail=sum(blocks.values())-sum(full.values())
    return dict(build=builds[0],prior=prior,trial=cfg['active'],geometry=geometry,full=full,
                metrics=dict(pp_us=total,full_us=sum(full.values()),tail_us=tail,
                    image_batch_us=images,image_decode_us=decode,other_us=total-images-decode-sum(blocks.values())))

def spread(seq):
    x=list(seq)
    return dict(low=min(x),median=median(x),high=max(x))

def compare(runs):
    require(len(runs)>0 and len(runs)%2==0)
    first=runs[0]
    for row in runs:
        require(all(row[k]==first[k] for k in ('build','prior','geometry')))
        require(set(row['full'])==set(first['full']))
    a,b=[],[]
    for i in range(0,len(runs),2):
        before,after=runs[i:i+2]
        require(before['trial']!=after['trial'])
        require(before['trial']==(first['trial']^(i//2%2)))
        control,test=(after,before) if before['trial'] else (before,after)
        a.append(control)
        b.append(test)
    def metric(fn):
        ca,cb=[list(map(fn,bucket)) for bucket in (a,b)]
        changes=[v-u for u,v in zip(ca,cb)]
        return dict(base_us=spread(ca),fast_us=spread(cb),delta_us=spread(changes),pairs_us=changes,
            median_pct=round(median([100*(v-u)/u for u,v in zip(ca,cb)]),3) if min(ca)>0 else None,
            ranges_overlap=max(min(ca),min(cb))<=min(max(ca),max(cb)))
    overall={name:metric(lambda row:row['metrics'][name]) for name in first['metrics']}
    bands={}
    for d in sorted({s//32768 for s,n in first['full']}):
        keys=[key for key in first['full'] if key[0]//32768==d]
        bands[d]=dict(blocks=len(keys),**metric(lambda row:sum(row['full'][key] for key in keys)))
    return dict(pairs=len(a),geometry_matched=True,content_verified=False,
        minimum_pairs=len(a)>=3,more_pairs_needed=len(a)<3 or overall['pp_us']['ranges_overlap'],
        metrics=overall,depth32k=bands,causal_claim=False)

if __name__=='__main__':
    try:
        cases=[]
        seen=set()
        pin=json.loads(Path(__file__).with_name('server.json').read_bytes())['commit']
        for path in sys.argv[1:]:
            with open(path,'rb') as binary:
                h=hashlib.sha256()
                for block in iter(lambda:binary.read(1024*1024),b''):h.update(block)
                require(h.digest() not in seen)
                seen.add(h.digest())
            with open(path,encoding='utf-8-sig',errors='replace') as f:cases.append(parse(f))
            require(cases[-1]['build']==pin)
        print(json.dumps(compare(cases),sort_keys=True,indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,ArithmeticError):
        sys.exit('INCOMPATIBLE: verify complete Fast/Base runs, build, alternating order and geometry.')
