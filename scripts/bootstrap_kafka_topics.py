"""Create the demo Kafka topics for local development."""

from __future__ import annotations

import argparse
import time

from kafka.errors import NoBrokersAvailable
from kafka.admin import KafkaAdminClient, NewTopic

from config.settings import settings
from streaming.kafka_topics import ALL_TOPICS


def bootstrap_topics(
    bootstrap_servers: str,
    partitions: int = 1,
    replication_factor: int = 1,
    retries: int = 10,
    retry_delay_seconds: float = 2.0,
) -> None:
    """Create missing Kafka topics for the demo pipeline."""

    admin = None
    for attempt in range(1, retries + 1):
        try:
            admin = KafkaAdminClient(bootstrap_servers=bootstrap_servers)
            break
        except NoBrokersAvailable:
            if attempt == retries:
                raise RuntimeError(
                    f"Kafka broker at {bootstrap_servers} is not ready after {retries} attempts. "
                    "Start Docker Compose first, then retry topic bootstrap."
                ) from None
            time.sleep(retry_delay_seconds)

    assert admin is not None
    existing_topics = set(admin.list_topics())
    new_topics = [
        NewTopic(name=topic, num_partitions=partitions, replication_factor=replication_factor)
        for topic in ALL_TOPICS
        if topic not in existing_topics
    ]
    if new_topics:
        admin.create_topics(new_topics=new_topics, validate_only=False)
    admin.close()


def main() -> None:
    """CLI entrypoint."""

    parser = argparse.ArgumentParser(description="Bootstrap Kafka topics for the demo.")
    parser.add_argument("--bootstrap-servers", default=settings.KAFKA_BOOTSTRAP_SERVERS)
    args = parser.parse_args()
    bootstrap_topics(args.bootstrap_servers)
    print(f"Bootstrapped topics at {args.bootstrap_servers}")


if __name__ == "__main__":
    main()
