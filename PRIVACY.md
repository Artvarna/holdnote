# Privacy policy

Last updated: 20 December 2026

Holdnote is an open-source Claude skill. It runs inside your own Claude
session and has no server, account system or analytics of its own.

## What Holdnote collects

Nothing. Holdnote does not collect, store or share personal data, and it
has no way to send data to its author.

## What Holdnote reads

- **Files you give it**: a broker export, a screenshot of your holdings, or
  the files in your `me/` folder. These are read inside your Claude session
  to answer your question.
- **Public documents**: SEC filings, fund factsheets, KIDs, fund holdings
  files, exchange prices, ECB rates and news articles. The full list of
  sites is in the README under "What it connects to". A request to these
  sites names at most the fund, ticker or ISIN being researched, never
  amounts or account details. When you add holdings, Holdnote may ask the EU
  regulator's public register (ESMA) whether they are funds or stocks: that
  request can name up to six ISINs, never how much you hold.

## Where your data is kept

Only where you choose: a folder on your computer, your own private
GitHub repository, or nowhere (you attach your file each time). Holdnote
writes there only when you ask it to save something. Deleting that folder or
repository deletes everything Holdnote kept.

Your conversations with Claude are handled by Anthropic under its own
privacy policy: https://www.anthropic.com/legal/privacy

## Things only you can send

- **holdnote.app links.** Holdnote can give you a link that opens the
  Portfolio X-ray or Thesis builder with your funds filled in. They sit
  after the `#` in the link, which browsers never send to the site.
- **Fund overlap.** To compare funds, Holdnote may read one public file from
  its own GitHub repository: the same file for everyone. The request says
  nothing about you or what you own; the comparison happens in your session.
- **The page you keep** after "Before you buy" is made in your session and
  given to you. It holds what you said you own, why and how much you were
  thinking of, and what you checked before. Holdnote has no copy: attach it
  again or delete it as you like.
- **"Report a problem".** Holdnote builds a pre-filled GitHub issue link,
  with amounts, quantities and account numbers removed. Nothing is sent
  until you open it and press Submit yourself, and the issue is public.
- **Email** to hello@holdnote.app or security@holdnote.app reaches the
  maintainer's inbox and is used only to reply.

## Optional GitHub setup

If you choose the GitHub option, a GitHub Actions workflow in your own copy
of the repository downloads public fund holdings files and commits them to
that repository. It runs under your GitHub account and sends nothing
elsewhere.

## Contact

Questions about privacy: hello@holdnote.app, or open an issue at
https://github.com/Artvarna/holdnote/issues
