import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import run_all


class LoaderSchedulingTest(unittest.TestCase):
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
