# Alibaba Supplier Search Scraper in Python: find and score the suppliers behind any Alibaba product keyword

Alibaba supplier search API example for Python and Node: turn a product keyword (`yoga mat`, `custom tote bags`, `cnc machining parts`) into **one row per supplier** with business type (manufacturer or trading company), years on Alibaba, Verified / Gold / Trade Assurance, inspection company (SGS, TÜV, Intertek ...), rating and sub-scores, response rate, online revenue band, staff, export markets, price range and lowest MOQ, then rank them with a simple trust score.

It calls the [Alibaba Supplier Search Scraper](https://apify.com/rel8ble/alibaba-supplier-search-scraper) actor on Apify through the official `apify-client`. Plain HTTP on Alibaba's side, no browser, no Alibaba login.

> Disclosure: I built this actor; it's a paid tool on Apify ($0.60 per 1,000 suppliers, no start fee). The Apify free plan's monthly credit covers about 8,300 suppliers.

Walkthrough article: [Manufacturer, trader or a badminton shop? Scoring the suppliers behind an Alibaba search with Python](https://dev.to/rel8ble/manufacturer-trader-or-a-badminton-shop-scoring-the-suppliers-behind-an-alibaba-search-with-python-3aj3)

## Quick start

```bash
pip install -r requirements.txt
export APIFY_TOKEN=<YOUR_APIFY_TOKEN>        # Windows: set APIFY_TOKEN=<YOUR_APIFY_TOKEN>
python example.py "yoga mat" "yoga block"

# or score the included real sample without calling Apify:
python example.py --from-json sample-output.json
```

`example.py` runs the actor with Trade Assurance on, scores every supplier 0-10, flags weak ones and writes `alibaba_suppliers.csv`.

## Python

```python
from apify_client import ApifyClient

client = ApifyClient("<YOUR_APIFY_TOKEN>")

run = client.actor("rel8ble/alibaba-supplier-search-scraper").call(run_input={
    "searchTerms": ["yoga mat", "yoga block"],
    "maxSuppliersPerSearch": 50,
    "tradeAssuranceOnly": True,
    # "manufacturersOnly": True,
    # "minYearsOnAlibaba": 3,
    # "minRating": "4.5",
})

for s in client.dataset(run["defaultDatasetId"]).iterate_items():
    if "supplierId" not in s:
        continue
    print(s["rank"], s["supplierName"], "|", "/".join(s["businessType"]),
          "|", s["verifiedBy"], "| rating", s["rating"], "| MOQ", s["lowestMoq"])
```

## Node.js

```javascript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: '<YOUR_APIFY_TOKEN>' });
const run = await client.actor('rel8ble/alibaba-supplier-search-scraper').call({
    searchTerms: ['yoga mat'],
    manufacturersOnly: true,
    tradeAssuranceOnly: true,
    maxSuppliersPerSearch: 20,
});
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(items.filter((s) => s.supplierId).map((s) => `${s.supplierName} (${s.yearsOnAlibaba} yrs)`));
```

## curl (CSV straight back)

```bash
curl -X POST "https://api.apify.com/v2/acts/rel8ble~alibaba-supplier-search-scraper/run-sync-get-dataset-items?format=csv" \
  -H "Authorization: Bearer <YOUR_APIFY_TOKEN>" -H "Content-Type: application/json" \
  -d '{"searchTerms": ["yoga mat"], "tradeAssuranceOnly": true}'
```

## Input

| Field | Default | Description |
|---|---|---|
| `searchTerms` | `["yoga mat"]` | Product keywords or Alibaba search URLs |
| `maxSuppliersPerSearch` | 50 | Suppliers saved per keyword after filters. 0 = all from the scanned pages |
| `maxPagesPerSearch` | 10 | Result pages scanned per keyword (48 products each), 1-20 |
| `supplierCountry` | - | 2-letter code, e.g. `CN`, `IN`, `VN`, `TR` |
| `verifiedSuppliersOnly` / `verifiedProOnly` / `goldSuppliersOnly` / `tradeAssuranceOnly` | false | Badge filters |
| `manufacturersOnly` | false | Skip pure trading companies |
| `minYearsOnAlibaba` / `minRating` / `minReviews` / `minEmployees` | - | Minimums (rating on a 0-5 scale) |
| `minPrice` / `maxPrice` / `maxMoq` | - | Only consider products in this price / MOQ range |
| `includeAds` | true | Suppliers found through sponsored listings count too |
| `dedupeAcrossSearches` | true | One row (one charge) per supplier across all keywords |

## Sample output (real, trimmed)

Rank 1 for `yoga mat` from a run on 30 Oct 2026 (the full 5-row sample is in [`sample-output.json`](sample-output.json)):

```json
{
  "searchTerm": "yoga mat",
  "rank": 1,
  "supplierName": "Fuqing Shengde Ruibo Technology Co., Ltd.",
  "supplierUrl": "https://shengdeproduct.en.alibaba.com/",
  "country": "China",
  "businessType": ["Trading Company"],
  "isManufacturer": false,
  "yearsOnAlibaba": 3,
  "verifiedSupplier": true,
  "goldSupplier": true,
  "tradeAssurance": true,
  "verifiedBy": "SGS",
  "rating": 4.4,
  "reviewCount": 14,
  "ratingProductQuality": 4.5,
  "ratingSupplierService": 4.2,
  "ratingOnTimeShipment": 4.5,
  "responseRatePct": 89.3,
  "transactionsCount": 90,
  "onlineRevenueUsd": 220000,
  "employees": 10,
  "factorySizeSqm": 160,
  "mainProducts": "Yoga Mat, Exercise Mat, Yoga Block, Yoga Roller, Fitness Set",
  "matchingProducts": 4,
  "sponsoredListings": 3,
  "productPriceMin": 2.8,
  "productPriceMax": 9.99,
  "lowestMoq": 100,
  "soldCountTotal": 3786,
  "sampleProducts": [
    {
      "title": "SHENGDE Yoga & Pilates Tapis Yoga Personalized Ecofriendly Recycled Slip Resistance Custom Logo TPE Yoga Mat",
      "url": "https://www.alibaba.com/product-detail/SHENGDE-Yoga-Pilates-Tapis-Yoga-Personalized_1601430051590.html",
      "priceText": "US $2.80-$2.90",
      "moqText": "300 pieces",
      "isAd": false
    }
  ],
  "matchedSearchTerms": ["yoga mat"]
}
```

## What example.py prints on that sample

```
score  rank  supplier                                   type                         flags
    8     3  Wenzhou Qiangfeng Technology Co., Ltd.     Manufacturer/Trading Company -
    7     4  Hefei Avant Fitness Co., Ltd.              Trading Company              -
    5     1  Fuqing Shengde Ruibo Technology Co., Ltd.  Trading Company              -
    3     2  Xiamen Kejinqu Toy Products Co., Ltd.      Trading Company              every listing is an ad
    0     5  Tianjin Xiqing District Baoya Trading Firm Trading Company              only 1 reviews; keyword not in main products; revenue band $1,000+
```

All five are Gold Suppliers with Trade Assurance, so those badges separate nobody here. The score uses what does: third-party inspection, manufacturer code, years, rating with enough reviews, response rate, revenue band, whether the keyword is a main product, and export markets. Search #3 (a manufacturer, 5 years, 98.8% response, 8 export markets) ends up first; search #5 (5.0 from one review, $1K+ revenue band, main products "badminton, football, clothes") ends up last. Change the weights in `trust_score()` to your own rules.

## Pricing

| You get | You pay |
|---|---|
| 20 suppliers | $0.012 |
| 50 suppliers | $0.03 |
| 1,000 suppliers | $0.60 |
| 10,000 suppliers | $6.00 |

$0.60 per 1,000 suppliers, pay per result, no start fee. Search pages, suppliers removed by your filters, duplicates and failed requests are not charged.

## Limits

- Up to 20 search pages per keyword (about 960 products, usually 400-600 different suppliers).
- Search-card data: address and detailed capabilities live on the supplier's own pages.
- Fill rates on 50 `yoga mat` suppliers: name, country, years, response rate, main products, price and MOQ on every row; rating 96%, revenue band 98%, verified 62%, factory size 60%, export markets 52%, staff and transactions 46%.
- Alibaba matches keywords loosely; check `sampleProducts` when precision matters.
- No personal contact details (names, phones, emails). Use `contactSupplierUrl`, Alibaba's own inquiry form.

## Related

- Store page: https://apify.com/rel8ble/alibaba-supplier-search-scraper
- Full supplier catalogs: [alibaba-supplier-store-scraper-python](https://github.com/Rel8ble/alibaba-supplier-store-scraper-python)
- One row per product: [alibaba-product-scraper-python](https://github.com/Rel8ble/alibaba-product-scraper-python)
- Price ladders, SKUs, lead times: [alibaba-product-details-scraper-python](https://github.com/Rel8ble/alibaba-product-details-scraper-python)
- Other B2B sources: [global-sources-scraper-python](https://github.com/Rel8ble/global-sources-scraper-python), [dhgate-scraper-python](https://github.com/Rel8ble/dhgate-scraper-python)

## License

MIT for the code in this repo. The actor itself is a paid tool on Apify.

Need a custom scraper or a ready dataset? Hire me on Fiverr: https://www.fiverr.com/rel8ble
