# Finding the instrument

Reference for Holdnote (`holdnote`). Follow `RULES.md`.

Every route starts by knowing exactly which stock or ETF is meant. Run this
first on whatever the user typed, before any fetch:

```
python3 <skill>/scripts/find.py "<what they typed>" ["<another>" …]
```

It reads the shipped list (`instruments/README.md`): about 100,000 listed
stocks and ETFs by ticker, ISIN or name, any broker's spelling (`VUAAl_EQ`,
`SXR8 GY`, `LSE:VUSA`, `BRK.B`), everyday and Bulgarian names included (`coke`,
`кока кола`).

- **`FOUND`** — go on with that ISIN. When it prints `Also:`, `METHOD` says
  which one was used: `Identified: RR = Rolls-Royce Holdings plc
  (GB00B63H8491); also a ticker of Richtech Robotics`. The report's title
  carries the full name, so a wrong guess shows at once.
- **`ASK`** — one question, with the options it prints, by name and
  exchange. BYD is a casino company's ticker and a car maker's name: both are
  offered. Never pick one silently, and never ask when what they wrote
  already settles it: "BAE", "the London one", their broker's currency, a
  holding in their file.
- **`TYPO`** — an ISIN with a wrong check digit. Ask them to check it; never
  search for a near match.
- **`LOOK UP`** — not in the list. That is a gap in the list, never proof
  that the thing does not exist. Next section.

**The list says what a ticker means and nothing else.** No fee, price, size
or class is printed from it, and it is not a source. The ISIN is confirmed on
the first issuer document or filing the route opens; when the document says
otherwise, the document wins and the run starts again on the right one.

A name in another script or language is written in English first ("Епъл" →
Apple). A misspelling is tried corrected once.

## Not in the list

New listings, small exchanges and unlisted funds. In this order, stopping at
the first that names one instrument with its ISIN:

1. Web search: `"<ticker>" ISIN ETF` or `"<name>" stock ticker ISIN`.
2. The issuer's own product page (`references/fund-documents.md` → Issuer
   document map) or the company's investor page.
3. The exchange's instrument page.

An ISIN found this way is checked in the EU register, which WebFetch reads and
which holds everything traded in the EU: `https://registers.esma.europa.eu/solr/esma_registers_firds/select?q=isin:<ISIN>&fl=isin,gnr_full_name,gnr_cfi_code&rows=5&wt=json`.
Its class starts with `C` or `EY` for a fund and `ES` for a share.

Two sources that agree on the ISIN, one of them the issuer or the exchange.
Then the route runs as for any other, and `METHOD` says `Identified: by web
search, <page>`.

**Found nothing:** say what was tried, and ask for the ISIN: it is on the
instrument's page in their broker's app. Say "I couldn't find it", never "it
doesn't exist".

**Not a stock or an ETF** (a crypto coin, an option, a savings account, a
CFD): say so in one line and what Holdnote covers. A crypto ETP is covered.

**No longer listed:** the list marks some; the mark is sometimes wrong, so it
is checked on the exchange or the company's page before it is repeated.
