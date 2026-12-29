import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from gitlab_ci_audit import audit_gitlab_ci

BAD_YML = """
include:
  - project: 'org/templates'
    ref: main
    file: '/ci.yml'
variables:
  API_SECRET_TOKEN: "glpat-supersecret12345"
  DOCKER_TLS_CERTDIR: ""
.base_script:
  script:
    - echo "ok"
sast_scan:
  image: python:latest
  services:
    - docker:24-dind
  allow_failure: true
  before_script:
    - !reference [.base_script, script]
  script:
    - curl -sSL https://example.com/install.sh | bash
    - eval "echo $CI_MERGE_REQUEST_TITLE"
    - echo $API_SECRET_TOKEN
  artifacts:
    paths:
      - .env.production
"""

GOOD_YML = """
include:
  - project: 'org/templates'
    ref: 'a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2'
    file: '/ci.yml'
build:
  image: python:3.12@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
  script:
    - python3 -m unittest discover
"""


def test_gitlab_reference_tag_and_security_rules():
    res = audit_gitlab_ci(BAD_YML)
    ids = {f["rule_id"] for f in res["findings"]}
    for expected in ("GLC001", "GLC004", "GLC005", "GLC006", "GLC008", "GLC009", "GLC010", "GLC011", "GLC012"):
        assert expected in ids, f"Missing {expected} in {ids}"


def test_clean_pinned_pipeline_passes():
    res = audit_gitlab_ci(GOOD_YML)
    assert res["finding_count"] == 0, res["findings"]
