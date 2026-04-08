"""Tests for dataset preparation and normalization output."""

from pathlib import Path

from data.prepare_dataset import prepare_dataset


def test_prepare_dataset_writes_normalized_outputs(tmp_path):
    input_path = tmp_path / "news.csv"
    input_path.write_text(
        (
            "Date,Article_title,Stock_symbol,Url,Publisher,Author,Article,"
            "Lsa_summary,Luhn_summary,Textrank_summary,Lexrank_summary\n"
            "2020-06-05 06:30:54 UTC,Stocks That Hit 52-Week Highs On Friday,A,"
            "https://example.com/a,Benzinga,,,"
            ",,,\n"
            "2020-06-06 06:30:54 UTC,Apple earnings beat,AAPL,"
            "https://example.com/b,Benzinga,Analyst,Full story here,"
            ",,,\n"
        ),
        encoding="utf-8",
    )

    result = prepare_dataset(str(input_path), output_dir=str(tmp_path))

    assert result["record_count"] == 2
    assert Path(result["jsonl_path"]).exists()
    assert Path(result["report_path"]).exists()
    assert result["quality_report"]["rows_using_title_fallback_only"] == 1
    assert result["quality_report"]["rows_with_full_article"] == 1
