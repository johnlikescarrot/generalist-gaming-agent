import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kgcfg as K
rep = {}
r = K.call("GET", "/kernels/list", params={"competition": K.COMP, "sortBy": "scoreDescending", "pageSize": 2})
rep["status"] = r.status_code
rep["n"] = len(r.json()) if r.status_code == 200 else 0
Path(K.ROOT / "reports").mkdir(exist_ok=True)
(K.ROOT / "reports" / "smoke.json").write_text(json.dumps(rep))
