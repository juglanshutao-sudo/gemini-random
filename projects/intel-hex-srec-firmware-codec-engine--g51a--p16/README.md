# Intel HEX (IHEX32) & Motorola S-Record (S19/S28/S37) Firmware Codec Engine

> Batch `20270102-g51a` · Slot `P16` · Category `G` · Status `V3`

Zero-dependency Python embedded firmware binary codec supporting full 32-bit Intel HEX (IHEX32/ELA/ESA) and Motorola S-Record (S0/S1/S2/S3/S7/S8/S9) encoding, decoding, checksum verification, and strict framing validation.

## Key Findings & Verification
- **Outcome**: Verified 32-bit IHEX and S-Record roundtrip encoding/decoding, checksum mismatch rejection, missing SREC terminator rejection, and trailing garbage rejection.
- **Automated Verification**: `3/3 unittest`
- **Adversarial Review & V2 Remediation**: Audited by R5 QA. V2 rejected empty SREC input, missing S7/S8/S9 terminators, truncated address records, IHEX ESA 16-bit/20-bit wraparound edge cases, and trailing garbage after EOF; 3/3 unit tests pass.

## Reference Projects & Gap Analysis
- **[bincopy (Erik Moqvist)](https://github.com/eerimoq/bincopy)**: bincopy is a full CLI suite; our compact engine focuses on strict framing/EOF/terminator validation and zero-dependency embeddability.
- **[python-intelhex](https://github.com/python-intelhex/intelhex)**: python-intelhex covers IHEX only; our codec handles both Intel HEX and Motorola S-Record with unified memory-map roundtrip testing.
- **[SRecord (Peter Miller)](https://srecord.sourceforge.net/)**: SRecord is a C++ binary tool; our pure-Python codec enforces strict SREC terminator, address-width, and IHEX post-EOF garbage rejection.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
