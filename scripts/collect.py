#!/usr/bin/env python3
"""Collect a recorded snapshot of public Kaggle notebook sources and outputs.

Does not execute notebook code or download attached datasets/models. See README.
"""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get('COLLECTION_DIR', 'collection'))


def run(args, target, log):
    target.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, errors='replace', check=False)
    (target / log).write_text(proc.stdout, encoding='utf-8')
    return proc.returncode


def main():
    entries = json.loads((ROOT / 'research/notebooks.json').read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    report = []
    for entry in entries:
        ref = entry['ref']
        dest = OUT / ref
        codes = {}
        codes['source'] = run(['kaggle', 'kernels', 'pull', ref, '-p', str(dest / 'source'), '-m'], dest, 'pull.log')
        codes['output'] = run(['kaggle', 'kernels', 'output', ref, '-p', str(dest / 'output')], dest, 'output.log')
        codes['logs'] = run(['kaggle', 'kernels', 'logs', ref], dest, 'execution.log')
        report.append({**entry, 'exit_codes': codes})
        print(ref, codes, flush=True)
    (OUT / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    return int(any(code for item in report for code in item['exit_codes'].values()))


if __name__ == '__main__':
    sys.exit(main())
