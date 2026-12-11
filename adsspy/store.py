"""AdsSpy storage: save/load collected ads as JSON (history compounds)."""

import csv
import json

from .analyzer import summarize

CSV_COLUMNS = ("page_name", "ad_creation_time", "ad_delivery_stop_time", "ad_creative_bodies")


def save_ads(ads, path):
    """Save a list of ad dicts to a JSON file. Returns the count saved.

    Example:
        >>> from pathlib import Path
        >>> from tempfile import TemporaryDirectory
        >>> with TemporaryDirectory() as directory:
        ...     save_ads([{"id": "demo-1"}], Path(directory) / "ads.json")
        1
    """
    with open(path, "w", encoding="utf-8") as f:
        json.dump(ads, f, indent=2, ensure_ascii=False)
    return len(ads)


def load_ads(path):
    """Load ads previously saved with save_ads (or samples/ads.json).

    Example:
        >>> from pathlib import Path
        >>> from tempfile import TemporaryDirectory
        >>> with TemporaryDirectory() as directory:
        ...     path = Path(directory) / "ads.json"
        ...     _ = save_ads([{"id": "demo-1"}], path)
        ...     load_ads(path)
        [{'id': 'demo-1'}]
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("ads file must contain a JSON list")
    return data


def _csv_row(ad):
    """One ad as a list of cells, in CSV_COLUMNS order."""
    bodies = ad.get("ad_creative_bodies") or []
    if isinstance(bodies, str):
        bodies = [bodies]
    row = []
    for column in CSV_COLUMNS:
        value = " | ".join(str(body) for body in bodies) if column == "ad_creative_bodies" else ad.get(column)
        row.append("" if value is None else value)
    return row


def save_ads_csv(ads, path):
    """Save ads as CSV, one row per ad, so the result opens in a spreadsheet.

    Multiple creative bodies in one ad are joined with " | ". An empty list writes
    just the header. Returns the count saved.

    Example:
        >>> from pathlib import Path
        >>> from tempfile import TemporaryDirectory
        >>> ad = {"page_name": "Demo", "ad_creative_bodies": ["one", "two"]}
        >>> with TemporaryDirectory() as directory:
        ...     save_ads_csv([ad], Path(directory) / "ads.csv")
        1
    """
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_COLUMNS)
        for ad in ads:
            writer.writerow(_csv_row(ad))
    return len(ads)


def save_summary_json(ads, path, today=None):
    """Write summarize(ads) to path as JSON; return the summary dict.

    Example:
        >>> from datetime import date
        >>> from pathlib import Path
        >>> from tempfile import TemporaryDirectory
        >>> ads = [{"id": "1", "page_name": "Demo", "ad_delivery_start_time": "2026-11-20"}]
        >>> with TemporaryDirectory() as directory:
        ...     summary = save_summary_json(ads, Path(directory) / "summary.json", today=date(2026, 11, 30))
        >>> summary["total_ads"], summary["active_ads"]
        (1, 1)
    """
    summary = summarize(ads, today=today)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    return summary
