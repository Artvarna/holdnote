# Fund documents

Reference for Holdnote (`holdnote`). Follow `RULES.md`. Shared by every
fund route: a fund or index brief (`references/etf-brief.md`) and the
portfolio view (`references/portfolio-view.md`). How fund documents are
found, ranked, handled and checked.

## Step 1 — Resolve documents

The brief is only as good as the documents behind it. Work down this list and
stop at the first that yields a current document:

1. **Local folder** — `/etfs/<TICKER>/` if it exists
2. **Issuer fund page** — fetch the KID and factsheet directly (see map below)
3. **Ask the user** — give the exact issuer URL to visit and say which file to
   download

Never proceed on memory. If no document is retrievable, the brief is
`Not available` for that fund — that is a valid and correct output.

### Issuer document map

| Issuer | Where documents live |
|---|---|
| iShares / BlackRock | ishares.com — country site, fund page, "Literature" |
| Vanguard | vanguard.[country domain] — fund page, "Documents" |
| Amundi | amundietf.[country] — fund page, "Documentation" |
| SPDR / State Street | ssga.com/spdr — fund page, "Documents & Literature" |
| Xtrackers / DWS | etf.dws.com — fund page, "Downloads" |
| Invesco | invesco.com — ETF page, "Literature" |
| VanEck | vaneck.com — fund page, "Documents" |
| HSBC AM | etf.hsbc.com |
| UBS | ubs.com/etf |
| Fidelity Intl | fidelityinternational.com |

**Always search by ISIN, not ticker.** The same fund lists on several
exchanges under different tickers with different currencies; the ISIN is
unambiguous. `references/finding.md` gets the ISIN from a ticker or name. If the
user gives only a name, resolve the ISIN first and state
which share class you resolved to — issuers commonly run Acc and Dist share
classes of the same fund under near-identical names.

### Document priority

KID/KIID > factsheet > prospectus > annual report > issuer web page > anything
else. KID figures are regulator-standardized; factsheet figures are not. On
conflict, prefer the higher-ranked document and flag the disagreement
(RULES.md Rule 4).

**Always fetch the EU PRIIPs KID.** UK KIID (SRRI) and EU KID (SRI) use
different risk methodologies and produce different numbers for the same fund —
they are not comparable and must never sit in the same table. UK pages often
rank higher in search; check which regime the fetched document belongs to. If
only a UK KIID is retrievable, label the figure `SRRI` explicitly and keep it
out of any cross-fund comparison.


`METHOD` names how documents were resolved, on every fund route:

```
Documents ranked:  KID > factsheet > prospectus > annual report > page
Risk regime:       [EU PRIIPs SRI | UK KIID SRRI] — never mixed
Costs basis:       [annual % | cumulative in currency] — never conflated
Columns suppressed: [named, or none]
```

---

## Document handling rules

**Past performance sections are skipped** unless explicitly requested. They
lead every factsheet and describe nothing about how the fund is built.

**Holdings counts are reported with concentration.** "1,500 holdings" and
"top 10 = 25%" belong on the same line. State both; do not editorialize.

**Synthetic replication is reported neutrally** — method and counterparty,
no characterization as risky or safe.

**Cost figures**: the KID gives both an annual percentage and cumulative
costs in currency over holding periods. Never conflate them; label which.

**Stale documents**: if the newest document for a fund is over 12 months old,
flag it. TER rarely moves; AUM and holdings do.

---

## Validation — run before output, fix before shipping

These checks catch the errors that actually occur. A failed check is fixed at
source, not disclosed as a caveat.

### Arithmetic

- **Top-10 weights must sum to the stated top-10 total.** Add them. If the sum
  and the stated figure differ by more than 0.1pp, re-read the document —
  one of the two is misread. Never publish both.
- Sector and country weights: note if they sum to something other than ~100%
  and state why (cash, other, rounding).
- Any percentage over 100 or under 0 is a parse error, not a finding.

### Implausible values

Treat these as probable errors and re-verify before output:

- **A cost figure of exactly 0.00%** — transaction costs are rarely truly
  zero. Re-read the KID cost table; check whether the figure was rounded from
  a small non-zero number or belongs to a different row.
- **A risk indicator that contradicts the fund's universe** — a
  single-country large-cap fund scoring higher than a global multi-country
  fund is usually a sign the wrong share class or the wrong document was
  read. Re-resolve by ISIN and confirm the share class before reporting.
- **A TER far outside the 0.03–0.75% band** for a mainstream index tracker.
- **AUM that differs by an order of magnitude** from the fund's own page.

### Document conflicts

When two documents give different values for the same field, output both
explicitly:

`Risk indicator: 6/7 (KIID, 17 Feb 2026) — factsheet (31 Aug 2026) states 4/7. Conflict unresolved; KIID ranks higher per RULES.md Rule 4.`

Do not resolve silently, and do not present the higher-ranked value alone. A
conflict is itself information: it usually means one of the two documents was
fetched for the wrong share class.

### Share class verification

Before reporting any fund, confirm the ISIN in the fetched document matches
the ISIN being briefed. Issuers publish separate documents per share class
and their pages cross-link heavily. If the document's ISIN differs, the fetch
was wrong — discard and re-fetch.

---

## Out of scope

No performance or return comparison. No suitability or "which is better"
conclusion. No tax advice — domicile, share class and distribution policy are
reported as facts; their treatment under any tax regime is out of scope. The
one tax figure printed is the fund's own dividend withholding (Dividend
withholding, above): what the fund paid, measured from its annual report,
the same for every holder. What the investor owes is never printed. No
forecasts of fees, flows, or index changes.

**No "what this implies" section.** `RESULT` ends the answer. Phrases like
"double-counts", "creates an ambiguous split", "adds exposure without
intersection" are interpretation wearing descriptive clothing. The structural
overlap table already states which universes intersect; restating it as
consequence is the beginning of a recommendation and is forbidden by Rule 6.

`METHOD`, `PROOF` and `SOURCES` follow `RESULT` because they are evidence,
and the sections are not a place interpretation may re-enter. A sentence
that would be forbidden beside the table is forbidden below it.

If the user wants interpretation, they will ask — and it is theirs to make.

---

## Self-check

`RULES.md` Part IV checklist, plus, on every fund route:

- [ ] `METHOD` names the risk regime (SRI or SRRI), the cost basis and the
      replication basis
- [ ] `CONTEXT` is the five mandated fields and nothing else
- [ ] ISIN in each fetched document matches the ISIN being briefed
- [ ] Every figure traces to a named document and date
- [ ] `RESULT` holds tables only — fund facts, top 10, sectors, countries —
      one per question, with no method note or caveat between them
- [ ] Columns empty for every row suppressed, and named in `METHOD`
- [ ] Each column at its own precision, trailing zeros dropped — a TER of
      `0.20` prints `0.2` where the KID states two decimals
- [ ] **Top-10 weights summed in `PROOF` with addends, reconciled against
      the stated total**
- [ ] **Any 0.00% cost figure re-verified against the KID cost table, and
      the re-verification reported in `PROOF` whether or not it changed**
- [ ] **Risk indicators sanity-checked across funds; conflicts shown in
      full in `PROOF`, both values, neither resolved**
- [ ] TER labeled as annual percentage
- [ ] Holdings carry as-of dates in the table, sources in `SOURCES`
- [ ] `RESULT` opens with the Mode line
- [ ] Missing fields written as `Not available` in `CONTEXT`
- [ ] `SOURCES` carries publication date and retrieval timestamp per row
- [ ] No verdict, ranking by quality, or suitability language — in `RESULT`
      or in any section after it
- [ ] **`RESULT` ends the answer — no implications or takeaways, and none
      smuggled into `METHOD` or `PROOF`**
