"""Private three-run check. Print only whitelisted numeric aggregates, never input lines."""
import collections, json, re, statistics, sys
from pathlib import Path

def read(path):
    s=path.read_text(encoding='utf-8',errors='replace')
    def fields(tag):
        return [dict(re.findall(r'(\w+)=([\w.-]+)',line)) for line in s.splitlines() if tag in line]
    def single(tag):
        row,=fields(tag)
        return row
    if 'Q4R_VARIANT63 profile=Complete' not in s or 'Q4R_TEST63 build=4dc131e19586fc3042a1c654e1b21e2bc4d1812a' not in s:
        raise ValueError('unexpected build')
    engine=single('Q4R_ENGINE55 ')
    assert engine['projector']=='1' and engine['slots']=='1'
    owner=engine['owner']
    assert owner in ('mtp','target')
    assert single('Q4R_NANO62 admission=')['active']=='0'
    assert 'Q4R_NANO_PREFILL62 dispatch=1' in s
    if 'GGML_ASSERT(n > 0) failed' in s:
        assert owner=='mtp' and 'sampling.cpp:1476:' in s and 'Q4R_END55' not in s
        assert 'cached n_tokens = 0,' in s and 'task.n_tokens = 115132' in s
        assert 'pos_max = 115131, n_tokens = 115132' in s
        img=fields('Q4R_IMAGE62 ')
        assert len(img)==9 and all(i['status']=='0' for i in img)
        assert s.index('Q4R_INDEX63 dispatch=1 rows=1 cells=115200')<s.index('GGML_ASSERT(n > 0)')
        return 'long',dict(prompt=115132,cached=0,images=len(img),rows=sum(int(i['rows']) for i in img),completed=False)
    reqs=fields('Q4R_REQUEST schema=')
    ends=fields('Q4R_END55 ')
    rounds=fields('Q4R_ROUND63 ')
    assert len(reqs)==len(ends) and all(e['stop']=='1' and e['cancelled']=='0' for e in ends)
    assert len(reqs)==(1 if owner=='target' else 2)
    assert all(int(x['cached'])+int(x['pp'])==5763 for x in reqs)
    n=sum(int(x['gen'])-1 for x in reqs)
    ms=sum(float(x['gen_ms']) for x in reqs)
    acc=sum(int(x['accepted']) for x in reqs)
    offers=sum(int(x['drafted']) for x in reqs)
    assert n==sum(int(x['following']) for x in rounds)==len(rounds)+acc
    assert acc==sum(int(x['accepted']) for x in rounds)
    assert offers==sum(int(x['offered']) for x in rounds)
    assert all(int(x['offered'])==(3 if owner=='mtp' else 0) for x in rounds)
    gpu=collections.defaultdict(list)
    for row in fields('Q4R_GPU62 first_rows='):
        if row['invalid']=='0' and row['limited']=='0':
            gpu[(int(row['first_rows']),int(row['nodes']))].append(row)
    medians=[]
    for (width,nodes),items in sorted(gpu.items()):
        medians.append(dict(width=width,nodes=nodes,count=len(items),median_us={k:round(statistics.median(
            float(x[k+'_us']) for x in items),2) for k in ('span','dense','moe','head','fa','gdn','index','topk')}))
    return owner,dict(generated=[int(x['gen']) for x in reqs],cached=[int(x['cached']) for x in reqs],
            following=n,milliseconds=round(ms,3),tps=round(1000*n/ms,3),rounds=len(rounds),
            offered=offers,accepted=acc,hits=[sum(int(x['accepted'])==i for x in rounds) for i in range(4)],
            ms_per_round=round(ms/len(rounds),3),gpu=medians)

if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions required')
    assert len(sys.argv)==4
    result=dict(read(Path(x)) for x in sys.argv[1:])
    assert set(result)=={'long','target','mtp'}
    print(json.dumps(result,sort_keys=True,indent=2))
