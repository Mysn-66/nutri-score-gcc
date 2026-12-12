"""Download GCC food products with a Nutri-Score from the Open Food Facts API.

Run from the repository root:  python scripts/collect_data.py
Saves one JSON file per (country, grade, page) in data/raw/. Already-downloaded
pages are skipped, so the script can be re-run after an interruption.
The search API allows at most 100 products per page and is rate-limited, so the
script waits between requests and retries on errors. Data downloaded on 10 Dec 2026.
"""
import json, os, sys, time, urllib.parse, urllib.request

UA = "CS3072-student-project/1.0 (Effat University education)"
BASE = "https://world.openfoodfacts.org/api/v2/search"
COUNTRIES = ["saudi-arabia", "united-arab-emirates", "kuwait", "qatar", "bahrain", "oman"]
FIELDS = ",".join([
    "code", "product_name", "brands", "countries_tags", "nutriscore_grade", "nutriscore_score",
    "nova_group", "food_groups_tags", "pnns_groups_1", "pnns_groups_2", "categories_tags",
    "ingredients_n", "ingredients_text", "ingredients_tags", "ingredients_analysis_tags",
    "additives_n", "additives_tags", "ingredients_from_palm_oil_n",
    "allergens_tags", "labels_tags", "packaging_tags", "packaging_materials_tags",
    "product_quantity", "serving_quantity", "quantity", "serving_size",
    "nutriments", "origins_tags", "manufacturing_places_tags", "created_t",
])


def get(params, tries=8):
    url = BASE + "?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read())
        except Exception as e:
            wait = 10 * (i + 1)
            print(f"  retry {i+1} ({type(e).__name__}) wait {wait}s", file=sys.stderr, flush=True)
            time.sleep(wait)
    raise RuntimeError("failed: " + url)


os.makedirs("data/raw", exist_ok=True)
for c in COUNTRIES:
    for g in "abcde":
        page = 1
        while True:
            path = f"data/raw/{c}_{g}_{page}.json"
            if os.path.exists(path):
                d = json.load(open(path))
            else:
                d = get({"countries_tags_en": c, "nutrition_grades_tags": g,
                         "page_size": 100, "page": page, "fields": FIELDS})
                json.dump(d, open(path, "w"))
                time.sleep(7)
            print(c, g, page, len(d["products"]), "of", d["count"], flush=True)
            if page * 100 >= d["count"]:
                break
            page += 1
print("DONE")
