import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]


def invoke(*args):
    return subprocess.run([sys.executable, "-m", "veyra", *args], cwd=ROOT,
                          capture_output=True, text=True, timeout=15)


class CommandTests(unittest.TestCase):
    def test_check_only(self):
        cmd = invoke("--check", "-e", "print(1 / 0)")
        self.assertEqual(cmd.returncode, 0)
        self.assertIn("OK", cmd.stdout)

    def test_diagnostic(self):
        cmd = invoke("-e", "let a = 1\nprint(a / 0)")
        self.assertEqual(cmd.returncode, 1)
        self.assertIn("<eval>:2:9", cmd.stderr)
        self.assertIn("division by zero", cmd.stderr)
        self.assertNotIn("Traceback", cmd.stderr)

    def test_diagnostic_caret_after_tab(self):
        source = "print(12\t/ 0)"
        cmd = invoke("-e", source)
        self.assertEqual(cmd.returncode, 1)
        lines = cmd.stderr.splitlines()
        self.assertIn("<eval>:1:10", lines[0])
        self.assertNotIn("\t", lines[1])
        self.assertIn("print(12    / 0)", lines[1])
        self.assertEqual(lines[1].index("/"), lines[2].index("^"))

    def test_cli_checkpoint_round_trip_and_failure(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.json"
            train = invoke("examples/xor.vey", "--save", path)
            self.assertEqual(train.returncode, 0, train.stderr)
            predict = invoke("--load", path, "examples/predict.vey")
            self.assertEqual(predict.returncode, 0, predict.stderr)
            self.assertIn("Class 1", predict.stdout)
            saved = path.read_bytes()
            failure = invoke("--save", path, "-e", "param p = 1; assert(false)")
            self.assertEqual(failure.returncode, 1)
            self.assertEqual(path.read_bytes(), saved)
            path.write_text("{bad}")
            failure = invoke("--load", path, "-e", "print(1)")
            self.assertEqual(failure.returncode, 1)
            self.assertNotIn("Traceback", failure.stderr)

    def test_invalid_flags(self):
        for args in [("--budget", "0"), ("--seed", "-1"), ("--save", "test.vey")]:
            self.assertEqual(invoke(*args, "-e", "print(1)").returncode, 2)
