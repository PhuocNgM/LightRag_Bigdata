"""Tests for the Kafka replay payload contract."""

from streaming.kafka_producer import build_replay_payload


def test_kafka_payload_schema():
    record = {
        "news_id": "abc123",
        "published_at": "2020-06-05T06:30:54Z",
        "title": "Apple earnings beat",
        "tickers": ["AAPL"],
        "url": "https://example.com/a",
        "publisher": "Benzinga",
        "author": "Analyst",
        "summary_source": "article",
        "source_dataset": "stock_news.csv",
        "event_type": None,
        "sentiment_label": None,
        "sentiment_score": None,
        "content_text": "Apple beat expectations.",
    }

    payload = build_replay_payload(record)

    assert payload["news_id"] == "abc123"
    assert payload["content"] == "Apple beat expectations."
    assert payload["metadata"]["ticker"] == ["AAPL"]
    assert payload["metadata"]["summary_source"] == "article"
