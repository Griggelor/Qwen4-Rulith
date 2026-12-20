# Pre-Test44 research checks

[Results, sources and limitations](../../docs/TEST44_ANALYSE.md). Developer checks only. Test43 remains the current Studio package. These checks do not start a GPU, load model weights or require user logs.

Use the engine source trees from [Rulith 0.9.0](https://github.com/rulith-dev/llama.cpp/tree/a789d30647934854d4c35743a88fe3278cea4937) and [0.10.0](https://github.com/rulith-dev/llama.cpp/tree/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944) with Git blob line endings. `STAGE` must denote the Windows [Test43](../../docs/TEST43.md) source tree after staging. Preserve its exact bytes. `OUTER40` and `OUTER43` denote the original GitHub downloads. Run from the repository root with Python 3, Git and GNU C++17. Only the optional catalog check uses Python msgpack, tested with 1.2.4.

```sh
python3 -B verification/analysis44/budget.py
python3 -B verification/analysis44/integration.py "$BASE" "$NEW" "$STAGE"
python3 -B verification/analysis44/archive.py "$OUTER43" "$OUTER40"
python3 -B verification/analysis44/compare.py "$STAGE"
g++ -std=c++17 -Wall -Wextra -Werror -O3 -ffp-contract=off -fsanitize=undefined -fno-sanitize-recover=all verification/analysis44/residual.cpp -o residual-check
./residual-check
```

- [budget.py](budget.py) uses the historical single-slot observations and Test41's projection model. The two-slot estimate applies to graph input buffers. The server still handles a single sequence. The proposed position layout uses separate key and query vectors per mask. This is a payload calculation.
- [integration.py](integration.py) verifies the common paths, normalizes CRLF only after checking hashes and invokes `git merge-file -p --diff3` on temporary copies. [overlap.json](overlap.json) contains the intersection of 76 changed upstream paths and 91 Test43 staged records. The three fields per path are the 0.9.0 Git blob ID or null, the SHA-256 from the [0.10.0 distribution](https://github.com/rulith-dev/rulith-inference/blob/6e7df9112413385732abebf101c7328094e6166d/bootstrap/UPSTREAM.json) and the SHA-256 of Test43. Two independent additions count separately. A clean textual merge is no evidence of semantic compatibility.
- [archive.py](archive.py) verifies package hashes, diagnostic strings and the Tensile FP32 transposed-A, normal-B catalogs. It compares libraries across both packages. No code object is executed.
- [compare.py](compare.py) extracts the actual dense mask loop and the sliding-window predicate, then compiles them against small stubs in [compare.cpp](compare.cpp). It checks the only two half-precision values on this causal path, positive zero and negative infinity, against the positional representation. It exercises padding, foreign slots, offsets, shuffled cells, repeated positions, window edges and variable tails. The test only addresses visibility for one text sequence. It omits attention arithmetic, device transfers and graph lifetime.
- [residual.cpp](residual.cpp) checks scalar read, retention mixing and write for two layouts, with diagonal and dense test matrices, including non-symmetric mixes. A separate accumulation-order test uses explicit FMA and an FP64 oracle. It models the arithmetic and indexes independently. It cannot reproduce the actual rocBLAS reduction order. The numerical tolerance applies only to these bounded inputs.
