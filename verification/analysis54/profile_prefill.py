"""Aggregate complete ordered STRIX_NODE_TIMING_LIST graphs. Never emit raw trace text."""
import argparse, collections, json, math, re, statistics
from pathlib import Path
HEADER=re.compile(r'NODE_TIMING: graph of (\d+) nodes, (\d+) dispatches, (\d+(?:\.\d+)?) ms')
ROW=re.compile(r'\bLIST\s+(\d+)\s+n(\d+)\s+(\d+(?:\.\d+)?) ms\s+(\w+)\s+(.*?)\s*\[([0-9,]+)\]\s+([a-zA-Z0-9_]+)\s+src0\s+(.*?)\s*\[([0-9,]+)\]\s+(\S+)')
MARKERS={'direct':'Q4R_NANO_PREFILL54 dispatch ','prune':'Q4R_NANO_PRUNE54 dispatch ',
         'pair':'Q4R_NANO_PAIR54 enqueue=1 ','gdp':'Q4R_NANO54_GDP launch '}
def bucket(op,name,source):
    text=(name+' '+source).lower()
    if op=='LIGHTNING_INDEXER' or 'nano.index54' in text: return 'index'
    if op in ('TOP_K','ARGSORT') or 'indexer_top' in text: return 'selection'
    if op=='FLASH_ATTN_EXT': return 'attention'
    if op=='GET_ROWS': return 'gather'
    if op in ('CPY','DUP','CONT','CONCAT','SET_ROWS'): return 'copies'
    if op=='MUL_MAT_ID' or 'ffn_up_exps' in text or 'ffn_down_exps' in text: return 'expert_dispatch_group'
    if 'gate_inp' in text or 'moe_logits' in text or 'moe_probs' in text: return 'router'
    if 'gdp' in text or op in ('GATED_DELTA_NET','SSM_CONV'): return 'gdp'
    if 'shexp' in text or 'shared_up' in text: return 'shared'
    if op in ('MUL_MAT','MUL_MAT_HAD'): return 'other_matmul'
    return 'other'
def analyze(lines,required=()):
    markers=collections.Counter()
    graphs=[]
    current=None
    def finish():
        if not current or not current['seen']: return
        if current['seen']!=current['expected']: raise ValueError('truncated dispatch list')
        total=current['gpu_ms']
        buckets=current['by_phase_ms']
        if total<=0 or abs(sum(buckets.values())-total)>0.006+current['seen']*0.00051:
            raise ValueError('event times do not reconcile')
        current['by_phase_ms']={k:round(v,3) for k,v in sorted(buckets.items())}
        graphs.append(current)
    for line in lines:
        for k,m in MARKERS.items():
            if m in line: markers[k]+=1
        h=HEADER.search(line)
        if h:
            finish()
            current=dict(expected=int(h[2]),gpu_ms=float(h[3]),seen=0,by_phase_ms=collections.Counter(),output_bytes=collections.Counter())
            continue
        row=ROW.search(line)
        if not row: continue
        if current is None or int(row[1])!=current['seen']: raise ValueError('missing or duplicated dispatch')
        dims=[int(x) for x in row[6].split(',')]
        if len(dims)!=4 or not all(0<x<=2**31 for x in dims): raise ValueError('invalid shape')
        phase=bucket(row[4],row[5],row[8])
        current['seen']+=1
        current['by_phase_ms'][phase]+=float(row[3])
        if row[7] in ('f32','i32','f16','bf16'):
            current['output_bytes'][phase]+=math.prod(dims)*(4 if row[7] in ('f32','i32') else 2)
    finish()
    if not graphs: raise ValueError('no complete graph with a dispatch list')
    if set(required)-markers.keys(): raise ValueError('required candidate dispatch absent')
    return dict(graphs=graphs,dispatch_markers=dict(markers),median_listed_gpu_ms=statistics.median(g['gpu_ms'] for g in graphs))
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('trace',type=Path)
    cli.add_argument('--require',choices=list(MARKERS),nargs='*',default=[])
    args=cli.parse_args()
    with args.trace.open(encoding='utf-8-sig',errors='replace') as f: print(json.dumps(analyze(f,args.require),indent=2))
