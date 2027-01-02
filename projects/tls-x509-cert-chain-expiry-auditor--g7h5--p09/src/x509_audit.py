import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

def split_pem_certs(pem_text):
    certs, cur, in_cert = [], [], False
    for line in pem_text.splitlines():
        if "-----BEGIN CERTIFICATE-----" in line:
            in_cert = True; cur = [line]
        elif "-----END CERTIFICATE-----" in line and in_cert:
            cur.append(line); certs.append("\n".join(cur) + "\n"); in_cert = False
        elif in_cert:
            cur.append(line)
    return certs

def inspect_cert_openssl(pem_str):
    env = dict(os.environ, LC_ALL="C")
    with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=True) as f:
        f.write(pem_str); f.flush()
        r = subprocess.run(["openssl", "x509", "-in", f.name, "-noout", "-text", "-subject", "-issuer", "-dates"],
                           capture_output=True, text=True, env=env)
        if r.returncode != 0:
            raise ValueError(f"Invalid X.509 PEM: {r.stderr.strip()}")
        return r.stdout

def audit_pem_chain(pem_text, warn_days=30, now_utc=None):
    now = now_utc or datetime.datetime.now(datetime.timezone.utc)
    certs = split_pem_certs(pem_text)
    if not certs:
        return [{"id": "TLS000", "severity": "CRITICAL", "msg": "No PEM CERTIFICATE blocks found"}]
    findings, parsed = [], []
    for idx, c in enumerate(certs):
        try:
            txt = inspect_cert_openssl(c)
        except ValueError as exc:
            findings.append({"id": "TLS009", "severity": "CRITICAL", "cert": idx, "msg": str(exc)})
            continue
        subj = iss = sig_alg = pub_alg = ""
        not_after = not_before = None
        key_bits = 0
        has_san = is_ca = False
        for line in txt.splitlines():
            s = line.strip()
            if s.startswith("subject="):
                subj = s[len("subject="):].strip()
            elif s.startswith("issuer="):
                iss = s[len("issuer="):].strip()
            elif s.startswith("notAfter="):
                try:
                    not_after = datetime.datetime.strptime(s[len("notAfter="):].strip(), "%b %d %H:%M:%S %Y %Z").replace(tzinfo=datetime.timezone.utc)
                except ValueError:
                    pass
            elif s.startswith("notBefore="):
                try:
                    not_before = datetime.datetime.strptime(s[len("notBefore="):].strip(), "%b %d %H:%M:%S %Y %Z").replace(tzinfo=datetime.timezone.utc)
                except ValueError:
                    pass
            elif "Signature Algorithm:" in s and not sig_alg:
                sig_alg = s.split(":", 1)[1].strip().lower()
            elif "Public Key Algorithm:" in s and not pub_alg:
                pub_alg = s.split(":", 1)[1].strip().lower()
            elif "Public-Key:" in s:
                m = re.search(r"(\d+)\s+bit", s)
                if m:
                    key_bits = int(m.group(1))
            elif "X509v3 Subject Alternative Name:" in s:
                has_san = True
            elif "CA:TRUE" in s:
                is_ca = True
        parsed.append({"idx": idx, "subject": subj, "issuer": iss, "is_ca": is_ca})

        if not_after is not None:
            rem_days = (not_after - now).total_seconds() / 86400.0
            if rem_days < 0:
                findings.append({"id": "TLS001", "severity": "CRITICAL", "cert": idx, "msg": f"Cert #{idx} expired {abs(rem_days):.1f} days ago"})
            elif rem_days < warn_days:
                findings.append({"id": "TLS002", "severity": "HIGH", "cert": idx, "msg": f"Cert #{idx} expires in {rem_days:.1f} days"})
        if not_before is not None and now < not_before:
            findings.append({"id": "TLS003", "severity": "CRITICAL", "cert": idx, "msg": f"Cert #{idx} not yet valid"})
        if any(w in sig_alg for w in ("sha1", "md5")):
            findings.append({"id": "TLS004", "severity": "CRITICAL", "cert": idx, "msg": f"Weak signature algorithm: {sig_alg}"})
        if "rsaencryption" in pub_alg and 0 < key_bits < 2048:
            findings.append({"id": "TLS005", "severity": "CRITICAL", "cert": idx, "msg": f"Weak RSA key size: {key_bits} bits (<2048)"})
        if idx == 0 and not is_ca and not has_san:
            findings.append({"id": "TLS006", "severity": "HIGH", "cert": idx, "msg": "Leaf cert missing X509v3 SAN"})
        if idx == 0 and subj == iss and len(certs) == 1:
            findings.append({"id": "TLS007", "severity": "MEDIUM", "cert": idx, "msg": "Single self-signed leaf certificate"})
        if idx > 0 and not is_ca:
            findings.append({"id": "TLS010", "severity": "HIGH", "cert": idx, "msg": f"Intermediate/chain cert #{idx} missing Basic Constraints CA:TRUE"})

    for i in range(len(parsed) - 1):
        if parsed[i]["issuer"] != parsed[i + 1]["subject"]:
            findings.append({"id": "TLS008", "severity": "HIGH", "cert": i, "msg": f"Broken chain order: cert #{i} issuer != cert #{i+1} subject"})
    return findings

def main():
    ap = argparse.ArgumentParser(description="Offline X.509 PEM certificate chain & expiry auditor")
    ap.add_argument("file")
    ap.add_argument("--warn-days", type=int, default=30)
    args = ap.parse_args()
    res = audit_pem_chain(Path(args.file).read_text(), warn_days=args.warn_days)
    print(json.dumps(res, indent=2))
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
