import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from gomod_audit import audit_go_supplychain

BAD_MOD = """
module example.com/app
toolchain go1.23.4
require (
    github.com/boltdb-go/bolt v1.3.1
    github.com/foo/bar v0.0.0-20260101120000-abcdef012345
    github.com/acme/lib v2.1.0
)
replace github.com/foo/bar => ../local-bar
"""

BAD_SUM = """
github.com/boltdb-go/bolt v1.3.1 badhash
"""

GOOD_MOD = """
module example.com/clean
go 1.23
require (
    golang.org/x/sync v0.8.0
)
"""

GOOD_SUM = """
golang.org/x/sync v0.8.0 h1:3NFvSEYkUoMifnESzZl15y791HH1qU2xm6eCJU5ZPXQ=
golang.org/x/sync v0.8.0/go.mod h1:Czt+wKu1gCyEFDUtn0jG5QVvpJ6rzVqr5aXyt9drQfk=
"""


def test_detects_supplychain_risks():
    res = audit_go_supplychain(BAD_MOD, BAD_SUM)
    ids = {f["rule_id"] for f in res["findings"]}
    for exp in ("GOM001", "GOM002", "GOM003", "GOM005", "GOM006", "GOM007", "GOM008", "GOM009"):
        assert exp in ids, f"Missing {exp} in {ids}"


def test_clean_gomod_and_gosum_passes():
    res = audit_go_supplychain(GOOD_MOD, GOOD_SUM)
    assert res["finding_count"] == 0, res["findings"]
