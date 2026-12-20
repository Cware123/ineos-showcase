# Tools

Four tools from the private repository, unchanged apart from removing personal details. Each uses the Python standard library only. They're written to run against the private repository's files (`memory/`, `system/`, the watchlist), so here they're for reading rather than running.

| Tool | What it does |
|---|---|
| `voice_check.py` | Checks anything going out under my name against my written voice guide: the never-use list, dashes, US spelling, length by kind, and how I open and sign off. It catches the mechanical slips; whether a claim is true stays with the writer. |
| `mistakes_ledger.py` | Appends to the mistakes ledger, checks its format, gives weekly stats (caught by INEOS or by me; how strong the preventions are), and runs the end-of-session review. It refuses new entries while an old prevention is overdue. |
| `memory_log.py` | Appends a learning-log entry and gives it the next free ID at commit time, so two sessions writing at once don't collide. |
| `job_boards.py` | Reads the employers on my watchlist straight from their job boards (Ashby, Workable, Greenhouse, SmartRecruiters, Lever, Breezy) and lists roles posted since a date. Read-only: it sends nothing about me anywhere. |
