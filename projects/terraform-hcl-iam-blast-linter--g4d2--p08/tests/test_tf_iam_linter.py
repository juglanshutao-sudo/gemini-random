import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from tf_iam_linter import lint_hcl


class TestTfIamLinter(unittest.TestCase):
    def test_wildcard_only_action_exempt_and_condition_downgrades(self):
        hcl = """
data "aws_iam_policy_document" "logs_ok" {
  statement {
    actions   = ["logs:ListLogDeliveries"]
    resources = ["*"]
  }
}
data "aws_iam_policy_document" "cond_ok" {
  statement {
    actions   = ["s3:GetObject"]
    resources = ["*"]
    condition {
      test     = "StringEquals"
      variable = "aws:SourceArn"
      values   = ["arn:aws:s3:::bucket"]
    }
  }
}
resource "aws_kms_key_policy" "bad_kms" {
  policy = jsonencode({ Statement = [{ Principal = { AWS = "*" }, Action = "kms:*", Resource = "*" }] })
}
"""
        findings = lint_hcl(hcl, "main.tf")
        by_res = {(f["resource"], f["rule"]): f["severity"] for f in findings}
        self.assertNotIn(("data.aws_iam_policy_document.logs_ok", "TF-IAM-WILDCARD-RESOURCE"), by_res)
        self.assertEqual(by_res[("data.aws_iam_policy_document.cond_ok", "TF-IAM-WILDCARD-RESOURCE")], "low")
        self.assertEqual(by_res[("resource.aws_kms_key_policy.bad_kms", "TF-KMS-WILDCARD-PRINCIPAL")], "high")


if __name__ == "__main__":
    unittest.main()
