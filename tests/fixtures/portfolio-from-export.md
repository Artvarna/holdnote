STATUS

Complete.

CONTEXT

Data as of:       2026-12-21
Latest period:    positions as of 2026-12-18 ("what do I own?")
Currency / units: EUR; weights in %
Not available:    none
Coverage:         3 of 3 holdings weighed

RESULT

Mode: Any broker + Portfolio (Mode C)

Allocation (weights from the export's values, EUR, as of 2026-12-18)
| Group | Ticker | Quantity | Close | Value (EUR) | Weight (market) | Target | Diff (pp) |
|---|---|---|---|---|---|---|---|
| Portfolio | EIMI | 40 | - | 1364.80 | 19.58 | - | - |
| Portfolio | VWCE | 34 | - | 4520.64 | 64.87 | - | - |
| Portfolio | APPLE INC. - COMMON ST | 5 | - | 1083.45 | 15.55 | - | - |
| Portfolio | total | | | 6968.89 | 100.00 | - | - |

METHOD

Build:           test
Tables:          Allocation (asked: what do I own)
Allocation values: holdings.csv, positions as of 2026-12-18, from Portfolio.csv (DEGIRO positions export, attached); each holding's value as the export states it, in EUR; import_holdings
Allocation prices: none read - the weights are the export's own values on its date, not today's closes
Allocation arithmetic: Weight = Value / portfolio total x 100; no targets set, so no Diff
Confirmation:    not needed — the export's own values
Conflict:        none
Fallbacks:       none
Holdings file:   holdnote-holdings-2026-12-18.csv — attach it next time instead of your broker export
Next:            say "what's inside my funds?" for every company behind VWCE and EIMI, or "set targets" to compare against your own

SOURCES

- Portfolio.csv (DEGIRO positions export, attached) - local file
