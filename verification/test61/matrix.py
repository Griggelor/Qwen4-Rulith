#!/usr/bin/env python3
"""Local-only Test61 paired sampling and fixed-token logits measurements."""
import argparse
import hashlib
import contextlib
import io
from types import SimpleNamespace
import json
import math
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def compare(a, b, atol, rtol):
    if len(a) != len(b) or not a or any(len(x) != len(y) or not x for x, y in zip(a, b)):
        raise ValueError('incompatible logits dimensions')
    max_abs = max_rel = 0.0
    nonfinite = outside = top1 = top5 = 0
    first = None
    margins = []
    for i, (x, y) in enumerate(zip(a, b)):
        finite_x = all(math.isfinite(v) for v in x)
        finite_y = all(math.isfinite(v) for v in y)
        nonfinite += sum(not math.isfinite(v) for v in x) + sum(not math.isfinite(v) for v in y)
        for p, q in zip(x, y):
            if math.isfinite(p) and math.isfinite(q):
                delta = abs(p-q)
                max_abs = max(max_abs, delta)
                max_rel = max(max_rel, delta/max(abs(p), 1e-12))
                outside += delta > atol + rtol*abs(p)
        if finite_x and finite_y:
            ax = sorted(range(len(x)), key=lambda j: (-x[j], j))[:5]
            by = sorted(range(len(y)), key=lambda j: (-y[j], j))[:5]
            top1 += ax[0] == by[0]
            top5 += set(ax) == set(by)
            if ax[0] != by[0] and first is None: first = i
            margins.append(x[ax[0]]-x[ax[1]] if len(ax)>1 else 0)
    return {'boundaries':len(a), 'values':sum(map(len,a)), 'nonfinite_values':nonfinite,
            'outside_tolerance':outside, 'max_abs':max_abs, 'max_relative':max_rel,
            'top1_equal':top1, 'top5_set_equal':top5, 'first_top1_difference_boundary':first,
            'reference_min_top1_margin': min(margins) if margins else None}


def run_probe(exe, model, args, ubatch, batch):
    # stdout is transient: it contains logits and must never be logged or saved.
    proc = subprocess.run([exe, model, str(args.tokens), str(batch), str(ubatch),
                           str(args.gpu_layers), str(args.seed)], stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True, check=False)
    if proc.returncode: raise ValueError('probe failed (exit %d)' % proc.returncode)
    lines=proc.stdout.splitlines()
    if not lines: raise ValueError('probe returned no output')
    meta=[int(x) for x in lines[0].split()]
    if len(meta)!=4: raise ValueError('invalid probe metadata')
    rows=[[float(v) for v in line.split()] for line in lines[1:]]
    if len(rows) != (args.tokens+batch-1)//batch or any(len(r)!=meta[3] for r in rows):
        raise ValueError('invalid probe dimensions')
    return meta, rows


def logits(args):
    ref = args.ref_batch if args.ref_batch is not None else args.batch
    if not (0 < args.ref_ubatch <= ref and 0 < args.ubatch <= args.batch and args.tokens > 0):
        raise ValueError('invalid shapes')
    a, x = run_probe(args.reference, args.model, args, args.ref_ubatch, ref)
    b, y = run_probe(args.candidate, args.model, args, args.ubatch, args.batch)
    if a[3] != b[3]: raise ValueError('vocabulary size differs')
    if a[0] < args.tokens or b[0] < args.tokens or a[1] < ref or b[1] < args.batch:
        raise ValueError('effective context or batch too small')
    # Intersect end positions. Never compare two different prefix lengths.
    left = dict(zip([*range(ref,args.tokens,ref), args.tokens], x))
    right = dict(zip([*range(args.batch,args.tokens,args.batch), args.tokens], y))
    positions = sorted(left.keys() & right.keys())
    result=compare([left[i] for i in positions], [right[i] for i in positions], args.atol, args.rtol)
    result['compared_prefix_lengths'] = positions
    result['requested_reference_batch'] = ref
    result.update({'reference_effective':{'context':a[0], 'batch':a[1], 'ubatch':a[2]},
                   'candidate_effective':{'context':b[0], 'batch':b[1], 'ubatch':b[2]},
                   'requested':{'tokens':args.tokens,'batch':args.batch,'reference_ubatch':args.ref_ubatch,
                                'candidate_ubatch':args.ubatch,'seed':args.seed},
                   'tolerances':{'absolute':args.atol,'relative':args.rtol},
                   'dispatch':'NOT_MEASURED', 'effective_kernel_shapes':'NOT_MEASURED'})
    print(json.dumps(result, sort_keys=True))
    return 1 if result['nonfinite_values'] or result['outside_tolerance'] else 0


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs): return None


def local_url(url):
    parsed=urllib.parse.urlsplit(url)
    if parsed.scheme != 'http' or parsed.hostname not in ('127.0.0.1','localhost','::1') or parsed.username or parsed.password or parsed.path not in ('','/') or parsed.query or parsed.fragment:
        raise ValueError('server must be a loopback HTTP origin')
    return url.rstrip('/')


def post(origin, path, body):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    req=urllib.request.Request(local_url(origin)+path, data=json.dumps(body).encode(), headers={'Content-Type':'application/json'})
    with opener.open(req, timeout=600) as response:
        return json.load(response, object_pairs_hook=no_duplicates)


TOOLS=[{'type':'function','function':{'name':'set_formula','description':'Update the synthetic sensor',
       'parameters':{'type':'object','properties':{'formula':{'type':'string'}},'required':['formula'],'additionalProperties':False}}}]
MESSAGES=[{'role':'system','content':'This is a synthetic test. Use the offered tool to update the sensor formula.'},
          {'role':'user','content':'Set the formula to 2 * x + 3.'}]


def sample(args):
    seeds=[None if s.strip()=='open' else int(s) for s in args.seeds.split(',')]
    if not seeds: raise ValueError('at least one seed required')
    origins=[local_url(args.reference),local_url(args.candidate)]
    request={'messages':MESSAGES,'tools':TOOLS,'tool_choice':'auto'}
    rendered=[]; tokenized=[]
    for origin in origins:
        rendered.append(post(origin,'/apply-template',request)['prompt'])
        tokenized.append(post(origin,'/tokenize',{'content':rendered[-1], 'add_special':False, 'parse_special':True})['tokens'])
    outcomes=[]
    for seed in seeds:
        results=[]
        for origin in origins:
            body=dict(request, temperature=args.temperature, top_p=args.top_p, min_p=args.min_p,
                      top_k=args.top_k, presence_penalty=args.presence_penalty,
                      frequency_penalty=args.frequency_penalty, repeat_penalty=args.repeat_penalty, repeat_last_n=args.repeat_last_n, max_tokens=args.max_tokens, stream=False)
            if seed is not None: body['seed']=seed
            try:
                response=post(origin,'/v1/chat/completions',body)
            except urllib.error.HTTPError as error:
                if error.code!=422: raise
                details=json.load(error, object_pairs_hook=no_duplicates)
                if details.get('error',{}).get('code')!='invalid_tool_call' or details.get('choices'): raise
                results.append({'valid_expected_call':False, 'call_count':0,
                                'semantic_digest':None, 'finish_reason':'invalid_tool_call'})
                continue
            if len(response['choices'])!=1: raise ValueError('ambiguous choice')
            choice=response['choices'][0]; msg=choice['message']; calls=msg.get('tool_calls') or []
            ok=False; semantic=[]; parsed=True
            try:
                for call in calls:
                    fn=call['function']; obj=json.loads(fn['arguments'], object_pairs_hook=no_duplicates)
                    semantic.append([fn['name'],obj])
                ok=(semantic==[['set_formula',{'formula':'2 * x + 3'}]] and choice.get('finish_reason')=='tool_calls'
                    and calls[0].get('type')=='function' and isinstance(calls[0].get('id'),str) and bool(calls[0]['id']))
            except (ValueError,TypeError,KeyError): parsed=False
            results.append({'valid_expected_call':ok, 'call_count':len(calls),
                            'semantic_digest':digest(semantic) if parsed and semantic and choice.get('finish_reason')=='tool_calls' else None,
                            'finish_reason':choice.get('finish_reason') if choice.get('finish_reason') in ('stop','length','tool_calls','content_filter') else 'other'})
        outcomes.append({'seed':seed,'reference':results[0], 'candidate':results[1],
                         'semantic_equal': (results[0]['semantic_digest']==results[1]['semantic_digest'] if all(r['semantic_digest'] is not None for r in results) else None)})
    print(json.dumps({'rendered_equal':rendered[0]==rendered[1], 'rendered_digests':[digest(x) for x in rendered],
                      'token_sequences_equal':tokenized[0]==tokenized[1], 'token_counts':[len(x) for x in tokenized],
                      'token_digests':[digest(x) for x in tokenized], 'seeds':seeds,
                      'aggregate':{'trials':len(outcomes),
                        'reference_expected_call':sum(t['reference']['valid_expected_call'] for t in outcomes),
                        'candidate_expected_call':sum(t['candidate']['valid_expected_call'] for t in outcomes),
                        'rejected':{arm:sum(t[arm]['finish_reason']=='invalid_tool_call' for t in outcomes)
                                    for arm in ('reference','candidate')},
                        'semantic_equal':sum(t['semantic_equal'] is True for t in outcomes),
                        'semantic_unavailable':sum(t['semantic_equal'] is None for t in outcomes)},
                      'sampler':{'temperature':args.temperature,'top_p':args.top_p,'min_p':args.min_p,
                                 'top_k':args.top_k,'presence_penalty':args.presence_penalty,
                                 'frequency_penalty':args.frequency_penalty,'repeat_penalty':args.repeat_penalty,
                                 'repeat_last_n':args.repeat_last_n},
                      'width':'server startup configuration; NOT_MEASURED',
                      'grammar':'server effective grammar NOT_MEASURED',
                      'persistence':'NOT_MEASURED'},sort_keys=True))
    return 0


def no_duplicates(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError('duplicate key')
        result[k]=v
    return result


def self_test(_):
    good=compare([[1.,2.,3.,4.,5.]],[[1.,2.,3.,4.,5.]],0,0)
    bad=compare([[1.,2.,3.,4.,5.]],[[1.,2.,3.,6.,5.]],0,0)
    assert good['top1_equal']==1 and good['outside_tolerance']==0
    assert bad['outside_tolerance']==1 and bad['first_top1_difference_boundary']==0
    assert compare([[float('nan'),1]],[[0.,1]],0,0)['nonfinite_values']==1
    try: no_duplicates([('x',1),('x',2)])
    except ValueError: pass
    else: raise AssertionError('duplicate key accepted')
    # Exercise the paired HTTP protocol adapter without requiring a listening server.
    global post
    original=post
    def fake_post(origin, path, body):
        if path == '/apply-template': return {'prompt':'synthetic'}
        if path == '/tokenize': return {'tokens':[1,2,3]}
        if path == '/v1/chat/completions':
            return {'choices':[{'finish_reason':'tool_calls','message':{'tool_calls':[{'type':'function','id':'fixture01','function':{'name':'set_formula','arguments':'{\"formula\":\"2 * x + 3\"}'}}]}}]}
        raise ValueError('unexpected endpoint')
    opts=SimpleNamespace(reference='http://127.0.0.1:8080',candidate='http://127.0.0.1:8081',seeds='1,2',
        temperature=1.,top_p=1.,min_p=.005,top_k=20,presence_penalty=1.5,frequency_penalty=0.,
        repeat_penalty=1.,repeat_last_n=64,max_tokens=10)
    output=io.StringIO()
    try:
        post=fake_post
        with contextlib.redirect_stdout(output): assert sample(opts)==0
    finally: post=original
    report=json.loads(output.getvalue())
    assert report['rendered_equal'] and report['token_sequences_equal']
    assert report['aggregate']['reference_expected_call']==2 and report['aggregate']['semantic_equal']==2
    assert 'synthetic' not in output.getvalue() and '2 * x + 3' not in output.getvalue()
    def blocked(origin, path, body):
        if path=='/v1/chat/completions' and origin==opts.candidate:
            if 'seed' not in body: return {'choices':[{'finish_reason':'stop','message':{}}]}
            if body['seed']==1:
                error=io.BytesIO(b'{"error":{"code":"invalid_tool_call"}}')
                raise urllib.error.HTTPError(origin,422,'fixture',{},error)
            response=fake_post(origin,path,body)
            response['choices'][0]['finish_reason']='length'
            return response
        return fake_post(origin,path,body)
    output=io.StringIO()
    try:
        opts.seeds='1,2,open'
        post=blocked
        with contextlib.redirect_stdout(output): assert sample(opts)==0
    finally: post=original
    agg=json.loads(output.getvalue())['aggregate']
    assert agg['candidate_expected_call']==0 and agg['semantic_unavailable']==3 and agg['reference_expected_call']==3
    assert agg['rejected']=={'reference':0,'candidate':1}
    print(json.dumps({'synthetic_comparator':'PASS','synthetic_paired_adapter':'PASS','server_and_model':'NOT_RUN'}))
    return 0


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('self-test'); s.set_defaults(func=self_test)
    s=sub.add_parser('sample'); s.add_argument('--reference',required=True); s.add_argument('--candidate',required=True)
    s.add_argument('--seeds',default='1,2,3,4,5'); s.add_argument('--temperature',type=float,default=1.)
    s.add_argument('--top-p',type=float,default=1.); s.add_argument('--min-p',type=float,default=.005)
    s.add_argument('--top-k',type=int,default=20); s.add_argument('--presence-penalty',type=float,default=1.5)
    s.add_argument('--frequency-penalty',type=float,default=0.); s.add_argument('--repeat-penalty',type=float,default=1.); s.add_argument('--repeat-last-n',type=int,default=64); s.add_argument('--max-tokens',type=int,default=256); s.set_defaults(func=sample)
    s=sub.add_parser('logits'); s.add_argument('--reference',required=True); s.add_argument('--candidate',required=True); s.add_argument('--model',required=True)
    s.add_argument('--ref-batch',type=int)
    s.add_argument('--tokens',type=int,default=256); s.add_argument('--batch',type=int,default=256); s.add_argument('--ref-ubatch',type=int,default=32)
    s.add_argument('--ubatch',type=int,default=64); s.add_argument('--gpu-layers',type=int,default=0); s.add_argument('--seed',type=int,default=1)
    s.add_argument('--atol',type=float,required=True); s.add_argument('--rtol',type=float,required=True); s.set_defaults(func=logits)
    args=p.parse_args()
    try:
        if args.command=='logits' and (not math.isfinite(args.atol) or not math.isfinite(args.rtol) or args.atol<0 or args.rtol<0): raise ValueError('tolerances must be finite and nonnegative')
        return args.func(args)
    except (ValueError,KeyError,IndexError,OSError,urllib.error.URLError, json.JSONDecodeError):
        print(json.dumps({'status':'ERROR','detail':'local measurement failed; inspect configuration privately'}),file=sys.stderr)
        return 2
if __name__=='__main__': sys.exit(main())
