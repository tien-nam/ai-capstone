# Dataset source and license

- **Title:** Online Retail
- **Creator:** Daqing Chen
- **Repository:** UCI Machine Learning Repository
- **DOI:** https://doi.org/10.24432/C5BW33
- **Landing page:** https://archive.ics.uci.edu/dataset/352/online+retail
- **Source file:** `Online Retail.xlsx`
- **Downloaded:** 2026-09-19
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Unit of observation:** one product line within an invoice
- **Observed shape after loading:** 541,909 rows and 8 source columns

The source workbook is retained unchanged for reproducibility. Derived flags and analysis views are created in the notebook rather than written over the source file.

Run `python prepare_dataset.py` from this folder to derive the UTF-8 CSV from the original workbook. The conversion retains the source columns and row order. The generated CSV is ignored by Git and is the notebook input.
