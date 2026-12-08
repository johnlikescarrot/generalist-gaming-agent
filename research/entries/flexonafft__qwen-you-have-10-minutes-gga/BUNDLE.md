# flexonafft/qwen-you-have-10-minutes-gga

Qwen, You Have 10 Minutes | GGA

- url: https://www.kaggle.com/code/flexonafft/qwen-you-have-10-minutes-gga
- author: Igor Zharov  votes: 70

## Inputs

- : agent.cpython-313.pyc (None)
- : agent.py (None)
- : o1_actions.cpython-313.pyc (None)
- : o1_agent.cpython-313.pyc (None)
- : o1_perception.cpython-313.pyc (None)
- : o1_actions.py (None)
- : o1_agent.py (None)
- : o1_perception.py (None)
- : o1_pickers.py (None)
- : scripted_agent.py (None)
- : serve.log (None)
- : __init__.py (None)
- : __init__.cpython-313.pyc (None)
- : dispatch.cpython-313.pyc (None)
- : asteroid_capitalist.py (None)
- : blarglike.py (None)
- : cavebots.py (None)
- : dispatch.py (None)
- : generic.py (None)
- : off_line.py (None)
- : submission.parquet (None)


## [Source] kernel-metadata.json  (887 bytes)

```
{
  "id": "flexonafft/qwen-you-have-10-minutes-gga",
  "id_no": 147410731,
  "title": "Qwen, You Have 10 Minutes | GGA",
  "code_file": "qwen-you-have-10-minutes-gga.ipynb",
  "language": "python",
  "kernel_type": "notebook",
  "is_private": false,
  "enable_gpu": true,
  "enable_tpu": false,
  "enable_internet": false,
  "keywords": [
    "gpu"
  ],
  "dataset_sources": [
    "dfranzen/pennyroyal-v253"
  ],
  "kernel_sources": [
    "ozertuu/gga-sglang-cache-builder"
  ],
  "competition_sources": [
    "generalist-gaming-agent"
  ],
  "model_sources": [
    "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1",
    "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1"
  ],
  "docker_image": "gcr.io/kaggle-private-byod/python@sha256:9a6bcfda6d03b2cd9aa347ee8c1bae62043328ed0f4afe9bda014e4f8bbf9435",
  "machine_shape": "NvidiaRtxPro6000"
}
```


## [Source] qwen-you-have-10-minutes-gga.ipynb  (255981 bytes)

```
{"metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"language_info":{"codemirror_mode":{"name":"ipython","version":3},"file_extension":".py","mimetype":"text/x-python","name":"python","nbconvert_exporter":"python","pygments_lexer":"ipython3","version":"3.13.15"},"kaggle":{"accelerator":"nvidiaRtxPro6000","dataSources":[{"sourceType":"competition","sourceId":165501},{"sourceType":"datasetVersion","sourceId":20134793,"datasetId":12273106},{"sourceType":"kernelVersion","sourceId":374134198},{"sourceType":"modelInstanceVersion","sourceId":1007009},{"sourceType":"modelInstanceVersion","sourceId":1007514}],"dockerImageVersionId":31499,"isInternetEnabled":false,"language":"python","sourceType":"notebook","isGpuEnabled":true},"gga":{"upstream":"kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode","version_name":"--live-fallback-failure-notes","base_script_version_id":379365513}},"nbformat_minor":4,"nbformat":4,"cells":[{"cell_type":"markdown","source":"# Qwen, You Have 10 Minutes | GGA\n\nThe coach can take a mouse-driven turn, wait for the board to settle, and then choose the next move. The fast actor handles live play.\n\nAdapted from [kindasomethin’s Turn Mode notebook](https://www.kaggle.com/code/kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode). The agent uses the Qwen serving stack by Daniel Franzen, the background coach from lightningv08, the work of nihilisticneuralnet, ozertuu and kozykappa, and the practice-game solvers by Tong Hui Kang.\n\nSave & Run All checks Qwen with an image before writing the submission file.\n\nAfter the turn settles, three consecutive observations with screen movement return control to the fast actor.\n\nAfter a failed attempt, the coach can record a lesson for its next try. Inspired by [Alex Chilton’s failure-notes experiment](https://www.kaggle.com/code/alexchilton/gga-0-369-failure-notes-two-frames-measured).\n","metadata":{}},{"cell_type":"markdown","source":"## Environment and inputs\n\nRun the first code cell in the Kaggle editor. It prints the mounted paths and requests any missing sources when Kaggle allows automatic attachment. If it reports missing sources, use **Add Input** with the corresponding links below before saving the version.\n\n- [Generalist Gaming Agent](https://www.kaggle.com/competitions/generalist-gaming-agent)\n- [Pennyroyal v2.5.3](https://www.kaggle.com/datasets/dfranzen/pennyroyal-v253)\n- [GGA SGLang cache notebook](https://www.kaggle.com/code/ozertuu/gga-sglang-cache-builder)\n- [Intel Qwen3.8 Flash Next](https://www.kaggle.com/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1)\n- [Albucino MTP drafter](https://www.kaggle.com/models/dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1)\n","metadata":{}},{"cell_type":"code","source":"import os\nfrom pathlib import Path\n\nrun_type = os.environ.get('KAGGLE_KERNEL_RUN_TYPE')\nis_rerun = os.environ.get('KAGGLE_IS_COMPETITION_RERUN', '').strip().lower() in {'1', 'true'}\nif Path('/kaggle/working').is_dir() and not is_rerun and (run_type or '').strip().lower() != 'batch':\n    can_attach = run_type is not None and bool(os.environ.get('KAGGLE_DATA_PROXY_URL'))\n    if can_attach:\n        import kagglehub\n\n    sources = (\n        ('competitions/generalist-gaming-agent', 'competition_download', 'generalist-gaming-agent'),\n        ('datasets/dfranzen/pennyroyal-v253', 'dataset_download', 'dfranzen/pennyroyal-v253/versions/1'),\n        ('notebooks/ozertuu/gga-sglang-cache-builder', 'notebook_output_download', 'ozertuu/gga-sglang-cache-builder'),\n        ('models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1', 'model_download',\n         'dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1'),\n        ('models/dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1', 'model_download',\n         'dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1'),\n    )\n    missing_inputs = []\n    for mount, method, handle in sources:\n        path = Path('/kaggle/input') / mount\n        if not path.is_dir():\n            if not can_attach:\n                missing_inputs.append(handle)\n                continue\n            try:\n                path = Path(getattr(kagglehub, method)(handle))\n                if not path.exists():\n                    raise FileNotFoundError(path)\n            except Exception as exc:\n                missing_inputs.append(handle)\n                print(f'Could not attach {handle}: {exc}')\n                continue\n        print(f'{handle} -> {path}')\n\n    if missing_inputs:\n        if not can_attach:\n            print('Kaggle has not exposed automatic attachment in this session.')\n        raise RuntimeError('Add these sources using Kaggle Add Input: ' + ', '.join(missing_inputs))\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"import os, sys, time\nNOTEBOOK_START_TIME = time.time()\nos.environ.setdefault('PYTHONHASHSEED', '0')\nos.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')\n\nimport contextlib, io, json, random, subprocess, threading, warnings\nfrom pathlib import Path\n\nRERUN = os.getenv('KAGGLE_IS_COMPETITION_RERUN', '').strip().lower() in {'1', 'true'}\nFULL_COMMIT = True\nWORKING_DIR = Path('/kaggle/working')\nWORKING_DIR.mkdir(parents=True, exist_ok=True)\n\n\nSERVE_AT_S = 13.0 * 60\n\n\nroot = Path('/kaggle/input')\n\n\ndef _find_dir(preferred, *patterns):\n    if preferred and Path(preferred).is_dir():\n        return Path(preferred)\n    for pat in patterns:\n        hits = sorted({p.parent for p in root.rglob(pat)})\n        if hits:\n            return hits[0]\n    return None\n\n\nWHEELHOUSE_DIR = _find_dir('/kaggle/input/datasets/dfranzen/pennyroyal-v253')\nif WHEELHOUSE_DIR is None:\n    WHEELHOUSE_DIR = next((p for p in sorted(root.glob('**/*pennyroyal*'))\n                           if p.is_dir() and any(p.rglob('requirements.lock'))), None)\nFLASH_MODEL_DIR = _find_dir('/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1',\n                            '*flash-next-w4a16*/**/model.safetensors.index.json')\nFLASH_DRAFT_DIR = _find_dir('/kaggle/input/models/dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1',\n                            '*flash-next-drafter*/**/model.safetensors.index.json')\nSERVED_MODEL_NAME = 'flashnext'\nSERVED_MODEL_PORT = 8001\nFLASH_URL = f'http://127.0.0.1:{SERVED_MODEL_PORT}'\n\nharness = next(root.rglob('gga/protocol.py')).parents[1]\nkit = next(root.rglob('kit/wheels')).parent\nprint(f'rerun={RERUN}\\nwheelhouse={WHEELHOUSE_DIR}\\nflash={FLASH_MODEL_DIR}\\ndraft={FLASH_DRAFT_DIR}')\nif not (WHEELHOUSE_DIR and FLASH_MODEL_DIR):\n    raise RuntimeError('Attach dfranzen/pennyroyal-v253 and dfranzen/intel-qwen3.8-flash-next-w4a16-autoround')\nif FLASH_DRAFT_DIR is None:\n    print('warning: MTP drafter not attached -> no speculative decoding (slower replies)')\n\n\nchromium = subprocess.Popen(f'cp -r {kit}/browsers /tmp && chmod -R +x /tmp/browsers'\n                            f' && dpkg -i {kit}/debs/*.deb > /dev/null 2>&1', shell=True)\nsubprocess.run(f'pip install -q --no-index --find-links {kit}/wheels playwright',\n               shell=True, check=True)\nsubprocess.Popen(['Xvfb', ':99', '-screen', '0', '1920x1080x24'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\nsys.path.insert(0, str(harness))\nos.environ.update(GGA_ROOT=str(harness), GGA_SEED='0', DISPLAY=':99', PLAYWRIGHT_BROWSERS_PATH='/tmp/browsers')\n\nimport numpy as np\nrandom.seed(0)\nnp.random.seed(0)\nwarnings.filterwarnings('ignore')\nprint(f'common setup done at {time.time() - NOTEBOOK_START_TIME:.0f}s')\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"markdown","source":"## Qwen inference server","metadata":{}},{"cell_type":"code","source":"import os, sys, glob, time, shutil, subprocess, urllib.request, urllib.error, threading, signal\nimport contextlib, copy, hashlib, json, re, shlex, socket, zipfile\nfrom pathlib import Path\nfrom concurrent.futures import ThreadPoolExecutor\n\nPREFIX = \"/tmp/sgl-intel\"\nLOG = str(Path(WORKING_DIR) / \"serve.log\")\nCFG = dict(\n    CTX=64 * 1024,\n    MEMFRAC=0.94,\n    MAXREQ=2,\n    CUDAGRAPH_MAXBS=2,\n    MAMBA_CACHE=16,\n    CHUNK=8192,\n    MAX_PREFILL=16384,\n    SPEC=FLASH_DRAFT_DIR is not None,\n    FRSPEC=True,\n    AUTOTUNE=True,\n    PREFETCH_CHECKPOINTS=True,\n    DROP_CACHE_AFTER_LOAD=True,\n    LINEAR_BACKEND=\"flashinfer\",\n    KVDTYPE=\"fp8_e4m3\",\n    SSM_DTYPE=\"bfloat16\",\n    MAMBA_RADIX=\"extra_buffer\",\n    GDN_MTP_CACHE_MODE=\"none\",\n    SERVED_NAME=SERVED_MODEL_NAME,\n    SPEC_ACCEPT_SINGLE=1.0,\n    SPEC_ACCEPT_ACC=1.0,\n    SPEC_STEPS=3,\n)\nVENV = f\"{PREFIX}/venv\"\nPYTHON = f\"{VENV}/bin/python\"\nSGLANG = f\"{VENV}/bin/sglang\"\nTOKEN_MAP_SHA = \"becfa41d394b86c26c632bea8f3c6ea64bbb76d7b238d8673c06afae21269f25\"\nTOKENIZER_SHA = \"06b9509352d2af50381ab2247e083b80d32d5c0aba91c272ca9ff729b6a0e523\"\nEXPERT_TARGET = r\"re:^mtp\\.layers\\.0\\.mlp\\.experts\\.[0-9]+\\.(gate_proj|up_proj|down_proj)$\"\nDENSE_IGNORE = r\"re:^(?!mtp\\.layers\\.0\\.mlp\\.experts(?:\\.|$)).*\"\n\n\ndef run(cmd, *, check=True, env=None):\n    cmd = list(map(str, cmd))\n    print(\"$\", shlex.join(cmd))\n    result = subprocess.run(cmd, text=True, capture_output=True, env=env)\n    if result.stdout.strip(): print(result.stdout.strip()[-6000:])\n    if result.stderr.strip() and result.returncode: print(result.stderr.strip()[-6000:])\n    if check and result.returncode:\n        raise RuntimeError(f\"Command failed ({result.returncode}): {shlex.join(cmd)}\")\n    return result\n\n\ndef find_unique(root, name, *, directory=False, required=True):\n    root = Path(root)\n    direct = root if root.name == name else root / name\n    valid = lambda p: p.is_dir() if directory else p.is_file()\n    if valid(direct): return direct\n    hits = sorted(p for p in root.rglob(name) if valid(p))\n    if len(hits) > 1:\n        raise RuntimeError(f\"Multiple {name} matches under {root}; use a more specific directory: {hits}\")\n    if hits: return hits[0]\n    if required: raise FileNotFoundError(f\"{name} not found under {root}\")\n    return None\n\n\ndef sha256(path):\n    h = hashlib.sha256()\n    with Path(path).open(\"rb\") as f:\n        for block in iter(lambda: f.read(8*1024*1024), b\"\"): h.update(block)\n    return h.hexdigest()\n\n\ndef indexed_shards(root):\n    root = Path(root)\n    index = json.loads((root / \"model.safetensors.index.json\").read_text())\n    names = sorted(set(index[\"weight_map\"].values()))\n    if not names: raise RuntimeError(f\"Empty weight index: {root}\")\n    for name in names:\n        rel = Path(name)\n        if rel.is_absolute() or \"..\" in rel.parts:\n            raise RuntimeError(f\"Invalid shard path: {name}\")\n        p = root / rel\n        if not p.is_file() or p.stat().st_size < 8:\n            raise RuntimeError(f\"Missing/empty shard: {p}\")\n    return index, names\n\n\ndef prepare_draft_view(target, source_root, work_root):\n    \"\"\"Adapt metadata only; link original dataset weights without copying them.\"\"\"\n    target, source_root, work_root = map(Path, (target, source_root, work_root))\n    configs = [source_root / \"config.json\"] if (source_root / \"config.json\").is_file() else []\n    configs += sorted(p for p in source_root.rglob(\"config.json\") if p not in configs)\n    candidates = []\n    for path in configs:\n        cfg = json.loads(path.read_text())\n        q = cfg.get(\"quantization_config\", {})\n        if q.get(\"quant_method\") == \"compressed-tensors\" and \"mtp_routed_experts\" in q.get(\"config_groups\", {}):\n            candidates.append((path.parent, cfg))\n    if len(candidates) != 1:\n        raise RuntimeError(f\"Expected one INT4 g32 MTP checkpoint under DRAFT_MODEL_DIR={source_root}; found {len(candidates)}\")\n    source, cfg = candidates[0]\n    index, shards = indexed_shards(source)\n    if not any(k.startswith(\"mtp.layers.0.mlp.experts.\") for k in index[\"weight_map\"]):\n        raise RuntimeError(\"Draft index does not contain the expected MTP experts\")\n    cfg = copy.deepcopy(cfg)\n    q = cfg[\"quantization_config\"]\n    group = q[\"config_groups\"][\"mtp_routed_experts\"]\n    w = group[\"weights\"]\n    if (w[\"num_bits\"], w[\"group_size\"], w[\"symmetric\"]) != (4, 32, True):\n        raise RuntimeError(\"Expected symmetric INT4 group32 draft experts\")\n    if group[\"targets\"] not in ([\"RoutedExperts\"], [EXPERT_TARGET]):\n        raise RuntimeError(f\"Unexpected draft target rules: {group['targets']}\")\n    if q.get(\"ignore\", []) not in ([], [DENSE_IGNORE]):\n        raise RuntimeError(\"Unexpected draft ignore rules\")\n    group[\"targets\"] = [EXPERT_TARGET]\n    q[\"ignore\"] = [DENSE_IGNORE]\n\n\n    identity = json.dumps({\"source\": str(source.resolve()), \"target\": str(target.resolve()), \"config\": cfg}, sort_keys=True)\n    suffix = hashlib.sha256(identity.encode()).hexdigest()[:16]\n    view = work_root / f\"draft-view-{suffix}\"\n    view.mkdir(parents=True, exist_ok=True)\n    config_path = view / \"config.json\"\n    config_text = json.dumps(cfg, indent=2) + \"\\n\"\n    if config_path.exists() or config_path.is_symlink():\n        if config_path.is_symlink() or config_path.read_text() != config_text:\n            raise RuntimeError(f\"Unexpected existing draft-view config: {config_path}\")\n    else:\n        config_path.write_text(config_text)\n    links = {name: source / name for name in shards}\n    links[\"model.safetensors.index.json\"] = source / \"model.safetensors.index.json\"\n    for name in (\"tokenizer.json\", \"tokenizer_config.json\", \"chat_template.jinja\", \"preprocessor_config.json\", \"generation_config.json\"):\n        if (target / name).is_file(): links[name] = target / name\n    for name, src in links.items():\n        dest = view / name\n        dest.parent.mkdir(parents=True, exist_ok=True)\n        if dest.exists() or dest.is_symlink():\n            if not dest.is_symlink() or dest.resolve() != src.resolve():\n                raise RuntimeError(f\"Unexpected existing draft-view file: {dest}\")\n        else:\n            dest.symlink_to(src.resolve())\n    print(f\"Draft source: {source}\\nSGLang draft view: {view} ({len(shards)} linked weight shards)\")\n    return view\n\n\n\n\ndef precache(*paths, times=1, delay=0, threads=16) -> None:\n    time.sleep(delay)\n    print(f'Precaching: Started...')\n    start_time = time.time()\n\n    CHUNK_SIZE = 32 * 1024 * 1024\n\n    chunks = []\n    total_size = 0\n    file_count = 0\n\n    def _add_file(i: int, path: str) -> None:\n        nonlocal total_size, file_count\n        size = os.path.getsize(path)\n        total_size += size\n        file_count += 1\n        for offset in range(0, max(size, 1), CHUNK_SIZE):\n            length = min(CHUNK_SIZE, size - offset)\n            chunks.append((i, path, offset, length))\n\n    for i, path in enumerate(paths):\n        try:\n            if os.path.isfile(path):\n                _add_file(i, path)\n                continue\n            for root, _, files in os.walk(path):\n                for file_name in files:\n                    file_path = os.path.join(root, file_name)\n                    if os.path.isfile(file_path):\n                        _add_file(i, file_path)\n        except: pass\n\n    chunks.sort()\n\n    _local = threading.local()\n\n    def _read_chunk(chunk: tuple) -> None:\n        try:\n            buf = _local.buf\n        except AttributeError:\n            _local.buf = buf = bytearray(CHUNK_SIZE)\n        i, path, offset, _ = chunk\n        try:\n            with open(path, 'rb') as f:\n                f.seek(offset)\n                remaining = CHUNK_SIZE\n                for i in range(1024):\n                    n = f.readinto(buf)\n                    if not n:\n                        break\n                    remaining -= n\n                    if remaining <= 0: break\n        except: pass\n\n    with ThreadPoolExecutor(max_workers=threads) as pool:\n        for _ in range(times):\n            list(pool.map(_read_chunk, chunks))\n\n    elapsed = time.time() - start_time\n    print(f'Precaching: loaded {file_count} files ({total_size / 1e9:.2f} GB) in {elapsed:.2f} seconds.\\n')\n\n\n\ndef _py_version(exe):\n    try:\n        out = subprocess.run([exe, \"-c\", \"import sys, sysconfig, os; print(sys.version_info[0], sys.version_info[1], \"\n                              \"int(os.path.isfile(os.path.join(sysconfig.get_paths()['include'], 'Python.h'))))\"],\n                             text=True, capture_output=True, timeout=30).stdout.split()\n        return int(out[0]), int(out[1]), bool(int(out[2]))\n    except Exception:\n        return None\n\n\ndef _usable312(exe):\n    v = _py_version(exe) if exe and os.path.isfile(exe) else None\n    return v is not None and v[:2] == (3, 12) and v[2]\n\n\ndef find_python312():\n    \"\"\"A CPython 3.12 with headers: on the image, or a python-build-standalone build attached as an input.\"\"\"\n    cands = [shutil.which(\"python3.12\"), \"/usr/bin/python3.12\", \"/usr/local/bin/python3.12\", \"/opt/conda/bin/python3.12\",\n             *sorted(glob.glob(\"/opt/conda/envs/*/bin/python3.12\")),\n             *sorted(glob.glob(\"/root/.local/share/uv/python/cpython-3.12*/bin/python3.12\")),\n             \"/tmp/py312/python/bin/python3.12\"]\n    for exe in cands:\n        if _usable312(exe):\n            return exe\n\n\n    dest = Path(\"/tmp/py312\")\n    tars = sorted(p for p in Path(\"/kaggle/input\").rglob(\"cpython-3.12*x86_64*linux-gnu*.tar.gz\"))\n    dirs = sorted(p.parents[1] for p in Path(\"/kaggle/input\").rglob(\"python3.12\")\n                  if p.parent.name == \"bin\" and (p.parents[1] / \"include\").is_dir())\n    if tars:\n        import tarfile\n        shutil.rmtree(dest, ignore_errors=True)\n        dest.mkdir(parents=True)\n        with tarfile.open(tars[0]) as tf:\n            tf.extractall(dest, filter=\"tar\") if sys.version_info >= (3, 12) else tf.extractall(dest)\n    elif dirs:\n        shutil.rmtree(dest, ignore_errors=True)\n        shutil.copytree(dirs[0], dest / \"python\", symlinks=True)\n    else:\n        raise RuntimeError(\n            \"No Python 3.12 found. The Pennyroyal wheelhouse only has cp312 wheels. Attach a dataset with \"\n            \"python-build-standalone 'cpython-3.12.<x>+<date>-x86_64-unknown-linux-gnu-install_only.tar.gz' \"\n            \"(github.com/astral-sh/python-build-standalone/releases), or pin the notebook to a Python 3.12 Kaggle image.\")\n    exe = dest / \"python/bin/python3.12\"\n    for p in (dest / \"python/bin\").iterdir():\n        with contextlib.suppress(Exception):\n            p.chmod(0o755)\n    if not _usable312(str(exe)):\n        raise RuntimeError(f\"Attached Python 3.12 at {exe} does not run or lacks headers\")\n    return str(exe)\n\n\nPY312 = find_python312()\nprint(\"server interpreter:\", PY312, _py_version(PY312))\n\n\ndef _prepare_flashnext(MODEL_DIR, DRAFT_MODEL_DIR, WHEELHOUSE_DIR):\n\n    MODEL_DIR = str(Path(MODEL_DIR).expanduser().resolve())\n    assert Path(MODEL_DIR).is_dir(), f\"model dir not found: {MODEL_DIR}\"\n    assert CFG[\"CUDAGRAPH_MAXBS\"] >= CFG[\"MAXREQ\"], \"CUDAGRAPH_MAXBS must cover MAXREQ\"\n    assert CFG[\"CHUNK\"] > 0 and CFG[\"CHUNK\"] % 64 == 0\n\n    with socket.socket() as probe:\n        if probe.connect_ex((\"127.0.0.1\", int(SERVED_MODEL_PORT))) == 0:\n            raise RuntimeError(f\"Port {SERVED_MODEL_PORT} is occupied; stop the existing server before rerunning\")\n    Path(PREFIX).mkdir(parents=True, exist_ok=True)\n    Path(LOG).parent.mkdir(parents=True, exist_ok=True)\n    WHEELS = find_unique(WHEELHOUSE_DIR, \"wheels\", directory=True)\n    LOCK = find_unique(WHEELHOUSE_DIR, \"requirements.lock\")\n    sglang_wheels = sorted(WHEELS.glob(\"sglang-*.whl\"))\n    assert len(sglang_wheels) == 1, f\"Expected one SGLang wheel, found {sglang_wheels}\"\n    wheel = sglang_wheels[0]\n    install_marker = Path(PREFIX) / \"installed-bundle.txt\"\n\n\n    install_env = dict(os.environ, UV_OFFLINE=\"1\", UV_PYTHON_DOWNLOADS=\"never\", PYTHONNOUSERSITE=\"1\")\n    install_env.pop(\"PYTHONPATH\", None)\n    prebuilt = next((p for p in Path(\"/kaggle/input\").rglob(\"sgl-intel-prebuilt.tar*\") if p.is_file()), None)\n    if prebuilt is not None and not Path(SGLANG).exists():\n        t_ext = time.time()\n        print(f\"=== extracting prebuilt SGLang + SM120 cache from {prebuilt} ===\")\n        if prebuilt.name.endswith(\".zst\"):\n            subprocess.run(f\"tar -I zstd -xf {prebuilt} -C {PREFIX}\", shell=True, check=True)\n        else:\n            subprocess.run(f\"tar -xf {prebuilt} -C {PREFIX}\", shell=True, check=True)\n        for lc in Path(VENV).rglob(\"libcuda.so\"):\n            lc.unlink(missing_ok=True)\n        install_marker.write_text(\"install\")\n        print(f\"=== extracted in {time.time() - t_ext:.1f}s ===\")\n    if not Path(SGLANG).exists() or not install_marker.is_file() or (_py_version(PYTHON) or (0, 0))[:2] != (3, 12):\n        print(\"=== installing Pennyroyal (offline) ===\")\n\n        uv_wheels = sorted(WHEELS.glob(\"uv-*.whl\"))\n        assert len(uv_wheels) == 1, \"Expected one bundled uv wheel\"\n        uv_binary = Path(PREFIX) / \"bin/uv\"\n        uv_binary.parent.mkdir(parents=True, exist_ok=True)\n        with zipfile.ZipFile(uv_wheels[0]) as archive:\n            members = [n for n in archive.namelist() if Path(n).name == \"uv\" and not n.endswith(\"/\")]\n            assert len(members) == 1, \"Cannot identify the Linux uv executable in its wheel\"\n            binary = archive.read(members[0])\n            assert binary.startswith(b\"\\x7fELF\"), \"Bundled uv executable is not a Linux ELF binary\"\n            uv_binary.write_bytes(binary)\n        uv_binary.chmod(0o755)\n        uv = [str(uv_binary)]\n        if Path(PYTHON).exists() and (_py_version(PYTHON) or (0, 0))[:2] != (3, 12):\n            shutil.rmtree(VENV, ignore_errors=True)\n        if not Path(PYTHON).exists():\n            run(uv + [\"venv\", \"--python\", PY312, VENV], env=install_env)\n        install = uv + [\"pip\", \"install\", \"--python\", PYTHON, \"--no-index\", \"--find-links\", str(WHEELS)]\n        run(install + [\"-r\", str(LOCK)], env=install_env)\n        run(install + [\"--reinstall\", \"--no-deps\", str(wheel)], env=install_env)\n        install_marker.write_text('install')\n    else:\n        print(f\"Matching offline bundle already installed at {VENV}\")\n\n\n    cu13 = sorted(Path(VENV).glob(\"lib/python*/site-packages/nvidia/cu13\"))\n    if not cu13 or not (cu13[0] / \"bin/nvcc\").is_file():\n        raise RuntimeError(\"Bundled CUDA 13 nvcc missing; check that the complete Pennyroyal wheelhouse was uploaded\")\n    CUDA_HOME = str(cu13[0])\n    libdir = Path(CUDA_HOME) / \"lib\"\n    lib64 = Path(CUDA_HOME) / \"lib64\"\n    if not lib64.exists() and not lib64.is_symlink(): lib64.symlink_to(\"lib\")\n    for so in sorted(libdir.glob(\"*.so.*\")):\n        link = libdir / re.sub(r\"\\.so\\..*$\", \".so\", so.name)\n        if not link.exists() and not link.is_symlink(): link.symlink_to(so.name)\n    assert (libdir / \"libcudart.so\").exists(), \"libcudart.so missing: JIT linker cannot find CUDA runtime\"\n    if not (libdir / \"libcuda.so\").exists():\n        candidates = []\n        for directory in (\"/usr/local/nvidia/lib64\", \"/usr/local/nvidia/lib\", \"/usr/lib/x86_64-linux-gnu\", \"/usr/lib64\"):\n            candidates += sorted(p for p in Path(directory).glob(\"libcuda.so*\") if p.is_file())\n        if not candidates:\n            code = 'import torch; torch.cuda.init(); print(open(\"/proc/self/maps\").read())'\n            maps = run([PYTHON, \"-c\", code], env=install_env).stdout\n            candidates = [Path(p) for p in re.findall(r\"(/[^\\s]*libcuda\\.so[^\\s]*)\", maps)]\n        if not candidates: raise RuntimeError(\"GPU driver libcuda.so not found\")\n        link = libdir / \"libcuda.so\"\n        if link.is_symlink(): link.unlink()\n        link.symlink_to(candidates[0].resolve())\n    CXX = next((c for c in (\"g++-15\", \"g++-14\", \"g++-13\", \"g++-12\", \"g++-11\", \"g++\") if shutil.which(c)), None)\n    assert CXX, \"Host C++ compiler not found\"\n    CC = CXX.replace(\"g++\", \"gcc\")\n    assert shutil.which(CC), f\"Matching C compiler missing: {CC}\"\n\n\n    env = dict(os.environ)\n    env.pop(\"PYTHONPATH\", None)\n    cache = f\"{PREFIX}/cache\"\n    for name in (\"huggingface\", \"torch\", \"torchinductor\", \"triton\", \"flashinfer\", \"cuda\", \"sglang/jit\"):\n        Path(cache, name).mkdir(parents=True, exist_ok=True)\n    env.update({\n        \"PYTHONNOUSERSITE\": \"1\", \"HF_HUB_OFFLINE\": \"1\", \"TRANSFORMERS_OFFLINE\": \"1\",\n        \"HF_DATASETS_OFFLINE\": \"1\", \"UV_OFFLINE\": \"1\", \"UV_PYTHON_DOWNLOADS\": \"never\",\n        \"PYTORCH_CUDA_ALLOC_CONF\": \"expandable_segments:True\",\n        \"CUDA_HOME\": CUDA_HOME, \"CUDACXX\": f\"{CUDA_HOME}/bin/nvcc\",\n        \"PATH\": f\"{CUDA_HOME}/bin:{VENV}/bin:\" + env.get(\"PATH\", \"\"),\n        \"LD_LIBRARY_PATH\": f\"{CUDA_HOME}/lib64:{CUDA_HOME}/lib:\" + env.get(\"LD_LIBRARY_PATH\", \"\"),\n        \"CC\": CC, \"CXX\": CXX, \"CUDAHOSTCXX\": CXX,\n        \"TORCH_CUDA_ARCH_LIST\": \"12.0\",\n        \"HF_HOME\": f\"{cache}/huggingface\", \"XDG_CACHE_HOME\": cache,\n        \"TORCH_HOME\": f\"{cache}/torch\", \"CUDA_CACHE_PATH\": f\"{cache}/cuda\",\n        \"TORCHINDUCTOR_CACHE_DIR\": f\"{cache}/torchinductor\", \"TRITON_CACHE_DIR\": f\"{cache}/triton\",\n        \"FLASHINFER_WORKSPACE_BASE\": f\"{cache}/flashinfer\",\n        \"SGLANG_CACHE_DIR\": f\"{cache}/sglang\", \"SGLANG_JIT_CACHE_DIR\": f\"{cache}/sglang/jit\",\n        \"SGLANG_ALLOW_OVERWRITE_LONGER_CONTEXT_LEN\": \"1\",\n        \"OMP_NUM_THREADS\": \"8\", \"MKL_NUM_THREADS\": \"8\", \"TOKENIZERS_PARALLELISM\": \"false\",\n        \"MAX_JOBS\": \"8\", \"CMAKE_BUILD_PARALLEL_LEVEL\": \"8\",\n        \"FLASHINFER_NINJA_JOBS\": \"8\", \"FLASHINFER_NVCC_THREADS\": \"2\", \"TORCHINDUCTOR_COMPILE_THREADS\": \"8\",\n        \"SGLANG_ENABLE_SM120_LOWM_BF16_GEMM\": \"1\", \"SGLANG_SM120_ONLINE_MXFP8\": \"0\",\n        \"SGLANG_SM120_LOWM_FP8_WEIGHT\": \"0\", \"SGLANG_SM120_LM_HEAD_FP8\": \"0\",\n        \"SGLANG_MAMBA_CONV_DTYPE\": \"bfloat16\", \"SGLANG_NUMA_BIND_V2\": \"false\",\n        \"SGLANG_MM_PREPROCESS_DEVICE\": \"cpu\", \"NUMPY_MADVISE_HUGEPAGE\": \"0\",\n    })\n    run([str(Path(CUDA_HOME) / \"bin/nvcc\"), \"--version\"], env=env)\n    print(\"Host compiler:\", CXX)\n\n    run([PYTHON, \"-c\", \"import sglang, torch; \"\n         \"print('sglang', sglang.__version__, '| torch', torch.__version__); \"\n         \"assert torch.cuda.is_available(), 'CUDA unavailable'; \"\n         \"print('GPU:', torch.cuda.get_device_name(0), 'capability:', torch.cuda.get_device_capability(0))\"],\n        env=env)\n\n\n    target_cfg = json.loads(Path(MODEL_DIR, \"config.json\").read_text())\n    q = target_cfg.get(\"quantization_config\", {})\n    assert q.get(\"quant_method\") == \"auto-round\" and q.get(\"bits\") == 4, \"MODEL_DIR must be the Intel/albucino AutoRound INT4 checkpoint\"\n    _, target_shards = indexed_shards(MODEL_DIR)\n    print(\"Target:\", MODEL_DIR, \"| shards:\", len(target_shards), \"| PLE dtype:\", target_cfg.get(\"text_config\", {}).get(\"ple_embedding_dtype\", \"checkpoint default (typically BF16)\"))\n    DRAFT_VIEW = None\n    if CFG[\"SPEC\"]:\n        assert Path(DRAFT_MODEL_DIR).is_dir(), f\"draft dir not found: {DRAFT_MODEL_DIR}\"\n        DRAFT_VIEW = prepare_draft_view(MODEL_DIR, DRAFT_MODEL_DIR, PREFIX)\n\n\n    graph_bs = sorted({1, 2, 4, 7, 8, 9, 10, CFG[\"MAXREQ\"], CFG[\"CUDAGRAPH_MAXBS\"]})\n    graph_bs = [n for n in graph_bs if n <= CFG[\"CUDAGRAPH_MAXBS\"]]\n    args = [SGLANG, \"serve\", \"--model-path\", MODEL_DIR, \"--load-format\", \"safetensors\",\n        \"--model-loader-extra-config\", '{\"enable_multithread_load\":false}',\n        \"--served-model-name\", str(CFG[\"SERVED_NAME\"]), \"--host\", \"127.0.0.1\",\n        \"--port\", str(SERVED_MODEL_PORT), \"--tensor-parallel-size\", \"1\",\n        \"--dtype\", \"bfloat16\", \"--quantization\", \"auto-round\",\n        \"--kv-cache-dtype\", CFG[\"KVDTYPE\"], \"--mem-fraction-static\", str(CFG[\"MEMFRAC\"]),\n        \"--context-length\", str(CFG[\"CTX\"]), \"--page-size\", \"64\",\n        \"--max-running-requests\", str(CFG[\"MAXREQ\"]), \"--chunked-prefill-size\", str(CFG[\"CHUNK\"]),\n        \"--max-prefill-tokens\", str(CFG[\"MAX_PREFILL\"]),\n        \"--cuda-graph-max-bs-decode\", str(CFG[\"CUDAGRAPH_MAXBS\"]),\n        \"--cuda-graph-bs-decode\", *map(str, graph_bs),\n        \"--mamba-ssm-dtype\", CFG[\"SSM_DTYPE\"], \"--max-mamba-cache-size\", str(CFG[\"MAMBA_CACHE\"]),\n        \"--mamba-radix-cache-strategy\", CFG[\"MAMBA_RADIX\"], \"--mamba-track-interval\", \"64\",\n        \"--mamba-backend\", CFG[\"LINEAR_BACKEND\"],\n        \"--linear-attn-decode-backend\", CFG[\"LINEAR_BACKEND\"],\n        \"--linear-attn-prefill-backend\", CFG[\"LINEAR_BACKEND\"],\n        \"--moe-runner-backend\", \"auto\", \"--ple-offload-embedding\", \"--trust-remote-code\",\n        \"--mm-feature-transport\", \"cpu\", \"--image-processor-backend\", \"pil\",\n        \"--reasoning-parser\", \"qwen3\", \"--tool-call-parser\", \"qwen3_coder\",\n        \"--default-chat-template-kwargs\", '{\"preserve_thinking\":true}',\n        \"--watchdog-timeout\", \"1800\", \"--schedule-policy\", \"lpm\", \"--warmups\", \"structured_output\",\n        \"--enable-cache-report\", \"--enable-metrics\", \"--enable-request-time-stats-logging\"]\n    if CFG[\"PREFETCH_CHECKPOINTS\"]: args += [\"--weight-loader-prefetch-checkpoints\"]\n    if CFG[\"DROP_CACHE_AFTER_LOAD\"]: args += [\"--weight-loader-drop-cache-after-load\"]\n    tmpl = Path(MODEL_DIR, \"chat_template.jinja\")\n    if tmpl.is_file(): args += [\"--chat-template\", str(tmpl)]\n    if not CFG[\"AUTOTUNE\"]: args += [\"--disable-flashinfer-autotune\"]\n    if CFG[\"GDN_MTP_CACHE_MODE\"]: args += [\"--gdn-mtp-cache-mode\", CFG[\"GDN_MTP_CACHE_MODE\"]]\n    if CFG[\"SPEC\"]:\n        args += [\"--speculative-algorithm\", \"NEXTN\", \"--speculative-num-steps\", str(CFG[\"SPEC_STEPS\"]),\n            \"--speculative-eagle-topk\", \"1\", \"--speculative-num-draft-tokens\", str(CFG[\"SPEC_STEPS\"]+1),\n            \"--speculative-draft-model-path\", str(DRAFT_VIEW),\n            \"--speculative-draft-model-quantization\", \"compressed-tensors\", \"--speculative-moe-runner-backend\", \"auto\",\n            \"--speculative-draft-kv-cache-dtype\", CFG[\"KVDTYPE\"],\n            \"--speculative-accept-threshold-single\", str(CFG[\"SPEC_ACCEPT_SINGLE\"]),\n            \"--speculative-accept-threshold-acc\", str(CFG[\"SPEC_ACCEPT_ACC\"])]\n        if CFG[\"FRSPEC\"]:\n            tok = find_unique(WHEELHOUSE_DIR, \"hot_tokens_64k.pt\", required=False)\n            if tok is None: tok = find_unique(WHEELHOUSE_DIR, \"flash-next-64k.pt\")\n            assert sha256(tok) == TOKEN_MAP_SHA, \"Wrong FR-Spec map; use the map from the pinned Pennyroyal bundle\"\n            assert sha256(Path(MODEL_DIR, \"tokenizer.json\")) == TOKENIZER_SHA, \"Tokenizer differs from the FR-Spec map; set CFG['FRSPEC']=False\"\n            args += [\"--speculative-token-map\", str(tok)]\n\n\n    return args, env\n\n\ndef _flash_healthy(timeout=2.0):\n    try:\n        with urllib.request.urlopen(f\"{FLASH_URL}/health\", timeout=timeout) as r:\n            return r.status == 200\n    except Exception:\n        return False\n\n\nFLASH_PROC = None\nFLASH_ARGS = FLASH_ENV = None\n\n\ndef launch_flash():\n    \"\"\"Start (or restart) the SGLang server process in the background; returns the Popen.\"\"\"\n    global FLASH_PROC\n    with open(LOG, \"ab\", buffering=0) as logf:\n        FLASH_PROC = subprocess.Popen(FLASH_ARGS, env=FLASH_ENV, stdout=logf, stderr=subprocess.STDOUT,\n                                      start_new_session=True)\n    print(f\"SGLang pid {FLASH_PROC.pid} -> {LOG} (launched at {time.time() - NOTEBOOK_START_TIME:.0f}s)\")\n    return FLASH_PROC\n\n\ndef show_log_tail(n=6000):\n    with contextlib.suppress(Exception):\n        with open(LOG, \"rb\") as f:\n            f.seek(0, 2)\n            f.seek(max(0, f.tell() - n))\n            print(f.read().decode(errors=\"replace\"))\n\n\nif not (RERUN or FULL_COMMIT):\n    print(\"commit run (not a competition rerun): the model server starts only in the rerun\")\nelif _flash_healthy():\n    print(\"Flash-Next server already running; reusing it\")\nelse:\n    precache(str(WHEELHOUSE_DIR))\n    FLASH_ARGS, FLASH_ENV = _prepare_flashnext(str(FLASH_MODEL_DIR), str(FLASH_DRAFT_DIR or \"\"), str(WHEELHOUSE_DIR))\n    threading.Thread(target=precache, args=(str(FLASH_MODEL_DIR), str(FLASH_DRAFT_DIR or FLASH_MODEL_DIR)),\n                     kwargs={\"threads\": 3}, daemon=True).start()\n    print(\"\\n\" + shlex.join(FLASH_ARGS) + \"\\n\")\n    launch_flash()\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"markdown","source":"## Model clients","metadata":{}},{"cell_type":"code","source":"import base64, contextlib, io, json, os, re, signal, threading, time, urllib.request\nfrom PIL import Image\n\n\nCOACH_THINK = 2000\nCOACH_STATS = {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0}\n\n\nCONVO_TRIM_AT = 44000\nCONVO_KEEP_PAIRS = 3\nCOACH_STATS.update(prompt_tokens=0, cached_tokens=0, trims=0, errors=0, think_in_content=0)\nCONVO_THINK_IN_CONTENT = False\n\n\nclass CoachConvo:\n    \"\"\"One game's coach conversation: user turns and the coach's replies with their reasoning, appended and\n    never rewritten between trims, so SGLang reuses the cached prefix.\"\"\"\n\n    def __init__(self):\n        self.messages, self.turns, self.trims, self.tokens = [], 0, 0, 0\n\n    def add(self, user, out, thought, size):\n        a = {'role': 'assistant', 'content': out}\n        if thought and CONVO_THINK_IN_CONTENT:\n            a['content'] = '<think>\\n' + thought + '\\n</think>\\n\\n' + out\n        elif thought:\n            a['reasoning_content'] = thought\n        self.messages += [user, a]\n        self.turns += 1\n        self.tokens = size\n\n\nclass FlashNextBackend:\n    \"\"\"Qwen3.8-Flash-Next (125B MoE, 6B active) behind SGLang's OpenAI-compatible API; thinking off, greedy.\"\"\"\n    name = 'flashnext'\n\n    timing = dict(ACT_SECONDS=0.25, PLAN_SECONDS=2.5, PLAN_EVERY_S=15.0, PLAN_MIN_GAP_S=6.0,\n                  ACT_MAX_TOKENS=56, PLAN_MAX_TOKENS=1000)\n\n    def __init__(self, url, model):\n        self.url, self.model = url.rstrip('/'), model\n\n    @staticmethod\n    def _data_url(im):\n        buf = io.BytesIO()\n        im.save(buf, format='JPEG', quality=90)\n        return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()\n\n    def generate(self, system, images, text, prefill, max_new, mode, budget=None, convo=None):\n        if mode == 'plan' and convo is not None:\n            return self._converse(convo, system, images, text, prefill, max_new)\n        content = [{'type': 'image_url', 'image_url': {'url': self._data_url(im)}} for im in images]\n        content.append({'type': 'text', 'text': text})\n        body = {\n            'model': self.model,\n            'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': content}],\n            'temperature': 0.0, 'top_p': 1.0, 'top_k': 1, 'max_tokens': int(max_new),\n            'chat_template_kwargs': {'enable_thinking': False},\n            'skip_special_tokens': True,\n        }\n        if mode == 'line':\n            body['stop'] = ['\\n']\n        if mode == 'plan' and COACH_THINK > 0:\n            return self._think_plan(body, prefill, max_new)\n        req = urllib.request.Request(f'{self.url}/v1/chat/completions', data=json.dumps(body).encode(),\n                                     headers={'Content-Type': 'application/json'})\n        with urllib.request.urlopen(req, timeout=15 if mode == 'line' else 60) as r:\n            msg = json.loads(r.read())['choices'][0]['message']\n        out = (msg.get('content') or msg.get('reasoning_content') or '').strip()\n        out = re.sub(r'(?s)<think>.*?</think>', '', out).strip()\n        if prefill and not out.lstrip().upper().startswith(prefill.rstrip(':').upper()):\n            out = prefill + ' ' + out\n        return out\n\n    def _post(self, body, timeout):\n        req = urllib.request.Request(f'{self.url}/v1/chat/completions', data=json.dumps(body).encode(),\n                                     headers={'Content-Type': 'application/json'})\n        with urllib.request.urlopen(req, timeout=timeout) as r:\n            return json.loads(r.read())['choices'][0]\n\n    def _think_plan(self, body, prefill, max_new):\n        t0 = time.time()\n        tb = dict(body, temperature=0.6, top_p=0.95, top_k=20, max_tokens=COACH_THINK + int(max_new),\n                  chat_template_kwargs={'enable_thinking': True})\n        ch = self._post(tb, 150)\n        msg = ch.get('message') or {}\n        out = re.sub(r'(?s)<think>.*?</think>', '', (msg.get('content') or '')).strip()\n        thought = (msg.get('reasoning_content') or '').strip()\n        COACH_STATS['calls'] += 1\n        COACH_STATS['think_chars'] += len(thought)\n        if not out or ch.get('finish_reason') == 'length' or 'SCREEN' not in out.upper():\n            COACH_STATS['fallbacks'] += 1\n            fb = json.loads(json.dumps(body))\n            last = fb['messages'][1]['content'][-1]\n            last['text'] = (last['text'] + '\\n\\nYOUR ANALYSIS SO FAR (unfinished):\\n' + thought[-3000:]\n                            + '\\n\\nNow reply in exactly the required format.')\n            out = ((self._post(fb, 60).get('message') or {}).get('content') or '').strip()\n        COACH_STATS['seconds'] += time.time() - t0\n        if prefill and not out.lstrip().upper().startswith(prefill.rstrip(':').upper()):\n            out = prefill + ' ' + out\n        return out\n\n    def _post_full(self, body, timeout):\n        req = urllib.request.Request(f'{self.url}/v1/chat/completions', data=json.dumps(body).encode(),\n                                     headers={'Content-Type': 'application/json'})\n        with urllib.request.urlopen(req, timeout=timeout) as r:\n            d = json.loads(r.read())\n        return d['choices'][0], d.get('usage') or {}\n\n    def _converse(self, convo, system, images, text, prefill, max_new):\n        \"\"\"A coach call inside the game's conversation (STATEFUL); the turn and reply are appended to it.\"\"\"\n        t0 = time.time()\n        user = {'role': 'user', 'content': [{'type': 'image_url', 'image_url': {'url': self._data_url(im)}}\n                                            for im in images] + [{'type': 'text', 'text': text}]}\n        body = {'model': self.model, 'messages': [{'role': 'system', 'content': system}] + convo.messages + [user],\n                'temperature': 0.6, 'top_p': 0.95, 'top_k': 20, 'max_tokens': COACH_THINK + int(max_new),\n                'skip_special_tokens': True,\n                'chat_template_kwargs': {'enable_thinking': True, 'preserve_thinking': True}}\n        global CONVO_THINK_IN_CONTENT\n        try:\n            ch, usage = self._post_full(body, 150)\n        except urllib.error.HTTPError as e:\n            COACH_STATS['errors'] += 1\n            if e.code in (400, 422) and not CONVO_THINK_IN_CONTENT and any('reasoning_content' in m for m in convo.messages):\n\n                CONVO_THINK_IN_CONTENT = True\n                COACH_STATS['think_in_content'] = 1\n                for m in convo.messages:\n                    r = m.pop('reasoning_content', None)\n                    if r:\n                        m['content'] = '<think>\\n' + r + '\\n</think>\\n\\n' + m['content']\n                body['messages'] = [{'role': 'system', 'content': system}] + convo.messages + [user]\n                ch, usage = self._post_full(body, 150)\n            else:\n                convo.tokens = 10 ** 9\n                raise\n        except Exception:\n            COACH_STATS['errors'] += 1\n            convo.tokens = 10 ** 9\n            raise\n        msg = ch.get('message') or {}\n        out = re.sub(r'(?s)<think>.*?</think>', '', (msg.get('content') or '')).strip()\n        thought = (msg.get('reasoning_content') or '').strip()\n        COACH_STATS['calls'] += 1\n        COACH_STATS['think_chars'] += len(thought)\n        COACH_STATS['prompt_tokens'] += int(usage.get('prompt_tokens') or 0)\n        COACH_STATS['cached_tokens'] += int((usage.get('prompt_tokens_details') or {}).get('cached_tokens') or 0)\n        size = int(usage.get('prompt_tokens') or 0) + int(usage.get('completion_tokens') or 0)\n        if not out or ch.get('finish_reason') == 'length' or 'SCREEN' not in out.upper():\n            COACH_STATS['fallbacks'] += 1\n            fb = json.loads(json.dumps(body))\n            fb.update(temperature=0.0, top_p=1.0, top_k=1, max_tokens=int(max_new),\n                      chat_template_kwargs={'enable_thinking': False, 'preserve_thinking': True})\n            last = fb['messages'][-1]['content'][-1]\n            last['text'] = (last['text'] + '\\n\\nYOUR ANALYSIS SO FAR (unfinished):\\n' + thought[-3000:]\n                            + '\\n\\nNow reply in exactly the required format.')\n            ch2, usage2 = self._post_full(fb, 60)\n            out = ((ch2.get('message') or {}).get('content') or '').strip()\n            size = max(size, int(usage2.get('prompt_tokens') or 0) + int(usage2.get('completion_tokens') or 0))\n        COACH_STATS['seconds'] += time.time() - t0\n        if prefill and not out.lstrip().upper().startswith(prefill.rstrip(':').upper()):\n            out = prefill + ' ' + out\n        convo.add(user, out, thought, size)\n        return out\n\n    def warmup(self):\n        img = Image.new('RGB', (640, 360), (40, 40, 40))\n        self.generate('Reply with one word.', [img], 'Say ok.', '', 4, 'line')\n\n\nclass BackendManager:\n    \"\"\"Waits for the SGLang server; relaunches it (once per crash, up to 2 times) if it dies mid-run.\"\"\"\n\n    def __init__(self):\n        self.flash = FlashNextBackend(FLASH_URL, SERVED_MODEL_NAME)\n        self.backend, self.state, self.errors, self.relaunches = None, 'starting', 0, 0\n        self._last_poll = 0.0\n        self.timing = FlashNextBackend.timing\n\n    def _relaunch(self, why):\n        print(f'SGLang problem: {why}')\n        show_log_tail()\n        if self.relaunches >= 2 or FLASH_ARGS is None:\n            return\n        self.relaunches += 1\n        with contextlib.suppress(Exception):\n            if FLASH_PROC is not None and FLASH_PROC.poll() is None:\n                os.killpg(FLASH_PROC.pid, signal.SIGKILL)\n                FLASH_PROC.wait(timeout=60)\n        time.sleep(5)\n        launch_flash()\n        self.backend, self.state = None, 'starting'\n\n    def ready(self):\n        if self.state == 'ready':\n            return True\n        now = time.time()\n        if now - self._last_poll < 3.0:\n            return False\n        self._last_poll = now\n        if _flash_healthy(1.5):\n            try:\n                self.flash.warmup()\n                self.backend, self.state, self.errors = self.flash, 'ready', 0\n                print(f'Flash-Next ready at notebook {now - NOTEBOOK_START_TIME:.0f}s')\n                return True\n            except Exception as e:\n                print('Flash-Next warm-up failed:', repr(e)[:200])\n        if FLASH_PROC is not None and FLASH_PROC.poll() is not None:\n            self._relaunch(f'server exited with code {FLASH_PROC.returncode}')\n        return False\n\n    def wait_until(self, deadline_s, poll=2.0):\n        while time.time() - NOTEBOOK_START_TIME < deadline_s:\n            if self.ready():\n                return True\n            if FLASH_PROC is not None and FLASH_PROC.poll() is not None and self.relaunches >= 2:\n                raise RuntimeError('SGLang keeps exiting; see /kaggle/working/serve.log')\n            time.sleep(poll)\n        return self.ready()\n\n    def generate(self, *args, **kwargs):\n        try:\n            out = self.flash.generate(*args, **kwargs)\n            self.errors = 0\n            return out\n        except Exception:\n            self.errors += 1\n            if self.errors >= 3 and not _flash_healthy(2.0):\n                self.state, self.backend = 'starting', None\n                if FLASH_PROC is not None and FLASH_PROC.poll() is not None:\n                    self._relaunch(f'server exited with code {FLASH_PROC.returncode}')\n            raise\n\n\nif 'MANAGER' not in globals():\n    MANAGER = BackendManager()\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"markdown","source":"## Stateful coach and fast actor","metadata":{}},{"cell_type":"code","source":"import contextlib, dataclasses, io, re, time, hashlib\nfrom collections import deque\n\nimport numpy as np\nfrom PIL import Image, ImageDraw, ImageFont\nfrom gga.protocol import Action\n\ntry:\n    from gga.protocol import NAMED_KEYS as _NAMED_KEYS\n    NAMED_KEYS = {str(k) for k in _NAMED_KEYS}\nexcept Exception:\n    NAMED_KEYS = set()\nNAMED_LOWER = {k.lower(): k for k in NAMED_KEYS}\n\n\n\n\n\n\n\nimport ast as _ast\nimport builtins as _builtins\nimport collections as _collections\nimport math as _math\nimport random as _random\nimport re as _re\nimport sys as _sys\nimport time as _time\n\nimport numpy as _np\nfrom PIL import Image as _Image\n\nCTL_SIDE = 256\nCTL_CELL = 4\nCTL_TOL = 30\nCTL_MAX_S = 75.0\nCTL_MAX_ERR = 3\nCTL_SLOW_S = 0.12\nCTL_MAX_LINES = 20000\nCTL_RESEND_S = 1.0\nCTL_SRC_MAX = 3000\nCTL_STILL = 8\nCTL_STILL_PX = 4\nCTL_TRACE = 50\nCTL_STATIC_S = 5.0\nCTL_TRACK_R = 120\nCTL_ME_N = 10\nCTL_ME_EV = 3\nCTL_ME_R = 0.75\nCTL_SHIFT_MIN = 0.12\n\n_SAFE_BUILTINS = {k: getattr(_builtins, k) for k in (\n    'abs', 'min', 'max', 'len', 'range', 'sorted', 'enumerate', 'zip', 'int', 'float', 'round', 'sum', 'any', 'all',\n    'list', 'dict', 'tuple', 'set', 'bool', 'str', 'isinstance', 'reversed', 'map', 'filter', 'divmod', 'pow',\n    'hasattr', 'callable', 'next', 'iter', 'ord', 'chr', 'repr', 'format', 'frozenset', 'slice', 'hex', 'bin',\n    'Exception', 'ValueError', 'IndexError', 'KeyError', 'ZeroDivisionError', 'TypeError')}\n_SAFE_BUILTINS['print'] = lambda *a, **k: None\n_BAD_NAMES = {'eval', 'exec', 'compile', 'open', 'input', 'globals', 'locals', 'vars', 'getattr', 'setattr',\n              'delattr', 'breakpoint', 'exit', 'quit', 'help', 'memoryview', 'type', 'object', 'super', 'dir'}\n_BAD_NODES = (_ast.Import, _ast.ImportFrom, _ast.While, _ast.AsyncFunctionDef, _ast.Await, _ast.Yield,\n              _ast.YieldFrom, _ast.Global, _ast.Nonlocal, _ast.ClassDef, _ast.With, _ast.AsyncWith, _ast.AsyncFor)\n_MATH_NAMES = {k: getattr(_math, k) for k in dir(_math) if not k.startswith('_')}\n_IMPORT_OK = _re.compile(r'^\\s*(import\\s+(math|random)(\\s+as\\s+\\w+)?|from\\s+(math|random)\\s+import\\s+[\\w\\s,*]+)\\s*$')\n_FIELD = _re.compile(r'^\\s*\\**\\s*(SCREEN|SCORE|LEARNED|PLAN|ACT|CODE|REFLECT)\\s*\\**\\s*:')\n_CTL_FILE = '<controller>'\n\n\nclass Blob:\n    \"\"\"A connected patch of pixels; x, y = centre, w, h = size, x0..y1 = box, all on the 0-999 grid; n = pixels.\"\"\"\n    __slots__ = ('x', 'y', 'w', 'h', 'n', 'x0', 'y0', 'x1', 'y1', 'r', 'g', 'b', 'static')\n\n    def __init__(self, x, y, w, h, n, x0, y0, x1, y1, r=0, g=0, b=0, static=False):\n        self.x, self.y, self.w, self.h, self.n = x, y, w, h, n\n        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1\n        self.r, self.g, self.b = r, g, b\n        self.static = static\n\n    @property\n    def rgb(self):\n        return (self.r, self.g, self.b)\n\n    def __repr__(self):\n        return f'({self.x},{self.y} {self.w}x{self.h}{\" static\" if self.static else \"\"})'\n\n\n    def __getitem__(self, k):\n        if isinstance(k, str):\n            if k not in Blob.__slots__ and k != 'rgb':\n                raise KeyError(k)\n            return getattr(self, k)\n        return (self.x, self.y, self.w, self.h)[k]\n\n    def __iter__(self):\n        return iter((self.x, self.y))\n\n\ndef ctl_view(frame, fbox=None):\n    \"\"\"The game area (frame crop) shrunk by a whole factor to at most ~CTL_SIDE px on its long side, as an int16\n    (h, w, 3) array. Each k x k block keeps its pixel that differs most from the background colour, so thin or\n    small sprites (bullets, rings, lines) survive the shrink with their exact colours.\"\"\"\n    im = frame.crop(fbox) if fbox else frame\n    a = _np.asarray(im.convert('RGB'), dtype=_np.int16)\n    h, w, _ = a.shape\n    k = max(1, -(-max(w, h) // CTL_SIDE))\n    if k == 1:\n        return a\n    H2, W2 = (h // k) * k, (w // k) * k\n    a = a[:H2, :W2]\n    s = a[::2 * k, ::2 * k].reshape(-1, 3)\n    q = s >> 4\n    code = (q[:, 0] << 8) | (q[:, 1] << 4) | q[:, 2]\n    vals, cnt = _np.unique(code, return_counts=True)\n    bg = s[code == vals[cnt.argmax()]].mean(0)\n    d = _np.abs(a - bg.astype(_np.int16)).max(-1)\n    blocks = d.reshape(H2 // k, k, W2 // k, k).transpose(0, 2, 1, 3).reshape(H2 // k, W2 // k, k * k)\n    by, bx = _np.divmod(blocks.argmax(-1), k)\n    yy = _np.arange(H2 // k)[:, None] * k + by\n    xx = _np.arange(W2 // k)[None, :] * k + bx\n    return a[yy, xx]\n\n\ndef ctl_blobs(mask, limit=40, min_n=1, img=None, static=None):\n    \"\"\"Blobs of a boolean (h, w) mask, largest first (8-connected 4 px cells, so fragments within a cell join);\n    with img (h, w, 3) each blob also gets its mean colour; with static (h, w) bool, blob.static = at least 90% of\n    its pixels are static.\"\"\"\n    h, w = mask.shape\n    C = CTL_CELL\n    H2, W2 = -(-h // C) * C, -(-w // C) * C\n    m = _np.zeros((H2, W2), bool)\n    m[:h, :w] = mask\n    cm = m.reshape(H2 // C, C, W2 // C, C).any(axis=(1, 3))\n    ys, xs = _np.nonzero(cm)\n    if len(ys) == 0:\n        return []\n    on = set(zip(ys.tolist(), xs.tolist()))\n    lab = _np.zeros(cm.shape, _np.int32)\n    n = 0\n    for cell in list(on):\n        if cell not in on:\n            continue\n        n += 1\n        on.discard(cell)\n        stack = [cell]\n        while stack:\n            cy, cx = stack.pop()\n            lab[cy, cx] = n\n            for nb in ((cy - 1, cx - 1), (cy - 1, cx), (cy - 1, cx + 1), (cy, cx - 1), (cy, cx + 1),\n                       (cy + 1, cx - 1), (cy + 1, cx), (cy + 1, cx + 1)):\n                if nb in on:\n                    on.discard(nb)\n                    stack.append(nb)\n    plab = _np.repeat(_np.repeat(lab, C, 0), C, 1)[:h, :w]\n    plab = _np.where(mask, plab, 0).ravel()\n    cnt = _np.bincount(plab, minlength=n + 1)\n    order = [int(i) for i in _np.argsort(-cnt[1:], kind='stable') + 1 if cnt[i] >= min_n][:limit]\n    if not order:\n        return []\n    X = _np.tile(_np.arange(w), h)\n    Y = _np.repeat(_np.arange(h), w)\n    sx = _np.bincount(plab, weights=X, minlength=n + 1)\n    sy = _np.bincount(plab, weights=Y, minlength=n + 1)\n    sel = plab > 0\n    lb, xb, yb = plab[sel], X[sel], Y[sel]\n    x0 = _np.full(n + 1, w)\n    y0 = _np.full(n + 1, h)\n    x1 = _np.zeros(n + 1, int)\n    y1 = _np.zeros(n + 1, int)\n    _np.minimum.at(x0, lb, xb)\n    _np.minimum.at(y0, lb, yb)\n    _np.maximum.at(x1, lb, xb)\n    _np.maximum.at(y1, lb, yb)\n    if img is not None and img.shape[:2] == (h, w):\n        px = img.reshape(-1, 3)[sel]\n        col = [_np.bincount(lb, weights=px[:, j], minlength=n + 1) for j in range(3)]\n    else:\n        col = None\n    stc = (_np.bincount(lb, weights=static.ravel()[sel].astype(_np.float64), minlength=n + 1)\n           if static is not None and static.shape == (h, w) else None)\n    gx, gy = 1000.0 / w, 1000.0 / h\n    out = []\n    for i in order:\n        c = cnt[i]\n        rgb = (int(col[0][i] / c), int(col[1][i] / c), int(col[2][i] / c)) if col is not None else (0, 0, 0)\n        out.append(Blob(int((sx[i] / c + 0.5) * gx), int((sy[i] / c + 0.5) * gy),\n                        max(1, int((x1[i] - x0[i] + 1) * gx)), max(1, int((y1[i] - y0[i] + 1) * gy)), int(c),\n                        int(x0[i] * gx), int(y0[i] * gy), int((x1[i] + 1) * gx) - 1, int((y1[i] + 1) * gy) - 1,\n                        *rgb, static=bool(stc is not None and stc[i] >= 0.9 * c)))\n    return out\n\n\ndef ctl_still(cur, prev):\n    \"\"\"True when (almost) no pixel of the game area changed between two controller views.\"\"\"\n    if cur is None or prev is None or cur.shape != prev.shape:\n        return False\n    return int((_np.abs(cur - prev).max(-1) > CTL_TOL).sum()) < CTL_STILL_PX\n\n\n_DIRS = {'a': (-1, 0), 'arrowleft': (-1, 0), 'left': (-1, 0), 'd': (1, 0), 'arrowright': (1, 0), 'right': (1, 0),\n         'w': (0, -1), 'arrowup': (0, -1), 'up': (0, -1), 's': (0, 1), 'arrowdown': (0, 1), 'down': (0, 1)}\n\n\ndef ctl_keys_dir(cmd):\n    \"\"\"Unit direction (x, y on the 0-999 grid, y down) of the movement keys in a command line, or None:\n    'hold d+w+Mouse 500 500' -> (0.71, -0.71); opposite keys cancel; no movement keys -> None.\"\"\"\n    if not cmd:\n        return None\n    dirs = {_DIRS[t] for t in _re.split(r'[\\s;+,]+', str(cmd).lower()) if t in _DIRS}\n    ux, uy = sum(d[0] for d in dirs), sum(d[1] for d in dirs)\n    if ux == 0 and uy == 0:\n        return None\n    m = _math.hypot(ux, uy)\n    return (ux / m, uy / m)\n\n\ndef _near_rgb(a, b, tol=48):\n    return max(abs(a[0] - b[0]), abs(a[1] - b[1]), abs(a[2] - b[2])) <= tol\n\n\ndef _gray(v):\n    return v[..., 0] * 0.299 + v[..., 1] * 0.587 + v[..., 2] * 0.114\n\n\n_WIN = {}\n\n\ndef ctl_scene_shift(prev, cur, static=None):\n    \"\"\"(dx, dy, strength): how far (px) the scene as a whole moved from prev to cur, i.e. the camera scrolling.\n    Candidate shifts are the top peaks of a phase correlation (static pixels, the HUD, left out); the one kept is\n    the shift that explains most of the change between the two views, and only if it explains most of it and a\n    sizeable part of the view (a few sprites moving together do not make a scroll).\n    (0, 0, 1.0) = the scene did not scroll; strength 0 = unknown (a flash, a fade, a new screen).\"\"\"\n    if prev is None or cur is None or prev.shape != cur.shape:\n        return 0, 0, 0.0\n    h, w = cur.shape[:2]\n    area = h * w\n    live = _np.ones((h, w), bool) if static is None or static.shape != (h, w) else ~static\n    c0 = int(((_np.abs(cur - prev).max(-1) > CTL_TOL) & live).sum())\n    if c0 < max(20, 0.03 * area):\n        return 0, 0, 1.0\n    big = 0.0 if c0 >= 0.25 * area else 1.0\n    a, b = _gray(prev).astype(_np.float32), _gray(cur).astype(_np.float32)\n    if not live.all():\n        a[~live] = a[live].mean()\n        b[~live] = b[live].mean()\n    win = _WIN.get((h, w))\n    if win is None:\n        win = _WIN[(h, w)] = _np.outer(_np.hanning(h), _np.hanning(w)).astype(_np.float32)\n    F = _np.fft.rfft2((a - a.mean()) * win)\n    G = _np.fft.rfft2((b - b.mean()) * win)\n    R = G * _np.conj(F)\n    R /= _np.abs(R) + 1e-9\n    r = _np.fft.irfft2(R, s=(h, w))\n    r[0, 0] = -1.0\n    best = None\n    for i in _np.argpartition(r.ravel(), -5)[-5:]:\n        dy, dx = divmod(int(i), w)\n        dy, dx = (dy - h if dy > h // 2 else dy), (dx - w if dx > w // 2 else dx)\n        if abs(dx) >= w // 3 or abs(dy) >= h // 3:\n            continue\n        ys, xs = slice(max(0, dy), h + min(0, dy)), slice(max(0, dx), w + min(0, dx))\n        ys0, xs0 = slice(max(0, -dy), h + min(0, -dy)), slice(max(0, -dx), w + min(0, -dx))\n        c, m = cur[ys, xs], live[ys, xs]\n        cg = int(((_np.abs(c - prev[ys0, xs0]).max(-1) > CTL_TOL) & m).sum())\n        cz = int(((_np.abs(c - prev[ys, xs]).max(-1) > CTL_TOL) & m).sum())\n        if cg <= 0.5 * cz and cz - cg >= 0.03 * area and (best is None or cz - cg > best[0]):\n            best = (cz - cg, dx, dy, 1.0 - cg / max(1, cz))\n    if best is None:\n        return 0, 0, big\n    return best[1], best[2], best[3]\n\n\ndef _key_events(h):\n    \"\"\"How many times the held keys changed over a track's history.\"\"\"\n    return sum(1 for p, q in zip(h, list(h)[1:]) if (p[0], p[1]) != (q[0], q[1]))\n\n\ndef _responses(h):\n    \"\"\"How many key changes the track answered by moving along the new keys (in that observation or the next):\n    a correlation can rest on one lucky sample, this counts separate answers.\"\"\"\n    h = list(h)\n    n = 0\n    for i in range(1, len(h)):\n        ux, uy = h[i][0], h[i][1]\n        if (ux, uy) == (h[i - 1][0], h[i - 1][1]) or (ux, uy) == (0.0, 0.0):\n            continue\n\n\n        if any(h[j][2] * ux + h[j][3] * uy >= max(3.0, abs(h[j][2] * uy - h[j][3] * ux))\n               for j in (i, i + 1) if j < len(h) and (h[j][0], h[j][1]) == (ux, uy)):\n            n += 1\n    return n\n\n\ndef _sprite(b):\n    \"\"\"Shaped like a sprite: bars and lines are not, nor are chunks of ground or sky.\"\"\"\n    return max(b.w, b.h) <= 3.5 * min(b.w, b.h) and max(b.w, b.h) <= 180\n\n\ndef _worldly(h):\n    \"\"\"Most of a track's own moves were made by distant objects too: it is part of the world.\"\"\"\n    mov = [s for s in h if abs(s[2]) + abs(s[3]) >= 3]\n    shr = sum(1 for s in mov if len(s) > 6 and s[6])\n    return shr >= 3 and shr >= 0.4 * len(mov)\n\n\nclass CtlTracker:\n    \"\"\"Follows the objects of the game area from observation to observation (whoever plays, actor or controller)\n    and finds the player: the object whose motion follows the movement keys, i.e. changes when they change (it\n    stops, turns, starts with them). Motion is measured relative to the scene, whose own shift (the camera\n    scrolling) is found by phase correlation, so scrolling ground does not count as moving; objects that drift, fly\n    in formation or fall like rain move the same whatever the keys do and are not taken for the player. The keys\n    must have changed CTL_ME_EV times while the object was followed (chance agreement over fewer changes is\n    common), else me() is None. When the scene scrolls against the keys the camera follows the player, who then\n    keeps its place on screen like the HUD and parallax layers do: me() is None and describe() says so.\n    Pixels unchanged for CTL_STATIC_S are static (HUD text, labels, walls).\n    Objects = blobs of each colour (8 levels per channel) that is neither the background nor a large area.\"\"\"\n\n    def __init__(self):\n        self.prior = None\n        self.reset()\n\n    def reset(self):\n        self.view = self.prev = None\n        self.changed_t = None\n        self.tracks = []\n        self.t = 0.0\n        self.moves = 0\n        self.u_prev = (0.0, 0.0)\n        self.shift = (0.0, 0.0, 0.0)\n        self.ghist = _collections.deque(maxlen=40)\n        self.follow = False\n        self.follow_known = False\n        self.me_ref = None\n        self._me = (None, None)\n\n    def static_mask(self):\n        if self.changed_t is None:\n            return None\n        return (self.t - self.changed_t) >= CTL_STATIC_S\n\n    def update(self, view, t, cmd=None, scene_change=False):\n        \"\"\"view: ctl_view() of this observation; cmd: the command line whose inputs were held during the interval\n        that just ended (None when none or expired); scene_change: drop the tracks (the prior colour stays).\"\"\"\n        if view is None:\n            return\n        if self.view is not None and view.shape != self.view.shape:\n            self.reset()\n        static = self.static_mask()\n        self.prev, self.view, self.t = self.view, view, float(t)\n        if self.changed_t is None:\n            self.changed_t = _np.full(view.shape[:2], self.t, _np.float32)\n        elif self.prev is not None:\n            self.changed_t[_np.abs(view - self.prev).max(-1) > CTL_TOL] = self.t\n        if scene_change:\n            self.tracks = []\n            self.ghist.clear()\n            self.follow = self.follow_known = False\n        self.last_cmd, self.last_scene = cmd, bool(scene_change)\n        u = ctl_keys_dir(cmd) or (0.0, 0.0)\n        self.moves += u != (0.0, 0.0)\n        h, w = view.shape[:2]\n        if self.prev is not None and not scene_change:\n            dx, dy, pk = ctl_scene_shift(self.prev, view, static)\n            self.shift = (dx * 1000.0 / w, dy * 1000.0 / h, pk)\n        else:\n            self.shift = (0.0, 0.0, 0.0)\n        gx, gy, pk = self.shift\n        if pk >= CTL_SHIFT_MIN:\n            self.ghist.append((u[0], u[1], -gx, -gy, self.u_prev[0], self.u_prev[1]))\n            if len(self.ghist) >= 10 and _key_events(self.ghist) >= CTL_ME_EV:\n                r, gain = self._fit(self.ghist)\n\n                self.follow = (r >= 0.6 and gain >= 2.0) or (self.follow and r >= 0.35)\n                self.follow_known = True\n        self._match(self._objects(view), u)\n        self.u_prev = u\n\n    def _objects(self, view):\n        h, w, _ = view.shape\n        q = (view >> 5).astype(_np.int32)\n        code = (q[..., 0] << 6) | (q[..., 1] << 3) | q[..., 2]\n        counts = _np.bincount(code.ravel(), minlength=512)\n        total = float(h * w)\n        order = _np.argsort(-counts, kind='stable')\n        out, static = [], self.static_mask()\n        for c in order[:24]:\n            nc = counts[c]\n            if nc < 3:\n                break\n            if nc > 0.2 * total:\n                continue\n            out.extend(b for b in ctl_blobs(code == c, limit=12, min_n=2, img=view, static=static)\n                       if b.n <= 0.04 * total and b.w <= 300 and b.h <= 300)\n            if len(out) >= 80:\n                break\n        return out\n\n    def _match(self, objs, u):\n        t, cand = self.t, {}\n        gx, gy, pk = self.shift\n        known_shift = pk >= CTL_SHIFT_MIN\n        for i, tr in enumerate(self.tracks):\n            for j, b in enumerate(objs):\n                r = b.n / max(1, tr['n'])\n                if 0.5 <= r <= 2.0 and _near_rgb(b.rgb, tr['rgb']):\n                    d = _math.hypot(b.x - tr['x'], b.y - tr['y'])\n                    if known_shift:\n                        d = min(d, _math.hypot(b.x - tr['x'] - gx, b.y - tr['y'] - gy))\n                    if d <= CTL_TRACK_R:\n                        cand.setdefault(i, []).append((d, j))\n        pairs = []\n        for i, lst in cand.items():\n            lst.sort()\n            pairs.extend((d, i, j) for d, j in lst)\n        pairs.sort()\n        ti, oj = set(), set()\n        matched = []\n        for d, i, j in pairs:\n            if i in ti or j in oj:\n                continue\n            ti.add(i)\n            oj.add(j)\n            lst = cand[i]\n\n            amb = len(lst) > 1 and lst[1][0] < max(1.5 * lst[0][0], lst[0][0] + 15)\n            matched.append((self.tracks[i], objs[j], amb))\n\n\n        mv = [(b.x, b.y, b.x - tr['x'], b.y - tr['y'], max(b.w, b.h)) for tr, b, amb in matched if not b.static]\n        mv = _np.array(mv, _np.float32).reshape(-1, 5)\n        for tr, b, amb in matched:\n            if not amb and known_shift:\n                dx, dy = b.x - tr['x'], b.y - tr['y']\n                rx, ry = dx - gx, dy - gy\n                shared = False\n                m = _math.hypot(dx, dy)\n                if m >= 4 and len(mv) > 2:\n                    far = _np.hypot(mv[:, 0] - b.x, mv[:, 1] - b.y) > _np.maximum(120.0, 0.75 * (mv[:, 4] + max(b.w, b.h)))\n                    same = _np.hypot(mv[:, 2] - dx, mv[:, 3] - dy) <= max(5.0, 0.25 * m)\n                    shared = int((far & same).sum()) >= 2\n                tr['hist'].append((u[0], u[1], rx, ry, self.u_prev[0], self.u_prev[1], shared))\n                if u != (0.0, 0.0) and rx * u[0] + ry * u[1] >= 3:\n                    tr['mt'] = t\n            tr.update(x=b.x, y=b.y, n=b.n, rgb=b.rgb, blob=b, seen=t)\n        pr = self.prior\n        for j, b in enumerate(objs):\n            if j in oj:\n                continue\n            known = pr is not None and _near_rgb(b.rgb, pr[0]) and 0.5 <= b.n / max(1, pr[1]) <= 2.0\n            self.tracks.append({'x': b.x, 'y': b.y, 'n': b.n, 'rgb': b.rgb, 'blob': b, 'seen': t, 'known': known,\n                                'hist': _collections.deque(maxlen=24), 'mt': -1e9})\n        self.tracks = [tr for tr in self.tracks if t - tr['seen'] <= 1.0][-150:]\n\n    @staticmethod\n    def _fit(h):\n        \"\"\"(correlation, gain) of a track's moves with the held keys over its history, best of lag 0 and lag 1\n        (the keys of this interval or of the one before); keys that never changed give (0, 0).\"\"\"\n        n = len(h)\n        best = (0.0, 0.0)\n        for k in (0, 4):\n            mux = sum(s[k] for s in h) / n\n            muy = sum(s[k + 1] for s in h) / n\n            mdx = sum(s[2] for s in h) / n\n            mdy = sum(s[3] for s in h) / n\n            cov = vu = vd = 0.0\n            for s in h:\n                ax, ay, bx, by = s[k] - mux, s[k + 1] - muy, s[2] - mdx, s[3] - mdy\n                cov += ax * bx + ay * by\n                vu += ax * ax + ay * ay\n                vd += bx * bx + by * by\n            if vu < 0.5 or vd < 1e-6:\n                continue\n            r = cov / _math.sqrt(vu * vd)\n            if r > best[0]:\n                best = (r, cov / vu)\n        return best\n\n    def me_track(self):\n        \"\"\"The player's track (its 'blob' is in this observation), or None.\"\"\"\n        if self._me[0] == self.t:\n            return self._me[1]\n        best = None\n        scrolls = sum(1 for g in self.ghist if g[2] or g[3])\n        if not self.follow and (self.follow_known or scrolls < 2):\n\n\n\n            cands = []\n            for tr in self.tracks:\n                h, kn, b = tr['hist'], tr['known'], tr['blob']\n                tr['r'] = 0.0\n                if (tr['seen'] != self.t or b.static or len(h) < (4 if kn else CTL_ME_N)\n                        or _key_events(h) < (1 if kn else CTL_ME_EV) or _responses(h) < (1 if kn else 2)\n                        or not _sprite(b) or _worldly(h)):\n                    continue\n                r, gain = self._fit(h)\n                tr['r'] = r\n                if r >= (CTL_ME_R - 0.1 if kn else CTL_ME_R) and gain >= 2.0:\n                    cands.append(tr)\n            if cands:\n                best = max(cands, key=lambda tr: tr['r'])\n\n                near = [tr for tr in cands if _math.hypot(tr['x'] - best['x'], tr['y'] - best['y']) < 60]\n                best = max(near, key=lambda tr: tr['n'])\n                self.prior = (best['rgb'], best['n'])\n            else:\n\n\n\n                last = self.me_ref\n                if (last is not None and self.t - last['seen'] <= 0.6 and not last['blob'].static\n                        and _sprite(last['blob']) and not _worldly(last['hist'])\n                        and any(tr is last for tr in self.tracks)):\n                    h = last['hist']\n                    if _key_events(h) < CTL_ME_EV or self._fit(h)[0] >= 0.3:\n                        best = last\n        self.me_ref = best\n        self._me = (self.t, best)\n        return best\n\n    def me(self):\n        \"\"\"The player's blob in this observation, or None.\"\"\"\n        tr = self.me_track()\n        return tr['blob'] if tr is not None else None\n\n    def describe(self):\n        \"\"\"One line for the coach about the player.\"\"\"\n        tr = self.me_track()\n        if tr is not None:\n            b = tr['blob']\n            return (f'  player (its motion followed your movement keys over {len(tr[\"hist\"])} observations): {b!r} '\n                    f'rgb({b.r},{b.g},{b.b}) = s.me()')\n        if self.moves < 8:\n            return '  player: not identified yet (s.me() is None until movement keys have moved it)'\n        if self.follow:\n            return ('  player: the scene scrolls against your movement keys, so the camera follows the player, who '\n                    'keeps its place on screen (usually near the middle; s.me() is None: steer by the scene)')\n        return '  player: no object followed the movement keys (s.me() is None; find it by colour)'\n\n\ndef ctl_palette(cur, prev=None, k=9, tracker=None):\n    \"\"\"Text for the coach: the main colours of the game area with their largest blobs (static ones marked), what\n    moved, and (with a tracker) which object is the player.\"\"\"\n    h, w, _ = cur.shape\n    static = tracker.static_mask() if tracker is not None else None\n    q = (cur >> 5).astype(_np.int32)\n    code = (q[..., 0] << 6) | (q[..., 1] << 3) | q[..., 2]\n    counts = _np.bincount(code.ravel(), minlength=512)\n    total = float(h * w)\n    lines, shown, bg = [], 0, None\n    for c in _np.argsort(-counts, kind='stable'):\n        nc = counts[c]\n        if nc < max(4, total * 0.0002) or shown >= k:\n            break\n        mask = code == c\n        r, g, b = (int(v) for v in cur[mask].mean(0))\n        share = nc / total\n        if not lines and share >= 0.25:\n            lines.append(f'  background ({r},{g},{b}) {share:.0%}')\n            bg = (r, g, b)\n            continue\n        if bg is not None and max(abs(r - bg[0]), abs(g - bg[1]), abs(b - bg[2])) < CTL_TOL:\n            continue\n        bl = ctl_blobs(mask, limit=999, min_n=2, static=static)\n        if not bl:\n            continue\n        shown += 1\n        more = f' (+{len(bl) - 6} more)' if len(bl) > 6 else ''\n        lines.append(f'  ({r},{g},{b}) {100 * share:.1f}%: ' + ' '.join(map(repr, bl[:6])) + more)\n    if prev is not None and prev.shape == cur.shape:\n        mv = ctl_blobs(_np.abs(cur - prev).max(-1) > CTL_TOL, limit=6, min_n=2)\n        lines.append('  moving now: ' + (' '.join(map(repr, mv)) if mv else 'nothing'))\n    if tracker is not None:\n        lines.append(tracker.describe())\n    return '\\n'.join(lines)\n\n\nclass CtlState:\n    \"\"\"What a controller call gets as `s`.\"\"\"\n\n    def __init__(self, cur, prev, mem, t, n, last, tracker=None):\n        self._cur, self._prev, self._cache = cur, prev, {}\n        self.mem, self.t, self.n, self.last = mem, t, n, last\n        self.W = self.H = 1000\n        self.seen = {}\n        self._tracker = tracker if tracker is not None and tracker.view is cur else None\n        self._static = self._tracker.static_mask() if self._tracker is not None else None\n        sh = self._tracker.shift if self._tracker is not None else (0.0, 0.0, 0.0)\n        self.shift = (int(round(sh[0])), int(round(sh[1]))) if sh[2] >= CTL_SHIFT_MIN else (0, 0)\n\n    def find(self, rgb, tol=CTL_TOL, min_n=1):\n        key = ('f', tuple(int(v) for v in list(rgb)[:3]), int(tol), int(min_n))\n        if key not in self._cache:\n            d = _np.abs(self._cur - _np.array(key[1], dtype=_np.int16)).max(-1)\n            self._cache[key] = ctl_blobs(d <= tol, min_n=min_n, img=self._cur, static=self._static)\n        if len(self.seen) < 12:\n            self.seen[('find', key[1], key[2])] = self._cache[key]\n        return list(self._cache[key])\n\n    def moving(self, tol=CTL_TOL, min_n=1):\n        key = ('m', int(tol), int(min_n))\n        if key not in self._cache:\n            if self._prev is None or self._prev.shape != self._cur.shape:\n                self._cache[key] = []\n            else:\n                self._cache[key] = ctl_blobs(_np.abs(self._cur - self._prev).max(-1) > tol, min_n=min_n,\n                                             img=self._cur, static=self._static)\n        if len(self.seen) < 12:\n            self.seen[('moving', key[1])] = self._cache[key]\n        return list(self._cache[key])\n\n    def me(self):\n        \"\"\"The player: the object that has been moving along the held movement keys, or None.\"\"\"\n        if 'me' not in self._cache:\n            self._cache['me'] = self._tracker.me() if self._tracker is not None else None\n        if len(self.seen) < 12:\n            b = self._cache['me']\n            self.seen[('me',)] = [b] if b is not None else []\n        return self._cache['me']\n\n    @staticmethod\n    def _xy(a):\n        return (a.x, a.y) if isinstance(a, Blob) else (float(a[0]), float(a[1]))\n\n    def dist(self, a, b):\n        (ax, ay), (bx, by) = self._xy(a), self._xy(b)\n        return _math.hypot(ax - bx, ay - by)\n\n    def nearest(self, blobs, x, y=None):\n        p = self._xy(x) if y is None else (float(x), float(y))\n        blobs = [b for b in (blobs or []) if isinstance(b, Blob)]\n        return min(blobs, key=lambda b: (b.x - p[0]) ** 2 + (b.y - p[1]) ** 2) if blobs else None\n\n    def pixel(self, x, y):\n        h, w, _ = self._cur.shape\n        px = int(min(w - 1, max(0, x * w / 1000.0)))\n        py = int(min(h - 1, max(0, y * h / 1000.0)))\n        return tuple(int(v) for v in self._cur[py, px])\n\n\nclass _Budget(Exception):\n    pass\n\n\ndef _limited(fn, args, max_lines=CTL_MAX_LINES):\n    \"\"\"Run fn(*args), counting only lines of controller code; too many raises _Budget inside it.\"\"\"\n    left = [max_lines]\n\n    def tracer(frame, event, arg):\n        if frame.f_code.co_filename != _CTL_FILE:\n            return None\n        if event == 'line':\n            left[0] -= 1\n            if left[0] < 0:\n                raise _Budget('too many steps (a loop that does not end?)')\n        return tracer\n    old = _sys.gettrace()\n    _sys.settrace(tracer)\n    try:\n        return fn(*args)\n    finally:\n        _sys.settrace(old)\n\n\ndef ctl_source(text):\n    \"\"\"The controller code in a coach reply (the part after 'CODE:'), without fences or trailing prose.\"\"\"\n    t = text.strip()\n    if '```' in t:\n        parts = t.split('```')\n        if len(parts) >= 2:\n            t = parts[1]\n            if t.lower().startswith('python'):\n                t = t[6:]\n    lines = [l.rstrip() for l in t.splitlines()]\n    start = next((i for i, l in enumerate(lines) if l.lstrip().startswith('def control')), None)\n    if start is None:\n        return ''\n    while start > 0 and _re.match(r'^([A-Za-z_][A-Za-z0-9_]*\\s*=|#)', lines[start - 1]):\n        start -= 1\n    end = next((i for i in range(start + 1, len(lines)) if _FIELD.match(lines[i])), len(lines))\n    body = lines[start:end]\n    lead = min((len(l) - len(l.lstrip()) for l in body if l.strip()), default=0)\n    body = [l[lead:] for l in body]\n    while body and not body[-1].strip():\n        body.pop()\n    for cut in range(min(12, len(body))):\n        src = '\\n'.join(body[:len(body) - cut]).rstrip()\n        try:\n            _ast.parse(src)\n            return src\n        except SyntaxError:\n            continue\n    return '\\n'.join(body)\n\n\ndef ctl_compile(src):\n    \"\"\"(control function, '') or (None, reason). Static checks, then exec with a small set of builtins.\"\"\"\n    if not src or 'def control' not in src:\n        return None, 'no def control(s)'\n    src = '\\n'.join(l for l in src.splitlines() if not _IMPORT_OK.match(l) and not l.lstrip().startswith('#'))\n    if len(src) > CTL_SRC_MAX:\n        return None, f'too long ({len(src)} characters)'\n    try:\n        tree = _ast.parse(src)\n    except SyntaxError as e:\n        return None, f'syntax error line {e.lineno}: {e.msg}'\n    for node in _ast.walk(tree):\n        if isinstance(node, _BAD_NODES):\n            return None, f'{type(node).__name__} is not allowed'\n        if isinstance(node, _ast.Attribute) and node.attr.startswith('_'):\n            return None, f'attribute {node.attr} is not allowed'\n        if isinstance(node, _ast.Name) and (node.id in _BAD_NAMES or node.id.startswith('__')):\n            return None, f'{node.id} is not allowed'\n    g = dict(_MATH_NAMES)\n    g.update({'__builtins__': _SAFE_BUILTINS, 'math': _math, 'random': _random})\n    try:\n        _limited(exec, (compile(tree, _CTL_FILE, 'exec'), g), 5000)\n    except BaseException as e:\n        return None, f'{type(e).__name__}: {str(e)[:80]}'\n    fn = g.get('control')\n    if not callable(fn):\n        return None, 'no def control(s)'\n    return fn, ''\n\n\nclass Controller:\n    \"\"\"A compiled controller and its run state.\"\"\"\n\n    def __init__(self, fn, src, el):\n        self.fn, self.src = fn, src\n        self.t0 = self.renewed = el\n        self.mem, self.n, self.errors, self.still = {}, 0, 0, 0\n        self.last, self.last_t, self.err, self.on, self.stopped = '', -1e9, '', True, ''\n        self.trace = _collections.deque(maxlen=CTL_TRACE)\n        self.last_seen = {}\n\n    def call(self, cur, prev, el, tracker=None):\n        \"\"\"(command line, '') or (None, failure). An empty command line means: keep the current input.\"\"\"\n        s = CtlState(cur, prev, self.mem, el - self.t0, self.n, self.last, tracker)\n        t0 = _time.perf_counter()\n        why = ''\n        try:\n            out = _limited(self.fn, (s,))\n        except BaseException as e:\n            out, why = None, f'{type(e).__name__}: {str(e)[:100]}'\n        dt = _time.perf_counter() - t0\n        self.n += 1\n        if not why and dt > CTL_SLOW_S:\n            why = f'call took {dt * 1000:.0f} ms'\n        if not why and out is not None and not isinstance(out, str):\n            why = f'returned {type(out).__name__}, not a command line'\n        self.last_seen = s.seen\n        if why:\n            self.errors += 1\n            self.err = why\n            self.trace.append(('(error)', {q: len(b) for q, b in s.seen.items()}))\n            return None, why\n        self.errors = 0\n        out = (out or '').strip()\n        line = out.splitlines()[0].strip() if out else ''\n        self.trace.append((line, {q: len(b) for q, b in s.seen.items()}))\n        return line, ''\n\n    def status(self, el):\n        \"\"\"For the coach: running / paused, what each query found in the recent calls, what was sent.\"\"\"\n        if self.on:\n            head = f'running for {el - self.t0:.0f} s ({self.n} calls)'\n        else:\n            head = f'paused ({self.stopped}) after {self.n} calls; CODE: keep resumes it'\n        out = [head]\n        if self.trace:\n            hits, total = _collections.Counter(), _collections.Counter()\n            for _, seen in self.trace:\n                for q, k in seen.items():\n                    total[q] += 1\n                    hits[q] += k > 0\n            for q in list(total)[:8]:\n                name = (f's.find({q[1]}, tol={q[2]})' if q[0] == 'find' else 's.me()' if q[0] == 'me' else\n                        f's.moving(tol={q[1]})')\n                last = self.last_seen.get(q)\n                shown = (' '.join(f'{b!r} rgb({b.r},{b.g},{b.b})' for b in last[:4]) + (f' +{len(last) - 4}' if len(last) > 4 else '')\n                         if last else 'nothing')\n                out.append(f'  {name}: found something in {hits[q]} of the last {total[q]} calls; last call: {shown}')\n            cmds = _collections.Counter(c for c, _ in self.trace)\n            out.append(f'  commands (last {len(self.trace)} calls): '\n                       + ', '.join(f'{(c or \"(keep)\")[:60]} x{k}' for c, k in cmds.most_common(4)))\n        if self.err:\n            out.append(f'  last error: {self.err}')\n        return '\\n'.join(out)\n\n\nCTL_PLAN_EVERY_S = 6.0\nPROBE_OPEN_S = 15.0\nMENU_SCREEN_RE = re.compile(r'title|main menu|start menu|pause menu|game menu|menu screen|on the menu|'\n                            r'start screen|splash|press (any key|a key|space|enter|start)|'\n                            r'click (to |on )?(start|play|begin|continue)|tap to (start|play)|'\n                            r'play button|start button|game ?over|you (died|lose|lost)|try again|retry|'\n                            r'continue\\?|paused|level (complete|cleared|select)|stage clear|victory|'\n                            r'you win|dialog|pop-?up|modal|enter (your )?name|loading', re.I)\n\n\ndef coach_reads_menu(notes):\n    \"\"\"The coach's latest SCREEN line names a screen that waits for a start / continue input.\"\"\"\n    screen = next((l for l in (notes or '').splitlines() if l.upper().startswith('SCREEN')), '')\n    return bool(MENU_SCREEN_RE.search(screen))\n\n\nCTL_COACH = \"\\nFast real-time games (shooters, dodging, racing / steering, paddle and ball, runners, flyers): your replies come every few seconds and the player's every half second, too slow to react. There, write CODE: a Python controller that runs every 0.2 s between replies and plays from the pixels. control(s) returns one line of commands (as above, 0-999 grid), '' to keep the current input, or 'DONE' to hand back. Return the whole input state every call, keys, pointer and fire together (hold ArrowLeft+Space; hold w+Mouse 610 340; wait 100 releases everything).\\n  s.me() -> the player once its motion has followed your movement keys (COLOURS says so); None while unsure (often): then find it by colour\\n  s.find((r, g, b), tol=30) -> blobs of that colour, largest first; blob.x, blob.y = centre, blob.w, blob.h = size, blob.n = pixels, blob.rgb = mean colour, blob.static = unchanged for 5 s (HUD text, labels, walls)\\n  s.moving() -> blobs that changed since the last call;  s.nearest(blobs, x, y) -> the closest blob or None\\n  s.dist(a, b) -> distance of blobs or (x, y) points;  s.mem -> dict kept between calls;  s.t -> seconds running;  math, random\\nUse s.me() when COLOURS names the player, else its colour; if you cannot find it, fire or keep still rather than hold one direction (that pins it in a corner). Skip static blobs when looking for enemies or targets. Take colours from COLOURS (approximate: tol 30-60). No imports, no while loops, no comments; keep it short. CONTROLLER shows what each s.find / s.moving found in the recent calls and the commands sent: fix a colour that finds nothing or the wrong objects. Example (aim at the nearest red enemy and fire, keep a distance):\\ndef control(s):\\n    p = s.me() or s.nearest(s.find((240, 240, 240)), 500, 500)\\n    foes = [f for f in s.find((200, 40, 40), tol=50) if not f.static]\\n    if not p or not foes:\\n        return 'hold Mouse 500 500'\\n    f = s.nearest(foes, p.x, p.y)\\n    away = 'a' if f.x > p.x else 'd'\\n    return f'hold {away}+Mouse {f.x} {f.y}'\\nPaddle / catcher / steering: move toward the target's x (or the track's centre): 'hold ArrowLeft' when it is left of you, 'hold ArrowRight' when right, '' when close.\\nCODE: keep keeps the running controller (and resumes it after a pause), CODE: none stops it. Menus, puzzles that need thought, idle / clicker and management games: CODE: none (2048-like merge puzzles are the exception: a controller cycling the keys plays them fast).\\n\"\n\n\n\ndef T(key):\n    return MANAGER.timing[key]\n\n\nTRAIL_HOLD_MS = 1600\nMAX_PROGRAM_MS = 5000\nIMG_SIDE = 1024\nFROZEN_EPS = 0.004\nBIG_CHANGE = 0.22\nUNSTICK_AFTER = 6\nGRID_OVERLAY = True\n\nCOMMANDS = '''Commands (coordinates are on a 0-999 grid over the screenshot: x 0=left..999=right, y 0=top..999=bottom; the faint magenta lines and labels mark every 100 units; MS = milliseconds):\n  click X Y               left click\n  rclick X Y              right click\n  clicks X Y N            N fast left clicks on one spot (N up to 40, about 16 per second)\n  move X Y [MS]           move the pointer there (hover / aim), then wait MS\n  drag X1 Y1 X2 Y2        press at X1 Y1, drag to X2 Y2, release\n  tap KEY [N]             press KEY once (or N times)\n  hold KEYS [MS]          hold keys together for MS, join keys with + (example: hold ArrowRight+Space 400)\n  hold KEYS+Mouse X Y [MS]  also hold the left mouse button with the pointer at X Y (aim and fire)\n  wait MS                 do nothing\n  type TEXT               type letters\nKeys: single characters (w a s d r 1 2 ...) or ArrowLeft ArrowRight ArrowUp ArrowDown Space Enter Escape Shift Tab Backspace.\nChain commands with \";\" to make a short program that runs in order, e.g.\n  hold ArrowRight 500; hold ArrowRight+ArrowUp 300; hold ArrowRight\n  clicks 480 520 15; click 850 200\n  hold w+Mouse 610 340 600; hold d+Mouse 650 330\nYour program runs to its end (up to 1.5 s) before you are asked again; a final hold without MS keeps going until your next reply, about half a second later. So in fast action games write short programs (0.3-0.8 s) that end with an open hold; write a whole combo (move then jump, click then buy) when you need one; never pad with long waits.\nIn grid, puzzle and turn-based games each tap is one move and holding a key usually moves only once: use tap KEY N there.'''\n\nSYSTEM_ACT = f'''You are an expert video-game player controlling a real-time browser game from screenshots. The game keeps running while you think, so act decisively and keep inputs going. The score counts in-game progress (points, money, levels, distance, ...); doing nothing scores 0.\n\n{COMMANDS}\n\nHow to play well:\n- Follow the brief, the controls, and the NOTES from your coach.\n- If a title, menu, pause, level-complete or game-over screen shows, get back into play: click its button (Play, Start, Retry, Continue, OK, Next) or press the key it names (often Enter or Space).\n- Click exactly on the centre of the buttons and targets you see.\n- If recent inputs caused no visible change, do something different.\n- The magenta grid lines are a coordinate aid, not part of the game.\nReply with ONE line of commands and nothing else.'''\n\nSYSTEM_PLAN = f'''You are an expert video-game player and coach for a real-time browser game you have never seen. You get screenshots from the last seconds (oldest first, the last one is NOW), the brief, your previous notes, and a log of recent inputs with how much the screen changed after each. Work out how this game is played and how to score more, then give the next inputs. The score counts in-game progress (points, money, levels, distance, ...); doing nothing scores 0.\n\n{COMMANDS}\n\nTactics by kind of game (the score is the best value reached in the 10 minutes: after a game over start again at once and try to beat it):\n- Clicker / idle / incremental / tycoon / management: click the main resource button fast (clicks), buy every upgrade, producer or better job as soon as it is affordable, look through every tab and panel for new actions; never press reset, restart, new game or prestige.\n- Tower defence: build towers on free tiles right beside the path (near its start and at bends), upgrade the best ones with spare money, and call the next wave early (Send Next / Next Wave / Start Wave) whenever your towers stand: the wave reached is usually the score.\n- Merge / slide puzzles (2048-like): move fast with a corner strategy: alternate two directions (e.g. Down and Left), use a third when nothing moves, the fourth only when forced; a controller cycling these keys plays it well.\n- Platformer / runner: move toward the goal (usually right or up), jump over gaps, hazards and enemies, collect items; in endless runners jump or duck as each obstacle comes close.\n- Shooter / arena / space: keep firing at the nearest enemy, keep moving but stay away from walls and corners, dodge bullets, pick up power-ups.\n- Racing / driving: hold accelerate and follow the road. In top-down racers Left/Right usually ROTATE the car instead of moving it sideways: steer by the angle between the car's heading and the road ahead; when stuck off the road, reverse briefly, then turn toward it.\n- Puzzle / board / logic / grid movement: work out the rule, make deliberate moves that make progress, never repeat moves that did nothing, restart or skip a level you cannot solve; one tap = one move (tap KEY N), holding a key moves once.\n- Card games (solitaire): move aces and low cards to the foundations first, uncover face-down cards, build down in alternating colours, draw from the stock when nothing else moves.\n- Roguelike / adventure / exploration: explore, fight, pick up items, take exits or stairs to progress, avoid dying.\n- Sports / physics / golf: aim with care and adjust direction and power from what the last shot did. Rhythm: press each lane's key as its note reaches the line.\n- Tutorials and dialogs: read the text and do exactly what it says (\"Press SPACE to continue\", \"Press W several times\"); the game often waits until you do.\n- Title / menu / game-over screens: click Play/Start/Retry or press the key shown (Enter, Space).\n\nReflect like a coach reviewing a replay: if the score stopped rising, a life was lost or the game ended, say in LEARNED what caused it and how to avoid it; keep what worked, drop what did not. Ignore the magenta grid lines, they are not part of the game.\n\nMODE says who plays between your replies. live: the game moves on its own (action, shooters, racing, platformers, rhythm, idle and clicker games, tower defence while a wave runs), or many quick moves beat a few careful ones (2048 and other sliding-tile merge games are always live: their score grows with the number of moves): a fast player follows your PLAN several times a second until your next reply. turns: nothing on screen changes until an input is made, each move counts, and moves are made with the mouse (puzzles with few or limited moves, board and card games, turn-based strategy, golf or aiming between shots): then ONLY your ACT runs, once, exactly as written, and nothing else touches the game until your next reply, which comes as soon as the screen settles. An ACT with no click or drag always plays live. In turns mode think each move through, take positions from the NOW screenshot, chain several moves with ; only when you are sure of them, and check in LEARNED what your last ACT did. When unsure, say live.\n\nThis is one conversation for the whole game: your earlier replies and your reasoning are above, and each new message shows what happened since. Build on what you established; change it where the new screenshots contradict it.\n\nReply in exactly this format, one short line each:\nSCREEN: what is on screen now\nSCORE: the score, money or level shown, or ?\nLEARNED: the rules and facts established so far in this game (carry earlier ones forward while they hold) and what your last inputs did\nPLAN: the best concrete tactic for the next 30 seconds (where to click, which keys, what to avoid)\nMODE: live or turns\nACT: one line of commands to run now (turns: your move, played once as written)'''\nSYSTEM_PLAN = (SYSTEM_PLAN.replace('\\nReply in exactly this format', CTL_COACH + '\\nReply in exactly this format')\n               + '\\nCODE: none, keep, or a controller in a ```python block (fast real-time games only)')\n\n\n_ALIAS = {\n    'space': 'Space', 'spacebar': 'Space', 'enter': 'Enter', 'return': 'Enter', 'esc': 'Escape',\n    'escape': 'Escape', 'tab': 'Tab', 'shift': 'Shift', 'shiftleft': 'Shift', 'lshift': 'Shift',\n    'ctrl': 'Control', 'control': 'Control', 'controlleft': 'Control', 'alt': 'Alt', 'backspace': 'Backspace',\n    'delete': 'Delete', 'del': 'Delete', 'up': 'ArrowUp', 'arrowup': 'ArrowUp', 'uparrow': 'ArrowUp',\n    'down': 'ArrowDown', 'arrowdown': 'ArrowDown', 'downarrow': 'ArrowDown', 'left': 'ArrowLeft',\n    'arrowleft': 'ArrowLeft', 'leftarrow': 'ArrowLeft', 'right': 'ArrowRight', 'arrowright': 'ArrowRight',\n    'rightarrow': 'ArrowRight', 'pageup': 'PageUp', 'pagedown': 'PageDown', 'home': 'Home', 'end': 'End',\n    'insert': 'Insert', '↑': 'ArrowUp', '↓': 'ArrowDown', '←': 'ArrowLeft', '→': 'ArrowRight',\n}\n_LMB = {'mouse', 'lmb', 'mouseleft', 'leftmouse', 'leftclick', 'mouse1', 'leftbutton', 'lclick'}\n_RMB = {'rmb', 'mouseright', 'rightmouse', 'rightclick', 'mouse2', 'rightbutton'}\n_NUM = re.compile(r'^-?\\d+(?:\\.\\d+)?$')\n\n\ndef norm_key(tok):\n    t = tok.strip().strip('\"\\'`.,:[]{}()')\n    if not t:\n        return None\n    low = t.lower()\n    if low in _ALIAS:\n        k = _ALIAS[low]\n    elif len(t) == 1:\n        k = low if t.isalpha() else t\n    elif low in NAMED_LOWER:\n        k = NAMED_LOWER[low]\n    elif re.fullmatch(r'f\\d{1,2}', low):\n        k = low.upper()\n    elif re.fullmatch(r'key[a-z]', low):\n        k = low[3]\n    elif re.fullmatch(r'digit\\d', low):\n        k = low[5]\n    else:\n        return None\n    if NAMED_KEYS and len(k) > 1 and k not in NAMED_KEYS:\n        return NAMED_LOWER.get(k.lower())\n    return k\n\n\ndef _clamp(v, lo, hi):\n    return max(lo, min(hi, v))\n\n\n\n_VERBS = {'click', 'lclick', 'rclick', 'rightclick', 'dblclick', 'doubleclick', 'clicks', 'move', 'hover', 'aim',\n          'drag', 'swipe', 'tap', 'press', 'key', 'hold', 'keys', 'wait', 'sleep', 'idle', 'type', 'skip', 'noop'}\n\n\ndef _pick_line(text):\n    text = text.replace('`', ' ').replace('*', ' ')\n    m = re.search(r'ACT\\s*:\\s*([^\\n]*)', text)\n    if m and m.group(1).strip():\n        return m.group(1)\n    for line in text.splitlines():\n        words = line.replace(';', ' ').split()\n        if words and words[0].lower().rstrip(':') in _VERBS:\n            return line\n    return text.splitlines()[0] if text.strip() else ''\n\n\ndef parse_program(text):\n    ops = []\n    for part in re.split(r'[;|]', _pick_line(text)):\n        toks = re.sub(r'[,()=]', ' ', part).split()\n        if not toks:\n            continue\n        verb = toks[0].lower().rstrip(':')\n        args = toks[1:]\n        nums = [float(a) for a in args if _NUM.match(a)]\n        words = [a for a in args if not _NUM.match(a)]\n        xy = lambda i=0: (_clamp(int(nums[i]), 0, 999), _clamp(int(nums[i + 1]), 0, 999))\n        try:\n            if verb in ('click', 'lclick') and len(nums) >= 2:\n                ops.append({'op': 'click', 'xy': xy(), 'b': 'left'})\n            elif verb in ('rclick', 'rightclick') and len(nums) >= 2:\n                ops.append({'op': 'click', 'xy': xy(), 'b': 'right'})\n            elif verb in ('dblclick', 'doubleclick') and len(nums) >= 2:\n                ops.append({'op': 'clicks', 'xy': xy(), 'n': 2})\n            elif verb == 'clicks' and len(nums) >= 2:\n                n = int(nums[2]) if len(nums) >= 3 else 10\n                ops.append({'op': 'clicks', 'xy': xy(), 'n': _clamp(n, 1, 40)})\n            elif verb in ('move', 'hover', 'aim') and len(nums) >= 2:\n                ms = int(nums[2]) if len(nums) >= 3 else 0\n                ops.append({'op': 'move', 'xy': xy(), 'ms': _clamp(ms, 0, 3000)})\n            elif verb in ('drag', 'swipe') and len(nums) >= 4:\n                ops.append({'op': 'drag', 'xy': xy(0), 'xy2': xy(2)})\n            elif verb in ('tap', 'press', 'key') and words:\n                keys = [norm_key(k) for w in words for k in w.split('+')]\n                keys = [k for k in keys if k]\n                n = _clamp(int(nums[0]), 1, 20) if nums else 1\n                if len(keys) == 1:\n                    ops.append({'op': 'tap', 'key': keys[0], 'n': n})\n                elif keys:\n                    ops.append({'op': 'hold', 'keys': keys, 'buttons': [], 'xy': None, 'ms': 120})\n            elif verb in ('hold', 'keys') or (verb not in _VERBS and norm_key(toks[0]) and len(toks[0]) > 1):\n                if verb not in ('hold', 'keys'):\n                    words = [toks[0]] + words\n                keys, buttons = [], []\n                for w in words:\n                    for k in w.split('+'):\n                        lk = k.lower().strip()\n                        if lk in _LMB:\n                            buttons.append('left')\n                        elif lk in _RMB:\n                            buttons.append('right')\n                        else:\n                            nk = norm_key(k)\n                            if nk and nk not in keys:\n                                keys.append(nk)\n                pos, ms = None, None\n                if len(nums) >= 3:\n                    pos, ms = xy(), int(nums[2])\n                elif len(nums) == 2:\n                    pos = xy()\n                elif len(nums) == 1:\n                    ms = int(nums[0])\n                if keys or buttons:\n                    ops.append({'op': 'hold', 'keys': keys, 'buttons': sorted(set(buttons)), 'xy': pos,\n                                'ms': None if ms is None else _clamp(ms, 0, 3000)})\n            elif verb in ('wait', 'sleep', 'idle'):\n                ops.append({'op': 'wait', 'ms': _clamp(int(nums[0]) if nums else 300, 0, 3000)})\n            elif verb == 'type':\n                txt = part.split(None, 1)[1].strip().strip('\"\\'') if len(part.split(None, 1)) > 1 else ''\n                if txt:\n                    ops.append({'op': 'type', 'text': txt[:30]})\n            elif verb in ('skip', 'noop'):\n                ops.append({'op': 'wait', 'ms': 300})\n        except (ValueError, IndexError):\n            continue\n        if len(ops) >= 12:\n            break\n    return ops\n\n\ndef fmt_program(ops):\n    out = []\n    for o in ops:\n        k = o['op']\n        if k == 'click':\n            out.append(f\"{'click' if o['b'] == 'left' else 'rclick'} {o['xy'][0]} {o['xy'][1]}\")\n        elif k == 'clicks':\n            out.append(f\"clicks {o['xy'][0]} {o['xy'][1]} {o['n']}\")\n        elif k == 'move':\n            out.append(f\"move {o['xy'][0]} {o['xy'][1]}\" + (f\" {o['ms']}\" if o['ms'] else ''))\n        elif k == 'drag':\n            out.append(f\"drag {o['xy'][0]} {o['xy'][1]} {o['xy2'][0]} {o['xy2'][1]}\")\n        elif k == 'tap':\n            out.append(f\"tap {o['key']}\" + (f\" {o['n']}\" if o['n'] > 1 else ''))\n        elif k == 'hold':\n            ks = '+'.join(o['keys'] + (['Mouse'] if 'left' in o['buttons'] else []))\n            s = f\"hold {ks}\"\n            if o['xy']:\n                s += f\" {o['xy'][0]} {o['xy'][1]}\"\n            if o['ms'] is not None:\n                s += f\" {o['ms']}\"\n            out.append(s)\n        elif k == 'wait':\n            out.append(f\"wait {o['ms']}\")\n        elif k == 'type':\n            out.append(f\"type {o['text']}\")\n    return '; '.join(out)\n\n\n\ndef _as_dict(t):\n    if isinstance(t, dict):\n        return t\n    if hasattr(t, 'model_dump'):\n        return t.model_dump()\n    if dataclasses.is_dataclass(t):\n        return dataclasses.asdict(t)\n    return dict(getattr(t, '__dict__', {}))\n\n\nclass ToolTable:\n    def __init__(self, tools):\n        self.schemas = {}\n        for t in tools or []:\n            d = _as_dict(t)\n            name = d.get('name') or getattr(t, 'name', None)\n            schema = d.get('parameters') or d.get('input_schema') or d.get('schema') or d.get('params') or {}\n            if name:\n                self.schemas[str(name)] = schema if isinstance(schema, dict) else {}\n        self.has = lambda n: (not self.schemas) or n in self.schemas\n        seq = self.schemas.get('sequence', {})\n        steps = (seq.get('properties') or {}).get('steps') or {}\n        items = steps.get('items') or {}\n        self.step_fields = set((items.get('properties') or {}).keys())\n        self.max_steps = int(steps.get('maxItems') or 200)\n        dur = (items.get('properties') or {}).get('duration_ms') or {}\n        self.max_dur = int(dur.get('maximum') or 10000)\n\n    def props(self, name):\n        return set(((self.schemas.get(name) or {}).get('properties') or {}).keys())\n\n\n\nclass Compiler:\n    def __init__(self, W, H, table, pointer, box=None):\n        self.W, self.H, self.t = W, H, table\n        self.box = box or (0, 0, W, H)\n        self.px, self.py = pointer if pointer else (W // 2, H // 2)\n        self.committed_ms = 0\n\n    def pix(self, xy):\n        x0, y0, x1, y1 = self.box\n        return (int(round(x0 + xy[0] * (x1 - x0 - 1) / 999)), int(round(y0 + xy[1] * (y1 - y0 - 1) / 999)))\n\n    def single(self, o):\n        \"\"\"One op as a plain tool, when that is enough (fewer moving parts, never refused for length).\"\"\"\n        t = self.t\n        if o['op'] == 'click' and t.has('click'):\n            x, y = self.pix(o['xy'])\n            p = {'x': x, 'y': y}\n            if o['b'] != 'left':\n                if 'button' not in t.props('click'):\n                    return None\n                p['button'] = o['b']\n            self.px, self.py = x, y\n            return Action('click', p)\n        if o['op'] == 'tap' and o['n'] == 1 and t.has('press_key'):\n            return Action('press_key', {'key': o['key']})\n        if o['op'] == 'move' and not o['ms'] and t.has('move'):\n            x, y = self.pix(o['xy'])\n            self.px, self.py = x, y\n            return Action('move', {'x': x, 'y': y})\n        if o['op'] == 'drag' and t.has('drag'):\n            props = t.props('drag')\n            (x1, y1), (x2, y2) = self.pix(o['xy']), self.pix(o['xy2'])\n            if {'x1', 'y1', 'x2', 'y2'} <= props:\n                self.px, self.py = x2, y2\n                return Action('drag', {'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2})\n        return None\n\n    def sequence(self, ops):\n        steps, total, open_ms = [], 0, 0\n        cap = max(4, self.t.max_steps) - 1\n\n        def add(keys, buttons, ms, pos=None):\n            nonlocal total\n            if len(steps) >= cap:\n                return\n            if pos is not None:\n                self.px, self.py = pos\n            ms = int(_clamp(ms, 0, self.t.max_dur))\n            steps.append({'keys': list(keys), 'buttons': list(buttons), 'x': self.px, 'y': self.py,\n                          'duration_ms': ms})\n            total += ms\n\n        for i, o in enumerate(ops):\n            if total >= MAX_PROGRAM_MS or len(steps) >= cap:\n                break\n            last = i == len(ops) - 1\n            k = o['op']\n            if k == 'click':\n                add([], [], 20, self.pix(o['xy'])); add([], [o['b']], 50); add([], [], 40)\n            elif k == 'clicks':\n                add([], [], 20, self.pix(o['xy']))\n                for _ in range(o['n']):\n                    add([], ['left'], 30); add([], [], 30)\n            elif k == 'move':\n                add([], [], max(40, o['ms']), self.pix(o['xy']))\n            elif k == 'drag':\n                (x1, y1), (x2, y2) = self.pix(o['xy']), self.pix(o['xy2'])\n                add([], [], 30, (x1, y1)); add([], ['left'], 60, (x1, y1))\n                for j in range(1, 7):\n                    add([], ['left'], 30, (x1 + (x2 - x1) * j // 6, y1 + (y2 - y1) * j // 6))\n                add([], ['left'], 60, (x2, y2)); add([], [], 30)\n            elif k == 'tap':\n                for _ in range(o['n']):\n                    add([o['key']], [], 70); add([], [], 40)\n            elif k == 'hold':\n                ms = o['ms'] if o['ms'] is not None else (TRAIL_HOLD_MS if last else 300)\n                if last and o['ms'] is None:\n                    open_ms = ms\n                add(o['keys'], o['buttons'], ms, self.pix(o['xy']) if o['xy'] else None)\n            elif k == 'wait':\n                add([], [], o['ms'])\n            elif k == 'type':\n                for ch in o['text']:\n                    key = 'Space' if ch == ' ' else (ch.lower() if ch.isalpha() else ch)\n                    add([key], [], 50); add([], [], 30)\n        steps.append({'keys': [], 'buttons': [], 'x': self.px, 'y': self.py, 'duration_ms': 0})\n        self.committed_ms = max(0, total - open_ms)\n        if self.t.step_fields:\n            steps = [{k: v for k, v in s.items() if k in self.t.step_fields} for s in steps]\n        return Action('sequence', {'steps': steps})\n\n    def fallback(self, o):\n        \"\"\"Without `sequence`: the first op as the closest single tool.\"\"\"\n        a = self.single(o)\n        if a is not None:\n            return a\n        t = self.t\n        if o['op'] in ('click', 'clicks') and t.has('click'):\n            x, y = self.pix(o['xy'])\n            self.px, self.py = x, y\n            return Action('click', {'x': x, 'y': y})\n        if o['op'] == 'tap' and t.has('press_key'):\n            return Action('press_key', {'key': o['key']})\n        if o['op'] == 'hold' and o['keys']:\n            props = t.props('hold_keys')\n            if 'hold_keys' in t.schemas and 'keys' in props:\n                p = {'keys': o['keys']}\n                for name in ('duration_ms', 'ms', 'duration'):\n                    if name in props:\n                        p[name] = o['ms'] if o['ms'] is not None else TRAIL_HOLD_MS\n                return Action('hold_keys', p)\n            if t.has('press_key'):\n                return Action('press_key', {'key': o['keys'][0]})\n        if o['op'] == 'hold' and o['xy'] and t.has('click'):\n            x, y = self.pix(o['xy'])\n            return Action('click', {'x': x, 'y': y})\n        return Action('skip')\n\n    def compile(self, ops, use_sequence):\n        if not ops:\n            return Action('skip')\n        if len(ops) == 1:\n            a = self.single(ops[0])\n            if a is not None:\n                return a\n        if use_sequence and self.t.has('sequence'):\n            return self.sequence(ops)\n        return self.fallback(ops[0])\n\n\n\ndef _font(size):\n    try:\n        return ImageFont.load_default(size=size)\n    except Exception:\n        return ImageFont.load_default()\n\n\ndef grid_overlay(img):\n    \"\"\"Faint lines every 100 units of the 0-999 action grid with edge labels. The labels sit on the model's own\n    normalised scale, so they anchor its coordinates without changing the mapping.\"\"\"\n    im = img.convert('RGBA')\n    w, h = im.size\n    layer = Image.new('RGBA', im.size, (0, 0, 0, 0))\n    d = ImageDraw.Draw(layer)\n    fs = max(10, min(w, h) // 45)\n    font = _font(fs)\n    for v in range(100, 1000, 100):\n        x = round(v * (w - 1) / 999)\n        y = round(v * (h - 1) / 999)\n        d.line([(x, 0), (x, h)], fill=(255, 0, 255, 46), width=1)\n        d.line([(0, y), (w, y)], fill=(255, 0, 255, 46), width=1)\n        for (tx, ty) in ((x + 2, 1), (1, y + 1)):\n            d.rectangle([tx - 1, ty - 1, tx + 3 * fs * 0.62, ty + fs + 1], fill=(0, 0, 0, 120))\n            d.text((tx, ty), str(v), fill=(255, 255, 255, 220), font=font)\n    return Image.alpha_composite(im, layer).convert('RGB')\n\n\n\ndef _small(img):\n    return np.asarray(img.convert('L').resize((96, 54), Image.BILINEAR), dtype=np.float32) / 255.0\n\n\ndef _screen_key(small):\n    q = (small[::6, ::6] * 7).astype(np.uint8)\n    return hashlib.md5(q.tobytes()).hexdigest()[:12]\n\n\ndef _jpeg_of(item):\n    if isinstance(item, (bytes, bytearray)):\n        return bytes(item)\n    if isinstance(item, (tuple, list)):\n        for v in item:\n            if isinstance(v, (bytes, bytearray)):\n                return bytes(v)\n    for name in ('image', 'jpeg', 'data'):\n        v = getattr(item, name, None)\n        if isinstance(v, (bytes, bytearray)):\n            return bytes(v)\n    return None\n\n\ndef _refusal(last):\n    \"\"\"Error text if the previous reply was refused, else ''.\"\"\"\n    if last is None:\n        return ''\n    d = last if isinstance(last, dict) else _as_dict(last)\n    if not d:\n        s = str(last)\n        return s[:160] if re.search(r'refus|invalid|error', s, re.I) else ''\n    ok = d.get('ok', True)\n    err = d.get('error') or d.get('reason') or ''\n    if ok is False or err:\n        return str(err or 'refused')[:160]\n    return ''\n\n\n\nUNSTICK = [\n    'click 500 500', 'tap Enter', 'tap Space', 'click 500 620', 'click 500 760', 'tap ArrowDown; tap Enter',\n    'click 500 380', 'hold ArrowRight 600; tap ArrowUp', 'click 500 880', 'click 320 500',\n]\n\n\nfrom concurrent.futures import ThreadPoolExecutor\n\nCOACH_STALE_S = 75.0\n\n\nclass BackgroundCoach:\n    \"\"\"One outstanding planner request across games (after lightningv08); the second server slot stays for the actor.\"\"\"\n\n    def __init__(self, client):\n        self.client = client\n        self.pool = ThreadPoolExecutor(max_workers=1)\n        self.current = None\n\n    def available(self):\n        return self.current is None or self.current.done()\n\n    def start(self, request):\n        self.current = self.pool.submit(self.client.generate, *request)\n        return self.current\n\n\nBACKGROUND_COACH = BackgroundCoach(FlashNextBackend(FLASH_URL, SERVED_MODEL_NAME))\n\n\n\nCOMMIT_MAX_S = 1.5\nCROP = True\nCROP_TOL = 20\nCROP_MIN_CUT = 0.15\nCROP_MIN_SIDE = 0.2\nCROP_MARGIN = 0.03\nUPSCALE_TO = 448\n\n\ndef content_box(frame):\n    \"\"\"Bounding box (frame px) of everything that differs from a flat page colour around the frame, or None\n    when the frame's border is not one flat colour (the game reaches the edge of the page).\"\"\"\n    fw, fh = frame.size\n    k = 4 if min(fw, fh) >= 400 else 1\n    a = np.asarray(frame.reduce(k) if k > 1 else frame, dtype=np.int16)\n    h, w, _ = a.shape\n    ring = np.concatenate([a[:2].reshape(-1, 3), a[-2:].reshape(-1, 3),\n                           a[:, :2].reshape(-1, 3), a[:, -2:].reshape(-1, 3)])\n    bg = np.median(ring, axis=0)\n    if (np.abs(ring - bg).max(1) > CROP_TOL).mean() > 0.03:\n        return None\n    mask = np.abs(a - bg).max(2) > CROP_TOL\n    rows = np.flatnonzero(mask.sum(1) >= 2)\n    cols = np.flatnonzero(mask.sum(0) >= 2)\n    if rows.size == 0 or cols.size == 0:\n        return (fw * 0.5, fh * 0.5, fw * 0.5, fh * 0.5)\n    sx, sy = fw / w, fh / h\n    return (cols[0] * sx, rows[0] * sy, (cols[-1] + 1) * sx, (rows[-1] + 1) * sy)\n\n\nTURN_SETTLE_S = 1.2\nTURN_SETTLE_MAX_S = 4.0\nTURN_QUIET_S = 3.0\nTURN_LIVE_EPS = 0.008\nTURN_LIVE_FRAMES = 3\n\nJOURNAL_N = 8\nJOURNAL_FIELD_MAX = 400\nJOURNAL_MAX_CHARS = 4000\nJOURNAL_NOTE_MAX = 450\n\nDIFF_EPS = 24\nDIFF_MIN_SHARE = 0.0005\n\n\nclass QwenAgent:\n    def __init__(self):\n        self.last_elapsed = float('inf')\n        self.desc = None\n        self.table, self._tools_id = ToolTable([]), None\n        self._new_game()\n\n\n    def _new_game(self):\n        print('coach thinking so far:', COACH_STATS)\n        self.steps = 0\n        self.notes = ''\n        self.big_before = None\n        self.convo = CoachConvo()\n        self.journal = []\n        self.failure_notes = deque(maxlen=3)\n        self.reflection_requested_at = None\n        self.turn_hold, self.turn_ops, self.turn_until, self.turn_t = False, None, None, 0.0\n        self.turn_live, self.turn_live_prev, self.turn_moves, self.turn_still = 0.0, 0.0, 0, 0\n        self.turn_live_frames = 0\n        self.last_prog_s = 0.0\n        self.plan_t = None\n        self.pending_plan = None\n        self.log = deque(maxlen=8)\n        self.frames = deque(maxlen=48)\n        self.prev_small = None\n        self.frozen = 0\n        self.scores = deque(maxlen=6)\n        self.pointer = None\n        self.use_sequence = True\n        self.seq_refusals = 0\n        self.last_tool = None\n        self.noop = {}\n        self.unstick_i = 0\n        self.last_action = 'none'\n        self.thought_s = 0.0\n        self.mode = ''\n        self.run_entry = None\n        self.next_entry = None\n        self.commit_until = -1.0\n        self.lat_est = 0.4\n        self.win_active = 0.0\n        self.union, self.full = None, False\n        self.box = self.fbox = None\n        self.view_box = None\n        self.ctl = None\n        self.ctl_cur = self.ctl_prev = None\n        self.ctl_note = ''\n        self.ctl_events = []\n        self.ctl_track = CtlTracker()\n        self.ctl_vnow = None\n\n\n    def step(self, obs, tools):\n        t0 = time.time()\n        pad = T('ACT_SECONDS')\n        try:\n            action, pad = self._step(obs, tools)\n        except Exception as e:\n            print('agent error:', repr(e)[:300])\n            action = Action('skip')\n        self.thought_s = time.time() - t0\n        time.sleep(max(0.0, pad - self.thought_s))\n        return action\n\n\n    def _step(self, obs, tools):\n        el = float(getattr(obs, 'elapsed_s', 0.0) or 0.0)\n        info = getattr(obs, 'info', None) or {}\n        desc = str(info.get('description', ''))\n        if el < self.last_elapsed - 0.5 or (self.desc is not None and desc != self.desc):\n            self._new_game()\n        self.desc = desc\n        self.last_elapsed = el\n        if id(tools) != self._tools_id:\n            self.table, self._tools_id = ToolTable(tools), id(tools)\n\n        frame = Image.open(io.BytesIO(obs.image)).convert('RGB')\n        W = int(info.get('width') or frame.size[0])\n        H = int(info.get('height') or frame.size[1])\n\n\n        small = _small(frame)\n        delta = 1.0 if self.prev_small is None else float(np.abs(small - self.prev_small).mean())\n        motion = 0.0\n        recent = list(getattr(obs, 'frames', None) or [])\n        if len(recent) >= 2:\n            a, b = _jpeg_of(recent[0]), _jpeg_of(recent[-1])\n            if a and b:\n                motion = float(np.abs(_small(Image.open(io.BytesIO(b))) - _small(Image.open(io.BytesIO(a)))).mean())\n        active = max(delta, motion) if self.prev_small is not None else 1.0\n\n\n        if self.run_entry is not None and self.prev_small is not None:\n            e = self.run_entry\n            e['change'] = max(e['change'] or 0.0, delta)\n            e['active'] = max(e['active'], active)\n        ran = self.run_entry\n        if self.next_entry is not None:\n            self._finish(self.run_entry)\n            self.run_entry, self.next_entry = self.next_entry, None\n            self.lat_est = _clamp(0.7 * self.lat_est + 0.3 * (el - self.run_entry['t']), 0.2, 1.5)\n            self.commit_until = el + self.run_entry['commit']\n        self.win_active = max(self.win_active, active)\n        self.turn_still = self.turn_still + 1 if active < FROZEN_EPS else 0\n        self.prev_small = small\n        skey = _screen_key(small)\n\n        refused = _refusal(getattr(obs, 'last_action', None))\n        if refused and self.last_tool == 'sequence':\n            self.seq_refusals += 1\n            if self.seq_refusals >= 3:\n                self.use_sequence = False\n        elif self.last_tool == 'sequence':\n            self.seq_refusals = 0\n\n        self._update_crop(frame, W, H)\n        if delta > BIG_CHANGE and self.frames and self.steps > 2:\n            self.big_before = (self.frames[-1][0], self.frames[-1][1], el)\n        self.frames.append((el, obs.image))\n        try:\n            held = ran['cmd'] if ran is not None and el - ran['t'] < 2.0 else None\n            self.ctl_vnow = ctl_view(frame, self.fbox)\n            self.ctl_track.update(self.ctl_vnow, el, held, scene_change=delta > BIG_CHANGE)\n        except Exception as e:\n            print('ctl tracker error:', repr(e)[:160])\n            self.ctl_vnow = None\n        self.steps += 1\n\n        if not MANAGER.ready():\n            self.mode = 'no-model'\n            ops = parse_program(UNSTICK[self.unstick_i % len(UNSTICK)])\n            self.unstick_i += 1\n            return self._send(ops, W, H, el, None), 1.0\n\n        since = None if self.plan_t is None else el - self.plan_t\n        need_plan = (since is None or since >= (CTL_PLAN_EVERY_S if self.ctl is not None and self.ctl.on\n                                               else T('PLAN_EVERY_S'))\n                     or (self.frozen >= 3 and since >= T('PLAN_MIN_GAP_S'))\n                     or (delta > BIG_CHANGE and since >= T('PLAN_MIN_GAP_S'))\n                     or (self._looping() and since >= T('PLAN_MIN_GAP_S')))\n\n        if self.pending_plan is not None and self.pending_plan.done():\n            try:\n                advice = self.pending_plan.result()\n            except Exception as e:\n                print('coach error:', repr(e)[:200])\n                advice = ''\n            self.pending_plan = None\n            if advice and el - self.plan_t <= COACH_STALE_S:\n                self._read_advice(advice, self.plan_t)\n        if self.turn_hold and not (self.ctl is not None and self.ctl.on):\n\n            need_plan = (self.turn_ops is None and self.turn_until is not None and el >= self.turn_until\n                         and (self.turn_still >= 3 or el >= self.turn_until + TURN_SETTLE_MAX_S))\n        if need_plan and self.pending_plan is None and BACKGROUND_COACH.available():\n            self.pending_plan = BACKGROUND_COACH.start(self._plan_request(info, el, refused))\n            self.plan_t = el\n\n\n        if self.ctl is not None and self.ctl.on:\n            res = self._ctl_step(frame, el, delta, refused, W, H, skey)\n            if res is not None:\n                return res\n\n\n        if self.turn_hold and not (self.ctl is not None and self.ctl.on):\n            if el - self.turn_t > COACH_STALE_S + 15.0:\n                self.turn_hold, self.turn_ops = False, None\n            elif self.turn_ops:\n                ops, self.turn_ops = self.turn_ops, None\n                self.mode = 'turn'\n                self.turn_moves += 1\n                act = self._send(ops, W, H, el, skey)\n                self.turn_until = el + self.lat_est + self.last_prog_s + TURN_SETTLE_S\n                return act, 0.0\n            else:\n                if self.turn_until is not None and el >= self.turn_until + TURN_QUIET_S:\n                    self.turn_live = max(self.turn_live, active)\n                    self.turn_live_frames = self.turn_live_frames + 1 if delta >= TURN_LIVE_EPS else 0\n                    if self.turn_live_frames >= TURN_LIVE_FRAMES:\n                        self.turn_hold, self.turn_ops, self.turn_until = False, None, None\n                        print(f'Turn Mode: returned control to the fast actor at {el:.1f}s', flush=True)\n                if self.turn_hold:\n                    self.mode = 'turn-wait'\n                    return Action('skip'), 0.0\n\n\n\n        if (self.run_entry is not None and el + self.lat_est < self.commit_until - 0.05\n                and delta <= BIG_CHANGE and not refused):\n            self.mode = 'commit'\n            return Action('skip'), 0.0\n\n        self.frozen = self.frozen + 1 if self.win_active < FROZEN_EPS else 0\n        self.win_active = 0.0\n\n        if (self.frozen >= UNSTICK_AFTER and self.frozen % 2 == 0\n                and (coach_reads_menu(self.notes) or (self.frozen >= 60 and self.frozen % 8 == 0))):\n            self.mode = 'unstick'\n            text = UNSTICK[self.unstick_i % len(UNSTICK)]\n            self.unstick_i += 1\n        else:\n            self.mode = 'act'\n            img = self._view(frame)\n            try:\n                text = MANAGER.generate(SYSTEM_ACT, [img], self._act_prompt(info, el, refused, skey), '',\n                                        T('ACT_MAX_TOKENS'), 'line')\n            except Exception as e:\n                print('actor error:', repr(e)[:160])\n                text = ''\n\n        ops = parse_program(text)\n        if self.mode == 'act' and not ops and self.frozen < 3:\n            good = self._last_good()\n            if good:\n                ops, self.mode = good, 'repeat'\n        return self._send(ops, W, H, el, skey), T('ACT_SECONDS')\n\n    def _send(self, ops, W, H, el, skey):\n        comp = Compiler(W, H, self.table, self.pointer, self.box)\n        action = comp.compile(ops, self.use_sequence)\n        self.last_prog_s = comp.committed_ms / 1000.0\n        self.pointer = (comp.px, comp.py)\n        self.last_tool = action.tool\n        cmd = fmt_program(ops) or 'skip'\n        self.last_action = f'[{self.mode}] {cmd}'\n        entry = {'t': el, 'cmd': cmd, 'change': None, 'active': 0.0, 'key': skey if ops else None,\n                 'ops': ops if self.mode in ('act', 'repeat') and ops else None,\n                 'commit': min(comp.committed_ms / 1000.0, COMMIT_MAX_S) if action.tool == 'sequence' else 0.0}\n        self.log.append(entry)\n        self.next_entry = entry\n        return action\n\n    def _finish(self, e):\n        \"\"\"A program was replaced: if the screen never moved while it ran, remember it did nothing here.\"\"\"\n        if e is not None and e['key'] and e['change'] is not None and e['active'] < FROZEN_EPS:\n            self.noop.setdefault(e['key'], set()).add(e['cmd'])\n\n    def _last_good(self):\n        for e in reversed(list(self.log)[-5:]):\n            if e['ops'] and e['change'] is not None and e['active'] >= FROZEN_EPS:\n                return e['ops']\n        return None\n\n\n    def _update_crop(self, frame, W, H):\n        if not CROP or self.full:\n            self.box = self.fbox = None\n            return\n        b = content_box(frame)\n        if b is None:\n            self.full, self.box, self.fbox = True, None, None\n            return\n        u = self.union\n        self.union = b if u is None else (min(u[0], b[0]), min(u[1], b[1]), max(u[2], b[2]), max(u[3], b[3]))\n        fw, fh = frame.size\n        x0, y0, x1, y1 = self.union\n        x0, y0 = max(0.0, x0 - CROP_MARGIN * fw), max(0.0, y0 - CROP_MARGIN * fh)\n        x1, y1 = min(float(fw), x1 + CROP_MARGIN * fw), min(float(fh), y1 + CROP_MARGIN * fh)\n        if (x1 - x0 < CROP_MIN_SIDE * fw or y1 - y0 < CROP_MIN_SIDE * fh\n                or (x1 - x0) * (y1 - y0) > (1 - CROP_MIN_CUT) * fw * fh):\n            self.box = self.fbox = None\n            return\n        self.fbox = tuple(int(round(v)) for v in (x0, y0, x1, y1))\n        sx, sy = W / fw, H / fh\n        self.box = (int(round(x0 * sx)), int(round(y0 * sy)), int(round(x1 * sx)), int(round(y1 * sy)))\n\n    def _view(self, frame):\n        \"\"\"What the model sees: the game area (or the whole frame), at least UPSCALE_TO px, grid on top.\"\"\"\n        im = frame.crop(self.fbox) if self.fbox else frame.copy()\n        side = max(im.size)\n        if side < UPSCALE_TO:\n            k = min(3, -(-UPSCALE_TO // side))\n            im = im.resize((im.size[0] * k, im.size[1] * k), Image.NEAREST)\n        im.thumbnail((IMG_SIDE, IMG_SIDE))\n        self.view_box = self.box\n        return grid_overlay(im) if GRID_OVERLAY else im\n\n    def _looping(self):\n        if len(self.log) < 4:\n            return False\n        last = list(self.log)[-4:]\n        same = len({e['cmd'] for e in last}) == 1\n        changes = [e['change'] for e in last if e['change'] is not None]\n        return same and bool(changes) and max(changes) < 0.02\n\n\n    def _brief(self, info):\n        parts = []\n        for key in ('title', 'genre'):\n            if info.get(key):\n                parts.append(f'{key.capitalize()}: {info[key]}')\n        parts.append(f\"Brief: {info.get('description', '')}\")\n        parts.append(f\"Controls: {info.get('controls', '')}\")\n        return '\\n'.join(parts)\n\n    def _log_text(self, n):\n        rows = []\n        for e in list(self.log)[-n:]:\n            ch = 'not seen yet' if e['change'] is None else f\"{100 * e['change']:.1f}%\"\n            rows.append(f\"  t={e['t']:.0f}s: {e['cmd'][:90]} -> screen change while it ran: {ch}\")\n        return '\\n'.join(rows) if rows else '  (none yet)'\n\n    def _warnings(self, refused, skey):\n        w = []\n        if refused:\n            w.append(f'The game refused your previous input: {refused}')\n        if self.frozen >= 3:\n            w.append(f'The screen has not changed for {self.frozen} replies: your inputs are not working. '\n                     'Try something different (click a visible button, Enter, Space, other keys).')\n        if self._looping():\n            w.append('You repeated the same input 4 times with almost no effect. Change it.')\n        dead = sorted(self.noop.get(skey, ()))[:5]\n        if dead:\n            w.append('On this screen these inputs did nothing: ' + ' | '.join(d[:60] for d in dead))\n        return '\\n'.join(w)\n\n    def _time(self, info, el):\n        rem = info.get('remaining_s')\n        return f'Game time: {el:.0f} s played' + (f', {float(rem):.0f} s left.' if rem is not None else '.')\n\n    def _act_prompt(self, info, el, refused, skey):\n        text = [self._brief(info), self._time(info, el)]\n        if self.notes:\n            text.append('NOTES from your coach:\\n' + self.notes)\n        if self.failure_notes:\n            text.append('Lessons from earlier failed attempts:\\n' + '\\n'.join(self.failure_notes))\n        text.append('Recent inputs (oldest first):\\n' + self._log_text(4))\n        w = self._warnings(refused, skey)\n        if w:\n            text.append('WARNING: ' + w)\n        text.append('The screenshot is NOW. Your commands:')\n        return '\\n'.join(text)\n\n    def _plan_request(self, info, el, refused):\n        imgs = self._plan_images(el)\n        if self.convo.turns:\n            imgs = imgs[-2:]\n        text = ([] if self.convo.turns else [self._brief(info)]) + [self._time(info, el)]\n        if self.convo.turns:\n            pass\n        elif self.journal:\n            text.append(self._journal_text(el))\n        elif self.notes:\n            text.append('Your previous notes:\\n' + self.notes)\n        if self.scores:\n            text.append('Score readings so far: ' + ', '.join(f'{t:.0f}s: {s}' for t, s in self.scores))\n        text.append('Recent inputs (oldest first):\\n' + self._log_text(8))\n        w = self._warnings(refused, _screen_key(self.prev_small))\n        if w:\n            text.append('WARNING: ' + w)\n        if self.turn_hold:\n            t = (f'MODE turns: only your ACT lines play ({self.turn_moves} moves so far); nothing else touched '\n                 'the game since your last reply.')\n            if self.turn_live_prev >= TURN_LIVE_EPS:\n                t += (f' But with no input the screen kept changing by itself (up to '\n                      f'{100 * self.turn_live_prev:.1f}% a step): if things move on their own, the game is live.')\n            text.append(t)\n        if self.failure_notes:\n            text.append('Lessons from earlier failed attempts:\\n' + '\\n'.join(self.failure_notes))\n        text.append(self._ctl_brief(el))\n        self.reflection_requested_at = None\n        bb = self.big_before\n        if bb is not None and (self.plan_t is None or bb[2] > self.plan_t):\n            if all(abs(t - bb[0]) > 0.5 for t, _ in imgs):\n                try:\n                    imgs = [(bb[0], self._view(Image.open(io.BytesIO(bb[1])).convert('RGB')))] + imgs\n                    text.append(f'The screen changed completely at t={bb[2]:.0f}s (a game over, a new level or a '\n                                f'menu?). The FIRST image is the screen just before that, at t={bb[0]:.0f}s: '\n                                'check it for what happened - what ended the run, or what was completed.')\n                except Exception as e:\n                    print('death frame error:', repr(e)[:120])\n            self.big_before = None\n            self.reflection_requested_at = el\n            text.append('Before any CODE block, add REFLECT only if the frames and action history show a '\n                        'failed attempt you can learn from. Use one short line in the form '\n                        'REFLECT: cause: <why it failed>; change: <one different action to try>. '\n                        'Omit REFLECT on successful transitions or if the cause is unclear.')\n        ages = ', '.join(f'{el - t:.0f} s ago' for t, _ in imgs[:-1])\n        diff = self._diff_image(imgs[-2][1], imgs[-1][1]) if len(imgs) >= 2 else None\n        if diff is not None:\n            text.append(f'Screenshots: {ages + \", \" if ages else \"\"}and NOW, then a CHANGES image: the pixels '\n                        'that changed from the screenshot before NOW to NOW in their own colours, everything '\n                        'unchanged dark grey.')\n            imgs = imgs + [(el, diff)]\n        else:\n            text.append(f'Screenshots: {ages + \", \" if ages else \"\"}and NOW (last).'\n                        + (' Nothing changed between the last two.' if len(imgs) >= 2 else ''))\n        self._convo_trim(info, el)\n        return (SYSTEM_PLAN, [im for _, im in imgs], '\\n'.join(text), 'SCREEN:', T('PLAN_MAX_TOKENS'), 'plan',\n                None, self.convo)\n\n    def _turn_advice(self, fields):\n        \"\"\"MODE: turns -> the coach's ACT is the only input until its next reply (turn-based games).\"\"\"\n        mode = re.sub(r'[^a-z]', ' ', fields.get('MODE', '').lower()).split()\n        ops = parse_program('ACT: ' + fields['ACT']) if fields.get('ACT') else []\n        busy = self.ctl is not None and self.ctl.on\n        self.turn_live_prev, self.turn_live = self.turn_live, 0.0\n        self.turn_live_frames = 0\n\n\n        mouse = any(o.get('op') in ('click', 'clicks', 'drag') or (o.get('op') == 'hold' and o.get('buttons'))\n                    for o in ops)\n        if mode and mode[0].startswith('turn') and ops and mouse and not busy:\n            self.turn_hold, self.turn_ops, self.turn_until = True, ops, None\n            self.turn_t = self.last_elapsed\n        else:\n            self.turn_hold, self.turn_ops, self.turn_until = False, None, None\n\n    def _convo_trim(self, info, el):\n        \"\"\"Cut a long conversation back to its last exchanges (one prefill, then appends are cached again).\"\"\"\n        c = self.convo\n        if c.tokens < CONVO_TRIM_AT or len(c.messages) < 2 * (CONVO_KEEP_PAIRS + 1):\n            return\n        kept = [json.loads(json.dumps(m)) for m in c.messages[-2 * CONVO_KEEP_PAIRS:]]\n        for m in kept[:-2]:\n            if m['role'] == 'user' and isinstance(m['content'], list):\n                m['content'] = [p for p in m['content'] if p.get('type') == 'text']\n        head = (self._brief(info) + '\\n' + self._journal_text(el) + '\\n(The earlier turns of this game were '\n                'dropped to save memory; the replies listed above are yours from them.)\\n\\n')\n        first = kept[0]\n        if isinstance(first['content'], list):\n            for p in first['content']:\n                if p.get('type') == 'text':\n                    p['text'] = head + p['text']\n                    break\n        else:\n            first['content'] = head + str(first['content'])\n        c.messages, c.tokens = kept, 0\n        c.trims += 1\n        COACH_STATS['trims'] += 1\n\n    def _diff_image(self, prev, cur):\n        \"\"\"Changed pixels in colour on dark grey; None when (almost) nothing changed or sizes differ.\"\"\"\n        try:\n            a = np.asarray(prev.convert('RGB'), dtype=np.int16)\n            b = np.asarray(cur.convert('RGB'), dtype=np.int16)\n            if a.shape != b.shape:\n                return None\n            mask = np.abs(a - b).max(axis=2) > DIFF_EPS\n            if mask.mean() < DIFF_MIN_SHARE:\n                return None\n            out = (b.mean(axis=2, keepdims=True).repeat(3, axis=2) * 0.18 + 12).astype(np.uint8)\n            out[mask] = b[mask].astype(np.uint8)\n            return Image.fromarray(out)\n        except Exception as e:\n            print('diff image error:', repr(e)[:120])\n            return None\n\n    def _journal_text(self, el):\n        \"\"\"The coach's memory of this game: its last replies, oldest first, with their age.\"\"\"\n        rows = []\n        for t, f in self.journal:\n            parts = [f'{k}: {f[k]}' for k in ('SCREEN', 'SCORE', 'LEARNED', 'PLAN', 'MODE', 'ACT') if f.get(k)]\n            rows.append(f'[{max(0.0, el - t):.0f} s ago] ' + ' | '.join(parts))\n        while len(rows) > 1 and sum(len(r) + 1 for r in rows) > JOURNAL_MAX_CHARS:\n            rows.pop(0)\n        return ('Your replies so far in this game (oldest first; this is your memory of the game: build on '\n                'what you established, and change it where the screenshots now contradict it):\\n' + '\\n'.join(rows))\n\n    def _read_advice(self, out, el):\n        fields = {}\n        for line in out.splitlines():\n            m = re.match(r'\\s*(SCREEN|SCORE|LEARNED|PLAN|MODE|ACT|REFLECT)\\s*:\\s*(.*)', line)\n            if m:\n                fields[m.group(1)] = m.group(2).strip()\n        if self.reflection_requested_at == el:\n            self.reflection_requested_at = None\n            reflection = re.fullmatch(r'cause:\\s*(.+?);\\s*change:\\s*(.+)', fields.get('REFLECT', ''), re.I)\n            if reflection:\n                cause, change = (part.strip() for part in reflection.groups())\n                if cause and change:\n                    lesson = f'Cause: {cause[:100]}; change: {change[:110]}'\n                    if lesson not in self.failure_notes:\n                        self.failure_notes.append(lesson)\n                        print(f'Failure note at {el:.1f}s: {lesson}', flush=True)\n        notes = [f'{k}: {fields[k][:JOURNAL_NOTE_MAX]}' for k in ('SCREEN', 'LEARNED', 'PLAN') if fields.get(k)]\n        kept = {k: fields[k][:JOURNAL_FIELD_MAX] for k in ('SCREEN', 'SCORE', 'LEARNED', 'PLAN', 'MODE', 'ACT')\n                if fields.get(k)}\n        if kept:\n            self.journal.append((el, kept))\n            del self.journal[:-JOURNAL_N]\n        if notes:\n            self.notes = '\\n'.join(notes)\n        self._ctl_advice(out)\n        self._turn_advice(fields)\n        sc = fields.get('SCORE', '').strip()\n        if sc and sc != '?':\n            self.scores.append((el, sc[:24]))\n\n\n    def _ctl_step(self, frame, el, delta, refused, W, H, skey):\n        \"\"\"One controller call; (action, pad) while it plays, None once it has handed back to the actor.\"\"\"\n        c = self.ctl\n        why = ('scene change' if delta > BIG_CHANGE else\n               'input refused: ' + refused[:60] if refused else\n               'not renewed by the coach' if el - c.renewed > CTL_MAX_S else '')\n        if not why:\n            self.ctl_prev, self.ctl_cur = self.ctl_cur, (self.ctl_vnow if self.ctl_vnow is not None\n                                                        else ctl_view(frame, self.fbox))\n            c.still = c.still + 1 if ctl_still(self.ctl_cur, self.ctl_prev) else 0\n            self.frozen, self.win_active = c.still, 0.0\n            if c.still >= CTL_STILL:\n                why = 'frozen screen'\n        if not why:\n            text, fail = c.call(self.ctl_cur, self.ctl_prev, el, self.ctl_track)\n            self.mode = 'ctl'\n            if fail:\n                if c.errors < CTL_MAX_ERR:\n                    self.last_action = '[ctl] error: ' + fail[:100]\n                    return Action('skip'), 0.0\n                why = 'error: ' + fail\n            elif text.upper().startswith('DONE'):\n                why = 'it returned DONE'\n            elif not text or (text == c.last and el - c.last_t < CTL_RESEND_S):\n                self.last_action = '[ctl] (keep) ' + c.last\n                return Action('skip'), 0.0\n            else:\n                ops = parse_program(text)\n                if ops:\n                    c.last, c.last_t = text, el\n                    return self._send(ops, W, H, el, skey), 0.0\n                c.errors += 1\n                c.err = 'unreadable command ' + repr(text[:60])\n                if c.errors < CTL_MAX_ERR:\n                    self.last_action = '[ctl] ' + c.err\n                    return Action('skip'), 0.0\n                why = 'error: ' + c.err\n        self._ctl_stop(why, el, drop=why.startswith('error'))\n        return None\n\n    def _ctl_stop(self, why, el, drop=False):\n        c = self.ctl\n        if c is None:\n            return\n        if c.on:\n            self.ctl_events.append(f'stop {el:.1f}s after {c.n} calls: {why}')\n        c.on, c.stopped, c.stop_t = False, why, el\n        self.ctl_cur = self.ctl_prev = None\n        if drop:\n            self.ctl_note = f'your last controller was dropped: {why}'\n            self.ctl = None\n\n    def _ctl_advice(self, out):\n        \"\"\"The coach's CODE field: none / keep / a new controller.\"\"\"\n        m = re.search(r'(?im)^[ \\t*#]*CODE[ \\t*]*:', out)\n        if not m:\n            return\n        rest = out[m.end():]\n        head = rest.strip().lower()\n        el = self.last_elapsed\n        if 'def control' not in rest:\n            if head.startswith('keep') and self.ctl is not None:\n                if not self.ctl.on:\n                    self.ctl_events.append(f'resume {el:.1f}s')\n                    self.ctl.still = 0\n                self.ctl.on, self.ctl.renewed, self.ctl.errors = True, el, 0\n            elif head.startswith(('none', 'no', 'stop', 'n/a', '-')) and self.ctl is not None:\n                self._ctl_stop('the coach said none', el)\n                self.ctl = None\n            return\n        code = ctl_source(rest)\n        fn, err = ctl_compile(code)\n        if fn is None:\n            self.ctl_note = f'your last controller was rejected: {err}'\n            self.ctl_events.append(f'reject {el:.1f}s: {err}\\n{code[:1500]}')\n            return\n        if self.ctl is not None and self.ctl.src == code:\n            if not self.ctl.on:\n                self.ctl_events.append(f'resume {el:.1f}s (same code)')\n                self.ctl.still = 0\n            self.ctl.on, self.ctl.renewed, self.ctl.errors = True, el, 0\n            return\n        self.ctl = Controller(fn, code, el)\n        self.ctl_note = ''\n        self.ctl_cur = self.ctl_prev = None\n        self.ctl_events.append(f'start {el:.1f}s:\\n{code}')\n\n    def _ctl_brief(self, el):\n        \"\"\"Coach request text: colours and blobs of the game area now, and the controller's state.\"\"\"\n        parts = []\n        try:\n            tr = self.ctl_track\n            if tr.view is not None:\n                cur, prev = tr.view, tr.prev\n            else:\n                tr = None\n                fr = list(self.frames)\n                cur = ctl_view(Image.open(io.BytesIO(fr[-1][1])).convert('RGB'), self.fbox)\n                prev = ctl_view(Image.open(io.BytesIO(fr[-2][1])).convert('RGB'), self.fbox) if len(fr) >= 2 else None\n            parts.append('COLOURS now (approximate rgb, share of the game area, largest blobs as x,y wxh on the '\n                         '0-999 grid; static = unchanged for 5 s):\\n' + ctl_palette(cur, prev, tracker=tr))\n        except Exception as e:\n            print('ctl palette error:', repr(e)[:160])\n        if self.ctl is not None:\n            parts.append('CONTROLLER: ' + self.ctl.status(el) + '\\n' + self.ctl.src)\n        else:\n            parts.append('CONTROLLER: none' + (f' ({self.ctl_note})' if self.ctl_note else ''))\n        return '\\n'.join(parts)\n\n    def _plan_images(self, el):\n        \"\"\"Frames ~8 s and ~3 s ago and now, all cut to the CURRENT game area, so every image (and the\n        coordinates in the coach's notes) share one frame of reference with the actor's screenshot.\"\"\"\n        frames = list(self.frames)\n        now = frames[-1]\n        chosen = []\n        for age in (8.0, 3.0):\n            older = [f for f in frames[:-1] if f[0] <= el - age + 0.6]\n            if older and all(older[-1][0] != c[0] for c in chosen):\n                chosen.append(older[-1])\n        return [(t, self._view(Image.open(io.BytesIO(j)).convert('RGB'))) for t, j in chosen + [now]]\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"Path('/kaggle/working/o1').mkdir(parents=True, exist_ok=True)\nsys.path.insert(0, '/kaggle/working/o1')\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"%%writefile /kaggle/working/o1/o1_perception.py\n\"\"\"Generic perception from pixels, with no model: one Scene per frame.\n\nA Scene is the frame reduced to GRID cells. From it, code answers four questions:\n  - did the screen change (colour_signature / signature_distance: scrolling keeps it, a new screen changes it);\n  - is this a known menu screen (ink_match: do the menu's non-background cells still show);\n  - where are the things that stand out (salient: rare-colour blobs);\n  - where is a named colour, and which way is it from the player (colour cells, direction_keys).\nIt knows no game and no object, only colours and positions.\n\"\"\"\nimport colorsys\nimport io\nfrom collections import Counter\n\nfrom PIL import Image\n\n\nGRID = (96, 60)\nRARE_SHARE = 0.04\nCENTRE_HOLE = 0.06\nINK_SHARE = 0.10\nMIN_INK = 0.01\nPLAYER_HOLE = 0.06\nTOUCH = 0.025\nAXIS_SHARE = 0.4\n\nCOLOURS = (\"red\", \"orange\", \"yellow\", \"green\", \"cyan\", \"blue\", \"purple\", \"pink\", \"white\", \"black\")\n\n_HUES = ((0.042, \"red\"), (0.125, \"orange\"), (0.19, \"yellow\"), (0.46, \"green\"), (0.53, \"cyan\"), (0.70, \"blue\"),\n         (0.80, \"purple\"), (0.93, \"pink\"), (1.01, \"red\"))\n\n\ndef colour_name(r, g, b):\n    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)\n    if v < 0.16:\n        return \"black\"\n    if s < 0.18:\n        return \"white\" if v > 0.85 else None\n    if s < 0.35 or v < 0.3:\n        return None\n    return next(name for limit, name in _HUES if h < limit)\n\n\nclass Scene:\n    def __init__(self, jpeg):\n        image = Image.open(io.BytesIO(jpeg))\n        image.draft(\"RGB\", (GRID[0] * 4, GRID[1] * 4))\n\n        self.pixels = list(image.convert(\"RGB\").resize(GRID, Image.NEAREST).getdata())\n        self.buckets = [(r >> 5, g >> 5, b >> 5) for r, g, b in self.pixels]\n        self._counts = Counter(self.buckets)\n        self.background = self._counts.most_common(1)[0][0]\n        self._signature = self._salient = self._colours = self._ink = None\n\n\n    def signature(self):\n        if self._signature is None:\n            counts = Counter((r >> 1, g >> 1, b >> 1) for r, g, b in self.buckets)\n            self._signature = {k: n / len(self.buckets) for k, n in counts.items()}\n        return self._signature\n\n    def distance(self, other):\n        a, b = self.signature(), other.signature()\n        return sum(abs(a.get(k, 0) - b.get(k, 0)) for k in set(a) | set(b)) / 2\n\n\n    def ink(self):\n        \"\"\"The cells that make up the screen's layout: text, buttons, small objects. Large even areas\n        (the background, a page margin around the canvas) are left out: they stay when the menu goes.\"\"\"\n        if self._ink is None:\n            limit = INK_SHARE * len(self.buckets)\n            self._ink = [i for i, bucket in enumerate(self.buckets) if self._counts[bucket] < limit]\n        return self._ink\n\n    def ink_match(self, menu):\n        \"\"\"Share of `menu`'s non-background cells that this frame still shows; 0 when the menu has no layout.\"\"\"\n        ink = menu.ink()\n        if len(ink) < MIN_INK * len(menu.buckets):\n            return 0.0\n        return sum(self.buckets[i] == menu.buckets[i] for i in ink) / len(ink)\n\n\n    def _blobs(self, wanted):\n        cols, rows = GRID\n        blobs, seen = [], set()\n        for start in range(len(wanted)):\n            if not wanted[start] or start in seen:\n                continue\n            stack, cells = [start], []\n            seen.add(start)\n            while stack:\n                cell = stack.pop()\n                cells.append(cell)\n                x, y = cell % cols, cell // cols\n                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):\n                    neighbour = ny * cols + nx\n                    if 0 <= nx < cols and 0 <= ny < rows and wanted[neighbour] and neighbour not in seen:\n                        seen.add(neighbour)\n                        stack.append(neighbour)\n            blobs.append((len(cells), sum(c % cols + 0.5 for c in cells) / len(cells) / cols,\n                          sum(c // cols + 0.5 for c in cells) / len(cells) / rows))\n        return blobs\n\n    def salient(self):\n        \"\"\"{'salient-near': (x, y), 'salient-big': (x, y)} as frame fractions; {} when nothing stands out.\"\"\"\n        if self._salient is None:\n            limit = RARE_SHARE * len(self.buckets)\n            blobs = self._blobs([self._counts[b] < limit for b in self.buckets])\n            out = {}\n            if blobs:\n                out[\"salient-big\"] = max(blobs)[1:]\n                away = [(((x - 0.5) ** 2 + (y - 0.5) ** 2) ** 0.5, x, y) for _, x, y in blobs]\n                away = [blob for blob in away if blob[0] >= CENTRE_HOLE]\n                if away:\n                    out[\"salient-near\"] = min(away)[1:]\n            self._salient = out\n        return self._salient\n\n\n    def colours(self):\n        \"\"\"{colour name: [(x, y), ...]} cell centres as frame fractions; the background colour is left out.\"\"\"\n        if self._colours is None:\n            cols, rows = GRID\n            out = {}\n            for i, (pixel, bucket) in enumerate(zip(self.pixels, self.buckets)):\n                if bucket == self.background:\n                    continue\n                name = colour_name(*pixel)\n                if name:\n                    out.setdefault(name, []).append(((i % cols + 0.5) / cols, (i // cols + 0.5) / rows))\n            self._colours = out\n        return self._colours\n\n    def player(self, colour, previous):\n        \"\"\"The player's position: the cell of `colour` nearest where it was (the centre at first).\"\"\"\n        anchor = previous or (0.5, 0.5)\n        cells = self.colours().get(colour) if colour else None\n        if not cells:\n            return anchor\n        near = min(cells, key=lambda c: (c[0] - anchor[0]) ** 2 + (c[1] - anchor[1]) ** 2)\n        group = [c for c in cells if abs(c[0] - near[0]) < 0.04 and abs(c[1] - near[1]) < 0.06]\n        return (sum(c[0] for c in group) / len(group), sum(c[1] for c in group) / len(group))\n\n    def nearest(self, colour, origin, hole=0.0):\n        \"\"\"(distance, dx, dy) from `origin` to the nearest cell of `colour`, or None when it is not on screen.\n        Cells closer than `hole` are left out: the player's own cells, when it has that colour.\"\"\"\n        cells = self.colours().get(colour)\n        if cells and hole:\n            cells = [c for c in cells if (c[0] - origin[0]) ** 2 + (c[1] - origin[1]) ** 2 >= hole * hole]\n        if not cells:\n            return None\n        x, y = min(cells, key=lambda c: (c[0] - origin[0]) ** 2 + (c[1] - origin[1]) ** 2)\n        dx, dy = x - origin[0], y - origin[1]\n        return ((dx * dx + dy * dy) ** 0.5, dx, dy)\n\n\ndef direction_keys(dx, dy, keys4):\n    \"\"\"The direction keys for a move along (dx, dy); keys4 is (left, right, up, down).\"\"\"\n    length = (dx * dx + dy * dy) ** 0.5\n    if length < TOUCH:\n        return []\n    left, right, up, down = keys4\n    out = []\n    if abs(dx) >= AXIS_SHARE * length:\n        out.append(right if dx > 0 else left)\n    if abs(dy) >= AXIS_SHARE * length:\n        out.append(down if dy > 0 else up)\n    return out\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"%%writefile /kaggle/working/o1/o1_actions.py\n\"\"\"The generic action library for the two-tier agent, and the input state that plays it.\n\nNothing here knows a game. An option is one line of a small fixed grammar:\n\n    wait                       let go of every key and button\n    hold K | hold K1+K2        keep these keys down (the mouse stays as it is)\n    tap K                      press K once (keys already held stay held)\n    aim T                      move the pointer to T, no button (the keys stay as they are)\n    fire T                     pointer at T with the left button held (the keys stay as they are)\n    click T                    one left click at T\n    toward C | away C          move toward / away from the nearest thing of colour C, with the direction\n                               keys the controls name (code finds the colour and the player in the frame)\n\n    T is a region (top-left, top, top-right, left, center, right, bottom-left, bottom, bottom-right),\n    a position \"X%,Y%\" (across, down), or a salient target found in the frame by code:\n    salient-near (the rare-colour blob nearest the screen centre) or salient-big (the largest one).\n    C is a colour name from o1_perception.COLOURS.\n\nKeys and mouse are two channels: a key option does not release the mouse and a mouse option does\nnot release the keys. That lets a picker that returns one option per step fly and fire at once.\nThe 255 options of the host's Drex Max starter are also built here, with the starter's own\nlabels and the starter's own actions, for the full-action-set arms.\n\"\"\"\nimport re\nfrom dataclasses import dataclass, field\n\nfrom gga.protocol import Action, normalize_key, valid_key\nfrom o1_perception import COLOURS, PLAYER_HOLE, direction_keys\n\nMAX_OPTIONS = 16\nREGIONS = {\n    \"top-left\": (1 / 6, 1 / 6), \"top\": (1 / 2, 1 / 6), \"top-right\": (5 / 6, 1 / 6),\n    \"left\": (1 / 6, 1 / 2), \"center\": (1 / 2, 1 / 2), \"right\": (5 / 6, 1 / 2),\n    \"bottom-left\": (1 / 6, 5 / 6), \"bottom\": (1 / 2, 5 / 6), \"bottom-right\": (5 / 6, 5 / 6),\n}\nSALIENT = (\"salient-near\", \"salient-big\")\nMOUSE_KINDS = (\"aim\", \"fire\", \"click\")\n\n@dataclass(frozen=True)\nclass Option:\n    label: str\n    kind: str\n    keys: tuple = ()\n    target: object = None\n    note: str = \"\"\n\n\n@dataclass\nclass Plan:\n    goal: str\n    options: list\n    source: str\n    latency_s: float = 0.0\n    raw: str = \"\"\n    rejected: list = field(default_factory=list)\n    screen: str = \"\"\n    phase: str = \"\"\n    player: str = \"\"\n    targets: dict = field(default_factory=dict)\n\n\ndef parse_option(line):\n    \"\"\"One grammar line -> Option, or None when the line is not in the library.\"\"\"\n    text = line.strip().strip(\"-*•`'\\\" \\t\")\n    text = re.sub(r\"^\\d+[.)]\\s*\", \"\", text)\n    note = \"\"\n    if \"|\" in text:\n        text, note = (part.strip() for part in text.split(\"|\", 1))\n    words = text.split(None, 1)\n    if not words:\n        return None\n    kind = words[0].lower().rstrip(\":\")\n    kind = {\"press\": \"tap\", \"move\": \"toward\", \"avoid\": \"away\", \"shoot\": \"fire\"}.get(kind, kind)\n    rest = words[1].strip() if len(words) > 1 else \"\"\n    if kind == \"wait\" and not rest:\n        return Option(\"wait\", \"wait\", note=note[:80])\n    if kind in (\"hold\", \"tap\"):\n        keys = [normalize_key(k) for k in re.split(r\"\\s*\\+\\s*|\\s+and\\s+|\\s*,\\s*\", rest) if k.strip()]\n        if not keys or len(keys) > (1 if kind == \"tap\" else 3) or not all(valid_key(k) for k in keys):\n            return None\n        if len(set(keys)) != len(keys):\n            return None\n        return Option(f\"{kind} {'+'.join(keys)}\", kind, keys=tuple(keys), note=note[:80])\n    if kind in (\"toward\", \"away\"):\n        colour = rest.lower().replace(\"the \", \"\").strip()\n        colour = {\"gray\": \"white\", \"grey\": \"white\", \"violet\": \"purple\", \"magenta\": \"pink\"}.get(colour, colour)\n        return Option(f\"{kind} {colour}\", kind, target=colour, note=note[:80]) if colour in COLOURS else None\n    if kind in MOUSE_KINDS:\n        target = rest.lower().replace(\" \", \"\")\n        if target in (\"centre\", \"middle\"):\n            target = \"center\"\n        if target in REGIONS or target in SALIENT:\n            return Option(f\"{kind} {target}\", kind, target=REGIONS.get(target, target), note=note[:80])\n        match = re.fullmatch(r\"(\\d{1,3})%?,(\\d{1,3})%?\", target)\n        if match:\n            x, y = (min(max(int(v), 2), 98) for v in match.groups())\n            return Option(f\"{kind} {x}%,{y}%\", kind, target=(x / 100, y / 100), note=note[:80])\n    return None\n\n\ndef parse_options(lines):\n    \"\"\"Grammar lines -> at most MAX_OPTIONS distinct options, in the order given.\"\"\"\n    seen, out = set(), []\n    for line in lines:\n        option = parse_option(line)\n        if option and option.label not in seen:\n            seen.add(option.label)\n            out.append(option)\n        if len(out) == MAX_OPTIONS:\n            break\n    return out\n\n\n\n\n_KEY_WORDS = {\n    \"space\": [\"Space\"], \"spacebar\": [\"Space\"], \"enter\": [\"Enter\"], \"return\": [\"Enter\"],\n    \"shift\": [\"Shift\"], \"escape\": [\"Escape\"], \"tab\": [\"Tab\"], \"ctrl\": [\"Control\"], \"control\": [\"Control\"],\n}\n_DIRECTION_SETS = {\"arrow\": [\"ArrowLeft\", \"ArrowRight\", \"ArrowUp\", \"ArrowDown\"], \"wasd\": [\"a\", \"d\", \"w\", \"s\"]}\n\n\ndef default_options(controls):\n    \"\"\"The fallback option list, from the controls text alone (no model, no screenshot).\"\"\"\n    text = controls or \"\"\n    low = text.lower()\n    start, moves, mouse = [], [], []\n    for word, keys in _KEY_WORDS.items():\n        if re.search(rf\"\\b{word}\\b\", low):\n            start += [f\"tap {k}\" for k in keys]\n    if \"any key\" in low and \"tap Space\" not in start:\n        start.append(\"tap Space\")\n\n    for letter in re.findall(r\"(?<![A-Za-z'])([A-Z])(?![A-Za-z'])\", text):\n        if letter not in \"AI\" or re.search(rf\"\\b(press|key)\\s+{letter}\\b\", text):\n            start.append(f\"tap {letter.lower()}\")\n    direction_sets = [keys for word, keys in _DIRECTION_SETS.items() if word in low]\n    if \"arrow\" in low and \"wasd\" in low:\n        direction_sets = direction_sets[:1]\n    for keys in direction_sets:\n        moves += [f\"hold {k}\" for k in keys]\n    has_mouse = bool(re.search(r\"\\b(click|mouse|pointer|hover|drag|cursor)\", low))\n    if has_mouse:\n        mouse += [\"click salient-big\", \"click center\"]\n        if re.search(r\"\\b(aim|fire|shoot|hold the left)\", low):\n            mouse += [\"fire salient-near\", \"fire left\", \"fire right\", \"fire top\", \"fire bottom\"]\n        else:\n            mouse += [\"click salient-near\", \"click left\", \"click right\", \"click top\", \"click bottom\"]\n    lines = start[:4] + moves + mouse + start[4:] + [\"wait\"]\n    if len(parse_options(lines)) < 3:\n        lines = [\"tap Space\", \"tap Enter\", \"click center\", \"hold ArrowLeft\", \"hold ArrowRight\",\n                 \"hold ArrowUp\", \"hold ArrowDown\", \"wait\"]\n    options = parse_options(lines)\n    if options[-1].kind != \"wait\":\n        options[-1] = Option(\"wait\", \"wait\")\n    return options\n\n\ndef movement_keys(controls):\n    \"\"\"(left, right, up, down) as the controls name them: WASD only when arrow keys are not offered.\"\"\"\n    low = (controls or \"\").lower()\n    if \"wasd\" in low and \"arrow\" not in low:\n        return (\"a\", \"d\", \"w\", \"s\")\n    return (\"ArrowLeft\", \"ArrowRight\", \"ArrowUp\", \"ArrowDown\")\n\n\n\n\n\nSTART_CLICK_GRID = [(x, y) for x in (50, 30, 70) for y in range(20, 93, 6)]\n\n\ndef start_candidates(controls):\n    \"\"\"Inputs that may start or restart a game, from the controls text alone, most likely first.\n\n    Keys the text ties to starting come first. Clicks follow when the text says to click: a sweep\n    down the middle of the screen, from the top (a start button's place is not in the text; the\n    orchestrator's reading of the screen replaces this guess when it arrives).\n    \"\"\"\n    text = controls or \"\"\n    lines = []\n    for sentence in re.split(r\"(?<=[.;])\\s+\", text):\n        low = sentence.lower()\n        if not re.search(r\"\\b(start|begin|play|restart|again|continue)\", low):\n            continue\n        for word, keys in _KEY_WORDS.items():\n            if re.search(rf\"\\b{word}\\b\", low):\n                lines += [f\"tap {k}\" for k in keys]\n        if \"any key\" in low:\n            lines.append(\"tap Space\")\n        for letter in re.findall(r\"(?<![A-Za-z'])([A-Z])(?![A-Za-z'])\", sentence):\n            lines.append(f\"tap {letter.lower()}\")\n        if \"click\" in low:\n            lines += [f\"click {x}%,{y}%\" for x, y in START_CLICK_GRID]\n    if not lines:\n        lines = [\"tap Space\", \"tap Enter\"] + [f\"click {x}%,{y}%\" for x, y in START_CLICK_GRID[:13]]\n    seen, out = set(), []\n    for line in lines:\n        option = parse_option(line)\n        if option and option.label not in seen:\n            seen.add(option.label)\n            out.append(option)\n    return out\n\n\n\n\nSTARTER_KEYS = [['Space'], ['Enter'], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp'], ['ArrowDown'], ['w'], ['a'], ['s'],\n                ['d'], ['Shift'], ['Control'], ['Escape'], ['Tab'], ['Backspace'],\n                *[[k] for k in 'bcefghijklmnopqrtuvxyz0123456789'],\n                *[[v, h] for v in ['ArrowUp', 'ArrowDown'] for h in ['ArrowLeft', 'ArrowRight']],\n                *[[v, h] for v in 'ws' for h in 'ad'], *[[k, 'Space'] for k in ['ArrowLeft', 'ArrowRight', 'a', 'd']]]\nSTARTER_GRID = 15, 13\n\n\ndef starter_options():\n    cells = [((c + 0.5) / STARTER_GRID[0], (r + 0.5) / STARTER_GRID[1])\n             for r in range(STARTER_GRID[1]) for c in range(STARTER_GRID[0])]\n    options = [Option(\"wait\", \"wait\")]\n    options += [Option(\"hold \" + \" and \".join(keys), \"starter_hold\", keys=tuple(keys)) for keys in STARTER_KEYS]\n    options += [Option(f\"click {x:.0%} {y:.0%}\", \"starter_click\", target=(x, y)) for x, y in cells]\n    assert len(options) == 255\n    return options\n\n\n\n\nclass InputState:\n    \"\"\"What the agent holds: keys, mouse buttons and the pointer. One option changes one channel.\"\"\"\n\n    def __init__(self):\n        self.keys, self.buttons, self.pointer = [], [], None\n\n    def _step(self, width, height, duration_ms, keys=None, buttons=None):\n        step = {\"keys\": list(self.keys if keys is None else keys),\n                \"buttons\": list(self.buttons if buttons is None else buttons), \"duration_ms\": duration_ms}\n        if self.pointer is not None:\n            step[\"x\"] = round(self.pointer[0] * (width - 1))\n            step[\"y\"] = round(self.pointer[1] * (height - 1))\n        return step\n\n    def play(self, option, width, height, scene, world):\n        \"\"\"The harness Action for this option.\n\n        scene is the current frame's o1_perception.Scene. world is what the agent knows of the game:\n        {\"keys4\": (left, right, up, down), \"player\": colour or None, \"player_at\": (x, y) or None}.\n        \"\"\"\n        kind = option.kind\n        if kind == \"wait\":\n            self.keys, self.buttons = [], []\n            return Action(\"wait\", {\"duration_ms\": 1, \"release_inputs\": True})\n        if kind == \"starter_hold\":\n            self.keys, self.buttons = list(option.keys), []\n            return Action(\"sequence\", {\"steps\": [{\"keys\": [], \"duration_ms\": 50},\n                                                 {\"keys\": list(option.keys), \"duration_ms\": 0}]})\n        if kind == \"starter_click\":\n            x, y = option.target\n            return Action(\"click\", {\"x\": round(x * (width - 1)), \"y\": round(y * (height - 1))})\n        if kind == \"hold\":\n            self.keys = list(option.keys)\n            return Action(\"sequence\", {\"steps\": [self._step(width, height, 0)]})\n        if kind in (\"toward\", \"away\"):\n            found = scene.nearest(option.target, world[\"player_at\"] or (0.5, 0.5),\n                                  PLAYER_HOLE if option.target == world[\"player\"] else 0.0)\n            if found is not None:\n                sign = 1 if kind == \"toward\" else -1\n                dx, dy = sign * found[1] * width, sign * found[2] * height\n                scale = max(width, height)\n                if kind == \"away\":\n                    scale = ((dx * dx + dy * dy) ** 0.5) or 1.0\n                    dx = dx or (scale if dy == 0 else 0.0)\n                self.keys = direction_keys(dx / scale, dy / scale, world[\"keys4\"])\n            return Action(\"sequence\", {\"steps\": [self._step(width, height, 0)]})\n        if kind == \"tap\":\n            key = option.keys[0]\n            others = [k for k in self.keys if k != key]\n            steps = [self._step(width, height, 100, keys=others + [key])]\n            if key in self.keys:\n                steps.insert(0, self._step(width, height, 50, keys=others))\n            self.keys = others\n            return Action(\"sequence\", {\"steps\": steps + [self._step(width, height, 0)]})\n\n        target = option.target\n        if isinstance(target, str):\n            target = scene.salient().get(target)\n        if target is not None:\n            self.pointer = (min(max(target[0], 0.0), 1.0), min(max(target[1], 0.0), 1.0))\n        elif self.pointer is None:\n            self.pointer = (0.5, 0.5)\n        if kind == \"aim\":\n            self.buttons = []\n            return Action(\"sequence\", {\"steps\": [self._step(width, height, 0)]})\n        if kind == \"fire\":\n            self.buttons = [\"left\"]\n            return Action(\"sequence\", {\"steps\": [self._step(width, height, 0)]})\n        if kind == \"click\":\n            self.buttons = []\n            return Action(\"sequence\", {\"steps\": [self._step(width, height, 50),\n                                                 self._step(width, height, 100, buttons=[\"left\"]),\n                                                 self._step(width, height, 0)]})\n        raise ValueError(f\"unknown option kind {kind!r}\")\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"%%writefile /kaggle/working/o1/o1_pickers.py\n\"\"\"Pickers: the fast tier. pick(options, context) returns the index of one option, every step.\n\ncontext is a dict: jpeg (the current frame), scene (its o1_perception.Scene), description, controls,\ngoal (None when no orchestrator runs), notes (text the orchestrator read on the screens), previous (the\nlabel played last step), static_steps (steps in a row the screen did not change), targets (colour ->\nfollow | take | avoid, from the orchestrator), player (its colour or None), player_at ((x, y) or None).\n\n    RandomPicker   uniform over the list\n    RulePicker     a code rule: play the orchestrator's first option, move down the list when the screen stalls\n    ColourRulePicker  a code rule on the orchestrator's colour targets and the blob positions: no model per step\n    DrexPicker     Drex Max: one forward pass gives every option a probability\n\"\"\"\nimport io\nimport random\nimport time\n\nfrom PIL import Image\n\nfrom o1_perception import PLAYER_HOLE\n\n\nDREX_IMAGE_SIDE = 448\n\n\nSTARTER_IMAGE_SIDE = 768\nRULE_STALL_STEPS = 10\nRULE_HOLD_STEPS = 5\nAVOID_RADIUS = 0.12\nTAKE_RADIUS = 0.15\n\nSTARTER_INSTRUCTIONS = (\n    'You are playing the video game in the image. Choose the input that best makes progress in the game. '\n    'hold X holds key X until your next choice, and choosing it again presses it again. '\n    'click X% Y% clicks X% across and Y% down the screen. wait lets go of every key and button.')\nLIST_INSTRUCTIONS = (\n    'You are playing the video game in the image. Choose the input that best makes progress toward the goal '\n    'right now. hold keeps keys down until another key option is chosen. tap presses a key once. '\n    'aim moves the mouse pointer, fire holds the left mouse button with the pointer there, click clicks once. '\n    'toward and away move with the direction keys relative to the nearest thing of that colour. '\n    'A key option leaves the mouse as it is and a mouse option leaves the keys as they are. '\n    'wait lets go of every key and button.')\n\n\nclass RandomPicker:\n    def __init__(self, seed=0):\n        self.seed = seed\n        self.rng = random.Random(seed)\n\n    def new_game(self):\n        self.rng = random.Random(self.seed)\n\n    def pick(self, options, context):\n        return self.rng.randrange(len(options))\n\n\nclass RulePicker:\n    \"\"\"No model. The orchestrator orders its list (start or restart input first), so the first\n    option is its best guess; when the screen has not changed for RULE_STALL_STEPS the rule tries the next.\"\"\"\n\n    def __init__(self):\n        self.new_game()\n\n    def new_game(self):\n        self.index, self.held, self.labels = 0, 0, None\n\n    def pick(self, options, context):\n        labels = [option.label for option in options]\n        if labels != self.labels:\n            self.labels, self.index, self.held = labels, 0, 0\n        self.held += 1\n        if context[\"static_steps\"] >= RULE_STALL_STEPS and self.held >= RULE_HOLD_STEPS:\n            self.index, self.held = (self.index + 1) % len(options), 0\n        return self.index\n\n\nclass ColourRulePicker:\n    \"\"\"The orchestrator reads what each colour means once; this rule turns that into a move every step.\n\n    Order: move away from an \"avoid\" colour that is close; else go to a \"take\" colour that is close;\n    else move toward the \"follow\" colour; else toward any \"take\" colour on screen. With no colour\n    target known or on screen it falls back to RulePicker.\n    \"\"\"\n\n    def __init__(self):\n        self.fallback = RulePicker()\n\n    def new_game(self):\n        self.fallback.new_game()\n\n    def pick(self, options, context):\n        index = {option.label: i for i, option in enumerate(options)}\n        scene, origin = context[\"scene\"], context[\"player_at\"] or (0.5, 0.5)\n        found = {}\n        for colour, role in context[\"targets\"].items():\n            label = f\"{'away' if role == 'avoid' else 'toward'} {colour}\"\n            near = scene.nearest(colour, origin, PLAYER_HOLE if colour == context[\"player\"] else 0.0)\n            if near is not None and label in index:\n                found.setdefault(role, []).append((near[0], index[label]))\n        close_avoid = [hit for hit in found.get(\"avoid\", []) if hit[0] < AVOID_RADIUS]\n        if close_avoid:\n            return min(close_avoid)[1]\n        close_take = [hit for hit in found.get(\"take\", []) if hit[0] < TAKE_RADIUS]\n        if close_take:\n            return min(close_take)[1]\n        if found.get(\"follow\"):\n            return min(found[\"follow\"])[1]\n        if found.get(\"take\"):\n            return min(found[\"take\"])[1]\n        return self.fallback.pick(options, context)\n\n\nclass DrexPicker:\n    \"\"\"`model` is a drex_max.model.DecisionModel, or anything with its predict(rows) method.\n\n    With goal None, STARTER_INSTRUCTIONS and STARTER_IMAGE_SIDE the request is the host starter's request,\n    word for word. Every token costs time (about 3 ms per option), so the request carries the option\n    labels only: no per-option notes and no screen text beyond the one-line goal.\n    \"\"\"\n\n    def __init__(self, model, instructions=LIST_INSTRUCTIONS, image_side=DREX_IMAGE_SIDE):\n        self.model, self.instructions, self.image_side = model, instructions, image_side\n        self.probability, self.thought_s = 0.0, 0.0\n\n    def new_game(self):\n        pass\n\n    def pick(self, options, context):\n        start = time.time()\n        frame = Image.open(io.BytesIO(context[\"jpeg\"])).convert(\"RGB\")\n        frame.thumbnail((self.image_side, self.image_side))\n        state = f\"Brief: {context['description']}\\nControls: {context['controls']}\\n\"\n        if context[\"goal\"]:\n            state += f\"Goal now: {context['goal']}\\n\"\n        state += f\"Previous action: {context['previous']}\"\n        question = {\"type\": \"choice\", \"instructions\": self.instructions,\n                    \"criteria\": {option.label: None for option in options}}\n        probabilities = self.model.predict([{\"state\": state, \"question\": question, \"images\": [frame]}])[0]\n        if len(probabilities) != len(options):\n            raise ValueError(f\"{len(probabilities)} probabilities for {len(options)} options\")\n        best = max(range(len(options)), key=probabilities.__getitem__)\n        self.probability, self.thought_s = probabilities[best], time.time() - start\n        return best\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"%%writefile /kaggle/working/o1/o1_agent.py\n\"\"\"The two-tier agent (O1): a slow orchestrator reads the screen and writes the option list, a fast\npicker picks every step, and a start step in code gets the game off its menu.\n\n    TwoTierAgent(orchestrator, picker)                      the orchestrator's list, refreshed in a background thread\n    TwoTierAgent(None, picker, options=default_options)     a fixed list built from the controls text, no orchestrator\n    TwoTierAgent(None, picker, options=starter_options(), start=False)\n                                                            the host starter's 255 options, nothing else\n\nstep() never waits for the orchestrator. Until its first answer the list is default_options(controls);\nwhen it fails or is slow, the last list stays. There is no sleep: a reply goes out as soon as it is ready.\n\nThe start step. The first frame of a game is taken as its opening screen (title, rules, PLAY). While the\ncurrent frame still shows that screen's layout (Scene.ink_match), the agent plays start candidates, one\nevery START_EVERY steps: the input that left this screen last time, the orchestrator's first option for a\nmenu or game-over screen, then start_candidates(controls). The picker takes over on the first frame that\nno longer matches. A game that dies back to the same screen is caught on the first frame, with no model call.\nA screen the orchestrator labels menu or gameover is remembered as a menu screen too, on trial: if the\nstart candidates do not get the game off it within START_PATIENCE_S, it was not a menu (or not one we\ncan leave) and it is forgotten. The opening screen is never forgotten.\n\"\"\"\nimport json\nimport os\nimport sys\nimport time\nimport traceback\nfrom concurrent.futures import ThreadPoolExecutor\n\nfrom gga.protocol import Action\nfrom o1_actions import (MAX_OPTIONS, InputState, Plan, default_options, movement_keys, parse_option,\n                        start_candidates)\nfrom o1_perception import MIN_INK, Scene\n\n\nREFRESH_S = 25.0\nMIN_GAP_S = 4.0\nCHANGE_DISTANCE = 0.30\nSTATIC_DISTANCE = 0.004\nSTALL_STEPS = 15\nMENU_MATCH = 0.6\nOPENING_WINDOW_S = 3.0\nSTART_EVERY = 2\nSTART_PATIENCE_S = 10.0\nMENU_STATIC_STEPS = 3\nMAX_LEARNED_MENUS = 2\nNOTES_CHARS = 600\n\n\nclass TwoTierAgent:\n    def __init__(self, orchestrator, picker, options=None, start=True):\n        self.orchestrator, self.picker, self.start = orchestrator, picker, start\n        self.fixed_options = options\n        self.pool = ThreadPoolExecutor(1, thread_name_prefix=\"orchestrator\") if orchestrator else None\n        self.trace_path = os.environ.get(\"O1_TRACE\")\n        self.last_elapsed = float(\"inf\")\n        self.step_s = 0.0\n        self.game = 0\n        self._new_game(None)\n\n\n    def _new_game(self, info):\n        self.game += 1\n        self.inputs = InputState()\n        self.previous = \"none\"\n        self.steps = 0\n        self.static_steps = 0\n        self.last_scene = None\n        self.pending = None\n        self.asked_at = None\n        self.retry = False\n        self.asked_on_menu = None\n        self.plan_scene = None\n        self.plan = None\n        self.menus = []\n        self.learned = 0\n        self.menu_now = None\n        self.opening = None\n        self.on_menu = False\n        self.menu_since = 0.0\n        self.start_index = 0\n        self.start_option = None\n        self.worked = None\n        self.last_candidate = None\n        self.notes = \"\"\n        self.targets = {}\n        self.world = {\"keys4\": movement_keys(info[\"controls\"] if info else \"\"), \"player\": None, \"player_at\": None}\n        self.candidates = start_candidates(info[\"controls\"]) if info else []\n        if info is not None:\n            if callable(self.fixed_options):\n                options = self.fixed_options(info[\"controls\"])\n            else:\n                options = self.fixed_options or default_options(info[\"controls\"])\n            self.plan = Plan(None, options, \"fixed\" if self.fixed_options else \"default\")\n            self._trace({\"event\": \"plan\", \"t\": 0.0, \"source\": self.plan.source,\n                         \"options\": [o.label for o in options]})\n        self.picker.new_game()\n\n    def _trace(self, record):\n        if self.trace_path:\n            with open(self.trace_path, \"a\") as file:\n                file.write(json.dumps({\"game\": self.game, **record}) + \"\\n\")\n\n\n    def _take(self, plan, asked_scene, asked_static, t, asked_at):\n        \"\"\"A new plan: the list, the goal, and what the orchestrator read off the screen.\"\"\"\n        if plan.screen and plan.screen not in self.notes:\n            self.notes = (self.notes + \" / \" + plan.screen).strip(\" /\")[:NOTES_CHARS]\n        if plan.player:\n            self.world[\"player\"] = plan.player\n        self.targets.update(plan.targets)\n        if plan.phase in (\"menu\", \"gameover\"):\n            self.start_option = plan.options[0]\n            known = any(asked_scene.ink_match(menu) >= MENU_MATCH for menu in self.menus)\n\n\n            if not known and asked_static and self.learned < MAX_LEARNED_MENUS \\\n                    and len(asked_scene.ink()) >= MIN_INK * len(asked_scene.buckets):\n                self.menus.append(asked_scene)\n                self.learned += 1\n                self._trace({\"event\": \"menu_learned\", \"t\": t})\n        labels = {option.label for option in plan.options}\n        extra = []\n        for colour, role in self.targets.items():\n            option = parse_option(f\"{'away' if role == 'avoid' else 'toward'} {colour} | {role}\")\n            if option.label not in labels:\n                extra.append(option)\n        plan.options = (plan.options[:1] + extra + plan.options[1:])[:MAX_OPTIONS]\n        self.plan, self.plan_scene = plan, asked_scene\n        self._trace({\"event\": \"plan\", \"t\": t, \"asked_t\": round(asked_at, 2), \"source\": plan.source,\n                     \"latency_s\": round(plan.latency_s, 2), \"phase\": plan.phase, \"goal\": plan.goal,\n                     \"screen\": plan.screen, \"player\": plan.player, \"targets\": plan.targets,\n                     \"options\": [o.label for o in plan.options], \"rejected\": plan.rejected})\n\n    def _orchestrate(self, obs, scene):\n        t = round(obs.elapsed_s, 2)\n        if self.pending is not None:\n            future, game, asked_at, asked_scene, asked_static = self.pending\n            if not future.done():\n                return\n            self.pending = None\n            if game == self.game:\n                try:\n                    self._take(future.result(), asked_scene, asked_static, t, asked_at)\n                except Exception as exc:\n                    self.plan_scene = asked_scene\n                    self.asked_at, self.retry = obs.elapsed_s, True\n                    self._trace({\"event\": \"plan_failed\", \"t\": t, \"asked_t\": round(asked_at, 2),\n                                 \"error\": f\"{type(exc).__name__}: {exc}\"[:400]})\n        since = float(\"inf\") if self.asked_at is None else obs.elapsed_s - self.asked_at\n        why = None\n        if since >= REFRESH_S:\n            why = \"timer\"\n        elif since >= MIN_GAP_S:\n            if self.retry:\n                why = \"retry after a failure\"\n            elif self.asked_on_menu is not None and self.on_menu != self.asked_on_menu:\n                why = \"menu appeared\" if self.on_menu else \"menu left\"\n            elif self.plan_scene is not None and scene.distance(self.plan_scene) > CHANGE_DISTANCE:\n                why = \"screen changed\"\n            elif self.static_steps >= STALL_STEPS:\n                why = \"screen stalled\"\n        if why:\n            self.retry = False\n            self.asked_at, self.asked_on_menu = obs.elapsed_s, self.on_menu\n            future = self.pool.submit(self.orchestrator.propose, obs.info[\"description\"], obs.info[\"controls\"],\n                                      obs.image, self.plan.goal, self.notes)\n            self.pending = (future, self.game, obs.elapsed_s, scene, self.static_steps >= MENU_STATIC_STEPS)\n            self._trace({\"event\": \"ask\", \"t\": t, \"why\": why})\n\n\n    def _menu_state(self, obs, scene):\n        if not self.menus and obs.elapsed_s <= OPENING_WINDOW_S and len(scene.ink()) >= MIN_INK * len(scene.buckets):\n            self.menus.append(scene)\n            self.opening = scene\n        self.menu_now = next((menu for menu in self.menus if scene.ink_match(menu) >= MENU_MATCH), None)\n        if self.menu_now is not None and self.menu_now is not self.opening and self.on_menu \\\n                and obs.elapsed_s - self.menu_since >= START_PATIENCE_S:\n            self.menus.remove(self.menu_now)\n            self.menu_now = None\n            self._trace({\"event\": \"menu_forgotten\", \"t\": round(obs.elapsed_s, 2)})\n        on_menu = self.menu_now is not None\n        if on_menu and not self.on_menu:\n            self.menu_since, self.start_index = obs.elapsed_s, 0\n            self._trace({\"event\": \"menu\", \"t\": round(obs.elapsed_s, 2)})\n        if self.on_menu and not on_menu:\n            self.worked = self.last_candidate\n            self._trace({\"event\": \"menu_left\", \"t\": round(obs.elapsed_s, 2), \"after_s\": round(\n                obs.elapsed_s - self.menu_since, 2), \"last_candidate\": self.worked.label if self.worked else None})\n        self.on_menu = on_menu\n\n    def _start_candidate(self, obs):\n        \"\"\"The start candidate due at this step, or None when it is not a candidate's turn.\"\"\"\n        waited = obs.elapsed_s - self.menu_since\n        if self.steps % (START_EVERY if waited < START_PATIENCE_S else 5):\n            return None\n        seen, ordered = set(), []\n        for option in [self.worked, self.start_option, *self.candidates]:\n            if option is not None and option.label not in seen:\n                seen.add(option.label)\n                ordered.append(option)\n        option = ordered[self.start_index % len(ordered)]\n        self.start_index += 1\n        self.last_candidate = option\n        return option\n\n\n    def step(self, obs, tools):\n        began = time.time()\n        if obs.elapsed_s < self.last_elapsed:\n            self._new_game(obs.info)\n        self.last_elapsed = obs.elapsed_s\n        self.steps += 1\n        scene = Scene(obs.image)\n        if self.last_scene is not None and scene.distance(self.last_scene) < STATIC_DISTANCE:\n            self.static_steps += 1\n        else:\n            self.static_steps = 0\n        self.last_scene = scene\n        self._menu_state(obs, scene)\n        if self.orchestrator is not None:\n            self._orchestrate(obs, scene)\n        if self.world[\"player\"]:\n            self.world[\"player_at\"] = scene.player(self.world[\"player\"], self.world[\"player_at\"])\n        options = self.plan.options\n        mode, option = \"pick\", None\n        if self.start and self.on_menu:\n            option = self._start_candidate(obs)\n            mode = \"start\" if option else \"pick\"\n            if option is None and obs.elapsed_s - self.menu_since < START_PATIENCE_S:\n                mode = \"hold\"\n        if mode == \"pick\":\n            try:\n                index = self.picker.pick(options, {\n                    \"jpeg\": obs.image, \"scene\": scene, \"description\": obs.info[\"description\"],\n                    \"controls\": obs.info[\"controls\"], \"goal\": self.plan.goal, \"notes\": self.notes,\n                    \"previous\": self.previous, \"static_steps\": self.static_steps, \"targets\": self.targets,\n                    \"player\": self.world[\"player\"], \"player_at\": self.world[\"player_at\"]})\n            except Exception:\n                print(traceback.format_exc(), file=sys.stderr, flush=True)\n                self._trace({\"event\": \"pick_failed\", \"t\": round(obs.elapsed_s, 2),\n                             \"error\": traceback.format_exc()[-400:]})\n                index = 0\n            option = options[index]\n        if option is None:\n            action, label = Action(\"skip\"), \"skip\"\n        else:\n            action = self.inputs.play(option, obs.info[\"width\"], obs.info[\"height\"], scene, self.world)\n            label = self.previous = option.label\n        last = obs.last_action or {}\n        self._trace({\"event\": \"step\", \"t\": round(obs.elapsed_s, 2), \"mode\": mode, \"pick\": label, \"n\": len(options),\n                     \"menu\": self.on_menu, \"ms\": round(1000 * (time.time() - began), 1), \"last_ok\": last.get(\"ok\"),\n                     \"last_error\": last.get(\"error\"), \"lat\": last.get(\"wall_latency_s\")})\n        self.step_s = time.time() - began\n        return action\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"MODEL_AGENT = QwenAgent\n\nimport time\nfrom o1_actions import starter_options\nfrom o1_agent import START_PATIENCE_S, STATIC_DISTANCE, TwoTierAgent\nfrom o1_perception import Scene\n\n\nclass _NoPicker:\n    def new_game(self):\n        pass\n\n\nclass Agent(TwoTierAgent):\n    \"\"\"The start step from o1_agent in front of the starter's Gemma agent (GemmaAgent above).\"\"\"\n    def __init__(self):\n        super().__init__(None, _NoPicker(), options=starter_options())\n        self.gemma = MODEL_AGENT()\n\n    def _new_game(self, info):\n        super()._new_game(info)\n        if getattr(self, 'gemma', None) is not None:\n            self.gemma.last_action = 'none'\n\n    def step(self, obs, tools):\n        began = time.time()\n        if obs.elapsed_s < self.last_elapsed:\n            self._new_game(obs.info)\n        self.last_elapsed = obs.elapsed_s\n        self.steps += 1\n        scene = Scene(obs.image)\n        self.static_steps = self.static_steps + 1 if (self.last_scene is not None and\n                                                      scene.distance(self.last_scene) < STATIC_DISTANCE) else 0\n        self.last_scene = scene\n        self._menu_state(obs, scene)\n        ctl = getattr(self.gemma, 'ctl', None)\n        if (self.on_menu and not (ctl is not None and ctl.on) and not getattr(self.gemma, 'turn_hold', False)\n                and (obs.elapsed_s <= PROBE_OPEN_S or coach_reads_menu(getattr(self.gemma, 'notes', '')))):\n            option = self._start_candidate(obs)\n            if option is not None:\n                self.previous = option.label\n                self.step_s = time.time() - began\n                return self.inputs.play(option, obs.info['width'], obs.info['height'], scene, self.world)\n            if obs.elapsed_s - self.menu_since < START_PATIENCE_S:\n                self.step_s = time.time() - began\n                return Action('skip')\n        action = self.gemma.step(obs, tools)\n        self.previous = self.gemma.last_action\n        self.step_s = time.time() - began\n        return action\n\n\n    last_action = property(lambda self: self.previous)\n    thought_s = property(lambda self: self.step_s)\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"markdown","source":"## Practice-game solvers","metadata":{}},{"cell_type":"code","source":"os.makedirs('/kaggle/working/solvers', exist_ok=True)\nsys.path.insert(0, '/kaggle/working')\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"%%writefile /kaggle/working/solvers/dispatch.py\n\"\"\"Plays the sample games with their scripted solvers and every other game with `fallback`.\"\"\"\nfrom __future__ import annotations\n\nimport importlib\n\nfrom gga.protocol import Action, Observation, ToolSpec\n\nSOLVERS = {\n    \"asteroid_capitalist\": \"solvers.asteroid_capitalist\",\n    \"blarglike\": \"solvers.blarglike\",\n    \"cavebots\": \"solvers.cavebots\",\n    \"off_line\": \"solvers.off_line\",\n}\n\nBRIEFS = {\n    \"asteroid_capitalist\": \"Fly home through a lawless solar system\",\n    \"blarglike\": \"Traverse a turn-based dungeon, gathering nutrients\",\n    \"cavebots\": \"Dig out from your Core's tunnel\",\n    \"off_line\": \"Stay on the green line to preserve health\",\n}\nRESTARTS = (\"reload\", \"relaunch\")\n\n\ndef game_of(obs: Observation) -> str | None:\n    \"\"\"The sample game this observation is from, or None for any other game.\"\"\"\n    game_id = obs.info.get(\"game_id\")\n    if game_id in SOLVERS:\n        return game_id\n    description = obs.info.get(\"description\") or \"\"\n    return next((g for g, brief in BRIEFS.items() if description.startswith(brief)), None)\n\n\nclass Agent:\n    def __init__(self, fallback=None) -> None:\n\n\n        self.fallback = fallback\n        self.last_elapsed = float(\"inf\")\n        self.solver = None\n\n    def _new_solver(self, obs: Observation):\n        name = SOLVERS.get(game_of(obs))\n        if name is None:\n            return self.fallback or importlib.import_module(\"solvers.generic\").Solver()\n        try:\n            return importlib.import_module(name).Solver()\n        except Exception as e:\n            print(f\"solver {name} failed to load: {e!r}\", flush=True)\n            return self.fallback or importlib.import_module(\"solvers.generic\").Solver()\n\n    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:\n        restarted = any(d.get(\"code\") in RESTARTS for d in (obs.last_action or {}).get(\"dropped\", []))\n        new_game = (self.solver is None or obs.elapsed_s < self.last_elapsed\n                    or (obs.elapsed_s == self.last_elapsed and not obs.last_action))\n        if new_game or (restarted and self.solver is not self.fallback):\n            self.solver = self._new_solver(obs)\n        self.last_elapsed = obs.elapsed_s\n        try:\n            return self.solver.step(obs, tools)\n        except Exception as e:\n            print(f\"solver step failed: {e!r}\", flush=True)\n            return Action(\"skip\", {})\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"%%writefile /kaggle/working/solvers/__init__.py\n\"\"\"Scripted solvers for the GGA sample games, and the dispatcher that picks one.\"\"\"\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"%%writefile /kaggle/working/solvers/asteroid_capitalist.py\n\"\"\"Asteroid Capitalist: hold fire, aim at the nearest enemy with lead, steer by a short-horizon threat model.\n\nScreen = game / 1.2 (the 1920x1080 game is drawn into the top 1600x900 of the viewport).\nRed ships are enemies, blue lasers are enemy bullets, the large green blob below the HUD is us.\n\"\"\"\nfrom __future__ import annotations\n\nimport io\nimport math\nimport os\n\nimport numpy as np\nfrom PIL import Image\n\nfrom gga.protocol import Action\n\nSCALE = 1 / 1.2\nW, H = 1600, 900\nLO, HI_X, HI_Y = 50 * SCALE, W - 50 * SCALE, H - 50 * SCALE\nACC, VMAX, DRAG = 1.5, 7.5, 0.005\nBULLET_V = 15 * 60 * SCALE\nENEMY_V = -3 * 60 * SCALE\nR_SHIP, R_ENEMY, R_BULLET, R_BOSS = 35 * SCALE, 35 * SCALE, 5 * SCALE, 100 * SCALE\nPLAY = (800, 625)\nRESPAWN = (100 * SCALE, 300 * SCALE)\nHOME_X = 190\n\n\nBOSS_W, BOSS_CELLS, BOSS_SEEN, BOSS_R = 140, 60, 3, 170\nPOWERUP_TURNS = 5\nSTANDOFF = float(os.environ.get(\"AC_STANDOFF\", 0.05))\nSTANDOFF_PX = float(os.environ.get(\"AC_STANDOFF_PX\", 200))\nHOME_W = float(os.environ.get(\"AC_HOME_W\", 0.001))\nBOSS_GAP = 650\nDT = 1 / 60\nTURN = 0.2\nDEBUG = os.environ.get(\"AC_DEBUG\")\nCELL = 4\n\nDIRS = {(0, 0): [], (0, -1): [\"w\"], (0, 1): [\"s\"], (-1, 0): [\"a\"], (1, 0): [\"d\"],\n        (-1, -1): [\"w\", \"a\"], (1, -1): [\"w\", \"d\"], (-1, 1): [\"s\", \"a\"], (1, 1): [\"s\", \"d\"]}\n\n\ndef _decode(jpeg):\n    img = Image.open(io.BytesIO(jpeg))\n    img.draft(\"RGB\", (800, 500))\n    a = np.asarray(img.convert(\"RGB\"), dtype=np.int16)\n    if a.shape[1] != 800:\n        a = np.asarray(img.convert(\"RGB\").resize((800, 500)), dtype=np.int16)\n    return a[:450]\n\n\ndef _components(mask, min_cells=1, merge=1):\n    \"\"\"Connected blobs on a CELL grid: list of (x, y, cells, w, h) in screen px.\"\"\"\n    h, w = mask.shape\n    g = mask[: h - h % CELL, : w - w % CELL].reshape(h // CELL, CELL, w // CELL, CELL).sum((1, 3)) >= 2\n    ys, xs = np.nonzero(g)\n    occupied = set(zip(ys.tolist(), xs.tolist()))\n    blobs = []\n    while occupied:\n        start = occupied.pop()\n        stack, cells = [start], [start]\n        while stack:\n            cy, cx = stack.pop()\n            for dy in range(-merge, merge + 1):\n                for dx in range(-merge, merge + 1):\n                    n = (cy + dy, cx + dx)\n                    if n in occupied:\n                        occupied.remove(n)\n                        stack.append(n)\n                        cells.append(n)\n        if len(cells) >= min_cells:\n            cy = np.array([c[0] for c in cells])\n            cx = np.array([c[1] for c in cells])\n            k = 2 * CELL\n            blobs.append(((cx.mean() + 0.5) * k, (cy.mean() + 0.5) * k, len(cells),\n                          (cx.max() - cx.min() + 1) * k, (cy.max() - cy.min() + 1) * k))\n    return blobs\n\n\ndef _merge(blobs, within):\n    \"\"\"Join blobs closer than `within` (a ship's red wings come out as two blobs).\"\"\"\n    blobs = [list(b) for b in blobs]\n    merged = True\n    while merged:\n        merged = False\n        for i in range(len(blobs)):\n            for j in range(i + 1, len(blobs)):\n                a, b = blobs[i], blobs[j]\n                if math.hypot(a[0] - b[0], a[1] - b[1]) < within:\n                    n = a[2] + b[2]\n                    x0 = min(a[0] - a[3] / 2, b[0] - b[3] / 2)\n                    x1 = max(a[0] + a[3] / 2, b[0] + b[3] / 2)\n                    y0 = min(a[1] - a[4] / 2, b[1] - b[4] / 2)\n                    y1 = max(a[1] + a[4] / 2, b[1] + b[4] / 2)\n                    blobs[i] = [(a[0] * a[2] + b[0] * b[2]) / n, (a[1] * a[2] + b[1] * b[2]) / n, n,\n                                x1 - x0, y1 - y0]\n                    del blobs[j]\n                    merged = True\n                    break\n            if merged:\n                break\n    return [tuple(b) for b in blobs]\n\n\ndef _masks(a):\n    R, G, B = a[..., 0], a[..., 1], a[..., 2]\n    red = (R > 150) & (G < 100) & (B < 100) & (R - G > 100)\n    blue = (B > 200) & (G > 140) & (R < 120)\n    green = (G > 160) & (R < 150) & (B < 110) & (G - R > 50)\n    return red, blue, green\n\n\ndef _boss_and_powerups(a, red):\n    R, G, B = a[..., 0], a[..., 1], a[..., 2]\n    dark = (R > 70) & (R < 160) & (G < 50) & (B < 55) & (R - G > 45)\n    reds = [b for b in _components(dark | red, 1, merge=1) if b[2] >= 3]\n    yellow = (R > 220) & (G > 170) & (B < 70)\n    return reds, [b for b in _components(yellow, 1, merge=1) if b[2] >= 5]\n\n\ndef _perceive(jpeg):\n    a = _decode(jpeg)\n    red, blue, green = _masks(a)\n    life = bool(green[5:20, 3:23].sum() > 10)\n    green[:23, :280] = False\n    enemies = _merge(_components(red, 2), 45)\n    bullets = _components(blue, 1, merge=1)\n    greens = _components(green, 1, merge=2)\n    ships = [b for b in greens if b[2] >= 6]\n    reds, powerups = _boss_and_powerups(a, red)\n    return enemies, bullets, ships, life, reds, powerups\n\n\ndef _match(now, before, dt, lo, hi, default):\n    \"\"\"Velocity per blob in `now` from its nearest neighbour in `before`.\"\"\"\n    out = []\n    for x, y, n, w, h in now:\n        best, v = None, default\n        for px, py, *_ in before:\n            d = math.hypot(x - px, y - py)\n            if lo <= d <= hi and (best is None or d < best):\n                best, v = d, ((x - px) / dt, (y - py) / dt)\n        out.append((x, y, v[0] if v else None, v[1] if v else None, max(w, h)))\n    return out\n\n\ndef _sim(pos, vel, plan):\n    \"\"\"Ship positions every 1/60 s under `plan` [(direction, seconds), ...]; game physics in screen px.\"\"\"\n    x, y = pos[0] / SCALE, pos[1] / SCALE\n    vx, vy = vel[0] / SCALE / 60, vel[1] / SCALE / 60\n    out = []\n    for (dx, dy), secs in plan:\n        for _ in range(int(round(secs * 60))):\n            ax, ay = ACC * dx, ACC * dy\n            sp = math.hypot(vx, vy)\n            if sp > 0:\n                ax -= DRAG * sp * vx\n                ay -= DRAG * sp * vy\n            vx, vy = vx + ax, vy + ay\n            sp = math.hypot(vx, vy)\n            if sp > VMAX:\n                vx, vy = vx * VMAX / sp, vy * VMAX / sp\n            if vx * vx + vy * vy < 0.5:\n                vx = vy = 0.0\n            x = min(max(x + vx, 50), 1920 - 50)\n            y = min(max(y + vy, 50), 1080 - 50)\n            out.append((x * SCALE, y * SCALE, vx * SCALE * 60, vy * SCALE * 60))\n    return out\n\n\nclass Solver:\n    def __init__(self):\n        self.pos = (W / 2, H / 2)\n        self.vel = (0.0, 0.0)\n        self.cmd = (0, 0)\n        self.no_life = 0\n        self.turn = 0\n        self.lost = 0\n        self.home_x, self.powerups = HOME_X, []\n        self.boss_hist = []\n        self.boss_seen = 0\n        self.boss_last = None\n        self.boss_missing = 0\n        self.yellow_hist = []\n\n    def step(self, obs, tools):\n        self.turn += 1\n        enemies, bullets, ships, life, reds, powerups = _perceive(obs.image)\n        self.now = obs.elapsed_s\n        if not life:\n            self.no_life += 1\n            if self.no_life >= 2 and self.turn % 3 == 0:\n                self.pos, self.vel, self.cmd = (W / 2, H / 2), (0.0, 0.0), (0, 0)\n                self.boss_seen, self.boss_last, self.boss_hist = 0, None, []\n                return Action(\"click\", {\"x\": PLAY[0], \"y\": PLAY[1]})\n            return Action(\"skip\", {})\n        self.no_life = 0\n\n\n        near = [b for b in ships if math.hypot(b[0] - self.pos[0], b[1] - self.pos[1]) < 120]\n        if self.lost <= 6 and near:\n            ship = max(near, key=lambda b: b[2])\n        else:\n            ship = max((b for b in ships if b[2] >= 12), key=lambda b: b[2], default=None)\n        if ship is not None:\n            sx, sy = ship[0], ship[1]\n            px, py = self.pos\n            if math.hypot(sx - px, sy - py) > 150:\n                self.vel = (0.0, 0.0)\n            self.pos = (sx, sy)\n            self.lost = 0\n        else:\n            self.lost += 1\n            if self.lost > 6:\n                self.pos, self.vel = RESPAWN, (0.0, 0.0)\n\n\n        frames = obs.frames or []\n        if len(frames) >= 2:\n            a = _decode(frames[-2][1])\n            red_b, blue_b, _ = _masks(a)\n            bullets_v = _match(bullets, _components(blue_b, 1, merge=1), 0.05, 10, 70, None)\n        else:\n            bullets_v = [(x, y, None, None, max(w, h)) for x, y, n, w, h in bullets]\n        bullets_v = [b if b[2] is not None else self._aimed(b) for b in bullets_v]\n        if len(frames) >= 4:\n            a = _decode(frames[0][1])\n            red_b, _, _ = _masks(a)\n            enemies_v = _match(enemies, _merge(_components(red_b, 2), 45), 0.15, 3, 60, (ENEMY_V, 0.0))\n        else:\n            enemies_v = [(x, y, ENEMY_V, 0.0, max(w, h)) for x, y, n, w, h in enemies]\n\n        boss = self._find_boss(reds)\n        if boss is not None:\n            enemies_v = [e for e in enemies_v if math.hypot(e[0] - boss[0], e[1] - boss[1]) > BOSS_R]\n            self.boss_hist = [h for h in self.boss_hist if obs.elapsed_s - h[0] < 12] + [(obs.elapsed_s, boss[0], boss[1])]\n            bx, by, bvx, bvy = self._boss_predict(obs.elapsed_s)\n            enemies_v.append((bx, by, bvx, bvy, 200))\n        elif self.boss_last is None:\n            self.boss_hist = []\n        self.home_x = HOME_X if boss is None else min(max(HOME_X, boss[0] - BOSS_GAP), W / 2)\n        self.powerups = self._still(powerups)\n        cmd = self._choose(enemies_v, bullets_v)\n\n        traj = _sim(self.pos, self.vel, [(self.cmd, TURN)])\n        self.cmd = cmd\n        self.pos, self.vel = (traj[-1][0], traj[-1][1]), (traj[-1][2], traj[-1][3])\n\n        aim = self._aim(enemies_v, (traj[-1][0], traj[-1][1]))\n        keys = DIRS[cmd]\n        if DEBUG:\n            if self.turn % (1 if os.environ.get(\"AC_DEBUG_ALL\") else 5) == 0:\n                open(f\"{DEBUG}/{self.turn:05d}.jpg\", \"wb\").write(obs.image)\n            print(f\"t={obs.elapsed_s:.1f} ship={ship and (int(ship[0]), int(ship[1]))} e={len(enemies)} \"\n                  f\"b={len(bullets)} cmd={cmd} aim={int(aim[0]), int(aim[1])}\", flush=True)\n        return Action(\"sequence\", {\"steps\": [{\"keys\": keys, \"buttons\": [\"left\"],\n                                              \"x\": int(aim[0]), \"y\": int(aim[1]), \"duration_ms\": 0}]})\n\n    def _find_boss(self, reds):\n        \"\"\"The boss's centre, from its look: a red part wider than any ship, on BOSS_SEEN turns\n        running; once confirmed, all red near where it was (its two wings, or one tinted body).\"\"\"\n        wide = [b for b in reds if b[3] >= BOSS_W and b[2] >= BOSS_CELLS]\n        self.boss_seen = self.boss_seen + 1 if wide else 0\n        if self.boss_last is None:\n            if self.boss_seen < BOSS_SEEN:\n                return None\n            self.boss_last = max(wide, key=lambda b: b[2])[:2]\n        near = [b for b in reds if math.hypot(b[0] - self.boss_last[0], b[1] - self.boss_last[1]) < BOSS_R]\n        if not near:\n            self.boss_missing += 1\n            if self.boss_missing > 10:\n                self.boss_last, self.boss_hist = None, []\n            return None\n        self.boss_missing = 0\n        n = sum(b[2] for b in near)\n        boss = (sum(b[0] * b[2] for b in near) / n, sum(b[1] * b[2] for b in near) / n, n, 200, 200)\n        self.boss_last = boss[:2]\n        return boss\n\n    def _still(self, yellows):\n        \"\"\"Yellow blobs that have sat in the same place for POWERUP_TURNS turns: pickups.\"\"\"\n        self.yellow_hist = (self.yellow_hist + [yellows])[-POWERUP_TURNS:]\n        if len(self.yellow_hist) < POWERUP_TURNS:\n            return []\n        return [p for p in yellows\n                if all(any(math.hypot(p[0] - q[0], p[1] - q[1]) < 12 for q in past) for past in self.yellow_hist)]\n\n    def _boss_predict(self, now):\n        \"\"\"Boss position and velocity now: x drifts as measured, y bobs on c + a sin(wt) + b cos(wt).\"\"\"\n        hist = self.boss_hist\n        x = hist[-1][1]\n        recent = [h for h in hist if now - h[0] < 1.5]\n        vx = 0.0\n        if len(recent) >= 4 and recent[-1][0] > recent[0][0]:\n            vx = (recent[-1][1] - recent[0][1]) / (recent[-1][0] - recent[0][0])\n            vx = min(max(vx, 2 * ENEMY_V), 0.0) if abs(vx) > 30 else 0.0\n        if len(hist) < 8:\n            return x, hist[-1][2], vx, 0.0\n        t = np.array([h[0] for h in hist])\n        y = np.array([h[2] for h in hist])\n        best = None\n        for w in (0.54, 0.57, 0.6, 0.63, 0.66):\n            A = np.stack([np.ones_like(t), np.sin(w * t), np.cos(w * t)], 1)\n            coef, *_ = np.linalg.lstsq(A, y, rcond=None)\n            res = float(((A @ coef - y) ** 2).sum())\n            if best is None or res < best[0]:\n                best = (res, w, coef)\n        _, w, (c, a, b) = best\n        py = c + a * math.sin(w * now) + b * math.cos(w * now)\n        vy = w * (a * math.cos(w * now) - b * math.sin(w * now))\n        return x, py, vx, vy\n\n    def _aimed(self, b):\n        \"\"\"An unmatched enemy laser: assume it was fired at where we are.\"\"\"\n        x, y, _, _, size = b\n        dx, dy = self.pos[0] - x, self.pos[1] - y\n        n = math.hypot(dx, dy) or 1.0\n        return (x, y, dx / n * BULLET_V, dy / n * BULLET_V, size)\n\n    def _aim(self, enemies, me):\n        best, target = None, None\n        for x, y, vx, vy, size in enemies:\n\n            x, y = x + vx * TURN, y + vy * TURN\n            if x < me[0] - 40 or x > W + 20:\n                continue\n            d = math.hypot(x - me[0], y - me[1])\n            if best is None or d < best:\n                best, target = d, (x, y, vx, vy)\n        if target is None:\n            return (min(me[0] + 600, W - 50), me[1])\n        x, y, vx, vy = target\n        t = 0.0\n        if self.boss_hist and len(self.boss_hist) >= 8 and best > 300 and abs(x - self.boss_hist[-1][1]) < 120:\n            for _ in range(4):\n                tx, ty, _, _ = self._boss_predict(self.now + TURN + t)\n                t = math.hypot(tx - me[0], ty - me[1]) / BULLET_V\n            tx, ty, _, _ = self._boss_predict(self.now + TURN + t)\n        else:\n            for _ in range(3):\n                t = math.hypot(x + vx * t - me[0], y + vy * t - me[1]) / BULLET_V\n            tx, ty = x + vx * t, y + vy * t\n\n        dx, dy = tx - me[0], ty - me[1]\n        n = math.hypot(dx, dy) or 1.0\n        for r in (n, 300, 200, 120):\n            ax, ay = me[0] + dx / n * r, me[1] + dy / n * r\n            if LO <= ax <= HI_X and LO <= ay <= HI_Y:\n                return (ax, ay)\n        return (min(max(tx, LO), HI_X), min(max(ty, LO), HI_Y))\n\n    def _choose(self, enemies, bullets):\n        threats = []\n        for x, y, vx, vy, size in bullets:\n            threats.append((x, y, vx, vy, R_BULLET + R_SHIP, 6.0, 25.0, 0.0))\n        for x, y, vx, vy, size in enemies:\n            r = R_BOSS if size > 120 else R_ENEMY\n            threats.append((x, y, vx, vy, r + R_SHIP, 10.0, 60.0, 0.0 if size > 120 else 1.0))\n        best, choice = None, self.cmd\n        for d in DIRS:\n            costs = []\n            for tail in ((d, 0.6), ((0, 0), 0.6)):\n                traj = _sim(self.pos, self.vel, [(self.cmd, TURN), (d, TURN), tail])\n                costs.append(self._cost(traj, threats))\n            cost = min(costs)\n            x, y = traj[11][0], traj[11][1]\n            if self.powerups:\n                px, py = min(self.powerups, key=lambda p: math.hypot(p[0] - x, p[1] - y))[:2]\n                cost += 0.002 * math.hypot(px - x, py - y)\n            else:\n                cost += HOME_W * (abs(x - self.home_x) + 0.25 * abs(y - H / 2))\n            if d != self.cmd:\n                cost += 0.01\n            if best is None or cost < best:\n                best, choice = cost, d\n        return choice\n\n    @staticmethod\n    def _cost(traj, threats):\n        cost = 0.0\n        for i in range(2, len(traj), 3):\n            t = (i + 1) * DT\n            x, y = traj[i][0], traj[i][1]\n            w = 1.0 / (1.0 + 2.0 * t)\n            edge = min(x - LO, HI_X - x, y - LO, HI_Y - y)\n            if edge < 80:\n                cost += 0.02 * w * (80 - edge) / 80\n            far = i % 12 == 11\n            for tx, ty, vx, vy, r, m0, mt, ship in threats:\n                d = math.hypot(tx + vx * t - x, ty + vy * t - y) - r\n                if far and ship:\n                    cost += STANDOFF * w * math.exp(-max(d, 0.0) / STANDOFF_PX)\n                d -= m0 + mt * t\n                if d < 40:\n                    cost += w * math.exp(-max(d, 0.0) / 12.0) * (3.0 if d < 0 else 1.0)\n        return cost\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"%%writefile /kaggle/working/solvers/blarglike.py\n\"\"\"Blarglike: parse the 30x20 grid from pixels, plan a battery-aware tour of flowers and\nbatteries, then take the exit.\n\nThe game canvas (1024x704, 32 px tiles, map offset 32,32) is scaled to fit the\nviewport height and centred. A move animates in 2 frames and presses every 2\nframes all register, so each decision sends up to MAX_MOVES moves as one timed\nprogram and skips until it has played out; the frame after it shows the settled\ngrid. Every move (a wall bump too) costs 1 battery, so battery, not time, limits\nthe run. Flowers (\"enemies\" in the code) step randomly after every player move;\nwalking into one collects it. The battery is read from the HUD; at 0, R restarts.\n\"\"\"\nfrom __future__ import annotations\n\nimport io\nfrom collections import deque\n\nimport numpy as np\nfrom PIL import Image\n\nfrom gga.protocol import Action\n\nCOLS, ROWS = 30, 20\nMAX_MOVES = 8\nBATTERY_MAX = 50\nBATTERY_GAIN = 5\nFLOWER_GAIN = 10\nRESERVE = 20\nCHASE = 2\nPURSUIT = 6\nGLYPHS = {\n    \" \": \"0000000000000000000000000000000000000000\",\n    \"/\": \"0000000000000040300806010040200804010080\",\n    \"0\": \"0000000000000001c0c823084210842108c32070\",\n    \"1\": \"0000000000000001c0f00c0300c0300c0300c0fc\",\n    \"2\": \"0000000000000001c0880300c020180c060301fc\",\n    \"3\": \"0000000000000001e088030080c01803004430f0\",\n    \"4\": \"0000000000000000603816058260987f0180603c\",\n    \"5\": \"0000000000000003e080200803e08c01004031f0\",\n    \"6\": \"0000000000000000f060300803e0cc2108433078\",\n    \"7\": \"0000000000000003f00402008060100403008020\",\n    \"8\": \"0000000000000001e08c2108c1c08c2108423078\",\n    \"9\": \"0000000000000001c0882308c2307403008060e0\",\n    \"|\": \"0000000000080200802008020080200802008020\",\n}\nTEMPLATES = {ch: np.unpackbits(np.frombuffer(bytes.fromhex(h), np.uint8))[:160].reshape(16, 10).astype(bool)\n             for ch, h in GLYPHS.items()}\nKEYS = {(0, -1): \"ArrowUp\", (0, 1): \"ArrowDown\", (-1, 0): \"ArrowLeft\", (1, 0): \"ArrowRight\"}\n\n\nclass Grid:\n    \"\"\"Per-tile sample indices for the map rectangle found on screen.\"\"\"\n\n    def __init__(self, left, top, tile_w, tile_h, width, height):\n        self.box = (left, top, tile_w, tile_h)\n        k = np.linspace(0.12, 0.88, 12)\n        xs = np.array([[left + (c + f) * tile_w for f in k] for c in range(COLS)])\n        ys = np.array([[top + (r + f) * tile_h for f in k] for r in range(ROWS)])\n        self.xi = np.clip(xs.round().astype(int), 0, width - 1)\n        self.yi = np.clip(ys.round().astype(int), 0, height - 1)\n\n    @classmethod\n    def find(cls, rgb):\n        \"\"\"The map's 30x20 tiles from the frame: the rectangle of navy/blue pixels (map\n        floors and walls; the canvas around it is black, the HUD text white), or None.\"\"\"\n        h, w, _ = rgb.shape\n        r, b = rgb[..., 0].astype(np.int16), rgb[..., 2].astype(np.int16)\n        mask = (b > 40) & (r < 160)\n        cols = np.nonzero(mask.mean(0) > 0.5)[0]\n        rows = np.nonzero(mask.mean(1) > 0.5)[0]\n        if len(cols) < COLS * 4 or len(rows) < ROWS * 4:\n            return None\n        x0, x1, y0, y1 = cols[0], cols[-1] + 1, rows[0], rows[-1] + 1\n        tw, th = (x1 - x0) / COLS, (y1 - y0) / ROWS\n        if not 0.85 < tw / th < 1.15:\n            return None\n        return cls(x0, y0, tw, th, w, h)\n\n    def parse(self, rgb):\n        t = rgb[self.yi[:, None, :, None], self.xi[None, :, None, :]]\n        t = t.reshape(ROWS, COLS, -1, 3).astype(np.int16)\n        r, g, b = t[..., 0], t[..., 1], t[..., 2]\n        n = t.shape[2]\n        yel = ((r > 200) & (g > 180) & (b < 140)).sum(-1) / n\n        red = (r > 180) & (g > 80) & (g < 170)\n        nred = red.sum(-1) / n\n        redb = np.where(red, b, 0).sum(-1) / np.maximum(red.sum(-1), 1)\n        lite = ((b > 200) & (r > 130)).sum(-1) / n\n        blue = (b > 130).sum(-1) / n\n        grid = np.full((ROWS, COLS), \".\")\n        grid[blue > 0.3] = \"#\"\n        grid[lite > 0.25] = \"X\"\n        grid[(nred > 0.03) & (redb <= 100)] = \"A\"\n        grid[(nred > 0.03) & (redb > 100)] = \"E\"\n        player = None\n        if yel.max() > 0.04:\n            player = tuple(int(v) for v in np.unravel_index(yel.argmax(), yel.shape)[::-1])\n            grid[player[1], player[0]] = \"@\"\n        return grid, player\n\n\ndef read_hud(gray, box):\n    \"\"\"The HUD's \"Battery: 40 / 50\" as (40, 50), or None when it cannot be read.\n\n    The text is drawn at canvas (10, 10) in 7 px cells, one map tile left of and above the\n    map (the map sits at canvas (32, 32)); the glyph templates fit the 1600x1000 viewport's\n    scale only, so other scales read nothing (the solver then estimates its battery).\"\"\"\n    left, top, tw, th = box\n    s = tw / 32\n    if abs(s - 1000 / 704) > 0.02:\n        return None\n    cx, cy = left - 32 * s, top - 32 * s\n    best = None\n    for dy in (-1, 0, 1):\n        for dx in (-2, -1, 0, 1, 2):\n            y0 = int(round(cy + 10 * s)) - 8 + dy\n            text, total = \"\", 0\n            for i in range(9, 17):\n                x0 = int(round(cx + (10 + 7 * i) * s)) - 3 + dx\n                cell = gray[max(y0, 0):y0 + 16, max(x0, 0):x0 + 10] > 110\n                if cell.shape != (16, 10):\n                    return None\n                ch, err = min(((c, int((t != cell).sum())) for c, t in TEMPLATES.items()), key=lambda e: e[1])\n                text, total = text + ch, total + err\n            if best is None or total < best[0]:\n                best = (total, text)\n    total, text = best\n    if total > 8 * 10:\n        return None\n    parts = text.split(\"/\")\n    if len(parts) < 2 or not parts[0].strip().isdigit():\n        return None\n    top_part = parts[1].strip().split(\" \")[0]\n    return int(parts[0].strip()), (int(top_part) if top_part.isdigit() and len(top_part) >= 2 else None)\n\n\ndef bfs(grid, start):\n    \"\"\"Distances and parents over non-wall tiles; the exit is a goal, never passed through.\"\"\"\n    dist = {start: 0}\n    parent = {}\n    q = deque([start])\n    while q:\n        x, y = q.popleft()\n        if grid[y, x] == \"X\" and (x, y) != start:\n            continue\n        for dx, dy in KEYS:\n            nx, ny = x + dx, y + dy\n            if 0 <= nx < COLS and 0 <= ny < ROWS and grid[ny, nx] != \"#\" and (nx, ny) not in dist:\n                dist[(nx, ny)] = dist[(x, y)] + 1\n                parent[(nx, ny)] = (x, y)\n                q.append((nx, ny))\n    return dist, parent\n\n\ndef path_to(parent, start, goal):\n    path = [goal]\n    while path[-1] != start:\n        path.append(parent[path[-1]])\n    return path[::-1][1:]\n\n\ndef chase(grid, me, fl, depth=3):\n    \"\"\"The move that catches a wandering flower soonest in expectation.\n\n    Expectimax over my move and the flower's reply: after each player move (a wall bump\n    leaves the player in place) the flower steps uniformly to a free neighbouring floor\n    tile, if it has one; moving into it catches it. Leaves are scored by the distance\n    left, plus one when it is even (an even distance cannot close without a bump).\"\"\"\n    dists = {}\n\n    def d(a, b):\n        if b not in dists:\n            dists[b] = bfs(grid, b)[0]\n        return dists[b].get(a, 99)\n\n    def free(p, me):\n        x, y = p\n        return 0 <= x < COLS and 0 <= y < ROWS and grid[y, x] in \".@\" and p != me\n\n    def value(me, fl, depth):\n        if depth == 0:\n            h = d(me, fl)\n            return h + (h % 2 == 0)\n        best = None\n        for dx, dy in KEYS:\n            nxt = (me[0] + dx, me[1] + dy)\n            if nxt == fl:\n                return 1\n            if not (0 <= nxt[0] < COLS and 0 <= nxt[1] < ROWS) or grid[nxt[1], nxt[0]] == \"#\":\n                nxt = me\n            elif grid[nxt[1], nxt[0]] == \"X\":\n                continue\n            moves = [(fl[0] + ex, fl[1] + ey) for ex, ey in KEYS if free((fl[0] + ex, fl[1] + ey), nxt)]\n            v = 1 + sum(value(nxt, f, depth - 1) for f in moves or [fl]) / max(len(moves), 1)\n            best = v if best is None else min(best, v)\n        return best if best is not None else 99\n\n    def score(k):\n        dx, dy = k\n        nxt = (me[0] + dx, me[1] + dy)\n        if nxt == fl:\n            return -1\n        if not (0 <= nxt[0] < COLS and 0 <= nxt[1] < ROWS) or grid[nxt[1], nxt[0]] == \"#\":\n            nxt = me\n        elif grid[nxt[1], nxt[0]] == \"X\":\n            return 999\n        moves = [(fl[0] + ex, fl[1] + ey) for ex, ey in KEYS if free((fl[0] + ex, fl[1] + ey), nxt)]\n        return sum(value(nxt, f, depth - 1) for f in moves or [fl]) / max(len(moves), 1)\n\n    return min(KEYS, key=score)\n\n\nclass Solver:\n    def __init__(self):\n        self.grid = None\n        self.candidate = None\n        self.turn = 0\n        self.idle = 0\n        self.battery = None\n        self.bmax = BATTERY_MAX\n        self.gap = 1\n        self.sent = None\n        self.stalls = 0\n\n    def step(self, obs, tools):\n        self.turn += 1\n        if self.turn == 1:\n            return Action(\"press_key\", {\"key\": \"Space\"})\n        if obs.program_left_s > 0.05:\n            return Action(\"skip\", {})\n        img = Image.open(io.BytesIO(obs.image))\n        rgb = np.asarray(img.convert(\"RGB\"))\n        if self.grid is None:\n            found = Grid.find(rgb)\n            if found and self.candidate and all(abs(a - b) <= 1 for a, b in zip(found.box, self.candidate.box)):\n                self.grid = found\n            self.candidate = found\n            if self.grid is None:\n                return self._idle(None)\n        hud = read_hud(np.asarray(img.convert(\"L\")), self.grid.box)\n        if hud:\n            self.battery = hud[0]\n            self.bmax = hud[1] or self.bmax\n        grid, player = self.grid.parse(rgb)\n        self._check(player)\n        if player is None or self.battery == 0 or (hud is None and self.stalls >= 3):\n            return self._idle(hud)\n        b = self.battery if self.battery is not None else self.bmax\n        moves = self._plan(grid, player, b)\n        if not moves:\n            return self._idle(hud)\n        self.idle = 0\n        end, moved = player, False\n        for dx, dy in moves:\n            nxt = (end[0] + dx, end[1] + dy)\n            if not (0 <= nxt[0] < COLS and 0 <= nxt[1] < ROWS) or grid[nxt[1], nxt[0]] in \"#E\":\n                break\n            end, moved = nxt, True\n        self.sent = (player, end, moved)\n        if hud is None and self.battery is not None:\n            self.battery = max(self.battery - len(moves), 0)\n        steps = []\n        for dx, dy in moves:\n            steps.append({\"keys\": [KEYS[(dx, dy)]], \"duration_frames\": 1})\n            steps.append({\"keys\": [], \"duration_frames\": self.gap})\n        steps.append({\"keys\": [], \"duration_frames\": 0})\n        return Action(\"sequence\", {\"steps\": steps}, {\"battery\": b, \"player\": list(player), \"gap\": self.gap})\n\n    def _check(self, player):\n        \"\"\"Compare where the last program should have left the player with where it is: still\n        at the start means its presses were dropped (press slower) or the run is over.\"\"\"\n        if self.sent is None:\n            return\n        start, end, moved = self.sent\n        self.sent = None\n        if player == start and moved:\n            self.stalls += 1\n            if self.stalls >= 2:\n                self.gap = min(self.gap + 1, 4)\n        elif player is not None:\n            self.stalls = 0\n\n    def _idle(self, hud):\n        \"\"\"The title screen (\"any key\"), a finished run (R restarts it) or a transition.\"\"\"\n        self.idle += 1\n        if self.idle % 5 == 1 and self.turn > 2:\n            over = self.battery == 0 or self.stalls >= 3\n            if over and self.idle > 1:\n                self.stalls = 0\n                self.battery = None\n            return Action(\"press_key\", {\"key\": \"r\" if over else \"Space\"})\n        return Action(\"skip\", {})\n\n    def _plan(self, grid, player, b):\n        dist, parent = bfs(grid, player)\n        exits = [p for p in dist if grid[p[1], p[0]] == \"X\"]\n        items = [p for p in dist if grid[p[1], p[0]] in \"EA\"]\n        if not exits and not items:\n            return []\n        goal = self._tour(grid, player, b, dist, items, min(exits, key=dist.get) if exits else None)\n        flower = grid[goal[1], goal[0]] == \"E\"\n        if flower and dist[goal] <= PURSUIT:\n            return [chase(grid, player, goal)]\n        path = path_to(parent, player, goal)\n        n = max(1, dist[goal] - 3) if flower else MAX_MOVES\n        moves = []\n        prev = player\n        for p in path[:n]:\n            moves.append((p[0] - prev[0], p[1] - prev[1]))\n            prev = p\n        return moves\n\n    @staticmethod\n    def _walls_near(grid, x, y):\n        return sum(not (0 <= x + dx < COLS and 0 <= y + dy < ROWS) or grid[y + dy, x + dx] == \"#\"\n                   for dx, dy in KEYS)\n\n    def _tour(self, grid, player, b, dist, items, ex):\n        \"\"\"The first item of the best order to visit a subset of items and then the exit.\n\n        Plans are ranked by (battery left at the exit capped at RESERVE, flowers taken, battery\n        left): keep enough charge for the next floor, then take every flower that fits.\"\"\"\n        n = len(items)\n        flower = [grid[p[1], p[0]] == \"E\" for p in items]\n\n        extra = [(1 + CHASE) if flower[i] and dist[p] % 2 == 0 else (CHASE if flower[i] else 0)\n                 for i, p in enumerate(items)]\n        from_item = [bfs(grid, p)[0] for p in items]\n        big = 10 ** 6\n\n        def d(a, j):\n            src = dist if a < 0 else from_item[a]\n            return src.get(items[j], big) + extra[j]\n\n        def collect(h, k, j):\n            h -= k - 1\n            if h <= 0:\n                return None\n            g = FLOWER_GAIN if flower[j] else BATTERY_GAIN\n            return (self.bmax if h + g >= self.bmax else h + g + 1) - 1\n\n        best = {}\n        frontier = {(0, -1): b}\n        first = {(0, -1): None}\n        plans = []\n        while frontier:\n            nxt = {}\n            for (mask, last), h in frontier.items():\n                end = (dist if last < 0 else from_item[last]).get(ex, big) if ex else big\n                nf = sum(flower[i] for i in range(n) if mask >> i & 1)\n                left = h - end\n                if left >= 1:\n                    plans.append(((min(left, RESERVE), nf, left), first[(mask, last)]))\n                else:\n                    plans.append(((left - big, nf, 0), first[(mask, last)]))\n                for j in range(n):\n                    if mask >> j & 1:\n                        continue\n                    h2 = collect(h, d(last, j), j)\n                    if h2 is None:\n                        continue\n                    key = (mask | 1 << j, j)\n                    if h2 > nxt.get(key, -1) and h2 > best.get(key, -1):\n                        nxt[key] = best[key] = h2\n                        first[key] = first[(mask, last)] if last >= 0 else j\n            frontier = nxt\n        _, j = max(plans, key=lambda e: e[0])\n        if j is None:\n            return ex if ex else min(items, key=dist.get)\n        return items[j]\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"%%writefile /kaggle/working/solvers/cavebots.py\n\"\"\"Cavebots: seal the Core into a dug pocket behind a barricade so mutants can never reach it.\n\nThe game (quasilyte/cavebots-game, Ebitengine) scores how long the Core survives. Mutants path with\nA* over the 32 px cave grid; buildings block their cell. So the Core digs a short pocket off a flat\n(\"hard\") cell next to the starting tunnel, walks to its far end, and a barricade built on the flat\ncell cuts the pocket off. Attackers then stop at the reachable cell closest to the Core, which the\npocket keeps two cells away with rock in between (no melee reach, no line of fire).\n\nScreen geometry (1600x900 viewport, 960x540 world camera, so 5/3 px per world px): the camera\ncentres on the spawn cell, so world x 768 is screen x 0 and the tunnel row is found from pixels.\nThe 4 iron that pays for the barricade lies next to the Core; the harvester bot that carries it is\nalways the first cell the game revealed below the tunnel, found by replaying the reveal order.\n\"\"\"\nfrom __future__ import annotations\n\nimport io\nimport os\n\nimport numpy as np\nfrom PIL import Image\n\nfrom gga.protocol import Action\n\nSCALE = 5 / 3\nCELL = 32 * SCALE\nCAM_X = 768\nNEUTRAL = (1200, 150)\nTUNNEL = list(range(39, 31, -1))\n\n\nKINDS = {\n    \"hidden\": (47, 52, 74), \"base\": (96, 104, 149), \"weak\": (83, 89, 123),\n    \"iron\": (151, 146, 167), \"unit\": (87, 126, 94), \"flat\": (67, 55, 122),\n    \"rocky\": (120, 83, 90), \"mud\": (40, 40, 71), \"hard\": (63, 57, 98), \"hard\": (63, 57, 98), \"outer\": (130, 125, 119), \"grass\": (2, 80, 2),\n}\nMOUNTAIN = {\"hidden\", \"base\", \"weak\", \"iron\", \"unit\", \"flat\", \"rocky\"}\nSAFE_UNTIL = 48.0\n\nLOG = os.environ.get(\"CAVEBOTS_LOG\")\nDUMP = os.environ.get(\"CAVEBOTS_DUMP\")\nDUMP = os.environ.get(\"CAVEBOTS_DUMP\")\n\n\ndef cell_xy(cx, cy, ytop, r):\n    \"\"\"Screen centre of grid cell (cx, cy) given the tunnel row r's top screen y.\"\"\"\n    return int((cx * 32 + 16 - CAM_X) * SCALE), int(ytop + (cy - r + 0.5) * CELL)\n\n\nclass Solver:\n    def __init__(self):\n        self.t0 = None\n        self.battle_since = None\n        self.plan = None\n        self.step_i = 0\n        self.wait_until = 0.0\n        self.last_try = -99.0\n        self.seal_cell = None\n        self.last_seal = -99.0\n        self.confirm = 0\n        self.stood = False\n        self.presses = 0\n        self.branch, self.dug_branch, self.burst_since, self.down, self.fled = None, 0, None, 0, False\n        self.battles = 0\n        self.scene = None\n\n\n    def log(self, t, msg):\n        if LOG:\n            with open(LOG, \"a\") as f:\n                f.write(f\"{t:7.2f} {msg}\\n\")\n\n    @staticmethod\n    def detect_scene(im):\n        grass = im[60:780:60, 1000:1580:60].reshape(-1, 3)\n        if (np.mean((grass[:, 1] > 60) & (grass[:, 0] < 40)) > 0.5):\n            return \"battle\"\n        def cyan(y0, y1):\n            band = im[y0:y1, 600:1000].reshape(-1, 3)\n            return np.mean((band[:, 2] > 150) & (band[:, 0] < 150))\n        if cyan(250, 300) > 0.01:\n            return \"results\"\n        if cyan(110, 170) > 0.01:\n            return \"menu\"\n        if cyan(70, 125) > 0.01:\n            return \"settings\"\n        return \"other\"\n\n    def cell_mean(self, im, cx, cy):\n        x, y = cell_xy(cx, cy, self.ytop, self.r)\n        return im[y - 15:y + 15, x - 15:x + 15].reshape(-1, 3).mean(0)\n\n    def classify(self, im, cx, cy):\n        c = self.cell_mean(im, cx, cy)\n        return min(KINDS, key=lambda k: float(np.sum((c - np.array(KINDS[k])) ** 2)))\n\n    def find_tunnel(self, im):\n        \"\"\"Top screen y of the tunnel row: the gap in the beige outer column (cell x 39).\"\"\"\n        x = int((39 * 32 + 16 - CAM_X) * SCALE)\n        col = im[:800, x - 10:x + 10].mean(1)\n        beige = (np.abs(col - np.array(KINDS[\"outer\"])).sum(1) < 60)\n        gap = np.where(~beige)[0]\n        if len(gap) < 30:\n            return None\n\n        runs = np.split(gap, np.where(np.diff(gap) > 1)[0] + 1)\n        run = max(runs, key=len)\n        centre = (run[0] + run[-1]) / 2\n        return centre - CELL / 2\n\n\n    def infer_harvester(self, kinds, r):\n        \"\"\"Replay the game's reveal order (randIterate over the tunnel) to find the seq-0 cell.\n        Fixed loot: seq 0 harvester, 3 flat, 6 iron, 8 patrol, 11 generator bot.\"\"\"\n        need = {0: \"unit\", 3: \"flat\", 6: \"iron\", 8: \"unit\", 11: \"unit\"}\n        found = set()\n        for start in range(8):\n            for inc in (True, False):\n                seen, order, i = set(), [], start\n                for _ in range(8):\n                    x = TUNNEL[i]\n                    for c in ((x + 1, r), (x, r + 1), (x - 1, r), (x, r - 1)):\n                        if c in kinds and c not in seen:\n                            seen.add(c)\n                            order.append(c)\n                    i = (i + 1) % 8 if inc else (i - 1) % 8\n                if all(s < len(order) and kinds[order[s]] == k for s, k in need.items()):\n                    found.add((order[0], order[6]))\n        return found\n\n    def make_plan(self, im):\n        r = self.r\n        kinds = {}\n        for x in range(32, 39):\n            for dy in (-1, 1):\n                kinds[(x, r + dy)] = self.classify(im, x, r + dy)\n        kinds[(31, r)] = self.classify(im, 31, r)\n        found = self.infer_harvester(kinds, r)\n        if len(found) == 1:\n            (h, _), = found\n            harv = {h}\n            options = [{h}, set()]\n        else:\n            harv = {c for c, k in kinds.items() if k == \"unit\" and c[1] != r}\n            options = [harv, set()]\n        flats = [c for c, k in kinds.items() if k == \"flat\"]\n        best = None\n\n        for hs in options:\n            for f in flats:\n                plan = self.plan_pocket(f, hs, kinds)\n                if plan and (best is None or plan[0] < best[0]):\n                    best = plan\n            if best:\n                break\n        self.log(0, f\"r={r} kinds={kinds} harv={harv} flats={flats} best={best}\")\n        if best is None:\n            return None\n        cost, steps, f = best\n        return steps\n\n    def plan_pocket(self, f, harv, kinds):\n        \"\"\"BFS a pocket from flat cell f through rock to a resting cell P for the Core.\n\n        Attack orders aim at the Core's position, 40% of the time offset by up to 64 px (2 cells).\n        The A* then stops at the reachable cell nearest that target, so for every target within\n        2 cells of P the nearest reachable cells must sit 2+ cells from both P and the plug f.\"\"\"\n        r = self.r\n        if any(max(abs(h[0] - f[0]), abs(h[1] - f[1])) <= 1 for h in harv):\n            return None\n        open_ = {(x, r) for x in range(32, 40)} | set(harv)\n\n        def reachable(c):\n            return c in open_ or c[0] >= 40\n\n        def ok_cell(c):\n            x, y = c\n            if not (1 <= x <= 38 and r - 8 <= y <= r + 8) or c == f or reachable(c):\n                return False\n            return not any(reachable((x + dx, y + dy)) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))\n\n        def cheb(a, b):\n            return max(abs(a[0] - b[0]), abs(a[1] - b[1]))\n\n        cands = [(x, y) for x in range(28, 44) for y in range(r - 11, r + 12) if reachable((x, y))]\n\n        def nearest(p):\n            d = min(abs(x - p[0]) + abs(y - p[1]) for x, y in cands)\n            return [c for c in cands if abs(c[0] - p[0]) + abs(c[1] - p[1]) == d]\n\n\n        clear = {c for c in cands if c[0] >= 40}\n        todo = list(clear)\n        while todo:\n            x, y = todo.pop()\n            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):\n                if n in open_ and n not in clear and cheb(n, f) >= 2:\n                    clear.add(n)\n                    todo.append(n)\n\n        def safe(p):\n            if any(cheb(n, p) < 2 for n in nearest(p)):\n                return False\n            for dx in range(-2, 3):\n                for dy in range(-2, 3):\n                    if any(n not in clear for n in nearest((p[0] + dx, p[1] + dy))):\n                        return False\n            return True\n\n        start = [c for c in ((f[0] + 1, f[1]), (f[0] - 1, f[1]), (f[0], f[1] + 1), (f[0], f[1] - 1))\n                 if ok_cell(c)]\n        prev = {c: None for c in start}\n        frontier = list(start)\n        best = None\n        while frontier and best is None:\n            nxt = []\n            for c in frontier:\n                if safe(c):\n                    path = []\n                    p = c\n                    while p is not None:\n                        path.append(p)\n                        p = prev[p]\n                    path.reverse()\n                    if len(path) >= 2 and (best is None or len(path) < len(best)):\n                        best = path\n                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):\n                    n = (c[0] + dx, c[1] + dy)\n                    if n not in prev and ok_cell(n):\n                        prev[n] = c\n                        nxt.append(n)\n            frontier = nxt\n        if best is None:\n            return None\n        path = best\n        steps = [(\"dig\", h) for h in sorted(harv, key=lambda h: (kinds.get(h) != \"unit\", abs(h[0] - 36)))]\n        steps += [(\"dig\", f), (\"dig\", path[0]), (\"dig\", path[1]), (\"seal\", f)]\n        steps += [(\"dig\", c) for c in path[2:]] + [(\"move\", path[-1])]\n        return len(harv) + 1 + len(path), steps, f\n\n\n    def click(self, x, y, button=\"left\"):\n        nx, ny = NEUTRAL\n        return Action(\"sequence\", {\"steps\": [\n            {\"x\": x, \"y\": y, \"duration_frames\": 1},\n            {\"x\": x, \"y\": y, \"buttons\": [button], \"duration_frames\": 2},\n            {\"x\": x, \"y\": y, \"duration_frames\": 1},\n            {\"x\": nx, \"y\": ny, \"duration_frames\": 0},\n        ]})\n\n    def press_at(self, x, y, key):\n        nx, ny = NEUTRAL\n        return Action(\"sequence\", {\"steps\": [\n            {\"x\": x, \"y\": y, \"duration_frames\": 2},\n            {\"x\": x, \"y\": y, \"keys\": [key], \"duration_frames\": 2},\n            {\"x\": x, \"y\": y, \"duration_frames\": 1},\n            {\"x\": nx, \"y\": ny, \"duration_frames\": 0},\n        ]})\n\n    def walled(self, im, c):\n        \"\"\"A barricade's bright outline covers ~40% of its cell; a bare flat cell has none.\"\"\"\n        x, y = cell_xy(c[0], c[1], self.ytop, self.r)\n        a = im[y - 18:y + 18, x - 18:x + 18].reshape(-1, 3).astype(int)\n        return float(np.mean(a.sum(1) > 350)) > 0.25\n\n    def branch_cells(self):\n        \"\"\"A 1-wide serpentine off the Core's resting cell R = (38, row): along R's row, then rows 2 and\n        4 cells toward the tunnel, between columns 26 and 36, cut at the first cell that would touch\n        open ground other than its predecessor or come within 2 cells of anything mutants reach.\"\"\"\n        kind, rest = self.plan[-1]\n        if kind != \"move\" or rest[0] != 38:\n            return []\n        r, y0 = self.r, rest[1]\n        s = 1 if y0 > r else -1\n        rows = [y0, y0 - 2 * s, y0 - 4 * s]\n        cells = [(37, y0)]\n        for i, y in enumerate(rows):\n            xs = range(36, 25, -1) if i % 2 == 0 else range(26, 37)\n            cells += [(x, y) for x in xs]\n            if i + 1 < len(rows):\n                cells.append((cells[-1][0], y - s))\n        digs = {c for k, c in self.plan if k == \"dig\"}\n        open_ = {(x, r) for x in range(32, 40)} | digs\n        reach = {(x, r) for x in range(32, 40)} | {c for c in digs if abs(c[1] - r) <= 1 and c != self.seal_cell}\n        out, prev = [], rest\n        for c in cells:\n            nbrs = [(c[0] + dx, c[1] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]\n            x, y = cell_xy(c[0], c[1], self.ytop, r)\n            if (c in open_ or not (40 <= y <= 770 and x >= 40)\n                    or any(n in open_ and n != prev for n in nbrs)\n                    or min(max(abs(c[0] - q[0]), abs(c[1] - q[1])) for q in reach) < 2\n                    or max(abs(c[0] - self.seal_cell[0]), abs(c[1] - self.seal_cell[1])) < 2):\n                break\n            out.append(c)\n            open_.add(c)\n            prev = c\n        return out\n\n    def extend(self, im, t):\n        \"\"\"After sealing, until SAFE_UNTIL: dig a retreat branch while energy lasts, then return to R\n        (attacks aim where the Core is, and R's nearest reachable cell is the grass). When the plug\n        falls, run to the branch's far end: mutants must then walk the whole branch.\"\"\"\n        if self.branch is None:\n            self.branch = self.branch_cells()\n            self.dug_branch = 0\n            self.log(t, f\"branch {len(self.branch)} cells: {self.branch[:3]}...\")\n        if not self.branch:\n            return Action(\"skip\", {})\n        rest = self.plan[-1][1]\n        walled = self.walled(im, self.seal_cell)\n        self.down = 0 if walled else self.down + 1\n        if self.stood and self.down >= 10 and self.dug_branch and not self.fled:\n            self.fled = True\n            end = self.branch[self.dug_branch - 1]\n            self.log(t, f\"plug down: fleeing to {end}\")\n            self.burst_since, self.last_try, self.confirm = t, t, 0\n            x, y = cell_xy(end[0], end[1], self.ytop, self.r)\n            return self.click(x, y, \"right\")\n\n        early = t - self.battle_since < SAFE_UNTIL or self.fled\n        if self.burst_since is None:\n            if early and self.dug_branch < len(self.branch):\n                self.burst_since, self.last_try, self.confirm = t, -99.0, 0\n            return Action(\"skip\", {})\n        if self.dug_branch >= len(self.branch):\n            return Action(\"skip\", {})\n        c = self.branch[self.dug_branch]\n        k = self.classify(im, *c)\n        self.confirm = self.confirm + 1 if k not in MOUNTAIN and t - self.last_seal > 2.0 else 0\n        if self.confirm >= 3:\n            self.confirm = 0\n            self.dug_branch += 1\n            self.log(t, f\"branch dug {c} -> {k} ({self.dug_branch}/{len(self.branch)})\")\n            self.last_try = -99.0\n            if self.dug_branch < len(self.branch):\n                return Action(\"skip\", {})\n        elif early and (self.last_try < 0 or t - self.last_try < 4.0 or self.fled):\n            if self.last_try < 0 or (self.fled and t - self.last_try > 3.0):\n                self.last_try = t\n                x, y = cell_xy(c[0], c[1], self.ytop, self.r)\n                return self.click(x, y)\n            return Action(\"skip\", {})\n        if self.fled:\n            return Action(\"skip\", {})\n\n        self.burst_since = None\n        x, y = cell_xy(rest[0], rest[1], self.ytop, self.r)\n        return self.click(x, y, \"right\")\n\n    def step(self, obs, tools):\n        t = obs.elapsed_s\n        im = np.asarray(Image.open(io.BytesIO(obs.image)).convert(\"RGB\"))\n        scene = self.detect_scene(im)\n        if DUMP and int(t * 5) % 10 == 0:\n            Image.fromarray(im).save(f\"{DUMP}/t{t:06.1f}.jpg\")\n        if scene != self.scene:\n            self.log(t, f\"scene {scene}\")\n            self.scene = scene\n        if scene != \"battle\":\n            self.battle_since = None\n            if t < self.wait_until:\n                return Action(\"skip\", {})\n            self.wait_until = t + 1.0\n            if scene == \"results\":\n                return self.click(800, 595)\n            if scene == \"menu\":\n                return self.click(800, 335)\n            if scene == \"settings\":\n                return self.click(800, 770)\n            return Action(\"skip\", {})\n\n        if self.battle_since is None:\n            self.battle_since = t\n            self.plan, self.step_i, self.seal_cell, self.last_seal = None, 0, None, -99.0\n            self.stood, self.presses = False, 0\n            self.branch, self.dug_branch, self.burst_since, self.down, self.fled = None, 0, None, 0, False\n            self.battles += 1\n            self.log(t, f\"battle {self.battles} starts\")\n        if t - self.battle_since < 0.6:\n            return Action(\"skip\", {})\n        if self.plan is None:\n            ytop = self.find_tunnel(im)\n            if ytop is None:\n                return Action(\"skip\", {})\n            self.ytop = ytop\n            self.r = 0\n            self.plan = self.make_plan(im) or []\n            self.log(t, f\"plan {self.plan}\")\n\n\n        if self.seal_cell and self.walled(im, self.seal_cell):\n            self.stood = True\n        elif self.seal_cell and t - self.last_seal > 2.5 and not self.fled:\n            self.last_seal = t\n            sx, sy = cell_xy(self.seal_cell[0], self.seal_cell[1], self.ytop, self.r)\n\n\n            self.presses += 1\n            key = \"q\" if self.stood and self.presses % 2 == 0 else \"w\"\n            return self.press_at(sx, sy, key)\n        if self.step_i >= len(self.plan):\n            return self.extend(im, t)\n\n        kind, c = self.plan[self.step_i]\n        if kind == \"seal\":\n            self.seal_cell = c\n            self.log(t, f\"sealing {c}\")\n            self.step_i += 1\n            return self.step(obs, tools)\n        x, y = cell_xy(c[0], c[1], self.ytop, self.r)\n        if kind == \"dig\":\n            k = self.classify(im, *c)\n\n\n            self.confirm = self.confirm + 1 if k not in MOUNTAIN and t - self.last_seal > 2.0 else 0\n            if self.confirm >= 3:\n                self.confirm = 0\n                self.log(t, f\"dug {c} -> {k}\")\n                self.step_i += 1\n                self.last_try = -99\n                return self.step(obs, tools) if self.step_i < len(self.plan) else Action(\"skip\", {})\n            if t - self.last_try > 2.0:\n                self.last_try = t\n                return self.click(x, y)\n            return Action(\"skip\", {})\n        if kind == \"move\":\n            if self.last_try < 0:\n                self.last_try = t\n                return self.click(x, y, \"right\")\n            if t - self.last_try > 2.0:\n                self.step_i += 1\n                self.last_try = -99\n            return Action(\"skip\", {})\n        return Action(\"skip\", {})\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"%%writefile /kaggle/working/solvers/generic.py\n\"\"\"Fallback for unseen games: the starter template's opener, then hold right.\"\"\"\nfrom gga.protocol import Action\n\nOPENING = (\"Space\", \"Enter\", \"click\")\n\n\nclass Solver:\n    def __init__(self):\n        self.turn = 0\n\n    def step(self, obs, tools):\n        self.turn += 1\n        if self.turn <= len(OPENING):\n            opener = OPENING[self.turn - 1]\n            if opener == \"click\":\n                return Action(\"click\", {\"x\": obs.info[\"width\"] // 2, \"y\": obs.info[\"height\"] // 2})\n            return Action(\"press_key\", {\"key\": opener})\n        return Action(\"sequence\", {\"steps\": [{\"keys\": [\"ArrowRight\"], \"duration_ms\": 0}]})\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"%%writefile /kaggle/working/solvers/off_line.py\n\"\"\"Off Line: stay on the line, dodge orange squares, collect blue ones.\n\nRules from the game's source: a 512x512 canvas, a 32 px player moving 4 px a\ngame tick per held arrow, a 5 px line, squares falling speed px a tick\n(truncated to whole px) with speed = 4 * 1.0001**ticks since the attempt\nbegan. When and where is perceived, not assumed: the canvas and the line from\nthe pixels, the attempt's start from where the Space press landed\n(last_action), game ticks per frame from the player's measured step, and the\ndelay until a reply lands from last_action. The speed rule predicts the\nsquares' fall and is checked every turn against their fall measured between\nobs.frames: after consistent disagreement it is re-anchored (its tick count\ninverted from the measured speed), or replaced by the measurement if nothing\nfits. Each decision detects the squares and the player, then plans the next\nframes by dynamic programming over a lattice of player positions one step\napart, scoring health lost (squares: 1 a tick, off the line: 0.2 a tick),\nscore lost off the line and health gained from blue squares.\n\"\"\"\nfrom __future__ import annotations\n\nimport io\nfrom collections import deque\n\nimport numpy as np\nfrom PIL import Image\n\nfrom gga.protocol import Action\n\nW = 512\nPLAYER = 32\nPLAYER_TICK = 4\nLINE_HW = 2.5\nSPEED0, GROWTH = 4.0, 1.0001\nMISMATCHES = 3\nNAVAJO = (255, 222, 173)\nHORIZON = 24\nREACH = 16\n\nACTIONS = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]\nKEYS = {(-1, 0): [\"ArrowLeft\"], (1, 0): [\"ArrowRight\"], (0, -1): [\"ArrowUp\"], (0, 1): [\"ArrowDown\"], (0, 0): []}\n\n\ndef components(mask: np.ndarray) -> list[tuple[int, int, int, int]]:\n    \"\"\"Bounding boxes (x0, y0, x1, y1), exclusive ends, of 4-connected blobs.\"\"\"\n    h, w = mask.shape\n    seen = np.zeros_like(mask, dtype=bool)\n    boxes = []\n    for y, x in zip(*np.nonzero(mask)):\n        if seen[y, x]:\n            continue\n        seen[y, x] = True\n        q = deque([(y, x)])\n        x0 = x1 = x\n        y0 = y1 = y\n        while q:\n            cy, cx = q.popleft()\n            x0, x1, y0, y1 = min(x0, cx), max(x1, cx), min(y0, cy), max(y1, cy)\n            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):\n                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:\n                    seen[ny, nx] = True\n                    q.append((ny, nx))\n        boxes.append((x0, y0, x1 + 1, y1 + 1))\n    return boxes\n\n\ndef decode(jpeg: bytes) -> np.ndarray:\n    return np.asarray(Image.open(io.BytesIO(jpeg)).convert(\"RGB\"), dtype=np.int16)\n\n\ndef orange_boxes(c: np.ndarray) -> list[tuple[int, int, int, int]]:\n    \"\"\"Orange squares in a W x W canvas crop, canvas px.\"\"\"\n    s = c[::2, ::2]\n    r2, g2, b2 = s[..., 0], s[..., 1], s[..., 2]\n    orange = (r2 > 200) & (g2 > 125) & (g2 < 205) & (b2 < 100)\n    return [(2 * x0, 2 * y0, 2 * x1, 2 * y1) for x0, y0, x1, y1 in components(orange)\n            if (x1 - x0) >= 6]\n\n\nclass Solver:\n    def __init__(self):\n        self.start_frame = None\n        self.space_frame = -999\n        self.plan = {}\n        self.player = None\n        self.ticks = 3.0\n        self.steps_seen = []\n        self.gap = 4\n        self.sent_frame = None\n        self.prev = None\n        self.space_land = None\n        self.tick0 = 0.0\n        self.mismatch = 0\n        self.anchors = 0\n        self.measured = None\n        self.rule_ok = True\n        self.canvas = None\n        self.line_cx = 256.0\n\n    @property\n    def step_px(self):\n        return PLAYER_TICK * self.ticks\n\n    def find_canvas(self, img):\n        nav = ((np.abs(img[..., 0] - NAVAJO[0]) < 14) & (np.abs(img[..., 1] - NAVAJO[1]) < 14)\n               & (np.abs(img[..., 2] - NAVAJO[2]) < 18))\n        cols, rows = np.nonzero(nav.any(axis=0))[0], np.nonzero(nav.any(axis=1))[0]\n        if len(cols) < 64 or len(rows) < 64:\n            return self.canvas\n        return int(cols[0]), int(rows[0]), int(max(cols[-1] + 1 - cols[0], rows[-1] + 1 - rows[0]))\n\n    def crop(self, img):\n        \"\"\"The canvas, resampled to W x W canvas px (nearest pixel) if it is drawn scaled.\"\"\"\n        x0, y0, size = self.canvas\n        c = img[y0:y0 + W, x0:x0 + W]\n        if abs(size - W) <= 2 and c.shape[:2] == (W, W):\n            return c\n        idx = (np.arange(W) * size / W).astype(int)\n        return img[np.clip(y0 + idx, 0, img.shape[0] - 1)][:, np.clip(x0 + idx, 0, img.shape[1] - 1)]\n\n\n    def perceive(self, img):\n        c = self.crop(img)\n        green = (c[..., 1] > 170) & (c[..., 0] > 110) & (c[..., 0] < 200) & (c[..., 2] < 110)\n        slate = (c[..., 2] > 170) & (c[..., 0] < 140) & (c[..., 1] < 120)\n        line_cols = (green | slate).mean(axis=0)\n        hits = np.nonzero(line_cols > 0.5)[0]\n        playing = len(hits) > 0\n        if playing:\n            self.line_cx = float(hits.mean() + 0.5)\n        s = c[::2, ::2]\n        r2, g2, b2 = s[..., 0], s[..., 1], s[..., 2]\n        blue = (b2 > 190) & (r2 < 110) & (g2 > 100) & (g2 < 190)\n        slatep = (b2 > 170) & (r2 > 70) & (r2 < 140) & (g2 > 60) & (g2 < 120)\n        black = (r2 < 70) & (g2 < 70) & (b2 < 70)\n        obstacles = orange_boxes(c)\n        body = blue | slatep | black\n        lc = int(self.line_cx) // 2\n        body[:, lc - 2:lc + 2] = False\n        body[:32, :100] = False\n        boxes = components(body)\n        player = None\n        big = [bx for bx in boxes if (bx[3] - bx[1]) >= 11]\n\n        if big:\n            merged = []\n            for bx in sorted(big):\n                if merged and bx[0] - merged[-1][2] <= 6 and bx[1] < merged[-1][3] and bx[3] > merged[-1][1]:\n                    m = merged[-1]\n                    merged[-1] = (min(m[0], bx[0]), min(m[1], bx[1]), max(m[2], bx[2]), max(m[3], bx[3]))\n                else:\n                    merged.append(bx)\n            cands = [m for m in merged if 12 <= m[2] - m[0] <= 22 and 12 <= m[3] - m[1] <= 22]\n            if cands:\n                if self.player is not None:\n                    px, py = self.player\n                    m = min(cands, key=lambda m: abs(m[0] + m[2] - 16 - px) + abs(m[1] + m[3] - 16 - py))\n                else:\n                    m = max(cands, key=lambda m: m[3])\n                cx, cy = (m[0] + m[2]), (m[1] + m[3])\n                player = (cx - 16.0, cy - 16.0)\n                inner_rows = (blue | slatep)[m[1]:m[3], m[0]:m[2]].any(axis=1).sum() * 2\n                self.health = float(min(32, inner_rows))\n        potions = []\n        for x0, y0, x1, y1 in components(blue):\n            w_, h_ = x1 - x0, y1 - y0\n            if 6 <= w_ <= 10 and h_ <= 10 and not (y0 < 30 and x0 < 100):\n                bx = (2 * x0, 2 * y0, 2 * x1, 2 * y1)\n                if player is None or not (bx[0] >= player[0] - 4 and bx[2] <= player[0] + 36\n                                          and bx[1] >= player[1] - 4 and bx[3] <= player[1] + 36):\n                    potions.append(bx)\n        return playing, player, obstacles, potions\n\n\n    def measure_fall(self, obs, obstacles):\n        \"\"\"The squares' fall per frame: the same squares (same columns) in the oldest of obs.frames.\"\"\"\n        fps = obs.info.get(\"fps\", 20)\n        if len(obs.frames) < 2 or not obstacles:\n            return None\n        (t0, jpeg), t1 = obs.frames[0], obs.frames[-1][0]\n        dt = (t1 - t0) * fps\n        if dt < 0.5:\n            return None\n        before = orange_boxes(self.crop(decode(jpeg)))\n        shifts = []\n        for a in obstacles:\n            best = None\n            for b in before:\n                if abs(a[0] - b[0]) > 2 or abs(a[2] - b[2]) > 2:\n                    continue\n                if a[3] < W - 2 and b[3] < W - 2:\n                    d = a[3] - b[3]\n                elif a[1] > 0 and b[1] > 0:\n                    d = a[1] - b[1]\n                else:\n                    continue\n                if d >= -1 and (best is None or d < best):\n                    best = d\n            if best is not None:\n                shifts.append(best)\n        if not shifts:\n            return None\n        return max(0.0, float(np.median(shifts))) / dt\n\n    def learn(self, obs, f, player):\n        \"\"\"The landing delay of our last reply, and ticks per frame from the player's step.\"\"\"\n        la = obs.last_action or {}\n        if self.sent_frame is not None and la.get(\"tool\") == \"sequence\" and la.get(\"ok\") and la.get(\"frame\") is not None:\n            self.gap = max(1, int(la[\"frame\"]) - self.sent_frame)\n        if player is not None and self.prev is not None:\n            pf, ppx, ppy = self.prev\n            held = [self.plan.get(k, (0, 0)) for k in range(pf, f)]\n            nx, ny = sum(m[0] for m in held), sum(m[1] for m in held)\n            hi = W - PLAYER\n\n            xs, ys = [m[0] for m in held if m[0]], [m[1] for m in held if m[1]]\n            if abs(nx) >= 2 and not ys and abs(nx) == len(xs) and 2 < player[0] < hi - 2 and 2 < ppx < hi - 2:\n                self.steps_seen.append((player[0] - ppx) / nx)\n            if abs(ny) >= 2 and not xs and abs(ny) == len(ys) and 2 < player[1] < hi - 2 and 2 < ppy < hi - 2:\n                self.steps_seen.append((player[1] - ppy) / ny)\n            self.steps_seen = [s_ for s_ in self.steps_seen if 1.0 <= s_ <= 80.0][-21:]\n            if len(self.steps_seen) >= 5:\n                t = float(np.median(self.steps_seen)) / PLAYER_TICK\n                self.ticks = float(round(t)) if abs(t - round(t)) < 0.25 and round(t) >= 1 else t\n        self.prev = (f, player[0], player[1]) if player is not None else None\n\n    def speed_at(self, frame):\n        \"\"\"The rule's squares' speed (px a tick, before truncation) at an episode frame.\"\"\"\n        return SPEED0 * GROWTH ** (self.tick0 + max(0, frame - (self.start_frame or frame)) * self.ticks)\n\n    def check_rule(self, f, fall):\n        \"\"\"Compare the measured fall with the rule's truncated speed; re-anchor the rule's\n        tick count after consistent disagreement, or give it up if nothing fits.\"\"\"\n        per_tick = fall / self.ticks\n        self.mismatch = self.mismatch + 1 if abs(per_tick - int(self.speed_at(f))) > 0.5 else 0\n        if self.mismatch < MISMATCHES:\n            return\n        self.mismatch, self.anchors = 0, self.anchors + 1\n        k = round(per_tick)\n        if per_tick < SPEED0 - 0.5 or self.anchors > 4:\n            self.rule_ok = False\n            return\n\n        target = k if abs(per_tick - k) < 0.3 else per_tick\n        ticks = np.log(max(target, SPEED0) / SPEED0) / np.log(GROWTH)\n        self.tick0 = ticks - max(0, f - self.start_frame) * self.ticks\n\n\n    def step(self, obs, tools):\n        f = obs.frame if obs.frame is not None else round(obs.elapsed_s * obs.info.get(\"fps\", 20))\n        img = decode(obs.image)\n        self.canvas = self.find_canvas(img)\n        if self.canvas is None:\n            return Action(\"skip\", {})\n        playing, player, obstacles, potions = self.perceive(img)\n        la = obs.last_action or {}\n        if la.get(\"tool\") == \"press_key\" and la.get(\"ok\") and la.get(\"frame\") is not None:\n            self.space_land = int(la[\"frame\"])\n        if not playing:\n            self.start_frame = None\n            self.plan = {}\n            self.player = self.prev = self.sent_frame = None\n            if f - self.space_frame >= 2 * obs.info.get(\"grid_frames\", 4):\n                self.space_frame = f\n                return Action(\"press_key\", {\"key\": \"Space\"})\n            return Action(\"skip\", {})\n        if self.start_frame is None:\n            known = self.space_land is not None and self.space_land <= f\n            self.start_frame = self.space_land if known else f\n            self.tick0, self.mismatch, self.anchors, self.rule_ok = 0.0, 0, 0, True\n        self.learn(obs, f, player)\n        fall = self.measure_fall(obs, obstacles)\n        if fall is not None:\n            self.measured = fall if self.measured is None else 0.5 * self.measured + 0.5 * fall\n            self.check_rule(f, fall)\n        if player is None:\n            player = self.player if self.player is not None else (W / 2 - PLAYER / 2, W - 2 * PLAYER)\n\n        hi = W - PLAYER\n        px, py = player\n        for k in range(f, f + self.gap):\n            dx, dy = self.plan.get(k, (0, 0))\n            px = min(hi, max(0.0, px + dx * self.step_px))\n            py = min(hi, max(0.0, py + dy * self.step_px))\n        self.player = player\n        health = getattr(self, \"health\", 32.0)\n        moves = self.solve(f + self.gap, px, py, obstacles, potions, health)\n        self.plan.update({f + self.gap + i: m for i, m in enumerate(moves)})\n        self.sent_frame = f\n        for k in [k for k in self.plan if k < f - 64]:\n            del self.plan[k]\n        steps, i = [], 0\n        while i < len(moves):\n            j = i\n            while j < len(moves) and moves[j] == moves[i]:\n                j += 1\n            steps.append({\"keys\": KEYS[moves[i]], \"duration_frames\": j - i})\n            i = j\n        steps.append({\"keys\": [], \"duration_frames\": 0})\n        return Action(\"sequence\", {\"steps\": steps})\n\n    def solve(self, f0, px, py, obstacles, potions, health):\n        n = 2 * REACH + 1\n        STEP, TICKS, GAP, hi = self.step_px, self.ticks, self.gap, W - PLAYER\n        offs = (np.arange(n) - REACH) * STEP\n        X = np.clip(px + offs[None, :], 0, hi) * np.ones((n, 1))\n        Y = np.clip(py + offs[:, None], 0, hi) * np.ones((1, n))\n        valid = ((px + offs[None, :] > -STEP) & (px + offs[None, :] < hi + STEP)\n                 & (py + offs[:, None] > -STEP) & (py + offs[:, None] < hi + STEP))\n        wh = 32.0 / max(health, 3.0)\n\n        costs = []\n        fall = 0.0\n        rate = (self.speed_at if self.rule_ok or self.measured is None\n                else lambda frame: self.measured / TICKS)\n        speed0 = rate(f0 - GAP)\n        for k in range(GAP):\n            fall += speed0 * TICKS\n        for t in range(HORIZON):\n            sp = rate(f0 + t)\n            fall += sp * TICKS\n            cost = np.zeros((n, n))\n            pcx, pcy = X + 16, Y + 16\n            off = np.abs(pcx - self.line_cx) >= PLAYER / 2 + LINE_HW\n            cost += off * (0.2 * TICKS * wh + 1.0)\n            for x0, y0, x1, y1 in obstacles:\n                hw, hh = (x1 - x0) / 2, max(y1 - y0, 16) / 2\n                ocx = (x0 + x1) / 2\n                ocy = (y1 - hh) + fall\n                hit = (np.abs(pcx - ocx) < 16 + hw + 2) & (np.abs(pcy - ocy) < 16 + hh + 2)\n                cost += hit * (1.0 * TICKS * wh * 1.5)\n            for x0, y0, x1, y1 in potions:\n                ocx, ocy = (x0 + x1) / 2, (y1 - 8) + fall\n                got = (np.abs(pcx - ocx) < 24) & (np.abs(pcy - ocy) < 24)\n                cost -= got * min(8.0, 32.0 - health) * wh * 0.5 / 3\n            cost += np.maximum(0, hi * 0.75 - Y) * 0.01\n            cost[~valid] = 1e6\n            costs.append(cost)\n\n        V = np.zeros((n, n))\n        best = []\n        for t in range(HORIZON - 1, -1, -1):\n            cands = []\n            for dx, dy in ACTIONS:\n                sh = np.full((n, n), 1e7)\n                ys = slice(max(0, -dy), n - max(0, dy))\n                yd = slice(max(0, dy), n - max(0, -dy))\n                xs = slice(max(0, -dx), n - max(0, dx))\n                xd = slice(max(0, dx), n - max(0, -dx))\n                sh[ys, xs] = (costs[t] + V)[yd, xd]\n                cands.append(sh + 0.01 * (dx != 0 or dy != 0))\n            cands = np.stack(cands)\n            best.append(cands.argmin(axis=0))\n            V = cands.min(axis=0)\n        best.reverse()\n        iy = ix = REACH\n        moves = []\n        for t in range(HORIZON):\n            a = ACTIONS[best[t][iy, ix]]\n            moves.append(a)\n            ix = min(n - 1, max(0, ix + a[0]))\n            iy = min(n - 1, max(0, iy + a[1]))\n        return moves\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"code","source":"%%writefile /kaggle/working/scripted_agent.py\n\"\"\"Submission agent for local runs: scripted solvers for the sample games, solvers.generic otherwise.\"\"\"\nimport os\nimport sys\n\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\n\nfrom solvers.dispatch import Agent\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"markdown","source":"## Assemble the agent","metadata":{}},{"cell_type":"code","source":"from solvers.dispatch import Agent as Dispatch\n\nStartStepAgent = Agent\n\n\nclass Agent(Dispatch):\n    \"\"\"Sample games -> scripted solver; every other game -> start step + MODEL_AGENT.\"\"\"\n    def __init__(self):\n        super().__init__(fallback=StartStepAgent())\n","metadata":{},"outputs":[],"execution_count":null},{"cell_type":"markdown","source":"## Serve the submission","metadata":{}},{"cell_type":"code","source":"from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer\n\nif chromium.wait():\n    print('warning: Chromium install returned an error')\nif RERUN:\n    MANAGER.wait_until(SERVE_AT_S)\nelif FULL_COMMIT:\n    if not MANAGER.wait_until(25 * 60):\n        show_log_tail()\n        raise RuntimeError('Qwen startup timed out during Save & Run All')\n    probe = Image.new('RGB', (640, 360), (40, 40, 40))\n    if not MANAGER.generate('Reply with one word.', [probe], 'Say ok.', '', 8, 'line'):\n        show_log_tail()\n        raise RuntimeError('Qwen returned an empty visual response during Save & Run All')\nprint(f'serving at {time.time() - NOTEBOOK_START_TIME:.0f}s, model={MANAGER.state}')\nPath('/kaggle/working/agent.py').write_text('from __main__ import Agent\\n')\nGGAInferenceServer().run()\n","metadata":{},"outputs":[],"execution_count":null}]}
```


## [Output] agent.py  (27 bytes)

```
from __main__ import Agent

```


## [Output] qwen-you-have-10-minutes-gga.log  (10260 bytes)

```
[{"stream_name":"stderr","time":9.64624733,"data":"0.00s - Debugger warning: It seems that frozen modules are being used, which may\n"}
,{"stream_name":"stderr","time":9.64627383,"data":"0.00s - make the debugger miss breakpoints. Please pass -Xfrozen_modules=off\n"}
,{"stream_name":"stderr","time":9.64627578,"data":"0.00s - to python to disable frozen modules.\n"}
,{"stream_name":"stderr","time":9.64627696,"data":"0.00s - Note: Debugging will proceed. Set PYDEVD_DISABLE_FILE_VALIDATION=1 to disable this validation.\n"}
,{"stream_name":"stderr","time":10.153106324,"data":"0.00s - Debugger warning: It seems that frozen modules are being used, which may\n"}
,{"stream_name":"stderr","time":10.153131564,"data":"0.00s - make the debugger miss breakpoints. Please pass -Xfrozen_modules=off\n"}
,{"stream_name":"stderr","time":10.153133364,"data":"0.00s - to python to disable frozen modules.\n"}
,{"stream_name":"stderr","time":10.153134564,"data":"0.00s - Note: Debugging will proceed. Set PYDEVD_DISABLE_FILE_VALIDATION=1 to disable this validation.\n"}
,{"stream_name":"stdout","time":11.677142187,"data":"rerun=False\n"}
,{"stream_name":"stdout","time":11.677163027,"data":"wheelhouse=/kaggle/input/datasets/dfranzen/pennyroyal-v253\n"}
,{"stream_name":"stdout","time":11.677164987,"data":"flash=/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1\n"}
,{"stream_name":"stdout","time":11.677166227,"data":"draft=/kaggle/input/models/dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1\n"}
,{"stream_name":"stdout","time":16.735524128,"data":"common setup done at 6s\n"}
,{"stream_name":"stdout","time":17.212237551,"data":"server interpreter: /usr/bin/python3.12 (3, 12, True)\n"}
,{"stream_name":"stdout","time":17.212265351,"data":"Precaching: Started...\n"}
,{"stream_name":"stdout","time":24.071046168,"data":"Precaching: loaded 211 files (6.70 GB) in 6.85 seconds.\n"}
,{"stream_name":"stdout","time":24.071067088,"data":"\n"}
,{"stream_name":"stdout","time":24.862132846,"data":"=== installing Pennyroyal (offline) ===\n"}
,{"stream_name":"stdout","time":24.862152356,"data":"$ /tmp/sgl-intel/bin/uv venv --python /usr/bin/python3.12 /tmp/sgl-intel/venv\n"}
,{"stream_name":"stdout","time":25.121228888,"data":"$ /tmp/sgl-intel/bin/uv pip install --python /tmp/sgl-intel/venv/bin/python --no-index --find-links /kaggle/input/datasets/dfranzen/pennyroyal-v253/wheels -r /kaggle/input/datasets/dfranzen/pennyroyal-v253/requirements.lock\n"}
,{"stream_name":"stdout","time":34.023939043,"data":"$ /tmp/sgl-intel/bin/uv pip install --python /tmp/sgl-intel/venv/bin/python --no-index --find-links /kaggle/input/datasets/dfranzen/pennyroyal-v253/wheels --reinstall --no-deps /kaggle/input/datasets/dfranzen/pennyroyal-v253/wheels/sglang-0.5.19+gd00d88efc8d6-cp312-cp312-linux_x86_64.whl\n"}
,{"stream_name":"stdout","time":35.920191543,"data":"$ /tmp/sgl-intel/venv/lib/python3.12/site-packages/nvidia/cu13/bin/nvcc --version\n"}
,{"stream_name":"stdout","time":35.920209433,"data":"nvcc: NVIDIA (R) Cuda compiler driver\n"}
,{"stream_name":"stdout","time":35.920211093,"data":"Copyright (c) 2005-2025 NVIDIA Corporation\n"}
,{"stream_name":"stdout","time":35.920212353,"data":"Built on Wed_Aug_20_01:58:59_PM_PDT_2025\n"}
,{"stream_name":"stdout","time":35.920213353,"data":"Cuda compilation tools, release 13.0, V13.0.88\n"}
,{"stream_name":"stdout","time":35.920214153,"data":"Build cuda_13.0.r13.0/compiler.36424714_0\n"}
,{"stream_name":"stdout","time":35.920215193,"data":"Host compiler: g++-13\n"}
,{"stream_name":"stdout","time":35.920216063,"data":"$ /tmp/sgl-intel/venv/bin/python -c 'import sglang, torch; print('\"'\"'sglang'\"'\"', sglang.__version__, '\"'\"'| torch'\"'\"', torch.__version__); assert torch.cuda.is_available(), '\"'\"'CUDA unavailable'\"'\"'; print('\"'\"'GPU:'\"'\"', torch.cuda.get_device_name(0), '\"'\"'capability:'\"'\"', torch.cuda.get_device_capability(0))'\n"}
,{"stream_name":"stdout","time":63.762907041,"data":"sglang 0.5.19+gd00d88efc8d6 | torch 2.13.0+cu130\n"}
,{"stream_name":"stdout","time":63.762951471,"data":"GPU: NVIDIA RTX PRO 6000 Blackwell Server Edition capability: (12, 0)\n"}
,{"stream_name":"stdout","time":64.026663753,"data":"Target: /kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1 | shards: 38 | PLE dtype: checkpoint default (typically BF16)\n"}
,{"stream_name":"stdout","time":64.026675263,"data":"Draft source: /kaggle/input/models/dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1\n"}
,{"stream_name":"stdout","time":64.026676693,"data":"SGLang draft view: /tmp/sgl-intel/draft-view-746747f37bf36968 (2 linked weight shards)\n"}
,{"stream_name":"stdout","time":64.217992842,"data":"\n"}
,{"stream_name":"stdout","time":64.218019972,"data":"/tmp/sgl-intel/venv/bin/sglang serve --model-path /kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1 --load-format safetensors --model-loader-extra-config '{\"enable_multithread_load\":false}' --served-model-name flashnext --host 127.0.0.1 --port 8001 --tensor-parallel-size 1 --dtype bfloat16 --quantization auto-round --kv-cache-dtype fp8_e4m3 --mem-fraction-static 0.94 --context-length 65536 --page-size 64 --max-running-requests 2 --chunked-prefill-size 8192 --max-prefill-tokens 16384 --cuda-graph-max-bs-decode 2 --cuda-graph-bs-decode 1 2 --mamba-ssm-dtype bfloat16 --max-mamba-cache-size 16 --mamba-radix-cache-strategy extra_buffer --mamba-track-interval 64 --mamba-backend flashinfer --linear-attn-decode-backend flashinfer --linear-attn-prefill-backend flashinfer --moe-runner-backend auto --ple-offload-embedding --trust-remote-code --mm-feature-transport cpu --image-processor-backend pil --reasoning-parser qwen3 --tool-call-parser qwen3_coder --default-chat-template-kwargs '{\"preserve_thinking\":true}' --watchdog-timeout 1800 --schedule-policy lpm --warmups structured_output --enable-cache-report --enable-metrics --enable-request-time-stats-logging --weight-loader-prefetch-checkpoints --weight-loader-drop-cache-after-load --chat-template /kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1/chat_template.jinja --gdn-mtp-cache-mode none --speculative-algorithm NEXTN --speculative-num-steps 3 --speculative-eagle-topk 1 --speculative-num-draft-tokens 4 --speculative-draft-model-path /tmp/sgl-intel/draft-view-746747f37bf36968 --speculative-draft-model-quantization compressed-tensors --speculative-moe-runner-backend auto --speculative-draft-kv-cache-dtype fp8_e4m3 --speculative-accept-threshold-single 1.0 --speculative-accept-threshold-acc 1.0 --speculative-token-map /kaggle/input/datasets/dfranzen/pennyroyal-v253/hot_tokens_64k.pt\n"}
,{"stream_name":"stdout","time":64.218026232,"data":"Precaching: Started...\n"}
,{"stream_name":"stdout","time":64.218027572,"data":"\n"}
,{"stream_name":"stdout","time":64.218028602,"data":"SGLang pid 746 -\u003e /kaggle/working/serve.log (launched at 53s)\n"}
,{"stream_name":"stdout","time":64.538757458,"data":"Writing /kaggle/working/o1/o1_perception.py\n"}
,{"stream_name":"stdout","time":64.548850758,"data":"Writing /kaggle/working/o1/o1_actions.py\n"}
,{"stream_name":"stdout","time":64.558107849,"data":"Writing /kaggle/working/o1/o1_pickers.py\n"}
,{"stream_name":"stdout","time":64.568007589,"data":"Writing /kaggle/working/o1/o1_agent.py\n"}
,{"stream_name":"stdout","time":64.606188731,"data":"Writing /kaggle/working/solvers/dispatch.py\n"}
,{"stream_name":"stdout","time":64.614102281,"data":"Writing /kaggle/working/solvers/__init__.py\n"}
,{"stream_name":"stdout","time":64.624485632,"data":"Writing /kaggle/working/solvers/asteroid_capitalist.py\n"}
,{"stream_name":"stdout","time":64.634965372,"data":"Writing /kaggle/working/solvers/blarglike.py\n"}
,{"stream_name":"stdout","time":64.645923833,"data":"Writing /kaggle/working/solvers/cavebots.py\n"}
,{"stream_name":"stdout","time":64.654201823,"data":"Writing /kaggle/working/solvers/generic.py\n"}
,{"stream_name":"stdout","time":64.665041364,"data":"Writing /kaggle/working/solvers/off_line.py\n"}
,{"stream_name":"stdout","time":64.673243724,"data":"Writing /kaggle/working/scripted_agent.py\n"}
,{"stream_name":"stdout","time":638.960128106,"data":"Precaching: loaded 62 files (185.40 GB) in 574.45 seconds.\n"}
,{"stream_name":"stdout","time":638.960159576,"data":"\n"}
,{"stream_name":"stdout","time":814.167540818,"data":"Flash-Next ready at notebook 801s\n"}
,{"stream_name":"stdout","time":815.027106622,"data":"serving at 804s, model=ready\n"}
,{"stream_name":"stdout","time":815.280780697,"data":"coach thinking so far: {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0, 'prompt_tokens': 0, 'cached_tokens': 0, 'trims': 0, 'errors': 0, 'think_in_content': 0}\n"}
,{"stream_name":"stdout","time":815.280793887,"data":"[GGA InferenceServer] Loaded agent: Agent\n"}
,{"stream_name":"stdout","time":815.374670396,"data":"[GGA InferenceServer] Not a rerun; wrote placeholder /kaggle/working/submission.parquet so this notebook version can be submitted. The scored submission is written by the gateway during the competition rerun.\n"}
,{"stream_name":"stderr","time":820.758365248,"data":"/usr/local/lib/python3.13/dist-packages/mistune.py:435: SyntaxWarning: invalid escape sequence '\\|'\n"}
,{"stream_name":"stderr","time":820.758391498,"data":"  cells[i][c] = re.sub('\\\\\\\\\\|', '|', cell)\n"}
,{"stream_name":"stderr","time":821.21697005,"data":"/usr/local/lib/python3.13/dist-packages/nbconvert/filters/filter_links.py:36: SyntaxWarning: invalid escape sequence '\\_'\n"}
,{"stream_name":"stderr","time":821.21698586,"data":"  text = re.sub(r'_', '\\_', text) # Escape underscores in display text\n"}
,{"stream_name":"stderr","time":822.131672734,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to notebook\n"}
,{"stream_name":"stderr","time":822.177414563,"data":"[NbConvertApp] Writing 321459 bytes to __notebook__.ipynb\n"}
,{"stream_name":"stderr","time":823.391631831,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to html\n"}
,{"stream_name":"stderr","time":824.807747715,"data":"[NbConvertApp] Writing 1686373 bytes to __results__.html\n"}
]
```


## [Output] scripted_agent.py  (226 bytes)

```
"""Submission agent for local runs: scripted solvers for the sample games, solvers.generic otherwise."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from solvers.dispatch import Agent

```


## [Output] serve.log  (37842 bytes)

```
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[2026-12-08 13:16:04] Breakable CUDA graph is incompatible with multimodal model; disabling prefill CUDA graph.
[2026-12-08 13:16:04] Setting page size to 64 for compressed QSA (full//ratio compressed addressing).
[2026-12-08 13:16:06] Attention backend not specified. Use flashinfer backend by default.
[2026-12-08 13:16:06] Successfully imported FlashInfer mamba module
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[2026-12-08 13:16:06] DeepSeek MTP does not require setting speculative_draft_model_path.
[2026-12-08 13:16:08] server_args={'model_path': '/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1', 'tokenizer_path': '/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1', 'tokenizer_mode': 'auto', 'tokenizer_backend': 'huggingface', 'tokenizer_worker_num': 1, 'detokenizer_worker_num': 1, 'skip_tokenizer_init': False, 'load_format': 'safetensors', 'model_loader_extra_config': '{"enable_multithread_load":false}', 'trust_remote_code': True, 'context_length': 65536, 'is_embedding': False, 'enable_multimodal': None, 'revision': None, 'model_impl': 'auto', 'model_config_parser': 'auto', 'json_model_override_args': '{}', 'dtype': 'bfloat16', 'quantization': 'auto-round', 'quantization_param_path': None, 'kv_cache_dtype': 'fp8_e4m3', 'enable_fp32_lm_head': False, 'modelopt_quant': None, 'modelopt_checkpoint_restore_path': None, 'modelopt_checkpoint_save_path': None, 'modelopt_export_path': None, 'quantize_and_serve': False, 'rl_quant_profile': None, 'enable_tf32_matmul': False, 'mem_fraction_static': 0.94, 'max_running_requests': 2, 'max_queued_requests': None, 'max_total_tokens': None, 'chunked_prefill_size': 8192, 'prefill_decode_interval': 0, 'enable_dynamic_chunking': False, 'max_prefill_tokens': 16384, 'prefill_max_requests': None, 'schedule_policy': 'lpm', 'enable_priority_scheduling': False, 'disable_priority_preemption': False, 'default_priority_value': None, 'abort_on_priority_when_disabled': False, 'schedule_low_priority_values_first': False, 'priority_scheduling_preemption_threshold': 10, 'retraction_policy': 'length', 'schedule_conservativeness': 1.0, 'page_size': 64, 'c128_page_size': 16, 'swa_full_tokens_ratio': 0.8, 'disable_hybrid_swa_memory': False, 'radix_eviction_policy': 'lru', 'prefill_only_disable_kv_cache': False, 'disable_radix_cache': False, 'enable_page_major_kv_layout': False, 'enable_unified_memory': False, 'disable_chunked_prefix_cache': False, 'disable_overlap_schedule': False, 'num_continuous_decode_steps': 1, 'scheduler_recv_interval': 1, 'enable_mixed_chunk': False, 'nccl_port': None, 'dist_timeout': None, 'dist_init_addr': None, 'gated_launch_port': None, 'nnodes': 1, 'node_rank': 0, 'tp_size': 1, 'dcp_size': 1, 'pp_size': 1, 'pp_max_micro_batch_size': None, 'pp_async_batch_depth': 0, 'dp_size': 1, 'load_balance_method': 'round_robin', 'attn_cp_size': 1, 'moe_dp_size': 1, 'dwdp_size': 1, 'dcp_comm_backend': 'ag_rs', 'dcp_replicate_q_proj': None, 'enable_prefill_cp': False, 'cp_strategy': None, 'enable_dsa_cache_layer_split': False, 'enable_dsa_prefill_context_parallel': False, 'dsa_prefill_cp_mode': 'round-robin-split', 'enable_prefill_context_parallel': False, 'prefill_cp_mode': 'in-seq-split', 'enable_cp_decode_attn_tp': False, 'enable_dp_attention': False, 'enable_dp_attention_local_control_broadcast': False, 'enable_dp_lm_head': False, 'enable_tp_lm_head_all_to_all': False, 'enable_attn_tp_input_scattered': False, 'enable_shared_experts_attn_tp': False, 'enable_dense_mlp_attn_tp': False, 'disable_attn_tp_gather': False, 'enable_p2p_check': False, 'device': 'cuda', 'base_gpu_id': 0, 'gpu_id_step': 1, 'random_seed': 656340434, 'mlx_enable_sampling': False, 'watchdog_timeout': 1800.0, 'soft_watchdog_timeout': None, 'sleep_on_idle': False, 'use_ray': False, 'custom_sigquit_handler': None, 'numa_node': None, 'gc_threshold': None, 'host': '127.0.0.1', 'port': 8001, 'fastapi_root_path': '', 'smg_grpc_mode': False, 'grpc_mode': False, 'grpc_port': None, 'sidecar': None, 'sidecar_args': None, 'skip_server_warmup': False, 'warmups': 'structured_output', 'enable_http2': False, 'http2_max_concurrent_streams': 200, 'ssl_keyfile': None, 'ssl_certfile': None, 'ssl_ca_certs': None, 'ssl_keyfile_password': None, 'enable_ssl_refresh': False, 'api_key': None, 'admin_api_key': None, 'served_model_name': 'flashnext', 'weight_version': 'default', 'chat_template': '/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1/chat_template.jinja', 'hf_chat_template_name': None, 'completion_template': None, 'file_storage_path': 'sglang_storage', 'enable_cache_report': True, 'reasoning_parser': 'qwen3', 'default_chat_template_kwargs': {'preserve_thinking': True}, 'strip_thinking_cache': False, 'enable_strict_thinking': False, 'tool_call_parser': 'qwen3_coder', 'tool_server': None, 'sampling_defaults': 'model', 'asr_max_buffer_seconds': 60, 'asr_max_concurrent_sessions': 32, 'preferred_sampling_params': None, 'allow_auto_truncate': False, 'stream_interval': 1, 'batch_notify_size': 16, 'stream_response_default_include_usage': False, 'incremental_streaming_output': False, 'enable_streaming_session': False, 'enable_session_radix_cache': False, 'log_level': 'info', 'log_level_http': None, 'log_requests': False, 'log_requests_level': 2, 'log_requests_format': 'text', 'log_requests_target': None, 'uvicorn_access_log_exclude_prefixes': [], 'crash_dump_folder': None, 'show_time_cost': False, 'enable_metrics': True, 'smg_http_sidecar_port': None, 'enable_mfu_metrics': False, 'enable_metrics_for_all_schedulers': False, 'load_snapshot_publish_interval': 15, 'tokenizer_metrics_custom_labels_header': 'x-custom-labels', 'tokenizer_metrics_allowed_custom_labels': None, 'extra_metric_labels': None, 'bucket_time_to_first_token': None, 'bucket_inter_token_latency': None, 'bucket_e2e_request_latency': None, 'prompt_tokens_buckets': None, 'generation_tokens_buckets': None, 'gc_warning_threshold_secs': 0.0, 'decode_log_interval': 40, 'enable_request_time_stats_logging': True, 'kv_events_config': None, 'enable_forward_pass_metrics': False, 'forward_pass_metrics_worker_id': '', 'forward_pass_metrics_ipc_name': None, 'enable_trace': False, 'trace_modules': 'request', 'otlp_traces_endpoint': 'localhost:4317', 'export_metrics_to_file': False, 'export_metrics_to_file_dir': None, 'stat_loggers': None, 'constrained_json_whitespace_pattern': None, 'constrained_json_disable_any_whitespace': False, 'attention_backend': 'flashinfer', 'decode_attention_backend': None, 'prefill_attention_backend': None, 'sampling_backend': 'flashinfer', 'grammar_backend': 'xgrammar', 'radix_cache_backend': None, 'mm_attention_backend': None, 'fp8_gemm_runner_backend': 'auto', 'fp4_gemm_runner_backend': 'auto', 'bf16_gemm_backend': 'auto', 'dsa_prefill_backend': None, 'dsv4_prefill_backend': 'auto', 'dsa_decode_backend': None, 'dsa_paged_mqa_logits_backend': 'auto', 'dsa_topk_backend': 'sgl-kernel', 'disable_flashinfer_autotune': False, 'flashinfer_autotune_skip_ops': None, 'mamba_backend': 'flashinfer', 'cuda_graph_config': {'decode': {'backend': 'full', 'max_bs': 2, 'bs': [1, 2], 'tc_compiler': 'eager', 'full_prefill_max_req': None, 'full_prefill_prefix_chunk_tokens': None}, 'prefill': {'backend': 'disabled', 'max_bs': 8192, 'bs': [4, 8, 12, 16, 20, 24, 28, 32, 48, 64, 80, 96, 112, 128, 144, 160, 176, 192, 208, 224, 240, 256, 288, 320, 352, 384, 416, 448, 480, 512, 576, 640, 704, 768, 832, 896, 960, 1024, 1280, 1536, 1792, 2048, 2304, 2560, 2816, 3072, 3328, 3584, 3840, 4096, 4608, 5120, 5632, 6144, 6656, 7168, 7680, 8192], 'tc_compiler': 'eager', 'full_prefill_max_req': None, 'full_prefill_prefix_chunk_tokens': None}}, 'cuda_graph_backend_decode': None, 'cuda_graph_backend_prefill': None, 'cuda_graph_max_bs_decode': 2, 'cuda_graph_max_bs_prefill': None, 'cuda_graph_bs_decode': [1, 2], 'cuda_graph_bs_prefill': None, 'cuda_graph_tc_compiler': None, 'disable_prefill_cuda_graph': False, 'disable_decode_cuda_graph': False, 'disable_cuda_graph': False, 'disable_cuda_graph_padding': False, 'enable_profile_cuda_graph': False, 'enable_cudagraph_gc': False, 'debug_cuda_graph': False, 'enable_layerwise_nvtx_marker': False, 'enable_nccl_nvls': False, 'enable_symm_mem': False, 'triton_attention_reduce_in_fp32': False, 'triton_attention_num_kv_splits': 8, 'triton_attention_split_tile_size': None, 'flashinfer_mla_disable_ragged': False, 'enable_fused_qk_norm_rope': False, 'enable_precise_embedding_interpolation': False, 'enable_fused_moe_sum_all_reduce': False, 'enable_deepseek_v4_fp4_indexer': False, 'disable_custom_all_reduce': False, 'enable_mscclpp': False, 'enable_torch_symm_mem': False, 'enable_scattered_sconv': False, 'pre_warm_nccl': False, 'enable_quant_communications': False, 'enable_flashinfer_allreduce_fusion': False, 'enforce_disable_flashinfer_allreduce_fusion': False, 'flashinfer_allreduce_fusion_backend': None, 'enable_aiter_allreduce_fusion': False, 'enable_torch_compile': False, 'enable_torch_compile_debug_mode': False, 'torch_compile_max_bs': 32, 'speculative_algorithm': 'EAGLE', 'speculative_draft_model_path': '/tmp/sgl-intel/draft-view-746747f37bf36968', 'speculative_draft_model_revision': 'main', 'speculative_draft_model_override_args': None, 'speculative_draft_load_format': None, 'speculative_num_steps': 3, 'speculative_eagle_topk': 1, 'speculative_num_draft_tokens': 4, 'speculative_dflash_block_size': None, 'speculative_dspark_block_size': None, 'speculative_dspark_sps_table_path': None, 'speculative_dspark_confidence_sts_path': None, 'speculative_dspark_align_verify_tokens_to_graph_tier': False, 'speculative_accept_threshold_single': 1.0, 'speculative_accept_threshold_acc': 1.0, 'speculative_use_rejection_sampling': False, 'speculative_token_map': '/kaggle/input/datasets/dfranzen/pennyroyal-v253/hot_tokens_64k.pt', 'speculative_attention_mode': 'prefill', 'speculative_draft_attention_backend': None, 'speculative_dsa_topk_backend': 'sgl-kernel', 'speculative_draft_kv_cache_dtype': 'fp8_e4m3', 'speculative_draft_window_size': None, 'speculative_moe_runner_backend': 'auto', 'speculative_moe_a2a_backend': None, 'speculative_draft_model_quantization': 'compressed-tensors', '_speculative_draft_quantization_explicitly_set': True, 'speculative_skip_dp_mlp_sync': False, 'enable_multi_layer_eagle': False, 'speculative_adaptive': False, 'speculative_adaptive_config': None, 'decoupled_spec_bind_endpoint': None, 'decoupled_spec_connect_endpoints': None, 'decoupled_spec_rank': None, 'decoupled_spec_role': 'null', 'spec_trace_dir': None, 'speculative_ngram_min_bfs_breadth': 1, 'speculative_ngram_max_bfs_breadth': 10, 'speculative_ngram_match_type': 'BFS', 'speculative_ngram_max_trie_depth': 18, 'speculative_ngram_capacity': 10000000, 'speculative_ngram_external_corpus_path': None, 'speculative_ngram_external_sam_budget': 0, 'speculative_ngram_external_corpus_max_tokens': 10000000, 'ep_size': 1, 'moe_a2a_backend': 'none', 'enable_w4a4_mxfp4_megamoe': False, 'moe_runner_backend': 'auto', 'flashinfer_mxfp4_moe_precision': 'default', 'deepep_mode': 'auto', 'fuseep_mode': 2, 'deepep_dispatcher_output_dtype': 'auto', 'ep_num_redundant_experts': 0, 'ep_dispatch_algorithm': None, 'init_expert_location': 'trivial', 'enable_eplb': False, 'eplb_algorithm': 'auto', 'eplb_rebalance_num_iterations': 1000, 'eplb_rebalance_layers_per_chunk': None, 'eplb_min_rebalancing_utilization_threshold': 1.0, 'expert_distribution_recorder_mode': None, 'expert_distribution_recorder_buffer_size': 1000, 'expert_balancedness_report_mode': 'off', 'deepep_config': None, 'moe_dense_tp_size': None, 'elastic_ep_backend': None, 'enable_elastic_expert_backup': False, 'mooncake_ib_device': None, 'enable_waterfill': False, 'ep_join_mode': None, 'ep_join_rank_offset': 0, 'elastic_ep_initial_size': None, 'max_ep_size': None, 'elastic_ep_scale_timeout': 600, 'elastic_ep_rejoin': False, 'disable_flashinfer_cutlass_moe_fp4_allgather': False, 'disable_shared_experts_fusion': False, 'enforce_shared_experts_fusion': False, 'max_mamba_cache_size': 16, 'mamba_ssm_dtype': 'bfloat16', 'mamba_max_states_per_path': -1, 'enable_mamba_cache_stochastic_rounding': False, 'mamba_cache_philox_rounds': 0, 'mamba_full_memory_ratio': 0.9, 'mamba_radix_cache_strategy': 'extra_buffer', 'uses_mamba_radix_cache': True, 'mamba_track_interval': 64, 'gdn_mtp_cache_mode': 'none', 'enable_int8_mamba_checkpoint': False, 'int8_mamba_ckpt_size': None, 'linear_attn_backend': 'triton', 'linear_attn_decode_backend': 'flashinfer', 'linear_attn_prefill_backend': 'flashinfer', 'ple_offload_embedding': True, 'linear_attn_verify_backend': None, 'enable_linear_replayssm': False, 'linear_replayssm_cache_len': 16, 'enable_linear_replayssm_spec': False, 'enable_hierarchical_cache': False, 'hicache_host_memory_mode': 'cache', 'hicache_ratio': 2.0, 'hicache_size': 0, 'hicache_write_policy': 'write_through', 'hicache_io_backend': 'kernel', 'hicache_mem_layout': 'page_first', 'hicache_storage_backend': None, 'hicache_storage_prefetch_policy': 'timeout', 'hicache_storage_backend_extra_config': None, 'enable_hisparse': False, 'hisparse_config': None, 'enable_broadcast_mm_inputs_process': False, 'enable_prefix_mm_cache': False, 'mm_enable_dp_encoder': False, 'mm_process_config': {}, 'mm_processor_worker_num': 0, 'mm_io_worker_num': 0, 'allowed_media_domains': [], 'media_url_max_file_size_mb': 64, 'mm_preprocess_cache_size_mb': None, 'trust_mm_content_hashes': False, 'limit_mm_data_per_request': None, 'enable_mm_global_cache': False, 'image_processor_backend': 'pil', 'mm_global_cache_backend': 'mooncake', 'disable_fast_image_processor': False, 'mm_feature_transport': 'cpu', 'keep_mm_feature_on_device': False, 'enable_lora': None, 'enable_lora_overlap_loading': None, 'max_lora_rank': None, 'lora_target_modules': None, 'lora_paths': None, 'max_loaded_loras': None, 'max_loras_per_batch': 8, 'lora_eviction_policy': 'lru', 'lora_backend': 'csgmv', 'max_lora_chunk_size': 16, 'experts_shared_outer_loras': None, 'lora_use_virtual_experts': False, 'lora_strict_loading': False, 'lora_drain_wait_threshold': 0.0, 'enable_two_batch_overlap': False, 'enable_single_batch_overlap': False, 'tbo_token_distribution_threshold': 0.48, 'cpu_offload_gb': 0, 'offload_group_size': -1, 'offload_num_in_group': 1, 'offload_prefetch_step': 1, 'offload_mode': 'cpu', 'enable_lmcache': False, 'lmcache_config_file': None, 'enable_flexkv': False, 'flexkv_config_file': None, 'kt_weight_path': None, 'kt_method': 'AMXINT4', 'kt_cpuinfer': None, 'kt_threadpool_count': 2, 'kt_num_gpu_experts': None, 'kt_max_deferred_experts_per_token': None, 'dllm_algorithm': None, 'dllm_algorithm_config': None, 'dllm_fdfo': True, 'disaggregation_mode': 'null', 'disaggregation_transfer_backend': 'mooncake', 'disaggregation_bootstrap_port': 8998, 'disaggregation_ib_device': None, 'disaggregation_decode_enable_radix_cache': False, 'disaggregation_decode_enable_offload_kvcache': False, 'disaggregation_decode_retraction_backup': None, 'num_reserved_decode_tokens': 512, 'disaggregation_decode_extra_slots': None, 'disaggregation_decode_polling_interval': 1, 'optimistic_prefill_attempts': 0, 'encoder_only': False, 'language_only': False, 'language_model_only': False, 'encoder_transfer_backend': 'zmq_to_scheduler', 'encoder_urls': [], 'encoder_bootstrap_port': 8997, 'encoder_register_urls': [], 'enable_adaptive_dispatch_to_encoder': False, 'enable_pdmux': False, 'pdmux_config_path': None, 'sm_group_num': 8, 'startup_weight_load_mode': 'serial', 'custom_weight_loader': [], 'weight_loader_disable_mmap': False, 'weight_loader_prefetch_checkpoints': True, 'weight_loader_prefetch_num_threads': 4, 'weight_loader_drop_cache_after_load': True, 'remote_instance_weight_loader_seed_instance_ip': None, 'remote_instance_weight_loader_seed_instance_service_port': None, 'remote_instance_weight_loader_send_weights_group_ports': None, 'remote_instance_weight_loader_backend': 'nccl', 'remote_instance_weight_loader_start_seed_via_transfer_engine': False, 'engine_info_bootstrap_port': 6789, 'modelexpress_config': None, 'download_dir': None, 'model_checksum': None, 'delete_ckpt_after_loading': False, 'decrypted_config_file': None, 'decrypted_draft_config_file': None, 'checkpoint_engine_wait_weights_before_ready': False, 'enable_prefill_delayer': False, 'prefill_delayer_max_delay_passes': 30, 'prefill_delayer_token_usage_low_watermark': None, 'prefill_delayer_forward_passes_buckets': None, 'prefill_delayer_wait_seconds_buckets': None, 'prefill_delayer_queue_min_ratio': None, 'prefill_delayer_max_delay_ms': None, 'min_free_slots_delay': None, 'enable_deterministic_inference': False, 'rl_on_policy_target': None, 'kv_canary': 'none', 'kv_canary_real_data': 'none', 'kv_canary_sweep_interval': 0, 'enable_dynamic_batch_tokenizer': False, 'dynamic_batch_tokenizer_batch_size': 32, 'dynamic_batch_tokenizer_batch_timeout': 0.002, 'enable_tokenizer_batch_encode': False, 'disable_tokenizer_batch_decode': False, 'debug_tensor_dump_output_folder': None, 'debug_tensor_dump_layers': None, 'debug_tensor_dump_input_file': None, 'enable_memory_saver': False, 'enable_weights_cpu_backup': False, 'enable_draft_weights_cpu_backup': False, 'enable_custom_logit_processor': False, 'enable_return_hidden_states': False, 'return_hidden_states_mode': None, 'enable_return_routed_experts': False, 'enable_return_indexer_topk': False, 'disable_outlines_disk_cache': False, 'enable_mis': False, 'weight_cache_mode': 'off', 'weight_cache_socket': None, 'weight_cache_timeout': 1800, 'forward_hooks': None, 'msprobe_dump_config': None}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[2026-12-08 13:16:16] Multimodal data loading enabled with 16 worker threads (auto).
[2026-12-08 13:16:16] SM120 low-M BF16 GEMM path enabled
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[2026-12-08 13:16:16] Init torch distributed begin.
[2026-12-08 13:16:16] Init torch distributed ends. elapsed=0.06 s, mem usage=0.09 GB
[2026-12-08 13:16:17] Load weight begin. avail mem=94.17 GB
[2026-12-08 13:16:17] Multimodal attention backend not set. Use triton_attn.
[2026-12-08 13:16:17] Using triton_attn as multimodal attention backend.
[2026-12-08 13:16:17] AutoRound GPTQ config does not specify lm_head_quantized, desc_act, dynamic, checkpoint_format, true_sequential, static_groups; using SGLang defaults {'lm_head_quantized': False, 'desc_act': False, 'dynamic': {}, 'checkpoint_format': '', 'true_sequential': False, 'static_groups': False}.
[2026-12-08 13:16:17] FlashInfer TRTLLM MoE deferred finalize is disabled (moe_runner_backend=auto, quant_method=GPTQMarlinMoEMethod).
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[2026-12-08 13:16:19] Multimodal data loading enabled with 16 worker threads (auto).
[2026-12-08 13:16:21] Multimodal processor concurrency enabled with 2 isolated worker threads (auto).
[2026-12-08 13:16:21] Loading chat template from argument: /kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1/chat_template.jinja
[2026-12-08 13:16:21] Detected user specified Jinja chat template with content format: openai
[2026-12-08 13:16:22] Auto-detected template features: reasoning_config=ReasoningToggleConfig(toggle_param='enable_thinking', default_enabled=True, special_case=None, effort_kwarg=None), reasoning_parser=qwen3, tool_call_parser=qwen3_coder
[2026-12-08 13:16:26] using attn output gate!

Loading safetensors checkpoint shards:   0% Completed | 0/38 [00:00<?, ?it/s][2026-12-08 13:16:31] Checkpoint prefetch: one-shard lookahead in loader order (38 shards, up to 4 range-reader threads per shard)

Loading safetensors checkpoint shards:   3% Completed | 1/38 [00:00<00:35,  1.04it/s]
Loading safetensors checkpoint shards:   5% Completed | 2/38 [00:04<01:33,  2.61s/it]
Loading safetensors checkpoint shards:   8% Completed | 3/38 [00:20<05:05,  8.72s/it]
Loading safetensors checkpoint shards:  11% Completed | 4/38 [00:36<06:26, 11.37s/it]
Loading safetensors checkpoint shards:  13% Completed | 5/38 [00:52<07:09, 13.02s/it]
Loading safetensors checkpoint shards:  16% Completed | 6/38 [01:08<07:30, 14.09s/it]
Loading safetensors checkpoint shards:  18% Completed | 7/38 [01:24<07:41, 14.87s/it]
Loading safetensors checkpoint shards:  21% Completed | 8/38 [01:41<07:40, 15.35s/it]
Loading safetensors checkpoint shards:  24% Completed | 9/38 [01:57<07:33, 15.63s/it]
Loading safetensors checkpoint shards:  26% Completed | 10/38 [02:13<07:20, 15.73s/it]
Loading safetensors checkpoint shards:  29% Completed | 11/38 [02:29<07:06, 15.79s/it]
Loading safetensors checkpoint shards:  32% Completed | 12/38 [02:45<06:50, 15.79s/it]
Loading safetensors checkpoint shards:  34% Completed | 13/38 [03:02<06:48, 16.33s/it]
Loading safetensors checkpoint shards:  37% Completed | 14/38 [03:16<06:12, 15.52s/it]
Loading safetensors checkpoint shards:  39% Completed | 15/38 [03:18<04:27, 11.62s/it]
Loading safetensors checkpoint shards:  42% Completed | 16/38 [03:32<04:31, 12.35s/it]
Loading safetensors checkpoint shards:  45% Completed | 17/38 [03:47<04:30, 12.88s/it]
Loading safetensors checkpoint shards:  47% Completed | 18/38 [04:03<04:36, 13.82s/it]
Loading safetensors checkpoint shards:  50% Completed | 19/38 [04:17<04:24, 13.90s/it]
Loading safetensors checkpoint shards:  53% Completed | 20/38 [04:31<04:15, 14.18s/it]
Loading safetensors checkpoint shards:  55% Completed | 21/38 [04:46<04:01, 14.22s/it]
Loading safetensors checkpoint shards:  58% Completed | 22/38 [05:00<03:46, 14.17s/it]
Loading safetensors checkpoint shards:  61% Completed | 23/38 [05:14<03:31, 14.13s/it]
Loading safetensors checkpoint shards:  63% Completed | 24/38 [05:28<03:19, 14.23s/it]
Loading safetensors checkpoint shards:  66% Completed | 25/38 [05:45<03:12, 14.84s/it]
Loading safetensors checkpoint shards:  68% Completed | 26/38 [05:58<02:53, 14.47s/it]
Loading safetensors checkpoint shards:  71% Completed | 27/38 [06:12<02:38, 14.38s/it]
Loading safetensors checkpoint shards:  74% Completed | 28/38 [06:27<02:23, 14.37s/it]
Loading safetensors checkpoint shards:  76% Completed | 29/38 [06:41<02:09, 14.37s/it]
Loading safetensors checkpoint shards:  79% Completed | 30/38 [06:57<01:58, 14.78s/it]
Loading safetensors checkpoint shards:  82% Completed | 31/38 [07:11<01:42, 14.68s/it]
Loading safetensors checkpoint shards:  84% Completed | 32/38 [07:27<01:29, 14.91s/it]
Loading safetensors checkpoint shards:  87% Completed | 33/38 [07:41<01:13, 14.67s/it]
Loading safetensors checkpoint shards:  89% Completed | 34/38 [07:55<00:58, 14.53s/it]
Loading safetensors checkpoint shards:  92% Completed | 35/38 [08:09<00:43, 14.50s/it]
Loading safetensors checkpoint shards:  95% Completed | 36/38 [08:24<00:28, 14.38s/it]
Loading safetensors checkpoint shards:  97% Completed | 37/38 [08:28<00:11, 11.42s/it]
Loading safetensors checkpoint shards: 100% Completed | 38/38 [08:45<00:00, 13.07s/it]
Loading safetensors checkpoint shards: 100% Completed | 38/38 [08:45<00:00, 13.83s/it]
[2026-12-08 13:25:25] Using FP8 KV cache but no scaling factors provided. Defaulting to scaling factors of 1.0. This may lead to less accurate results!
[2026-12-08 13:25:25] Load weight end. elapsed=548.44 s, type=Qwen4ExpForConditionalGeneration, quant=auto-round, bits=4, avail mem=24.32 GB, mem usage=69.85 GB.
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[2026-12-08 13:25:27] Init torch distributed begin.
[2026-12-08 13:25:27] Init torch distributed ends. elapsed=0.00 s, mem usage=0.00 GB
[2026-12-08 13:25:27] Load weight begin. avail mem=24.32 GB
[2026-12-08 13:25:27] Acceleration for non-quantized schemes is not supported by Compressed Tensors. Falling back to UnquantizedLinearMethod
[2026-12-08 13:25:27] Using CompressedTensorsWNA16MarlinMoEMethod

Loading safetensors checkpoint shards:   0% Completed | 0/2 [00:00<?, ?it/s][2026-12-08 13:25:27] Checkpoint prefetch: one-shard lookahead in loader order (2 shards, up to 4 range-reader threads per shard)

Loading safetensors checkpoint shards:  50% Completed | 1/2 [00:00<00:00,  8.33it/s]
Loading safetensors checkpoint shards: 100% Completed | 2/2 [00:03<00:00,  2.01s/it]
Loading safetensors checkpoint shards: 100% Completed | 2/2 [00:03<00:00,  1.73s/it]
[2026-12-08 13:25:31] Using FP8 KV cache but no scaling factors provided. Defaulting to scaling factors of 1.0. This may lead to less accurate results!
[2026-12-08 13:25:31] Load weight end. elapsed=3.56 s, type=Qwen4ExpForCausalLMMTP, quant=compressed-tensors, avail mem=20.53 GB, mem usage=3.79 GB.
[2026-12-08 13:25:31] Reserving 0.10 GB of the KV budget for post-sizing multimodal allocations (feature-transport pools + embedding cache).
[2026-12-08 13:25:31] Mamba Cache is allocated (gdn_mtp_cache_mode=none). max_mamba_cache_size: 16, conv_state size: 0.04GB, ssm_state size: 0.90GB intermediate_ssm_state_cache size: 0.00GB intermediate_conv_window_cache size: 0.01GB 
[2026-12-08 13:25:33] KV Cache is allocated. dtype: torch.float8_e4m3fn, #tokens: 1051072, K size: 6.01 GB, V size: 6.01 GB
[2026-12-08 13:25:33] Memory pool end. avail mem=6.80 GB
[2026-12-08 13:25:33] KV Cache is allocated. dtype: torch.float8_e4m3fn, #tokens: 1051072, K size: 0.50 GB, V size: 0.50 GB
[2026-12-08 13:25:33] Memory pool end. avail mem=5.75 GB
[2026-12-08 13:25:33] Linear attention kernel backend: decode=flashinfer, prefill=flashinfer, verify=flashinfer
[2026-12-08 13:25:33] Using hybrid linear attention backend for hybrid GDN models.
[2026-12-08 13:25:33] FlashInfer GDN kernels loaded successfully
[2026-12-08 13:25:33] Using FlashInfer GDN kernels
[2026-12-08 13:25:33] GDN kernel dispatcher: decode=FlashInferGDNKernel, extend=FlashInferGDNKernel, verify=FlashInferGDNKernel (none-mode WY output-only) packed_decode=False
[2026-12-08 13:25:33] Using QSA for sparse full-attention layers.
[2026-12-08 13:25:33] Linear attention kernel backend: decode=flashinfer, prefill=flashinfer, verify=flashinfer
[2026-12-08 13:25:33] Using hybrid linear attention backend for hybrid GDN models.
[2026-12-08 13:25:33] Using FlashInfer GDN kernels
[2026-12-08 13:25:33] GDN kernel dispatcher: decode=FlashInferGDNKernel, extend=FlashInferGDNKernel, verify=FlashInferGDNKernel (none-mode WY output-only) packed_decode=False
[2026-12-08 13:25:33] Using QSA for sparse full-attention layers.
[2026-12-08 13:25:33] QSA MTP index sharing enabled: draft decode steps reuse the draft-extend selection for layers [0]
[2026-12-08 13:25:33] Disable prefill CUDA graph because cuda_graph_config resolved prefill.backend='disabled' (e.g. via --cuda-graph-backend-prefill=disabled or auto-disable rules).
[2026-12-08 13:25:33] Capture target verify CUDA graph begin. backend=full, num_tokens_per_req=4, bs=[1, 2], avail mem=7.34 GB

  0%|          | 0/2 [00:00<?, ?it/s]
Capturing batches (bs=2 avail_mem=7.34 GB):   0%|          | 0/2 [00:00<?, ?it/s]
                                                                                 

Capturing batches (bs=2 avail_mem=7.34 GB):   0%|          | 0/2 [02:03<?, ?it/s][13:27:38] : Warning: Data race detected: `Logits(bx, position)`is written by multiple threads in loop (token,), Example:
  batch = 1
  bx = 0
  by = 0
  context_len = 1
  group = 0
  max_pages = 1
  position = 0
  token = 1
  token_OTHER_ = 0
  tx = 0
If you believe this is a false positive, pass `PassKey.TL_DISABLE_DATA_RACE_CHECK` to pass key to disable this check.

                                                                                 

Capturing batches (bs=2 avail_mem=7.34 GB):   0%|          | 0/2 [02:07<?, ?it/s]2026-12-08 13:27:38  [TileLang:tilelang.jit.kernel:INFO] (kernel.py:129): TileLang begins to compile kernel `kernel` with `out_idx=None`
2026-12-08 13:27:41  [TileLang:tilelang.jit.kernel:INFO] (kernel.py:137): TileLang completes to compile kernel `kernel`

Capturing batches (bs=2 avail_mem=7.34 GB):  50%|█████     | 1/2 [02:19<02:19, 139.74s/it]
Capturing batches (bs=1 avail_mem=7.10 GB):  50%|█████     | 1/2 [02:19<02:19, 139.74s/it]
Capturing batches (bs=1 avail_mem=7.10 GB): 100%|██████████| 2/2 [02:20<00:00, 57.94s/it] 
Capturing batches (bs=1 avail_mem=7.10 GB): 100%|██████████| 2/2 [02:20<00:00, 70.21s/it]
[2026-12-08 13:27:55] Capture target verify CUDA graph end. elapsed=141.27 s, mem usage=0.24 GB, avail mem=7.10 GB.
[2026-12-08 13:27:57] [gdn_recovery] captured 2 recovery cuda graphs (buckets=[1, 2], boundary=True)
[2026-12-08 13:27:57] Disable prefill CUDA graph because cuda_graph_config resolved prefill.backend='disabled' (e.g. via --cuda-graph-backend-prefill=disabled or auto-disable rules).
[2026-12-08 13:27:57] Capture draft decode CUDA graph begin. backend=full, num_tokens_per_req=1, bs=[1, 2], avail mem=7.09 GB

  0%|          | 0/2 [00:00<?, ?it/s]
Capturing batches (bs=2 avail_mem=7.09 GB):   0%|          | 0/2 [00:00<?, ?it/s]
Capturing batches (bs=2 avail_mem=7.09 GB):  50%|█████     | 1/2 [00:03<00:03,  3.10s/it]
Capturing batches (bs=1 avail_mem=6.79 GB):  50%|█████     | 1/2 [00:03<00:03,  3.10s/it]
Capturing batches (bs=1 avail_mem=6.79 GB): 100%|██████████| 2/2 [00:07<00:00,  4.08s/it]
Capturing batches (bs=1 avail_mem=6.79 GB): 100%|██████████| 2/2 [00:07<00:00,  3.93s/it]
[2026-12-08 13:28:06] Capture draft decode CUDA graph end. elapsed=8.80 s, mem usage=0.30 GB, avail mem=6.79 GB.
[2026-12-08 13:28:06] Capture draft extend CUDA graph begin. backend=full, num_tokens_per_req=4, bs=[1, 2], avail mem=6.79 GB

  0%|          | 0/2 [00:00<?, ?it/s]
Capturing batches (bs=2 avail_mem=6.79 GB):   0%|          | 0/2 [00:00<?, ?it/s]
Capturing batches (bs=1 avail_mem=6.61 GB):   0%|          | 0/2 [00:00<?, ?it/s]
Capturing batches (bs=1 avail_mem=6.61 GB): 100%|██████████| 2/2 [00:00<00:00, 94.62it/s]
[2026-12-08 13:28:07] Capture draft extend CUDA graph end. elapsed=1.00 s, mem usage=0.18 GB, avail mem=6.61 GB.
[2026-12-08 13:28:07] max_total_num_tokens=1051072, chunked_prefill_size=8192, max_prefill_tokens=16384, max_running_requests=2, context_len=65536, available_gpu_mem=6.61 GB
[2026-12-08 13:28:07] Mamba sparse-prefill v2: one cold-start branch plus final checkpoint
[2026-12-08 13:28:07] Mamba LRU: refresh checkpoint before final device unlock
[2026-12-08 13:28:07] Init Unified Radix Cache. Components: (<ComponentType.FULL: 0>, <ComponentType.MAMBA: 2>). Tree Core: UnifiedTreeCore
[2026-12-08 13:28:07] Tree cache initialized: source=default impl=UnifiedRadixCache hybrid_swa=False hybrid_ssm=True hicache_attached=False streaming_wrapped=False
[2026-12-08 13:28:07] Engine startup timings (s): load_weight=552.01, kv_cache_allocation=2.13, scheduler_e2e=714.36, cuda_graph={prefill=0.00, decode=0.00, target_verify=141.27, draft_prefill=0.00, draft_decode=8.80, draft_extend=1.00}, tokenizer_e2e=719.50
[2026-12-08 13:28:07] INFO:     Started server process [746]
[2026-12-08 13:28:07] INFO:     Waiting for application startup.
[2026-12-08 13:28:07] Using default chat sampling params from model generation config: {'temperature': 1.0, 'top_k': 20, 'top_p': 0.95}
[2026-12-08 13:28:07] Running warmup structured_output
/tmp/sgl-intel/venv/lib/python3.12/site-packages/triton/language/core.py:2284: UserWarning: tl.make_block_ptr is deprecated. Use TensorDescriptor or tl.make_tensor_descriptor instead.
  warn("tl.make_block_ptr is deprecated. Use TensorDescriptor or tl.make_tensor_descriptor instead.")
[2026-12-08 13:28:15] Prefill batch, #new-seq: 1, #new-token: 64, #cached-token: 0, full token usage: 0.00, mamba usage: 0.19, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 7.29
[2026-12-08 13:28:16] ReqTimeStats(rid=4bcb8efd77424a6b8dd0634107317bd0, input_len=10, cached_input_len=0, output_len=34, attempts=0, type=unified): queue_duration=1.30ms, initial_prefill_elapsed=8152.84ms, post_prefill_elapsed=164.42ms, forward_duration=8317.26ms, entry_time=1796736487.762
[2026-12-08 13:28:16] Structured-output warmup completed for the built-in JSON schema.
[2026-12-08 13:28:16] Warmup ended
[2026-12-08 13:28:16] INFO:     Application startup complete.
[2026-12-08 13:28:16] INFO:     Uvicorn running on http://127.0.0.1:8001 (Press CTRL+C to quit)
[2026-12-08 13:28:16] INFO:     127.0.0.1:46702 - "GET /health HTTP/1.1" 503 Service Unavailable
[2026-12-08 13:28:17] INFO:     127.0.0.1:46706 - "GET /model_info HTTP/1.1" 200 OK
[2026-12-08 13:28:19] Triton kernel '_fwd_kernel' took 1.04 s to compile after serving started. Serving-time compilation can stall the engine; pre-compile it during engine init.
/tmp/sgl-intel/venv/lib/python3.12/site-packages/flashinfer/api_logging.py:2333: RuntimeWarning: CP delta rule heuristic matched but CP dispatch is unavailable: CP delta rule does not support state checkpointing yet; falling back to non-CP delta rule.
  return _inner(*args, **kwargs)
[2026-12-08 13:28:20] INFO:     127.0.0.1:46734 - "GET /health HTTP/1.1" 503 Service Unavailable
[2026-12-08 13:28:23] Prefill batch, #new-seq: 1, #new-token: 128, #cached-token: 0, full token usage: 0.00, mamba usage: 0.25, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 17.49
[2026-12-08 13:28:23] ReqTimeStats(rid=cc68c524a2e140e5a5e21b8bc6283716, input_len=122, cached_input_len=0, output_len=8, attempts=0, type=unified): queue_duration=0.47ms, initial_prefill_elapsed=6041.05ms, post_prefill_elapsed=46.88ms, forward_duration=6087.93ms, entry_time=1796736497.192
[2026-12-08 13:28:23] INFO:     127.0.0.1:46722 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-08 13:28:23] Freezing GC in Tokenizer Manager process. gen0: 486->0, gen1: 2744->0, gen2: 988353->0
[2026-12-08 13:28:23] INFO:     127.0.0.1:46738 - "POST /freeze_gc HTTP/1.1" 200 OK
[2026-12-08 13:28:23] The server is fired up and ready to roll!
[2026-12-08 13:28:23] Freezing GC in Scheduler process. gen0: 1049->0, gen1: 5255->0, gen2: 1211643->0
[2026-12-08 13:28:23] Freezing GC in Detokenizer Manager process. gen0: 451->0, gen1: 1121->0, gen2: 805752->0
[2026-12-08 13:28:24] ReqTimeStats(rid=HEALTH_CHECK_f47aec91156941dc9c6e68af91b0fa8d, input_len=1, cached_input_len=0, output_len=1, attempts=0, type=unified): queue_duration=0.44ms, initial_prefill_elapsed=247.44ms, post_prefill_elapsed=0.22ms, forward_duration=247.65ms, entry_time=1796736504.287
[2026-12-08 13:28:24] Prefill batch, #new-seq: 1, #new-token: 64, #cached-token: 0, full token usage: 0.00, mamba usage: 0.00, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 49.18
[2026-12-08 13:28:25] INFO:     127.0.0.1:46754 - "GET /health HTTP/1.1" 200 OK
/tmp/sgl-intel/venv/lib/python3.12/site-packages/flashinfer/api_logging.py:2333: RuntimeWarning: CP delta rule heuristic matched but CP dispatch is unavailable: CP delta rule does not support state checkpointing yet; falling back to non-CP delta rule.
  return _inner(*args, **kwargs)
[2026-12-08 13:28:26] Prefill batch, #new-seq: 1, #new-token: 256, #cached-token: 0, full token usage: 0.00, mamba usage: 0.25, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 164.07
[2026-12-08 13:28:26] ReqTimeStats(rid=235ef0e94a7d4bffafce955f41c47113, input_len=247, cached_input_len=0, output_len=5, attempts=0, type=unified): queue_duration=0.48ms, initial_prefill_elapsed=721.41ms, post_prefill_elapsed=16.06ms, forward_duration=737.47ms, entry_time=1796736505.373
[2026-12-08 13:28:26] INFO:     127.0.0.1:46766 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-08 13:28:26] Prefill batch, #new-seq: 1, #new-token: 64, #cached-token: 192, full token usage: 0.00, mamba usage: 0.25, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 74.32
[2026-12-08 13:28:26] ReqTimeStats(rid=8bc9860eeb8545399cef700ddfa4098e, input_len=247, cached_input_len=192, output_len=5, attempts=0, type=unified): queue_duration=0.44ms, initial_prefill_elapsed=826.65ms, post_prefill_elapsed=15.71ms, forward_duration=842.37ms, entry_time=1796736506.130
[2026-12-08 13:28:26] INFO:     127.0.0.1:37510 - "POST /v1/chat/completions HTTP/1.1" 200 OK

```


## [Output] submission.parquet  (853 bytes)

_(binary or large file, not inlined)_


## [Output] __pycache__/agent.cpython-313.pyc  (162 bytes)

```
�

    �k   �                   �   � S SK Jr  g)�    )�AgentN)�__main__r   � �    �/kaggle/working/agent.py�<module>r      s   �� r   
```


## [Output] o1/o1_actions.py  (13493 bytes)

```
"""The generic action library for the two-tier agent, and the input state that plays it.

Nothing here knows a game. An option is one line of a small fixed grammar:

    wait                       let go of every key and button
    hold K | hold K1+K2        keep these keys down (the mouse stays as it is)
    tap K                      press K once (keys already held stay held)
    aim T                      move the pointer to T, no button (the keys stay as they are)
    fire T                     pointer at T with the left button held (the keys stay as they are)
    click T                    one left click at T
    toward C | away C          move toward / away from the nearest thing of colour C, with the direction
                               keys the controls name (code finds the colour and the player in the frame)

    T is a region (top-left, top, top-right, left, center, right, bottom-left, bottom, bottom-right),
    a position "X%,Y%" (across, down), or a salient target found in the frame by code:
    salient-near (the rare-colour blob nearest the screen centre) or salient-big (the largest one).
    C is a colour name from o1_perception.COLOURS.

Keys and mouse are two channels: a key option does not release the mouse and a mouse option does
not release the keys. That lets a picker that returns one option per step fly and fire at once.
The 255 options of the host's Drex Max starter are also built here, with the starter's own
labels and the starter's own actions, for the full-action-set arms.
"""
import re
from dataclasses import dataclass, field

from gga.protocol import Action, normalize_key, valid_key
from o1_perception import COLOURS, PLAYER_HOLE, direction_keys

MAX_OPTIONS = 16
REGIONS = {
    "top-left": (1 / 6, 1 / 6), "top": (1 / 2, 1 / 6), "top-right": (5 / 6, 1 / 6),
    "left": (1 / 6, 1 / 2), "center": (1 / 2, 1 / 2), "right": (5 / 6, 1 / 2),
    "bottom-left": (1 / 6, 5 / 6), "bottom": (1 / 2, 5 / 6), "bottom-right": (5 / 6, 5 / 6),
}
SALIENT = ("salient-near", "salient-big")
MOUSE_KINDS = ("aim", "fire", "click")

@dataclass(frozen=True)
class Option:
    label: str
    kind: str
    keys: tuple = ()
    target: object = None
    note: str = ""


@dataclass
class Plan:
    goal: str
    options: list
    source: str
    latency_s: float = 0.0
    raw: str = ""
    rejected: list = field(default_factory=list)
    screen: str = ""
    phase: str = ""
    player: str = ""
    targets: dict = field(default_factory=dict)


def parse_option(line):
    """One grammar line -> Option, or None when the line is not in the library."""
    text = line.strip().strip("-*•`'\" \t")
    text = re.sub(r"^\d+[.)]\s*", "", text)
    note = ""
    if "|" in text:
        text, note = (part.strip() for part in text.split("|", 1))
    words = text.split(None, 1)
    if not words:
        return None
    kind = words[0].lower().rstrip(":")
    kind = {"press": "tap", "move": "toward", "avoid": "away", "shoot": "fire"}.get(kind, kind)
    rest = words[1].strip() if len(words) > 1 else ""
    if kind == "wait" and not rest:
        return Option("wait", "wait", note=note[:80])
    if kind in ("hold", "tap"):
        keys = [normalize_key(k) for k in re.split(r"\s*\+\s*|\s+and\s+|\s*,\s*", rest) if k.strip()]
        if not keys or len(keys) > (1 if kind == "tap" else 3) or not all(valid_key(k) for k in keys):
            return None
        if len(set(keys)) != len(keys):
            return None
        return Option(f"{kind} {'+'.join(keys)}", kind, keys=tuple(keys), note=note[:80])
    if kind in ("toward", "away"):
        colour = rest.lower().replace("the ", "").strip()
        colour = {"gray": "white", "grey": "white", "violet": "purple", "magenta": "pink"}.get(colour, colour)
        return Option(f"{kind} {colour}", kind, target=colour, note=note[:80]) if colour in COLOURS else None
    if kind in MOUSE_KINDS:
        target = rest.lower().replace(" ", "")
        if target in ("centre", "middle"):
            target = "center"
        if target in REGIONS or target in SALIENT:
            return Option(f"{kind} {target}", kind, target=REGIONS.get(target, target), note=note[:80])
        match = re.fullmatch(r"(\d{1,3})%?,(\d{1,3})%?", target)
        if match:
            x, y = (min(max(int(v), 2), 98) for v in match.groups())
            return Option(f"{kind} {x}%,{y}%", kind, target=(x / 100, y / 100), note=note[:80])
    return None


def parse_options(lines):
    """Grammar lines -> at most MAX_OPTIONS distinct options, in the order given."""
    seen, out = set(), []
    for line in lines:
        option = parse_option(line)
        if option and option.label not in seen:
            seen.add(option.label)
            out.append(option)
        if len(out) == MAX_OPTIONS:
            break
    return out




_KEY_WORDS = {
    "space": ["Space"], "spacebar": ["Space"], "enter": ["Enter"], "return": ["Enter"],
    "shift": ["Shift"], "escape": ["Escape"], "tab": ["Tab"], "ctrl": ["Control"], "control": ["Control"],
}
_DIRECTION_SETS = {"arrow": ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"], "wasd": ["a", "d", "w", "s"]}


def default_options(controls):
    """The fallback option list, from the controls text alone (no model, no screenshot)."""
    text = controls or ""
    low = text.lower()
    start, moves, mouse = [], [], []
    for word, keys in _KEY_WORDS.items():
        if re.search(rf"\b{word}\b", low):
            start += [f"tap {k}" for k in keys]
    if "any key" in low and "tap Space" not in start:
        start.append("tap Space")

    for letter in re.findall(r"(?<![A-Za-z'])([A-Z])(?![A-Za-z'])", text):
        if letter not in "AI" or re.search(rf"\b(press|key)\s+{letter}\b", text):
            start.append(f"tap {letter.lower()}")
    direction_sets = [keys for word, keys in _DIRECTION_SETS.items() if word in low]
    if "arrow" in low and "wasd" in low:
        direction_sets = direction_sets[:1]
    for keys in direction_sets:
        moves += [f"hold {k}" for k in keys]
    has_mouse = bool(re.search(r"\b(click|mouse|pointer|hover|drag|cursor)", low))
    if has_mouse:
        mouse += ["click salient-big", "click center"]
        if re.search(r"\b(aim|fire|shoot|hold the left)", low):
            mouse += ["fire salient-near", "fire left", "fire right", "fire top", "fire bottom"]
        else:
            mouse += ["click salient-near", "click left", "click right", "click top", "click bottom"]
    lines = start[:4] + moves + mouse + start[4:] + ["wait"]
    if len(parse_options(lines)) < 3:
        lines = ["tap Space", "tap Enter", "click center", "hold ArrowLeft", "hold ArrowRight",
                 "hold ArrowUp", "hold ArrowDown", "wait"]
    options = parse_options(lines)
    if options[-1].kind != "wait":
        options[-1] = Option("wait", "wait")
    return options


def movement_keys(controls):
    """(left, right, up, down) as the controls name them: WASD only when arrow keys are not offered."""
    low = (controls or "").lower()
    if "wasd" in low and "arrow" not in low:
        return ("a", "d", "w", "s")
    return ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown")





START_CLICK_GRID = [(x, y) for x in (50, 30, 70) for y in range(20, 93, 6)]


def start_candidates(controls):
    """Inputs that may start or restart a game, from the controls text alone, most likely first.

    Keys the text ties to starting come first. Clicks follow when the text says to click: a sweep
    down the middle of the screen, from the top (a start button's place is not in the text; the
    orchestrator's reading of the screen replaces this guess when it arrives).
    """
    text = controls or ""
    lines = []
    for sentence in re.split(r"(?<=[.;])\s+", text):
        low = sentence.lower()
        if not re.search(r"\b(start|begin|play|restart|again|continue)", low):
            continue
        for word, keys in _KEY_WORDS.items():
            if re.search(rf"\b{word}\b", low):
                lines += [f"tap {k}" for k in keys]
        if "any key" in low:
            lines.append("tap Space")
        for letter in re.findall(r"(?<![A-Za-z'])([A-Z])(?![A-Za-z'])", sentence):
            lines.append(f"tap {letter.lower()}")
        if "click" in low:
            lines += [f"click {x}%,{y}%" for x, y in START_CLICK_GRID]
    if not lines:
        lines = ["tap Space", "tap Enter"] + [f"click {x}%,{y}%" for x, y in START_CLICK_GRID[:13]]
    seen, out = set(), []
    for line in lines:
        option = parse_option(line)
        if option and option.label not in seen:
            seen.add(option.label)
            out.append(option)
    return out




STARTER_KEYS = [['Space'], ['Enter'], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp'], ['ArrowDown'], ['w'], ['a'], ['s'],
                ['d'], ['Shift'], ['Control'], ['Escape'], ['Tab'], ['Backspace'],
                *[[k] for k in 'bcefghijklmnopqrtuvxyz0123456789'],
                *[[v, h] for v in ['ArrowUp', 'ArrowDown'] for h in ['ArrowLeft', 'ArrowRight']],
                *[[v, h] for v in 'ws' for h in 'ad'], *[[k, 'Space'] for k in ['ArrowLeft', 'ArrowRight', 'a', 'd']]]
STARTER_GRID = 15, 13


def starter_options():
    cells = [((c + 0.5) / STARTER_GRID[0], (r + 0.5) / STARTER_GRID[1])
             for r in range(STARTER_GRID[1]) for c in range(STARTER_GRID[0])]
    options = [Option("wait", "wait")]
    options += [Option("hold " + " and ".join(keys), "starter_hold", keys=tuple(keys)) for keys in STARTER_KEYS]
    options += [Option(f"click {x:.0%} {y:.0%}", "starter_click", target=(x, y)) for x, y in cells]
    assert len(options) == 255
    return options




class InputState:
    """What the agent holds: keys, mouse buttons and the pointer. One option changes one channel."""

    def __init__(self):
        self.keys, self.buttons, self.pointer = [], [], None

    def _step(self, width, height, duration_ms, keys=None, buttons=None):
        step = {"keys": list(self.keys if keys is None else keys),
                "buttons": list(self.buttons if buttons is None else buttons), "duration_ms": duration_ms}
        if self.pointer is not None:
            step["x"] = round(self.pointer[0] * (width - 1))
            step["y"] = round(self.pointer[1] * (height - 1))
        return step

    def play(self, option, width, height, scene, world):
        """The harness Action for this option.

        scene is the current frame's o1_perception.Scene. world is what the agent knows of the game:
        {"keys4": (left, right, up, down), "player": colour or None, "player_at": (x, y) or None}.
        """
        kind = option.kind
        if kind == "wait":
            self.keys, self.buttons = [], []
            return Action("wait", {"duration_ms": 1, "release_inputs": True})
        if kind == "starter_hold":
            self.keys, self.buttons = list(option.keys), []
            return Action("sequence", {"steps": [{"keys": [], "duration_ms": 50},
                                                 {"keys": list(option.keys), "duration_ms": 0}]})
        if kind == "starter_click":
            x, y = option.target
            return Action("click", {"x": round(x * (width - 1)), "y": round(y * (height - 1))})
        if kind == "hold":
            self.keys = list(option.keys)
            return Action("sequence", {"steps": [self._step(width, height, 0)]})
        if kind in ("toward", "away"):
            found = scene.nearest(option.target, world["player_at"] or (0.5, 0.5),
                                  PLAYER_HOLE if option.target == world["player"] else 0.0)
            if found is not None:
                sign = 1 if kind == "toward" else -1
                dx, dy = sign * found[1] * width, sign * found[2] * height
                scale = max(width, height)
                if kind == "away":
                    scale = ((dx * dx + dy * dy) ** 0.5) or 1.0
                    dx = dx or (scale if dy == 0 else 0.0)
                self.keys = direction_keys(dx / scale, dy / scale, world["keys4"])
            return Action("sequence", {"steps": [self._step(width, height, 0)]})
        if kind == "tap":
            key = option.keys[0]
            others = [k for k in self.keys if k != key]
            steps = [self._step(width, height, 100, keys=others + [key])]
            if key in self.keys:
                steps.insert(0, self._step(width, height, 50, keys=others))
            self.keys = others
            return Action("sequence", {"steps": steps + [self._step(width, height, 0)]})

        target = option.target
        if isinstance(target, str):
            target = scene.salient().get(target)
        if target is not None:
            self.pointer = (min(max(target[0], 0.0), 1.0), min(max(target[1], 0.0), 1.0))
        elif self.pointer is None:
            self.pointer = (0.5, 0.5)
        if kind == "aim":
            self.buttons = []
            return Action("sequence", {"steps": [self._step(width, height, 0)]})
        if kind == "fire":
            self.buttons = ["left"]
            return Action("sequence", {"steps": [self._step(width, height, 0)]})
        if kind == "click":
            self.buttons = []
            return Action("sequence", {"steps": [self._step(width, height, 50),
                                                 self._step(width, height, 100, buttons=["left"]),
                                                 self._step(width, height, 0)]})
        raise ValueError(f"unknown option kind {kind!r}")

```


## [Output] o1/o1_agent.py  (12318 bytes)

```
"""The two-tier agent (O1): a slow orchestrator reads the screen and writes the option list, a fast
picker picks every step, and a start step in code gets the game off its menu.

    TwoTierAgent(orchestrator, picker)                      the orchestrator's list, refreshed in a background thread
    TwoTierAgent(None, picker, options=default_options)     a fixed list built from the controls text, no orchestrator
    TwoTierAgent(None, picker, options=starter_options(), start=False)
                                                            the host starter's 255 options, nothing else

step() never waits for the orchestrator. Until its first answer the list is default_options(controls);
when it fails or is slow, the last list stays. There is no sleep: a reply goes out as soon as it is ready.

The start step. The first frame of a game is taken as its opening screen (title, rules, PLAY). While the
current frame still shows that screen's layout (Scene.ink_match), the agent plays start candidates, one
every START_EVERY steps: the input that left this screen last time, the orchestrator's first option for a
menu or game-over screen, then start_candidates(controls). The picker takes over on the first frame that
no longer matches. A game that dies back to the same screen is caught on the first frame, with no model call.
A screen the orchestrator labels menu or gameover is remembered as a menu screen too, on trial: if the
start candidates do not get the game off it within START_PATIENCE_S, it was not a menu (or not one we
can leave) and it is forgotten. The opening screen is never forgotten.
"""
import json
import os
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

from gga.protocol import Action
from o1_actions import (MAX_OPTIONS, InputState, Plan, default_options, movement_keys, parse_option,
                        start_candidates)
from o1_perception import MIN_INK, Scene


REFRESH_S = 25.0
MIN_GAP_S = 4.0
CHANGE_DISTANCE = 0.30
STATIC_DISTANCE = 0.004
STALL_STEPS = 15
MENU_MATCH = 0.6
OPENING_WINDOW_S = 3.0
START_EVERY = 2
START_PATIENCE_S = 10.0
MENU_STATIC_STEPS = 3
MAX_LEARNED_MENUS = 2
NOTES_CHARS = 600


class TwoTierAgent:
    def __init__(self, orchestrator, picker, options=None, start=True):
        self.orchestrator, self.picker, self.start = orchestrator, picker, start
        self.fixed_options = options
        self.pool = ThreadPoolExecutor(1, thread_name_prefix="orchestrator") if orchestrator else None
        self.trace_path = os.environ.get("O1_TRACE")
        self.last_elapsed = float("inf")
        self.step_s = 0.0
        self.game = 0
        self._new_game(None)


    def _new_game(self, info):
        self.game += 1
        self.inputs = InputState()
        self.previous = "none"
        self.steps = 0
        self.static_steps = 0
        self.last_scene = None
        self.pending = None
        self.asked_at = None
        self.retry = False
        self.asked_on_menu = None
        self.plan_scene = None
        self.plan = None
        self.menus = []
        self.learned = 0
        self.menu_now = None
        self.opening = None
        self.on_menu = False
        self.menu_since = 0.0
        self.start_index = 0
        self.start_option = None
        self.worked = None
        self.last_candidate = None
        self.notes = ""
        self.targets = {}
        self.world = {"keys4": movement_keys(info["controls"] if info else ""), "player": None, "player_at": None}
        self.candidates = start_candidates(info["controls"]) if info else []
        if info is not None:
            if callable(self.fixed_options):
                options = self.fixed_options(info["controls"])
            else:
                options = self.fixed_options or default_options(info["controls"])
            self.plan = Plan(None, options, "fixed" if self.fixed_options else "default")
            self._trace({"event": "plan", "t": 0.0, "source": self.plan.source,
                         "options": [o.label for o in options]})
        self.picker.new_game()

    def _trace(self, record):
        if self.trace_path:
            with open(self.trace_path, "a") as file:
                file.write(json.dumps({"game": self.game, **record}) + "\n")


    def _take(self, plan, asked_scene, asked_static, t, asked_at):
        """A new plan: the list, the goal, and what the orchestrator read off the screen."""
        if plan.screen and plan.screen not in self.notes:
            self.notes = (self.notes + " / " + plan.screen).strip(" /")[:NOTES_CHARS]
        if plan.player:
            self.world["player"] = plan.player
        self.targets.update(plan.targets)
        if plan.phase in ("menu", "gameover"):
            self.start_option = plan.options[0]
            known = any(asked_scene.ink_match(menu) >= MENU_MATCH for menu in self.menus)


            if not known and asked_static and self.learned < MAX_LEARNED_MENUS \
                    and len(asked_scene.ink()) >= MIN_INK * len(asked_scene.buckets):
                self.menus.append(asked_scene)
                self.learned += 1
                self._trace({"event": "menu_learned", "t": t})
        labels = {option.label for option in plan.options}
        extra = []
        for colour, role in self.targets.items():
            option = parse_option(f"{'away' if role == 'avoid' else 'toward'} {colour} | {role}")
            if option.label not in labels:
                extra.append(option)
        plan.options = (plan.options[:1] + extra + plan.options[1:])[:MAX_OPTIONS]
        self.plan, self.plan_scene = plan, asked_scene
        self._trace({"event": "plan", "t": t, "asked_t": round(asked_at, 2), "source": plan.source,
                     "latency_s": round(plan.latency_s, 2), "phase": plan.phase, "goal": plan.goal,
                     "screen": plan.screen, "player": plan.player, "targets": plan.targets,
                     "options": [o.label for o in plan.options], "rejected": plan.rejected})

    def _orchestrate(self, obs, scene):
        t = round(obs.elapsed_s, 2)
        if self.pending is not None:
            future, game, asked_at, asked_scene, asked_static = self.pending
            if not future.done():
                return
            self.pending = None
            if game == self.game:
                try:
                    self._take(future.result(), asked_scene, asked_static, t, asked_at)
                except Exception as exc:
                    self.plan_scene = asked_scene
                    self.asked_at, self.retry = obs.elapsed_s, True
                    self._trace({"event": "plan_failed", "t": t, "asked_t": round(asked_at, 2),
                                 "error": f"{type(exc).__name__}: {exc}"[:400]})
        since = float("inf") if self.asked_at is None else obs.elapsed_s - self.asked_at
        why = None
        if since >= REFRESH_S:
            why = "timer"
        elif since >= MIN_GAP_S:
            if self.retry:
                why = "retry after a failure"
            elif self.asked_on_menu is not None and self.on_menu != self.asked_on_menu:
                why = "menu appeared" if self.on_menu else "menu left"
            elif self.plan_scene is not None and scene.distance(self.plan_scene) > CHANGE_DISTANCE:
                why = "screen changed"
            elif self.static_steps >= STALL_STEPS:
                why = "screen stalled"
        if why:
            self.retry = False
            self.asked_at, self.asked_on_menu = obs.elapsed_s, self.on_menu
            future = self.pool.submit(self.orchestrator.propose, obs.info["description"], obs.info["controls"],
                                      obs.image, self.plan.goal, self.notes)
            self.pending = (future, self.game, obs.elapsed_s, scene, self.static_steps >= MENU_STATIC_STEPS)
            self._trace({"event": "ask", "t": t, "why": why})


    def _menu_state(self, obs, scene):
        if not self.menus and obs.elapsed_s <= OPENING_WINDOW_S and len(scene.ink()) >= MIN_INK * len(scene.buckets):
            self.menus.append(scene)
            self.opening = scene
        self.menu_now = next((menu for menu in self.menus if scene.ink_match(menu) >= MENU_MATCH), None)
        if self.menu_now is not None and self.menu_now is not self.opening and self.on_menu \
                and obs.elapsed_s - self.menu_since >= START_PATIENCE_S:
            self.menus.remove(self.menu_now)
            self.menu_now = None
            self._trace({"event": "menu_forgotten", "t": round(obs.elapsed_s, 2)})
        on_menu = self.menu_now is not None
        if on_menu and not self.on_menu:
            self.menu_since, self.start_index = obs.elapsed_s, 0
            self._trace({"event": "menu", "t": round(obs.elapsed_s, 2)})
        if self.on_menu and not on_menu:
            self.worked = self.last_candidate
            self._trace({"event": "menu_left", "t": round(obs.elapsed_s, 2), "after_s": round(
                obs.elapsed_s - self.menu_since, 2), "last_candidate": self.worked.label if self.worked else None})
        self.on_menu = on_menu

    def _start_candidate(self, obs):
        """The start candidate due at this step, or None when it is not a candidate's turn."""
        waited = obs.elapsed_s - self.menu_since
        if self.steps % (START_EVERY if waited < START_PATIENCE_S else 5):
            return None
        seen, ordered = set(), []
        for option in [self.worked, self.start_option, *self.candidates]:
            if option is not None and option.label not in seen:
                seen.add(option.label)
                ordered.append(option)
        option = ordered[self.start_index % len(ordered)]
        self.start_index += 1
        self.last_candidate = option
        return option


    def step(self, obs, tools):
        began = time.time()
        if obs.elapsed_s < self.last_elapsed:
            self._new_game(obs.info)
        self.last_elapsed = obs.elapsed_s
        self.steps += 1
        scene = Scene(obs.image)
        if self.last_scene is not None and scene.distance(self.last_scene) < STATIC_DISTANCE:
            self.static_steps += 1
        else:
            self.static_steps = 0
        self.last_scene = scene
        self._menu_state(obs, scene)
        if self.orchestrator is not None:
            self._orchestrate(obs, scene)
        if self.world["player"]:
            self.world["player_at"] = scene.player(self.world["player"], self.world["player_at"])
        options = self.plan.options
        mode, option = "pick", None
        if self.start and self.on_menu:
            option = self._start_candidate(obs)
            mode = "start" if option else "pick"
            if option is None and obs.elapsed_s - self.menu_since < START_PATIENCE_S:
                mode = "hold"
        if mode == "pick":
            try:
                index = self.picker.pick(options, {
                    "jpeg": obs.image, "scene": scene, "description": obs.info["description"],
                    "controls": obs.info["controls"], "goal": self.plan.goal, "notes": self.notes,
                    "previous": self.previous, "static_steps": self.static_steps, "targets": self.targets,
                    "player": self.world["player"], "player_at": self.world["player_at"]})
            except Exception:
                print(traceback.format_exc(), file=sys.stderr, flush=True)
                self._trace({"event": "pick_failed", "t": round(obs.elapsed_s, 2),
                             "error": traceback.format_exc()[-400:]})
                index = 0
            option = options[index]
        if option is None:
            action, label = Action("skip"), "skip"
        else:
            action = self.inputs.play(option, obs.info["width"], obs.info["height"], scene, self.world)
            label = self.previous = option.label
        last = obs.last_action or {}
        self._trace({"event": "step", "t": round(obs.elapsed_s, 2), "mode": mode, "pick": label, "n": len(options),
                     "menu": self.on_menu, "ms": round(1000 * (time.time() - began), 1), "last_ok": last.get("ok"),
                     "last_error": last.get("error"), "lat": last.get("wall_latency_s")})
        self.step_s = time.time() - began
        return action

```


## [Output] o1/o1_perception.py  (6989 bytes)

```
"""Generic perception from pixels, with no model: one Scene per frame.

A Scene is the frame reduced to GRID cells. From it, code answers four questions:
  - did the screen change (colour_signature / signature_distance: scrolling keeps it, a new screen changes it);
  - is this a known menu screen (ink_match: do the menu's non-background cells still show);
  - where are the things that stand out (salient: rare-colour blobs);
  - where is a named colour, and which way is it from the player (colour cells, direction_keys).
It knows no game and no object, only colours and positions.
"""
import colorsys
import io
from collections import Counter

from PIL import Image


GRID = (96, 60)
RARE_SHARE = 0.04
CENTRE_HOLE = 0.06
INK_SHARE = 0.10
MIN_INK = 0.01
PLAYER_HOLE = 0.06
TOUCH = 0.025
AXIS_SHARE = 0.4

COLOURS = ("red", "orange", "yellow", "green", "cyan", "blue", "purple", "pink", "white", "black")

_HUES = ((0.042, "red"), (0.125, "orange"), (0.19, "yellow"), (0.46, "green"), (0.53, "cyan"), (0.70, "blue"),
         (0.80, "purple"), (0.93, "pink"), (1.01, "red"))


def colour_name(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    if v < 0.16:
        return "black"
    if s < 0.18:
        return "white" if v > 0.85 else None
    if s < 0.35 or v < 0.3:
        return None
    return next(name for limit, name in _HUES if h < limit)


class Scene:
    def __init__(self, jpeg):
        image = Image.open(io.BytesIO(jpeg))
        image.draft("RGB", (GRID[0] * 4, GRID[1] * 4))

        self.pixels = list(image.convert("RGB").resize(GRID, Image.NEAREST).getdata())
        self.buckets = [(r >> 5, g >> 5, b >> 5) for r, g, b in self.pixels]
        self._counts = Counter(self.buckets)
        self.background = self._counts.most_common(1)[0][0]
        self._signature = self._salient = self._colours = self._ink = None


    def signature(self):
        if self._signature is None:
            counts = Counter((r >> 1, g >> 1, b >> 1) for r, g, b in self.buckets)
            self._signature = {k: n / len(self.buckets) for k, n in counts.items()}
        return self._signature

    def distance(self, other):
        a, b = self.signature(), other.signature()
        return sum(abs(a.get(k, 0) - b.get(k, 0)) for k in set(a) | set(b)) / 2


    def ink(self):
        """The cells that make up the screen's layout: text, buttons, small objects. Large even areas
        (the background, a page margin around the canvas) are left out: they stay when the menu goes."""
        if self._ink is None:
            limit = INK_SHARE * len(self.buckets)
            self._ink = [i for i, bucket in enumerate(self.buckets) if self._counts[bucket] < limit]
        return self._ink

    def ink_match(self, menu):
        """Share of `menu`'s non-background cells that this frame still shows; 0 when the menu has no layout."""
        ink = menu.ink()
        if len(ink) < MIN_INK * len(menu.buckets):
            return 0.0
        return sum(self.buckets[i] == menu.buckets[i] for i in ink) / len(ink)


    def _blobs(self, wanted):
        cols, rows = GRID
        blobs, seen = [], set()
        for start in range(len(wanted)):
            if not wanted[start] or start in seen:
                continue
            stack, cells = [start], []
            seen.add(start)
            while stack:
                cell = stack.pop()
                cells.append(cell)
                x, y = cell % cols, cell // cols
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    neighbour = ny * cols + nx
                    if 0 <= nx < cols and 0 <= ny < rows and wanted[neighbour] and neighbour not in seen:
                        seen.add(neighbour)
                        stack.append(neighbour)
            blobs.append((len(cells), sum(c % cols + 0.5 for c in cells) / len(cells) / cols,
                          sum(c // cols + 0.5 for c in cells) / len(cells) / rows))
        return blobs

    def salient(self):
        """{'salient-near': (x, y), 'salient-big': (x, y)} as frame fractions; {} when nothing stands out."""
        if self._salient is None:
            limit = RARE_SHARE * len(self.buckets)
            blobs = self._blobs([self._counts[b] < limit for b in self.buckets])
            out = {}
            if blobs:
                out["salient-big"] = max(blobs)[1:]
                away = [(((x - 0.5) ** 2 + (y - 0.5) ** 2) ** 0.5, x, y) for _, x, y in blobs]
                away = [blob for blob in away if blob[0] >= CENTRE_HOLE]
                if away:
                    out["salient-near"] = min(away)[1:]
            self._salient = out
        return self._salient


    def colours(self):
        """{colour name: [(x, y), ...]} cell centres as frame fractions; the background colour is left out."""
        if self._colours is None:
            cols, rows = GRID
            out = {}
            for i, (pixel, bucket) in enumerate(zip(self.pixels, self.buckets)):
                if bucket == self.background:
                    continue
                name = colour_name(*pixel)
                if name:
                    out.setdefault(name, []).append(((i % cols + 0.5) / cols, (i // cols + 0.5) / rows))
            self._colours = out
        return self._colours

    def player(self, colour, previous):
        """The player's position: the cell of `colour` nearest where it was (the centre at first)."""
        anchor = previous or (0.5, 0.5)
        cells = self.colours().get(colour) if colour else None
        if not cells:
            return anchor
        near = min(cells, key=lambda c: (c[0] - anchor[0]) ** 2 + (c[1] - anchor[1]) ** 2)
        group = [c for c in cells if abs(c[0] - near[0]) < 0.04 and abs(c[1] - near[1]) < 0.06]
        return (sum(c[0] for c in group) / len(group), sum(c[1] for c in group) / len(group))

    def nearest(self, colour, origin, hole=0.0):
        """(distance, dx, dy) from `origin` to the nearest cell of `colour`, or None when it is not on screen.
        Cells closer than `hole` are left out: the player's own cells, when it has that colour."""
        cells = self.colours().get(colour)
        if cells and hole:
            cells = [c for c in cells if (c[0] - origin[0]) ** 2 + (c[1] - origin[1]) ** 2 >= hole * hole]
        if not cells:
            return None
        x, y = min(cells, key=lambda c: (c[0] - origin[0]) ** 2 + (c[1] - origin[1]) ** 2)
        dx, dy = x - origin[0], y - origin[1]
        return ((dx * dx + dy * dy) ** 0.5, dx, dy)


def direction_keys(dx, dy, keys4):
    """The direction keys for a move along (dx, dy); keys4 is (left, right, up, down)."""
    length = (dx * dx + dy * dy) ** 0.5
    if length < TOUCH:
        return []
    left, right, up, down = keys4
    out = []
    if abs(dx) >= AXIS_SHARE * length:
        out.append(right if dx > 0 else left)
    if abs(dy) >= AXIS_SHARE * length:
        out.append(down if dy > 0 else up)
    return out

```


## [Output] o1/o1_pickers.py  (6270 bytes)

```
"""Pickers: the fast tier. pick(options, context) returns the index of one option, every step.

context is a dict: jpeg (the current frame), scene (its o1_perception.Scene), description, controls,
goal (None when no orchestrator runs), notes (text the orchestrator read on the screens), previous (the
label played last step), static_steps (steps in a row the screen did not change), targets (colour ->
follow | take | avoid, from the orchestrator), player (its colour or None), player_at ((x, y) or None).

    RandomPicker   uniform over the list
    RulePicker     a code rule: play the orchestrator's first option, move down the list when the screen stalls
    ColourRulePicker  a code rule on the orchestrator's colour targets and the blob positions: no model per step
    DrexPicker     Drex Max: one forward pass gives every option a probability
"""
import io
import random
import time

from PIL import Image

from o1_perception import PLAYER_HOLE


DREX_IMAGE_SIDE = 448


STARTER_IMAGE_SIDE = 768
RULE_STALL_STEPS = 10
RULE_HOLD_STEPS = 5
AVOID_RADIUS = 0.12
TAKE_RADIUS = 0.15

STARTER_INSTRUCTIONS = (
    'You are playing the video game in the image. Choose the input that best makes progress in the game. '
    'hold X holds key X until your next choice, and choosing it again presses it again. '
    'click X% Y% clicks X% across and Y% down the screen. wait lets go of every key and button.')
LIST_INSTRUCTIONS = (
    'You are playing the video game in the image. Choose the input that best makes progress toward the goal '
    'right now. hold keeps keys down until another key option is chosen. tap presses a key once. '
    'aim moves the mouse pointer, fire holds the left mouse button with the pointer there, click clicks once. '
    'toward and away move with the direction keys relative to the nearest thing of that colour. '
    'A key option leaves the mouse as it is and a mouse option leaves the keys as they are. '
    'wait lets go of every key and button.')


class RandomPicker:
    def __init__(self, seed=0):
        self.seed = seed
        self.rng = random.Random(seed)

    def new_game(self):
        self.rng = random.Random(self.seed)

    def pick(self, options, context):
        return self.rng.randrange(len(options))


class RulePicker:
    """No model. The orchestrator orders its list (start or restart input first), so the first
    option is its best guess; when the screen has not changed for RULE_STALL_STEPS the rule tries the next."""

    def __init__(self):
        self.new_game()

    def new_game(self):
        self.index, self.held, self.labels = 0, 0, None

    def pick(self, options, context):
        labels = [option.label for option in options]
        if labels != self.labels:
            self.labels, self.index, self.held = labels, 0, 0
        self.held += 1
        if context["static_steps"] >= RULE_STALL_STEPS and self.held >= RULE_HOLD_STEPS:
            self.index, self.held = (self.index + 1) % len(options), 0
        return self.index


class ColourRulePicker:
    """The orchestrator reads what each colour means once; this rule turns that into a move every step.

    Order: move away from an "avoid" colour that is close; else go to a "take" colour that is close;
    else move toward the "follow" colour; else toward any "take" colour on screen. With no colour
    target known or on screen it falls back to RulePicker.
    """

    def __init__(self):
        self.fallback = RulePicker()

    def new_game(self):
        self.fallback.new_game()

    def pick(self, options, context):
        index = {option.label: i for i, option in enumerate(options)}
        scene, origin = context["scene"], context["player_at"] or (0.5, 0.5)
        found = {}
        for colour, role in context["targets"].items():
            label = f"{'away' if role == 'avoid' else 'toward'} {colour}"
            near = scene.nearest(colour, origin, PLAYER_HOLE if colour == context["player"] else 0.0)
            if near is not None and label in index:
                found.setdefault(role, []).append((near[0], index[label]))
        close_avoid = [hit for hit in found.get("avoid", []) if hit[0] < AVOID_RADIUS]
        if close_avoid:
            return min(close_avoid)[1]
        close_take = [hit for hit in found.get("take", []) if hit[0] < TAKE_RADIUS]
        if close_take:
            return min(close_take)[1]
        if found.get("follow"):
            return min(found["follow"])[1]
        if found.get("take"):
            return min(found["take"])[1]
        return self.fallback.pick(options, context)


class DrexPicker:
    """`model` is a drex_max.model.DecisionModel, or anything with its predict(rows) method.

    With goal None, STARTER_INSTRUCTIONS and STARTER_IMAGE_SIDE the request is the host starter's request,
    word for word. Every token costs time (about 3 ms per option), so the request carries the option
    labels only: no per-option notes and no screen text beyond the one-line goal.
    """

    def __init__(self, model, instructions=LIST_INSTRUCTIONS, image_side=DREX_IMAGE_SIDE):
        self.model, self.instructions, self.image_side = model, instructions, image_side
        self.probability, self.thought_s = 0.0, 0.0

    def new_game(self):
        pass

    def pick(self, options, context):
        start = time.time()
        frame = Image.open(io.BytesIO(context["jpeg"])).convert("RGB")
        frame.thumbnail((self.image_side, self.image_side))
        state = f"Brief: {context['description']}\nControls: {context['controls']}\n"
        if context["goal"]:
            state += f"Goal now: {context['goal']}\n"
        state += f"Previous action: {context['previous']}"
        question = {"type": "choice", "instructions": self.instructions,
                    "criteria": {option.label: None for option in options}}
        probabilities = self.model.predict([{"state": state, "question": question, "images": [frame]}])[0]
        if len(probabilities) != len(options):
            raise ValueError(f"{len(probabilities)} probabilities for {len(options)} options")
        best = max(range(len(options)), key=probabilities.__getitem__)
        self.probability, self.thought_s = probabilities[best], time.time() - start
        return best

```


## [Output] o1/__pycache__/o1_actions.cpython-313.pyc  (19776 bytes)

```
�

    k�4  �                   �  � S r SSKrSSKJrJr  SSKJrJrJr  SSK	J
r
JrJr  Sr
SSS	S
SSS
SSS.	rSrSr\" SS9 " S S5      5       r\ " S S5      5       rS rS rS/S/S/S/S/S/S/S /S /S!.	r/ S"Q/ S#QS$.rS% rS& rS' V Vs/ s H  n \" S(S)S*5        H  oU4PM     M     snn rS+ rS/S/S,/S-/S./S//S0/S1/S2/S3/S/S /S/S/S4//S5 Vs/ s H  o"/PM     snQS6 VVs/ s H  nS7  H  oCU/PM     M     snnQS8 VVs/ s H  nS9  H  oCU/PM     M     snnQS: Vs/ s H  o"S/PM     snQrS;rS< r " S= S>5      rgs  snn f s  snf s  snnf s  snnf s  snf )?a�  The generic action library for the two-tier agent, and the input state that plays it.

Nothing here knows a game. An option is one line of a small fixed grammar:

    wait                       let go of every key and button
    hold K | hold K1+K2        keep these keys down (the mouse stays as it is)
    tap K                      press K once (keys already held stay held)
    aim T                      move the pointer to T, no button (the keys stay as they are)
    fire T                     pointer at T with the left button held (the keys stay as they are)
    click T                    one left click at T
    toward C | away C          move toward / away from the nearest thing of colour C, with the direction
                               keys the controls name (code finds the colour and the player in the frame)

    T is a region (top-left, top, top-right, left, center, right, bottom-left, bottom, bottom-right),
    a position "X%,Y%" (across, down), or a salient target found in the frame by code:
    salient-near (the rare-colour blob nearest the screen centre) or salient-big (the largest one).
    C is a colour name from o1_perception.COLOURS.

Keys and mouse are two channels: a key option does not release the mouse and a mouse option does
not release the keys. That lets a picker that returns one option per step fly and fire at once.
The 255 options of the host's Drex Max starter are also built here, with the starter's own
labels and the starter's own actions, for the full-action-set arms.
�    N)�	dataclass�field)�Action�
normalize_key�	valid_key)�COLOURS�PLAYER_HOLE�direction_keys�   )�UUUUUU�?r   )�      �?r   )竪�����?r   )r   r
   �r
   r
   )r   r
   )r   r   )r
   r   )r   r   )	ztop-left�topz	top-right�left�center�rightzbottom-left�bottomzbottom-right)zsalient-nearzsalient-big)�aim�fire�clickT)�frozenc                   �T   � \ rS rSr% \\S'   \\S'   Sr\\S'   Sr\	\S'   Sr
\\S	'   Srg)
�Option�'   �label�kind� �keysN�target� �note)�__name__�
__module__�__qualname__�__firstlineno__�str�__annotations__r   �tupler    �objectr"   �__static_attributes__r   �    � /kaggle/working/o1/o1_actions.pyr   r   '   s)   � ��J�

�I��D�%���F�F���D�#�Nr,   r   c                   �   � \ rS rSr% \\S'   \\S'   \\S'   Sr\\S'   Sr	\\S'   \
" \S	9r\\S
'   Sr\\S'   Sr
\\S'   Sr\\S
'   \
" \S	9r\\S'   Srg)�Plan�0   �goal�options�source�        �	latency_sr!   �raw)�default_factory�rejected�screen�phase�player�targetsr   N)r#   r$   r%   r&   r'   r(   �listr5   �floatr6   r   r8   r9   r:   r;   �dictr<   r+   r   r,   r-   r/   r/   0   s_   � �

�I�
�M��K��I�u���C��M��4�0�H�d�0��F�C���E�3�O��F�C���$�/�G�T�/r,   r/   c                 ��  � U R                  5       R                  S5      n[        R                  " SSU5      nSnSU;   a  S UR                  SS5       5       u  pUR                  SS5      nU(       d  gUS   R	                  5       R                  S	5      nS
SSS
S.R
                  XD5      n[        U5      S:�  a  US   R                  5       OSnUS:X  a  U(       d  [        SSUSS S9$ US;   a�  [        R                  " SU5       Vs/ s H$  ofR                  5       (       d  M  [        U5      PM&     nnU(       a.  [        U5      US
:X  a  SOS:�  d  [        S U 5       5      (       d  g[        [        U5      5      [        U5      :w  a  g[        U SSR                  U5       3U[        U5      USS S9$ US;   ac  UR	                  5       R                  SS5      R                  5       nSSSSS.R
                  X�5      nU[        ;   a  [        U SU 3XHUSS S9$ S$ U[         ;   a�  UR	                  5       R                  SS5      n	U	S ;   a  S!n	U	["        ;   d
  U	[$        ;   a'  [        U SU	 3U["        R
                  X�5      USS S9$ [        R&                  " S"U	5      n
U
(       a8  S# U
R)                  5        5       u  p�[        U SU S$U S%3XKS&-  US&-  4USS S9$ gs  snf )'zHOne grammar line -> Option, or None when the line is not in the library.u
   -*•`'" 	z^\d+[.)]\s*r!   �|c              3   �@   #   � U  H  oR                  5       v �  M     g 7f�N)�strip)�.0�parts     r-   �	<genexpr>�parse_option.<locals>.<genexpr>D   s   � � �B�/A�t�j�j�l�l�/A�s   ��   Nr   �:�tap�toward�awayr   )�press�move�avoid�shoot�wait�P   )r"   )�holdrK   z\s*\+\s*|\s+and\s+|\s*,\s*�   c              3   �8   #   � U  H  n[        U5      v �  M     g 7frC   )r   )rE   �ks     r-   rG   rH   O   s   � � �Ie�`d�[\�)�TU�,�,�`d�s   �� �+)r   r"   �rL   rM   zthe �white�purple�pink)�gray�grey�violet�magenta)r    r"   )�centre�middler   z(\d{1,3})%?,(\d{1,3})%?c              3   �`   #   � U  H$  n[        [        [        U5      S 5      S5      v �  M&     g7f)�   �b   N)�min�max�int)rE   �vs     r-   rG   rH   `   s$   � � �D�^��C��C��F�A���+�+�^�s   �,.�%,�%�d   )rD   �re�sub�split�lower�rstrip�get�lenr   r   �all�set�joinr)   �replacer   �MOUSE_KINDS�REGIONS�SALIENT�	fullmatch�groups)
�line�textr"   �wordsr   �restrW   r   �colourr    �match�x�ys
                r-   �parse_optionr�   >   s�  � ��:�:�<���n�-�D�
�6�6�.�"�d�+�D�
�D�
�d�{�B�t�z�z�#�q�/A�B�
���J�J�t�Q��E�����8�>�>��"�"�3�'�D��H�v��O�S�S�TX�_�D�"�5�z�A�~�5��8�>�>��2�D��v�~�d��f�f�4���9�5�5����*,�(�(�3P�RV�*W�e�*W�Q�[b�[b�[d� �
�a� �*W��e��s�4�y����A�A�>�c�Ie�`d�Ie�Fe�Fe���s�4�y�>�S��Y�&�����a������/�0�$�U�4�[�t�TW�UW�y�Y�Y��!�!�����%�%�f�b�1�7�7�9��!�7�h�SY�Z�^�^�_e�n��RX�\c�Rc�v���a��x�(�$�D��"�I�N�m�im�m��{������%�%�c�2�.���)�)��F��W���'� 1��T�F�!�F�8�,�d�7�;�;�v�;V�]a�be�ce�]f�g�g����7��@���D�U�\�\�^�D�D�A��T�F�!�A�3�b���1�-�t��W�a�#�g�<N�UY�Z]�[]�U^�_�_���) fs   �K)�'K)c                 ��   � [        5       / p!U  Hg  n[        U5      nU(       a<  UR                  U;  a,  UR                  UR                  5        UR	                  U5        [        U5      [        :X  d  Mf    U$    U$ )zJGrammar lines -> at most MAX_OPTIONS distinct options, in the order given.)rv   r�   r   �add�appendrt   �MAX_OPTIONS)�lines�seen�outr~   �options        r-   �
parse_optionsr�   e   sd   � ���r�#����d�#���f�l�l�$�.��H�H�V�\�\�"��J�J�v���s�8�{�"���J� � �Jr,   �Space�Enter�Shift�Escape�Tab�Control)	�space�spacebar�enter�return�shift�escape�tab�ctrl�control��	ArrowLeft�
ArrowRight�ArrowUp�	ArrowDown��a�d�w�s)�arrow�wasdc                 �N  � U =(       d    SnUR                  5       n/ / / pTn[        R                  5        H?  u  pg[        R                  " SU S3U5      (       d  M'  X7 Vs/ s H  nSU 3PM
     sn-
  nMA     SU;   a  SU;  a  UR                  S5        [        R                  " SU5       HM  n	U	S;  d"  [        R                  " SU	 S3U5      (       d  M+  UR                  SU	R                  5        35        MO     [        R                  5        VVs/ s H  u  pgXb;   d  M  UPM     n
nnS	U;   a  S
U;   a  U
SS n
U
 H  nXG Vs/ s H  nS
U 3PM
     sn-
  nM     [        [        R                  " SU5      5      nU(       a2  USS/-
  n[        R                  " SU5      (       a  U/ SQ-
  nOU/ SQ-
  nUSS U-   U-   USS -   S/-   n[        [        U5      5      S:  a  / SQn[        U5      n
U
S   R                  S:w  a  [        SS5      U
S'   U
$ s  snf s  snnf s  snf )zQThe fallback option list, from the controls text alone (no model, no screenshot).r!   �\b�tap �any key�	tap Space�"(?<![A-Za-z'])([A-Z])(?![A-Za-z'])�AIz\b(press|key)\s+r�   r�   NrI   �hold z)\b(click|mouse|pointer|hover|drag|cursor)zclick salient-big�click centerz \b(aim|fire|shoot|hold the left))zfire salient-nearz	fire leftz
fire rightzfire topzfire bottom)zclick salient-nearz
click leftzclick rightz	click topzclick bottom�   rR   rU   )r�   �	tap Enterr�   zhold ArrowLeftzhold ArrowRightzhold ArrowUpzhold ArrowDownrR   �����)
rq   �
_KEY_WORDS�itemsrn   �searchr�   �findall�_DIRECTION_SETS�boolrt   r�   r   r   )�controlsr   �low�start�moves�mouse�wordr   rW   �letter�direction_sets�	has_mouser�   r2   s                 r-   �default_optionsr�   {   s  � ��>�r�D�
�*�*�,�C��b�"�%�E� �&�&�(�
��
�9�9��4�&��^�S�)�)��$�/�$�Q��Q�C�j�$�/�/�E� )� �C��K�u�4�
���[�!��*�*�B�D�I��������.>�v�h�b�+I�4�!P�!P��L�L�4�����/�0�1� J� .=�-B�-B�-D�T�-D�z�t���d�-D�N�T��#�~�&�C�-�'���+����
�t�,�t�!�E�!��+�t�,�,�� ��R�Y�Y�K�S�Q�R�I��
�%�~�6�6��
�9�9�8�#�>�>��`�`�E��e�e�E��"�1�I����%��a�b�	�1�V�H�<�E�
�=��� �1�$�;���E�"�G��r�{���6�!��V�V�,�����N��5 0�� U�� -s   � H�H�#H�H"c                 �P   � U =(       d    SR                  5       nSU;   a  SU;  a  gg)z](left, right, up, down) as the controls name them: WASD only when arrow keys are not offered.r!   r�   r�   r�   r�   )rq   )r�   r�   s     r-   �
movement_keysr�   �   s(   � ��>�r�
 �
 �
"�C�
��}���+�#�>r,   )�2   �   �F   �   �]   �   c                 ��  � U =(       d    Sn/ n[         R                  " SU5       GH
  nUR                  5       n[         R                  " SU5      (       d  M2  [        R                  5        H?  u  pV[         R                  " SU S3U5      (       d  M'  X& Vs/ s H  nSU 3PM
     sn-
  nMA     SU;   a  UR
                  S5        [         R                  " SU5       H%  nUR
                  SUR                  5        35        M'     S	U;   d  M�  U[         V	V
s/ s H  u  p�S
U	 SU
 S3PM     sn
n	-
  nGM     U(       d*  SS
/[        SS  V	V
s/ s H  u  p�S
U	 SU
 S3PM     sn
n	-   n[        5       / p�U HU  n
[        U
5      nU(       d  M  UR                  U;  d  M)  UR                  UR                  5        UR
                  U5        MW     U$ s  snf s  sn
n	f s  sn
n	f )a`  Inputs that may start or restart a game, from the controls text alone, most likely first.

Keys the text ties to starting come first. Clicks follow when the text says to click: a sweep
down the middle of the screen, from the top (a start button's place is not in the text; the
orchestrator's reading of the screen replaces this guess when it arrives).
r!   z(?<=[.;])\s+z+\b(start|begin|play|restart|again|continue)r�   r�   r�   r�   r�   r   �click rk   rl   r�   N�
   )
rn   rp   rq   r�   r�   r�   r�   r�   �START_CLICK_GRIDrv   r�   r   r�   )r�   r   r�   �sentencer�   r�   r   rW   r�   r�   r�   r�   r�   r~   r�   s                  r-   �start_candidatesr�   �   s�  � � �>�r�D��E��H�H�_�d�3���n�n����y�y�G��M�M��$�*�*�,�J�D��y�y�B�t�f�B���-�-��d�3�d��D���*�d�3�3�� -� ����L�L��%��j�j�!F��Q�F��L�L�4�����/�0�1� R��c�>��5E�F�5E�T�Q��q�c��A�3�a�(�5E�F�F�E� 4� ��k�*�M]�^a�_a�Mb�-c�Mb�T�Q��q�c��A�3�a�.@�Mb�-c�c����r�#����d�#���6�f�l�l�$�.��H�H�V�\�\�"��J�J�v��	 �
 �J�� 4�� G��-cs   �G
�G
�
Gr�   r�   r�   r�   r�   r�   r�   r�   �	Backspace� bcefghijklmnopqrtuvxyz0123456789)r�   r�   )r�   r�   �ws�ad)r�   r�   r�   r�   )�   r�   c                  ��  � [        [        S   5       V Vs/ s H;  n [        [        S   5        H!  nUS-   [        S   -  U S-   [        S   -  4PM#     M=     nn n[        SS5      /nU[         Vs/ s H)  n[        SSR	                  U5      -   S[        U5      S9PM+     sn-
  nX2 VVs/ s H  u  pV[        S	US
 SUS
 3SXV4S
9PM     snn-
  n[
        U5      S:X  d   eU$ s  snn f s  snf s  snnf )NrI   r   r
   rR   r�   z and �starter_hold�r   r�   z.0%rX   �
starter_click)r    ��   )�range�STARTER_GRIDr   �STARTER_KEYSrw   r)   rt   )�r�c�cellsr2   r   r�   r�   s          r-   �starter_optionsr�   �   s  � ��L��O�,�
N�,��e�L��O�6L�� �3�w�,�q�/�)�A��G�|�A��+F�
G�6L� H�,� 
� 
N��f�f�%�&�G��co�p�co�[_��w����d�!3�3�^�%�PT�+�V�co�p�p�G��]b�c�]b�UY�UV����#�w�a��#�w�/��!��P�]b�c�c�G��w�<�3�����N��

N�� q��cs   �AC$�10C*�+ C/c                   �.   � \ rS rSrSrS rSS jrS rSrg)	�
InputState��   zZWhat the agent holds: keys, mouse buttons and the pointer. One option changes one channel.c                 �0   � / / S sU l         U l        U l        g rC   )r   �buttons�pointer)�selfs    r-   �__init__�InputState.__init__�   s   � �02�B��-��	�4�<��r,   Nc                 �  � [        Uc  U R                  OU5      [        Uc  U R                  OU5      US.nU R                  bB  [	        U R                  S   US-
  -  5      US'   [	        U R                  S   US-
  -  5      US'   U$ )N)r   r�   �duration_msr   rI   r�   r�   )r=   r   r�   r�   �round)r�   �width�heightr�   r   r�   �steps          r-   �_step�InputState._step�   s~   � ��$�,�T�Y�Y�D�A�������W�M�^i�k���<�<�#��d�l�l�1�o����;�<�D��I��d�l�l�1�o��!��<�=�D��I��r,   c                 �  � UR                   nUS:X  a  / / sU l        U l        [        SSSS.5      $ US:X  aK  [	        UR                  5      / sU l        U l        [        SS/ SS	.[	        UR                  5      S
S	./05      $ US:X  a9  UR
                  u  px[        S[
        XrS-
  -  5      [
        X�S-
  -  5      S
.5      $ US:X  a9  [	        UR                  5      U l        [        SSU R                  X#S
5      /05      $ US;   a�  UR                  UR
                  US   =(       d    SUR
                  US   :X  a  [        OS5      n	U	bo  US:X  a  SOSn
X�S   -  U-  X�S   -  U-  p�[        X#5      n
US:X  a(  X�-  X�-  -   S-  =(       d    Sn
U=(       d
    US
:X  a  U
OSn[        X�-  X�-  US   5      U l        [        SSU R                  X#S
5      /05      $ US:X  a�  UR                  S
   nU R                   Vs/ s H  o�U:w  d  M
  UPM     nnU R                  X#SUU/-   S9/nX�R                  ;   a!  UR                  S
U R                  X#SUS95        UU l        [        SSUU R                  X#S
5      /-   05      $ UR
                  n[        U[        5      (       a  UR                  5       R!                  U5      nUb8  [#        [        US
   S5      S5      [#        [        US   S5      S5      4U l        OU R$                  c  SU l        US:X  a&  / U l        [        SSU R                  X#S
5      /05      $ US:X  a'  S /U l        [        SSU R                  X#S
5      /05      $ US:X  aH  / U l        [        SSU R                  X#S5      U R                  X#SS /S!9U R                  X#S
5      /05      $ ['        S"U< 35      es  snf )#z�The harness Action for this option.

scene is the current frame's o1_perception.Scene. world is what the agent knows of the game:
{"keys4": (left, right, up, down), "player": colour or None, "player_at": (x, y) or None}.
rR   rI   T)r�   �release_inputsr�   �sequence�stepsr�   )r   r�   r   r�   r   )r�   r�   rT   rZ   �	player_atr   r;   r4   rL   r�   re   rM   r
   g      �?�keys4rK   rm   r�   r   r   r   )r�   zunknown option kind )r   r   r�   r   r=   r    r�   r�   �nearestr	   rh   r
   �insert�
isinstancer'   �salientrs   rg   r�   �
ValueError)r�   r�   r�   r�   �scene�worldr   r�   r�   �found�sign�dx�dy�scale�keyrW   �othersr�   r    s                      r-   �play�InputState.play�   s�  � � �{�{���6�>�&(�"�#�D�I�t�|��&�!�t�"L�M�M��>�!�&*�6�;�;�&7��#�D�I�t�|��*�w�"�R�1P�:>�v�{�{�:K�\]�1^�1`� 'a� b� 
b��?�"��=�=�D�A��'��q�A�I��)?�e�A�Z[�Q[�L\�F]�#^�_�_��6�>��V�[�[�)�D�I��*�w����E�1�1M�0N�&O�P�P��%�%��M�M�&�-�-��{�1C�1Q�z�17���%��/�1Q�+�WZ�\�E�� � �H�,�q�"���a���5�0�$�q��/�F�2J�B��E�*���6�>� �g���/�C�7�?�C�E��:��q���c�B�*�2�:�r�z�5��>�R��	��*�w����E�1�1M�0N�&O�P�P��5�=��+�+�a�.�C�!%���7��A�3�h�a��F�7��Z�Z��s��3�%��Z�H�I�E��i�i�����Q��
�
�5�"�6�
� J�K��D�I��*�w�����E�ST�9U�8V�0V�&W�X�X������f�c�"�"��]�]�_�(�(��0�F�����F�1�I�s� 3�S�9�3�s�6�!�9�c�?R�TW�;X�Y�D�L�
�\�\�
!�%�D�L��5�=��D�L��*�w����E�1�1M�0N�&O�P�P��6�>�"�8�D�L��*�w����E�1�1M�0N�&O�P�P��7�?��D�L��*�w����E�2�1N�15���E�3�Y_�X`��1a�15���E�1�1M�1O� 'P� Q� 
Q� �/��x�8�9�9��3 8s   �<	O�	O)r�   r   r�   )NN)	r#   r$   r%   r&   �__doc__r�   r�   r  r+   r   r,   r-   r�   r�   �   s   � �d�=��;:r,   r�   ) r
  rn   �dataclassesr   r   �gga.protocolr   r   r   �
o1_perceptionr   r	   r
   r�   rz   r{   ry   r   r/   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   )r�   r�   rW   rj   �hs   00000r-   �<module>r     s  ���. 
� (� 9� 9� >� >����~�N��n�~�!�^�^���
 *��&��
�$��� � �� �
0� 
0� �
0�$�N
�  �Y�W�I��	�g�Y��Y�8�*�e�W�y�k�_h�^i��
� P�Ym�n��!�H?� %1�K�L�q�%��B��:J�Q��F�:J�F�L�K� ��F �	�G�9�{�m�l�^�i�[�S^�R_�be�af�il�hm�ps�ot����y�9�+��z�E�7�[�M�w�A�B�A�!�#�A�B�w� #;�`�":�Q�D_�q�a�&�D_�&�":�`�w� #'�5�$�Q��1�a�&��&�$�5�	w� Pu�8u�Ot�!�W��Ot�8u�	w��
 ���I:� I:��u L��P C��`��5��8us   �E�E	�#E�E�"
E
```


## [Output] o1/__pycache__/o1_agent.cpython-313.pyc  (18648 bytes)

```
�

    k0  �                   ��   � S r SSKrSSKrSSKrSSKrSSKrSSKJr  SSKJ	r	  SSK
JrJrJ
r
JrJrJrJr  SSKJrJr  SrSrS	rS
rSrSrS
rSrSrSrSrSr  " S S5      r!g)aG  The two-tier agent (O1): a slow orchestrator reads the screen and writes the option list, a fast
picker picks every step, and a start step in code gets the game off its menu.

    TwoTierAgent(orchestrator, picker)                      the orchestrator's list, refreshed in a background thread
    TwoTierAgent(None, picker, options=default_options)     a fixed list built from the controls text, no orchestrator
    TwoTierAgent(None, picker, options=starter_options(), start=False)
                                                            the host starter's 255 options, nothing else

step() never waits for the orchestrator. Until its first answer the list is default_options(controls);
when it fails or is slow, the last list stays. There is no sleep: a reply goes out as soon as it is ready.

The start step. The first frame of a game is taken as its opening screen (title, rules, PLAY). While the
current frame still shows that screen's layout (Scene.ink_match), the agent plays start candidates, one
every START_EVERY steps: the input that left this screen last time, the orchestrator's first option for a
menu or game-over screen, then start_candidates(controls). The picker takes over on the first frame that
no longer matches. A game that dies back to the same screen is caught on the first frame, with no model call.
A screen the orchestrator labels menu or gameover is remembered as a menu screen too, on trial: if the
start candidates do not get the game off it within START_PATIENCE_S, it was not a menu (or not one we
can leave) and it is forgotten. The opening screen is never forgotten.
�    N)�ThreadPoolExecutor)�Action)�MAX_OPTIONS�
InputState�Plan�default_options�
movement_keys�parse_option�start_candidates)�MIN_INK�Sceneg      9@g      @g333333�?g����Mbp?�   g333333�?g      @�   g      $@�   iX  c                   �H   � \ rS rSrSS jrS rS rS rS rS r	S	 r
S
 rSrg)
�TwoTierAgent�0   Nc                 �  � XUsU l         U l        U l        X0l        U(       a
  [	        SSS9OS U l        [        R                  R                  S5      U l	        [        S5      U l        SU l        SU l
        U R                  S 5        g )N�   �orchestrator)�thread_name_prefix�O1_TRACE�inf�        r   )r   �picker�start�
fixed_optionsr   �pool�os�environ�get�
trace_path�float�last_elapsed�step_s�game�	_new_game)�selfr   r   �optionsr   s        �/kaggle/working/o1/o1_agent.py�__init__�TwoTierAgent.__init__1   sk   � �5A�5�2���4�;��
�$��P\�&�q�^�L�bf��	��*�*�.�.��4���!�%�L��������	����t��    c           	      �  � U =R                   S-
  sl         [        5       U l        SU l        SU l        SU l        S U l        S U l        S U l        SU l	        S U l
        S U l        S U l        / U l
        SU l        S U l        S U l        SU l        SU l        SU l        S U l        S U l        S U l        SU l        0 U l        [3        U(       a  US   OS5      S S S.U l        U(       a  [7        US   5      O/ U l        Ub�  [;        U R<                  5      (       a  U R=                  US   5      nO!U R<                  =(       d    [?        US   5      n[A        S X R<                  (       a  S	OS
5      U l        U RC                  SSU R                  RD                  U Vs/ s H  o3RF                  PM     snS.5        U RH                  RK                  5         g s  snf )
Nr   �noner   Fr   � �controls)�keys4�player�	player_at�fixed�default�plan)�event�t�sourcer)   )&r&   r   �inputs�previous�steps�static_steps�
last_scene�pending�asked_at�retry�
asked_on_menu�
plan_scener7   �menus�learned�menu_now�opening�on_menu�
menu_since�start_index�start_option�worked�last_candidate�notes�targetsr	   �worldr   �
candidates�callabler   r   r   �_tracer:   �labelr   �new_game)r(   �infor)   �os       r*   r'   �TwoTierAgent._new_game<   s�  � ��	�	�Q��	� �l�����
���
������������
���
�!��������	���
������
������������� ������"�����
����,��T�*�-=�2�N�Z^�mq�r��
�@D�*�4�
�+;�<�"�������*�*�+�+��,�,�T�*�-=�>���,�,�Q���Z�@P�0Q���T�7�7I�7I�G�y�Y�D�I��K�K�&�s�d�i�i�>N�>N�6=�$>�g��W�W�g�$>�@� 
A�������� %?s   �Gc                 ��   � U R                   (       aV  [        U R                   S5       nUR                  [        R                  " SU R
                  0UE5      S-   5        S S S 5        g g ! , (       d  f       g = f)N�ar&   �
)r"   �open�write�json�dumpsr&   )r(   �record�files      r*   rT   �TwoTierAgent._tracea   sU   � ��?�?��d�o�o�s�+�t��
�
�4�:�:�v�t�y�y�&C�F�&C�D�t�K�L� ,�+� �+�+�s   �7A)�)
A7c                 �  ^� UR                   (       aQ  UR                   U R                  ;  a7  U R                  S-   UR                   -   R                  S5      S[         U l        UR                  (       a  UR                  U R
                  S'   U R                  R                  UR                  5        UR                  S;   a�  UR                  S   U l
        [        U4S jU R                   5       5      nU(       d�  U(       a�  U R                  [        :  a{  [        TR!                  5       5      ["        [        TR$                  5      -  :�  aD  U R                  R'                  T5        U =R                  S-
  sl
        U R)                  S	US
.5        UR                   Vs1 s H  owR*                  iM     nn/ n	U R                  R-                  5        HC  u  p�[/        US:X  a  SOS
 SU
 SU 35      nUR*                  U;  d  M2  U	R'                  U5        ME     UR                  SS U	-   UR                  SS -   S[0         Ul	        UTsU l        U l        U R)                  SU[7        US5      UR8                  [7        UR:                  S5      UR                  UR<                  UR                   UR                  UR                  UR                   Vs/ s H  o�R*                  PM     snUR>                  S.5        gs  snf s  snf )zNA new plan: the list, the goal, and what the orchestrator read off the screen.z / z /Nr3   )�menu�gameoverr   c              3   �T   >#   � U  H  nTR                  U5      [        :�  v �  M     g 7f�N��	ink_match�
MENU_MATCH)�.0re   �asked_scenes     �r*   �	<genexpr>�%TwoTierAgent._take.<locals>.<genexpr>p   s!   �� � �Y�j�d��-�-�d�3�z�A�j�s   �%(r   �menu_learned�r8   r9   �avoid�away�toward� z | r7   r   )r8   r9   �asked_tr:   �	latency_s�phase�goal�screenr3   rP   r)   �rejected) rz   rO   �strip�NOTES_CHARSr3   rQ   rP   �updaterx   r)   rL   �anyrE   rF   �MAX_LEARNED_MENUS�len�inkr   �buckets�appendrT   rU   �itemsr
   r   r7   rD   �roundr:   rw   ry   r{   )
r(   r7   rm   �asked_staticr9   rA   �known�option�labels�extra�colour�rolerX   s
     `          r*   �_take�TwoTierAgent._takeg   sE  �� ��;�;�4�;�;�d�j�j�8��*�*�u�,�t�{�{�:�A�A�$�G���U�D�J��;�;�#'�;�;�D�J�J�x� ������D�L�L�)��:�:�-�-� $���Q��D���Y�d�j�j�Y�Y�E� �\�d�l�l�=N�.N��K�O�O�-�.�'�C��@S�@S�<T�2T�T��
�
�!�!�+�.�����!�����n�1�=�>�-1�\�\�:�\�6�,�,�\��:��� �L�L�.�.�0�L�F�!�t�w��V�H�$M�Q�v�h�VY�Z^�Y_�"`�a�F��|�|�6�)����V�$� 1� ���R�a�(�5�0�4�<�<���3C�C�\�k�R���%)�;�"��	�4�?����f�1��x��9K�W[�Wb�Wb�"'�����":�T�Z�Z�Y]�Yb�Yb�#�{�{�d�k�k�d�l�l�26�,�,� ?�,�Q���,� ?�T�]�]�\� 	]�� ;�� !@s   �!K?�Lc           	      �  � [        UR                  S5      nU R                  b^  U R                  u  pEpgnUR                  5       (       d  g S U l        XPR                  :X  a"   U R                  UR
                  5       XxX65        U R                  c  [        S5      OUR                  U R                  -
  n
S nU
[        :�  a  SnO�U
[         :�  a�  U R                  (       a  S	nO�U R"                  b0  U R$                  U R"                  :w  a  U R$                  (       a  S
OSnOIU R                  b&  UR'                  U R                  5      [(        :�  a  SnOU R*                  [,        :�  a  S
nU(       a�  SU l
        UR                  U R$                  sU l	        U l        U R.                  R1                  U R2                  R4                  UR6                  S   UR6                  S   UR8                  U R:                  R<                  U R>                  5      nX@R                  UR                  X R*                  [@        :�  4U l        U R                  SX;S.5        g g ! [         ae  n	Xpl        UR                  SsU l	        U l
        U R                  SU[        US5      [        U	5      R                   SU	 3S S S.5         S n	A	GN:S n	A	ff = f)Nr   T�plan_failedz: i�  )r8   r9   rv   �errorr   �timerzretry after a failurez
menu appearedz	menu leftzscreen changedzscreen stalledF�descriptionr1   �ask)r8   r9   �why)!r�   �	elapsed_sr@   �doner&   r�   �result�	ExceptionrD   rA   rB   rT   �type�__name__r#   �	REFRESH_S�	MIN_GAP_SrC   rI   �distance�CHANGE_DISTANCEr>   �STALL_STEPSr   �submitr   �proposerW   �imager7   ry   rO   �MENU_STATIC_STEPS)r(   �obs�scener9   �futurer&   rA   rm   r�   �exc�sincer�   s               r*   �_orchestrate�TwoTierAgent._orchestrate�   s5  � ��#�-�-��#���<�<�#�@D���=�F�(���;�;�=�=���D�L��y�y� �Q��J�J�v�}�}���1�W� !%�
�
� 5��e��3�=�=�4�=�=�;X�����I���C�
�i�
��z�z�-���#�#�/�D�L�L�D�DV�DV�4V�)-���o�;�����,�������1P�Sb�1b�&���"�"�k�1�&����D�J�03�
�
�t�|�|�-�D�M�4�-��Y�Y�%�%�d�&7�&7�&?�&?����-�AX�Z]�Zb�Zb�cm�Zn�&)�i�i���������M�F�"�I�I�s�}�}�e�EV�EV�Zk�Ek�l�D�L��K�K�%�a�<�=�
 ��% !� Q�&1�O�03�
�
�t�-�D�M�4�:��K�K�-�a�E�RZ�\]�L^�-1�#�Y�-?�-?�,@��3�%�*H��#�*N�!P� Q� Q��Q�s   �!!I �
K�AJ<�<Kc                 �  ^� U R                   (       dm  UR                  [        ::  aY  [        TR	                  5       5      [
        [        TR                  5      -  :�  a"  U R                   R                  T5        TU l        [        U4S jU R                    5       S 5      U l
        U R                  b�  U R                  U R                  La�  U R                  (       au  UR                  U R                  -
  [        :�  aT  U R                   R                  U R                  5        S U l
        U R                  S[!        UR                  S5      S.5        U R                  S LnU(       aR  U R                  (       dA  UR                  SsU l        U l        U R                  S[!        UR                  S5      S.5        U R                  (       a�  U(       d�  U R$                  U l        U R                  S[!        UR                  S5      [!        UR                  U R                  -
  S5      U R&                  (       a  U R&                  R(                  OS S.5        X0l        g )	Nc              3   �^   >#   � U  H"  nTR                  U5      [        :�  d  M  Uv �  M$     g 7frh   ri   )rl   re   r�   s     �r*   rn   �+TwoTierAgent._menu_state.<locals>.<genexpr>�   s$   �� � �a�z�t�U�_�_�T�=R�V`�=`�d�d�z�s   �-�	-�menu_forgottenr   rq   r   re   �	menu_left)r8   r9   �after_srN   )rE   r�   �OPENING_WINDOW_Sr�   r�   r   r�   r�   rH   �nextrG   rI   rJ   �START_PATIENCE_S�removerT   r�   rK   rN   rM   rU   )r(   r�   r�   rI   s     ` r*   �_menu_state�TwoTierAgent._menu_state�   s�  �� ��z�z�c�m�m�/?�?�C��	�	��DT�X_�be�fk�fs�fs�bt�Xt�Dt��J�J���e�$� �D�L��a�t�z�z�a�cg�h��
��=�=�$����d�l�l�)J�t�|�|��M�M�D�O�O�3�7G�G��J�J���d�m�m�,� �D�M��K�K�"2��s�}�}�a�9P�Q�R��-�-�t�+���4�<�<�03�
�
�q�-�D�O�T�-��K�K�&�u�S�]�]�A�/F�G�H��<�<���-�-�D�K��K�K�+�E�#�-�-��4K�X]��
�
����/��Y4�\`�\g�\g�t�{�{�GX�GX�mq�s� 
t��r-   c                 ��  � UR                   U R                  -
  nU R                  U[        :  a  [        OS-  (       a  g[        5       / pCU R                  U R                  /U R                  Q HF  nUc  M  UR                  U;  d  M  UR                  UR                  5        UR                  U5        MH     X@R                  [        U5      -     nU =R                  S-
  sl        XPl        U$ )zPThe start candidate due at this step, or None when it is not a candidate's turn.�   Nr   )r�   rJ   r=   r�   �START_EVERY�setrM   rL   rR   rU   �addr�   rK   r�   rN   )r(   r�   �waited�seen�orderedr�   s         r*   �_start_candidate�TwoTierAgent._start_candidate�   s�   � �������0���:�:��1A�(A��q�I����r�g��{�{�D�$5�$5�H����H�F��!�f�l�l�$�&>�������&����v�&� I� �)�)�C��L�8�9�����A���$���
r-   c                 �L  � [         R                   " 5       nUR                  U R                  :  a  U R                  UR                  5        UR                  U l        U =R
                  S-
  sl        [
        UR                  5      nU R                  b9  UR                  U R                  5      [        :  a  U =R                  S-
  sl        OSU l        X@l        U R                  X5        U R                  b  U R                  X5        U R                  S   (       a9  UR!                  U R                  S   U R                  S   5      U R                  S'   U R"                  R$                  nSu  pgU R&                  (       aS  U R(                  (       aB  U R+                  U5      nU(       a  SOSnUc#  UR                  U R,                  -
  [.        :  a  SnUS:X  a�   U R0                  R3                  UUR                  XAR                  S	   UR                  S
   U R"                  R4                  U R6                  U R8                  U R                  U R:                  U R                  S   U R                  S   S.5      nXX   nUc
  [M        S5      Sp�OSU RN                  RQ                  XqR                  S   UR                  S   X@R                  5      n	URR                  =o�l        URT                  =(       d    0 nU RI                  S[K        UR                  S5      Xj[W        U5      U R(                  [K        S[         R                   " 5       U-
  -  S5      URY                  S5      URY                  S5      URY                  S5      S.
5        [         R                   " 5       U-
  U l-        U	$ ! [<         aq    [?        [@        RB                  " 5       [D        RF                  SS
9  U RI                  S[K        UR                  S5      [@        RB                  " 5       SS  S.5        Sn GN�f = f)Nr   r   r3   r4   )�pickNr   r�   �holdr�   r1   )�jpegr�   r�   r1   ry   rO   r<   r>   rP   r3   r4   T)rb   �flush�pick_failedr   ip���)r8   r9   r�   �skip�width�height�stepi�  �okr�   �wall_latency_s)
r8   r9   �moder�   �nre   �ms�last_ok�
last_error�lat).�timer�   r$   r'   rW   r=   r
   r�   r?   r�   �STATIC_DISTANCEr>   r�   r   r�   rQ   r3   r7   r)   r   rI   r�   rJ   r�   r   r�   ry   rO   r<   rP   r�   �print�	traceback�
format_exc�sys�stderrrT   r�   r   r;   �playrU   �last_actionr�   r!   r%   )r(   r�   �tools�beganr�   r)   r�   r�   �index�actionrU   �lasts               r*   r�   �TwoTierAgent.step�   s.  � ��	�	����=�=�4�,�,�,��N�N�3�8�8�$��M�M����
�
�a��
��c�i�i� ���?�?�&�5�>�>�$�/�/�+J�_�+\�����"�� !�D��������$����(����c�)��:�:�h��&+�l�l�4�:�:�h�3G����T_�I`�&a�D�J�J�{�#��)�)�#�#��#����:�:�$�,�,��*�*�3�/�F�$�7�&�D��~�#�-�-�$�/�/�"A�DT�"T����6�>�

����(�(���I�I��h�h�}�F]� #���� 4�d�i�i�n�n�W[�Wa�Wa� $�
�
�t�?P�?P�]a�]i�]i�"�j�j��2����K�AX�	3Z� [�� �^�F��>�"�6�N�F�E��[�[�%�%�f�h�h�w�.?����(�AS�UZ�\f�\f�g�F�$*�L�L�0�E�M����$�"�����f�5�����+B�D�fi�jq�fr�!�\�\��t�t�y�y�{�U�?R�7S�UV�1W�dh�dl�dl�mq�dr�#'�8�8�G�#4�T�X�X�FV�=W�Y� 	Z� �i�i�k�E�)����
��! � 
��i�*�*�,�3�:�:�T�J����m�%��
�
�q�:Q�&/�&:�&:�&<�T�U�&C�E� F���	
�s   �B!N( �(A7P#�"P#)"rA   rC   rR   r   r&   r;   rN   r$   r?   rF   rG   rJ   rE   rO   rI   rH   r   r@   r   r7   rD   r   r<   rB   r   rK   rL   r>   r%   r=   rP   r"   rM   rQ   )NT)
r�   �
__module__�__qualname__�__firstlineno__r+   r'   rT   r�   r�   r�   r�   r�   �__static_attributes__� r-   r*   r   r   0   s.   � ��#�JM�]�<">�J�(
� /r-   r   )"�__doc__r_   r   r�   r�   r�   �concurrent.futuresr   �gga.protocolr   �
o1_actionsr   r   r   r   r	   r
   r   �
o1_perceptionr   r
   r�   r�   r�   r�   r�   rk   r�   r�   r�   r�   r�   r}   r   r�   r-   r*   �<module>r�      s�   ���( � 	� 
� � � 1� �*� *� *� (� 
�	��	�������
�
�� ���� �� �� ���M� Mr-   
```


## [Output] o1/__pycache__/o1_perception.cpython-313.pyc  (13330 bytes)

```
�

    kM  �                   �x   � S r SSKrSSKrSSKJr  SSKJr  SrSrSr	Sr
S	rSrS
r
SrSrS
rS r " S S5      rS rg)aF  Generic perception from pixels, with no model: one Scene per frame.

A Scene is the frame reduced to GRID cells. From it, code answers four questions:
  - did the screen change (colour_signature / signature_distance: scrolling keeps it, a new screen changes it);
  - is this a known menu screen (ink_match: do the menu's non-background cells still show);
  - where are the things that stand out (salient: rare-colour blobs);
  - where is a named colour, and which way is it from the player (colour cells, direction_keys).
It knows no game and no object, only colours and positions.
�    N)�Counter)�Image)�`   �<   �{�G�z�?���Q��?g�������?g{�G�z�?g�������?g�������?)
�red�orange�yellow�green�cyan�blue�purple�pink�white�black)	)g/�$��?r	   )g      �?r
   )gR���Q�?r   )gq=
ףp�?r   )g�(\����?r
   )gffffff�?r   )g�������?r   )g��(\���?r   )g)\���(�?r	   c                 ��   ^� [         R                  " U S-  US-  US-  5      u  mp4US:  a  gUS:  a
  US:�  a  S$ S $ US:  d  US:  a  g [        U4S	 j[         5       5      $ )
N��   g{�G�z�?r   g
ףp=
�?g333333�?r   gffffff�?g333333�?c              3   �<   >#   � U  H  u  pTU:  d  M
  Uv �  M     g 7f�N� )�.0�limit�name�hs      ��#/kaggle/working/o1/o1_perception.py�	<genexpr>�colour_name.<locals>.<genexpr>(   s   �� � �;�����U�����s   ��	)�colorsys�
rgb_to_hsv�next�_HUES)�r�g�b�s�vr   s        @r   �colour_namer(       sj   �� ��!�!�!�c�'�1�s�7�A��G�<�G�A�q��4�x���4�x��d�(�w�,��,��4�x�1�s�7���;��;�;�;�    c                   �T   � \ rS rSrS rS rS rS rS rS r	S r
S	 rS
 rSS jr
Srg
)�Scene�+   c           	      �t  � [         R                  " [        R                  " U5      5      nUR	                  S[
        S   S-  [
        S   S-  45        [
        UR                  S5      R                  [
        [         R                  5      R                  5       5      U l        U R                   VVVs/ s H  u  p4oSS-	  US-	  US-	  4PM     snnnU l        [        U R                  5      U l        U R                  R                  S5      S   S   U l        S =U l        =U l        =U l        U l        g s  snnnf )N�RGBr   �   �   �   )r   �open�io�BytesIO�draft�GRID�list�convert�resize�NEAREST�getdata�pixels�bucketsr   �_counts�most_common�
background�
_signature�_salient�_colours�_ink)�self�jpeg�imager#   r$   r%   s         r   �__init__�Scene.__init__,   s�   � ��
�
�2�:�:�d�+�,��
���E�D��G�a�K��a��1��5�6��5�=�=��/�6�6�t�U�]�]�K�S�S�U�V���@D���L��W�Q�1�a���a���a��0��L����t�|�|�,����,�,�2�2�1�5�a�8��;���FJ�J���J�$�-�J�$�-�$�)�� Ms   �2D3c           	      ��   � U R                   c\  [        S U R                   5       5      nUR                  5        VVs0 s H  u  p#X#[	        U R                  5      -  _M     snnU l         U R                   $ s  snnf )Nc              3   �B   #   � U  H  u  po1S -	  US -	  US -	  4v �  M     g7f�r0   Nr   )r   r#   r$   r%   s       r   r   �"Scene.signature.<locals>.<genexpr>9   s%   � � �R�\�'�!��1�f�a�1�f�a�1�f�5�\�s   �)rA   r   r=   �items�len)rE   �counts�k�ns       r   �	signature�Scene.signature7   s_   � ��?�?�"��R�T�\�\�R�R�F�DJ�L�L�N�S�N�D�A�q�c�$�,�,�&7�"7�7�N�S�D�O������ Ts   �$A6c                 �   ^^� U R                  5       UR                  5       smm[        UU4S j[        T5      [        T5      -   5       5      S-  $ )Nc              3   �   >#   � U  H3  n[        TR                  US 5      TR                  US 5      -
  5      v �  M5     g7f�r   N)�abs�get)r   rQ   �ar%   s     ��r   r   �!Scene.distance.<locals>.<genexpr>?   s2   �� � �K�?�a�3�q�u�u�Q��{�Q�U�U�1�a�[�0�1�1�?�s   �;>�   )rS   �sum�set)rE   �otherrZ   r%   s     @@r   �distance�Scene.distance=   s>   �� ��~�~�����!2���1��K�3�q�6�C��F�?�K�K�a�O�Or)   c                 �   � U R                   c`  [        [        U R                  5      -  n[	        U R                  5       VVs/ s H  u  p#U R
                  U   U:  d  M  UPM     snnU l         U R                   $ s  snnf )z�The cells that make up the screen's layout: text, buttons, small objects. Large even areas
(the background, a page margin around the canvas) are left out: they stay when the menu goes.)rD   �	INK_SHARErO   r=   �	enumerater>   )rE   r   �i�buckets       r   �ink�	Scene.inkB   sf   � � �9�9����D�L�L� 1�1�E�,5�d�l�l�,C�d�,C�y�q�t�|�|�TZ�G[�^c�Gc��,C�d�D�I��y�y��� es   �A:�A:c                 �   ^ ^� TR                  5       n[        U5      [        [        TR                  5      -  :  a  g[	        UU 4S jU 5       5      [        U5      -  $ )zbShare of `menu`'s non-background cells that this frame still shows; 0 when the menu has no layout.�        c              3   �b   >#   � U  H$  nTR                   U   TR                   U   :H  v �  M&     g 7fr   )r=   )r   re   �menurE   s     ��r   r   �"Scene.ink_match.<locals>.<genexpr>O   s&   �� � �C�s�!�4�<�<��?�d�l�l�1�o�5�s�s   �,/)rg   rO   �MIN_INKr=   r]   )rE   rl   rg   s   `` r   �	ink_match�Scene.ink_matchJ   sE   �� ��h�h�j���s�8�g��D�L�L� 1�1�1���C�s�C�C�c�#�h�N�Nr)   c           	      ��  ^� [         u  mn/ [        5       pC[        [        U5      5       GHG  nX   (       a  XT;   a  M  U// pvUR	                  U5        U(       a�  UR                  5       nUR
                  U5        UT-  UT-  p�U	S-   U
4U	S-
  U
4X�S-   4X�S-
  44 Hg  u  p�UT-  U-   n
SUs=::  a  T:  d  M  O  M   SUs=::  a  U:  d  M/  O  M3  X   (       d  M>  X�;  d  ME  UR	                  U
5        UR
                  U
5        Mi     U(       a  M�  UR
                  [        U5      [        U4S jU 5       5      [        U5      -  T-  [        U4S jU 5       5      [        U5      -  U-  45        GMJ     U$ )Nr0   r   c              3   �2   >#   � U  H  oT-  S -   v �  M     g7f��      �?Nr   �r   �c�colss     �r   r   �Scene._blobs.<locals>.<genexpr>c   s   �� � �)H�%�Q�d�(�S�.�%��   �c              3   �2   >#   � U  H  oT-  S -   v �  M     g7frs   r   ru   s     �r   r   rx   d   s   �� � �=�u�!�4�i�#�o�u�ry   )r6   r^   �rangerO   �add�pop�appendr]   )rE   �wanted�rows�blobs�seen�start�stack�cells�cell�x�y�nx�ny�	neighbourrw   s                 @r   �_blobs�Scene._blobsR   sP  �� ��
��d��#�%�t��3�v�;�'�E��=�E�M��!�7�B�5��H�H�U�O���y�y�{�����T�"��d�{�D�D�L�1� !�A��q�z�A��E�1�:��q�5�z�A�1�u�:�N�F�B� "�T�	�B��I��B�~��~�~�!�r�.�D�.�.�V�=N�=N�S\�Sh�����+����Y�/�	 O�	 �%� 
�L�L�#�e�*�c�)H�%�)H�&H�3�u�:�&U�X\�&\��=�u�=�=��E�
�J�T�Q�S� 
T� (�  �r)   c                 �  � U R                   c�  [        [        U R                  5      -  nU R	                  U R                   Vs/ s H  o R
                  U   U:  PM     sn5      n0 nU(       au  [
        U5      SS US'   U VVVs/ s H  u  pVovS-
  S-  US-
  S-  -   S-  Xg4PM     nnnnU V	s/ s H  o�S   [        :�  d  M  U	PM     nn	U(       a  [        U5      SS US'   X@l         U R                   $ s  snf s  snnnf s  sn	f )z_{'salient-near': (x, y), 'salient-big': (x, y)} as frame fractions; {} when nothing stands out.Nr0   zsalient-bigrt   r\   r   zsalient-near)	rB   �
RARE_SHARErO   r=   r�   r>   �max�CENTRE_HOLE�min)
rE   r   r%   r�   �out�_r�   r�   �away�blobs
             r   �salient�
Scene.salientg   s�   � ��=�=� ���T�\�\�!2�2�E��K�K�$�,�,� O�,�Q���a��5�!8�,� O�P�E��C��%(��Z���^��M�"�X]�^�X]�W�Q�ST�s�7�q�.�A��G��>�9�c�A�1�H�X]��^�)-�H���a��K�1G����H��*-�d�)�A�B�-�C��'��M��}�}��� !P�� _��Hs   �C5�"C:�/D�Dc                 �h  � U R                   c�  [        u  p0 n[        [        U R                  U R
                  5      5       H]  u  nu  pVX`R                  :X  a  M  [        U6 nU(       d  M*  UR                  U/ 5      R                  XA-  S-   U-  XA-  S-   U-  45        M_     X0l         U R                   $ )z`{colour name: [(x, y), ...]} cell centres as frame fractions; the background colour is left out.rt   )
rC   r6   rd   �zipr<   r=   r@   r(   �
setdefaultr~   )rE   rw   r�   r�   re   �pixelrf   r   s           r   �colours�
Scene.coloursw   s�   � ��=�=� ��J�D��C�&/��D�K�K����0N�&O�"��?�E��_�_�,��"�E�*���4��N�N�4��,�3�3�a�h��n��5L�q�y�[^��bf�Nf�4g�h� 'P�  �M��}�}�r)   c                 �  ^� U=(       d    SmU(       a  U R                  5       R                  U5      OSnU(       d  T$ [        UU4S jS9nU Vs/ s H9  n[        US   US   -
  5      S:  d  M  [        US   US   -
  5      S:  d  M7  UPM;     nn[	        S	 U 5       5      [        U5      -  [	        S
 U 5       5      [        U5      -  4$ s  snf )zWThe player's position: the cell of `colour` nearest where it was (the centre at first).)rt   rt   Nc                 �>   >� U S   TS   -
  S-  U S   TS   -
  S-  -   $ �Nr   r\   r0   r   )rv   �anchors    �r   �<lambda>�Scene.player.<locals>.<lambda>�   �0   �� ��1���q�	�)9�a�(?�1�Q�4�&�QR�)�CS�XY�BY�(Yr)   ��keyr   r   r0   r   c              3   �*   #   � U  H	  oS    v �  M     g7frW   r   �r   rv   s     r   r   �Scene.player.<locals>.<genexpr>�   s   � � �(�%�Q�a�D�%��   �c              3   �*   #   � U  H	  oS    v �  M     g7frL   r   r�   s     r   r   r�   �   s   � � �:O��A�Q�4��r�   )r�   rY   r�   rX   r]   rO   )rE   �colour�previousr�   �nearrv   �groupr�   s          @r   �player�Scene.player�   s�   �� ��'�Z��.4�����"�"�6�*�$����M��5�Y�Z��!�_�E�q�S��1���Q���%8�4�%?��C��!��t�TU�w��DW�Z^�D^��E��_��(�%�(�(�3�u�:�5�s�:O��:O�7O�RU�V[�R\�7\�]�]�� `s   �C�0C�
Cc                 �>  ^� U R                  5       R                  U5      nU(       a=  U(       a6  U Vs/ s H)  oUS   TS   -
  S-  US   TS   -
  S-  -   X3-  :�  d  M'  UPM+     nnU(       d  g[        UU4S jS9u  pgUTS   -
  UTS   -
  p�X�-  X�-  -   S-  X�4$ s  snf )z�(distance, dx, dy) from `origin` to the nearest cell of `colour`, or None when it is not on screen.
Cells closer than `hole` are left out: the player's own cells, when it has that colour.r   r\   r0   Nc                 �>   >� U S   TS   -
  S-  U S   TS   -
  S-  -   $ r�   r   )rv   �origins    �r   r�   �Scene.nearest.<locals>.<lambda>�   r�   r)   r�   rt   )r�   rY   r�   )
rE   r�   r�   �holer�   rv   r�   r�   �dx�dys
     `       r   �nearest�
Scene.nearest�   s�   �� � ����"�"�6�*���T� %�j��1�A�$����*:�q�)@�A�a�D�6�RS�9�DT�YZ�CZ�)Z�^b�^i�)i�Q��E�j����5�Y�Z����V�A�Y���F�1�I�
�B���2�7�"�s�*�B�3�3�� ks   �&B�B)rC   r>   rD   rB   rA   r@   r=   r<   N)rj   )�__name__�
__module__�__qualname__�__firstlineno__rH   rS   r`   rg   ro   r�   r�   r�   r�   r�   �__static_attributes__r   r)   r   r+   r+   +   s8   � �K��P�
�O��*
� �^�
4r)   r+   c                 �   � X -  X-  -   S-  nU[         :  a  / $ Uu  pEpg/ n[        U 5      [        U-  :�  a  UR                  U S:�  a  UOU5        [        U5      [        U-  :�  a  UR                  US:�  a  UOU5        U$ )zOThe direction keys for a move along (dx, dy); keys4 is (left, right, up, down).rt   r   )�TOUCHrX   �
AXIS_SHAREr~   )	r�   r�   �keys4�length�left�right�up�downr�   s	            r   �direction_keysr�   �   s   � ��g����C�
'�F�
��~��	�!��D��
�C�
�2�w�*�v�%�%��
�
�B��F�5��-�
�2�w�*�v�%�%��
�
�2��6�4�r�*��Jr)   )�__doc__r   r3   �collectionsr   �PILr   r6   r�   r�   rc   rn   �PLAYER_HOLEr�   r�   �COLOURSr"   r(   r+   r�   r   r)   r   �<module>r�      se   ��� � 	� � � ��
�
����	�
����
��
�
�
b��	:��<�n4� n4�br)   
```


## [Output] solvers/__init__.py  (84 bytes)

```
"""Scripted solvers for the GGA sample games, and the dispatcher that picks one."""

```


## [Output] solvers/asteroid_capitalist.py  (16184 bytes)

```
"""Asteroid Capitalist: hold fire, aim at the nearest enemy with lead, steer by a short-horizon threat model.

Screen = game / 1.2 (the 1920x1080 game is drawn into the top 1600x900 of the viewport).
Red ships are enemies, blue lasers are enemy bullets, the large green blob below the HUD is us.
"""
from __future__ import annotations

import io
import math
import os

import numpy as np
from PIL import Image

from gga.protocol import Action

SCALE = 1 / 1.2
W, H = 1600, 900
LO, HI_X, HI_Y = 50 * SCALE, W - 50 * SCALE, H - 50 * SCALE
ACC, VMAX, DRAG = 1.5, 7.5, 0.005
BULLET_V = 15 * 60 * SCALE
ENEMY_V = -3 * 60 * SCALE
R_SHIP, R_ENEMY, R_BULLET, R_BOSS = 35 * SCALE, 35 * SCALE, 5 * SCALE, 100 * SCALE
PLAY = (800, 625)
RESPAWN = (100 * SCALE, 300 * SCALE)
HOME_X = 190


BOSS_W, BOSS_CELLS, BOSS_SEEN, BOSS_R = 140, 60, 3, 170
POWERUP_TURNS = 5
STANDOFF = float(os.environ.get("AC_STANDOFF", 0.05))
STANDOFF_PX = float(os.environ.get("AC_STANDOFF_PX", 200))
HOME_W = float(os.environ.get("AC_HOME_W", 0.001))
BOSS_GAP = 650
DT = 1 / 60
TURN = 0.2
DEBUG = os.environ.get("AC_DEBUG")
CELL = 4

DIRS = {(0, 0): [], (0, -1): ["w"], (0, 1): ["s"], (-1, 0): ["a"], (1, 0): ["d"],
        (-1, -1): ["w", "a"], (1, -1): ["w", "d"], (-1, 1): ["s", "a"], (1, 1): ["s", "d"]}


def _decode(jpeg):
    img = Image.open(io.BytesIO(jpeg))
    img.draft("RGB", (800, 500))
    a = np.asarray(img.convert("RGB"), dtype=np.int16)
    if a.shape[1] != 800:
        a = np.asarray(img.convert("RGB").resize((800, 500)), dtype=np.int16)
    return a[:450]


def _components(mask, min_cells=1, merge=1):
    """Connected blobs on a CELL grid: list of (x, y, cells, w, h) in screen px."""
    h, w = mask.shape
    g = mask[: h - h % CELL, : w - w % CELL].reshape(h // CELL, CELL, w // CELL, CELL).sum((1, 3)) >= 2
    ys, xs = np.nonzero(g)
    occupied = set(zip(ys.tolist(), xs.tolist()))
    blobs = []
    while occupied:
        start = occupied.pop()
        stack, cells = [start], [start]
        while stack:
            cy, cx = stack.pop()
            for dy in range(-merge, merge + 1):
                for dx in range(-merge, merge + 1):
                    n = (cy + dy, cx + dx)
                    if n in occupied:
                        occupied.remove(n)
                        stack.append(n)
                        cells.append(n)
        if len(cells) >= min_cells:
            cy = np.array([c[0] for c in cells])
            cx = np.array([c[1] for c in cells])
            k = 2 * CELL
            blobs.append(((cx.mean() + 0.5) * k, (cy.mean() + 0.5) * k, len(cells),
                          (cx.max() - cx.min() + 1) * k, (cy.max() - cy.min() + 1) * k))
    return blobs


def _merge(blobs, within):
    """Join blobs closer than `within` (a ship's red wings come out as two blobs)."""
    blobs = [list(b) for b in blobs]
    merged = True
    while merged:
        merged = False
        for i in range(len(blobs)):
            for j in range(i + 1, len(blobs)):
                a, b = blobs[i], blobs[j]
                if math.hypot(a[0] - b[0], a[1] - b[1]) < within:
                    n = a[2] + b[2]
                    x0 = min(a[0] - a[3] / 2, b[0] - b[3] / 2)
                    x1 = max(a[0] + a[3] / 2, b[0] + b[3] / 2)
                    y0 = min(a[1] - a[4] / 2, b[1] - b[4] / 2)
                    y1 = max(a[1] + a[4] / 2, b[1] + b[4] / 2)
                    blobs[i] = [(a[0] * a[2] + b[0] * b[2]) / n, (a[1] * a[2] + b[1] * b[2]) / n, n,
                                x1 - x0, y1 - y0]
                    del blobs[j]
                    merged = True
                    break
            if merged:
                break
    return [tuple(b) for b in blobs]


def _masks(a):
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    red = (R > 150) & (G < 100) & (B < 100) & (R - G > 100)
    blue = (B > 200) & (G > 140) & (R < 120)
    green = (G > 160) & (R < 150) & (B < 110) & (G - R > 50)
    return red, blue, green


def _boss_and_powerups(a, red):
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    dark = (R > 70) & (R < 160) & (G < 50) & (B < 55) & (R - G > 45)
    reds = [b for b in _components(dark | red, 1, merge=1) if b[2] >= 3]
    yellow = (R > 220) & (G > 170) & (B < 70)
    return reds, [b for b in _components(yellow, 1, merge=1) if b[2] >= 5]


def _perceive(jpeg):
    a = _decode(jpeg)
    red, blue, green = _masks(a)
    life = bool(green[5:20, 3:23].sum() > 10)
    green[:23, :280] = False
    enemies = _merge(_components(red, 2), 45)
    bullets = _components(blue, 1, merge=1)
    greens = _components(green, 1, merge=2)
    ships = [b for b in greens if b[2] >= 6]
    reds, powerups = _boss_and_powerups(a, red)
    return enemies, bullets, ships, life, reds, powerups


def _match(now, before, dt, lo, hi, default):
    """Velocity per blob in `now` from its nearest neighbour in `before`."""
    out = []
    for x, y, n, w, h in now:
        best, v = None, default
        for px, py, *_ in before:
            d = math.hypot(x - px, y - py)
            if lo <= d <= hi and (best is None or d < best):
                best, v = d, ((x - px) / dt, (y - py) / dt)
        out.append((x, y, v[0] if v else None, v[1] if v else None, max(w, h)))
    return out


def _sim(pos, vel, plan):
    """Ship positions every 1/60 s under `plan` [(direction, seconds), ...]; game physics in screen px."""
    x, y = pos[0] / SCALE, pos[1] / SCALE
    vx, vy = vel[0] / SCALE / 60, vel[1] / SCALE / 60
    out = []
    for (dx, dy), secs in plan:
        for _ in range(int(round(secs * 60))):
            ax, ay = ACC * dx, ACC * dy
            sp = math.hypot(vx, vy)
            if sp > 0:
                ax -= DRAG * sp * vx
                ay -= DRAG * sp * vy
            vx, vy = vx + ax, vy + ay
            sp = math.hypot(vx, vy)
            if sp > VMAX:
                vx, vy = vx * VMAX / sp, vy * VMAX / sp
            if vx * vx + vy * vy < 0.5:
                vx = vy = 0.0
            x = min(max(x + vx, 50), 1920 - 50)
            y = min(max(y + vy, 50), 1080 - 50)
            out.append((x * SCALE, y * SCALE, vx * SCALE * 60, vy * SCALE * 60))
    return out


class Solver:
    def __init__(self):
        self.pos = (W / 2, H / 2)
        self.vel = (0.0, 0.0)
        self.cmd = (0, 0)
        self.no_life = 0
        self.turn = 0
        self.lost = 0
        self.home_x, self.powerups = HOME_X, []
        self.boss_hist = []
        self.boss_seen = 0
        self.boss_last = None
        self.boss_missing = 0
        self.yellow_hist = []

    def step(self, obs, tools):
        self.turn += 1
        enemies, bullets, ships, life, reds, powerups = _perceive(obs.image)
        self.now = obs.elapsed_s
        if not life:
            self.no_life += 1
            if self.no_life >= 2 and self.turn % 3 == 0:
                self.pos, self.vel, self.cmd = (W / 2, H / 2), (0.0, 0.0), (0, 0)
                self.boss_seen, self.boss_last, self.boss_hist = 0, None, []
                return Action("click", {"x": PLAY[0], "y": PLAY[1]})
            return Action("skip", {})
        self.no_life = 0


        near = [b for b in ships if math.hypot(b[0] - self.pos[0], b[1] - self.pos[1]) < 120]
        if self.lost <= 6 and near:
            ship = max(near, key=lambda b: b[2])
        else:
            ship = max((b for b in ships if b[2] >= 12), key=lambda b: b[2], default=None)
        if ship is not None:
            sx, sy = ship[0], ship[1]
            px, py = self.pos
            if math.hypot(sx - px, sy - py) > 150:
                self.vel = (0.0, 0.0)
            self.pos = (sx, sy)
            self.lost = 0
        else:
            self.lost += 1
            if self.lost > 6:
                self.pos, self.vel = RESPAWN, (0.0, 0.0)


        frames = obs.frames or []
        if len(frames) >= 2:
            a = _decode(frames[-2][1])
            red_b, blue_b, _ = _masks(a)
            bullets_v = _match(bullets, _components(blue_b, 1, merge=1), 0.05, 10, 70, None)
        else:
            bullets_v = [(x, y, None, None, max(w, h)) for x, y, n, w, h in bullets]
        bullets_v = [b if b[2] is not None else self._aimed(b) for b in bullets_v]
        if len(frames) >= 4:
            a = _decode(frames[0][1])
            red_b, _, _ = _masks(a)
            enemies_v = _match(enemies, _merge(_components(red_b, 2), 45), 0.15, 3, 60, (ENEMY_V, 0.0))
        else:
            enemies_v = [(x, y, ENEMY_V, 0.0, max(w, h)) for x, y, n, w, h in enemies]

        boss = self._find_boss(reds)
        if boss is not None:
            enemies_v = [e for e in enemies_v if math.hypot(e[0] - boss[0], e[1] - boss[1]) > BOSS_R]
            self.boss_hist = [h for h in self.boss_hist if obs.elapsed_s - h[0] < 12] + [(obs.elapsed_s, boss[0], boss[1])]
            bx, by, bvx, bvy = self._boss_predict(obs.elapsed_s)
            enemies_v.append((bx, by, bvx, bvy, 200))
        elif self.boss_last is None:
            self.boss_hist = []
        self.home_x = HOME_X if boss is None else min(max(HOME_X, boss[0] - BOSS_GAP), W / 2)
        self.powerups = self._still(powerups)
        cmd = self._choose(enemies_v, bullets_v)

        traj = _sim(self.pos, self.vel, [(self.cmd, TURN)])
        self.cmd = cmd
        self.pos, self.vel = (traj[-1][0], traj[-1][1]), (traj[-1][2], traj[-1][3])

        aim = self._aim(enemies_v, (traj[-1][0], traj[-1][1]))
        keys = DIRS[cmd]
        if DEBUG:
            if self.turn % (1 if os.environ.get("AC_DEBUG_ALL") else 5) == 0:
                open(f"{DEBUG}/{self.turn:05d}.jpg", "wb").write(obs.image)
            print(f"t={obs.elapsed_s:.1f} ship={ship and (int(ship[0]), int(ship[1]))} e={len(enemies)} "
                  f"b={len(bullets)} cmd={cmd} aim={int(aim[0]), int(aim[1])}", flush=True)
        return Action("sequence", {"steps": [{"keys": keys, "buttons": ["left"],
                                              "x": int(aim[0]), "y": int(aim[1]), "duration_ms": 0}]})

    def _find_boss(self, reds):
        """The boss's centre, from its look: a red part wider than any ship, on BOSS_SEEN turns
        running; once confirmed, all red near where it was (its two wings, or one tinted body)."""
        wide = [b for b in reds if b[3] >= BOSS_W and b[2] >= BOSS_CELLS]
        self.boss_seen = self.boss_seen + 1 if wide else 0
        if self.boss_last is None:
            if self.boss_seen < BOSS_SEEN:
                return None
            self.boss_last = max(wide, key=lambda b: b[2])[:2]
        near = [b for b in reds if math.hypot(b[0] - self.boss_last[0], b[1] - self.boss_last[1]) < BOSS_R]
        if not near:
            self.boss_missing += 1
            if self.boss_missing > 10:
                self.boss_last, self.boss_hist = None, []
            return None
        self.boss_missing = 0
        n = sum(b[2] for b in near)
        boss = (sum(b[0] * b[2] for b in near) / n, sum(b[1] * b[2] for b in near) / n, n, 200, 200)
        self.boss_last = boss[:2]
        return boss

    def _still(self, yellows):
        """Yellow blobs that have sat in the same place for POWERUP_TURNS turns: pickups."""
        self.yellow_hist = (self.yellow_hist + [yellows])[-POWERUP_TURNS:]
        if len(self.yellow_hist) < POWERUP_TURNS:
            return []
        return [p for p in yellows
                if all(any(math.hypot(p[0] - q[0], p[1] - q[1]) < 12 for q in past) for past in self.yellow_hist)]

    def _boss_predict(self, now):
        """Boss position and velocity now: x drifts as measured, y bobs on c + a sin(wt) + b cos(wt)."""
        hist = self.boss_hist
        x = hist[-1][1]
        recent = [h for h in hist if now - h[0] < 1.5]
        vx = 0.0
        if len(recent) >= 4 and recent[-1][0] > recent[0][0]:
            vx = (recent[-1][1] - recent[0][1]) / (recent[-1][0] - recent[0][0])
            vx = min(max(vx, 2 * ENEMY_V), 0.0) if abs(vx) > 30 else 0.0
        if len(hist) < 8:
            return x, hist[-1][2], vx, 0.0
        t = np.array([h[0] for h in hist])
        y = np.array([h[2] for h in hist])
        best = None
        for w in (0.54, 0.57, 0.6, 0.63, 0.66):
            A = np.stack([np.ones_like(t), np.sin(w * t), np.cos(w * t)], 1)
            coef, *_ = np.linalg.lstsq(A, y, rcond=None)
            res = float(((A @ coef - y) ** 2).sum())
            if best is None or res < best[0]:
                best = (res, w, coef)
        _, w, (c, a, b) = best
        py = c + a * math.sin(w * now) + b * math.cos(w * now)
        vy = w * (a * math.cos(w * now) - b * math.sin(w * now))
        return x, py, vx, vy

    def _aimed(self, b):
        """An unmatched enemy laser: assume it was fired at where we are."""
        x, y, _, _, size = b
        dx, dy = self.pos[0] - x, self.pos[1] - y
        n = math.hypot(dx, dy) or 1.0
        return (x, y, dx / n * BULLET_V, dy / n * BULLET_V, size)

    def _aim(self, enemies, me):
        best, target = None, None
        for x, y, vx, vy, size in enemies:

            x, y = x + vx * TURN, y + vy * TURN
            if x < me[0] - 40 or x > W + 20:
                continue
            d = math.hypot(x - me[0], y - me[1])
            if best is None or d < best:
                best, target = d, (x, y, vx, vy)
        if target is None:
            return (min(me[0] + 600, W - 50), me[1])
        x, y, vx, vy = target
        t = 0.0
        if self.boss_hist and len(self.boss_hist) >= 8 and best > 300 and abs(x - self.boss_hist[-1][1]) < 120:
            for _ in range(4):
                tx, ty, _, _ = self._boss_predict(self.now + TURN + t)
                t = math.hypot(tx - me[0], ty - me[1]) / BULLET_V
            tx, ty, _, _ = self._boss_predict(self.now + TURN + t)
        else:
            for _ in range(3):
                t = math.hypot(x + vx * t - me[0], y + vy * t - me[1]) / BULLET_V
            tx, ty = x + vx * t, y + vy * t

        dx, dy = tx - me[0], ty - me[1]
        n = math.hypot(dx, dy) or 1.0
        for r in (n, 300, 200, 120):
            ax, ay = me[0] + dx / n * r, me[1] + dy / n * r
            if LO <= ax <= HI_X and LO <= ay <= HI_Y:
                return (ax, ay)
        return (min(max(tx, LO), HI_X), min(max(ty, LO), HI_Y))

    def _choose(self, enemies, bullets):
        threats = []
        for x, y, vx, vy, size in bullets:
            threats.append((x, y, vx, vy, R_BULLET + R_SHIP, 6.0, 25.0, 0.0))
        for x, y, vx, vy, size in enemies:
            r = R_BOSS if size > 120 else R_ENEMY
            threats.append((x, y, vx, vy, r + R_SHIP, 10.0, 60.0, 0.0 if size > 120 else 1.0))
        best, choice = None, self.cmd
        for d in DIRS:
            costs = []
            for tail in ((d, 0.6), ((0, 0), 0.6)):
                traj = _sim(self.pos, self.vel, [(self.cmd, TURN), (d, TURN), tail])
                costs.append(self._cost(traj, threats))
            cost = min(costs)
            x, y = traj[11][0], traj[11][1]
            if self.powerups:
                px, py = min(self.powerups, key=lambda p: math.hypot(p[0] - x, p[1] - y))[:2]
                cost += 0.002 * math.hypot(px - x, py - y)
            else:
                cost += HOME_W * (abs(x - self.home_x) + 0.25 * abs(y - H / 2))
            if d != self.cmd:
                cost += 0.01
            if best is None or cost < best:
                best, choice = cost, d
        return choice

    @staticmethod
    def _cost(traj, threats):
        cost = 0.0
        for i in range(2, len(traj), 3):
            t = (i + 1) * DT
            x, y = traj[i][0], traj[i][1]
            w = 1.0 / (1.0 + 2.0 * t)
            edge = min(x - LO, HI_X - x, y - LO, HI_Y - y)
            if edge < 80:
                cost += 0.02 * w * (80 - edge) / 80
            far = i % 12 == 11
            for tx, ty, vx, vy, r, m0, mt, ship in threats:
                d = math.hypot(tx + vx * t - x, ty + vy * t - y) - r
                if far and ship:
                    cost += STANDOFF * w * math.exp(-max(d, 0.0) / STANDOFF_PX)
                d -= m0 + mt * t
                if d < 40:
                    cost += w * math.exp(-max(d, 0.0) / 12.0) * (3.0 if d < 0 else 1.0)
        return cost

```


## [Output] solvers/blarglike.py  (14816 bytes)

```
"""Blarglike: parse the 30x20 grid from pixels, plan a battery-aware tour of flowers and
batteries, then take the exit.

The game canvas (1024x704, 32 px tiles, map offset 32,32) is scaled to fit the
viewport height and centred. A move animates in 2 frames and presses every 2
frames all register, so each decision sends up to MAX_MOVES moves as one timed
program and skips until it has played out; the frame after it shows the settled
grid. Every move (a wall bump too) costs 1 battery, so battery, not time, limits
the run. Flowers ("enemies" in the code) step randomly after every player move;
walking into one collects it. The battery is read from the HUD; at 0, R restarts.
"""
from __future__ import annotations

import io
from collections import deque

import numpy as np
from PIL import Image

from gga.protocol import Action

COLS, ROWS = 30, 20
MAX_MOVES = 8
BATTERY_MAX = 50
BATTERY_GAIN = 5
FLOWER_GAIN = 10
RESERVE = 20
CHASE = 2
PURSUIT = 6
GLYPHS = {
    " ": "0000000000000000000000000000000000000000",
    "/": "0000000000000040300806010040200804010080",
    "0": "0000000000000001c0c823084210842108c32070",
    "1": "0000000000000001c0f00c0300c0300c0300c0fc",
    "2": "0000000000000001c0880300c020180c060301fc",
    "3": "0000000000000001e088030080c01803004430f0",
    "4": "0000000000000000603816058260987f0180603c",
    "5": "0000000000000003e080200803e08c01004031f0",
    "6": "0000000000000000f060300803e0cc2108433078",
    "7": "0000000000000003f00402008060100403008020",
    "8": "0000000000000001e08c2108c1c08c2108423078",
    "9": "0000000000000001c0882308c2307403008060e0",
    "|": "0000000000080200802008020080200802008020",
}
TEMPLATES = {ch: np.unpackbits(np.frombuffer(bytes.fromhex(h), np.uint8))[:160].reshape(16, 10).astype(bool)
             for ch, h in GLYPHS.items()}
KEYS = {(0, -1): "ArrowUp", (0, 1): "ArrowDown", (-1, 0): "ArrowLeft", (1, 0): "ArrowRight"}


class Grid:
    """Per-tile sample indices for the map rectangle found on screen."""

    def __init__(self, left, top, tile_w, tile_h, width, height):
        self.box = (left, top, tile_w, tile_h)
        k = np.linspace(0.12, 0.88, 12)
        xs = np.array([[left + (c + f) * tile_w for f in k] for c in range(COLS)])
        ys = np.array([[top + (r + f) * tile_h for f in k] for r in range(ROWS)])
        self.xi = np.clip(xs.round().astype(int), 0, width - 1)
        self.yi = np.clip(ys.round().astype(int), 0, height - 1)

    @classmethod
    def find(cls, rgb):
        """The map's 30x20 tiles from the frame: the rectangle of navy/blue pixels (map
        floors and walls; the canvas around it is black, the HUD text white), or None."""
        h, w, _ = rgb.shape
        r, b = rgb[..., 0].astype(np.int16), rgb[..., 2].astype(np.int16)
        mask = (b > 40) & (r < 160)
        cols = np.nonzero(mask.mean(0) > 0.5)[0]
        rows = np.nonzero(mask.mean(1) > 0.5)[0]
        if len(cols) < COLS * 4 or len(rows) < ROWS * 4:
            return None
        x0, x1, y0, y1 = cols[0], cols[-1] + 1, rows[0], rows[-1] + 1
        tw, th = (x1 - x0) / COLS, (y1 - y0) / ROWS
        if not 0.85 < tw / th < 1.15:
            return None
        return cls(x0, y0, tw, th, w, h)

    def parse(self, rgb):
        t = rgb[self.yi[:, None, :, None], self.xi[None, :, None, :]]
        t = t.reshape(ROWS, COLS, -1, 3).astype(np.int16)
        r, g, b = t[..., 0], t[..., 1], t[..., 2]
        n = t.shape[2]
        yel = ((r > 200) & (g > 180) & (b < 140)).sum(-1) / n
        red = (r > 180) & (g > 80) & (g < 170)
        nred = red.sum(-1) / n
        redb = np.where(red, b, 0).sum(-1) / np.maximum(red.sum(-1), 1)
        lite = ((b > 200) & (r > 130)).sum(-1) / n
        blue = (b > 130).sum(-1) / n
        grid = np.full((ROWS, COLS), ".")
        grid[blue > 0.3] = "#"
        grid[lite > 0.25] = "X"
        grid[(nred > 0.03) & (redb <= 100)] = "A"
        grid[(nred > 0.03) & (redb > 100)] = "E"
        player = None
        if yel.max() > 0.04:
            player = tuple(int(v) for v in np.unravel_index(yel.argmax(), yel.shape)[::-1])
            grid[player[1], player[0]] = "@"
        return grid, player


def read_hud(gray, box):
    """The HUD's "Battery: 40 / 50" as (40, 50), or None when it cannot be read.

    The text is drawn at canvas (10, 10) in 7 px cells, one map tile left of and above the
    map (the map sits at canvas (32, 32)); the glyph templates fit the 1600x1000 viewport's
    scale only, so other scales read nothing (the solver then estimates its battery)."""
    left, top, tw, th = box
    s = tw / 32
    if abs(s - 1000 / 704) > 0.02:
        return None
    cx, cy = left - 32 * s, top - 32 * s
    best = None
    for dy in (-1, 0, 1):
        for dx in (-2, -1, 0, 1, 2):
            y0 = int(round(cy + 10 * s)) - 8 + dy
            text, total = "", 0
            for i in range(9, 17):
                x0 = int(round(cx + (10 + 7 * i) * s)) - 3 + dx
                cell = gray[max(y0, 0):y0 + 16, max(x0, 0):x0 + 10] > 110
                if cell.shape != (16, 10):
                    return None
                ch, err = min(((c, int((t != cell).sum())) for c, t in TEMPLATES.items()), key=lambda e: e[1])
                text, total = text + ch, total + err
            if best is None or total < best[0]:
                best = (total, text)
    total, text = best
    if total > 8 * 10:
        return None
    parts = text.split("/")
    if len(parts) < 2 or not parts[0].strip().isdigit():
        return None
    top_part = parts[1].strip().split(" ")[0]
    return int(parts[0].strip()), (int(top_part) if top_part.isdigit() and len(top_part) >= 2 else None)


def bfs(grid, start):
    """Distances and parents over non-wall tiles; the exit is a goal, never passed through."""
    dist = {start: 0}
    parent = {}
    q = deque([start])
    while q:
        x, y = q.popleft()
        if grid[y, x] == "X" and (x, y) != start:
            continue
        for dx, dy in KEYS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < COLS and 0 <= ny < ROWS and grid[ny, nx] != "#" and (nx, ny) not in dist:
                dist[(nx, ny)] = dist[(x, y)] + 1
                parent[(nx, ny)] = (x, y)
                q.append((nx, ny))
    return dist, parent


def path_to(parent, start, goal):
    path = [goal]
    while path[-1] != start:
        path.append(parent[path[-1]])
    return path[::-1][1:]


def chase(grid, me, fl, depth=3):
    """The move that catches a wandering flower soonest in expectation.

    Expectimax over my move and the flower's reply: after each player move (a wall bump
    leaves the player in place) the flower steps uniformly to a free neighbouring floor
    tile, if it has one; moving into it catches it. Leaves are scored by the distance
    left, plus one when it is even (an even distance cannot close without a bump)."""
    dists = {}

    def d(a, b):
        if b not in dists:
            dists[b] = bfs(grid, b)[0]
        return dists[b].get(a, 99)

    def free(p, me):
        x, y = p
        return 0 <= x < COLS and 0 <= y < ROWS and grid[y, x] in ".@" and p != me

    def value(me, fl, depth):
        if depth == 0:
            h = d(me, fl)
            return h + (h % 2 == 0)
        best = None
        for dx, dy in KEYS:
            nxt = (me[0] + dx, me[1] + dy)
            if nxt == fl:
                return 1
            if not (0 <= nxt[0] < COLS and 0 <= nxt[1] < ROWS) or grid[nxt[1], nxt[0]] == "#":
                nxt = me
            elif grid[nxt[1], nxt[0]] == "X":
                continue
            moves = [(fl[0] + ex, fl[1] + ey) for ex, ey in KEYS if free((fl[0] + ex, fl[1] + ey), nxt)]
            v = 1 + sum(value(nxt, f, depth - 1) for f in moves or [fl]) / max(len(moves), 1)
            best = v if best is None else min(best, v)
        return best if best is not None else 99

    def score(k):
        dx, dy = k
        nxt = (me[0] + dx, me[1] + dy)
        if nxt == fl:
            return -1
        if not (0 <= nxt[0] < COLS and 0 <= nxt[1] < ROWS) or grid[nxt[1], nxt[0]] == "#":
            nxt = me
        elif grid[nxt[1], nxt[0]] == "X":
            return 999
        moves = [(fl[0] + ex, fl[1] + ey) for ex, ey in KEYS if free((fl[0] + ex, fl[1] + ey), nxt)]
        return sum(value(nxt, f, depth - 1) for f in moves or [fl]) / max(len(moves), 1)

    return min(KEYS, key=score)


class Solver:
    def __init__(self):
        self.grid = None
        self.candidate = None
        self.turn = 0
        self.idle = 0
        self.battery = None
        self.bmax = BATTERY_MAX
        self.gap = 1
        self.sent = None
        self.stalls = 0

    def step(self, obs, tools):
        self.turn += 1
        if self.turn == 1:
            return Action("press_key", {"key": "Space"})
        if obs.program_left_s > 0.05:
            return Action("skip", {})
        img = Image.open(io.BytesIO(obs.image))
        rgb = np.asarray(img.convert("RGB"))
        if self.grid is None:
            found = Grid.find(rgb)
            if found and self.candidate and all(abs(a - b) <= 1 for a, b in zip(found.box, self.candidate.box)):
                self.grid = found
            self.candidate = found
            if self.grid is None:
                return self._idle(None)
        hud = read_hud(np.asarray(img.convert("L")), self.grid.box)
        if hud:
            self.battery = hud[0]
            self.bmax = hud[1] or self.bmax
        grid, player = self.grid.parse(rgb)
        self._check(player)
        if player is None or self.battery == 0 or (hud is None and self.stalls >= 3):
            return self._idle(hud)
        b = self.battery if self.battery is not None else self.bmax
        moves = self._plan(grid, player, b)
        if not moves:
            return self._idle(hud)
        self.idle = 0
        end, moved = player, False
        for dx, dy in moves:
            nxt = (end[0] + dx, end[1] + dy)
            if not (0 <= nxt[0] < COLS and 0 <= nxt[1] < ROWS) or grid[nxt[1], nxt[0]] in "#E":
                break
            end, moved = nxt, True
        self.sent = (player, end, moved)
        if hud is None and self.battery is not None:
            self.battery = max(self.battery - len(moves), 0)
        steps = []
        for dx, dy in moves:
            steps.append({"keys": [KEYS[(dx, dy)]], "duration_frames": 1})
            steps.append({"keys": [], "duration_frames": self.gap})
        steps.append({"keys": [], "duration_frames": 0})
        return Action("sequence", {"steps": steps}, {"battery": b, "player": list(player), "gap": self.gap})

    def _check(self, player):
        """Compare where the last program should have left the player with where it is: still
        at the start means its presses were dropped (press slower) or the run is over."""
        if self.sent is None:
            return
        start, end, moved = self.sent
        self.sent = None
        if player == start and moved:
            self.stalls += 1
            if self.stalls >= 2:
                self.gap = min(self.gap + 1, 4)
        elif player is not None:
            self.stalls = 0

    def _idle(self, hud):
        """The title screen ("any key"), a finished run (R restarts it) or a transition."""
        self.idle += 1
        if self.idle % 5 == 1 and self.turn > 2:
            over = self.battery == 0 or self.stalls >= 3
            if over and self.idle > 1:
                self.stalls = 0
                self.battery = None
            return Action("press_key", {"key": "r" if over else "Space"})
        return Action("skip", {})

    def _plan(self, grid, player, b):
        dist, parent = bfs(grid, player)
        exits = [p for p in dist if grid[p[1], p[0]] == "X"]
        items = [p for p in dist if grid[p[1], p[0]] in "EA"]
        if not exits and not items:
            return []
        goal = self._tour(grid, player, b, dist, items, min(exits, key=dist.get) if exits else None)
        flower = grid[goal[1], goal[0]] == "E"
        if flower and dist[goal] <= PURSUIT:
            return [chase(grid, player, goal)]
        path = path_to(parent, player, goal)
        n = max(1, dist[goal] - 3) if flower else MAX_MOVES
        moves = []
        prev = player
        for p in path[:n]:
            moves.append((p[0] - prev[0], p[1] - prev[1]))
            prev = p
        return moves

    @staticmethod
    def _walls_near(grid, x, y):
        return sum(not (0 <= x + dx < COLS and 0 <= y + dy < ROWS) or grid[y + dy, x + dx] == "#"
                   for dx, dy in KEYS)

    def _tour(self, grid, player, b, dist, items, ex):
        """The first item of the best order to visit a subset of items and then the exit.

        Plans are ranked by (battery left at the exit capped at RESERVE, flowers taken, battery
        left): keep enough charge for the next floor, then take every flower that fits."""
        n = len(items)
        flower = [grid[p[1], p[0]] == "E" for p in items]

        extra = [(1 + CHASE) if flower[i] and dist[p] % 2 == 0 else (CHASE if flower[i] else 0)
                 for i, p in enumerate(items)]
        from_item = [bfs(grid, p)[0] for p in items]
        big = 10 ** 6

        def d(a, j):
            src = dist if a < 0 else from_item[a]
            return src.get(items[j], big) + extra[j]

        def collect(h, k, j):
            h -= k - 1
            if h <= 0:
                return None
            g = FLOWER_GAIN if flower[j] else BATTERY_GAIN
            return (self.bmax if h + g >= self.bmax else h + g + 1) - 1

        best = {}
        frontier = {(0, -1): b}
        first = {(0, -1): None}
        plans = []
        while frontier:
            nxt = {}
            for (mask, last), h in frontier.items():
                end = (dist if last < 0 else from_item[last]).get(ex, big) if ex else big
                nf = sum(flower[i] for i in range(n) if mask >> i & 1)
                left = h - end
                if left >= 1:
                    plans.append(((min(left, RESERVE), nf, left), first[(mask, last)]))
                else:
                    plans.append(((left - big, nf, 0), first[(mask, last)]))
                for j in range(n):
                    if mask >> j & 1:
                        continue
                    h2 = collect(h, d(last, j), j)
                    if h2 is None:
                        continue
                    key = (mask | 1 << j, j)
                    if h2 > nxt.get(key, -1) and h2 > best.get(key, -1):
                        nxt[key] = best[key] = h2
                        first[key] = first[(mask, last)] if last >= 0 else j
            frontier = nxt
        _, j = max(plans, key=lambda e: e[0])
        if j is None:
            return ex if ex else min(items, key=dist.get)
        return items[j]

```


## [Output] solvers/cavebots.py  (17683 bytes)

```
"""Cavebots: seal the Core into a dug pocket behind a barricade so mutants can never reach it.

The game (quasilyte/cavebots-game, Ebitengine) scores how long the Core survives. Mutants path with
A* over the 32 px cave grid; buildings block their cell. So the Core digs a short pocket off a flat
("hard") cell next to the starting tunnel, walks to its far end, and a barricade built on the flat
cell cuts the pocket off. Attackers then stop at the reachable cell closest to the Core, which the
pocket keeps two cells away with rock in between (no melee reach, no line of fire).

Screen geometry (1600x900 viewport, 960x540 world camera, so 5/3 px per world px): the camera
centres on the spawn cell, so world x 768 is screen x 0 and the tunnel row is found from pixels.
The 4 iron that pays for the barricade lies next to the Core; the harvester bot that carries it is
always the first cell the game revealed below the tunnel, found by replaying the reveal order.
"""
from __future__ import annotations

import io
import os

import numpy as np
from PIL import Image

from gga.protocol import Action

SCALE = 5 / 3
CELL = 32 * SCALE
CAM_X = 768
NEUTRAL = (1200, 150)
TUNNEL = list(range(39, 31, -1))


KINDS = {
    "hidden": (47, 52, 74), "base": (96, 104, 149), "weak": (83, 89, 123),
    "iron": (151, 146, 167), "unit": (87, 126, 94), "flat": (67, 55, 122),
    "rocky": (120, 83, 90), "mud": (40, 40, 71), "hard": (63, 57, 98), "hard": (63, 57, 98), "outer": (130, 125, 119), "grass": (2, 80, 2),
}
MOUNTAIN = {"hidden", "base", "weak", "iron", "unit", "flat", "rocky"}
SAFE_UNTIL = 48.0

LOG = os.environ.get("CAVEBOTS_LOG")
DUMP = os.environ.get("CAVEBOTS_DUMP")
DUMP = os.environ.get("CAVEBOTS_DUMP")


def cell_xy(cx, cy, ytop, r):
    """Screen centre of grid cell (cx, cy) given the tunnel row r's top screen y."""
    return int((cx * 32 + 16 - CAM_X) * SCALE), int(ytop + (cy - r + 0.5) * CELL)


class Solver:
    def __init__(self):
        self.t0 = None
        self.battle_since = None
        self.plan = None
        self.step_i = 0
        self.wait_until = 0.0
        self.last_try = -99.0
        self.seal_cell = None
        self.last_seal = -99.0
        self.confirm = 0
        self.stood = False
        self.presses = 0
        self.branch, self.dug_branch, self.burst_since, self.down, self.fled = None, 0, None, 0, False
        self.battles = 0
        self.scene = None


    def log(self, t, msg):
        if LOG:
            with open(LOG, "a") as f:
                f.write(f"{t:7.2f} {msg}\n")

    @staticmethod
    def detect_scene(im):
        grass = im[60:780:60, 1000:1580:60].reshape(-1, 3)
        if (np.mean((grass[:, 1] > 60) & (grass[:, 0] < 40)) > 0.5):
            return "battle"
        def cyan(y0, y1):
            band = im[y0:y1, 600:1000].reshape(-1, 3)
            return np.mean((band[:, 2] > 150) & (band[:, 0] < 150))
        if cyan(250, 300) > 0.01:
            return "results"
        if cyan(110, 170) > 0.01:
            return "menu"
        if cyan(70, 125) > 0.01:
            return "settings"
        return "other"

    def cell_mean(self, im, cx, cy):
        x, y = cell_xy(cx, cy, self.ytop, self.r)
        return im[y - 15:y + 15, x - 15:x + 15].reshape(-1, 3).mean(0)

    def classify(self, im, cx, cy):
        c = self.cell_mean(im, cx, cy)
        return min(KINDS, key=lambda k: float(np.sum((c - np.array(KINDS[k])) ** 2)))

    def find_tunnel(self, im):
        """Top screen y of the tunnel row: the gap in the beige outer column (cell x 39)."""
        x = int((39 * 32 + 16 - CAM_X) * SCALE)
        col = im[:800, x - 10:x + 10].mean(1)
        beige = (np.abs(col - np.array(KINDS["outer"])).sum(1) < 60)
        gap = np.where(~beige)[0]
        if len(gap) < 30:
            return None

        runs = np.split(gap, np.where(np.diff(gap) > 1)[0] + 1)
        run = max(runs, key=len)
        centre = (run[0] + run[-1]) / 2
        return centre - CELL / 2


    def infer_harvester(self, kinds, r):
        """Replay the game's reveal order (randIterate over the tunnel) to find the seq-0 cell.
        Fixed loot: seq 0 harvester, 3 flat, 6 iron, 8 patrol, 11 generator bot."""
        need = {0: "unit", 3: "flat", 6: "iron", 8: "unit", 11: "unit"}
        found = set()
        for start in range(8):
            for inc in (True, False):
                seen, order, i = set(), [], start
                for _ in range(8):
                    x = TUNNEL[i]
                    for c in ((x + 1, r), (x, r + 1), (x - 1, r), (x, r - 1)):
                        if c in kinds and c not in seen:
                            seen.add(c)
                            order.append(c)
                    i = (i + 1) % 8 if inc else (i - 1) % 8
                if all(s < len(order) and kinds[order[s]] == k for s, k in need.items()):
                    found.add((order[0], order[6]))
        return found

    def make_plan(self, im):
        r = self.r
        kinds = {}
        for x in range(32, 39):
            for dy in (-1, 1):
                kinds[(x, r + dy)] = self.classify(im, x, r + dy)
        kinds[(31, r)] = self.classify(im, 31, r)
        found = self.infer_harvester(kinds, r)
        if len(found) == 1:
            (h, _), = found
            harv = {h}
            options = [{h}, set()]
        else:
            harv = {c for c, k in kinds.items() if k == "unit" and c[1] != r}
            options = [harv, set()]
        flats = [c for c, k in kinds.items() if k == "flat"]
        best = None

        for hs in options:
            for f in flats:
                plan = self.plan_pocket(f, hs, kinds)
                if plan and (best is None or plan[0] < best[0]):
                    best = plan
            if best:
                break
        self.log(0, f"r={r} kinds={kinds} harv={harv} flats={flats} best={best}")
        if best is None:
            return None
        cost, steps, f = best
        return steps

    def plan_pocket(self, f, harv, kinds):
        """BFS a pocket from flat cell f through rock to a resting cell P for the Core.

        Attack orders aim at the Core's position, 40% of the time offset by up to 64 px (2 cells).
        The A* then stops at the reachable cell nearest that target, so for every target within
        2 cells of P the nearest reachable cells must sit 2+ cells from both P and the plug f."""
        r = self.r
        if any(max(abs(h[0] - f[0]), abs(h[1] - f[1])) <= 1 for h in harv):
            return None
        open_ = {(x, r) for x in range(32, 40)} | set(harv)

        def reachable(c):
            return c in open_ or c[0] >= 40

        def ok_cell(c):
            x, y = c
            if not (1 <= x <= 38 and r - 8 <= y <= r + 8) or c == f or reachable(c):
                return False
            return not any(reachable((x + dx, y + dy)) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))

        def cheb(a, b):
            return max(abs(a[0] - b[0]), abs(a[1] - b[1]))

        cands = [(x, y) for x in range(28, 44) for y in range(r - 11, r + 12) if reachable((x, y))]

        def nearest(p):
            d = min(abs(x - p[0]) + abs(y - p[1]) for x, y in cands)
            return [c for c in cands if abs(c[0] - p[0]) + abs(c[1] - p[1]) == d]


        clear = {c for c in cands if c[0] >= 40}
        todo = list(clear)
        while todo:
            x, y = todo.pop()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in open_ and n not in clear and cheb(n, f) >= 2:
                    clear.add(n)
                    todo.append(n)

        def safe(p):
            if any(cheb(n, p) < 2 for n in nearest(p)):
                return False
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    if any(n not in clear for n in nearest((p[0] + dx, p[1] + dy))):
                        return False
            return True

        start = [c for c in ((f[0] + 1, f[1]), (f[0] - 1, f[1]), (f[0], f[1] + 1), (f[0], f[1] - 1))
                 if ok_cell(c)]
        prev = {c: None for c in start}
        frontier = list(start)
        best = None
        while frontier and best is None:
            nxt = []
            for c in frontier:
                if safe(c):
                    path = []
                    p = c
                    while p is not None:
                        path.append(p)
                        p = prev[p]
                    path.reverse()
                    if len(path) >= 2 and (best is None or len(path) < len(best)):
                        best = path
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    n = (c[0] + dx, c[1] + dy)
                    if n not in prev and ok_cell(n):
                        prev[n] = c
                        nxt.append(n)
            frontier = nxt
        if best is None:
            return None
        path = best
        steps = [("dig", h) for h in sorted(harv, key=lambda h: (kinds.get(h) != "unit", abs(h[0] - 36)))]
        steps += [("dig", f), ("dig", path[0]), ("dig", path[1]), ("seal", f)]
        steps += [("dig", c) for c in path[2:]] + [("move", path[-1])]
        return len(harv) + 1 + len(path), steps, f


    def click(self, x, y, button="left"):
        nx, ny = NEUTRAL
        return Action("sequence", {"steps": [
            {"x": x, "y": y, "duration_frames": 1},
            {"x": x, "y": y, "buttons": [button], "duration_frames": 2},
            {"x": x, "y": y, "duration_frames": 1},
            {"x": nx, "y": ny, "duration_frames": 0},
        ]})

    def press_at(self, x, y, key):
        nx, ny = NEUTRAL
        return Action("sequence", {"steps": [
            {"x": x, "y": y, "duration_frames": 2},
            {"x": x, "y": y, "keys": [key], "duration_frames": 2},
            {"x": x, "y": y, "duration_frames": 1},
            {"x": nx, "y": ny, "duration_frames": 0},
        ]})

    def walled(self, im, c):
        """A barricade's bright outline covers ~40% of its cell; a bare flat cell has none."""
        x, y = cell_xy(c[0], c[1], self.ytop, self.r)
        a = im[y - 18:y + 18, x - 18:x + 18].reshape(-1, 3).astype(int)
        return float(np.mean(a.sum(1) > 350)) > 0.25

    def branch_cells(self):
        """A 1-wide serpentine off the Core's resting cell R = (38, row): along R's row, then rows 2 and
        4 cells toward the tunnel, between columns 26 and 36, cut at the first cell that would touch
        open ground other than its predecessor or come within 2 cells of anything mutants reach."""
        kind, rest = self.plan[-1]
        if kind != "move" or rest[0] != 38:
            return []
        r, y0 = self.r, rest[1]
        s = 1 if y0 > r else -1
        rows = [y0, y0 - 2 * s, y0 - 4 * s]
        cells = [(37, y0)]
        for i, y in enumerate(rows):
            xs = range(36, 25, -1) if i % 2 == 0 else range(26, 37)
            cells += [(x, y) for x in xs]
            if i + 1 < len(rows):
                cells.append((cells[-1][0], y - s))
        digs = {c for k, c in self.plan if k == "dig"}
        open_ = {(x, r) for x in range(32, 40)} | digs
        reach = {(x, r) for x in range(32, 40)} | {c for c in digs if abs(c[1] - r) <= 1 and c != self.seal_cell}
        out, prev = [], rest
        for c in cells:
            nbrs = [(c[0] + dx, c[1] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            x, y = cell_xy(c[0], c[1], self.ytop, r)
            if (c in open_ or not (40 <= y <= 770 and x >= 40)
                    or any(n in open_ and n != prev for n in nbrs)
                    or min(max(abs(c[0] - q[0]), abs(c[1] - q[1])) for q in reach) < 2
                    or max(abs(c[0] - self.seal_cell[0]), abs(c[1] - self.seal_cell[1])) < 2):
                break
            out.append(c)
            open_.add(c)
            prev = c
        return out

    def extend(self, im, t):
        """After sealing, until SAFE_UNTIL: dig a retreat branch while energy lasts, then return to R
        (attacks aim where the Core is, and R's nearest reachable cell is the grass). When the plug
        falls, run to the branch's far end: mutants must then walk the whole branch."""
        if self.branch is None:
            self.branch = self.branch_cells()
            self.dug_branch = 0
            self.log(t, f"branch {len(self.branch)} cells: {self.branch[:3]}...")
        if not self.branch:
            return Action("skip", {})
        rest = self.plan[-1][1]
        walled = self.walled(im, self.seal_cell)
        self.down = 0 if walled else self.down + 1
        if self.stood and self.down >= 10 and self.dug_branch and not self.fled:
            self.fled = True
            end = self.branch[self.dug_branch - 1]
            self.log(t, f"plug down: fleeing to {end}")
            self.burst_since, self.last_try, self.confirm = t, t, 0
            x, y = cell_xy(end[0], end[1], self.ytop, self.r)
            return self.click(x, y, "right")

        early = t - self.battle_since < SAFE_UNTIL or self.fled
        if self.burst_since is None:
            if early and self.dug_branch < len(self.branch):
                self.burst_since, self.last_try, self.confirm = t, -99.0, 0
            return Action("skip", {})
        if self.dug_branch >= len(self.branch):
            return Action("skip", {})
        c = self.branch[self.dug_branch]
        k = self.classify(im, *c)
        self.confirm = self.confirm + 1 if k not in MOUNTAIN and t - self.last_seal > 2.0 else 0
        if self.confirm >= 3:
            self.confirm = 0
            self.dug_branch += 1
            self.log(t, f"branch dug {c} -> {k} ({self.dug_branch}/{len(self.branch)})")
            self.last_try = -99.0
            if self.dug_branch < len(self.branch):
                return Action("skip", {})
        elif early and (self.last_try < 0 or t - self.last_try < 4.0 or self.fled):
            if self.last_try < 0 or (self.fled and t - self.last_try > 3.0):
                self.last_try = t
                x, y = cell_xy(c[0], c[1], self.ytop, self.r)
                return self.click(x, y)
            return Action("skip", {})
        if self.fled:
            return Action("skip", {})

        self.burst_since = None
        x, y = cell_xy(rest[0], rest[1], self.ytop, self.r)
        return self.click(x, y, "right")

    def step(self, obs, tools):
        t = obs.elapsed_s
        im = np.asarray(Image.open(io.BytesIO(obs.image)).convert("RGB"))
        scene = self.detect_scene(im)
        if DUMP and int(t * 5) % 10 == 0:
            Image.fromarray(im).save(f"{DUMP}/t{t:06.1f}.jpg")
        if scene != self.scene:
            self.log(t, f"scene {scene}")
            self.scene = scene
        if scene != "battle":
            self.battle_since = None
            if t < self.wait_until:
                return Action("skip", {})
            self.wait_until = t + 1.0
            if scene == "results":
                return self.click(800, 595)
            if scene == "menu":
                return self.click(800, 335)
            if scene == "settings":
                return self.click(800, 770)
            return Action("skip", {})

        if self.battle_since is None:
            self.battle_since = t
            self.plan, self.step_i, self.seal_cell, self.last_seal = None, 0, None, -99.0
            self.stood, self.presses = False, 0
            self.branch, self.dug_branch, self.burst_since, self.down, self.fled = None, 0, None, 0, False
            self.battles += 1
            self.log(t, f"battle {self.battles} starts")
        if t - self.battle_since < 0.6:
            return Action("skip", {})
        if self.plan is None:
            ytop = self.find_tunnel(im)
            if ytop is None:
                return Action("skip", {})
            self.ytop = ytop
            self.r = 0
            self.plan = self.make_plan(im) or []
            self.log(t, f"plan {self.plan}")


        if self.seal_cell and self.walled(im, self.seal_cell):
            self.stood = True
        elif self.seal_cell and t - self.last_seal > 2.5 and not self.fled:
            self.last_seal = t
            sx, sy = cell_xy(self.seal_cell[0], self.seal_cell[1], self.ytop, self.r)


            self.presses += 1
            key = "q" if self.stood and self.presses % 2 == 0 else "w"
            return self.press_at(sx, sy, key)
        if self.step_i >= len(self.plan):
            return self.extend(im, t)

        kind, c = self.plan[self.step_i]
        if kind == "seal":
            self.seal_cell = c
            self.log(t, f"sealing {c}")
            self.step_i += 1
            return self.step(obs, tools)
        x, y = cell_xy(c[0], c[1], self.ytop, self.r)
        if kind == "dig":
            k = self.classify(im, *c)


            self.confirm = self.confirm + 1 if k not in MOUNTAIN and t - self.last_seal > 2.0 else 0
            if self.confirm >= 3:
                self.confirm = 0
                self.log(t, f"dug {c} -> {k}")
                self.step_i += 1
                self.last_try = -99
                return self.step(obs, tools) if self.step_i < len(self.plan) else Action("skip", {})
            if t - self.last_try > 2.0:
                self.last_try = t
                return self.click(x, y)
            return Action("skip", {})
        if kind == "move":
            if self.last_try < 0:
                self.last_try = t
                return self.click(x, y, "right")
            if t - self.last_try > 2.0:
                self.step_i += 1
                self.last_try = -99
            return Action("skip", {})
        return Action("skip", {})

```


## [Output] solvers/dispatch.py  (2361 bytes)

```
"""Plays the sample games with their scripted solvers and every other game with `fallback`."""
from __future__ import annotations

import importlib

from gga.protocol import Action, Observation, ToolSpec

SOLVERS = {
    "asteroid_capitalist": "solvers.asteroid_capitalist",
    "blarglike": "solvers.blarglike",
    "cavebots": "solvers.cavebots",
    "off_line": "solvers.off_line",
}

BRIEFS = {
    "asteroid_capitalist": "Fly home through a lawless solar system",
    "blarglike": "Traverse a turn-based dungeon, gathering nutrients",
    "cavebots": "Dig out from your Core's tunnel",
    "off_line": "Stay on the green line to preserve health",
}
RESTARTS = ("reload", "relaunch")


def game_of(obs: Observation) -> str | None:
    """The sample game this observation is from, or None for any other game."""
    game_id = obs.info.get("game_id")
    if game_id in SOLVERS:
        return game_id
    description = obs.info.get("description") or ""
    return next((g for g, brief in BRIEFS.items() if description.startswith(brief)), None)


class Agent:
    def __init__(self, fallback=None) -> None:


        self.fallback = fallback
        self.last_elapsed = float("inf")
        self.solver = None

    def _new_solver(self, obs: Observation):
        name = SOLVERS.get(game_of(obs))
        if name is None:
            return self.fallback or importlib.import_module("solvers.generic").Solver()
        try:
            return importlib.import_module(name).Solver()
        except Exception as e:
            print(f"solver {name} failed to load: {e!r}", flush=True)
            return self.fallback or importlib.import_module("solvers.generic").Solver()

    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        restarted = any(d.get("code") in RESTARTS for d in (obs.last_action or {}).get("dropped", []))
        new_game = (self.solver is None or obs.elapsed_s < self.last_elapsed
                    or (obs.elapsed_s == self.last_elapsed and not obs.last_action))
        if new_game or (restarted and self.solver is not self.fallback):
            self.solver = self._new_solver(obs)
        self.last_elapsed = obs.elapsed_s
        try:
            return self.solver.step(obs, tools)
        except Exception as e:
            print(f"solver step failed: {e!r}", flush=True)
            return Action("skip", {})

```


## [Output] solvers/generic.py  (633 bytes)

```
"""Fallback for unseen games: the starter template's opener, then hold right."""
from gga.protocol import Action

OPENING = ("Space", "Enter", "click")


class Solver:
    def __init__(self):
        self.turn = 0

    def step(self, obs, tools):
        self.turn += 1
        if self.turn <= len(OPENING):
            opener = OPENING[self.turn - 1]
            if opener == "click":
                return Action("click", {"x": obs.info["width"] // 2, "y": obs.info["height"] // 2})
            return Action("press_key", {"key": opener})
        return Action("sequence", {"steps": [{"keys": ["ArrowRight"], "duration_ms": 0}]})

```


## [Output] solvers/off_line.py  (15648 bytes)

```
"""Off Line: stay on the line, dodge orange squares, collect blue ones.

Rules from the game's source: a 512x512 canvas, a 32 px player moving 4 px a
game tick per held arrow, a 5 px line, squares falling speed px a tick
(truncated to whole px) with speed = 4 * 1.0001**ticks since the attempt
began. When and where is perceived, not assumed: the canvas and the line from
the pixels, the attempt's start from where the Space press landed
(last_action), game ticks per frame from the player's measured step, and the
delay until a reply lands from last_action. The speed rule predicts the
squares' fall and is checked every turn against their fall measured between
obs.frames: after consistent disagreement it is re-anchored (its tick count
inverted from the measured speed), or replaced by the measurement if nothing
fits. Each decision detects the squares and the player, then plans the next
frames by dynamic programming over a lattice of player positions one step
apart, scoring health lost (squares: 1 a tick, off the line: 0.2 a tick),
score lost off the line and health gained from blue squares.
"""
from __future__ import annotations

import io
from collections import deque

import numpy as np
from PIL import Image

from gga.protocol import Action

W = 512
PLAYER = 32
PLAYER_TICK = 4
LINE_HW = 2.5
SPEED0, GROWTH = 4.0, 1.0001
MISMATCHES = 3
NAVAJO = (255, 222, 173)
HORIZON = 24
REACH = 16

ACTIONS = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]
KEYS = {(-1, 0): ["ArrowLeft"], (1, 0): ["ArrowRight"], (0, -1): ["ArrowUp"], (0, 1): ["ArrowDown"], (0, 0): []}


def components(mask: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Bounding boxes (x0, y0, x1, y1), exclusive ends, of 4-connected blobs."""
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    boxes = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        seen[y, x] = True
        q = deque([(y, x)])
        x0 = x1 = x
        y0 = y1 = y
        while q:
            cy, cx = q.popleft()
            x0, x1, y0, y1 = min(x0, cx), max(x1, cx), min(y0, cy), max(y1, cy)
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        boxes.append((x0, y0, x1 + 1, y1 + 1))
    return boxes


def decode(jpeg: bytes) -> np.ndarray:
    return np.asarray(Image.open(io.BytesIO(jpeg)).convert("RGB"), dtype=np.int16)


def orange_boxes(c: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Orange squares in a W x W canvas crop, canvas px."""
    s = c[::2, ::2]
    r2, g2, b2 = s[..., 0], s[..., 1], s[..., 2]
    orange = (r2 > 200) & (g2 > 125) & (g2 < 205) & (b2 < 100)
    return [(2 * x0, 2 * y0, 2 * x1, 2 * y1) for x0, y0, x1, y1 in components(orange)
            if (x1 - x0) >= 6]


class Solver:
    def __init__(self):
        self.start_frame = None
        self.space_frame = -999
        self.plan = {}
        self.player = None
        self.ticks = 3.0
        self.steps_seen = []
        self.gap = 4
        self.sent_frame = None
        self.prev = None
        self.space_land = None
        self.tick0 = 0.0
        self.mismatch = 0
        self.anchors = 0
        self.measured = None
        self.rule_ok = True
        self.canvas = None
        self.line_cx = 256.0

    @property
    def step_px(self):
        return PLAYER_TICK * self.ticks

    def find_canvas(self, img):
        nav = ((np.abs(img[..., 0] - NAVAJO[0]) < 14) & (np.abs(img[..., 1] - NAVAJO[1]) < 14)
               & (np.abs(img[..., 2] - NAVAJO[2]) < 18))
        cols, rows = np.nonzero(nav.any(axis=0))[0], np.nonzero(nav.any(axis=1))[0]
        if len(cols) < 64 or len(rows) < 64:
            return self.canvas
        return int(cols[0]), int(rows[0]), int(max(cols[-1] + 1 - cols[0], rows[-1] + 1 - rows[0]))

    def crop(self, img):
        """The canvas, resampled to W x W canvas px (nearest pixel) if it is drawn scaled."""
        x0, y0, size = self.canvas
        c = img[y0:y0 + W, x0:x0 + W]
        if abs(size - W) <= 2 and c.shape[:2] == (W, W):
            return c
        idx = (np.arange(W) * size / W).astype(int)
        return img[np.clip(y0 + idx, 0, img.shape[0] - 1)][:, np.clip(x0 + idx, 0, img.shape[1] - 1)]


    def perceive(self, img):
        c = self.crop(img)
        green = (c[..., 1] > 170) & (c[..., 0] > 110) & (c[..., 0] < 200) & (c[..., 2] < 110)
        slate = (c[..., 2] > 170) & (c[..., 0] < 140) & (c[..., 1] < 120)
        line_cols = (green | slate).mean(axis=0)
        hits = np.nonzero(line_cols > 0.5)[0]
        playing = len(hits) > 0
        if playing:
            self.line_cx = float(hits.mean() + 0.5)
        s = c[::2, ::2]
        r2, g2, b2 = s[..., 0], s[..., 1], s[..., 2]
        blue = (b2 > 190) & (r2 < 110) & (g2 > 100) & (g2 < 190)
        slatep = (b2 > 170) & (r2 > 70) & (r2 < 140) & (g2 > 60) & (g2 < 120)
        black = (r2 < 70) & (g2 < 70) & (b2 < 70)
        obstacles = orange_boxes(c)
        body = blue | slatep | black
        lc = int(self.line_cx) // 2
        body[:, lc - 2:lc + 2] = False
        body[:32, :100] = False
        boxes = components(body)
        player = None
        big = [bx for bx in boxes if (bx[3] - bx[1]) >= 11]

        if big:
            merged = []
            for bx in sorted(big):
                if merged and bx[0] - merged[-1][2] <= 6 and bx[1] < merged[-1][3] and bx[3] > merged[-1][1]:
                    m = merged[-1]
                    merged[-1] = (min(m[0], bx[0]), min(m[1], bx[1]), max(m[2], bx[2]), max(m[3], bx[3]))
                else:
                    merged.append(bx)
            cands = [m for m in merged if 12 <= m[2] - m[0] <= 22 and 12 <= m[3] - m[1] <= 22]
            if cands:
                if self.player is not None:
                    px, py = self.player
                    m = min(cands, key=lambda m: abs(m[0] + m[2] - 16 - px) + abs(m[1] + m[3] - 16 - py))
                else:
                    m = max(cands, key=lambda m: m[3])
                cx, cy = (m[0] + m[2]), (m[1] + m[3])
                player = (cx - 16.0, cy - 16.0)
                inner_rows = (blue | slatep)[m[1]:m[3], m[0]:m[2]].any(axis=1).sum() * 2
                self.health = float(min(32, inner_rows))
        potions = []
        for x0, y0, x1, y1 in components(blue):
            w_, h_ = x1 - x0, y1 - y0
            if 6 <= w_ <= 10 and h_ <= 10 and not (y0 < 30 and x0 < 100):
                bx = (2 * x0, 2 * y0, 2 * x1, 2 * y1)
                if player is None or not (bx[0] >= player[0] - 4 and bx[2] <= player[0] + 36
                                          and bx[1] >= player[1] - 4 and bx[3] <= player[1] + 36):
                    potions.append(bx)
        return playing, player, obstacles, potions


    def measure_fall(self, obs, obstacles):
        """The squares' fall per frame: the same squares (same columns) in the oldest of obs.frames."""
        fps = obs.info.get("fps", 20)
        if len(obs.frames) < 2 or not obstacles:
            return None
        (t0, jpeg), t1 = obs.frames[0], obs.frames[-1][0]
        dt = (t1 - t0) * fps
        if dt < 0.5:
            return None
        before = orange_boxes(self.crop(decode(jpeg)))
        shifts = []
        for a in obstacles:
            best = None
            for b in before:
                if abs(a[0] - b[0]) > 2 or abs(a[2] - b[2]) > 2:
                    continue
                if a[3] < W - 2 and b[3] < W - 2:
                    d = a[3] - b[3]
                elif a[1] > 0 and b[1] > 0:
                    d = a[1] - b[1]
                else:
                    continue
                if d >= -1 and (best is None or d < best):
                    best = d
            if best is not None:
                shifts.append(best)
        if not shifts:
            return None
        return max(0.0, float(np.median(shifts))) / dt

    def learn(self, obs, f, player):
        """The landing delay of our last reply, and ticks per frame from the player's step."""
        la = obs.last_action or {}
        if self.sent_frame is not None and la.get("tool") == "sequence" and la.get("ok") and la.get("frame") is not None:
            self.gap = max(1, int(la["frame"]) - self.sent_frame)
        if player is not None and self.prev is not None:
            pf, ppx, ppy = self.prev
            held = [self.plan.get(k, (0, 0)) for k in range(pf, f)]
            nx, ny = sum(m[0] for m in held), sum(m[1] for m in held)
            hi = W - PLAYER

            xs, ys = [m[0] for m in held if m[0]], [m[1] for m in held if m[1]]
            if abs(nx) >= 2 and not ys and abs(nx) == len(xs) and 2 < player[0] < hi - 2 and 2 < ppx < hi - 2:
                self.steps_seen.append((player[0] - ppx) / nx)
            if abs(ny) >= 2 and not xs and abs(ny) == len(ys) and 2 < player[1] < hi - 2 and 2 < ppy < hi - 2:
                self.steps_seen.append((player[1] - ppy) / ny)
            self.steps_seen = [s_ for s_ in self.steps_seen if 1.0 <= s_ <= 80.0][-21:]
            if len(self.steps_seen) >= 5:
                t = float(np.median(self.steps_seen)) / PLAYER_TICK
                self.ticks = float(round(t)) if abs(t - round(t)) < 0.25 and round(t) >= 1 else t
        self.prev = (f, player[0], player[1]) if player is not None else None

    def speed_at(self, frame):
        """The rule's squares' speed (px a tick, before truncation) at an episode frame."""
        return SPEED0 * GROWTH ** (self.tick0 + max(0, frame - (self.start_frame or frame)) * self.ticks)

    def check_rule(self, f, fall):
        """Compare the measured fall with the rule's truncated speed; re-anchor the rule's
        tick count after consistent disagreement, or give it up if nothing fits."""
        per_tick = fall / self.ticks
        self.mismatch = self.mismatch + 1 if abs(per_tick - int(self.speed_at(f))) > 0.5 else 0
        if self.mismatch < MISMATCHES:
            return
        self.mismatch, self.anchors = 0, self.anchors + 1
        k = round(per_tick)
        if per_tick < SPEED0 - 0.5 or self.anchors > 4:
            self.rule_ok = False
            return

        target = k if abs(per_tick - k) < 0.3 else per_tick
        ticks = np.log(max(target, SPEED0) / SPEED0) / np.log(GROWTH)
        self.tick0 = ticks - max(0, f - self.start_frame) * self.ticks


    def step(self, obs, tools):
        f = obs.frame if obs.frame is not None else round(obs.elapsed_s * obs.info.get("fps", 20))
        img = decode(obs.image)
        self.canvas = self.find_canvas(img)
        if self.canvas is None:
            return Action("skip", {})
        playing, player, obstacles, potions = self.perceive(img)
        la = obs.last_action or {}
        if la.get("tool") == "press_key" and la.get("ok") and la.get("frame") is not None:
            self.space_land = int(la["frame"])
        if not playing:
            self.start_frame = None
            self.plan = {}
            self.player = self.prev = self.sent_frame = None
            if f - self.space_frame >= 2 * obs.info.get("grid_frames", 4):
                self.space_frame = f
                return Action("press_key", {"key": "Space"})
            return Action("skip", {})
        if self.start_frame is None:
            known = self.space_land is not None and self.space_land <= f
            self.start_frame = self.space_land if known else f
            self.tick0, self.mismatch, self.anchors, self.rule_ok = 0.0, 0, 0, True
        self.learn(obs, f, player)
        fall = self.measure_fall(obs, obstacles)
        if fall is not None:
            self.measured = fall if self.measured is None else 0.5 * self.measured + 0.5 * fall
            self.check_rule(f, fall)
        if player is None:
            player = self.player if self.player is not None else (W / 2 - PLAYER / 2, W - 2 * PLAYER)

        hi = W - PLAYER
        px, py = player
        for k in range(f, f + self.gap):
            dx, dy = self.plan.get(k, (0, 0))
            px = min(hi, max(0.0, px + dx * self.step_px))
            py = min(hi, max(0.0, py + dy * self.step_px))
        self.player = player
        health = getattr(self, "health", 32.0)
        moves = self.solve(f + self.gap, px, py, obstacles, potions, health)
        self.plan.update({f + self.gap + i: m for i, m in enumerate(moves)})
        self.sent_frame = f
        for k in [k for k in self.plan if k < f - 64]:
            del self.plan[k]
        steps, i = [], 0
        while i < len(moves):
            j = i
            while j < len(moves) and moves[j] == moves[i]:
                j += 1
            steps.append({"keys": KEYS[moves[i]], "duration_frames": j - i})
            i = j
        steps.append({"keys": [], "duration_frames": 0})
        return Action("sequence", {"steps": steps})

    def solve(self, f0, px, py, obstacles, potions, health):
        n = 2 * REACH + 1
        STEP, TICKS, GAP, hi = self.step_px, self.ticks, self.gap, W - PLAYER
        offs = (np.arange(n) - REACH) * STEP
        X = np.clip(px + offs[None, :], 0, hi) * np.ones((n, 1))
        Y = np.clip(py + offs[:, None], 0, hi) * np.ones((1, n))
        valid = ((px + offs[None, :] > -STEP) & (px + offs[None, :] < hi + STEP)
                 & (py + offs[:, None] > -STEP) & (py + offs[:, None] < hi + STEP))
        wh = 32.0 / max(health, 3.0)

        costs = []
        fall = 0.0
        rate = (self.speed_at if self.rule_ok or self.measured is None
                else lambda frame: self.measured / TICKS)
        speed0 = rate(f0 - GAP)
        for k in range(GAP):
            fall += speed0 * TICKS
        for t in range(HORIZON):
            sp = rate(f0 + t)
            fall += sp * TICKS
            cost = np.zeros((n, n))
            pcx, pcy = X + 16, Y + 16
            off = np.abs(pcx - self.line_cx) >= PLAYER / 2 + LINE_HW
            cost += off * (0.2 * TICKS * wh + 1.0)
            for x0, y0, x1, y1 in obstacles:
                hw, hh = (x1 - x0) / 2, max(y1 - y0, 16) / 2
                ocx = (x0 + x1) / 2
                ocy = (y1 - hh) + fall
                hit = (np.abs(pcx - ocx) < 16 + hw + 2) & (np.abs(pcy - ocy) < 16 + hh + 2)
                cost += hit * (1.0 * TICKS * wh * 1.5)
            for x0, y0, x1, y1 in potions:
                ocx, ocy = (x0 + x1) / 2, (y1 - 8) + fall
                got = (np.abs(pcx - ocx) < 24) & (np.abs(pcy - ocy) < 24)
                cost -= got * min(8.0, 32.0 - health) * wh * 0.5 / 3
            cost += np.maximum(0, hi * 0.75 - Y) * 0.01
            cost[~valid] = 1e6
            costs.append(cost)

        V = np.zeros((n, n))
        best = []
        for t in range(HORIZON - 1, -1, -1):
            cands = []
            for dx, dy in ACTIONS:
                sh = np.full((n, n), 1e7)
                ys = slice(max(0, -dy), n - max(0, dy))
                yd = slice(max(0, dy), n - max(0, -dy))
                xs = slice(max(0, -dx), n - max(0, dx))
                xd = slice(max(0, dx), n - max(0, -dx))
                sh[ys, xs] = (costs[t] + V)[yd, xd]
                cands.append(sh + 0.01 * (dx != 0 or dy != 0))
            cands = np.stack(cands)
            best.append(cands.argmin(axis=0))
            V = cands.min(axis=0)
        best.reverse()
        iy = ix = REACH
        moves = []
        for t in range(HORIZON):
            a = ACTIONS[best[t][iy, ix]]
            moves.append(a)
            ix = min(n - 1, max(0, ix + a[0]))
            iy = min(n - 1, max(0, iy + a[1]))
        return moves

```


## [Output] solvers/__pycache__/__init__.cpython-313.pyc  (224 bytes)

```
�

    kT   �                   �   � S r g)zMScripted solvers for the GGA sample games, and the dispatcher that picks one.N)�__doc__� �    �#/kaggle/working/solvers/__init__.py�<module>r      s   �� Sr   
```


## [Output] solvers/__pycache__/dispatch.cpython-313.pyc  (4534 bytes)

```
�

    k9	  �                  �n   � S r SSKJr  SSKrSSKJrJrJr  SSSSS	.rS
SSS
S	.r	Sr
SS jr " S S5      rg)zXPlays the sample games with their scripted solvers and every other game with `fallback`.�    )�annotationsN)�Action�Observation�ToolSpeczsolvers.asteroid_capitalistzsolvers.blarglikezsolvers.cavebotszsolvers.off_line)�asteroid_capitalist�	blarglike�cavebots�off_linez'Fly home through a lawless solar systemz2Traverse a turn-based dungeon, gathering nutrientszDig out from your Core's tunnelz)Stay on the green line to preserve health)�reload�relaunchc                ��   ^� U R                   R                  S5      nU[        ;   a  U$ U R                   R                  S5      =(       d    Sm[        U4S j[        R                  5        5       S5      $ )zEThe sample game this observation is from, or None for any other game.�game_id�description� c              3  �\   >#   � U  H!  u  pTR                  U5      (       d  M  Uv �  M#     g 7f�N)�
startswith)�.0�g�briefr   s      ��#/kaggle/working/solvers/dispatch.py�	<genexpr>�game_of.<locals>.<genexpr>   s"   �� � �S�>�x�q�[�5K�5K�E�5R���>�s   �,�	,N)�info�get�SOLVERS�next�BRIEFS�items)�obsr   r   s     @r   �game_ofr!      sS   �� ��h�h�l�l�9�%�G��'�����(�(�,�,�}�-�3��K��S�6�<�<�>�S�UY�Z�Z�    c                  �6   � \ rS rSrSSS jjrS	S jrS
S jrSrg)�Agent�!   Nc                �>   � Xl         [        S5      U l        S U l        g )N�inf)�fallback�float�last_elapsed�solver)�selfr(   s     r   �__init__�Agent.__init__"   s   � � !�
�!�%�L�����r"   c                �  � [         R                  [        U5      5      nUc7  U R                  =(       d$    [        R
                  " S5      R
                  5       $  [        R
                  " U5      R
                  5       $ ! [         aR  n[        SU SU< 3SS9  U R                  =(       d$    [        R
                  " S5      R
                  5       s S nA$ S nAff = f)Nzsolvers.genericzsolver z failed to load: T��flush)	r   r   r!   r(   �	importlib�
import_module�Solver�	Exception�print)r,   r    �name�es       r   �_new_solver�Agent._new_solver)   s�   � ��{�{�7�3�<�(���<��=�=�W�I�$;�$;�<M�$N�$U�$U�$W�W�	X��*�*�4�0�7�7�9�9��� 	X��G�D�6�!2�1�%�8��E��=�=�W�I�$;�$;�<M�$N�$U�$U�$W�W��	X�s   �#A> �>
C�AC�C�Cc                �n  � [        S UR                  =(       d    0 R                  S/ 5       5       5      nU R                  S L =(       dQ    UR                  U R
                  :  =(       d1    UR                  U R
                  :H  =(       a    UR                  (       + nU(       d   U(       a/  U R                  U R                  La  U R                  U5      U l        UR                  U l         U R                  R                  X5      $ ! [         a$  n[        SU< 3SS9  [        S0 5      s S nA$ S nAff = f)Nc              3  �P   #   � U  H  oR                  S 5      [        ;   v �  M     g7f)�codeN)r   �RESTARTS)r   �ds     r   r   �Agent.step.<locals>.<genexpr>4   s   � � �f�;e�a���f�
��1�;e�s   �$&�droppedzsolver step failed: Tr0   �skip)�any�last_actionr   r+   �	elapsed_sr*   r(   r9   �stepr5   r6   r   )r,   r    �tools�	restarted�new_gamer8   s         r   rF   �
Agent.step3   s�   � ��f�C�O�O�<Q�r�;V�;V�W`�bd�;e�f�f�	��K�K�4�'� T�3�=�=�4�;L�;L�+L� T��
�
��):�):�:�R�3�?�?�?R� 	��	�d�k�k����&F��*�*�3�/�D�K��M�M���	&��;�;�#�#�C�/�/��� 	&��(���.�d�;��&�"�%�%��	&�s   �+D �
D4�D/�)D4�/D4)r(   r*   r+   r   )�return�None)r    r   )r    r   rG   zlist[ToolSpec]rK   r   )�__name__�
__module__�__qualname__�__firstlineno__r-   r9   rF   �__static_attributes__� r"   r   r$   r$   !   s   � ��X�&r"   r$   )r    r   rK   z
str | None)
�__doc__�
__future__r   r2   �gga.protocolr   r   r   r   r   r>   r!   r$   rR   r"   r   �<module>rV      sV   �� ^� "� � 6� 6� 9�$�"�"�	�� E�E�1�;�	
�� "��[�&� &r"   
```


## [Meta] kernel_metadata.json  (367 bytes)

```
{
  "rank": 5,
  "ref": "flexonafft/qwen-you-have-10-minutes-gga",
  "owner": "flexonafft",
  "slug": "qwen-you-have-10-minutes-gga",
  "title": "Qwen, You Have 10 Minutes | GGA",
  "author": "Igor Zharov",
  "votes": 70,
  "title_score": null,
  "last_run": "2026-12-08T13:14:49.957Z",
  "url": "https://www.kaggle.com/code/flexonafft/qwen-you-have-10-minutes-gga"
}
```
