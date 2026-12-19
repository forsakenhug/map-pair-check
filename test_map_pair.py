import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CID = "6b749ab7-4de5-44cc-82a5-b539fe429495"
OTHER = "70c8c34d-25af-4111-9aa1-84f3be0e4170"
CLI = Path(__file__).with_name("map_pair.py")


class PairCheck(unittest.TestCase):
    def invoke(self, js=None, override=None, expected=None):
        with tempfile.TemporaryDirectory() as root:
            bundle = Path(root) / "app.js"
            source_map = Path(root) / "app.js.map"
            bundle.write_text(js if js is not None else f"console.log(1);\n//# debugId={CID}\n", encoding="utf-8")
            doc = {"version": 3, "sources": ["src/app.js", "src/feature.js"], "mappings": "AAAA",
                   "debug_id": CID, "sourcesContent": ["console.log(1)", None]}
            doc.update(override or {})
            source_map.write_text(json.dumps(doc), encoding="utf-8")
            cmd = [sys.executable, str(CLI), str(bundle), str(source_map)]
            if expected is not None:
                cmd.extend(["--expected-debug-id", expected])
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            return result.returncode, json.loads(result.stdout) if result.stdout else None

    def test_success_and_missing_embedded_source(self):
        code, report = self.invoke(expected=CID.upper())
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "match")
        self.assertEqual(report["sourcesWithoutEmbeddedText"], 1)

    def test_mismatched_map(self):
        code, report = self.invoke(override={"debug_id": OTHER})
        self.assertEqual((code, report["status"]), (1, "pair_mismatch"))

    def test_stale_pair_for_event(self):
        code, report = self.invoke(expected=OTHER)
        self.assertEqual((code, report["status"]), (1, "event_mismatch"))

    def test_missing_bundle_id(self):
        code, report = self.invoke(js="console.log(1)")
        self.assertEqual((code, report["status"]), (1, "missing_debug_id"))

    def test_indexed_map_unsupported(self):
        self.assertEqual(self.invoke(override={"sections": []})[0], 2)

    def test_conflicting_map_ids(self):
        self.assertEqual(self.invoke(override={"debugId": OTHER})[0], 2)

    def test_conflicting_bundle_ids(self):
        self.assertEqual(self.invoke(js=f"//# debugId={CID}\n//# debugId={OTHER}\n")[0], 2)


if __name__ == "__main__":
    unittest.main()
