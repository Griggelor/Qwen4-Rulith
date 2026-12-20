"""Numeric-only Test43 report for one single-slot text server process."""
from pathlib import Path
import json
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'analysis42'))
import evidence42 as parent

TAG = re.compile(r'\bQ4R_(HOST43|CACHE43|MEMORY43(?:_HOST|_SERVER)?|PREFILL43|PAUSE43|COPY43|COPY42|TOTAL36|REQUEST|AUTO35)\b')
HOST = 'schema valid available working private faults read written ckpt_bytes ckpts'
DELTA = {'available':1,'working':2,'private':2,'faults':2,'read':4,'written':4,'ckpt_bytes':0,'ckpts':0}


def check(condition):
    if not condition:
        raise ValueError('inconsistent Test43 markers')


def parse(raw, keys, signed=()):
    check(set(raw)==set(keys.split()))
    check(all(re.fullmatch(r'[0-9]{1,20}', v) or (k in signed and v=='-1')
              for k,v in raw.items()))
    numbers = {k:int(v) for k,v in raw.items()}
    check(numbers.get('schema',1)==1 and max(numbers.values()) < 2**64)
    return numbers


def difference(start,end):
    valid = start['valid'] & end['valid']
    delta = {k:end[k]-start[k] for k,bit in DELTA.items() if not bit or bit & valid}
    check(all(delta.get(k,0)>=0 for k in ('read','written','faults')))
    return delta


def analyze(lines):
    lines = list(lines)
    hip = parent.hip.Host()
    replies = []
    memory = []
    ready = cache = None
    reserve = []
    phases = []
    snapshots = []
    copy = limit = None
    requested = initialized = None
    after_total = fenced = False
    for line in lines:
        hip.observe(line)
        m = TAG.search(line)
        if not m:
            continue
        tag,tail=m[1],line[m.end():]
        pairs=parent.PAIR.findall(tail)
        raw=dict(pairs)
        if tag=='AUTO35':
            if raw.get('stage')=='admission':
                requested,initialized=int(raw['requested']),int(raw['initialized'])
            continue
        check(len(raw)==len(pairs))
        if tag=='HOST43':
            phase=raw.pop('phase')
            check(phase in ('ready','prompt','checkpoint','first','end'))
            h=parse(raw,HOST)
            check(h['valid']<=7)
            if phase=='ready':
                check(ready is None and not snapshots and not replies)
                ready=h
            else:
                snapshots.append(dict(phase=phase,**h))
        elif tag=='CACHE43':
            check(cache is None and not snapshots and not replies)
            cache=parse(raw,'schema active requested effective explicit ckpt_auto',('requested','effective'))
            check(max(cache[k] for k in ('active','explicit','ckpt_auto'))<=1)
            check(cache['ckpt_auto']<=cache['active'])
            value=cache['requested']
            if cache['active'] and not cache['explicit']:
                value=min(value,2048)
            check(cache['effective']==value)
        elif tag=='MEMORY43':
            model=raw.pop('model')
            check(model in ('muse','nano'))
            d=parse(raw,'active limit requested_batch requested_ubatch batch ubatch ctx')
            check(d['active']<=1 and 0<d['ubatch']<=d['batch']<=d['requested_batch'])
            check(d['ubatch']<=d['requested_ubatch'] and (not d['active'] or d['batch']<=d['limit']))
            memory.append(dict(model=model,**d))
        elif tag=='MEMORY43_HOST':
            d=parse(raw,'batch outputs layer_bytes nextn_bytes requested_bytes allocated_bytes')
            check(d['allocated_bytes']>=d['requested_bytes']>=d['layer_bytes']+d['nextn_bytes'])
            memory.append(d)
        elif tag=='MEMORY43_SERVER':
            memory.append(parse(raw,'batch ubatch draft_ubatch'))
        elif tag=='PREFILL43':
            phase,mode=raw.pop('phase'),raw.pop('mode')
            check(mode in ('fenced_host','submit_host'))
            fenced |= mode=='fenced_host'
            keys={'target_graph':'rows us status','feature_transfer':'rows taps bytes us',
                  'drafter_loop':'rows loop_us gather_us'}
            d=parse(raw,keys[phase])
            check(d['rows']>=128 and d.get('status',0)==0 and d.get('taps',5)==5)
            check(d.get('loop_us',0)>=d.get('gather_us',0))
            phases.append(dict(phase=phase,mode=mode,**d))
        elif tag=='COPY43':
            stage=raw.pop('stage')
            if stage=='reserve':
                reserve.append(parse(raw,'model outputs rollback'))
            else:
                check(stage=='limit')
                d=parse(raw,'max configured initialized runtime table outputs cap')
                check(0 < d['cap'] <= d['max'] <= 7 and d['outputs']>d['cap'])
                check(min(d[k] for k in ('configured','initialized','runtime','table'))>0)
                check(limit is None or limit['cap']<d['cap'])
                limit=d
        elif tag=='PAUSE43':
            check(replies and 'pause' not in replies[-1] and not snapshots)
            p=parse(raw,'schema offered first pauses skipped probes copies remaining')
            check(p['first']<=p['offered'] and p['probes']<=p['pauses']<=p['offered']//8)
            check(p['skipped']+p['remaining']==16*p['pauses'] and p['remaining']<=16)
            replies[-1]['pause']=p
        elif tag=='TOTAL36':
            check(not after_total)
            after_total=True
        elif tag=='COPY42':
            check(after_total and copy is None)
            copy=parent.parse_copy(tail)
        elif tag=='REQUEST':
            if limit:
                check(copy and copy['cap']==limit['cap'])
                if requested is not None:
                    check(requested==limit['configured'] and initialized==limit['initialized'])
            elif copy and requested is not None:
                check(copy['cap']<=min(requested,initialized))
            obs=dict(copy=copy,limit=limit,prefill=phases,snapshots=snapshots)
            if snapshots or ready:
                check([x['phase'] for x in snapshots if x['phase']!='checkpoint']==['prompt','first','end'])
                check(snapshots[0]['phase']=='prompt' and snapshots[-1]['phase']=='end')
                first=next(x for x in snapshots if x['phase']=='first')
                obs['prefill_delta']=difference(snapshots[0],first)
                obs['reply_delta']=difference(first,snapshots[-1])
            replies.append(obs)
            phases,snapshots=[],[]
            after_total=False
            copy=limit=None
    check(replies and not (snapshots or copy or phases or limit or after_total))
    report=parent.base.analyze(lines,copy_requests=[bool(q['copy']) for q in replies])
    check(not report['exclude_timing41'] and len(replies)==len(report['requests']))
    for q,r in zip(replies,report['requests']):
        parent.validate(q['copy'],r)
        check(r['accounting'] in ('balanced','missing','replay'))
        q.update({k:r[k] for k in ('pp','cached','gen','pp_ms','gen_ms','decode_tps','accounting')})
        q['target_rounds']=sum(b['rounds'] for b in r['rounds'] if b['source']=='target')
        q['exact_kept']=sum(b['kept'] for b in r['rounds'] if b['source']=='lookup')
        model=[b for b in r['rounds'] if b['source'] in ('mtp','dflash2')]
        q['model_rounds']=sum(b['rounds'] for b in model)
        q['model_first']=sum(b['hit'][0] for b in model)
        q['model_kept']=sum(b['kept'] for b in model)
        q['model_offered']=sum(b['offered'] for b in model)
        if q.get('pause') and r['accounting']=='balanced':
            check(q['pause']['skipped']<=q['target_rounds'])
            check(q['pause']['offered']<=q['model_rounds'] and q['pause']['first']<=q['model_first'])
    return dict(exclude_timing=bool(fenced or hip.diagnostic or
                                   any(q['accounting']=='replay' for q in replies)),
                memory=memory,cache=cache,ready=ready,reserve=reserve,requests=replies)


if __name__=='__main__':
    try:
        print(json.dumps(analyze(sys.stdin),indent=2))
    except (ValueError, KeyError, TypeError, IndexError):
        sys.exit('Incomplete or inconsistent log. No timing result.')
