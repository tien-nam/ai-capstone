# P02 validation evidence

Executed Python analysis on 2026-12-18 against the original local UCI red wine CSV. SHA-256: `4a402cf041b025d4566d954c3b9ba8635a3a8a01e039005d97d6a710278cf05e`.

| Group | n | Mean alcohol | Median alcohol |
|---|---:|---:|---:|
| Low (3–5) | 744 | 9.926478 | 9.7 |
| Medium (6) | 638 | 10.629519 | 10.5 |
| High (7–8) | 217 | 11.518049 | 11.6 |

SciPy Kruskal-Wallis: H=403.42827144984017, p=2.492665097955086e-88. Adjusted rank effect estimate (H-k+1)/(n-k)=0.25152147333949887.

Sensitivity after dropping 240 exact duplicate rows: n=1359, H=359.13976769263365, p=1.0322629253318586e-78. Both reject at alpha=.05 under test assumptions. Independence remains unverified; no causal conclusion. Omnibus test does not establish which pairs differ.

These are executed exploratory checks, not a completed student notebook or submission. Original CSV upload, notebook execution, student interpretation, references, PDF and environment freeze remain pending.
