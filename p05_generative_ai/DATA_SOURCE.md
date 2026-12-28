# P05 data source

The original inputs are 18 local USDA Economic Research Service Vegetables and Pulses Outlook PDFs acquired via the P05 starter archive. They represent 17 unique reports, VGS-364 through VGS-380, with report dates from 2020 through 2026. The exact original acquisition date is unrecorded. The official USDA page for the latest report confirms the series and report identifier. [USDA ERS, Vegetables and Pulses Outlook, December 2026](https://ers.usda.gov/publications/116038)

Local PDFs are in data/raw. Their SHA-256 values and dates are recorded in results/frozen_corpus_verification/result.json and the local corpus manifest. Two copies of VGS-365 have identical bytes. The originals remain in place. Authorization for redistribution of the assembled collection and all embedded third-party material remains unverified.

Recreate the corpus by following README_CORPUS_PREPARATION.md to tokenize v1 with the model revision in experiment.json. Then run scripts/filter_corpus.py and scripts/repair_page_joins.py. v2 excludes specific table and source-note blocks. v3 joins two reviewed cross-page continuations with both source spans preserved. Data, intermediate JSONL records and checkpoints remain in ignored directories.

The split is by report year. Reports through 2024 are training data, 2025 reports are validation data, and 2026 reports are held out. Retained text can contain incomplete passages and layout artifacts. Exact and lexical near-duplicate screening does not establish independence from other datasets or model pretraining. The series reflects USDA's reporting scope and publication schedule.
