"""Private, read-only Test63 PP versus one candidate, one cold request per server."""
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import analyze

HERE = Path(__file__).parent
PROFILE = {'Duo':'mtp','Index':'index63_dispatch_seen','Gather':'gather63_dispatch_seen'}
KEYS = ('model_and_all_shards_identity','projector_identity','template','effective_sampler_order_and_values',
        'power_profile','clock','kv_types','offload_and_residency','mtp_mode_and_source','seed_status',
        'media_count_and_geometry','task_class','input_identity','driver','context_capacity')
def require(test):
    if not test: raise ValueError('campaign mismatch')

def metrics(run, pin):
    report=run['report']
    require(report['build']==pin and report['model']=='Nano' and not report['diagnostic'] and not report['issues_seen'])
    obs=report['observed']
    require(obs['test63_enabled']==obs['test62_enabled']==obs['launcher_requested']==1)
    require(obs['batch']==obs['ubatch']==2048 and not obs.get('topk_dispatch_seen'))
    require(report['round63_accounting']=='NOT_OBSERVED')
    row,=report['requests']
    require(row['p6_case']=='cold_text' and row['gen']>=512 and row['clean_end'])
    require(row['pp']==131072 and row['cached']==row['image_chunks']==0)
    require(row['route_seen_by_end']['gather_dispatch_seen'] and row['route_seen_by_end']['mtp'])
    variant=report['variant']
    require(variant=='PP' or variant in PROFILE)
    require(obs['table']==obs['sampled_table']==obs['dense_seen']==1 and obs['qscale']==0)
    require(obs['table_opt_in']==obs['active']==int(variant=='Duo'))
    for profile,key in PROFILE.items():
        if profile=='Duo':
            if variant=='Duo':
                require(row['route_seen_by_end'][key])
                require(any(report['counts'].get('adaptive_width_'+str(w),0) for w in (1,2,3)))
        else:
            require(row['route_seen_by_end'][key]==(profile==variant))
    flags=run['checks']
    require(all(flags[k] is True for k in ('loaded','fresh_slot','no_resume','no_truncation','no_retry',
                    'no_spill','no_loop','parity_checked','task_correct','unchanged_except_profile')))
    custom=run['measurements']
    require(all(type(custom[k]) in (int,float) and math.isfinite(custom[k]) and custom[k]>0
                for k in ('ttft_ms','peak_bytes')))
    return dict(pp_tps=row['pp_tps'],tg_tps=row['tg_tps'],ttft_ms=custom['ttft_ms'],peak_bytes=custom['peak_bytes'])

def compare(runs,pin):
    require(len(runs)>=6 and len(runs)%2==0)
    meta=runs[0]['private']
    require(all(meta[k] not in ('',None,[]) for k in KEYS))
    require(meta['context_capacity']==262144 and meta['media_count_and_geometry']==0)
    require(all(r['private']==meta for r in runs))
    candidate=runs[1]['report']['variant']
    require(candidate in PROFILE)
    if candidate=='Duo': require(meta['seed_status']=='adaptive_default')
    rows=[]
    for i,run in enumerate(runs):
        label='PP' if i%2==0 else candidate
        require(run['report']['variant']==label)
        result=metrics(run,pin)
        if i%2==0: rows.append({'a':result})
        else: rows[-1]['b']=result
    summary=analyze.pairs(rows)
    summary.update(candidate=candidate, matching_inputs_and_alternation='MATCHED_BY_PRIVATE_RECORD',
           confirmation='external_checks_are_operator_attestations', paired=rows,
           more_pairs_if_overlap=any(summary['metrics'][k]['ranges_overlap'] for k in ('pp_tps','tg_tps')),
           same_run_threshold_counts={str(pp)+'_'+str(tg):sum(
                p['b']['pp_tps']>=pp and p['b']['tg_tps']>=tg for p in rows)
                for pp,tg in ((2000,50),(2000,70),(2500,100),(3000,130))})
    return summary

def load(config):
    pins,=json.loads((HERE.parents[1]/'analysis63/artifacts.json').read_bytes())
    pin=pins['commit']
    require(pins['version']==63 and re.fullmatch('[a-f0-9]{40}',pin))
    records=json.loads(config.read_bytes())
    seen=set()
    for rec in records:
        path=config.parent/rec['log']
        with path.open('rb') as f: identity=hashlib.file_digest(f,'sha256').digest()
        require(identity not in seen)
        seen.add(identity)
        with path.open(encoding='utf-8-sig',errors='replace') as f: rec['report']=analyze.summarize(f,pin)
    return compare(records,pin)

if __name__=='__main__':
    try:
        require(len(sys.argv)==2)
        print(json.dumps(load(Path(sys.argv[1])),indent=2,allow_nan=False))
    except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError):
        sys.exit('BLOCKED: incomplete, duplicate, inconsistent or ineligible private controls')
