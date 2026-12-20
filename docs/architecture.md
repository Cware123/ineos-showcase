# Architecture

INEOS is a Git repository that an AI coding agent (Claude Code) works in, plus scheduled sessions and a private website. Its memory is plain text: Markdown records the agent reads at the start of every session and writes through small tools. Code changes go through pull requests that I review and merge.

```mermaid
flowchart TB
  subgraph Rules["Rules (always loaded)"]
    F[The floor: 12 rules for anyone]
    S[My standing instructions]
    C[Project contract: lanes, memory, standards]
  end
  subgraph Main["main branch: the shared record"]
    B[Brief: where things stand, with pointers]
    L[Learning log: every durable fact, decision or correction]
    M[Mistakes ledger]
    CM[Capability map: what I can show, and what I can't claim]
    D[Lane documents and research findings]
  end
  subgraph Private["Private branches, never merged into main"]
    G[Garmin and Strava records]
    J[Journal captures]
    H[ChatGPT history]
    A[Applications: CVs and letters]
    DD[Daily dispatches and the cost record]
  end
  Rules --> Session
  Session[A session: chat or scheduled] -->|reads| B
  Session -->|appends through tools| L
  Session -->|appends| M
  Session -->|reads only what it needs| Private
  Night[Overnight research session] --> DD
  DD --> Web[Private website, behind a login]
  Main --> Web
  Boards[Employers' job boards] --> Reader[Job-board reader] --> Session
  Watch[Garmin and Strava] --> G
```

## Choices worth explaining

- **Text, not a database.** Everything is Markdown and JSON in Git. Every change has a date, a reason and a way back, and the agent reads it as easily as I do.
- **The brief is an index, not the evidence.** Each line points to the log entry or record behind it, and the source wins if they disagree.
- **Private branches by default.** Health, history and anything about other people live on branches that are fetched when needed and never merged into `main`. Nothing personal goes into the shared record beyond a short, dated conclusion.
- **Two sessions can write at once,** so log entries get their IDs at commit time (`tools/memory_log.py`), not when they're drafted.
- **Scheduled work runs while I'm asleep,** so it uses none of my attention during the day, and its cost is recorded the next morning.
- **Small tools over big ones.** Each tool does one job with the standard library only. No new dependency, service or database without a demonstrated need.
