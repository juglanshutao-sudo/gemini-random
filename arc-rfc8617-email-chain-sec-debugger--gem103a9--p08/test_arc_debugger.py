#!/usr/bin/env python3
import unittest
from arc_debugger import debug_arc_chain

VALID_CHAIN = """ARC-Seal: i=2; a=rsa-sha256; t=1700000200; cv=pass;
 d=forwarder.example; s=arc2; b=sig2base64==
ARC-Message-Signature: i=2; a=rsa-sha256; c=relaxed/relaxed; d=forwarder.example;
 s=arc2; h=From:To:Subject:Date; bh=bodyhash2==; b=ams2base64==
ARC-Authentication-Results: i=2; forwarder.example; dkim=pass; spf=pass; arc=pass
ARC-Seal: i=1; a=rsa-sha256; t=1700000100; cv=none;
 d=list.example; s=arc1; b=sig1base64==
ARC-Message-Signature: i=1; a=rsa-sha256; c=relaxed/relaxed; d=list.example;
 s=arc1; h=From:To:Subject:Date; bh=bodyhash1==; b=ams1base64==
ARC-Authentication-Results: i=1; list.example; dkim=pass; spf=pass
From: alice@sender.example
To: bob@dest.example
Subject: Test

Hello world.
"""

BROKEN_CHAIN = """ARC-Seal: i=2; a=rsa-sha1; t=1700000200; cv=none;
 d=bad.example; s=s2; b=sig2==
ARC-Message-Signature: i=2; a=rsa-sha1; d=bad.example;
 s=s2; h=To:Subject; bh=bh2==; b=ams2==
ARC-Authentication-Results: i=2; bad.example; arc=fail
ARC-Seal: i=1; a=rsa-sha256; t=1700000100; cv=pass;
 d=orig.example; s=s1; b=sig1==
From: alice@sender.example
"""

class TestArcDebugger(unittest.TestCase):
    def test_valid_two_hop_chain(self):
        res = debug_arc_chain(VALID_CHAIN)
        self.assertEqual(res["chain_status"], "pass")
        self.assertEqual(res["set_count"], 2)
        self.assertEqual(res["finding_count"], 0)
        self.assertEqual(res["score"], 100)

    def test_broken_chain_catches_cv_sha1_missing_from_and_incomplete_set(self):
        res = debug_arc_chain(BROKEN_CHAIN)
        self.assertEqual(res["chain_status"], "fail")
        ids = {f["rule_id"] for f in res["findings"]}
        for r in ("ARC-003", "ARC-004", "ARC-005", "ARC-009", "ARC-011", "ARC-012"):
            self.assertIn(r, ids)

    def test_no_arc_headers(self):
        res = debug_arc_chain("From: a@b.com\nSubject: Plain\n\nHi")
        self.assertEqual(res["chain_status"], "none")
        self.assertEqual(res["set_count"], 0)

if __name__ == "__main__":
    unittest.main()
