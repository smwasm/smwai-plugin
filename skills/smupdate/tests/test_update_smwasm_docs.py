import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).parents[1] / "scripts" / "update_smwasm_docs.py"
SPEC = importlib.util.spec_from_file_location("update_smwasm_docs", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class SynchronizeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.manager = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def run_sync(self, docs):
        query = json.dumps(docs).encode()

        def fetch(url, _timeout, _insecure):
            if url.endswith("/query/docs"):
                return query
            return f"document for {url.rsplit('/', 1)[-1]}".encode()

        with patch.object(MODULE, "fetch_bytes", side_effect=fetch):
            return MODULE.synchronize(self.manager, "https://example.test", 1, False, True), query

    def test_download_delete_change_and_missing_local_file(self):
        first, first_query = self.run_sync({"alpha": "1", "beta": "1"})
        self.assertEqual(first["downloaded"], ["alpha", "beta"])
        saved_query = (self.manager / "md" / "lastquery.txt").read_text(encoding="utf-8")
        self.assertEqual(saved_query, json.dumps(json.loads(first_query), ensure_ascii=False, indent=2) + "\n")

        second, _ = self.run_sync({"beta": "2", "gamma": "1"})
        self.assertEqual(second["deleted"], ["alpha"])
        self.assertEqual(second["downloaded"], ["beta", "gamma"])
        self.assertFalse((self.manager / "md" / "alpha.md").exists())

        (self.manager / "md" / "beta.md").unlink()
        third, _ = self.run_sync({"beta": "2", "gamma": "1"})
        self.assertEqual(third["downloaded"], ["beta"])
        self.assertEqual(third["skipped"], ["gamma"])


if __name__ == "__main__":
    unittest.main()
