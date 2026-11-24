#!/usr/bin/env python3
"""Save a finished step in the repo: a summary plus checked copies of its logs (CLAUDE.md, Step summaries).

Usage:
  python3 scripts/save_step.py new --track A --slug frontend-dev --title "OWSM front end on dev" [--status done] [LOG ...]
  python3 scripts/save_step.py check [steps/<step_id> ...]

new    Creates steps/<YYYYMMDD-HHMM>_<A|B>_<slug>/ (A or B is the step's track) with summary.md (a template to fill in) and logs/,
       which holds a copy of each LOG: progress-bar redraws collapsed, colour codes removed, keys
       redacted, and a file over 1 MB cut to its first 200 and last 2,000 lines.
check  Must end with OK before a step folder is committed. With no folder given, checks every folder
       in steps/. It fails on: TODO lines left in summary.md; keys; a file over 1 MB or a folder over
       5 MB; file types that must not be committed; symlinks and binary files; chat prompts dumped
       into a log; 8-word runs of reference text (from data/earnings21/*.jsonl and the ConEC .nlp
       files under data/earnings21/raw/); before the freeze-v1 tag, scores in a [metrics] line that
       names eval10 or testB, or in a file whose name does; files that .gitignore would leave out.
       OK does not prove a log is clean: ConEC word-list words (in lookups or prompts), PDF passages,
       participant names and single entities are invisible to it.

Standard library only, Python 3.8 or newer: it runs with the system python3 or either venv.
It never prints a key's value.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEPS = ROOT / "steps"
DATA = ROOT / "data" / "earnings21"

MAX_FILE = 1_000_000  # bytes per committed file
MAX_STEP = 5_000_000  # bytes per step folder
HEAD, TAIL = 200, 2000  # lines kept from a log over MAX_FILE
NGRAM = 8  # this many consecutive reference words in a file count as leaked reference text

STEP_RE = re.compile(r"^\d{8}-\d{4}_[AB]_[a-z0-9][a-z0-9-]*$")
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
RUN_ID_RE = re.compile(r"^\d{8}-\d{4}_")
TEST_SPLIT_RE = re.compile(r"(?<![a-z0-9])(?:eval-?10|test-?b)(?![a-z0-9])", re.I)  # eval10, Eval-10, testB, Test-B
# A score name; "_" and "-" separate words, so entity_acc, h0_wer and b-wer count, but accept_rate does not.
SCORE_RE = re.compile(r"(?<![a-z0-9])(?:wer|cer|acc|accuracy|f1|recall|precision|harm|harmful|break)(?![a-z0-9])", re.I)
CODE_RE = re.compile(r"\[code\]\s+(\S+)")  # a runner's first line: [code] <git describe --always --dirty>
TODO_RE = re.compile(r"^\s*TODO\b", re.M)
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
WORD_RE = re.compile(r"[a-z0-9]+(?:'[a-z0-9]+)*")

FORBIDDEN_SUFFIXES = {
    ".wav", ".flac", ".mp3", ".ogg", ".m4a", ".sph",  # audio
    ".pt", ".pth", ".ckpt", ".safetensors", ".bin", ".npy", ".npz", ".h5",  # weights, arrays
    ".pdf", ".jsonl", ".parquet", ".arrow", ".nlp",  # ConEC documents, per-segment outputs, datasets
    ".zip", ".gz", ".tgz", ".tar", ".xz", ".bz2", ".7z",  # archives hide their content
}
PROMPT_MARKERS = ("<|im_start|>", "<|im_end|>")  # Qwen chat template: a prompt was dumped
SECRET_PATTERNS = [
    ("anthropic-key", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
    ("openai-key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{32,}")),
    ("huggingface-token", re.compile(r"\bhf_[A-Za-z0-9]{30,}")),
    ("google-api-key", re.compile(r"AIza[0-9A-Za-z_\-]{35}")),
    ("github-token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,})")),
    ("aws-access-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    # the whole block, or to the end of the text when its END line is missing
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:.*?-----END [A-Z ]*PRIVATE KEY-----|.*)", re.S)),
]
SECRET_NAME_RE = re.compile(r"(TOKEN|KEY|SECRET|PASSWORD|PASSWD)", re.I)
NOT_SECRET_NAME_RE = re.compile(r"_(PATH|DIR|FILE|HOME|URL)$", re.I)
SECRET_ENV_NAMES = (
    "HF_TOKEN", "HUGGING_FACE_HUB_TOKEN", "GEMINI_API_KEY", "GOOGLE_API_KEY", "ANTHROPIC_API_KEY",
    "OPENAI_API_KEY", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "GITHUB_TOKEN", "GH_TOKEN",
    "CLAUDE_CODE_OAUTH_TOKEN",
)

SUMMARY_TEMPLATE = """# {title}

| Field | Value |
|---|---|
| Step | `{step_id}` |
| Track | {member} |
| Status | {status} |
| Saved | {saved} |
| Code | `{code}` |
| Runs | {runs} |

## What was done

TODO: what this step did and why, in two to five sentences.

## How to reproduce

```bash
TODO: the exact commands, in order
```

## Results

TODO: the headline numbers, each with its split and run_id, or "No numbers". Dev only before the freeze: never test-split scores.

## Cost

TODO: wall time, GPU-hours and API dollars.

## Problems and fixes

TODO: what went wrong and how it was fixed, or "None".

## Logs

{logs}

## Next

TODO: the next step, and anything a later session (or the other track's session) needs to know.
"""


def fail(message: str) -> None:
    print(f"save_step.py: {message}", file=sys.stderr)
    sys.exit(2)


def fmt_size(n: int) -> str:
    if n < 1000:
        return f"{n} B"
    if n < 1_000_000:
        return f"{n / 1000:.0f} KB"
    return f"{n / 1_000_000:.1f} MB"


def display(path: Path) -> str:
    """A path as people see it: relative to the repo root when it is inside the clone."""
    try:
        return str(path.absolute().relative_to(ROOT))
    except ValueError:
        return str(path)


def suffixes(name: str) -> list:
    return [s.lower() for s in Path(name).suffixes]


def forbidden_name(name: str) -> bool:
    low = name.lower()
    return low.startswith(".env") or low == "outputs.jsonl" or any(s in FORBIDDEN_SUFFIXES for s in suffixes(low))


def git(*args: str):
    try:
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
    except OSError:
        return None


# ---- secrets ----------------------------------------------------------------------------------

def secret_values() -> dict:
    """Values of key-like variables in .env and of well-known secret variables in the environment."""
    values = {}
    env_file = ROOT / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            name = name.strip()
            if name.startswith("export "):
                name = name[len("export "):].strip()
            value = value.strip().strip('"').strip("'")
            if SECRET_NAME_RE.search(name) and not NOT_SECRET_NAME_RE.search(name) and len(value) >= 8:
                values[name] = value
    for name in SECRET_ENV_NAMES:
        value = os.environ.get(name, "")
        if len(value) >= 8 and value not in values.values():
            values[name] = value
    return values


def redact(text: str, secrets: dict):
    """Replace keys by [REDACTED:<name>]; returns the new text and {name: count}."""
    counts = {}
    for name, value in secrets.items():
        n = text.count(value)
        if n:
            text = text.replace(value, f"[REDACTED:{name}]")
            counts[name] = counts.get(name, 0) + n
    for name, pattern in SECRET_PATTERNS:
        text, n = pattern.subn(f"[REDACTED:{name}]", text)
        if n:
            counts[name] = counts.get(name, 0) + n
    return text, counts


# ---- reference text ---------------------------------------------------------------------------

def words_of(text: str) -> list:
    return WORD_RE.findall(text.lower())


def word_runs(obj):
    """Word sequences inside a manifest record: long strings and lists of strings."""
    if isinstance(obj, str):
        words = words_of(obj)
        if len(words) >= NGRAM:
            yield words
    elif isinstance(obj, list):
        if len(obj) >= NGRAM and all(isinstance(x, str) for x in obj):
            yield words_of(" ".join(obj))
        else:
            for x in obj:
                yield from word_runs(x)
    elif isinstance(obj, dict):
        for x in obj.values():
            yield from word_runs(x)


def add_grams(words: list, grams: set) -> None:
    for i in range(len(words) - NGRAM + 1):
        grams.add(hash(" ".join(words[i:i + NGRAM])))


def reference_grams():
    """Hashes of every 8-word run in the manifests and the ConEC .nlp reference files."""
    grams = set()
    manifests = sorted(DATA.glob("*.jsonl")) if DATA.is_dir() else []
    nlp_files = sorted((DATA / "raw").rglob("*.nlp")) if (DATA / "raw").is_dir() else []
    for path in manifests:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                for words in word_runs(record):
                    add_grams(words, grams)
    for path in nlp_files:
        rows = [line.split("|") for line in path.read_text(encoding="utf-8", errors="replace").splitlines()[1:]]
        tokens = " ".join(row[0] for row in rows if len(row) >= 8)
        add_grams(words_of(tokens), grams)
    note = f"{len(manifests)} manifest(s) and {len(nlp_files)} .nlp file(s), {len(grams):,} 8-word runs"
    return grams, note


def reference_hits(text: str, grams: set):
    """(number of leaked 8-word runs, line of the first one). The words are not returned: on a test
    split, printing them would show test reference text to the session."""
    stream = []  # (word, line number), across line breaks
    for number, line in enumerate(text.split("\n"), 1):
        stream.extend((w, number) for w in words_of(line))
    hits, first = 0, None
    for i in range(len(stream) - NGRAM + 1):
        if hash(" ".join(w for w, _ in stream[i:i + NGRAM])) in grams:
            hits += 1
            if first is None:
                first = stream[i][1]
    return hits, first


def test_score_line(text: str, name: str):
    """Line number of the first [metrics] line with a score on a test split, or None. The split is
    named on the line itself (split=eval10) or in the file name."""
    file_is_test = bool(TEST_SPLIT_RE.search(name))
    for number, line in enumerate(text.split("\n"), 1):
        if "[metrics]" not in line:
            continue
        if SCORE_RE.search(line.split("[metrics]", 1)[1]) and (file_is_test or TEST_SPLIT_RE.search(line)):
            return number
    return None


# ---- logs ---------------------------------------------------------------------------------------

def clean(raw: bytes) -> str:
    """Decode a log, drop colour codes and keep only the last redraw of each progress-bar line."""
    text = ANSI_RE.sub("", raw.decode("utf-8", errors="replace"))
    lines = []
    for line in text.split("\n"):
        line = line.rstrip("\r")
        if "\r" in line:
            line = line.split("\r")[-1]
        lines.append(line)
    return "\n".join(lines)


def shorten(text: str, origin: str):
    """Cut a log over MAX_FILE to its first HEAD and last TAIL lines; returns (text, note)."""
    size = len(text.encode("utf-8"))
    if size <= MAX_FILE:
        return text, ""
    lines = text.split("\n")
    note = f"cut from {len(lines):,} lines ({fmt_size(size)})"
    if len(lines) > HEAD + TAIL:
        marker = f"[save_step.py: {len(lines) - HEAD - TAIL:,} lines left out here; the full log is {origin} on the instance]"
        text = "\n".join(lines[:HEAD] + [marker] + lines[-TAIL:])
        note += f" to the first {HEAD} and last {TAIL:,}"
    data = text.encode("utf-8")
    if len(data) > MAX_FILE:  # very long lines
        keep = MAX_FILE // 2 - 500
        marker = f"\n[save_step.py: {len(data) - 2 * keep:,} bytes left out here; the full log is {origin} on the instance]\n"
        text = data[:keep].decode("utf-8", "ignore") + marker + data[-keep:].decode("utf-8", "ignore")
        note += f", then to its first and last {fmt_size(keep)}"
    return text, note


def dest_name(src: Path, taken: set) -> str:
    """exp/<run_id>/run.log becomes <run_id>__run.log, and a folder named after a test split is kept
    the same way, so the test-score check still sees the split; names end in .log or .txt."""
    name = src.name
    if RUN_ID_RE.match(src.parent.name) or TEST_SPLIT_RE.search(src.parent.name):
        name = f"{src.parent.name}__{name}"
    if not name.lower().endswith((".log", ".txt")):
        name += ".txt"
    stem, ext = os.path.splitext(name)
    candidate, n = name, 2
    while candidate in taken:
        candidate, n = f"{stem}-{n}{ext}", n + 1
    taken.add(candidate)
    return candidate


# ---- commands -----------------------------------------------------------------------------------

def cmd_new(args) -> int:
    if not SLUG_RE.match(args.slug):
        fail(f"--slug {args.slug!r}: use 1-40 lower-case letters, digits and hyphens")
    step_id = f"{dt.datetime.now():%Y%m%d-%H%M}_{args.member}_{args.slug}"
    folder = STEPS / step_id
    if folder.exists():
        fail(f"{display(folder)} already exists; wait a minute or pick another slug")

    secrets = secret_values()
    copies, taken, runs = [], set(), {}  # runs: run_id -> the [code] commits in its log
    for raw_path in args.logs:
        src = Path(raw_path).absolute()  # a bare run.log given from inside exp/<run_id>/ keeps its run_id
        if not src.is_file():
            fail(f"{raw_path}: not a file")
        if forbidden_name(src.name):
            fail(f"{raw_path}: this kind of file must not be committed; pass logs only")
        data = src.read_bytes()
        if b"\x00" in data[:8192]:
            fail(f"{raw_path}: binary file; pass text logs only")
        origin = display(src)
        text, redacted = redact(clean(data), secrets)  # before the cut, which could split a key in two
        text, note = shorten(text, origin)
        name = dest_name(src, taken)
        if RUN_ID_RE.match(src.parent.name):
            codes = runs.setdefault(src.parent.name, [])
            for code in CODE_RE.findall(text):  # one per start; a resumed run can show more than one
                if code not in codes:
                    codes.append(code)
        copies.append((name, text, origin, note, redacted))

    (folder / "logs" if copies else folder).mkdir(parents=True)
    rows = ["| File | Copied from | Size | Note |", "|---|---|---|---|"]
    for name, text, origin, note, redacted in copies:
        (folder / "logs" / name).write_text(text, encoding="utf-8")
        if redacted:
            note = "; ".join(filter(None, [note, "redacted: " + ", ".join(f"{n} x {k}" for k, n in redacted.items())]))
        rows.append(f"| `logs/{name}` | `{origin}` | {fmt_size(len(text.encode('utf-8')))} | {note or '-'} |")
    logs_md = "\n".join(rows) if copies else "No logs for this step."
    logs_md += "\n\nFull logs and per-segment outputs stay on the instance, under `exp/`."

    described = git("describe", "--always", "--dirty")
    code = described.stdout.strip() if described is not None and described.returncode == 0 else "unknown"
    summary = SUMMARY_TEMPLATE.format(
        title=args.title.strip(),
        step_id=step_id,
        member=args.member,
        status=args.status,
        saved=dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z"),
        code=code,
        runs=", ".join(f"`{r}`" + (" (code " + ", ".join(f"`{c}`" for c in codes) + ")" if codes else "")
                       for r, codes in runs.items()) or "none",
        logs=logs_md,
    )
    (folder / "summary.md").write_text(summary, encoding="utf-8")

    print(f"Created {display(folder)}/ with summary.md and {len(copies)} log(s).")
    for name, text, origin, note, redacted in copies:
        extra = f"; {note}" if note else ""
        if redacted:
            extra += "; redacted " + ", ".join(f"{n} x {k}" for k, n in redacted.items())
        print(f"  logs/{name}  {fmt_size(len(text.encode('utf-8')))}  from {origin}{extra}")
    print("Checking the copied logs now (TODO lines in summary.md are allowed until you fill them in):")
    status = check_folders([folder], todo_ok=True)
    print("Next: replace every TODO in summary.md, then run")
    print(f"  python3 scripts/save_step.py check {display(folder)}")
    print(f"  git add {display(folder)} && git commit -m {shlex.quote('Step: ' + args.title.strip())}")
    return status


def check_folders(folders: list, todo_ok: bool = False) -> int:
    secrets = secret_values()
    tag = git("rev-parse", "-q", "--verify", "refs/tags/freeze-v1")
    frozen = tag is not None and tag.returncode == 0
    inside = git("rev-parse", "--is-inside-work-tree")
    can_check_ignore = inside is not None and inside.returncode == 0
    grams, grams_note = None, ""
    problems, n_files, n_bytes = [], 0, 0

    for folder in folders:
        where = display(folder)
        if not STEP_RE.match(folder.name):
            problems.append((where, "the folder name must be <YYYYMMDD-HHMM>_<A|B>_<slug>"))
        if not (folder / "summary.md").is_file():
            problems.append((where, "summary.md is missing"))
        total = 0
        for path in sorted(p for p in folder.rglob("*") if p.is_file() or p.is_symlink()):
            rel = display(path)
            n_files += 1
            if path.is_symlink():
                problems.append((rel, "is a symlink; copy the file instead"))
                continue
            size = path.stat().st_size
            total += size
            n_bytes += size
            if forbidden_name(path.name):
                problems.append((rel, "is a kind of file that must not be committed"))
                continue
            if size > MAX_FILE:
                problems.append((rel, f"is {fmt_size(size)}; the limit is 1 MB (save_step.py new cuts logs)"))
            data = path.read_bytes()
            if b"\x00" in data[:8192]:
                problems.append((rel, "is a binary file"))
                continue
            text = data.decode("utf-8", errors="replace")
            _, found = redact(text, secrets)
            for name, count in found.items():
                problems.append((rel, f"contains {count} x {name}; remove it (the value is not shown here)"))
            if any(marker in text for marker in PROMPT_MARKERS):
                problems.append((rel, "contains a chat prompt (<|im_start|>); logs must not dump prompts"))
            if path.name == "summary.md" and path.parent == folder and not todo_ok and TODO_RE.search(text):
                problems.append((rel, "still has TODO lines; fill them in"))
            score_line = None if frozen else test_score_line(text, path.name)
            if score_line:
                problems.append((rel, f"reports test-split scores before the freeze-v1 tag (line {score_line})"))
            if grams is None:
                grams, grams_note = reference_grams()
            if grams:
                hits, first = reference_hits(text, grams)
                if hits:
                    problems.append((rel, f"repeats reference text ({hits} run(s) of {NGRAM} words; first at line {first})"))
            if can_check_ignore:
                ignored = git("check-ignore", "-q", str(path))
                if ignored is not None and ignored.returncode == 0:
                    problems.append((rel, "is ignored by .gitignore, so git add would leave it out"))
        if total > MAX_STEP:
            problems.append((where, f"holds {fmt_size(total)}; the limit is 5 MB"))

    if grams is None or not grams:
        print("  Reference-text check skipped: no manifests or .nlp files under data/earnings21/ yet.")
    else:
        print(f"  Reference text from {grams_note}.")
    if problems:
        for where, message in problems:
            print(f"  FAIL {where}: {message}")
        print(f"{len(problems)} problem(s) in {len(folders)} folder(s). Fix them, then run check again.")
        return 1
    print(f"OK: {len(folders)} folder(s), {n_files} file(s), {fmt_size(n_bytes)}.")
    return 0


def cmd_check(args) -> int:
    if args.folders:
        folders = []
        for raw_path in args.folders:
            path = Path(raw_path)
            for alternative in (ROOT / raw_path, STEPS / raw_path):  # also works from another folder
                if not path.is_dir() and alternative.is_dir():
                    path = alternative
            if not path.is_dir():
                fail(f"{raw_path}: no such step folder")
            path = path.resolve()
            if path.parent != STEPS.resolve():
                fail(f"{raw_path}: not a folder directly inside steps/")
            folders.append(path)
    else:
        folders = sorted(p for p in STEPS.iterdir() if p.is_dir() and not p.name.startswith(".")) if STEPS.is_dir() else []
        if not folders:
            print("OK: no step folders yet.")
            return 0
    return check_folders(folders)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p_new = sub.add_parser("new", help="create a step folder from its logs")
    p_new.add_argument("--track", "--member", dest="member", required=True, choices=["A", "B"],
                       help="the step's track: A (audio and data) or B (LLM and evaluation)")
    p_new.add_argument("--slug", required=True, help="short name, e.g. frontend-dev")
    p_new.add_argument("--title", required=True, help="one line, e.g. 'OWSM front end on dev'")
    p_new.add_argument("--status", default="done", choices=["done", "partial", "failed"])
    p_new.add_argument("logs", nargs="*", help="log files to copy, e.g. exp/<run_id>/run.log")
    p_new.set_defaults(func=cmd_new)
    p_check = sub.add_parser("check", help="check step folders before committing them")
    p_check.add_argument("folders", nargs="*", help="steps/<step_id> (default: every step folder)")
    p_check.set_defaults(func=cmd_check)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
