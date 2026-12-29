import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from gha_auditor import audit_workflow_text, to_sarif


BAD_WORKFLOW = """
name: Unsafe PR
on: pull_request_target
permissions: write-all
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          ref: ${{ github.event.pull_request.head.sha }}
      - name: Greet
        run: |
          echo "PR: ${{ github.event.pull_request.title }}"
"""

GOOD_WORKFLOW = """
name: Safe CI
on: pull_request
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11
      - name: Greet
        env:
          PR_TITLE: ${{ github.event.pull_request.title }}
        run: echo "$PR_TITLE"
"""


class TestGHAAuditor(unittest.TestCase):
    def test_detects_all_five_hazards(self):
        findings = audit_workflow_text(BAD_WORKFLOW, "bad.yml")
        rules = {f.rule_id for f in findings}
        self.assertEqual(rules, {"GHA001", "GHA002", "GHA003", "GHA004", "GHA005"})
        sarif = to_sarif(findings)
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertEqual(len(sarif["runs"][0]["results"]), len(findings))

    def test_clean_workflow_zero_findings(self):
        findings = audit_workflow_text(GOOD_WORKFLOW, "good.yml")
        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
