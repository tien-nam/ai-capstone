# P05 report structure and qualitative protocol

## Report structure

1. **Overview and research question.** Ask whether causal adaptation to historical USDA produce-market prose reduces next-token error on later reports. State the limits of the task and the one-seed design.
2. **Dataset and prompt provenance.** Describe the frozen v3 corpus, report-level chronological split, duplicate and token checks, and manual repair decisions. Identify only student-authored prompts for assessed generation and record their author and date. State how the reference facts were chosen.
3. **Model design and training.** Explain why SmolLM2-135M fit the hardware and task, the 225 updates over three epochs, mixed precision, and the lowest-validation-NLL selection rule. Cite the model research.
4. **Evaluation and interpretation.** Insert the measured learning curve and paired scores. Explain 45.75% lower validation and 44.40% lower held-out perplexity alongside the unchanged target counts. Add the student-reviewed qualitative table after generation.
5. **Ethics and responsible use.** Discuss the risk of fluent unsupported prices and false claims about units, dates or locations. Require external corroboration and human review.
6. **Limitations and improvements.** One model, one seed, three held-out reports, possible pretraining overlap, and domain drift. Separate lexical fit from factual consistency and operational utility.
7. **References and disclosure.** Cite sources in APA 7 and describe Codex assistance and the student's actual contributions. Treat the run artifacts as experimental evidence.

## Paired evaluation once student prompts arrive

Keep identical prompt text, tokenizer, greedy decoding and token budget across the two models. Use the frozen epoch 3 checkpoint. Record the source and intended task for each student-authored prompt before generating. Keep the original continuation, including truncation. Review both model outputs in shuffled order where practical. Report counts with denominators and avoid strong conclusions from a small prompt set.

Break responses into checkable claims. For each claim, record model label, claim text, evidence locator, comparable scope, and adjudication. Use **supported** when the cited report directly supports a claim in the same scope, **contradicted** for an incompatible source fact in the same scope, **unverified** when evidence is missing or non-comparable, and **nonfactual** for framing or opinion. Distinguish a missing citation from a disproven claim. Verify commodity, market or origin, date, units or package, statistic, and direction of change. Numeric claims should match the original precision or a documented conversion. Count invented source references and flag unsupported prescriptive wording. Score repetition, truncation and domain relevance separately from factual consistency. Report examples of both strengths and failures with underlying evidence.

## Questions for the student

- What changed between baseline and adapted weights, and what remained fixed during scoring?
- What is the meaning of the epoch 3 validation minimum given only three validation reports?
- How does a source establish the correct unit and time period for a quoted number?
- When should a fluent claim be marked unverified, and when should it be marked contradicted?
- Which observed failure would lead you to block a proposed procurement recommendation?
- What evidence would be needed to claim broader domain or factual improvement?

## Evidence and release checklist

- Numeric logs, input and checkpoint hashes, validation replay and the training curve are verified.
- Required next items are student-authored prompts and provenance, paired generation, student qualitative and ethical interpretation, notebook closing summary, APA report PDF, AI-use disclosure review, authorized data access or packaging review, and current classroom confirmation.
- The original run directory provides raw machine-written per-epoch history. The published working copy matches it byte-for-byte. A separately archived console transcript is unavailable.
- The saved 2026 scoring totals support this report. The post-experiment replay scored validation only.

## References

- Ben Allal, L., Lozhkov, A., Bakouch, E., Martín Blázquez, G., Penedo, G., Tunstall, L., Marafioti, A., Kydlíček, H., Piqueres Lajarín, A., Srivastav, V., Lochner, J., Fahlgren, C., Nguyen, X.-S., Fourrier, C., Burtenshaw, B., Larcher, H., Zhao, H., Zakka, C., Morlon, M., … Wolf, T. (2025). *SmolLM2: When smol goes big: Data-centric training of a small language model* [Preprint]. arXiv. https://arxiv.org/abs/2502.02737
- Bender, E. M., Gebru, T., McMillan-Major, A., & Shmitchell, S. (2021). On the dangers of stochastic parrots: Can language models be too big? In *Proceedings of the 2021 ACM Conference on Fairness, Accountability, and Transparency* (pp. 610-623). Association for Computing Machinery. https://doi.org/10.1145/3442188.3445922
- Davis, W. V., Weber, C., Wakefield, H., & Wechsler, S. J. (2026, December 17). *Vegetables and pulses outlook: December 2026* (VGS-380). U.S. Department of Agriculture, Economic Research Service. https://ers.usda.gov/publications/116038

