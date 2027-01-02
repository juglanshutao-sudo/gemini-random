# ASN.1 DER (ITU-T X.690) Strict Canonical TLV Wire Codec Engine

**Batch**: `20261231-g26f` | **Slot**: `P16` | **Domain**: `G` | **Category**: `systems` | **Status**: `V3`

## Overview
Zero-dependency strict ITU-T X.690 ASN.1 DER encoder and decoder supporting Universal tags (BOOLEAN, INTEGER, BIT STRING, OCTET STRING, NULL, OID, UTF8String, SEQUENCE, SET) with strict rejection of non-canonical BER encodings.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R5 (Systems & Interactive QA)

- Added duplicate DER SET element rejection, safe tuple fallback for SETs containing unhashable SEQUENCE elements, negative OID arc rejection, and explicit rejection of unsupported high-tag-number (>= 31) encodings.
- Expanded negative security tests covering duplicate/unsorted SETs, non-zero BIT STRING unused bits, negative OID arcs, and high-tag inputs.

## Verified References
- [ITU-T Recommendation X.690 (ASN.1 Encoding Rules: BER, CER, DER)](https://www.itu.int/rec/T-REC-X.690)
- [Let's Encrypt — A Warm Welcome to ASN.1 and DER](https://letsencrypt.org/docs/a-warm-welcome-to-asn1-and-der/)
- [Wikipedia — X.690](https://en.wikipedia.org/wiki/X.690)
- [IETF RFC 5280 — Internet X.509 Public Key Infrastructure Certificate and CRL Profile](https://datatracker.ietf.org/doc/html/rfc5280)
