"""AdsSpy analyzer: turn collected ads into competitor intelligence."""

import re
from collections import Counter
from datetime import date
from statistics import median
from typing import Any, Optional

Ad = dict[str, Any]

STOPWORDS = {
    "the", "and", "for", "with", "your", "you", "our", "this", "that",
    "from", "are", "get", "now", "all", "can", "has", "have", "more",
    "just", "into", "over", "than", "then", "will", "shop", "buy",
    "click", "learn", "today", "new", "best", "free", "off", "out",
}


def _parse_date(value: Any) -> Optional[date]:
    """Parse 'YYYY-MM-DD' (or ISO datetime) into a date, or None."""
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def ad_duration_days(ad: Ad, today: Optional[date] = None) -> Optional[int]:
    """How many days an ad ran (start -> stop, or start -> today). None if unknown.

    Example:
        >>> ad_duration_days({"ad_delivery_start_time": "2026-11-20", "ad_delivery_stop_time": "2026-11-30"}, today=date(2026, 11, 30))
        10
    """
    start = _parse_date(ad.get("ad_delivery_start_time"))
    if start is None:
        return None
    end = _parse_date(ad.get("ad_delivery_stop_time")) or (today or date.today())
    return max(0, (end - start).days)


def average_ad_duration(ads: list[Ad], today: Optional[date] = None) -> float:
    """Mean ad duration in days, rounded to 1 decimal (0.0 for no ads).

    Example:
        >>> ads = [{"ad_delivery_start_time": "2026-11-20", "ad_delivery_stop_time": "2026-11-30"}, {"ad_delivery_start_time": "2026-11-25"}]
        >>> average_ad_duration(ads, today=date(2026, 11, 30))
        7.5
    """
    durations = [d for d in (ad_duration_days(ad, today=today) for ad in ads) if d is not None]
    if not durations:
        return 0.0
    return round(sum(durations) / len(durations), 1)
def median_ad_duration(ads: list[Ad], today: Optional[date] = None) -> float:
    """Median known ad duration in days (0.0 when no duration is available).

    Ads without a valid delivery start date are ignored.

    Example:
        >>> median_ad_duration([
        ...     {"ad_delivery_start_time": "2026-11-01", "ad_delivery_stop_time": "2026-11-03"},
        ...     {"ad_delivery_start_time": "2026-11-01", "ad_delivery_stop_time": "2026-11-11"},
        ...     {"ad_delivery_start_time": "2026-11-01", "ad_delivery_stop_time": "2026-11-05"},
        ... ], today=date(2026, 11, 30))
        4.0
    """
    durations = []
    for ad in ads:
        duration = ad_duration_days(ad, today=today)
        if duration is not None:
            durations.append(duration)
    return float(median(durations)) if durations else 0.0


def ads_by_age(ads: list[Ad], today: Optional[date] = None) -> dict[str, int]:
    """Group ads by age from their delivery start date.

    Example:
        >>> ads_by_age([{"ad_delivery_start_time": "2026-11-28"}], today=date(2026, 11, 30))
        {'0-7 days': 1, '8-30 days': 0, '31-90 days': 0, '90+ days': 0, 'unknown': 0}
    """
    buckets = {"0-7 days": 0, "8-30 days": 0, "31-90 days": 0,
               "90+ days": 0, "unknown": 0}
    reference = today or date.today()
    for ad in ads:
        started = _parse_date(ad.get("ad_start_time") or ad.get("ad_delivery_start_time"))
        if started is None:
            buckets["unknown"] += 1
            continue
        age = max(0, (reference - started).days)
        if age <= 7:
            bucket = "0-7 days"
        elif age <= 30:
            bucket = "8-30 days"
        elif age <= 90:
            bucket = "31-90 days"
        else:
            bucket = "90+ days"
        buckets[bucket] += 1
    return buckets


def ads_by_platform(ads: list[Ad]) -> list[dict[str, Any]]:
    """Ads counted per publisher platform, most common first.

    Example:
        >>> ads_by_platform([{"publisher_platforms": ["facebook", "instagram"]}, {"publisher_platforms": ["facebook"]}])
        [{'platform': 'facebook', 'ads': 2}, {'platform': 'instagram', 'ads': 1}]
    """
    counts = Counter()
    for ad in ads:
        platforms = ad.get("publisher_platforms") or []
        for platform in dict.fromkeys(platforms):
            counts[platform] += 1
    return [{"platform": platform, "ads": count}
            for platform, count in counts.most_common()]


def ads_by_month(ads: list[Ad]) -> list[dict[str, Any]]:
    """Ads counted per delivery-start month (YYYY-MM), most recent first.

    Example:
        >>> ads_by_month([{"ad_delivery_start_time": "2026-10-05"}, {"ad_delivery_start_time": "2026-11-20"}])
        [{'month': '2026-11', 'ads': 1}, {'month': '2026-10', 'ads': 1}]
    """
    counts = Counter()
    for ad in ads:
        started = _parse_date(ad.get("ad_delivery_start_time"))
        if started is not None:
            counts[f"{started.year:04d}-{started.month:02d}"] += 1
    return [{"month": month, "ads": counts[month]}
            for month in sorted(counts, reverse=True)]


WEEKDAYS = (
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
)


def ads_by_weekday(ads: list[Ad]) -> list[dict[str, Any]]:
    """Ads counted per delivery-start weekday, Monday first.

    Example:
        >>> ads_by_weekday([{"ad_delivery_start_time": "2026-11-30"}])[0]
        {'weekday': 'Monday', 'ads': 1}
    """
    counts = [0] * 7
    for ad in ads:
        started = _parse_date(ad.get("ad_delivery_start_time"))
        if started is not None:
            counts[started.weekday()] += 1
    return [{"weekday": name, "ads": counts[idx]}
            for idx, name in enumerate(WEEKDAYS)]


def is_active(ad: Ad) -> bool:
    return not ad.get("ad_delivery_stop_time")


def active_ads(ads: list[Ad]) -> list[Ad]:
    """Ads still running (no delivery stop date), preserving their input order."""
    return [ad for ad in ads if is_active(ad)]


def ended_ads(ads: list[Ad]) -> list[Ad]:
    """Ads that have finished running, preserving their input order."""
    return [ad for ad in ads if not is_active(ad)]


def ads_by_status(ads: list[Ad]) -> dict[str, list[Ad]]:
    """Split ads into active and ended groups, preserving their input order."""
    return {
        "active": active_ads(ads),
        "ended": ended_ads(ads),
    }


def top_advertisers(ads: list[Ad], n: int = 10) -> list[dict[str, Any]]:
    """Pages ranked by number of ads collected.

    Example:
        >>> from adsspy import load_ads
        >>> ads = load_ads("samples/ads.json")
        >>> top_advertisers(ads, n=2)
        [{'page_name': 'SoundWave Audio', 'ads': 4}, {'page_name': 'PulseGear', 'ads': 3}]
    """
    counts = Counter(ad.get("page_name", "Unknown") for ad in ads)
    return [{"page_name": name, "ads": count}
            for name, count in counts.most_common(n)]


def unique_advertisers(ads: list[Ad]) -> list[str]:
    """Distinct non-empty advertiser names, sorted ignoring case; keep the first spelling.

    Example:
        >>> unique_advertisers([{"page_name": "beta"}, {"page_name": "Acme"}, {"page_name": "BETA"}])
        ['Acme', 'beta']
    """
    names = {}
    for ad in ads:
        name = ad.get("page_name")
        if isinstance(name, str) and name:
            names.setdefault(name.casefold(), name)
    return [names[key] for key in sorted(names)]


def filter_ads_by_advertiser(ads: list[Ad], page_name: str) -> list[Ad]:
    """Ads from one advertiser, matched exactly ignoring case and surrounding whitespace."""
    name = page_name.strip().casefold()
    if not name:
        return []
    return [
        ad for ad in ads
        if isinstance(ad.get("page_name"), str)
        and ad["page_name"].strip().casefold() == name
    ]


def advertiser_ad_count(ads: list[Ad], page_name: str) -> int:
    """How many ads in the collection belong to one advertiser.

    Example:
        >>> from adsspy import load_ads
        >>> advertiser_ad_count(load_ads("samples/ads.json"), "SoundWave Audio")
        4
    """
    return len(filter_ads_by_advertiser(ads, page_name))


def longest_running(ads: list[Ad], today: Optional[date] = None, n: int = 10) -> list[dict[str, Any]]:
    """Ads ranked by days running — long-running usually means profitable.

    Example:
        >>> from datetime import date
        >>> ads = [
        ...     {"id": "1", "page_name": "Acme", "ad_delivery_start_time": "2026-11-20"},
        ...     {"id": "2", "page_name": "Beta", "ad_delivery_start_time": "2026-11-01", "ad_delivery_stop_time": "2026-11-05"},
        ... ]
        >>> top = longest_running(ads, today=date(2026, 11, 30), n=1)[0]
        >>> top["id"], top["page_name"], top["days_running"], top["active"]
        ('1', 'Acme', 10, True)
    """
    ranked = []
    for ad in ads:
        days = ad_duration_days(ad, today=today)
        if days is not None:
            ranked.append({
                "id": ad.get("id", ""),
                "page_name": ad.get("page_name", "Unknown"),
                "days_running": days,
                "active": is_active(ad),
                "ad_snapshot_url": ad.get("ad_snapshot_url", ""),
            })
    ranked.sort(key=lambda item: item["days_running"], reverse=True)
    return ranked[:n]


def newest_ads(ads: list[Ad], n: int = 10) -> list[Ad]:
    """Ads sorted by delivery start date, newest first, with unknown dates last."""
    if n <= 0:
        return []

    def start_key(ad: Ad) -> tuple[bool, date]:
        started = _parse_date(ad.get("ad_delivery_start_time"))
        return started is not None, started or date.min

    return sorted(ads, key=start_key, reverse=True)[:n]


def ads_started_between(ads: list[Ad], start: str, end: str) -> list[Ad]:
    """Ads whose delivery start date falls between start and end (inclusive).

    Example:
        >>> ads = [{"id": "1", "ad_delivery_start_time": "2026-06-15"}, {"id": "2", "ad_delivery_start_time": "2026-10-01"}]
        >>> [ad["id"] for ad in ads_started_between(ads, "2026-06-01", "2026-06-30")]
        ['1']
    """
    start_date = _parse_date(start)
    end_date = _parse_date(end)
    if start_date is None or end_date is None:
        raise ValueError("start and end must be valid YYYY-MM-DD dates")
    matches: list[Ad] = []
    for ad in ads:
        started = _parse_date(ad.get("ad_delivery_start_time"))
        if started is not None and start_date <= started <= end_date:
            matches.append(ad)
    return matches


def keyword_trends(ads: list[Ad], n: int = 15) -> list[dict[str, Any]]:
    """Most common meaningful words across all ad copy.

    Example:
        >>> from adsspy import load_ads
        >>> ads = load_ads("samples/ads.json")
        >>> keyword_trends(ads, n=3)
        [{'keyword': 'headphones', 'count': 7}, {'keyword': 'sound', 'count': 5}, {'keyword': 'wireless', 'count': 4}]
    """
    counter = Counter()
    for ad in ads:
        bodies = ad.get("ad_creative_bodies") or []
        text = " ".join(bodies).lower()
        for word in re.findall(r"[a-z]{3,}", text):
            if word not in STOPWORDS:
                counter[word] += 1
    return [{"keyword": word, "count": count}
            for word, count in counter.most_common(n)]


def filter_ads_by_keyword(ads: list[Ad], keyword: str) -> list[Ad]:
    """Ads whose creative text contains keyword (case-insensitive).

    Example:
        >>> ads = [{"id": "1", "ad_creative_bodies": ["Free shipping today"]}, {"id": "2", "ad_creative_bodies": ["New arrival"]}]
        >>> [ad["id"] for ad in filter_ads_by_keyword(ads, "free")]
        ['1']
    """
    needle = (keyword or "").lower()
    if not needle:
        return []
    matches = []
    for ad in ads:
        parts = []
        for field in ("ad_creative_bodies", "ad_creative_link_titles"):
            value = ad.get(field) or []
            if isinstance(value, str):
                parts.append(value)
            else:
                parts.extend(str(item) for item in value if item)
        if needle in " ".join(parts).lower():
            matches.append(ad)
    return matches


def summarize(ads: list[Ad], today: Optional[date] = None) -> dict[str, Any]:
    """One-call report: totals, top advertisers, longest-running, keywords.

    Example:
        >>> from datetime import date
        >>> ads = [
        ...     {"id": "1", "page_name": "Acme", "ad_delivery_start_time": "2026-11-20", "ad_creative_bodies": ["Wireless headphones"]},
        ...     {"id": "2", "page_name": "Beta", "ad_delivery_start_time": "2026-11-01", "ad_delivery_stop_time": "2026-11-05"},
        ... ]
        >>> report = summarize(ads, today=date(2026, 11, 30))
        >>> report["total_ads"], report["active_ads"], report["ended_ads"], report["advertisers"]
        (2, 1, 1, 2)
    """
    active = [ad for ad in ads if is_active(ad)]
    return {
        "total_ads": len(ads),
        "active_ads": len(active),
        "ended_ads": len(ads) - len(active),
        "advertisers": len({ad.get("page_name", "Unknown") for ad in ads}),
        "top_advertisers": top_advertisers(ads),
        "longest_running": longest_running(ads, today=today),
        "keyword_trends": keyword_trends(ads),
    }


def report_to_markdown(report: dict[str, Any]) -> str:
    """Render a summarize() report as a short, shareable Markdown summary."""
    lines = [
        "# Ads summary", "",
        f"- Total ads: {report['total_ads']}",
        f"- Active ads: {report['active_ads']}",
        f"- Ended ads: {report['ended_ads']}",
    ]
    if not report["total_ads"]:
        lines.extend(["", "No ads to report."])
    lines.extend(["", "## Top advertisers", ""])
    advertisers = report["top_advertisers"]
    lines.extend(f"- {item['page_name']}: {item['ads']} ads" for item in advertisers)
    if not advertisers:
        lines.append("No ads.")
    lines.extend(["", "## Longest-running ads", ""])
    longest = report["longest_running"]
    for item in longest:
        status = "active" if item["active"] else "ended"
        lines.append(f"- {item['id']} — {item['page_name']}: {item['days_running']} days ({status})")
    if not longest:
        lines.append("No ads.")
    return "\n".join(lines) + "\n"
