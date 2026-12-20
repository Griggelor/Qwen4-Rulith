from npu import summarize
import json
a='hidden Q4R_NPU53_GRAPH mode=vitis phase=verify rows=32 cols=64 exact=1 hit=1 prepare_us=1 worker_us=2 wait_us=1 graph_us=99 next=split'
b=a.replace('verify','split').replace('exact=1','exact=-1')
assert summarize([])['mode']=='unobserved'
r=summarize(['Q4R_NPU53_PROVIDER vitis_ready=1 cpu_fallback=0',a,b,'Q4R_NPU53_RECOVER native_tile=1'])
assert r['vitis_registered'] and r['checks']==1 and r['graphs']['split']==1
assert r['native_recovery_attempts']==1 and r['graph_us_total']['verify']==99
assert 'hidden' not in json.dumps(r) and r['physical_execution']=='NOT_ESTABLISHED'
assert summarize([a.replace('exact=1','exact=0').replace('next=split','next=disabled')])['failed_checks']==1
for bad in (a[:-3],a.replace('64','33'),a.replace('exact=1','exact=0'),
            a.replace('vitis','cpu-control'),b.replace('-1','1'),a.replace('rows=32','rows=17')):
    try: summarize([a,bad])
    except ValueError: continue
    raise AssertionError('malformed report admitted')
print('PASS NPU summary, unobserved, fallback, negative controls and privacy')
