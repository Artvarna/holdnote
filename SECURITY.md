# Security policy

## Reporting a vulnerability

Please report security problems privately, not in a public issue. Either:

- **On GitHub:** go to the repository's **Security** tab, select
  **Report a vulnerability**, and describe the problem and how to
  reproduce it.
- **By email:** write to [security@holdnote.app](mailto:security@holdnote.app)
  with the same details.

You'll get a reply within 7 days. Fixes are released as a new version on
the default branch, and the release notes say what was fixed.

## Scope

Holdnote is a Claude skill: Markdown instructions plus Python scripts that
run in your own Claude session. Relevant reports include a script that
reads or writes outside the user's chosen `me/` folder, a request that
sends user data to a third party, or instructions that could make Claude
act without the user's request.

The website at [holdnote.app](https://holdnote.app) is in scope too: its
Portfolio X-ray and Thesis builder are meant to run entirely in the browser,
so anything that sends a visitor's funds, amounts or notes elsewhere is a
security problem.
