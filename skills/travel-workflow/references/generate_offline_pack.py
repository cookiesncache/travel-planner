#!/usr/bin/env python3
"""Generate a travel-planner offline pack from a JSON payload built from the plan.

Two files, written next to the plan (see offline-pack.md):
  <stem>-offline.pdf   traveler copy: contacts, bookings with confirmation
                       numbers, day by day, good to know
  <stem>-share.pdf     share copy for someone at home: the same trip with no
                       confirmation numbers, booking references, money, access
                       codes or private notes

Both are generated, labeled, never hand-edited views of the plan, the same
discipline as the spending file. Regenerate; don't edit.

Redaction is enforced here, not left to the caller:
  * The share copy is built from a whitelist of fields. Booking `confirmation`,
    `refs`, `pay_in_person`, `notes`, `access`, contact `ref`, and
    `good_to_know` never reach it.
  * Every confirmation/reference/access string in the payload is then masked
    anywhere it appears in share-copy text (a confirmation number written into a
    day line, say), and the finished share HTML is scanned once more. If one
    still shows, the share copy is not written and the script exits 3.
  * A payload key that names a passport, ID, card or birth date, or a string
    that looks like a payment card number, is refused (exit 4).

PDF rendering uses a headless Chromium-family browser (Edge, Chrome, Chromium,
Brave) with a throwaway profile, so there is no Python dependency and the user's
own browser profile is never touched. With no browser, or when it fails,
LibreOffice prints a plainer layout, also with a throwaway profile. With neither,
or with --html-only, the .html files are kept instead; open one and
Print -> Save as PDF.

Payload (all text fields are plain strings; **bold** is honored):
  {
    "trip": {"title", "dates", "summary", "plan_file", "spending_file"},
    "contacts": [ {"label", "name", "address", "phone", "for", "note",
                   "ref"} ],                          # ref: traveler copy only
    "bookings": [ {"when", "what", "detail", "confirmation", "refs": [],
                   "address", "phone", "times", "includes",
                   "pay_in_person", "notes", "access"} ],
    "days": [ {"title", "stay",
               "items": ["text" | {"time", "text"}], "watch": ["text"]} ],
    "good_to_know": ["text"],                         # traveler copy only
    "share_notes": ["text"]                           # share copy only
  }

Usage:
  python generate_offline_pack.py pack.json <out-dir> <stem> [--html-only] [--tz Area/City]
  python generate_offline_pack.py --demo

Prints a JSON result: the files written, their format (pdf | html | mixed), the
browser found, what made the PDFs (browser | libreoffice), how many strings were
masked in the share copy, and any warnings.
Exit codes: 0 ok · 2 usage · 3 share copy failed its leak check · 4 refused
payload · 5 could not write a file (e.g. the PDF is open in a viewer).

--tz is the traveler's time zone, for the "generated" time on both copies. In the
cloud the computer's clock is UTC, so without it an evening pack can carry the
next day's date. The zone is printed beside the time either way.
"""

import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import zoneinfo
from pathlib import Path

SHARE_DROP_BOOKING = ("confirmation", "refs", "pay_in_person", "notes", "access")
FORBIDDEN_KEY = re.compile(
    r"passport|national_id|id_number|ssn|social_security|card_number|cardnumber|"
    r"\bcvv\b|\bcvc\b|\bpan\b|date_of_birth|\bdob\b|birthdate|iban|routing|account_number",
    re.I)
ITEM_ID = re.compile(r"`?\b[a-z0-9]{2,5}-(?:bk|tk|rm)\d+[a-z]?\b`?")
MASK = "(in traveler copy)"


class PackError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


# ---------------------------------------------------------------- validation

def _walk(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _walk(v, "%s.%s" % (path, k) if path else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk(v, "%s[%d]" % (path, i))
    else:
        yield path, obj


def _luhn_ok(digits):
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        alt = not alt
    return total % 10 == 0


def _secret_tokens(payload):
    """Every confirmation / reference / access string, plus its digit-bearing
    tokens, so 'Trip ID 5550001234' also masks a bare '5550001234'."""
    raw = []
    for b in payload.get("bookings") or []:
        raw.append(b.get("confirmation"))
        raw.extend(b.get("refs") or [])
        raw.append(b.get("access"))
    for c in payload.get("contacts") or []:
        raw.append(c.get("ref"))
    secrets = set()
    for s in raw:
        if not s or not isinstance(s, str):
            continue
        s = s.strip()
        if len(s.lstrip("#")) >= 5:
            secrets.add(s)
            secrets.add(s.lstrip("#"))
        for tok in re.findall(r"#?[A-Za-z0-9][A-Za-z0-9-]{3,}", s):
            tok = tok.lstrip("#")
            if len(tok) >= 5 and re.search(r"\d", tok):
                secrets.add(tok)
    return sorted(secrets, key=len, reverse=True)


def validate(payload):
    if not isinstance(payload, dict) or not (payload.get("trip") or {}).get("title"):
        raise PackError(4, "payload needs trip.title")
    if not (payload.get("bookings") or payload.get("days")):
        raise PackError(4, "payload has no bookings and no days; nothing to put in a pack")
    for path, _ in _walk(payload):
        last = re.split(r"[.\[]", path)[-1] if path else ""
        if FORBIDDEN_KEY.search(last):
            raise PackError(4, "refused: field %r looks like a passport, ID, card, bank or "
                               "birth-date field; those never go in a pack" % path)
    known = set(_secret_tokens(payload))
    for path, value in _walk(payload):
        if not isinstance(value, str):
            continue
        for m in re.finditer(r"(?<!\d)(?:\d[ -]?){14,15}\d(?!\d)", value):
            digits = re.sub(r"\D", "", m.group(0))
            if (len(digits) in (15, 16) and digits[0] in "3456" and _luhn_ok(digits)
                    and digits not in known):
                raise PackError(4, "refused: %s holds what looks like a payment card number; "
                                   "card numbers never go in a pack" % path)


# ---------------------------------------------------------------- rendering

def _fmt(text):
    """Escape, drop plugin item IDs, honor **bold**, strip stray backticks."""
    if text is None:
        return ""
    s = ITEM_ID.sub("", str(text))
    s = re.sub(r"\s{2,}", " ", s).strip()
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return s.replace("`", "")


def _tel(phone):
    num = re.sub(r"[^\d+]", "", phone or "")
    if len(re.sub(r"\D", "", num)) < 3:
        return _fmt(phone)
    return '<a href="tel:%s">%s</a>' % (html.escape(num, quote=True), _fmt(phone))


def _phones(value):
    if not value:
        return ""
    items = value if isinstance(value, list) else [value]
    return " · ".join(_tel(p) for p in items if p)


def _map(address):
    if not address:
        return ""
    q = urllib.parse.quote_plus(str(address))
    return '<a href="https://www.google.com/maps/search/?api=1&amp;query=%s">%s</a>' % (
        q, _fmt(address))


def _now(tz, warnings):
    """The current time in the traveler's zone, or on this computer's clock."""
    if tz:
        try:
            return datetime.datetime.now(zoneinfo.ZoneInfo(tz))
        except (zoneinfo.ZoneInfoNotFoundError, ValueError, OSError):
            # a misspelled name, or Windows without the tzdata package
            warnings.append("time zone %r isn't available here; the copies show this "
                            "computer's time instead" % tz)
    return datetime.datetime.now().astimezone()


def _generated_label(now):
    hour = now.hour % 12 or 12
    zone = now.tzname() or ""
    if re.match(r"[+-]\d", zone):                         # zones with no letters, e.g. "-03"
        zone = "UTC" + zone
    return ("%s %d, %d %d:%02d %s %s" % (now.strftime("%b"), now.day, now.year, hour, now.minute,
                                         "AM" if now.hour < 12 else "PM", zone)).rstrip()


CSS = """
@page { margin: 12mm 11mm; }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", -apple-system, "Helvetica Neue", Arial, sans-serif;
       font-size: 10pt; line-height: 1.38; color: #1d1d1b; margin: 0; }
.wrap { max-width: 820px; margin: 0 auto; padding: 14px; }
h1 { font-size: 19pt; margin: 0 0 2px; }
.sub { color: #555; margin: 0 0 6px; }
.label { font-size: 8.5pt; color: #6a6a6a; border-left: 3px solid #2f5d50;
         padding: 3px 8px; background: #f3f6f4; margin: 6px 0 12px; }
h2 { font-size: 12pt; color: #fff; background: #2f5d50; padding: 4px 8px;
     margin: 16px 0 6px; break-after: avoid; }
table { width: 100%; border-collapse: collapse; }
th { text-align: left; font-size: 8.5pt; color: #555; border-bottom: 1.5px solid #2f5d50;
     padding: 3px 6px; }
td { vertical-align: top; padding: 5px 6px; border-bottom: 1px solid #ddd; }
tr { break-inside: avoid; }
tr:nth-child(even) td { background: #f7f9f8; }
td.when { white-space: nowrap; font-weight: 600; width: 13%; }
td.conf { font-family: Consolas, "SF Mono", Menlo, monospace; font-weight: 700; width: 22%;
          font-size: 9pt; overflow-wrap: anywhere; }
.what { font-weight: 700; }
.small { font-size: 8.8pt; color: #444; }
.due { font-weight: 700; color: #7a3b00; }
.access { font-family: Consolas, "SF Mono", Menlo, monospace; }
a { color: #1f4f8f; text-decoration: none; }
.sos { border: 2px solid #a33; border-radius: 4px; padding: 6px 10px; }
.sos h2 { background: #a33; margin: -6px -10px 6px; }
.sos ul { margin: 0; padding-left: 16px; }
.sos li { margin: 2px 0; }
.day { break-inside: avoid; border-bottom: 1px solid #ddd; padding: 4px 0 6px; }
.day h3 { font-size: 10.5pt; margin: 4px 0 2px; }
.day .stay { font-size: 8.8pt; color: #555; margin: 0 0 3px; }
.day ul { margin: 0; padding-left: 16px; }
.day li { margin: 1px 0; }
.time { font-weight: 700; white-space: nowrap; }
.watch { color: #7a3b00; list-style: none; margin-left: -13px; }
.notes li { margin: 2px 0; }
.foot { font-size: 8pt; color: #777; margin: 4px 0 0; }
@media screen and (max-width: 640px) {
  table, thead, tbody, tr, td, th { display: block; width: auto !important; }
  thead { display: none; }
  td { border: none; padding: 2px 6px; }
  tr { border-bottom: 1px solid #ccc; padding: 4px 0; }
}
"""


def _contacts_html(contacts, share):
    if not contacts:
        return ""
    lis = []
    for c in contacts:
        bits = ["<strong>%s</strong>" % _fmt(c.get("label"))]
        if c.get("for"):
            bits[0] += ' <span class="small">(%s)</span>' % _fmt(c.get("for"))
        rest = []
        if c.get("name"):
            rest.append(_fmt(c["name"]))
        if c.get("address"):
            rest.append(_map(c["address"]))
        if c.get("phone"):
            rest.append(_phones(c["phone"]))
        if c.get("note"):
            rest.append('<span class="small">%s</span>' % _fmt(c["note"]))
        if not share and c.get("ref"):
            rest.append('<span class="access">%s</span>' % _fmt(c["ref"]))
        lis.append("<li>%s%s</li>" % (bits[0], (": " + " · ".join(rest)) if rest else ""))
    title = "Emergency contacts" if share else "If something goes wrong"
    return '<div class="sos"><h2>%s</h2><ul>%s</ul></div>' % (title, "".join(lis))


def _bookings_html(bookings, share):
    if not bookings:
        return ""
    rows = []
    for b in bookings:
        what = '<div class="what">%s</div>' % _fmt(b.get("what"))
        if b.get("detail"):
            what += '<div class="small">%s</div>' % _fmt(b["detail"])
        details = []
        if b.get("address"):
            details.append(_map(b["address"]))
        if b.get("phone"):
            details.append(_phones(b["phone"]))
        if b.get("times"):
            details.append(_fmt(b["times"]))
        if not share:
            if b.get("includes"):
                details.append("Includes: %s" % _fmt(b["includes"]))
            if b.get("pay_in_person"):
                details.append('<span class="due">Pay in person: %s</span>' % _fmt(b["pay_in_person"]))
            if b.get("access"):
                details.append('Access: <span class="access">%s</span>' % _fmt(b["access"]))
            if b.get("notes"):
                details.append(_fmt(b["notes"]))
        detail_html = "<br>".join(d for d in details if d)
        if share:
            rows.append('<tr><td class="when">%s</td><td>%s</td><td>%s</td></tr>' % (
                _fmt(b.get("when")), what, detail_html))
        else:
            conf = [_fmt(b.get("confirmation"))] if b.get("confirmation") else []
            conf += ['<span class="small">%s</span>' % _fmt(r) for r in (b.get("refs") or []) if r]
            rows.append('<tr><td class="when">%s</td><td>%s</td><td class="conf">%s</td><td>%s</td></tr>'
                        % (_fmt(b.get("when")), what, "<br>".join(conf) or "—", detail_html))
    if share:
        head = "<tr><th>Dates</th><th>What</th><th>Where · phone · times</th></tr>"
        title = "Stays and travel"
    else:
        head = "<tr><th>Dates</th><th>What</th><th>Confirmation</th><th>Details</th></tr>"
        title = "Bookings"
    return "<h2>%s</h2><table><thead>%s</thead><tbody>%s</tbody></table>" % (
        title, head, "".join(rows))


def _days_html(days):
    if not days:
        return ""
    out = ["<h2>Day by day</h2>"]
    for d in days:
        lis = []
        for it in d.get("items") or []:
            if isinstance(it, dict):
                t = it.get("time")
                lis.append("<li>%s%s</li>" % (
                    ('<span class="time">%s</span> ' % _fmt(t)) if t else "", _fmt(it.get("text"))))
            else:
                lis.append("<li>%s</li>" % _fmt(it))
        for w in d.get("watch") or []:
            lis.append('<li class="watch">&#9888; %s</li>' % _fmt(w))
        stay = ('<p class="stay">Night: %s</p>' % _fmt(d["stay"])) if d.get("stay") else ""
        out.append('<div class="day"><h3>%s</h3>%s<ul>%s</ul></div>' % (
            _fmt(d.get("title")), stay, "".join(lis)))
    return "".join(out)


def _notes_html(title, notes):
    notes = [n for n in (notes or []) if n]
    if not notes:
        return ""
    return '<h2>%s</h2><ul class="notes">%s</ul>' % (
        title, "".join("<li>%s</li>" % _fmt(n) for n in notes))


def render(payload, share, now):
    trip = payload.get("trip") or {}
    plan = trip.get("plan_file") or "the trip plan"
    when = _generated_label(now)
    if share:
        label = ("Shared copy · generated %s from %s · itinerary, stays and contacts only; "
                 "confirmation numbers and payment details are left out on purpose · "
                 "a newer copy replaces this one" % (when, plan))
    else:
        label = ("Offline copy · generated %s from %s · don't edit: ask to regenerate after "
                 "any change · check details against your confirmation emails" % (when, plan))
    parts = ['<div class="wrap">',
             "<h1>%s</h1>" % _fmt(trip.get("title")),
             '<p class="sub">%s</p>' % " · ".join(
                 _fmt(x) for x in (trip.get("dates"), trip.get("summary")) if x),
             '<div class="label">%s</div>' % html.escape(label)]
    if share:
        parts.append(_notes_html("For you", payload.get("share_notes")))
    parts.append(_contacts_html(payload.get("contacts"), share))
    parts.append(_bookings_html(payload.get("bookings"), share))
    if not share and payload.get("bookings") and trip.get("spending_file"):
        parts.append('<p class="foot">Amounts due in person are a snapshot; the full money '
                     'breakdown lives in %s, not in this copy.</p>' % _fmt(trip["spending_file"]))
    parts.append(_days_html(payload.get("days")))
    if not share:
        parts.append(_notes_html("Good to know", payload.get("good_to_know")))
    parts.append("</div>")
    title = "%s%s" % (trip.get("title") or "Trip", " (shared copy)" if share else " (offline)")
    return ("<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>%s</title><style>%s</style></head><body>%s</body></html>"
            % (html.escape(title), CSS, "".join(p for p in parts if p)))


# LibreOffice's HTML import reads little of the CSS above: a border on a box lands
# on every line inside it, nth-child does nothing, and one "margin" value is used for
# every side. It gets the same content with these simpler rules instead.
OFFICE_CSS = """
@page { size: %(page)s; margin: 12mm 11mm; }
body, p, li, td, th { font-family: "Liberation Sans", Arial, Helvetica, sans-serif;
       font-size: 9.5pt; color: #1d1d1b; }
h1 { font-family: "Liberation Sans", Arial, sans-serif; font-size: 18pt; margin-top: 0; margin-bottom: 2pt; }
p { margin-top: 0; margin-bottom: 3pt; }
p.h2 { font-size: 12pt; font-weight: bold; color: #2f5d50; margin-top: 12pt; margin-bottom: 4pt;
       border-bottom: 1.5pt solid #2f5d50; page-break-after: avoid; }
p.sos { font-size: 12pt; font-weight: bold; color: #a33333; margin-top: 12pt; margin-bottom: 4pt;
        border-bottom: 1.5pt solid #a33333; page-break-after: avoid; }
p.h3 { font-size: 10.5pt; font-weight: bold; margin-top: 8pt; margin-bottom: 1pt; page-break-after: avoid; }
p.label { font-size: 8pt; color: #666666; }
p.foot { font-size: 8pt; color: #666666; margin-top: 3pt; margin-bottom: 0; }
p.stay { font-size: 8.5pt; color: #444444; page-break-after: avoid; }
.small { font-size: 8.5pt; color: #444444; }
ul { margin-top: 0; margin-bottom: 4pt; }
li { margin-top: 0; margin-bottom: 1pt; }
th { font-size: 8.5pt; color: #555555; text-align: left; }
.what, .time, .due { font-weight: bold; }
.due, .watch { color: #7a3b00; }
a { color: #1f4f8f; text-decoration: none; }
"""
OFFICE_WIDTHS = {3: (16, 34, 50), 4: (14, 28, 22, 36)}


def _page_size():
    """Letter where the locale says North America, else A4. A browser picks this
    itself; LibreOffice has to be told."""
    loc = os.environ.get("LC_ALL") or os.environ.get("LC_PAPER") or os.environ.get("LANG") or ""
    return "8.5in 11in" if re.match(r"(?:en_US|en_CA|es_MX|fr_CA)", loc) else "210mm 297mm"


def _office_html(doc):
    """The rendered page, restyled for LibreOffice. Only markup changes, never text."""
    doc = re.sub(r"<style>.*?</style>",
                 lambda _: "<style>%s</style>" % (OFFICE_CSS % {"page": _page_size()}),
                 doc, count=1, flags=re.S)
    doc = re.sub(r'<div class="sos"><h2>(.*?)</h2>(.*?)</div>',
                 r'<p class="sos">\1</p>\2', doc, flags=re.S)
    doc = re.sub(r"<(h[23])>(.*?)</\1>", r'<p class="\1">\2</p>', doc, flags=re.S)
    doc = re.sub(r'<div class="label">(.*?)</div>', r'<p class="label">\1</p>', doc, flags=re.S)
    doc = re.sub(r'<div class="what">(.*?)</div>', r'<span class="what">\1</span>', doc, flags=re.S)
    doc = re.sub(r'<div class="small">(.*?)</div>', r'<br><span class="small">\1</span>', doc, flags=re.S)

    def table(m):
        body = m.group(0)
        widths = OFFICE_WIDTHS[body.split("</tr>", 1)[0].count("<th>")]
        body = body.replace("<table>", '<table width="100%" border="1" bordercolor="#dddddd" '
                                       'cellpadding="4" cellspacing="0">'
                            + "".join('<col width="%d%%">' % w for w in widths), 1)
        return body.replace("<td", '<td valign="top"')

    return re.sub(r"<table>.*?</table>", table, doc, flags=re.S)


def _share_payload(payload, secrets):
    """Whitelist copy for the share render, with every secret masked."""
    pattern = None
    if secrets:
        pattern = re.compile("|".join(
            r"(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(s) for s in secrets), re.I)
    count = [0]

    def mask(v):
        if isinstance(v, str) and pattern is not None:
            new, n = pattern.subn(MASK, v)
            count[0] += n
            return new
        if isinstance(v, list):
            return [mask(x) for x in v]
        if isinstance(v, dict):
            return {k: mask(x) for k, x in v.items()}
        return v

    out = {
        "trip": mask(dict(payload.get("trip") or {})),
        "contacts": [mask({k: v for k, v in c.items() if k != "ref"})
                     for c in payload.get("contacts") or []],
        "bookings": [mask({k: v for k, v in b.items() if k not in SHARE_DROP_BOOKING})
                     for b in payload.get("bookings") or []],
        "days": mask(payload.get("days") or []),
        "share_notes": mask(payload.get("share_notes") or []),
    }
    return out, count[0]


def _leak_check(share_html, secrets):
    text = html.unescape(re.sub(r"<[^>]+>", " ", share_html))
    hrefs = " ".join(urllib.parse.unquote_plus(h) for h in re.findall(r'href="([^"]+)"', share_html))
    hay = (text + " " + hrefs).lower()
    return [s for s in secrets if re.search(
        r"(?<![a-z0-9])%s(?![a-z0-9])" % re.escape(s.lower()), hay)]


# ---------------------------------------------------------------- PDF output

def find_browser():
    override = os.environ.get("TRAVEL_PLANNER_BROWSER")
    if override:
        return override if (os.path.isfile(override) or shutil.which(override)) else None
    candidates = []
    if sys.platform.startswith("win"):
        for base in (os.environ.get("PROGRAMFILES(X86)"), os.environ.get("PROGRAMFILES"),
                     os.environ.get("LOCALAPPDATA")):
            if base:
                candidates += [os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"),
                               os.path.join(base, "Google", "Chrome", "Application", "chrome.exe"),
                               os.path.join(base, "BraveSoftware", "Brave-Browser", "Application",
                                            "brave.exe"),
                               os.path.join(base, "Chromium", "Application", "chrome.exe")]
    elif sys.platform == "darwin":
        candidates += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                       "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                       "/Applications/Chromium.app/Contents/MacOS/Chromium",
                       "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"]
    for c in candidates:
        if os.path.isfile(c):
            return c
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                 "microsoft-edge", "microsoft-edge-stable", "msedge", "chrome", "brave-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def print_pdf(browser, html_path, pdf_path):
    """Print html_path to pdf_path with a throwaway profile.

    Returns None on success, otherwise a short reason for the warning."""
    profile = tempfile.mkdtemp(prefix="tp-pdf-profile-")
    tmp_pdf = pdf_path + ".part"
    try:
        if os.path.exists(tmp_pdf):
            os.remove(tmp_pdf)
        cmd = [browser, "--headless=new", "--disable-gpu", "--no-first-run",
               "--no-default-browser-check", "--disable-extensions",
               "--user-data-dir=%s" % profile, "--no-pdf-header-footer",
               "--print-to-pdf-no-header", "--print-to-pdf=%s" % tmp_pdf,
               Path(html_path).resolve().as_uri()]
        try:
            proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                  timeout=120, check=False)
        except subprocess.TimeoutExpired:
            return "the browser didn't finish within 2 minutes"
        except OSError as exc:
            return "the browser couldn't start (%s)" % exc.strerror
        if not (os.path.isfile(tmp_pdf) and os.path.getsize(tmp_pdf) > 0):
            tail = (proc.stderr or b"").decode("utf-8", "replace").strip().splitlines()[-1:]
            return "the browser exited with code %s and wrote no PDF%s" % (
                proc.returncode, (": " + tail[0][:200]) if tail else "")
        with open(tmp_pdf, "rb") as fh:
            if fh.read(5) != b"%PDF-":
                return "the browser wrote a file that isn't a PDF"
        try:
            os.replace(tmp_pdf, pdf_path)
        except PermissionError:
            raise PackError(5, "could not replace %s; is it open in a PDF viewer? Close it and "
                               "run again" % pdf_path)
        return None
    finally:
        if os.path.exists(tmp_pdf):
            try:
                os.remove(tmp_pdf)
            except OSError:
                pass
        shutil.rmtree(profile, ignore_errors=True)


def find_office():
    override = os.environ.get("TRAVEL_PLANNER_OFFICE")
    if override:
        return override if (os.path.isfile(override) or shutil.which(override)) else None
    candidates = []
    if sys.platform.startswith("win"):
        candidates = [os.path.join(base, "LibreOffice", "program", "soffice.exe")
                      for base in (os.environ.get("PROGRAMFILES"),
                                   os.environ.get("PROGRAMFILES(X86)")) if base]
    elif sys.platform == "darwin":
        candidates = ["/Applications/LibreOffice.app/Contents/MacOS/soffice"]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return shutil.which("soffice") or shutil.which("libreoffice")


def print_pdf_office(office, doc, pdf_path):
    """Print a rendered page to pdf_path with LibreOffice and a throwaway profile.

    Returns None on success, otherwise a short reason for the warning."""
    work = tempfile.mkdtemp(prefix="tp-pdf-office-")
    try:
        src = os.path.join(work, "pack.html")
        made = os.path.join(work, "pack.pdf")
        with open(src, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(_office_html(doc))
        cmd = [office, "-env:UserInstallation=%s" % Path(work, "profile").resolve().as_uri(),
               "--headless", "--norestore", "--infilter=HTML (StarWriter)",
               "--convert-to", "pdf:writer_pdf_Export", "--outdir", work, src]
        try:
            proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                  timeout=120, check=False)
        except subprocess.TimeoutExpired:
            return "LibreOffice didn't finish within 2 minutes"
        except OSError as exc:
            return "LibreOffice couldn't start (%s)" % exc.strerror
        if not (os.path.isfile(made) and os.path.getsize(made) > 0):
            return "LibreOffice exited with code %s and wrote no PDF" % proc.returncode
        with open(made, "rb") as fh:
            if fh.read(5) != b"%PDF-":
                return "LibreOffice wrote a file that isn't a PDF"
        try:
            shutil.copyfile(made, pdf_path)
        except PermissionError:
            raise PackError(5, "could not replace %s; is it open in a PDF viewer? Close it and "
                               "run again" % pdf_path)
        return None
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _write(path, text):
    try:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    except PermissionError:
        raise PackError(5, "could not write %s; is it open somewhere?" % path)


def generate_offline_pack(payload, out_dir, stem, html_only=False, now=None, tz=None):
    validate(payload)
    warnings = []
    now = now or _now(tz, warnings)
    os.makedirs(out_dir, exist_ok=True)
    secrets = _secret_tokens(payload)

    traveler_html = render(payload, share=False, now=now)
    share_payload, masked = _share_payload(payload, secrets)
    share_html = render(share_payload, share=True, now=now)
    leaks = _leak_check(share_html, secrets)
    if leaks:
        raise PackError(3, "share copy still contains %d confirmation/reference string(s); "
                           "it was not written" % len(leaks))
    if masked:
        warnings.append("masked %d confirmation/reference string(s) found in share-copy text "
                        "(day lines or notes); the traveler copy keeps them" % masked)

    browser = None if html_only else find_browser()
    office = None if html_only else find_office()
    result = {"format": "html", "browser": browser, "made_with": None, "masked_in_share": masked,
              "warnings": warnings, "files": {}}
    for kind, doc in (("traveler", traveler_html), ("share", share_html)):
        suffix = "offline" if kind == "traveler" else "share"
        html_path = os.path.join(out_dir, "%s-%s.html" % (stem, suffix))
        pdf_path = os.path.join(out_dir, "%s-%s.pdf" % (stem, suffix))
        _write(html_path, doc)
        failure = print_pdf(browser, html_path, pdf_path) if browser else "no browser"
        made_with = "browser"
        if failure is not None and office:
            office_failure = print_pdf_office(office, doc, pdf_path)
            if office_failure is None:
                if browser:
                    warnings.append("the browser failed for the %s copy (%s); LibreOffice made "
                                    "it instead" % (kind, failure))
                failure, made_with = None, "libreoffice"
            else:
                failure = "%s; %s" % (failure, office_failure)
        if failure is None:
            os.remove(html_path)
            result["files"][kind] = os.path.abspath(pdf_path)
            result["format"] = "pdf"
            if result["made_with"] != "libreoffice":
                result["made_with"] = made_with
        else:
            if browser or office:
                warnings.append("PDF printing failed for the %s copy (%s); kept HTML" % (kind, failure))
            result["files"][kind] = os.path.abspath(html_path)
    if result["files"] and any(p.endswith(".html") for p in result["files"].values()):
        if any(p.endswith(".pdf") for p in result["files"].values()):
            result["format"] = "mixed"
        if not browser and not office and not html_only:
            warnings.append("no Chromium-family browser or LibreOffice found; open the .html files and use "
                            "Print > Save as PDF")
    return result


# ---------------------------------------------------------------- CLI

def _demo_payload():
    # Demo data only: every address, phone and reference below is fictional.
    return {
        "trip": {"title": "Tokyo + Hakone", "dates": "Sep 12–20, 2026",
                 "summary": "JFK → HND · 2 travelers", "plan_file": "tokyo-itinerary.md",
                 "spending_file": "tokyo-spending.xlsx"},
        "contacts": [
            {"label": "Police", "phone": "110"},
            {"label": "Fire and ambulance", "phone": "119"},
            {"label": "Nearest 24-hour ER", "for": "Sep 12–15, Shinjuku",
             "name": "Example General Hospital",
             "address": "1-1-1 Example-cho, Shinjuku City, Tokyo", "phone": "+81 3-5555-0101"},
            {"label": "Embassy", "address": "2-2-2 Example-cho, Minato City, Tokyo",
             "phone": "+81 3-5555-0102", "note": "after hours: same number"},
            {"label": "Travel insurance assistance (24 h)", "name": "Example Assist",
             "phone": "+1 800 555 0100", "ref": "Policy EX-4471-22"},
        ],
        "bookings": [
            {"when": "Sat Sep 12", "what": "Flight out", "detail": "JAL 123 JFK → HND",
             "confirmation": "ABC123", "times": "Dep 1:25 PM, arr 4:55 PM +1"},
            {"when": "Sep 13–16", "what": "Hotel Shinjuku", "detail": "3 nights",
             "confirmation": "XYZ789", "address": "3-3-3 Example-cho, Shinjuku City, Tokyo",
             "phone": "+81 3-5555-0103", "times": "Check-in 3 PM, out 11 AM",
             "includes": "Breakfast buffet 6:30–10", "pay_in_person": "¥98,000"},
            {"when": "Sep 16–17", "what": "Ryokan Hakone", "detail": "1 night, kaiseki dinner",
             "confirmation": "GHI012", "refs": ["Booking.com 4471 2290 18"],
             "address": "Hakone, Kanagawa", "access": "Late arrival: key box 4471",
             "notes": "Deposit paid; balance on Sep 10"},
        ],
        "days": [
            {"title": "Sat Sep 12 · Fly to Tokyo", "stay": "Hotel Shinjuku",
             "items": [{"time": "1:25 PM", "text": "JAL 123 departs JFK"},
                       "Land HND 4:55 PM (+1); Keikyu line to Shinagawa, then JR to Shinjuku"],
             "watch": ["Arrival is the next day local time"]},
            {"title": "Wed Sep 16 · Hakone", "stay": "Ryokan Hakone",
             "items": ["Romancecar from Shinjuku ~9 AM", "Lake Ashi cruise",
                       "Ryokan check-in by 5 PM (booking GHI012); kaiseki dinner 6–8 PM"]},
        ],
        "good_to_know": ["Pay in person: ¥98,000 at Hotel Shinjuku",
                         "Suica card for trains and convenience stores"],
        "share_notes": ["We'll message each evening around 9 PM Tokyo time (8 AM in New York).",
                        "Little signal on the Hakone ropeway; expect quiet Sep 16 afternoon."],
    }


def main(argv):
    args = [a for a in argv[1:] if a != "--html-only"]
    html_only = "--html-only" in argv[1:]
    tz = None
    if "--tz" in args:
        i = args.index("--tz")
        if i + 1 >= len(args):
            print(__doc__)
            return 2
        tz = args[i + 1]
        del args[i:i + 2]
    try:
        if args == ["--demo"]:
            out_dir = tempfile.mkdtemp(prefix="offline-pack-demo-")
            result = generate_offline_pack(_demo_payload(), out_dir, "tokyo", html_only=html_only, tz=tz)
            result["expect"] = ("share copy: no ABC123 / XYZ789 / GHI012 / 4471 2290 18 / key box / "
                                "policy number / ¥98,000; the Hakone day line reads "
                                "'(booking (in traveler copy))'")
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0
        if len(args) != 3:
            print(__doc__)
            return 2
        with open(args[0], encoding="utf-8") as fh:
            payload = json.load(fh)
        result = generate_offline_pack(payload, args[1], args[2], html_only=html_only, tz=tz)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except PackError as e:
        print(json.dumps({"error": str(e), "code": e.code}, ensure_ascii=False))
        return e.code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
