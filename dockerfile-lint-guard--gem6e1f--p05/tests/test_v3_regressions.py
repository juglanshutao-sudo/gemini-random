import unittest
from dockerguard import lint_dockerfile

class TestDockerGuardV3(unittest.TestCase):
    def test_from_platform_and_legacy_env_and_root_reset(self):
        df = (
            "FROM --platform=linux/amd64 python:latest AS build\n"
            "RUN curl -sSL https://example.com/a.sh \\\n"
            "    # inline comment inside continuation\n"
            "    | /bin/sh\n"
            "ENV API_KEY supersecret123\n"
            "USER app\n"
            "USER 0:0\n"
        )
        rep = lint_dockerfile(df)
        ids = {f["rule_id"] for f in rep["findings"]}
        self.assertIn("DL3007_UNPINNED_IMAGE", ids)
        self.assertIn("SEC001_PIPE_TO_SHELL", ids)
        self.assertIn("SEC002_HARDCODED_SECRET", ids)
        self.assertIn("SEC003_ROOT_USER", ids)

if __name__ == "__main__":
    unittest.main()
