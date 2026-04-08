"""Typed temporal models used by the query prefilter stage."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class TemporalFilter:
    """Structured time window extracted from a user query."""

    start_date: Optional[str] = None
    end_date: Optional[str] = None
    expression: Optional[str] = None

    def to_dict(self) -> dict:
        """Return a plain dictionary representation."""

        return {
            "start_date": self.start_date,
            "end_date": self.end_date,
            "expression": self.expression,
        }


@dataclass
class ParsedQuery:
    """Temporal and ticker constraints detected in the user query."""

    temporal_filter: Optional[TemporalFilter]
    ticker_filter: List[str]
    cleaned_query: str
