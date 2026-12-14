"""Local development score readers for the 4 public sample games and extra generalization games.

Strictly for local offline evaluation via dev_tools.eval_local / dev_tools.local_gateway.
Never imported by submission/agent.py and never modifies files in gga/ or assets/.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from gga.spec import ASSETS
from gga.state import Hook, Reader, reader_js

EXTRA_GAMES_DIR = Path(__file__).resolve().parent / "extra_games"
BENCHMARK_18_DIR = Path(__file__).resolve().parent.parent / "benchmark_18_games"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_sample_readers() -> dict[str, Reader]:
    """Build local-only ground-truth / proxy readers for the 4 official sample games."""
    readers: dict[str, Reader] = {}

    # 1. Off Line (Racing) — exact internal score = Math.floor(score / 10)
    offline_rel = "Racing/off-line/web_build/src/js/script.js"
    offline_path = ASSETS / offline_rel
    if offline_path.is_file():
        readers["off_line"] = Reader(
            game="off_line",
            hooks=(
                Hook(
                    path=offline_rel,
                    sha256=_sha256(offline_path),
                    append=reader_js(
                        "if (typeof g === 'undefined' || !g) return {state:'loading', value:0};"
                        "const val = Math.floor((Number(score) || 0) / 10);"
                        "if (typeof play !== 'undefined' && g.state === play) return {state:'playing', value:val};"
                        "if (typeof end !== 'undefined' && g.state === end) return {state:'terminal', value:val};"
                        "return {state:'menu', value:0};"
                    ),
                ),
            ),
            aggregation="max",
            note="Local dev reader for off_line (exact score = floor(score/10)).",
        )

    # 2. Asteroid Capitalist (Action) — exact internal dollars x.score
    ac_rel = "Action/asteroid-capitalist/web_build/dist/app.js"
    ac_path = ASSETS / ac_rel
    if ac_path.is_file():
        readers["asteroid_capitalist"] = Reader(
            game="asteroid_capitalist",
            hooks=(
                Hook(
                    path=ac_rel,
                    sha256=_sha256(ac_path),
                    replace=(
                        (
                            "var x={score:0};",
                            "var x=globalThis.__devAC={score:0,playing:false};",
                        ),
                        (
                            "__constructor:function(){x.score=0,",
                            "__constructor:function(){x.score=0,x.playing=true,",
                        ),
                        (
                            "e.lives<=0&&t.emitGlobal(N.GAME.ENDED)",
                            "(e.lives<=0&&(x.playing=false,t.emitGlobal(N.GAME.ENDED)))",
                        ),
                    ),
                    append=reader_js(
                        "const d = globalThis.__devAC;"
                        "if (!d) return {state:'loading', value:0};"
                        "const val = Number(d.score) || 0;"
                        "return {state: d.playing ? 'playing' : 'menu', value: val};"
                    ),
                ),
            ),
            aggregation="max",
            note="Local dev reader for asteroid_capitalist (exact dollars x.score).",
        )

    # 3. Blarglike (Adventure) — exact floor * nutrients (and global.gmlplayer_score)
    blarg_rel = "Adventure/blarglike/web_build/html5game/Blarglike.js"
    blarg_path = ASSETS / blarg_rel
    if blarg_path.is_file():
        readers["blarglike"] = Reader(
            game="blarglike",
            hooks=(
                Hook(
                    path=blarg_rel,
                    sha256=_sha256(blarg_path),
                    replace=(
                        (
                            "global.gmlplayer_score=0;global.gmlmap_width=30;",
                            "globalThis.__devBlarg=global;global.gmlplayer_score=0;global.gmlmap_width=30;",
                        ),
                    ),
                    append=reader_js(
                        "const g = globalThis.__devBlarg;"
                        "if (!g) return {state:'loading', value:0};"
                        "const fl = Number(g.gmlplayer_floor) || 1;"
                        "const nu = Number(g.gmlplayer_nutrients) || 1;"
                        "const sc = Math.max(Number(g.gmlplayer_score) || 0, fl * nu);"
                        "const hp = Number(g.gmlplayer_health);"
                        "const moves = Number(g.gmlplayer_moves) || 0;"
                        "if (Number.isFinite(hp) && hp <= 0) return {state:'terminal', value:sc};"
                        "const active = moves > 0 || fl > 1 || nu > 1 || sc > 1;"
                        "return {state: active ? 'playing' : 'menu', value: active ? sc : 0};"
                    ),
                ),
            ),
            aggregation="max",
            note="Local dev reader for blarglike (floor * nutrients).",
        )

    # 4. Cavebots (Strategy, Go/Ebitengine WASM) — local proxy survival clock.
    # Detects transition off the dark title/menu screen into the active battle canvas
    # (and resets battle timer when defeat/OK dialog or menu returns).
    cb_rel = "Strategy/cavebots/web_build/index.html"
    cb_path = ASSETS / cb_rel
    if cb_path.is_file():
        cb_hook_script = """
<script>
(() => {
  // Ensure WebGL drawing buffer stays readable for our local-only proxy canvas sampler.
  const origGetContext = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function(type, attrs) {
    if (typeof type === 'string' && type.toLowerCase().includes('webgl')) {
      attrs = Object.assign({}, attrs || {}, {preserveDrawingBuffer: true});
    }
    return origGetContext.call(this, type, attrs);
  };

  let inBattle = false;
  let battleStartMs = null;
  let menuSignature = null;
  let bestSec = 0;
  let lastSampleMs = -1000;
  let lastState = {state: 'loading', value: 0};
  let sampleCanvas = null;
  let sampleCtx = null;

  function sampleGameCanvas() {
    const c = document.querySelector('canvas');
    if (!c || c.width < 64 || c.height < 64) return null;
    if (!sampleCanvas) {
      sampleCanvas = document.createElement('canvas');
      sampleCanvas.width = 32;
      sampleCanvas.height = 18;
      sampleCtx = sampleCanvas.getContext('2d', {willReadFrequently: true});
    }
    try {
      sampleCtx.drawImage(c, 0, 0, 32, 18);
      const data = sampleCtx.getImageData(0, 0, 32, 18).data;
      let bright = 0;
      const vec = new Uint8Array(32 * 18);
      for (let i = 0, p = 0; i < data.length; i += 4, p++) {
        const y = (data[i] * 3 + data[i+1] * 6 + data[i+2]) / 10;
        vec[p] = y;
        if (y > 25) bright++;
      }
      return {vec, brightFrac: bright / vec.length};
    } catch (e) {
      return null;
    }
  }

  function l1Diff(a, b) {
    let s = 0;
    for (let i = 0; i < a.length; i++) s += Math.abs(a[i] - b[i]);
    return s / a.length;
  }

  globalThis.__ggaGroundTruthRead = () => {
    const now = performance.now();
    if (now - lastSampleMs < 400) return lastState;
    lastSampleMs = now;
    const s = sampleGameCanvas();
    if (!s || s.brightFrac < 0.02) {
      lastState = {state: 'loading', value: 0};
      return lastState;
    }
    if (!menuSignature) {
      menuSignature = s.vec;
      lastState = {state: 'menu', value: 0, best_value: bestSec, best_aggregation: 'max'};
      return lastState;
    }
    const diffFromMenu = l1Diff(s.vec, menuSignature);
    if (!inBattle && diffFromMenu > 16.0) {
      inBattle = true;
      battleStartMs = now;
    } else if (inBattle && diffFromMenu < 9.0) {
      inBattle = false;
      battleStartMs = null;
    }
    if (!inBattle) {
      lastState = {state: 'menu', value: 0, best_value: bestSec, best_aggregation: 'max'};
      return lastState;
    }
    const sec = Math.max(0, Math.floor((now - battleStartMs) / 1000));
    if (sec > bestSec) bestSec = sec;
    lastState = {state: 'playing', value: sec, best_value: bestSec, best_aggregation: 'max'};
    return lastState;
  };
})();
</script>
"""
        readers["cavebots"] = Reader(
            game="cavebots",
            hooks=(
                Hook(
                    path=cb_rel,
                    sha256=_sha256(cb_path),
                    replace=(("<script src=\"wasm_exec.js\"></script>", cb_hook_script + "\n<script src=\"wasm_exec.js\"></script>"),),
                ),
            ),
            aggregation="max",
            note="Local proxy reader for cavebots (battle survival seconds after leaving menu).",
        )

    return readers


def build_native_readers(base_dir: Path, specs: dict, label: str = "local") -> dict[str, Reader]:
    """Games exposing globalThis.__ggaGroundTruthRead natively under base_dir."""
    readers: dict[str, Reader] = {}
    for game_id, spec in specs.items():
        entry_path = base_dir / spec.entry
        if entry_path.is_file():
            readers[game_id] = Reader(
                game=game_id,
                hooks=(),
                pins=((spec.entry, _sha256(entry_path)),),
                aggregation=(spec.scoring or {}).get("direction", "max") == "minimize" and "min" or "max",
                note=f"Native reader for {label} game {game_id}.",
            )
    return readers


def build_extra_readers(extra_specs: dict) -> dict[str, Reader]:
    """Extra generalization games expose globalThis.__ggaGroundTruthRead natively."""
    return build_native_readers(EXTRA_GAMES_DIR, extra_specs, label="local generalization")


def build_benchmark18_readers(bench_specs: dict) -> dict[str, Reader]:
    """18 pixel-art benchmark games expose globalThis.__ggaGroundTruthRead natively."""
    return build_native_readers(BENCHMARK_18_DIR, bench_specs, label="benchmark18")

