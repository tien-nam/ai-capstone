from pathlib import Path

import pandas as pd

dataset = Path(__file__).resolve().parent / "dataset"
workbook = dataset / "Online Retail.xlsx"
csv = dataset / "Online Retail.csv"
text_columns = {
    "InvoiceNo": "string",
    "StockCode": "string",
    "CustomerID": "string",
    "Description": "string",
    "Country": "string",
}

source = pd.read_excel(workbook, dtype=text_columns, engine="openpyxl")
source.to_csv(csv, index=False, encoding="utf-8", lineterminator="\n")
print(f"Wrote {len(source):,} rows and {len(source.columns)} columns to {csv.name}.")

