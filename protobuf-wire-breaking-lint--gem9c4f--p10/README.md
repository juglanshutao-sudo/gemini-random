# P10 — Offline Protocol Buffers (.proto) Wire-Compatibility & Breaking-Change Diff CLI

- **Project ID**: `protobuf-wire-breaking-lint--gem9c4f--p10`
- **Batch**: `20261230-gem-9c4f` | **Category**: `D` | **Status**: `已完成 (V3)`
- **Entrypoint**: `proto_diff.py` | **Independent Reviews**: `1`
- **Real-Demand Evidence**: Microservice teams evolving gRPC/Protobuf schemas in CI need lightweight offline wire-breaking checks (package changes, unreserved field removals, incompatible wire types, singular/repeated flips, enum/RPC removals) without requiring full protoc descriptor builds.

## Overview
Zero-dependency .proto schema diff CLI with string-safe comment stripping, balanced-brace nested message/enum parsing, map<K,V> and reserved-to-max range support, and varint enum wire-compatibility rules.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: Independent Reviewer C found CRITICAL bugs: comment stripper destroyed 'http://' inside string literals, [^{}]* dropped outer fields on nested messages, and map<K,V> misparsed; plus MAJOR bugs on 'reserved 1 to max', 'to' matching 'token', and enum<->int32 wire compatibility.
- **V3 (Fixes & Regression)**: Rewrote comment stripper to preserve strings, implemented balanced-brace nested message/enum parser with map<K,V> support, range-tuple reserved-to-max checking, and enum varint compatibility; self-test 2/2 PASS.

## Authoritative References
- [Protocol Buffers Encoding & Wire Compatibility Guide](https://protobuf.dev/programming-guides/encoding/)
- [Protocol Buffers Best Practices — Updating a Message Type](https://protobuf.dev/programming-guides/proto3/#updating)
- [Buf Breaking Change Detection Rules Reference](https://buf.build/docs/breaking/rules/)
