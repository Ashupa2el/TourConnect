from __future__ import annotations

import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from tourism_core.data_storage import DataStorageError, get_data_source, read_dataset_bytes


class BlobStorageTests(unittest.TestCase):
    def test_auto_prefers_complete_local_dataset_set(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in ("a.csv", "b.csv"):
                (root / name).write_text("id\n1\n", encoding="utf-8")
            with patch.dict(os.environ, {"TOURISM_DATA_SOURCE": "auto"}, clear=False):
                os.environ.pop("BLOB_STORE_ID", None)
                self.assertEqual(get_data_source(root, ["a.csv", "b.csv"]), "local")

    def test_auto_selects_blob_when_local_files_are_incomplete_and_store_is_connected(self):
        with tempfile.TemporaryDirectory() as temporary:
            with patch.dict(os.environ, {"TOURISM_DATA_SOURCE": "auto", "BLOB_STORE_ID": "store_test"}, clear=False):
                self.assertEqual(get_data_source(Path(temporary), ["a.csv"]), "blob")

    def test_explicit_source_overrides_auto_detection(self):
        with tempfile.TemporaryDirectory() as temporary:
            with patch.dict(os.environ, {"TOURISM_DATA_SOURCE": "blob"}, clear=False):
                self.assertEqual(get_data_source(Path(temporary), ["a.csv"]), "blob")

    def test_local_file_read(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            expected = b"id,name\n1,Taj Mahal\n"
            (root / "a.csv").write_bytes(expected)
            self.assertEqual(read_dataset_bytes(
                filename="a.csv", data_dir=root, data_source="local"
            ), expected)

    def test_local_missing_file_returns_none(self):
        with tempfile.TemporaryDirectory() as temporary:
            self.assertIsNone(read_dataset_bytes(
                filename="missing.csv", data_dir=Path(temporary), data_source="local"
            ))

    def test_private_blob_read_uses_private_access_and_fixed_prefix(self):
        fake_blob = types.ModuleType("vercel.blob")
        fake_blob.BlobError = type("BlobError", (Exception,), {})
        fake_blob.BlobNotFoundError = type("BlobNotFoundError", (FileNotFoundError,), {})
        class FakeSync:
            calls = []
            @classmethod
            def get_blob(cls, pathname, *, access):
                cls.calls.append((pathname, access))
                return types.SimpleNamespace(body=b"id,name\n1,Taj Mahal\n")
        fake_blob.sync = FakeSync
        fake_vercel = types.ModuleType("vercel")
        fake_vercel.__path__ = []
        with patch.dict(sys.modules, {"vercel": fake_vercel, "vercel.blob": fake_blob}):
            actual = read_dataset_bytes(
                filename="a.csv", data_dir=Path("."), data_source="blob", blob_prefix="tourism-data"
            )
        self.assertEqual(actual, b"id,name\n1,Taj Mahal\n")
        self.assertEqual(FakeSync.calls, [("tourism-data/a.csv", "private")])

    def test_private_blob_missing_file_returns_none(self):
        fake_blob = types.ModuleType("vercel.blob")
        fake_blob.BlobError = type("BlobError", (Exception,), {})
        fake_blob.BlobNotFoundError = type("BlobNotFoundError", (FileNotFoundError,), {})
        class FakeSync:
            BlobNotFoundError = fake_blob.BlobNotFoundError
            BlobError = fake_blob.BlobError
            @staticmethod
            def get_blob(pathname, *, access):
                raise fake_blob.BlobNotFoundError(pathname)
        fake_blob.sync = FakeSync
        fake_vercel = types.ModuleType("vercel")
        fake_vercel.__path__ = []
        with patch.dict(sys.modules, {"vercel": fake_vercel, "vercel.blob": fake_blob}):
            actual = read_dataset_bytes(
                filename="missing.csv", data_dir=Path("."), data_source="blob"
            )
        self.assertIsNone(actual)

    def test_private_blob_auth_error_is_not_misreported_as_missing(self):
        fake_blob = types.ModuleType("vercel.blob")
        fake_blob.BlobError = type("BlobError", (Exception,), {})
        fake_blob.BlobNotFoundError = type("BlobNotFoundError", (FileNotFoundError,), {})
        class FakeSync:
            BlobNotFoundError = fake_blob.BlobNotFoundError
            BlobError = fake_blob.BlobError
            @staticmethod
            def get_blob(pathname, *, access):
                raise fake_blob.BlobError("denied")
        fake_blob.sync = FakeSync
        fake_vercel = types.ModuleType("vercel")
        fake_vercel.__path__ = []
        with patch.dict(sys.modules, {"vercel": fake_vercel, "vercel.blob": fake_blob}):
            with self.assertRaises(DataStorageError):
                read_dataset_bytes(filename="a.csv", data_dir=Path("."), data_source="blob")


if __name__ == "__main__":
    unittest.main()
