"""Temporal and ticker parser for financial query prefiltering."""

from __future__ import annotations

import calendar
import re
from datetime import UTC, date, datetime, timedelta
from typing import List, Optional

from temporal.models import ParsedQuery, TemporalFilter

LAST_DAYS_PATTERN = re.compile(r"\blast\s+(\d+)\s+days?\b", re.IGNORECASE)
BETWEEN_PATTERN = re.compile(
    r"\bbetween\s+(\d{4}-\d{2}-\d{2})\s+and\s+(\d{4}-\d{2}-\d{2})\b",
    re.IGNORECASE,
)
YEAR_PATTERN = re.compile(r"\bin\s+(\d{4})\b", re.IGNORECASE)
QUARTER_PATTERN = re.compile(r"\bin\s+q([1-4])\s+(\d{4})\b", re.IGNORECASE)
MONTH_PATTERN = re.compile(
    r"\bin\s+([A-Za-z]+)\s+(\d{4})\b",
    re.IGNORECASE,
)
TICKER_PATTERN = re.compile(r"\$([A-Za-z]{1,5})|\b([A-Z]{1,5})\b")
COMMON_NON_TICKERS = {
    "GDP",
    "EPS",
    "CEO",
    "CFO",
    "ETF",
    "USA",
    "USD",
    "SEC",
    "IPO",
}


def _to_iso(value: date) -> str:
    return value.isoformat()


def _parse_month(name: str, year: int) -> Optional[TemporalFilter]:
    try:
        month_number = list(calendar.month_name).index(name.capitalize())
    except ValueError:
        return None
    last_day = calendar.monthrange(year, month_number)[1]
    return TemporalFilter(
        start_date=_to_iso(date(year, month_number, 1)),
        end_date=_to_iso(date(year, month_number, last_day)),
        expression=f"in {name} {year}",
    )


def parse_temporal_expression(query: str, reference_date: date | None = None) -> Optional[TemporalFilter]:
    """Parse a supported temporal expression from the user query."""

    today = reference_date or datetime.now(UTC).date()

    last_days_match = LAST_DAYS_PATTERN.search(query)
    if last_days_match:
        days = int(last_days_match.group(1))
        start_date = today - timedelta(days=max(days - 1, 0))
        return TemporalFilter(
            start_date=_to_iso(start_date),
            end_date=_to_iso(today),
            expression=last_days_match.group(0),
        )

    between_match = BETWEEN_PATTERN.search(query)
    if between_match:
        return TemporalFilter(
            start_date=between_match.group(1),
            end_date=between_match.group(2),
            expression=between_match.group(0),
        )

    quarter_match = QUARTER_PATTERN.search(query)
    if quarter_match:
        quarter = int(quarter_match.group(1))
        year = int(quarter_match.group(2))
        month_start = 1 + (quarter - 1) * 3
        month_end = month_start + 2
        last_day = calendar.monthrange(year, month_end)[1]
        return TemporalFilter(
            start_date=_to_iso(date(year, month_start, 1)),
            end_date=_to_iso(date(year, month_end, last_day)),
            expression=quarter_match.group(0),
        )

    month_match = MONTH_PATTERN.search(query)
    if month_match:
        parsed = _parse_month(month_match.group(1), int(month_match.group(2)))
        if parsed:
            return parsed

    year_match = YEAR_PATTERN.search(query)
    if year_match:
        year = int(year_match.group(1))
        return TemporalFilter(
            start_date=_to_iso(date(year, 1, 1)),
            end_date=_to_iso(date(year, 12, 31)),
            expression=year_match.group(0),
        )

    return None


def extract_ticker_filter(query: str) -> List[str]:
    """Extract likely stock tickers from the user query."""

    matches = TICKER_PATTERN.findall(query)
    unique: List[str] = []
    for prefixed, bare in matches:
        match = (prefixed or bare or "").upper()
        if not match or match in COMMON_NON_TICKERS:
            continue
        if match not in unique:
            unique.append(match)
    return unique


def parse_query(query: str, reference_date: date | None = None) -> ParsedQuery:
    """Parse temporal and ticker constraints from the user query."""

    temporal_filter = parse_temporal_expression(query, reference_date=reference_date)
    ticker_filter = extract_ticker_filter(query)
    return ParsedQuery(
        temporal_filter=temporal_filter,
        ticker_filter=ticker_filter,
        cleaned_query=query.strip(),
    )
