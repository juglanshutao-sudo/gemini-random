import unittest
from robots_audit import parse_robots, is_allowed, audit_robots_and_sitemap

class TestRobotsAuditV3(unittest.TestCase):
    def test_most_specific_user_agent_and_image_loc_ignored(self):
        r = parse_robots("""
User-agent: Google
Disallow: /a/b/c
User-agent: Googlebot
Allow: /a
User-agent: *
Disallow: /foo$
Allow: /foo
""")
        self.assertTrue(is_allowed(r, "/a/b/c", "Googlebot")[0])
        # Tie between /foo$ and /foo favors Allow
        self.assertTrue(is_allowed(r, "/foo", "OtherBot")[0])

        sxml = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">
  <url>
    <loc>https://example.com/a/b/c</loc>
    <image:image><image:loc>https://example.com/private/img.png</image:loc></image:image>
  </url>
</urlset>"""
        rep = audit_robots_and_sitemap("User-agent: *\nDisallow: /private/\n", sxml)
        self.assertEqual(rep["status"], "PASS")
        self.assertEqual(rep["sitemap_url_count"], 1)
