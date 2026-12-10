"""AdsSpy — see what ads your competitors run on Meta (official Ad Library API)."""

from .analyzer import (
    ad_duration_days,
    ads_by_age,
    ads_by_month,
    ads_by_platform,
    ads_started_between,
    ads_by_status,
    average_ad_duration,
    filter_ads_by_keyword,
    ads_by_weekday,
    filter_ads_by_advertiser,
    is_active,
    keyword_trends,
    longest_running,
    median_ad_duration,
    newest_ads,
    summarize,
    report_to_markdown,
    top_advertisers,
    unique_advertisers,
)
from .client import AdLibraryClient, AdsSpyError, build_url
from .store import load_ads, save_ads, save_ads_csv

__version__ = "0.1.0"
__all__ = [
    "AdLibraryClient",
    "AdsSpyError",
    "build_url",
    "summarize",
    "report_to_markdown",
    "top_advertisers",
    "unique_advertisers",
    "longest_running",
    "median_ad_duration",
    "newest_ads",
    "keyword_trends",
    "filter_ads_by_keyword",
    "ad_duration_days",
    "average_ad_duration",
    "ads_by_age",
    "ads_by_month",
    "ads_by_platform",
    "ads_started_between",
    "ads_by_status",
    "ads_by_weekday",
    "filter_ads_by_advertiser",
    "is_active",
    "save_ads",
    "save_ads_csv",
    "load_ads",
]
