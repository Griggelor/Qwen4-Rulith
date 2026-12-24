"""One private Test68 process. Never emit raw log lines, request IDs, tokens, paths or ticks.

All rates use the request totals from END68. BLOCK68 samples overlap the
request and must never be added to them. Capture markers are not GPU timings.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test67/radeon'))
import field_gpu as gpu
from timeline68 import Timeline

MARK=re.compile(r'(?<![=\w])Q4R_(TEST68|GATE68|ROUND68|MEMORY63|WIDTH66|LIMIT64|END68|END55|ADMIT66|DICT66|DICT68|MIX67|PERF66|INPUT64|CANCEL64|ERROR64|IMAGE64|PP68|BLOCK68|TILE68)\b(.*)')
DIRECT='rows prompt text cuts probes matches short long collisions skipped verified offered kept repairs seed_us search_us'
MIX=('probes1 probes2 hits1 hits2 mixed prefix prefix_kept reached tail kept declines shortened '
     'direct_declines confirmed rejects collisions evicted recycled rejected_offers layout_probes layout_hits repeats cycles')
END='prompt gen draft accepted pp_us tg_us restores cached'
GUARD='batches rows outputs guard_us nextn_us hidden_us logits_us other_us dense saved_getters no_output'
PHASE=('blocked','baseline','explore','apply','reject')
require=gpu.require


def fraction(a,b):
    return round(a/b,5) if b else None


def copy_detail(a,d,m,extra):
    """Keep unknown values distinct from measured zero. Never infer why a token was rejected."""
    if not a:
        state='admission_unknown'
    elif not a['dict']:
        state='fixed_seed' if a['seeded'] else 'sampling_off' if not a['sampled'] else 'other_veto'
    elif a['shadow']:
        state='shadow'
    elif not d:
        state='missing_summary'
    elif d['kept'] or m.get('kept'):
        state='accepted'
    elif d['offered'] or m.get('mixed'):
        state='no_copy_accepted'
    elif d['matches'] or m.get('hits1') or m.get('hits2'):
        state='matched_no_offer'
    else:
        state='no_match' if d['probes'] or m.get('probes1') or m.get('probes2') else 'no_search'
    return dict(state=state,admission=a,direct=d,mixed=m,consensus_subset=extra)


def rates(rows):
    if not rows:
        return None
    c=Counter()
    for row in rows:
        c.update(row)
    rounds=c['verifies'] if all('verifies' in row for row in rows) else None
    return dict(verification_rounds=rounds,
                steps_per_verification=fraction(c['gen']-len(rows),rounds),
                ms_per_verification=fraction(c['tg_us'],rounds*1000 if rounds else None),
                requests=len(rows),processed=c['prompt'],cached=c['cached'],generated=c['gen'],
                decode_steps=c['gen']-len(rows),pp_us=c['pp_us'],tg_us=c['tg_us'],
                pp_tps=fraction(c['prompt']*10**6,c['pp_us']) if c['prompt'] else None,
                tg_tps=fraction((c['gen']-len(rows))*10**6,c['tg_us']),
                draft=c['draft'],accepted=c['accepted'],acceptance=fraction(c['accepted'],c['draft']))


def summarize(lines):
    invalid,issues,excluded=Counter(),Counter(),Counter()
    timeline=Timeline()
    eligible=set()
    rounds=defaultdict(Counter)
    per_request=[]
    gates=[]
    memory=defaultdict(list)
    widths=Counter()
    config={}
    tiles=Counter()
    requests=defaultdict(dict)

    def visit(tag,body,line):
        items=re.findall(r'\b(\w+)=(\S+)',body)
        d=dict(items)
        require(len(items)==len(d))

        def n(k,hi=2**63-1):
            require(gpu.NUM.fullmatch(d[k]) and int(d[k])<=hi)
            return int(d[k])

        def nums(keys,hi=2**63-1):
            return {k:n(k,hi) for k in keys.split()}

        if tag=='TEST68':
            require(not config and d['profile'] in gpu.PROFILES)
            config.update(profile=d['profile'],**nums('requested pp hip dict',1))
            if not config['requested']:
                issues['settings_overridden']+=1
            return
        if tag=='MEMORY63':
            phase=n('phase',6)
            values={}
            for name in ('host_free_mib','commit_free_mib','hip_free_mib','local_budget_mib','local_used_mib'):
                if d[name]!='-1':
                    values[name]=n(name)
            if 'local_budget_mib' in values and 'local_used_mib' in values:
                values['headroom_mib']=values['local_budget_mib']-values['local_used_mib']
            memory[phase].append(values)
            return
        if tag=='WIDTH66':
            if 'req' in d:
                widths.update(requests=1,eligible=n('eligible',1),seeded=n('seeded',1),sampled=n('sampled',1))
            else:
                widths.update(loads=1,automatic=n('auto',1),admitted=n('admitted',1))
            return
        if tag=='GATE68':
            row=nums('split head pure mtp_only owner dual draft synth single offload bounds overrides table copy',1)
            gates.append(row)
            if not row['split']:
                issues['split_dictionary_blocked']+=1
                for field,value in row.items():
                    if field!='split' and value==int(field in ('dual','synth')):
                        issues['gate_'+field]+=1
            return
        if tag=='TILE68':
            path,state,why=d['path'],d['state'],d['reason']
            require(path in ('p1','p2') and state in ('enqueue','bypass'))
            require(why in ('swizzle','scan','shape','config','override','layout'))
            rows,check=n('rows'),n('check',1)
            require(rows>0)
            group,storage=n('group'),n('storage')
            if state=='enqueue':
                if path=='p1':
                    require(why=='swizzle' and group==4 and rows in (512,1024,2048))
                else:
                    require(why=='scan' and storage>0 and 17<=rows<=2048)
            tiles[path,state,why,rows,check,group,storage]+=1
            return
        task=gpu.TASK.search(line)
        if tag=='END55':
            if not task:
                issues['unbound_end55']+=1
                return
            req=int(task[1])
        else:
            req=n('req')
            if task:
                require(req==int(task[1]))
        r=requests[req]
        if tag=='LIMIT64':
            v=nums('entries text media task_tokens capacity ubatch')
            require(n('entries')==n('text')+n('media'))
            if v['ubatch']!=2048: issues['different_ubatch']+=1
            r[tag]=v
            return
        if tag=='ROUND68':
            key=d['route'],n('width',5)
            require(key[0] in ('mtp','short','long','mixed','consensus') and key[1]>0)
            rows=r.setdefault('ROUND68',{})
            require(key not in rows)
            bucket=nums('rounds kept zero full us')
            partial=n('rounds')-n('zero')-n('full')
            other=n('kept')-key[1]*n('full')
            require(n('rounds') and n('us') and partial>=0 and partial<=other<=partial*(key[1]-1))
            rows[key]=bucket
            return
        if tag=='INPUT64':
            v=nums('tool_results files tokenize_us')
        elif tag=='CANCEL64':
            v=nums('active',1)
        elif tag=='ERROR64':
            v=nums('context',1)
            invalid['context_limit' if v['context'] else 'server_error']+=1
        elif tag=='PERF66':
            require(d['phase'] in ('pp','tg'))
            tag+='_'+d['phase']
            v=nums(GUARD)
            require(v['outputs']<=v['rows'] and v['guard_us']==sum(v[k] for k in
                    ('nextn_us','hidden_us','logits_us','other_us')))
        elif tag=='IMAGE64':
            if d['event']=='reenter':
                r.setdefault(tag,Counter()).update(reentries=1)
                return
            require(d['event']=='batch')
            r.setdefault(tag,Counter()).update(batches=1,gpu=n('gpu',1),rescued=n('rescued',1),
                                             failed=1-n('ok',1),chunks=n('chunks'),total_us=n('total_us'))
            return
        elif tag=='ADMIT66':
            v=dict(media=n('media',7),**nums('dict shadow sampled seeded',1))
        elif tag=='DICT66':
            v=nums(DIRECT)
            require(n('prompt')<=min(n('rows'),n('text')) and n('matches')<=n('probes') and
                    n('short')+n('long')<=n('matches') and n('kept')<=n('offered'))
            v['shadow']=n('shadow',1)
            require(not v['shadow'] or n('offered')==0)
            if n('repairs'):
                invalid['dict_repairs']+=1
        elif tag=='DICT68':
            v=nums('probes agree verified offered kept misses ambiguous collisions')
            v.update(nums('active stopped',1))
            require(n('verified')<=n('offered')<=2*n('verified') and
                    n('verified')-n('misses')<=n('kept')<=min(n('offered'),2*(n('verified')-n('misses'))) and
                    (not n('stopped') or n('misses')>=2) and
                    n('misses')<=n('verified')<=n('agree')<=n('probes'))
        elif tag=='MIX67':
            v=nums(MIX)
            v.update(nums('enabled shadow adaptive recycle rejected',1))
            require(n('hits1')<=n('probes1') and n('hits2')<=n('probes2') and
                    n('mixed')+n('declines')<=n('hits1')+n('hits2') and
                    n('reached')<=n('mixed')<=min(n('prefix'),n('tail')) and
                    n('prefix')+n('tail')<=3*n('mixed') and n('prefix_kept')<=n('prefix') and
                    n('kept')<=min(n('tail'),2*n('reached')) and not (v['shadow'] and n('mixed')))
        elif tag=='END68':
            v=nums(END)
            v.update(nums('media replay cancelled truncated',1))
            require(v['accepted']<=v['draft'])
        elif tag=='END55':
            v=nums('gen drafted accepted restores replay cancelled')
            if 'verifies' in d:
                r['verifies']=n('verifies')
        elif tag=='PP68':
            v=nums('start remain base_n trial_n base_us trial_us plan actual_limit')
            v.update(mode=n('mode',2),phase=n('phase',4),safe=n('safe',1))
            v['reason']=n('reason',3)
            require(2048<n('remain')<4096 and n('remain')-2048<=n('actual_limit')<=2048)
            expected=n('remain')-(1024 if n('remain')<3072 else 2048) if n('phase') in (2,3) else 2048
            require(n('plan')==expected and (n('reason')==2 or n('actual_limit')==expected))
            require(not n('phase') or (n('mode')==1 and n('safe') and not n('reason')))
            if v['phase']==3:
                require(min(n('base_n'),n('trial_n'))>=3 and 0<n('trial_us')*100<=95*n('base_us'))
            r.setdefault(tag,[]).append(v)
            return
        elif tag=='BLOCK68':
            v=nums('first last rows us')
            v.update(nums('final sync',1),pair=n('pair',2))
            require(n('rows')>0 and n('last')+1==n('first')+n('rows') and
                    (not n('pair') or n('sync')))
            r.setdefault(tag,[]).append(v)
            return
        require(tag not in r)
        r[tag]=v

    def stream():
        for raw in lines:
            line=gpu.ANSI.sub('',raw)
            if 'Q4R_TARGET63R3 invalid' in line or ('Q4R_HIDDEN63R3 ' in line and
                    ('ok=0' in line or 'invalid_layout=1' in line)):
                invalid['numeric_guard']+=1
            timeline.feed(line)
            match=MARK.search(line)
            if match:
                try:
                    visit(*match.groups(),line)
                except (KeyError,ValueError,OverflowError):
                    invalid['invalid_'+match[1]]+=1
            # The legacy timer uses rounded log values. Use END68 instead.
            if not match and not gpu.TIME.search(line):
                yield line

    graphics=gpu.summarize(stream())
    invalid.update(graphics.pop('invalid'))
    graphics.pop('server_timings')
    graphics.pop('excluded')
    if not config:
        issues['missing_start']+=1
    elif graphics['profile'] not in (config['profile'],'Unmarked'):
        invalid['profile_conflict']+=1
    if graphics['profile']=='Unmarked':
        issues['unconfirmed_launcher']+=1

    for (path,state,why,rows,check,group,storage),count in sorted(tiles.items()):
        if state!='enqueue':
            continue
        evidence=graphics['paths'][path.upper()]
        if rows not in evidence['start_shapes']:
            issues[path+'_missing_dispatch']+=1
        if check and rows not in evidence['equal_shapes']:
            issues[path+'_missing_check']+=1
    direct,mixed,admit,images=Counter(),Counter(),Counter(),Counter()
    outcomes=Counter()
    plans,pairs,consensus,inputs=Counter(),Counter(),Counter(),Counter()
    decisions=[]
    blocks=defaultdict(Counter)
    guard=defaultdict(Counter)
    groups=defaultdict(list)
    completed=[]
    interrupted=[]
    for req,r in requests.items():
        end=r.get('END68')
        if not end:
            issues['missing_end68']+=1
            continue
        close=r.get('END55')
        if not close:
            issues['missing_end55']+=1
        elif close!=dict(gen=end['gen'],drafted=end['draft'],accepted=end['accepted'],
                         restores=end['restores'],replay=end['replay'],cancelled=end['cancelled']):
            invalid['end_conflict']+=1
        if 'verifies' in r:
            end['verifies']=r['verifies']
        image=r.get('IMAGE64',Counter())
        images.update(image)
        if image['failed']:
            invalid['image_failure']+=1
        if image['batches']>image['gpu']:
            issues['image_cpu']+=image['batches']-image['gpu']
        if image['rescued']:
            issues['image_rescue']+=image['rescued']
        reason=next((x for x in ('cancelled','truncated','replay','restores') if end[x]),None)
        if 'CANCEL64' in r:
            reason='cancelled'
        if not close:
            reason=reason or 'missing_end55'
        # A fully cached prompt still has valid generation and copy decisions.
        # Do not charge its lookup time to a prefill throughput estimate.
        full_cache=not end['prompt'] and bool(end['cached'])
        if reason or not (end['gen']>1 and (full_cache or (end['prompt'] and end['pp_us'])) and end['tg_us']):
            excluded[reason or 'empty_phase']+=1
            interrupted.append(end)
            continue
        for phase in ('pp','tg'):
            if 'PERF66_'+phase in r:
                guard[phase].update(r['PERF66_'+phase])
        a,d,m=(r.get(tag,{}) for tag in ('ADMIT66','DICT66','MIX67'))
        extra=r.get('DICT68',{})
        if extra:
            consensus.update(extra)
            consensus.update(requests=1)
            if not d:
                issues['missing_direct_summary']+=1
            elif extra['agree']>d['short'] or any(extra[k]>d[k] for k in ('probes','verified','offered','kept')):
                invalid['consensus_conflict']+=1
        if d and d['verified']+d['skipped']>d['matches']:
            invalid['direct_conflict']+=1
        if a:
            admit.update(requests=1,admitted=a['dict'],shadow=a['shadow'],seeded=a['seeded'],sampled=a['sampled'])
            if bool(a['dict'])!=bool(d):
                issues['dictionary_coverage_gap']+=1
        if m and not d:
            issues['missing_direct_summary']+=1
        if d:
            direct.update(d)
            direct.update(requests=1)
        if m:
            mixed.update(m)
            mixed.update(requests=1)
        if d.get('kept',0)+m.get('kept',0)>end['accepted']:
            invalid['accepted_conflict']+=1
        measured={}
        for block in r.get('BLOCK68',()):
            key=block['rows'],block['final'],block['sync']
            blocks[key].update(samples=1,us=block['us'])
            if block['pair']:
                measured[block['first']]=block
        for p in r.get('PP68',()):
            plans[PHASE[p['phase']]]+=1
            plans['changed_limit']+=int(p['actual_limit']<2048 and p['reason']!=2)
            decisions.append(dict(phase=PHASE[p['phase']],reason=('eligible','boundary','manual','shadow')[p['reason']],
                                  **{k:p[k] for k in ('start','remain','base_n','trial_n','base_us','trial_us','actual_limit')}))
            if p['phase'] in (1,2):
                first=measured.get(p['start'])
                last=measured.get(p['start']+p['actual_limit'])
                if (first and last and first['pair']==last['pair']==p['phase'] and
                    first['rows']==p['actual_limit'] and first['rows']+last['rows']==p['remain']
                    and not first['final'] and last['final']):
                    arm=PHASE[p['phase']]
                    pairs[arm+'_pairs']+=1
                    pairs[arm+'_us']+=first['us']+last['us']
                else:
                    issues['incomplete_pair']+=1
        source=r.get('INPUT64',{})
        inputs.update(source)
        if measured:
            group='tail_calibration'
        elif image or end['media']:
            group='media_cached' if full_cache else 'media'
        elif full_cache:
            group='tools_cached' if source.get('tool_results') else 'text_cached'
        elif source.get('tool_results'):
            group='tools_reuse' if end['cached'] else 'tools_fresh'
        elif end['cached']:
            group='text_reuse'
        elif end['prompt']==131072 and end['gen']>=512:
            group='text_131072'
        else:
            group='text_fresh'
        groups[group].append(end)
        detail=copy_detail(a,d,m,extra)
        outcomes[detail['state']]+=1
        per_request.append(dict(group=group,limits=r.get("LIMIT64",{}),**rates([end]),direct_kept=d.get("kept",0),
                                mixed_kept=m.get("kept",0),consensus_kept=extra.get("kept",0),
                                dictionary=detail,inputs=source,images=dict(image),
                                rounds=[dict(route=route,width=w,**bucket)
                                        for (route,w),bucket in sorted(r.get('ROUND68',{}).items())]))
        if close and group!='tail_calibration':
            for key,metric in r.get('ROUND68',{}).items():
                rounds[key].update(metric)
        completed.append(end)
        if close and group!='tail_calibration': eligible.add(req)

    if not requests:
        issues['no_requests']+=1
    if not completed:
        issues['no_complete_timing']+=1
    if graphics['fallbacks']:
        issues['gpu_fallback']+=sum(graphics['fallbacks'].values())
    if graphics['diagnostic_only']:
        issues['comparison_or_calibration']+=1
    if config.get('hip') and config.get('profile') in ('Fast','Check','Prefill'):
        for p in ('p1','p2'):
            if not any(k[:2]==(p,'enqueue') for k in tiles):
                issues['missing_'+p+'_test68']+=1
    memory_report=[]
    for phase,rows in sorted(memory.items()):
        values={}
        for name in sorted(set().union(*rows)):
            measured=[r[name] for r in rows if name in r]
            values[name]=max(measured) if name=='local_used_mib' else min(measured)
        memory_report.append(dict(phase=phase,samples=len(rows),**values))
        if values.get('headroom_mib',0)<0:
            issues['local_budget_exceeded']+=1
    round_report=[]
    for (route,width),v in sorted(rounds.items()):
        offered=width*v['rounds']
        round_report.append(dict(route=route,width=width,offered=offered,**v,
            accepted_fraction=fraction(v['kept'],offered),
            us_per_verified_step=fraction(v['us'],v['kept']+v['rounds'])))
    if config.get('dict') and not gates:
        issues['missing_gate']+=1
    return dict(status='INVALID' if invalid else 'INCOMPLETE' if not completed or not config or
                issues['missing_end68'] or issues['missing_end55'] else 'OBSERVED',
                config=config,gpu=graphics,inputs=dict(inputs),invalid=dict(invalid),notices=dict(issues),excluded=dict(excluded),
                timings={} if invalid else {k:rates(v) for k,v in sorted(groups.items())},
                memory=memory_report,widths=dict(widths),
                model_gates=gates,verified_rounds=[] if invalid else round_report,
                per_request=[] if invalid else per_request,
                timeline=timeline.report(eligible if not invalid else set()),
                interrupted=interrupted,device_qualification='NOT_ESTABLISHED',
                guard_us_by_phase={k:dict(v) for k,v in guard.items()},images=dict(images),
                dictionary=dict(outcomes=dict(outcomes),admission=dict(admit),direct=dict(direct),mixed=dict(mixed),
                    consensus_subset=dict(consensus),
                    consensus_acceptance=fraction(consensus['kept'],consensus['offered']),
                    direct_hit_rate=fraction(direct['matches'],direct['probes']),
                    direct_acceptance=fraction(direct['kept'],direct['offered']),
                    mixed_reach=fraction(mixed['reached'],mixed['mixed']),
                    mixed_acceptance=fraction(mixed['kept'],mixed['tail']),
                    combined_kept=direct['kept']+mixed['kept']),
                p3=dict(plans=dict(plans),decisions=decisions,synchronized_pairs=dict(pairs),
                    blocks=[dict(rows=rows,final=final,sync=sync,**v)
                            for (rows,final,sync),v in sorted(blocks.items())]),
                tiles=[dict(path=p,state=s,reason=w,rows=r,check=c,group=g,storage=b,markers=count)
                       for (p,s,w,r,c,g,b),count in sorted(tiles.items())])


if __name__=='__main__':
    if len(sys.argv)!=2:
        sys.exit('Usage: python field68.py LOG')
    try:
        with Path(sys.argv[1]).open(encoding='utf-8-sig',errors='replace') as f:
            report=summarize(f)
    except OSError:
        sys.exit('BLOCKED: unreadable log')
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))
    if report['status']!='OBSERVED':
        sys.exit(1)
