"""Summarize R4 projection and submission markers, including interrupted runs."""
from collections import Counter
import json
import re
import sys

def summary(lines):
    counts, rows, backends, dispatch = Counter(), Counter(), Counter(), Counter()
    failures, retries, grouped = [], [], []
    for line in lines:
        backend = re.search(r'\bCLIP using ([^ ]+) backend\b', line)
        if backend:
            name = backend[1]
            backends['cpu' if name == 'CPU' else 'hip' if re.fullmatch(r'(?:ROCm|HIP)\d*', name) else 'other'] += 1
        match = re.search(r'\bQ4R_(\w+) (.*)', line)
        if not match:
            continue
        tag, body = match.groups()
        data = dict(re.findall(r'\b(\w+)=([^\s]+)', body))
        def n(k, limit=2**63-1):
            v = data.get(k, '')
            if not re.fullmatch('[0-9]{1,19}', v) or int(v)>limit:
                raise ValueError()
            return int(v)
        try:
            if tag == 'ROUTE63R3':
                grouped.append(n('grouped_requested',1))
            elif tag in ('NANO_PREFILL62','INDEX63','GATHER63') and data.get('dispatch')=='1':
                dispatch[tag] += 1
            elif tag == 'IMAGE57' and data.get('phase') == 'decode':
                rows['target_status_ok' if data.get('status')=='0' else 'target_other'] += n('rows')
            elif tag == 'END55':
                counts['end_with_output' if n('gen') else 'end_no_output'] += 1
            elif tag == 'VISION63R4':
                stage = data.get('stage')
                if stage == 'predecode':
                    route = data.get('route')
                    if route not in ('gpu','cpu','cpu_retry','cpu_compare'):
                        raise ValueError()
                    if n('ok',1):
                        rows[route+'_checked'] += n('rows')
                    else:
                        failure = dict(route=route, rows=n('rows'))
                        if 'first_bad_row' in data:
                            failure.update(row=n('first_bad_row'), col=n('col'), nan=n('nan'), inf=n('inf'))
                            if failure['row']>=failure['rows'] or failure['col']>=n('width'):
                                raise ValueError()
                        elif n('invalid_layout',1)!=1:
                            raise ValueError()
                        failures.append(failure)
                elif stage == 'retry':
                    ok, sticky = n('ok',1), n('sticky',1)
                    if ok!=sticky:
                        raise ValueError()
                    retries.append(dict(ok=ok, us=n('us'), chunks=n('chunks')))
                elif stage == 'reject' and n('before_target',1):
                    counts['rejected_before_target'] += 1
                elif stage == 'encode':
                    counts['encode_errors'] += 1
                elif stage == 'op' and data.get('checked')=='1' and data.get('first_bad')!='-1':
                    n('first_bad')
                    counts['op_invalid'] += 1
        except ValueError:
            counts['malformed'] += 1
    return dict(status='OBSERVATIONS_ONLY',backends=backends,rows=rows,failures=failures,
                retry_events=retries,grouped_requested=grouped,dispatch=dispatch,counts=counts)

if __name__ == '__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Expected one server log')
    try:
        with open(sys.argv[1], encoding='utf-8-sig',errors='replace') as f:
            print(json.dumps(summary(f),indent=2))
    except OSError:
        raise SystemExit('Cannot read input') from None
