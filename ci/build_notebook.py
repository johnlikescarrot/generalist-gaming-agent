"""Build our submission notebook (ipynb) from a base entry + optional patch cells.

Usage: python3 ci/build_notebook.py --base entries/top_01__ozertuu__gga-agent-0-429/notebook.ipynb \
                                    --out notebook/gga_submission.ipynb [--patch patches/xxx.py]
"""
import argparse, json, pathlib, re, sys

CREDIT = """# GGA Arena submission notebook

Assembled by the arena/GGA automation pipeline. It stands on the shoulders of the best public entries:

* **ozertuu / GGA Agent 0.429+** (base, public LB 0.429) — Turn Mode v2 + controller trial/lead + fast SGLang cache
* **kindasomethin / GGA 0.415 Turn Mode v2** — stateful 64k thinking coach + fast 1-image actor + 5 Hz controller
* **areebbb / GGA 0.387 When Should an Agent Ignore Its Coach**, **flexonafft / Qwen You Have 10 Minutes**,
  **dosjannazirbayev / notebook47bfca4f36 (0.401)**, **goodpjw2008**, **dennis6886**, **kozykappa**,
  **lightningv08**, **nihilisticneuralnet**, **dfranzen** (Qwen3.8-Flash-Next serving stack),
  **huikang** (sample-game solvers), **alexchilton**, **b05204047elias**.

Everything above the base stack is marked with `ARENA` comments so the diffs stay auditable.
"""


def strip(nb):
    for c in nb.get("cells", []):
        if c.get("cell_type") == "code":
            c["outputs"] = []
            c["execution_count"] = None
        c["metadata"] = {}
    nb["metadata"] = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                      "language_info": {"name": "python", "version": "3.13.16"}}
    return nb


def cell(src, kind="code"):
    return {"cell_type": kind, "metadata": {}, "source": src,
            **({"outputs": [], "execution_count": None} if kind == "code" else {})}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--out", default="notebook/gga_submission.ipynb")
    ap.add_argument("--patch", action="append", default=[])
    ap.add_argument("--patch-after-cell", type=int, default=None)
    a = ap.parse_args()

    nb = json.loads(pathlib.Path(a.base).read_text())
    nb = strip(nb)
    nb["cells"].insert(0, cell(CREDIT, "markdown"))

    for p in a.patch:
        src = pathlib.Path(p).read_text()
        tag = pathlib.Path(p).stem
        if a.patch_after_cell is not None:
            nb["cells"].insert(a.patch_after_cell + 1, cell(f"# ARENA patch: {tag}\n" + src))
        else:
            # insert before the final serve cell so imports/defs land before the server starts
            idx = len(nb["cells"])
            for i, c in enumerate(nb["cells"]):
                if "GGAInferenceServer" in "".join(c.get("source") or ""):
                    idx = i
                    break
            nb["cells"].insert(idx, cell(f"# ARENA patch: {tag}\n" + src))

    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(nb, indent=1))
    print(f"wrote {out} cells={len(nb['cells'])} bytes={out.stat().st_size}")


if __name__ == "__main__":
    main()
