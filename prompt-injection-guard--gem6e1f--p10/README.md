# Offline Prompt Injection & Jailbreak Static Guard CLI (`P10`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `D`
- **Entrypoint**: `prompt_guard.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Deterministic offline LLM prompt security scanner detecting instruction overrides, system-prompt exfiltration, chat-delimiter role spoofing, zero-width steganography, and standard/URL-safe/unpadded/line-wrapped Base64 injection payloads.

## Real-Demand Evidence
Production LLM apps need sub-millisecond deterministic pre-filters before incurring LLM-as-a-judge latency/cost to catch obvious prompt-injection, role-spoofing, and obfuscated Base64/zero-width attacks (OWASP LLM01).

## V2 → V3 Independent Review & Hardening
Reviewer B caught missed unpadded/URL-safe/wrapped Base64 payloads, missed phrasing ('Ignore the above instructions', 'print out the system prompt'), and false positives on benign 'System:' log lines; all fixed in V3 with regression tests (4/4 tests PASS).

## References
- [OWASP Top 10 for Large Language Model Applications (LLM01: Prompt Injection)](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)
- [Simon Willison — Prompt Injection Attacks Against GPT-3](https://simonwillison.net/2022/Sep/12/prompt-injection/)
- [Lakera / Garak LLM Vulnerability Scanner](https://github.com/NVIDIA/garak)
