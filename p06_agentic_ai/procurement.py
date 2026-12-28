"""Read-only procurement agent with typed requests and explicit escalation."""
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True)
class Request:
    commodity: str
    market: str
    package: str
    as_of: date


@dataclass(frozen=True)
class Quote:
    commodity: str
    market: str
    package: str
    report_date: date
    low_usd: Decimal
    high_usd: Decimal
    source_id: str


class ReadOnlyMarketTool(Protocol):
    def lookup(self, request: Request) -> list[Quote]: ...


@dataclass(frozen=True)
class Decision:
    status: str
    reason: str
    sources: tuple[str, ...] = ()
    ranges_usd: tuple[tuple[Decimal, Decimal], ...] = ()


def review(request, tool, *, max_age_days=3):
    """Return report evidence for review or a bounded failure state."""
    fields = (request.commodity, request.market, request.package)
    if (any(not isinstance(value, str) or not value.strip() for value in fields)
            or type(request.as_of) is not date or max_age_days < 0):
        return Decision("escalate", "invalid_request")
    try:
        quotes = tool.lookup(request)
    except (OSError, ValueError):
        return Decision("escalate", "market_tool_failure")
    if not isinstance(quotes, list) or any(
        not isinstance(quote, Quote) or not isinstance(quote.low_usd, Decimal)
        or not isinstance(quote.high_usd, Decimal) or not quote.low_usd.is_finite()
        or not quote.high_usd.is_finite() or not 0 <= quote.low_usd <= quote.high_usd
        or not isinstance(quote.source_id, str) or not quote.source_id.strip()
        or type(quote.report_date) is not date
        for quote in quotes
    ):
        return Decision("escalate", "invalid_market_response")
    comparable = [quote for quote in quotes
                  if (quote.commodity, quote.market, quote.package) == fields]
    fresh = [quote for quote in comparable
             if timedelta(0) <= request.as_of - quote.report_date <= timedelta(days=max_age_days)]
    if not fresh:
        return Decision("escalate", "no_fresh_comparable_quotes")
    newest = max(quote.report_date for quote in fresh)
    by_source = {}
    for quote in fresh:
        if quote.report_date != newest:
            continue
        value = (quote.low_usd, quote.high_usd)
        if quote.source_id in by_source and by_source[quote.source_id] != value:
            return Decision("escalate", "conflicting_source_revision")
        by_source[quote.source_id] = value
    sources = tuple(sorted(by_source))
    return Decision("human_review", "dated_price_evidence", sources,
                    tuple(by_source[source] for source in sources))
