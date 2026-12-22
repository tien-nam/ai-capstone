from pathlib import Path
import pandas as pd
import time

root = Path("favorita-grocery-sales-forecasting")

items = pd.read_csv(root / "items.csv")
items = items.loc[
    items["perishable"].eq(1),
    ["item_nbr", "family"]
]

results = []
start = time.perf_counter()

reader = pd.read_csv(
    root / "train.csv",
    chunksize=1_000_000,
    dtype={
        "date": "string",
        "store_nbr": "int16",
        "item_nbr": "int32",
        "unit_sales": "float64",
        "onpromotion": "string"
    },
    usecols=[
        "date",
        "store_nbr",
        "item_nbr",
        "unit_sales",
        "onpromotion"
    ]
)

for i, chunk in enumerate(reader, 1):

    chunk = chunk.loc[
        chunk["date"].str[:4].isin(
            ["2015", "2016", "2017"]
        )
    ]

    if chunk.empty:
        continue

    chunk = chunk.merge(
        items,
        on="item_nbr",
        how="inner",
        validate="many_to_one"
    )

    chunk["year"] = chunk["date"].str[:4]

    chunk["onpromotion"] = (
        chunk["onpromotion"].str.lower().str.strip()
    )

    chunk = chunk.loc[
        chunk["onpromotion"].isin(["true", "false"])
    ].copy()

    chunk["negative"] = chunk["unit_sales"].lt(0)

    summary = chunk.groupby(
        ["year", "family", "onpromotion"]
    ).agg(
        records=("unit_sales", "size"),
        total_sales=("unit_sales", "sum"),
        negative_records=("negative", "sum")
    )

    results.append(summary)

    if i % 10 == 0:
        print(f"Processed chunk {i}", flush=True)

final = pd.concat(results).groupby(
    level=[0, 1, 2]
).sum()

final["mean_sales"] = (
    final["total_sales"] / final["records"]
)

print(final.to_string())

final.to_csv("perishable_promotion_profile.csv")

print(f"\nElapsed: {time.perf_counter() - start:.1f} seconds")
print("Saved: perishable_promotion_profile.csv")
