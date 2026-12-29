import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import dockerfile_audit as da

class TestDockerfileAudit(unittest.TestCase):
    def test_bad_dockerfile_flags_cache_bust_and_root(self):
        df = """FROM python:latest
WORKDIR /app
COPY . .
RUN apt-get update && apt-get install -y curl
RUN pip install -r requirements.txt
ADD app.py /app/
"""
        rep = da.audit_dockerfile(df)
        rules = {f["rule_id"] for f in rep["findings"]}
        self.assertIn("DLA001", rules)
        self.assertIn("DLA002", rules)
        self.assertIn("DLA003", rules)
        self.assertIn("DLA005", rules)
        self.assertIn("DLA006", rules)
        sarif = da.to_sarif(rep, "Dockerfile")
        self.assertEqual(sarif["version"], "2.1.0")

    def test_buildkit_cache_mount_and_dist_clean_no_false_positive(self):
        df = """FROM python:3.11-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=cache,target=/var/cache/apt apt-get update && apt-get install -y --no-install-recommends gcc && apt-get dist-clean
RUN pip install -r requirements.txt
COPY . .
USER 1000:1000
"""
        rep = da.audit_dockerfile(df)
        rules = {f["rule_id"] for f in rep["findings"]}
        self.assertNotIn("DLA003", rules)
        self.assertNotIn("DLA005", rules)
        self.assertNotIn("DLA006", rules)

if __name__ == "__main__":
    unittest.main()
