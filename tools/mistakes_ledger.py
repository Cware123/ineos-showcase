#!/usr/bin/env python3
"""INEOS's mistakes ledger: every miss, why it happened, and what now prevents it (L-0325).

Charlie, 9 Dec 2026: "you should just be noting mistakes on your own i guess. like understanding why and how it
happened and add preventative measures." The ledger is `memory/MISTAKES.md`; the method and its research basis are
in `system/SELF_IMPROVEMENT.md`.

    python3 tools/mistakes/ledger.py append ENTRY.md   # add entries headed "## M-NEXT — …"; fills the IDs, commits to main
    python3 tools/mistakes/ledger.py stats             # who caught what, how strong the fixes are, what repeats
    python3 tools/mistakes/ledger.py check             # entries missing a cause or a prevention, fixes left unbuilt
    python3 tools/mistakes/ledger.py review            # the end-of-session self-review, with the newest entries

An entry, written by whichever session made or found the mistake:

    ## M-NEXT — 2026-12-09 — caught by INEOS — kind: claim
    - **What happened:** the plain facts, with the evidence (L-, PR, dispatch).
    - **Why:** the root cause: ask why until the answer is something a change could prevent.
    - **Prevention:** what now stops it · **control:** code | hook | test | checklist | note · **status:** built | planned
    - **Repeat of:** M-NNN (only if this happened before)

Standard library only, Python 3.8+.
"""

import argparse
import re
import subprocess
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "memory" / "MISTAKES.md"
HEAD = re.compile(r"^## (M-\d{3}|M-NEXT) — (\d{4}-\d{2}-\d{2}) — caught by (Charlie|INEOS|someone else) — kind: ([a-z -]+)$", re.M)
CONTROLS = ("code", "hook", "test", "checklist", "note")  # strongest first: the hierarchy of controls
KINDS = ("voice", "claim", "memory", "rules", "silent failure", "judgement", "process", "other")
PLANNED_MAX_DAYS = 7


def entries(text=None):
    text = LEDGER.read_text(encoding="utf-8") if text is None else text
    heads = list(HEAD.finditer(text))
    out = []
    for i, m in enumerate(heads):
        body = text[m.end():heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        field = lambda name: (re.search(r"\*\*%s:\*\*\s*([^\n·]*)" % re.escape(name), body) or [None, ""])[1].strip()
        out.append({"id": m.group(1), "date": m.group(2), "caught": m.group(3), "kind": m.group(4).strip(),
                    "what": field("What happened"), "why": field("Why"), "prevention": field("Prevention"),
                    "control": field("control").lower(), "status": field("status").lower(),
                    "repeat": re.findall(r"M-\d{3}", field("Repeat of"))})
    return out


def problems(rows, today=None):
    today = today or date.today()
    out, seen = [], set()
    for r in rows:
        if r["id"] in seen:
            out.append("%s is used twice." % r["id"])
        seen.add(r["id"])
        for name in ("what", "why", "prevention"):
            if len(r[name]) < 10:
                out.append("%s has no real %s." % (r["id"], "root cause" if name == "why" else name))
        if r["control"] not in CONTROLS:
            out.append("%s: control should be one of %s." % (r["id"], ", ".join(CONTROLS)))
        if r["status"] not in ("built", "planned"):
            out.append("%s: status should be built or planned." % r["id"])
        if r["kind"] not in KINDS:
            out.append("%s: kind should be one of %s." % (r["id"], ", ".join(KINDS)))
        if r["status"] == "planned" and (today - date.fromisoformat(r["date"])).days > PLANNED_MAX_DAYS:
            out.append("%s: its prevention has been planned for over %d days; build it or say why not." % (r["id"], PLANNED_MAX_DAYS))
    return out


def stats(rows, since=None):
    rows = [r for r in rows if since is None or r["date"] >= since]
    if not rows:
        return "No mistakes logged%s." % (" since %s" % since if since else "")
    caught = Counter(r["caught"] for r in rows)
    control = Counter(r["control"] for r in rows)
    kinds = Counter(r["kind"] for r in rows)
    repeats = [r for r in rows if r["repeat"]]
    lines = ["%d mistakes%s: caught by INEOS %d, by Charlie %d%s." % (
        len(rows), " since %s" % since if since else "", caught["INEOS"], caught["Charlie"],
        ", by someone else %d" % caught["someone else"] if caught["someone else"] else ""),
        "Prevention: " + ", ".join("%s %d" % (c, control[c]) for c in CONTROLS if control[c]) +
        "; %d still planned." % sum(r["status"] == "planned" for r in rows),
        "Kinds: " + ", ".join("%s %d" % kv for kv in kinds.most_common()) + ".",
        "Repeats: %s." % (", ".join("%s (again after %s)" % (r["id"], ", ".join(r["repeat"])) for r in repeats) or "none")]
    return "\n".join(lines)


REVIEW = """Self-review before finishing (system/SELF_IMPROVEMENT.md). For each, name the moment or say "none":
1. Did I state anything as done, sent, recorded or checked without seeing it happen? (IDs only from the tool's output.)
2. Did anything go out under Charlie's name that skipped VOICE.md or the voice check?
3. Did I claim a fact about Charlie, a source or a number I didn't read this session?
4. Did I ask Charlie for something that was already in memory?
5. Did something I built or scheduled go unchecked end to end (does it actually produce its output)?
6. Did Charlie correct me? Each correction is an entry, caught by Charlie.
7. Where did I agree with him on something that mattered? Would I have said the same if it were someone else's plan, judged from the record alone? If not, that's a miss.
Log each miss with `ledger.py append`: why it happened, and the strongest prevention that fits (code > hook > test > checklist > note)."""


def append(path):
    text = Path(path).read_text(encoding="utf-8").strip() + "\n"
    if not HEAD.search(text):
        sys.exit("No entry heading found: '## M-NEXT — YYYY-MM-DD — caught by INEOS|Charlie — kind: …'.")
    for attempt in range(3):
        subprocess.run(["git", "pull", "-q", "--rebase", "origin", "main"], cwd=ROOT)
        current = LEDGER.read_text(encoding="utf-8")
        n = max([int(i[2:]) for i in re.findall(r"^## (M-\d{3})", current, re.M)] or [0])
        filled, ids = text, []
        while "M-NEXT" in filled:
            n += 1
            ids.append("M-%03d" % n)
            filled = filled.replace("M-NEXT", ids[-1], 1)
        new = current.rstrip("\n") + "\n\n" + filled
        bad = problems(entries(new))
        if bad:
            sys.exit("Not added:\n- " + "\n- ".join(bad))
        LEDGER.write_text(new, encoding="utf-8")
        subprocess.run(["git", "add", str(LEDGER)], cwd=ROOT, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "Mistakes: " + ", ".join(ids)], cwd=ROOT, check=True)
        if subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=ROOT).returncode == 0:
            print(", ".join(ids))
            return
        subprocess.run(["git", "reset", "-q", "--hard", "HEAD~1"], cwd=ROOT)
    sys.exit("Couldn't push to main after three tries.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("append").add_argument("file")
    s = sub.add_parser("stats")
    s.add_argument("--since", help="YYYY-MM-DD")
    sub.add_parser("check")
    sub.add_parser("review")
    args = ap.parse_args(argv)
    if args.cmd == "append":
        append(args.file)
    elif args.cmd == "stats":
        print(stats(entries(), args.since))
    elif args.cmd == "check":
        bad = problems(entries())
        print("\n".join("! " + b for b in bad) if bad else "● The ledger is complete.")
        return 1 if bad else 0
    else:
        print(REVIEW)
        rows = entries()
        if rows:
            print("\nNewest entries: " + "; ".join("%s %s (%s)" % (r["id"], r["kind"], r["prevention"][:60]) for r in rows[-3:]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
