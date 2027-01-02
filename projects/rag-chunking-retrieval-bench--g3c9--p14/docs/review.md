# Independent Adversarial Review — P14 (`rag-chunking-retrieval-bench--g3c9--p14`)

- **Reviewers**: 1 independent reviewer (Interactive/Systems Audit)
- **Audit Scope**: Implementation correctness, baseline fairness, edge-case counterexamples, and regression coverage.

## Key Findings (Wave 2 Audit)
1. `rrf_fuse()` fused zero-score documents, causing out-of-vocabulary queries to return spurious hits.
2. Regex tokenizer stripped `=`, `@`, and `.`, mangling technical identifiers like `fold=1`, `Recall@10`, and `.env.example`.
3. Dense baseline needed genuine low-rank truncated LSA (`dim=6`) rather than raw TF-IDF.

## V2 Remediation Applied
- Filtered `score <= 0` in `rrf_fuse()` so OOV queries return `[]`.
- Preserved `=`, `@`, `.` inside technical identifier tokens.
- Implemented genuine truncated LSA (`dim=6`) dense retriever and re-ran `results/metrics.json`.

## Post-Fix Verification
- Automated test suite (`python3 -m unittest discover -s tests -v`): **PASS**
- Visual check status: `not_applicable_cli`
