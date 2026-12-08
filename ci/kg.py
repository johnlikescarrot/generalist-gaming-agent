"""Shared Kaggle REST helpers (works from GitHub Actions with KAGGLE_API_TOKEN)."""
import json, os, time, urllib.request, urllib.error

TOK = os.environ["KAGGLE_API_TOKEN"]
BASE = "https://www.kaggle.com"
HDR = {"Authorization": f"Bearer {TOK}", "User-Agent": "kaggle-api/1.7",
       "Accept": "application/json, */*"}


def _req(url, method="GET", data=None, headers=None, timeout=120, raw=False):
    h = dict(HDR)
    if headers:
        h.update(headers)
    body = None
    if data is not None:
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, headers=h, method=method, data=body)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
        return r.status, (b if raw else b)


def call(url, method="GET", data=None, headers=None, timeout=120, retries=6, sleep=3.0, quiet=False):
    """Return (status, bytes|None). Retries 429/5xx with backoff."""
    for attempt in range(retries):
        try:
            st, b = _req(url, method, data, headers, timeout)
            return st, b
        except urllib.error.HTTPError as e:
            code = e.code
            if code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                wait = sleep * (2 ** attempt) + 2
                if not quiet:
                    print(f"    [{code}] retry in {wait:.0f}s ({url[:90]})")
                time.sleep(wait)
                continue
            return code, e.read()
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(sleep * (2 ** attempt))
                continue
            return None, f"{type(e).__name__}: {e}".encode()
    return None, b"exhausted"


def jcall(url, **kw):
    st, b = call(url, **kw)
    try:
        return st, json.loads(b)
    except Exception:
        return st, None
