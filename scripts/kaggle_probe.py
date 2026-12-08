"""Discovery probe: figure out what the Kaggle API exposes for this competition.

Prints (and writes to out/probe.json) everything we need to design the
collection pipeline: competition files, my submissions/limits, and the field
set returned for competition kernels sorted by score.
"""
import json
import os
import sys
import traceback
from pathlib import Path

OUT = Path("out")
OUT.mkdir(exist_ok=True)

COMP = "generalist-gaming-agent"
result = {}


def record(key, fn):
    try:
        val = fn()
        result[key] = val
        print(f"[ok] {key}: {str(val)[:1500]}")
    except Exception as exc:  # noqa: BLE001
        result[key] = {"error": f"{type(exc).__name__}: {exc}"}
        print(f"[err] {key}: {type(exc).__name__}: {exc}")
        traceback.print_exc()


from kaggle.api.kaggle_api_extended import KaggleApi  # noqa: E402

api = KaggleApi()
api.authenticate()
print("authenticated, token env present:", bool(os.environ.get("KAGGLE_API_TOKEN")))
print("username:", getattr(api, "config_values", {}).get("username"))


def comp_files():
    files = api.competition_list_files(COMP)
    out = [{"name": f.name, "size": getattr(f, "totalBytes", None)} for f in files]
    return out[:40] + [f"... total {len(out)} files"]


def comp_limits():
    return str(api.competition_get_submission_limits(COMP))


def comp_subs():
    subs = api.competition_submissions(COMP)
    out = []
    for s in subs[:20]:
        out.append(
            {
                "ref": getattr(s, "ref", None),
                "fileName": getattr(s, "file_name", None),
                "date": str(getattr(s, "date", None)),
                "score": str(getattr(s, "public_score", getattr(s, "score", None))),
                "status": str(getattr(s, "status", None)),
                "description": str(getattr(s, "description", None))[:120],
            }
        )
    return out


def leaderboard():
    return str(api.competition_leaderboard_view(COMP))[:2000]


def kernel_list_scored():
    resp = api.kernels_list_with_response(
        competition=COMP, sort_by="scoreDescending", page_size=100, page=1
    )
    kerns = resp.kernels or []
    print("next page token:", getattr(resp, "next_page_token", None))
    rows = []
    for k in kerns[:100]:
        row = {}
        for attr in dir(k):
            if attr.startswith("_"):
                continue
            try:
                v = getattr(k, attr)
            except Exception:
                continue
            if callable(v):
                continue
            if isinstance(v, (str, int, float, bool, type(None), list, dict)):
                row[attr] = v if isinstance(v, (str, int, float, bool, type(None))) else str(v)[:300]
        rows.append(row)
    return rows


def kernel_list_all_fields():
    """Try the raw REST search endpoint which may include score/vote columns."""
    import requests

    tok = os.environ.get("KAGGLE_API_TOKEN", "")
    headers = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
    body = {
        "competition": COMP,
        "sortBy": "SCORE_DESCENDING",
        "pageSize": 20,
        "group": "EVERYONE",
    }
    r = requests.post(
        "https://www.kaggle.com/api/i/kernels.KernelsService/ListKernels",
        headers=headers,
        json=body,
        timeout=60,
    )
    return {"status": r.status_code, "body": r.text[:4000]}


record("competition_files", comp_files)
record("submission_limits", comp_limits)
record("my_submissions", comp_subs)
record("leaderboard_head", leaderboard)
record("kernels_score_desc", kernel_list_scored)
record("raw_listkernels", kernel_list_all_fields)

(OUT / "probe.json").write_text(json.dumps(result, indent=2, default=str))
print("\nwrote out/probe.json")
