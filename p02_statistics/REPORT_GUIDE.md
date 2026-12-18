# P02 report preparation

Use the official course template if available. Write the report in English and export as module_summary.pdf.

## Overview (2–4 sentences)
State the research question, motivation and dataset URL: https://archive.ics.uci.edu/dataset/186/wine+quality

## Dataset Description (3–6 sentences)
Describe the Portuguese red wine dataset, 1,599 observations, 12 original columns, physicochemical measurements and sensory quality score. Explain grouping thresholds and repeated rows.

## Methods
Explain descriptive measures, histogram, boxplot and violin plot. State hypotheses, alpha, test selection, assumptions, ties and sensitivity analysis. Distinguish omnibus and pairwise inference.

## Results
Use actual executed notebook outputs. Compare the three figures and explain the test statistic, p-value and effect estimate. See validation_results.md for exploratory evidence; reconcile against your own run.

## Interpretation for a Non-Technical Audience
Explain the association in plain language, without implying causation.

## Limitations and Potential Bias
Discuss sample representativeness, sensory rating subjectivity, unequal groups, potential confounding and unknown independence.

## References
Use APA 7. Required reading: https://doi.org/10.1371/journal.pone.0295726 (retrieve and verify authors, year and title). Additional peer-reviewed dataset paper: Cortez et al. (2009), https://doi.org/10.1016/j.dss.2009.05.016. Cite sources in the text and verify bibliographic metadata before submission.

## Reproducibility gate
Create a clean virtual environment, install pandas numpy matplotlib seaborn scipy jupyter, execute all notebook cells, inspect figures and save outputs. Run `python -m pip freeze > requirements.txt` in that same environment. Restart and rerun to confirm. Review all 18 rubric criteria against actual evidence. Do not submit until the student has completed and reviewed the interpretation and all deliverables exist.
