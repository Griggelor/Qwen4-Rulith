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
        x=dict(test55=False,test56=False,test57=False,test58=False,regex_stack_lines=0,mask_samples=0,muse=[],owner='unknown',requests=[],prefill=[],npu=dict(samples=0,exact=0,wait_us=0,recover=0))
        out.append(x)
        return x
    req=None
    streak=0
    for line in lines:
        if current is not None and 'regex_error(error_stack)' in line:
            current['regex_stack_lines']+=1
        hit=KEY.search(line)
        if not hit: continue
        key,tail=hit.groups()
        if key not in ('Q4R_TEST58','Q4R_GUARD58','Q4R_REPEAT58','Q4R_MUSE58','Q4R_POOL58','Q4R_MEMORY58','Q4R_WIDTH58',
                   'Q4R_GATE32','Q4R_PROGRESS36','Q4R_PAUSE43','Q4R_TEST57','Q4R_VISION57','Q4R_IMAGE57','Q4R_MUSE57','Q4R_NANO_MASK49','Q4R_REQUEST','Q4R_SPEC56','Q4R_TEST56','Q4R_MEMORY56','Q4R_LOAD56','Q4R_MODE56',
                   'Q4R_DEFER56','Q4R_DUAL56','Q4R_DUAL_CYCLE','Q4R_DUAL_PREFIX','Q4R_SPEC55','Q4R_PROFILE55','Q4R_TEST55','Q4R_ENGINE55','Q4R_PREFILL55',
                   'Q4R_MEDIA55','Q4R_END55','Q4R_REPLAY55','Q4R_SERVER_WINDOW','Q4R_DECODE_PROGRESS',
                   'Q4R_NPU53_GRAPH','Q4R_NPU53_RECOVER','Q4R_ROUTE45','Q4R_ROUTE55'): continue
        fields=dict(PAIR.findall(tail))
        # A retry starts a new process. Discovery and the profile precede
        # the Test55 banner. Never carry the previous owner to the new start.
        if current is None or (key in ('Q4R_TEST58','Q4R_TEST57','Q4R_SPEC56','Q4R_TEST56','Q4R_SPEC55','Q4R_PROFILE55','Q4R_TEST55') and
                (current['test55'] or key=='Q4R_SPEC55' and 'candidate' in current and 'rejected' not in fields)):
            current=new()
            req=None
            streak=0
        if key=='Q4R_TEST58':
            current['test58']=True
            current['enabled58']=fields.get('enabled')=='1'
        elif key=='Q4R_MEMORY58':
            current['budget58']=nums(fields,'admit bounded local mtp small full_off host_mib device_mib host_reserve device_reserve context_mib required_mib')
        elif key=='Q4R_POOL58':
            phase=known(fields,'phase','pair end')
            if phase!='unknown':
                current[phase+'_pool']=nums(fields,'host_mib device_mib min_host_mib min_device_mib')
        elif key=='Q4R_TEST57':
            current['test57']=True
            current['switches']=nums(fields,'adaptive vision')
        elif key=='Q4R_NANO_MASK49':
            current['mask_samples']+=1
            if 'graph' in fields: current['last_mask']=nums(fields,'graph rows ops')
        elif key=='Q4R_MUSE57':
            m=re.search(r'\brows_key=(1|2-127|128-511|512\+)(?=\s|$)',tail)
            if m:
                # The engine reports cumulative values during generation and
                # at shutdown. Retain the newest value for each size class.
                current['muse']=[r for r in current['muse'] if r['rows_key']!=m[1]]
                current['muse'].append(dict(rows_key=m[1],**nums(fields,
                    'calls rows chunks fenced target_wait_us fetch_us gather_us setup_us submit_us draft_wait_us')))
        elif key=='Q4R_SPEC56':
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
            if key=='Q4R_MODE56' or (key in ('Q4R_VISION57','Q4R_MEDIA55') and 'task' in fields and
                    (not req or ('switch' not in req and 'vision' not in req and 'width58' not in req and 'gate32' not in req) or 'media' in req)): req=None
            if req is None and key=='Q4R_SERVER_WINDOW': continue
            if req is None:
                req=dict(terminal=0,max_three_row_windows=0,routes=[],ended=False)
                current['requests'].append(req)
                streak=0
            if key=='Q4R_GUARD58':
                req['guard58']=nums(fields,'armed shadow finish projector')
            elif key=='Q4R_GATE32':
                req['gate32']=nums(fields,'rate fit lookup shadow fixed pure')
            elif key=='Q4R_PROGRESS36':
                req['kept36']=nums(fields,'rounds mtp_kept lookup_kept')
            elif key=='Q4R_PAUSE43':
                req['pause43']=nums(fields,'offered first pauses skipped probes copies remaining')
            elif key=='Q4R_REPEAT58':
                row=dict(action=known(fields,'action','observe limit shadow end_reasoning'),
                         **nums(fields,'gen period copies thinking source paused'))
                req['repeat_count']=req.get('repeat_count',0)+1
                if len(req.setdefault('repeat58',[]))<16:
                    req['repeat58'].append(row)
                req['last_repeat58']=row
            elif key=='Q4R_MUSE58':
                req['muse58']=nums(fields,'policy fixed pause')
            elif key=='Q4R_WIDTH58':
                req['width58']=nums(fields,'active fixed image')
                if fields.get('fixed')=='-1': req['width58']['fixed']=-1
            elif key=='Q4R_MODE56':
                req['switch']=dict(mode=known(fields,'mode','dual mtp'),
                    **nums(fields,'changed projector image audio unknown sampled pressure'))
            elif key=='Q4R_VISION57':
                req['vision']=nums(fields,'mask reused prefix pure_mtp route skip_copy parked')
            elif key=='Q4R_IMAGE57':
                phase=known(fields,'phase','encode decode')
                if phase=='unknown': continue
                total=req.setdefault(phase,dict(calls=0,errors=0,us=0,rows=0,chunks=0))
                row=nums(fields,'us rows chunks status pos_start pos_end')
                total['calls']+=1
                if row.get('status')!=0: total['errors']+=1
                for field in ('us','rows','chunks'): total[field]+=row.get(field,0)
                if phase=='decode' and row.get('status')==0 and 'pos_start' in row and 'pos_end' in row:
                    total['pos_advance']=total.get('pos_advance',0)+row['pos_end']-row['pos_start']
            elif key=='Q4R_REQUEST':
                row=nums(fields,'ctx cached pp gen drafted accepted verifies restores')
                for k,v in re.findall(r'\b(pp_ms|gen_ms)=(\d{1,12}(?:\.\d{1,6})?)(?=\s|$)',tail):
                    row[k]=float(v)
                for k,subtract in [('pp',0),('gen',1)]:
                    if row.get(k,0)>subtract and row.get(k+'_ms',0)>0:
                        row[k+'_tps']=round(1000*(row[k]-subtract)/row[k+'_ms'],3)
                req['timing']=row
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
                    req['media']=dict(mode=known(fields,'mode','target target_media legacy_media standard text_routing image_routing dual_text'),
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
                if 'timing' in req:
                    keys=('gen','drafted','accepted','verifies','restores')
                    if all(k in row and k in req['timing'] for k in keys):
                        req['counts_match']=all(row[k]==req['timing'][k] for k in keys)
                req.update(end=row,ended=True)
                req=None
    for run in out:
        for x in run['requests']:
            end=x.get('end',{})
            if end.get('cancelled'): x['outcome']='cancelled'
            elif x.get('last_repeat58',{}).get('action')=='limit': x['outcome']='repeat_limit'
            elif x.get('counts_match') is False: x['outcome']='counter_mismatch'
            elif x.get('counts_match') and end.get('stop'): x['outcome']='finished'
            else: x['outcome']='incomplete'
            if x['outcome']=='finished' and x['routes']:
                n=sum(r['rounds'] for r in x['routes'])
                if n:
                    x['rounds']=n
                    x['tokens_per_round']=round(sum(r['emitted'] for r in x['routes'])/n,4)
                    x['route_counts_match']=all(sum(r[f] for r in x['routes'])==end.get(k,-1)-offset for f,k,offset in
                        [('emitted','gen',1),('kept','accepted',0),('offered','drafted',0)])
    return out

def test():
    runs=parse('''Q4R_TEST58 enabled=1
Q4R_TEST57 adaptive=1 vision=1
Q4R_TEST55 build=secret
Q4R_MEMORY58 admit=1 host_mib=23676 bounded=1 device_mib=37001
Q4R_ENGINE55 owner=mtp slots=1
Q4R_GATE32 fixed=0 lookup=1
Q4R_GUARD58 projector=0 shadow=0
Q4R_REPEAT58 period=157 copies=3 thinking=1 paused=1 action=observe secret=hidden
Q4R_REPEAT58 period=157 copies=5 thinking=1 action=limit
Q4R_END55 gen=786 stop=3
Q4R_WIDTH58 active=1 fixed=-1 image=0
Q4R_MEDIA55 task=4 mode=text_routing
Q4R_MUSE57 rows_key=512+ calls=1
Q4R_MUSE57 rows_key=512+ calls=3
Q4R_REQUEST gen=5 drafted=2 accepted=2 verifies=2 restores=0
Q4R_ROUTE45 source=1 requested=1 rounds=2 offered=2 kept=2 emitted=4 us=33000
Q4R_POOL58 phase=end min_host_mib=10240
Q4R_END55 gen=5 drafted=2 accepted=2 verifies=2 restores=0 stop=1
Q4R_TEST58 enabled=0
Q4R_TEST55 build=secret
Q4R_ENGINE55 owner=mtp slots=1
Q4R_REPEAT58 action=private
Q4R_END55 gen=1 cancelled=1'''.splitlines())
    a,b=runs
    x,y=a['requests']
    assert a['budget58']['bounded']==1 and a['end_pool']['min_host_mib']==10240
    assert a['muse']==[{'rows_key':'512+','calls':3}]
    assert x['outcome']=='repeat_limit' and x['repeat_count']==2 and x['gate32']['lookup']==1
    assert y['tokens_per_round']==2 and y['route_counts_match'] and y['width58']['fixed']==-1
    assert not b['enabled58'] and b['requests'][0]['outcome']=='cancelled'
    assert all(t not in json.dumps(runs) for t in ('secret','private','hidden'))
    print('PASS Test58 reset, bounded events, repeat stop, pool accounting, width and cumulative Muse snapshots')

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
    case=parse("""Q4R_TEST57 build=secret adaptive=1 vision=1
Q4R_TEST56 build=secret
Q4R_TEST55 build=secret
Q4R_ENGINE55 owner=mtp slots=1
Q4R_VISION57 task=1 mask=1 route=1 prefix=6789 parked=1
Q4R_MEDIA55 task=1 mode=image_routing image=1
Q4R_IMAGE57 phase=encode chunks=1 us=8750 status=0
Q4R_IMAGE57 phase=decode rows=644 pos_start=100 pos_end=128 us=3456 status=0
Q4R_REQUEST pp=100 pp_ms=25.500 gen=11 gen_ms=250.125 drafted=20 accepted=8 verifies=6 restores=0
Q4R_END55 gen=11 drafted=20 accepted=8 verifies=6 restores=0
regex_error(error_stack) private
Q4R_MUSE57 rows_key=512+ calls=1 submit_us=128 private
Q4R_NANO_MASK49 rows=1 graph=512 ops=0
""".splitlines())
    assert len(case)==1 and case[0]['test57'] and case[0]['regex_stack_lines']==1
    assert case[0]['muse'][0]['rows_key']=='512+' and case[0]['last_mask']['graph']==512
    a,=case[0]['requests']
    assert a['counts_match'] and a['timing']['gen_tps']==39.98 and a['timing']['pp_ms']==25.5
    assert a['vision']['parked']==1 and a['media']['mode']=='image_routing'
    assert a['decode']['pos_advance']==28 and a['encode']['us']==8750
    assert 'secret' not in json.dumps(case) and 'private' not in json.dumps(case)
    print('PASS Test57 image totals and positions, timing decimals, Muse and Nano counters')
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
