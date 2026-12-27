"""Exercise the metadata-only workflow with a temporary build stamp."""
from io import BytesIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import check_zenodo


class MetadataCheck(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "process_data.py").write_text('REC = os.getenv("GS_ZENODO_RECORD", "123")')
        self.state = self.root / ".zenodo_state.json"
        self.previous = "2025-01-01T01:02:03+00:00"
        self.state.write_text(json.dumps({"123": self.previous}))
        self.out = self.root / "output"

    def check(self, updated, force=False):
        response = BytesIO(json.dumps({"updated": updated}).encode())
        env = {"GITHUB_OUTPUT": str(self.out), "FORCE": str(force).lower()}
        with patch.dict(os.environ, env, clear=True), patch.object(check_zenodo, "HERE", self.root), \
                patch.object(check_zenodo, "urlopen", return_value=response):
            check_zenodo.check_record()
        self.assertEqual(json.loads(self.state.read_bytes()), {"123": self.previous})
        return dict(line.split("=", 1) for line in self.out.read_text().splitlines())

    def test_unchanged(self):
        self.assertEqual(self.check(self.previous),
                         {"changed": "false", "rec": "123", "updated": self.previous})

    def test_force(self):
        self.assertEqual(self.check(self.previous, force=True)["changed"], "true")

    def test_new_timestamp(self):
        updated = "2025-01-02T01:02:03+00:00"
        self.assertEqual(self.check(updated), {"changed": "true", "rec": "123", "updated": updated})

    def test_invalid_timestamp_stops_without_output(self):
        with self.assertRaises(ValueError):
            self.check("unknown")
        self.assertFalse(self.out.exists())
        self.assertEqual(json.loads(self.state.read_bytes()), {"123": self.previous})


if __name__ == "__main__":
    unittest.main()
