"""Alibaba supplier search example: get the suppliers behind a product keyword and score them.

Usage:
    pip install -r requirements.txt
    set APIFY_TOKEN=<YOUR_APIFY_TOKEN>      (Linux/macOS: export APIFY_TOKEN=...)
    python example.py "yoga mat" "yoga block"

    # re-score rows you already downloaded, no Apify call:
    python example.py --from-json sample-output.json

Writes:
    alibaba_suppliers.csv   one row per supplier with its trust score and red flags
"""
import argparse
import csv
import json
import os

TOKEN = os.environ.get("APIFY_TOKEN", "<YOUR_APIFY_TOKEN>")
ACTOR = "rel8ble/alibaba-supplier-search-scraper"

FIELDS = [
    "score", "flags", "rank", "searchTerm", "supplierName", "country", "businessType", "yearsOnAlibaba",
    "verifiedBy", "rating", "reviewCount", "responseRatePct", "onlineRevenueUsd", "employees",
    "matchingProducts", "sponsoredListings", "productPriceMin", "productPriceMax", "lowestMoq",
    "soldCountTotal", "mainProducts", "supplierUrl", "contactSupplierUrl",
]


def trust_score(s):
    """0-10 points from the supplier card. Tune the weights to your own sourcing rules."""
    keyword = (s.get("searchTerm") or "").lower()
    points = 0
    points += 2 if s.get("verifiedBy") else 0                      # third-party inspected (SGS, TUV, Intertek ...)
    points += 2 if s.get("isManufacturer") else 0                  # Alibaba's own business type code
    points += 1 if (s.get("yearsOnAlibaba") or 0) >= 3 else 0
    points += 1 if (s.get("rating") or 0) >= 4.5 and (s.get("reviewCount") or 0) >= 10 else 0
    points += 1 if (s.get("responseRatePct") or 0) >= 95 else 0
    points += 1 if (s.get("onlineRevenueUsd") or 0) >= 100_000 else 0
    points += 1 if keyword and keyword in (s.get("mainProducts") or "").lower() else 0
    points += 1 if s.get("exportCountries") else 0
    return points


def red_flags(s):
    keyword = (s.get("searchTerm") or "").lower()
    flags = []
    if (s.get("reviewCount") or 0) < 5:
        flags.append(f"only {s.get('reviewCount') or 0} reviews")
    if keyword and keyword not in (s.get("mainProducts") or "").lower():
        flags.append("keyword not in main products")
    if s.get("onlineRevenueUsd") is not None and s["onlineRevenueUsd"] < 10_000:
        flags.append(f"revenue band ${s['onlineRevenueUsd']:,}+")
    if s.get("matchingProducts") and s.get("sponsoredListings") == s.get("matchingProducts"):
        flags.append("every listing is an ad")
    return flags


def fetch(search_terms):
    from apify_client import ApifyClient

    client = ApifyClient(TOKEN)
    run = client.actor(ACTOR).call(run_input={
        "searchTerms": search_terms,
        "maxSuppliersPerSearch": 50,
        "tradeAssuranceOnly": True,
        # "manufacturersOnly": True,
        # "verifiedSuppliersOnly": True,
        # "minYearsOnAlibaba": 3,
        # "maxMoq": 100,
    })
    return list(client.dataset(run["defaultDatasetId"]).iterate_items())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("keywords", nargs="*", default=["yoga mat"])
    ap.add_argument("--from-json", help="score a saved dataset file instead of calling Apify")
    args = ap.parse_args()

    if args.from_json:
        with open(args.from_json, encoding="utf-8") as f:
            rows = json.load(f)
    else:
        rows = fetch(args.keywords)
    rows = [r for r in rows if r.get("supplierId")]  # skip any summary record

    for r in rows:
        r["score"] = trust_score(r)
        r["flags"] = "; ".join(red_flags(r))
    rows.sort(key=lambda r: (-r["score"], r.get("rank") or 0))

    with open("alibaba_suppliers.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: "/".join(r[k]) if isinstance(r.get(k), list) else r.get(k) for k in FIELDS})

    print(f"{'score':>5}  {'rank':>4}  {'supplier':42} {'type':28} flags")
    for r in rows:
        print(f"{r['score']:>5}  {r.get('rank') or '-':>4}  {r['supplierName'][:42]:42} "
              f"{'/'.join(r.get('businessType') or [])[:28]:28} {r['flags'] or '-'}")
    print(f"\n{len(rows)} suppliers -> alibaba_suppliers.csv")


if __name__ == "__main__":
    main()
