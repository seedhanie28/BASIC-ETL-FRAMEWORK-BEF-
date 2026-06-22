import tempfile
import unittest
from pathlib import Path

from etl_framework.scaffold import create_job_scaffold


class JobScaffoldTest(unittest.TestCase):
    def test_creates_job_config_and_query_draft(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = create_job_scaffold(root, "inventory_daily")

            self.assertTrue(result.job_config.is_file())
            self.assertTrue(result.query_file.is_file())
            self.assertIn(
                "query: sql/oracle/inventory_daily.sql",
                result.job_config.read_text(encoding="utf-8"),
            )
            self.assertIn(
                ":start_date",
                result.query_file.read_text(encoding="utf-8"),
            )

    def test_refuses_to_overwrite_existing_job(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_job_scaffold(root, "inventory")

            with self.assertRaises(FileExistsError):
                create_job_scaffold(root, "inventory")

    def test_rejects_invalid_job_name(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                create_job_scaffold(Path(directory), "Inventory-Daily")


if __name__ == "__main__":
    unittest.main()
