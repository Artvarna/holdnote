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
        t = (i.get("ticker") or i.get("bticker") or "").split(" ")[0].replace("/", "").replace(".", "")
        if t and i.get("bloombergIsoCountry", "US") in ("US", "IE", "GB", "CH", "BM", "NL", "PA", "LR", "JE", "SG"): tick.setdefault(t, k)
text = open(f("CSPX"), "rb").read().decode("utf-8-sig", "replace")
print("cspx head", text[:80].replace("\n", " "))
cs, miss = collections.defaultdict(float), []
if text.lstrip()[:1] == "{":
    print("cspx json keys", list(json.loads(text))[:5]); rows = []
    for r in json.loads(text).get("aaData", []): rows.append((r[0], r[1], r[3], r[5]["raw"] if isinstance(r[5], dict) else r[5]))
else:
    body = [l for l in text.splitlines()[1:] if l.strip()]; R = list(csv.reader(body)); H = R[0]
    rows = [(r[H.index("Ticker")], r[H.index("Name")], r[H.index("Asset Class")], r[H.index("Weight (%)")]) for r in R[1:] if len(r) > H.index("Weight (%)")]
for t, n, cls, w in rows:
    if cls != "Equity": continue
    t = str(t).replace(".", "").replace("/", "").strip()
    k = tick.get(t)
    if k is None: miss.append((t, n, w)); continue
    cs[k] += float(str(w).replace(",", ""))
print("CSPX|VWCE", round(sum(min(cs[k], van[k]) for k in cs), 2), len(cs), "not matched by ticker:", len(miss), miss[:12])
