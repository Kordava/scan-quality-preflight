"""Verify scan-quality-preflight through its installed CLI."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path



def command(*args, expected=0, input=None, cwd=None):
    """Run the installed command and require the expected exit status."""
    result = subprocess.run(["scan-quality-preflight", *args], input=input, text=True, cwd=cwd,
                            capture_output=True, timeout=12)
    if result.returncode != expected:
        raise AssertionError(f"status {result.returncode}: {result.stderr}")
    return result


class CommandTests(unittest.TestCase):
    """Exercise the external command and its resulting state."""


    def test_quality_classes(self):
        """Verify independent sharpness and exposure measurements on real PGM inputs."""
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "scan.pgm"
            for samples, status, sharpness, exposure, issues in (
                    ("0 100 0 100 " * 3, 0, 40000, 0, []),
                    ("65 " * 12, 3, 0, 0, ["sharpness"]),
                    ("255 " * 12, 3, 0, 100, ["overexposure", "sharpness"])):
                path.write_text("P2\n4 3\n255\n" + samples)
                received = json.loads(command(path, expected=status).stdout)
                self.assertEqual(received["issues"], issues)
                self.assertEqual(received["measured"], {"sharpness": sharpness, "overexposed_percent": exposure})
                self.assertEqual(received["thresholds"], {"min_sharpness": 1000, "max_overexposed_percent": 20})
            path.write_text("broken")
            self.assertEqual(json.loads(command(path, expected=2).stdout)["status"], "read_error")


if __name__ == "__main__":
    unittest.main()
