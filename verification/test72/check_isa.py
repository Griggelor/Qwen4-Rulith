"""Cross-check selected machine code bytes and resource metadata in the two pinned reports."""
import json
from pathlib import Path
here=Path(__file__).resolve().parent

def compare(old,new):
    a,b=old['kernels'],new['kernels']
    assert old['target']==new['target']=='gfx1151'
    assert len(a)==37 and len(b)==40 and b.keys()-a.keys()==set(new['paths72'].values())
    assert all(a[k]['sha256']==b[k]['sha256'] and a[k]['code_bytes']==b[k]['code_bytes'] for k in a)
    for count in '234':
        first=b[new['paths70']['gdp'+count]]
        pair=b[new['paths72'][count]]
        for x in first,pair:
            assert x['wavefront_size']==32 and x['sgpr_count']==16 and x['max_flat_workgroup_size']>=128
            assert not any(x[v] for v in ['sgpr_spill_count','vgpr_spill_count','private_segment_fixed_size'])
            assert all(op.startswith('global_load') for op in x['aligned_load_sites'])
        assert pair['aligned_sites']['v_dot4_i32_iu8']==2*first['aligned_sites']['v_dot4_i32_iu8']
        assert pair['aligned_load_sites']['global_load_b32']==first['aligned_load_sites']['global_load_b32']
        assert (first['vgpr_count'],pair['vgpr_count'])=={'2':(28,37),'3':(35,49),'4':(43,62)}[count]
        print(count,*[(x['code_bytes'],sum(x['aligned_load_sites'].values())) for x in (first,pair)])
    print('PASS72 37 prior kernel bodies unchanged, three GDP additions, static only')
if __name__=='__main__':
    records=[]
    for n in (71,72):
        root=here.parent/('test'+str(n))
        report=json.loads((root/f'hip{n}_isa.json').read_bytes())
        assert report['hip']==json.loads((root/'hip.json').read_bytes())['images']['ggml-hip.dll']
        records.append(report)
    compare(*records)
