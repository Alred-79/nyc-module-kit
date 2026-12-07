import unittest
from contextlib import redirect_stdout
from io import StringIO
import json

from sponsor_tools import _tag_bedrock_client, draft_friendly_message, simulate_neighborhood_e2b


class FakeSandbox:
    def __init__(self):
        self.killed = False
        self.code = None

    def run_code(self, code, timeout):
        self.code = code
        stream = StringIO()
        with redirect_stdout(stream):
            exec(code, {"__name__": "__main__"})
        logs = type("Logs", (), {"stdout": [stream.getvalue()]})()
        return type("Result", (), {"logs": logs, "error": None})()

    def kill(self):
        self.killed = True


class SponsorAdapters(unittest.TestCase):
    def test_e2b_is_offline_bounded_and_destroyed(self):
        box = FakeSandbox()
        seen = {}
        def factory(**kwargs):
            seen.update(kwargs)
            return box
        # This adapter uses the real source files, so the fake only covers lifecycle/schema.
        result = simulate_neighborhood_e2b(20, sandbox_factory=factory)
        self.assertGreaterEqual(result["group_count"], 0)
        self.assertGreaterEqual(result["placed_count"], 0)
        self.assertFalse(seen["allow_internet_access"])
        self.assertFalse(seen["network"]["allow_public_traffic"])
        self.assertEqual(seen["timeout"], 300)
        self.assertTrue(box.killed)
        self.assertIn("find_candidate_groups", box.code)

    def test_e2b_rejects_unbounded_simulation_sizes(self):
        with self.assertRaises(ValueError):
            simulate_neighborhood_e2b(1001, sandbox_factory=lambda **_: None)

    def test_deep_agent_message_uses_only_approved_context_and_cannot_act(self):
        class Agent:
            def invoke(self, request, **kwargs):
                self.request = request
                self.config = kwargs.get("config")
                return {"messages": [type("Message", (), {"content": "Join us for games."})()]}
        agent = Agent()
        text = draft_friendly_message({"activity_tags": ["games"], "shared_time": "Saturday afternoon"},
            agent_factory=lambda: agent)
        self.assertEqual(text, "Join us for games.")
        self.assertEqual(agent.config["metadata"]["module"], "borough-buddy")
        with self.assertRaises(ValueError):
            draft_friendly_message({"resident_names": ["private"]}, agent_factory=lambda: agent)

    def test_bedrock_request_gets_module_metadata(self):
        registered = {}
        class Events:
            def register(self, name, callback):
                registered[name] = callback
        client = type("Client", (), {"meta": type("Meta", (), {"events": Events()})()})()
        _tag_bedrock_client(client)
        for operation in ("Converse", "ConverseStream"):
            callback = registered[f"before-parameter-build.bedrock-runtime.{operation}"]
            params = {}
            callback(params)
            self.assertEqual(params["requestMetadata"]["module"], "borough-buddy")
            with self.assertRaisesRegex(RuntimeError, "cannot send model tools"):
                callback({"toolConfig": {"tools": [{"toolSpec": {"name": "read_file"}}]}})


if __name__ == "__main__":
    unittest.main()
