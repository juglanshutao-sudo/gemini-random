#!/usr/bin/env python3
"""Offline CIS Linux Benchmark Auditor for /etc/fstab mount options (Batch 29 P07)."""
import argparse, json, posixpath, re, sys
from pathlib import Path

REQUIRED_OPTS = {
    "/tmp": {"nodev", "nosuid", "noexec"},
    "/var/tmp": {"nodev", "nosuid", "noexec"},
    "/dev/shm": {"nodev", "nosuid", "noexec"},
    "/home": {"nodev", "nosuid"},
    "/var/log": {"nodev", "nosuid", "noexec"},
}

def resolve_effective_opts(opts_str: str):
    """Evaluate mount(8) options left-to-right (last-wins semantics)."""
    eff = set()
    raw_list = [o.strip().lower() for o in opts_str.split(",") if o.strip()]
    for o in raw_list:
        if o == "defaults":
            eff -= {"noexec", "nosuid", "nodev"}
            eff.update({"exec", "suid", "dev"})
        elif o == "exec":
            eff.discard("noexec"); eff.add("exec")
        elif o == "noexec":
            eff.discard("exec"); eff.add("noexec")
        elif o == "suid":
            eff.discard("nosuid"); eff.add("suid")
        elif o == "nosuid":
            eff.discard("suid"); eff.add("nosuid")
        elif o == "dev":
            eff.discard("nodev"); eff.add("dev")
        elif o == "nodev":
            eff.discard("dev"); eff.add("nodev")
        elif o in ("user", "users", "owner", "group"):
            # mount(8) user/users implies noexec,nosuid,nodev unless overridden later
            eff.add(o)
        else:
            eff.add(o)
    return eff, raw_list

def audit_fstab(text: str):
    findings = []
    seen_mounts = set()
    for lineno, raw in enumerate(text.splitlines(), 1):
        s = re.sub(r"\s+#.*$", "", raw.strip())
        if not s or s.startswith("#"):
            continue
        parts = s.split()
        if len(parts) < 4:
            findings.append({"line": lineno, "severity": "LOW", "rule": "MALFORMED_FSTAB", "msg": f"Too few columns: {s}"})
            continue
        dev, mnt_raw, fstype, opts_str = parts[0], parts[1], parts[2].lower(), parts[3]
        mnt = posixpath.normpath(mnt_raw) if mnt_raw.startswith("/") else mnt_raw
        eff_opts, raw_opts = resolve_effective_opts(opts_str)
        seen_mounts.add(mnt)

        if mnt in REQUIRED_OPTS:
            missing = sorted(REQUIRED_OPTS[mnt] - eff_opts)
            if missing:
                sev = "CRITICAL" if mnt in ("/tmp", "/dev/shm") and "noexec" in missing else "HIGH"
                findings.append({"line": lineno, "severity": sev, "rule": "MISSING_MOUNT_OPTS",
                                 "msg": f"Mount '{mnt}' missing effective CIS hardening options: {', '.join(missing)}."})
        if fstype in ("nfs", "nfs4", "cifs", "smb3", "smbfs"):
            for req in ("nodev", "nosuid"):
                if req not in eff_opts:
                    findings.append({"line": lineno, "severity": "HIGH", "rule": "UNHARDENED_NET_MOUNT",
                                     "msg": f"Network filesystem '{mnt}' ({fstype}) missing effective '{req}'."})
            if any(o.startswith("password=") or o.startswith("pass=") for o in raw_opts):
                findings.append({"line": lineno, "severity": "CRITICAL", "rule": "CLEARTEXT_FSTAB_PASS",
                                 "msg": f"Cleartext password=/pass= found in world-readable /etc/fstab for '{mnt}'."})
        if eff_opts & {"user", "users", "owner", "group"} and not ({"nosuid", "nodev"} <= eff_opts):
            findings.append({"line": lineno, "severity": "HIGH", "rule": "USER_MOUNT_SUID",
                             "msg": f"User-mountable '{mnt}' should explicitly enforce nodev,nosuid,noexec."})

    for critical_mnt in ("/tmp", "/dev/shm"):
        if critical_mnt not in seen_mounts:
            findings.append({"line": 0, "severity": "MEDIUM", "rule": "MISSING_SEPARATE_PARTITION",
                             "msg": f"No explicit hardened mount entry for '{critical_mnt}' (CIS 1.1.2 / 1.1.8)."})
    return findings

def self_test():
    bad = """
tmpfs /tmp/ tmpfs defaults,nodev,nosuid,noexec,exec 0 0
tmpfs /./dev/shm tmpfs noexec,nosuid,nodev,defaults 0 0
//fileserver/share /mnt/share cifs username=svc,pass=Secret123 0 0
"""
    good = """
tmpfs /tmp tmpfs defaults,rw,nosuid,nodev,noexec,relatime 0 0
tmpfs /dev/shm tmpfs defaults,noexec,nodev,nosuid 0 0
/dev/sda3 /home ext4 defaults,nodev,nosuid 0 2
//fileserver/share /mnt/share cifs credentials=/root/.smbcred,nodev,nosuid,noexec 0 0
"""
    fb = audit_fstab(bad)
    fg = audit_fstab(good)
    assert len(fb) >= 4, f"Expected >=4 findings on bypass/bad fstab, got {fb}"
    assert any(x["rule"] == "MISSING_MOUNT_OPTS" and "/tmp" in x["msg"] for x in fb), "Last-wins noexec,exec bypass missed!"
    assert any(x["rule"] == "CLEARTEXT_FSTAB_PASS" for x in fb), "CIFS pass= alias missed!"
    assert len(fg) == 0, f"Expected 0 findings on hardened, got {fg}"
    print(f"[PASS] fstab_auditor self-test passed ({len(fb)} findings on bypass/bad, 0 on hardened + last-wins/normpath).")

def main():
    ap = argparse.ArgumentParser(description="Audit /etc/fstab against CIS mount hardening rules.")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    text = Path(args.file).read_text(encoding="utf-8") if args.file else sys.stdin.read()
    print(json.dumps(audit_fstab(text), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
