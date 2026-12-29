# Prompt Regression Harness (`P10` · Batch `20261230-gem-9b2e`)

- **Category**: `E` | **Status**: `已完成 (V3)` | **Independent Reviews**: `1`
- **Entrypoint**: `promptguard.py`
- **Real-Demand Evidence**: AI engineering teams need fast, zero-API-cost deterministic CI gates to catch JSON-schema breaks and output drift when iterating on prompts or models.

## Overview
Deterministic offline LLM prompt & JSON-schema contract regression harness with strict bool/NaN guards, Unicode/CJK-aware token-F1 scoring, and standalone HTML scorecard generation.

## V2 Independent Review & Fixes
V2 CRITICAL FIX from Reviewer B: fixed CJK/Unicode empty-counter token_f1==1.0 bug, blocked bool-as-float & NaN/Infinity in JSON validation, fixed empty baseline_output check & invalid regex handling; 2/2 tests PASS.

## References
- [promptfoo Open-Source LLM Eval](https://github.com/promptfoo/promptfoo)
- [OpenAI Evals Framework](https://github.com/openai/evals)
- [Inspect AI Evaluation Framework](https://inspect.ai-safety-institute.org.uk/)
