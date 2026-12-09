#!/usr/bin/env python3
"""Print the Kaggle username for KAGGLE_API_TOKEN (used to name our notebook)."""
import os
import sys

def main() -> int:
    try:
        from kagglesdk.kaggle_http_client import KaggleHttpClient
        try:
            from kagglesdk.kernels.types.api_get_kernel_request import ApiGetKernelRequest as _Req
        except Exception:  # pragma: no cover - version drift
            _Req = None
        with KaggleHttpClient() as c:
            c._init_session()
            req = c._prepare_request("api.v1.DiagnosticsService", "Hello", ApiGetModelRequest())
            name = c._session.send(req).json().get("userName", "")
            if name:
                print(name.strip())
                return 0
    except Exception as exc:  # fall through to the REST probe
        print(f"# sdk probe failed: {exc!r}", file=sys.stderr)
    try:
        import requests
        r = requests.get("https://www.kaggle.com/api/v1/competitions/list?page=1",
                         headers={"Authorization": "Bearer " + os.environ["KAGGLE_API_TOKEN"]}, timeout=30)
        print(f"# rest probe {r.status_code}", file=sys.stderr)
    except Exception as exc:
        print(f"# rest probe failed: {exc!r}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
