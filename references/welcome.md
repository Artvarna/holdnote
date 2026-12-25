# Welcome

Reference for Holdnote (`holdnote`). Follow `RULES.md`.

People who have just added Holdnote don't know what to type. This gives them
a start when they ask for one, and a short card under their first answer when
they don't. It never stands between a user and an answer.

## "Holdnote", "start", "how do I use this?"

No fetch, no report sections. One line, then one `AskUserQuestion`:

- Line: `Holdnote reads the real fund documents and company filings for you.
  Research, not financial advice.`
- Question: `What do you want to do first?`
  - `Check something before I buy` → ask which stock or ETF, then
    `references/before-you-buy.md`. It needs no file, so it comes first
  - `See what I own` → `references/setup.md`, from step 1
  - `Show me an example` → `references/demo.md`

Where that tool is not available, print the line and these three:

```
1. Thinking of buying something? Say "I'm thinking of buying CSPX"
2. See what you own: attach your broker's export or a screenshot
3. See an example: "show me a demo"
```

A user who already has Holdnote files gets the same three, with `See what I
own` running on the saved holdings instead of setup.

## The card under a first answer

When the user looks new, the draft's `METHOD` ends with this line, exactly:

```
Welcome: new user
```

`scripts/render.py` turns it into the card and leaves out what the user just
did, so never write the card by hand (with no shell, print the lines of the
list above that they have not done yet, after `Next:`).

**New means all of these:**

- no Holdnote files are known, from this conversation or what Claude
  remembers;
- they attached no `holdnote-portfolio`, `holdnote-holdings` or
  `holdnote-before` file, which only an earlier run gives;
- nothing in the conversation or in memory says they have used Holdnote
  before;
- no earlier answer in this conversation carried the card.

In doubt, leave it out: a missing card costs a new user little, and a
repeated one annoys everybody else. Never on a halt, a demo, a scheduled run
or "show the tables".
