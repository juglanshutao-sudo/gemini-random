import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from dns_audit import audit_zonefile


def test_v2_multiline_spf_subdomain_and_dkim_pct0():
    zone = """
@ 300 IN TXT (
    "v=spf1 ip4:0.0.0.0/0 "
    "-all"
)
mail 300 IN TXT "v=spf1 -all"
sel._domainkey 300 IN TXT "v=DKIM1; p=AAAA"
_dmarc 300 IN TXT "v=DMARC1; p=reject; pct=0; rua=mailto:a@b.com"
"""
    ids = {f.rule_id for f in audit_zonefile(zone)}
    assert "DNS003" not in ids  # Multiline root SPF parsed!
    assert "DNS004" not in ids  # Subdomain mail SPF is distinct from root!
    for exp in ["DNS006", "DNS008", "DNS009"]:
        assert exp in ids, f"Missing {exp} in {ids}"


def test_clean_zonefile():
    zone = '@ 3600 IN TXT "v=spf1 include:_spf.google.com -all"\n_dmarc 3600 IN TXT "v=DMARC1; p=reject; rua=mailto:dmarc@example.com"\n'
    assert audit_zonefile(zone) == []
