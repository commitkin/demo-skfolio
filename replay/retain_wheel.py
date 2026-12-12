"""Retain this execution's candidate wheel for the separate downstream-fix control."""
import os
from pathlib import Path
import subprocess
import sys
import time

root = Path(os.environ["TMPDIR"])
evidence = Path(os.environ["RUNNER_TEMP"]) / "control-input.whl"
with subprocess.Popen(sys.argv[1:]) as runner:
    while runner.poll() is None:
        matches = list(root.glob("commitkin-run-*/candidate/change.whl"))
        if matches and not evidence.exists():
            os.link(matches[0], evidence)
        time.sleep(0.25)
    sys.exit(runner.returncode)
