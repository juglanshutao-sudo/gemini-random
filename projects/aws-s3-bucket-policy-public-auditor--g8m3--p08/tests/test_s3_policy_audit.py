import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from s3_policy_audit import audit_s3_policy


def test_detects_wildcard_write_notprincipal_and_missing_tls():
    bad = {
        "Version": "2012-10-17",
        "Statement": [
            {"Sid": "PubWrite", "Effect": "Allow", "Principal": {"AWS": "*"}, "Action": ["s3:PutObject", "s3:*"], "Resource": "arn:aws:s3:::b/*"},
            {"Sid": "BadNotPrin", "Effect": "Allow", "NotPrincipal": {"AWS": "arn:aws:iam::111122223333:root"}, "Action": "s3:GetObject", "Resource": "arn:aws:s3:::b/*"},
        ],
        "Grants": [{"Grantee": {"URI": "http://acs.amazonaws.com/groups/global/AllUsers"}, "Permission": "WRITE"}],
    }
    res = audit_s3_policy(bad)
    ids = {f["rule_id"] for f in res["findings"]}
    for exp in ("S3P001", "S3P002", "S3P004", "S3P006", "S3P007"):
        assert exp in ids, f"Missing {exp} in {ids}"


def test_condition_restricted_org_and_tls_deny_has_zero_findings():
    good = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "OrgReadOnly",
                "Effect": "Allow",
                "Principal": "*",
                "Action": "s3:GetObject",
                "Resource": "arn:aws:s3:::b/*",
                "Condition": {"StringEquals": {"aws:PrincipalOrgID": "o-1234567890"}},
            },
            {
                "Sid": "EnforceTLS",
                "Effect": "Deny",
                "Principal": "*",
                "Action": "s3:*",
                "Resource": ["arn:aws:s3:::b", "arn:aws:s3:::b/*"],
                "Condition": {"Bool": {"aws:SecureTransport": "false"}},
            },
        ],
    }
    res = audit_s3_policy(good)
    assert res["finding_count"] == 0, res["findings"]
