# P06 procurement decision-support design

The read-only agent receives a commodity, market, package, and as-of date. The tool supplies source-identified, dated USD price ranges. The agent validates the types and range, compares records only within the requested fields, rejects future or stale records, and reports conflicts for repeated source IDs on the newest date. Its output contains a status, a reason and source identifiers. Any usable evidence is routed to human review. It has no execution or purchase tool.

Data access remains blocked pending an authorized Shipping Point Daily CSV or API session. The interface and fallback are tested without claiming market coverage. A real adapter must verify the USDA reporting fields, qualification flags, currency and package semantics before serving observations. The current request contract is intentionally narrow. Expand it if the verified data calls for distinguishing origin, grade, or size.

| Input case | Expected result |
|---|---|
| Missing request field | Escalate before lookup |
| Tool outage or malformed response | Escalate with a recorded reason |
| Missing, stale, future-dated or incompatible rows | Escalate due to missing comparable evidence |
| Conflicting revision with the same source ID | Escalate for reconciliation |
| Valid, current and comparable observations | Show provenance and ask for human review |

The freshness threshold is a design default. Confirm it against the product and reporting cadence before evaluation. Record at least one actual tool failure or limitation and interpret it with the student.
