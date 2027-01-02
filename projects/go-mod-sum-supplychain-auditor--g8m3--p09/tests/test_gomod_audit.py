import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from gomod_audit import audit_go_supplychain


def test_v2_gopkg_exemption_and_replace_rhs_typosquat():
    good = """
module example.com/clean
go 1.23
require(
    gopkg.in/yaml.v3 v3.0.1
)
"""
    good_sum = "gopkg.in/yaml.v3 v3.0.1 h1:fxVm/GzAzEWqLHuvctI91KS9hhNmmWOoWu0XTYJS7CA=\n"
    assert audit_go_supplychain(good, good_sum)["finding_count"] == 0

    bad = """
module example.com/bad
go 1.23
require github.com/gin-gonic/gin v1.9.1
replace github.com/gin-gonic/gin => github.com/boltdb-go/bolt v0.0.0-20260101120000-abcdef012345
"""
    ids = {f["rule_id"] for f in audit_go_supplychain(bad, "")["findings"]}
    assert {"GOM006", "GOM007", "GOM009"}.issubset(ids), ids
