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
  formula. Logging a $232.56 deposit as the cost of a $465.12 stay understated
  the trip by half and made the second installment look like a double charge.

Payment status is evidence-based (see email-integration.md):
  paid in full | deposit paid | pay at property | points | unknown
  "unknown" is the honest default — a rate label or "will be charged" is not
  proof of payment. Charge verified records a charge only a receipt or
  statement confirms.

Contract (see spending-integration.md):
  * Formulas are written as STRINGS — openpyxl does not compute cached results.
    Any spreadsheet app recalculates on open; recalc-validate (e.g. LibreOffice
    headless into a temp dir) if you need to read the totals back programmatically.
  * Regeneration keys on ID: `## Bookings` drives the identity rows; the money
    inputs (Total, Deposit, Balance due by, Charge verified, FX rate) and the
    Trip budget are user-editable INPUTS, preserved by ID across regen so
    hand-entered values are never clobbered.
  * Existing files are read BY HEADER NAME, so a file in the pre-1.6 layout
    (Amount / FX→home in F / G, statuses prepaid / due-on-arrival) migrates on
    its next regeneration without losing a hand edit.
  * Formula ranges and the summary block grow with the booking count — no fixed
    row ceiling.

Usage:
  from generate_spending_xlsx import generate_spending_xlsx
  generate_spending_xlsx(bookings, budget=3000, home_currency="USD",
                         out_path="tokyo-spending.xlsx")

  python generate_spending_xlsx.py bookings.json tokyo-spending.xlsx
  # bookings.json: {"budget": 3000, "home_currency": "USD", "bookings": [
  #   {"id":"tyo-bk1","item":"Tokyo flight","conf":"ABC123","pay":"paid in full",
  #    "currency":"USD","amount":450,"rate":1,"charge":"2026-06-05 450.00"},
  #   {"id":"tyo-bk2","item":"Hotel Shinjuku","conf":"XYZ789","pay":"deposit paid",
  #    "currency":"JPY","amount":90000,"deposit":30000,"balance_due_date":"2026-09-01",
  #    "rate":0.0067}, ... ]}

  python generate_spending_xlsx.py --demo
"""
from __future__ import annotations

import json
import os
import sys

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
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
LEGACY_PAY = {"prepaid": "paid in full", "due-on-arrival": "pay at property"}

# Header names an existing file may use for each preserved input, newest first.
READ_ALIASES = {
    "total": ("Total", "Amount"),
    "deposit": ("Deposit",),
    "due": ("Balance due by",),
    "charge": ("Charge verified",),
    "rate": ("FX→home",),
    "pay": ("Payment status",),
}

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
    s = (str(x).strip().lower() if not _blank(x) else "")
    s = LEGACY_PAY.get(s, s)
    return s if s in PAY_STATUSES else "unknown"


def _read_existing_inputs(path):
    """Preserve user-edited inputs and the Trip budget from an existing file,
    keyed by ID and located by HEADER NAME — so a pre-1.6 file migrates."""
    inputs, budget = {}, None
    if not os.path.exists(path):
        return inputs, budget
    wb = load_workbook(path)
    ws = wb["Spending"] if "Spending" in wb.sheetnames else wb.active
    header = {str(ws.cell(1, c).value).strip(): c
              for c in range(1, ws.max_column + 1) if ws.cell(1, c).value is not None}
    cols = {k: next((header[n] for n in names if n in header), None)
            for k, names in READ_ALIASES.items()}
    for row in range(FIRST_DATA_ROW, ws.max_row + 1):
        rid = ws.cell(row, COL_ID).value
        if not _blank(rid):
            inputs[str(rid)] = {k: (ws.cell(row, c).value if c else None)
                                for k, c in cols.items()}
            continue
        for c in range(1, ws.max_column):                # summary label, value to its right
            if ws.cell(row, c).value == "Trip budget":
                budget = ws.cell(row, c + 1).value
    return inputs, budget


def generate_spending_xlsx(bookings, budget=None, home_currency="USD",
                           out_path="spending.xlsx", preserve_existing_inputs=True):
    """Write the spending spreadsheet.

    bookings: iterable of dicts with keys id (required), item, conf, pay,
              currency, amount (the native BOOKING TOTAL; None/blank =>
              unknown => excluded), deposit, balance_due (used to derive the
              deposit when only the balance is stated), balance_due_date,
              charge (a verified charge, e.g. "2026-06-05 556.50"), rate (FX to
              home; defaults to 1.0 for home-currency rows).
    budget:   trip budget in the home currency, or None.
    home_currency: the currency totals roll up to.
    """
    bookings = list(bookings)
    home_currency = (home_currency or "USD").upper()
    preserved, preserved_budget = ({}, None)
    if preserve_existing_inputs:
        preserved, preserved_budget = _read_existing_inputs(out_path)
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
    put_summary(rows["remaining"], "Remaining",
                "=%s%d-%s%d" % (LETTER[COL_BAL], rows["budget"], LETTER[COL_BAL], rows["total"]),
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

    for col, width in zip("ABCDEFGHIJKL", (12, 30, 16, 16, 9, 12, 12, 14, 22, 9, 14, 16)):
        ws.column_dimensions[col].width = width
    ws.column_dimensions["K"].width = 28                 # summary labels sit in K

    wb.save(out_path)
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
         "pay": "deposit paid", "currency": "USD", "amount": 465.12, "deposit": 232.56,
         "balance_due_date": "2026-09-10"},
    ]
    out = generate_spending_xlsx(bookings, budget=3000, home_currency="USD",
                                 out_path="demo-spending.xlsx")
    print("wrote %s" % os.path.abspath(out))
    print("Expected after recalc (home USD): Trip total 1518.12, Remaining 1481.88, "
          "Still due at property 603.00, Balance still to be charged 232.56, "
          "Payment status unknown 1; 2 amounts pending (1 points, 1 unpriced).")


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
                                 data.get("home_currency", "USD"), argv[2])
    print("wrote %s" % os.path.abspath(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
