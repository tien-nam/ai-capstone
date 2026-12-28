"""Diagnose and compare P03 development baselines with a fixed 2025 cohort."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from importlib.metadata import version
import json
from pathlib import Path
from statistics import median

from capstone_tools.baselines import numeric, regression_scores
from capstone_tools.usda_exports import parse_date, sha256
from p03_machine_learning.terminal_baseline import load_development_rows

FIELDS = ("location", "package", "origin", "organic")
LEGACY = ("commodity", "location", "package", "variety", "grade", "origin",
          "item_size", "organic", "environment", "properties")
LEVELS = {
    "market_package_origin_organic": FIELDS,
    "market_package_organic": ("location", "package", "organic"),
    "package_organic": ("package", "organic"),
}
MISSING = {"", "n/a", "na", "null"}
MIN_COUNT = 5


def key(row, fields):
    return tuple(row[field].strip() for field in fields)


def historical_lookup(rows, fields, minimum):
    populations = defaultdict(list)
    for row in rows:
        populations[key(row, fields)].append(float(row["low_price"]))
    return ({group: median(values) for group, values in populations.items()
             if len(values) >= minimum},
            {"groups": len(populations), "singletons": sum(len(v) == 1 for v in populations.values()),
             "under_minimum": sum(len(v) < minimum for v in populations.values())})


def hierarchical(row, history):
    for tier, fields in LEVELS.items():
        value = history[tier].get(key(row, fields))
        if value is not None:
            return value, tier
    return None, "insufficient_package_organic_history"


def score(rows, predictions, indices):
    return regression_scores((float(rows[i]["low_price"]), predictions[i]) for i in indices) if indices else None


def features(row):
    values = [row[field].strip() for field in FIELDS]
    month = parse_date(row["report_date"]).month
    return values + [month]


def fit_candidates(train, validation):
    """Use scenario metadata and date only. Fit all preprocessing on 2024."""
    import numpy as np
    from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
    from sklearn.preprocessing import OrdinalEncoder

    x_train = [features(row) for row in train]
    x_validation = [features(row) for row in validation]
    train_categories = [row[:-1] for row in x_train]
    enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1,
                         min_frequency=5, max_categories=254)
    enc.fit(train_categories)

    def encode(rows):
        categories = enc.transform([row[:-1] for row in rows])
        return np.column_stack((categories, [row[-1] for row in rows]))

    x_train = encode(x_train)
    x_validation = encode(x_validation)
    target = [float(row["low_price"]) for row in train]
    forest = RandomForestRegressor(n_estimators=100, min_samples_leaf=20, max_depth=14,
                                   random_state=42, n_jobs=4)
    # Mask category codes as categorical for HGB. The RF uses one-hot columns.
    from sklearn.preprocessing import OneHotEncoder
    from scipy.sparse import csr_matrix, hstack

    hot = OneHotEncoder(handle_unknown="ignore")
    train_hot = hot.fit_transform(x_train[:, :-1])
    validation_hot = hot.transform(x_validation[:, :-1])
    forest.fit(hstack((train_hot, csr_matrix(x_train[:, -1:])), format="csr"), target)
    forest_result = forest.predict(hstack((validation_hot, csr_matrix(x_validation[:, -1:])), format="csr"))
    booster = HistGradientBoostingRegressor(
        categorical_features=[True, True, True, True, False], loss="absolute_error",
        max_iter=120, max_leaf_nodes=15, min_samples_leaf=30, early_stopping=False, random_state=42)
    booster.fit(x_train, target)
    return {"random_forest": forest_result.tolist(),
            "hist_gradient_boosting": booster.predict(x_validation).tolist()}


def diagnostics(rows, sources, candidates):
    train, validation = [], []
    missing = {year: Counter() for year in ("2024", "2025")}
    rejected = Counter()
    for row in rows:
        year = str(parse_date(row["report_date"]).year)
        missing[year].update(field for field, value in row.items() if value.strip().lower() in MISSING)
        if (numeric(row["low_price"]) is None
                or any(value.strip().lower() in MISSING for value in key(row, ("location", "package")))):
            rejected[year] += 1
            continue
        (train if year == "2024" else validation).append(row)

    legacy, legacy_stats = historical_lookup(train, LEGACY, 1)
    history, group_stats = {}, {}
    for tier, fields in LEVELS.items():
        history[tier], group_stats[tier] = historical_lookup(train, fields, MIN_COUNT)
    fallbacks = [hierarchical(row, history) for row in validation]
    predictions = {
        "legacy": [legacy.get(key(row, LEGACY)) for row in validation],
        "hierarchical_median": [value for value, _ in fallbacks],
    }
    expanded = [i for i, (value, _) in enumerate(fallbacks) if value is not None]
    legacy_common = [i for i in expanded if predictions["legacy"][i] is not None]
    if candidates:
        modeled = fit_candidates(train, [validation[i] for i in expanded])
        for name, estimates in modeled.items():
            predictions[name] = dict(zip(expanded, estimates, strict=True))

    comparison = {}
    for name, values in predictions.items():
        indices = [i for i in (range(len(validation)) if isinstance(values, list) else values)
                   if values[i] is not None]
        comparison[name] = {"scores_on_legacy_common": score(validation, values, legacy_common),
                            "scores_on_own_coverage": score(validation, values, indices),
                            "coverage": len(indices) / len(validation)}
        if name != "legacy":
            comparison[name]["scores_on_expanded_common"] = score(validation, values, expanded)

    slices = {}
    for field in ("location", "origin", "package"):
        groups = defaultdict(list)
        for i, row in enumerate(validation):
            groups[row[field]].append(i)
        slices[field] = {}
        for group, indices in sorted(groups.items(), key=lambda pair: (-len(pair[1]), pair[0])):
            scored = [i for i in indices if predictions["legacy"][i] is not None]
            shared = [i for i in scored if predictions["hierarchical_median"][i] is not None]
            slices[field][group] = {"eligible": len(indices), "legacy_abstentions": len(indices) - len(scored),
                                    "legacy_on_common": score(validation, predictions["legacy"], shared),
                                    "hierarchical_on_common": score(validation, predictions["hierarchical_median"], shared)}
    return {"source_fingerprints": sources, "train_year": 2024, "validation_year": 2025,
            "eligible_train": len(train), "eligible_validation": len(validation),
            "rejected_target_or_primary_key": rejected, "missing_by_year": missing,
            "legacy_historical_groups": legacy_stats, "fallback_group_support": group_stats,
            "fallback_tiers": Counter(tier for _, tier in fallbacks),
            "legacy_abstention_causes": Counter(
                tier for i, (_, tier) in enumerate(fallbacks) if predictions["legacy"][i] is None),
            "features": [*FIELDS, "report_month"], "minimum_history": MIN_COUNT,
            "common_legacy_rows": len(legacy_common), "common_expanded_rows": len(expanded),
            "comparison": comparison, "slices": slices,
            "scikit_learn": version("scikit-learn"), "script_sha256": sha256(Path(__file__))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fit-candidates", action="store_true")
    args = parser.parse_args()
    rows, sources = load_development_rows(args.folder, json.loads(args.inventory.read_text(encoding="utf-8")))
    result = diagnostics(rows, sources, args.fit_candidates)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, allow_nan=False)
        handle.write("\n")
