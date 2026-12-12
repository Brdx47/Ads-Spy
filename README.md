# AdsSpy — See What Ads Your Competitors Run on Meta

[![Tests](https://github.com/Brdx47/Ads-Spy/actions/workflows/tests.yml/badge.svg)](https://github.com/Brdx47/Ads-Spy/actions) [![PyPI version](https://img.shields.io/pypi/v/adsspy)](https://pypi.org/project/adsspy/) [![Python versions](https://img.shields.io/pypi/pyversions/adsspy)](https://pypi.org/project/adsspy/)

**Meta's Ad Library is public. AdsSpy turns it into competitor intelligence.**

Every ad on Facebook and Instagram leaves a public trace in Meta's Ad Library. Advertisers who read those traces learn what competitors promote, which messages they repeat, and — most valuable of all — which ads have been running for months (long-running ads are usually profitable ads).

AdsSpy collects ads through Meta's **official Ad Library API** and analyzes them:

- **Top advertisers** in any niche or keyword
- **Longest-running ads** — the market's silent vote for what works
- **Keyword trends** in ad copy (offers, hooks, angles everyone uses)
- **Active vs. ended** campaigns, with full history you save yourself
- **Ads grouped by status** — get the active and ended ad records separately

```python
from adsspy import AdLibraryClient, summarize

client = AdLibraryClient()  # reads META_ACCESS_TOKEN from the environment
ads = client.search_ads(search_terms="wireless headphones", countries=["FR", "DE"])
report = summarize(ads)
print(report["top_advertisers"])
print(report["longest_running"][:3])
```

## Honest coverage limits (read this first)

The Ad Library API is a transparency tool, not a universal spy tool:

- It returns **ads of any type delivered in the EU/UK** (past year) plus **political and social-issue ads worldwide**. Commercial ads outside EU/UK are generally **not** in the API.
- It shows creative, dates, platforms, and (for political ads) spend/impression **ranges** — never exact budgets or targeting of commercial ads.
- Access is **free**, but Meta requires **identity confirmation** for your Facebook account before the API returns data (typically 1–3 business days). See `docs/SETUP.md`.

Within those limits, AdsSpy is a real research edge — and the EU/UK market alone is enormous.

## Why AdsSpy?

- **Clear money story:** media buyers, agencies, and e-commerce brands already pay monthly for ad-intelligence tools. Per-seat pricing is standard (see `docs/BUSINESS.md`).
- **Official API only:** no scraping, no ToS roulette. Public transparency data through Meta's own endpoint.
- **Analysis built in:** collection is easy; insight is the product. Long-running-ad detection and keyword trends ship in v0.1.
- **Pure Python, zero dependencies:** client, analyzer, and JSON storage run anywhere.
- **Your history compounds:** save every collection run; trends over time are what competitors can't copy.

## Quick start (no token needed)

```bash
git clone https://github.com/Brdx47/Ads-Spy.git
cd Ads-Spy
python demo.py
```

The demo analyzes 10 sample ads: top advertisers, longest-running ads, and trending keywords.

To collect real ads, follow `docs/SETUP.md` (identity confirmation → developer app → token), then:

```bash
export META_ACCESS_TOKEN="your-long-lived-token"
python -c "from adsspy import AdLibraryClient; print(len(AdLibraryClient().search_ads('shoes', ['FR'])))" 
```
## Sample output

```text
=== NICHE REPORT: headphones (sample data) ===
Ads collected: 10 (8 active, 2 ended) from 3 advertisers

Top advertisers:
  SoundWave Audio: 4 ads
  PulseGear: 3 ads
  AriaSound: 3 ads

Longest-running ads (long-running usually = profitable):
  AriaSound — 194 days (active)
  SoundWave Audio — 182 days (active)
  SoundWave Audio — 107 days (active)

Trending keywords in ad copy:
  headphones (7), sound (5), wireless (4), hours (3), bass (3), premium (3), shipping (3), earbuds (3)

Insight: the oldest active ads reveal winning angles —
study their copy and creative before writing yours.
```

## Public API

All public symbols are exported from `adsspy`:

- `AdLibraryClient`: Client for Meta's official Ad Library API with automatic pagination.
- `AdsSpyError`: Exception raised on Ad Library API errors or missing credentials.
- `build_url`: Build an Ad Library API request URL without embedding the access token.
- `report_to_markdown`: Render a `summarize(ads)` report as Markdown with totals, top advertisers, and longest-running ads. Use `print(report_to_markdown(summarize(ads)))`.
- `summarize`: Generate a summary report with totals, top advertisers, longest-running ads, and keywords.
- `top_advertisers`: Rank advertiser pages by number of collected ads.
- `unique_advertisers(ads)`: List distinct non-empty advertiser names, sorted ignoring case. Case variants collapse to the first spelling seen; missing or non-string names are skipped.
- `filter_ads_by_advertiser(ads, page_name)`: Keep ads from one page, matching exactly regardless of case and surrounding whitespace. The original order is preserved; blank or missing names are ignored.
- `advertiser_ad_count(ads, page_name)`: Count how many ads belong to one page, matching exactly regardless of case and surrounding whitespace (`0` if absent).
- `longest_running`: Rank ads by days running, longest first.
- `newest_ads(ads, n=10)`: Return the newest ads by delivery start date, with missing or invalid dates last. The input list is unchanged.
- `keyword_trends`: Count the most common meaningful words across ad copy.
- `filter_ads_by_keyword`: Keep only ads whose creative text mentions a keyword (case-insensitive).
- `ad_duration_days`: Calculate how many days an ad ran (or `None` if unknown).
- `average_ad_duration`: Mean ad duration in days, rounded to 1 decimal (`0.0` for no ads).
- `ads_by_age`: Group ads into age buckets from their delivery start date.
- `ads_by_platform`: Count ads per publisher platform, most common first.
- `ads_by_status`: Split ads into `active` and `ended` groups.
- `active_ads(ads)`: Return ads still running (no delivery stop time), preserving input order.
- `ended_ads(ads)`: Return ads that have finished running, preserving input order.
- `ads_by_weekday`: Count ads per delivery-start weekday, Monday first.
- `is_active`: Return `True` if an ad has no delivery stop time.
- `save_ads`: Save collected ads to a JSON file.
- `save_ads_csv`: Export collected ads to a CSV file.
- `save_summary_json`: Write `summarize(ads)` to a JSON file and return the summary dict.
- `load_ads`: Load previously saved ads from a JSON file.

## Business model (open-core)


The engine is MIT-licensed and free. Revenue comes from hosted intelligence:

- **Hosted collection:** scheduled searches, growing ad history, alerts on new competitor ads
- **Dashboards:** niche reports, advertiser timelines, creative galleries
- **AI summaries:** "3 competitors launched 'free shipping' angles this week"
- **Team features:** saved niches, shared reports, API access

See `docs/BUSINESS.md` for customers, pricing, go-to-market, and honest risks. No income is guaranteed.

## Roadmap

- [ ] New-ad alerts (watch a page/keyword, get notified)
- [ ] Creative gallery export (snapshot links + copy, organized)
- [ ] Spend/impression range tracking for political & social ads
- [ ] Multi-country niche comparison
- [ ] Hosted dashboard with history and alerts (open-core)

## FAQ

**Do I need a token to try AdsSpy?**

No. `python demo.py` runs completely offline on a bundled sample dataset, so you can see a full niche report in seconds. You only need a `META_ACCESS_TOKEN` once you want to collect real ads — see `docs/SETUP.md`.

**Why does Meta ask for identity confirmation?**

Access to the Ad Library API is free, but Meta requires your Facebook account to be identity-confirmed before the API returns any data (typically 1–3 business days). It's Meta's own anti-abuse step, not a payment — `docs/SETUP.md` walks you through it.

**Why can't I see commercial ads from my country?**

Meta's API only returns ads of any type delivered in the EU/UK, plus political and social-issue ads worldwide — commercial ads elsewhere are simply not in the data. See [Honest coverage limits (read this first)](#honest-coverage-limits-read-this-first) for the full picture.

## Contributing

New analyzers, exporters (CSV, Sheets), and niche sample datasets are the most valuable contributions. Read `CONTRIBUTING.md`.

## License

MIT — free for personal and commercial use. See `LICENSE`.
For release history and changes, see the [CHANGELOG](CHANGELOG.md).
---

*AdsSpy uses Meta's official Ad Library API and public transparency data only. Follow Meta's Platform Terms and Ad Library API terms. Long-running ads suggest — but do not prove — profitability.*


## Contributors

Thank you very much to everyone who has contributed to AdsSpy! Each contribution always helps our project grow larger and better. To be featured here, read [CONTRIBUTING.md](CONTRIBUTING.md), check out the Issues tab, and make a contribution!

* [@jamesyshd19-cmyk](https://github.com/jamesyshd19-cmyk)
* [@omkar31official-stack](https://github.com/omkar31official-stack)
* [@naveen4-code](https://github.com/naveen4-code)
* [@kumarideepika07345-collab](https://github.com/kumarideepika07345-collab)
* [@agenticsymphony-tech](https://github.com/agenticsymphony-tech)
