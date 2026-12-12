# Can You Judge a Food by Its Label? Predicting Nutri-Score Grades of GCC Packaged Foods

**CS3072 – Data Science Using Python · Fall 2026 · Final Project**
Team: Farah Alnaqib · Arwa Alshaikh · Maysoon Idres

## Question

Can the Nutri-Score grade (A = healthiest … E = least healthy) of a packaged food sold in Saudi Arabia and the GCC be predicted from the information on its label **other than the nutrition facts table** (ingredients, additives, processing level, claims, origin, packaging), and which visible cues best signal an unhealthy product?

## Main results

| Model (test set, 415 products) | Accuracy | Macro F1 | Within one grade |
|---|---|---|---|
| Baseline (always E) | 0.32 | 0.10 | 0.56 |
| Tuned random forest, label cues only | 0.51 | 0.48 | 0.82 |
| Reference: nutrition table only | 0.75 | 0.70 | 0.93 |

Label cues carry real but limited information. The most useful cues are the position of sugar in the ingredient list, the food group and the serving size; claims (e.g. "no added sugar"), sweeteners and packaging add almost nothing. 42% of products claiming "no added sugar" are still graded D or E.

## Repository contents

```
Nutri-Score_Report.ipynb     # the full report: text, code, figures and results
data/
  gcc_nutriscore.csv         # analysis data set: 1,660 products × 26 columns
  raw/                       # raw JSON pages downloaded from the Open Food Facts API
scripts/
  collect_data.py            # downloads data/raw/ from the Open Food Facts API
  build_dataset.py           # builds data/gcc_nutriscore.csv from data/raw/
requirements.txt
```

## How to reproduce

```bash
pip install -r requirements.txt
jupyter notebook Nutri-Score_Report.ipynb     # Kernel > Restart & Run All
```

The notebook reads `data/gcc_nutriscore.csv` and reproduces every number in the report. To rebuild the data from scratch (optional, takes about 30 minutes because the API is rate-limited):

```bash
python scripts/collect_data.py     # downloads data/raw/ (already included)
python scripts/build_dataset.py    # rebuilds data/gcc_nutriscore.csv
```

## Data source

[Open Food Facts](https://world.openfoodfacts.org) — a free, open, crowd-sourced database of food products (Open Database License). Downloaded through the official search API on **10 December 2026**: all products tagged as sold in Saudi Arabia, the UAE, Kuwait, Qatar, Bahrain or Oman that have a Nutri-Score grade (2,839 unique products). We kept the 1,660 products that have an ingredient list.

## Codebook (`data/gcc_nutriscore.csv`)

Unit of observation: one packaged food product (one barcode).

| Column | Description | Type / values | Role |
|---|---|---|---|
| `code` | Product barcode (EAN/UPC) | text | identifier |
| `product_name` | Product name as entered on Open Food Facts | text | identifier |
| `nutriscore_grade` | Nutri-Score grade computed by Open Food Facts from the nutrition table | A, B, C, D, E | **outcome** |
| `nutriscore_score` | Nutri-Score points behind the grade (lower = healthier) | integer, −16 to 50 | context only |
| `nova_group` | Processing level: 1 unprocessed, 2 culinary ingredient, 3 processed, 4 ultra-processed | 1–4, 14% missing | predictor |
| `food_group` | Main food group (PNNS level 1) | 10 categories incl. Unknown | predictor |
| `ingredients_n` | Number of ingredients | integer | predictor |
| `additives_n` | Number of additives (E-numbers) | integer | predictor |
| `sugar_position` | Position of the first sugar/syrup/honey in the ingredient list; 0 = no sugar | integer | predictor |
| `has_sweetener` | Contains an intense/artificial sweetener (E950–E969, E420/E421, stevia, sucralose) | 0/1 | predictor |
| `palm_oil` | Contains palm oil (Open Food Facts ingredient analysis) | yes, maybe, no, unknown | predictor |
| `vegan_status` | Vegan / vegetarian status (Open Food Facts ingredient analysis) | vegan, vegetarian, non-vegan, non-vegetarian, unknown | predictor |
| `allergens_n` | Number of declared allergens | integer | predictor |
| `claims_n` | Number of labels and claims (organic, halal, no added sugar, …) | integer | predictor |
| `origin` | From the barcode prefix: 628 Saudi; 627/629/608 other GCC; otherwise imported | Saudi, Other GCC, Imported | predictor |
| `packaging` | Main packaging material | plastic, metal, glass, paper/cardboard, other, unknown | predictor |
| `quantity_g` | Package size (g or ml) | float, 22% missing | predictor |
| `serving_g` | Serving size (g or ml) | float, 29% missing | predictor |
| `no_added_sugar_claim` | Carries a "no added sugar" claim | 0/1 | descriptive analysis only |
| `energy_kcal` | Energy per 100 g (kcal) | float | reference model only |
| `sugars` | Sugars per 100 g (g) | float | reference model only |
| `saturated_fat` | Saturated fat per 100 g (g) | float | reference model only |
| `salt` | Salt per 100 g (g) | float | reference model only |
| `fiber` | Fibre per 100 g (g) | float | reference model only |
| `proteins` | Protein per 100 g (g) | float | reference model only |
| `fat` | Fat per 100 g (g) | float | not used |

Nutrient columns are **never** used as predictors of the label-only model, because the Nutri-Score is computed from them (data leakage).
