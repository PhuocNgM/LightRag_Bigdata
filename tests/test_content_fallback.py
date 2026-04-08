"""Tests for content fallback and ticker normalization helpers."""

from data.schema import normalize_tickers, resolve_content_text


def test_content_fallback_uses_article_first():
    row = {
        "Article": "Full article text",
        "Textrank_summary": "Summary text",
        "Article_title": "Title only",
    }
    content, source = resolve_content_text(row)
    assert content == "Full article text"
    assert source == "article"


def test_content_fallback_uses_summary_then_title():
    row = {
        "Article": "",
        "Textrank_summary": "",
        "Lexrank_summary": "Lexrank fallback",
        "Article_title": "Title fallback",
    }
    content, source = resolve_content_text(row)
    assert content == "Lexrank fallback"
    assert source == "lexrank"


def test_normalize_tickers_handles_multiple_symbols():
    assert normalize_tickers("aapl, msft / nvda") == ["AAPL", "MSFT", "NVDA"]
