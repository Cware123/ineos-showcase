# INEOS

A personal operating system I designed and run with AI, built since October 2026. This repository shows how it works and how it's kept honest. My own records stay private, so everything here is either the design itself, a tool lifted from it, or a made-up example.

**In short:** four lanes (training, research and learning, everyday life, and life design), one memory, an overnight research routine that writes me a morning briefing, a job-board reader, coaching from my watch's full records, and a set of rules that stop it flattering me, inventing things or keeping me hooked.

**How it was built:** I set the architecture, the rules and every change to them. The code is written by AI (Claude Code) under my direction. Changes go in through pull requests, which I merge.

| | |
|---|---|
| Running since | 23 October 2026 |
| Learning-log entries | over 400 |
| Pull requests | about 140 |
| Mistakes recorded, with what now prevents each | 34 (17 caught by me, 17 by INEOS) |
| Research findings written up | 41 |

---

## 1. Why I built it

I wanted one place that understood me across training, work, learning and life, and that I could trust to tell me when I was wrong. Chat assistants forget, agree too easily, and can't tell what you said apart from what they guessed. I wanted a tool, not a crutch: something that does useful work in the background and gets out of the way.

## 2. What it does

- **Four lanes, one record.** Athlete (training and recovery), Research and Learning, Harvest (capturing ordinary life in my own words), and Life Design (work, place and direction). They share principles, not one undifferentiated pile of memory.
- **A morning dispatch.** A scheduled session runs overnight and writes a short briefing: where things stand, one finding worth knowing, a short lesson card with a recall question from an earlier one, and one next step, which can be "leave it alone".
- **Coaching from the whole record.** Garmin and Strava data come in through their own pipelines and are read lap by lap, never from averages. Wearable numbers are treated as estimates.
- **Job search by direction, not keyword.** A watchlist of organisations in the directions I care about, with a reader that pulls new roles from their own job boards (Ashby, Workable, Greenhouse, SmartRecruiters, Lever, Breezy). It's in `tools/job_boards.py`.
- **Writing in my voice.** Anything that goes out under my name is checked against a written guide to how I actually write, and a script catches the stock phrases, dashes and US spelling I'd never use (`tools/voice_check.py`).
- **Its own interface.** A private website with the briefing, training, findings and the system pages, behind a login.

The architecture is in [`docs/architecture.md`](docs/architecture.md).

## 3. How it's kept honest

This is the part I'd most want someone to look at. Most AI demos show what a system can do. The harder problem is stopping it going wrong quietly.

- **Every claim carries how it's known.** Recorded, said by me, inferred, being tested, learned over time, or unknown, each with its own marker, so a guess can never pass for a fact. See [`docs/how-it-knows.md`](docs/how-it-knows.md).
- **A floor of twelve rules** that holds for anyone INEOS is ever built for: honest about being an AI, no pressure or hooks, no using what it knows against you, use is never a measure of success, no invention, and you can take your data and leave in a minute. See [`docs/the-floor.md`](docs/the-floor.md).
- **It doesn't agree to please.** Where a plan of mine is in question, it judges it first as if it were someone else's, from the evidence, then weighs it against what I want. If it thinks I'm wrong, it says so once, with why, and leaves the call to me.
- **A mistakes ledger.** Every miss, whoever caught it, becomes an entry: what happened, why, and the strongest prevention that fits, ranked code, then hook, then test, then checklist, then note. A script refuses new entries while an old fix is overdue. See [`tools/mistakes_ledger.py`](tools/mistakes_ledger.py) and [`examples/mistake.md`](examples/mistake.md).
- **A cost record.** What each session costs is logged every morning, so background work has to earn its keep.

## 4. What went wrong, and what changed

- **A night session that did nothing.** On its first night, the overnight research task started in a fresh session that had no access to the repository, so it did no work. Fix: it moved into a dedicated session with the repository attached, checked to read and write before it was trusted with the night.
- **A test that passed on a broken file.** A merge left two copies of the floor's rules in one file; the test only checked the words were present, so it stayed green. Fix: the test now fails unless the heading appears exactly once, and I confirmed it fails on the old file.
- **Telling instead of showing.** It once put my own explanation of a project onto my CV, word for word. Fix: what I explain to INEOS about purpose or strategy guides the work but never becomes outward wording, and lines that claim things about me are cut so the evidence can speak.

## 5. What it shows

That I can take a messy, human process, turn it into a working system with AI, set rules that keep it honest, and keep improving it from what goes wrong.

---

## What's here

| Path | What it is |
|---|---|
| [`docs/architecture.md`](docs/architecture.md) | How the parts fit together, with a diagram |
| [`docs/the-floor.md`](docs/the-floor.md) | The twelve rules that hold for anyone |
| [`docs/how-it-knows.md`](docs/how-it-knows.md) | Markers, the decision protocol and the self-improvement loop |
| [`tools/`](tools/) | Four tools lifted from the private repository, unchanged apart from removing personal details |
| [`examples/`](examples/) | A made-up log entry, briefing and mistake, in the real formats |

## What isn't here, on purpose

My learning log, health and training records, ChatGPT history, journal, applications and anything about other people. In the real system each of these lives on its own private branch that is never merged into the main one. Being private by construction is part of the design: an instance built for someone else would hold only their record, in their own account.
