# P03 model decision record

**State: proposed for student approval.** Use HistGradientBoosting (HGB) as the eligible trained candidate and hierarchical median as the historical comparator. This is a research evaluation. The development evidence does not support operational procurement use.

## Paired 2025 development evidence

Both models were fit on 2024 only. Coverage is the fraction of 32,403 eligible 2025 rows scored by each model. The shared historical support gate gave both models the same 32,362 predictions and 41 abstentions (99.87% coverage).

| Cohort | Model | n | MAE | RMSE | R2 |
|---|---|---:|---:|---:|---:|
| Expanded common | Hierarchical median | 32,362 | 7.953 | 9.684 | -0.814 |
| Expanded common | HGB | 32,362 | 8.315 | 11.044 | -1.359 |
| Legacy-covered common | Hierarchical median | 22,237 | 8.193 | 9.925 | -0.935 |
| Legacy-covered common | HGB | 22,237 | 8.361 | 11.055 | -1.401 |

The hierarchy outperformed HGB on both cohorts with equal coverage. HGB was the better of the two tested learned candidates by expanded-cohort MAE. The archived P03 R03 requires a task-appropriate scikit-learn or PyTorch implementation. HGB is the fitted scikit-learn candidate. Retain the hierarchy as a comparator. Current classroom requirements still need confirmation.

Saved subgroup diagnostics compare the hierarchy with the original exact-stratum median on paired rows. Boston MAE worsened from 6.43 to 7.18, unknown origin from 6.00 to 8.10, and 10-lb flats from 4.59 to 5.10. Florida-origin MAE remained 12.56 after improvement from 15.06. These are documented hierarchy failures; the saved artifact has no HGB-by-subgroup results. Negative R2 for both models means squared error exceeded the cohort-mean benchmark. [Machine-readable development evidence](development_diagnostics.json)

## Protocol to freeze after approval

1. **Membership.** Use the existing 2024 tomato training input and 2025 development evidence without refitting on 2025. Score the single inventoried 2026 tomato member only, report dates 2026-01-02 through 2026-12-23. The inventory records 38,599 raw rows. Pin that archive and member digests before execution. The local inventory lists ZIP SHA-256 c02052cc8d18356b356459e4b5e1ebe6eea314affe1b3622fa9eae8766abd7ff and CSV SHA-256 5407b64e3e2f0d9f4b0794077337733e47575cd19a07b4c902ac912f66b36288. This record used only inventory metadata.
2. **Target and eligibility.** Use numeric, finite, nonnegative low_price in the export's recorded package and currency convention. Use only Tomatoes and valid location/package values. Keep literal reporting units and do not normalize across package descriptions. Drop exact duplicate parsed CSV rows, comparing the full field tuple and retaining the first occurrence. Keep distinct reported observations, including differing revisions when the source sequence is unknown, and report the resulting repeated-observation limitation. Stop before scoring on unexpected schema, dates, or unresolved currency/package semantics that prevent interpretation. Confirm the treatment of revisions before approval.
3. **Predictors.** Use stripped location, package, origin and organic, plus calendar month from report_date. The scenario must specify these before the quote, with the original missing origin or organic category retained for retrospective scoring. Exclude same-day price ranges and their derivatives. Fit OrdinalEncoder on 2024 categories only, with handle_unknown=use_encoded_value, unknown_value=-1, min_frequency=5, max_categories=254. Use scikit-learn 1.10.0 and record the exact environment hash. HGB uses absolute_error, max_iter=120, max_leaf_nodes=15, min_samples_leaf=30, early_stopping=False, random_state=42, and categorical flags True for the first four columns and False for month. Other settings stay at the reviewed implementation defaults.
4. **Support gate.** Require five 2024 observations in the first available tier, using market/package/origin/organic, then market/package/organic, then package/organic. All tiers preserve package and organic. Use the qualifying historical median as the comparator and give the HGB candidate precisely the same rows. Report tier counts, with cross-market fallback flagged. An unsupported row abstains for both. Nonfinite predictions or inconsistent row pairing stop evaluation.
5. **Score once.** Report paired MAE, RMSE and R2 on the shared cohort, with no R2 for a constant target. Report raw, excluded, eligible, scored and abstained counts, and coverage as scored divided by eligible. Stratify both models by market, origin and package. Record subgroup sample size and coverage, and avoid comparative claims for sparse strata. Report all failures and do not use 2026 to select a model, recut strata, refit encoders, or change settings.
6. **Execution gate.** Student confirms target, units, scenario-time feature access, revision policy and model choice in writing. Pin the final evaluator source and environment, run targeted checks against development data, and save a timestamped decision and authorized input manifest before loading 2026 rows. The existing diagnostic CLI accepts development years only; a reviewed final evaluator entry point is required after approval. Save machine-readable counts, metrics, subgroup results and resulting limitations under a fresh path.

No holdout data was loaded or scored. The decision and execution gates remain open.


## Authorization recorded

The student approved HGB and the hierarchical median for final research evaluation, acknowledging the median's stronger development metrics. The documented protocol above governs the holdout run. No deployment approval was given.
