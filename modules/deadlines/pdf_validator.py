"""Resource-bounded PDF syntax check; receives bytes on stdin, no output.

This is a parser resource limit, not a substitute for the E2B renderer.
Production hosts must provide POSIX resource limits (Linux deployment).
"""
import resource
import sys
from io import BytesIO


def main():
    resource.setrlimit(resource.RLIMIT_CPU, (3, 3))
    if sys.platform.startswith("linux"):
        resource.setrlimit(resource.RLIMIT_AS, (256 * 1024 * 1024,) * 2)
    from pypdf import PdfReader
    pdf = sys.stdin.buffer.read(5_000_001)
    if len(pdf) > 5_000_000:
        raise ValueError("PDF too large")
    reader = PdfReader(BytesIO(pdf), strict=True)
    if reader.is_encrypted or not 1 <= len(reader.pages) <= 20:
        raise ValueError("invalid packet page count or encryption")
    for page in reader.pages:
        contents = page.get_contents()
        if contents is not None and len(contents.get_data()) > 5_000_000:
            raise ValueError("page contents too large")


if __name__ == "__main__":
    main()
