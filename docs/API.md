# AdsSpy API Reference

Beginner-friendly reference for every public function in `adsspy/client.py`, `adsspy/analyzer.py`, and `adsspy/store.py`. All top-level helpers can also be imported directly from `adsspy`.

---

## `adsspy.client`

### `build_url(search_terms, countries, version="v21.0", limit=100, ad_type="ALL", active_status="ALL")`

Builds a Meta Ad Library (`ads_archive`) request URL with query parameters encoded and country codes upper-cased. Takes `search_terms` (non-empty string), `countries` (non-empty sequence of country codes such as `["FR", "DE"]`), and optional `version`, `limit`, `ad_type`, and `active_status`. Returns the formatted URL string; the access token is never placed in the URL. Raises `ValueError` if `search_terms` or `countries` is empty.

```python
from adsspy.client import build_url

url = build_url("headphones", ["fr", "de"], limit=25)
print(url)
```

### `AdLibraryClient.search_ads(search_terms, countries, max_pages=3, limit=100)`

Queries Meta's official Ad Library API and follows pagination links up to `max_pages` pages. Construct `AdLibraryClient(access_token=None, version="v21.0", timeout=30)` (reads `META_ACCESS_TOKEN` from the environment if `access_token` is omitted), then pass `search_terms`, `countries`, `max_pages`, and `limit` to `search_ads()`. Returns a `list` of ad dicts, or raises `AdsSpyError` if the token is missing or the API returns an error.

```python
import os
from adsspy.client import AdLibraryClient

# Requires META_ACCESS_TOKEN to be set in your environment
client = AdLibraryClient(access_token=os.environ.get("META_ACCESS_TOKEN"))
print(client.version, client.timeout)
# ads = client.search_ads("headphones", ["FR"], max_pages=1, limit=25)
```

---

## `adsspy.analyzer`

### `ad_duration_days(ad, today=None)`

Calculates how many days a single ad has been running from `ad_delivery_start_time` to `ad_delivery_stop_time` (or `today` if the ad is still active, defaulting to `date.today()`). Takes an `ad` dict and an optional `today` `datetime.date`. Returns a non-negative `int`, or `None` if the start date is missing or invalid.

```python
from datetime import date
from adsspy.analyzer import ad_duration_days
from adsspy.store import load_ads

ads = load_ads("samples/ads.json")
print(ad_duration_days(ads[0], today=date(2026, 11, 30)))
# 107
```

### `ads_by_age(ads, today=None)`

Groups a list of ads into age buckets (`"0-7 days"`, `"8-30 days"`, `"31-90 days"`, `"90+ days"`, and `"unknown"`) based on their delivery start date. Takes `ads` (a list of ad dicts) and an optional `today` `datetime.date` (defaults to `date.today()`). Returns a `dict` mapping each bucket name to its integer count.

```python
from datetime import date
from adsspy.analyzer import ads_by_age
from adsspy.store import load_ads

ads = load_ads("samples/ads.json")
print(ads_by_age(ads, today=date(2026, 11, 30)))
# {'0-7 days': 1, '8-30 days': 2, '31-90 days': 3, '90+ days': 4, 'unknown': 0}
```

### `is_active(ad)`

Checks whether an ad is currently active by inspecting `ad_delivery_stop_time`. Takes a single `ad` dict. Returns `True` if `ad_delivery_stop_time` is missing or empty, and `False` otherwise.

```python
from adsspy.analyzer import is_active
from adsspy.store import load_ads

ads = load_ads("samples/ads.json")
print(is_active(ads[0]), is_active(ads[3]))
# True False
```

### `ads_by_status(ads)`

Splits ads into `"active"` and `"ended"` lists using the same stop-time rule as
`is_active()`. Ads with a missing or empty `ad_delivery_stop_time` are active.
Each list preserves the input order and contains the original ad dicts.

```python
from adsspy import ads_by_status, load_ads

groups = ads_by_status(load_ads("samples/ads.json"))
print(len(groups["active"]), len(groups["ended"]))
# 8 2
```

### `top_advertisers(ads, n=10)`

Ranks advertiser pages by the number of ads they have in the dataset, most common first. Takes `ads` (a list of ad dicts) and `n` (maximum number of advertisers to return, default `10`). Returns a list of dicts shaped like `{"page_name": ..., "ads": ...}`.

```python
from adsspy.analyzer import top_advertisers
from adsspy.store import load_ads

ads = load_ads("samples/ads.json")
print(top_advertisers(ads, n=2))
# [{'page_name': 'SoundWave Audio', 'ads': 4}, {'page_name': 'PulseGear', 'ads': 3}]
```

### `longest_running(ads, today=None, n=10)`

Ranks ads by how many days they have been running, longest first — useful for spotting evergreen, likely profitable creatives. Takes `ads`, an optional `today` `datetime.date`, and `n` (default `10`). Returns a list of dicts containing `id`, `page_name`, `days_running`, `active`, and `ad_snapshot_url` (ads without a valid start date are skipped).

```python
from datetime import date
from adsspy.analyzer import longest_running
from adsspy.store import load_ads

ads = load_ads("samples/ads.json")
print(longest_running(ads, today=date(2026, 11, 30), n=1))
# [{'id': 'ad-007', 'page_name': 'AriaSound', 'days_running': 194, 'active': True, 'ad_snapshot_url': 'https://example.com/ads/ad-007'}]
```

### `keyword_trends(ads, n=15)`

Finds the most frequent meaningful words (3+ letters, excluding common stopwords) across `ad_creative_bodies`. Takes `ads` (a list of ad dicts) and `n` (maximum number of keywords to return, default `15`). Returns a list of dicts shaped like `{"keyword": ..., "count": ...}`.

```python
from adsspy.analyzer import keyword_trends
from adsspy.store import load_ads

ads = load_ads("samples/ads.json")
print(keyword_trends(ads, n=3))
# [{'keyword': 'headphones', 'count': 7}, {'keyword': 'sound', 'count': 5}, {'keyword': 'wireless', 'count': 4}]
```

### `summarize(ads, today=None)`

Produces a complete niche report combining totals and the main analyzer breakdowns in one call. Takes `ads` (a list of ad dicts) and an optional `today` `datetime.date`. Returns a `dict` with `total_ads`, `active_ads`, `ended_ads`, `advertisers`, `top_advertisers`, `longest_running`, and `keyword_trends`.

```python
from datetime import date
from adsspy.analyzer import summarize
from adsspy.store import load_ads

ads = load_ads("samples/ads.json")
report = summarize(ads, today=date(2026, 11, 30))
print(report["total_ads"], report["active_ads"], report["ended_ads"], report["advertisers"])
# 10 8 2 3
```

---

## `adsspy.store`

### `save_ads(ads, path)`

Saves a list of ad dicts as formatted UTF-8 JSON to `path` so collected data can be reused offline. Takes `ads` (list of dicts) and `path` (string or `pathlib.Path`). Returns the integer count of ads saved.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from adsspy.store import load_ads, save_ads

ads = load_ads("samples/ads.json")
with TemporaryDirectory() as directory:
    count = save_ads(ads, Path(directory) / "ads.json")
    print(count)
# 10
```

### `load_ads(path)`

Loads a JSON list of ad dicts previously saved with `save_ads` (such as `samples/ads.json`). Takes `path` (string or `pathlib.Path`). Returns the loaded `list` of ad dicts, or raises `ValueError` if the JSON root is not a list.

```python
from adsspy.store import load_ads

ads = load_ads("samples/ads.json")
print(len(ads), ads[0]["id"])
# 10 ad-001
```

### `save_ads_csv(ads, path)`

Exports a list of ad dicts to a UTF-8 CSV file with columns `page_name`, `ad_creation_time`, `ad_delivery_stop_time`, and `ad_creative_bodies` (joining multiple creative bodies with `" | "`). Takes `ads` (list of dicts) and `path` (string or `pathlib.Path`). Returns the integer count of ads written.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from adsspy.store import load_ads, save_ads_csv

ads = load_ads("samples/ads.json")
with TemporaryDirectory() as directory:
    count = save_ads_csv(ads, Path(directory) / "ads.csv")
    print(count)
# 10
```

### `save_summary_json(ads, path, today=None)`

Writes the report from `summarize()` to `path` as formatted UTF-8 JSON so scripts and dashboards can load the same numbers. Takes `ads` (list of dicts), `path` (string or `pathlib.Path`), and an optional `today` `datetime.date`. Returns the summary `dict` that was written.

```python
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from adsspy import load_ads, save_summary_json

ads = load_ads("samples/ads.json")
with TemporaryDirectory() as directory:
    summary = save_summary_json(ads, Path(directory) / "summary.json", today=date(2026, 11, 30))
    print(summary["total_ads"])
# 10
```
