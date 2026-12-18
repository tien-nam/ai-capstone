# P01 verification record

Review date: December 17, 2026 (Pacific). Project: Online Retail, `tien-nam/ai-capstone`, `development`, `p01_foundations/`. The review used all ten P01 specification documents on `tien-nam/msc-artificial-intelligence` and the 18 criteria for classroom version 1.6.3. “Verified” indicates evidence observed in this audit. [P01 specifications](https://github.com/tien-nam/msc-artificial-intelligence/tree/main/capstone/p01_foundations/specifications)

## Rubric

| ID | Criterion | Status | Evidence |
|---|---|---|---|
| P01-R01 | Notebook execution | Verified | Fresh Jupyter kernel, 19 total cells and 11 code cells executed in sequence, with execution counts 1–11 and zero error outputs. |
| P01-R02 | Data ingestion | Verified | Ingestion uses pandas `read_csv` and displays the first five records. The converted UCI source has 541,909 rows and eight columns. |
| P01-R03 | Data cleaning functions | Verified | Cleaning defines and calls `normalize_schema` and `prepare_transactions`. Each has an explanatory docstring. |
| P01-R04 | Exploratory analysis function | Verified | `summarize_transactions` is defined and called. It returns summary statistics, monthly groups, and ranked non-UK markets. |
| P01-R05 | Visualizations | Verified | Figures 1–4 rendered with titles and labels on both axes. The plots use Matplotlib and Seaborn. |
| P01-R06 | Reproducibility | Verified | `requirements.txt` was generated with `pip freeze` from a fresh Windows Python 3.13.5 environment containing the notebook stack, the workbook reader, and SciPy for Spearman correlation. `pip check` reported zero broken requirements. |
| P01-R07 | Cleaning justification | Verified | PDF Key Decisions and Assumptions explains type and text normalization, missing values, reversals, duplicate flags, and the positive-sales filter. The workflow preserves the full master table. |
| P01-R08 | Visualization interpretation | Verified | PDF Results and Interpretation discusses Figures 1–4 by number. Values match the executed plots and their related summaries. |
| P01-R09 | Summary and interpretation | Verified | PDF Summary and Interpretation includes the existing findings, assumptions, and limits about data coverage and inference. |
| P01-R10 | Bias awareness | Verified | PDF Responsible Practice describes the effects of deleting unmatched customer lines, reversals, and duplicates. It explains the retained master table and explicit filter. |
| P01-R11 | Notebook organization | Verified | The opening Markdown names the student and dataset and contains three description sentences. The notebook runs in order and closes with findings and unresolved data limitations. |
| P01-R12 | Code readability and docstrings | Verified | All three notebook functions have explanatory docstrings and descriptive names. The EDA function uses its explicit input. |
| P01-R13 | README quality | Verified | The README describes the project in two sentences, names and links the UCI dataset, gives the exact install and run commands, and links the actual repository and development branch. |
| P01-R14 | Git and GitHub usage | Unmet | The project is in `tien-nam/ai-capstone`. The rubric requires the exact name `ai-programming-foundations-project`. Existing commits include `776a2b3` for the original workflow and `dc7f107` for the capstone directory structure. The remediation commits build on that history on `development`. GitHub lists the repository as public. Reviewer-specific access was not tested. |
| P01-R15 | Workflow completeness | Verified | The package includes the original workbook, CSV preparation, a frozen environment, an executed notebook, and a report. The audited and positive-sales tables are reusable. |
| P01-R16 | Written report structure | Verified | PDF includes all requested sections. Overview has three sentences and links the dataset. Dataset Description has five sentences. The Reproducibility section covers installation and Git. |
| P01-R17 | Citations and references | Verified | Three in-text author–year citations match three APA 7 reference entries and publisher DOIs. Danchev supports keeping code, data, and the environment together. Waskom is the additional peer-reviewed source. |
| P01-R18 | Future integration reflections | Verified | Six sentences adapted from the original README cover train/validation/test boundaries for Online Retail lines, transformations for neural networks, and logged agent steps with human review. |

## Numerical reconciliation

All 16 notebook-to-PDF comparisons matched at the precision used in the report.

| Measure | Verified result |
|---|---|
| Dataset size | 541,909 rows and 8 columns |
| Positive-sales date range | December 1, 2010 to December 9, 2011 |
| Cancellation lines | 9,288 |
| Nonpositive quantity lines | 10,624 |
| Nonpositive unit price lines | 2,517 |
| Missing customer identifiers | 135,080 |
| Members of exact-duplicate groups after normalization | 10,147 |
| Positive-sales lines | 530,104 |
| Median and 95th percentile line values | GBP 9.90 and GBP 59.70 |
| Highest positive-sales month | November 2011, about GBP 1,509,496 |
| Leading non-UK market | Netherlands, about GBP 285,446 |
| UK share of positive-sales lines | 91.5% |
| Quantity–price Spearman correlation | −0.403 |

## Test results and scope

- One worksheet description contains the numeric value `20713`. The original cleaning step already treated descriptions as text. The first CSV comparison surfaced the type difference, and the revised ingestion explicitly treats description, country, and identifiers as text. The full 541,909 × 8 round trip matched after text typing, including row order, missingness, and numeric values. An exact DataFrame comparison also matched both the audited master and positive-sales tables from the original and revised notebooks.
- The first Jupyter launch hit a sandbox permission error when IPython tried to create a home-directory profile. Redirecting Jupyter, IPython, and Matplotlib state into the workspace allowed the clean execution. The report was rendered and visually inspected across all four pages.
- The generated CSV is ignored by Git. The redundant metrics JSON, empty placeholder, and obsolete integration notes were removed. The workbook remains in Git, and the notebook keeps its executed tables and figures.
- Source metadata and APA reference styling were checked against the repository entries, publishers, and APA guidance. [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) · [Danchev](https://jose.theoj.org/papers/10.21105/jose.00156) · [Waskom](https://joss.theoj.org/papers/10.21105/joss.03021) · [APA 7 reference guide](https://apastyle.apa.org/instructional-aids/reference-guide.pdf)
- Codex assistance is disclosed in the PDF. The report revisions preserve the previous analysis and reuse the existing notebook conclusion and README reflections. The authenticated classroom template and any additional course-specific AI disclosure instructions could not be independently verified. The student should review the changes and verify the applicable classroom instructions before using the package for assessment. [Udacity Honor Code](https://www.udacity.com/en-US/legal/honor-code)
- Udacity submission was outside the scope of this audit. The unmet repository-name requirement prevents a verified merge into `main`.
