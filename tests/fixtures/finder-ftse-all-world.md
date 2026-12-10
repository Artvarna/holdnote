=== FTSE All-World — UCITS ETFs tracking it · fund finder ===
STATUS: Complete.

CONTEXT
Data as of:       2026-12-10
Latest period:    factsheets and issuer pages as of 2026-06-30 to 2026-11-27; tracking difference calendar year 2025; annual report for the fiscal year ending 2026-06-30
Currency / units: TER and dividend withholding in %; tracking difference in pp; fund size in each fund's base currency, millions, not converted
Not available:    2025 tracking difference and withholding for iShares and Xtrackers (both launched in 2026); withholding for Invesco (annual report not mapped); Xtrackers fund size and launch day (issuer documents fetched give the year only)
Coverage:         6 share classes briefed of 10 candidates found · 4 issuers with a share class on the index

RESULT
Mode: Fund finder
Found:     6 share classes of 4 funds from 4 issuers
TER range: 0.07% to 0.15%

Funds (tracking FTSE All-World, 6 share classes)
| Issuer | Fund | ISIN | Class | Domicile | Replication | TER | Tracking difference 2025 | Dividend withholding | Fund size | Inception |
|---|---|---|---|---|---|---|---|---|---|---|
| Invesco | Invesco FTSE All-World | IE0000QLH0G6 | Dist | Ireland | Physical | 0.15% | −0.09pp | Not available — annual report not mapped | USD 4,781m (2026-07-31) | 2023-06-26 |
| Invesco | Invesco FTSE All-World | IE000716YHJ7 | Acc | Ireland | Physical | 0.15% | −0.09pp | Not available — annual report not mapped | USD 4,461m (2026-06-30) | 2023-06-26 |
| iShares | iShares FTSE All-World | IE00097WZHZ9 | Acc | Ireland | Physical, optimised | 0.07% | Not available — launched 2026-05-07 | Not available — launched 2026-05-07, no annual report yet | USD 38m (2026-11-27) | 2026-05-07 |
| Vanguard | Vanguard FTSE All-World | IE00B3RBWM25 | Dist | Ireland | Physical | 0.14% | −0.06pp | 11.4% (FY to 2026-06) | USD 88,844m (2026-10-31) | 2012-05-22 |
| Vanguard | Vanguard FTSE All-World | IE00BK5BQT80 | Acc | Ireland | Physical | 0.14% | −0.06pp | 11.4% (FY to 2026-06) | USD 88,844m (2026-10-31) | 2019-07-23 |
| Xtrackers | Xtrackers FTSE All-World | IE000L6ZMMC4 | Acc | Ireland | Physical, direct | 0.07% | Not available — launched 2026 | Not available — launched 2026, no annual report yet | Not available — not on the documents fetched | Not available — issuer documents give the year only (2026) |

Not included
| Candidate | ISIN | Reason |
|---|---|---|
| Invesco FTSE All-World EUR PfHdg | IE0006VDD4K1 | Hedged share class (say "include hedged") |
| iShares FTSE All-World (Dist) | IE000OL3XN92 | Not briefed this run — say "continue" |
| Vanguard FTSE Global All-Cap (Acc) | IE000VAHT5T0 | Different index: FTSE Global All Cap |
| Vanguard FTSE Global All-Cap (Dist) | IE000CVUM3N6 | Different index: FTSE Global All Cap |

METHOD
Build:             eu-issuer-routes @ branch head (test run)
Index:             FTSE All-World, as the user named it
Discovery:         web search, browser not used · justETF 9 (discovery only) · issuer pages: Vanguard 2 · Invesco 3 · iShares 1 · Xtrackers 1 · catalogue 1
Confirmed by:      each row's issuer document names the index; ISIN on the document matches the row
Order:             issuer A–Z, then fund, then ISIN; never by a figure (RULES.md rule 6)
Share classes:     unhedged only — 1 hedged class not shown (say "include hedged")
Tracking basis:    calendar year 2025 for every row, two decimals: Invesco 22.53 − 22.62; Vanguard 22.56 − 22.62
Ledger:            Vanguard withholding (both classes) and tracking from ledger/ (scripts/ledger.py); Invesco and Vanguard Dist tracking read this run and added
Withholding basis: fund level — withholding tax ÷ gross dividend income in the sub-fund's last audited annual report: Vanguard Funds plc, Statement of Operations, pp. 226–227; the investor's own tax is out of scope
Confirmation:      single source: every row
Conflict:          iShares TER: 0.12% on BlackRock's pages of September and October 2026, 0.07% on its page as of 2026-11-27; the newest is printed
Fallbacks:         Invesco factsheets read from copies hosted by dokumenty.analizy.pl; Xtrackers TER from DWS's fee-change notice of 2026-06-01
Columns suppressed: none
Next:              say "continue" for the iShares Dist class, or "VWCE vs FWRA" to compare two

SOURCES
| URL | Title | Published | Retrieved (UTC) |
|---|---|---|---|
| https://fund-docs.vanguard.com/FTSE_All-World_UCITS_ETF_USD_Distributing_9505_CH_RET_FR.pdf | Vanguard FTSE All-World UCITS ETF (USD) Distributing factsheet | 2026-10-31 | 2026-12-10 17:40 UTC |
| https://fund-docs.vanguard.com/FTSE_All-World_UCITS_ETF_USD_Accumulating_9679_INT_OFF_ETF_EN.pdf?domicile=IE | Vanguard FTSE All-World UCITS ETF (USD) Accumulating factsheet | 2026-10-31 | 2026-12-10 16:35 UTC |
| https://fund-docs.vanguard.com/etf-annual-report.pdf | Vanguard Funds plc annual report, year ended 30 June 2026 (pp. 226, 227) | not stated | 2026-12-08 12:06 UTC |
| https://dokumenty.analizy.pl/pobierz/etf/E_INVII015_A_USD/KA/2026-06-30 | Invesco FTSE All-World UCITS ETF Acc factsheet | 2026-06-30 | 2026-12-10 10:27 UTC |
| https://dokumenty.analizy.pl/pobierz/etf/E_INVII015_AD_USD/KA/2026-07-31 | Invesco FTSE All-World UCITS ETF Dist factsheet | 2026-07-31 | 2026-12-10 17:41 UTC |
| https://www.blackrock.com/fi/individual/products/349410/ishares-ftse-all-world-ucits-etf | iShares FTSE All World UCITS ETF | 2026-11-27 | 2026-12-10 17:42 UTC |
| https://etf.dws.com/en-gb/about-us/press-releases/dws-reduces-all-in-fee-for-the-xtrackers-ftse-all-world-ucits-etf-and-offers-the-most-cost-efficient-ucits-etf-for-broad-global-equity-indices/ | DWS reduces all-in fee for the Xtrackers FTSE All World UCITS ETF | 2026-06-01 | 2026-12-10 17:42 UTC |
| https://etf.dws.com/download/asset/3133ba12-944a-435f-8f9f-1a80528d28ac | Xtrackers FTSE All-World UCITS ETF 1C key information | 2026 | 2026-12-10 17:42 UTC |
