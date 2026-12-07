import json
import unittest
from types import SimpleNamespace
from e2b_packets import E2BPacketRenderer, RENDER_CODE


class PacketSandbox:
    sandbox_id = 'test-only'

    def __init__(self, pdf=b'%PDF-1.4\nsynthetic\n%%EOF', size=None, fail_write=False):
        self.pdf, self.size, self.fail_write = pdf, size, fail_write
        self.files = self
        self.uploads = {}
        self.killed = False
        self.reads = 0

    def write(self, path, data):
        if self.fail_write:
            raise RuntimeError('upload failed')
        self.uploads[path] = data

    def run_code(self, code, timeout):
        self.code = code
        return SimpleNamespace(error=None)

    def get_info(self, path):
        return SimpleNamespace(size=len(self.pdf) if self.size is None else self.size)

    def read(self, path, format):
        self.reads += 1
        return self.pdf

    def kill(self):
        self.killed = True


class RendererTests(unittest.TestCase):
    def render(self, sandbox, lines=None):
        self.logs = []
        return E2BPacketRenderer(log=self.logs.append, sandbox_factory=lambda **_: sandbox)(
            'hearing_checklist', lines or ['synthetic hearing'])

    def test_data_is_uploaded_not_executed(self):
        sandbox = PacketSandbox()
        text = "'); __import__('os').system('false') #"
        result = self.render(sandbox, [text])
        self.assertEqual(sandbox.code, RENDER_CODE)
        self.assertNotIn(text, sandbox.code)
        self.assertEqual(json.loads(sandbox.uploads['/tmp/deadlines_input.json'])['lines'], [text])
        self.assertEqual(result['pdf'], sandbox.pdf)
        self.assertTrue(sandbox.killed)
        self.assertEqual(self.logs[0]['exit'], 'success')
        self.assertEqual(len(self.logs[0]['output_hashes']), 1)

    def test_oversize_output_not_downloaded(self):
        sandbox = PacketSandbox(size=5_000_001)
        with self.assertRaises(ValueError):
            self.render(sandbox)
        self.assertEqual(sandbox.reads, 0)
        self.assertTrue(sandbox.killed)

    def test_corrupt_or_truncated_output_rejected(self):
        for sandbox in [PacketSandbox(pdf=b'not PDF'), PacketSandbox(size=3)]:
            with self.subTest(sandbox=sandbox), self.assertRaises(ValueError):
                self.render(sandbox)
            self.assertTrue(sandbox.killed)
            self.assertEqual(self.logs[0]['exit'], 'failed')

    def test_upload_failure_cleans_up(self):
        sandbox = PacketSandbox(fail_write=True)
        with self.assertRaises(RuntimeError):
            self.render(sandbox)
        self.assertTrue(sandbox.killed)

    def test_unbounded_input_rejected_before_creation(self):
        calls = []
        renderer = E2BPacketRenderer(log=lambda _: None, sandbox_factory=lambda **kw: calls.append(kw))
        for lines in [[], ['x' * 501], ['x'] * 221, [None]]:
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                renderer('heat_log', lines)
        self.assertEqual(calls, [])

    def test_host_load_from_repo_root(self):
        import subprocess
        import sys
        from pathlib import Path
        root = Path(__file__).resolve().parents[2]
        script = "import importlib.util; s=importlib.util.spec_from_file_location('renderer', 'modules/deadlines/e2b_packets.py'); m=importlib.util.module_from_spec(s); s.loader.exec_module(m)"
        subprocess.run([sys.executable, '-c', script], cwd=root, check=True)

    def test_wrapped_lines_stay_on_page(self):
        import sys
        from unittest.mock import patch
        from packets import _pdf
        draws = []
        canvas = SimpleNamespace(setTitle=lambda *_: None, setFont=lambda *_: None,
                                 drawString=lambda x, y, text: draws.append(y),
                                 showPage=lambda: None, save=lambda: None)
        modules = {'reportlab': SimpleNamespace(), 'reportlab.lib': SimpleNamespace(),
                   'reportlab.lib.pagesizes': SimpleNamespace(letter=(612, 792)),
                   'reportlab.pdfgen': SimpleNamespace(),
                   'reportlab.pdfgen.canvas': SimpleNamespace(Canvas=lambda *a, **k: canvas)}
        with patch.dict(sys.modules, modules):
            _pdf(['short'] * 44 + ['long ' * 100], 'Test')
        self.assertTrue(all(y >= 54 for y in draws))

    def test_metadata_and_download_failures_clean_up(self):
        for method in ['get_info', 'read']:
            sandbox = PacketSandbox()
            def fail(*args, **kwargs):
                raise RuntimeError('file API failure')
            setattr(sandbox, method, fail)
            with self.subTest(method=method), self.assertRaises(RuntimeError):
                self.render(sandbox)
            self.assertTrue(sandbox.killed)
            self.assertEqual(len(self.logs), 1)
            self.assertEqual(self.logs[0]['exit'], 'failed')
