#!/usr/bin/env python3
"""Append an entry to the learning log with the next free ID, safely when several sessions write at once.

Two sessions twice took the same ID within minutes of each other (L-0103/L-0105, L-0133/L-0134), because each read
the newest heading, wrote, and pushed. This tool takes the ID from `origin/main` at the moment it commits, builds the
commit on top of it with Git plumbing (the working tree is never rewritten mid-way), and pushes; if another session
pushed first, it fetches and tries again with the new next ID.

    python3 tools/memory/log.py next                      # the next free ID on origin/main
    python3 tools/memory/log.py append ENTRY.md [--also memory/BRIEF.md ...] [-m "commit message"]

ENTRY.md holds one entry whose heading starts `## L-NEXT — YYYY-MM-DD — `. Every `L-NEXT` in the entry, in each
`--also` file and in the commit message becomes the ID it gets, so the brief can cite the entry in the same commit.
An `--also` file must be an edit of the version on `origin/main`; if another session changed it meanwhile, the tool
stops rather than overwrite their work. Memory files go straight to main (L-0006); nothing else should use this.
"""

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG, ARCHIVE = "memory/LOG.md", "memory/LOG_ARCHIVE.md"
PLACEHOLDER = "L-NEXT"
HEADING = re.compile(r"^## L-NEXT — \d{4}-\d{2}-\d{2} — .+ — .+")


class LogError(Exception):
    pass


def next_id(*texts):
    ids = [int(n) for t in texts for n in re.findall(r"(?m)^## L-(\d{4}) — ", t or "")]
    return "L-%04d" % (max(ids, default=0) + 1)


def check_entry(text):
    first = text.strip().split("\n", 1)[0]
    if not HEADING.match(first):
        raise LogError("the entry must start with a heading like `## L-NEXT — 2026-11-27 — Lane — Title`; got %r" % first)
    if re.search(r"(?m)^## L-\d{4} — ", text):
        raise LogError("the entry already carries a real ID; use L-NEXT so the tool can choose it")
    return text.strip()


def _git(repo, *args, input=None, env=None):
    done = subprocess.run(["git", "-C", str(repo)] + list(args), input=input, capture_output=True, text=True,
                          env=dict(os.environ, **(env or {})))
    if done.returncode:
        raise LogError("git %s: %s" % (" ".join(args[:2]), (done.stderr or done.stdout).strip()))
    return done.stdout


def _show(repo, rev, path):
    try:
        return _git(repo, "show", "%s:%s" % (rev, path))
    except LogError:
        return ""


def build_commit(repo, base, entry, also, message):
    """A commit on top of `base` adding the entry (and the --also files), without touching the working tree.
    Returns (commit, id)."""
    log, archive = _show(repo, base, LOG), _show(repo, base, ARCHIVE)
    new_id = next_id(log, archive)
    files = {LOG: log.rstrip("\n") + "\n\n" + entry.replace(PLACEHOLDER, new_id) + "\n"}
    for path in also:
        if _show(repo, "HEAD", path) != _show(repo, base, path):
            raise LogError("%s changed on origin/main since your copy; pull, redo your edit, and append again" % path)
        files[path] = (Path(repo) / path).read_text(encoding="utf-8").replace(PLACEHOLDER, new_id)
    with tempfile.TemporaryDirectory() as tmp:
        env = {"GIT_INDEX_FILE": os.path.join(tmp, "index")}
        _git(repo, "read-tree", base, env=env)
        for path, text in files.items():
            blob = _git(repo, "hash-object", "-w", "--stdin", input=text).strip()
            _git(repo, "update-index", "--add", "--cacheinfo", "100644,%s,%s" % (blob, path), env=env)
        tree = _git(repo, "write-tree", env=env).strip()
    msg = (message or "Log %s" % PLACEHOLDER).replace(PLACEHOLDER, new_id)
    commit = _git(repo, "commit-tree", tree, "-p", base, input=msg).strip()
    return commit, new_id


def append(repo, entry_text, also=(), message=None, tries=5, before_push=None, remote="origin", branch="main"):
    entry = check_entry(entry_text)
    for attempt in range(1, tries + 1):
        _git(repo, "fetch", "-q", remote, branch)
        base = _git(repo, "rev-parse", "%s/%s" % (remote, branch)).strip()
        commit, new_id = build_commit(repo, base, entry, list(also), message)
        if before_push:
            before_push(attempt)
        try:
            _git(repo, "push", "-q", remote, "%s:refs/heads/%s" % (commit, branch))
        except LogError:
            continue  # someone pushed first: fetch and take the next free ID again
        _sync_local(repo, list(also), remote, branch)
        return new_id
    raise LogError("couldn't push after %d tries; another session may be writing a lot. Try again shortly." % tries)


def _sync_local(repo, also, remote, branch):
    """Bring a local checkout of the branch up to date; the edits in the --also files are now in the pushed commit."""
    try:
        if _git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip() != branch:
            # On another branch: leave it alone, but show the --also files as pushed (L-NEXT filled in), not as edited.
            for path in also:
                (Path(repo) / path).write_text(_git(repo, "show", "%s/%s:%s" % (remote, branch, path)), encoding="utf-8")
            print("pushed to %s; this checkout is on another branch, so merge %s/%s into it when ready"
                  % (branch, remote, branch), file=sys.stderr)
            return
        if also:
            _git(repo, "checkout", "HEAD", "--", *also)
        _git(repo, "fetch", "-q", remote, branch)
        _git(repo, "merge", "-q", "--ff-only", "%s/%s" % (remote, branch))
    except LogError as e:
        print("! pushed, but the local checkout wasn't fast-forwarded: %s" % e, file=sys.stderr)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("next")
    a = sub.add_parser("append")
    a.add_argument("entry", help="a file holding one entry headed `## L-NEXT — date — lane — title`")
    a.add_argument("--also", nargs="*", default=[], help="other memory files to commit with it (L-NEXT is filled in)")
    a.add_argument("-m", "--message", help="commit message; L-NEXT is filled in")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "next":
            _git(ROOT, "fetch", "-q", "origin", "main")
            print(next_id(_show(ROOT, "origin/main", LOG), _show(ROOT, "origin/main", ARCHIVE)))
        else:
            print(append(ROOT, Path(args.entry).read_text(encoding="utf-8"), args.also, args.message))
    except LogError as e:
        print("! " + str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
