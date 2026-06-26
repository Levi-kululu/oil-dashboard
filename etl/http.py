from __future__ import annotations

import json
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


@dataclass
class HttpResult:
    ok: bool
    status_code: int | None
    url: str
    text: str
    error: str | None = None

    def json(self) -> dict:
        return json.loads(self.text)


def add_query(url: str, params: dict[str, str | int | float | None]) -> str:
    clean = {k: v for k, v in params.items() if v is not None and v != ""}
    if not clean:
        return url
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}{urlencode(clean)}"


def fetch_text(url: str, *, timeout: int = 20, headers: dict[str, str] | None = None) -> HttpResult:
    request_headers = {"User-Agent": "oil-dashboard-etl/0.1"}
    if headers:
        request_headers.update(headers)
    request = Request(url, headers=request_headers)
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read()
            text = raw.decode("utf-8", errors="replace")
            return HttpResult(True, getattr(response, "status", None), url, text)
    except HTTPError as exc:
        text = exc.read().decode("utf-8", errors="replace")
        return HttpResult(False, exc.code, url, text, error=f"HTTP {exc.code}")
    except (URLError, TimeoutError, OSError) as exc:
        return HttpResult(False, None, url, "", error=str(exc))
