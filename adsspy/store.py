"""AdsSpy storage: save/load collected ads as JSON (history compounds)."""

import json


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
