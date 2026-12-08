"""Check the billing boundary before deployment without contacting AWS."""

import json
import subprocess
import unittest
from unittest.mock import patch

import deploy_phone


class PreflightTests(unittest.TestCase):
    def cli(self, cmd, **kwargs):
        self.assertEqual(cmd[1:5], ["--profile", "blueprint", "--region", "us-east-2"])
        if "get-caller-identity" in cmd:
            return json.dumps({"Account": "000000000000"})
        if "get-inference-profile" in cmd:
            return json.dumps({"inferenceProfileArn": "profile", "models": [{"modelArn": "model"}]})
        if "converse" in cmd:
            return json.dumps({"output": {"message": {"content": self.reply}}})
        if "describe-managed-prefix-lists" in cmd:
            return json.dumps({"PrefixLists": [{"PrefixListId": "pl-test"}]})
        self.fail(f"Unexpected AWS call {cmd}")

    def test_failed_tool_use_stops_before_provisioning(self):
        self.reply = [{"text": "I can help."}]
        with (
            patch("sys.argv", ["deploy_phone"]),
            patch.object(subprocess, "check_output", self.cli),
            patch.object(subprocess, "run") as run,
        ):
            with self.assertRaisesRegex(SystemExit, "did not return"):
                deploy_phone.main()
            run.assert_not_called()

    def test_preflight_succeeds_without_provisioning(self):
        self.reply = [{"toolUse": {"name": "check"}}]
        with (
            patch("sys.argv", ["deploy_phone", "--preflight"]),
            patch.object(subprocess, "check_output", self.cli),
            patch.object(subprocess, "run") as run,
        ):
            deploy_phone.main()
            run.assert_not_called()
