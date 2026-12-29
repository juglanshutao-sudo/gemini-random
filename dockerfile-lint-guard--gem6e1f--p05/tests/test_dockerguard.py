import unittest
from dockerguard import lint_dockerfile


class TestDockerGuard(unittest.TestCase):
    def test_flags_unsafe_dockerfile(self):
        df = """
        FROM python:latest
        ENV API_KEY=supersecret123
        RUN curl -fsSL https://example.com/install.sh | sh
        ADD https://example.com/app.tar.gz /app/
        """
        rep = lint_dockerfile(df)
        self.assertEqual(rep["status"], "FAIL")
        rules = {f["rule_id"] for f in rep["findings"]}
        self.assertIn("DL3007_UNPINNED_IMAGE", rules)
        self.assertIn("SEC001_PIPE_TO_SHELL", rules)
        self.assertIn("SEC002_HARDCODED_SECRET", rules)
        self.assertIn("DL3020_ADD_REMOTE_URL", rules)
        self.assertIn("SEC003_ROOT_USER", rules)

    def test_hardened_multistage_passes(self):
        df = """
        FROM python:3.11.9-slim AS builder
        RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*
        FROM python:3.11.9-slim
        RUN useradd -m appuser
        USER appuser
        COPY --from=builder /app /app
        """
        rep = lint_dockerfile(df)
        self.assertEqual(rep["status"], "PASS")
        self.assertEqual(rep["finding_count"], 0)


if __name__ == "__main__":
    unittest.main()
