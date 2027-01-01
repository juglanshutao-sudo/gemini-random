import json
import unittest
from debugger import debug_slsa_v1

class TestSlsaDebugger(unittest.TestCase):
    def test_valid_provenance(self):
        doc = {
            "_type": "https://in-toto.io/Statement/v1",
            "subject": [{"name": "app.tar.gz", "digest": {"sha256": "a" * 64}}],
            "predicateType": "https://slsa.dev/provenance/v1",
            "predicate": {
                "buildDefinition": {
                    "buildType": "https://slsa-framework.github.io/github-actions-buildtypes/workflow/v1",
                    "externalParameters": {"workflow": {"ref": "refs/tags/v1.0.0"}},
                    "resolvedDependencies": [{"uri": "git+https://github.com/org/repo", "digest": {"gitCommit": "b" * 40}}]
                },
                "runDetails": {
                    "builder": {"id": "https://github.com/slsa-framework/slsa-github-generator/.github/workflows/builder_go_slsa3.yml@refs/tags/v2.0.0"},
                    "metadata": {"invocationId": "inv-1", "startedOn": "2027-01-01T10:00:00Z", "finishedOn": "2027-01-01T10:05:00Z"}
                }
            }
        }
        self.assertEqual(debug_slsa_v1(json.dumps(doc)), [])

    def test_flawed_provenance(self):
        doc = {
            "_type": "https://in-toto.io/Statement/v0.1",
            "subject": [{"name": "app.tar.gz", "digest": {"md5": "1234"}}],
            "predicateType": "https://slsa.dev/provenance/v0.2",
            "predicate": {
                "buildDefinition": {
                    "buildType": "http://insecure.local/build",
                    "resolvedDependencies": [{"uri": "git+https://github.com/org/repo@main", "digest": {}}]
                },
                "runDetails": {
                    "builder": {"id": "local-laptop"},
                    "metadata": {"startedOn": "2027-01-01T12:00:00Z", "finishedOn": "2027-01-01T11:00:00Z"}
                }
            }
        }
        ids = {f.rule_id for f in debug_slsa_v1(json.dumps(doc))}
        self.assertEqual(ids, {"SLSA-001", "SLSA-002", "SLSA-004", "SLSA-006", "SLSA-007", "SLSA-008", "SLSA-009"})

    def test_mixed_naive_and_aware_timestamps_no_crash(self):
        doc = {
            "_type": "https://in-toto.io/Statement/v1",
            "subject": [{"name": "app.tar.gz", "digest": {"sha256": "a" * 64}}],
            "predicateType": "https://slsa.dev/provenance/v1",
            "predicate": {
                "buildDefinition": {"buildType": "https://example.com/b/v1", "resolvedDependencies": []},
                "runDetails": {
                    "builder": {"id": "https://example.com/builder"},
                    "metadata": {"startedOn": "2027-01-01T10:00:00", "finishedOn": "2027-01-01T11:00:00Z"}
                }
            }
        }
        ids = {f.rule_id for f in debug_slsa_v1(json.dumps(doc))}
        self.assertEqual(ids, {"SLSA-010"})

    def test_non_object_and_bad_predicate(self):
        self.assertEqual(debug_slsa_v1("null")[0].rule_id, "SLSA-000")
        self.assertEqual(debug_slsa_v1("[]")[0].rule_id, "SLSA-000")
        doc = {"_type": "https://in-toto.io/Statement/v1", "predicateType": "https://slsa.dev/provenance/v1", "subject": [{"digest": {"sha256": "a"*64}}], "predicate": "bad"}
        self.assertEqual([f.rule_id for f in debug_slsa_v1(json.dumps(doc))], ["SLSA-005"])

if __name__ == "__main__":
    unittest.main()
