# RecallScope

RecallScope is a product-recall in-scope attestation. An owner or registrar pins a product identity. A later call reads one bulletin and records whether that bulletin covers the pin.

The disposition is deterministic Python. The contract does not pay anyone, and it does not decide that a product is unsafe beyond the words of the bulletin. It is not a general fact checker, not an incident or uptime window, not a CVE or package advisory, and not a proof-of-reserves or price oracle.

Every bulletin in `examples/` and in the tests is a constructed fixture. None of them is a real recall.

## Studio address

Deployed on GenLayer Studio (studionet):
[`0x6e169ed9ABEE64369f866B00Dcd3cbd75142795f`](https://explorer-studio.genlayer.com/address/0x6e169ed9ABEE64369f866B00Dcd3cbd75142795f).
The deploying account is `0xEf047a1fEbD27E18CA8EF7Ab2C1f3f91B0d733a3`. Constructor arguments were `[]`. Transaction hashes are in `deploy/address.json`.

The studionet example pinned `kettle-4b` and attested constructed bulletins only. Attestation 1 against `examples/kettle-bulletin.txt` settled as `in_scope`. Attestation 2 against a constructed different-SKU bulletin settled as `out_of_scope` (`sku` excluded). Neither bulletin is a real recall.

## Consensus

`attest_url` and `attest_text` run `gl.vm.run_nondet_unsafe`. They do not use `strict_eq`.

1. The leader fetches the https URL, or rereads the stored body. The validator does the same fetch or the same reread. It does not trust the leader's copy of the page.
2. A model call may point at spans. A span is kept only when it is a verbatim substring of the visible bulletin. An invented span is dropped. The stored quote for each slot is the sentence the scanner already classified, so two readers of the same body agree even when their models highlight different substrings.
3. The validator accepts the leader only when disposition, reason, identifier classes, markets, matched and excluded class names, and quoted spans equal its own reading, every stored quote is a substring of the body it read, and each quote classifies the same way on its own.
4. After that result returns, `require_consistent` recomputes the disposition from the agreed classes. The transaction reverts if the stored disposition does not follow.

A validator that only checks the shape of the leader output is not used here.

Visible text is the bulletin after scripts, styles, and tags are removed. Both sides classify that text.

## Dispositions

Closed recall cues: `recall` / `recalled`, `withdrawal` / `withdrawn`, `safety notice`, `consumer warning`. A cue inside a short negation window (`not a recall`) does not count.

- `in_scope` — the bulletin is a recall or safety notice, and quote-grounded spans match the brand tokens, every pinned model or SKU, the lot if one was pinned, and the market if one was pinned. A global bulletin covers a pinned country market. A pinned market of `global` is covered only by global wording.
- `out_of_scope` — the document is a recall for the same brand, but a listed model, SKU, lot, or market excludes the pin.
- `incomplete` — it is not clearly a recall, a required identifier is missing or unparseable, a magnitude is the only signal, or a quote cannot be grounded.

Identifier comparison case-folds and ignores hyphens, underscores, and spaces, so `XR-100`, `XR 100`, and `XR100` match, and `XR-1000` does not. A lot matches an exact token (`4B`, `4-B`) or a clearly bounded range: an integer span of at most 50 (`lots 100-105`) or a single-letter span with a shared prefix (`Lot 4A through 4C`). Hedge words (`about`, `and similar`, `onwards`) and wider spans are unparseable and are not expanded. Markets are the closed set `US`, `EU`, `UK`, `CA`, `AU`, `JP`, and `global`.

If an as-of date is pinned, a quote must contain that date as `YYYY-MM-DD` or as an unambiguous month-name form (`March 1, 2026`).

## State

One deployment is a registry.

| Field | Role |
| --- | --- |
| `owner` | Deployer. Pause, and grant or remove registrars. |
| `registrars` | Up to 8 extra accounts. Owner and registrars pin, store text, close, and void. |
| `subjects` | Up to 32 pinned products. Append-only ids. |
| `texts` | Up to 32 stored bulletins, each at most 12,000 characters. |
| `attestations` | Append-only. At most 8 per subject. Void marks a row without deleting it. |
| `paused` | Blocks pin, store, attest, close, and void. |

`pin_subject` requires a brand and at least one of model or SKU. Lot, market, and as-of are optional. Anyone may attest an open subject. Closing a subject stops new attestations.

## Usage

Direct-mode tests, from this directory, with the pins in `requirements.txt`:

```bash
pip install -r requirements.txt
pytest -q
genvm-lint check contracts/recall_scope.py
```

`tests/runtime_cache.py` seeds `genvm-runners-all.tar.xz` from GenVM tag `v0.3.0-rc7` under the filename genlayer-test 0.29.2 expects.

Dry-run deploy and demo. Neither broadcasts:

```bash
node deploy/deploy.mjs
node deploy/demo.mjs
```

Studio writes, once an operator has deployed and filled the address:

1. `pin_subject(subject_id, brand, model, sku, lot, market, as_of)`
2. `submit_text(text_id, body)` or skip this and pass an https URL
3. `attest_text(subject_id, text_id)` or `attest_url(subject_id, url)`
4. `latest_attestation(subject_id)`

Empty strings omit optional pin fields.

## Pinned toolchain

Checked on 2026-12-07.

| Piece | Pin |
| --- | --- |
| Runner | `py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6` |
| genlayer-test | 0.29.2 |
| genlayer-py | 0.16.3 |
| genvm-linter | 0.11.0 |
| pytest | 8.3.5 |
| genlayer-js | 2.2.0 (deploy helper only) |

The developer docs still publish that runner hash. PyPI's latest `genlayer-test` is still 0.30.2, which depends on `genlayer-py>=0.19.2,<0.20`. A direct-mode load of a one-method contract with 0.30.2 and `GENVM_VERSION=v0.3.0-rc7` failed inside this runner's standard library (`11rhn002yfajawsz7fai6mykznbxkxs6l91iskj5cm82c92qhy3v`) with `DecodingError: unexpected end of memory`. `sdk.genlayer.com/main` is still GenVM v0.6.0-rc13. `genlayer-py` 0.20.0rc1 (2026-12-01) is a release candidate and is outside 0.30.2's dependency range. This package stays on the documented runner.

`genvm-lint` reports that `1zr6nqk597d97kg0dyxg0shhrykx5v02zjgnyrajapy4wlqvfvwh` is newer inside the same bundle. That note is informational. The contract keeps the hash in the current developer docs.

## Limitations

- One bulletin per attestation. There is no cross-bulletin quorum.
- Brand tokens must sit in one sentence. A brand split across sentences is not grounded.
- Lot ranges are a small closed grammar. Mixed language such as "lots 100-105 and similar" is incomplete rather than a guess.
- Market names are a fixed list, not a geography parser. `CA` is Canada, not California.
- The public-suffix list is not used here. URL checks only require https, a hostname, and no IP literal.
- A stored body is whatever the staff account submitted. Validators reread that body; they do not prove a URL served it. `attest_url` is the path that fetches.
- An unreadable URL is stored as `incomplete` / `bulletin unreadable`. It does not revert.
- Direct-mode tests mock the web and the model. They are not studionet results.
- The registry caps are small on purpose: 32 subjects, 32 texts, 8 attestations per subject, 8 registrars.

## Tests

`pytest -q` in this directory: 60 passed. `genvm-lint check contracts/recall_scope.py`: lint passed, validation passed. See `lint.txt`. Re-run on the operator box on 2026-12-07: 60 passed in 19.74s; lint and validation passed (16 methods).
