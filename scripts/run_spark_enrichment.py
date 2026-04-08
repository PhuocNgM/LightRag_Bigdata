"""Preflight wrapper for launching the Spark enrichment job."""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
from pathlib import Path


DEFAULT_SPARK_KAFKA_PACKAGE = "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.4"


def detect_java_home() -> str | None:
    """Detect JAVA_HOME, with special handling for macOS."""

    if os.environ.get("JAVA_HOME"):
        return os.environ["JAVA_HOME"]

    if platform.system() == "Darwin":
        result = subprocess.run(
            ["/usr/libexec/java_home"],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode == 0:
            return result.stdout.strip()
        return None

    java_binary = shutil.which("java")
    if java_binary:
        return str(Path(java_binary).resolve().parent.parent)
    return None


def build_install_hint() -> str:
    """Return a platform-aware Java installation hint."""

    if platform.system() == "Darwin":
        return (
            "Install a JDK first. On macOS with Homebrew:\n"
            "  brew install openjdk@17\n"
            "  sudo ln -sfn /opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk "
            "/Library/Java/JavaVirtualMachines/openjdk-17.jdk\n"
            "  echo 'export JAVA_HOME=$(/usr/libexec/java_home -v 17)' >> ~/.zshrc\n"
            "  echo 'export PATH=\"$JAVA_HOME/bin:$PATH\"' >> ~/.zshrc\n"
            "Then open a new shell and retry."
        )
    return "Install Java 17+ and set JAVA_HOME before running Spark."


def detect_spark_submit() -> str | None:
    """Find spark-submit either on PATH or inside the installed PySpark package."""

    spark_submit = shutil.which("spark-submit")
    if spark_submit:
        return spark_submit

    try:
        import pyspark

        candidate = Path(pyspark.__file__).resolve().parent / "bin" / "spark-submit"
        if candidate.exists():
            return str(candidate)
    except Exception:
        return None

    return None


def main() -> int:
    """Validate Spark prerequisites, then launch spark-submit."""

    parser = argparse.ArgumentParser(description="Run Spark enrichment with Java preflight checks.")
    parser.add_argument("--bootstrap-servers", default="localhost:9092")
    parser.add_argument("--checkpoint-dir")
    parser.add_argument("--parquet-output")
    parser.add_argument(
        "--spark-kafka-package",
        default=os.getenv("SPARK_KAFKA_PACKAGE", DEFAULT_SPARK_KAFKA_PACKAGE),
        help="Spark package coordinate for Structured Streaming Kafka integration",
    )
    args = parser.parse_args()

    java_home = detect_java_home()
    if not java_home:
        print("Java runtime not found.\n")
        print(build_install_hint())
        return 1

    spark_submit = detect_spark_submit()
    if not spark_submit:
        print(
            "spark-submit is not on PATH.\n"
            "Install PySpark or add Spark to PATH."
        )
        return 1

    env = os.environ.copy()
    env["JAVA_HOME"] = java_home

    command = [
        spark_submit,
        "--packages",
        args.spark_kafka_package,
        "spark_jobs/news_enrichment.py",
        "--bootstrap-servers",
        args.bootstrap_servers,
    ]
    if args.checkpoint_dir:
        command.extend(["--checkpoint-dir", args.checkpoint_dir])
    if args.parquet_output:
        command.extend(["--parquet-output", args.parquet_output])

    return subprocess.call(command, env=env)


if __name__ == "__main__":
    raise SystemExit(main())
