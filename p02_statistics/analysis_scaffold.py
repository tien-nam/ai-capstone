# P02 student implementation scaffold
# Run from p02_statistics. Original CSV must be present in data/.
from pathlib import Path
import hashlib
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

DATA = Path("data/winequality-red.csv")
EXPECTED_SHA256 = "4a402cf041b025d4566d954c3b9ba8635a3a8a01e039005d97d6a710278cf05e"

def load_data():
    raw = DATA.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED_SHA256:
        raise ValueError("Dataset integrity mismatch; inspect original archive.")
    df = pd.read_csv(DATA, sep=";")
    assert df.shape == (1599, 12)
    assert df[["alcohol", "quality"]].notna().all().all()
    df["quality_group"] = pd.cut(df["quality"], bins=[2,5,6,8],
                                 labels=["Low","Medium","High"])
    assert df["quality_group"].notna().all()
    return df

def describe(df):
    print(df.head())
    print(df.dtypes)
    print(df.describe())
    print(df["quality_group"].value_counts())
    print(df.groupby("quality_group", observed=True)["alcohol"].describe())
    print("Repeated rows:", df.duplicated().sum())

def figures(df):
    fig, ax = plt.subplots()
    sns.histplot(data=df, x="alcohol", ax=ax)
    ax.set(title="Alcohol distribution", xlabel="Alcohol (% vol)", ylabel="Count")
    plt.show()
    fig, ax = plt.subplots()
    sns.boxplot(data=df, x="quality_group", y="alcohol", ax=ax)
    ax.set(title="Alcohol by quality group", xlabel="Quality group", ylabel="Alcohol (% vol)")
    plt.show()
    fig, ax = plt.subplots()
    sns.violinplot(data=df, x="quality_group", y="alcohol", cut=0, ax=ax)
    ax.set(title="Alcohol distribution by quality group", xlabel="Quality group", ylabel="Alcohol (% vol)")
    plt.show()

# Student task: state hypotheses, justify independence and rank-based test,
# implement Kruskal-Wallis, interpret output, and assess repeated-row sensitivity.
# Transfer the workflow to analysis.ipynb with Markdown explanations.
if __name__ == "__main__":
    df = load_data()
    describe(df)
    figures(df)
