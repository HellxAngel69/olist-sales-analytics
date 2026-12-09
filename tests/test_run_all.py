import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import run_all


class LoaderSchedulingTest(unittest.TestCase):
    def test_failed_loader_reports_each_outcome_and_blocks_audit(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for script, code in (("run_pipeline.py", 0), ("catalog/etl_catalog.py", 7),
                                 ("service/etl/etl_service.py", 0)):
                path = root / script
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(f"raise SystemExit({code})", encoding="utf-8")
            output = StringIO()
            with patch.object(run_all, "ROOT", root), redirect_stdout(output):
                with self.assertRaisesRegex(ValueError, "Warehouse audit skipped"):
                    run_all.run_loaders(root, root / "config.ini", "")
            self.assertIn("[Catalog] FAILED:", output.getvalue())
            self.assertIn("Sales=OK, Catalog=FAILED, Service=OK", output.getvalue())

    def test_all_three_loaders_start_before_any_finishes(self):
        # Each child waits for both peers. A sequential runner times out on its first child.
        worker = """\
import sys
import time
from pathlib import Path

directory = Path(sys.argv[sys.argv.index("--data") + 1])
(directory / (Path(__file__).stem + ".started")).touch()
deadline = time.monotonic() + 10
while len(list(directory.glob("*.started"))) < 3:
    if time.monotonic() > deadline:
        sys.exit("Peer loaders did not start")
    time.sleep(0.02)
"""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for script in ("run_pipeline.py", "catalog/etl_catalog.py", "service/etl/etl_service.py"):
                path = root / script
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(worker, encoding="utf-8")
            with patch.object(run_all, "ROOT", root):
                run_all.run_loaders(root, root / "config.ini", "")
