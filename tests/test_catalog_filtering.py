"""Tests for SQLite temporal catalog filtering."""

from temporal.catalog import TemporalCatalog


def test_catalog_filtering_by_date_and_ticker(tmp_path):
    catalog = TemporalCatalog(db_path=tmp_path / "catalog.db")
    catalog.upsert_news_item(
        {
            "news_id": "n1",
            "content": "Apple posted strong earnings growth.",
            "metadata": {
                "published_at": "2020-06-05T06:30:54Z",
                "title": "Apple earnings",
                "ticker": ["AAPL"],
                "publisher": "Benzinga",
                "url": "https://example.com/a",
                "sentiment_label": "positive",
                "sentiment_score": 1.0,
                "event_type": "earnings",
                "source_dataset": "stock_news.csv",
            },
        }
    )
    catalog.upsert_news_item(
        {
            "news_id": "n2",
            "content": "Microsoft announced a new product.",
            "metadata": {
                "published_at": "2020-07-01T06:30:54Z",
                "title": "Microsoft product",
                "ticker": ["MSFT"],
                "publisher": "Benzinga",
                "url": "https://example.com/b",
                "sentiment_label": "neutral",
                "sentiment_score": 0.0,
                "event_type": "general_news",
                "source_dataset": "stock_news.csv",
            },
        }
    )

    rows = catalog.filter_news(
        temporal_filter={"start_date": "2020-06-01", "end_date": "2020-06-30"},
        ticker_filter=["AAPL"],
    )

    assert len(rows) == 1
    assert rows[0]["news_id"] == "n1"


def test_catalog_marks_ingested(tmp_path):
    catalog = TemporalCatalog(db_path=tmp_path / "catalog.db")
    catalog.upsert_news_item(
        {
            "news_id": "n1",
            "content": "Sample content",
            "metadata": {"published_at": "2020-06-05T06:30:54Z", "ticker": []},
        }
    )
    assert catalog.is_ingested("n1") is False
    catalog.mark_ingested("n1")
    assert catalog.is_ingested("n1") is True
