import unittest
from src.uri_template import expand


class TestUriTemplate(unittest.TestCase):
    def test_rfc6570_levels_1_to_4(self):
        v = {"var": "value", "hello": "Hello World!", "path": "/foo/bar", "list": ["red", "green", "blue"], "keys": {"semi": ";", "dot": "."}}
        self.assertEqual(expand("http://example.com/~{var}/", v), "http://example.com/~value/")
        self.assertEqual(expand("{hello:5}", v), "Hello")
        self.assertEqual(expand("{+path}/here", v), "/foo/bar/here")
        self.assertEqual(expand("{?list*}", v), "?list=red&list=green&list=blue")
        self.assertEqual(expand("{/list*}", v), "/red/green/blue")
        self.assertEqual(expand("{?keys*}", v), "?semi=%3B&dot=.")

    def test_invalid_templates(self):
        with self.assertRaises(ValueError):
            expand("{unclosed", {})
        with self.assertRaises(ValueError):
            expand("stray}", {})


if __name__ == "__main__":
    unittest.main()
