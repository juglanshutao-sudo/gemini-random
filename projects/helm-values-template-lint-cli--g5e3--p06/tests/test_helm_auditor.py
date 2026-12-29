import json
import pathlib
import tempfile
import unittest
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from helm_auditor import audit_chart


class TestHelmAuditor(unittest.TestCase):
    def test_detects_deprecated_api_missing_ref_and_orphan(self):
        with tempfile.TemporaryDirectory() as td:
            c = pathlib.Path(td)
            (c / "Chart.yaml").write_text("apiVersion: v2\nname: demo\nversion: 1.0.0\n")
            (c / "values.yaml").write_text("image:\n  tag: v1\nunusedKey: 123\n")
            (c / "values.schema.json").write_text(json.dumps({"required": ["dbHost"]}))
            tpl = c / "templates"
            tpl.mkdir()
            (tpl / "deploy.yaml").write_text(
                "apiVersion: extensions/v1beta1\nkind: Deployment\nspec:\n  image: {{ .Values.image.repo }}:{{ .Values.image.tag }}\n"
            )
            findings = audit_chart(c)
            ids = {f.rule_id for f in findings}
            self.assertIn("HLM004", ids)  # missing dbHost
            self.assertIn("HLM005", ids)  # deprecated extensions/v1beta1
            self.assertIn("HLM006", ids)  # missing resources
            self.assertIn("HLM007", ids)  # missing image.repo
            self.assertIn("HLM008", ids)  # orphan unusedKey


if __name__ == "__main__":
    unittest.main()
