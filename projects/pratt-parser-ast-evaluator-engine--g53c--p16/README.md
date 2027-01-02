# Pratt Top-Down Operator Precedence Parser, AST Serializer & Safe Evaluator Engine

- **批次 / 槽位**: `20270102-g53c` / `P16`
- **类别**: `G` (交互式 Canvas / 基础系统引擎)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `2/2 unittest (-W error::ResourceWarning)`

## 项目简介
Zero-dependency Pratt parser and AST evaluator supporting right-associative exponentiation, unary precedence, short-circuit comparisons/ternary/functions, S-expression/JSON AST serialization, and strict real-valued finite-math safety guards.

## 核心发现与工程亮点
Parses complex nested expressions into inspectable ASTs with exact operator binding power while blocking complex-number leaks ((-2)^0.5), int/float inconsistencies on //, non-finite OverflowError/NaN/Inf outputs, and function arity mismatches.

## 真实优秀参照项目与差距分析
- **[Pratt (1973) Top Down Operator Precedence](https://doi.org/10.1145/512927.512931)** — 差距分析：Foundational paper without modern Python AST serializer and safe math evaluator.
- **[Crafting Interpreters — Pratt Parsing (R. Nystrom)](https://craftinginterpreters.com/compiling-expressions.html)** — 差距分析：Tutorial walkthrough in C/Java rather than standalone Python AST + safe evaluator library.
- **[simpleeval (Python)](https://github.com/danthedeckie/simpleeval)** — 差距分析：Wraps Python's ast.parse rather than implementing an independent Pratt parser from scratch.

## 独立审查与 V2 修复摘要
R5 caught (-2)^0.5 complex return, // int return, OverflowError/non-finite leaks, .5/1. float literals, and arity TypeError; V2 hardened lexer and evaluator with strict finite real-number semantics (2/2 unittest).

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
