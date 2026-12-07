"""Concrete fixed-code renderer for PacketPipeline's trusted host wiring."""
import json
from pathlib import Path

from importlib.util import module_from_spec, spec_from_file_location

_spec = spec_from_file_location('deadlines_packet_runtime', Path(__file__).with_name('sandbox_runtime.py'))
_runtime = module_from_spec(_spec)
_spec.loader.exec_module(_runtime)
run_packet_code = _runtime.run_packet_code


# Data is uploaded separately, never interpolated into executable code.
RENDER_CODE = """
import json
import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('packet_layout', '/tmp/deadlines_layout.py')
layout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)
data = json.loads(Path('/tmp/deadlines_input.json').read_text())
title = {'hearing_checklist': 'Hearing checklist', 'heat_log': 'Heat reading log'}[data['kind']]
pdf = layout._pdf(data['lines'], title)
if not 1 <= len(pdf) <= 5000000:
    raise ValueError('packet too large')
Path('/tmp/deadlines_packet.pdf').write_bytes(pdf)
"""


class E2BPacketRenderer:
    """Requires the nyc-pdf template and host-held E2B credentials.

    Construct only in trusted startup code; input is packet_lines output,
    after the host resolves owned facts. No identity is sent to the sandbox.
    """

    def __init__(self, *, log, sandbox_factory=None):
        self.log = log
        self.sandbox_factory = sandbox_factory

    def __call__(self, kind, lines):
        if kind not in {"hearing_checklist", "heat_log"}:
            raise ValueError("unsupported packet kind")
        if (not isinstance(lines, list) or not 1 <= len(lines) <= 220 or
            any(not isinstance(line, str) or len(line) > 500 for line in lines)):
            raise ValueError("bounded packet lines required")
        data = json.dumps({"kind": kind, "lines": lines}, ensure_ascii=True).encode()
        return run_packet_code(
            RENDER_CODE, log=self.log, sandbox_factory=self.sandbox_factory,
            input_files={"/tmp/deadlines_input.json": data,
                         "/tmp/deadlines_layout.py": Path(__file__).with_name("packets.py").read_bytes()},
            output_path="/tmp/deadlines_packet.pdf",
        )
