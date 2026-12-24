"""R3 offline only. Count ordinal prefixes in an explicitly typed text segment.
No decoded text or token IDs are returned. The caller supplies the real tokenizer
and the segment classifier. No inference from numeric strings in unknown fields.
"""
from collections import Counter
import re
LINE=re.compile(r'([1-9][0-9]{0,5})([.)] )([^\W\d_]+(?: [^\W\d_]+){0,15})\n')
def observe(segments,encode,decode):
    result=Counter()
    for kind,sequence in segments:
        if kind!='assistant_ordered_list':
            result['excluded']+=1
            continue
        ids=tuple(sequence)
        if not ids or len(ids)>65536 or any(type(i)!=int or i<0 for i in ids):
            result['invalid']+=1
            continue
        text=decode(ids)
        if tuple(encode(text))!=ids:
            result['ambiguous']+=1
            continue
        numbers=[]
        offset=0
        # Reject the entire segment if delimiters cross token boundaries,
        # numbering changes format, or values look like IDs / structured data.
        pending=Counter()
        delimiter=None
        for line in text.splitlines(keepends=True):
            m=LINE.fullmatch(line)
            if not m or delimiter not in (None,m[2]): break
            delimiter=m[2]
            boundary=tuple(encode(line))
            prefix=tuple(encode(m[1]+m[2]))
            if not prefix or ids[offset:offset+len(boundary)]!=boundary or boundary[:len(prefix)]!=prefix: break
            if len(numbers)>=3 and numbers[-3]+2==numbers[-2]+1==numbers[-1]<999999:
                expected=str(numbers[-1]+1)+delimiter
                next_ids=tuple(encode(expected))
                if not next_ids or decode(next_ids)!=expected: break
                pending['observed']+=1
                pending['matched']+=int(next_ids==prefix)
                pending['prefix_tokens']+=len(next_ids)
            numbers.append(int(m[1]))
            offset+=len(boundary)
        else:
            if numbers and offset==len(ids):
                result.update(pending)
                continue
        result['invalid']+=1
    return dict(result)
def test():
    enc=lambda s:tuple(map(ord,s))
    dec=lambda ids:''.join(map(chr,ids))
    kind='assistant_ordered_list'
    lines=lambda numbers:''.join(str(i)+'. Beispiel\n' for i in numbers)
    sample=lines(range(7,12))
    r=observe([(kind,enc(sample)),(kind,enc(lines([5,6,7,9]))),('tool',enc(sample)),
               ('image',enc(sample)),('unknown',enc(sample)),(kind,enc(lines([1,2]))),
               (kind,enc(lines([3,4]))),(kind,enc(sample+'12. ID123\n')),
               (kind,enc(sample.replace('7.','07.'))),(kind,enc(sample.replace('9.','9)')))],enc,dec)
    assert r==dict(observed=3,matched=2,prefix_tokens=11,excluded=3,invalid=3),r
    assert observe([(kind,[123456])],enc,lambda _:sample)=={'ambiguous':1}
    def merge(s): return enc(s.replace('\n8','@'))
    assert observe([(kind,merge(sample))],merge,lambda v:dec(v).replace('@','\n8'))=={'invalid':1}
    print('PASS67 R3 offline, decimal rollover, mismatch, media boundary, tool and ID veto, tokenizer ambiguity')
if __name__=='__main__': test()
