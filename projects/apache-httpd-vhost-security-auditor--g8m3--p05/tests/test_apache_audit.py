import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from apache_audit import audit_apache_config


def test_v2_line_continuation_anull_negation_and_hsts_unset():
    # Hardened suite with !aNULL:!eNULL:!MD5 must NOT trigger APD009
    clean = """
ServerTokens Prod
ServerSignature Off
TraceEnable Off
<VirtualHost *:443>
    ServerName ok.example.com
    SSLEngine on
    SSLProtocol -all +TLSv1.2 +TLSv1.3
    SSLCipherSuite HIGH:!aNULL:!eNULL:!MD5:!RC4
    Header always set Strict-Transport-Security "max-age=63072000"
</VirtualHost>
"""
    assert audit_apache_config(clean)["finding_count"] == 0

    # Backslash continuation + Header unset HSTS must be caught
    evasive = """
ServerTokens Prod
ServerSignature Off
TraceEnable Off
<VirtualHost *:443>
    ServerName bad.example.com
    SSLEngine on
    SSLProtocol \\
        all
    SSLCipherSuite \\
        HIGH:-RC4:RC4
    Header unset Strict-Transport-Security
</VirtualHost>
"""
    ids = {f["rule_id"] for f in audit_apache_config(evasive)["findings"]}
    assert {"APD008", "APD009", "APD012"}.issubset(ids), ids
