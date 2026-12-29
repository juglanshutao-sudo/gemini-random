# DepGraph Cycle CLI (`depgraph-cycle-cli--gem4c8d--p06`)

- **Batch**: `20261230-gem-4c8d` | **Slot**: `P06` | **Category**: `C` | **Status**: `已完成 (V3)`
- **Entrypoint**: `depgraph.py` | **Independent Reviews**: `1`

## Overview

Zero-dependency Python AST import graph scanner with dotted package paths, relative-import resolution, Tarjan SCC circular-dependency detection, fan-in/fan-out metrics, and Mermaid/JSON export.

## Real-Demand Evidence

Circular imports in growing Python monorepos cause runtime ImportError failures and brittle coupling; CI teams need a zero-dependency AST scanner with Tarjan SCC cycle detection and Mermaid export (cf. import-linter, pydeps, madge).

## References

- [pydeps — Python Module Dependency Graphs](https://github.com/thebjorn/pydeps)
- [import-linter — Architectural Import Contracts for Python](https://import-linter.readthedocs.io/)
- [Tarjan (1972) Depth-First Search and Linear Graph Algorithms](https://en.wikipedia.org/wiki/Tarjan%27s_strongly_connected_components_algorithm)

## V0–V3 Iteration & Independent Review Log

- **V0**: Initial architecture, claim registration on lab/coordination, and minimal runnable scaffold.
- **V1**: Complete core implementation, interactive UI/CLI, automated unit tests, and exploratory benchmarks.
- **V2**: Reviewer A verified Tarjan SCC exactness and caught MAJOR bugs in relative import resolution and cross-package __init__.py stem collisions; V2->V3 fixed with dotted relative module keys, full node.level relative import resolver, isolated Mermaid nodes, and regression tests.
- **V3**: Applied all Critical/Major fixes, full regression suite PASS (10/10 Python suites + 7/7 HTML node --check), catalog & compliance verified.
