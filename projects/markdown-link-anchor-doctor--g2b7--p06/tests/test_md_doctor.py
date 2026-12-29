import tempfile, unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import md_anchor_doctor as md

class TestMdAnchorDoctor(unittest.TestCase):
    def test_cjk_duplicate_headings_and_fenced_code_exclusion(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "guide.md").write_text("""# 安装指南
## Setup
## Setup
<a id="custom-tag"></a>
```markdown
[fake broken](missing_inside_code.md#nope)
```
[ok cjk](#安装指南)
[ok dup](#setup-1)
[ok html](#custom-tag)
[ok line](guide.md#L10-L20)
[bad anchor](#setu)
[bad file](nope.md)
""", encoding="utf-8")
            rep = md.audit_directory(p)
            self.assertEqual(rep["issue_count"], 2)
            kinds = {i["kind"] for i in rep["issues"]}
            self.assertEqual(kinds, {"broken_anchor", "broken_file"})
            anchor_iss = [i for i in rep["issues"] if i["kind"] == "broken_anchor"][0]
            self.assertEqual(anchor_iss["suggestion"], "#setup")

if __name__ == "__main__":
    unittest.main()
