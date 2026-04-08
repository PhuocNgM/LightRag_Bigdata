# LightRAG Big Data Streaming Demo

This repository extends the existing LangGraph + LightRAG financial analysis agent into a local end-to-end demo:

`dataset -> normalize -> Kafka replay -> Spark enrichment -> RAG consumer -> LightRAG + temporal catalog -> LangGraph query flow`

The implementation keeps the original `query`, `ingest`, and `full` modes, then adds dataset, replay, and consumer commands for the streaming MVP.

## Architecture

See [docs/architecture.md](/Users/quanghoang/Documents/study/hcmut/master-of-science/subject/big-data/LightRag_Bigdata/docs/architecture.md).

## Prerequisites

- Python 3.12+ with `venv`
- Docker Desktop
- Java 17 for Spark
- Optional but recommended: an OpenAI API key with available quota for full LightRAG ingestion/querying

## Local Setup

1. Clone the repo and move into the project:

```bash
cd LightRag_Bigdata
```

2. Create or activate the Python environment.

If you are using the included local environment:

```bash
source set_env.sh
```

If you want to create a fresh one:

```bash
python3 -m venv big-data-env
source big-data-env/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
```

3. Install Java before running Spark.

Spark requires a local JDK. On macOS with Homebrew:

```bash
brew install openjdk@17
sudo ln -sfn /opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk /Library/Java/JavaVirtualMachines/openjdk-17.jdk
echo 'export JAVA_HOME=$(/usr/libexec/java_home -v 17)' >> ~/.zshrc
echo 'export PATH="$JAVA_HOME/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

Verify Java:

```bash
/usr/libexec/java_home -V
java -version
```

4. Export environment variables.

```bash
export OPENAI_API_KEY=your_key_here
export MONGO_URI=mongodb://localhost:27017
export MONGO_DB_NAME=lightrag_finance
export KAFKA_BOOTSTRAP_SERVERS=localhost:9092
export ALLOW_CATALOG_ONLY_CONSUMER=true
```

If you do not currently have OpenAI quota, keep `ALLOW_CATALOG_ONLY_CONSUMER=true` so the consumer can still populate the temporal catalog.

## Start Infrastructure

This repo includes Docker containers for:

- MongoDB
- Kafka in single-node KRaft mode

Start them:

```bash
docker compose up -d
```

Check status:

```bash
docker compose ps
```

View logs:

```bash
docker compose logs -f mongodb
docker compose logs -f kafka
```

Quick MongoDB health check:

```bash
docker compose exec mongodb mongosh --eval "db.adminCommand({ ping: 1 })"
```

Create Kafka topics after Kafka is healthy:

```bash
./big-data-env/bin/python scripts/bootstrap_kafka_topics.py
```

## Reproducible End-to-End Demo

### 1. Profile the raw dataset

```bash
./big-data-env/bin/python main.py --mode profile-dataset --input-path dataset/stock_news.csv
```

### 2. Normalize the dataset

```bash
./big-data-env/bin/python main.py --mode prepare-dataset --input-path dataset/stock_news.csv
```

Outputs are written under `artifacts/normalized/`.

### 3. Replay normalized data into Kafka

Start small for the first run:

```bash
./big-data-env/bin/python main.py \
  --mode replay \
  --input-path artifacts/normalized/stock_news_normalized.jsonl \
  --messages-per-second 50 \
  --max-messages 1000
```

Shorter demo run:

```bash
./big-data-env/bin/python main.py \
  --mode replay \
  --input-path artifacts/normalized/stock_news_normalized.jsonl \
  --messages-per-second 20 \
  --max-messages 10000
```

The normalized dataset is large, so do not start with an unbounded replay unless you intentionally want a very long run.

### 4. Run Spark enrichment

```bash
./big-data-env/bin/python scripts/run_spark_enrichment.py --bootstrap-servers localhost:9092
```

On first run, Spark downloads the Kafka connector package:
`org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.4`

If you need to override it:

```bash
./big-data-env/bin/python scripts/run_spark_enrichment.py \
  --bootstrap-servers localhost:9092 \
  --spark-kafka-package org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.4
```

### 5. Run the consumer

Full LightRAG path:

```bash
./big-data-env/bin/python main.py --mode consume --max-messages 1000
```

Catalog-only fallback mode:

```bash
export ALLOW_CATALOG_ONLY_CONSUMER=true
./big-data-env/bin/python main.py --mode consume --max-messages 1000
```

In catalog-only mode, enriched items go into the temporal catalog and Kafka output topic, but LightRAG insertion is skipped.

### 6. Run query mode

```bash
./big-data-env/bin/python main.py --mode query
```

Then ask a question like:

```text
Summarize AAPL news in March 2020
```

## Temporal Query Examples

- `Summarize AAPL news in March 2020`
- `What happened to TSLA in Q2 2021?`
- `Show analyst-rating news for NVDA between 2020-06-01 and 2020-06-30`
- `What were the most negative macro headlines in 2020?`
- `Summarize MSFT news from last 30 days`

## Minimal Smoke-Test Path

If you only want to confirm the pipeline wiring:

1. `docker compose up -d`
2. `./big-data-env/bin/python scripts/bootstrap_kafka_topics.py`
3. `./big-data-env/bin/python main.py --mode prepare-dataset --input-path dataset/stock_news.csv`
4. `./big-data-env/bin/python main.py --mode replay --input-path artifacts/normalized/stock_news_normalized.jsonl --messages-per-second 50 --max-messages 1000`
5. `./big-data-env/bin/python scripts/run_spark_enrichment.py --bootstrap-servers localhost:9092`
6. `ALLOW_CATALOG_ONLY_CONSUMER=true ./big-data-env/bin/python main.py --mode consume --max-messages 1000`

## Shut Down And Cleanup

Stop containers:

```bash
docker compose down
```

Stop containers and remove MongoDB persisted data:

```bash
docker compose down -v
```

## Additional Commands

Check whether Java is installed before Spark:

```bash
/usr/libexec/java_home -V
```

Profile the dataset:

```bash
python3 main.py --mode profile-dataset --input-path dataset/stock_news.csv
```

Run the legacy ingestion mode:

```bash
python3 main.py --mode ingest --ingest-path path/to/file-or-dir
```

Run the original full graph:

```bash
python3 main.py --mode full
```

## Testing

```bash
./big-data-env/bin/python -m pytest -q
```

Tests that require Kafka, Spark, MongoDB, or OpenAI skip cleanly when those services are unavailable.

## Limitations

- The default enrichment path is deterministic and keyword-based, not model-based.
- Temporal filtering is enforced in the external SQLite catalog, then passed to LightRAG as augmented query context.
- Running query mode still requires the LightRAG and LLM dependencies to be installed and configured.
- The consumer can run in catalog-only fallback mode when LightRAG/OpenAI is unavailable, but full RAG retrieval will still require LightRAG later.
- Running Spark locally requires a separate Java installation; the Python virtual environment alone is not enough.
- Running the Spark Kafka job also requires Spark to download the Kafka connector package on first launch.
- A full end-to-end LightRAG path also depends on a reachable MongoDB instance and valid OpenAI quota.
