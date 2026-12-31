#!/usr/bin/env python3
"""Generate a travel-planner spending spreadsheet (<dest>-spending.xlsx).

The spending tracker's money lives here, in a standalone XLSX with LIVE FORMULAS,
not in a hand-recalculated markdown table. See spending-integration.md for the
schema, the source-of-truth rules, and the recalc pre-flight step.

Mixed-currency model (convert-to-home):
  Each booking keeps its NATIVE amount + currency (the real foreign figure,
  preserved and always visible). A per-row FX rate converts to the trip's HOME
  currency in a formula column, and the summary sums the home columns — so
  there is one meaningful trip total without losing the foreign amounts.
  Home-currency rows default to rate 1.0.

Totals, not deposits (v1.6.0):
  Total is the BOOKING TOTAL, never the deposit. A deposit-paid booking keeps
  its total in Total and the deposit in Deposit; the balance still owed is a
  formula. Logging a $240 deposit as the cost of a $480 stay understates the
  trip and makes the second installment look like a double charge.

Payment status is evidence-based (see email-integration.md):
  paid in full | deposit paid | pay at property | points | unknown
  "unknown" is the honest default — a rate label or "will be charged" is not
  proof of payment. Charge verified records a charge only a receipt or
  statement confirms.

Contract (see spending-integration.md):
  * Formulas are written as STRINGS — openpyxl does not compute cached results.
    When LibreOffice is installed, the new file is recalculated with it, so
    previews that don't calculate (a phone, a chat attachment) show the totals
    too. The recalculated file is used only if every input and formula came
    through unchanged. Without LibreOffice, totals appear once a spreadsheet app
    opens the file.
  * Regeneration keys on ID: `## Bookings` drives the identity rows; the money
    inputs (Total, Deposit, Balance due by, Charge verified, FX rate) and the
    Trip budget are user-editable INPUTS, preserved by ID across regen so
    hand-entered values are never clobbered.
  * Existing files are read BY HEADER NAME, so a file in the pre-1.6 layout
    (Amount / FX→home in F / G, statuses prepaid / due-on-arrival) migrates on
    its next regeneration without losing a hand edit.
  * Formula ranges and the summary block grow with the booking count — no fixed
    row ceiling.

Actuals (v1.9.0, post-trip wrap-up):
  An optional second sheet, "Actuals", holds what was ACTUALLY charged: one row
  per transaction, in the home currency as charged (the card already converted
  foreign spend). A row with a Booking ID is a charge (or refund) against that
  booking; a row without one is spend on the road (food, fuel, fees). Its
  summary buckets the spend and compares it with the booked total and the
  budget, and the Spending sheet gains Charged (home) / Charged - Total (home)
  columns so a booking charged more than its total stands out.
  * Rows merge BY KEY (a transaction ID, or date|merchant|amount): a regen that
    passes `actuals` updates matching rows and appends new ones; existing rows
    it doesn't mention — including ones typed by hand — are kept. An entry with
    "remove": true drops its row. A regen with no `actuals` carries the sheet
    over unchanged, so a later bookings-only regen never loses it.

Usage:
  from generate_spending_xlsx import generate_spending_xlsx
  generate_spending_xlsx(bookings, budget=3000, home_currency="USD",
                         out_path="tokyo-spending.xlsx")

  python generate_spending_xlsx.py bookings.json tokyo-spending.xlsx
  # bookings.json: {"budget": 3000, "home_currency": "USD", "bookings": [
  #   {"id":"tyo-bk1","item":"Tokyo flight","conf":"ABC123","pay":"paid in full",
  #    "currency":"USD","amount":450,"rate":1,"charge":"2026-06-02 450.00"},
  #   {"id":"tyo-bk2","item":"Hotel Shinjuku","conf":"XYZ789","pay":"deposit paid",
  #    "currency":"JPY","amount":90000,"deposit":30000,"balance_due_date":"2026-09-01",
  #    "rate":0.0067}, ... ],
  #  "actuals": [   # optional, post-trip
  #   {"key":"txn-123","date":"2026-09-18","merchant":"Hotel Shinjuku",
  #    "amount":612.40,"bucket":"Lodging","booking_id":"tyo-bk2","phase":"Trip",
  #    "source":"Monarch","note":"incl. city tax"}, ... ]}

  python generate_spending_xlsx.py --demo
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

# --- layout (single source of the cell layout) -----------------------------
HEADERS = ["ID", "Item", "Confirmation #", "Payment status", "Currency",
           "Total", "Deposit", "Balance due by", "Charge verified",
           "FX→home", "Total (home)", "Balance due (home)"]
FIRST_DATA_ROW = 2
(COL_ID, COL_ITEM, COL_CONF, COL_PAY, COL_CUR, COL_TOT, COL_DEP, COL_DUE,
 COL_CHG, COL_RATE, COL_HOME, COL_BAL) = range(1, 13)
LETTER = {c: "ABCDEFGHIJKL"[c - 1] for c in range(1, 13)}
LAST_INPUT_COL = COL_RATE                               # A..J inputs, K..L formulas

INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")    # yellow = editable input
FORMULA_FILL = PatternFill("solid", fgColor="D9D9D9")   # grey = calculated
NATIVE_FMT = '#,##0.00'      # no symbol — the Currency column says which
RATE_FMT = '0.0000'
PAY_STATUSES = ("paid in full", "deposit paid", "pay at property", "points", "unknown")
# Pre-1.6 vocabulary. "prepaid" was often written from a rate label with no
# charge evidence; it maps to "paid in full" to keep the user's own record, and
# the next email reconcile re-derives the status from receipts.
LEGACY_PAY = {"prepaid": "paid in full", "paid": "paid in full",
              "due-on-arrival": "pay at property", "due on arrival": "pay at property",
              "due in person": "pay at property"}

# Header names an existing file may use for each preserved input, newest first.
# Compared NORMALIZED (lowercase, letters and digits only), so "Amount ($)" and
# "amount" both match "Amount" — hand-made trackers rarely spell headers exactly.
READ_ALIASES = {
    "total": ("Total", "Amount", "Cost", "Price"),
    "deposit": ("Deposit",),
    "due": ("Balance due by",),
    "charge": ("Charge verified",),
    "rate": ("FX→home", "FX rate", "Rate"),
    "pay": ("Payment status", "Status"),
}
BUDGET_LABELS = ("tripbudget", "budget")
HEADER_SCAN_ROWS = 25        # a hand-made tracker may put a title and summary above its table


def _norm(s):
    return "".join(ch for ch in str(s).lower() if ch.isalnum())

# --- Actuals sheet layout ----------------------------------------------------
ACT_SHEET = "Actuals"
ACT_HEADERS = ["Date", "Merchant", "Amount (home)", "Bucket", "Booking ID",
               "Phase", "Source", "Note", "Key"]
(A_DATE, A_MERCH, A_AMT, A_BUCKET, A_BID, A_PHASE, A_SRC, A_NOTE, A_KEY) = range(1, 10)
A_FIELDS = {"date": A_DATE, "merchant": A_MERCH, "amount": A_AMT, "bucket": A_BUCKET,
            "booking_id": A_BID, "phase": A_PHASE, "source": A_SRC, "note": A_NOTE,
            "key": A_KEY}
A_SUM_LABEL, A_SUM_VALUE = 11, 12                         # K / L, like the Spending sheet
BUCKETS = ("Lodging", "Flights", "Car", "Transport", "Fuel", "Food", "Activities",
           "Fees", "Gear", "Other", "Credits")
BUCKET_ALIASES = {"flight": "Flights", "airfare": "Flights", "credit": "Credits",
                  "refund": "Credits", "dining": "Food", "meals": "Food",
                  "gas": "Fuel", "parking": "Fees", "tolls": "Fees", "activity": "Activities",
                  "tickets": "Activities", "rental car": "Car", "hotel": "Lodging"}
PHASES = ("Pre-trip", "Trip", "Post-trip")
# extra Spending-sheet columns, written only when the Actuals sheet has rows
COL_CHARGED, COL_DIFF = 13, 14                            # M / N

# home-currency display formats for the home columns / budget / summary
HOME_FORMATS = {
    "USD": '"$"#,##0.00', "EUR": '"€"#,##0.00', "GBP": '"£"#,##0.00',
    "JPY": '"¥"#,##0', "AUD": '"A$"#,##0.00', "CAD": '"C$"#,##0.00',
    "CHF": '"CHF "#,##0.00', "NZD": '"NZ$"#,##0.00',
}


def home_fmt(code):
    return HOME_FORMATS.get((code or "USD").upper(),
                            '#,##0.00" %s"' % (code or "").upper())


def _num(x):
    """Coerce to float; blank / None / unparseable -> None (treated as unknown)."""
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).strip().replace(",", "")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _blank(x):
    return x is None or (isinstance(x, str) and not x.strip())


def _pay(x):
    s = (" ".join(str(x).strip().lower().split()) if not _blank(x) else "")
    s = LEGACY_PAY.get(s, s)
    return s if s in PAY_STATUSES else "unknown"


class UnrecognizedLayout(ValueError):
    """The existing file has no recognizable bookings table. Regenerating would
    overwrite it without preserving anything, so the script refuses."""


def _bucket(x):
    s = "" if _blank(x) else str(x).strip()
    for b in BUCKETS:
        if s.lower() == b.lower():
            return b
    return BUCKET_ALIASES.get(s.lower(), "Other")


def _phase(x):
    s = "" if _blank(x) else str(x).strip().lower()
    return next((p for p in PHASES if p.lower() == s), None)


def _date(x):
    """A date cell value: real dates stay dates; 'YYYY-MM-DD…' strings parse."""
    if isinstance(x, _dt.datetime):
        return x.date()
    if isinstance(x, _dt.date) or _blank(x):
        return x if not _blank(x) else None
    try:
        return _dt.date.fromisoformat(str(x).strip()[:10])
    except ValueError:
        return str(x)


def _actual_key(r):
    if not _blank(r.get("key")):
        return str(r["key"]).strip()
    amt = _num(r.get("amount"))
    return "%s|%s|%s" % (_date(r.get("date")), str(r.get("merchant") or "").strip().lower(),
                         "" if amt is None else "%.2f" % amt)


def _read_existing_actuals(path):
    """Rows of an existing Actuals sheet, read by header name, in sheet order."""
    if not os.path.exists(path):
        return []
    wb = load_workbook(path)
    if ACT_SHEET not in wb.sheetnames:
        return []
    ws = wb[ACT_SHEET]
    # data headers only (A–I): the summary block in K–L reuses the word "Bucket"
    header = {}
    for c in range(1, min(ws.max_column, len(ACT_HEADERS)) + 1):
        v = ws.cell(1, c).value
        if v is not None:
            header.setdefault(str(v).strip(), c)
    cols = {f: header.get(ACT_HEADERS[c - 1]) for f, c in A_FIELDS.items()}
    rows = []
    for r in range(2, ws.max_row + 1):
        rec = {f: (ws.cell(r, c).value if c else None) for f, c in cols.items()}
        if _blank(rec.get("date")) and _num(rec.get("amount")) is None:
            continue                                       # not a transaction (blank or a stray note)
        rows.append(rec)
    return rows


def _merge_actuals(existing, incoming):
    """Merge incoming rows into existing ones by key. Incoming values win where
    given; existing rows the incoming list doesn't mention are kept."""
    merged, order = {}, []
    for rec in existing:
        k = _actual_key(rec)
        if k not in merged:
            order.append(k)
        merged[k] = dict(rec, key=k)
    for rec in incoming or []:
        k = _actual_key(rec)
        if rec.get("remove"):
            if k in merged:
                order.remove(k)
                del merged[k]
            continue
        base = merged.get(k, {})
        if k not in merged:
            order.append(k)
        row = dict(base)
        row.update({f: v for f, v in rec.items() if f in A_FIELDS and not _blank(v)})
        row["key"] = k
        merged[k] = row
    return [merged[k] for k in order]


def _write_actuals(wb, rows, home_currency, spending_refs):
    """Write the Actuals sheet. spending_refs: cell refs on the Spending sheet for
    the booked total and the budget, so the comparison is live."""
    ws = wb.create_sheet(ACT_SHEET)
    hf = home_fmt(home_currency)
    ws.append(ACT_HEADERS)
    for col in range(1, len(ACT_HEADERS) + 1):
        ws.cell(1, col).font = Font(bold=True)
        ws.cell(1, col).fill = INPUT_FILL
    rows = sorted(rows, key=lambda r: (str(_date(r.get("date")) or ""),
                                       str(r.get("merchant") or "")))
    for i, rec in enumerate(rows, start=2):
        ws.cell(i, A_DATE, _date(rec.get("date"))).number_format = "yyyy-mm-dd"
        ws.cell(i, A_MERCH, rec.get("merchant"))
        ws.cell(i, A_AMT, _num(rec.get("amount"))).number_format = hf
        ws.cell(i, A_BUCKET, _bucket(rec.get("bucket")))
        ws.cell(i, A_BID, None if _blank(rec.get("booking_id")) else str(rec["booking_id"]))
        ws.cell(i, A_PHASE, _phase(rec.get("phase")))
        ws.cell(i, A_SRC, rec.get("source"))
        ws.cell(i, A_NOTE, rec.get("note"))
        ws.cell(i, A_KEY, rec.get("key"))
        for col in range(1, len(ACT_HEADERS) + 1):
            ws.cell(i, col).fill = INPUT_FILL
    last = max(len(rows) + 1, 2)
    rng = lambda col: "$%s$2:$%s$%d" % ("ABCDEFGHI"[col - 1], "ABCDEFGHI"[col - 1], last)

    dv_b = DataValidation(type="list", formula1='"%s"' % ",".join(BUCKETS), allow_blank=True)
    dv_p = DataValidation(type="list", formula1='"%s"' % ",".join(PHASES), allow_blank=True)
    ws.add_data_validation(dv_b)
    ws.add_data_validation(dv_p)
    dv_b.add("D2:D%d" % last)
    dv_p.add("F2:F%d" % last)

    def put(r, label, value, is_formula=True, bold=False):
        lc = ws.cell(r, A_SUM_LABEL, label)
        vc = ws.cell(r, A_SUM_VALUE, value)
        vc.number_format = hf
        vc.fill = FORMULA_FILL if is_formula else INPUT_FILL
        if bold:
            lc.font = vc.font = Font(bold=True)

    ws.cell(1, A_SUM_LABEL, "Bucket").font = Font(bold=True)
    ws.cell(1, A_SUM_VALUE, "Actual").font = Font(bold=True)
    r = 2
    for b in BUCKETS:
        put(r, b, '=SUMIF(%s,"%s",%s)' % (rng(A_BUCKET), b, rng(A_AMT)))
        r += 1
    L = "ABCDEFGHIJKL"[A_SUM_VALUE - 1]
    seen_r, unseen_r, cost_r = r + 1, r + 2, r + 3
    booked_r, beyond_r, budget_r, vs_r = r + 5, r + 6, r + 7, r + 8
    put(seen_r, "Charged (in transactions)", "=SUM(%s)" % rng(A_AMT), bold=True)
    # a booking with no Actuals row at all (paid before the window, by points, on
    # another card) still cost money: count it at its booked total so the trip
    # cost isn't understated
    put(unseen_r, "Booked, not in transactions",
        '=SUMIF(%s,"",%s)' % (spending_refs["charged_rng"], spending_refs["home_rng"]), bold=True)
    put(cost_r, "Trip cost", "=%s%d+%s%d" % (L, seen_r, L, unseen_r), bold=True)
    put(booked_r, "Booked total (Spending sheet)", "=%s" % spending_refs["total"], bold=True)
    put(beyond_r, "Spent beyond bookings", "=%s%d-%s%d" % (L, cost_r, L, booked_r), bold=True)
    put(budget_r, "Trip budget", "=%s" % spending_refs["budget"], bold=True)
    put(vs_r, "Under (over) budget",
        '=IF(%s%d="","",%s%d-%s%d)' % (L, budget_r, L, budget_r, L, cost_r), bold=True)
    # legend sits under the summary (K), never in the data columns A–I, which are
    # read back as transactions on the next regeneration
    legend_r = vs_r + 2
    ws.cell(legend_r, A_SUM_LABEL,
            "What was actually charged, in %s as it hit the card or account. Booking ID "
            "ties a charge or refund to a booking; blank = spend on the road. Refunds and "
            "credits are negative, in the bucket they offset (Credits for ones tied to "
            "nothing). Trip cost = what's in transactions + bookings with no transaction "
            "here, at their booked total. Yellow = editable, grey = calculated." % home_currency)
    ws.cell(legend_r, A_SUM_LABEL).alignment = Alignment(wrap_text=True, vertical="top")
    for col, width in zip("ABCDEFGHIJKL", (12, 30, 14, 12, 12, 10, 12, 40, 22, 2, 30, 14)):
        ws.column_dimensions[col].width = width
    return ACT_SHEET, rng(A_BID), rng(A_AMT)


def _find_header(ws):
    """(row, {normalized header: column}) of the bookings table: the first row,
    within HEADER_SCAN_ROWS, with an ID column and an amount or status column."""
    wanted = {_norm(n) for k in ("total", "pay") for n in READ_ALIASES[k]}
    for r in range(1, min(ws.max_row, HEADER_SCAN_ROWS) + 1):
        hdr = {}
        for c in range(1, ws.max_column + 1):
            v = ws.cell(r, c).value
            if v is not None:
                hdr.setdefault(_norm(v), c)
        if "id" in hdr and wanted & set(hdr):
            return r, hdr
    return None, {}


def _read_existing_inputs(path):
    """Preserve user-edited inputs and the Trip budget from an existing file,
    keyed by ID and located by HEADER NAME — so a pre-1.6 file, or a hand-made
    tracker with a title block above its table, migrates.

    Returns (inputs, budget, is_current_layout). Raises UnrecognizedLayout when
    the file exists but holds no recognizable bookings table."""
    inputs, budget = {}, None
    if not os.path.exists(path):
        return inputs, budget, True
    wb = load_workbook(path)
    ws = wb["Spending"] if "Spending" in wb.sheetnames else wb.active
    hrow, header = _find_header(ws)
    if hrow is None:
        raise UnrecognizedLayout(
            "%s has no bookings table this script recognizes (no ID column next to an "
            "amount or status column in its first %d rows). Not overwriting it: copy "
            "its values into the bookings JSON by hand, or move it aside first."
            % (path, HEADER_SCAN_ROWS))
    current = hrow == 1 and [ws.cell(1, c).value for c in range(1, len(HEADERS) + 1)] == HEADERS
    cols = {k: next((header[_norm(n)] for n in names if _norm(n) in header), None)
            for k, names in READ_ALIASES.items()}
    id_col = header["id"]
    for row in range(1, ws.max_row + 1):
        rid = ws.cell(row, id_col).value
        if row > hrow and not _blank(rid):               # a booking row
            inputs[str(rid)] = {k: (ws.cell(row, c).value if c else None)
                                for k, c in cols.items()}
            continue
        for c in range(1, ws.max_column):                # budget: a label with its value to the right
            lab = ws.cell(row, c).value
            if isinstance(lab, str) and _norm(lab) in BUDGET_LABELS and _num(ws.cell(row, c + 1).value) is not None:
                budget = ws.cell(row, c + 1).value
    return inputs, budget, current


def _find_office():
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


def _contents(path):
    """Everything typed or calculated in the file, except the results."""
    wb = load_workbook(path)
    cells = {(ws.title, c.coordinate): c.value for ws in wb for row in ws for c in row
             if not _blank(c.value)}
    lists = {(ws.title, str(dv.sqref), dv.formula1) for ws in wb
             for dv in ws.data_validations.dataValidation}
    return cells, lists


def recalculate(path):
    """Store the formulas' results in the file, using LibreOffice.

    Returns (done, message). The file is replaced only when every input, formula
    and dropdown came through unchanged and no formula gives an error; otherwise
    it stays as written."""
    office = _find_office()
    if not office:
        return False, "LibreOffice isn't installed"
    work = tempfile.mkdtemp(prefix="tp-recalc-")
    try:
        src, out = os.path.join(work, "in.xlsx"), os.path.join(work, "out")
        shutil.copyfile(path, src)
        cmd = [office, "-env:UserInstallation=%s" % Path(work, "profile").resolve().as_uri(),
               "--headless", "--norestore", "--calc", "--convert-to", "xlsx",
               "--outdir", out, src]
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=120, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return False, "LibreOffice didn't run (%s)" % type(exc).__name__
        made = os.path.join(out, "in.xlsx")
        if not os.path.isfile(made):
            return False, "LibreOffice wrote no file"
        if _contents(made) != _contents(path):
            return False, "LibreOffice changed a value or formula"
        results = load_workbook(made, data_only=True)
        errors = ["%s!%s %s" % (ws.title, c.coordinate, c.value) for ws in results
                  for row in ws for c in row if c.data_type == "e"]
        if errors:
            return False, "formula errors: %s" % ", ".join(errors[:5])
        shutil.copyfile(made, path)
        return True, "recalculated with LibreOffice"
    finally:
        shutil.rmtree(work, ignore_errors=True)


def generate_spending_xlsx(bookings, budget=None, home_currency="USD",
                           out_path="spending.xlsx", preserve_existing_inputs=True,
                           actuals=None):
    """Write the spending spreadsheet.

    bookings: iterable of dicts with keys id (required), item, conf, pay,
              currency, amount (the native BOOKING TOTAL; None/blank =>
              unknown => excluded), deposit, balance_due (used to derive the
              deposit when only the balance is stated), balance_due_date,
              charge (a verified charge, e.g. "2026-03-14 180.00"), rate (FX to
              home; defaults to 1.0 for home-currency rows).
    budget:   trip budget in the home currency, or None.
    home_currency: the currency totals roll up to.
    actuals:  optional iterable of charged transactions for the Actuals sheet —
              dicts with key, date, merchant, amount (home, as charged),
              bucket, booking_id, phase, source, note; "remove": true drops a
              row. Merged into any existing Actuals rows by key (see above).
    """
    bookings = list(bookings)
    home_currency = (home_currency or "USD").upper()
    preserved, preserved_budget = ({}, None)
    existing_actuals = []
    if preserve_existing_inputs:
        preserved, preserved_budget, current = _read_existing_inputs(out_path)
        existing_actuals = _read_existing_actuals(out_path)
        if not current:
            # an older or hand-made layout: keep the original next to it before
            # rewriting, since columns the schema doesn't have (Notes, Category)
            # won't carry over
            stem, ext = os.path.splitext(out_path)
            backup = "%s.before-migration-%s%s" % (stem, _dt.date.today().isoformat(), ext)
            if not os.path.exists(backup):
                shutil.copy2(out_path, backup)
            print("migrated an older layout; original kept as %s" % backup)
    actual_rows = _merge_actuals(existing_actuals, actuals)
    net = sum(_num(r.get("amount")) or 0.0 for r in actual_rows)
    if actual_rows and net < 0:
        # money out is positive. Finance apps often report spending as negative
        # numbers; passed through as-is, the trip looks thousands under budget
        raise ValueError(
            "Actuals net to %.2f: charges must be positive and refunds negative. "
            "The amounts look sign-flipped (many finance apps report spending as "
            "negative) — flip them and regenerate." % net)
    if budget is None:
        budget = preserved_budget
    budget = _num(budget)

    wb = Workbook()
    ws = wb.active
    ws.title = "Spending"

    ws.append(HEADERS)
    for col in range(1, len(HEADERS) + 1):
        ws.cell(1, col).font = Font(bold=True)
        ws.cell(1, col).fill = INPUT_FILL if col <= LAST_INPUT_COL else FORMULA_FILL

    dv = DataValidation(type="list", formula1='"%s"' % ",".join(PAY_STATUSES),
                        allow_blank=True)
    ws.add_data_validation(dv)

    row = FIRST_DATA_ROW
    for b in bookings:
        bid = b.get("id")
        if _blank(bid):
            raise ValueError("each booking needs a non-empty 'id': %r" % (b,))
        bid = str(bid)
        old = preserved.get(bid, {})

        def pick(key, old_key, numeric=True):
            v = _num(b.get(key)) if numeric else (None if _blank(b.get(key)) else b.get(key))
            if v is None:
                v = _num(old.get(old_key)) if numeric else (
                    None if _blank(old.get(old_key)) else old.get(old_key))
            return v

        cur = (b.get("currency") or home_currency).upper()
        total = pick("amount", "total")
        deposit = pick("deposit", "deposit")
        if deposit is None and total is not None and _num(b.get("balance_due")) is not None:
            deposit = round(total - _num(b["balance_due"]), 2)
        due = pick("balance_due_date", "due", numeric=False)
        charge = pick("charge", "charge", numeric=False)
        rate = pick("rate", "rate")
        if rate is None and cur == home_currency:
            rate = 1.0
        pay = _pay(b.get("pay") if not _blank(b.get("pay")) else old.get("pay"))

        ws.cell(row, COL_ID, bid)
        ws.cell(row, COL_ITEM, b.get("item"))
        ws.cell(row, COL_CONF, b.get("conf"))
        ws.cell(row, COL_PAY, pay)
        ws.cell(row, COL_CUR, cur)
        ws.cell(row, COL_TOT, total).number_format = NATIVE_FMT
        ws.cell(row, COL_DEP, deposit).number_format = NATIVE_FMT
        ws.cell(row, COL_DUE, due)
        ws.cell(row, COL_CHG, charge)
        ws.cell(row, COL_RATE, rate).number_format = RATE_FMT

        L = {k: "%s%d" % (LETTER[c], row) for k, c in
             (("pay", COL_PAY), ("tot", COL_TOT), ("dep", COL_DEP), ("rate", COL_RATE))}
        # home total stays blank (excluded) unless BOTH the total and the rate exist
        ws.cell(row, COL_HOME, '=IF(OR({tot}="",{rate}=""),"",{tot}*{rate})'.format(**L))
        # balance still owed, home currency: 0 when paid in full; total minus
        # deposit when deposit paid; the whole total when paid at the property;
        # blank (unknown) for points, unknown status, or a missing deposit
        ws.cell(row, COL_BAL,
                ('=IF(OR({tot}="",{rate}=""),"",'
                 'IF({pay}="paid in full",0,'
                 'IF({pay}="pay at property",{tot}*{rate},'
                 'IF(AND({pay}="deposit paid",{dep}<>""),({tot}-{dep})*{rate},""))))'
                 ).format(**L))
        for col in (COL_HOME, COL_BAL):
            ws.cell(row, col).number_format = home_fmt(home_currency)
            ws.cell(row, col).fill = FORMULA_FILL
        for col in range(COL_ID, LAST_INPUT_COL + 1):
            ws.cell(row, col).fill = INPUT_FILL
        row += 1

    dv.add("D%d:D%d" % (FIRST_DATA_ROW, max(row - 1, FIRST_DATA_ROW)))

    first, data_last = FIRST_DATA_ROW, max(row - 1, FIRST_DATA_ROW)
    hf = home_fmt(home_currency)
    rng = lambda col: "%s%d:%s%d" % (LETTER[col], first, LETTER[col], data_last)
    r0 = data_last + 2
    rows = {name: r0 + i for i, name in enumerate(
        ("total", "budget", "remaining", "at_property", "to_charge", "unverified"))}

    def put_summary(r, label, value, is_formula, fmt=hf):
        ws.cell(r, COL_HOME, label).font = Font(bold=True)
        c = ws.cell(r, COL_BAL, value)
        c.number_format = fmt
        c.font = Font(bold=True)
        c.fill = FORMULA_FILL if is_formula else INPUT_FILL

    put_summary(rows["total"], "Trip total", "=SUM(%s)" % rng(COL_HOME), True)
    put_summary(rows["budget"], "Trip budget", budget, False)
    # blank, not -total, until a budget is set
    put_summary(rows["remaining"], "Remaining",
                '=IF({b}="","",{b}-{t})'.format(b="%s%d" % (LETTER[COL_BAL], rows["budget"]),
                                                t="%s%d" % (LETTER[COL_BAL], rows["total"])),
                True)
    put_summary(rows["at_property"], "Still due at property",
                '=SUMIF(%s,"pay at property",%s)' % (rng(COL_PAY), rng(COL_BAL)), True)
    put_summary(rows["to_charge"], "Balance still to be charged",
                '=SUMIF(%s,"deposit paid",%s)' % (rng(COL_PAY), rng(COL_BAL)), True)
    put_summary(rows["unverified"], "Payment status unknown (count)",
                '=COUNTIF(%s,"unknown")' % rng(COL_PAY), True, fmt="0")

    ws.cell(rows["unverified"] + 2, COL_ITEM,
            "Yellow = editable input. Grey = calculated — don't type over it. "
            "Total = the booking total in its native currency (never just the deposit); "
            "Total (home) converts via FX→home to %s. Charge verified = only a charge a "
            "receipt or statement confirms." % home_currency)

    if actual_rows:
        refs = {"total": "Spending!$%s$%d" % (LETTER[COL_BAL], rows["total"]),
                "budget": "Spending!$%s$%d" % (LETTER[COL_BAL], rows["budget"]),
                "home_rng": "Spending!$K$%d:$K$%d" % (first, data_last),
                "charged_rng": "Spending!$M$%d:$M$%d" % (first, data_last)}
        sheet, bid_rng, amt_rng = _write_actuals(wb, actual_rows, home_currency, refs)
        for col, label in ((COL_CHARGED, "Charged (home)"),
                           (COL_DIFF, "Charged vs total (home)")):
            ws.cell(1, col, label).font = Font(bold=True)
            ws.cell(1, col).fill = FORMULA_FILL
        for r in range(FIRST_DATA_ROW, row):
            ref = {"a": "A%d" % r, "k": "K%d" % r, "m": "M%d" % r,
                   "s": sheet, "b": bid_rng, "v": amt_rng}
            # what the Actuals sheet shows charged against this booking (net of refunds);
            # blank when nothing is logged against it yet
            ws.cell(r, COL_CHARGED,
                    '=IF(COUNTIF({s}!{b},{a})=0,"",SUMIF({s}!{b},{a},{s}!{v}))'.format(**ref))
            # positive = charged more than the booking total; negative = less (or a
            # balance that hasn't posted)
            ws.cell(r, COL_DIFF, '=IF(OR({m}="",{k}=""),"",{m}-{k})'.format(**ref))
            for col in (COL_CHARGED, COL_DIFF):
                ws.cell(r, col).number_format = hf
                ws.cell(r, col).fill = FORMULA_FILL
        ws.column_dimensions["M"].width = 16
        ws.column_dimensions["N"].width = 22

    for col, width in zip("ABCDEFGHIJKL", (12, 30, 16, 16, 9, 12, 12, 14, 22, 9, 14, 16)):
        ws.column_dimensions[col].width = width
    ws.column_dimensions["K"].width = 28                 # summary labels sit in K

    wb.save(out_path)
    done, message = recalculate(out_path)
    print(message if done else "totals not stored in the file (%s); they appear when a "
                               "spreadsheet app opens it" % message)
    return out_path


def _demo():
    bookings = [
        {"id": "tyo-bk1", "item": "Tokyo flight (JAL 123)", "conf": "ABC123",
         "pay": "paid in full", "currency": "USD", "amount": 450, "rate": 1,
         "charge": "2026-06-02 450.00"},
        {"id": "tyo-bk2", "item": "Hotel Shinjuku (3 nights)", "conf": "XYZ789",
         "pay": "pay at property", "currency": "JPY", "amount": 90000, "rate": 0.0067},
        {"id": "tyo-bk3", "item": "Robot Restaurant (points)", "conf": "PTS001",
         "pay": "points", "currency": "USD", "amount": None},
        {"id": "tyo-bk4", "item": "Day tour (price TBC)", "conf": "TBC002",
         "pay": "unknown", "currency": "EUR", "amount": None},
        {"id": "tyo-bk5", "item": "Ryokan Hakone (1 night)", "conf": "GHI012",
         "pay": "deposit paid", "currency": "USD", "amount": 480, "deposit": 240,
         "balance_due_date": "2026-09-10"},
    ]
    actuals = [
        {"date": "2026-06-02", "merchant": "JAL", "amount": 450, "bucket": "Flights",
         "booking_id": "tyo-bk1", "phase": "Pre-trip", "source": "demo"},
        {"date": "2026-06-08", "merchant": "Ryokan Hakone deposit", "amount": 240,
         "bucket": "Lodging", "booking_id": "tyo-bk5", "phase": "Pre-trip", "source": "demo"},
        {"date": "2026-09-10", "merchant": "Ryokan Hakone balance", "amount": 240,
         "bucket": "Lodging", "booking_id": "tyo-bk5", "phase": "Trip", "source": "demo"},
        {"date": "2026-09-14", "merchant": "Hotel Shinjuku", "amount": 612.40,
         "bucket": "Lodging", "booking_id": "tyo-bk2", "phase": "Trip", "source": "demo",
         "note": "city tax on top of the booked total"},
        {"date": "2026-09-14", "merchant": "Ichiran Shibuya", "amount": 21.30,
         "bucket": "Food", "phase": "Trip", "source": "demo"},
        {"date": "2026-09-15", "merchant": "Suica top-up", "amount": 33.50,
         "bucket": "Transport", "phase": "Trip", "source": "demo"},
    ]
    out = generate_spending_xlsx(bookings, budget=3000, home_currency="USD",
                                 out_path="demo-spending.xlsx", actuals=actuals)
    print("wrote %s" % os.path.abspath(out))
    print("Expected after recalc (home USD): Trip total 1533.00, Remaining 1467.00, "
          "Still due at property 603.00, Balance still to be charged 240.00, "
          "Payment status unknown 1; 2 amounts pending (1 points, 1 unpriced).")
    print("Actuals: charged 1597.20 (Lodging 1092.40, Flights 450, Food 21.30, "
          "Transport 33.50); booked-not-in-transactions 0 (the two unseen bookings "
          "have no home total); trip cost 1597.20; beyond bookings 64.20; under budget "
          "1402.80; Shinjuku charged 9.40 over its total.")


def main(argv):
    if len(argv) == 2 and argv[1] == "--demo":
        _demo()
        return 0
    if len(argv) != 3:
        print(__doc__)
        return 2
    with open(argv[1], encoding="utf-8") as fh:
        data = json.load(fh)
    out = generate_spending_xlsx(data.get("bookings", []), data.get("budget"),
                                 data.get("home_currency", "USD"), argv[2],
                                 actuals=data.get("actuals"))
    print("wrote %s" % os.path.abspath(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
