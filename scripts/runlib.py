"""Shared helpers for the resumable runners (CLAUDE.md, Long jobs and monitoring).

A runner is started from a tmux window by scripts/tmux_run.sh, which names the run and tees its output into
exp/<run_id>/run.log. The runner logs `[code] <git describe>` first, skips utt_ids already in its output, flushes after
every segment, logs `[progress] k/N` every 50 segments and `[metrics] split=<split> ...` at the end. Logs hold ids,
counts, timings and metrics only: never transcripts, references, prompts or tool results.
"""
import datetime as dt
import json
import logging
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPLITS = ('dev', 'eval10', 'testB')
TEST_SPLITS = ('eval10', 'testB')


def get_logger():
    """Library loggers at WARNING (ESPnet logs every decoded hypothesis at INFO); our own lines at INFO."""
    logging.basicConfig(level=logging.WARNING, format='%(asctime)s %(levelname)s %(name)s: %(message)s',
                        datefmt='%Y-%m-%d %H:%M:%S', stream=sys.stdout, force=True)
    log = logging.getLogger('p10')
    log.setLevel(logging.INFO)
    return log


def git_describe():
    try:
        out = subprocess.run(['git', '-C', str(ROOT), 'describe', '--always', '--dirty'], capture_output=True, text=True)
        return out.stdout.strip() or 'unknown'
    except OSError:
        return 'unknown'


def config_name(config_path):
    return Path(config_path).stem


def make_run_id(system, split, config_path, tag=''):
    name = config_name(config_path) + (f'-{tag}' if tag else '')
    return f'{dt.datetime.now():%Y%m%d-%H%M}_{system}_{split}_{name}'


def load_config(path):
    import yaml
    with open(path, encoding='utf-8') as f:
        return yaml.safe_load(f) or {}


def read_jsonl(path):
    out = []
    if not os.path.exists(path):
        return out
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def done_ids(path):
    """utt_ids already written; a torn last line (a crash mid-write) is dropped so that the segment is redone."""
    ids = set()
    if not os.path.exists(path):
        return ids
    good = 0
    with open(path, 'rb') as f:
        data = f.read()
    for raw in data.split(b'\n'):
        if not raw.strip():
            good += len(raw) + 1
            continue
        try:
            ids.add(json.loads(raw)['utt_id'])
            good += len(raw) + 1
        except (ValueError, KeyError):
            break
    if good < len(data):  # truncate the torn tail before appending
        with open(path, 'r+b') as f:
            f.truncate(min(good, len(data)))
    return ids


class JsonlWriter:
    """Append records and flush after each one."""

    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.f = open(path, 'a', encoding='utf-8')

    def write(self, rec):
        self.f.write(json.dumps(rec, ensure_ascii=False) + '\n')
        self.f.flush()
        os.fsync(self.f.fileno())

    def close(self):
        self.f.close()


def manifest_path(split):
    return ROOT / 'data' / 'earnings21' / f'{split}.jsonl'


def manifest(split):
    return read_jsonl(manifest_path(split))


def file_sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def write_results(run_id, config, metrics):
    """results/<run_id>/config.yaml and metrics.json: small summaries only, no reference text."""
    import yaml
    out = ROOT / 'results' / run_id
    out.mkdir(parents=True, exist_ok=True)
    with open(out / 'config.yaml', 'w', encoding='utf-8') as f:
        yaml.safe_dump(config, f, sort_keys=False)
    with open(out / 'metrics.json', 'w', encoding='utf-8') as f:
        json.dump(metrics, f, indent=2, sort_keys=False)
        f.write('\n')
    return out
