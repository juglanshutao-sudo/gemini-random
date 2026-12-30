import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from nextjs_audit import audit_nextjs_config


def test_insecure_nextjs_config():
    cfg = """
const nextConfig = {
  productionBrowserSourceMaps: true,
  images: {
    dangerouslyAllowSVG: true,
    remotePatterns: [{ protocol: 'https', hostname: '**' }],
  },
  typescript: { ignoreBuildErrors: true },
  env: { NEXT_PUBLIC_STRIPE_SECRET: process.env.STRIPE_SECRET },
};
export default nextConfig;
"""
    ids = {f["id"] for f in audit_nextjs_config(cfg)}
    assert {"NXT001", "NXT002", "NXT003", "NXT004", "NXT005", "NXT006", "NXT007"}.issubset(ids), ids


def test_hardened_nextjs_config():
    cfg = """
// dangerouslyAllowSVG: true (comment only)
const nextConfig = {
  poweredByHeader: false,
  productionBrowserSourceMaps: false,
  images: {
    dangerouslyAllowSVG: false,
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
export default nextConfig;
"""
    assert audit_nextjs_config(cfg) == []


if __name__ == "__main__":
    test_insecure_nextjs_config()
    test_hardened_nextjs_config()
    print("P07 tests passed!")
