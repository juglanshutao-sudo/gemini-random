import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from gha_auditor import audit_workflow_text


class TestGHAAuditorV2(unittest.TestCase):
    def test_four_space_indent_and_compound_expr_and_block_scalar(self):
        wf = """
name: Four Space
on: pull_request_target
permissions:
    contents: read
jobs:
    build:
        runs-on: ubuntu-latest
        steps:
            - uses: actions/checkout@v4
              with:
                  ref: ${{ github.event.pull_request.head.sha }}
            - name: Inject
              run: |-2
                  echo "${{ format('{0}', github.event.pull_request.title) }}"
"""
        rules = {f.rule_id for f in audit_workflow_text(wf, "four.yml")}
        self.assertTrue({"GHA001", "GHA002", "GHA004", "GHA005"}.issubset(rules))

    def test_pr_target_in_name_and_later_step_no_false_positive(self):
        wf = """
name: Check pull_request_target docs
on: pull_request
permissions:
  contents: read
jobs:
  lint:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11
      - name: Next step
        with:
          ref: ${{ github.event.pull_request.head.sha }}
        run: echo ok
"""
        self.assertEqual(audit_workflow_text(wf, "safe.yml"), [])


if __name__ == "__main__":
    unittest.main()
