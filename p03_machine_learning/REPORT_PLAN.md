# P03 APA report scaffold

Use APA 7 and confirm the classroom's current report requirements. This is an outline for student-authored interpretation. The final module_summary.pdf and the notebook's closing summary remain student review deliverables.

1. **Overview.** State the supervised regression question, why wholesale low quotes are different from purchase prices, and why out-of-period evaluation matters.
2. **Dataset description.** Cite USDA AMS and describe the reported market, origin, organic status, package, date range, and quoted target. Use the hash-linked dataset record to identify the exact three exports, eligibility changes and remaining revision uncertainty.
3. **Modeling approach.** Explain the hierarchical median, histogram gradient boosting and why both used the same support gate. Explain fit on 2024 only, model comparison in 2025 and frozen evaluation in 2026. Use Friedman for the boosting principle. Differentiate general gradient boosting from this specific scikit-learn implementation.
4. **Results.** Include the table and the two labeled figures in the [evaluation review](FINAL_EVALUATION_REVIEW.md). Interpret MAE and RMSE together. Use the forecast accuracy reference to motivate cautious comparison across different groups and reporting units. The subgroup graphic is descriptive and does not provide confidence intervals.
5. **Interpretation for a non-technical audience.** Explain that shared coverage indicates where both methods issued predictions. Explain why HGB's lower average error on this cohort does not establish future reliability or consistent improvement across markets.
6. **Limitations and potential bias.** Discuss the 573 common abstentions, Los Angeles coverage, worse HGB MAE in Canada and 10 lb cartons, both negative Florida subgroup R2 values, repeated quotes, possible selection bias, and year-to-year distribution differences. Treat the paired observed ranking as descriptive. Do not infer statistical significance or an identified cause.
7. **References.** Use author-date citations where each source informs a claim, and include access/redistribution limitations in the data section. Disclose assistance with code, evidence packaging and editing. Describe only the student's actual decisions and reasoning.

## Student interpretation questions

- How would you explain why the hierarchical median did better in development while HGB did better on the final common cohort? Which hypotheses can the current evidence support?
- Why does 98.50% coverage not imply high accuracy? How does Los Angeles qualify the aggregate story?
- How would you explain the Canada and 10 lb carton results to someone who only saw the pooled MAE?
- What does the Florida subgroup's negative R2 mean, and why can it coexist with positive pooled HGB R2?
- How do repeated reporting, package conventions, timing of features and historical support affect claims about deployment?

## Verified reference candidates

- Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. *The Annals of Statistics, 29*(5), 1189-1232. https://doi.org/10.1214/aos/1013203451
- Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy. *International Journal of Forecasting, 22*(4), 679-688. https://doi.org/10.1016/j.ijforecast.2006.03.001
- U.S. Department of Agriculture, Agricultural Marketing Service. (n.d.). *Specialty Crops Terminal Markets Standard Reports*. https://www.ams.usda.gov/market-news/fruit-and-vegetable-terminal-markets-standard-reports
