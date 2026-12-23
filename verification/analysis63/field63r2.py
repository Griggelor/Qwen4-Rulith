"""Reproduce the two R2 process summaries. No raw lines, token IDs or paths in output."""
import json
import re
import sys
from pathlib import Path


def check(ok):
    if not ok:
        raise ValueError("input does not match the recorded R2 observations")


def fields(line):
    return dict(re.findall(r'(\w+)=([\w.-]+)', line))


def one(lines, marker):
    hits = [line for line in lines if marker in line]
    check(len(hits) == 1)
    return hits[0]


def stamp_us(line):
    m, s, ms, us = map(int, line.split()[0].split('.'))
    return ((60*m+s)*1000+ms)*1000+us


def tasks(s):
    check('Q4R_VARIANT63 profile=Complete' in s and
          'Q4R_TEST63 build=4dc131e19586fc3042a1c654e1b21e2bc4d1812a' in s)
    check(s.count('Q4R_MTP63R2 guard=1 embedded=0 backend=1') == 1)
    check('UD-Q4_K_XL' in s and 'Q8_0.gguf' in s and 'GGML_ASSERT' not in s)
    pieces = s.split('sampler params:')
    result = []
    for block in pieces[1:]:
        lines = block.splitlines()
        start = one(lines, 'new prompt, n_ctx_slot')
        prompt = int(start.split('task.n_tokens = ')[1])
        cap = int(start.split('n_ctx_slot = ')[1].split(',')[0])
        params = dict(re.findall(r'\b(\w+) = ([0-9.]+)', one(lines, 'top_k = ')))
        end = fields(one(lines, 'Q4R_END55 '))
        check('all slots are idle' in block.split('Q4R_END55 ')[1])
        check('truncated = 0' in block)
        rounds = [line for line in lines if 'Q4R_ROUND63 ' in line]
        rows = [fields(line) for line in rounds]
        check([int(r['round']) for r in rows] == list(range(1, len(rows)+1)))
        for k, col in [('drafted','offered'), ('accepted','accepted')]:
            check(int(end[k]) == sum(int(r[col]) for r in rows))
        check(int(end['gen']) == int(bool(rows)) + sum(int(r['following']) for r in rows))
        rec = dict(prompt=prompt, capacity=cap, rounds=len(rows),
                   sampler={k:float(params[k]) for k in ('temp','top_k','top_p','min_p')},
                   **{k:int(end[k]) for k in ('gen','drafted','accepted','stop','cancelled')})
        if 'exceeds the available context size' in block:
            check(prompt >= cap and not rows and 'Q4R_IMAGE' not in block and
                  'Q4R_MTP63R2 pause=' not in block and 'Q4R_REQUEST ' not in block)
            check(f'request ({prompt} tokens) exceeds the available context size ({cap} tokens)' in block)
            rec.update(excess=prompt-cap)
        elif 'Q4R_MTP63R2 pause=' in block:
            pause = one(lines, 'Q4R_MTP63R2 pause=')
            guard = fields(pause)
            check(guard['reason']=='nan' and guard['stage']=='backend' and guard['prefix']=='0')
            check(guard['pending_match']=='1' and int(guard['pos'])==prompt)
            check(int(guard['pending_bad']) == int(re.search(r'n_embd\s+= (\d+)', s)[1]))
            checkpoint = one(lines, f'pos_max = {prompt-1}, n_tokens = {prompt},')
            check(lines.index(checkpoint) < lines.index(pause) < lines.index(rounds[0]))
            check(rec['cancelled']==1 and rec['stop']==0 and 'cancel task' in block)
            check(all(r['source']=='0' and r['offered']=='0' and r['following']=='1' for r in rows))
            check(int(rows[-1]['ctx']) == prompt + len(rows))
            img = [fields(line) for line in lines if 'Q4R_IMAGE62 ' in line]
            check(len(img)==9 and all(i['status']=='0' for i in img))
            cached = int(re.search(r'cached n_tokens = (\d+),', block)[1])
            check(f'n_past = {cached},' in one(lines, 'restored context checkpoint ('))
            batches = [int(fields(line)['rows']) for line in lines[:lines.index(checkpoint)]
                       if 'Q4R_NANO34 on=1 draft=0 rows=' in line]
            check(sum(batches) == prompt-cached and batches[-1] == 521)
            rec.update(cached=cached, fresh=prompt-cached, image_rows=sum(int(i['rows']) for i in img),
                       target_graphs=len(batches), min_rows=min(batches), last_rows=batches[-1],
                       images=len(img), backend_count=int(guard['count']), backend_nan=True,
                       pending_bad=int(guard['pending_bad']), pending_match=True,
                       to_checkpoint_us=stamp_us(checkpoint)-stamp_us(start),
                       round_intervals=len(rows)-1,
                       round_span_us=stamp_us(rounds[-1])-stamp_us(rounds[0]))
        else:
            req = fields(one(lines, 'Q4R_REQUEST schema='))
            check(rec['stop']==1 and rec['cancelled']==0 and int(req['gen'])==rec['gen'])
            check(all(r['offered']=='3' and r['source']=='1' for r in rows))
            check(int(req['pp'])+int(req['cached'])==prompt)
            rec.update(cached=int(req['cached']), fresh=int(req['pp']), pp_ms=float(req['pp_ms']),
                       gen_ms=float(req['gen_ms']), hits=[sum(int(r['accepted'])==n for r in rows) for n in range(4)])
        result.append(rec)
    return result


def summarize(run, retry):
    short, vision = tasks(run)
    overflow, = tasks(retry)
    check('gen_ms' in short and 'pending_bad' in vision and 'excess' in overflow)
    check('restored 10 context checkpoint(s)' in retry and 'restored the draft state' in retry)
    prefix, previous = map(int, re.search(r'shares (\d+) tokens .*? of its (\d+) last prompt tokens: not continued',retry).groups())
    check(previous == vision['prompt'] + vision['rounds'])
    overflow.update(previous=previous, shared=prefix)
    return dict(short=short, vision=vision, overflow=overflow)


if __name__ == '__main__':
    check(len(sys.argv)==3)
    print(json.dumps(summarize(*(Path(p).read_text(encoding='utf-8',errors='replace')
                                 for p in sys.argv[1:])), indent=2, sort_keys=True))
