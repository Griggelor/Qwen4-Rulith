"""Combine the unmodified Test64 server accounting with Test65 image evidence."""
from pathlib import Path
import json,sys
import audit65
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test64'))
from field import report as server_report

def report(lines):
    logs=[s for s in lines if 'Q4R_' in s or 'general.architecture' in s]
    result=server_report(logs)
    try:
        vision=audit65.audit(logs)
        parts=[req['projection'] for req in result['requests'] if req['projection']]
        audit65.require(sum(p.get('chunks',0) for p in parts)==vision['images'])
        audit65.require(all(p.get('gpu_success',0)==p.get('batches',0) and
                           not any(p.get(k,0) for k in ('rescues','cpu_direct','failed','reentries')) for p in parts))
        result['vision']=vision
    except (ValueError,TypeError,KeyError,OverflowError,IndexError):
        result['vision']=dict(gpu_sequence='NOT_CONFIRMED',quality='NOT_RUN')
    return result

if __name__=='__main__':
    try:
        if len(sys.argv)!=2: raise ValueError()
        with open(sys.argv[1],encoding='utf-8-sig',errors='replace') as f:
            print(json.dumps(report(f),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,OverflowError,TypeError,IndexError):
        sys.exit('BLOCKED: missing or inconsistent Test65 telemetry')
