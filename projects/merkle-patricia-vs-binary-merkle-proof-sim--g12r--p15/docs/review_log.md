# Review & Remediation Log — P15 (merkle-patricia-vs-binary-merkle-proof-sim--g12r--p15)

- **Batch**: `20261230-g12r`
- **Review Coverage**: 1 independent reviewer (Interactive/Visual/Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_library`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Fixed BLOCKER missing HexaryMPT proofs by implementing prove() and verify() for both inclusion and non-inclusion with length-prefixed encoding and distinct None sentinel.
- Fixed SparseMerkleTree truncated-key collision vulnerability and O(N) _node_hash scan via (full_key_hash, val) leaves + incremental O(depth) cache, and fixed BinaryMerkleTree odd-leaf duplication collision.

## Post-Remediation Verification

All V2 Merkle tests PASS: BinaryMerkleTree prevents odd-leaf duplication root collisions, SparseMerkleTree detects truncated-key slot collisions at depth=12 and verifies inclusion/non-inclusion in O(depth), and HexaryMPT proves/verifies both inclusion and non-inclusion against the root.
