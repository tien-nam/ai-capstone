"""Development-only baselines for versioned USDA exports."""
from collections import defaultdict
from datetime import timedelta
from math import fsum, isfinite, sqrt
from statistics import median

from capstone_tools.usda_exports import parse_date


def numeric(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if isfinite(number) and number >= 0 else None


def matched_retail(rows, dimensions, price, organic):
    """Calculate one organic-minus-conventional median difference per comparable cell."""
    cells = defaultdict(lambda: defaultdict(list))
    for row in rows:
        amount = numeric(row[price])
        label = row[organic].strip().upper()
        key = tuple(row[field].strip() for field in dimensions)
        if amount is not None and label in {"Y", "N"} and all(
            value.casefold() not in {"", "n/a", "na", "null"} for value in key
        ):
            cells[key][label].append(amount)
    return {key: median(groups["Y"]) - median(groups["N"])
            for key, groups in cells.items() if set(groups) == {"Y", "N"}}


def weekly_naive(series):
    """Predict from the preceding calendar week, skipping gaps and unknown values."""
    for week in sorted(series):
        prior = week - timedelta(days=7)
        actual, estimate = numeric(series[week]), numeric(series.get(prior))
        if actual is not None and estimate is not None:
            yield week, actual, estimate


def regression_scores(pairs):
    pairs = list(pairs)
    if not pairs:
        raise ValueError("No comparable predictions")
    errors = [actual - prediction for actual, prediction in pairs]
    mean = fsum(actual for actual, _ in pairs) / len(pairs)
    residual = fsum(error ** 2 for error in errors)
    total = fsum((actual - mean) ** 2 for actual, _ in pairs)
    return {"n": len(errors), "mae": fsum(map(abs, errors)) / len(errors),
            "rmse": sqrt(residual / len(errors)), "r_squared": 1 - residual / total if total else None}


def terminal_baseline(rows, validation_start, validation_end):
    """Train-only median by commodity, market and package with explicit abstention."""
    prior, validation = defaultdict(list), []
    for row in rows:
        date = parse_date(row["report_date"])
        price = numeric(row["low_price"])
        primary = tuple(row[field].strip() for field in ("commodity", "location", "package"))
        key = primary + tuple(row.get(field, "").strip() for field in (
            "variety", "grade", "origin", "item_size", "organic", "environment", "properties"))
        if price is None or not all(value.casefold() not in {"", "n/a", "na", "null"} for value in primary):
            continue
        if date < validation_start:
            prior[key].append(price)
        elif date <= validation_end:
            validation.append((key, price))
    medians = {key: median(prices) for key, prices in prior.items()}
    pairs = [(actual, medians[key]) for key, actual in validation if key in medians]
    return {"candidate_validation_rows": len(validation), "abstentions": len(validation) - len(pairs),
            "metrics": regression_scores(pairs) if pairs else None}


