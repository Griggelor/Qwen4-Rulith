# Test63 mixed shadow verification

CPU **PASS**: `g++ -std=c++11 -Wall -Wextra -Werror -I research/test63/mix verification/test63/mix/test_mix.cpp -o <local-test-executable>` followed by the executable; `python verification/test63/mix/test_oracle.py`; `python verification/test63/mix/test_apply.py`. Paths are relative to the project root. C++ tests cover 1/2 MTP prefixes, hit/miss/agreement, lack of attestation, too-short history and scan window. The rational oracle covers forced correction, target-missing and disjoint support, identical distributions, EOS, tiny mass, and repeated ID at distinct conditional positions.

**PASS**: installer was run twice against copies of the reconstructed Test62 `speculative.cpp` and `.h` with unique anchors and identical outputs; synthetic fixture tests reject bad anchors without writes and check trailing field and LF bytes.

**PASS** for [Windows compilation and isolated CPU admission](../README.md). **NOT_RUN** for actual Nano HIP dispatch, complete sampler-chain oracle, exact RNG/seed and floating-point parity; boundary lifecycle and server integration; real-model accuracy/performance. The tests do not demonstrate any active mixed proposal or throughput gain.
