import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from nextjs_audit import audit_nextjs_config


def test_regex_literal_and_report_only_and_scoped_csp():
    cfg = """
const re = /'/;
const unrelated = { contentSecurityPolicy: "default-src 'self'" };
const nextConfig = {
  images: {
    "dangerouslyAllowSVG": true,
    remotePatterns: [{ hostname: `**` }],
  },
  env: { NEXT_PUBLIC_apiKey: "abc" },
  async headers() {
    return [{
      source: '/(.*)',
      headers: [
        { key: 'Content-Security-Policy-Report-Only', value: "default-src *" },
        { key: 'Strict-Transport-Security', value: 'max-age=0' },
      ],
    }];
  },
};
"""
    ids = {f["id"] for f in audit_nextjs_config(cfg)}
    assert {"NXT001", "NXT002", "NXT004", "NXT006", "NXT007"}.issubset(ids), ids


def test_hardened_nextjs_config():
    cfg = """
const nextConfig = {
  "poweredByHeader": false,
  productionBrowserSourceMaps: false,
  images: {
    dangerouslyAllowSVG: true,
    contentSecurityPolicy: "default-src 'self'; script-src 'none'; sandbox;",
    remotePatterns: [{ protocol: 'https', hostname: 'cdn.example.com' }],
  },
  async headers() {
    return [{
      source: '/(.*)',
      headers: [
        { key: 'Content-Security-Policy', value: "default-src 'self'" },
        { key: 'Strict-Transport-Security', value: 'max-age=63072000; includeSubDomains' },
      ],
    }];
  },
};
"""
    assert audit_nextjs_config(cfg) == []


if __name__ == "__main__":
    test_regex_literal_and_report_only_and_scoped_csp()
    test_hardened_nextjs_config()
    print("P07 V2 tests passed!")
