import nbformat as nbf

nb = nbf.v4.new_notebook()

md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

nb.cells = [

    md("""# P02 — Statistical Analysis Using Python

## Retail Intelligence: Promotional Sales Analysis

Dataset: Corporacion Favorita Grocery Sales Forecasting

Research question:

Are promotional activities associated with differences
in recorded sales quantities for perishable grocery products?

### Research motivation

Student task: explain why this question matters for
inventory planning, purchasing and replenishment.
"""),

    md("## 1. Environment and reproducibility"),

    code("""from pathlib import Path
import sys
import subprocess
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

ROOT = Path.cwd()
DATA = ROOT / "favorita-grocery-sales-forecasting"

print("Python:", sys.version)
print("Pandas:", pd.__version__)

assert (DATA / "train.csv").exists()
assert (DATA / "items.csv").exists()
assert (DATA / "stores.csv").exists()

def run_script(filename):
    subprocess.run(
        [sys.executable, filename],
        check=True
    )
"""),

    md("""## 2. Dataset loading and provenance

Source:
https://www.kaggle.com/competitions/favorita-grocery-sales-forecasting/data

The training dataset contains historical store-product
sales observations. The items and stores tables provide
additional product and store attributes.
"""),

    code("""train = pd.read_csv(
    DATA / "train.csv",
    nrows=100_000
)

items = pd.read_csv(DATA / "items.csv")
stores = pd.read_csv(DATA / "stores.csv")

display(train.head())
display(train.dtypes)
display(items.head())
display(stores.head())
display(train.isna().sum())

print("Product records:", len(items))
print("Store records:", len(stores))
"""),

    md("## 3. Full dataset audit"),

    code("""run_script("audit_dataset.py")

audit = pd.read_csv("data_audit_summary.csv")
display(audit)
"""),

    md("## 4. Descriptive statistics"),

    code("""run_script("profile_perishables.py")

profile = pd.read_csv(
    "perishable_promotion_profile.csv"
)

display(profile.head(18))
"""),

    md("""## 5. Matched analytical dataset

Compare promotional and nonpromotional observations
within the same store, product, calendar month
and weekday.

The primary analysis excludes negative sales records
and uses years with complete promotion information.
"""),

    code("""run_script("build_matched_dataset.py")
run_script("validate_matched_dataset.py")

df = pd.read_csv(
    "matched_promotion_analysis.csv"
)

display(df.head())
display(df.dtypes)
display(df.describe())
display(df["family"].value_counts())

assert not df.isna().any().any()

assert not df.duplicated([
    "store_nbr",
    "item_nbr",
    "month",
    "weekday"
]).any()
"""),

    md("## 6. Exploratory visualizations"),

    code("""fig, ax = plt.subplots(figsize=(8, 4))

ax.bar(
    audit["year"].astype(str),
    audit["promo_coverage_pct"]
)

ax.set(
    title="Promotion Data Completeness by Year",
    xlabel="Year",
    ylabel="Promotion coverage (%)",
    ylim=(0, 105)
)

plt.tight_layout()
plt.show()
"""),

    code("""d = df["sales_difference"]
lower, upper = d.quantile([0.01, 0.99])

fig, ax = plt.subplots(figsize=(9, 5))

ax.hist(
    d[d.between(lower, upper)],
    bins=60,
    edgecolor="white"
)

ax.axvline(0, linestyle="--")

ax.set(
    title="Distribution of Matched Sales Differences",
    xlabel="Promotional minus nonpromotional sales",
    ylabel="Matched groups"
)

plt.tight_layout()
plt.show()

print("Visualization excludes outer 1% tails.")
print("Primary inference retains all matched groups.")
"""),

    code("""family_means = (
    df.groupby("family")["sales_difference"]
    .mean()
    .sort_values()
)

fig, ax = plt.subplots(figsize=(9, 5))

family_means.plot.barh(ax=ax)

ax.axvline(0, linestyle="--")

ax.set(
    title="Mean Matched Sales Difference by Product Family",
    xlabel="Mean sales difference",
    ylabel="Product family"
)

plt.tight_layout()
plt.show()
"""),

    md("""### Figure comparison

Student task:

Compare the three figures and explain which one
most directly addresses the research question.
Discuss the difference between data completeness,
distribution shape and product-family heterogeneity.
"""),

    md(r"""## 7. Statistical hypotheses

Let $D_i$ represent the matched difference between
promotional and nonpromotional mean recorded sales.

$$H_0: \mu_D = 0$$

$$H_1: \mu_D \neq 0$$

Significance level: 0.05.

The proposed method is an intercept-only regression
with two-way cluster-robust covariance estimation
using store and product identifiers.

Student task: explain the method and its assumptions.
"""),

    code("""run_script("statistical_inference.py")

primary = pd.read_csv(
    "statistical_inference_results.csv"
)

families = pd.read_csv(
    "family_inference_results.csv"
)

display(primary)
display(families)

result = primary.loc[
    primary["analysis"].eq("Primary")
].iloc[0]

print("Estimate:", result["estimate"])
print("Test statistic:", result["t_statistic"])
print("p-value:", result["p_value"])

print(
    "Decision:",
    "Reject H0"
    if result["p_value"] < 0.05
    else "Fail to reject H0"
)
"""),

    md("## 8. Confidence intervals and sensitivity analysis"),

    code("""plot = families.sort_values("estimate")

fig, ax = plt.subplots(figsize=(9, 6))

ax.errorbar(
    plot["estimate"],
    plot["analysis"],
    xerr=[
        plot["estimate"] - plot["ci_lower"],
        plot["ci_upper"] - plot["estimate"]
    ],
    fmt="o",
    capsize=4
)

ax.axvline(0, linestyle="--")

ax.set(
    title="Product-Family Estimates and 95% Confidence Intervals",
    xlabel="Mean matched sales difference",
    ylabel="Product family"
)

plt.tight_layout()
plt.show()

display(primary)
"""),

    md("""## Additional robustness analysis

Evaluate whether the primary association remains
consistent across years, negative-sales treatment,
extreme observations and alternative weighting.

The 2017 observation period ends on August 15.
"""),

    code("""run_script("robustness_analysis.py")

robustness = pd.read_csv("robustness_results.csv")
weighting = pd.read_csv("weighting_sensitivity_results.csv")

display(robustness)
display(weighting)

assert len(df) == 415309
assert robustness["status"].eq("OK").all()
"""),

    md("""## 9. Interpretation for a nontechnical audience

Student task:

Explain the primary result, its practical meaning
for grocery operations, and why an association
does not establish a causal promotional effect.
"""),

    md("""## 10. Limitations and potential bias

Consider:

- Observational promotion selection bias.
- Missing promotion information before 2015.
- Unrecorded zero-sales observations.
- Remaining temporal dependence.
- Negative sales and possible returns.
- Extreme sales observations.
- Different product measurement units.
- Few product clusters in some families.

Student task: explain the most consequential
limitations in your own words.
"""),

    md("""## 11. Summary

Student task: write four to six sentences explaining
the findings, analytical challenges and implications.
"""),

    md("""## 12. References and AI-use disclosure

Add the dataset citation, assigned methodology
reading, relevant peer-reviewed statistical sources,
and an accurate disclosure of AI assistance.
""")
]

nb.metadata = {
    "kernelspec": {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3"
    }
}

nbf.validate(nb)
nbf.write(nb, "analysis.ipynb")

print("Notebook created.")
print("Total cells:", len(nb.cells))
