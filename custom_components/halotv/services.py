"""Home Assistant services proxying every PhoneServer management endpoint."""

from __future__ import annotations

import base64
from collections.abc import Callable, Coroutine
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import uuid

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
import voluptuous as vol

from .api import encode_form, form_value
from .const import (
    ALL_SERVICES,
    ATTR_ENTRY_ID,
    DOMAIN,
    SERVICE_API_POST,
    SERVICE_AVATAR_IMAGE,
    SERVICE_AVATAR_REMOVE,
    SERVICE_BING_APPLY,
    SERVICE_DELETE_VIDEO,
    SERVICE_DELETE_WALLPAPER,
    SERVICE_HALO_VIDEO,
    SERVICE_ICON_PICK,
    SERVICE_ICON_RESET,
    SERVICE_KIDS_ALLOW,
    SERVICE_KIDS_CONFIG,
    SERVICE_KIDS_LEAVE,
    SERVICE_KIDS_QUESTIONS,
    SERVICE_KIDS_START,
    SERVICE_KIDS_UNLOCK,
    SERVICE_LAYOUT,
    SERVICE_SET_APP_NAME,
    SERVICE_SET_BOOLEAN,
    SERVICE_SET_FOLDER_NAME,
    SERVICE_SET_FOCUS_STYLE,
    SERVICE_SET_SCREENSAVER,
    SERVICE_SET_SETTING,
    SERVICE_SET_SOURCE_DEVICE,
    SERVICE_SET_SOURCE_NAME,
    SERVICE_SET_SOURCE_PIN,
    SERVICE_SET_WALLPAPER,
    SERVICE_SET_WEATHER_CITY,
    SERVICE_UPLOAD_ICON,
    SERVICE_UPLOAD_PHOTO,
    SERVICE_UPLOAD_VIDEO,
    SERVICE_UPLOAD_VIDEO_POSTER,
    SERVICE_WEATHER_AUTO,
)
from .coordinator import HaloTvDataUpdateCoordinator

FIELD_VALUE = vol.Any(str, int, float, bool)
FIELD_DICT = vol.Schema({str: FIELD_VALUE})


@dataclass(frozen=True, kw_only=True)
class EndpointSpec:
    """Declarative mapping from a service call to one PhoneServer endpoint."""

    endpoint: str
    required: tuple[str, ...] = ()
    optional: tuple[str, ...] = ()
    bool_fields: tuple[str, ...] = ()
    query_fields: tuple[str, ...] = ()
    raw_field: str | None = None
    defaults: dict[str, Any] = field(default_factory=dict)


SIMPLE_SERVICES: dict[str, EndpointSpec] = {
    SERVICE_SET_SETTING: EndpointSpec(
        endpoint="api/halo/settings",
        required=("key", "value"),
    ),
    SERVICE_SET_WALLPAPER: EndpointSpec(
        endpoint="api/wallpaper",
        required=("id",),
        optional=("review",),
    ),
    SERVICE_SET_SCREENSAVER: EndpointSpec(
        endpoint="api/screensaver", required=("mode",)
    ),
    SERVICE_SET_FOCUS_STYLE: EndpointSpec(
        endpoint="api/focus", required=("style",)
    ),
    SERVICE_SET_BOOLEAN: EndpointSpec(
        endpoint="api/setting",
        required=("key", "on"),
        bool_fields=("on",),
    ),
    SERVICE_DELETE_WALLPAPER: EndpointSpec(
        endpoint="api/delete", required=("id",)
    ),
    SERVICE_DELETE_VIDEO: EndpointSpec(
        endpoint="api/videos/delete", required=("id",)
    ),
    SERVICE_SET_WEATHER_CITY: EndpointSpec(
        endpoint="api/weather/city", required=("name",)
    ),
    SERVICE_WEATHER_AUTO: EndpointSpec(endpoint="api/weather/auto"),
    SERVICE_SET_APP_NAME: EndpointSpec(
        endpoint="api/app/name", required=("app", "name")
    ),
    SERVICE_SET_SOURCE_NAME: EndpointSpec(
        endpoint="api/source/name", required=("app", "name")
    ),
    SERVICE_SET_SOURCE_DEVICE: EndpointSpec(
        endpoint="api/source/device", required=("app", "device")
    ),
    SERVICE_SET_SOURCE_PIN: EndpointSpec(
        endpoint="api/source/pin",
        required=("id", "pinned"),
        bool_fields=("pinned",),
    ),
    SERVICE_SET_FOLDER_NAME: EndpointSpec(
        endpoint="api/folder/name", required=("id", "name")
    ),
    SERVICE_LAYOUT: EndpointSpec(
        endpoint="api/layout",
        required=("op",),
        optional=("key", "target", "folder"),
    ),
    SERVICE_ICON_PICK: EndpointSpec(
        endpoint="api/icon/pick", required=("app", "pick")
    ),
    SERVICE_ICON_RESET: EndpointSpec(
        endpoint="api/icon/reset", required=("app",)
    ),
    SERVICE_AVATAR_IMAGE: EndpointSpec(
        endpoint="api/halo/avatar",
        raw_field="content_b64",
        defaults={"content_type": "image/png"},
    ),
    SERVICE_AVATAR_REMOVE: EndpointSpec(endpoint="api/halo/avatar/remove"),
    SERVICE_UPLOAD_VIDEO: EndpointSpec(
        endpoint="api/videos/send",
        required=("name",),
        raw_field="content_b64",
        query_fields=("name",),
        defaults={"content_type": "application/octet-stream"},
    ),
    SERVICE_UPLOAD_VIDEO_POSTER: EndpointSpec(
        endpoint="api/videos/poster",
        required=("id",),
        raw_field="content_b64",
        query_fields=("id",),
        defaults={"content_type": "image/jpeg"},
    ),
    SERVICE_KIDS_ALLOW: EndpointSpec(
        endpoint="api/kids/allow", required=("minutes",)
    ),
    SERVICE_KIDS_UNLOCK: EndpointSpec(
        endpoint="api/kids/unlock", required=("pin",)
    ),
    SERVICE_KIDS_START: EndpointSpec(endpoint="api/kids/start"),
    SERVICE_KIDS_LEAVE: EndpointSpec(endpoint="api/kids/leave"),
    SERVICE_BING_APPLY: EndpointSpec(
        endpoint="api/halo/bing/apply", optional=("date", "category")
    ),
    SERVICE_HALO_VIDEO: EndpointSpec(
        endpoint="api/halo/video", optional=("id",)
    ),
}


def _coordinators(hass: HomeAssistant, entry_id: str | None) -> list[HaloTvDataUpdateCoordinator]:
    """Return the targeted TV coordinator, or all configured TVs."""
    entries: dict[str, HaloTvDataUpdateCoordinator] = hass.data.get(DOMAIN, {})
    if entry_id:
        coordinator = entries.get(entry_id)
        if coordinator is None:
            raise HomeAssistantError(f"Unknown HaloTV entry: {entry_id}")
        return [coordinator]
    return list(entries.values())


def _bool_flag(value: Any) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    return form_value(value)


def _simple_schema(spec: EndpointSpec) -> vol.Schema:
    schema: dict[Any, Any] = {vol.Optional(ATTR_ENTRY_ID): cv.string}
    for key in spec.required:
        schema[vol.Required(key)] = FIELD_VALUE
    for key in spec.optional:
        schema[vol.Optional(key)] = FIELD_VALUE
    if spec.raw_field:
        schema[vol.Required(spec.raw_field)] = cv.string
        schema[vol.Optional("content_type")] = cv.string
    return vol.Schema(schema)


def _decode_b64(value: str) -> bytes:
    try:
        return base64.b64decode(value, validate=True)
    except (ValueError, base64.binascii.Error) as err:
        raise HomeAssistantError("Invalid base64 content") from err


def _read_uploads(
    file: str | list[str] | None,
    content_b64: str | list[str] | None,
) -> list[tuple[str, bytes]]:
    """Load upload payloads from HA-host paths or base64 content."""
    uploads: list[tuple[str, bytes]] = []
    for item in file or []:
        path = Path(item)
        try:
            uploads.append((path.name, path.read_bytes()))
        except OSError as err:
            raise HomeAssistantError(f"Cannot read upload file {item}: {err}") from err
    for index, encoded in enumerate(content_b64 or []):
        uploads.append((f"upload{index}", _decode_b64(encoded)))
    if not uploads:
        raise HomeAssistantError("Provide either file or content_b64 for the upload")
    return uploads


def _multipart(files: dict[str, tuple[str, bytes]]) -> tuple[bytes, str]:
    boundary = f"----HaloTv{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for field_name, (filename, content) in files.items():
        chunks.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n".encode("utf-8")
        )
        chunks.append(content)
        chunks.append(b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


async def _handle_simple(
    hass: HomeAssistant, call: ServiceCall, spec: EndpointSpec
) -> None:
    data = {
        key: _bool_flag(value) if key in spec.bool_fields else form_value(value)
        for key, value in call.data.items()
        if key not in (ATTR_ENTRY_ID, "content_type")
        and key not in spec.query_fields
        and key != spec.raw_field
    }
    data.update(spec.defaults)
    params = {
        key: form_value(call.data[key])
        for key in spec.query_fields
        if key in call.data
    }
    raw = _decode_b64(call.data[spec.raw_field]) if spec.raw_field and spec.raw_field in call.data else None
    content_type = call.data.get("content_type") or spec.defaults.get("content_type")
    for coordinator in _coordinators(hass, call.data.get(ATTR_ENTRY_ID)):
        await coordinator.async_call(
            spec.endpoint,
            data or None,
            params=params or None,
            raw=raw,
            content_type=content_type,
        )


async def _handle_upload_photo(hass: HomeAssistant, call: ServiceCall) -> None:
    files = _read_uploads(
        call.data.get("file"), call.data.get("content_b64")
    )
    multipart = {
        f"photo{index}": (filename, content)
        for index, (filename, content) in enumerate(files)
    }
    body, content_type = _multipart(multipart)
    params = {"receipt": "1"} if call.data.get("receipt", True) else None
    for coordinator in _coordinators(hass, call.data.get(ATTR_ENTRY_ID)):
        await coordinator.async_call(
            "api/upload",
            raw=body,
            content_type=content_type,
            params=params,
        )


async def _handle_upload_icon(hass: HomeAssistant, call: ServiceCall) -> None:
    uploads = _read_uploads(
        call.data.get("file"), call.data.get("content_b64")
    )
    filename, content = uploads[0]
    body, content_type = _multipart({"file": (filename, content)})
    for coordinator in _coordinators(hass, call.data.get(ATTR_ENTRY_ID)):
        await coordinator.async_call(
            "api/icon",
            params={"app": str(call.data["app"])},
            raw=body,
            content_type=content_type,
        )


KIDS_CONFIG_BOOL_FIELDS = frozenset(
    {"enabled", "block", "startup", "editOnly", "breakRequiresQuiz"}
)


async def _handle_kids_config(hass: HomeAssistant, call: ServiceCall) -> None:
    """Send the whole family-rules bundle, matching /api/kids/config."""
    allowed = call.data.get("allowed")
    fields = {
        key: _bool_flag(value) if key in KIDS_CONFIG_BOOL_FIELDS else form_value(value)
        for key, value in call.data.items()
        if key not in (ATTR_ENTRY_ID, "allowed", "pin")
    }
    if allowed is not None:
        fields["allowed"] = (
            "\n".join(str(item) for item in allowed)
            if isinstance(allowed, (list, tuple, set))
            else str(allowed)
        )
    for coordinator in _coordinators(hass, call.data.get(ATTR_ENTRY_ID)):
        await coordinator.async_call(
            "api/kids/config",
            fields,
            pin=call.data.get("pin"),
        )


async def _handle_kids_questions(hass: HomeAssistant, call: ServiceCall) -> None:
    """Manage custom quiz banks through /api/kids/questions."""
    fields = encode_form(call.data.get("fields") or {})
    for coordinator in _coordinators(hass, call.data.get(ATTR_ENTRY_ID)):
        await coordinator.async_call("api/kids/questions", fields)


async def _handle_api_post(hass: HomeAssistant, call: ServiceCall) -> None:
    """Escape hatch for any PhoneServer POST endpoint."""
    path = str(call.data["path"]).strip().lstrip("/")
    if not path.startswith("api/"):
        raise HomeAssistantError("Service api_post only accepts paths under api/")
    fields = encode_form(call.data.get("data") or {})
    params = call.data.get("params")
    raw = _decode_b64(call.data["content_b64"]) if "content_b64" in call.data else None
    content_type = call.data.get("content_type")
    headers = call.data.get("headers")
    for coordinator in _coordinators(hass, call.data.get(ATTR_ENTRY_ID)):
        await coordinator.async_call(
            path,
            fields or None,
            pin=call.data.get("pin"),
            params=params or None,
            raw=raw,
            content_type=content_type,
            extra_headers={str(k): str(v) for k, v in (headers or {}).items()} or None,
            timeout=float(call.data.get("timeout", 10.0)),
        )


SPECIAL_SCHEMAS: dict[str, vol.Schema] = {
    SERVICE_UPLOAD_PHOTO: vol.Schema(
        {
            vol.Optional(ATTR_ENTRY_ID): cv.string,
            vol.Optional("file"): vol.Any(cv.string, [cv.string]),
            vol.Optional("content_b64"): vol.Any(cv.string, [cv.string]),
            vol.Optional("receipt", default=True): cv.boolean,
        }
    ),
    SERVICE_UPLOAD_ICON: vol.Schema(
        {
            vol.Required("app"): cv.string,
            vol.Optional(ATTR_ENTRY_ID): cv.string,
            vol.Optional("file"): cv.string,
            vol.Optional("content_b64"): cv.string,
        }
    ),
    SERVICE_KIDS_CONFIG: vol.Schema(
        {
            vol.Optional(ATTR_ENTRY_ID): cv.string,
            vol.Optional("pin"): cv.string,
            vol.Optional("kind"): vol.In(["kids", "elders"]),
            vol.Optional("enabled"): FIELD_VALUE,
            vol.Optional("block"): FIELD_VALUE,
            vol.Optional("startup"): FIELD_VALUE,
            vol.Optional("editOnly"): FIELD_VALUE,
            vol.Optional("weekday"): FIELD_VALUE,
            vol.Optional("weekend"): FIELD_VALUE,
            vol.Optional("start"): FIELD_VALUE,
            vol.Optional("end"): FIELD_VALUE,
            vol.Optional("breakEvery"): FIELD_VALUE,
            vol.Optional("breakMinutes"): FIELD_VALUE,
            vol.Optional("breakRequiresQuiz"): FIELD_VALUE,
            vol.Optional("quizDailyLimit"): FIELD_VALUE,
            vol.Optional("quizRewardMax"): FIELD_VALUE,
            vol.Optional("quizQuestionCount"): FIELD_VALUE,
            vol.Optional("quizPassCount"): FIELD_VALUE,
            vol.Optional("quizStage"): FIELD_VALUE,
            vol.Optional("quizSubject"): FIELD_VALUE,
            vol.Optional("elderReminderMinutes"): FIELD_VALUE,
            vol.Optional("allowed"): vol.Any(cv.string, [cv.string]),
            vol.Optional("desktopShortcuts"): cv.string,
        }
    ),
    SERVICE_KIDS_QUESTIONS: vol.Schema(
        {
            vol.Optional(ATTR_ENTRY_ID): cv.string,
            vol.Required("fields"): FIELD_DICT,
        }
    ),
    SERVICE_API_POST: vol.Schema(
        {
            vol.Required("path"): cv.string,
            vol.Optional(ATTR_ENTRY_ID): cv.string,
            vol.Optional("data"): FIELD_DICT,
            vol.Optional("params"): FIELD_DICT,
            vol.Optional("pin"): cv.string,
            vol.Optional("content_b64"): cv.string,
            vol.Optional("content_type"): cv.string,
            vol.Optional("headers"): FIELD_DICT,
            vol.Optional("timeout", default=10.0): vol.Coerce(float),
        }
    ),
}

SPECIAL_HANDLERS: dict[str, Callable[[HomeAssistant, ServiceCall], Coroutine[Any, Any, None]]] = {
    SERVICE_UPLOAD_PHOTO: _handle_upload_photo,
    SERVICE_UPLOAD_ICON: _handle_upload_icon,
    SERVICE_KIDS_CONFIG: _handle_kids_config,
    SERVICE_KIDS_QUESTIONS: _handle_kids_questions,
    SERVICE_API_POST: _handle_api_post,
}


def async_register_services(hass: HomeAssistant) -> None:
    """Register all HaloTV services once."""
    for name in ALL_SERVICES:
        if hass.services.has_service(DOMAIN, name):
            continue
        if name in SIMPLE_SERVICES:
            spec = SIMPLE_SERVICES[name]
            schema = _simple_schema(spec)
            handler = lambda call, s=spec: _handle_simple(hass, call, s)
        else:
            schema = SPECIAL_SCHEMAS[name]
            handler = lambda call, h=SPECIAL_HANDLERS[name]: h(hass, call)
        hass.services.async_register(DOMAIN, name, handler, schema=schema)


def async_unregister_services(hass: HomeAssistant) -> None:
    """Remove all HaloTV services when no TVs remain configured."""
    for name in ALL_SERVICES:
        if hass.services.has_service(DOMAIN, name):
            hass.services.async_remove(DOMAIN, name)
