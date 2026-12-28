"""Render release evidence from frozen aggregates without loading observations or models."""
import argparse
import json
from math import isclose
from pathlib import Path

from capstone_tools.usda_exports import sha256

ROOT = Path(__file__).resolve().parents[1]
MODELS = {"hist_gradient_boosting": "HistGradientBoosting", "hierarchical_median": "Hierarchical median"}
EXAMPLES = (("location", "Los Angeles, California", "Los Angeles"),
            ("origin", "Canada", "Canada origin"),
            ("origin", "Florida", "Florida origin"),
            ("package", "10 lb cartons", "10 lb cartons"),
            ("package", "15 lb flats", "15 lb flats"))


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def compile_summary(run):
    freeze = read(run / "freeze.json")
    access = read(run / "holdout_access.json")
    holdout = read(run / "holdout_results.json")
    development = read(run / "development_replay.json")
    original = ROOT / "p03_machine_learning/development_diagnostics.json"
    digest = sha256(run / "freeze.json")
    if digest != access["freeze_sha256"] or digest != holdout["freeze_sha256"]:
        raise ValueError("Access and result do not match the frozen protocol")
    if sha256(original) != freeze["development_evidence_sha256"]:
        raise ValueError("Development evidence fingerprint mismatch")
    for period in (development, holdout):
        if (period["eligible"] != period["scored"] + period["abstained"]
                or not isclose(period["coverage"], period["scored"] / period["eligible"])
                or any(period["metrics"][name]["n"] != period["scored"] for name in MODELS)):
            raise ValueError("Common cohort accounting failed")
    if (holdout["raw_rows"] != holdout["eligible"] + holdout["exact_duplicates_removed"]
            + holdout["missing_target_or_key"]):
        raise ValueError("Holdout row reconciliation failed")
    for dimension, partitions in holdout["slices"].items():
        if (sum(group["eligible"] for group in partitions.values()) != holdout["eligible"]
                or sum(group["scored"] for group in partitions.values()) != holdout["scored"]):
            raise ValueError(f"Subgroup partition does not reconcile: {dimension}")
    subset = {key: holdout[key] for key in (
        "raw_rows", "exact_duplicates_removed", "missing_target_or_key", "eligible", "scored",
        "abstained", "coverage", "metrics", "support_tiers")}
    return {
        "scope": "research evaluation of reported USDA terminal market tomato low quotes",
        "deployment_ready": False,
        "training_year": freeze["fit_year"], "development_year": freeze["development_year"],
        "holdout_report_dates": [freeze["first_date"], freeze["last_date"]],
        "development_replay": development,
        "holdout": subset,
        "selected_subgroups": [
            {"dimension": field, "value": label, "display_label": display}
            | holdout["slices"][field][label] for field, label, display in EXAMPLES],
        "fingerprints": {
            "development_evidence_sha256": sha256(original), "freeze_sha256": digest,
            "models_sha256": freeze["model_sha256"], "holdout_aggregate_sha256": sha256(run / "holdout_results.json"),
            "holdout_archive_sha256": freeze["archive_sha256"], "holdout_csv_sha256": freeze["member_sha256"],
        },
    }


def write_figures(output, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = ("#126782", "#C46A25")
    fig, ax = plt.subplots(figsize=(8, 4.4))
    splits = (summary["development_replay"], summary["holdout"])
    for i, (name, label) in enumerate(MODELS.items()):
        x = [point + (i - .5) * .34 for point in range(2)]
        bars = ax.bar(x, [split["metrics"][name]["mae"] for split in splits],
                      width=.34, label=label, color=colors[i])
        ax.bar_label(bars, fmt="%.2f", padding=3)
    ax.set_xticks([0, 1], ["2025 development\n32,362 paired rows", "2026 holdout\n37,679 paired rows"])
    ax.set_ylabel("MAE in reported quote units")
    ax.set_title("Holdout ranking reverses the development comparison")
    ax.set_ylim(bottom=0, top=15)
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(output / "paired_mae.png", dpi=160)
    plt.close(fig)

    fig, (error, coverage) = plt.subplots(1, 2, figsize=(10, 4.8),
                                         sharey=True, gridspec_kw={"width_ratios": [1.6, 1]})
    groups = summary["selected_subgroups"]
    for i, (name, label) in enumerate(MODELS.items()):
        y = [point + (i - .5) * .34 for point in range(len(groups))]
        error.barh(y, [group["metrics"][name]["mae"] for group in groups],
                   height=.32, label=label, color=colors[i])
    error.set_yticks(range(len(groups)), [group["display_label"] for group in groups])
    error.invert_yaxis()
    error.set_xlabel("Paired MAE in quote units")
    error.legend(frameon=False, loc="lower right")
    bars = coverage.barh(range(len(groups)), [100 * group["coverage"] for group in groups], color="#6B7880")
    coverage.bar_label(bars, fmt="%.1f%%", padding=3)
    coverage.set(xlabel="Eligible rows scored", xlim=(0, 116), xticks=(0, 50, 100))
    fig.suptitle("Selected 2026 slices separate error from coverage")
    fig.tight_layout()
    fig.savefig(output / "subgroup_error_coverage.png", dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen_run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    summary = compile_summary(args.frozen_run)
    args.output.mkdir(parents=True)
    with (args.output / "holdout_summary.json").open("x", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, allow_nan=False)
        handle.write("\n")
    write_figures(args.output, summary)
    print(f"Compiled {summary['holdout']['scored']} paired saved scores without opening source data")


if __name__ == "__main__":
    main()
