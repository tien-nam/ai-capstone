"""Validate explicitly mapped USDA CSV intake roles without guessing column names."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import timedelta
import json
from pathlib import Path

from capstone_tools.baselines import numeric
from capstone_tools.usda_exports import parse_date, sha256

SCHEMAS = {
    "retail": ("date", "commodity", "region", "variety", "unit", "organic", "price"),
    "movement": ("date", "commodity", "origin", "mode", "unit", "volume"),
    "shipping": ("date", "commodity", "district", "package", "report_id", "low_price", "high_price"),
}
NUMERIC = {"retail": ("price",), "movement": ("volume",), "shipping": ("low_price", "high_price")}
MISSING = {"", "na", "n/a", "null"}


def inspect_intake(handle, kind, columns, start, end):
    if start > end or set(columns) != set(SCHEMAS[kind]) or len(set(columns.values())) != len(columns):
        raise ValueError("Provide unique column mappings for all required roles and a valid date range")
    reader = csv.DictReader(handle, strict=True)
    fields = reader.fieldnames or []
    if len(fields) != len(set(fields)):
        raise ValueError("Duplicate input header")
    if not set(columns.values()).issubset(fields):
        raise ValueError("The export lacks one or more mapped columns")
    counts = Counter()
    incomplete = Counter()
    dates = []
    periods = defaultdict(set)
    for row in reader:
        counts["rows"] += 1
        if None in row or None in row.values():
            raise ValueError(f"Malformed CSV line {reader.line_num}")
        mapped = {role: row[field].strip() for role, field in columns.items()}
        missing = {role for role, value in mapped.items() if value.casefold() in MISSING}
        incomplete.update(missing)
        try:
            day = parse_date(mapped["date"])
        except ValueError:
            counts["invalid_dates"] += 1
            continue
        dates.append(day)
        if not start <= day <= end:
            counts["out_of_range"] += 1
            continue
        values = {role: numeric(mapped[role]) for role in NUMERIC[kind]}
        if any(value is None for value in values.values()):
            counts["missing_or_invalid_measure"] += 1
        if missing or any(value is None for value in values.values()):
            continue
        if kind == "shipping" and values["low_price"] > values["high_price"]:
            counts["inverted_ranges"] += 1
            continue
        if kind == "movement":
            group = tuple(mapped[role] for role in ("commodity", "origin", "mode", "unit"))
            periods[group].add(day)
            counts["explicit_zero_volume"] += int(values["volume"] == 0)
        counts["complete_rows"] += 1
    gaps = sum(1 for days in periods.values() for day in days
               if day - timedelta(days=7) not in days and day != min(days))
    return {"kind": kind, "counts": dict(counts), "missing_by_role": dict(incomplete),
            "first_date": min(dates).isoformat() if dates else None,
            "last_date": max(dates).isoformat() if dates else None,
            "movement_series": len(periods), "periods_without_prior_week": gaps}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=SCHEMAS)
    parser.add_argument("csv", type=Path)
    parser.add_argument("column_map", type=Path)
    parser.add_argument("start", type=parse_date)
    parser.add_argument("end", type=parse_date)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    columns = json.loads(args.column_map.read_text(encoding="utf-8-sig"))
    with args.csv.open(encoding="utf-8-sig", newline="") as handle:
        report = inspect_intake(handle, args.kind, columns, args.start, args.end)
    report["source_sha256"] = sha256(args.csv)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")


if __name__ == "__main__":
    main()
