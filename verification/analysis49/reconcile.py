"""Reconcile per-request Test46+ routing evidence without printing raw lines."""
from pathlib import Path
import collections,json,re,sys

def require(ok,reason):
    if not ok: raise ValueError(reason)

def parse(lines):
    current=None
    reports=[]
    for line in lines:
        match=re.search(r'\bQ4R_(CONTROL46|REALTIME45|SEARCH45|ROUTE45|TLAR40|REQUEST)\b(.*)',line)
        if not match: continue
        tag,tail=match.groups()
        row={k:int(v) for k,v in re.findall(r'\b([a-z_]+)=(\d{1,20})(?=\s|$)',tail)}
        if tag=='CONTROL46':
            current=dict(config=row,routes={},tlar={})
            reports.append(current)
        elif tag=='REALTIME45':
            if row['active']==0:
                current=None
                continue
            require(current is not None and 'controller' not in current,'missing control or duplicate')
            current['controller']=row
        elif current is not None:
            if tag=='ROUTE45':
                key=(row['source'],row['requested'])
                require(key not in current['routes'],'duplicate source/width')
                current['routes'][key]=row
            elif tag=='TLAR40':
                if 'variant' in row:
                    require(row['variant'] not in current['tlar'],'duplicate TLAR result')
                    current['tlar'][row['variant']]=row
                else:
                    require('queries' not in current,'duplicate TLAR query total')
                    current['queries']=row['searches']
            else:
                require(tag not in current,'duplicate request or search summary')
                current[tag]=row
    require(reports,'no controlled requests')
    result=[]
    for state in reports:
        c=state['config']
        r=state['controller']
        req=state['REQUEST']
        search=state['SEARCH45']
        require(c['mode'] in range(4) and r['dict']==int(c['mode']>0),'mode mismatch')
        require(r['model'] in (1,2) and r['active']==1,'invalid controller')
        if not r['dict']: require(search['calls']==0,'search while disabled')
        counts=collections.Counter()
        for (src,w),v in state['routes'].items():
            require(0<=src<=8 and 0<=w<=7 and ((src==0)==(w==0)),'invalid route')
            require(src not in (1,2) or src==r['model'],'other model')
            require(v['rounds']>0 and v['us']>0 and v['emitted']>=v['rounds'],'invalid time or yield')
            require(v['kept']<=v['offered']<=w*v['rounds'],'invalid offer or acceptance')
            if src>=3:
                require(r['dict'] and not r['shadow'],'forbidden copy')
                require(w<=c['limit'] and (src==3 or w<=3),'width exceeded')
                require(src!=4 or c['lex'],'lexicon disabled')
                require(src!=5 or c['phrase'],'phrases disabled')
                require(src<6 or r['advanced'],'advanced disabled')
                counts['copies']+=v['rounds']
            if src==3: counts['exact']+=v['rounds']
            if src: counts['proposals']+=v['rounds']
            for field in ('offered','kept','rounds','emitted'):
                counts[field]+=v[field]
        require(counts['rounds'] and counts['copies']<=search['calls'],'incomplete search totals')
        require(counts['offered']==req['drafted'] and counts['kept']==req['accepted'],'request totals differ')
        require(counts['proposals']==req['verifies'],'verification rounds differ')
        # First draw precedes routing. A final step with no proposal space
        # can also execute outside rt.begin(). Keep unmeasured output separate.
        outside=req['gen']-counts['emitted']
        require(outside>=1,'more measured emissions than possible')
        if 'queries' in state:
            require(set(state['tlar'])==set(range(4)),'missing TLAR variant')
            for item in state['tlar'].values():
                require(item['offered']==item['complete']+item['incomplete'],'unfinished TLAR accounting')
        result.append(dict(mode=c['mode'],model=r['model'],shadow=r['shadow'],searches=search['calls'],
                           tlar_queries=state.get('queries'),generated=req['gen'],outside_timed_rounds=outside,**counts))
    return result

if __name__=='__main__':
    with Path(sys.argv[1]).open(encoding='utf-8',errors='replace') as f:
        print(json.dumps(parse(f),indent=2))
