"""Static checks for notebook/gga_submission.ipynb before we spend a GPU slot.

* every code cell parses as Python (after neutralising %%writefile / ! magics)
* the serve cell exists and calls GGAInferenceServer().run()
* the required inputs are referenced (competition data, wheelhouse, both models, the cache kernel)
* ARENA patches are present and their anchors look sane
"""
import ast, json, pathlib, sys

NB = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "notebook/gga_submission.ipynb")
nb = json.loads(NB.read_text())
cells = [("".join(c["source"]) if isinstance(c["source"], list) else c["source"], c["cell_type"])
         for c in nb["cells"]]
errs = []

for i, (src, kind) in enumerate(cells):
    if kind != "code":
        continue
    body = []
    for ln in src.splitlines():
        body.append("pass  # magic" if (ln.startswith("%%") or ln.startswith("!")) else ln)
    try:
        ast.parse("\n".join(body))
    except SyntaxError as e:
        errs.append(f"cell {i}: SyntaxError {e.msg} (line {e.lineno})")

allcode = "\n".join(s for s, k in cells if k == "code")
checks = {
    "serve cell": "GGAInferenceServer().run()" in allcode,
    "agent.py written": "/kaggle/working/agent.py" in allcode,
    "competition data": "gga/protocol.py" in allcode,
    "wheelhouse": "pennyroyal" in allcode,
    "flash model": "flash-next-w4a16" in allcode,
    "draft model": "flash-next-drafter" in allcode,
    "sglang cache": "sglang" in allcode.lower(),
    "turn-live bailout patch": "turn_live_frames" in allcode and "TURN_LIVE_EPS" in allcode,
    "bounded turn replay patch": "TURN_REPLAY_MAX" in allcode,
}
for k, ok in checks.items():
    if not ok:
        errs.append(f"missing: {k}")

print(f"cells={len(cells)} code={sum(1 for _, k in cells if k == 'code')} bytes={NB.stat().st_size}")
for k, ok in checks.items():
    print(f"  [{'ok' if ok else 'MISSING'}] {k}")
if errs:
    print("FAILED:")
    for e in errs:
        print("  -", e)
    sys.exit(1)
print("VERIFIED")
