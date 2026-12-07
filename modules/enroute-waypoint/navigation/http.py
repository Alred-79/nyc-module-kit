"""Minimal JSON over HTTPS with the standard library. Tests pass a fake with the same two methods."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT_SECONDS = 20
RETRY_STATUSES = (429, 500, 502, 503, 504)
RETRY_DELAY_SECONDS = 1.0


class HttpError(RuntimeError):
    def __init__(self, status, message):
        super().__init__(f"HTTP {status}: {message}")
        self.status = status


class Http:
    def get_json(self, url, params=None, headers=None):
        if params:
            url = url + "?" + urllib.parse.urlencode(params)
        return self._send(urllib.request.Request(url, headers=headers or {}))

    def post_json(self, url, body, headers=None):
        data = json.dumps(body).encode("utf-8")
        hdrs = {"Content-Type": "application/json", **(headers or {})}
        return self._send(urllib.request.Request(url, data=data, headers=hdrs, method="POST"))

    def _send(self, request, retry=True):
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", "replace")[:300]
            if retry and err.code in RETRY_STATUSES:
                time.sleep(RETRY_DELAY_SECONDS)
                return self._send(request, retry=False)
            raise HttpError(err.code, detail) from None
        except urllib.error.URLError as err:
            raise HttpError(0, str(err.reason)) from None
