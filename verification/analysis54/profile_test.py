from profile_prefill import analyze
import json
lines=['private', 'Q4R_NANO_PREFILL54 dispatch rows=16 k=256 cache=q8_0',
       'NODE_TIMING: graph of 11 nodes, 3 dispatches, 5.79 ms of GPU time; top kinds:',
       '  LIST    0 n1       0.111 ms LIGHTNING_INDEXER nano.index54 [513,16,1,1] f32 src0 hidden [128,4,16,1] f32',
       '  LIST    1 n3       1.222 ms FLASH_ATTN_EXT nano.gather54 [256,4,1,16] f32 src0 private [256,1,4,16] f32',
       '  LIST    2 n7       4.456 ms MUL_MAT_ID    hidden [4096,10,16,1] f32 src0 private [768,4096,512,1] mxfp4']
r=analyze(lines*2,['direct'])
assert r['median_listed_gpu_ms']==5.79 and len(r['graphs'])==2 and r['dispatch_markers']['direct']==2
assert r['graphs'][0]['by_phase_ms']==dict(index=.111,attention=1.222,expert_dispatch_group=4.456)
assert 'private' not in json.dumps(r) and 'hidden' not in json.dumps(r)
assert r['graphs'][0]['output_bytes']['index']==513*16*4
for bad in (lines[:-1], lines[2:], lines+[lines[-1]],lines[:2],lines[:-1]+[lines[-1].replace('4.456','9.999')]):
    try: analyze(bad,['direct'])
    except ValueError: pass
    else: raise AssertionError('incomplete evidence accepted')
print('PASS prefill trace totals, coverage, redaction and missing dispatch')
