# one-off: overlap recomputed from the raw issuer files, sharing no code with scripts/
import csv, io, json, glob, collections, sys
d = sys.argv[1]
def f(t): return sorted(glob.glob(f"{d}/{t}-*"))[-1]
def ssga(t):
    import openpyxl
    rows = [[c for c in r] for r in openpyxl.load_workbook(f(t), read_only=True).worksheets[0].iter_rows(values_only=True)]
    h = next(i for i, r in enumerate(rows) if any(str(c).strip() == "ISIN" for c in r if c))
    ci = [str(c).strip() for c in rows[h]].index("ISIN"); cw = next(i for i, c in enumerate(rows[h]) if c and "Percent" in str(c) or c and "Weight" in str(c))
    out = collections.defaultdict(float)
    for r in rows[h + 1:]:
        i = str(r[ci] or "").strip()
        if len(i) == 12:
            try: out[i[2:8] if i[:2] in ("US", "CA") else i] += float(r[cw])
            except (TypeError, ValueError): pass
    return out
a, b = ssga("SPY5"), ssga("SPPW")
print("SPPW|SPY5", round(sum(min(a[k], b[k]) for k in a if k in b), 2), sum(k in b for k in a))
raw = open(f("VWCE"), "rb").read(); items = json.loads(raw)["data"]["borHoldings"][0]["holdings"]["items"]
print("vanguard keys", sorted(items[0])[:40])
van, tick = collections.defaultdict(float), {}
for i in items:
    code = i.get("isin") or ""
    if len(code) == 12 and str(i.get("securityType", "")).startswith("EQ"):
        k = code[2:8] if code[:2] in ("US", "CA") else code
        van[k] += float(i.get("marketValuePercentage") or 0)
        t = (i.get("ticker") or i.get("bticker") or "").replace("/", "").replace(".", "").replace(" ", "")
        if t: tick.setdefault(t, []).append((k, (i.get("securityLongDescription") or "") + " " + (i.get("issuerName") or "")))
text = open(f("CSPX"), "rb").read().decode("utf-8-sig", "replace")
print("cspx head", text[:80].replace("\n", " "))
cs, miss = collections.defaultdict(float), []
c = json.loads(text)["componentsByNameMap"]["holdings"]["containersByNameMap"]["all"]["dataPointsByNameMap"]
rows = list(zip(*(c[k]["value"] for k in ("ticker", "issueName", "assetClass", "holdingPercent"))))
print("cspx rows", len(rows), "date", c["asOfDate"]["value"], "vwce date", items[0]["effectiveDate"])
for t, n, cls, w in rows:
    if cls != "Equity": continue
    t = str(t).replace(".", "").replace("/", "").replace(" ", "").strip()
    head = "".join(c for c in n.upper() if c.isalnum())[:4]
    k = next((k for k, m in tick.get(t, []) if head in "".join(c for c in m.upper() if c.isalnum())), None)
    if k is None and tick.get(t): print("same ticker, other name:", t, n, [m for _, m in tick[t]][:2])
    if k is None: miss.append((t, n, w)); continue
    cs[k] += float(str(w).replace(",", ""))
print("CSPX|VWCE", round(sum(min(cs[k], van[k]) for k in cs), 2), len(cs), "not matched by ticker:", len(miss), miss[:12])
# add the two spelled differently, then list every company the two methods disagree on
for t in ("GE", "KKR"):
    w = next(float(w) for tt, n, c, w in rows if tt == t and c == "Equity"); k = tick[t][0][0]; cs[k] += w
print("CSPX|VWCE with GE and KKR", round(sum(min(cs[k], van[k]) for k in cs), 2), len(cs))
sys.path.insert(0, "scripts")
import fund_holdings as fh
from pathlib import Path
fh.use_funds(Path("templates/fund-catalog.md"))
F = {}
for s in fh.SOURCES.values():
    p = fh.latest_file(Path(d), s.ticker)
    if p: F[s.ticker] = fh.load_fund(s, p)
E = fh.exposures(list(F.values())); A, B = E["CSPX"].weights, E["VWCE"].weights
theirs = {k.split(":")[1]: k for k in A.keys() & B.keys()}
label = {i["isin"][2:8] if i["isin"][:2] in ("US", "CA") else i["isin"]: i["securityLongDescription"] for i in items if len(i.get("isin") or "") == 12}
print("holdnote", round(float(sum(min(A[k], B[k]) for k in A.keys() & B.keys())), 2), len(theirs))
print("only mine:", [(k, label.get(k), round(cs[k], 3), round(van[k], 3)) for k in cs if k not in theirs])
print("only holdnote:", [(k, label.get(k)) for k in theirs if k not in cs])
print("different weight|", [(label.get(k), round(cs[k], 3), round(float(A[theirs[k]]), 3)) for k in cs if k in theirs and abs(cs[k] - float(A[theirs[k]])) > 0.002])
print("--- why sysco")
for t, fu in F.items():
    for r in fu.rows:
        if "SYSCO" in r.name.upper(): print("SY", t, fu.as_of, r.name, r.isin, r.bbg, r.weight)
for t in ("CSPX", "SWDA", "SPY5"):
    X = E[t].weights
    print("NK", t, [k for k in X if not k.startswith(("cusip:", "isin:"))][:10], [k for k in X if "SYSCO" in str(k).upper() or "871829" in k])
only = sorted(((float(A[k]), k) for k in A if k not in B), reverse=True)[:25]
order = fh.name_order()
print("NK in CSPX, not in VWCE:", [(round(w, 3), fh.name_for(k, E, order), k) for w, k in only])
