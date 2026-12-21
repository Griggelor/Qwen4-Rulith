"""Read local server logs in order. Disclose only bounded counters and known decisions."""
import argparse, json, re
from pathlib import Path
KEY=re.compile(r'\b(Q4R_[A-Z0-9_]+)\s+(.*)')
PAIR=re.compile(r'\b([a-z0-9_]+)=([-a-z0-9_]+)\b')
SOURCES='target mtp dflash2 exact lexicon phrase skipgram counter consensus'.split()

def nums(data,allowed):
    return {k:int(data[k]) for k in allowed.split() if k in data and re.fullmatch(r'\d{1,17}',data[k])}

def known(d,k,allowed):
    return d.get(k) if d.get(k) in allowed.split() else 'unknown'

def parse(lines):
    out=[]
    current=None
    def new():
        x=dict(test55=False,test56=False,owner='unknown',requests=[],prefill=[],npu=dict(samples=0,exact=0,wait_us=0,recover=0))
        out.append(x)
        return x
    req=None
    streak=0
    for line in lines:
        hit=KEY.search(line)
        if not hit: continue
        key,tail=hit.groups()
        if key not in ('Q4R_SPEC56','Q4R_TEST56','Q4R_MEMORY56','Q4R_LOAD56','Q4R_MODE56',
                   'Q4R_DEFER56','Q4R_DUAL56','Q4R_DUAL_CYCLE','Q4R_DUAL_PREFIX','Q4R_SPEC55','Q4R_PROFILE55','Q4R_TEST55','Q4R_ENGINE55','Q4R_PREFILL55',
                   'Q4R_MEDIA55','Q4R_END55','Q4R_REPLAY55','Q4R_SERVER_WINDOW','Q4R_DECODE_PROGRESS',
                   'Q4R_NPU53_GRAPH','Q4R_NPU53_RECOVER','Q4R_ROUTE45','Q4R_ROUTE55'): continue
        fields=dict(PAIR.findall(tail))
        # A retry starts a new process. Discovery and the profile precede
        # the Test55 banner. Never carry the previous owner to the new start.
        if current is None or (key in ('Q4R_SPEC56','Q4R_TEST56','Q4R_SPEC55','Q4R_PROFILE55','Q4R_TEST55') and
                (current['test55'] or key=='Q4R_SPEC55' and 'candidate' in current and 'rejected' not in fields)):
            current=new()
            req=None
            streak=0
        if key=='Q4R_SPEC56':
            current['pair']=nums(fields,'candidate projector sampled')
        elif key=='Q4R_TEST56':
            current['test56']=True
        elif key=='Q4R_MEMORY56':
            current['budget']=nums(fields,'admit free_mib reserve_mib required_mib')
        elif key=='Q4R_LOAD56':
            current['load']=dict(mode=known(fields,'mode','dual mtp'))
            if 'fallback' in fields:
                current['load']['fallback']=known(fields,'fallback','budget driver metadata exception')
        elif key=='Q4R_DEFER56':
            current['defer']=nums(fields,'enabled')
        elif key=='Q4R_TEST55':
            current['test55']=True
        elif key=='Q4R_SPEC55':
            current['candidate']=known(fields,'selected','mtp dflash2 none')
            current['discovery']=nums(fields,'mtp_candidates dflash_candidates explicit_pair mtp approved_sidecar dual')
        elif key=='Q4R_PROFILE55':
            current['profile']=nums(fields,'eligible family projector route overrides')
        elif key=='Q4R_ENGINE55':
            current['owner']=known(fields,'owner','target lookup dual mtp dflash2 other')
            current['effective']=nums(fields,'projector slots batch ubatch n_min n_max')
        elif key=='Q4R_PREFILL55':
            current['prefill'].append(dict(model=known(fields,'model','muse nano flash flash_or_qwen'),
              **nums(fields,'eligible requested_batch requested_ubatch batch ubatch plan ctx rollback free_mib total_mib')))
        elif key=='Q4R_NPU53_GRAPH':
            n=current['npu']
            n['samples']+=1
            for k,v in nums(fields,'exact wait_us').items(): n[k]+=v
        elif key=='Q4R_NPU53_RECOVER':
            current['npu']['recover']+=1
        elif current['owner']!='unknown' and current.get('effective',{}).get('slots')==1:
            if key=='Q4R_MODE56' or (key=='Q4R_MEDIA55' and 'task' in fields and
                    (not req or 'switch' not in req or 'media' in req)): req=None
            if req is None and key=='Q4R_SERVER_WINDOW': continue
            if req is None:
                req=dict(terminal=0,max_three_row_windows=0,routes=[],ended=False)
                current['requests'].append(req)
                streak=0
            if key=='Q4R_MODE56':
                req['switch']=dict(mode=known(fields,'mode','dual mtp'),
                    **nums(fields,'changed projector image audio unknown sampled pressure'))
            elif key=='Q4R_DUAL_PREFIX':
                req['prefix']=nums(fields,'reused incoming mode')
            elif key=='Q4R_DUAL_CYCLE':
                row=nums(fields,'owner width proposed accepted emitted ctx us')
                if row.get('owner') in (0,1,2,3) and row.get('width',99)<=7 and len(req.get('examples',[]))<48:
                    req.setdefault('examples',[]).append(row)
            elif key=='Q4R_DUAL56':
                req['catchup']=nums(fields,'cumulative_rows flushed pending peak flushes flush_us resident')
            elif key=='Q4R_MEDIA55':
                if 'late_media' in fields: req['late_media']=True
                else:
                    req['media']=dict(mode=known(fields,'mode','target target_media legacy_media standard text_routing dual_text'),
                        **nums(fields,'auto projector image audio reused_mask text realtime sampler fixed'))
            elif key=='Q4R_REPLAY55' and fields.get('phase')=='terminal':
                req['terminal']+=1
            elif key=='Q4R_ROUTE55':
                req['search']=nums(fields,'active opportunities search_us')
            elif key=='Q4R_ROUTE45':
                row=nums(fields,'source requested rounds offered kept emitted us')
                source=row.pop('source',99)
                if source<len(SOURCES) and row.get('us',0)>0:
                    row['name']=SOURCES[source]
                    row['verified_tps']=round(row.get('emitted',0)*1000000/row['us'],3)
                    req['routes'].append(row)
            elif key=='Q4R_SERVER_WINDOW':
                # A window pattern alone cannot prove a hang. Only look at
                # complete windows and reset on a new progress observation.
                row=nums(fields,'passes rows draft_us')
                streak=streak+1 if row.get('passes',0)>0 and row.get('rows')==3*row['passes'] and row.get('draft_us')==0 else 0
                req['max_three_row_windows']=max(streak,req['max_three_row_windows'])
            elif key=='Q4R_DECODE_PROGRESS':
                req['progress']=nums(fields,'ctx cached pp gen drafted accepted verifies restores')
                streak=0
            elif key=='Q4R_END55':
                row=nums(fields,'gen drafted accepted verifies restores replay sent_bytes stop stream_events stream_through cancelled')
                if row.get('gen') and 'accepted' in row:
                    row['accepted_per_generated']=round(row['accepted']/row['gen'],5)
                if row.get('drafted') and 'accepted' in row:
                    row['acceptance']=round(row['accepted']/row['drafted'],5)
                req.update(end=row,ended=True)
                req=None
    return out

def test():
    runs=parse("""secret file=/private/person.gguf
Q4R_SPEC55 automatic=1 selected=mtp
Q4R_PROFILE55 eligible=1 family=2 projector=1 route=1
Q4R_TEST55 build=private
Q4R_ENGINE55 owner=mtp projector=1 slots=1
Q4R_MEDIA55 task=1 mode=text_routing image=0
Q4R_ROUTE45 source=1 requested=2 rounds=5 offered=10 kept=7 emitted=12 us=400000
Q4R_END55 gen=40 drafted=10 accepted=7 sent_bytes=95 stop=1
Q4R_MEDIA55 task=2 mode=legacy_media image=1
Q4R_SERVER_WINDOW passes=2 rows=6 draft_us=0
Q4R_SERVER_WINDOW passes=4 rows=12 draft_us=0
Q4R_DECODE_PROGRESS gen=50
Q4R_SERVER_WINDOW passes=4 rows=12 draft_us=0
Q4R_NPU53_GRAPH wait_us=122 exact=1
Q4R_SPEC55 selected=secret
Q4R_PROFILE55 route=1
Q4R_TEST55 build=other
Q4R_ENGINE55 owner=lookup slots=1
Q4R_MEDIA55 task=1 mode=target_media image=1
Q4R_REPLAY55 phase=terminal rows=2 bonus=0
Q4R_END55 gen=1 drafted=0 accepted=0
""".splitlines())
    assert len(runs)==2 and runs[0]['owner']=='mtp' and runs[1]['owner']=='lookup'
    a,b=runs[0]['requests']
    assert a['end']['acceptance']==.7 and a['end']['accepted_per_generated']==.175
    assert a['routes'][0]['verified_tps']==30 and b['max_three_row_windows']==2 and not b['ended']
    assert runs[0]['npu']['wait_us']==122 and runs[1]['requests'][0]['terminal']==1
    assert 'secret' not in json.dumps(runs) and 'private' not in json.dumps(runs)
    assert 'acceptance' not in runs[1]['requests'][0]['end']
    dual=parse("""Q4R_SPEC56 candidate=1 sampled=1 projector=1 file=secret
Q4R_SPEC55 automatic=1 selected=mtp
Q4R_PROFILE55 route=1
Q4R_TEST56 build=secret
Q4R_TEST55 build=secret
Q4R_MEMORY56 admit=1 free_mib=20480
Q4R_DEFER56 enabled=1
Q4R_LOAD56 mode=dual
Q4R_ENGINE55 owner=dual projector=1 slots=1
Q4R_MODE56 mode=dual changed=0 sampled=1
Q4R_DUAL_PREFIX reused=300
Q4R_MEDIA55 task=1 mode=dual_text image=0
Q4R_DUAL_CYCLE owner=2 width=3 proposed=3 accepted=1 emitted=2 secret=secret
Q4R_DUAL56 cumulative_rows=67 peak=32 pending=3
Q4R_END55 gen=80 drafted=23 accepted=8
Q4R_MODE56 mode=mtp changed=1 image=1
Q4R_MEDIA55 task=2 mode=legacy_media image=1
Q4R_END55 gen=3
Q4R_MODE56 mode=dual changed=1 image=0
Q4R_MEDIA55 task=3 mode=dual_text image=0
Q4R_SPEC56 candidate=1
Q4R_TEST56 build=secret
Q4R_TEST55 build=secret
Q4R_LOAD56 mode=mtp fallback=secret
""".splitlines())
    assert len(dual)==2 and dual[0]['test56'] and dual[1]['load']['fallback']=='unknown'
    a,b,c=dual[0]['requests']
    assert [r['switch']['mode'] for r in (a,b,c)]==['dual','mtp','dual']
    assert a['examples'][0]['owner']==2 and a['catchup']['peak']==32 and a['prefix']['reused']==300
    assert b['switch']['image']==1 and c['media']['mode']=='dual_text'
    assert 'secret' not in json.dumps(dual)
    print('PASS Test56 dual examples, cumulative catch-up, media handoff and fallback')
    print('PASS two starts, no inherited owner, prefix, no-progress windows, counts and redaction')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('logs',nargs='*',type=Path)
    p.add_argument('--test',action='store_true')
    o=p.parse_args()
    if o.test:
        if not __debug__: raise RuntimeError('assertions required')
        test()
    for i,path in enumerate(o.logs):
        with path.open(encoding='utf-8-sig',errors='replace') as f:
            print(json.dumps(dict(input_index=i,starts=parse(f)),indent=2))
