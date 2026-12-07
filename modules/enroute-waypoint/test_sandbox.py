"""E2B jobs with a fake sandbox. No key, no network."""
import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from backend import elevator_score, mta, sandbox
from backend.elevator_check import verify_elevator_out
from backend.watch import Watch

CASE = next(c for c in elevator_score.load_cases() if c["id"] == "two-riders-bad-history")


class FakeSandbox:
    """Runs the job's real code in a separate Python process, with the files it was given."""
    sandbox_id = "sbx-1"

    def __init__(self, stdout=None, error=None, raises=None):
        self.stdout, self.error, self.raises = stdout, error, raises
        self.written, self.killed = {}, 0
        self.files = SimpleNamespace(write=lambda path, data: self.written.__setitem__(path, data))

    def run_code(self, code, timeout):
        if self.raises:
            raise self.raises
        out = self.stdout
        if out is None and not self.error:
            with tempfile.TemporaryDirectory() as folder:
                for path, data in self.written.items():
                    Path(folder, Path(path).name).write_bytes(data)
                out = subprocess.run([sys.executable, "-I", "-c", code.replace("/tmp/job", folder)], env={},
                                     capture_output=True, text=True, check=True).stdout
        return SimpleNamespace(error=self.error, logs=SimpleNamespace(stdout=[out or ""]))

    def kill(self):
        self.killed += 1


class Jobs(unittest.TestCase):
    def run_check(self, box):
        self.create, self.lines = Mock(return_value=box), []
        self.report, self.inputs = elevator_score.build(CASE)
        return sandbox.check_elevator(self.report, self.inputs, create=self.create, record=self.lines.append)

    def test_the_real_check_runs_alone_and_gives_the_same_answer(self):
        box = FakeSandbox()
        found = self.run_check(box)
        self.assertEqual(found, {**verify_elevator_out(self.report, self.inputs), "sandbox_run_id": "sbx-1"})
        self.assertEqual(box.killed, 1)

    def test_internet_off_no_environment_and_a_timeout(self):
        with patch.dict(os.environ, {"E2B_API_KEY": "e2b-secret", "AWS_SECRET_ACCESS_KEY": "aws-secret"}):
            box = FakeSandbox()
            self.run_check(box)
        options = self.create.call_args.kwargs
        self.assertIs(options["allow_internet_access"], False)
        self.assertEqual(options["network"], {"allow_public_traffic": False})
        self.assertLessEqual(options["timeout"], 60)
        self.assertNotIn("envs", options)
        sent = b"".join(box.written.values()) + json.dumps(self.lines).encode()
        self.assertNotIn(b"secret", sent)

    def test_every_job_is_logged(self):
        self.run_check(FakeSandbox())
        line, = self.lines
        self.assertEqual(set(line), {"job_id", "module", "template", "sandbox_id", "created_at", "killed_at", "seconds",
                                     "internet", "input_hashes", "output_hashes", "exit", "est_cost"})
        self.assertEqual((line["exit"], line["internet"], len(line["input_hashes"])), ("ok", False, 3))

    def test_failed_jobs_are_killed_and_their_output_is_not_trusted(self):
        good = verify_elevator_out(*elevator_score.build(CASE))
        for box in (FakeSandbox(raises=TimeoutError()), FakeSandbox(error=SimpleNamespace(name="ValueError")),
                    FakeSandbox("not json"), FakeSandbox("[]"), FakeSandbox(json.dumps({**good, "result": "yes"})),
                    FakeSandbox(json.dumps({**good, "report_id": "another"}))):
            with self.assertRaises(sandbox.SandboxFailed):
                self.run_check(box)
            self.assertEqual(box.killed, 1)

    def test_no_key_says_so_and_starts_nothing(self):
        with patch.dict(os.environ):
            os.environ.pop("E2B_API_KEY", None)
            with self.assertRaisesRegex(sandbox.SandboxUnavailable, "E2B_API_KEY is not set"):
                sandbox.run_job("1", {})
            self.assertFalse(sandbox.available())
            done = Watch(data=mta.MtaData(use_saved=True), publish=Mock()).report_elevator("EL708", reporter="a")
        self.assertEqual(done["sandbox"]["used"], False)
        self.assertIn("E2B_API_KEY is not set", done["sandbox"]["note"])
        self.assertIsNone(done["verification"]["sandbox_run_id"])

    def test_a_refused_key_is_not_repeated_in_the_message(self):
        with self.assertRaises(sandbox.SandboxUnavailable) as caught:
            sandbox.run_job("1", {}, create=Mock(side_effect=RuntimeError("bad key e2b-secret")), record=Mock())
        self.assertNotIn("secret", str(caught.exception))

    def test_only_a_jpeg_comes_back_from_the_photo_job(self):
        jpeg = b"\xff\xd8\xff\xe0 pixels"
        self.assertEqual(sandbox.clean_photo(b"raw", record=Mock(), create=Mock(
            return_value=FakeSandbox(base64.b64encode(jpeg).decode() + "\n"))), jpeg)
        for out in ("", "???", base64.b64encode(b"<html>").decode()):
            with self.assertRaises(sandbox.SandboxFailed):
                sandbox.clean_photo(b"raw", record=Mock(), create=Mock(return_value=FakeSandbox(out or " ")))

    def test_the_photo_job_drops_exif(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed")
        import io
        exif, photo = Image.Exif(), io.BytesIO()
        exif[0x010F] = "SecretPhoneMaker"
        Image.new("RGB", (2000, 1000), "white").save(photo, format="JPEG", exif=exif)
        self.assertIn(b"SecretPhoneMaker", photo.getvalue())
        clean = sandbox.clean_photo(photo.getvalue(), create=Mock(return_value=FakeSandbox()), record=Mock())
        self.assertNotIn(b"SecretPhoneMaker", clean)
        self.assertEqual(Image.open(io.BytesIO(clean)).size, (1024, 512))


if __name__ == "__main__":
    unittest.main()
