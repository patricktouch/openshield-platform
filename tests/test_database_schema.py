import ast
import sqlite3
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
MAIN_PY = REPO_ROOT / "backend" / "main.py"

EXPECTED_TABLES = {
    "assets",
    "scanners",
    "scans",
    "scan_results",
    "discovered_services",
    "findings",
    "authentication_profiles",
    "credential_profiles",
    "compliance_assessments",
    "compliance_results",
    "windows_agent_reports",
}

EXPECTED_COLUMNS = {
    "compliance_assessments": {
        "id",
        "scan_id",
        "asset_id",
        "framework",
        "benchmark",
        "benchmark_level",
        "assessment_scope",
        "total_checks",
        "passed_checks",
        "failed_checks",
        "not_applicable_checks",
        "error_checks",
        "score",
        "created_at",
    },
    "compliance_results": {
        "assessment_id",
        "control_id",
        "title",
        "status",
        "severity",
        "evidence",
        "remediation",
        "created_at",
    },
    "windows_agent_reports": {
        "hostname",
        "ip_address",
        "agent_version",
        "os_caption",
        "os_version",
        "os_build",
        "raw_json",
        "collected_at",
    },
}



def extract_init_db_sql():
    """Extract literal SQL passed to execute() inside init_db()."""
    source = MAIN_PY.read_text(encoding="utf-8")
    tree = ast.parse(source)

    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "init_db":
            sql_statements = []

            for child in ast.walk(node):
                if not isinstance(child, ast.Call):
                    continue

                if not isinstance(child.func, ast.Attribute):
                    continue

                if child.func.attr != "execute":
                    continue

                if not child.args:
                    continue

                first_arg = child.args[0]

                if isinstance(first_arg, ast.Constant) and isinstance(
                    first_arg.value, str
                ):
                    sql_statements.append(first_arg.value)

            return sql_statements

    raise AssertionError("init_db() was not found")


class DatabaseSchemaTests(unittest.TestCase):

    def test_init_db_defines_required_tables(self):
        sql_statements = extract_init_db_sql()

        conn = sqlite3.connect(":memory:")

        try:
            for statement in sql_statements:
                conn.execute(statement)

            actual_tables = {
                row[0]
                for row in conn.execute(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                    """
                )
                if not row[0].startswith("sqlite_")
            }
        finally:
            conn.close()

        missing = EXPECTED_TABLES - actual_tables

        self.assertFalse(
            missing,
            f"init_db() is missing tables: {sorted(missing)}",
        )

    def test_reconstructed_tables_define_required_columns(self):
        sql_statements = extract_init_db_sql()

        conn = sqlite3.connect(":memory:")

        try:
            for statement in sql_statements:
                conn.execute(statement)

            for table, expected_columns in EXPECTED_COLUMNS.items():
                actual_columns = {
                    row[1]
                    for row in conn.execute(
                        f"PRAGMA table_info({table})"
                    )
                }

                missing = expected_columns - actual_columns

                self.assertFalse(
                    missing,
                    f"{table} is missing columns: {sorted(missing)}",
                )
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
