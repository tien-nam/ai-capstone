"""Read-only inspection of USDA CSVs and ZIP exports. Never extract archive paths."""
import argparse
import csv
from datetime import datetime
import hashlib
import io
import json
from pathlib import Path
from zipfile import BadZipFile, ZipFile


def sha256(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def parse_date(value):
    for fmt in ("%Y-%m-%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognized date: {value!r}")


def csv_rows(handle):
    reader = csv.DictReader(handle, strict=True)
    fields = reader.fieldnames
    if not fields or len(set(fields)) != len(fields) or any(not field for field in fields):
        raise ValueError("Missing, empty or duplicate CSV column names")
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"Ragged CSV at line {reader.line_num}")
        yield row


def profile(handle):
    reader = csv_rows(handle)
    first = next(reader, None)
    if first is None:
        return {"rows": 0}
    from itertools import chain
    fields = list(first)
    date_field = next((name for name in ("report_date", "week_ending_date", "date") if name in fields), None)
    first_date = last_date = None
    dates_invalid = 0
    missing = dict.fromkeys(fields, 0)
    rows = 0
    commodity = set()
    for row in chain((first,), reader):
        rows += 1
        for field, value in row.items():
            if value.strip().casefold() in {"", "n/a", "na", "null"}:
                missing[field] += 1
        if date_field:
            try:
                date = parse_date(row[date_field].strip())
                first_date = min(first_date, date) if first_date else date
                last_date = max(last_date, date) if last_date else date
            except ValueError:
                dates_invalid += 1
        if "commodity" in row:
            commodity.add(row["commodity"])
    return {"rows": rows, "columns": fields, "missing": missing, "date_field": date_field,
            "first_date": str(first_date) if first_date else None,
            "last_date": str(last_date) if last_date else None, "invalid_dates": dates_invalid,
            "commodities": sorted(commodity)}


def inspect(path):
    output = {"file": path.name, "sha256": sha256(path), "bytes": path.stat().st_size}
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as archive:
            bad = archive.testzip()
            if bad:
                raise ValueError(f"CRC failed: {bad}")
            output["members"] = []
            for item in archive.infolist():
                if not item.is_dir() and item.filename.lower().endswith(".csv"):
                    with archive.open(item) as handle:
                        member_hash = hashlib.file_digest(handle, "sha256").hexdigest()
                    with archive.open(item) as handle:
                        output["members"].append({"name": item.filename, "sha256": member_hash}
                                                 | profile(io.TextIOWrapper(handle, encoding="utf-8-sig")))
    else:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            output["members"] = [{"name": path.name, "sha256": output["sha256"]} | profile(handle)]
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    paths = sorted(path for path in args.folder.iterdir()
                   if path.is_file() and path.name.lower().startswith("ams_")
                   and path.suffix.lower() in {".zip", ".csv"})
    results, failures = [], []
    for path in paths:
        try:
            results.append(inspect(path))
        except (OSError, ValueError, csv.Error, UnicodeError, RuntimeError, BadZipFile) as error:
            failures.append({"file": path.name, "error": str(error)})
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump({"files": results, "failures": failures}, handle, indent=2)
        handle.write("\n")


if __name__ == "__main__":
    main()

