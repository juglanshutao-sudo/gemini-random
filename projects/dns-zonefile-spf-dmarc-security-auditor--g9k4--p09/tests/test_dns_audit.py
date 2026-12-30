import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from dns_audit import audit_zonefile


def test_insecure_zonefile():
    zone = """
$TTL 3600
* 300 IN A 1.2.3.4
blog 300 IN CNAME oldsite.github.io.
@ 300 IN TXT "v=spf1 include:a.com include:b.com include:c.com include:d.com include:e.com include:f.com include:g.com include:h.com include:i.com include:j.com include:k.com ptr +all"
@ 300 IN TXT "v=spf1 -all"
_dmarc 300 IN TXT "v=DMARC1; p=none"
"""
    ids = {f.rule_id for f in audit_zonefile(zone)}
    for exp in ["DNS001", "DNS002", "DNS004", "DNS005", "DNS006", "DNS008", "DNS010", "DNS011"]:
        assert exp in ids, f"Missing {exp} in {ids}"


def test_clean_zonefile():
    zone = """
@ 3600 IN TXT "v=spf1 include:_spf.google.com -all"
_dmarc 3600 IN TXT "v=DMARC1; p=reject; rua=mailto:dmarc@example.com"
"""
    assert audit_zonefile(zone) == []
