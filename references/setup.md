# Setup

Reference for Holdnote (`holdnote`). Follow `RULES.md`.

Runs on "set up Holdnote", "get started" or "save my portfolio". **Attach,
two taps, done.** The user sees their holdings read back before they are
asked where to keep them, and everything else has a default.

Setup is never a gate. A stock or fund brief needs none, and an attached
export with "what do I own?" is answered straight away
(`references/any-broker.md`); setup is only how they keep it.

**Keep it fast.** One message, one screen of taps, one closing message. Ask
nothing that is not below: no currency, lenses, targets, name or GitHub. Skip
any step the conversation has already answered.

## 1. Attach

Holdings already attached or typed: go to step 2, with the four disclaimer
lines printed first. Otherwise send this one message and wait:

```
Attach a screenshot of your holdings or your broker's export. Or type them, with what each is worth: "VWCE 12 shares €1,596, AAPL 3.5 shares €672". That's all I need. Nothing to add yet? Say "later".

Holdnote is a research tool, not a financial adviser.
It describes what filings and fund documents say; it never says buy, sell or hold.
It can be wrong. Check anything important in the original documents.
It is not affiliated with or endorsed by Warren Buffett or Berkshire Hathaway.
```

The disclaimer is shown, not asked about: a tap on it was a step that taught
nobody anything. A screenshot comes first because it carries values, and a
typed list asks for them, so the weights need no prices fetched: on a phone or
the web there are none to fetch, and a first report with no percentages is
no report.

**"Later", or they only want somewhere to keep theses or tripwires:** no
holdings are needed for that. Skip to step 3's `Save on my computer` with
`me/profile.md` alone, and end with one line on what they can do now. With no
computer linked there is nothing to save yet: say a thesis comes back as text
to keep, and stop there. Never ask for holdings twice.

## 2. One screen

Import it (`references/any-broker.md`, steps 1–4; a Trading 212 export:
Trading 212, first time) and show what was read, as step 5 there says. Then a single
`AskUserQuestion` call with both questions. Where that tool is not available,
ask both in one plain message.

1. **Did I read this right?** — `Looks right` · `Fix something`. This is
   any-broker's confirm step, asked once, here. Any `Check:` line is named
   in it. Whether something is a fund or a stock is looked up, not asked.
   No value for a holding, and no browser to fetch prices: ask what those are
   worth in the same message, once.
2. **How do you want to keep it?**
   - `Give me a file` (first, recommended) — nothing to set up: they attach
     it next time. Works on every device.
   - `Save on my computer` — a folder there, through the Claude desktop app.

A re-attached `holdnote-portfolio` or `holdnote-holdings` file was confirmed when it was made: ask
only the second question. `Fix something`: fix it through the script, show
the table again and go on; the second answer stands.

## 3. Done

- **Give me a file.** Send the two `--handover` files: the Holdnote page and
  the spreadsheet (any-broker → Hand it over).
- **Save on my computer.** Ask for a folder in one line (suggest
  `Documents/Holdnote`), request access to it
  (`device_request_folder_access`), and write `me/holdings.csv` and
  `me/profile.md` (from `templates/me/profile.md`, with its defaults, their
  broker, and today as `Disclaimer seen:`) into it. If the computer is not
  linked, send the file instead and say in one line how to link it: open this
  chat in the Claude desktop app on that computer. Never stall on it. A
  Trading 212 user's answer about the account is saved too, so it is asked
  once: `Broker: Trading 212, only mine` in the profile, or for a shared one
  `me/ownership.md` with its `Cutoff:`.

Never copy blank templates the user has no use for yet; `me/theses/` and
`me/log/` are created the first time something is written to them. Never
overwrite a file that already has content: show the difference and ask first.

Then answer "what do I own?" with the **Allocation table only** (`Tables:
Allocation (asked: setup)`), so the first report doesn't wait on a round of
fetches for every fund. Still no values and no prices: leave the table out,
list what they hold and say in one line that a screenshot, or what each is
worth, adds the percentages. No `Welcome:` line: setup is the welcome. `Next:` is
one line, made from their own largest holding:

```
Next: say "quick brief on VWCE" or "what's inside my funds?"
```

## Full look-through, later

GitHub is never offered during setup: it needs an account, a repository and a
wait. It is offered on a look-through's `Next:` line, where the user can see
what is missing, and runs on "set up full look-through" (or when they ask for
GitHub by name). It adds every fund's full holdings, not just a top 10, and
week-on-week holdings changes, fetched daily.

Give these steps and wait for the repo's `owner/name`:

1. Open https://github.com/Artvarna/holdnote and click **Use this
   template** → **Create a new repository**.
2. Name it `holdnote`, choose **Private**, click **Create repository**.
3. In the new repo, open **Actions** and enable workflows if GitHub asks.

Attach it with push access (`add_repo`, `access: "push"`) and clone it; if
attaching is refused, relay the tool's reason (most often: connect GitHub in
Claude's settings) and keep what they had. Then write `me/holdings.csv`,
`me/profile.md` and `me/funds.md` (below), commit as `Set up Holdnote`, push,
and — when `funds.md` got any rows — ask them to run the Action once: their
repo → **Actions** → **Fund holdings** → **Run workflow**. Before the push it
would find no funds and fetch nothing.

End with one line: full look-through starts after the Action's first run, and
week-on-week changes a week after that. The same run fetches the Decision
Mirror's benchmark history, so "me vs my lazy twin" works from then on for
anyone with dated trades (a Trading 212 export, or
`templates/me/transactions.csv` filled in).

### Their funds

For each `fund` row, look its ISIN up in the skill's
`templates/fund-catalog.md`, in the ISIN column or an `Also` cell (another
share class of the same fund). **Found:** write `| TICKER | ISIN | | |` with
the user's own ticker and ISIN — `fund_holdings.py` takes the issuer and the
link from the catalogue, so no lookup is needed, from any device. **Not
found:** find its issuer from its ISIN; for SSGA, iShares, Vanguard UK or
Amundi, find the one thing `me/funds.md` needs (the holdings file link, the
iShares product ID, the Vanguard port ID, or nothing) from the issuer's own
fund page in the browser, and write the row. With no browser, or a fund from
any other issuer, it gets no row and is briefed from its factsheet; say so in
one line. The look-through then covers the other funds and names the share
it could not look through.

## Settings, later

Never asked during setup. Each has a default in `templates/me/profile.md` and
is changed when the user says so ("change my settings", "use the Graham lens
every time", "reports in full"), or offered once on a brief's `METHOD`
`Next:` line the first time it would matter:

- **Base currency** — EUR · USD · GBP (any other: typed)
- **Report length** — Quick · Short · Full (Quick: the Buffett scorecard only, fewest fetches)
- **Extra lenses on every brief** — Graham · Lynch · Piotroski · none
- **Circle of competence** — the industries they understand well enough to
  judge a company in. Map the answer to GICS sector names, read them back,
  and write the confirmed list. Until it is set, briefs print no circle
  note (`references/buffett.md`), and the checklist's first filter rests on
  the user's own answer alone.
- **Name** — how reports address them.
- **Mirror benchmark** — never in the settings screen: it is set by the
  first Decision Mirror run, before its result, and only changed when the
  user asks by name (`references/decision-mirror.md` → The benchmark is
  locked before the result). A change is logged with the old value.

One `AskUserQuestion` call carries the first four when they ask to change
settings without naming one.
