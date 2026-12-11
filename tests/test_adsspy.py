"""AdsSpy tests. Run: python tests/test_adsspy.py (offline, no token needed)"""

import csv
import json
import os
import sys
import tempfile
import urllib.request
import urllib.parse
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import adsspy

from adsspy import (
    AdLibraryClient,
    AdsSpyError,
    active_ads,
    ads_by_age,
    ads_by_month,
    ads_by_platform,
    ads_started_between,
    ads_by_status,
    advertiser_ad_count,
    average_ad_duration,
    ads_by_weekday,
    build_url,
    ended_ads,
    filter_ads_by_advertiser,
    filter_ads_by_keyword,
    keyword_trends,
    load_ads,
    longest_running,
    median_ad_duration,
    newest_ads,
    save_ads,
    save_ads_csv,
    save_summary_json,
    summarize,
    report_to_markdown,
    top_advertisers,
)


from adsspy.analyzer import ad_duration_days  # noqa: E402

TODAY = date(2026, 11, 30)
SAMPLE = os.path.join(os.path.dirname(__file__), "..", "samples", "ads.json")
TECH_SAMPLE = os.path.join(os.path.dirname(__file__), "..", "samples", "tech.json")
TRAVEL_SAMPLE = os.path.join(os.path.dirname(__file__), "..", "samples", "travel_ads.json")
FOOD_SAMPLE = os.path.join(os.path.dirname(__file__), "..", "samples", "food_ads.json")
FITNESS_SAMPLE = os.path.join(os.path.dirname(__file__), "..", "samples", "fitness_ads.json")
BEAUTY_SAMPLE = os.path.join(os.path.dirname(__file__), "..", "samples", "beauty_ads.json")
EDUCATION_SAMPLE = os.path.join(os.path.dirname(__file__), "..", "samples", "education_ads.json")
REAL_ESTATE_SAMPLE = os.path.join(os.path.dirname(__file__), "..", "samples", "real_estate_ads.json")


def sample_ads():
    return load_ads(SAMPLE)


def test_build_url_contains_endpoint_and_params():
    url = build_url("wireless headphones", ["fr", "de"])
    assert "/ads_archive?" in url
    assert "search_terms=wireless+headphones" in url
    assert "FR" in url and "DE" in url  # countries upper-cased
    assert "access_token" not in url    # token goes in the header, never the URL


def test_build_url_requires_terms_and_countries():
    for bad in [("", ["FR"]), ("shoes", [])]:
        try:
            build_url(*bad)
            raise AssertionError("expected ValueError")
        except ValueError:
            pass


def test_build_url_query_params_and_no_access_token():
    url = build_url("running shoes", ["us", "gb"], version="v22.0", limit=50,
                    ad_type="POLITICAL_AND_ISSUE_ADS", active_status="ACTIVE")
    parsed = urllib.parse.urlparse(url)
    params = urllib.parse.parse_qs(parsed.query)
    assert parsed.path == "/v22.0/ads_archive"
    assert params["search_terms"] == ["running shoes"]
    assert params["ad_reached_countries"] == ['["US", "GB"]']
    assert params["ad_type"] == ["POLITICAL_AND_ISSUE_ADS"]
    assert params["ad_active_status"] == ["ACTIVE"]
    assert params["limit"] == ["50"]
    assert "access_token" not in params
    assert "access_token" not in url


def test_build_url_empty_search_terms_raises_value_error():
    try:
        build_url("", ["US"])
        raise AssertionError("expected ValueError")
    except ValueError as exc:
        assert "search_terms" in str(exc)


def test_top_advertisers_ranking():
    ranking = top_advertisers(sample_ads())
    assert ranking[0] == {"page_name": "SoundWave Audio", "ads": 4}, ranking


def test_unique_advertisers_deduplicates_and_sorts_names():
    ads = [{"page_name": "Zulu"}, {"page_name": "Acme"}, {"page_name": "Zulu"}]
    assert adsspy.unique_advertisers(ads) == ["Acme", "Zulu"]


def test_unique_advertisers_keeps_first_spelling_ignoring_case():
    ads = [{"page_name": "beta"}, {"page_name": "BETA"}, {"page_name": "Acme"},
           {"page_name": "acme"}]
    original = json.dumps(ads)
    assert adsspy.unique_advertisers(ads) == ["Acme", "beta"]
    assert json.dumps(ads) == original


def test_unique_advertisers_handles_unicode_case():
    ads = [{"page_name": "Straße"}, {"page_name": "STRASSE"}]
    assert adsspy.unique_advertisers(ads) == ["Straße"]


def test_unique_advertisers_skips_missing_and_empty_names():
    ads = [{}, {"page_name": ""}, {"page_name": None}, {"page_name": 123},
           {"page_name": "Acme"}]
    assert adsspy.unique_advertisers(ads) == ["Acme"]
    assert adsspy.unique_advertisers([]) == []


def test_longest_running_ad_is_oldest_active():
    ranked = longest_running(sample_ads(), today=TODAY)
    assert ranked[0]["id"] == "ad-007", ranked[0]          # started 2026-05-20
    assert ranked[0]["days_running"] == 194, ranked[0]
    assert ranked[0]["active"] is True


def test_median_ad_duration_odd_count():
    ads = [
        {"ad_delivery_start_time": "2026-11-01", "ad_delivery_stop_time": "2026-11-03"},
        {"ad_delivery_start_time": "2026-11-01", "ad_delivery_stop_time": "2026-11-11"},
        {"ad_delivery_start_time": "2026-11-01", "ad_delivery_stop_time": "2026-11-05"},
    ]
    assert median_ad_duration(ads, today=TODAY) == 4.0


def test_median_ad_duration_even_count_averages_middle_values():
    ads = [
        {"ad_delivery_start_time": "2026-11-01", "ad_delivery_stop_time": "2026-11-03"},
        {"ad_delivery_start_time": "2026-11-01", "ad_delivery_stop_time": "2026-11-11"},
        {"ad_delivery_start_time": "2026-11-01", "ad_delivery_stop_time": "2026-11-05"},
        {"ad_delivery_start_time": "2026-11-01", "ad_delivery_stop_time": "2026-11-09"},
    ]
    assert median_ad_duration(ads, today=TODAY) == 6.0


def test_median_ad_duration_empty_returns_zero():
    assert median_ad_duration([], today=TODAY) == 0.0


def test_median_ad_duration_skips_ads_without_a_valid_start_date():
    ads = [
        {"ad_delivery_start_time": "2026-11-01", "ad_delivery_stop_time": "2026-11-03"},
        {"ad_delivery_stop_time": "2026-11-20"},
        {"ad_delivery_start_time": "not-a-date", "ad_delivery_stop_time": "2026-11-20"},
        {"ad_delivery_start_time": "2026-11-01", "ad_delivery_stop_time": "2026-11-09"},
    ]
    assert median_ad_duration(ads, today=TODAY) == 5.0


def test_ended_ad_duration_uses_stop_date():
    ranked = longest_running(sample_ads(), today=TODAY)
    ended = next(r for r in ranked if r["id"] == "ad-009")  # Jul 1 -> Jul 15
    assert ended["days_running"] == 14 and ended["active"] is False, ended


def test_keyword_trends_finds_themes_without_stopwords():
    trends = keyword_trends(sample_ads())
    words = [t["keyword"] for t in trends]
    assert "headphones" in words and "sound" in words, words
    assert "the" not in words and "with" not in words


def test_keyword_trends_returns_nothing_for_no_ads():
    assert keyword_trends([]) == []


def test_keyword_trends_skips_ads_without_copy():
    ads = [
        {"id": "a", "ad_creative_bodies": []},
        {"id": "b"},
        {"id": "c", "ad_creative_bodies": None},
    ]
    assert keyword_trends(ads) == []


def test_keyword_trends_respects_the_limit():
    ads = sample_ads()
    assert len(keyword_trends(ads, n=2)) == 2
    assert keyword_trends(ads, n=0) == []


def test_keyword_trends_ignores_short_words_and_stopwords():
    ads = [{"id": "a", "ad_creative_bodies": ["The best of the wireless headphones"]}]
    words = [row["keyword"] for row in keyword_trends(ads)]
    assert "wireless" in words and "headphones" in words
    assert "the" not in words and "of" not in words
    assert all(len(word) >= 3 for word in words)


def test_summarize_totals():
    report = summarize(sample_ads(), today=TODAY)
    assert report["total_ads"] == 10
    assert report["active_ads"] == 8 and report["ended_ads"] == 2
    assert report["advertisers"] == 3


def test_save_load_roundtrip():
    ads = sample_ads()
    fd, path = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    try:
        assert save_ads(ads, path) == 10
        assert load_ads(path) == ads
    finally:
        os.remove(path)


def test_save_ads_and_load_ads_roundtrip_tempdir():
    ads = [
        {"id": "ad-1", "page_name": "Demo Co", "ad_creative_bodies": ["Fresh coffee — roasted daily"]},
        {"id": "ad-2", "page_name": "Bean Lab", "ad_creative_bodies": ["Free shipping"]},
    ]
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "ads.json")
        assert save_ads(ads, path) == 2
        assert load_ads(path) == ads


def test_load_ads_missing_file_raises_file_not_found():
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "missing.json")
        try:
            load_ads(path)
        except FileNotFoundError:
            pass
        else:
            raise AssertionError("expected FileNotFoundError")


def test_load_ads_non_list_json_raises_value_error():
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "object.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write('{"id": "ad-1"}')
        try:
            load_ads(path)
        except ValueError:
            pass
        else:
            raise AssertionError("expected ValueError")


def test_load_ads_invalid_json_raises_json_decode_error():
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "broken.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write("{not json")
        try:
            load_ads(path)
        except json.JSONDecodeError:
            pass
        else:
            raise AssertionError("expected JSONDecodeError")


def test_tech_sample_loads_with_required_fields():
    ads = load_ads(TECH_SAMPLE)
    assert len(ads) == 8
    assert all(ad.get("id") and ad.get("page_name") for ad in ads)


def test_travel_sample_uses_the_same_fields_as_the_general_sample():
    ads = load_ads(TRAVEL_SAMPLE)
    reference_fields = set(load_ads(SAMPLE)[0])
    assert len(ads) == 9
    assert all(ad.get("id") and ad.get("page_name") for ad in ads)
    for ad in ads:
        assert set(ad) == reference_fields, ad["id"]


def test_travel_sample_summarizes_without_errors():
    report = summarize(load_ads(TRAVEL_SAMPLE), today=TODAY)
    assert report["total_ads"] == 9
    assert report["active_ads"] == 7 and report["ended_ads"] == 2
    assert report["advertisers"] == 3
    assert {item["page_name"] for item in report["top_advertisers"]} == {
        "Skyline Journeys", "Harborlight Hotels", "Wander Trails Tours"
    }
    assert report["longest_running"] and report["keyword_trends"]


def test_food_sample_uses_the_same_fields_as_the_general_sample():
    ads = load_ads(FOOD_SAMPLE)
    reference_fields = set(load_ads(SAMPLE)[0])
    assert len(ads) == 9
    assert all(ad.get("id") and ad.get("page_name") for ad in ads)
    for ad in ads:
        assert set(ad) == reference_fields, ad["id"]


def test_food_sample_summarizes_without_errors():
    report = summarize(load_ads(FOOD_SAMPLE), today=TODAY)
    assert report["total_ads"] == 9
    assert report["active_ads"] == 7 and report["ended_ads"] == 2
    assert report["advertisers"] == 3
    assert {item["page_name"] for item in report["top_advertisers"]} == {
        "Rosewood Kitchen", "Copperline Coffee Roasters", "Harvest Box Meal Kits"
    }
    assert report["longest_running"] and report["keyword_trends"]


def test_fitness_sample_uses_the_same_fields_as_the_general_sample():
    ads = load_ads(FITNESS_SAMPLE)
    reference_fields = set(load_ads(SAMPLE)[0])
    assert len(ads) == 10
    assert all(ad.get("id") and ad.get("page_name") for ad in ads)
    for ad in ads:
      assert set(ad) == reference_fields, ad["id"]
      
      
def test_beauty_sample_uses_the_same_fields_as_the_general_sample():
    ads = load_ads(BEAUTY_SAMPLE)
    reference_fields = set(load_ads(SAMPLE)[0])
    assert len(ads) == 9
    assert all(ad.get("id") and ad.get("page_name") for ad in ads)
    for ad in ads:
        assert set(ad) == reference_fields, ad["id"]


def test_fitness_sample_summarizes_without_errors():
    report = summarize(load_ads(FITNESS_SAMPLE), today=TODAY)
    assert report["total_ads"] == 10
    assert report["active_ads"] == 7 and report["ended_ads"] == 3
    assert report["advertisers"] == 3
    assert {item["page_name"] for item in report["top_advertisers"]} == {
        "IronPeak Gear", "StrideLab Running", "CoreFlow Studio"
    }
    assert report["longest_running"] and report["keyword_trends"]
    
    
def test_beauty_sample_summarizes_without_errors():
    report = summarize(load_ads(BEAUTY_SAMPLE), today=TODAY)
    assert report["total_ads"] == 9
    assert report["active_ads"] == 7 and report["ended_ads"] == 2
    assert report["advertisers"] == 3
    assert {item["page_name"] for item in report["top_advertisers"]} == {
        "Lumina Botanicals", "Velvet Hue Cosmetics", "SilkStrand Hair Care"
    }
    assert report["longest_running"] and report["keyword_trends"]


def test_education_sample_uses_the_same_fields_as_the_general_sample():
    ads = load_ads(EDUCATION_SAMPLE)
    reference_fields = set(load_ads(SAMPLE)[0])
    assert len(ads) == 10
    assert all(ad.get("id") and ad.get("page_name") for ad in ads)
    for ad in ads:
      assert set(ad) == reference_fields, ad["id"]
    
    
def test_real_estate_sample_uses_the_same_fields_as_the_general_sample():
    ads = load_ads(REAL_ESTATE_SAMPLE)
    reference_fields = set(load_ads(SAMPLE)[0])
    assert len(ads) == 9
    assert all(ad.get("id") and ad.get("page_name") for ad in ads)
    for ad in ads:
        assert set(ad) == reference_fields, ad["id"]


def test_education_sample_summarizes_without_errors():
    report = summarize(load_ads(EDUCATION_SAMPLE), today=TODAY)
    assert report["total_ads"] == 10
    assert report["active_ads"] == 7 and report["ended_ads"] == 3
    assert report["advertisers"] == 3
    assert {item["page_name"] for item in report["top_advertisers"]} == {
        "SkillForge Academy", "LinguaSpark App", "BrightPath Tutoring"
    }
    assert report["longest_running"] and report["keyword_trends"]

    
def test_real_estate_sample_summarizes_without_errors():
    report = summarize(load_ads(REAL_ESTATE_SAMPLE), today=TODAY)
    assert report["total_ads"] == 9
    assert report["active_ads"] == 7 and report["ended_ads"] == 2
    assert report["advertisers"] == 3
    assert {item["page_name"] for item in report["top_advertisers"]} == {
        "Crestline Estates", "HarborKey Rentals", "Alderwood Developments"
    }
    assert report["longest_running"] and report["keyword_trends"]


def test_top_advertisers_empty():
    assert top_advertisers([]) == []


def test_longest_running_empty():
    assert longest_running([]) == []


def test_keyword_trends_empty():
    assert keyword_trends([]) == []


def test_summarize_empty():
    result = summarize([])
    assert result["total_ads"] == 0
    assert result["active_ads"] == 0
    assert result["ended_ads"] == 0
    assert result["advertisers"] == 0
    assert result["top_advertisers"] == []
    assert result["longest_running"] == []
    assert result["keyword_trends"] == []


def test_keyword_trends_empty_list():
    assert keyword_trends([]) == []


def test_keyword_trends_no_matching_keywords():
    ads = [
        {"id": "1", "ad_creative_bodies": ["the and of to in"]},  # only stopwords
        {"id": "2", "ad_creative_bodies": ["a 12 !!"]},  # words under 3 letters, digits
        {"id": "3", "ad_creative_bodies": []},
        {"id": "4", "ad_creative_bodies": None},
        {"id": "5"},
    ]
    assert keyword_trends(ads) == []


def test_keyword_trends_single_ad():
    ads = [{"id": "1", "ad_creative_bodies": ["Comfy shoes, comfy socks"]}]
    assert keyword_trends(ads) == [
        {"keyword": "comfy", "count": 2},
        {"keyword": "shoes", "count": 1},
        {"keyword": "socks", "count": 1},
    ]
    assert keyword_trends(ads, n=1) == [{"keyword": "comfy", "count": 2}]

def test_ad_duration_days_missing_start_date():
    assert ad_duration_days({}, today=TODAY) is None
    assert ad_duration_days({"ad_delivery_start_time": None}, today=TODAY) is None


def test_ad_duration_days_ended_before_start():
    ad = {
        "ad_delivery_start_time": "2026-11-20",
        "ad_delivery_stop_time": "2026-11-10",
    }
    assert ad_duration_days(ad, today=TODAY) == 0


def test_ad_duration_days_still_running_uses_today():
    ad = {"ad_delivery_start_time": "2026-11-20"}
    assert ad_duration_days(ad, today=TODAY) == 10


def test_ads_by_age_groups_missing_and_old_ads():
    ads = [
        {"ad_delivery_start_time": "2026-11-25"},
        {"ad_delivery_start_time": "2026-10-01"},
        {"ad_delivery_start_time": "2026-01-01"},
        {},
    ]
    assert ads_by_age(ads, today=TODAY) == {
        "0-7 days": 1,
        "8-30 days": 0,
        "31-90 days": 1,
        "90+ days": 1,
        "unknown": 1,
    }


def test_ads_by_platform_sample_data():
    assert ads_by_platform(sample_ads()) == [
        {"platform": "facebook", "ads": 7},
        {"platform": "instagram", "ads": 6},
    ]


def test_ads_by_platform_empty():
    assert ads_by_platform([]) == []


def test_ads_by_platform_missing_field():
    ads = [
        {"id": "1", "publisher_platforms": ["facebook", "instagram"]},
        {"id": "2"},
        {"id": "3", "publisher_platforms": None},
    ]
    assert ads_by_platform(ads) == [
        {"platform": "facebook", "ads": 1},
        {"platform": "instagram", "ads": 1},
    ]


def test_ads_by_month_sample_data():
    assert ads_by_month(sample_ads()) == [
        {"month": "2026-11", "ads": 3},
        {"month": "2026-10", "ads": 1},
        {"month": "2026-09", "ads": 2},
        {"month": "2026-08", "ads": 1},
        {"month": "2026-07", "ads": 1},
        {"month": "2026-06", "ads": 1},
        {"month": "2026-05", "ads": 1},
    ]


def test_ads_by_month_empty():
    assert ads_by_month([]) == []


def test_ads_by_month_ignores_missing_and_invalid_dates():
    ads = [
        {"id": "1", "ad_delivery_start_time": "2026-11-20"},
        {"id": "2"},
        {"id": "3", "ad_delivery_start_time": None},
        {"id": "4", "ad_delivery_start_time": "not-a-date"},
    ]
    assert ads_by_month(ads) == [{"month": "2026-11", "ads": 1}]


def test_ads_by_weekday_known_dates():
    # 2026-11-30 is Monday, 2026-12-02 is Wednesday, 2026-12-06 is Sunday
    ads = [
        {"id": "1", "ad_delivery_start_time": "2026-11-30"},
        {"id": "2", "ad_delivery_start_time": "2026-11-30"},
        {"id": "3", "ad_delivery_start_time": "2026-12-02"},
        {"id": "4", "ad_delivery_start_time": "2026-12-06"},
    ]
    assert ads_by_weekday(ads) == [
        {"weekday": "Monday", "ads": 2},
        {"weekday": "Tuesday", "ads": 0},
        {"weekday": "Wednesday", "ads": 1},
        {"weekday": "Thursday", "ads": 0},
        {"weekday": "Friday", "ads": 0},
        {"weekday": "Saturday", "ads": 0},
        {"weekday": "Sunday", "ads": 1},
    ]


def test_ads_by_weekday_empty():
    assert ads_by_weekday([]) == [
        {"weekday": "Monday", "ads": 0},
        {"weekday": "Tuesday", "ads": 0},
        {"weekday": "Wednesday", "ads": 0},
        {"weekday": "Thursday", "ads": 0},
        {"weekday": "Friday", "ads": 0},
        {"weekday": "Saturday", "ads": 0},
        {"weekday": "Sunday", "ads": 0},
    ]


def test_ads_by_weekday_ignores_missing_and_invalid_dates():
    ads = [
        {"id": "1", "ad_delivery_start_time": "2026-11-30"},
        {"id": "2"},
        {"id": "3", "ad_delivery_start_time": None},
        {"id": "4", "ad_delivery_start_time": "not-a-date"},
    ]
    result = ads_by_weekday(ads)
    assert result[0] == {"weekday": "Monday", "ads": 1}
    assert sum(item["ads"] for item in result) == 1


def test_ads_by_status_sample_data():
    groups = ads_by_status(sample_ads())
    assert len(groups["active"]) == 8
    assert len(groups["ended"]) == 2
    assert all(not ad.get("ad_delivery_stop_time") for ad in groups["active"])
    assert all(ad.get("ad_delivery_stop_time") for ad in groups["ended"])


def test_ads_by_status_empty():
    assert ads_by_status([]) == {"active": [], "ended": []}


def test_ads_by_status_missing_stop_date_is_active():
    active = {"id": "running"}
    ended = {"id": "finished", "ad_delivery_stop_time": "2026-11-15"}
    groups = ads_by_status([active, ended])
    assert groups == {"active": [active], "ended": [ended]}


def test_active_ads_and_ended_ads_split_mixed_list():
    first_active = {"id": "a1"}
    first_ended = {"id": "e1", "ad_delivery_stop_time": "2026-10-10"}
    second_active = {"id": "a2", "ad_delivery_stop_time": None}
    third_active = {"id": "a3", "ad_delivery_stop_time": ""}
    second_ended = {"id": "e2", "ad_delivery_stop_time": "2026-11-15"}
    ads = [first_active, first_ended, second_active, third_active, second_ended]
    original = json.dumps(ads)

    active = active_ads(ads)
    ended = ended_ads(ads)

    assert active == [first_active, second_active, third_active]
    assert ended == [first_ended, second_ended]
    assert active[0] is first_active and active[1] is second_active and active[2] is third_active
    assert ended[0] is first_ended and ended[1] is second_ended
    assert len(active) + len(ended) == len(ads)
    assert {id(ad) for ad in active}.isdisjoint({id(ad) for ad in ended})
    assert {id(ad) for ad in active} | {id(ad) for ad in ended} == {id(ad) for ad in ads}
    assert json.dumps(ads) == original


def test_active_ads_and_ended_ads_sample_data_partition():
    ads = sample_ads()
    active = active_ads(ads)
    ended = ended_ads(ads)
    assert len(active) == 8
    assert len(ended) == 2
    assert len(active) + len(ended) == len(ads)
    assert {id(ad) for ad in active}.isdisjoint({id(ad) for ad in ended})
    assert {id(ad) for ad in active} | {id(ad) for ad in ended} == {id(ad) for ad in ads}
    assert {"active": active, "ended": ended} == ads_by_status(ads)


def test_active_ads_and_ended_ads_empty():
    assert active_ads([]) == []
    assert ended_ads([]) == []


def test_save_ads_csv_round_trip():
    ads = [{
        "page_name": "Demo Co",
        "ad_creation_time": "2026-01-02",
        "ad_delivery_stop_time": "2026-02-03",
        "ad_creative_bodies": ["first body", "second body"],
    }]
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "ads.csv")
        assert save_ads_csv(ads, path) == 1
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
    assert rows[0] == ["page_name", "ad_creation_time", "ad_delivery_stop_time", "ad_creative_bodies"]
    assert rows[1] == ["Demo Co", "2026-01-02", "2026-02-03", "first body | second body"]


def test_save_ads_csv_writes_header_for_empty_list_and_blank_for_missing_values():
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "ads.csv")
        assert save_ads_csv([], path) == 0
        with open(path, encoding="utf-8", newline="") as f:
            assert list(csv.reader(f)) == [
                ["page_name", "ad_creation_time", "ad_delivery_stop_time", "ad_creative_bodies"]
            ]
        # an ad from the sample dataset has no creation time and no stop time
        save_ads_csv(sample_ads()[:1], path)
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
    assert rows[1][0] == "SoundWave Audio"
    assert rows[1][1] == "" and rows[1][2] == ""
    assert rows[1][3].startswith("Silence the world")


def test_save_summary_json_round_trip():
    ads = [
        {
            "id": "1",
            "page_name": "Acme",
            "ad_delivery_start_time": "2026-11-20",
            "ad_creative_bodies": ["Wireless headphones"],
        },
        {
            "id": "2",
            "page_name": "Beta",
            "ad_delivery_start_time": "2026-11-01",
            "ad_delivery_stop_time": "2026-11-05",
            "ad_creative_bodies": ["Studio headphones"],
        },
    ]
    expected = summarize(ads, today=TODAY)
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "summary.json")
        returned = save_summary_json(ads, path, today=TODAY)
        with open(path, encoding="utf-8") as f:
            raw = f.read()
        loaded = json.loads(raw)
    assert "save_summary_json" in adsspy.__all__
    assert returned == expected
    assert "\n  " in raw
    for key in ("total_ads", "active_ads", "ended_ads", "advertisers"):
        assert loaded[key] == expected[key]
    assert loaded == json.loads(json.dumps(expected))


def test_save_summary_json_empty_collection():
    expected = summarize([], today=TODAY)
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "empty_summary.json")
        returned = save_summary_json([], path, today=TODAY)
        with open(path, encoding="utf-8") as f:
            loaded = json.load(f)
    assert returned == expected
    assert loaded == expected
    assert loaded["total_ads"] == 0


def test_client_follows_pagination_next_link():
    class FakeClient(AdLibraryClient):
        def __init__(self):
            super().__init__(access_token="test")
            self.urls = []
            self.pages = [
                {"data": [{"id": "first"}], "paging": {"next": "https://example.test/page-2"}},
                {"data": [{"id": "second"}]},
            ]

        def _get(self, url):
            self.urls.append(url)
            return self.pages.pop(0)

    client = FakeClient()
    assert [ad["id"] for ad in client.search_ads("shoes", ["FR"])] == ["first", "second"]
    assert client.urls[1] == "https://example.test/page-2"


def test_client_stops_without_next_link():
    class FakeClient(AdLibraryClient):
        def __init__(self):
            super().__init__(access_token="test")
            self.calls = 0

        def _get(self, url):
            self.calls += 1
            return {"data": [{"id": "only"}]}

    client = FakeClient()
    assert client.search_ads("shoes", ["FR"]) == [{"id": "only"}]
    assert client.calls == 1


def test_client_handles_empty_data_page():
    class FakeClient(AdLibraryClient):
        def __init__(self):
            super().__init__(access_token="test")

        def _get(self, url):
            return {"data": []}

    assert FakeClient().search_ads("shoes", ["FR"]) == []


def test_demo_top_option_limits_top_advertisers():
    import contextlib
    import io
    import demo

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        demo.main(["--top", "2"])
    output = buf.getvalue()
    assert "SoundWave Audio: 4 ads" in output
    assert "PulseGear: 3 ads" in output
    assert "AriaSound: 3 ads" not in output
def test_client_raises_when_access_token_missing():
    saved = os.environ.pop("META_ACCESS_TOKEN", None)
    original_urlopen = urllib.request.urlopen

    def _no_network(*args, **kwargs):
        raise AssertionError("network request attempted without an access token")

    urllib.request.urlopen = _no_network
    try:
        client = AdLibraryClient(access_token=None)
        try:
            client.search_ads("shoes", ["FR"])
        except AdsSpyError as exc:
            assert str(exc) == "No access token. Set META_ACCESS_TOKEN (see docs/SETUP.md)."
        else:
            raise AssertionError("expected AdsSpyError when no access token is set")
    finally:
        urllib.request.urlopen = original_urlopen
        if saved is not None:
            os.environ["META_ACCESS_TOKEN"] = saved


def test_report_to_markdown_sample():
    report = summarize(sample_ads(), today=TODAY)
    rendered = report_to_markdown(report)
    assert "- Total ads: 10" in rendered
    assert "- Active ads: 8" in rendered
    assert "- Ended ads: 2" in rendered
    assert "- SoundWave Audio: 4 ads" in rendered
    assert "- ad-007 — AriaSound: 194 days (active)" in rendered
    assert "## Top advertisers" in rendered
    assert "## Longest-running ads" in rendered


def test_report_to_markdown_empty():
    rendered = report_to_markdown(summarize([], today=TODAY))
    assert "- Total ads: 0" in rendered
    assert "No ads to report." in rendered
    assert rendered.count("No ads.") == 2


def test_report_to_markdown_does_not_change_input():
    report = summarize(sample_ads(), today=TODAY)
    original = json.dumps(report)
    assert report_to_markdown(report) == report_to_markdown(report)
    assert json.dumps(report) == original


def test_average_ad_duration_known_mean():
    ads = [
        {"ad_delivery_start_time": "2026-11-20", "ad_delivery_stop_time": "2026-11-30"},  # 10 days
        {"ad_delivery_start_time": "2026-11-25"},  # 5 days at TODAY
        {"ad_delivery_start_time": "2026-11-28"},  # 2 days at TODAY
    ]
    assert average_ad_duration(ads, today=TODAY) == 5.7


def test_average_ad_duration_empty_and_missing_dates():
    assert average_ad_duration([], today=TODAY) == 0.0
    ads = [
        {"ad_delivery_start_time": "2026-11-20", "ad_delivery_stop_time": "2026-11-30"},  # 10 days
        {"id": "missing-start"},
    ]
    assert average_ad_duration(ads, today=TODAY) == 10.0
    assert average_ad_duration([{"id": "no-date"}], today=TODAY) == 0.0
def test_filter_ads_by_keyword_matches_body_title_and_case():
    body_match = {"id": "1", "ad_creative_bodies": ["Free shipping on all orders"]}
    title_match = {"id": "2", "ad_creative_bodies": ["Great audio"], "ad_creative_link_titles": ["FREE Trial"]}
    no_match = {"id": "3", "ad_creative_bodies": ["Premium sound"], "ad_creative_link_titles": ["Shop Now"]}
    missing = {"id": "4"}
    empty = {"id": "5", "ad_creative_bodies": None, "ad_creative_link_titles": []}

    ads = [body_match, no_match, missing, empty, title_match]
    result = filter_ads_by_keyword(ads, "FrEe")
    assert result == [body_match, title_match]
    assert result[0] is body_match and result[1] is title_match


def test_filter_ads_by_keyword_no_matches_and_empty_keyword():
    ads = sample_ads()
    assert filter_ads_by_keyword(ads, "zzzznotpresent") == []
    assert filter_ads_by_keyword(ads, "") == []
    assert filter_ads_by_keyword([], "headphones") == []


def test_filter_ads_by_advertiser_exact_match_preserves_order_and_identity():
    first = {"id": "1", "page_name": "Demo Co"}
    second = {"id": "2", "page_name": "  DEMO CO "}
    ads = [first, {"page_name": "Demo Company"}, {}, second]
    original = json.dumps(ads)
    filtered = filter_ads_by_advertiser(ads, " demo co ")
    assert filtered == [first, second]
    assert filtered[0] is first and filtered[1] is second
    assert json.dumps(ads) == original


def test_filter_ads_by_advertiser_handles_unicode_case():
    ad = {"page_name": "Straße"}
    assert filter_ads_by_advertiser([ad], "STRASSE") == [ad]


def test_filter_ads_by_advertiser_missing_empty_and_no_matches():
    ads = [{}, {"page_name": None}, {"page_name": ""}, {"page_name": " "},
           {"page_name": 123}, {"page_name": "Other"}]
    assert filter_ads_by_advertiser(ads, "Demo") == []
    assert filter_ads_by_advertiser(ads, " ") == []
    assert filter_ads_by_advertiser([], "Demo") == []


def test_advertiser_ad_count_known_and_case_whitespace_insensitive():
    ads = sample_ads()
    assert advertiser_ad_count(ads, "SoundWave Audio") == 4
    assert advertiser_ad_count(ads, "  soundwave audio ") == 4
    assert advertiser_ad_count(ads, "PULSEGEAR") == 3
    assert advertiser_ad_count([{"page_name": "Straße"}, {"page_name": "Straße"}], "STRASSE") == 2


def test_advertiser_ad_count_unknown_missing_and_empty():
    ads = [{}, {"page_name": None}, {"page_name": ""}, {"page_name": 123},
           {"page_name": "Demo Co"}, {"page_name": "Demo Company"}]
    assert advertiser_ad_count(ads, "Unknown Brand") == 0
    assert advertiser_ad_count(ads, "Demo") == 0
    assert advertiser_ad_count(ads, " ") == 0
    assert advertiser_ad_count([], "SoundWave Audio") == 0


def test_newest_ads_orders_dates_and_keeps_unknown_last():
    ads = [
        {"id": "missing"},
        {"id": "old", "ad_delivery_start_time": "2026-01-01"},
        {"id": "recent", "ad_delivery_start_time": "2026-06-01"},
        {"id": "bad", "ad_delivery_start_time": "not a date"},
        {"id": "tied", "ad_delivery_start_time": "2026-06-01T10:00:00Z"},
        {"id": "minimum", "ad_delivery_start_time": "0001-01-01"},
    ]
    original = json.dumps(ads)
    result = newest_ads(ads)
    assert [ad["id"] for ad in result] == [
        "recent", "tied", "old", "minimum", "missing", "bad"
    ]
    assert result[0] is ads[2]
    assert json.dumps(ads) == original


def test_newest_ads_limits_results():
    ads = [{"ad_delivery_start_time": "2026-01-01"}] * 12
    assert len(newest_ads(ads)) == 10
    assert len(newest_ads(ads, n=2)) == 2
    assert newest_ads(ads, n=0) == []
    assert newest_ads(ads, n=-1) == []
    assert newest_ads([]) == []


def test_ads_started_between_inclusive_boundaries_and_order():
    before = {"id": "before", "ad_delivery_start_time": "2026-05-31"}
    on_start = {"id": "on-start", "ad_delivery_start_time": "2026-06-01"}
    inside = {"id": "inside", "ad_delivery_start_time": "2026-07-15"}
    inside_iso = {"id": "inside-iso", "ad_delivery_start_time": "2026-08-10T14:30:00Z"}
    on_end = {"id": "on-end", "ad_delivery_start_time": "2026-09-30"}
    after = {"id": "after", "ad_delivery_start_time": "2026-10-01"}

    ads = [before, on_start, inside, inside_iso, on_end, after]
    original = json.dumps(ads)
    result = ads_started_between(ads, "2026-06-01", "2026-09-30")
    assert [ad["id"] for ad in result] == ["on-start", "inside", "inside-iso", "on-end"]
    assert result[0] is on_start and result[-1] is on_end
    assert json.dumps(ads) == original


def test_ads_started_between_skips_missing_and_unparsable_dates():
    ads = [
        {"id": "missing"},
        {"id": "none", "ad_delivery_start_time": None},
        {"id": "empty", "ad_delivery_start_time": ""},
        {"id": "bad", "ad_delivery_start_time": "not-a-date"},
        {"id": "valid", "ad_delivery_start_time": "2026-06-15"},
    ]
    assert [ad["id"] for ad in ads_started_between(ads, "2026-06-01", "2026-06-30")] == ["valid"]


def test_ads_started_between_empty_and_invalid_bounds():
    assert ads_started_between([], "2026-06-01", "2026-06-30") == []
    ads = [{"id": "1", "ad_delivery_start_time": "2026-06-15"}]
    assert ads_started_between(ads, "2026-07-01", "2026-06-01") == []
    for bad_start, bad_end in [("", "2026-06-30"), ("2026-06-01", "invalid"), (None, "2026-06-30")]:
        try:
            ads_started_between(ads, bad_start, bad_end)
            raise AssertionError("expected ValueError")
        except ValueError:
            pass


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
    print(f"\n{len(tests)} tests passed.")

    
