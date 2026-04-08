"""Spark Structured Streaming job for deterministic financial news enrichment."""

from __future__ import annotations

import json
from typing import List

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.functions import col, from_json, lit, struct, to_json, udf
from pyspark.sql.types import (
    ArrayType,
    DoubleType,
    StringType,
    StructField,
    StructType,
)

from config.settings import settings
from streaming.kafka_topics import ENRICHED_FINANCIAL_NEWS_TOPIC, RAW_FINANCIAL_NEWS_TOPIC

POSITIVE_TERMS = {"beat", "beats", "growth", "surge", "upside", "record", "gain", "strong"}
NEGATIVE_TERMS = {"miss", "misses", "lawsuit", "probe", "cut", "downgrade", "fall", "weak"}
EVENT_KEYWORDS = {
    "earnings": ["earnings", "revenue", "eps", "guidance"],
    "merger": ["merger", "acquisition", "acquire", "deal"],
    "lawsuit": ["lawsuit", "investigation", "probe", "settlement"],
    "analyst_rating": ["upgrade", "downgrade", "price target", "analyst"],
    "macro": ["fed", "rate", "inflation", "cpi", "employment"],
}


def _clean_tickers(values: List[str] | None) -> List[str]:
    return [value.strip().upper() for value in (values or []) if value and value.strip()]


def _classify_event(content: str) -> str:
    lowered = (content or "").lower()
    for label, keywords in EVENT_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            return label
    return "general_news"


def _score_sentiment(content: str) -> float:
    lowered = (content or "").lower()
    positive = sum(1 for term in POSITIVE_TERMS if term in lowered)
    negative = sum(1 for term in NEGATIVE_TERMS if term in lowered)
    return float(positive - negative)


def _label_sentiment(score: float) -> str:
    if score > 0:
        return "positive"
    if score < 0:
        return "negative"
    return "neutral"


def build_schema() -> StructType:
    """Build the explicit schema for raw Kafka JSON payloads."""

    metadata_schema = StructType(
        [
            StructField("published_at", StringType(), True),
            StructField("date", StringType(), True),
            StructField("title", StringType(), True),
            StructField("ticker", ArrayType(StringType()), True),
            StructField("url", StringType(), True),
            StructField("publisher", StringType(), True),
            StructField("author", StringType(), True),
            StructField("summary_source", StringType(), True),
            StructField("source_dataset", StringType(), True),
            StructField("event_type", StringType(), True),
            StructField("sentiment_label", StringType(), True),
            StructField("sentiment_score", DoubleType(), True),
        ]
    )
    return StructType(
        [
            StructField("news_id", StringType(), False),
            StructField("content", StringType(), True),
            StructField("metadata", metadata_schema, True),
        ]
    )


def build_enrichment_stream(spark: SparkSession, bootstrap_servers: str) -> DataFrame:
    """Create the enriched streaming DataFrame from the raw Kafka topic."""

    clean_tickers_udf = udf(_clean_tickers, ArrayType(StringType()))
    event_udf = udf(_classify_event, StringType())
    score_udf = udf(_score_sentiment, DoubleType())
    label_udf = udf(_label_sentiment, StringType())

    raw_stream = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", bootstrap_servers)
        .option("subscribe", RAW_FINANCIAL_NEWS_TOPIC)
        .option("startingOffsets", "earliest")
        .load()
    )

    parsed = raw_stream.select(
        from_json(col("value").cast("string"), build_schema()).alias("payload")
    ).select("payload.*")

    enriched = (
        parsed.withColumn("clean_tickers", clean_tickers_udf(col("metadata.ticker")))
        .withColumn("clean_content", col("content"))
        .withColumn("event_type", event_udf(col("clean_content")))
        .withColumn("sentiment_score", score_udf(col("clean_content")))
        .withColumn("sentiment_label", label_udf(col("sentiment_score")))
        .select(
            col("news_id"),
            col("clean_content").alias("content"),
            struct(
                col("metadata.published_at").alias("published_at"),
                col("metadata.date").alias("date"),
                col("metadata.title").alias("title"),
                col("clean_tickers").alias("ticker"),
                col("metadata.url").alias("url"),
                col("metadata.publisher").alias("publisher"),
                col("metadata.author").alias("author"),
                col("metadata.summary_source").alias("summary_source"),
                col("metadata.source_dataset").alias("source_dataset"),
                col("event_type").alias("event_type"),
                col("sentiment_label").alias("sentiment_label"),
                col("sentiment_score").alias("sentiment_score"),
            ).alias("metadata"),
        )
    )
    return enriched


def main() -> None:
    """Run the Spark Structured Streaming enrichment job."""

    import argparse

    parser = argparse.ArgumentParser(description="Run the Spark financial news enrichment job.")
    parser.add_argument("--bootstrap-servers", default=settings.KAFKA_BOOTSTRAP_SERVERS)
    parser.add_argument("--checkpoint-dir", default=str(settings.SPARK_CHECKPOINT_DIR))
    parser.add_argument("--parquet-output", default=str(settings.HISTORICAL_PARQUET_DIR))
    args = parser.parse_args()

    spark = (
        SparkSession.builder.appName("financial-news-enrichment")
        .config("spark.sql.shuffle.partitions", "1")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    enriched = build_enrichment_stream(spark, args.bootstrap_servers)
    kafka_stream = (
        enriched.select(
            col("news_id").alias("key"),
            to_json(struct(col("news_id"), col("content"), col("metadata"))).alias("value"),
        )
        .writeStream.format("kafka")
        .option("kafka.bootstrap.servers", args.bootstrap_servers)
        .option("topic", ENRICHED_FINANCIAL_NEWS_TOPIC)
        .option("checkpointLocation", f"{args.checkpoint_dir}/kafka")
        .start()
    )
    parquet_stream = (
        enriched.writeStream.format("parquet")
        .option("path", args.parquet_output)
        .option("checkpointLocation", f"{args.checkpoint_dir}/parquet")
        .start()
    )

    kafka_stream.awaitTermination()
    parquet_stream.awaitTermination()


if __name__ == "__main__":
    main()
