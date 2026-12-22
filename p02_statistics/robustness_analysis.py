from pathlib import Path
import ast
import subprocess
import sys
import time

import numpy as np
import pandas as pd
import statsmodels.api as sm

from scipy import stats
from statsmodels.stats.sandwich_covariance import (
    cov_cluster_2groups
)

start = time.perf_counter()
root = Path.cwd()

PRIMARY = root / "matched_promotion_analysis.csv"
RETURNS = root / "matched_promotion_with_returns.csv"

assert PRIMARY.exists()

df = pd.read_csv(PRIMARY)


def cluster_test(data, label):
    """Estimate the mean using two-way clustered covariance."""

    y = data["sales_difference"].to_numpy(dtype=float)

    model = sm.OLS(
        y, np.ones((len(y), 1))
    ).fit()

    store = pd.factorize(data["store_nbr"])[0]
    product = pd.factorize(data["item_nbr"])[0]

    n_stores = len(np.unique(store))
    n_products = len(np.unique(product))

    covariance, _, _ = cov_cluster_2groups(
        model,
        store,
        product,
        use_correction=True
    )

    estimate = float(model.params[0])
    variance = float(covariance[0, 0])
    dof = min(n_stores, n_products) - 1

    result = {
        "analysis": label,
        "groups": len(data),
        "stores": n_stores,
        "products": n_products,
        "estimate": estimate
    }

    if variance <= 0 or dof <= 0:
        result["status"] = "Invalid covariance"
        return result

    se = np.sqrt(variance)
    t = estimate / se
    critical = stats.t.ppf(0.975, dof)

    result.update({
        "standard_error": se,
        "t_statistic": t,
        "p_value": 2 * stats.t.sf(abs(t), dof),
        "ci_lower": estimate - critical * se,
        "ci_upper": estimate + critical * se,
        "status": "OK"
    })

    return result


# 1. Primary benchmark

results = [cluster_test(df, "Primary")]


# 2. Temporal stability

years = df["month"].astype(str).str[:4]

for year in ["2015", "2016", "2017"]:

    subset = df.loc[years.eq(year)]

    results.append(
        cluster_test(subset, f"Year {year}")
    )


# 3. Influence of the largest negative group

extreme_index = df["sales_difference"].idxmin()

results.append(
    cluster_test(
        df.drop(index=extreme_index),
        "Exclude largest negative group"
    )
)


# 4. Negative-sales sensitivity

source = (
    root / "build_matched_dataset.py"
).read_text(encoding="utf-8-sig")

old_filter = '& chunk["unit_sales"].ge(0)'
new_filter = '& chunk["unit_sales"].notna()'

assert source.count(old_filter) == 1
assert source.count('"matched_promotion_analysis.csv"') == 1

modified = source.replace(
    old_filter,
    new_filter
).replace(
    '"matched_promotion_analysis.csv"',
    '"matched_promotion_with_returns.csv"'
)

ast.parse(modified)

print("\nBuilding negative-sales sensitivity dataset...")

subprocess.run(
    [sys.executable, "-c", modified],
    cwd=root,
    check=True
)

returns = pd.read_csv(RETURNS)

assert not returns.isna().any().any()

assert not returns.duplicated([
    "store_nbr",
    "item_nbr",
    "month",
    "weekday"
]).any()

results.append(
    cluster_test(
        returns,
        "Include negative sales"
    )
)


# 5. Alternative weighting
# Descriptive estimands, not independent-sample tests.

store_means = df.groupby(
    "store_nbr"
)["sales_difference"].mean()

product_means = df.groupby(
    "item_nbr"
)["sales_difference"].mean()

weighting = pd.DataFrame([
    {
        "weighting": "Equal matched-group weighting",
        "entities": len(df),
        "estimate": df["sales_difference"].mean()
    },
    {
        "weighting": "Equal store weighting",
        "entities": len(store_means),
        "estimate": store_means.mean()
    },
    {
        "weighting": "Equal product weighting",
        "entities": len(product_means),
        "estimate": product_means.mean()
    }
])

summary = pd.DataFrame(results)

print("\n--- ROBUSTNESS RESULTS ---")
print(summary.to_string(index=False))

print("\n--- ALTERNATIVE WEIGHTING ---")
print(weighting.to_string(index=False))

summary.to_csv(
    "robustness_results.csv",
    index=False
)

weighting.to_csv(
    "weighting_sensitivity_results.csv",
    index=False
)

print("\nPrimary matched groups:", len(df))
print("Including negative sales:", len(returns))

print(
    f"\nElapsed: {time.perf_counter() - start:.1f}s"
)
