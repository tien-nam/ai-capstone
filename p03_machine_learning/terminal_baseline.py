"""Run the P03 exploratory baseline on recovered development years only."""
import argparse
from datetime import date
from io import TextIOWrapper
import json
from pathlib import Path
from zipfile import ZipFile

from capstone_tools.baselines import terminal_baseline
from capstone_tools.usda_exports import csv_rows, parse_date, sha256


def load_development_rows(folder, inventory):
    seen_members, seen_rows = set(), set()
    rows, sources = [], []
    for file in inventory["files"]:
        for member in file["members"]:
            if (member.get("commodities") != ["Tomatoes"] or not member["first_date"]
                    or not "2024-01-01" <= member["first_date"] <= member["last_date"] <= "2025-12-31"
                    or member["sha256"] in seen_members):
                continue
            path = folder / file["file"]
            if sha256(path) != file["sha256"]:
                raise ValueError(f"Source changed: {path.name}")
            def consume(handle):
                for row in csv_rows(handle):
                    year = parse_date(row["report_date"]).year
                    if year not in (2024, 2025) or row["commodity"] != "Tomatoes":
                        raise ValueError("Unexpected source rows")
                    key = tuple(row.values())
                    if key not in seen_rows:
                        seen_rows.add(key)
                        rows.append(row)

            if path.suffix.lower() == ".zip":
                with ZipFile(path) as archive, archive.open(member["name"]) as raw:
                    with TextIOWrapper(raw, encoding="utf-8-sig") as handle:
                        consume(handle)
            else:
                with path.open(encoding="utf-8-sig", newline="") as handle:
                    consume(handle)
            seen_members.add(member["sha256"])
            sources.append({"archive_sha256": file["sha256"], "csv_sha256": member["sha256"],
                            "date_start": member["first_date"], "date_end": member["last_date"],
                            "reported_rows": member["rows"]})
    if len(sources) != 2 or {source["date_start"][:4] for source in sources} != {"2024", "2025"}:
        raise ValueError("Expected one unique 2024 and one unique 2025 tomato export")
    return rows, sources


def run(folder, inventory):
    rows, sources = load_development_rows(folder, inventory)
    return {"scope": "exploratory tomato development baseline", "sources": sources,
            "rows_after_exact_deduplication": len(rows),
            **terminal_baseline(rows, date(2025, 1, 1), date(2025, 12, 31))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = run(args.folder, json.loads(args.inventory.read_text(encoding="utf-8")))
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
        handle.write("\n")

