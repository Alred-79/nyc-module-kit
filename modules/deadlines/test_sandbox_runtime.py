import unittest
from types import SimpleNamespace

from sandbox_runtime import run_packet_code


class FakeSandbox:
    sandbox_id = "synthetic-sandbox"

    def __init__(self, error=None, kill_fails=False):
        self.error = error
        self.kill_fails = kill_fails
        self.killed = False
        self.timeout = None

    def run_code(self, code, timeout):
        self.timeout = timeout
        return SimpleNamespace(error=self.error, logs=SimpleNamespace(stdout=["ok"]))

    def kill(self):
        if self.kill_fails:
            raise RuntimeError("kill failed")
        self.killed = True


class SandboxRuntimeTests(unittest.TestCase):
    def test_offline_creation_and_lifecycle(self):
        sandbox, kwargs, logs = FakeSandbox(), {}, []
        def factory(**options):
            kwargs.update(options)
            return sandbox
        result = run_packet_code("print('ok')", sandbox_factory=factory, log=logs.append)
        self.assertEqual(result.logs.stdout, ["ok"])
        self.assertEqual(kwargs["template"], "nyc-pdf")
        self.assertFalse(kwargs["allow_internet_access"])
        self.assertFalse(kwargs["network"]["allow_public_traffic"])
        self.assertEqual(kwargs["timeout"], 60)
        self.assertEqual(sandbox.timeout, 45)
        self.assertTrue(sandbox.killed)
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["exit"], "success")
        self.assertIsNotNone(logs[0]["killed_at"])

    def test_job_error_still_kills_and_logs_failure(self):
        sandbox, logs = FakeSandbox(error=object()), []
        with self.assertRaises(RuntimeError):
            run_packet_code("print('ok')", sandbox_factory=lambda **_: sandbox, log=logs.append)
        self.assertTrue(sandbox.killed)
        self.assertEqual(logs[0]["exit"], "failed")

    def test_kill_failure_is_not_reported_as_killed(self):
        sandbox, logs = FakeSandbox(kill_fails=True), []
        with self.assertRaisesRegex(RuntimeError, "sandbox kill failed"):
            run_packet_code("print('ok')", sandbox_factory=lambda **_: sandbox, log=logs.append)
        self.assertEqual(logs[0]["exit"], "kill_failed")
        self.assertIsNone(logs[0]["killed_at"])

    def test_create_failure_is_logged(self):
        logs = []
        def factory(**options):
            raise RuntimeError("create failed")
        with self.assertRaisesRegex(RuntimeError, "create failed"):
            run_packet_code("print('ok')", sandbox_factory=factory, log=logs.append)
        self.assertEqual(logs[0]["exit"], "create_failed")


if __name__ == "__main__":
    unittest.main()
