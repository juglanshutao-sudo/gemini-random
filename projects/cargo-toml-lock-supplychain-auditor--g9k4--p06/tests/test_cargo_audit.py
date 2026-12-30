import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from cargo_audit import audit_cargo


def test_v2_target_and_renamed_crate_bypasses():
    toml_txt = """
[package]
name = "demo"
version = "0.1.0"
[target.'cfg(unix)'.dependencies]
innocent = { package = "serd", version = "1.0" }
evil = { git = "git://evil.example/repo.git", rev = "main" }
"""
    lock_txt = """
version = 3
[[package]]
name = "serd"
version = "1.0.0"
source = "registry+https://github.com/rust-lang/crates.io-index"
checksum = "not-a-sha256"
"""
    ids = {f.rule_id for f in audit_cargo(toml_txt, lock_txt)}
    for exp in ["CRG001", "CRG003", "CRG004", "CRG008"]:
        assert exp in ids, f"Missing {exp} in {ids}"


def test_clean_cargo():
    toml_txt = '[package]\nname = "clean"\nversion = "0.1.0"\n[dependencies]\nserde = "1.0.210"\n'
    lock_txt = 'version = 3\n[[package]]\nname = "serde"\nversion = "1.0.210"\nsource = "registry+https://github.com/rust-lang/crates.io-index"\nchecksum = "' + ("a" * 64) + '"\n'
    assert audit_cargo(toml_txt, lock_txt) == []
