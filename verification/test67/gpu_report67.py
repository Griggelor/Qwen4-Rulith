"""Summarize only positive comparison evidence. No prompt lines in the report."""
from collections import Counter
import json,re,sys
from report_experts67 import analyze
from pathlib import Path
MARK=re.compile(r'\bQ4R_(HEAD67|GDP67|INDEX67|TRIAL67)\s+(.*)')
def collect(lines):
    checks=Counter()
    bad=Counter()
    notices=Counter()
    shapes=set()
    for line in lines:
        if 'GGML_ASSERT' in line or 'GGML_ABORT' in line: bad['abort']+=1
        m=MARK.search(line)
        if not m: continue
        tag,body=m.groups()
        kv=dict(re.findall(r'(\w+)=(\S+)',body))
        if tag=='TRIAL67':
            if kv.get('requested')=='check': notices['profile']+=1
            if 'conflict' in body: bad[tag]+=1
            continue
        if 'fallback' in kv: notices[tag+'/'+kv.get('reason','fallback')]+=1
        if 'mismatch=1' in body or 'mismatch' in body.replace('mismatches=','count='):
            bad[tag]+=1
            continue
        try:
            if tag=='HEAD67' and kv.get('check')=='1':
                label={'0':'head/full','1':'head/sparse'}[kv['sparse']]
                if int(kv['mismatches'])!=0: bad[label]+=1
                else: checks[label]+=1
                if kv['winner']=='0': notices['missed_maximum']+=1
            elif tag=='GDP67' and kv.get('checked')=='1':
                t=int(kv['rows'])
                if not 1<=t<=4 or kv['stride']!='16896' or kv['offsets']!='0,3072,12288' or kv['quantizations']!='1':
                    raise ValueError()
                label={'0':'gdp','1':'gdp_parallel'}[kv['parallel']]
                shapes.add((label,t))
            elif tag=='INDEX67' and kv.get('checked')=='1':
                n,t,parts=map(int,(kv['cols'],kv['rows'],kv['parts']))
                if not 65536<=n<=262144 or not 1<=t<=2048 or parts!=1+(n>131072) or int(kv['candidate_bytes'])!=(t*16384 if parts==2 else 0):
                    raise ValueError()
                shapes.add(('index'+str(parts),t))
                if kv['filter']=='1': notices['filter']+=1
        except (KeyError,ValueError): bad['malformed/'+tag]+=1
    e=analyze(lines)
    for k,n in e['comparisons'].items():
        label,_,result=k.rpartition('/')
        (checks if result=='equal' else bad)[label]+=n
    for k,n in e['rejected'].items(): bad['rejected/'+k]+=n
    reported={s.split('/')[0] for s in checks}|{s for s,_ in shapes}
    return dict(observed_checks=dict(checks),first_checked_shapes=sorted(shapes),
        no_checked_marker=sorted({'w1','w2','qkv','paired','head','index1','index2','gdp'}-reported),
        invalid=dict(bad),notes=dict(notices),device_qualification='NOT_ESTABLISHED')
def test():
    g='Q4R_GDP67 rows=4 quantizations=1 offsets=0,3072,12288 stride=16896 parallel=0 checked=1'
    h='Q4R_HEAD67 check=1 sparse=1 winner=0 raw_mass=0.95000000 mismatches=0'
    i='Q4R_INDEX67 parts=2 filter=1 rows=4 cols=134073 checked=1 candidate_bytes=65536'
    a=collect(['Q4R_TRIAL67 requested=check','Q4R_HEAD67 enqueued=1',g[:-1]+'0'])
    assert not a['observed_checks'] and not a['first_checked_shapes']
    a=collect([g,h,i,'Q4R_CHECK67 route=qkv rows=512 values=8650752 equal=1'])
    assert not a['invalid'] and len(a['first_checked_shapes'])==len(a['observed_checks'])==2
    assert a['notes']['missed_maximum']==1
    for line in (g.replace('16896','0'),h[:-1]+'1',i.replace('2 filter','1 filter'),
            'Q4R_GDP67 mismatch=1 reference=1 disabled=1','Q4R_INDEX67 mismatch=1 reference=1 disabled=1',
            'Q4R_CHECK67 route=w1 rows=2 values=81920 equal=0'):
        assert collect([line])['invalid']
    print('PASS67 distinguish profile, enqueue, completed comparison, malformed and failed checks')
if __name__=='__main__':
    if sys.argv[1:]==['--self-test']: test()
    else:
        r=collect(Path(sys.argv[1]).read_text(encoding='utf-8-sig',errors='replace').splitlines())
        print(json.dumps(r,sort_keys=True,indent=2))
        if r['invalid'] or not (r['observed_checks'] or r['first_checked_shapes']): sys.exit(1)
