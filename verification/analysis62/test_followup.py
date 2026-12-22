"""Negative controls. Supply the same five inputs as followup.py."""
import contextlib
import io
import sys

import followup


def run(logs):
    with contextlib.redirect_stdout(io.StringIO()):
        followup.main(*logs)


def main():
    if len(sys.argv) != 6:
        sys.exit('Expected five local logs in documented order')
    logs = list(map(followup.read, sys.argv[1:]))
    run(logs)
    mutations = [
        (0, 'reason=consecutive_assistant', 'reason=other'),
        (0, 'released=2 result=validated', 'released=1 result=validated'),
        (1, 'idx = 46413, n_chunks', 'idx = 46423, n_chunks'),
        (1, "implementation 'ngram-mod'", "implementation 'draft-mtp'"),
        (1, 'cancel task, id_task', 'missing'),
        (2, followup.ORIGINAL, 'other'),
        (3, 'n_tokens_batch = 644', 'n_tokens_batch = 600'),
        (4, 'slots_set=1 sampled_slots_set=1', 'slots_set=1 sampled_slots_set=0'),
    ]
    for i, (pos, old, new) in enumerate(mutations):
        modified = logs[:]
        if old not in logs[pos]:
            raise RuntimeError(f'missing marker in control {i}')
        modified[pos] = logs[pos].replace(old, new, 1)
        try:
            run(modified)
        except ValueError:
            continue
        raise RuntimeError(f'control {i} was accepted')
    print('original series accepted, rejected mutations', len(mutations))


if __name__ == '__main__':
    main()
