"""Smoke tests for the release gate's command-line preflight."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class ReleasePreflightTest(unittest.TestCase):
    def test_missing_maven_prints_not_ready_without_running_gates(self):
        release = Path(__file__).with_name("release.py").resolve()
        with tempfile.TemporaryDirectory() as empty:
            proc = subprocess.run(
                [sys.executable, str(release)], cwd=empty,
                env={**os.environ, "PATH": empty},
                capture_output=True, text=True, timeout=10,
            )

        self.assertEqual(proc.returncode, 1)
        self.assertIn("mvn not found on PATH", proc.stderr)
        self.assertIn("RELEASE NOT READY", proc.stdout)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertNotIn("gate:", proc.stdout)


if __name__ == "__main__":
    unittest.main()
