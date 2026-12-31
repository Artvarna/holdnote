# The list of stocks and ETFs

`instruments.tsv.gz`: isin, kind (`E` ETF, `S` stock), size 0 to 6, listed
(1 or 0), name, symbols. Built by `scripts/build_instruments.py` from
[FinanceDatabase](https://github.com/JerBouma/FinanceDatabase), refreshed
monthly. `extra.csv`: listings and everyday names it lacks, each with where
it was read. `nicknames.csv`: what people say when the list has a company under
another name (`кока кола`, `coke`), and well-known names it lacks.

It answers one question: which instrument does this ticker, ISIN or name
mean? Nothing in a report is quoted from it.

`overlap.json`: how much 23 popular ETFs share with each other, and the ten
biggest companies of each, from the issuers' own holdings files. Built by
`scripts/build_overlap.py`, refreshed monthly with the list. A report does
print these, with the date of the older file.

FinanceDatabase is used under the MIT License:

> Copyright (c) 2023 Jeroen Bouma
>
> Permission is hereby granted, free of charge, to any person obtaining a copy
> of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights
> to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all
> copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
> IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
> SOFTWARE.
