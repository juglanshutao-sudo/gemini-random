# Merkle Patricia Trie vs Binary Merkle vs Sparse Merkle Proof Simulator

- **批次 / 槽位**: `20261230-g12r` / `P15`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/merkle_lab.py`
- **独立评审**: 1 独立评审 (Interactive/Visual/Systems)
- **视觉复验**: `not_applicable_library`

## 项目简介

Cryptographic commitment & proof simulator comparing RFC-6962-style Binary Merkle Trees, collision-safe cached Sparse Merkle Trees, and Hexary Merkle Patricia Tries with full inclusion and non-inclusion proof verification.

## 核心机制

HexaryMPT.prove(key) and HexaryMPT.verify(key, val, proof, root) supporting both inclusion and non-inclusion proofs with length-prefixed node encoding, SparseMerkleTree full-key-hash leaf verification + O(depth) cached path updates, and BinaryMerkleTree odd-node promotion + leaf_count root commitment.

## V2–V3 实测结果与验收结论

All V2 Merkle tests PASS: BinaryMerkleTree prevents odd-leaf duplication root collisions, SparseMerkleTree detects truncated-key slot collisions at depth=12 and verifies inclusion/non-inclusion in O(depth), and HexaryMPT proves/verifies both inclusion and non-inclusion against the root.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER missing HexaryMPT proofs by implementing prove() and verify() for both inclusion and non-inclusion with length-prefixed encoding and distinct None sentinel.
- Fixed SparseMerkleTree truncated-key collision vulnerability and O(N) _node_hash scan via (full_key_hash, val) leaves + incremental O(depth) cache, and fixed BinaryMerkleTree odd-leaf duplication collision.

## 参考项目与文献

- https://people.eecs.berkeley.edu/~raluca/cs261-f15/readings/merkle.pdf
- https://ethereum.org/developers/docs/data-structures-and-encoding/patricia-merkle-trie/
- https://ethereum.github.io/yellowpaper/paper.pdf
- https://www.semanticscholar.org/paper/Efficient-Sparse-Merkle-Trees-Caching-Strategies-Dahlberg-Pulls/e15375dfab5ba22a40731640af79da571b9ab363
- https://github.com/celestiaorg/smt
