# RTX validation on public jam fixtures. Competition scoring uses the Agent defined above.
if not RERUN:
    from collections import Counter
    import gga.game as game_module
    from gga.game import Game
    import runpy

    assert MANAGER.ready(), MANAGER.state
    parquet = Path('/kaggle/working/submission.parquet')
    assert parquet.is_file() and parquet.stat().st_size > 8
    with parquet.open('rb') as artifact:
        assert artifact.read(4) == b'PAR1'
        artifact.seek(-4, 2)
        assert artifact.read() == b'PAR1'

    assert callable(getattr(CtlState, 'lead', None))
    assert callable(ctl_trial)
    assert isinstance(StartStepAgent().gemma, QwenAgent)

    assert str(Path('/kaggle/working/agent.py').read_text()).strip() == 'from __main__ import Agent'
    print('V52_ENTRYPOINT_OK', parquet.stat().st_size, flush=True)

    # Alex Chilton's GGA Open Jam Games Test Set supplies these offline score readers.
    # https://www.kaggle.com/datasets/alexchilton/gga-open-jam-games-test-set
    jam = Path('/kaggle/input/datasets/alexchilton/gga-open-jam-games-test-set')
    runpy.run_path(str(jam / 'tools/extra_games.py'))
    arms = ('candidate',)
    cases = (
        ('lazer_car', 301, 1.15),
        ('gauntlet_13c', 302, 1.15),
        ('starship_toggle', 303, 1.15),
        ('lovely_drive', 304, 1.15),
    )
    known = game_module.load_games()
    for game_id, _, _ in cases:
        assert game_id in known and game_id in game_module.READERS, game_id

    def play_candidate(game_id, repeat, arm, minutes=1.15):
        os.environ['GGA_SEED'] = str(repeat)
        _random.seed(repeat)
        np.random.seed(repeat)
        game = Game(game_id)
        pilot = StartStepAgent()
        policy = pilot.gemma
        before_coach = {key: COACH_STATS[key] for key in ('calls', 'fallbacks', 'errors')}
        modes = Counter()
        start = time.monotonic()
        try:
            game.initialize({'minutes': minutes, 'wall_s': max(145, int(minutes * 135))})
            tools = game.tools()
            while not game.is_terminal():
                before = policy.steps
                move = pilot.step(game.get_observation(), tools)
                game.handle_tool(move.tool, move.params)
                modes[policy.mode if policy.steps != before else 'wrapper'] += 1
        finally:
            game.stop()
            future = policy.pending_plan
            if future is not None and not future.cancel():
                try:
                    future.result(timeout=28)
                except Exception:
                    pass
        score, raw = game.get_score(), game.best_value
        raw = raw() if callable(raw) else raw
        assert score is not None and raw is not None, (game_id, game.reading)
        diag = {key: COACH_STATS[key] - n for key, n in before_coach.items()}
        diag['activations'] = sum(event.startswith('start ') for event in policy.ctl_events)
        events = [event.split('\n', 1)[0] for event in policy.ctl_events]
        return dict(score=float(score), raw=float(raw), modes=dict(modes),
                    diag=diag, events=events,
                    seconds=round(time.monotonic() - start, 1))

    result = []
    path = Path('/kaggle/working/v52_matched_scores.json')
    for index, (game_id, repeat, minutes) in enumerate(cases):
        order = arms if index % 2 == 0 else tuple(reversed(arms))
        row = dict(game=game_id, repeat=repeat, minutes=minutes)
        result.append(row)
        for arm in order:
            try:
                row[arm] = play_candidate(game_id, repeat, arm, minutes=minutes)
            except Exception as err:
                row[arm] = dict(error=repr(err))
                print('V52_FIXTURE_ERROR', game_id, repeat, arm, repr(err), flush=True)
            else:
                print('V52_ARM', game_id, repeat, arm, json.dumps(row[arm]), flush=True)
            path.write_text(json.dumps(result, indent=2))
    valid = [row for row in result if all('score' in row[arm] for arm in arms)]
    assert len(valid) == len(cases), result
    print('V52_ACTIVATIONS', sum(row['candidate']['diag']['activations'] for row in valid), flush=True)
    assert all(sum(row[arm]['diag']['calls'] for row in valid) > 0 for arm in arms)
    for arm in arms:
        print('V52_MEAN', arm, round(sum(row[arm]['score'] for row in valid) / len(valid), 4), flush=True)
    print('V52_FRESH_VALIDATED', len(valid), parquet.stat().st_size, flush=True)
