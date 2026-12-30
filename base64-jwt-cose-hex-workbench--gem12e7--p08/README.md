# P08 · Offline Binary Encoding, Hexdump, Base64URL & Checksum Workbench

- **Project ID**: `base64-jwt-cose-hex-workbench--gem12e7--p08`
- **Batch**: `20261230-gem-12e7` | **Category**: `C (工程审计与开发工具)` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html` | **Independent Reviews**: `1`
- **Real-Demand Evidence**: Security engineers and backend developers frequently avoid pasting sensitive tokens, binary payloads, or keys into third-party online Base64/Hex/SHA-256 converters due to data-exfiltration risk and require a 100% offline browser workbench.

## Overview
100% browser-local binary encoding workbench converting between UTF-8, strict RFC 4648 Base64/Base64URL, and Hexadecimal with canonical 16-byte hexdump, IEEE 802.3 CRC-32, and WebCrypto SHA-256 digests.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 176 prior projects; registered on `lab/coordination`.
- **V1**: Implemented `index.html` and passed automated self-tests / baseline verification.
- **V2**: Completed 1 independent read-only subagent review(s).
- **V3**: Added full HTML metacharacter escaping (&, <, >, ", '); enforced strict RFC 4648 Base64/Base64URL validation rejecting mixed alphabets and len % 4 == 1; rejected non-hex garbage characters in Hex mode instead of silently stripping them.

## Authoritative References
- [RFC 4648 — The Base16, Base32, and Base64 Data Encodings](https://datatracker.ietf.org/doc/html/rfc4648)
- [W3C Web Cryptography API (SubtleCrypto.digest)](https://www.w3.org/TR/WebCryptoAPI/)
- [GCHQ CyberChef — The Cyber Swiss Army Knife](https://github.com/gchq/CyberChef)
