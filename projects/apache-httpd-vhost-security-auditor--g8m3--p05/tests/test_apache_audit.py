import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from apache_audit import audit_apache_config

BAD_CONF = """
ServerTokens Full
TraceEnable On
<Directory />
    Require all granted
    Options Indexes FollowSymLinks
    AllowOverride All
</Directory>
<VirtualHost *:443>
    ServerName app.example.com
    SSLEngine on
    SSLProtocol all -SSLv2
    SSLCipherSuite HIGH:RC4
    ProxyRequests On
    <LocationMatch "^/upload">
        SecRequestBodyLimit 1048576
    </LocationMatch>
</VirtualHost>
<VirtualHost *:443>
    ServerName app.example.com
    SSLEngine on
    SSLCACertificateFile /etc/ssl/ca1.pem
</VirtualHost>
<VirtualHost *:443>
    ServerName admin.example.com
    SSLEngine on
    SSLCACertificateFile /etc/ssl/ca2.pem
</VirtualHost>
"""

GOOD_CONF = """
ServerTokens Prod
ServerSignature Off
TraceEnable Off
<Directory />
    Require all denied
    AllowOverride None
    Options -Indexes
</Directory>
<VirtualHost *:443>
    ServerName secure.example.com
    SSLEngine on
    SSLProtocol -all +TLSv1.2 +TLSv1.3
    SSLCipherSuite ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384
    Header always set Strict-Transport-Security "max-age=63072000; includeSubDomains"
    ProxyRequests Off
</VirtualHost>
"""


def test_detects_critical_and_high_misconfigs():
    res = audit_apache_config(BAD_CONF)
    ids = {f["rule_id"] for f in res["findings"]}
    for expected in ("APD001", "APD003", "APD004", "APD006", "APD007", "APD008", "APD009", "APD010", "APD011", "APD013", "APD014"):
        assert expected in ids, f"Missing {expected} in {ids}"


def test_clean_hardened_config_passes():
    res = audit_apache_config(GOOD_CONF)
    assert res["finding_count"] == 0, res["findings"]
