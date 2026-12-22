"""Read local Test61 server logs. Emit only enumerated reasons and numeric counters.
No source paths, public correlation IDs, raw model output, arguments or MCP data.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

REASONS = set("text validated interrupted required incomplete invalid_json invalid_root invalid_schema "
              "unsupported_or_invalid_schema schema_mismatch limit parse_failed call_id parser_count "
              "parser_name parser_arguments byte_limit call_count trailing_data malformed_header "
              "ambiguous_name unknown_name missing_object".split())
ROUTES = ('active','source','width','rounds','offered','kept','emitted','us')
GATES = {'test60':1,'embedded':1,'pure':1,'owner':1,'dual':0,'synthetic':0,'slots':1,
         'gpu':1,'bounds':1,'profile':1,'controls':1,'overrides':1}
SWITCHES = ('profile','single','adapt30','learn36','auto26','adapt','qscale_set',
            'slots_set','sampled_slots_set','rollback')
def metrics(lines):
    result=[]
    for line in lines:
        match=re.search(r'\bQ4R_(TEST61|TOOL61|NANO61|ROUTE61|HC_TRACE|REPEAT58|END55|VISION60|MUSE60|FLASH60_TOTAL|ROUND36) (.*)',line)
        if not match: continue
        tag,rest=match.groups()
        data=dict(re.findall(r'(?:^|\s)([a-z0-9_]+)=(-?\d{1,15})(?=\s|$)',rest))
        def subset(keys):return {k:int(data[k]) for k in keys if k in data}
        if tag=='TEST61':
            if 'build=' not in rest:continue
            summary=dict(version=61,enabled=subset(('enabled',)).get('enabled'),
                         tools=Counter(),tool_totals=Counter(),nano=[],switches=[],
                         sampled_widths=Counter(),mtp_rounds=Counter(),routes=[],
                         hc=Counter(),guard=Counter(),outcomes=Counter(),
                         client='UNKNOWN',persisted='UNKNOWN',hardware_parity='NOT_MEASURED')
            result.append(summary)
            continue
        if not result:continue
        if tag=='TOOL61':
            reason=re.search(r'\bresult=([a-z0-9_]+)(?:\s|$)',rest)
            label=reason[1] if reason and reason[1] in REASONS else 'unknown'
            summary['tools'][label]+=1
            d=subset(('grammar','lazy','marker','held','raw_valid','parsed','released'))
            summary['tool_totals'].update(d)
            if (label!='validated' and d.get('released',0)) or (label=='validated' and
                   not (d.get('raw_valid')==d.get('parsed')==d.get('released') and d.get('released',0)>0)):
                summary['tool_totals']['inconsistent']+=1
        elif tag=='NANO61':
            if rest.startswith('admission '):
                d=subset(tuple(GATES)+('active','configured','initialized','min','methods','leading_none','projector'))
                d['veto']=[k for k,v in GATES.items() if k in d and d[k]!=v]
                d['missing']=[k for k in GATES if k not in d]
                summary['nano'].append(d)
            elif rest.startswith('switches '):summary['switches'].append(subset(SWITCHES))
            elif rest.startswith('execution ') and 'offered' in data:
                summary['sampled_widths'][int(data['offered'])]+=1
            elif 'learning=excluded' in rest:summary['guard']['learning_excluded']+=1
            elif 'intervention=pause_lookup' in rest:summary['guard']['early_pause']+=1
        elif tag=='REPEAT58':
            for a in ('observe','limit','end_reasoning','shadow'):
                if re.search(r'\baction='+a+r'(?:\s|$)',rest):summary['guard'][a]+=1
        elif tag=='END55':
            if data.get('cancelled')=='1':summary['outcomes']['cancelled']+=1
            elif data.get('stop')=='1':summary['outcomes']['eos']+=1
            elif data.get('stop')=='3':summary['outcomes']['length']+=1
            else:summary['outcomes']['other']+=1
        elif tag=='HC_TRACE':
            if 'graph' in data:summary['hc']['graph_records']+=1
            for name in ('pre_norm_3','pre_generic','post_3','post_generic'):
                if 'path='+name+' ' in rest:summary['hc'][name]+=1
        elif tag=='ROUND36' and 'source=mtp ' in rest and {'width','rounds'}<=data.keys():
            summary['mtp_rounds'][int(data['width'])]+=int(data['rounds'])
        elif tag=='ROUTE61' and set(ROUTES+('image_route',))<=data.keys():
            r=subset(ROUTES)
            r['probe']='unknown'
            r['image']=int(data['image_route'])
            summary['routes'].append(r)
        elif tag=='FLASH60_TOTAL':
            if 'owner' in data:
                bucket=summary.setdefault('dual',{}).setdefault(int(data['owner']),Counter())
                bucket.update(subset(('cycles','probes','emitted','us','catchup_us')))
        elif tag=='VISION60' and data.get('active')=='1':
            summary['outcomes']['vision_controller']+=1
        elif tag=='MUSE60':
            summary.setdefault('muse',Counter()).update(subset(('cost','shadow_opportunities')))
    return result

def test():
    synthetic=['Q4R_TOOL61 result=validated released=1',
               'Q4R_TEST61 build=private-name enabled=1',
               'Q4R_NANO61 admission active=0 projector=1 profile=1 controls=0 owner=1',
               'Q4R_NANO61 switches learn36=0 secret=11',
               'Q4R_TOOL61 seq=8901 result=validated raw_valid=1 parsed=1 released=1 secret=hidden',
               'Q4R_TOOL61 seq=8902 result=incomplete released=0',
               'Q4R_ROUTE61 active=1 image_route=1 width=3 rounds=2 source=1 offered=6 kept=2 emitted=4 us=89',
               'Q4R_NANO61 learning=excluded period=409 early=1',
               'Q4R_REPEAT58 action=limit',
               'Q4R_END55 cancelled=0 stop=3',
               'Q4R_TEST61 build=private-name enabled=0',
               'Q4R_TOOL61 result=hidden released=2 id=8901']
    rows=metrics(synthetic)
    assert len(rows)==2 and rows[0]['tools']=={'validated':1,'incomplete':1}
    assert rows[0]['nano'][0]['veto']==['controls'] and rows[0]['routes'][0]['image']==1
    assert rows[0]['guard']=={'learning_excluded':1,'limit':1}
    assert rows[1]['tool_totals']['inconsistent']==1 and rows[1]['enabled']==0
    assert all(x not in json.dumps(rows) for x in ('secret','private-name','8901','hidden'))
    print('PASS61 local report separation, admission, route counters and redaction')

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--test',action='store_true')
    args.add_argument('paths',nargs='*',type=Path)
    opt=args.parse_args()
    if opt.test:test()
    for path in opt.paths:
        with path.open(encoding='utf-8',errors='replace') as f: print(json.dumps(metrics(f),sort_keys=True))
