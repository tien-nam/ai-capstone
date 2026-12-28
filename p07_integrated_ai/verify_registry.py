"""Summarize project evidence under the P07 contract."""
import json
from pathlib import Path

from p07_integrated_ai.contracts import Component, ROOT


def resolve_registry(registry):
    report = {}
    for record in registry:
        component = Component(**record)
        path = component.resolve()
        report[component.project] = (
            {"capability": component.capability, "status": "artifact_verified",
             "evidence": component.artifact} if path
            else {"capability": component.capability, "status": "unavailable"}
        )
    return report


if __name__ == "__main__":
    registry = ROOT / "p07_integrated_ai/evidence_registry.json"
    records = json.loads(registry.read_text(encoding="utf-8-sig"))
    print(json.dumps(resolve_registry(records), indent=2))
