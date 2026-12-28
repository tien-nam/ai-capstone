# P03 reproducibility

## View the frozen results

Open modeling.ipynb from the repository root or the P03 directory. The source notebook reads [recorded aggregates](results/holdout_summary.json) and two saved figures. It has no model-fit or archive-read cell. Source notebook output is cleared. A separately executed local copy is stored under local_evidence/p03_final_2026_verified.

The approved run used CPython 3.12.16 and scikit-learn 1.10.0 in the existing tooling environment. [Project dependency pins](requirements.txt) cover the direct evaluation, notebook and visualization tooling. The complete running environment and source fingerprints are in the protected local freeze manifest. Use a separate environment for any dependency installation. Keep existing research environments unchanged.

## Rebuild presentation artifacts only

From the repository root, using the verified Python environment and a fresh destination:

```powershell
python -m p03_machine_learning.summarize_final local_evidence/p03_final_2026_verified local_evidence/p03_presentation_replay
```

This verifies the recorded freeze/score linkage and reconciles eligible, scored, abstained and subgroup counts. It reads four aggregate JSON files and the original development diagnostics digest. It does not load the model bundle or raw observations.

## Preserve the completed one-shot evaluation

The [execution record](FINAL_EVALUATION_REVIEW.md) lists the approved commands and fingerprints for the original 2024 freeze and the single 2026 score. They are historical provenance, not a request to rerun. Keep the exact local freeze, access marker, 2025 replay, aggregate holdout results and trusted model bundle. The local environment manifest is recorded inside freeze.json. Only load the joblib bundle if authorized and after its known hash matches.

The notebook and summary report the evaluation on observations with a known historical support tier. Coverage uses 38,252 eligible rows as its denominator. Both models abstained on the same 573 rows. Three duplicate and 344 invalid rows were excluded before coverage was calculated. Report date and scope differences limit interpretation of the change from 2025 to 2026.
