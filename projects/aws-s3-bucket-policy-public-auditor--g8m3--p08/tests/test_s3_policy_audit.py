import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from s3_policy_audit import audit_s3_policy


def test_v2_blocks_string_not_equals_not_action_and_narrow_tls_bypasses():
    bypass = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "NegCondBypass",
                "Effect": "Allow",
                "Principal": "*",
                "Action": "s3:PutObject",
                "Resource": "arn:aws:s3:::b/*",
                "Condition": {"StringNotEquals": {"aws:PrincipalOrgID": "o-deadbeef"}},
            },
            {
                "Sid": "NotActionBypass",
                "Effect": "Allow",
                "Principal": "*",
                "NotAction": "s3:DeleteBucket",
                "Resource": "arn:aws:s3:::b/*",
            },
            {
                "Sid": "NarrowTls",
                "Effect": "Deny",
                "Principal": "*",
                "Action": "s3:DeleteObject",
                "Resource": "arn:aws:s3:::b/one-key",
                "Condition": {"Bool": {"aws:SecureTransport": "false"}},
            },
        ],
        "Grants": [{"Grantee": "malformed-string", "Permission": "READ"}],
    }
    res = audit_s3_policy(bypass)
    ids = {f["rule_id"] for f in res["findings"]}
    assert {"S3P002", "S3P004", "S3P006"}.issubset(ids), ids
