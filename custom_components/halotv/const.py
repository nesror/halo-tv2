"""Constants for the HaloTV integration."""

from __future__ import annotations

DOMAIN = "halotv"

# The TV's PhoneServer listens on 8790..8799 at http://<tv-ip>:<port>/<token>/
DEFAULT_PORT = 8790
PORT_RANGE = range(8790, 8800)
HEADER_PIN = "X-Aerial-Pin"

CONF_URL = "url"
CONF_PIN = "pin"
CONF_NAME = "name"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_SCAN_INTERVAL = 30
MIN_SCAN_INTERVAL = 5
DEFAULT_TIMEOUT = 10.0

PLATFORMS = (
    "binary_sensor",
    "button",
    "image",
    "media_player",
    "number",
    "select",
    "sensor",
    "switch",
)

# Service names (see services.yaml for the field schemas)
SERVICE_SET_SETTING = "set_setting"
SERVICE_SET_WALLPAPER = "set_wallpaper"
SERVICE_SET_SCREENSAVER = "set_screensaver"
SERVICE_SET_FOCUS_STYLE = "set_focus_style"
SERVICE_SET_BOOLEAN = "set_boolean"
SERVICE_DELETE_WALLPAPER = "delete_wallpaper"
SERVICE_DELETE_VIDEO = "delete_video"
SERVICE_SET_WEATHER_CITY = "set_weather_city"
SERVICE_WEATHER_AUTO = "weather_auto"
SERVICE_SET_APP_NAME = "set_app_name"
SERVICE_SET_SOURCE_NAME = "set_source_name"
SERVICE_SET_SOURCE_DEVICE = "set_source_device"
SERVICE_SET_SOURCE_PIN = "set_source_pin"
SERVICE_SET_FOLDER_NAME = "set_folder_name"
SERVICE_LAYOUT = "layout"
SERVICE_ICON_PICK = "icon_pick"
SERVICE_ICON_RESET = "icon_reset"
SERVICE_AVATAR_IMAGE = "avatar_image"
SERVICE_AVATAR_REMOVE = "avatar_remove"
SERVICE_UPLOAD_PHOTO = "upload_photo"
SERVICE_UPLOAD_ICON = "upload_icon"
SERVICE_UPLOAD_VIDEO = "upload_video"
SERVICE_UPLOAD_VIDEO_POSTER = "upload_video_poster"
SERVICE_KIDS_ALLOW = "kids_allow"
SERVICE_KIDS_UNLOCK = "kids_unlock"
SERVICE_KIDS_START = "kids_start"
SERVICE_KIDS_LEAVE = "kids_leave"
SERVICE_KIDS_CONFIG = "kids_config"
SERVICE_KIDS_QUESTIONS = "kids_questions"
SERVICE_BING_APPLY = "bing_apply"
SERVICE_HALO_VIDEO = "halo_video"
SERVICE_API_POST = "api_post"

ALL_SERVICES = (
    SERVICE_SET_SETTING,
    SERVICE_SET_WALLPAPER,
    SERVICE_SET_SCREENSAVER,
    SERVICE_SET_FOCUS_STYLE,
    SERVICE_SET_BOOLEAN,
    SERVICE_DELETE_WALLPAPER,
    SERVICE_DELETE_VIDEO,
    SERVICE_SET_WEATHER_CITY,
    SERVICE_WEATHER_AUTO,
    SERVICE_SET_APP_NAME,
    SERVICE_SET_SOURCE_NAME,
    SERVICE_SET_SOURCE_DEVICE,
    SERVICE_SET_SOURCE_PIN,
    SERVICE_SET_FOLDER_NAME,
    SERVICE_LAYOUT,
    SERVICE_ICON_PICK,
    SERVICE_ICON_RESET,
    SERVICE_AVATAR_IMAGE,
    SERVICE_AVATAR_REMOVE,
    SERVICE_UPLOAD_PHOTO,
    SERVICE_UPLOAD_ICON,
    SERVICE_UPLOAD_VIDEO,
    SERVICE_UPLOAD_VIDEO_POSTER,
    SERVICE_KIDS_ALLOW,
    SERVICE_KIDS_UNLOCK,
    SERVICE_KIDS_START,
    SERVICE_KIDS_LEAVE,
    SERVICE_KIDS_CONFIG,
    SERVICE_KIDS_QUESTIONS,
    SERVICE_BING_APPLY,
    SERVICE_HALO_VIDEO,
    SERVICE_API_POST,
)

ATTR_ENTRY_ID = "entry_id"
