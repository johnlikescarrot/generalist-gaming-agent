# From GGA: QwenFN agent by nihilisticneuralnet (Version 4): https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666
# 6. Serve. Waits for the model up to SERVE_AT_S after notebook start (15 min is the hard limit), then serves anyway:
#    until the model answers the agent plays cheap scripted probes.
from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer

if chromium.wait():
    print('warning: Chromium install returned an error')
if RERUN or FULL_COMMIT:
    MANAGER.wait_until(SERVE_AT_S)
if not RERUN and FULL_COMMIT and MANAGER.ready():
    import shutil
    if Path('/tmp/sgl-intel/venv').is_dir() and Path('/tmp/sgl-intel/cache').is_dir():
        _t_pack = time.time()
        if shutil.which('zstd'):
            _out_tar = '/kaggle/working/sgl-intel-prebuilt.tar.zst'
            _tar_cmd = f'tar -I "zstd -3 -T0" -cf {_out_tar} -C /tmp/sgl-intel venv cache'
        elif shutil.which('pigz'):
            _out_tar = '/kaggle/working/sgl-intel-prebuilt.tar.gz'
            _tar_cmd = f'tar -I "pigz -1" -cf {_out_tar} -C /tmp/sgl-intel venv cache'
        else:
            _out_tar = '/kaggle/working/sgl-intel-prebuilt.tar'
            _tar_cmd = f'tar -cf {_out_tar} -C /tmp/sgl-intel venv cache'
        subprocess.run(_tar_cmd, shell=True, check=True)
        print(f'packed {_out_tar} in {time.time() - _t_pack:.1f}s ({Path(_out_tar).stat().st_size / 1e9:.2f} GB)')
print(f'serving at {time.time() - NOTEBOOK_START_TIME:.0f}s, model={MANAGER.state}')
Path('/kaggle/working/agent.py').write_text('from __main__ import Agent\n')
GGAInferenceServer().run()
