"""Verify the R3 field observations. Pass the private vision and text logs in that order.
Only aggregate counters are emitted. Never print raw log text or file paths.
"""
import json
from pathlib import Path
import re
import sys

BUILD = '1c9968a1b25908d539f1223691a612544a3632f7'


def check(ok):
    if not ok:
        raise ValueError('recorded field observations do not match')


def matches(s, marker):
    return [dict(re.findall(r'(\w+)=([\w.,-]+)', line))
            for line in s.splitlines() if marker in line]


def numbers(row, *keys):
    return tuple(int(row[k]) for k in keys)


def validate(s, vision):
    check('Q4R_TEST63 build=' + BUILD in s)
    check('Q4R_ROUTE63R3 embedded=0 split=1 automatic=1 explicit=0 grouped_requested=0' in s)
    check('Q4R_ENGINE55 owner=mtp projector=%d slots=1' % vision in s)
    check('Q4R_MTP63R2 guard=1 embedded=0' in s)
    check(not any(k in s for k in ('GGML_ASSERT', 'Q4R_MTP63R2 pause=1', 'equal=0',
                                   'invalid_layout=1', 'Q4R_HIDDEN63R3 phase=image rows=0')))
    count = 2 if vision else 5
    check(s.count('sampler params:') == count)
    for block in s.split('sampler params:')[1:]:
        param = dict(re.findall(r'(\w+) = ([0-9.-]+)', block.split('mirostat =')[0]))
        if not vision or 'invalid projector' in block:
            check([float(param[k]) for k in ('temp', 'top_p', 'top_k', 'min_p', 'presence_penalty')]
                  == [1, 1, 0, .01, 1])
    contexts = matches(s, 'Q4R_CTX63R3 prompt_entries=')
    check(len(contexts) == count)
    for r in contexts:
        check(numbers(r, 'capacity', 'prompt_overflow', 'batch_overflow') == (262144, 0, 0))
        check(int(r['prompt_entries']) == int(r['text_entries']) + int(r['media_entries']))
    return contexts


def blocks(s, start, end):
    rows = matches(s, 'Q4R_HIDDEN63R3 phase=text')
    carried = matches(s, 'Q4R_CARRY63R3 phase=text')
    check(len(rows) == len(carried))
    pos = start
    for r, c in zip(rows, carried):
        n = int(r['rows'])
        check(numbers(r, 'start', 'last', 'width', 'ok') == (pos, pos+n-1, 3072, 1))
        pos += n
        check(numbers(c, 'rows', 'expected', 'actual', 'equal') == (n, pos-1, pos-1, 1))
    check(pos == end)
    return len(rows)


def analyze(vision, text):
    image = validate(vision, 1)[1]
    ctx = validate(text, 0)
    check(numbers(image, 'prompt_entries', 'text_entries', 'media_entries') == (115370, 108353, 7017))
    rendered = matches(vision, 'Q4R_CTX63R3 messages=')[-1]
    check(numbers(rendered, 'messages', 'tools', 'media_files') == (265, 10, 9))
    check('CLIP using ROCm0 backend' in vision and 'projector:          pixtral' in vision)
    trace = vision.split('Q4R_CTX63R3 prompt_entries=115370')[-1]
    check('restored context checkpoint (pos_min = 2047, pos_max = 2047, n_tokens = 2048' in trace)
    events = ['Q4R_IMAGE57 phase=encode', 'Q4R_TARGET63R3 invalid projector',
              'post-decode callback failed', 'Q4R_IMAGE57 phase=decode',
              'failed to process mtmd chunk', 'discarded=1 before_release=1 buffers_cleared=1',
              'Q4R_END55 gen=0 drafted=0 accepted=0 verifies=0', 'all slots are idle',
              'No healthy Nano state to save']
    offsets = [trace.index(e) for e in events]
    check(offsets == sorted(offsets))
    enc, dec = matches(trace, 'Q4R_IMAGE57 phase=')
    bad, = matches(trace, 'Q4R_TARGET63R3 invalid projector')
    check(numbers(enc, 'chunks', 'status') == (1, 0))
    check(numbers(dec, 'rows', 'pos_start', 'status') == (857, 41545, 1))
    check(numbers(bad, 'row', 'pos') == (3, 41548))
    check(int(dec['pos_start']) + int(bad['row']) == int(bad['pos']))
    check('Q4R_HIDDEN63R3 phase=image' not in trace and 'Q4R_CARRY63R3 phase=image' not in trace)
    n = blocks(trace[:offsets[0]], 2048, 41545)
    check(n == 20)
    check('Q4R_TARGET63R3 invalid' not in text and 'Q4R_IMAGE57' not in text)
    check('Q4R_CACHE63R3 saved=1 format=1' in text)
    first = text.split('Q4R_CTX63R3 prompt_entries=108132')[1].split('Q4R_MTP_ADMISSION')[0]
    m = blocks(first, 0, 108132)
    check(m == 53)
    req = matches(text, 'Q4R_REQUEST schema=')
    ends = matches(text, 'Q4R_END55 gen=')
    check(len(req) == len(ends) == 5)
    results = []
    previous = 0
    for r, end, c in zip(req, ends, ctx):
        cached, new, gen, draft, kept, verifies = numbers(r, 'cached','pp','gen','drafted','accepted','verifies')
        check(cached == previous and numbers(c, 'prompt_entries','media_entries') == (cached+new, 0))
        check(numbers(end, 'gen','drafted','accepted','verifies','stop','cancelled') ==
              (gen, draft, kept, verifies, 1, 0))
        previous = int(r['ctx'])
        check(previous == cached + new + gen - 1 and draft == verifies*3)
        results.append(dict(prompt=cached+new, fresh=new, generated=gen,
                            pp_tps=round(new*1000/float(r['pp_ms']),2),
                            decode_tps=round((gen-1)*1000/float(r['gen_ms']),2)))
    totals = [sum(int(r[k]) for r in req) for k in ('gen','drafted','accepted','verifies')]
    check(totals == [3071,3981,1714,1327])
    rounds = matches(text, 'Q4R_ROUND36 source=mtp')
    check(sum(int(r['rounds']) for r in rounds) == totals[3])
    return dict(host=BUILD, vision=dict(prompt=115370, media=7017, images=9, cached=2048,
                checked_text_rows=39497, checked_blocks=n, image_start=41545, image_rows=857,
                first_invalid_projector_row=3, position=41548, generated=0, buffers_cleared=True),
                text=dict(requests=results, cold_blocks=m, final_positions=previous, generated=totals[0],
                drafted=totals[1], accepted=totals[2], mtp_rounds=totals[3],
                acceptance_pct=round(100*totals[2]/totals[1],2),
                mtp_round_ms=round(sum(int(r['through_us']) for r in rounds)/1000/totals[3],3),
                decode_tps=round(1000*(totals[0]-len(req))/sum(float(r['gen_ms']) for r in req),2)))


if __name__ == '__main__':
    check(len(sys.argv) == 3)
    print(json.dumps(analyze(*(Path(p).read_text(encoding='utf-8', errors='replace')
                               for p in sys.argv[1:])), indent=2))
