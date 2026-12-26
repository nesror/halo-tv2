# Home Assistant integration for HaloTV

The standard custom integration in `custom_components/halotv/` lets Home Assistant proxy the entire LAN management API of the HaloTV phone web page. No phone needs to stay online, and the TV APK does not need to be modified.

## Architecture and scope

```
Home Assistant ──LAN HTTP──> HaloTV PhoneServer (ports 8790-8799)
   ├─ Entities: poll /api/state (30 s by default)
   ├─ Services: POST /api/... (same endpoints as the phone page)
   └─ Parent commands: X-Aerial-Pin header
```

- **Covered**: kids/elders mode and viewing-time limits, wallpaper and screensaver, home layout and icons, app/input/folder naming, weather city, avatar and media uploads, diagnostics summary — i.e. every HTTP endpoint of the phone management page.
- **Not covered**: ADB installation, wireless debugging pairing, Home Guard permissions, default launcher selection and factory-launcher restore performed by the mobile assistant directly over ADB.
- **Requirements**: HaloTV running on the TV (PhoneServer starts with HaloTV and listens on 8790–8799); HA and the TV on the same LAN. No extra Python packages are required.

## Installation

### Add via HACS (recommended)

1. Open [HACS custom repository](https://my.home-assistant.io/redirect/hacs_repository/?owner=nesror&repository=halo-tv2&category=integration) in Home Assistant and choose **⋮ → Custom repositories**.
2. Enter `https://github.com/nesror/halo-tv2` and select **Integration** as the category.
3. Find **HaloTV** in the HACS integration list, click **Download**, and restart Home Assistant when prompted.
4. Continue with the configuration steps below.

> This repository provides `hacs.json`, brand icons and a HACS validation workflow. No GitHub Release is published yet, so HACS tracks the default branch; when releases are published, the tag version must match `version` in `manifest.json`.

### Manual installation

1. Copy `custom_components/halotv/` from this repository into `<HA config>/custom_components/halotv/`.
2. Restart Home Assistant.

### Configuration

1. On the TV open **Settings → Phone QR Setup** and note the full URL below the QR code, e.g. `http://192.168.1.20:8790/a1b2c3d4/`. The token in the path is the TV's access credential.
2. In HA go to **Settings → Devices & services → Add integration → HaloTV** and enter the URL. Enter the parental PIN too if you want HA to execute parent actions (extra viewing time, rule changes, unlocking).
3. Use **Options** to change the polling interval (≥5 s), URL or PIN. If the token or PIN changes, complete the reauthentication flow.

> The parental PIN is stored in the HA config entry and sent in the `X-Aerial-Pin` header. Use HTTPS and encrypted backups for HA to protect it in transit and at rest.

## Entities

| Platform | Description |
| --- | --- |
| `sensor` | Kids used/limit/remaining minutes, lock reason, allowance expiry, weekday/weekend limits, session and break lengths, quiz renewals and reward, wallpaper, screensaver, focus style, weather city/temperature, hidden app count, version/edition |
| `binary_sensor` | Family mode enabled/active/locked, parental PIN set, Home Guard running, desktop appearance locked, weather/clock/island/video settings |
| `switch` | 30 boolean settings written to `/api/halo/settings` |
| `select` | Wallpaper (dynamic from the TV's list), screensaver mode, focus style, plus 17 enum settings |
| `number` | Bing/online-video/local-photo/local-video rotation intervals and home columns |
| `button` | Resume/exit family mode, unlock PIN, allow 15/30/60 minutes or the rest of the day, auto weather location, remove avatar, refresh |
| `image` | TV home preview and desktop avatar |

Standard HA **Download diagnostics** is supported with URL, token and PIN redacted.

## Services

All 32 services accept an optional `entry_id` to target one TV; when omitted they apply to every configured HaloTV. After each write the integration immediately refreshes entities from the state returned by the TV.

Key services (full field definitions in `custom_components/halotv/services.yaml`):

| Service | Endpoint | Key fields |
| --- | --- | --- |
| `halotv.set_setting` | `/api/halo/settings` | `key`, `value` |
| `halotv.set_wallpaper` / `set_screensaver` / `set_focus_style` | `/api/wallpaper`, `/api/screensaver`, `/api/focus` | `id` / `mode` / `style` |
| `halotv.set_boolean` | `/api/setting` | `key`, `on` |
| `halotv.set_weather_city` / `weather_auto` | `/api/weather/city`, `/api/weather/auto` | `name` |
| `halotv.layout` | `/api/layout` | `op`, `key`, `target`, `folder` |
| `halotv.set_app_name` / `set_source_name` / `set_folder_name` | `/api/app/name`, `/api/source/name`, `/api/folder/name` | `app` / `id`, `name` |
| `halotv.upload_photo` / `upload_icon` / `upload_video` | `/api/upload`, `/api/icon`, `/api/videos/send` | `file` or `content_b64`, `app` / `name` |
| `halotv.kids_allow` | `/api/kids/allow` | `minutes` (0 = rest of day) |
| `halotv.kids_unlock` / `kids_start` / `kids_leave` | `/api/kids/*` | `pin` |
| `halotv.kids_config` | `/api/kids/config` | complete rules bundle (PIN protected) |
| `halotv.kids_questions` | `/api/kids/questions` | `fields` |
| `halotv.api_post` | any `api/...` | `path`, `data`, `params`, `pin`, `content_b64`, `headers`, `timeout` |

### Example: weekday viewing rules

```yaml
automation:
  - alias: "HaloTV weekday rules"
    trigger:
      - platform: time
        at: "17:30:00"
    condition:
      - condition: time
        weekday: [mon, tue, wed, thu, fri]
    action:
      - service: halotv.kids_config
        data:
          kind: kids
          enabled: true
          weekday: 60
          weekend: 120
          start: 960          # 16:00
          end: 1290           # 21:30; 0 = no cutoff
          breakEvery: 30
          breakMinutes: 5
          breakRequiresQuiz: false
          quizDailyLimit: 3
          allowed:
            - "com.example.kidsapp"
```

## Security and limitations

- The TV token is a bearer credential; avoid exposing it in shared logs or configs. Diagnostics downloads are redacted.
- Parent commands require `X-Aerial-Pin`; five consecutive wrong PINs trigger a one-minute cooldown on the TV.
- Binary uploads use base64 content and are held in HA memory; large videos should be uploaded from the phone page instead.
- PhoneServer only serves while HaloTV is active on the TV; entities become unavailable when the TV leaves HaloTV and recover automatically.

## Development tests

Run the standalone unit tests (no Home Assistant installation needed):

```sh
python3 -m unittest discover -s tests -p 'test_halotv.py'
```
