#!/usr/bin/env python3
"""Static integration contracts; device-level parity remains required."""
from pathlib import Path
import os

root = Path('work/rulith/src/llama.cpp')
source = Path(os.environ.get('Q4R_DUAL_SOURCE', root))
c = (source / 'common/speculative.cpp').read_text()
h = (source / 'common/speculative.h').read_text()
s = (source / 'tools/server/server-context.cpp').read_text()
assert '541f4d6ee230747a34d4a2c6890e6e08cc8b19c461226dc1829701a544e46e8a' in s
assert 'q4r_dual_flash && params_base.speculative.draft.n_min>1' in s
assert '!flash_family_ && window == 2048' in c
assert '65d12cda9c658a7cb6f63abf0bc73ade5c33b4f8511161a8a203dabfa5bf8f8c' in s
assert 'Q4R_DMTP_EXPERIMENT' in s and 'Q4R_DMTP_DFLASH_MODEL' in s
assert 'common_speculative_q4r_flash45(dflash_.get())' in c
assert 'const int32_t taps_flash[]={6,16,26,36,46}' in c
assert 'propose_external' in c and 'propose_external' in h
assert 'proposal_rows_.insert(proposal_rows_.end(), candidate.begin(), candidate.end())' in c
assert 'dictionary ? q4r_dual->propose_external' in s
assert 'if (dictionary) q4r_dual_controller.discard(ticket)' in s
assert 'q4r_dual_flash ? 3 : 7' in s
print('dual static contracts PASS')
