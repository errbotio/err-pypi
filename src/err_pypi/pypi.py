import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from errbot import BotPlugin, botcmd

PYPI_JSON_URL = "https://pypi.org/pypi/{package}/json"
PYPISTATS_RECENT_URL = "https://pypistats.org/api/packages/{package}/recent"
REQUEST_TIMEOUT = 10
USER_AGENT = "errbot-plugin-pypi"


def _fetch_json(url: str) -> dict[str, Any]:
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
    )
    with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


class Pypi(BotPlugin):
    """Query package metadata and download statistics from PyPI."""

    @botcmd
    def searchpy(self, msg, args):
        """Look up a package on PyPI and return its latest version and summary."""
        package = args.strip()
        if not package:
            return "Please provide a PyPI package name."

        url = PYPI_JSON_URL.format(package=quote(package, safe=""))
        try:
            data = _fetch_json(url)
        except HTTPError as exc:
            if exc.code == 404:
                return f"Package '{package}' not found on PyPI."
            return f"Failed to query PyPI for '{package}': HTTP {exc.code}"
        except (URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            return f"Failed to query PyPI for '{package}': {exc}"

        info = data.get("info", {})
        name = info.get("name") or package
        version = info.get("version") or "unknown"
        summary = info.get("summary") or "No summary available."
        package_url = info.get("package_url") or info.get("project_url")

        result = f"{name}-{version}: {summary}"
        if package_url:
            result = f"{result}\n{package_url}"
        return result

    @botcmd
    def dlpy(self, msg, args):
        """Return recent download counts for a PyPI package."""
        package = args.strip()
        if not package:
            return "Please provide a PyPI package name."

        url = PYPISTATS_RECENT_URL.format(package=quote(package.lower(), safe=""))
        try:
            data = _fetch_json(url)
        except HTTPError as exc:
            if exc.code == 404:
                return f"Package '{package}' not found on pypistats.org."
            if exc.code == 429:
                return f"Rate limit exceeded when querying pypistats.org for '{package}'. Please try again later."
            return f"Failed to fetch download stats for '{package}': HTTP {exc.code}"
        except (URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            return f"Failed to fetch download stats for '{package}': {exc}"

        stats = data.get("data", {})
        pkg_name = data.get("package") or package
        last_day = stats.get("last_day", 0)
        last_week = stats.get("last_week", 0)
        last_month = stats.get("last_month", 0)

        return (
            f"Downloads for {pkg_name}:\n"
            f"  Last day:   {last_day:,}\n"
            f"  Last week:  {last_week:,}\n"
            f"  Last month: {last_month:,}"
        )
