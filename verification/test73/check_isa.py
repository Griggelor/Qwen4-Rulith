"""Verify retained code, ABI metadata, dot sites and register changes in pinned reports."""
import json
from pathlib import Path
here=Path(__file__).resolve().parent

def compare(old,new):
    a,b=old['kernels'],new['kernels']
    assert old['target']==new['target']=='gfx1151'
    assert len(a)==40 and len(b)==43 and b.keys()-a.keys()==set(new['paths73'].values())
    assert all(a[k]==b[k] for k in a)
    assert old['paths72']==new['paths72'] and old['paths70']==new['paths70']
    summary={}
    for count in '234':
        first=b[new['paths70']['gdp'+count]]
        pair=b[new['paths72'][count]]
        short=b[new['paths73'][count]]
        for x in first,pair,short:
            assert x['wavefront_size']==32 and x['max_flat_workgroup_size']>=128
            assert not any(x[v] for v in ['sgpr_spill_count','vgpr_spill_count','private_segment_fixed_size'])
            assert all(op.startswith('global_load') for op in x['aligned_load_sites'])
            assert set(x['aligned_sites'])=={'v_dot4_i32_iu8'}
        assert (first['vgpr_count'],pair['vgpr_count'])=={'2':(28,37),'3':(35,49),'4':(43,62)}[count]
        summary[count]=[dict(code=x['code_bytes'],vgpr=x['vgpr_count'],sgpr=x['sgpr_count'],
                       dot=x['aligned_sites']['v_dot4_i32_iu8'],loads=sum(x['aligned_load_sites'].values()))
                       for x in (first,pair,short)]
    print(json.dumps(summary,indent=2))
    print('PASS73 40 prior kernels unchanged, three GDP additions, static only')
if __name__=='__main__':
    records=[]
    for n in (72,73):
        root=here.parent/('test'+str(n))
        report=json.loads((root/f'hip{n}_isa.json').read_bytes())
        assert report['hip']==json.loads((root/'hip.json').read_bytes())['images']['ggml-hip.dll']
        records.append(report)
    compare(*records)
