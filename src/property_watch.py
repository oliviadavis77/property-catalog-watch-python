"""A small catalog check for a property-management content workflow."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status


class InfraiClient:
    def __init__(self, key: str, base_url: str = "https://api.infrai.cc") -> None:
        self.key = key
        self.base_url = base_url.rstrip("/")

    def request(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        payload = json.dumps(body).encode("utf-8")
        for attempt in range(4):
            request = urllib.request.Request(
                f"{self.base_url}{path}",
                data=payload,
                headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    status = response.status
                    raw = response.read()
                    headers = response.headers
            except urllib.error.HTTPError as exc:
                status = exc.code
                raw = exc.read()
                headers = exc.headers
            except urllib.error.URLError as exc:
                if attempt == 3:
                    raise RuntimeError(f"transport error: {exc.reason}") from exc
                time.sleep(2**attempt)
                continue

            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                if status == 429 and attempt < 3:
                    retry_after = headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            if status >= 500 and attempt < 3:
                time.sleep(2**attempt)
                continue
            return envelope["data"]
        raise RuntimeError("request retry budget exhausted")

    def search(self, query: str) -> dict[str, Any]:
        return self.request("/v1/web/search", {"query": query, "max_results": 5, "include_domains": [], "exclude_domains": []})

    def scrape(self, url: str) -> dict[str, Any]:
        return self.request("/v1/web/scrape", {"url": url, "format": "markdown"})

    def schedule(self, task_url: str, cron_expr: str = "0 8 * * *") -> dict[str, Any]:
        return self.request("/v1/cron/create", {"cron_expr": cron_expr, "task": task_url})


@dataclass(frozen=True)
class CatalogItem:
    property_id: str
    title: str
    baseline: float
    listing_url: str


@dataclass(frozen=True)
class Quote:
    property_id: str
    amount: float
    source_url: str


def should_notify(item: CatalogItem, quote: Quote) -> bool:
    """Notify the property team when a competitor listing is below the baseline."""
    return quote.property_id == item.property_id and quote.amount < item.baseline


def check_item(client: InfraiClient, item: CatalogItem) -> dict[str, Any]:
    result = client.scrape(item.listing_url)
    return {"property_id": item.property_id, "title": item.title, "source": item.listing_url, "page": result}


def main() -> None:
    key = os.environ["INFRAI_API_KEY"]
    client = InfraiClient(key)
    search_result = client.search("property management competitor listing Riverside maintenance plan")
    listing_url = search_result["results"][0]["url"]
    item = CatalogItem("building-17", "Riverside maintenance plan", 1800.0, listing_url)
    checked = check_item(client, item)
    scheduled = client.schedule("https://example.com/internal/property-check")
    print(json.dumps({"search": search_result, "checked": checked, "schedule": scheduled}, indent=2))


if __name__ == "__main__":
    main()
