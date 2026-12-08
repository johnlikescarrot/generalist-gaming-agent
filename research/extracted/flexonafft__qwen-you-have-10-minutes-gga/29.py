from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer

if chromium.wait():
    print('warning: Chromium install returned an error')
if RERUN:
    MANAGER.wait_until(SERVE_AT_S)
elif FULL_COMMIT:
    if not MANAGER.wait_until(25 * 60):
        show_log_tail()
        raise RuntimeError('Qwen startup timed out during Save & Run All')
    probe = Image.new('RGB', (640, 360), (40, 40, 40))
    if not MANAGER.generate('Reply with one word.', [probe], 'Say ok.', '', 8, 'line'):
        show_log_tail()
        raise RuntimeError('Qwen returned an empty visual response during Save & Run All')
print(f'serving at {time.time() - NOTEBOOK_START_TIME:.0f}s, model={MANAGER.state}')
Path('/kaggle/working/agent.py').write_text('from __main__ import Agent\n')
GGAInferenceServer().run()
