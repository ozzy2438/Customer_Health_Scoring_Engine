import requests
import time
import logging
from typing import Generator
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger("pulse.hubspot")


class RateLimitError(Exception):
    def __init__(self, retry_after: int):
        self.retry_after = retry_after
        super().__init__(f"Rate limited. Retry after {retry_after}s")


class HubSpotClient:
    """Production-grade HubSpot API client with retry, rate-limit
    handling, and structured logging."""

    BASE_URL = "https://api.hubapi.com"

    # HubSpot rate limit: 100 requests per 10 seconds (free tier)
    RATE_LIMIT_CALLS = 100
    RATE_LIMIT_WINDOW = 10  # seconds

    def __init__(self, access_token: str):
        self.session = self._build_session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            }
        )
        self._call_timestamps: list[float] = []

    def _build_session(self) -> requests.Session:
        """Session with exponential backoff retry on transient errors"""
        session = requests.Session()
        retry_strategy = Retry(
            total=5,
            backoff_factor=1,  # 1s, 2s, 4s, 8s, 16s
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST", "PATCH"],
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("https://", adapter)
        return session

    def _respect_rate_limit(self):
        """Proactive rate-limit: sleep if approaching threshold"""
        now = time.time()
        self._call_timestamps = [
            t for t in self._call_timestamps if now - t < self.RATE_LIMIT_WINDOW
        ]
        if len(self._call_timestamps) >= self.RATE_LIMIT_CALLS - 5:
            sleep_time = self.RATE_LIMIT_WINDOW - (now - self._call_timestamps[0])
            logger.warning(f"Approaching rate limit, sleeping {sleep_time:.1f}s")
            time.sleep(max(sleep_time, 0.5))
        self._call_timestamps.append(time.time())

    def _handle_response(self, response: requests.Response) -> dict:
        """Centralized response handling with structured error info"""
        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", 10))
            logger.warning(f"Rate limited. Retrying after {retry_after}s")
            time.sleep(retry_after)
            raise RateLimitError(retry_after)

        if response.status_code >= 400:
            logger.error(
                f"API Error: {response.status_code} | "
                f"URL: {response.url} | "
                f"Body: {response.text[:500]}"
            )
            response.raise_for_status()

        return response.json()

    def paginate(self, endpoint: str, params: dict = None) -> Generator[dict, None, None]:
        """Generic paginator — yields individual records across all pages"""
        params = params or {}
        params.setdefault("limit", 100)
        url = f"{self.BASE_URL}{endpoint}"

        page_count = 0
        total_records = 0

        while url:
            self._respect_rate_limit()
            response = self.session.get(url, params=params)
            data = self._handle_response(response)

            results = data.get("results", [])
            total_records += len(results)
            page_count += 1

            for record in results:
                yield record

            next_link = data.get("paging", {}).get("next", {}).get("link")
            if next_link:
                url = next_link
                params = {}  # next link already contains query params
            else:
                url = None

        logger.info(
            f"Extracted {total_records} records from {endpoint} "
            f"across {page_count} pages"
        )

    def batch_update(self, object_type: str, updates: list[dict]) -> dict:
        """Batch update with chunking (max 100 per HubSpot batch call)"""
        BATCH_SIZE = 100
        all_results = []

        for i in range(0, len(updates), BATCH_SIZE):
            chunk = updates[i : i + BATCH_SIZE]
            self._respect_rate_limit()

            response = self.session.post(
                f"{self.BASE_URL}/crm/v3/objects/{object_type}/batch/update",
                json={"inputs": chunk},
            )
            result = self._handle_response(response)
            all_results.extend(result.get("results", []))
            logger.info(
                f"Batch updated {len(chunk)} {object_type} "
                f"(chunk {i // BATCH_SIZE + 1})"
            )

        return {"total_updated": len(all_results), "results": all_results}
