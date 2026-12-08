#!/usr/bin/env python3
"""AdsSpy demo: analyze sample competitor ads (no token or network needed).

Run: python demo.py                        # bundled samples/ads.json
     python demo.py samples/tech.json      # any other sample file
"""

import argparse
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))
from adsspy import load_ads, summarize, top_advertisers  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Analyze sample competitor ads without network access.",
        epilog=("Examples:\n"
                "  python demo.py\n"
                "  python demo.py --top 3\n"
                "  python demo.py --top 3 samples/travel_ads.json\n"
                "  python demo.py samples/tech.json\n"
                "  python demo.py --help\n"
                "  python -m adsspy"),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "sample",
        nargs="?",
        default=None,
        help="optional path to a sample JSON file (default: samples/ads.json)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=10,
        metavar="N",
        help="number of top advertisers to show (default: 10)",
    )
    args = parser.parse_args(argv)
    if args.sample:
        path = args.sample
        if not os.path.isfile(path):
            print(f"Error: sample file not found: {path}", file=sys.stderr)
            print("Try one of the bundled files in samples/, "
                  "e.g. python demo.py samples/ads.json", file=sys.stderr)
            sys.exit(1)
    else:
        path = os.path.join(os.path.dirname(__file__), "samples", "ads.json")
    ads = load_ads(path)
    report = summarize(ads, today=date(2026, 11, 30))

    print("=== NICHE REPORT: headphones (sample data) ===")
    print(f"Ads collected: {report['total_ads']} "
          f"({report['active_ads']} active, {report['ended_ads']} ended) "
          f"from {report['advertisers']} advertisers")

    print("\nTop advertisers:")
    for item in top_advertisers(ads, n=args.top):
        print(f"  {item['page_name']}: {item['ads']} ads")

    print("\nLongest-running ads (long-running usually = profitable):")
    for item in report["longest_running"][:3]:
        status = "active" if item["active"] else "ended"
        print(f"  {item['page_name']} — {item['days_running']} days ({status})")

    print("\nTrending keywords in ad copy:")
    print("  " + ", ".join(f"{k['keyword']} ({k['count']})"
                           for k in report["keyword_trends"][:8]))

    print("\nInsight: the oldest active ads reveal winning angles —")
    print("study their copy and creative before writing yours.")


if __name__ == "__main__":
    main()
