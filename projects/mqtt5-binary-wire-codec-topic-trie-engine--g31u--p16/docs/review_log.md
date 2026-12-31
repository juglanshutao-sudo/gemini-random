# Adversarial Review & V2 Remediation Log — P16 (`mqtt5-binary-wire-codec-topic-trie-engine--g31u--p16`)

- **Batch**: `20261231-g31u`
- **Reviewers**: 1 independent Systems & Interactive QA reviewer (R5)
- **Visual Verification**: `not_applicable_cli_engine`

## V1 -> V2 Remediation Summary
Rejected reserved QoS=3, QoS=0 DUP=1, empty/wildcard PUBLISH topics, empty topic filters, and non-canonical varints; added strict bounds checks; changed `user_properties` to `List[Tuple[str, str]]` preserving duplicate keys; added standard properties `0x01`, `0x02`, `0x03`, `0x08`, `0x09`.

## V2 Verification Results
- **Tests**: 3/3 `unittest` verifying round-trip multi-user & standard properties, malformed frame rejection, and `$SYS` trie isolation.

## Environment Disclosures
- `completed_local_pending_remote_push`: No GitHub PAT is configured in the sandbox; full multi-branch repository archive delivered locally for one-line push.
- Headless Chromium is unavailable in the sandbox (`blocked_by_sandbox_chromium_zygote`); all 4 Exploration R&D `assets/benchmark.png` charts were directly visually inspected in V1 and V2, and Web UIs were validated via `node --check web/app.js` and Python `unittest`.
