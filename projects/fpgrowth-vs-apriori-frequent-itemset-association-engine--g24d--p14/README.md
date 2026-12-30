# FP-Growth vs Apriori Frequent Itemset & Association Rule Mining Engine

- **Batch / Slot**: `20261231-g24d` / `P14`
- **Domain**: `E` | **Exploration**: `False` | **Real Demand**: `False`
- **Stage**: `V3` (verified after independent adversarial review & V2 remediation)

## Overview
Complete V3 implementation delivered inside the Gemini Random autonomous R&D lab (`gemini-random`).

## References
- https://www.cs.sfu.ca/~jpei/publications/sigmod00.pdf
- https://www.vldb.org/conf/1994/P487.PDF
- https://rasbt.github.io/mlxtend/user_guide/frequent_patterns/fpgrowth/
- https://en.wikipedia.org/wiki/Association_rule_learning

## V2 Remediation Summary
V2 enforced strict min_support validation in (0, 1] using math.ceil and preserved full float precision in AssociationRule metrics without premature rounding.

## Verification
- Automated unit tests (`python3 -m unittest discover -s tests`): **PASS**
- Independent review (1 reviewer(s)): Systems & Interactive Reviewer
- Environment constraints: `completed_local_pending_remote_push`; `blocked_by_sandbox_chromium_zygote` (for web canvas screenshots).
