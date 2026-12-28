"""Freeze the approved P03 candidate and score the authorized 2026 export once."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from importlib.metadata import distributions, version
from io import TextIOWrapper
import json
from math import isclose, isfinite
from pathlib import Path
import platform
from zipfile import ZipFile

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.preprocessing import OrdinalEncoder

from capstone_tools.baselines import numeric, regression_scores
from capstone_tools.usda_exports import csv_rows, parse_date, sha256
from p03_machine_learning.diagnose_baseline import (
    FIELDS, LEVELS, MIN_COUNT, MISSING, features, hierarchical, historical_lookup, key,
)
from p03_machine_learning.terminal_baseline import load_development_rows

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "p03_machine_learning"
HOLDOUT_ARCHIVE = "c02052cc8d18356b356459e4b5e1ebe6eea314affe1b3622fa9eae8766abd7ff"
HOLDOUT_MEMBER = "5407b64e3e2f0d9f4b0794077337733e47575cd19a07b4c902ac912f66b36288"
HOLDOUT_START, HOLDOUT_END = "2026-01-02", "2026-12-23"
HOLDOUT_ROWS = 38599
MODEL_NAMES = ("hierarchical_median", "hist_gradient_boosting")
SLICE_FIELDS = ("location", "origin", "package")
MIN_DESCRIPTIVE_SLICE = 30
ENCODER = dict(handle_unknown="use_encoded_value", unknown_value=-1, min_frequency=5, max_categories=254)
BOOSTER = dict(categorical_features=[True, True, True, True, False], loss="absolute_error",
               max_iter=120, max_leaf_nodes=15, min_samples_leaf=30, early_stopping=False, random_state=42)
CODE = ("p03_machine_learning/final_holdout.py", "p03_machine_learning/diagnose_baseline.py",
        "p03_machine_learning/terminal_baseline.py", "capstone_tools/baselines.py",
        "capstone_tools/usda_exports.py")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, payload):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, allow_nan=False)
        handle.write("\n")


def environment():
    return {"python": platform.python_version(),
            "packages": dict(sorted((d.metadata["Name"], d.version) for d in distributions()))}


def eligible(row):
    return numeric(row["low_price"]) is not None and all(
        value.lower() not in MISSING for value in key(row, ("location", "package")))


def encode(encoder, rows):
    scenarios = [features(row) for row in rows]
    categories = encoder.transform([scenario[:-1] for scenario in scenarios])
    return np.column_stack((categories, [scenario[-1] for scenario in scenarios]))


def paired_scores(rows, bundle):
    fallback = [hierarchical(row, bundle["history"]) for row in rows]
    indices = [i for i, (prediction, _) in enumerate(fallback) if prediction is not None]
    if not indices:
        raise ValueError("No observations on common historical support")
    design = encode(bundle["encoder"], [rows[i] for i in indices])
    estimates = bundle["model"].predict(design)
    if len(estimates) != len(indices) or not all(isfinite(float(x)) for x in estimates):
        raise ValueError("Invalid candidate predictions or alignment")
    predictions = dict(zip(indices, estimates, strict=True))

    def evaluate(cohort):
        return {
            "hierarchical_median": regression_scores(
                (float(rows[i]["low_price"]), fallback[i][0]) for i in cohort),
            "hist_gradient_boosting": regression_scores(
                (float(rows[i]["low_price"]), float(predictions[i])) for i in cohort),
        } if cohort else {model: None for model in MODEL_NAMES}

    slices = {}
    for field in SLICE_FIELDS:
        groups = defaultdict(list)
        for i, row in enumerate(rows):
            groups[row[field]].append(i)
        slices[field] = {}
        for label, group in sorted(groups.items()):
            cohort = [i for i in group if i in predictions]
            slices[field][label] = {"eligible": len(group), "scored": len(cohort),
                                    "abstained": len(group) - len(cohort),
                                    "coverage": len(cohort) / len(group),
                                    "sparse": len(cohort) < MIN_DESCRIPTIVE_SLICE,
                                    "metrics": evaluate(cohort)}
    return {"eligible": len(rows), "scored": len(indices), "abstained": len(rows) - len(indices),
            "coverage": len(indices) / len(rows), "metrics": evaluate(indices),
            "support_tiers": dict(Counter(tier for _, tier in fallback)), "slices": slices}


def freeze(folder, inventory, output):
    if version("scikit-learn") != "1.10.0":
        raise ValueError("Approved scikit-learn version differs")
    development = read(PROJECT / "development_diagnostics.json")
    rows, sources = load_development_rows(folder, inventory)
    if sources != development["source_fingerprints"]:
        raise ValueError("Development sources differ from reviewed evidence")
    train, validation = [], []
    for row in rows:
        if eligible(row):
            (train if parse_date(row["report_date"]).year == 2024 else validation).append(row)
    if len(train) != development["eligible_train"] or len(validation) != development["eligible_validation"]:
        raise ValueError("Development eligibility did not replay")
    encoder = OrdinalEncoder(**ENCODER)
    encoder.fit([features(row)[:-1] for row in train])
    model = HistGradientBoostingRegressor(**BOOSTER)
    model.fit(encode(encoder, train), [float(row["low_price"]) for row in train])
    history = {tier: historical_lookup(train, fields, MIN_COUNT)[0] for tier, fields in LEVELS.items()}
    bundle = {"encoder": encoder, "model": model, "history": history}
    replay = paired_scores(validation, bundle)
    if replay["scored"] != development["common_expanded_rows"]:
        raise ValueError("Shared development coverage did not replay")
    for name, metrics in replay["metrics"].items():
        stored = development["comparison"][name]["scores_on_expanded_common"]
        if any(not isclose(value, stored[metric], rel_tol=1e-12, abs_tol=1e-12)
               for metric, value in metrics.items()):
            raise ValueError(f"Development metrics did not replay: {name}")
    output.mkdir(parents=True)
    model_file = output / "frozen_models.joblib"
    joblib.dump(bundle, model_file)
    write(output / "development_replay.json", {key: value for key, value in replay.items() if key != "slices"})
    write(output / "freeze.json", {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(), "approval": "Student authorized P03 final evaluation",
        "fit_year": 2024, "development_year": 2025, "target": "low_price per reported package",
        "predictors": [*FIELDS, "report_month"], "model": model.get_params(),
        "encoder": encoder.get_params() | {"dtype": str(encoder.dtype),
                                           "encoded_missing_value": repr(encoder.encoded_missing_value)},
        "tiers": LEVELS, "min_support": MIN_COUNT,
        "slice_fields": SLICE_FIELDS, "min_descriptive_slice": MIN_DESCRIPTIVE_SLICE,
        "archive_sha256": HOLDOUT_ARCHIVE, "member_sha256": HOLDOUT_MEMBER,
        "first_date": HOLDOUT_START, "last_date": HOLDOUT_END, "raw_holdout_rows": HOLDOUT_ROWS,
        "development_sources": sources, "model_sha256": sha256(model_file), "environment": environment(),
        "code_sha256": {name: sha256(ROOT / name) for name in CODE},
        "decision_sha256": sha256(PROJECT / "HOLDOUT_DECISION.md"),
        "development_evidence_sha256": sha256(PROJECT / "development_diagnostics.json"),
    })


def holdout_rows(folder, inventory):
    entries = [(file, member) for file in inventory["files"] for member in file["members"]
               if file["sha256"] == HOLDOUT_ARCHIVE and member["sha256"] == HOLDOUT_MEMBER]
    if len(entries) != 1:
        raise ValueError("Expected one inventory match for authorized holdout")
    file, member = entries[0]
    archive_path = folder / file["file"]
    if sha256(archive_path) != HOLDOUT_ARCHIVE:
        raise ValueError("Holdout archive fingerprint mismatch")
    expected_header = member["columns"]
    import hashlib
    with ZipFile(archive_path) as archive:
        with archive.open(member["name"]) as raw:
            payload = raw.read()
        if hashlib.sha256(payload).hexdigest() != HOLDOUT_MEMBER:
            raise ValueError("Holdout member fingerprint mismatch")
    from io import StringIO
    text = payload.decode("utf-8-sig")
    rows, seen, dates = [], set(), set()
    raw_count = 0
    for row in csv_rows(StringIO(text, newline="")):
        raw_count += 1
        day = parse_date(row["report_date"]).isoformat()
        if (list(row) != expected_header or not HOLDOUT_START <= day <= HOLDOUT_END
                or row["commodity"] != "Tomatoes"):
            raise ValueError("Unexpected holdout schema, date or commodity")
        dates.add(day)
        signature = tuple(row.values())
        if signature not in seen:
            seen.add(signature)
            rows.append(row)
    if raw_count != HOLDOUT_ROWS or min(dates) != HOLDOUT_START or max(dates) != HOLDOUT_END:
        raise ValueError("Holdout row count or date coverage changed")
    return raw_count, rows


def evaluate(folder, inventory, output):
    manifest = read(output / "freeze.json")
    model_file = output / "frozen_models.joblib"
    if (manifest["code_sha256"] != {name: sha256(ROOT / name) for name in CODE}
            or manifest["model_sha256"] != sha256(model_file) or manifest["environment"] != environment()
            or manifest["decision_sha256"] != sha256(PROJECT / "HOLDOUT_DECISION.md")
            or manifest["development_evidence_sha256"] != sha256(PROJECT / "development_diagnostics.json")):
        raise ValueError("Frozen protocol, environment, evaluator or model changed")
    bundle = joblib.load(model_file)
    write(output / "holdout_access.json", {"timestamp_utc": datetime.now(timezone.utc).isoformat(),
                                           "freeze_sha256": sha256(output / "freeze.json")})
    raw_count, rows = holdout_rows(folder, inventory)
    cohort = [row for row in rows if eligible(row)]
    result = paired_scores(cohort, bundle)
    result.update(raw_rows=raw_count, exact_duplicates_removed=raw_count - len(rows),
                  missing_target_or_key=len(rows) - len(cohort), freeze_sha256=sha256(output / "freeze.json"),
                  baseline_note="R2 reference uses the observed mean of each scored cohort")
    write(output / "holdout_results.json", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("freeze", "evaluate"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    (freeze if args.phase == "freeze" else evaluate)(args.folder, read(args.inventory), args.output)
