import base64
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from wg_audit import audit_wireguard_config


def _k(b: int) -> str:
    return base64.b64encode(bytes([b]) * 32).decode()


def test_insecure_wg_config():
    cfg = f"""
[Interface]
PrivateKey = badkey
Address = 10.0.0.2/32
SaveConfig = true

[Peer]
PublicKey = {_k(1)}
Endpoint = vpn.example.com:51820
AllowedIPs = 0.0.0.0/0, ::/0

[Peer]
PublicKey = {_k(1)}
AllowedIPs = 10.0.0.3/32
"""
    ids = {f["id"] for f in audit_wireguard_config(cfg)}
    assert {"WG001", "WG002", "WG004", "WG005", "WG006", "WG007", "WG008"}.issubset(ids), ids


def test_hardened_wg_config():
    cfg = f"""
[Interface]
PrivateKey = {_k(9)}
Address = 10.0.0.2/32
DNS = 10.0.0.1
PostUp = iptables -I OUTPUT ! -o %i -m mark ! --mark $(wg show %i fwmark) -m addrtype ! --dst-type LOCAL -j REJECT

[Peer]
PublicKey = {_k(2)}
PresharedKey = {_k(3)}
Endpoint = vpn.example.com:51820
AllowedIPs = 0.0.0.0/0, ::/0
PersistentKeepalive = 25
"""
    assert audit_wireguard_config(cfg) == []


if __name__ == "__main__":
    test_insecure_wg_config()
    test_hardened_wg_config()
    print("P08 tests passed!")
