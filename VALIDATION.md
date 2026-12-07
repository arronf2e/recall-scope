# Validation

Checked 2026-12-07. These are direct-mode results with mocks, not studionet receipts.

```text
pytest -q
60 passed in 1.21s
```

```text
genvm-lint check contracts/recall_scope.py
✓ Lint passed (3 checks)
✓ Validation passed
  Contract: RecallScope
  Methods: 16 (8 view, 8 write)
```

`node deploy/deploy.mjs` printed `"address": "PENDING"` and `"broadcast": false`. It did not import genlayer-js and did not broadcast.

Compatibility probe the same day: `genlayer-test` 0.30.2 with `genlayer-py` 0.19.2 and `GENVM_VERSION=v0.3.0-rc7` failed to load a contract on runner `py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`. The runner standard library raised `DecodingError: unexpected end of memory`. This package stays on genlayer-test 0.29.2.
