from pathlib import Path
import pandas as pd
import time

start = time.perf_counter()

root = Path("favorita-grocery-sales-forecasting")
items = pd.read_csv(root / "items.csv")

perishable = set(
    items.loc[items["perishable"].eq(1), "item_nbr"]
)

keys = ["date", "store_nbr", "item_nbr"]

duplicate_keys = 0
duplicate_ids = 0
date_order_violations = 0
negative_perishable = 0
total = 0

first_date = None
last_date = None
previous_date = None
previous_id = None

carry = None
extreme = []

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

    total += len(chunk)

    low = chunk["date"].min()
    high = chunk["date"].max()

    first_date = low if first_date is None else min(first_date, low)
    last_date = high if last_date is None else max(last_date, high)

    dates = chunk["date"]

    date_order_violations += int(
        (dates < dates.shift()).sum()
    )

    if previous_date is not None:
        date_order_violations += int(
            dates.iloc[0] < previous_date
        )

    previous_date = dates.iloc[-1]

    ids = chunk["id"]

    duplicate_ids += int(
        (ids.diff().dropna() <= 0).sum()
    )

    if previous_id is not None:
        duplicate_ids += int(
            ids.iloc[0] <= previous_id
        )

    previous_id = ids.iloc[-1]

    eligible = (
        dates.str[:4].isin(["2015", "2016", "2017"])
        & chunk["item_nbr"].isin(perishable)
    )

    negative_perishable += int(
        (eligible & chunk["unit_sales"].lt(0)).sum()
    )

    target = (
        chunk["store_nbr"].eq(11)
        & chunk["item_nbr"].eq(1960892)
        & dates.str.startswith("2017-03")
    )

    if target.any():
        extreme.append(chunk.loc[target].copy())

    key_data = chunk[keys]

    if carry is not None:
        key_data = pd.concat(
            [carry, key_data],
            ignore_index=True
        )

    final_date = key_data["date"].iloc[-1]

    complete = key_data.loc[
        key_data["date"].ne(final_date)
    ]

    duplicate_keys += int(
        complete.duplicated(keys).sum()
    )

    carry = key_data.loc[
        key_data["date"].eq(final_date)
    ].copy()

    if i % 10 == 0:
        print(f"Processed chunk {i}", flush=True)

if carry is not None:
    duplicate_keys += int(
        carry.duplicated(keys).sum()
    )

print("\n--- SOURCE DATA VALIDATION ---")
print("Total records:", total)
print("First date:", first_date)
print("Last date:", last_date)
print("Date order violations:", date_order_violations)
print("Non-increasing IDs:", duplicate_ids)
print("Duplicate sales keys:", duplicate_keys)
print("Negative perishable records, 2015-2017:",
      negative_perishable)

if date_order_violations:
    print("WARNING: Duplicate-key scan is inconclusive.")

print("\n--- EXTREME OBSERVATION INVESTIGATION ---")

if extreme:
    target = pd.concat(extreme, ignore_index=True)

    target["weekday"] = pd.to_datetime(
        target["date"]
    ).dt.day_of_week

    print(target.to_string(index=False))

    print("\nFriday observations:")
    print(
        target.loc[target["weekday"].eq(4)]
        .to_string(index=False)
    )

print(f"\nElapsed: {time.perf_counter() - start:.1f}s")
