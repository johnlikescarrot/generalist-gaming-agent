# 3. Play — optional local sample-game run (disabled by default: GGA_PLAY_SECONDS=0)
import os as _os

PLAY_SECONDS = int(_os.environ.get("GGA_PLAY_SECONDS", "0"))
PLAY_GAME = _os.environ.get("GGA_PLAY_GAME", "off_line")

if PLAY_SECONDS <= 0:
    print("sample-game play skipped (set GGA_PLAY_SECONDS>0 to run it)")
else:
    try:
        import subprocess
        import sys as _sys
        from pathlib import Path as _Path

        _root = _Path("/kaggle/input")
        _kit = next(_root.rglob("kit/wheels")).parent
        _harness = next(_root.rglob("gga/protocol.py")).parents[1]

        subprocess.run(
            f"cp -r {_kit}/browsers /tmp && chmod -R +x /tmp/browsers"
            f" && dpkg -i {_kit}/debs/*.deb > /dev/null 2>&1",
            shell=True,
            check=True,
        )
        subprocess.run(
            f"pip install -q --no-index --find-links {_kit}/wheels playwright", shell=True, check=True
        )
        subprocess.Popen(
            ["Xvfb", ":99", "-screen", "0", "1920x1080x24"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        _os.environ.update(
            DISPLAY=":99",
            PLAYWRIGHT_BROWSERS_PATH="/tmp/browsers",
            GGA_ROOT=str(_harness),
        )
        _sys.path[:0] = [str(_harness), "/kaggle/working"]

        from gga.game import Game  # noqa: E402

        from agent import Agent  # noqa: E402  (written by the previous cell)

        game = Game(PLAY_GAME, video_dir="/kaggle/working")
        game.initialize({"minutes": PLAY_SECONDS / 60})
        tools = game.tools()
        agent = Agent()
        turns = 0
        refused = 0
        t_start = time.time()
        while not game.is_terminal() and time.time() - t_start < PLAY_SECONDS + 30:
            obs = game.get_observation()
            action = agent.step(obs, tools)
            result = game.handle_tool(action.tool, action.params)
            turns += 1
            if not result.get("ok") and not game.is_terminal():
                refused += 1
        game.stop()
        print(f"played {PLAY_GAME}: {turns} turns, {refused} refused")
    except Exception as _e:
        print(f"sample-game play skipped (error: {_e!r})")
