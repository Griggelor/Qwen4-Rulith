# Muse global mask experiment

`Q4R_MUSE_MASK44=1` opts into a single HIP/CUDA-backend, causal, Flash Attention, single-sequence Muse text graph. The base cache provides physical-cell positions, using `-1` for empty or foreign cells, followed by query positions. An explicitly tagged operation expands these positions to one F16 mask on that backend; SWA remains dense. The graph reuses the expanded base mask across global layers. Graph reuse checks both dimensions and eligibility. Other graphs retain the existing dense input.

The full-cache scheduler reservation still includes one device F16 global matrix at maximum width and batch size. It does not reserve the global dense host input for an eligible graph. This is not a claim about total resident memory: shared-memory devices, backend copies, fallback graphs, and runtime graph reallocations require measurement. Ineligible graphs can grow the scheduler's host buffers later.

Local checks:

- PASS: C/C++ syntax-only compilation of the modified core and CPU source files.
- PASS: `verification/test44/mask44_cpu.sh /path/to/merged` exercises the actual tagged CPU operator with reordered positions, holes, exact causal boundaries, and three workers. Its link stubs are used only for code paths outside the exercised tagged operation.
- NOT_RUN: HIP/CUDA compilation, dispatch and comparison of F16 mask bits, graph reservation and reuse, real model logit parity and memory measurement. These are required before promotion.

Test on the target with the opt-in both disabled and enabled, comparing global mask bits and logits across prefill, decode, cache reuse, shifts and holes; also test embeddings, multi-sequence, non-causal, CPU and non-Flash fallbacks. Measure scheduler host and device reservation separately and process/system peak memory at short and long occupied contexts. No performance or memory saving is asserted without those measurements.
