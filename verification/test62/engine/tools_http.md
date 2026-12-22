# Synthetic HTTP history regression

Run from the repository root with a built Test62 CPU server and the pinned NemoChonk Jinja template used by the Test61/62 fixture workflows:

```sh
python verification/test38/fixture.py verification/test62/engine/tools_http.py SERVER_EXE TEMPLATE_JINJA
```

Python 3 with assertions enabled and the Python standard library are required. The fixture generates a tiny synthetic GGUF and uses a loopback server; no real weights, client session, MCP service, or external writes are used. The existing Test61 generator and Test38 temporary-directory wrapper are required. The server must include the Test62 `Q4R_HTTP62` rejection marker.

This sends old and grouped synthetic Studio #24800 pending-call shapes for one through five pending calls to `/apply-template`. The old shape must fail at two through five; the grouped shape must succeed at every count. A ten-round synthetic tool history must render, and its invalid trailing-assistant suffix must fail. A chat generation request with the invalid suffix must fail. Responses input uses its own `type=message` format; the current converter merges consecutive assistant items, so that request must succeed without a rejection marker. The script checks the marker counts by route and does not print prompts or raw logs.

This is a protocol regression, not a Studio integration, result-budget, tool-execution, persistence, MTP, GPU, or model-quality test. The full existing `verification/test62/template_http.py` and `verification/test61/native_calls.py` cover separate synthetic tool and interrupted-call behavior.
