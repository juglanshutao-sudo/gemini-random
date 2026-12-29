import unittest
from actions_lint import lint_workflow

class TestActionsLintV3(unittest.TestCase):
    def test_comment_not_false_positive_and_quoted_head_ref_and_job_write_all(self):
        wf = """
name: CI
# Do not use pull_request_target
on: pull_request_target
permissions: read-all
jobs:
  build:
    permissions: write-all
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11
        with:
          ref: "${{ github.head_ref }}"
      - run: | # multiline with comment
          echo "${{ github.event.issue.title || 'none' }}"
"""
        rep = lint_workflow(wf)
        ids = {f["rule_id"] for f in rep["findings"]}
        self.assertIn("GHA002_PWN_REQUEST", ids)
        self.assertIn("GHA003_SCRIPT_INJECTION", ids)
        self.assertIn("GHA004_WRITE_ALL_PERMS", ids)

    def test_commented_pr_target_does_not_trigger(self):
        wf = """
name: Safe
# pull_request_target is unsafe
on: pull_request
permissions: read-all
jobs:
  t:
    steps:
      - uses: actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11
        with:
          ref: ${{ github.event.pull_request.head.sha }}
"""
        rep = lint_workflow(wf)
        ids = {f["rule_id"] for f in rep["findings"]}
        self.assertNotIn("GHA002_PWN_REQUEST", ids)
