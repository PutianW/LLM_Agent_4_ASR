#!/usr/bin/env python3
"""Format and consistency checks for PLAN.md (standard library only).

Usage:
    python3 scripts/check_plan.py PLAN.md

Exit code 0 means no errors; 1 means at least one error. Warnings do not fail.

Checks:
  1. YAML front matter exists and has project, doc, plan_version, role_A, role_B
     (warning while role_A / role_B still read '待填').
  2. Code fences are balanced.
  3. Every table row has as many cells as its header. GFM splits cells on every
     unescaped '|', including inside backticks, so write '\\|' in cells.
  4. Task tables (header: ID | 任务 | Owner | Due | Depends | Done when | Status | Notes):
     - ID format (P-n, Wk-An, Wk-Bn, Wk-Jn) and uniqueness;
     - Owner matches the ID letter (A, B, or 'A+B (driver: A|B|待填)' for J rows);
     - Due is YYYY-MM-DD or TBD;
     - Depends is '-' or a comma-separated list of known task IDs; no cycles;
     - Status is one of todo, doing, blocked, done, dropped;
     - a blocked row gives a reason in Notes; a dropped row cites a D-xxx in Notes;
     - warning if a dependency is due after the task that depends on it;
     - warning if a J row's driver is still '待填' after its Due.
  5. Status columns of the milestone, gate, decision, question and risk tables
     use their own enums (PLAN.md §0.2 rule 2); a failed gate has its decision
     cell filled; experiment priorities are Must/Should/Could and their owning
     tasks exist.
  6. IDs in the milestone, gate, decision, question, risk and experiment tables
     are unique.
  7. Every task, D-, Q, R, G, E and M ID mentioned anywhere in the file is
     defined, and every '§n' / '§n.m' reference points to an existing heading.
  8. No absolute local paths such as /home/<user>, /tmp/<x> or file://<x>,
     including inside code blocks.
  9. AGENTS.md next to the checked file (if present) equals the block in §0.5
     that starts with '# Agent 入口' (warning if not).
"""
import datetime
import os
import re
import sys

TASK_HEADER = ["ID", "任务", "Owner", "Due", "Depends", "Done when", "Status", "Notes"]
TASK_STATUS = {"todo", "doing", "blocked", "done", "dropped"}
ENUMS = {
    "milestone": {"todo", "done", "slipped"},
    "gate": {"pending", "pass", "fail"},
    "decision": {"active", "pending", "conditional", "superseded", "rejected"},
    "question": {"open", "asked", "answered"},
    "risk": {"open", "mitigated", "realized", "closed"},
}
TASK_ID = re.compile(r"^(P-\d+|W[0-9]-[ABJ]\d+)$")
J_OWNER = re.compile(r"^A\+B \(driver: (A|B|待填)\)$")
ABS_PATH = re.compile(r"(/(home|tmp|root|Users)/[A-Za-z0-9_.-]+|file://[A-Za-z0-9_./-]+)")
SPLIT = re.compile(r"(?<!\\)\|")
DEC_REF = re.compile(r"D-\d{3}")
HEADING = re.compile(r"^#{1,6}\s+(\d+(?:\.\d+)*)\.?\s")
SECTION_REF = re.compile(r"§(\d+(?:\.\d+)*)")
NB = r"(?<![A-Za-z0-9])"   # no ASCII letter or digit right before the ID
NA = r"(?![0-9A-Za-z])"    # and none right after it (CJK text is fine)
REFS = {
    "task": re.compile(NB + r"(W[0-9]-[ABJ]\d+|P-\d+)" + NA),
    "decision": re.compile(NB + r"(D-\d{3})" + NA),
    "question": re.compile(NB + r"(Q\d{1,2})" + NA),
    "risk": re.compile(NB + r"(R\d{1,2})" + NA),
    "gate": re.compile(NB + r"(G\d)" + NA),
    "experiment": re.compile(NB + r"(E\d{1,2})[a-d]?" + NA),
    "milestone": re.compile(NB + r"(M\d)" + NA),
}

errors, warnings = [], []
NAME = "PLAN.md"


def err(line_no, msg):
    errors.append(f"{NAME}:{line_no}: ERROR {msg}")


def warn(line_no, msg):
    warnings.append(f"{NAME}:{line_no}: WARN {msg}")


def cells(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip() for c in SPLIT.split(s)]


def parse_date(s):
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        return None


def main(path):
    global NAME
    NAME = os.path.basename(path)
    lines = open(path, encoding="utf-8").read().split("\n")
    today = datetime.date.today()

    # 1. front matter
    if not lines or lines[0].strip() != "---":
        err(1, "missing YAML front matter")
    else:
        try:
            end = lines.index("---", 1)
        except ValueError:
            end = None
            err(1, "front matter is not closed with ---")
        if end:
            fm = {}
            for ln in lines[1:end]:
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    fm[k.strip()] = v.strip()
            for k in ("project", "doc", "plan_version", "role_A", "role_B"):
                if k not in fm:
                    err(1, f"front matter lacks key '{k}'")
            for k in ("role_A", "role_B"):
                if "待填" in fm.get(k, ""):
                    warn(1, f"front matter {k} is still 待填 (a person fills it in W0-J1)")

    # 2. code fences, tables outside fences, absolute paths everywhere, headings
    in_fence, fence_start = False, 0
    tables, cur = [], []
    headings = set()
    fences = []
    for i, ln in enumerate(lines, 1):
        for m in ABS_PATH.finditer(ln):
            err(i, f"absolute local path '{m.group(0)}' (use repo-relative paths or $P10_SHARED; §0.2 rule 9)")
        if ln.lstrip().startswith("```"):
            in_fence = not in_fence
            if in_fence:
                fence_start = i
            else:
                fences.append((fence_start, i))
            if cur:
                tables.append(cur)
                cur = []
            continue
        if in_fence:
            continue
        h = HEADING.match(ln)
        if h:
            headings.add(h.group(1))
        if ln.lstrip().startswith("|"):
            cur.append((i, ln))
        elif cur:
            tables.append(cur)
            cur = []
    if cur:
        tables.append(cur)
    if in_fence:
        err(fence_start, "unclosed code fence")

    # 3. cell counts and table kinds
    tasks = {}
    typed = []
    for tbl in tables:
        (h_no, h_line) = tbl[0]
        header = cells(h_line)
        if len(tbl) < 2 or not re.match(r"^\|?\s*:?-{3,}", tbl[1][1].strip()):
            err(h_no, "table without a separator row")
            continue
        if len(cells(tbl[1][1])) != len(header):
            err(tbl[1][0], "separator row cell count differs from header")
        for no, ln in tbl[2:]:
            n = len(cells(ln))
            if n != len(header):
                err(no, f"row has {n} cells, header has {len(header)} (escape '|' as '\\|')")
        kind = None
        if header == TASK_HEADER:
            kind = "task"
        elif header[:3] == ["ID", "日期", "内容"]:
            kind = "milestone"
        elif header[:3] == ["ID", "判据", "负责任务"]:
            kind = "gate"
        elif header[:3] == ["ID", "日期", "决策"]:
            kind = "decision"
        elif header[:2] == ["ID", "问题"]:
            kind = "question"
        elif header[:2] == ["ID", "风险"]:
            kind = "risk"
        elif header[:3] == ["ID", "实验", "优先级"]:
            kind = "experiment"
        if kind:
            typed.append((kind, header, tbl[2:]))

    # 4. task tables
    for kind, header, rows in typed:
        if kind != "task":
            continue
        for no, ln in rows:
            c = cells(ln)
            if len(c) != len(header):
                continue
            tid, owner, due, deps, status, notes = c[0], c[2], c[3], c[4], c[6], c[7]
            if not TASK_ID.match(tid):
                err(no, f"bad task ID '{tid}'")
                continue
            if tid in tasks:
                err(no, f"duplicate task ID '{tid}'")
            letter = "P" if tid.startswith("P-") else tid.split("-")[1][0]
            if letter == "P" and owner != "A+B":
                err(no, f"{tid}: planning rows use Owner 'A+B'")
            if letter in "AB" and owner != letter:
                err(no, f"{tid}: Owner '{owner}' does not match the ID letter {letter}")
            d = None
            if due != "TBD":
                d = parse_date(due)
                if d is None:
                    err(no, f"{tid}: Due '{due}' is not YYYY-MM-DD or TBD")
            if letter == "J":
                if not J_OWNER.match(owner):
                    err(no, f"{tid}: J rows need Owner 'A+B (driver: A|B|待填)', got '{owner}'")
                elif "待填" in owner and d and d < today and status not in ("done", "dropped"):
                    warn(no, f"{tid}: driver is still 待填 after Due {d}")
            dep_list = [] if deps == "-" else [x.strip() for x in deps.split(",")]
            if deps != "-" and any(not x for x in dep_list):
                err(no, f"{tid}: malformed Depends '{deps}'")
            if status not in TASK_STATUS:
                err(no, f"{tid}: Status '{status}' not in {sorted(TASK_STATUS)}")
            if status == "blocked" and not notes:
                err(no, f"{tid}: blocked rows give the reason in Notes (§0.2 rule 2)")
            if status == "dropped" and not DEC_REF.search(notes):
                err(no, f"{tid}: dropped rows cite a D-xxx in Notes (§0.2 rule 2)")
            tasks[tid] = (no, d, [x for x in dep_list if x])
    for tid, (no, d, deps) in tasks.items():
        for dep in deps:
            if dep not in tasks:
                err(no, f"{tid}: unknown dependency '{dep}'")
            elif d and tasks[dep][1] and tasks[dep][1] > d:
                warn(no, f"{tid} (due {d}) depends on {dep} (due {tasks[dep][1]})")
    state = {}

    def visit(t, stack):
        if state.get(t) == 1:
            err(tasks[t][0], "dependency cycle: " + " -> ".join(stack + [t]))
            return
        if state.get(t) == 2 or t not in tasks:
            return
        state[t] = 1
        for dep in tasks[t][2]:
            visit(dep, stack + [t])
        state[t] = 2

    for t in tasks:
        visit(t, [])

    # 5-6. other tables: enums, owning tasks, unique IDs
    defined = {k: set() for k in REFS}
    defined["task"] = set(tasks)
    for kind, header, rows in typed:
        if kind == "task":
            continue
        for no, ln in rows:
            c = cells(ln)
            if len(c) != len(header):
                continue
            rid = c[0].split()[0] if c[0] else ""
            if rid in defined[kind]:
                err(no, f"duplicate {kind} ID '{rid}'")
            defined[kind].add(rid)
            if kind == "experiment":
                if c[2] not in {"Must", "Should", "Could"}:
                    err(no, f"{rid}: priority '{c[2]}' not in Must/Should/Could")
                owners = c[3]
                if owners != "-":
                    for t in (x.strip() for x in owners.split(",")):
                        if t not in tasks:
                            err(no, f"{rid}: unknown owning task '{t}'")
                continue
            status = c[header.index("Status")]
            if status not in ENUMS[kind]:
                err(no, f"{rid}: {kind} Status '{status}' not in {sorted(ENUMS[kind])}")
            if kind == "gate":
                for t in (x.strip() for x in c[2].split(",")):
                    if t not in tasks:
                        err(no, f"{rid}: unknown owning task '{t}'")
                if status == "fail" and not c[header.index("决策")]:
                    err(no, f"{rid}: a failed gate needs its 决策 cell filled (§2.2)")
            if kind in ("milestone", "decision") and c[1] != "TBD" and parse_date(c[1]) is None:
                err(no, f"{rid}: date '{c[1]}' is not YYYY-MM-DD or TBD")

    # 7. references to IDs and sections
    for i, ln in enumerate(lines, 1):
        seen = set()
        for kind, rx in REFS.items():
            for m in rx.finditer(ln):
                ref = m.group(1)
                if ref not in defined[kind] and ref not in seen:
                    seen.add(ref)
                    err(i, f"unknown {kind} reference '{ref}'")
        for m in SECTION_REF.finditer(ln):
            ref = m.group(1)
            if ref not in headings and ref not in seen:
                seen.add(ref)
                err(i, f"unknown section reference '§{ref}'")

    # 9. AGENTS.md in sync with §0.5
    agents = os.path.join(os.path.dirname(os.path.abspath(path)), "AGENTS.md")
    if os.path.exists(agents):
        block = None
        for start, stop in fences:
            if start < len(lines) and lines[start].strip() == "# Agent 入口":
                block = "\n".join(lines[start:stop - 1]).strip()
                break
        have = open(agents, encoding="utf-8").read().strip()
        if block is None:
            warn(1, "no '# Agent 入口' code block found for AGENTS.md (§0.5)")
        elif have != block:
            warn(1, "AGENTS.md differs from the §0.5 block; copy the block into AGENTS.md")

    for w in warnings:
        print(w)
    for e in errors:
        print(e)
    print(f"check_plan: {len(tasks)} tasks, {len(tables)} tables, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
