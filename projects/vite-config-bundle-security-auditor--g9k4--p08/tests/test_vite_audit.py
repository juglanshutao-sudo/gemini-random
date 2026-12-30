import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from vite_audit import audit_vite_config


def test_v2_bypasses_and_regex_literal():
    cfg = """
const re = /foo'bar/
// host: true (must remain ignored after regex with quote!)
export default {
  envPrefix: ['VITE_', ''],
  define: { 'process.env': JSON.stringify(process.env) },
  server: { cors: { origin: '*' }, fs: { allow: ['/'] }, proxy: { '/api': { secure: false } } },
  build: { sourcemap: 'inline' }
}
"""
    ids = {f.rule_id for f in audit_vite_config(cfg)}
    assert "VIT001" not in ids  # Comment stayed stripped!
    for exp in ["VIT003", "VIT004", "VIT005", "VIT006", "VIT007", "VIT010"]:
        assert exp in ids, f"Missing {exp} in {ids}"
