# P03 development diagnostics and candidate review

The target is the export's numeric low price in the terminal-market quote for the reported package. USDA describes terminal observations as wholesale sales reports differentiated by origin, variety, size, package and grade. The input has no separate currency column. For the tested U.S. markets, read errors in reported quote units per named package. Confirm currency and quote conventions before any operational interpretation or cross-unit conversion. This is a conditional quote estimate, not a realized procurement cost. [USDA AMS terminal market reports](https://www.ams.usda.gov/market-news/fruit-and-vegetable-terminal-markets-standard-reports)

Development uses 2024 history and 2025 validation from the two verified tomato CSVs. Exact duplicates were screened. The loader restricts years to 2024 and 2025 and rejects unexpected contents. The 2026 holdout was not opened for these diagnostics. Valid low price, market and package were required, leaving 36,223 train and 32,403 validation rows. Missingness and segment-level scores are in development_diagnostics.json. No later price, target-derived range, quote commentary or outcome feature enters the candidate models.

## Coverage and error

| Model | MAE on common legacy rows (22,237) | R-squared on common legacy rows | MAE on expanded rows (32,362) | Coverage |
|---|---:|---:|---:|---:|
| Original exact-stratum median | 9.309 | -1.852 | Unavailable | 68.63% |
| Hierarchical historical median | 8.193 | -0.935 | 7.953 | 99.87% |
| Random Forest | 8.701 | -1.595 | 8.724 | 99.87% |
| HistGradientBoosting | 8.361 | -1.401 | 8.315 | 99.87% |

The exact historical matching produced 1,314 strata including 95 singletons. Of its 10,166 abstentions, 8,227 could be scored with a market/package/origin/organic historical group, 1,159 needed the market/package/organic tier, 739 needed package/organic across markets, and 41 still lacked five historical observations. A package label stays fixed across all tiers. Cross-market fallback is flagged and remains experimental. A simple contemporaneous mean benchmark implicit in validation R-squared outperformed each candidate by squared error. Overall coverage and prediction error should be examined together.

On paired rows, hierarchical MAE improved in Columbia (9.95 to 9.47) and Detroit (10.91 to 8.11), and worsened in Boston (6.43 to 7.18). Florida-origin quotes remained difficult (15.06 to 12.56), while unknown-origin quotes worsened (6.00 to 8.10). The common 25-lb loose carton quotes improved from 13.44 to 11.22, while 10-lb flat quotes worsened from 4.59 to 5.10. These subgroup results describe this split. Market conditions, product mix and mismatched reporting attributes are plausible contributors, beyond the observed sparse strata and differing package errors.

## Candidate review

The hierarchy uses train-only medians and minimum support of five, retaining organic and package distinctions. The RF uses one-hot categorical values; the booster uses native categorical splits and an absolute-error objective. Both use market, requested package, origin and organic status supplied by a prediction scenario, plus the date's calendar month. These fields are only available at inference if the caller knows them before the quote. Training-only encoding pools rare categories. All candidates use the fixed expanded comparison mask. Preserve the 2026 holdout and record candidate choices before scoring it.

Keep the hierarchy as the next research baseline because it had lower paired MAE than either tree candidate and explicit abstention. All evaluated R-squared values are negative and several subgroup errors worsened. The student should confirm the forecast horizon and as-of constraints, currency and package interpretation, treatment of unknown categories, revision handling, and market-specific error and coverage tolerances. Operational use remains blocked.

## Reproduction

From the repository root, run the module in the verified local environment against the Downloads archive folder and the saved local inventory, using a fresh output path. Add --fit-candidates to replay both feature-based fits. The source inventory and originals remain local. See the verification log for the replay result.
