from pathlib import Path
import pandas as pd
import time

root = Path("favorita-grocery-sales-forecasting")
items = pd.read_csv(root / "items.csv")
stores = pd.read_csv(root / "stores.csv")

item_keys = set(items["item_nbr"])
store_keys = set(stores["store_nbr"])
perishable_keys = set(
    items.loc[items["perishable"] == 1, "item_nbr"]
)

results = []
total = 0
start = time.perf_counter()

reader = pd.read_csv(
    root / "train.csv",
    chunksize=1_000_000,
    dtype={
        "id": "int64",
        "date": "string",
        "store_nbr": "int16",
        "item_nbr": "int32",
        "unit_sales": "float64",
        "onpromotion": "string"
    }
)

for i, chunk in enumerate(reader, 1):
    year = chunk["date"].str[:4]
    promo = chunk["onpromotion"].str.lower().str.strip()

    audit = pd.DataFrame({
        "year": year,
        "records": 1,
        "promo_true": promo.eq("true").fillna(False).astype(int),
        "promo_false": promo.eq("false").fillna(False).astype(int),
        "promo_missing": promo.isna().astype(int),
        "promo_invalid": (
            promo.notna() & ~promo.isin(["true", "false"])
        ).astype(int),
        "negative_sales": chunk["unit_sales"].lt(0).astype(int),
        "zero_sales": chunk["unit_sales"].eq(0).astype(int),
        "missing_sales": chunk["unit_sales"].isna().astype(int),
        "perishable": chunk["item_nbr"].isin(perishable_keys).astype(int),
        "unmatched_items": (~chunk["item_nbr"].isin(item_keys)).astype(int),
        "unmatched_stores": (~chunk["store_nbr"].isin(store_keys)).astype(int)
    })

    results.append(audit.groupby("year").sum())
    total += len(chunk)

    if i % 10 == 0:
        print(f"Processed {total:,} records", flush=True)

summary = pd.concat(results).groupby(level=0).sum()

summary["promo_coverage_pct"] = (
    (summary["promo_true"] + summary["promo_false"])
    / summary["records"] * 100
).round(2)

print("\n--- FULL DATASET AUDIT ---")
print(summary.to_string())
print(f"\nTotal records: {total:,}")
print(f"Elapsed seconds: {time.perf_counter() - start:.1f}")

summary.to_csv("data_audit_summary.csv")
print("\nSaved: data_audit_summary.csv")
