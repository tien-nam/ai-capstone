# Authorized USDA export instructions

Open My Market News using the student's authorized session. Choose **Search Market News Database**, then **Search by Market Types**. Set the required market type and aggregate, enter the dates and commodity, review refinements, and choose **GET DATA**. Request the CSV download or download the ZIP containing the original CSV. Keep the archive intact and record the query, extraction date, report IDs and SHA-256. If a control is unavailable in the current form, record the closest exposed field and the actual query before any analysis. Leave filters broad where noted to measure coverage without selecting on outcomes. [USDA query guide](https://mymarketnews.ams.usda.gov/sites/default/files/resources/2024-11/How-to-use-My-Market-News.pdf)

| Project | Exact initial selection | Output and required fields |
|---|---|---|
| P02 | Retail, Weekly, Tomatoes, 2024-01-01 to 2026-12-23. All regions and both organic statuses. Keep separate regional rows. | Detail CSV with weekly reporting period, commodity, variety, organic status, region, package or advertised unit, available weighted or range prices, and report/advertising counts. Keep the original field labels. |
| P04 | Movement, Weekly, Tomatoes, 2024-01-01 to 2026-12-23. All origins and available movement modes, preserving each stratum. | Detail CSV with week, commodity, origin or district, reported shipment measure and scale/unit, movement mode and any available destination. Preserve volume unit definitions and explicit zero values. |
| P06 | Shipping Point, Daily, Tomatoes, 2026-11-01 to 2026-12-23. Drill by Commodity - District if offered. All districts, varieties, grades, origins and organic statuses. | Detail CSV with report date and ID, district, commodity, origin, organic status, lot attributes, package/units and low/high price. Keep reported qualifiers and revision information. |

Use authorized exports only. Do not repeat the unsuccessful unauthenticated API calls. Document any rights to redistribute before including an export in a release. Until then keep the files in their ignored project data folders, run a schema and date audit, and link only aggregate evidence. The P03 terminal-market archives already recovered need no replacement.

After download, compare actual columns and aggregation grain to the registry. P02 requires valid matched retail comparisons, P04 requires consistent week/unit and movement strata, and P06 requires comparable dated ranges with documented provenance. A missing row is not proof of zero volume or no market activity.

The local validator can check an extracted source CSV after you map actual header names to the documented roles in capstone_tools/intake_contract.py. Complete the mapping only from the authorized export. From the repository root, run the following using the project's Python environment and a fresh local output path.

```powershell
python -m capstone_tools.intake_contract movement source.csv movement_column_map.json 2024-01-01 2026-12-23 local_evidence/movement_intake.json
```

The report records the input hash, date window, missing role values and invalid measures. For movement it distinguishes explicit zero quantities from gaps. For shipping it rejects inverted price ranges from complete-row counts. Contract tests use fixtures only.
