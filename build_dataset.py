"""Build data/gcc_nutriscore.csv from the raw Open Food Facts API pages in data/raw/.

One row per product. Keeps products sold in a GCC country that have a Nutri-Score
grade and an ingredient list, and derives the 14 label-based predictors.
Nutrient values per 100 g are kept only for the reference model (never as predictors).
"""
import glob, json, re
import numpy as np
import pandas as pd

rows = {}
for f in sorted(glob.glob("data/raw/*.json")):
    for p in json.load(open(f))["products"]:
        rows[p["code"]] = p          # a product listed in several countries is kept once
raw = pd.DataFrame(rows.values())
print("unique products with a grade:", len(raw))

raw["ingredients_n"] = pd.to_numeric(raw["ingredients_n"], errors="coerce")
df = raw[raw["ingredients_n"] > 0].copy()
print("with an ingredient list:", len(df))

def as_list(x):
    return x if isinstance(x, list) else []

# --- sugar position: first sugar ingredient in the written ingredient list (0 if none)
SUGAR_WORDS = ["sugar", "sucre", "azúcar", "zucchero", "zucker", "سكر", "syrup", "sirop", "شراب",
               "glucose", "dextrose", "fructose", "sucrose", "saccharose", "honey", "miel", "عسل",
               "molasses", "maltose", "دبس"]
SUGAR_TAGS = {"en:sugar", "en:added-sugar", "en:glucose", "en:glucose-syrup", "en:dextrose", "en:syrup",
              "en:fructose", "en:invert-sugar", "en:sugar-syrup", "en:glucose-fructose-syrup",
              "en:invert-sugar-syrup", "en:cane-sugar", "en:corn-syrup", "en:sucrose",
              "en:high-fructose-corn-syrup", "en:brown-sugar", "en:honey", "en:molasses"}
NOT_SUGAR = ["sugar free", "sugar-free", "no added sugar", "sans sucre", "بدون سكر", "sweetener"]

def sugar_position(row):
    tags = as_list(row["ingredients_tags"])
    if not SUGAR_TAGS.intersection(tags):
        return 0
    text = str(row.get("ingredients_text") or "").lower()
    text = re.sub(r"\(.*?\)|\[.*?\]", "", text)               # ignore sub-ingredients in brackets
    parts = [p.strip() for p in re.split(r"[,;،]", text) if p.strip()]
    for i, part in enumerate(parts, start=1):
        if any(w in part for w in SUGAR_WORDS) and not any(n in part for n in NOT_SUGAR):
            return i
    # text missing or in another script: estimate from the order of the tags
    first = min(tags.index(t) for t in SUGAR_TAGS.intersection(tags))
    return int(round(first / len(tags) * row["ingredients_n"])) + 1

df["sugar_position"] = df.apply(sugar_position, axis=1)

# --- artificial / intense sweeteners (E-numbers) or sweetener ingredients
SWEETENERS = {"en:e420", "en:e421", "en:e950", "en:e951", "en:e952", "en:e953", "en:e954", "en:e955",
              "en:e957", "en:e959", "en:e960", "en:e960a", "en:e961", "en:e962", "en:e965", "en:e966",
              "en:e967", "en:e968", "en:e969"}
df["has_sweetener"] = df.apply(
    lambda r: int(bool(SWEETENERS.intersection(as_list(r["additives_tags"])))
                  or any("sweetener" in t or "stevia" in t or "sucralose" in t
                         for t in as_list(r["ingredients_tags"]))), axis=1)

# --- palm oil and vegan status from Open Food Facts' ingredient analysis
def palm(tags):
    tags = as_list(tags)
    if "en:palm-oil" in tags: return "yes"
    if "en:may-contain-palm-oil" in tags: return "maybe"
    if "en:palm-oil-free" in tags: return "no"
    return "unknown"
df["palm_oil"] = df["ingredients_analysis_tags"].apply(palm)

def vegan(tags):
    tags = as_list(tags)
    if "en:vegan" in tags: return "vegan"
    if "en:vegetarian" in tags: return "vegetarian"
    if "en:non-vegetarian" in tags: return "non-vegetarian"
    if "en:non-vegan" in tags: return "non-vegan"
    return "unknown"
df["vegan_status"] = df["ingredients_analysis_tags"].apply(vegan)

# --- counts
df["additives_n"] = pd.to_numeric(df["additives_n"], errors="coerce").fillna(0).astype(int)
df["ingredients_n"] = df["ingredients_n"].astype(int)
df["allergens_n"] = df["allergens_tags"].apply(lambda t: len(as_list(t)))
df["claims_n"] = df["labels_tags"].apply(lambda t: len(as_list(t)))
df["no_added_sugar_claim"] = df["labels_tags"].apply(lambda t: int("en:no-added-sugar" in as_list(t)))

# --- categorical label fields
df["nova_group"] = pd.to_numeric(df["nova_group"], errors="coerce")
df["food_group"] = df["pnns_groups_1"].replace({"unknown": "Unknown"}).fillna("Unknown")

def origin(code):
    if code.startswith("628"): return "Saudi"
    if code[:3] in ("627", "629", "608"): return "Other GCC"   # Kuwait, UAE, Bahrain GS1 prefixes
    return "Imported"
df["origin"] = df["code"].astype(str).apply(origin)

def packaging(tags):
    tags = " ".join(as_list(tags))
    if not tags: return "unknown"
    for key, name in [("glass", "glass"), ("alumin", "metal"), ("metal", "metal"), ("steel", "metal"),
                      ("cardboard", "paper/cardboard"), ("paper", "paper/cardboard"),
                      ("pet", "plastic"), ("plastic", "plastic"), ("pp-", "plastic"), ("hdpe", "plastic"),
                      ("ldpe", "plastic"), ("polystyrene", "plastic")]:
        if key in tags: return name
    return "other"
df["packaging"] = df["packaging_materials_tags"].apply(packaging)

df["quantity_g"] = pd.to_numeric(df["product_quantity"], errors="coerce")
df["serving_g"] = pd.to_numeric(df["serving_quantity"], errors="coerce")
df["countries_n"] = df["countries_tags"].apply(lambda t: len(as_list(t)))

# --- nutrients per 100 g: used ONLY for the reference model
NUTR = {"energy_kcal": "energy-kcal_100g", "sugars": "sugars_100g", "saturated_fat": "saturated-fat_100g",
        "salt": "salt_100g", "fiber": "fiber_100g", "proteins": "proteins_100g", "fat": "fat_100g"}
for col, key in NUTR.items():
    df[col] = df["nutriments"].apply(lambda n: n.get(key) if isinstance(n, dict) else np.nan)
    df[col] = pd.to_numeric(df[col], errors="coerce")

df["nutriscore_grade"] = df["nutriscore_grade"].str.upper()
df["product_name"] = df["product_name"].fillna("").str.replace(r"\s+", " ", regex=True).str.strip()

keep = ["code", "product_name", "nutriscore_grade", "nutriscore_score",
        "nova_group", "food_group", "ingredients_n", "additives_n", "sugar_position", "has_sweetener",
        "palm_oil", "vegan_status", "allergens_n", "claims_n", "origin", "packaging",
        "quantity_g", "serving_g", "no_added_sugar_claim",
        "energy_kcal", "sugars", "saturated_fat", "salt", "fiber", "proteins", "fat"]
out = df[keep].sort_values("code").reset_index(drop=True)
out.to_csv("data/gcc_nutriscore.csv", index=False)
print(out.shape)
print(out.isna().sum()[out.isna().sum() > 0])
