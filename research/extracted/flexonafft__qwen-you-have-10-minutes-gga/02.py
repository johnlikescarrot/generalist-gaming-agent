import os
from pathlib import Path

run_type = os.environ.get('KAGGLE_KERNEL_RUN_TYPE')
is_rerun = os.environ.get('KAGGLE_IS_COMPETITION_RERUN', '').strip().lower() in {'1', 'true'}
if Path('/kaggle/working').is_dir() and not is_rerun and (run_type or '').strip().lower() != 'batch':
    can_attach = run_type is not None and bool(os.environ.get('KAGGLE_DATA_PROXY_URL'))
    if can_attach:
        import kagglehub

    sources = (
        ('competitions/generalist-gaming-agent', 'competition_download', 'generalist-gaming-agent'),
        ('datasets/dfranzen/pennyroyal-v253', 'dataset_download', 'dfranzen/pennyroyal-v253/versions/1'),
        ('notebooks/ozertuu/gga-sglang-cache-builder', 'notebook_output_download', 'ozertuu/gga-sglang-cache-builder'),
        ('models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1', 'model_download',
         'dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1'),
        ('models/dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1', 'model_download',
         'dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1'),
    )
    missing_inputs = []
    for mount, method, handle in sources:
        path = Path('/kaggle/input') / mount
        if not path.is_dir():
            if not can_attach:
                missing_inputs.append(handle)
                continue
            try:
                path = Path(getattr(kagglehub, method)(handle))
                if not path.exists():
                    raise FileNotFoundError(path)
            except Exception as exc:
                missing_inputs.append(handle)
                print(f'Could not attach {handle}: {exc}')
                continue
        print(f'{handle} -> {path}')

    if missing_inputs:
        if not can_attach:
            print('Kaggle has not exposed automatic attachment in this session.')
        raise RuntimeError('Add these sources using Kaggle Add Input: ' + ', '.join(missing_inputs))
