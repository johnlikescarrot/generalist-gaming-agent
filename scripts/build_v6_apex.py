#!/usr/bin/env python3
"""Build submissions/v6-apex/ from the verified 0.429 baseline.

Synthesizes the verified, complementary improvements across all top-10 public
GGA entries and fixes known bugs found in their traces:

  From #1 (ozertuu, 0.429):
    - Parallel precaching, shape warmup, SM120 SGLang + MTP drafter,
      commit-aware controller watchdog, and 4 sample-game solvers.

  From #4 (lopure) + #6 (dosjannazirbayev, V34) + #7 (ozertuu cache builder):
    - Warm RadixAttention prefix cache with SYSTEM_ACT at startup
    - Prefix-cache-preserving coach fallback (no user-turn mutation; keeps
      reasoning prefix intact) + adaptive thinking budget (COACH_THINK_FAST)
    - Fast _COORD_CACHE + inertia/acceleration correlation for s.me()
    - Hue-safe s.color(name), s.vel(b), unified s.lead(), s.steer(), s.dodge(),
      s.rot_steer(), s.box(), s.row_x(), s.grid(), s.bfs(), FFT s.template()
    - Selective visual ctl_debug_overlay on coach NOW frame when controller errs
    - Blob.__getitem__ extended to 0..6 (fixes IndexError on b[4..6])
    - Native drag(x, y, x2, y2) + scroll(dy=0) guard + smooth sequence drags
    - on_reload() preserving LEARNED notes/reflections across mid-episode reloads
    - plan_stale_scene trigger so BIG_CHANGE mid-coach-call immediately replans

  From #9 (flexonafft, V43) + #4 (lopure) + #6 (V34) + #10 (zhitaozou) + v5-guards:
    - V43 turn-live bailout + calm-world check + keyboard turn support +
      faster turn settling (0.6s / 1.5s / 2.5s) + TURN_REPLAY_MAX = 6
    - Resilient markdown/case-insensitive field & bare-fenced CODE rescue
    - Anti-hijack StartStepAgent menu cap (OURS_START_CAP)
    - Guarded stall coach-ACT recovery + dual-frame stall context +
      14-step stuck ladder skipping known screen no-ops
    - Auto-resume controller after brief flash/explosion scene changes
    - Failure REFLECT memory + period-2/3 cycle detection + numeric 45s
      score-stagnation warning + 60s peak-score endgame urgency

Usage:  python scripts/build_v6_apex.py [--check]
"""
from __future__ import annotations

import argparse
import ast
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = ROOT / "submissions" / "baseline-v1" / "gga-agent-0-429.ipynb"
OUT_DIR = ROOT / "submissions" / "v6-apex"
OUT = OUT_DIR / "gga-agent-v6-apex.ipynb"

PROVENANCE = """# GGA Agent v6 Apex — Full Top-10 Synthesis & Bugfix Build

Built reproducibly by `scripts/build_v6_apex.py` on top of `ozertuu/gga-agent-0-429`
(0.429, rank #1 public Code entry), integrating the strongest verified mechanisms
from all 10 top-scoring public entries and fixing trace-proven runtime bugs:

1. **Prefix-Cache & Latency (`lopure` + `dosjannazirbayev` + `ozertuu`)**:
   - Warms RadixAttention cache with `SYSTEM_ACT` during startup.
   - Preserves SGLang KV prefix cache on coach length fallbacks (`V6_COACH_CACHE_FB`)
     without mutating the user turn or breaking the reasoning prefix.
   - Uses adaptive thinking budget (`COACH_THINK_FAST = 1300` on routine turns/healthy
     controller checks when headroom permits, `COACH_THINK = 2000` on deep calls).
2. **Rich 5 Hz Controller (`lopure` + `V34` + `zhitaozou` + bugfixes)**:
   - Inertia/acceleration `s.me()` correlation + `_COORD_CACHE` + FFT `s.template()`.
   - Hue-safe `s.color(name)`, `s.vel(b)`, unified `s.lead()`, `s.steer()`,
     `s.dodge()`, `s.rot_steer()`, `s.box()`, `s.row_x()`, `s.grid()`, `s.bfs()`.
   - Fixes `Blob.__getitem__` `IndexError` on indices `4..6` (`n`, `rgb`, `static`).
   - Selective `ctl_debug_overlay` on coach NOW frame when controller errs/misses.
   - Auto-resumes a working controller after brief flash/explosion false scene changes.
3. **Turn Mode V3 + V43 Live Bailout (`flexonafft` + `lopure` + `V34`)**:
   - Releases `MODE: turns` back to the 0.25 s actor after 3 live frames (`turn-abort`)
     and caps instant ACT replays at `TURN_REPLAY_MAX = 6` per session.
   - Faster turn settle (`0.6s` / `1.5s` / `2.5s`) and calm-verified discrete-tap support.
4. **Universal Unseen-Game Reliability (`zhitaozou` + `areebbb` + `v5-guards`)**:
   - Anti-hijack `StartStepAgent` cap, `on_reload()` preserving `LEARNED` notes,
     `plan_stale_scene` immediate replan, guarded stall `coach-act`, dual-frame stall
     actor input, 14-step stuck ladder, period-2/3 cycle detection, `REFLECT` memory,
     45 s numeric score-stagnation warning, and 60 s peak-score endgame urgency.
"""

# ------------------------------------------------------------------ Cell 10 patches
CELL10_PATCHES = [
    (
        "c10_adaptive_constants",
        "COACH_THINK = 2000   # tokens of coach reasoning per call (0: thinking off)\n",
        "COACH_THINK = 2000        # tokens of coach reasoning on deep calls (0: thinking off)\n"
        "COACH_THINK_FAST = 1300   # tokens of coach reasoning on routine turns & healthy controller checks\n"
        "V6_COACH_CACHE_FB = True  # preserve SGLang KV prefix cache on fallback\n"
        "V6_ADAPTIVE_THINK = True  # use COACH_THINK_FAST when headroom permits\n",
        1,
    ),
    (
        "c10_convo_init",
        "    def __init__(self):\n"
        "        self.messages, self.turns, self.trims, self.tokens = [], 0, 0, 0\n",
        "    def __init__(self):\n"
        "        self.messages, self.turns, self.trims, self.tokens = [], 0, 0, 0\n"
        "        self.budget_headroom = True\n",
        1,
    ),
    (
        "c10_generate_sig",
        "    def generate(self, system, images, text, prefill, max_new, mode, budget=None, convo=None):\n"
        "        if mode == 'plan' and convo is not None:\n"
        "            return self._converse(convo, system, images, text, prefill, max_new)\n",
        "    def generate(self, system, images, text, prefill, max_new, mode, budget=None, convo=None):\n"
        "        if mode == 'plan' and convo is not None:\n"
        "            return self._converse(convo, system, images, text, prefill, max_new, think_budget=budget)\n",
        1,
    ),
    (
        "c10_think_plan_call",
        "        if mode == 'plan' and COACH_THINK > 0:\n"
        "            return self._think_plan(body, prefill, max_new)\n",
        "        if mode == 'plan' and COACH_THINK > 0:\n"
        "            return self._think_plan(body, prefill, max_new, think_budget=budget)\n",
        1,
    ),
    (
        "c10_think_plan_impl",
        "    def _think_plan(self, body, prefill, max_new):\n"
        "        t0 = time.time()\n"
        "        tb = dict(body, temperature=0.6, top_p=0.95, top_k=20, max_tokens=COACH_THINK + int(max_new),\n"
        "                  chat_template_kwargs={'enable_thinking': True})\n"
        "        ch = self._post(tb, 150)\n"
        "        msg = ch.get('message') or {}\n"
        "        out = re.sub(r'(?s)<think>.*?</think>', '', (msg.get('content') or '')).strip()\n"
        "        thought = (msg.get('reasoning_content') or '').strip()\n"
        "        COACH_STATS['calls'] += 1\n"
        "        COACH_STATS['think_chars'] += len(thought)\n"
        "        if not out or ch.get('finish_reason') == 'length' or 'SCREEN' not in out.upper():\n"
        "            COACH_STATS['fallbacks'] += 1\n"
        "            fb = json.loads(json.dumps(body))\n"
        "            last = fb['messages'][1]['content'][-1]\n"
        "            last['text'] = (last['text'] + '\\n\\nYOUR ANALYSIS SO FAR (unfinished):\\n' + thought[-3000:]\n"
        "                            + '\\n\\nNow reply in exactly the required format.')\n"
        "            out = ((self._post(fb, 60).get('message') or {}).get('content') or '').strip()\n",
        "    def _think_plan(self, body, prefill, max_new, think_budget=None):\n"
        "        t0 = time.time()\n"
        "        tb_tok = int(think_budget) if (V6_ADAPTIVE_THINK and think_budget is not None) else int(COACH_THINK)\n"
        "        tb = dict(body, temperature=0.6, top_p=0.95, top_k=20, max_tokens=tb_tok + int(max_new),\n"
        "                  chat_template_kwargs={'enable_thinking': True})\n"
        "        ch = self._post(tb, 150)\n"
        "        msg = ch.get('message') or {}\n"
        "        out = re.sub(r'(?s)<think>.*?</think>', '', (msg.get('content') or '')).strip()\n"
        "        thought = (msg.get('reasoning_content') or '').strip()\n"
        "        COACH_STATS['calls'] += 1\n"
        "        COACH_STATS['think_chars'] += len(thought)\n"
        "        if not out or ch.get('finish_reason') == 'length' or 'SCREEN' not in out.upper():\n"
        "            COACH_STATS['fallbacks'] += 1\n"
        "            fb = json.loads(json.dumps(body))\n"
        "            if V6_COACH_CACHE_FB and thought:\n"
        "                partial = {'role': 'assistant', 'content': out or '(thinking truncated)'}\n"
        "                partial['reasoning_content'] = thought[:3500]\n"
        "                follow = {'role': 'user', 'content': 'Stop thinking and output ONLY the final formatted fields now '\n"
        "                          '(SCREEN, SCORE, LEARNED, REFLECT, PLAN, MODE, ACT, CODE).'}\n"
        "                fb['messages'] = fb['messages'] + [partial, follow]\n"
        "                fb['chat_template_kwargs'] = {'enable_thinking': False}\n"
        "                try:\n"
        "                    out = ((self._post(fb, 60).get('message') or {}).get('content') or '').strip()\n"
        "                except Exception:\n"
        "                    fb = json.loads(json.dumps(body))\n"
        "                    last = fb['messages'][1]['content'][-1]\n"
        "                    last['text'] = (last['text'] + '\\n\\nYOUR ANALYSIS SO FAR (unfinished):\\n' + thought[-3000:]\n"
        "                                    + '\\n\\nNow reply in exactly the required format.')\n"
        "                    out = ((self._post(fb, 60).get('message') or {}).get('content') or '').strip()\n"
        "            else:\n"
        "                last = fb['messages'][1]['content'][-1]\n"
        "                last['text'] = (last['text'] + '\\n\\nYOUR ANALYSIS SO FAR (unfinished):\\n' + thought[-3000:]\n"
        "                                + '\\n\\nNow reply in exactly the required format.')\n"
        "                out = ((self._post(fb, 60).get('message') or {}).get('content') or '').strip()\n",
        1,
    ),
    (
        "c10_converse_impl",
        "    def _converse(self, convo, system, images, text, prefill, max_new):\n"
        "        \"\"\"A coach call inside the game's conversation (STATEFUL); the turn and reply are appended to it.\"\"\"\n"
        "        t0 = time.time()\n"
        "        user = {'role': 'user', 'content': [{'type': 'image_url', 'image_url': {'url': self._data_url(im)}}\n"
        "                                            for im in images] + [{'type': 'text', 'text': text}]}\n"
        "        body = {'model': self.model, 'messages': [{'role': 'system', 'content': system}] + convo.messages + [user],\n"
        "                'temperature': 0.6, 'top_p': 0.95, 'top_k': 20, 'max_tokens': COACH_THINK + int(max_new),\n"
        "                'skip_special_tokens': True,\n"
        "                'chat_template_kwargs': {'enable_thinking': True, 'preserve_thinking': True}}\n"
        "        global CONVO_THINK_IN_CONTENT\n"
        "        try:\n"
        "            ch, usage = self._post_full(body, 150)\n"
        "        except urllib.error.HTTPError as e:\n"
        "            COACH_STATS['errors'] += 1\n"
        "            if e.code in (400, 422) and not CONVO_THINK_IN_CONTENT and any('reasoning_content' in m for m in convo.messages):\n"
        "                # the server refused the separate reasoning field: carry the reasoning inside the content\n"
        "                CONVO_THINK_IN_CONTENT = True\n"
        "                COACH_STATS['think_in_content'] = 1\n"
        "                for m in convo.messages:\n"
        "                    r = m.pop('reasoning_content', None)\n"
        "                    if r:\n"
        "                        m['content'] = '<think>\\n' + r + '\\n</think>\\n\\n' + m['content']\n"
        "                body['messages'] = [{'role': 'system', 'content': system}] + convo.messages + [user]\n"
        "                ch, usage = self._post_full(body, 150)\n"
        "            else:\n"
        "                convo.tokens = 10 ** 9  # a too-long conversation must not fail every call: trim before the next\n"
        "                raise\n"
        "        except Exception:\n"
        "            COACH_STATS['errors'] += 1\n"
        "            convo.tokens = 10 ** 9\n"
        "            raise\n"
        "        msg = ch.get('message') or {}\n"
        "        out = re.sub(r'(?s)<think>.*?</think>', '', (msg.get('content') or '')).strip()\n"
        "        thought = (msg.get('reasoning_content') or '').strip()\n"
        "        COACH_STATS['calls'] += 1\n"
        "        COACH_STATS['think_chars'] += len(thought)\n"
        "        COACH_STATS['prompt_tokens'] += int(usage.get('prompt_tokens') or 0)\n"
        "        COACH_STATS['cached_tokens'] += int((usage.get('prompt_tokens_details') or {}).get('cached_tokens') or 0)\n"
        "        size = int(usage.get('prompt_tokens') or 0) + int(usage.get('completion_tokens') or 0)\n"
        "        if not out or ch.get('finish_reason') == 'length' or 'SCREEN' not in out.upper():\n"
        "            COACH_STATS['fallbacks'] += 1\n"
        "            fb = json.loads(json.dumps(body))\n"
        "            fb.update(temperature=0.0, top_p=1.0, top_k=1, max_tokens=int(max_new),\n"
        "                      chat_template_kwargs={'enable_thinking': False, 'preserve_thinking': True})\n"
        "            last = fb['messages'][-1]['content'][-1]\n"
        "            last['text'] = (last['text'] + '\\n\\nYOUR ANALYSIS SO FAR (unfinished):\\n' + thought[-3000:]\n"
        "                            + '\\n\\nNow reply in exactly the required format.')\n"
        "            ch2, usage2 = self._post_full(fb, 60)\n"
        "            out = ((ch2.get('message') or {}).get('content') or '').strip()\n"
        "            size = max(size, int(usage2.get('prompt_tokens') or 0) + int(usage2.get('completion_tokens') or 0))\n",
        "    def _converse(self, convo, system, images, text, prefill, max_new, think_budget=None):\n"
        "        \"\"\"A coach call inside the game's conversation (STATEFUL); the turn and reply are appended to it.\"\"\"\n"
        "        t0 = time.time()\n"
        "        tb_tok = int(think_budget) if (V6_ADAPTIVE_THINK and think_budget is not None) else int(COACH_THINK)\n"
        "        user = {'role': 'user', 'content': [{'type': 'image_url', 'image_url': {'url': self._data_url(im)}}\n"
        "                                            for im in images] + [{'type': 'text', 'text': text}]}\n"
        "        body = {'model': self.model, 'messages': [{'role': 'system', 'content': system}] + convo.messages + [user],\n"
        "                'temperature': 0.6, 'top_p': 0.95, 'top_k': 20, 'max_tokens': tb_tok + int(max_new),\n"
        "                'skip_special_tokens': True,\n"
        "                'chat_template_kwargs': {'enable_thinking': True, 'preserve_thinking': True}}\n"
        "        global CONVO_THINK_IN_CONTENT\n"
        "        try:\n"
        "            ch, usage = self._post_full(body, 150)\n"
        "        except urllib.error.HTTPError as e:\n"
        "            COACH_STATS['errors'] += 1\n"
        "            try:\n"
        "                print('COACH400', e.code, e.read()[:400], flush=True)\n"
        "            except Exception:\n"
        "                pass\n"
        "            if e.code in (400, 422) and not CONVO_THINK_IN_CONTENT and any('reasoning_content' in m for m in convo.messages):\n"
        "                # the server refused the separate reasoning field: carry the reasoning inside the content\n"
        "                CONVO_THINK_IN_CONTENT = True\n"
        "                COACH_STATS['think_in_content'] = 1\n"
        "                for m in convo.messages:\n"
        "                    r = m.pop('reasoning_content', None)\n"
        "                    if r:\n"
        "                        m['content'] = '<think>\\n' + r + '\\n</think>\\n\\n' + m['content']\n"
        "                body['messages'] = [{'role': 'system', 'content': system}] + convo.messages + [user]\n"
        "                ch, usage = self._post_full(body, 150)\n"
        "            else:\n"
        "                convo.tokens = 10 ** 9  # a too-long conversation must not fail every call: trim before the next\n"
        "                raise\n"
        "        except Exception:\n"
        "            COACH_STATS['errors'] += 1\n"
        "            convo.tokens = 10 ** 9\n"
        "            raise\n"
        "        msg = ch.get('message') or {}\n"
        "        out = re.sub(r'(?s)<think>.*?</think>', '', (msg.get('content') or '')).strip()\n"
        "        thought = (msg.get('reasoning_content') or '').strip()\n"
        "        COACH_STATS['calls'] += 1\n"
        "        COACH_STATS['think_chars'] += len(thought)\n"
        "        COACH_STATS['prompt_tokens'] += int(usage.get('prompt_tokens') or 0)\n"
        "        COACH_STATS['cached_tokens'] += int((usage.get('prompt_tokens_details') or {}).get('cached_tokens') or 0)\n"
        "        comp_toks = int(usage.get('completion_tokens') or 0)\n"
        "        size = int(usage.get('prompt_tokens') or 0) + comp_toks\n"
        "        needs_fb = not out or ch.get('finish_reason') == 'length' or 'SCREEN' not in out.upper()\n"
        "        convo.budget_headroom = (not needs_fb) and (comp_toks == 0 or comp_toks <= 1350)\n"
        "        if needs_fb:\n"
        "            COACH_STATS['fallbacks'] += 1\n"
        "            fb_done = False\n"
        "            if V6_COACH_CACHE_FB:\n"
        "                try:\n"
        "                    partial = {'role': 'assistant', 'content': out or '(thinking truncated)'}\n"
        "                    if thought:\n"
        "                        t_keep = thought[:3500]\n"
        "                        if CONVO_THINK_IN_CONTENT:\n"
        "                            partial['content'] = '<think>\\n' + t_keep + '\\n</think>\\n\\n' + partial['content']\n"
        "                        else:\n"
        "                            partial['reasoning_content'] = t_keep\n"
        "                    follow = {'role': 'user', 'content': 'Stop thinking and output ONLY the final formatted fields now '\n"
        "                              '(SCREEN, SCORE, LEARNED, REFLECT, PLAN, MODE, ACT, CODE).'}\n"
        "                    fb = {'model': self.model,\n"
        "                          'messages': [{'role': 'system', 'content': system}] + convo.messages + [user, partial, follow],\n"
        "                          'temperature': 0.0, 'top_p': 1.0, 'top_k': 1, 'max_tokens': int(max_new),\n"
        "                          'skip_special_tokens': True,\n"
        "                          'chat_template_kwargs': {'enable_thinking': False, 'preserve_thinking': True}}\n"
        "                    ch2, usage2 = self._post_full(fb, 60)\n"
        "                    out = ((ch2.get('message') or {}).get('content') or '').strip()\n"
        "                    size = max(size, int(usage2.get('prompt_tokens') or 0) + int(usage2.get('completion_tokens') or 0))\n"
        "                    fb_done = True\n"
        "                except Exception:\n"
        "                    fb_done = False\n"
        "            if not fb_done:\n"
        "                fb = json.loads(json.dumps(body))\n"
        "                fb.update(temperature=0.0, top_p=1.0, top_k=1, max_tokens=int(max_new),\n"
        "                          chat_template_kwargs={'enable_thinking': False, 'preserve_thinking': True})\n"
        "                last = fb['messages'][-1]['content'][-1]\n"
        "                last['text'] = (last['text'] + '\\n\\nYOUR ANALYSIS SO FAR (unfinished):\\n' + thought[-3000:]\n"
        "                                + '\\n\\nNow reply in exactly the required format.')\n"
        "                ch2, usage2 = self._post_full(fb, 60)\n"
        "                out = ((ch2.get('message') or {}).get('content') or '').strip()\n"
        "                size = max(size, int(usage2.get('prompt_tokens') or 0) + int(usage2.get('completion_tokens') or 0))\n",
        1,
    ),
    (
        "c10_warmup",
        "    def warmup(self):\n"
        "        # Pre-compile SGLang ViT/prefill kernels for both GGA 16:10 and 16:9 1024px Actor frames\n"
        "        for w, h in ((1024, 640), (1024, 576)):\n"
        "            img = Image.new('RGB', (w, h), (40, 44, 52))\n"
        "            self.generate('Reply with one word.', [img], 'Say ok.', '', 4, 'line')\n",
        "    def warmup(self):\n"
        "        # Pre-compile SGLang ViT/prefill kernels AND warm RadixAttention cache for SYSTEM_ACT\n"
        "        sys_act = globals().get('SYSTEM_ACT') or 'Reply with one word.'\n"
        "        for w, h in ((1024, 640), (1024, 576)):\n"
        "            img = Image.new('RGB', (w, h), (40, 44, 52))\n"
        "            self.generate(sys_act, [img], 'Say ok.', '', 4, 'line')\n",
        1,
    ),
]

# ------------------------------------------------------------------ Cell 13 patches
CELL13_PATCHES = [
    (
        "c13_flags",
        "_FIELD = _re.compile(r'^\\s*\\**\\s*(SCREEN|SCORE|LEARNED|PLAN|MODE|ACT|CODE)\\s*\\**\\s*:', _re.I)\n",
        "V6_CTL_V2 = True\n"
        "V6_TURNS_V3 = True\n"
        "V6_LIVE_BAIL = True\n"
        "V6_DRAG_FIX = True\n"
        "V6_STAGNATION = True\n"
        "V6_CYCLE_LOOP = True\n"
        "V6_REFLECT = True\n"
        "V6_DEATH_LEARNED = True\n"
        "V6_ACT_PREV = True\n"
        "PREV_SIDE = 512\n"
        "PREV_MAX_AGE_S = 4.0\n"
        "V6_STALL_ACT = True\n"
        "V6_STALL_FRAME = True\n"
        "V6_CTL_RESUME = True\n"
        "V6_CTL_QUIET = True\n"
        "V6_STUCK_LADDER = True\n"
        "V6_STUCK_REPLIES = 14\n"
        "V6_STUCK_MAX = 14\n"
        "V6_STAGNANT_S = 45.0\n"
        "V6_ENDGAME_S = 60.0\n"
        "V6_REFLECT_KEEP = 3\n"
        "V6_REFLECT_MAX = 220\n"
        "_V6_DEATH_RE = _re.compile(r'game ?over|you (died|lose|lost)|try again|retry|continue\\?|restart|level failed|failed', _re.I)\n"
        "V6_STATS = {'reflect': 0, 'ctl_resume': 0, 'ctl_scene_stop': 0, 'fields_rescued': 0,\n"
        "            'stall_act': 0, 'stall_frame': 0, 'turn_abort': 0, 'ladder': 0}\n"
        "_V6_SCORE_NUM = _re.compile(r'(-?\\d[\\d,]*(?:\\.\\d+)?)\\s*([kKmMbB])?\\b')\n"
        "\n"
        "def _v6_score_num(text):\n"
        "    \"\"\"Largest numeric score reading ('Level 3, 1,200 pts' -> 1200.0; '2.5k' -> 2500.0).\"\"\"\n"
        "    vals = []\n"
        "    for m in _V6_SCORE_NUM.finditer(str(text or '')):\n"
        "        try:\n"
        "            mult = {'k': 1e3, 'm': 1e6, 'b': 1e9}.get((m.group(2) or '').lower(), 1.0)\n"
        "            vals.append(float(m.group(1).replace(',', '')) * mult)\n"
        "        except ValueError:\n"
        "            pass\n"
        "    return max(vals) if vals else None\n"
        "\n"
        "_FIELD = _re.compile(r'^\\s*\\**\\s*(SCREEN|SCORE|LEARNED|REFLECT|PLAN|MODE|ACT|CODE)\\s*\\**\\s*:', _re.I)\n",
        1,
    ),
    (
        "c13_blob_getitem",
        "    # controllers written for (x, y) tuples work too: p[0], p[1] (p[2], p[3] = w, h), x, y = p, p['x']\n"
        "    def __getitem__(self, k):\n"
        "        if isinstance(k, str):\n"
        "            if k not in Blob.__slots__ and k != 'rgb':\n"
        "                raise KeyError(k)\n"
        "            return getattr(self, k)\n"
        "        return (self.x, self.y, self.w, self.h)[k]\n",
        "    # controllers written for (x, y) tuples work too: p[0..6] = (x,y,w,h,n,rgb,static) and p['x']\n"
        "    def __getitem__(self, k):\n"
        "        if isinstance(k, str):\n"
        "            if k not in Blob.__slots__ and k != 'rgb':\n"
        "                raise KeyError(k)\n"
        "            return getattr(self, k)\n"
        "        return (self.x, self.y, self.w, self.h, self.n, self.rgb, self.static)[k]\n",
        1,
    ),
    (
        "c13_coord_cache",
        "    X = _np.tile(_np.arange(w), h)\n"
        "    Y = _np.repeat(_np.arange(h), w)\n",
        "    xy_key = (h, w)\n"
        "    if xy_key not in _COORD_CACHE:\n"
        "        if len(_COORD_CACHE) > 8:\n"
        "            _COORD_CACHE.clear()\n"
        "        _COORD_CACHE[xy_key] = (_np.tile(_np.arange(w), h), _np.repeat(_np.arange(h), w))\n"
        "    X, Y = _COORD_CACHE[xy_key]\n",
        1,
    ),
    (
        "c13_color_mask_and_cache",
        "_WIN = {}\n",
        "_WIN = {}\n"
        "_COORD_CACHE = {}\n"
        "\n"
        "\n"
        "def ctl_color_mask(img, name):\n"
        "    \"\"\"Vectorized hue/saturation mask for a named colour (never confuses grey with green/red/blue).\"\"\"\n"
        "    nm = str(name).strip().lower()\n"
        "    nm = {'grey': 'gray', 'violet': 'purple', 'magenta': 'pink', 'aqua': 'cyan', 'lime': 'green', 'dark': 'black'}.get(nm, nm)\n"
        "    r = img[..., 0].astype(_np.float32)\n"
        "    g = img[..., 1].astype(_np.float32)\n"
        "    b = img[..., 2].astype(_np.float32)\n"
        "    mx = _np.maximum(_np.maximum(r, g), b)\n"
        "    mn = _np.minimum(_np.minimum(r, g), b)\n"
        "    df = mx - mn\n"
        "    if nm == 'black':\n"
        "        return mx < 45.0\n"
        "    if nm == 'white':\n"
        "        return (mx > 210.0) & (df < 42.0)\n"
        "    if nm == 'gray':\n"
        "        return (mx >= 45.0) & (mx <= 210.0) & (df < 28.0)\n"
        "    sat = df / _np.maximum(mx, 1.0)\n"
        "    alive = (mx > 55.0) & (df > 26.0) & (sat > 0.25)\n"
        "    h = _np.zeros_like(mx)\n"
        "    nz = df > 1e-3\n"
        "    m_r = nz & (mx == r)\n"
        "    m_g = nz & (~m_r) & (mx == g)\n"
        "    m_b = nz & (~m_r) & (~m_g)\n"
        "    h[m_r] = (60.0 * ((g[m_r] - b[m_r]) / df[m_r])) % 360.0\n"
        "    h[m_g] = 60.0 * ((b[m_g] - r[m_g]) / df[m_g]) + 120.0\n"
        "    h[m_b] = 60.0 * ((r[m_b] - g[m_b]) / df[m_b]) + 240.0\n"
        "    if nm == 'red':\n"
        "        return alive & ((h < 18.0) | (h >= 340.0))\n"
        "    if nm == 'orange':\n"
        "        return alive & (h >= 18.0) & (h < 45.0)\n"
        "    if nm == 'yellow':\n"
        "        return alive & (h >= 45.0) & (h < 72.0)\n"
        "    if nm == 'green':\n"
        "        return alive & (h >= 72.0) & (h < 165.0)\n"
        "    if nm == 'cyan':\n"
        "        return alive & (h >= 165.0) & (h < 200.0)\n"
        "    if nm == 'blue':\n"
        "        return alive & (h >= 200.0) & (h < 260.0)\n"
        "    if nm == 'purple':\n"
        "        return alive & (h >= 260.0) & (h < 305.0)\n"
        "    if nm == 'pink':\n"
        "        return alive & (h >= 305.0) & (h < 340.0)\n"
        "    return _np.zeros(img.shape[:2], dtype=bool)\n",
        1,
    ),
    (
        "c13_inertia_responses",
        "        if any(h[j][2] * ux + h[j][3] * uy >= max(3.0, abs(h[j][2] * uy - h[j][3] * ux))\n"
        "               for j in (i, i + 1) if j < len(h) and (h[j][0], h[j][1]) == (ux, uy)):\n"
        "            n += 1\n",
        "        for j in (i, i + 1):\n"
        "            if j < len(h) and (h[j][0], h[j][1]) == (ux, uy):\n"
        "                vx, vy = h[j][2], h[j][3]\n"
        "                dvx, dvy = vx - h[j - 1][2], vy - h[j - 1][3]\n"
        "                if (vx * ux + vy * uy >= max(2.5, abs(vx * uy - vy * ux))\n"
        "                        or dvx * ux + dvy * uy >= max(2.5, 0.8 * abs(dvx * uy - dvy * ux))):\n"
        "                    n += 1\n"
        "                    break\n",
        1,
    ),
    (
        "c13_inertia_fit",
        "    @staticmethod\n"
        "    def _fit(h):\n"
        "        \"\"\"(correlation, gain) of a track's moves with the held keys over its history, best of lag 0 and lag 1\n"
        "        (the keys of this interval or of the one before); keys that never changed give (0, 0).\"\"\"\n"
        "        n = len(h)\n"
        "        best = (0.0, 0.0)\n"
        "        for k in (0, 4):\n"
        "            mux = sum(s[k] for s in h) / n\n"
        "            muy = sum(s[k + 1] for s in h) / n\n"
        "            mdx = sum(s[2] for s in h) / n\n"
        "            mdy = sum(s[3] for s in h) / n\n"
        "            cov = vu = vd = 0.0\n"
        "            for s in h:\n"
        "                ax, ay, bx, by = s[k] - mux, s[k + 1] - muy, s[2] - mdx, s[3] - mdy\n"
        "                cov += ax * bx + ay * by\n"
        "                vu += ax * ax + ay * ay\n"
        "                vd += bx * bx + by * by\n"
        "            if vu < 0.5 or vd < 1e-6:\n"
        "                continue\n"
        "            r = cov / _math.sqrt(vu * vd)\n"
        "            if r > best[0]:\n"
        "                best = (r, cov / vu)\n"
        "        return best\n",
        "    @staticmethod\n"
        "    def _fit(h):\n"
        "        \"\"\"(correlation, gain) of a track's moves (or acceleration under inertia) with held keys.\"\"\"\n"
        "        hl = list(h)\n"
        "        n = len(hl)\n"
        "        best = (0.0, 0.0)\n"
        "        for k in (0, 4):\n"
        "            mux = sum(s[k] for s in hl) / n\n"
        "            muy = sum(s[k + 1] for s in hl) / n\n"
        "            mdx = sum(s[2] for s in hl) / n\n"
        "            mdy = sum(s[3] for s in hl) / n\n"
        "            cov = vu = vd = 0.0\n"
        "            for s in hl:\n"
        "                ax, ay, bx, by = s[k] - mux, s[k + 1] - muy, s[2] - mdx, s[3] - mdy\n"
        "                cov += ax * bx + ay * by\n"
        "                vu += ax * ax + ay * ay\n"
        "                vd += bx * bx + by * by\n"
        "            if vu < 0.5 or vd < 1e-6:\n"
        "                continue\n"
        "            r = cov / _math.sqrt(vu * vd)\n"
        "            if r > best[0]:\n"
        "                best = (r, cov / vu)\n"
        "        if n >= 4:\n"
        "            dvx = [hl[i][2] - hl[i - 1][2] for i in range(1, n)]\n"
        "            dvy = [hl[i][3] - hl[i - 1][3] for i in range(1, n)]\n"
        "            m = len(dvx)\n"
        "            for k in (0, 4):\n"
        "                mux = sum(hl[i][k] for i in range(1, n)) / m\n"
        "                muy = sum(hl[i][k + 1] for i in range(1, n)) / m\n"
        "                mdx = sum(dvx) / m\n"
        "                mdy = sum(dvy) / m\n"
        "                cov = vu = vd = 0.0\n"
        "                for idx, i in enumerate(range(1, n)):\n"
        "                    ax, ay = hl[i][k] - mux, hl[i][k + 1] - muy\n"
        "                    bx, by = dvx[idx] - mdx, dvy[idx] - mdy\n"
        "                    cov += ax * bx + ay * by\n"
        "                    vu += ax * ax + ay * ay\n"
        "                    vd += bx * bx + by * by\n"
        "                if vu >= 0.5 and vd >= 1e-6:\n"
        "                    r = 0.96 * (cov / _math.sqrt(vu * vd))\n"
        "                    gain = max(abs(cov / vu), _math.sqrt(vd / m))\n"
        "                    if r > best[0]:\n"
        "                        best = (r, gain)\n"
        "        return best\n",
        1,
    ),
    (
        "c13_me_track_relax",
        "                if (tr['seen'] != self.t or b.static or len(h) < (4 if kn else CTL_ME_N)\n"
        "                        or _key_events(h) < (1 if kn else CTL_ME_EV) or _responses(h) < (1 if kn else 2)\n"
        "                        or not _sprite(b) or _worldly(h)):\n"
        "                    continue\n"
        "                r, gain = self._fit(h)\n"
        "                tr['r'] = r\n"
        "                if r >= (CTL_ME_R - 0.1 if kn else CTL_ME_R) and gain >= 2.0:\n"
        "                    cands.append(tr)\n",
        "                min_n_obs = 4 if kn else 6\n"
        "                if (tr['seen'] != self.t or b.static or len(h) < min_n_obs\n"
        "                        or _key_events(h) < (1 if kn else 2) or _responses(h) < (1 if kn else 2)\n"
        "                        or not _sprite(b) or _worldly(h)):\n"
        "                    continue\n"
        "                r, gain = self._fit(h)\n"
        "                tr['r'] = r\n"
        "                req_r = (CTL_ME_R - 0.1) if kn else (0.85 if len(h) < CTL_ME_N else CTL_ME_R)\n"
        "                req_ev = 1 if kn else (2 if len(h) < CTL_ME_N else CTL_ME_EV)\n"
        "                if r >= req_r and _key_events(h) >= req_ev and gain >= 2.0:\n"
        "                    cands.append(tr)\n",
        1,
    ),
    (
        "c13_tracker_vel_of",
        "    def me(self):\n"
        "        \"\"\"The player's blob in this observation, or None.\"\"\"\n"
        "        tr = self.me_track()\n"
        "        return tr['blob'] if tr is not None else None\n",
        "    def me(self):\n"
        "        \"\"\"The player's blob in this observation, or None.\"\"\"\n"
        "        tr = self.me_track()\n"
        "        return tr['blob'] if tr is not None else None\n"
        "\n"
        "    def vel_of(self, x, y, rgb=None):\n"
        "        best, bd = None, 55.0\n"
        "        for tr in self.tracks:\n"
        "            if self.t - tr['seen'] > 0.4:\n"
        "                continue\n"
        "            if rgb is not None and not _near_rgb(tr['rgb'], rgb, tol=70):\n"
        "                continue\n"
        "            d = _math.hypot(tr['x'] - x, tr['y'] - y)\n"
        "            if d < bd:\n"
        "                bd, best = d, tr\n"
        "        if best is not None and best.get('velocity'):\n"
        "            return (float(best['velocity'][0]), float(best['velocity'][1]))\n"
        "        if best is not None and best.get('sample_velocity'):\n"
        "            return (float(best['sample_velocity'][0]), float(best['sample_velocity'][1]))\n"
        "        return (0.0, 0.0)\n",
        1,
    ),
    (
        "c13_palette_moving_colours",
        "    if prev is not None and prev.shape == cur.shape:\n"
        "        mv = ctl_blobs(_np.abs(cur - prev).max(-1) > CTL_TOL, limit=6, min_n=2)\n"
        "        lines.append('  moving now: ' + (' '.join(map(repr, mv)) if mv else 'nothing'))\n",
        "    if prev is not None and prev.shape == cur.shape:\n"
        "        mm = ctl_motion_mask(cur, prev, CTL_TOL)\n"
        "        mv = ctl_blobs(mm, limit=6, min_n=2, img=cur)\n"
        "        lines.append('  moving now: ' + (' '.join(map(repr, mv)) if mv else 'nothing'))\n"
        "        if V6_CTL_V2 and int(mm.sum()) >= 4:\n"
        "            mc = _np.bincount(code[mm].ravel(), minlength=512)\n"
        "            m_parts = []\n"
        "            for c in _np.argsort(-mc, kind='stable')[:10]:\n"
        "                if mc[c] < 3 or len(m_parts) >= 5:\n"
        "                    break\n"
        "                mmask = mm & (code == c)\n"
        "                mr, mg, mb = (int(v) for v in cur[mmask].mean(0))\n"
        "                if bg is not None and max(abs(mr - bg[0]), abs(mg - bg[1]), abs(mb - bg[2])) < CTL_TOL:\n"
        "                    continue\n"
        "                mbl = ctl_blobs(mmask, limit=3, min_n=2, static=static)\n"
        "                if mbl:\n"
        "                    m_parts.append(f'({mr},{mg},{mb}): ' + ' '.join(map(repr, mbl[:2])))\n"
        "            if m_parts:\n"
        "                lines.append('  moving colours: ' + ' | '.join(m_parts))\n",
        1,
    ),
    (
        "c13_ctlstate_helpers",
        "        sh = self._tracker.shift if self._tracker is not None else (0.0, 0.0, 0.0)\n"
        "        self.shift = (int(round(sh[0])), int(round(sh[1]))) if sh[2] >= CTL_SHIFT_MIN else (0, 0)   # camera moved\n",
        "        sh = self._tracker.shift if self._tracker is not None else (0.0, 0.0, 0.0)\n"
        "        self.shift = (int(round(sh[0])), int(round(sh[1]))) if sh[2] >= CTL_SHIFT_MIN else (0, 0)   # camera moved\n"
        "        self.camera_follow = bool(self._tracker.follow) if self._tracker is not None else False\n",
        1,
    ),
    (
        "c13_ctlstate_methods",
        "    def lead(self, blob, seconds=0.2):\n"
        "        return lead(self, blob, seconds)\n"
        "\n"
        "    def pixel(self, x, y):\n"
        "        h, w, _ = self._cur.shape\n"
        "        px = int(min(w - 1, max(0, x * w / 1000.0)))\n"
        "        py = int(min(h - 1, max(0, y * h / 1000.0)))\n"
        "        return tuple(int(v) for v in self._cur[py, px])\n",
        "    def color(self, name, min_n=1):\n"
        "        \"\"\"Hue/saturation blob finder ('red','orange','yellow','green','cyan','blue','purple','pink','white','black').\"\"\"\n"
        "        nm = str(name).strip().lower()\n"
        "        key = ('c', nm, int(min_n))\n"
        "        if key not in self._cache:\n"
        "            self._cache[key] = ctl_blobs(ctl_color_mask(self._cur, nm), min_n=min_n,\n"
        "                                         img=self._cur, static=self._static)\n"
        "        if len(self.seen) < 12:\n"
        "            self.seen[('color', nm)] = self._cache[key]\n"
        "        return list(self._cache[key])\n"
        "\n"
        "    def vel(self, b):\n"
        "        \"\"\"Estimated (vx, vy) in 0-999 grid units/s for blob or (x, y) point.\"\"\"\n"
        "        if b is None or self._tracker is None:\n"
        "            return (0.0, 0.0)\n"
        "        x, y = self._xy(b)\n"
        "        rgb = b.rgb if isinstance(b, Blob) else None\n"
        "        return self._tracker.vel_of(x, y, rgb)\n"
        "\n"
        "    def lead(self, target, shooter_or_dt=0.2, speed=700.0):\n"
        "        \"\"\"Intercept (ix, iy): supports both s.lead(blob, dt) and s.lead(target, shooter, speed).\"\"\"\n"
        "        if isinstance(shooter_or_dt, (int, float)):\n"
        "            return lead(self, target, shooter_or_dt)\n"
        "        tx, ty = self._xy(target)\n"
        "        sx, sy = self._xy(shooter_or_dt)\n"
        "        vx, vy = self.vel(target)\n"
        "        spd = max(50.0, float(speed))\n"
        "        dt = min(0.8, _math.hypot(tx - sx, ty - sy) / spd)\n"
        "        return (int(max(0, min(999, round(tx + vx * dt)))), int(max(0, min(999, round(ty + vy * dt)))))\n"
        "\n"
        "    @staticmethod\n"
        "    def _kset(keys):\n"
        "        if str(keys).lower().startswith('arrow'):\n"
        "            return ('ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown')\n"
        "        return ('a', 'd', 'w', 's')\n"
        "\n"
        "    def steer(self, src, dst, keys='wasd', dead=25):\n"
        "        \"\"\"Movement keys string ('a+w', 'd', '') to move src toward dst.\"\"\"\n"
        "        (sx, sy), (tx, ty) = self._xy(src), self._xy(dst)\n"
        "        L, R, U, D = self._kset(keys)\n"
        "        ks = []\n"
        "        if tx - sx < -dead: ks.append(L)\n"
        "        elif tx - sx > dead: ks.append(R)\n"
        "        if ty - sy < -dead: ks.append(U)\n"
        "        elif ty - sy > dead: ks.append(D)\n"
        "        return '+'.join(ks)\n"
        "\n"
        "    def dodge(self, hazards, p, r=160, keys='wasd', margin=90):\n"
        "        \"\"\"Repulsive movement keys string away from nearby/approaching hazards and screen walls.\"\"\"\n"
        "        px, py = self._xy(p)\n"
        "        fx = fy = 0.0\n"
        "        r2 = float(r) * float(r)\n"
        "        for h in (hazards or ()):\n"
        "            hx, hy = self._xy(h)\n"
        "            dx, dy = px - hx, py - hy\n"
        "            d2 = dx * dx + dy * dy\n"
        "            if d2 < 1.0 or d2 > r2:\n"
        "                continue\n"
        "            d = _math.sqrt(d2)\n"
        "            vx, vy = self.vel(h)\n"
        "            approaching = 1.6 if (vx * dx + vy * dy) > 20.0 * d else 1.0\n"
        "            w = approaching / max(20.0, d2)\n"
        "            fx += dx * w; fy += dy * w\n"
        "        if px < margin: fx += (margin - px) / (margin * margin * 1.5)\n"
        "        elif px > 999 - margin: fx -= (px - (999 - margin)) / (margin * margin * 1.5)\n"
        "        if py < margin: fy += (margin - py) / (margin * margin * 1.5)\n"
        "        elif py > 999 - margin: fy -= (py - (999 - margin)) / (margin * margin * 1.5)\n"
        "        if _math.hypot(fx, fy) < 1e-5:\n"
        "            return ''\n"
        "        L, R, U, D = self._kset(keys)\n"
        "        mag = _math.hypot(fx, fy)\n"
        "        ks = []\n"
        "        if fx / mag < -0.35: ks.append(L)\n"
        "        elif fx / mag > 0.35: ks.append(R)\n"
        "        if fy / mag < -0.35: ks.append(U)\n"
        "        elif fy / mag > 0.35: ks.append(D)\n"
        "        return '+'.join(ks)\n"
        "\n"
        "    def rot_steer(self, pos, heading_xy, target, accel='ArrowUp', rev='ArrowDown', left='ArrowLeft', right='ArrowRight'):\n"
        "        \"\"\"Top-down car/ship rotational steering keys toward target given heading (hx, hy).\"\"\"\n"
        "        (px, py), (tx, ty) = self._xy(pos), self._xy(target)\n"
        "        hx, hy = float(heading_xy[0]), float(heading_xy[1])\n"
        "        hm = _math.hypot(hx, hy)\n"
        "        dx, dy = tx - px, ty - py\n"
        "        dm = _math.hypot(dx, dy)\n"
        "        if hm < 1e-3 or dm < 10.0:\n"
        "            return str(accel)\n"
        "        hx /= hm; hy /= hm; dx /= dm; dy /= dm\n"
        "        cross = hx * dy - hy * dx\n"
        "        dot = hx * dx + hy * dy\n"
        "        turn = right if cross > 0.14 else (left if cross < -0.14 else '')\n"
        "        if dot < -0.5:\n"
        "            return f'{rev}+{turn}' if turn else f'{rev}+{left}'\n"
        "        return f'{accel}+{turn}' if turn else str(accel)\n"
        "\n"
        "    def box(self, x0, y0, x1, y1):\n"
        "        \"\"\"(r, g, b, moved_frac) in 0-999 rectangle (rhythm lanes, upgrade buttons, ground-ahead, HUD).\"\"\"\n"
        "        h, w, _ = self._cur.shape\n"
        "        ix0 = max(0, min(w - 1, int(min(x0, x1) * w / 1000.0)))\n"
        "        ix1 = max(ix0 + 1, min(w, int(max(x0, x1) * w / 1000.0) + 1))\n"
        "        iy0 = max(0, min(h - 1, int(min(y0, y1) * h / 1000.0)))\n"
        "        iy1 = max(iy0 + 1, min(h, int(max(y0, y1) * h / 1000.0) + 1))\n"
        "        patch = self._cur[iy0:iy1, ix0:ix1]\n"
        "        m = patch.mean(axis=(0, 1))\n"
        "        mv = 0.0\n"
        "        if self._prev is not None and self._prev.shape == self._cur.shape:\n"
        "            mv = float(ctl_motion_mask(patch, self._prev[iy0:iy1, ix0:ix1], CTL_TOL).mean())\n"
        "        return (int(m[0]), int(m[1]), int(m[2]), round(mv, 3))\n"
        "\n"
        "    def row_x(self, y, target, tol=40, band=20):\n"
        "        \"\"\"Mean x (0-999) of pixels matching RGB tuple or colour name in y +- band, or None (racing/line).\"\"\"\n"
        "        h, w, _ = self._cur.shape\n"
        "        iy0 = max(0, min(h - 1, int((y - band) * h / 1000.0)))\n"
        "        iy1 = max(iy0 + 1, min(h, int((y + band) * h / 1000.0) + 1))\n"
        "        strip = self._cur[iy0:iy1]\n"
        "        if isinstance(target, str):\n"
        "            mask = ctl_color_mask(strip, target)\n"
        "        else:\n"
        "            rgb = _np.array([int(v) for v in list(target)[:3]], dtype=_np.int16)\n"
        "            mask = _np.abs(strip - rgb).max(-1) <= int(tol)\n"
        "        xs = _np.nonzero(mask)[1]\n"
        "        if xs.size < 2:\n"
        "            return None\n"
        "        return int(round((float(xs.mean()) + 0.5) * 1000.0 / w))\n"
        "\n"
        "    def grid(self, x0, y0, x1, y1, rows, cols):\n"
        "        \"\"\"Sample (rows x cols) cell centre mean RGBs inside 0-999 box (max 24x24).\"\"\"\n"
        "        R, C = max(1, min(24, int(rows))), max(1, min(24, int(cols)))\n"
        "        h, w, _ = self._cur.shape\n"
        "        out = []\n"
        "        dx, dy = (x1 - x0) / float(C), (y1 - y0) / float(R)\n"
        "        for r in range(R):\n"
        "            row = []\n"
        "            cy = int(max(0, min(h - 1, (y0 + (r + 0.5) * dy) * h / 1000.0)))\n"
        "            for c in range(C):\n"
        "                cx = int(max(0, min(w - 1, (x0 + (c + 0.5) * dx) * w / 1000.0)))\n"
        "                p = self._cur[max(0, cy - 1):min(h, cy + 2), max(0, cx - 1):min(w, cx + 2)].mean(axis=(0, 1))\n"
        "                row.append((int(p[0]), int(p[1]), int(p[2])))\n"
        "            out.append(row)\n"
        "        return out\n"
        "\n"
        "    def bfs(self, walkable, start, goal):\n"
        "        \"\"\"4-neighbour shortest path [(r, c), ...] from start to goal on 2D bool grid (<=64x64), or [].\"\"\"\n"
        "        if not walkable or not walkable[0]:\n"
        "            return []\n"
        "        R, C = min(64, len(walkable)), min(64, len(walkable[0]))\n"
        "        sr, sc = int(start[0]), int(start[1])\n"
        "        gr, gc = int(goal[0]), int(goal[1])\n"
        "        if not (0 <= sr < R and 0 <= sc < C and 0 <= gr < R and 0 <= gc < C):\n"
        "            return []\n"
        "        if (sr, sc) == (gr, gc):\n"
        "            return [(sr, sc)]\n"
        "        q = _collections.deque([(sr, sc)])\n"
        "        par = {(sr, sc): None}\n"
        "        while q:\n"
        "            r, c = q.popleft()\n"
        "            for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):\n"
        "                if 0 <= nr < R and 0 <= nc < C and (nr, nc) not in par and (walkable[nr][nc] or (nr, nc) == (gr, gc)):\n"
        "                    par[(nr, nc)] = (r, c)\n"
        "                    if (nr, nc) == (gr, gc):\n"
        "                        path = []\n"
        "                        cur = (gr, gc)\n"
        "                        while cur is not None:\n"
        "                            path.append(cur)\n"
        "                            cur = par[cur]\n"
        "                        path.reverse()\n"
        "                        return path\n"
        "                    q.append((nr, nc))\n"
        "        return []\n"
        "\n"
        "    def pixel(self, x, y):\n"
        "        h, w, _ = self._cur.shape\n"
        "        px = int(min(w - 1, max(0, x * w / 1000.0)))\n"
        "        py = int(min(h - 1, max(0, y * h / 1000.0)))\n"
        "        return tuple(int(v) for v in self._cur[py, px])\n"
        "\n"
        "    def template(self, x, y, w=48, h=48, thresh=0.58, limit=8):\n"
        "        \"\"\"Track textured/multi-color sprites by smoothed normalized patch correlation (0-999 coords).\"\"\"\n"
        "        key = ('tpl', int(x), int(y), int(w), int(h), round(float(thresh), 2))\n"
        "        if key in self._cache:\n"
        "            return list(self._cache[key])\n"
        "        ih, iw, _ = self._cur.shape\n"
        "        pw = max(4, min(28, int(round(w * iw / 1000.0))))\n"
        "        ph = max(4, min(28, int(round(h * ih / 1000.0))))\n"
        "        mkey = ('_tpl_patch', int(x), int(y), int(w), int(h))\n"
        "        tpl = self.mem.get(mkey)\n"
        "        def _smooth(arr):\n"
        "            g = _gray(arr).astype(_np.float32)\n"
        "            if g.shape[0] >= 4 and g.shape[1] >= 4:\n"
        "                return 0.25 * (g[:-1, :-1] + g[:-1, 1:] + g[1:, :-1] + g[1:, 1:])\n"
        "            return g\n"
        "        gray = _smooth(self._cur)\n"
        "        if tpl is None:\n"
        "            ref_img = self.mem.get('_plan_view')\n"
        "            if ref_img is None or ref_img.shape != self._cur.shape:\n"
        "                ref_img = self._cur\n"
        "            ref_gray = _smooth(ref_img)\n"
        "            rh, rw = ref_gray.shape\n"
        "            cx = int(min(rw - pw // 2 - 1, max(pw // 2, round(x * rw / 1000.0))))\n"
        "            cy = int(min(rh - ph // 2 - 1, max(ph // 2, round(y * rh / 1000.0))))\n"
        "            patch = ref_gray[cy - ph // 2:cy - ph // 2 + ph, cx - pw // 2:cx - pw // 2 + pw]\n"
        "            if patch.shape != (ph, pw) or float(patch.std()) < 3.0:\n"
        "                self._cache[key] = []\n"
        "                return []\n"
        "            tpl = patch.copy()\n"
        "            self.mem[mkey] = tpl\n"
        "        th, tw = tpl.shape\n"
        "        gh, gw = gray.shape\n"
        "        if gh < th or gw < tw:\n"
        "            self._cache[key] = []\n"
        "            return []\n"
        "        t0 = tpl - float(tpl.mean())\n"
        "        tnorm = float(_np.sqrt((t0 * t0).sum()))\n"
        "        if tnorm < 1e-3:\n"
        "            self._cache[key] = []\n"
        "            return []\n"
        "        fh, fw = gh, gw\n"
        "        t_pad = _np.zeros((fh, fw), dtype=_np.float32)\n"
        "        t_pad[:th, :tw] = t0\n"
        "        num_full = _np.fft.irfft2(_np.fft.rfft2(gray) * _np.conj(_np.fft.rfft2(t_pad)), s=(fh, fw))\n"
        "        num = num_full[:fh - th + 1, :fw - tw + 1]\n"
        "        s1 = _np.zeros((fh + 1, fw + 1), dtype=_np.float64)\n"
        "        s2 = _np.zeros((fh + 1, fw + 1), dtype=_np.float64)\n"
        "        s1[1:, 1:] = _np.cumsum(_np.cumsum(gray, axis=0), axis=1)\n"
        "        s2[1:, 1:] = _np.cumsum(_np.cumsum(gray * gray, axis=0), axis=1)\n"
        "        win_sum = s1[th:, tw:] - s1[:-th, tw:] - s1[th:, :-tw] + s1[:-th, :-tw]\n"
        "        win_sq = s2[th:, tw:] - s2[:-th, tw:] - s2[th:, :-tw] + s2[:-th, :-tw]\n"
        "        area_t = float(th * tw)\n"
        "        var = _np.maximum(0.0, win_sq - (win_sum * win_sum) / area_t)\n"
        "        den = _np.sqrt(var).astype(_np.float32) * tnorm + 1e-5\n"
        "        corr = num / den\n"
        "        ys, xs = _np.nonzero(corr >= thresh)\n"
        "        out = []\n"
        "        if len(ys):\n"
        "            scores = corr[ys, xs]\n"
        "            order = _np.argsort(-scores)\n"
        "            gx, gy = 1000.0 / iw, 1000.0 / ih\n"
        "            bw, bh = max(1, int(tw * gx)), max(1, int(th * gy))\n"
        "            min_sep2 = max(12.0, 0.65 * max(bw, bh)) ** 2\n"
        "            for idx in order[:120]:\n"
        "                ry, rx = int(ys[idx]), int(xs[idx])\n"
        "                cx_g = int((rx + tw * 0.5) * gx)\n"
        "                cy_g = int((ry + th * 0.5) * gy)\n"
        "                if any((b.x - cx_g) ** 2 + (b.y - cy_g) ** 2 < min_sep2 for b in out):\n"
        "                    continue\n"
        "                x0_g = max(0, int(rx * gx))\n"
        "                y0_g = max(0, int(ry * gy))\n"
        "                x1_g = min(999, int((rx + tw) * gx))\n"
        "                y1_g = min(999, int((ry + th) * gy))\n"
        "                c_px = self._cur[min(ih - 1, int(ry + th * 0.5)), min(iw - 1, int(rx + tw * 0.5))]\n"
        "                st = bool(self._static is not None and self._static[min(ih - 1, int(ry + th * 0.5)), min(iw - 1, int(rx + tw * 0.5))])\n"
        "                out.append(Blob(cx_g, cy_g, bw, bh, int(tw * th), x0_g, y0_g, x1_g, y1_g, int(c_px[0]), int(c_px[1]), int(c_px[2]), static=st))\n"
        "                if len(out) >= limit:\n"
        "                    break\n"
        "        self._cache[key] = out\n"
        "        if len(self.seen) < 12:\n"
        "            self.seen[('template', int(x), int(y))] = out\n"
        "        return list(out)\n",
        1,
    ),
    (
        "c13_prompts_v6",
        "CTL_COACH = \"\\nFast real-time games",
        "CTL_COACH_V6 = (\n"
        "    \"\\nReal-time, arcade, rhythm, racing, merge-puzzle, or clicker games: your replies come every few seconds and the actor's every ~0.3 s, too slow to react. \"\n"
        "    \"Write CODE: a Python controller `def control(s):` that runs every 0.2 s from the pixels and returns ONE command line (0-999 grid), '' to keep current input, or 'DONE' to hand back. \"\n"
        "    \"Return the full input state every call. IMPORTANT: for continuous holds inside control(s), OMIT MS (e.g. 'hold a+w+Mouse 482 489', NOT '... 200') so movement/fire never stutters.\\n\"\n"
        "    \"  s.me() -> player blob once motion matched keys (COLOURS says so), else None\\n\"\n"
        "    \"  s.find((r,g,b), tol=30) -> RGB blobs largest first (x,y,w,h,n,rgb,static);  s.color(name) -> hue-safe blobs ('red','orange','yellow','green','cyan','blue','purple','pink','white','black' — never matches grey!)\\n\"\n"
        "    \"  s.template(x,y,w=48,h=48) -> track multi-color/textured sprites near (x,y) on NOW;  s.moving() -> changed blobs;  s.nearest(blobs, x, y);  s.dist(a, b)\\n\"\n"
        "    \"  s.vel(b) -> (vx,vy) grid/s;  s.lead(target, shooter, speed=700) or s.lead(blob, 0.2) -> intercept (ix,iy)\\n\"\n"
        "    \"  s.dodge(hazards, p, r=160, keys='wasd') -> escape keys avoiding nearby/incoming foes & walls;  s.steer(p, dst, keys='wasd');  s.rot_steer(pos, (hx,hy), target)\\n\"\n"
        "    \"  s.box(x0,y0,x1,y1) -> (r,g,b,moved_frac);  s.row_x(y, rgb_or_color, tol=40) -> mean x on scanline;  s.grid(x0,y0,x1,y1,rows,cols);  s.bfs(walkable, start, goal);  s.pixel(x,y);  s.mem;  s.t;  math, random\\n\"\n"
        "    \"Prefer s.me(), s.color(...), or s.template(...) over wide-tolerance s.find(). Skip static blobs for moving targets. Keep reasoning concise so all fields + CODE finish cleanly.\\n\"\n"
        "    \"CODE: keep keeps/resumes the running controller; CODE: none stops it (use CODE: none on menus, tutorials, card/board/golf/turn-based puzzles unless s.grid+s.bfs fits).\\n\"\n"
        ")\n"
        "CTL_COACH = \"\\nFast real-time games",
        1,
    ),
    (
        "c13_system_plan_v6",
        "SYSTEM_PLAN = (SYSTEM_PLAN.replace('\\nReply in exactly this format', CTL_COACH + '\\nReply in exactly this format')\n"
        "               + '\\nCODE: none, keep, or a controller in a ```python block (fast real-time games only)')\n"
        "_TB_TIP = '''\n"
        "TURN-BASED / GRID GAMES: read the HUD first (battery, energy, steps, health, floor, score) and plan a route to the goal, exit or next pickup before moving. Never walk into walls, and never repeat a move that changed nothing: try another direction or key instead. Prefer moves that make progress (new tiles, next floor, score up).'''\n"
        "SYSTEM_ACT = SYSTEM_ACT + _TB_TIP\n"
        "SYSTEM_PLAN = SYSTEM_PLAN + _TB_TIP\n",
        "_SP_V6 = SYSTEM_PLAN.replace(\n"
        "    '- Tower defence: build towers on free tiles right beside the path (near its start and at bends), upgrade the best ones with spare money, and call the next wave early (Send Next / Next Wave / Start Wave) whenever your towers stand: the wave reached is usually the score.',\n"
        "    '- Tower defence: build towers on free tiles right beside the path (near its start and at bends), upgrade the best ones with spare money, enable fast-forward if controls offer one, and call the next wave early (Send Next / Next Wave / Start Wave) whenever your towers stand: the wave reached is usually the score.',\n"
        ").replace(\n"
        "    '- Shooter / arena / space: keep firing at the nearest enemy, keep moving but stay away from walls and corners, dodge bullets, pick up power-ups.',\n"
        "    '- Shooter / arena / space: keep firing at the nearest enemy (enable autofire if controls offer a toggle), keep moving away from walls and corners, dodge bullets, pick up power-ups.',\n"
        ")\n"
        "SYSTEM_PLAN = (_SP_V6.replace('\\nReply in exactly this format', CTL_COACH_V6 + '\\nReply in exactly this format')\n"
        "               + '\\nCODE: none, keep, or a controller in a ```python block')\n"
        "_TB_TIP = '''\n"
        "TURN-BASED / GRID GAMES: read the HUD first (battery, energy, steps, health, floor, score) and plan a route to the goal, exit or next pickup before moving. Never walk into walls, and never repeat a move that changed nothing: try another direction or key instead. Prefer moves that make progress (new tiles, next floor, score up).'''\n"
        "SYSTEM_ACT = SYSTEM_ACT + _TB_TIP\n"
        "SYSTEM_PLAN = SYSTEM_PLAN + _TB_TIP\n"
        "SYSTEM_PLAN_REFLECT = SYSTEM_PLAN.replace(\n"
        "    '\\nPLAN: the best concrete tactic',\n"
        "    '\\nREFLECT: only right after a game over or failed try, one short sentence on what killed you and the exact change to avoid it (otherwise none)\\nPLAN: the best concrete tactic',\n"
        ")\n"
        "assert SYSTEM_PLAN_REFLECT != SYSTEM_PLAN\n",
        1,
    ),
    (
        "c13_drag_scroll_fix",
        "        if o['op'] == 'drag' and t.has('drag'):\n"
        "            props = t.props('drag')\n"
        "            (x1, y1), (x2, y2) = self.pix(o['xy']), self.pix(o['xy2'])\n"
        "            if {'x1', 'y1', 'x2', 'y2'} <= props:\n"
        "                self.px, self.py = x2, y2\n"
        "                return Action('drag', {'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2})\n"
        "        if o['op'] == 'scroll' and t.has('scroll'):\n"
        "            props = t.props('scroll')\n"
        "            req = set((t.schemas.get('scroll') or {}).get('required') or ())\n"
        "            x, y = self.pix(o['xy'])\n"
        "            p = {}\n"
        "            if not props or 'x' in props:\n"
        "                p['x'], p['y'] = x, y\n"
        "            if not props or 'delta_y' in props:\n"
        "                p['delta_y'] = int(o['dy'])\n"
        "            elif 'dy' in props:\n"
        "                p['dy'] = int(o['dy'])\n",
        "        if o['op'] == 'drag' and t.has('drag'):\n"
        "            props = t.props('drag')\n"
        "            (x1, y1), (x2, y2) = self.pix(o['xy']), self.pix(o['xy2'])\n"
        "            if V6_DRAG_FIX and (not props or {'x', 'y', 'x2', 'y2'} <= props):\n"
        "                self.px, self.py = x2, y2\n"
        "                self.committed_ms = min(2500, int(_math.hypot(x2 - x1, y2 - y1) / 20.0 * 55 + 150))\n"
        "                return Action('drag', {'x': x1, 'y': y1, 'x2': x2, 'y2': y2})\n"
        "            if {'x1', 'y1', 'x2', 'y2'} <= props:\n"
        "                self.px, self.py = x2, y2\n"
        "                return Action('drag', {'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2})\n"
        "        if o['op'] == 'scroll' and t.has('scroll'):\n"
        "            if V6_DRAG_FIX and int(o['dy']) == 0:\n"
        "                return None\n"
        "            props = t.props('scroll')\n"
        "            req = set((t.schemas.get('scroll') or {}).get('required') or ())\n"
        "            x, y = self.pix(o['xy'])\n"
        "            p = {}\n"
        "            if not props or 'x' in props:\n"
        "                p['x'], p['y'] = x, y\n"
        "            if 'dy' in props:\n"
        "                p['dy'] = int(o['dy'])\n"
        "            elif not props or 'delta_y' in props:\n"
        "                p['delta_y'] = int(o['dy'])\n",
        1,
    ),
    (
        "c13_seq_drag_tap",
        "    def sequence(self, ops):\n",
        "    def sequence(self, ops, turn_mode=False):\n",
        1,
    ),
    (
        "c13_seq_drag_nseg",
        "            elif k == 'drag':\n"
        "                (x1, y1), (x2, y2) = self.pix(o['xy']), self.pix(o['xy2'])\n"
        "                add([], [], 30, (x1, y1)); add([], ['left'], 60, (x1, y1))\n"
        "                for j in range(1, 7):\n"
        "                    add([], ['left'], 30, (x1 + (x2 - x1) * j // 6, y1 + (y2 - y1) * j // 6))\n"
        "                add([], ['left'], 60, (x2, y2)); add([], [], 30)\n"
        "            elif k == 'tap':\n"
        "                for _ in range(o['n']):\n"
        "                    add([o['key']], [], 70); add([], [], 40)\n",
        "            elif k == 'drag':\n"
        "                (x1, y1), (x2, y2) = self.pix(o['xy']), self.pix(o['xy2'])\n"
        "                nseg = int(_clamp(_math.hypot(x2 - x1, y2 - y1) / 35.0, 6, 16)) if V6_DRAG_FIX else 6\n"
        "                add([], [], 30, (x1, y1)); add([], ['left'], 60, (x1, y1))\n"
        "                for j in range(1, nseg + 1):\n"
        "                    add([], ['left'], 30, (x1 + (x2 - x1) * j // nseg, y1 + (y2 - y1) * j // nseg))\n"
        "                add([], ['left'], 60, (x2, y2)); add([], [], 30)\n"
        "            elif k == 'tap':\n"
        "                gap_ms = 140 if (V6_TURNS_V3 and turn_mode and (o['n'] > 1 or len(ops) > 1)) else 40\n"
        "                for _ in range(o['n']):\n"
        "                    add([o['key']], [], 70); add([], [], gap_ms)\n",
        1,
    ),
    (
        "c13_compile_sig",
        "    def compile(self, ops, use_sequence):\n"
        "        if not ops:\n"
        "            return Action('skip')\n"
        "        if len(ops) == 1 or any(o['op'] == 'scroll' for o in ops):\n"
        "            target_op = next((o for o in ops if o['op'] == 'scroll'), ops[0])\n"
        "            a = self.single(target_op)\n"
        "            if a is not None:\n"
        "                return a\n"
        "        if use_sequence and self.t.has('sequence'):\n"
        "            return self.sequence(ops)\n",
        "    def compile(self, ops, use_sequence, turn_mode=False):\n"
        "        if not ops:\n"
        "            return Action('skip')\n"
        "        if len(ops) == 1 or any(o['op'] == 'scroll' for o in ops):\n"
        "            target_op = next((o for o in ops if o['op'] == 'scroll'), ops[0])\n"
        "            a = self.single(target_op)\n"
        "            if a is not None:\n"
        "                return a\n"
        "        if use_sequence and self.t.has('sequence'):\n"
        "            return self.sequence(ops, turn_mode=turn_mode)\n",
        1,
    ),
    (
        "c13_debug_overlay",
        "def grid_overlay(img):\n",
        "def ctl_debug_overlay(img, seen):\n"
        "    \"\"\"Draw thin color-coded bounding boxes for controller detections onto Coach NOW frame.\"\"\"\n"
        "    if not seen:\n"
        "        return img\n"
        "    im = img.copy()\n"
        "    d = ImageDraw.Draw(im)\n"
        "    w, h = im.size\n"
        "    sx, sy = (w - 1) / 999.0, (h - 1) / 999.0\n"
        "    palette = [(0, 220, 255), (255, 220, 0), (255, 140, 0), (200, 120, 255)]\n"
        "    f_idx = 0\n"
        "    for q, blobs in seen.items():\n"
        "        if not blobs:\n"
        "            continue\n"
        "        kind = q[0]\n"
        "        if kind == 'me':\n"
        "            col, tag = (0, 255, 80), 'ME'\n"
        "        elif kind in ('projectiles', 'moving'):\n"
        "            col, tag = (255, 60, 60), 'P' if kind == 'projectiles' else 'M'\n"
        "        elif kind == 'template':\n"
        "            col, tag = (255, 140, 0), f'T{f_idx + 1}'\n"
        "            f_idx += 1\n"
        "        else:\n"
        "            col = palette[f_idx % len(palette)]\n"
        "            tag = f'F{f_idx + 1}'\n"
        "            f_idx += 1\n"
        "        for b in blobs[:6]:\n"
        "            x0, y0 = int(round(b.x0 * sx)), int(round(b.y0 * sy))\n"
        "            x1, y1 = int(round(b.x1 * sx)), int(round(b.y1 * sy))\n"
        "            d.rectangle([x0, y0, max(x0 + 2, x1), max(y0 + 2, y1)], outline=col, width=2)\n"
        "            d.text((x0 + 2, max(0, y0 - 11)), tag, fill=col)\n"
        "    return im\n"
        "\n"
        "\n"
        "def grid_overlay(img):\n",
        1,
    ),
    (
        "c13_turn_constants",
        "TURN_SETTLE_S = 0.8       # turns mode: after the coach's move has played, wait this long, then for a still\n"
        "TURN_SETTLE_MAX_S = 3.0   # screen (3 grid points) or this much longer, before asking the coach again\n"
        "TURN_QUIET_S = 3.0        # motion later than this after a move, with no input, means the game is live\n"
        "TURN_LIVE_EPS = 0.008     # ... when the screen changes by more than this (mean |diff|, 0..1)\n",
        "TURN_REPLAY_MAX = 6       # V34: at most this many instant ACT replays per turns session\n"
        "TURN_SETTLE_S = 0.8       # verified 0.429 settle window (paired with V6_LIVE_BAIL)\n"
        "TURN_SETTLE_MAX_S = 3.0   # verified 0.429 max settle cap\n"
        "TURN_QUIET_S = 1.5        # V34/V43: motion later than this after a move means the game is live\n"
        "TURN_LIVE_EPS = 0.008     # ... when the screen changes by more than this (mean |diff|, 0..1)\n"
        "TURN_LIVE_FRAMES = 3      # V43/lopure: consecutive live frames -> auto-exit Turn Mode\n",
        1,
    ),
    (
        "c13_new_game_state",
        "        print('coach thinking so far:', COACH_STATS)\n"
        "        self.steps = 0\n"
        "        self.notes = ''\n"
        "        self.big_before = None\n"
        "        self.convo = CoachConvo()\n"
        "        self.journal = []\n"
        "        self.turn_hold, self.turn_ops, self.turn_until, self.turn_t = False, None, None, 0.0\n"
        "        self.turn_live, self.turn_live_prev, self.turn_moves, self.turn_still = 0.0, 0.0, 0, 0\n"
        "        self.last_prog_s = 0.0\n"
        "        self.plan_t = None\n"
        "        self.pending_plan = None\n"
        "        self.coach_reply_can_act = False\n",
        "        print('coach thinking so far:', COACH_STATS, '| v6:', V6_STATS)\n"
        "        self.steps = 0\n"
        "        self.notes = ''\n"
        "        self.big_before = None\n"
        "        self.convo = CoachConvo()\n"
        "        self.journal = []\n"
        "        self.turn_hold, self.turn_ops, self.turn_until, self.turn_t = False, None, None, 0.0\n"
        "        self.turn_live, self.turn_live_prev, self.turn_moves, self.turn_still = 0.0, 0.0, 0, 0\n"
        "        self.turn_live_frames, self.turn_replays = 0, 0\n"
        "        self.idle_live_streak, self.idle_samples, self.calm_tail_samples = 0, 0, 0\n"
        "        self.last_prog_s = 0.0\n"
        "        self.plan_t = None\n"
        "        self.pending_plan = None\n"
        "        self.coach_reply_can_act = False\n"
        "        self.plan_stale_scene = False\n"
        "        self.skey_hist = deque(maxlen=12)\n"
        "        self.best_score_val, self.best_score_str, self.best_score_t = None, '', 0.0\n"
        "        self.reflections = deque(maxlen=V6_REFLECT_KEEP)\n"
        "        self.reflect_dirty = False\n"
        "        self.last_stall_frame_at = -1e9\n"
        "        self.fresh_coach_move = None\n"
        "        self.coach_request_frame = None\n"
        "        self.scene_pre_small = None\n"
        "        self.act_prev = None\n"
        "        self.v6_ladder = 0\n"
        "        self.v6_used = {}\n",
        1,
    ),
    (
        "c13_ctl_plan_view_init",
        "        self.ctl_vnow = None                # controller view of this observation (the tracker's)\n"
        "        self.ctl_samples = deque(maxlen=3)  # recent views for compile-time controller dry-run\n",
        "        self.ctl_vnow = None                # controller view of this observation (the tracker's)\n"
        "        self.ctl_plan_view = None           # controller view at moment coach request was built\n"
        "        self.ctl_samples = deque(maxlen=3)  # recent views for compile-time controller dry-run\n"
        "\n"
        "    def on_reload(self, el=0.0):\n"
        "        \"\"\"Browser reload/relaunch within same game: clear transient timers while keeping LEARNED notes.\"\"\"\n"
        "        self.pointer = None\n"
        "        self.prev_small = None\n"
        "        self.last_tool = None\n"
        "        self.run_entry = None\n"
        "        self.next_entry = None\n"
        "        self.commit_until = -1.0\n"
        "        self.last_prog_s = 0.0\n"
        "        self.turn_hold = False\n"
        "        self.turn_ops = None\n"
        "        self.turn_until = None\n"
        "        self.turn_still = 0\n"
        "        self.turn_live = 0.0\n"
        "        self.turn_live_prev = 0.0\n"
        "        self.turn_live_frames = 0\n"
        "        self.turn_replays = 0\n"
        "        self.coach_reply_can_act = False\n"
        "        self.plan_stale_scene = False\n"
        "        self.pending_plan = None\n"
        "        self.fresh_coach_move = None\n"
        "        self.scene_pre_small = None\n"
        "        self.act_prev = None\n"
        "        self.game_epoch += 1\n"
        "        self.frozen = 0\n"
        "        self.win_active = 0.0\n"
        "        self.frames.clear()\n"
        "        self.ctl_samples.clear()\n"
        "        self.big_before = None\n"
        "        self.ctl_cur = self.ctl_prev = self.ctl_vnow = self.ctl_plan_view = None\n"
        "        self.ctl_track.reset()\n"
        "        if self.ctl is not None:\n"
        "            self._ctl_stop('reload', el)\n"
        "        self.plan_t = None\n"
        "        self.last_action = 'none'\n",
        1,
    ),
    (
        "c13_step_reload_and_calm",
        "        restarted = any(d.get('code') in ('reload', 'relaunch') for d in (receipt.get('dropped') or []))\n"
        "        if restarted or el < self.last_elapsed - 0.5 or (self.desc is not None and desc != self.desc):\n"
        "            self._new_game()\n",
        "        restarted = any(d.get('code') in ('reload', 'relaunch') for d in (receipt.get('dropped') or []))\n"
        "        if el < self.last_elapsed - 0.5 or (self.desc is not None and desc != self.desc):\n"
        "            self._new_game()\n"
        "        elif restarted:\n"
        "            self.on_reload(el)\n",
        1,
    ),
    (
        "c13_step_small_calm_skey",
        "        small = _small(frame)\n"
        "        delta = 1.0 if self.prev_small is None else float(np.abs(small - self.prev_small).mean())\n",
        "        small = _small(frame)\n"
        "        _pre_small = self.prev_small\n"
        "        delta = 1.0 if self.prev_small is None else float(np.abs(small - self.prev_small).mean())\n",
        1,
    ),
    (
        "c13_step_calm_skey_hist",
        "        self.turn_still = self.turn_still + 1 if active < FROZEN_EPS else 0\n"
        "        self.prev_small = small\n"
        "        skey = _screen_key(small)\n",
        "        self.turn_still = self.turn_still + 1 if active < FROZEN_EPS else 0\n"
        "        is_idle_interval = (ran is None or ran['cmd'] in ('skip', 'wait')\n"
        "                            or (el > self.commit_until + 0.35 and 'hold ' not in ran['cmd'].lower()))\n"
        "        if is_idle_interval and self.steps > 1 and delta <= BIG_CHANGE:\n"
        "            self.idle_samples += 1\n"
        "            self.idle_live_streak = self.idle_live_streak + 1 if active >= TURN_LIVE_EPS else 0\n"
        "        if len(recent) >= 2:\n"
        "            j_prev, j_cur = _jpeg_of(recent[-2]), _jpeg_of(recent[-1])\n"
        "            if j_prev and j_cur:\n"
        "                tail_m = float(np.abs(_small(Image.open(io.BytesIO(j_cur))) - _small(Image.open(io.BytesIO(j_prev)))).mean())\n"
        "                self.calm_tail_samples = self.calm_tail_samples + 1 if tail_m < FROZEN_EPS else max(0, self.calm_tail_samples - 1)\n"
        "        self.prev_small = small\n"
        "        skey = _screen_key(small)\n"
        "        self.skey_hist.append(skey)\n",
        1,
    ),
    (
        "c13_step_stale_scene_and_ctl_resume",
        "        self._update_crop(frame, W, H)\n"
        "        if delta > BIG_CHANGE:\n"
        "            self.coach_reply_can_act = False\n"
        "            if self.frames and self.steps > 2:\n"
        "                self.big_before = (self.frames[-1][0], self.frames[-1][1], el)   # the screen just before a scene change\n",
        "        self._update_crop(frame, W, H)\n"
        "        if (V6_CTL_RESUME and delta > BIG_CHANGE and _pre_small is not None\n"
        "                and self.ctl is not None and self.ctl.on):\n"
        "            self.scene_pre_small = _pre_small\n"
        "            V6_STATS['ctl_scene_stop'] += 1\n"
        "        if delta > BIG_CHANGE:\n"
        "            self.coach_reply_can_act = False\n"
        "            self.act_prev = None\n"
        "            if self.pending_plan is not None:\n"
        "                self.plan_stale_scene = True\n"
        "            if self.frames and self.steps > 2:\n"
        "                self.big_before = (self.frames[-1][0], self.frames[-1][1], el)   # the screen just before a scene change\n",
        1,
    ),
    (
        "c13_need_plan_and_resume",
        "        need_plan = (since is None or since >= (CTL_PLAN_EVERY_S if self.ctl is not None and self.ctl.on\n"
        "                                               else T('PLAN_EVERY_S'))\n"
        "                     or (self.frozen >= 3 and since >= T('PLAN_MIN_GAP_S'))\n"
        "                     or (delta > BIG_CHANGE and since >= T('PLAN_MIN_GAP_S'))\n"
        "                     or (self._looping() and since >= T('PLAN_MIN_GAP_S')))\n"
        "\n"
        "        if self.pending_plan is not None:\n"
        "            fut, fut_epoch = self.pending_plan\n"
        "            if fut.done():\n"
        "                try:\n"
        "                    advice = fut.result()\n"
        "                except Exception as e:\n"
        "                    print('coach error:', repr(e)[:200])\n"
        "                    advice = ''\n"
        "                self.pending_plan = None\n"
        "                if fut_epoch == self.game_epoch and advice and self.plan_t is not None and el - self.plan_t <= COACH_STALE_S:\n"
        "                    self._read_advice(advice, self.plan_t, allow_actions=self.coach_reply_can_act)\n"
        "        if self.turn_hold and not (self.ctl is not None and self.ctl.on):\n"
        "            # turns: ask again once the coach's move has played and the screen has settled\n"
        "            need_plan = (self.turn_ops is None and self.turn_until is not None and el >= self.turn_until\n"
        "                         and (self.turn_still >= 3 or el >= self.turn_until + TURN_SETTLE_MAX_S))\n"
        "        if need_plan and self.pending_plan is None and BACKGROUND_COACH.available():\n"
        "            self.coach_reply_can_act = True\n"
        "            self.pending_plan = (BACKGROUND_COACH.start(self._plan_request(info, el, refused)), self.game_epoch)\n"
        "            self.plan_t = el\n"
        "\n"
        "        # The coach's controller plays every grid point between model replies (variant C).\n"
        "        if self.ctl is not None and self.ctl.on:\n",
        "        need_plan = (since is None or since >= (CTL_PLAN_EVERY_S if self.ctl is not None and self.ctl.on\n"
        "                                               else T('PLAN_EVERY_S'))\n"
        "                     or self.plan_stale_scene\n"
        "                     or (self.frozen >= 3 and since >= T('PLAN_MIN_GAP_S'))\n"
        "                     or (delta > BIG_CHANGE and since >= T('PLAN_MIN_GAP_S'))\n"
        "                     or (self._looping() and since >= T('PLAN_MIN_GAP_S')))\n"
        "\n"
        "        if self.pending_plan is not None:\n"
        "            fut, fut_epoch = self.pending_plan\n"
        "            if fut.done():\n"
        "                try:\n"
        "                    advice = fut.result()\n"
        "                except Exception as e:\n"
        "                    print('coach error:', repr(e)[:200])\n"
        "                    advice = ''\n"
        "                self.pending_plan = None\n"
        "                if fut_epoch == self.game_epoch and advice and self.plan_t is not None and el - self.plan_t <= COACH_STALE_S:\n"
        "                    self._read_advice(advice, self.plan_t, allow_actions=self.coach_reply_can_act)\n"
        "        still_req = 2 if V6_TURNS_V3 else 3\n"
        "        if self.turn_hold and not (self.ctl is not None and self.ctl.on):\n"
        "            # turns: ask again once the coach's move has played and the screen has settled (or bail if live)\n"
        "            need_plan = (self.turn_ops is None and self.turn_until is not None and el >= self.turn_until\n"
        "                         and (self.turn_still >= still_req or el >= self.turn_until + TURN_SETTLE_MAX_S\n"
        "                              or (V6_LIVE_BAIL and el >= self.turn_until + 0.5 and active >= 0.015)))\n"
        "        if need_plan and self.pending_plan is None and BACKGROUND_COACH.available():\n"
        "            self.coach_reply_can_act = True\n"
        "            self.plan_stale_scene = False\n"
        "            self.pending_plan = (BACKGROUND_COACH.start(self._plan_request(info, el, refused)), self.game_epoch)\n"
        "            self.plan_t = el\n"
        "            self.coach_request_frame = (el, self.box, small)\n"
        "\n"
        "        if (V6_CTL_RESUME and self.ctl is not None and not self.ctl.on\n"
        "                and self.ctl.stopped == 'scene change' and self.scene_pre_small is not None\n"
        "                and 0.4 <= el - self.ctl.stop_t <= 10.0 and delta <= BIG_CHANGE and not self.turn_hold\n"
        "                and float(np.abs(small - self.scene_pre_small).mean()) < 0.5 * BIG_CHANGE):\n"
        "            self.ctl.on, self.ctl.still = True, 0\n"
        "            self.ctl.renewed = max(self.ctl.renewed, el - CTL_MAX_S + 10.0)\n"
        "            self.ctl_cur = self.ctl_prev = None\n"
        "            self.scene_pre_small = None\n"
        "            self.ctl_events.append(f'auto-resume {el:.1f}s')\n"
        "            V6_STATS['ctl_resume'] += 1\n"
        "\n"
        "        # The coach's controller plays every grid point between model replies (variant C).\n"
        "        if self.ctl is not None and self.ctl.on:\n",
        1,
    ),
    (
        "c13_v43_turn_wait",
        "            else:\n"
        "                if self.turn_until is not None and el >= self.turn_until + TURN_QUIET_S:\n"
        "                    self.turn_live = max(self.turn_live, active)\n"
        "                self.mode = 'turn-wait'\n"
        "                return Action('skip'), 0.0\n",
        "            else:\n"
        "                if self.turn_until is not None and el >= self.turn_until + 0.6:\n"
        "                    if el >= self.turn_until + TURN_QUIET_S:\n"
        "                        self.turn_live = max(self.turn_live, active)\n"
        "                    self.turn_live_frames = self.turn_live_frames + 1 if delta >= 0.012 else 0\n"
        "                    if self.turn_live_frames >= TURN_LIVE_FRAMES or (active >= TURN_LIVE_EPS and self.idle_live_streak >= 2):\n"
        "                        self.turn_live_prev = max(self.turn_live_prev, active)\n"
        "                        self.turn_hold, self.turn_ops, self.turn_until = False, None, None\n"
        "                        self.turn_live_frames = 0\n"
        "                        self.plan_t = min(self.plan_t or el, el - T('PLAN_MIN_GAP_S'))\n"
        "                        self.mode = 'turn-abort'\n"
        "                        V6_STATS['turn_abort'] += 1\n"
        "                        return Action('skip'), 0.0\n"
        "                else:\n"
        "                    self.turn_live_frames = 0\n"
        "                if self.turn_hold:\n"
        "                    self.mode = 'turn-wait'\n"
        "                    return Action('skip'), 0.0\n",
        1,
    ),
    (
        "c13_stall_and_ladder",
        "        if (self.frozen >= UNSTICK_AFTER and self.frozen % 2 == 0\n"
        "                and (coach_reads_menu(self.notes) or (self.frozen >= 60 and self.frozen % 8 == 0))):\n"
        "            self.mode = 'unstick'\n"
        "            text = UNSTICK[self.unstick_i % len(UNSTICK)]\n"
        "            self.unstick_i += 1\n"
        "        else:\n"
        "            self.mode = 'act'\n"
        "            img = self._view(frame)\n"
        "            try:\n"
        "                text = MANAGER.generate(SYSTEM_ACT, [img], self._act_prompt(info, el, refused, skey), '',\n"
        "                                        T('ACT_MAX_TOKENS'), 'line')\n"
        "            except Exception as e:\n"
        "                print('actor error:', repr(e)[:160])\n"
        "                text = ''\n",
        "        if V6_STALL_ACT and not refused and (self.frozen >= 3 or self._looping()):\n"
        "            move = self._take_stall_command(el, small, skey)\n"
        "            if move:\n"
        "                self.mode = 'coach-act'\n"
        "                V6_STATS['stall_act'] += 1\n"
        "                return self._send(move, W, H, el, skey), T('ACT_SECONDS')\n"
        "\n"
        "        if (V6_STUCK_LADDER and self.frozen >= V6_STUCK_REPLIES and self.v6_ladder < V6_STUCK_MAX\n"
        "                and not self.turn_hold and not (self.ctl is not None and self.ctl.on)):\n"
        "            ladder = list(UNSTICK) + ['tap r', 'click 500 500; tap Enter', 'tap Enter; tap Space']\n"
        "            used = self.v6_used.setdefault(skey, set())\n"
        "            dead = self.noop.get(skey) or set()\n"
        "            picked = None\n"
        "            for j in range(len(ladder)):\n"
        "                cand = ladder[(self.unstick_i + j) % len(ladder)]\n"
        "                if cand not in used and cand not in dead:\n"
        "                    used.add(cand)\n"
        "                    self.unstick_i += j + 1\n"
        "                    picked = cand\n"
        "                    break\n"
        "            if picked:\n"
        "                self.mode = 'ladder'\n"
        "                self.v6_ladder += 1\n"
        "                V6_STATS['ladder'] += 1\n"
        "                return self._send(parse_program(picked), W, H, el, skey), T('ACT_SECONDS')\n"
        "\n"
        "        if (self.frozen >= UNSTICK_AFTER and self.frozen % 2 == 0\n"
        "                and (coach_reads_menu(self.notes) or (self.frozen >= 60 and self.frozen % 8 == 0))):\n"
        "            self.mode = 'unstick'\n"
        "            text = UNSTICK[self.unstick_i % len(UNSTICK)]\n"
        "            self.unstick_i += 1\n"
        "        else:\n"
        "            self.mode = 'act'\n"
        "            img = self._view(frame)\n"
        "            pref, prev_age, pa = [], None, getattr(self, 'act_prev', None)\n"
        "            if V6_ACT_PREV and pa is not None and 0.0 < el - pa[0] <= PREV_MAX_AGE_S:\n"
        "                try:\n"
        "                    pim = self._view(Image.open(io.BytesIO(pa[1])).convert('RGB'))\n"
        "                    pim.thumbnail((PREV_SIDE, PREV_SIDE))\n"
        "                    pref, prev_age = [pim], el - pa[0]\n"
        "                except Exception:\n"
        "                    pref, prev_age = [], None\n"
        "            self.act_prev = (el, obs.image)\n"
        "            try:\n"
        "                imgs, prompt = [img], self._act_prompt(info, el, refused, skey, prev_age)\n"
        "                if V6_STALL_FRAME and prev_age is None:\n"
        "                    imgs, prompt = self._stall_inputs(img, el, refused, prompt)\n"
        "                text = MANAGER.generate(SYSTEM_ACT, pref + imgs, prompt, '', T('ACT_MAX_TOKENS'), 'line')\n"
        "            except Exception as e:\n"
        "                print('actor error:', repr(e)[:160])\n"
        "                text = ''\n",
        1,
    ),
    (
        "c13_send_compile_turn",
        "        action = comp.compile(ops, self.use_sequence)\n"
        "        self.last_prog_s = comp.committed_ms / 1000.0\n"
        "        self.pointer = (comp.px, comp.py)\n"
        "        self.last_tool = action.tool\n"
        "        cmd = fmt_program(ops) or 'skip'\n"
        "        self.last_action = f'[{self.mode}] {cmd}'\n"
        "        entry = {'t': el, 'cmd': cmd, 'change': None, 'active': 0.0, 'key': skey if ops else None,\n"
        "                 'ops': ops if self.mode in ('act', 'repeat') and ops else None,\n"
        "                 'commit': min(comp.committed_ms / 1000.0, COMMIT_MAX_S) if action.tool == 'sequence' else 0.0}\n",
        "        action = comp.compile(ops, self.use_sequence, turn_mode=(self.mode == 'turn'))\n"
        "        self.last_prog_s = comp.committed_ms / 1000.0\n"
        "        self.pointer = (comp.px, comp.py)\n"
        "        self.last_tool = action.tool\n"
        "        cmd = fmt_program(ops) or 'skip'\n"
        "        self.last_action = f'[{self.mode}] {cmd}'\n"
        "        entry = {'t': el, 'cmd': cmd, 'change': None, 'active': 0.0, 'key': skey if ops else None,\n"
        "                 'ops': ops if self.mode in ('act', 'repeat') and ops else None,\n"
        "                 'commit': (min(comp.committed_ms / 1000.0, 2.5 if action.tool == 'drag' else COMMIT_MAX_S)\n"
        "                            if action.tool in ('sequence', 'drag') and comp.committed_ms > 0 else 0.0)}\n",
        1,
    ),
    (
        "c13_view_debug_overlay",
        "    def _view(self, frame):\n"
        "        \"\"\"What the model sees: the game area (or the whole frame), at least UPSCALE_TO px, grid on top.\"\"\"\n"
        "        im = frame.crop(self.fbox) if self.fbox else frame.copy()\n"
        "        side = max(im.size)\n"
        "        if side < UPSCALE_TO:\n"
        "            k = min(3, -(-UPSCALE_TO // side))\n"
        "            im = im.resize((im.size[0] * k, im.size[1] * k), Image.NEAREST)\n"
        "        im.thumbnail((IMG_SIDE, IMG_SIDE))\n"
        "        self.view_box = self.box\n"
        "        return grid_overlay(im) if GRID_OVERLAY else im\n",
        "    def _view(self, frame, debug_seen=None):\n"
        "        \"\"\"What the model sees: the game area (or the whole frame), at least UPSCALE_TO px, grid on top.\"\"\"\n"
        "        im = frame.crop(self.fbox) if self.fbox else frame.copy()\n"
        "        side = max(im.size)\n"
        "        if side < UPSCALE_TO:\n"
        "            k = min(3, -(-UPSCALE_TO // side))\n"
        "            im = im.resize((im.size[0] * k, im.size[1] * k), Image.NEAREST)\n"
        "        im.thumbnail((IMG_SIDE, IMG_SIDE))\n"
        "        self.view_box = self.box\n"
        "        if debug_seen:\n"
        "            im = ctl_debug_overlay(im, debug_seen)\n"
        "        return grid_overlay(im) if GRID_OVERLAY else im\n"
        "\n"
        "    def _ctl_needs_debug(self):\n"
        "        \"\"\"Only draw visual debug boxes on NOW when the controller has errors, stalls, or missed queries.\"\"\"\n"
        "        c = self.ctl\n"
        "        if c is None or not c.last_seen:\n"
        "            return False\n"
        "        if c.errors > 0 or c.still >= 4 or not c.on:\n"
        "            return True\n"
        "        return any(q[0] in ('find', 'template') and not blobs for q, blobs in c.last_seen.items())\n",
        1,
    ),
    (
        "c13_looping_cycle",
        "    def _looping(self):\n"
        "        if len(self.log) < 4:\n"
        "            return False\n"
        "        last = list(self.log)[-4:]\n"
        "        same = len({e['cmd'] for e in last}) == 1\n"
        "        changes = [e['change'] for e in last if e['change'] is not None]\n"
        "        return same and bool(changes) and max(changes) < 0.02\n",
        "    def _looping(self):\n"
        "        if len(self.log) >= 4:\n"
        "            last = list(self.log)[-4:]\n"
        "            same = len({e['cmd'] for e in last}) == 1\n"
        "            changes = [e['change'] for e in last if e['change'] is not None]\n"
        "            if same and bool(changes) and max(changes) < 0.02:\n"
        "                return True\n"
        "        if V6_CYCLE_LOOP and len(self.log) >= 6:\n"
        "            tail6 = list(self.log)[-6:]\n"
        "            if all(e['change'] is not None and e['active'] < 0.03 for e in tail6):\n"
        "                cmds = [e['cmd'] for e in tail6]\n"
        "                if len(set(cmds)) <= 2 and cmds[0] == cmds[2] == cmds[4] and cmds[1] == cmds[3] == cmds[5]:\n"
        "                    return True\n"
        "        if V6_CYCLE_LOOP and len(self.skey_hist) >= 6:\n"
        "            ks = list(self.skey_hist)[-6:]\n"
        "            if ((ks[0] == ks[2] == ks[4] and ks[1] == ks[3] == ks[5] and ks[0] != ks[1])\n"
        "                    or (ks[0] == ks[3] and ks[1] == ks[4] and ks[2] == ks[5] and len(set(ks[:3])) >= 2)):\n"
        "                return True\n"
        "        return False\n",
        1,
    ),
    (
        "c13_warnings_time_stall_helpers",
        "    def _warnings(self, refused, skey):\n"
        "        w = []\n"
        "        if refused:\n"
        "            w.append(f'The game refused your previous input: {refused}')\n"
        "        if self.frozen >= 3:\n"
        "            w.append(f'The screen has not changed for {self.frozen} replies: your inputs are not working. '\n"
        "                     'Try something different (click a visible button, Enter, Space, other keys).')\n"
        "        if self._looping():\n"
        "            w.append('You repeated the same input 4 times with almost no effect. Change it.')\n"
        "        dead = sorted(self.noop.get(skey, ()))[:5]\n"
        "        if dead:\n"
        "            w.append('On this screen these inputs did nothing: ' + ' | '.join(d[:60] for d in dead))\n"
        "        return '\\n'.join(w)\n"
        "\n"
        "    def _time(self, info, el):\n"
        "        rem = info.get('remaining_s')\n"
        "        return f'Game time: {el:.0f} s played' + (f', {float(rem):.0f} s left.' if rem is not None else '.')\n"
        "\n"
        "    def _act_prompt(self, info, el, refused, skey):\n"
        "        text = [self._brief(info), self._time(info, el)]\n"
        "        if self.notes:\n"
        "            text.append('NOTES from your coach:\\n' + self.notes)\n"
        "        text.append('Recent inputs (oldest first):\\n' + self._log_text(4))\n",
        "    def _warnings(self, refused, skey):\n"
        "        w = []\n"
        "        if refused:\n"
        "            w.append(f'The game refused your previous input: {refused}')\n"
        "        if self.frozen >= 3:\n"
        "            w.append(f'The screen has not changed for {self.frozen} replies: your inputs are not working. '\n"
        "                     'Try something different (click a visible button, Enter, Space, other keys).')\n"
        "        if self._looping():\n"
        "            w.append('You are stuck in a repeating input or 2-3 state visual loop with little effect. Break the cycle.')\n"
        "        el = float(getattr(self, 'last_elapsed', 0.0) or 0.0)\n"
        "        if V6_STAGNATION and self.best_score_val is not None and not self.turn_hold and el - self.best_score_t >= V6_STAGNANT_S:\n"
        "            w.append(f'Your best score has not risen for {el - self.best_score_t:.0f} s '\n"
        "                     f'(best {self.best_score_val:g} at {self.best_score_t:.0f} s). Try a genuinely different tactic, panel, upgrade, or restart.')\n"
        "        dead = sorted(self.noop.get(skey, ()))[:5]\n"
        "        if dead:\n"
        "            w.append('On this screen these inputs did nothing: ' + ' | '.join(d[:60] for d in dead))\n"
        "        return '\\n'.join(w)\n"
        "\n"
        "    def _time(self, info, el):\n"
        "        rem = info.get('remaining_s')\n"
        "        base = f'Game time: {el:.0f} s played' + (f', {float(rem):.0f} s left.' if rem is not None else '.')\n"
        "        if rem is not None and float(rem) <= V6_ENDGAME_S:\n"
        "            base += (f' Only {float(rem):.0f} s left, and the score is the best value reached: '\n"
        "                     'stop slow setup and take high-reward risks now (next level, bigger combo, or fast restart).')\n"
        "        return base\n"
        "\n"
        "    def _take_stall_command(self, elapsed, screen, screen_key):\n"
        "        suggestion, self.fresh_coach_move = self.fresh_coach_move, None\n"
        "        if suggestion is None:\n"
        "            return None\n"
        "        (sent, crop, reference), move = suggestion\n"
        "        if (not 0 <= elapsed - sent <= 12 or crop != self.box or reference.shape != screen.shape\n"
        "                or float(np.abs(reference - screen).mean()) >= 0.008\n"
        "                or fmt_program(move) in self.noop.get(screen_key, ())):\n"
        "            return None\n"
        "        return move\n"
        "\n"
        "    def _stall_inputs(self, current, el, refused, prompt):\n"
        "        if (refused or not (self.frozen >= 3 or self._looping()) or coach_reads_menu(self.notes)\n"
        "                or el - self.last_stall_frame_at < 5.0):\n"
        "            return [current], prompt\n"
        "        earlier = next(((t, j) for t, j in reversed(self.frames) if 1.5 <= el - t <= 5.0), None)\n"
        "        if earlier is None:\n"
        "            return [current], prompt\n"
        "        try:\n"
        "            t, jpeg = earlier\n"
        "            previous = Image.open(io.BytesIO(jpeg)).convert('RGB')\n"
        "            if self.fbox is not None:\n"
        "                previous = previous.crop(self.fbox)\n"
        "            previous.thumbnail((384, 384))\n"
        "            self.last_stall_frame_at = el\n"
        "            V6_STATS['stall_frame'] += 1\n"
        "            hint = (f'First image: {el - t:.1f} s ago. Second image: NOW. Use the second image for '\n"
        "                    'coordinates. Compare your last inputs with what visibly changed.')\n"
        "            return [previous, current], hint + '\\n' + prompt\n"
        "        except Exception:\n"
        "            return [current], prompt\n"
        "\n"
        "    def _act_prompt(self, info, el, refused, skey, prev_age=None):\n"
        "        text = [self._brief(info), self._time(info, el)]\n"
        "        if self.notes:\n"
        "            text.append('NOTES from your coach:\\n' + self.notes)\n"
        "        if V6_REFLECT and self.reflections:\n"
        "            text.append('LESSONS from earlier failed tries in this game (apply the change): '\n"
        "                        + ' | '.join(r for _, r in self.reflections))\n"
        "        text.append('Recent inputs (oldest first):\\n' + self._log_text(4))\n",
        1,
    ),
    (
        "c13_act_prompt_tail",
        "        text.append('The screenshot is NOW. Your commands:')\n",
        "        if prev_age is not None:\n"
        "            text.append(f'Two screenshots: the first (smaller) was at your previous reply ({prev_age:.1f} s ago), '\n"
        "                        'before your last commands ran; the second is NOW. Use the second for coordinates; '\n"
        "                        'compare what changed (movement, pickup, UI). Your commands for NOW:')\n"
        "        else:\n"
        "            text.append('The screenshot is NOW. Your commands:')\n",
        1,
    ),
    (
        "c13_plan_request_v6",
        "    def _plan_request(self, info, el, refused):\n"
        "        imgs = self._plan_images(el)\n"
        "        if self.convo.turns:\n"
        "            imgs = imgs[-2:]      # earlier screenshots are already in the conversation\n"
        "        text = ([] if self.convo.turns else [self._brief(info)]) + [self._time(info, el)]\n"
        "        if self.convo.turns:\n"
        "            pass                  # the conversation holds the coach's earlier replies\n"
        "        elif self.journal:\n"
        "            text.append(self._journal_text(el))\n"
        "        elif self.notes:\n"
        "            text.append('Your previous notes:\\n' + self.notes)\n"
        "        if self.scores:\n"
        "            text.append('Score readings so far: ' + ', '.join(f'{t:.0f}s: {s}' for t, s in self.scores))\n"
        "        text.append('Recent inputs (oldest first):\\n' + self._log_text(8))\n"
        "        w = self._warnings(refused, _screen_key(self.prev_small))\n"
        "        if w:\n"
        "            text.append('WARNING: ' + w)\n"
        "        if self.turn_hold:\n"
        "            t = (f'MODE turns: only your ACT lines play ({self.turn_moves} moves so far); nothing else touched '\n"
        "                 'the game since your last reply.')\n"
        "            if self.turn_live_prev >= TURN_LIVE_EPS:\n"
        "                t += (f' But with no input the screen kept changing by itself (up to '\n"
        "                      f'{100 * self.turn_live_prev:.1f}% a step): if things move on their own, the game is live.')\n"
        "            text.append(t)\n"
        "        text.append(self._ctl_brief(el))\n"
        "        bb = self.big_before\n"
        "        if bb is not None and (self.plan_t is None or bb[2] > self.plan_t):\n"
        "            if all(abs(t - bb[0]) > 0.5 for t, _ in imgs):\n"
        "                try:\n"
        "                    imgs = [(bb[0], self._view(Image.open(io.BytesIO(bb[1])).convert('RGB')))] + imgs\n"
        "                    text.append(f'The screen changed completely at t={bb[2]:.0f}s (a game over, a new level or a '\n"
        "                                f'menu?). The FIRST image is the screen just before that, at t={bb[0]:.0f}s: '\n"
        "                                'check it for what happened - what ended the run, or what was completed.')\n"
        "                except Exception as e:\n"
        "                    print('death frame error:', repr(e)[:120])\n"
        "            self.big_before = None\n"
        "        ages = ', '.join(f'{el - t:.0f} s ago' for t, _ in imgs[:-1])\n"
        "        diff = self._diff_image(imgs[-2][1], imgs[-1][1]) if len(imgs) >= 2 else None\n"
        "        if diff is not None:\n"
        "            text.append(f'Screenshots: {ages + \", \" if ages else \"\"}and NOW, then a CHANGES image: the pixels '\n"
        "                        'that changed from the screenshot before NOW to NOW in their own colours, everything '\n"
        "                        'unchanged dark grey.')\n"
        "            imgs = imgs + [(el, diff)]\n"
        "        else:\n"
        "            text.append(f'Screenshots: {ages + \", \" if ages else \"\"}and NOW (last).'\n"
        "                        + (' Nothing changed between the last two.' if len(imgs) >= 2 else ''))\n"
        "        self._convo_trim(info, el)\n"
        "        return (SYSTEM_PLAN, [im for _, im in imgs], '\\n'.join(text), 'SCREEN:', T('PLAN_MAX_TOKENS'), 'plan',\n"
        "                None, self.convo)\n",
        "    def _plan_request(self, info, el, refused):\n"
        "        self.ctl_plan_view = self.ctl_vnow\n"
        "        imgs = self._plan_images(el)\n"
        "        if self.convo.turns:\n"
        "            imgs = imgs[-2:]      # earlier screenshots are already in the conversation\n"
        "        text = ([] if self.convo.turns else [self._brief(info)]) + [self._time(info, el)]\n"
        "        if self.convo.turns:\n"
        "            pass                  # the conversation holds the coach's earlier replies\n"
        "        elif self.journal:\n"
        "            text.append(self._journal_text(el))\n"
        "        elif self.notes:\n"
        "            text.append('Your previous notes:\\n' + self.notes)\n"
        "        if self.scores:\n"
        "            text.append('Score readings so far: ' + ', '.join(f'{t:.0f}s: {s}' for t, s in self.scores))\n"
        "        if V6_REFLECT and self.reflections and (self.reflect_dirty or not self.convo.turns\n"
        "                                              or self.convo.tokens >= CONVO_TRIM_AT):\n"
        "            text.append('LESSONS from earlier failed tries in this game (keep applying the change):\\n'\n"
        "                        + '\\n'.join(f'- {r}' for _, r in self.reflections))\n"
        "            self.reflect_dirty = False\n"
        "        text.append('Recent inputs (oldest first):\\n' + self._log_text(8))\n"
        "        w = self._warnings(refused, _screen_key(self.prev_small))\n"
        "        if w:\n"
        "            text.append('WARNING: ' + w)\n"
        "        if self.turn_hold:\n"
        "            t = (f'MODE turns: only your ACT lines play ({self.turn_moves} moves so far); nothing else touched '\n"
        "                 'the game since your last reply.')\n"
        "            if self.turn_live_prev >= TURN_LIVE_EPS:\n"
        "                t += (f' But with no input the screen kept changing by itself (up to '\n"
        "                      f'{100 * self.turn_live_prev:.1f}% a step): if things move on their own, the game is live.')\n"
        "            text.append(t)\n"
        "        text.append(self._ctl_brief(el))\n"
        "        if V6_DEATH_LEARNED:\n"
        "            _scr = next((l for l in (self.notes or '').splitlines() if l.upper().startswith('SCREEN')), '')\n"
        "            if _scr and _V6_DEATH_RE.search(_scr):\n"
        "                text.append('If the run just ended (game over, lost life, reset or failed level), write in '\n"
        "                            'REFLECT and LEARNED what ended it and the ONE concrete change to apply on retry.')\n"
        "        bb = self.big_before\n"
        "        scene_changed = bb is not None and (self.plan_t is None or bb[2] > self.plan_t)\n"
        "        if scene_changed:\n"
        "            if all(abs(t - bb[0]) > 0.5 for t, _ in imgs):\n"
        "                try:\n"
        "                    imgs = [(bb[0], self._view(Image.open(io.BytesIO(bb[1])).convert('RGB')))] + imgs\n"
        "                    text.append(f'The screen changed completely at t={bb[2]:.0f}s (a game over, a new level or a '\n"
        "                                f'menu?). The FIRST image is the screen just before that, at t={bb[0]:.0f}s: '\n"
        "                                'check it for what happened - what ended the run, or what was completed.'\n"
        "                                + (' If the run ended, fill REFLECT.' if V6_REFLECT else ''))\n"
        "                except Exception as e:\n"
        "                    print('death frame error:', repr(e)[:120])\n"
        "            self.big_before = None\n"
        "        routine_turn = (self.turn_hold and self.turn_moves > 0 and self.convo.turns > 0\n"
        "                        and not w and not scene_changed and self.turn_live < TURN_LIVE_EPS\n"
        "                        and getattr(self.convo, 'budget_headroom', True))\n"
        "        healthy_ctl = (self.ctl is not None and self.ctl.on and self.ctl.n >= 8 and self.ctl.errors == 0\n"
        "                       and not w and not scene_changed and self.convo.turns > 0\n"
        "                       and getattr(self.convo, 'budget_headroom', True))\n"
        "        budget = COACH_THINK_FAST if (routine_turn or healthy_ctl) else None\n"
        "        ages = ', '.join(f'{el - t:.0f} s ago' for t, _ in imgs[:-1])\n"
        "        diff = self._diff_image(imgs[-2][1], imgs[-1][1]) if len(imgs) >= 2 else None\n"
        "        if diff is not None:\n"
        "            text.append(f'Screenshots: {ages + \", \" if ages else \"\"}and NOW, then a CHANGES image: the pixels '\n"
        "                        'that changed from the screenshot before NOW to NOW in their own colours, everything '\n"
        "                        'unchanged dark grey.')\n"
        "            imgs = imgs + [(el, diff)]\n"
        "        else:\n"
        "            text.append(f'Screenshots: {ages + \", \" if ages else \"\"}and NOW (last).'\n"
        "                        + (' Nothing changed between the last two.' if len(imgs) >= 2 else ''))\n"
        "        self._convo_trim(info, el)\n"
        "        sys_p = SYSTEM_PLAN_REFLECT if V6_REFLECT else SYSTEM_PLAN\n"
        "        return (sys_p, [im for _, im in imgs], '\\n'.join(text), 'SCREEN:', T('PLAN_MAX_TOKENS'), 'plan',\n"
        "                budget, self.convo)\n",
        1,
    ),
    (
        "c13_turn_advice_v6",
        "    def _turn_advice(self, fields):\n"
        "        \"\"\"MODE: turns -> the coach's ACT is the only input until its next reply (turn-based games).\"\"\"\n"
        "        mode = re.sub(r'[^a-z]', ' ', fields.get('MODE', '').lower()).split()\n"
        "        ops = parse_program('ACT: ' + fields['ACT']) if fields.get('ACT') else []\n"
        "        busy = self.ctl is not None and self.ctl.on\n"
        "        self.turn_live_prev, self.turn_live = self.turn_live, 0.0\n"
        "        # gwu-1: the coach took 2048 for a turn game (15 moves in 4 min, 620 points against 3268 live);\n"
        "        # the actor's harm in turn games came from blind clicks and drags, so turns needs a mouse move\n"
        "        mouse = any(o.get('op') in ('click', 'clicks', 'drag') or (o.get('op') == 'hold' and o.get('buttons'))\n"
        "                    for o in ops)\n"
        "        if mode and mode[0].startswith('turn') and ops and mouse and not busy:\n"
        "            self.turn_hold, self.turn_ops, self.turn_until = True, ops, None\n"
        "            self.turn_t = self.last_elapsed\n"
        "        else:\n"
        "            self.turn_hold, self.turn_ops, self.turn_until = False, None, None\n",
        "    def _turn_advice(self, fields):\n"
        "        \"\"\"MODE: turns -> the coach's ACT is the only input until its next reply (turn-based games).\"\"\"\n"
        "        mode = re.sub(r'[^a-z]', ' ', fields.get('MODE', '').lower()).split()\n"
        "        ops = parse_program('ACT: ' + fields['ACT']) if fields.get('ACT') else []\n"
        "        busy = self.ctl is not None and self.ctl.on\n"
        "        self.turn_live_prev, self.turn_live = self.turn_live, 0.0\n"
        "        self.turn_live_frames = 0\n"
        "        mouse = any(o.get('op') in ('click', 'clicks', 'drag') or (o.get('op') == 'hold' and o.get('buttons'))\n"
        "                    for o in ops)\n"
        "        kb_tap = all(o.get('op') in ('tap', 'wait') for o in ops)\n"
        "        ctx = ((self.desc or '') + ' ' + self.notes).lower()\n"
        "        turn_cue = bool(re.search(r'\\b(turn[- ]?based|roguelike|sokoban|turn[- ]?grid|steps?\\s*left|moves?\\s*left|\\d+\\s+moves)\\b', ctx))\n"
        "        rush = bool(re.search(r'\\b(2048|merge|combine|slide\\s*tiles|runner|platform|shoot|dodge|rac(?:e|ing)|catch|arcade|rhythm|collect|avoid|survive|real[- ]?time|timer)\\b', ctx))\n"
        "        world_calm = (self.idle_live_streak == 0 and self.turn_live_prev < TURN_LIVE_EPS\n"
        "                      and (self.idle_samples >= 3 or self.calm_tail_samples >= 3))\n"
        "        allow_kb_turn = kb_tap and turn_cue and not rush and world_calm\n"
        "        live = (self.turn_live_prev >= TURN_LIVE_EPS)\n"
        "        if mode and mode[0].startswith('turn') and ops and (mouse or allow_kb_turn) and not busy and not live and self.turn_replays < TURN_REPLAY_MAX:\n"
        "            self.turn_replays += 1\n"
        "            self.turn_hold, self.turn_ops, self.turn_until = True, ops, None\n"
        "            self.turn_t = self.last_elapsed\n"
        "        else:\n"
        "            if not (mode and mode[0].startswith('turn')):\n"
        "                self.turn_replays = 0\n"
        "            self.turn_hold, self.turn_ops, self.turn_until = False, None, None\n",
        1,
    ),
    (
        "c13_read_advice_v6",
        "    def _read_advice(self, out, el, *, allow_actions=True):\n"
        "        fields = {}\n"
        "        for line in out.splitlines():\n"
        "            m = re.match(r'\\s*(SCREEN|SCORE|LEARNED|PLAN|MODE|ACT)\\s*:\\s*(.*)', line)\n"
        "            if m:\n"
        "                fields[m.group(1)] = m.group(2).strip()\n"
        "        notes = [f'{k}: {fields[k][:JOURNAL_NOTE_MAX]}' for k in ('SCREEN', 'LEARNED', 'PLAN') if fields.get(k)]\n"
        "        kept = {k: fields[k][:JOURNAL_FIELD_MAX] for k in ('SCREEN', 'SCORE', 'LEARNED', 'PLAN', 'MODE', 'ACT')\n"
        "                if fields.get(k)}\n"
        "        if kept:\n"
        "            self.journal.append((el, kept))\n"
        "            del self.journal[:-JOURNAL_N]\n"
        "        if notes:\n"
        "            self.notes = '\\n'.join(notes)\n"
        "        if allow_actions:\n"
        "            self._ctl_advice(out)\n"
        "            self._turn_advice(fields)\n"
        "        sc = fields.get('SCORE', '').strip()\n"
        "        if sc and sc != '?':\n"
        "            self.scores.append((el, sc[:24]))\n",
        "    def _read_advice(self, out, el, *, allow_actions=True):\n"
        "        fields = {}\n"
        "        in_fence = False\n"
        "        for line in out.splitlines():\n"
        "            if line.lstrip().startswith('```'):\n"
        "                in_fence = not in_fence\n"
        "                continue\n"
        "            if in_fence:\n"
        "                continue\n"
        "            m = re.match(r'^\\s*(?:[-*•]\\s*|#{1,6}\\s*)?[*_]*(SCREEN|SCORE|LEARNED|REFLECT|PLAN|MODE|ACT)[*_]*\\s*:\\s*[*_`]*\\s*(.*)', line, re.I)\n"
        "            if m:\n"
        "                k = m.group(1).upper()\n"
        "                v = m.group(2).strip().rstrip('*_').strip()\n"
        "                if k == 'MODE':\n"
        "                    v = v.strip('` ').strip()\n"
        "                elif k == 'ACT':\n"
        "                    v = v.strip('`').strip()\n"
        "                fields[k] = v\n"
        "                if k not in ('SCREEN', 'SCORE', 'LEARNED', 'PLAN', 'MODE', 'ACT'):\n"
        "                    pass\n"
        "        rf = fields.pop('REFLECT', '').strip().strip('\"\\'')\n"
        "        if V6_REFLECT and rf and not re.match(r'(?i)^(none|n/?a|-|no\\b|nothing)', rf):\n"
        "            rf = rf[:V6_REFLECT_MAX]\n"
        "            if all(rf != r for _, r in self.reflections):\n"
        "                self.reflections.append((el, rf))\n"
        "                self.reflect_dirty = True\n"
        "                V6_STATS['reflect'] += 1\n"
        "        notes = [f'{k}: {fields[k][:JOURNAL_NOTE_MAX]}' for k in ('SCREEN', 'LEARNED', 'PLAN') if fields.get(k)]\n"
        "        kept = {k: fields[k][:JOURNAL_FIELD_MAX] for k in ('SCREEN', 'SCORE', 'LEARNED', 'PLAN', 'MODE', 'ACT')\n"
        "                if fields.get(k)}\n"
        "        if kept:\n"
        "            self.journal.append((el, kept))\n"
        "            del self.journal[:-JOURNAL_N]\n"
        "        if notes:\n"
        "            self.notes = '\\n'.join(notes)\n"
        "        if V6_STALL_ACT:\n"
        "            move = parse_program('ACT: ' + fields['ACT']) if fields.get('ACT') else []\n"
        "            self.fresh_coach_move = (self.coach_request_frame, move) if self.coach_request_frame is not None and move else None\n"
        "        if allow_actions:\n"
        "            self._ctl_advice(out)\n"
        "            self._turn_advice(fields)\n"
        "        sc = fields.get('SCORE', '').strip()\n"
        "        if sc and sc != '?':\n"
        "            self.scores.append((el, sc[:24]))\n"
        "            val = _v6_score_num(sc)\n"
        "            if val is not None and (self.best_score_val is None or val > self.best_score_val):\n"
        "                self.best_score_val, self.best_score_str, self.best_score_t = val, sc[:24], el\n",
        1,
    ),
    (
        "c13_ctl_quiet",
        "            elif not text and el - max(c.t0, c.last_t) > 5.0:\n"
        "                why = 'no command for five seconds'\n",
        "            elif not text and el - max(c.t0, c.last_t) > (12.0 if V6_CTL_QUIET else 5.0):\n"
        "                why = 'no command for too long'\n",
        1,
    ),
    (
        "c13_ctl_advice_fence_and_plan_view",
        "    def _ctl_advice(self, out):\n"
        "        \"\"\"The coach's CODE field: none / keep / a new controller.\"\"\"\n"
        "        m = re.search(r'(?im)^[ \\t*#]*CODE[ \\t*]*:', out)\n"
        "        if not m:\n"
        "            return\n"
        "        rest = out[m.end():]\n",
        "    def _ctl_advice(self, out):\n"
        "        \"\"\"The coach's CODE field (or bare fenced `def control(s):`): none / keep / a new controller.\"\"\"\n"
        "        m = re.search(r'(?im)^[ \\t*#]*CODE[ \\t*]*:', out)\n"
        "        if m:\n"
        "            rest = out[m.end():]\n"
        "        elif 'def control' in out:\n"
        "            idx = out.rfind('```')\n"
        "            f_start = out.rfind('```', 0, out.find('def control'))\n"
        "            rest = out[f_start:] if f_start != -1 else out[out.find('def control'):]\n"
        "        else:\n"
        "            return\n",
        1,
    ),
    (
        "c13_ctl_start_plan_view",
        "        self.ctl = Controller(fn, code, el)\n"
        "        self.ctl_note = ''\n",
        "        self.ctl = Controller(fn, code, el)\n"
        "        if self.ctl_plan_view is not None:\n"
        "            self.ctl.mem['_plan_view'] = self.ctl_plan_view\n"
        "        self.ctl_note = ''\n",
        1,
    ),
    (
        "c13_ctl_brief_debug",
        "        if self.ctl is not None:\n"
        "            parts.append('CONTROLLER: ' + self.ctl.status(el) + '\\n' + self.ctl.src)\n",
        "        if self.ctl is not None:\n"
        "            dbg_hdr = (' (debug boxes drawn on NOW: ME=green, F1..=cyan/yellow, T=orange, P/M=red)'\n"
        "                       if self._ctl_needs_debug() else '')\n"
        "            parts.append('CONTROLLER' + dbg_hdr + ': ' + self.ctl.status(el) + '\\n' + self.ctl.src)\n",
        1,
    ),
    (
        "c13_plan_images_debug",
        "        return [(t, self._view(Image.open(io.BytesIO(j)).convert('RGB'))) for t, j in chosen + [now]]\n",
        "        seq = chosen + [now]\n"
        "        seen = self.ctl.last_seen if self._ctl_needs_debug() else None\n"
        "        return [(t, self._view(Image.open(io.BytesIO(j)).convert('RGB'),\n"
        "                               debug_seen=(seen if idx == len(seq) - 1 else None)))\n"
        "                for idx, (t, j) in enumerate(seq)]\n",
        1,
    ),
]

# ------------------------------------------------------------------ Cell 19 patches
CELL19_PATCHES = [
    (
        "c19_imports",
        "from o1_actions import starter_options\n",
        "from o1_actions import InputState, starter_options\n",
        1,
    ),
    (
        "c19_new_game_counter",
        "    def _new_game(self, info):\n"
        "        super()._new_game(info)\n",
        "    def _new_game(self, info):\n"
        "        super()._new_game(info)\n"
        "        self.menu_tries_here, self.menu_was_on = 0, False\n",
        1,
    ),
    (
        "c19_reload_and_start_cap",
        "        restarted = any(d.get('code') in ('reload', 'relaunch') for d in (la.get('dropped') or []))\n"
        "        if restarted or obs.elapsed_s < self.last_elapsed or (obs.elapsed_s == self.last_elapsed and not la and self.steps > 0):\n"
        "            self._new_game(obs.info)\n"
        "        self.last_elapsed = obs.elapsed_s\n"
        "        self.steps += 1\n"
        "        scene = Scene(obs.image)\n"
        "        self.static_steps = self.static_steps + 1 if (self.last_scene is not None and\n"
        "                                                      scene.distance(self.last_scene) < STATIC_DISTANCE) else 0\n"
        "        self.last_scene = scene\n"
        "        self._menu_state(obs, scene)\n"
        "        ctl = getattr(self.gemma, 'ctl', None)\n"
        "        if (self.on_menu and not (ctl is not None and ctl.on) and not getattr(self.gemma, 'turn_hold', False)   # no menu probes while a controller plays\n"
        "                and (obs.elapsed_s <= PROBE_OPEN_S or coach_reads_menu(getattr(self.gemma, 'notes', '')))):\n"
        "            option = self._start_candidate(obs)\n"
        "            if option is not None:\n"
        "                self.previous = option.label\n"
        "                self.step_s = time.time() - began\n"
        "                return self.inputs.play(option, int((obs.info or {}).get('width') or 640), int((obs.info or {}).get('height') or 640), scene, self.world)\n"
        "            if obs.elapsed_s - self.menu_since < START_PATIENCE_S:\n"
        "                self.step_s = time.time() - began\n"
        "                return Action('skip')            # between two candidates: let the last one take effect\n",
        "        restarted = any(d.get('code') in ('reload', 'relaunch') for d in (la.get('dropped') or []))\n"
        "        new_game = obs.elapsed_s < self.last_elapsed or (obs.elapsed_s == self.last_elapsed and not la and self.steps > 0)\n"
        "        if new_game:\n"
        "            self._new_game(obs.info)\n"
        "        elif restarted:\n"
        "            self.inputs = InputState()\n"
        "            self.previous = 'none'\n"
        "            self.static_steps = 0\n"
        "            self.last_scene = None\n"
        "            self.menus = []\n"
        "            self.learned = 0\n"
        "            self.menu_now = None\n"
        "            self.opening = None\n"
        "            self.on_menu = False\n"
        "            self.menu_since = obs.elapsed_s\n"
        "            self.start_index = 0\n"
        "            self.worked = None\n"
        "            self.last_candidate = None\n"
        "            self.menu_tries_here, self.menu_was_on = 0, False\n"
        "            if hasattr(self.gemma, 'on_reload'):\n"
        "                self.gemma.on_reload(obs.elapsed_s)\n"
        "        self.last_elapsed = obs.elapsed_s\n"
        "        self.steps += 1\n"
        "        scene = Scene(obs.image)\n"
        "        self.static_steps = self.static_steps + 1 if (self.last_scene is not None and\n"
        "                                                      scene.distance(self.last_scene) < STATIC_DISTANCE) else 0\n"
        "        self.last_scene = scene\n"
        "        self._menu_state(obs, scene)\n"
        "        ctl = getattr(self.gemma, 'ctl', None)\n"
        "        if self.on_menu and not getattr(self, 'menu_was_on', False):\n"
        "            self.menu_tries_here = 0\n"
        "        self.menu_was_on = self.on_menu\n"
        "        notes = getattr(self.gemma, 'notes', '')\n"
        "        patience = 0.8 if self.worked is not None else 2.2\n"
        "        can_probe = (self.on_menu and not (ctl is not None and ctl.on) and not getattr(self.gemma, 'turn_hold', False)\n"
        "                     and (obs.elapsed_s <= 10.0 or coach_reads_menu(notes))\n"
        "                     and getattr(self, 'menu_tries_here', 0) < (2 if self.worked is not None else 5)\n"
        "                     and obs.elapsed_s - self.menu_since < max(patience, 6.0))\n"
        "        if can_probe:\n"
        "            option = self._start_candidate(obs)\n"
        "            if option is not None:\n"
        "                self.menu_tries_here = getattr(self, 'menu_tries_here', 0) + 1\n"
        "                self.previous = option.label\n"
        "                self.step_s = time.time() - began\n"
        "                return self.inputs.play(option, int((obs.info or {}).get('width') or 640), int((obs.info or {}).get('height') or 640), scene, self.world)\n"
        "            if obs.elapsed_s - self.menu_since < patience:\n"
        "                self.step_s = time.time() - began\n"
        "                return Action('skip')            # between two candidates: let the last one take effect\n",
        1,
    ),
]


def cell_source(cell) -> str:
    src = cell.get("source", "")
    return src if isinstance(src, str) else "".join(src)


def set_source(cell, text: str) -> None:
    cell["source"] = text.splitlines(keepends=True)


def apply_cell_patches(nb: dict, cell_idx: int, patches: list[tuple[str, str, str, int]]) -> list[str]:
    applied = []
    cell = nb["cells"][cell_idx]
    assert cell.get("cell_type") == "code", f"cell {cell_idx} is not code"
    for name, anchor, replacement, expect in patches:
        src = cell_source(cell)
        hits = src.count(anchor)
        if hits != expect:
            raise SystemExit(f"patch {name} (cell {cell_idx}): matched {hits} times, expected {expect}")
        set_source(cell, src.replace(anchor, replacement, 1))
        applied.append(name)
    return applied


def strip_magics(src: str) -> str:
    lines = src.splitlines()
    if lines and lines[0].lstrip().startswith(("%%", "!")):
        first = lines[0].strip()
        if first.startswith("%%writefile"):
            lines = lines[1:]
        elif first.startswith("%%"):
            return ""
    return "\n".join(l for l in lines if not l.lstrip().startswith(("%", "!")))


def validate(nb: dict) -> dict:
    code_cells = 0
    for i, cell in enumerate(nb["cells"]):
        if cell.get("cell_type") != "code":
            continue
        code_cells += 1
        body = strip_magics(cell_source(cell))
        if not body.strip():
            continue
        try:
            ast.parse(body)
        except SyntaxError as e:
            raise SystemExit(f"code cell {i} does not parse: {e}")
    text = json.dumps(nb)
    for marker in ("GGAInferenceServer().run()", "class QwenAgent:", "class Agent(TwoTierAgent):", "def ctl_color_mask"):
        if marker not in text:
            raise SystemExit(f"required marker missing: {marker}")
    return {"cells": len(nb["cells"]), "code_cells": code_cells}


def build_metadata() -> dict:
    base_meta = json.loads((BASE.parent / "kernel-metadata.json").read_text(encoding="utf-8"))
    meta = dict(base_meta)
    meta.update({
        "id": "sonnguyen10/gga-agent-v6-apex",
        "title": "GGA Agent v6 Apex",
        "code_file": "gga-agent-v6-apex.ipynb",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
    })
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="verify committed v6 notebook matches fresh build")
    args = ap.parse_args()

    nb = json.loads(BASE.read_text(encoding="utf-8"))
    original = [cell_source(c) for c in nb["cells"]]

    applied = []
    applied += apply_cell_patches(nb, 10, CELL10_PATCHES)
    applied += apply_cell_patches(nb, 13, CELL13_PATCHES)
    applied += apply_cell_patches(nb, 19, CELL19_PATCHES)

    patched = [cell_source(c) for c in nb["cells"]]
    changed = [i for i in range(len(original)) if patched[i] != original[i]]
    if changed != [10, 13, 19]:
        raise SystemExit(f"expected code cells [10, 13, 19] to change, got {changed}")

    nb["cells"].insert(0, {
        "cell_type": "markdown",
        "metadata": {"arena": "provenance"},
        "source": PROVENANCE.splitlines(keepends=True),
    })
    stats = validate(nb)
    text = json.dumps(nb, indent=1, ensure_ascii=False) + "\n"

    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            raise SystemExit("submissions/v6-apex/gga-agent-v6-apex.ipynb is stale; run python scripts/build_v6_apex.py")
        print("v6-apex notebook is up to date")
        return 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    (OUT_DIR / "kernel-metadata.json").write_text(json.dumps(build_metadata(), indent=2) + "\n", encoding="utf-8")
    (OUT_DIR / "PRIORITY").write_text("1\n", encoding="utf-8")
    summary = {"patches": applied, "changed_code_cells": changed, **stats}
    (OUT_DIR / "build.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
