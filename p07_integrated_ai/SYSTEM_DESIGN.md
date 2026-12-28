# P07 integration contracts

Use one evidence record per component output, including project ID, capability, local artifact path and SHA-256. The contract refuses external paths, missing files and hash drift. An unavailable component has no artifact or digest. Integration consumes verified aggregate outputs only.

The market contract should carry commodity, report date, reporting geography, origin, package, unit, organic status, source product, and uncertainty when available. Retain each component's reporting grain and time window. P02 estimates describe matched advertised retail reporting cells, P03 predicts conditional wholesale quotes, P04 forecasts weekly shipments, P05 measures model behavior, and P06 routes dated market evidence to human review. Shared labels support navigation and comparison but do not establish row-level joins. P05 prose requires independent support for market facts.

The current implementation verifies evidence links. A live multicomponent procurement demonstration remains gated on real, reproducible outputs from additional projects. Prospective integration and assessed system behavior must be labeled separately.

## Read-only integration

The typed interfaces in review_service.py cover retail insights, wholesale estimates, shipment forecasts, draft commentary and procurement review. The currently verified P03 and P05 artifacts enter as aggregate diagnostics. An unconfigured dependency is unavailable, and missing or drifted configured evidence is an error. Neither state supplies a substitute prediction.

A separately supplied typed procurement source passes through the P06 freshness, matching and provenance checks. Disjoint latest price ranges from comparable sources escalate. Overlapping ranges remain a human review case. Draft commentary is a display-only field and cannot modify prices, source IDs, or review status. P03 diagnostics cannot supply quote data. The integration tests use explicit contract fixtures and do not establish behavior on live USDA market observations.
