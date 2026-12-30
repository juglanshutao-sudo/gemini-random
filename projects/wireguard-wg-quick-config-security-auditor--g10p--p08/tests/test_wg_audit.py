import base64
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from wg_audit import audit_wireguard_config


def _k(b: int) -> str:
    return base64.b64encode(bytes([b]) * 32).decode()


def test_ipv6_full_tunnel_and_zero_key_and_pka_zero():
    cfg = f"""
[Interface]
PrivateKey = {_k(0)}
Address = fd00::2/128
PostUp = iptables -A INPUT -j DROP

[Peer]
PublicKey = {_k(1)}
Endpoint = vpn.example.com:51820
AllowedIPs = ::/0
PersistentKeepalive = 0
"""
    ids = {f["id"] for f in audit_wireguard_config(cfg)}
    assert {"WG001", "WG005", "WG006", "WG007", "WG008"}.issubset(ids), ids


def test_nftables_lowercase_drop_hardened():
    cfg = f"""
[Interface]
PrivateKey = {_k(9)}
Address = 10.0.0.2/32
DNS = 10.0.0.1
PostUp = nft add rule inet wg output oifname != %i drop

[Peer]
PublicKey = {_k(2)}
PresharedKey = {_k(3)}
Endpoint = vpn.example.com:51820
AllowedIPs = 0.0.0.0/0, ::/0
PersistentKeepalive = 25
"""
    assert audit_wireguard_config(cfg) == []


if __name__ == "__main__":
    test_ipv6_full_tunnel_and_zero_key_and_pka_zero()
    test_nftables_lowercase_drop_hardened()
    print("P08 V2 tests passed!")
