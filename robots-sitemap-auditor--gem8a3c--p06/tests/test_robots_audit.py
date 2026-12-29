import unittest
from robots_audit import parse_robots, is_allowed, audit_robots_and_sitemap

class TestRobotsAudit(unittest.TestCase):
    def test_rfc9309_longest_match_and_wildcards(self):
        r = parse_robots("""
User-agent: *
Disallow: /private/
Allow: /private/public-page
Disallow: /*.pdf$
""")
        self.assertFalse(is_allowed(r, "/private/secret")[0])
        self.assertTrue(is_allowed(r, "/private/public-page")[0])
        self.assertFalse(is_allowed(r, "/docs/report.pdf")[0])
        self.assertTrue(is_allowed(r, "/docs/report.pdf.html")[0])

    def test_sitemap_cross_check(self):
        rtxt = "User-agent: *\nDisallow: /admin/\nSitemap: https://example.com/sitemap.xml"
        sxml = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://example.com/home</loc></url>
  <url><loc>https://example.com/admin/panel</loc></url>
  <url><loc>https://example.com/home</loc></url>
</urlset>"""
        rep = audit_robots_and_sitemap(rtxt, sxml)
        self.assertEqual(rep["status"], "FAIL")
        self.assertEqual(len(rep["blocked_urls"]), 1)
        self.assertEqual(len(rep["duplicate_urls"]), 1)
