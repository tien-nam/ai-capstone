# P03 dataset provenance

The source is USDA Agricultural Marketing Service Specialty Crops Terminal Market Daily. The observations are reported wholesale tomato quotes in specific markets and packages. The target is numeric, finite, nonnegative low_price in the original quote units per reported package. The CSV does not provide a separate currency field. The evaluation does not convert currencies or package units, infer realized transaction prices, or weight by traded volume. [USDA AMS Terminal Markets Standard Reports](https://www.ams.usda.gov/market-news/fruit-and-vegetable-terminal-markets-standard-reports)

The local archive inventory records 43 recovered ZIP files and 42 unique CSV members, with dates from 2024-01-02 through 2026-12-23. These are counts across the recovered collection. Only three tomato CSV members enter the evaluated design.

| Role | Date range | Raw rows | ZIP SHA-256 | CSV SHA-256 |
|---|---|---:|---|---|
| Training | 2024-01-02 to 2024-12-31 | 36,549 | 1728ec3a7bd9763e091b3d5022422e4b9b77d5df032f56788c6ea2fca2ebbbdd | a11b38bbe9355d213dd970ee38bb9e22b58e38edfcb274ca910c42679f4ceb41 |
| Development | 2025-01-02 to 2025-12-31 | 32,545 | 1a73860eca0da78f12cc2506dd669c70c46204d44b80322f3ef61153bcbebdac | 584429159c205ee69933f59fd55353639eff0fc12a7aa0dfb2bcb3222308c9ec |
| Final holdout | 2026-01-02 to 2026-12-23 | 38,599 | c02052cc8d18356b356459e4b5e1ebe6eea314affe1b3622fa9eae8766abd7ff | 5407b64e3e2f0d9f4b0794077337733e47575cd19a07b4c902ac912f66b36288 |

Original archives stay in the authorized local source folder. The exact acquisition date is unrecorded. Local archive timestamps and report dates do not certify it. Original-query settings and redistribution permission require release confirmation. Source downloads and row-level observations are excluded from the proposed Git group.

Archive and CSV digests pin the selected inputs. The evaluator checks the holdout schema, date interval, commodity, raw row count and both hashes. It keeps the first exact duplicate row and reports missing or invalid target/market/package exclusions. Distinct observations remain distinct where report revisions cannot be sequenced. Only market, package, origin, organic status and report month feed the model. Historical support is computed from 2024 alone. The cohort excludes unsupported package/organic strata and uses the same retained rows for both models.

Terminal Market Daily is a stand-alone wholesale product, separate from the ERS narrative corpus and planned retail, movement and shipping-point inputs. Overlapping commodities and dates do not establish independence or row-level equivalence. Classroom eligibility and permitted submission packaging remain open.
