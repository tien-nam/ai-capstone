"""Stable read-only contracts for portfolio evidence and market review."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal

from p06_agentic_ai.procurement import Decision, ReadOnlyMarketTool, Request, review
from p07_integrated_ai.contracts import Component, ROOT


@dataclass(frozen=True)
class MarketScope:
    commodity: str
    market: str
    package_or_unit: str
    first_date: date
    last_date: date


@dataclass(frozen=True)
class StatisticalInsight:
    scope: MarketScope
    estimate: float
    interval: tuple[float, float] | None
    source_id: str


@dataclass(frozen=True)
class WholesaleEstimate:
    scope: MarketScope
    reported_package_price: Decimal
    method: str
    validation_coverage: float
    source_id: str


@dataclass(frozen=True)
class ShipmentForecast:
    scope: MarketScope
    quantity: float
    unit: str
    source_id: str


@dataclass(frozen=True)
class DraftCommentary:
    text: str
    model_revision: str


@dataclass(frozen=True)
class CapabilityState:
    status: Literal["unavailable", "diagnostic_only", "error"]
    artifact: Path | None = None


@dataclass(frozen=True)
class PortfolioReview:
    components: dict[str, CapabilityState]
    procurement: Decision
    commentary: DraftCommentary | None


def inspect_components(records, root=ROOT):
    """Only aggregate diagnostic evidence is currently integrated."""
    results = {project: CapabilityState("unavailable") for project in ("P02", "P03", "P04", "P05", "P06")}
    for record in records:
        component = Component(**record)
        if component.project not in results:
            raise ValueError(f"Unexpected component: {component.project}")
        try:
            artifact = component.resolve(root)
        except (OSError, ValueError):
            results[component.project] = CapabilityState("error")
            continue
        if artifact:
            results[component.project] = CapabilityState("diagnostic_only", artifact)
    return results


def portfolio_review(request: Request, records, tool: ReadOnlyMarketTool | None = None,
                     commentary: DraftCommentary | None = None, *, root=ROOT):
    """Retain draft commentary as display-only beside independent procurement safeguards."""
    components = inspect_components(records, root)
    decision = (Decision("escalate", "procurement_tool_unavailable")
                if tool is None else review(request, tool))
    ranges = decision.ranges_usd
    if (decision.status == "human_review" and len(ranges) > 1
            and max(low for low, _ in ranges) > min(high for _, high in ranges)):
        decision = Decision("escalate", "conflicting_verified_price_ranges",
                            decision.sources, ranges)
    return PortfolioReview(components, decision, commentary)
