"""Run the bundled AdsSpy sample report with ``python -m adsspy``."""

from datetime import date
from pathlib import Path

from .analyzer import summarize
from .store import load_ads


_FALLBACK_ADS = [{
    "id": "demo-1",
    "page_name": "AdsSpy demo",
    "ad_creative_bodies": ["Sample ad for the AdsSpy report."],
    "ad_delivery_start_time": str(date.today()),
}]


def main() -> None:
    sample = Path(__file__).resolve().parent.parent / "samples" / "ads.json"
    ads = load_ads(sample) if sample.is_file() else _FALLBACK_ADS
    report = summarize(ads, today=date.today())
    print("=== NICHE REPORT: headphones (sample data) ===")
    print(f"Ads collected: {report['total_ads']} "
          f"({report['active_ads']} active, {report['ended_ads']} ended) "
          f"from {report['advertisers']} advertisers")
    print("\nTop advertisers:")
    for item in report["top_advertisers"]:
        print(f"  {item['page_name']}: {item['ads']} ads")
    print("\nLongest-running ads (long-running usually = profitable):")
    for item in report["longest_running"][:3]:
        status = "active" if item["active"] else "ended"
        print(f"  {item['page_name']}: {item['days_running']} days ({status})")
    print("\nTrending keywords in ad copy:")
    print("  " + ", ".join(f"{k['keyword']} ({k['count']})"
                           for k in report["keyword_trends"][:8]))


if __name__ == "__main__":
    main()
