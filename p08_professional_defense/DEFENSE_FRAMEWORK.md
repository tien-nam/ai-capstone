# P08 defense framework

Use the evidence registry in the master verification log to prepare a student-led explanation. The archived format allows up to 15 minutes. Confirm the current classroom requirement before scheduling.

| Time | Student discussion |
|---|---|
| 0:00-2:00 | Explain the procurement problem, intended reader and scope. |
| 2:00-5:00 | Walk through the system diagram and the evidenced prior project contributions. |
| 5:00-8:00 | Explain chronological validation, comparable reporting units and architecture choices. |
| 8:00-11:00 | Present measured outcomes, coverage, failure cases and data gaps. |
| 11:00-13:00 | Explain evidence checks, model output limits and human approval. |
| 13:00-14:30 | Summarize what the student would change and why. |

For each claimed result, state the artifact, split, metric, limitations and student contribution. Discuss how the model behaves when observations are missing, when source reports are stale, or when a fluent answer makes unsupported claims. Explain why wholesale quotes, advertised retail prices and shipment volumes should retain their separate semantics. The student supplies personal contributions, reflections, and live answers. A timed rehearsal with actual P07 evidence remains pending.

## Post-experiment evidence cards

| Evidence | What the student can substantiate | What remains open |
|---|---|---|
| [P03 development diagnostics](../p03_machine_learning/DIAGNOSTICS.md) | Legacy median scored 68.63% of rows, with MAE 9.309 and R-squared -1.852. The hierarchical median covered 99.87% and improved paired MAE to 8.193 from 9.309. Negative R-squared and subgroup regressions remain. Both tree candidates lost to the hierarchy on the expanded common cohort. | Explain why the 2026 ranking differs. Operational suitability remains unverified. |
| [P05 checkpoint replay](../p05_generative_ai/results/approved_bf16_v3/reverification.json) | Epoch 3 reproduced validation perplexity 7.306106. Held-out perplexity from the frozen run fell 44.40% relative to the pretrained baseline. The protocol verified the selected checkpoint and old logs. | Student-authored qualitative assessment and factual-consistency evidence. |
| [P07 integration design](../p07_integrated_ai/SYSTEM_DESIGN.md) | Diagnostic artifacts are usable as evidence. Missing and failed components are explicit. The workflow escalates incompatible price ranges and preserves source identifiers. | Real end-to-end market traces and at least one additional evidenced component. |

### Student defense questions

1. Why might causal adaptation improve held-out perplexity, and what evidence distinguishes the observed gain from a proposed causal explanation?
2. How could a lower-perplexity continuation still give an incorrect price or source?
3. Why did exact historical matching abstain, and why did broader coverage still leave P03 with negative R-squared?
4. How do chronological splits and train-only preprocessing prevent leakage? Which leakage risks remain?
5. What happens if an export, package identifier or market-data component is missing?
6. Why must a source-backed human review override fluent generated recommendations?

## P03 final 2026 evidence card

[Final evaluation and figures](../p03_machine_learning/FINAL_EVALUATION_REVIEW.md) record 37,679 paired scored rows and 98.50% shared coverage. HGB MAE/RMSE/R2 were 11.123/15.929/0.095, versus 11.973/17.081/-0.041 for the hierarchical median. HGB had worse Canada-origin and 10 lb carton MAE. Florida-origin R2 was negative for both, and Los Angeles had 310 eligible abstentions. Explain the ranking reversal without asserting a cause, and explain why these numbers do not establish deployment readiness. The verified P07 link is diagnostic evidence and does not add a real procurement component.
