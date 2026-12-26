"""Standalone unit tests for the HaloTV Home Assistant integration.

These tests intentionally avoid requiring Home Assistant, aiohttp or pytest to
be installed; they exercise the API client and verify the service/docs mapping.
Run with: python3 -m unittest discover -s tests -p 'test_halotv.py'
"""

from __future__ import annotations

import ast
import asyncio
import importlib.util
import json
from pathlib import Path
import sys
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]
PKG_DIR = ROOT / "custom_components" / "halotv"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"halotv_test_pkg.{name}", PKG_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class _StubMeta(type):
    """Make enum-like stub attributes and generic subscripts resolve to the stub."""

    def __getattr__(cls, attr):
        if attr.startswith("__") and attr.endswith("__"):
            raise AttributeError(attr)
        return cls

    def __class_getitem__(cls, item):
        return cls


class _Stub(metaclass=_StubMeta):
    """Placeholder for Home Assistant base classes."""

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__()


def _stub_homeassistant() -> None:
    """Install minimal stubs so services.py can be imported without HA."""
    pkg = types.ModuleType("halotv_test_pkg")
    pkg.__path__ = [str(PKG_DIR)]
    sys.modules["halotv_test_pkg"] = pkg

    for name in (
        "homeassistant",
        "homeassistant.components",
        "homeassistant.components.sensor",
        "homeassistant.components.binary_sensor",
        "homeassistant.components.switch",
        "homeassistant.components.select",
        "homeassistant.components.number",
        "homeassistant.components.button",
        "homeassistant.components.image",
        "homeassistant.components.diagnostics",
        "homeassistant.config_entries",
        "homeassistant.core",
        "homeassistant.exceptions",
        "homeassistant.data_entry_flow",
        "homeassistant.helpers",
        "homeassistant.helpers.config_validation",
        "homeassistant.helpers.update_coordinator",
        "homeassistant.helpers.device_registry",
        "homeassistant.helpers.entity_platform",
        "homeassistant.helpers.aiohttp_client",
        "voluptuous",
    ):
        module = sys.modules.setdefault(name, types.ModuleType(name))
        module.__getattr__ = lambda attr: type(attr, (_Stub,), {})
        if "." in name:
            parent_name, child_name = name.rsplit(".", 1)
            setattr(sys.modules[parent_name], child_name, module)

    core = sys.modules["homeassistant.core"]
    core.callback = lambda fn: fn

    cv = sys.modules["homeassistant.helpers.config_validation"]
    cv.string = object()
    cv.boolean = object()

    vol = sys.modules["voluptuous"]
    vol.Schema = lambda schema: schema
    vol.Required = lambda key: key
    vol.Optional = lambda key, **kwargs: key
    vol.Any = lambda *args: args
    vol.In = lambda options: options
    vol.Coerce = lambda typ: typ
    vol.Range = lambda **kwargs: kwargs


_stub_homeassistant()
const = _load("const")
api = _load("api")
services = _load("services")


class FakeResponse:
    def __init__(self, status: int, body: str) -> None:
        self.status = status
        self._body = body

    async def text(self) -> str:
        return self._body

    async def read(self) -> bytes:
        return self._body.encode("utf-8")


class FakeSession:
    def __init__(self, *responses: FakeResponse | Exception) -> None:
        self._responses = list(responses)
        self.calls: list[dict] = []

    async def request(self, method, url, **kwargs):
        self.calls.append({"method": method, "url": url, **kwargs})
        result = self._responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


class TestNormalizeUrl(unittest.TestCase):
    def test_canonical_qr_url(self):
        self.assertEqual(
            api.normalize_url("http://192.168.1.20:8790/abc123/"),
            "http://192.168.1.20:8790/abc123",
        )
        self.assertEqual(
            api.normalize_url("192.168.1.20:8790/abc123"),
            "http://192.168.1.20:8790/abc123",
        )

    def test_rejects_missing_or_extra_token(self):
        for bad in ("http://192.168.1.20:8790/", "http://192.168.1.20:8790/a/b", "ftp://tv/abc"):
            with self.assertRaises(ValueError, msg=bad):
                api.normalize_url(bad)


class TestClient(unittest.TestCase):
    def test_get_state(self):
        session = FakeSession(FakeResponse(200, '{"kids": {"usedMin": 12}}'))
        client = api.HaloTvClient(session, "http://192.168.1.20:8790/abc123/")
        self.assertEqual(client.token, "abc123")
        result = asyncio.run(client.get_state())
        self.assertEqual(result["kids"]["usedMin"], 12)
        self.assertEqual(session.calls[0]["method"], "GET")
        self.assertEqual(session.calls[0]["url"], "http://192.168.1.20:8790/abc123/api/state")

    def test_post_form_and_pin(self):
        session = FakeSession(FakeResponse(200, '{"saved": true}'))
        client = api.HaloTvClient(session, "http://192.168.1.20:8790/abc123", pin="4321")
        result = asyncio.run(
            client.post("api/halo/settings", {"key": "showWeather", "value": False})
        )
        self.assertTrue(result["saved"])
        call = session.calls[0]
        self.assertEqual(call["method"], "POST")
        self.assertEqual(call["headers"], {"X-Aerial-Pin": "4321"})
        self.assertEqual(call["data"], {"key": "showWeather", "value": "false"})

    def test_error_translation(self):
        for response, expected in (
            (FakeResponse(404, "Not found"), api.HaloTvAuthError),
            (FakeResponse(500, "error"), api.HaloTvResponseError),
            (FakeResponse(200, "<html>"), api.HaloTvResponseError),
            (asyncio.TimeoutError(), api.HaloTvTimeoutError),
            (OSError("offline"), api.HaloTvConnectionError),
        ):
            with self.subTest(response=response):
                client = api.HaloTvClient(FakeSession(response), "http://tv:8790/tok")
                with self.assertRaises(expected):
                    asyncio.run(client.get_state())


class TestIntegrationMapping(unittest.TestCase):
    def test_manifest_and_translations(self):
        manifest = json.loads((PKG_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["domain"], const.DOMAIN)
        self.assertTrue(manifest["config_flow"])
        for key in ("domain", "documentation", "issue_tracker", "codeowners", "name", "version"):
            self.assertTrue(manifest.get(key), f"Missing HACS/HA manifest key: {key}")

    def test_hacs_metadata(self):
        hacs = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))
        self.assertEqual(hacs["name"], "HaloTV")
        self.assertFalse(hacs["content_in_root"])
        icon = ROOT / "brand" / "icon.png"
        self.assertTrue(icon.is_file())
        self.assertEqual(icon.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
        workflow = ROOT / ".github" / "workflows" / "hacs.yml"
        self.assertIn("hacs/action", workflow.read_text(encoding="utf-8"))
        self.assertTrue((ROOT / ".github" / "workflows" / "ha-release.yml").is_file())
        self.assertTrue((ROOT / "docs" / "releases" / "HA-INTEGRATION-1.0.0.md").is_file())
        for path in [PKG_DIR / "strings.json", *sorted((PKG_DIR / "translations").glob("*.json"))]:
            doc = json.loads(path.read_text(encoding="utf-8"))
            self.assertIn("config", doc)
            self.assertIn("user", doc["config"]["step"])

    def test_services_yaml_matches_constants(self):
        yaml_text = (PKG_DIR / "services.yaml").read_text(encoding="utf-8")
        yaml_services = {
            line[:-1].strip()
            for line in yaml_text.splitlines()
            if line and not line[0].isspace() and line.rstrip().endswith(":")
        }
        self.assertEqual(yaml_services, set(const.ALL_SERVICES))

    def test_all_services_implemented(self):
        implemented = set(services.SIMPLE_SERVICES) | set(services.SPECIAL_SCHEMAS)
        self.assertEqual(implemented, set(const.ALL_SERVICES))
        self.assertEqual(set(services.SPECIAL_HANDLERS), set(services.SPECIAL_SCHEMAS))

    def test_service_schemas_accept_required_fields(self):
        for name in const.ALL_SERVICES:
            self.assertIn(
                name,
                services.SIMPLE_SERVICES if name in services.SIMPLE_SERVICES else services.SPECIAL_SCHEMAS,
                name,
            )

    def test_service_bool_encoding(self):
        class Coordinator:
            def __init__(self):
                self.calls = []

            async def async_call(self, path, data=None, **kwargs):
                self.calls.append((path, data, kwargs))
                return {"saved": True}

        class Call:
            def __init__(self, data):
                self.data = data

        coordinator = Coordinator()
        hass = types.SimpleNamespace(data={const.DOMAIN: {"e1": coordinator}})
        asyncio.run(
            services._handle_kids_config(
                hass,
                Call(
                    {
                        "kind": "kids",
                        "enabled": True,
                        "breakRequiresQuiz": False,
                        "weekday": 60,
                        "allowed": ["pkg.a", "pkg.b"],
                    }
                ),
            )
        )
        path, data, _ = coordinator.calls[-1]
        self.assertEqual(path, "api/kids/config")
        self.assertEqual(data["enabled"], "1")
        self.assertEqual(data["breakRequiresQuiz"], "0")
        self.assertEqual(data["weekday"], "60")
        self.assertEqual(data["allowed"], "pkg.a\npkg.b")

        asyncio.run(
            services._handle_simple(
                hass,
                Call({"key": "showWeather", "on": True}),
                services.SIMPLE_SERVICES[const.SERVICE_SET_BOOLEAN],
            )
        )
        path, data, _ = coordinator.calls[-1]
        self.assertEqual(path, "api/setting")
        self.assertEqual(data["on"], "1")

        asyncio.run(
            services._handle_simple(
                hass,
                Call({"key": "showWeather", "value": False}),
                services.SIMPLE_SERVICES[const.SERVICE_SET_SETTING],
            )
        )
        path, data, _ = coordinator.calls[-1]
        self.assertEqual(path, "api/halo/settings")
        self.assertEqual(data["value"], "false")

    def test_all_modules_import_and_entity_keys_unique(self):
        for name in ("__init__", "config_flow", "entity", "diagnostics"):
            _load(name)
        for platform in ("sensor", "binary_sensor", "switch", "select", "number", "button"):
            tree = ast.parse((PKG_DIR / f"{platform}.py").read_text(encoding="utf-8"))
            keys = [
                kw.value.value
                for node in ast.walk(tree)
                if isinstance(node, ast.Call)
                for kw in node.keywords
                if kw.arg == "key" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str)
            ]
            with self.subTest(platform=platform):
                self.assertTrue(keys)
                self.assertEqual(len(keys), len(set(keys)), f"duplicate entity keys in {platform}")


if __name__ == "__main__":
    unittest.main()
