import importlib.metadata
import io
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

import pytest
from errbot.utils import entry_point_plugins, find_roots

pytest_plugins = ["errbot.backends.test"]


def _mock_json_response(payload: dict) -> MagicMock:
    body = json.dumps(payload).encode("utf-8")
    response = MagicMock()
    response.read.return_value = body
    response.__enter__.return_value = response
    response.__exit__.return_value = False
    return response


class TestPackaging:
    def test_entry_point_registered(self):
        eps = importlib.metadata.entry_points(group="errbot.plugins")
        names = [ep.name for ep in eps]
        assert "pypi" in names

        ep = next(ep for ep in eps if ep.name == "pypi")
        plugin_cls = ep.load()
        assert plugin_cls.__name__ == "Pypi"

    def test_entry_point_discovers_plug_file(self):
        paths = entry_point_plugins("errbot.plugins")
        plug_files = [Path(p) / "pypi.plug" for p in paths if (Path(p) / "pypi.plug").exists()]
        assert plug_files, "Expected pypi.plug to be discoverable via errbot.plugins entry point"

    def test_repo_root_discovers_plug_file(self):
        repo_root = Path(__file__).resolve().parent.parent
        roots = find_roots(str(repo_root))
        expected = str(repo_root / "src" / "err_pypi")
        assert expected in roots


class TestPypiCommands:
    def _plugin_module(self, testbot):
        plugin = testbot.bot.plugin_manager.plugins["Pypi"]
        return plugin, sys.modules[plugin.__class__.__module__]

    def test_plugin_loads_and_shows_in_status(self, testbot):
        testbot.push_message("!status plugins")
        assert "Pypi" in testbot.pop_message()

    def test_searchpy_found(self, testbot):
        _, mod = self._plugin_module(testbot)
        payload = {
            "info": {
                "name": "werkzeug",
                "version": "3.1.3",
                "summary": "The comprehensive WSGI web application library.",
                "package_url": "https://pypi.org/project/werkzeug/",
            }
        }
        with patch.object(mod, "urlopen", return_value=_mock_json_response(payload)) as mock_urlopen:
            testbot.push_message("!searchpy Werkzeug")
            response = testbot.pop_message()

        mock_urlopen.assert_called_once()
        request = mock_urlopen.call_args[0][0]
        assert request.full_url == "https://pypi.org/pypi/Werkzeug/json"
        assert "werkzeug-3.1.3: The comprehensive WSGI web application library." in response
        assert "https://pypi.org/project/werkzeug/" in response

    @pytest.mark.parametrize("cmd", ["!searchpy", "!searchpy   "])
    def test_searchpy_missing_package_name(self, testbot, cmd):
        testbot.push_message(cmd)
        assert "Please provide a PyPI package name." in testbot.pop_message()

    def test_searchpy_not_found(self, testbot):
        _, mod = self._plugin_module(testbot)
        err = HTTPError(
            url="https://pypi.org/pypi/no-such-pkg/json",
            code=404,
            msg="Not Found",
            hdrs=None,
            fp=io.BytesIO(b""),
        )
        with patch.object(mod, "urlopen", side_effect=err):
            testbot.push_message("!searchpy no-such-pkg")
            response = testbot.pop_message()
        assert "Package 'no-such-pkg' not found on PyPI." in response

    def test_searchpy_http_error(self, testbot):
        _, mod = self._plugin_module(testbot)
        err = HTTPError(
            url="https://pypi.org/pypi/errbot/json",
            code=503,
            msg="Service Unavailable",
            hdrs=None,
            fp=io.BytesIO(b""),
        )
        with patch.object(mod, "urlopen", side_effect=err):
            testbot.push_message("!searchpy errbot")
            response = testbot.pop_message()
        assert "Failed to query PyPI for 'errbot': HTTP 503" in response

    def test_searchpy_network_error(self, testbot):
        _, mod = self._plugin_module(testbot)
        with patch.object(mod, "urlopen", side_effect=URLError("connection failed")):
            testbot.push_message("!searchpy errbot")
            response = testbot.pop_message()
        assert "Failed to query PyPI for 'errbot':" in response

    def test_dlpy_found(self, testbot):
        _, mod = self._plugin_module(testbot)
        payload = {
            "data": {
                "last_day": 1234,
                "last_week": 12345,
                "last_month": 54321,
            },
            "package": "errbot",
            "type": "recent_downloads",
        }
        with patch.object(mod, "urlopen", return_value=_mock_json_response(payload)) as mock_urlopen:
            testbot.push_message("!dlpy Errbot")
            response = testbot.pop_message()

        mock_urlopen.assert_called_once()
        request = mock_urlopen.call_args[0][0]
        assert request.full_url == "https://pypistats.org/api/packages/errbot/recent"
        assert "Downloads for errbot:" in response
        assert "1,234" in response
        assert "12,345" in response
        assert "54,321" in response

    @pytest.mark.parametrize("cmd", ["!dlpy", "!dlpy   "])
    def test_dlpy_missing_package_name(self, testbot, cmd):
        testbot.push_message(cmd)
        assert "Please provide a PyPI package name." in testbot.pop_message()

    def test_dlpy_not_found(self, testbot):
        _, mod = self._plugin_module(testbot)
        err = HTTPError(
            url="https://pypistats.org/api/packages/no-such-pkg/recent",
            code=404,
            msg="Not Found",
            hdrs=None,
            fp=io.BytesIO(b""),
        )
        with patch.object(mod, "urlopen", side_effect=err):
            testbot.push_message("!dlpy no-such-pkg")
            response = testbot.pop_message()
        assert "Package 'no-such-pkg' not found on pypistats.org." in response

    def test_dlpy_rate_limited(self, testbot):
        _, mod = self._plugin_module(testbot)
        err = HTTPError(
            url="https://pypistats.org/api/packages/errbot/recent",
            code=429,
            msg="Too Many Requests",
            hdrs=None,
            fp=io.BytesIO(b""),
        )
        with patch.object(mod, "urlopen", side_effect=err):
            testbot.push_message("!dlpy errbot")
            response = testbot.pop_message()
        assert "Rate limit exceeded when querying pypistats.org for 'errbot'." in response

    def test_dlpy_network_error(self, testbot):
        _, mod = self._plugin_module(testbot)
        with patch.object(mod, "urlopen", side_effect=URLError("timed out")):
            testbot.push_message("!dlpy errbot")
            response = testbot.pop_message()
        assert "Failed to fetch download stats for 'errbot':" in response
