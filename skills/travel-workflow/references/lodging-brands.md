# Lodging Brand Standards

The free first tier of the lodging Includes lookup (see `itinerary-integration.md` → `### Includes`). The **main thread** reads this table directly, with no agent and no search. It spawns `lodging-intel` only for properties this table doesn't match.

## How to use it

1. Match the booking's property name against the **Brand** column. Match the exact sub-brand: "Hilton Garden Inn" is not "Hilton", and "Holiday Inn Express" is not "Holiday Inn".
2. **Hit:** write the Includes value from the table and append ` (brand standard)`. No lookup.
3. **Miss** (independent, B&B, inn, boutique, resort, ryokan, lodge, vacation rental, unknown brand): leave Includes blank and send it to `lodging-intel`, batched with the trip's other misses in **one** run.
4. **Always send to `lodging-intel`, even on a hit,** if the property is branded as a resort or all-inclusive, or if the user says the rate includes a package (for example a dinner package or half-board).

Brand standards are the common case, not a guarantee. Individual properties and rates vary, and a program can be suspended. Treat a brand-standard value as medium confidence. It still drives the overlap check, and the flag should say "brand standard; confirm with the property if it matters".

## Table

`Evening` values: **meal** means the food can replace dinner, so it counts for `included-meal-overlap`. **snacks** means drinks and light bites only, so no dinner overlap.

| Brand | Includes (brand standard) | Evening |
|---|---|---|
| Drury Hotels | Hot breakfast; evening "5:30 Kickback" with hot food + drinks ~5:30–7 | meal |
| Homewood Suites | Hot breakfast; evening social with light meal, typically Mon–Thu | meal |
| Staybridge Suites | Hot breakfast; evening social with light meal, typically Tue–Thu | meal |
| Embassy Suites | Cooked-to-order breakfast; evening reception with drinks + snacks | snacks |
| Hampton | Hot breakfast | — |
| Home2 Suites | Breakfast | — |
| Tru by Hilton | Breakfast | — |
| Holiday Inn Express | Hot breakfast | — |
| Residence Inn | Hot breakfast | — |
| SpringHill Suites | Hot breakfast | — |
| Fairfield by Marriott | Hot breakfast | — |
| TownePlace Suites | Breakfast | — |
| Hyatt Place | Breakfast | — |
| Hyatt House | Breakfast | — |
| La Quinta | Breakfast | — |
| Best Western / Best Western Plus | Breakfast (hot at most North American properties) | — |
| Comfort Inn / Comfort Suites / Quality Inn / Sleep Inn | Breakfast | — |
| Candlewood Suites | none found (no breakfast) | — |
| Hilton Garden Inn / Courtyard / Holiday Inn / AC Hotels | none found (breakfast usually paid) | — |
| Hilton / DoubleTree / Marriott / Sheraton / Westin / Hyatt Regency / Grand Hyatt / Renaissance / Kimpton | none found | — |

Full-service rows don't cover **resort or destination fees and parking**. Add `resort fee / parking not checked` to the Includes value; feasibility's budget check treats that as unknown rather than zero.
