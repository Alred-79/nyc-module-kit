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
    def __init__(self, timeout=TIMEOUT_SECONDS, retry=True):
        self.timeout, self.retry = timeout, retry

    def get_json(self, url, params=None, headers=None):
        if params:
            url = url + "?" + urllib.parse.urlencode(params)
        return self._send(urllib.request.Request(url, headers=headers or {}))

    def post_json(self, url, body, headers=None):
        data = json.dumps(body).encode("utf-8")
        hdrs = {"Content-Type": "application/json", **(headers or {})}
        return self._send(urllib.request.Request(url, data=data, headers=hdrs, method="POST"))

    def _send(self, request, retry=None):
        retry = self.retry if retry is None else retry
        where = urllib.parse.urlsplit(request.full_url)
        endpoint = where.netloc + where.path  # never the query string: it could hold a token
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            body = err.read().decode("utf-8", "replace")
            if retry and err.code in RETRY_STATUSES:
                time.sleep(RETRY_DELAY_SECONDS)
                return self._send(request, retry=False)
            raise HttpError(err.code, f"{endpoint}: {summarize_error(body)}") from None
        except urllib.error.URLError as err:
            raise HttpError(0, f"{endpoint}: {err.reason}") from None
        except (OSError, ValueError) as err:  # timed out mid-reply, connection dropped, or not JSON
            raise HttpError(0, f"{endpoint}: {type(err).__name__}") from None


def summarize_error(body):
    """One line from a Google or Socrata error body: status, reason and the service named."""
    try:
        err = json.loads(body)
    except ValueError:
        return " ".join(body.split())[:200]
    if not isinstance(err, dict):
        return str(err)[:200]
    inner = err.get("error") if isinstance(err.get("error"), dict) else err
    parts = [str(inner.get(k)) for k in ("status", "message") if inner.get(k)]
    for d in inner.get("details") or []:
        if isinstance(d, dict) and d.get("reason"):
            meta = d.get("metadata") or {}
            parts.append(f"reason={d['reason']}")
            parts += [f"{k}={meta[k]}" for k in ("service", "consumer") if k in meta]
    return "; ".join(parts)[:400] or body[:200]
