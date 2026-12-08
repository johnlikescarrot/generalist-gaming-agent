"""Convert fetched kernel source blobs (ipynb JSON or py) into readable form."""
import json, pathlib, re, sys

def extract(d: pathlib.Path):
    src = d / "source.py"
    if not src.exists():
        return None
    raw = src.read_text(errors="replace")
    try:
        nb = json.loads(raw)
    except Exception:
        nb = None
    cells = []
    if isinstance(nb, dict) and "cells" in nb:
        for i, c in enumerate(nb["cells"]):
            s = c.get("source")
            if isinstance(s, list):
                s = "".join(s)
            cells.append({"i": i, "type": c.get("cell_type", "code"), "src": s or ""})
        (d / "notebook.ipynb").write_text(json.dumps(nb)[:50_000_000])
    else:
        # python script split on kaggle markers
        parts = re.split(r"(?m)^#%%.*$|^# In\[[0-9]*\]:$", raw)
        cells = [{"i": i, "type": "code", "src": p} for i, p in enumerate(parts)]
    cdir = d / "cells"; cdir.mkdir(exist_ok=True)
    code_all, md_all = [], []
    for c in cells:
        name = f"{c['i']:03d}_{c['type']}.{'md' if c['type']=='markdown' else 'py'}"
        (cdir / name).write_text(c["src"])
        (md_all if c["type"] == "markdown" else code_all).append(f"\n# ===== cell {c['i']} =====\n" + c["src"])
    (d / "all_code.py").write_text("".join(code_all))
    (d / "all_markdown.md").write_text("".join(md_all))
    return len(cells), sum(len(c["src"]) for c in cells if c["type"] == "code")

for d in sorted(pathlib.Path("entries").glob("top_*")):
    r = extract(d)
    print(d.name, r)
