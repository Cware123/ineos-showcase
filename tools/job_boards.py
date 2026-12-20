#!/usr/bin/env python3
"""Read the employment watchlist's job boards and list roles posted since a date.

    python3 tools/jobs/boards.py                     # every watched board, roles from the last 7 days, NZ
    python3 tools/jobs/boards.py --since 2026-12-01 --countries NZ,AU
    python3 tools/jobs/boards.py --only Halter --all  # one organisation, every open role in the countries

Employers' own applicant-tracking boards carry roles that keyword searches on SEEK miss (the INEOS 2.0 audit,
`system/amendments/2026-12-13-ineos-2.0-audit.md`; L-0351). Each organisation in
`domains/life/employment/WATCHLIST.md` names its board as `kind:name`; this reads the board's public JSON feed and
prints what is new, in Markdown. Boards are read through Jina Reader by default (free, and the route this
environment allows); `--direct` reads them straight.

Kinds: ashby, workable, greenhouse, smartrecruiters, breezy, lever. A board written any other way (a careers page,
SEEK) is listed at the end as "check by hand". Organisations whose status is `not suitable` or `rejected` are
skipped. Read-only: it writes nothing and sends nothing about Charlie anywhere. Standard library only.
"""

import argparse
import json
import re
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WATCHLIST = ROOT / "domains" / "life" / "employment" / "WATCHLIST.md"
READER = "https://r.jina.ai/"
FEEDS = {
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{name}",
    "workable": "https://apply.workable.com/api/v1/widget/accounts/{name}",
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{name}/jobs",
    "smartrecruiters": "https://api.smartrecruiters.com/v1/companies/{name}/postings",
    "breezy": "https://{name}.breezy.hr/json",
    "lever": "https://api.lever.co/v0/postings/{name}?mode=json",
}
COUNTRY_NAMES = {"NZ": ("new zealand", "aotearoa"), "AU": ("australia",)}
NZ_PLACES = ("auckland", "wellington", "christchurch", "hamilton", "tauranga", "dunedin", "nelson", "queenstown",
             "wanaka", "wānaka", "napier", "palmerston north", "invercargill", "whangarei", "whangārei", "rotorua",
             "new plymouth", "morrinsville", "ashburton", "kāpiti", "kapiti", "orewa")
SKIP = ("not suitable", "rejected")
STATUSES = ("watching", "applied", "not now", "not suitable", "not enough evidence", "revisit if", "rejected")


# ---------------------------------------------------------------- the watchlist

def watchlist(text):
    """Rows of the first Markdown table whose header starts `| Organisation`: dicts keyed by lower-case header."""
    rows, header = [], None
    for line in text.splitlines():
        if not line.startswith("|"):
            if header and rows:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            if cells and cells[0].lower() == "organisation":
                header = [c.lower() for c in cells]
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        rows.append(dict(zip(header, cells + [""] * (len(header) - len(cells)))))
    return rows


def board(cell):
    """`ashby:halter` → ("ashby", "halter"); anything else → (None, the cell)."""
    m = re.fullmatch(r"`?([a-z]+):([A-Za-z0-9._-]+)`?", cell.strip())
    if m and m.group(1) in FEEDS:
        return m.group(1), m.group(2)
    return None, cell.strip()


def status_of(cell):
    s = cell.strip().lower()
    return next((k for k in STATUSES if s.startswith(k)), s)


# ---------------------------------------------------------------- reading a feed

def extract_json(text):
    """The JSON in a response: as is, or after Jina Reader's header lines."""
    text = text.strip()
    starts = [i for i in (text.find("{"), text.find("[")) if i >= 0]
    if not starts:
        raise ValueError("no JSON in the response")
    data = json.loads(text[min(starts):])
    # Asked for JSON, Jina Reader wraps the page in its own envelope: {"code": 200, "data": {"content": "<the page>"}}
    if isinstance(data, dict) and isinstance(data.get("data"), dict) and isinstance(data["data"].get("content"), str):
        return extract_json(data["data"]["content"])
    return data


def fetch(kind, name, direct=False, timeout=60):
    url = FEEDS[kind].format(name=name)
    headers = {"User-Agent": "ineos-boards/1"}
    if direct:
        headers["Accept"] = "application/json"
    req = urllib.request.Request(url if direct else READER + url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return extract_json(res.read().decode("utf-8", "replace"))


def _day(value):
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):  # Lever: milliseconds since the epoch
        return datetime.fromtimestamp(value / 1000, timezone.utc).date().isoformat()
    return str(value)[:10]


def roles(kind, data):
    """Normalise a feed to [{title, place, country, published, url}]. `country` is the feed's own words."""
    out = []
    if kind == "ashby":
        for j in data.get("jobs", []):
            if j.get("isListed") is False:
                continue
            addr = ((j.get("address") or {}).get("postalAddress") or {})
            out.append({"title": j.get("title", "").strip(), "place": j.get("location") or addr.get("addressLocality") or "",
                        "country": addr.get("addressCountry") or "", "published": _day(j.get("publishedAt")),
                        "url": j.get("jobUrl"), "remote": bool(j.get("isRemote"))})
    elif kind == "workable":
        for j in data.get("jobs", []):
            out.append({"title": j.get("title", "").strip(), "place": j.get("city") or "", "country": j.get("country") or "",
                        "published": _day(j.get("published_on") or j.get("created_at")), "url": j.get("url"),
                        "remote": bool(j.get("telecommuting"))})
    elif kind == "greenhouse":
        for j in data.get("jobs", []):
            loc = (j.get("location") or {}).get("name", "")
            out.append({"title": j.get("title", "").strip(), "place": loc, "country": loc,
                        "published": _day(j.get("first_published") or j.get("updated_at")), "url": j.get("absolute_url"),
                        "remote": "remote" in loc.lower()})
    elif kind == "smartrecruiters":
        company = data.get("_company", "")
        for j in data.get("content", []):
            loc = j.get("location") or {}
            out.append({"title": j.get("name", "").strip(), "place": loc.get("city") or "",
                        "country": loc.get("fullLocation") or loc.get("country") or "",
                        "published": _day(j.get("releasedDate")),
                        "url": "https://jobs.smartrecruiters.com/%s/%s" % (company, j.get("id")) if company else j.get("ref"),
                        "remote": bool(loc.get("remote"))})
    elif kind == "breezy":
        for j in data if isinstance(data, list) else []:
            loc = j.get("location") or {}
            out.append({"title": j.get("name", "").strip(), "place": loc.get("name") or "",
                        "country": (loc.get("country") or {}).get("name") or (loc.get("country") or {}).get("id") or "",
                        "published": _day(j.get("published_date")), "url": j.get("url"), "remote": bool(loc.get("is_remote"))})
    elif kind == "lever":
        for j in data if isinstance(data, list) else []:
            loc = (j.get("categories") or {}).get("location") or ""
            out.append({"title": j.get("text", "").strip(), "place": loc, "country": loc,
                        "published": _day(j.get("createdAt")), "url": j.get("hostedUrl"),
                        "remote": "remote" in loc.lower() or j.get("workplaceType") == "remote"})
    return out


def in_countries(role, countries):
    """True when the role's place or country names one of `countries` (codes: NZ, AU)."""
    words = ("%s %s" % (role.get("country", ""), role.get("place", ""))).lower()
    for code in countries:
        code = code.upper()
        if code.lower() == role.get("country", "").strip().lower():
            return True
        if any(n in words for n in COUNTRY_NAMES.get(code, ())):
            return True
        if code == "NZ" and any(p in words for p in NZ_PLACES):
            return True
    return False


def keep_title(title, titles_cell):
    """The watchlist's `titles` cell, words separated by `/`, narrows a big board (a council) to the roles that matter."""
    words = [w.strip().lower() for w in titles_cell.split("/") if w.strip() and w.strip() not in ("—", "-")]
    return not words or any(w in title.lower() for w in words)


# ---------------------------------------------------------------- the report

def report(rows, since, countries, read, only=None):
    """Markdown: new roles per organisation, then boards that couldn't be read, then boards to check by hand.
    `read(kind, name)` returns a feed's JSON (injected, so tests make no network calls)."""
    found, failed, by_hand, checked = [], [], [], 0
    for row in rows:
        org = row.get("organisation", "").strip("* ")
        if not org or (only and only.lower() not in org.lower()):
            continue
        if status_of(row.get("status", "")) in SKIP:
            continue
        kind, name = board(row.get("board", ""))
        if kind is None:
            if name and name not in ("—", "-"):
                by_hand.append((org, name))
            continue
        try:
            data = read(kind, name)
        except Exception as exc:  # one board failing never stops the rest
            failed.append((org, "%s:%s" % (kind, name), str(exc)[:80]))
            continue
        if kind == "smartrecruiters" and isinstance(data, dict):
            data = dict(data, _company=name)
        checked += 1
        new = [r for r in roles(kind, data) if (since is None or (r["published"] or "") >= since)
               and in_countries(r, countries) and keep_title(r["title"], row.get("titles", ""))]
        if new:
            found.append((org, row.get("direction", ""), sorted(new, key=lambda r: r["published"] or "", reverse=True)))
    lines = ["# New on the watched boards", "",
             "*%d boards read%s, in %s. Read %s.*" % (checked, ", roles since %s" % since if since else "",
                                                      ", ".join(countries), date.today().isoformat()), ""]
    if not found:
        lines.append("Nothing new.")
    for org, direction, new in found:
        lines.append("## %s%s" % (org, " · " + direction if direction else ""))
        for r in new:
            lines.append("- %s · %s%s · posted %s · %s" % (r["title"], r["place"] or r["country"],
                                                          " (remote)" if r.get("remote") else "", r["published"] or "?", r["url"]))
        lines.append("")
    if failed:
        lines += ["", "**Couldn't read:** " + "; ".join("%s (%s): %s" % f for f in failed)]
    if by_hand:
        lines += ["", "**Check by hand:** " + "; ".join("%s (%s)" % b for b in by_hand)]
    return "\n".join(lines).rstrip() + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--watchlist", default=str(WATCHLIST))
    ap.add_argument("--since", help="YYYY-MM-DD; default 7 days ago")
    ap.add_argument("--all", action="store_true", help="every open role, whatever its date")
    ap.add_argument("--countries", default="NZ", help="comma-separated: NZ, AU")
    ap.add_argument("--only", help="one organisation (part of its name)")
    ap.add_argument("--direct", action="store_true", help="read boards directly, not through Jina Reader")
    args = ap.parse_args(argv)
    since = None if args.all else (args.since or (date.today() - timedelta(days=7)).isoformat())
    rows = watchlist(Path(args.watchlist).read_text(encoding="utf-8"))
    sys.stdout.write(report(rows, since, [c.strip() for c in args.countries.split(",") if c.strip()],
                            lambda k, n: fetch(k, n, direct=args.direct), only=args.only))
    return 0


if __name__ == "__main__":
    sys.exit(main())
