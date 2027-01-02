import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from seo_crawl_auditor import audit_sitemap_xml, is_allowed, parse_robots


class TestSeoCrawlAuditor(unittest.TestCase):
    def test_bom_query_string_ua_prefix_and_invalid_calendar_date(self):
        robots = "\ufeffUser-agent: *\nDisallow: /*?utm_\nUser-agent: Googlebot\nDisallow: /secret/\n"
        groups, _, rf = parse_robots(robots)
        self.assertEqual(rf, [])
        self.assertFalse(is_allowed(groups, "Googlebot-Image", "/secret/img.png"))

        sitemap = """<?xml version="1.0" encoding="UTF-8"?>
        <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <url><loc>https://example.com/page?utm_source=x</loc><lastmod>2026-13-45</lastmod></url>
        </urlset>"""
        ids = {f.rule_id for f in audit_sitemap_xml(sitemap, groups)}
        self.assertTrue({"MAP005", "MAP006"}.issubset(ids))


if __name__ == "__main__":
    unittest.main()
