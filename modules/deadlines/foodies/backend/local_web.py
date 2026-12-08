"""Run the desktop app with live public evidence and local operator sessions."""

import argparse
import re
from ipaddress import ip_address

import uvicorn
from fastapi import Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

LOOPBACK_HOST = r"(?:localhost|127\.0\.0\.1|\[::1\])(?::[0-9]{1,5})?"
LOOPBACK_ORIGIN = rf"https?://{LOOPBACK_HOST}"


def protect_loopback(app):
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=LOOPBACK_ORIGIN,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
    )

    @app.middleware("http")
    async def require_loopback(request: Request, call_next):
        try:
            local_peer = (
                request.client is not None
                and ip_address(request.client.host).is_loopback
            )
        except ValueError:
            local_peer = False
        origin = request.headers.get("origin")
        host = request.headers.get("host", "")
        proxy = any(
            h in request.headers
            for h in ("forwarded", "x-forwarded-for", "x-forwarded-host")
        )
        if (
            not local_peer
            or proxy
            or not re.fullmatch(LOOPBACK_HOST, host, re.IGNORECASE)
            or (
                origin is not None
                and not re.fullmatch(LOOPBACK_ORIGIN, origin, re.IGNORECASE)
            )
        ):
            return JSONResponse(
                {"detail": "Local operator sessions require a loopback connection"},
                status_code=403,
            )
        return await call_next(request)


def main():
    from .main import create_app

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    options = parser.parse_args()
    uvicorn.run(
        create_app(local_public=True),
        host="127.0.0.1",
        port=options.port,
        proxy_headers=False,
        access_log=False,
    )


if __name__ == "__main__":
    main()
