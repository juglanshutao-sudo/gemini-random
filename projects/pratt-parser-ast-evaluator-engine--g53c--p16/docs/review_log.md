# Review Log — P16 (`20270102-g53c`)

## Independent Adversarial Review (R5)
- **[P1]** `(-2)^0.5` returned a Python `complex` instead of raising `EvalError`; `//` returned `int`; `OverflowError` and `nan`/`inf` leaked; `.5` and `1.` float literals failed to lex; wrong function arity leaked raw `TypeError`.

## V2 Remediation & Verification
- Upgraded lexer to support `.5` and `1.` float literals; enforced finite real-float results in evaluator (blocking complex, `nan`, `inf`, `OverflowError`, and wrapping arity errors into `EvalError`).
- Passed 2/2 unittests (`-W error::ResourceWarning`).
