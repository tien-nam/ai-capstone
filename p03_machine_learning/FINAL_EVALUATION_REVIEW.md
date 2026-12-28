# P03 final 2026 research evaluation

## Frozen decision-record chronology

`HOLDOUT_DECISION.md` is preserved byte-identically because its SHA-256 is part of the evaluation freeze. Its opening and protocol text describe the pre-evaluation state; the final section records the subsequent authorization. The one-time execution and results below supersede the pre-run statement that no holdout had been scored. The decision file hash matches the frozen manifest.

## Results for student review

The approved HistGradientBoosting model (HGB) and hierarchical median comparator were fit on 2024 tomato terminal-market data only. The 2025 development scores were reproduced on the same 32,362 rows before opening the holdout. The 2026 evaluation ran once using the frozen models, encoder, eligibility rules and shared support gate.

| Model | Paired scored rows | MAE | RMSE | R2 | Coverage |
|---|---:|---:|---:|---:|---:|
| HistGradientBoosting | 37,679 | 11.123 | 15.929 | 0.095 | 98.50% |
| Hierarchical median | 37,679 | 11.973 | 17.081 | -0.041 | 98.50% |

Of 38,599 raw rows, three were exact duplicate parsed rows and 344 lacked a valid target or primary key. Both methods abstained on the same 573 of 38,252 eligible rows. The shared predictions used 30,486 exact market/package/origin/organic support rows, 5,659 market/package/organic fallback rows and 1,534 cross-market package/organic fallback rows. Residual metrics use the export's quoted price per named package. The cohort R2 reference uses that cohort's observed mean. Coverage measures eligible rows scored and excludes rows without comparable observed targets or mandatory keys.

HGB had lower aggregate MAE and RMSE on 2026 despite higher error on the 2025 common cohort. Both methods had higher MAE on 2026 than on 2025. These comparisons describe two different reporting cohorts and do not establish why their ordering changed. Neither model is deployment-ready.

## Subgroup failures and limitations

| Slice | Scored / eligible | HGB MAE | Median MAE | Observation |
|---|---:|---:|---:|---|
| Origin Canada | 8,689 / 8,909 | 9.554 | 9.486 | HGB MAE was worse and both subgroup R2 values were negative. |
| Origin Florida | 7,208 / 7,208 | 16.828 | 18.079 | Large errors persisted with full coverage; both R2 values were negative. |
| 10 lb cartons | 1,069 / 1,069 | 8.653 | 7.771 | The comparator did better on MAE. |
| 15 lb flats | 3,956 / 3,956 | 10.864 | 10.901 | Similar MAE and negative R2 for both. |
| Los Angeles | 2,172 / 2,482 | 11.430 | 12.690 | 310 eligible rows abstained; scored-row MAE omits those rows. |

All market, origin and package slices are saved in the machine-readable result. Slices below 30 scored rows are flagged sparse. Repeated or revised reports may describe related transactions; no statistical independence or causal effect is claimed. There is no currency or unit conversion, and no volume weighting. The comparison is conditional on historical support and uses already reported market metadata as available scenario inputs. True receipt-time availability and procurement quote comparability require independent operational verification.

## Student interpretation prompts

- Which development and holdout distributions would you compare to explain the ranking reversal? Which explanations would require new evidence?
- How would you explain the Canada and 10 lb carton results alongside the pooled result?
- What does the Los Angeles example tell you about the difference between coverage and accuracy?
- What price-unit, reporting-lag, and support requirements would you apply before operational use?

## Provenance and execution

- Evaluator: [final_holdout.py](final_holdout.py). Protocol: [HOLDOUT_DECISION.md](HOLDOUT_DECISION.md). The existing Python 3.12 P05 tooling environment supplied scikit-learn 1.10.0 without any package changes or P05 execution.
- The freeze manifest records all code hashes, model and encoder settings, package versions, input hashes and the decision hash. Freeze SHA-256: 3a98b66a1e47b1caa8bcf8c449fc43f8f1e873970415a0376d49209cb09a20a3. Frozen model bundle SHA-256: 7e7e49a16e98d83f6a94f3e41db40c1f81d4845c4f824275b570cbc839aca484. Aggregate result SHA-256: 3e62eab97eae71ac67d574dcde2ddf85ff8517df49c39a305c55b50d4fc36a98.
- Local outputs: [freeze](../local_evidence/p03_final_2026_verified/freeze.json), [development replay](../local_evidence/p03_final_2026_verified/development_replay.json), [access record](../local_evidence/p03_final_2026_verified/holdout_access.json), and [holdout results](../local_evidence/p03_final_2026_verified/holdout_results.json).
- The first freeze attempt used local_evidence/p03_final_2026 and stopped while serializing encoder metadata. That directory is an incomplete attempt and contains no holdout access marker or score. The metadata-only fix recorded the dtype and NaN defaults as strings. The retry used a fresh directory, matched the saved development metrics at 1e-12 tolerance, and then scored 2026 once.

Commands below document the completed run. The evaluation phase deliberately refuses a second holdout access in the same run directory.

```powershell
$env:OMP_NUM_THREADS='4'
.\p05_generative_ai\.venv\Scripts\python.exe -m p03_machine_learning.final_holdout freeze "$env:USERPROFILE/Downloads" local_evidence/usda_downloads.json local_evidence/p03_final_2026_verified
.\p05_generative_ai\.venv\Scripts\python.exe -m p03_machine_learning.final_holdout evaluate "$env:USERPROFILE/Downloads" local_evidence/usda_downloads.json local_evidence/p03_final_2026_verified
```

## Final presentation evidence

| Period and shared cohort | HGB MAE | HGB RMSE | HGB R2 | Median MAE | Median RMSE | Median R2 | Coverage |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025 development, 32,362 paired rows | 8.315 | 11.044 | -1.359 | 7.953 | 9.684 | -0.814 | 99.87% |
| 2026 holdout, 37,679 paired rows | 11.123 | 15.929 | 0.095 | 11.973 | 17.081 | -0.041 | 98.50% |

[Aggregate summary](results/holdout_summary.json) provides selected subgroup metrics and original evidence fingerprints. [Paired MAE figure](results/paired_mae.png) shows the change in ranking. [Subgroup figure](results/subgroup_error_coverage.png) separates paired error from coverage. The cohorts differ between years; compare models within each period. Neither chart is a test of significance. The complete local subgroup JSON and executed notebook are preserved.
