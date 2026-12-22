import pandas as pd
import numpy as np

df = pd.read_csv("matched_promotion_analysis.csv")

keys = [
    "store_nbr",
    "item_nbr",
    "month",
    "weekday"
]

print("\n--- DATASET INTEGRITY ---")
print("Shape:", df.shape)
print("Duplicate matched keys:", df.duplicated(keys).sum())
print("Missing values:")
print(df.isna().sum())

print("\n--- MATCHING QUALITY ---")
print(df[["promo_days", "nonpromo_days"]].describe())

print("\n--- DIRECTION OF DIFFERENCES ---")
d = df["sales_difference"]

print("Positive:", (d > 0).sum())
print("Negative:", (d < 0).sum())
print("Zero:", (d == 0).sum())

print("\n--- EXTREME NEGATIVE DIFFERENCES ---")
print(df.nsmallest(10, "sales_difference").to_string(index=False))

print("\n--- EXTREME POSITIVE DIFFERENCES ---")
print(df.nlargest(10, "sales_difference").to_string(index=False))

print("\n--- QUANTILES ---")
print(d.quantile([0, .001, .01, .05, .25, .5, .75, .95, .99, .999, 1]))

print("\n--- STORE-LEVEL SUMMARY ---")
store = df.groupby("store_nbr")["sales_difference"].mean()
print(store.describe())
print("Stores with positive mean:", (store > 0).sum())

print("\n--- PRODUCT-LEVEL SUMMARY ---")
product = df.groupby("item_nbr")["sales_difference"].mean()
print(product.describe())
print("Products with positive mean:", (product > 0).sum())

print("\n--- FAMILY-LEVEL SUMMARY ---")
print(df.groupby("family")["sales_difference"].agg(
    ["count", "mean", "median", "std"]
))

print("\n--- MATCHING SENSITIVITY ---")

for minimum in [1, 2, 3]:
    subset = df.loc[
        df["promo_days"].ge(minimum)
        & df["nonpromo_days"].ge(minimum)
    ]

    print(
        f"Minimum observations per group: {minimum}; "
        f"Groups: {len(subset):,}; "
        f"Mean difference: {subset['sales_difference'].mean():.6f}"
    )

print("\n--- DIFFERENCE CONSISTENCY ---")
print(np.allclose(
    df["sales_difference"],
    df["promo_mean"] - df["nonpromo_mean"]
))
