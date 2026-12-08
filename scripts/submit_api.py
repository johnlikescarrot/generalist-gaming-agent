#!/usr/bin/env python3
"""Submit a kernel version via the official kaggle Python client.

The CLI path (`kaggle competitions submit`) returns a bare
`400 Bad Request ... CreateCodeSubmission` for this competition. The generated
python client exposes the same call but can be driven with the full field set,
and its exceptions carry the server's message. That message is the whole point
of this script.

Usage: python scripts/submit_api.py <owner/slug> <version> [description]
"""
from __future__ import annotations

import json
import os
import sys
import time
import traceback

COMPETITION = "generalist-gaming-agent"


def main() -> int:
    ref = sys.argv[1] if len(sys.argv) > 1 else ""
    version = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    desc = sys.argv[3] if len(sys.argv) > 3 else "GGA variant"
    if not ref:
        print("usage: submit_api.py <owner/slug> <version> [desc]", file=sys.stderr)
        return 2

    # Intercept HTTP so the server's error body is visible: the CLI and the client
    # both raise a bare "400 Client Error" for CreateCodeSubmission, which hides
    # the actual reason (rule acceptance, kernel state, sample-output requirement).
    try:
        import httpx

        _hx = httpx.Client.send

        def _hx_log(self, request, **kw):  # noqa: ANN001
            r = _hx(self, request, **kw)
            if r.status_code >= 400:
                print(f"\n[httpx {r.status_code}] {request.method} {request.url}\n"
                      f"BODY: {r.text[:3000]}\n", flush=True)
            return r

        httpx.Client.send = _hx_log
        print("installed httpx logger", flush=True)
    except Exception as exc:  # noqa: BLE001
        print("no httpx logger:", exc, flush=True)

    try:
        import requests

        _orig = requests.Session.request

        def _logged(self, method, url, **kw):  # noqa: ANN001
            r = _orig(self, method, url, **kw)
            if r.status_code >= 400:
                print(f"\n[HTTP {r.status_code}] {method} {url}\nBODY: {r.text[:3000]}\n", flush=True)
            return r

        requests.Session.request = _logged
    except Exception as exc:  # noqa: BLE001
        print("could not install http logger:", exc, flush=True)

    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    print(f"authenticated; submitting {ref} v{version}", flush=True)

    owner, _, slug = ref.partition("/")
    errors = []

    # 1) the officially generated client method -- kwargs differ per client
    # version, so introspect and map instead of guessing.
    import inspect
    fn = getattr(api, "competition_submit_code")
    sig = inspect.signature(fn)
    print("competition_submit_code signature:", sig, flush=True)
    names = list(sig.parameters)
    mapping = {
        "file_name": "submission.parquet",
        "competition": COMPETITION,
        "kernel": ref,
        "kernel_ref": ref,
        "version_number": version,
        "kernel_version": version,
        "kernel_version_number": version,
        "submission_description": desc,
        "description": desc,
        "message": desc,
    }
    kwargs = {}
    for n in names:
        if n in mapping:
            kwargs[n] = mapping[n]
        elif "desc" in n:
            kwargs[n] = desc
        elif "version" in n:
            kwargs[n] = version
        elif "kernel" in n or "ref" in n:
            kwargs[n] = ref
        elif "comp" in n:
            kwargs[n] = COMPETITION
        elif "file" in n:
            kwargs[n] = "submission.parquet"
    print("calling with:", kwargs, flush=True)
    for attempt in range(4):
        try:
            r = fn(**kwargs)
            print("competition_submit_code OK:", r, flush=True)
            print(json.dumps(getattr(r, "to_dict", lambda: r)() if hasattr(r, "to_dict") else
                             getattr(r, "__dict__", {}), default=str, indent=1)[:2000], flush=True)
            return 0
        except Exception as exc:  # noqa: BLE001
            msg = str(exc)
            resp = getattr(exc, "response", None)
            if resp is not None:
                try:
                    msg = f"{msg}\nSERVER BODY: {resp.text[:3000]}"
                except Exception:  # noqa: BLE001
                    pass
            for attr in ("args", "__cause__", "__context__"):
                val = getattr(exc, attr, None)
                if val and attr == "args":
                    msg += f"\nargs={val!r}"[:1500]
            errors.append(msg)
            print(f"competition_submit_code failed ({attempt + 1}): {msg[:2500]}", flush=True)
            if "429" in msg:
                time.sleep(60)
                continue
            break

    # 2) the raw generated endpoints, to print a parseable body
    try:
        from kaggle.api.kaggle_api_extended import ApiClient  # type: ignore
    except Exception:  # noqa: BLE001
        ApiClient = None
    for name, kwargs in (
        ("competitions_submissions_submit", {"competition_name": COMPETITION,
                                             "kernel_ref": ref,
                                             "kernel_version_number": version,
                                             "file_name": "submission.parquet",
                                             "submission_description": desc}),
    ):
        fn = getattr(api, name, None)
        if not callable(fn):
            print(f"{name}: not exposed by this client version", flush=True)
            continue
        try:
            print(f"{name} ->", fn(**kwargs), flush=True)
            return 0
        except Exception as exc:  # noqa: BLE001
            print(f"{name} failed:", str(exc)[:2500], flush=True)
            traceback.print_exc()

    # 3) inspect what the server says about our own submissions and the comp
    try:
        subs = api.competition_submissions(COMPETITION)
        print("\nexisting submissions:", flush=True)
        for s in subs[:10]:
            print(" ", getattr(s, "ref", "?"), getattr(s, "date", "?"),
                  getattr(s, "status", "?"), getattr(s, "public_score", "?"),
                  getattr(s, "description", "?")[:60], flush=True)
    except Exception as exc:  # noqa: BLE001
        print("competition_submissions failed:", exc, flush=True)

    print("\nALL ERRORS:\n" + "\n---\n".join(errors), flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
