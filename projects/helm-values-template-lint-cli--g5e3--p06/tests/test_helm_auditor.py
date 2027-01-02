import pathlib
import tempfile
import unittest
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from helm_auditor import audit_chart


class TestHelmAuditorV2(unittest.TestCase):
    def test_deep_merge_override_and_nested_templates(self):
        with tempfile.TemporaryDirectory() as td:
            c = pathlib.Path(td)
            (c / "Chart.yaml").write_text("apiVersion: v2\nname: demo\nversion: 1.0.0\n")
            (c / "values.yaml").write_text("image:\n  repo: nginx\n  tag: '1.25'\n")
            prod = c / "prod.yaml"
            prod.write_text("image:\n  tag: '1.26'\n")
            sub = c / "templates" / "sub"
            sub.mkdir(parents=True)
            (sub / "deploy.yaml").write_text(
                "apiVersion: rbac.authorization.k8s.io/v1beta1\nkind: Role\n# image: {{ .Values.image.repo }}\nimage: {{ .Values.image.repo }}:{{ .Values.image.tag }}\n"
            )
            findings = audit_chart(c, env_values=prod)
            ids = {f.rule_id for f in findings}
            self.assertNotIn("HLM007", ids)  # deep merge preserved image.repo
            self.assertIn("HLM005", ids)     # caught deprecated API in subdir


if __name__ == "__main__":
    unittest.main()
