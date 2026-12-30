# Adversarial Review & Remediation Log — P16 (20261231-g26f)

- **Project**: `asn1-der-x690-tlv-wire-codec-engine--g26f--p16`
- **Independent Reviewers**: R5 (Systems & Interactive QA)
- **Status**: All P0/P1 findings remediated in V2 and re-verified in V3.

## Remediations Applied (V1 -> V2 -> V3)
- Added duplicate DER SET element rejection, safe tuple fallback for SETs containing unhashable SEQUENCE elements, negative OID arc rejection, and explicit rejection of unsupported high-tag-number (>= 31) encodings.
- Expanded negative security tests covering duplicate/unsorted SETs, non-zero BIT STRING unused bits, negative OID arcs, and high-tag inputs.

## Verification Evidence
- Unit tests (`python3 -m unittest discover -s tests -v`): **PASSED**
