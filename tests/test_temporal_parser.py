"""Tests for temporal parsing and ticker extraction."""

from datetime import date

from temporal.parser import extract_ticker_filter, parse_query, parse_temporal_expression


def test_parse_last_days_expression():
    parsed = parse_temporal_expression("show me AAPL news from last 7 days", reference_date=date(2026, 4, 4))
    assert parsed is not None
    assert parsed.start_date == "2026-03-29"
    assert parsed.end_date == "2026-04-04"


def test_parse_month_expression():
    parsed = parse_temporal_expression("What happened in March 2020 for AAPL?")
    assert parsed is not None
    assert parsed.start_date == "2020-03-01"
    assert parsed.end_date == "2020-03-31"


def test_parse_quarter_and_ticker():
    parsed = parse_query("Summarize TSLA in Q2 2021", reference_date=date(2026, 4, 4))
    assert parsed.temporal_filter is not None
    assert parsed.temporal_filter.start_date == "2021-04-01"
    assert parsed.temporal_filter.end_date == "2021-06-30"
    assert parsed.ticker_filter == ["TSLA"]


def test_extract_ticker_filter_ignores_regular_words():
    assert extract_ticker_filter("show me news in march 2020") == []
    assert extract_ticker_filter("compare $msft with AAPL") == ["MSFT", "AAPL"]
