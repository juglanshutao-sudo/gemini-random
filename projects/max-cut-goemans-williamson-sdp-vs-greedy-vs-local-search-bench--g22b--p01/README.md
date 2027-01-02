# Max-Cut: GW-SDP vs Greedy vs 1-Flip Local Search Bench

- **Batch**: `20261230-g22b` | **Slot**: `P01` | **Domain**: `F` | **Status**: `V3`
- **Type**: Exploration R&D
- **Remote Push**: `completed_local_pending_remote_push`

## Verified References
- https://math.mit.edu/~goemans/PAPERS/maxcut-jacm.pdf
- https://optimization-online.org/wp-content/uploads/2001/03/296.pdf
- https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.approximation.maxcut.one_exchange.html

## Verification
- Automated unit tests (`python3 -m unittest discover -s tests -p "test_*.py"`): **PASS**
- Independent adversarial review & V2 remediation logged in `docs/review_log.md`.
