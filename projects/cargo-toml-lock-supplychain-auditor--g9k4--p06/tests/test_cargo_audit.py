import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from cargo_audit import audit_cargo


def test_insecure_cargo_and_lock():
    toml_txt = """
[package]
name = "demo"
version = "0.1.0"

[dependencies]
serd = "1.0"
anyhow = "*"
evil = { git = "http://example.com/evil.git", branch = "main" }
local_mod = { path = "/tmp/local_mod" }

[patch.crates-io]
tokio = { git = "https://github.com/fork/tokio.git", branch = "custom" }
"""
    lock_txt = """
version = 3
[[package]]
name = "anyhow"
version = "1.0.86"
source = "registry+https://github.com/rust-lang/crates.io-index"
"""
    ids = {f.rule_id for f in audit_cargo(toml_txt, lock_txt)}
    for exp in ["CRG001", "CRG002", "CRG003", "CRG004", "CRG005", "CRG006", "CRG008", "CRG009"]:
        assert exp in ids, f"Missing {exp} in {ids}"


def test_clean_cargo():
    toml_txt = """
[package]
name = "clean"
version = "0.1.0"
[dependencies]
serde = "1.0.210"
"""
    lock_txt = """
version = 3
[[package]]
name = "serde"
version = "1.0.210"
source = "registry+https://github.com/rust-lang/crates.io-index"
checksum = "abcdef1234567890"
"""
    assert audit_cargo(toml_txt, lock_txt) == []
