"""Run after compiling expert54_control.cpp; argument is the executable path."""
import os
import subprocess
import sys

base = {k: v for k, v in os.environ.items() if not (k.startswith('Q4R_N5_') or k in (
    'Q4R_NANO_PAIR54', 'NEMO_MMQ_PAIR', 'NEMO_MMQ_COMPACT', 'FORK_COMPACT_J'))}
cases = [({}, 512, 0), ({'Q4R_NANO_PAIR54': '1'}, 16, 0),
         ({'Q4R_NANO_PAIR54': '1'}, 17, 1), ({'Q4R_NANO_PAIR54': '1'}, 2048, 1),
         ({'Q4R_NANO_PAIR54': '1'}, 2049, 0), ({'Q4R_NANO_PAIR54': 'true'}, 512, 0),
         ({'Q4R_NANO_PAIR54': '1', 'NEMO_MMQ_PAIR': '0'}, 512, 0),
         ({'Q4R_NANO_PAIR54': '1', 'NEMO_MMQ_COMPACT': '0'}, 512, 0),
         ({'Q4R_NANO_PAIR54': '1', 'FORK_COMPACT_J': '64'}, 512, 0),
         ({'Q4R_NANO_PAIR54': '1', 'Q4R_N5_LAYOUT': 'compact'}, 512, 0)]
for settings, rows, expected in cases:
    subprocess.run([sys.argv[1], str(rows), str(expected)], env={**base, **settings}, check=True)
print('PASS: 10 option and boundary cases')
