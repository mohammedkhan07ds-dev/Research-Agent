"""Tavily API search retriever for GPT Researcher.

This module provides the TavilySearch class for performing web searches
using the Tavily API.
"""

import json
import logging
import os
import random
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Literal, Sequence

import requests

# Google-style site:domain operators, which the Tavily API does not support.
_SITE_OPERATOR_PATTERN = re.compile(r"site:(\S+)", re.IGNORECASE)
_MAX_RETRIES = 1
_MAX_RETRY_DELAY = 3.0
logger = logging.getLogger(__name__)


def _retry_after_seconds(response) -> float | None:
    value = getattr(response, "headers", {}).get("Retry-After")
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        try:
            retry_at = parsedate_to_datetime(value)
            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(tzinfo=timezone.utc)
            return max(0.0, (retry_at - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return None


class TavilySearch:
    """
    Tavily API Retriever
    """

    # Tavily's search() never sets include_raw_content, so results are always
    # links plus a snippet -- the page still has to be scraped.
    requires_scraping = True

    def __init__(self, query, headers=None, topic="general", query_domains=None):
        """
        Initializes the TavilySearch object.

        Args:
            query (str): The search query string.
            headers (dict, optional): Additional headers to include in the request. Defaults to None.
            topic (str, optional): The topic for the search. Defaults to "general".
            query_domains (list, optional): List of domains to include in the search. Defaults to None.
        """
        self.query = query
        self.headers = headers or {}
        self.topic = topic
        self.base_url = "https://api.tavily.com/search"
        self.api_key = self.get_api_key()
        self.headers = {
            "Content-Type": "application/json",
        }
        self.query_domains = query_domains or None

    def get_api_key(self):
        """
        Gets the Tavily API key
        Returns:

        """
        api_key = self.headers.get("tavily_api_key")
        if not api_key:
            try:
                api_key = os.environ["TAVILY_API_KEY"]
            except KeyError:
                print(
                    "Tavily API key not found, set to blank. If you need a retriever, please set the TAVILY_API_KEY environment variable."
                )
                return ""
        return api_key

    def _search(
        self,
        query: str,
        search_depth: Literal["basic", "advanced"] = "basic",
        topic: str = "general",
        days: int = 2,
        max_results: int = 10,
        include_domains: Sequence[str] = None,
        exclude_domains: Sequence[str] = None,
        include_answer: bool = False,
        include_raw_content: bool = False,
        include_images: bool = False,
        use_cache: bool = True,
    ) -> dict:
        """
        Internal search method to send the request to the API.
        """

        data = {
            "query": query,
            "search_depth": search_depth,
            "topic": topic,
            "days": days,
            "include_answer": include_answer,
            "include_raw_content": include_raw_content,
            "max_results": max_results,
            "include_domains": include_domains,
            "exclude_domains": exclude_domains,
            "include_images": include_images,
            "api_key": self.api_key,
            "use_cache": use_cache,
        }

        for attempt in range(_MAX_RETRIES + 1):
            try:
                response = requests.post(
                    self.base_url, data=json.dumps(data), headers=self.headers, timeout=(5, 60)
                )
            except (requests.Timeout, requests.ConnectionError):
                if attempt >= _MAX_RETRIES:
                    raise
                time.sleep(random.uniform(0.2, 0.6))
                continue

            if response.status_code == 200:
                return response.json()
            retryable = response.status_code == 429 or 500 <= response.status_code < 600
            if attempt < _MAX_RETRIES and retryable:
                retry_after = _retry_after_seconds(response)
                if response.status_code == 429 and retry_after is None:
                    response.raise_for_status()
                delay = retry_after if retry_after is not None else random.uniform(0.2, 0.6)
                if delay <= _MAX_RETRY_DELAY:
                    time.sleep(delay)
                    continue
            response.raise_for_status()

    def search(self, max_results=10):
        """
        Searches the query
        Returns:

        """
        if max_results <= 0:
            return []

        try:
            # LLM-generated queries often use Google-style site: operators,
            # which Tavily rejects (returning zero results). Translate them
            # into Tavily's include_domains parameter instead.
            query = self.query
            include_domains = self.query_domains
            site_domains = _SITE_OPERATOR_PATTERN.findall(query)
            if site_domains:
                query = _SITE_OPERATOR_PATTERN.sub("", query).strip()
                # Keep only the domain part (Tavily matches domains, not paths)
                site_domains = [d.strip(",").split("/")[0] for d in site_domains]
                include_domains = list(
                    dict.fromkeys(site_domains + (include_domains or []))
                )

            if include_domains:
                clean_domains = [
                    d.strip()
                    for d in include_domains
                    if isinstance(d, str) and d.strip()
                ]
                include_domains = list(dict.fromkeys(clean_domains)) or None
            else:
                include_domains = None

            # Search the query (Tavily rejects queries longer than 400 chars)
            results = self._search(
                query[:400],
                search_depth="basic",
                max_results=max_results,
                topic=self.topic,
                include_domains=include_domains,
            )
            # API/proxy glitches can yield a list or scalar JSON body; only dict
            # responses have a top-level "results" key we understand.
            if not isinstance(results, dict):
                raise ValueError("Tavily returned an invalid response.")
            sources = results.get("results", [])
            if not isinstance(sources, list):
                raise ValueError("Tavily returned an invalid results list.")
            if not sources:
                return []
            # Return the results. Guard each source against missing/None
            # fields so a single malformed hit does not drop the whole page.
            search_response = []
            for obj in sources:
                if not isinstance(obj, dict):
                    continue
                href = obj.get("url")
                if not href:
                    continue
                body = obj.get("content") or obj.get("snippet") or ""
                search_response.append({"href": href, "body": body})
        except requests.RequestException as exc:
            logger.warning("Tavily search request failed (%s)", type(exc).__name__)
            raise
        except (ValueError, TypeError) as exc:
            logger.warning("Tavily search response was invalid (%s)", type(exc).__name__)
            raise
        return search_response[:max_results]
