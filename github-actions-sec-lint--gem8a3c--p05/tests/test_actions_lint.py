import unittest
from actions_lint import lint_workflow

class TestActionsLint(unittest.TestCase):
    def test_detects_pwn_request_injection_unpinned_and_write_all(self):
        wf = """
name: CI
on: pull_request_target
permissions: write-all
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          ref: ${{ github.event.pull_request.head.sha }}
      - run: echo "${{ github.event.issue.title }}"
"""
        rep = lint_workflow(wf)
        ids = {f["rule_id"] for f in rep["findings"]}
        self.assertEqual(rep["status"], "FAIL")
        self.assertIn("GHA001_UNPINNED_ACTION", ids)
        self.assertIn("GHA002_PWN_REQUEST", ids)
        self.assertIn("GHA003_SCRIPT_INJECTION", ids)
        self.assertIn("GHA004_WRITE_ALL_PERMS", ids)

    def test_hardened_workflow_passes(self):
        wf = """
name: CI
on: push
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11
      - run: pytest
"""
        rep = lint_workflow(wf)
        self.assertEqual(rep["status"], "PASS")
        self.assertEqual(rep["finding_count"], 0)
