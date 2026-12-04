"""AdsSpy client for Meta's official Ad Library API (ads_archive).

Uses only the public transparency endpoint. Token comes from the
META_ACCESS_TOKEN environment variable — never hard-code it.
Pure Python (urllib), no dependencies.
"""

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Sequence
from typing import Any, Dict, Optional

Ad = Dict[str, Any]

GRAPH_BASE = "https://graph.facebook.com"
DEFAULT_VERSION = "v21.0"

FIELDS = [
    "id", "page_id", "page_name",
    "ad_creative_bodies", "ad_creative_link_titles",
    "ad_snapshot_url", "publisher_platforms",
    "ad_delivery_start_time", "ad_delivery_stop_time",
    "impressions", "spend", "currency",
]


class AdsSpyError(Exception):
    """Raised when the Ad Library API returns an error or bad data."""


def build_url(search_terms: str, countries: Sequence[str],
              version: str = DEFAULT_VERSION, limit: int = 100,
              ad_type: str = "ALL", active_status: str = "ALL") -> str:
    """Build the ads_archive request URL (token is sent via header, not URL)."""
    if not search_terms:
        raise ValueError("search_terms is required")
    if not countries:
        raise ValueError("at least one country code is required, e.g. ['FR']")
    params = {
        "search_terms": search_terms,
        "ad_reached_countries": json.dumps([c.upper() for c in countries]),
        "ad_type": ad_type,
        "ad_active_status": active_status,
        "fields": ",".join(FIELDS),
        "limit": str(int(limit)),
    }
    query = urllib.parse.urlencode(params)
    return f"{GRAPH_BASE}/{version}/ads_archive?{query}"


class AdLibraryClient:
    """Minimal, polite client for the Meta Ad Library API."""

    def __init__(self, access_token: Optional[str] = None,
                 version: str = DEFAULT_VERSION, timeout: float = 30) -> None:
        self.access_token = access_token or os.environ.get("META_ACCESS_TOKEN", "")
        self.version = version
        self.timeout = timeout

    def _get(self, url: str) -> dict[str, Any]:
        if not self.access_token:
            raise AdsSpyError(
                "No access token. Set META_ACCESS_TOKEN (see docs/SETUP.md).")
        request = urllib.request.Request(
            url, headers={"Authorization": f"Bearer {self.access_token}"})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise AdsSpyError(f"API error {exc.code}: {body[:300]}") from exc
        except urllib.error.URLError as exc:
            raise AdsSpyError(f"Network error: {exc.reason}") from exc

    def search_ads(self, search_terms: str, countries: Sequence[str],
                   max_pages: int = 3, limit: int = 100) -> list[Ad]:
        """Search the Ad Library. Returns a list of ad dicts.

        Follows pagination up to max_pages. Respect Meta's rate limits —
        keep max_pages small and cache results with adsspy.store.
        """
        url = build_url(search_terms, countries, version=self.version, limit=limit)
        ads = []
        for _ in range(max(1, int(max_pages))):
            payload = self._get(url)
            if "error" in payload:
                message = payload["error"].get("message", "unknown error")
                raise AdsSpyError(f"API error: {message}")
            ads.extend(payload.get("data", []))
            next_url = (payload.get("paging") or {}).get("next")
            if not next_url:
                break
            url = next_url
        return ads
