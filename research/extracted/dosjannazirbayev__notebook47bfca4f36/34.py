if not RERUN:
    # 1. Fast unit verification of all Variant 1 (v32) components before GPU smoke play
    _ua = QwenAgent()
    _ua.coach_request_frame = (10.0, None, np.zeros((54, 96), np.float32))
    _ua._read_advice(
        "SCREEN: Puzzle board with 4 tiles\nSCORE: 120\nLEARNED: Click pairs to clear.\n"
        "REFLECT: cause: misclicked edge; change: aim at tile center\n"
        "PLAN: Click tile A then tile B.\nMODE: turns\nACT: click 320 410; click 610 410\nCODE: none", 10.0)
    assert _ua.turn_hold is True and len(_ua.turn_ops) == 2
    assert len(_ua.reflections) == 1 and 'misclicked edge' in _ua.reflections[0][1]
    assert 'LESSONS from earlier failed tries' in _ua._act_prompt({'description': 'd', 'controls': 'c'}, 11.0, '', 'k')

    # Mouse-guard: keyboard-only ACT stays live even if Coach says MODE: turns (e.g. 2048!)
    _ua._read_advice(
        "SCREEN: 2048 grid\nSCORE: 512\nLEARNED: Arrow keys slide.\nREFLECT: none\n"
        "PLAN: Alternate down/left.\nMODE: turns\nACT: tap ArrowDown; tap ArrowLeft\nCODE: none", 15.0)
    assert _ua.turn_hold is False and _ua.turn_ops is None

    # Sandbox: dict.fromkeys, Point(x,y), helper def, set/str all allowed; class/while blocked
    _src_ok = ctl_source("```python\ndef _clamp_x(v): return max(100, min(900, v))\n"
                         "def control(s):\n    keys = list(dict.fromkeys(['a', 'a', 'w']))\n"
                         "    seen = set(); seen.add('ok'.replace('k', 'K'))\n"
                         "    p = Point(_clamp_x(500), 400)\n    return f'hold {keys[0]}+Mouse {p.x} {p.y}'\n```")
    _fn, _err = ctl_compile(_src_ok)
    assert _fn is not None and not _err, _err
    _fn_bad, _err_bad = ctl_compile("class P: pass\ndef control(s): return ''")
    assert _fn_bad is None and 'ClassDef' in _err_bad

    # Commands: scroll & clear+type
    _ops = parse_program("click 500 500; clear; type HELLO; tap Enter")
    assert [o['op'] for o in _ops] == ['click', 'clear', 'type', 'tap']
    _sops = parse_program("scroll 400 600 -300")
    _tt = ToolTable([{'name': 'scroll', 'parameters': {'properties': {'x': {}, 'y': {}, 'delta_x': {}, 'delta_y': {}}, 'required': ['x', 'y', 'delta_y']}},
                     {'name': 'sequence', 'parameters': {'properties': {'steps': {'maxItems': 200, 'items': {'properties': {'keys': {}, 'buttons': {}, 'x': {}, 'y': {}, 'duration_ms': {}}, 'maximum': 10000}}}}}])
    _act_sc = Compiler(1600, 1000, _tt, None).compile(_sops, True)
    assert _act_sc.tool == 'scroll' and _act_sc.params['delta_y'] == -300
    # v34 checks: native drag, strict score parser, bare code fence parse, skills (dodge/steer/rot_steer), trial rollback
    _tt2 = ToolTable([
        {'name': 'drag', 'parameters': {'properties': {'x': {}, 'y': {}, 'x2': {}, 'y2': {}}}},
        {'name': 'scroll', 'parameters': {'properties': {'x': {}, 'y': {}, 'dy': {}}, 'required': ['x', 'y', 'dy']}},
        {'name': 'sequence', 'parameters': {'properties': {'steps': {'maxItems': 200, 'items': {'properties': {'keys': {}, 'buttons': {}, 'x': {}, 'y': {}, 'duration_ms': {}}, 'maximum': 10000}}}}},
    ])
    _cmp = Compiler(1600, 1000, _tt2, None)
    _ad = _cmp.compile(parse_program('drag 100 500 600 500'), True)
    assert _ad.tool == 'drag' and set(_ad.params) == {'x', 'y', 'x2', 'y2'} and _cmp.committed_ms >= 500
    assert _cmp.single({'op': 'scroll', 'xy': (500, 500), 'dy': 0}) is None
    assert _parse_score_num('Floor: 300, Score: 2') == 2.0
    assert _parse_score_num('Hole 1 of 10, 0 strokes') is None
    assert _parse_score_num('lap 1 fraction, P6/6') is None
    assert _parse_score_num('$1,250') == 1250.0 and _parse_score_num('Wave 4/20') == 4.0
    _img = np.zeros((160, 256, 3), dtype=np.int16)
    _img[70:86, 120:136] = (40, 210, 50)
    _st = CtlState(_img, _img.copy(), {}, 1.0, 1, '')
    assert len(_st.color('green')) == 1 and _st.steer((500, 500), (700, 500)) == 'd'
    assert _st.dodge([(560, 500)], (500, 500), r=150) == 'a'
    assert _st.rot_steer((500, 500), (0, -1), (700, 400)) == 'ArrowUp+ArrowRight'
    _ua.ctl_hist.append((_img, 1.0)); _ua.ctl_hist.append((_img, 1.2))
    _ua._ctl_advice('MODE: live\nACT: hold d\n```python\ndef control(s):\n    return "hold d"\n```')
    assert _ua.ctl is not None and _ua.ctl.on
    _prev_ctl = _ua.ctl
    _ua._ctl_advice('CODE: ```python\ndef control(s):\n    return str(1/0)\n```')
    assert _ua.ctl is _prev_ctl and 'failed pre-flight trial' in _ua.ctl_note
    print('V34_UNIT_CHECKS_OK', flush=True)

    # 2. Live GPU smoke & telemetry check on asteroid_capitalist (generalist path, bypassing sample solver)
    if FULL_COMMIT:
        from gga.game import Game
        from collections import Counter

        assert MANAGER.wait_until(1200), MANAGER.state
        game = Game('asteroid_capitalist')
        pilot = StartStepAgent()
        agent = pilot.gemma
        steps, replies = [], []
        matched = 0
        try:
            game.initialize({'minutes': 1.2})
            tools = game.tools()
            while not game.is_terminal():
                obs = game.get_observation()
                prev = agent.pointer
                old_steps = agent.steps
                action = pilot.step(obs, tools)
                game.handle_tool(action.tool, action.params)
                mode = agent.mode if agent.steps != old_steps else 'opening'
                row = dict(t=obs.elapsed_s, seconds=round(pilot.step_s, 4), mode=mode,
                           command=pilot.previous, tool=action.tool, params=action.params)
                if mode == 'act':
                    ops = parse_program(agent.actor_reply)
                    if ops and action.tool != 'skip':
                        expected = Compiler(obs.info['width'], obs.info['height'], agent.table,
                                            prev, agent.box).compile(ops, agent.use_sequence)
                        valid = (expected.tool, expected.params) == (action.tool, action.params)
                        row.update(response=agent.actor_reply, matched=valid)
                        matched += int(valid)
                if agent.last_coach and (not replies or replies[-1]['text'] != agent.last_coach):
                    replies.append(dict(t=obs.elapsed_s, text=agent.last_coach))
                if matched == 1 and row.get('matched'):
                    Path('first-model-input.jpg').write_bytes(obs.image)
                if mode == 'ctl' and action.tool != 'skip' and not Path('first-controller-input.jpg').exists():
                    Path('first-controller-input.jpg').write_bytes(obs.image)
                steps.append(row)
        finally:
            game.stop()
        normalized = game.get_score()
        raw_score = getattr(game, 'best_value', None)
        summary = dict(
            game='asteroid_capitalist', raw_score=raw_score, normalized_score=normalized,
            decisions=dict(Counter(r['mode'] for r in steps)), matched_actor_actions=matched,
            coach_replies=len(replies), reflections=len(agent.reflections),
            responses_with_function=sum('def control(' in r['text'] for r in replies),
            executed_controller_actions=sum(t['mode'] == 'ctl' and t['tool'] != 'skip' for t in steps),
        )
        Path('game-trace.json').write_text(json.dumps(dict(
            summary=summary, turns=steps, coach=replies, events=agent.ctl_events,
            reflections=list(agent.reflections), server=COACH_STATS), default=str))
        print(summary, flush=True)
        print('coach thinking so far:', COACH_STATS, flush=True)
        assert matched and any('PLAN:' in r['text'] for r in replies), summary

        # 3. Quick sample solver dispatch sanity check on off_line (3s)
        d_agent = Agent()
        g2 = Game('off_line')
        d_steps = 0
        try:
            g2.initialize({'minutes': 0.05})
            t2 = g2.tools()
            while not g2.is_terminal():
                o2 = g2.get_observation()
                a2 = d_agent.step(o2, t2)
                g2.handle_tool(a2.tool, a2.params)
                d_steps += 1
        finally:
            g2.stop()
        print(f'Dispatch sample solver check (off_line): {d_steps} steps, score={g2.get_score()}', flush=True)
