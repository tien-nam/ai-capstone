import numpy as np
import pandas as pd
import statsmodels.api as sm

from scipy import stats
from statsmodels.stats.sandwich_covariance import cov_cluster_2groups
from statsmodels.stats.multitest import multipletests

df = pd.read_csv("matched_promotion_analysis.csv")

def cluster_test(data, label):

    y = data["sales_difference"].to_numpy(dtype=float)
    X = np.ones((len(y), 1))

    model = sm.OLS(y, X).fit()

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

    variance = float(covariance[0, 0])
    estimate = float(model.params[0])

    degrees_freedom = min(n_stores, n_products) - 1

    if variance <= 0 or degrees_freedom <= 0:
        return {
            "analysis": label,
            "groups": len(data),
            "estimate": estimate,
            "status": "Invalid covariance"
        }

    se = np.sqrt(variance)
    t_stat = estimate / se

    p_value = 2 * stats.t.sf(
        abs(t_stat),
        degrees_freedom
    )

    critical = stats.t.ppf(
        0.975,
        degrees_freedom
    )

    return {
        "analysis": label,
        "groups": len(data),
        "stores": n_stores,
        "products": n_products,
        "estimate": estimate,
        "standard_error": se,
        "t_statistic": t_stat,
        "degrees_freedom": degrees_freedom,
        "p_value": p_value,
        "ci_lower": estimate - critical * se,
        "ci_upper": estimate + critical * se,
        "status": "OK"
    }

results = []

# Primary analysis
results.append(cluster_test(df, "Primary"))

# Stricter matching
strict = df.loc[
    df["promo_days"].ge(2)
    & df["nonpromo_days"].ge(2)
]

results.append(
    cluster_test(strict, "Minimum two per condition")
)

# Trimmed distribution sensitivity
lower, upper = df["sales_difference"].quantile(
    [0.01, 0.99]
)

trimmed = df.loc[
    df["sales_difference"].between(lower, upper)
]

results.append(
    cluster_test(trimmed, "Trimmed 1% each tail")
)

# Product-family analysis
family_results = []

for family, group in df.groupby("family"):
    family_results.append(
        cluster_test(group, family)
    )

primary = pd.DataFrame(results)
families = pd.DataFrame(family_results)

valid = families["status"].eq("OK")

families["holm_p_value"] = np.nan

if valid.any():
    adjusted = multipletests(
        families.loc[valid, "p_value"],
        alpha=0.05,
        method="holm"
    )[1]

    families.loc[valid, "holm_p_value"] = adjusted

print("\n--- PRIMARY AND SENSITIVITY RESULTS ---")
print(primary.to_string(index=False))

print("\n--- FAMILY RESULTS ---")
print(families.to_string(index=False))

primary.to_csv(
    "statistical_inference_results.csv",
    index=False
)

families.to_csv(
    "family_inference_results.csv",
    index=False
)

print("\nStatistical inference completed.")
