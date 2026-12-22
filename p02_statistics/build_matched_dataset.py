from pathlib import Path
import pandas as pd
import time

root = Path("favorita-grocery-sales-forecasting")
start = time.perf_counter()

items = pd.read_csv(root / "items.csv")

items = items.loc[
    items["perishable"].eq(1),
    ["item_nbr", "family"]
]

keys = [
    "store_nbr",
    "item_nbr",
    "family",
    "month",
    "weekday",
    "onpromotion"
]

results = []

reader = pd.read_csv(
    root / "train.csv",
    chunksize=1_000_000,
    usecols=[
        "date",
        "store_nbr",
        "item_nbr",
        "unit_sales",
        "onpromotion"
    ],
    dtype={
        "date": "string",
        "store_nbr": "int16",
        "item_nbr": "int32",
        "unit_sales": "float64",
        "onpromotion": "string"
    }
)

for i, chunk in enumerate(reader, 1):

    chunk = chunk.loc[
        chunk["date"].str[:4].isin(
            ["2015", "2016", "2017"]
        )
        & chunk["unit_sales"].ge(0)
    ].copy()

    if chunk.empty:
        continue

    chunk = chunk.merge(
        items,
        on="item_nbr",
        how="inner",
        validate="many_to_one"
    )

    chunk["onpromotion"] = (
        chunk["onpromotion"].str.lower().str.strip()
    )

    chunk = chunk.loc[
        chunk["onpromotion"].isin(["true", "false"])
    ].copy()

    dates = pd.to_datetime(
        chunk["date"],
        format="%Y-%m-%d",
        errors="raise"
    )

    chunk["month"] = dates.dt.strftime("%Y-%m")
    chunk["weekday"] = dates.dt.day_of_week

    grouped = chunk.groupby(keys).agg(
        sales_sum=("unit_sales", "sum"),
        observations=("unit_sales", "size")
    )

    results.append(grouped)

    if i % 10 == 0:
        print(f"Processed chunk {i}", flush=True)

combined = pd.concat(results).groupby(
    level=list(range(len(keys)))
).sum()

del results

wide = combined.unstack("onpromotion")

matched = wide.dropna(
    subset=[
        ("observations", "true"),
        ("observations", "false")
    ]
).copy()

output = matched.index.to_frame(index=False)

output["promo_days"] = (
    matched[("observations", "true")].to_numpy()
)

output["nonpromo_days"] = (
    matched[("observations", "false")].to_numpy()
)

output["promo_mean"] = (
    matched[("sales_sum", "true")].to_numpy()
    / output["promo_days"]
)

output["nonpromo_mean"] = (
    matched[("sales_sum", "false")].to_numpy()
    / output["nonpromo_days"]
)

output["sales_difference"] = (
    output["promo_mean"] - output["nonpromo_mean"]
)

print("\nMatched groups:", len(output))
print("Stores:", output["store_nbr"].nunique())
print("Products:", output["item_nbr"].nunique())

print("\nMatched groups by family:")
print(output.groupby("family").size())

print("\nDifference summary:")
print(output["sales_difference"].describe())

print("\nMean difference by family:")
print(
    output.groupby("family")["sales_difference"]
    .mean()
)

output.to_csv(
    "matched_promotion_analysis.csv",
    index=False
)

print(f"\nElapsed: {time.perf_counter() - start:.1f}s")
print("Saved: matched_promotion_analysis.csv")

