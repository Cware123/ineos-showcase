#!/usr/bin/env python3
"""Check writing that goes out under Charlie's name against system/VOICE.md, before it's handed over.

Charlie often sends what INEOS writes without reading it (7 Dec 2026, L-0289), so INEOS is the last check.
This runs the mechanical parts of VOICE.md's "Before it goes out": the Never list, dashes, US spelling,
length by kind, the opening and the sign-off. It can't judge whether a claim is in the Capability Map or
whether Charlie would say it; those stay with the writer, every time.

    python3 tools/voice/check.py letter FILE...   # a cover letter or application note (150–300 words)
    python3 tools/voice/check.py email FILE...    # an email to a boss, client or recruiter
    python3 tools/voice/check.py message FILE...  # a short message or form answer

FILE is plain text (a .txt, or an .html whose tags are stripped). Exit 1 if anything is found.
Standard library only.
"""

import html
import re
import sys
from pathlib import Path

# VOICE.md, Words: Never.
NEVER = [
    "elite", "world-class", "world class", "exceptional", "passionate about", "thrilled", "leverage",
    "dynamic", "proven track record", "testament to", "hit the ground running", "furthermore",
    "i am writing to express", "express my interest", "neck of the woods", "straight with you",
]
# Closing offers (VOICE.md: never end on an offer of more).
OFFERS = ["let me know if", "happy to provide", "please don't hesitate", "do not hesitate", "feel free to",
          "would you like me to"]
# Email register (VOICE.md table: "Thanks," and "Charlie"; from his own replies, L-0288).
STIFF = ["kind regards", "best regards", "yours sincerely", "yours faithfully", "i look forward to receiving",
         "please find attached"]
# Common US spellings he has asked to avoid (VOICE.md: UK/NZ spelling).
US = {"color": "colour", "organize": "organise", "organized": "organised", "organizing": "organising",
      "realize": "realise", "realized": "realised", "center": "centre", "favorite": "favourite",
      "behavior": "behaviour", "neighbor": "neighbour", "traveled": "travelled", "traveling": "travelling",
      "fertilize": "fertilise", "fertilizing": "fertilising", "analyze": "analyse", "program": "programme",
      "license": "licence", "practicing": "practising", "aluminum": "aluminium", "gray": "grey",
      "catalog": "catalogue", "defense": "defence", "jewelry": "jewellery", "mold": "mould"}
# Places that take macrons (VOICE.md).
MACRONS = {"Wanaka": "Wānaka", "Whangaparaoa": "Whangaparāoa", "Rawhiti": "Rāwhiti", "Orakei": "Ōrākei",
           "Taupo": "Taupō", "Maori": "Māori"}
LENGTH = {"letter": (150, 300), "email": (10, 220), "message": (1, 120)}


def text_of(path):
    raw = Path(path).read_text(encoding="utf-8")
    if path.endswith((".html", ".htm")):
        raw = re.sub(r"(?is)<(style|script)[^>]*>.*?</\1>", " ", raw)
        raw = re.sub(r"(?i)<br\s*/?>|</p>", "\n", raw)
        raw = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return raw


def problems(kind, text):
    out, low = [], text.lower()
    words = re.findall(r"[A-Za-zĀ-ūā-ū'’]+", text)
    lo, hi = LENGTH[kind]
    if not lo <= len(words) <= hi:
        out.append("length: %d words; a %s is %d–%d." % (len(words), kind, lo, hi))
    if "—" in text or "–-" in text or re.search(r"\w ?-- ?\w", text):
        out.append("a dash: use a full stop, comma or colon (VOICE.md: never em dashes).")
    for w in NEVER:
        if re.search(r"\b%s\b" % re.escape(w), low) and not (w == "elite" and "elite dog walking" in low):
            out.append('"%s" is on the Never list.' % w)
    tail = low.strip()[-400:]
    for w in OFFERS:
        if w in tail:
            out.append('ends on an offer ("%s"): stop at the sign-off.' % w)
    if kind == "email":
        for w in STIFF:
            if w in low:
                out.append('"%s" is stiffer than he writes: "Thanks," and "Charlie".' % w)
        if re.search(r"\bthank you\b", low):
            out.append('"Thank you": he writes "Thanks".')
        if re.search(r"\+?\d[\d ]{8,}\d", text.strip()[-120:]):
            out.append("a phone number in the sign-off: he leaves it out of a short email.")
    for us, uk in US.items():
        if re.search(r"\b%s\b" % us, low) and not (us == "program" and "programme" in low):
            out.append('US spelling "%s": write "%s".' % (us, uk))
    for plain, marked in MACRONS.items():
        if marked and re.search(r"\b%s\b" % plain, text):
            out.append('"%s" needs its macron: "%s".' % (plain, marked))
    first = next((l.strip() for l in text.splitlines() if l.strip()), "")
    if not re.match(r"(?i)^(hi|kia ora|hey|dear)\b", first) and kind != "message":
        out.append('opening "%s": start "Hi …," or "Kia ora …,".' % first[:40])
    return out


def main(argv):
    if len(argv) < 3 or argv[1] not in LENGTH:
        print(__doc__)
        return 2
    bad = 0
    for path in argv[2:]:
        found = problems(argv[1], text_of(path))
        print("%s: %s" % (path, "OK" if not found else "\n  - " + "\n  - ".join(found)))
        bad += bool(found)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
