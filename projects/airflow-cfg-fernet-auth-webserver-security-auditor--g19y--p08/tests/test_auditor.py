import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_airflow_cfg


class TestAirflowAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        bad = """
[core]
fernet_key = temporary_key
load_examples = True
[database]
sql_alchemy_conn = postgresql+psycopg2://airflow:secretpass@db:5432/airflow
[webserver]
secret_key = temporary_key
expose_config = True
[api]
auth_backends = airflow.api.auth.backend.default
"""
        ids = {f["rule_id"] for f in audit_airflow_cfg(bad)}
        self.assertTrue({"AIRFLOW-CRYPTO-001", "AIRFLOW-CRYPTO-002", "AIRFLOW-WEB-001", "AIRFLOW-API-001", "AIRFLOW-DAG-001", "AIRFLOW-DB-001"}.issubset(ids))

        good = """
[core]
fernet_key = aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
load_examples = False
[database]
sql_alchemy_conn_cmd = /usr/local/bin/get-airflow-db-uri
[webserver]
secret_key = bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb
expose_config = False
[api]
auth_backends = airflow.api.auth.backend.session
"""
        self.assertEqual(audit_airflow_cfg(good), [])


if __name__ == "__main__":
    unittest.main()
