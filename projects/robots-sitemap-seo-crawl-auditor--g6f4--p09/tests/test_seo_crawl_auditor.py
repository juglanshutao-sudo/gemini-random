import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from seo_crawl_auditor import audit_sitemap_xml, is_allowed, parse_robots


class TestSeoCrawlAuditor(unittest.TestCase):
    def test_rfc9309_longest_match_and_sitemap_conflict(self):
        robots = """
        User-agent: *
        Disallow: /private/
        Allow: /private/public-page
        Sitemap: /relative-sitemap.xml
        """
        groups, _, rf = parse_robots(robots)
        self.assertTrue(any(f.rule_id == "ROB003" for f in rf))
        self.assertFalse(is_allowed(groups, "*", "/private/secret"))
        self.assertTrue(is_allowed(groups, "*", "/private/public-page"))

        sitemap = """<?xml version="1.0" encoding="UTF-8"?>
        <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <url><loc>https://example.com/private/secret</loc><lastmod>2026/12/30</lastmod></url>
          <url><loc>https://example.com/private/secret</loc></url>
        </urlset>"""
        mf = audit_sitemap_xml(sitemap, groups)
        ids = {f.rule_id for f in mf}
        for expected in ("MAP004", "MAP005", "MAP006"):
            self.assertIn(expected, ids)


if __name__ == "__main__":
    unittest.main()
