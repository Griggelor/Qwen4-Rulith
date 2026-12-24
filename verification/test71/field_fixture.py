"""Audit only the isolated Test71 CPU probe job. No paths or original lines emitted."""
from collections import Counter
import json,re,runpy,sys
from pathlib import Path
from field71 import summarize

def audit(lines):
    here=Path(__file__).resolve().parent
    jobs=[]
    pending=[]
    for line in lines:
        if 'Q4R_GATE70D active=' in line:
            pending=[line]
        elif 'Q4R_GATE68 split=' in line:
            jobs.append(pending+[line])
            pending=[]
        elif jobs and re.search(r'Q4R_(?:DIST71|COPY71|TRACK71|PAIR71|MEDIA70|EMBED70|D270|DIST70|YIELD70|PP70|PP68|ADMIT66|DICT6[68]|MIX67|ROUND68|CHAIN67|END68|END55|JIT69|D269) ',line):
            jobs[-1].append(line)
    assert len(jobs)==15 and not pending
    old=[j for j in jobs if all('Q4R_GATE70D active=' not in s for s in j)]
    assert len(old)==12
    baseline=runpy.run_path(str(here.parent/'test69/field_fixture.py'))['audit'](x for j in old for x in j)
    extra=[]
    total=Counter()
    for job in jobs:
        r=summarize(job)
        assert not r['invalid'],r['invalid']
        # The synthetic fixture deliberately excludes the production launcher.
        assert r['status']=='INCOMPLETE' and not r['config']
        t=r['test70']
        rows=t['requests']
        assert len(rows)==len(r['per_request']) and rows
        for row in rows:
            m=row['MEDIA70']
            assert m['valid'] and not (m['cached_rows'] or m['new_rows'])
            total.update(requests=1)
            if 'EMBED70' in row:
                e=row['EMBED70']
                assert e['kind']==0 and not e['reason']
                total.update(live_embedding_checks=1,admitted=e['observer'],without_catalog=int(not e['header'] and e['observer']))
        v=r['test71']
        assert len(v['requests'])==len(rows)
        for row in v['requests']:
            for rec in row['phases']:
                total.update(rounds=rec['rounds'],mapped=rec['mapped'])
            if 'pair' in row:
                pair=row['pair']
                total.update(singletons=pair['single'],inner_added=pair['added'],stops=int(bool(pair['stop'])))
        if job in old:continue
        assert len(v['proposal_snapshots'])==len(t['proposal_snapshots'])>0
        assert t['timing']=='exclude_check'
        assert len(rows)==3 and any(y.get('YIELD70',{}).get('enabled') for y in rows)
        reports=t['proposal_snapshots']
        n=sum(d['checked'] for d in reports if d['owner']=='strix' and d['path']=='compact')
        plans=[{k:int(v) for k,v in re.findall(r'\b(phase|actual_limit|safe|remain)=(\d+)',s)}
               for s in job if 'Q4R_PP68 req=' in s]
        extra.append(dict(checked_strix=n,plans=plans,requests=len(rows),
            windows=sum(y.get('YIELD70',{}).get('windows',0) for y in rows),
            continued_kept=sum(y.get('YIELD70',{}).get('kept',0) for y in rows)))
        if len(extra)==2:
            copied,corrected,seeded=rows
            good=copied['YIELD70']
            bad=corrected['YIELD70']
            assert good['windows']>=4 and good['kept']>=20 and good['offered']==good['kept']
            assert bad['breaks']>0 and bad['offered']>bad['kept']
            assert 'YIELD70' not in seeded
            direct=[{k:int(v) for k,v in re.findall(r'\b(verified|offered|kept|cap|repairs)=(\d+)',line)}
                    for line in job if 'Q4R_DICT66 req=' in line]
            assert len(direct)==2 and all(d['cap']==5 and not d['repairs'] for d in direct)
            feedback=v['requests'][1]['copy']
            assert feedback['learned'] and feedback['matched'] and feedback['rerouted']
            assert direct[0]['kept']==direct[0]['offered']==52
            assert direct[1]['verified']<36 and direct[1]['kept']>=27 and direct[1]['offered']<177
            extra[-1].update(feedback=feedback,copy=good,correction=bad,seed_veto=True,direct=direct)
    assert extra[0]['checked_strix']>0 and total['requests']==161
    assert {p['actual_limit'] for p in extra[2]['plans'] if p['safe'] and p['remain']==3953}=={2048,1905}
    assert total['inner_added'] and total['singletons'] and not total['stops']
    assert total['mapped']==total['rounds']>0
    return dict(cpu_only=True,prior_matrix=baseline,totals=dict(total),probabilistic=extra,processes=len(jobs))
if __name__=='__main__':print(json.dumps(audit(sys.stdin),sort_keys=True,indent=2))
