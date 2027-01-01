# RFC 4226 HOTP & RFC 6238 TOTP Multi-Hash OTP Engine + otpauth:// URI Builder

> Batch `20270102-g51a` · Slot `P14` · Category `E` · Status `V3`

Zero-dependency Python cryptographic OTP engine implementing RFC 4226 HOTP, RFC 6238 TOTP (SHA-1/SHA-256/SHA-512), constant-time verification with skew window, Base32 secret encoding, and otpauth:// URI generation.

## Key Findings & Verification
- **Outcome**: 100% pass across all 10 RFC 4226 HOTP vectors and all 18 RFC 6238 TOTP vectors (SHA-1, SHA-256, SHA-512).
- **Automated Verification**: `2/2 unittest (28 RFC vectors)`
- **Adversarial Review & V2 Remediation**: Audited by R5 QA. V2 fixed verify_totp TypeError on non-string/non-ASCII code, added t0 parameter & negative/bool guards, uint64 counter overflow check, and build_otpauth_uri validation; 2/2 unit tests pass.

## Reference Projects & Gap Analysis
- **[RFC 6238 TOTP Specification](https://datatracker.ietf.org/doc/html/rfc6238)**: Specification defines test vectors only; our engine passes all 18 official SHA-1/256/512 test vectors with hardened input validation.
- **[PyOTP](https://github.com/pyauth/pyotp)**: PyOTP is a general library; our zero-dependency engine adds explicit uint64 counter overflow guards, non-ASCII code safety, and negative t0 rejection.
- **[RFC 4226 HOTP Specification](https://datatracker.ietf.org/doc/html/rfc4226)**: Our implementation passes all 10 official RFC 4226 Appendix D HOTP vectors alongside constant-time `hmac.compare_digest` verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
