# Home Assistant 接入 HaloTV

[English](HOME_ASSISTANT.en.md)

本目录提供标准 Home Assistant 自定义集成 `custom_components/halotv/`，让 HA 直接代理「HaloTV 手机助手 → 管理 HaloTV」网页的全部局域网管理能力。无需改动电视 APK，也不依赖手机常驻在线。

## 架构与边界

```
Home Assistant ──HTTP(局域网)──> 电视 HaloTV PhoneServer (8790-8799)
   ├─ 实体：状态轮询 /api/state（默认 30 秒）
   ├─ 服务：POST /api/...（复用手机设置页同一套接口）
   └─ 家长操作：X-Aerial-Pin 请求头
```

- **覆盖范围**：手机管理网页的全部 HTTP 接口——儿童/长辈模式与时长控制、壁纸与屏保、桌面布局与图标、应用/信号源/文件夹命名、天气城市、头像与素材上传、诊断摘要。
- **不覆盖**：手机助手「安装与调试」中的 ADB 安装、无线调试配对、桌面守护权限、默认桌面设置与恢复原厂桌面。这些能力由手机通过 ADB 直连电视，不经过 `PhoneServer` 的 HTTP API。
- **前提**：电视运行 HaloTV 且处于前台（PhoneServer 随 HaloTV 启动，监听 8790–8799）；HA 与电视在同一局域网。

## 安装

### 通过 HACS 添加（推荐）

1. 在 Home Assistant 打开 [HACS 自定义存储库](https://my.home-assistant.io/redirect/hacs_repository/?owner=nesror&repository=halo-tv2&category=integration)，点右上角「⋮ → 自定义存储库」。
2. 输入 `https://github.com/nesror/halo-tv2`，类别选择「集成」，添加。
3. 在 HACS 集成列表中找到 **HaloTV**，点「下载」，按提示重启 Home Assistant。
4. 重启后按下方「配置」步骤添加集成。

> 仓库已提供 `hacs.json`、品牌图标与 HACS 校验工作流。当前未发布 GitHub Release，HACS 会跟踪默认分支；后续发布 Release 时，标签版本需与 `manifest.json` 中的 `version` 保持一致。

### 手动安装

1. 将仓库中的 `custom_components/halotv/` 整个目录复制到 HA 配置目录的 `custom_components/halotv/`。
2. 重启 Home Assistant。

### 配置

1. 在电视进入「设置 → 手机扫码设置」，记下二维码下方的完整地址，形如 `http://192.168.1.20:8790/a1b2c3d4/`；其中路径令牌是电视随机生成的访问凭据。
2. HA →「设置 → 设备与服务 → 添加集成 → 搜索 HaloTV」，填入该地址；如需在 HA 中执行家长操作（加时、修改规则、解锁），同时填写家长密码。
3. 可在「选项」中调整轮询间隔（≥5 秒）、地址与家长密码。令牌变化或密码变更后若触发重新认证，按提示更新即可。

> 家长密码仅保存在 HA 配置条目中，以 `X-Aerial-Pin` 请求头发送；启用 HA 的 HTTPS 与备份加密可避免内网明文传输风险。

## 实体

| 平台 | 说明 |
|---|---|
| `sensor` | 今日已用/上限/剩余分钟、锁定原因、放行截止时刻、工作日/周末限额、单次时长与休息时长、答题续看次数与奖励、当前壁纸、屏保、焦点样式、天气城市与温度、隐藏应用数、版本与版别 |
| `binary_sensor` | 家庭模式启用/生效/锁定、家长密码已设、桌面守护运行、桌面外观锁定、天气/时钟/灵动岛/动态壁纸等开关状态 |
| `switch` | 30 项常规布尔设置（天气、时钟、屏保、灵动岛、桌面外观等），写入 `/api/halo/settings` |
| `select` | 壁纸（动态读取电视壁纸列表）、屏保模式、焦点样式，以及 17 项枚举设置（轮播间隔选项、布局、图标形状、字体样式、音效、画质等） |
| `number` | 必应/在线视频/本地照片/本地视频轮播分钟数、桌面列数 |
| `button` | 恢复/退出家庭模式、验证家长密码、加时 15/30/60 分钟、放行至当日结束、自动定位天气、移除头像、立即刷新 |
| `image` | 电视桌面预览 `/api/halo/home-preview.jpg`、桌面头像 `/api/halo/avatar` |

诊断：支持 HA 标准「下载诊断」，自动脱敏地址、令牌与家长密码。

## 服务

所有服务均支持可选 `entry_id` 指定某台电视；省略时作用于全部已配置的 HaloTV。每次写入后集成会立即用电视返回的完整状态刷新实体，无需等待下一次轮询。

| 服务 | 对应接口 | 主要字段 |
|---|---|---|
| `halotv.set_setting` | `/api/halo/settings` | `key`, `value` |
| `halotv.set_wallpaper` | `/api/wallpaper` | `id`, `review` |
| `halotv.set_screensaver` | `/api/screensaver` | `mode` |
| `halotv.set_focus_style` | `/api/focus` | `style` |
| `halotv.set_boolean` | `/api/setting` | `key`, `on` |
| `halotv.delete_wallpaper` / `delete_video` | `/api/delete`, `/api/videos/delete` | `id` |
| `halotv.set_weather_city` / `weather_auto` | `/api/weather/city`, `/api/weather/auto` | `name` |
| `halotv.set_app_name` / `set_source_name` / `set_source_device` | `/api/app/name`, `/api/source/name`, `/api/source/device` | `app`, `name` / `device` |
| `halotv.set_source_pin` / `set_folder_name` | `/api/source/pin`, `/api/folder/name` | `id`, `pinned` / `name` |
| `halotv.layout` | `/api/layout` | `op`, `key`, `target`, `folder` |
| `halotv.icon_pick` / `icon_reset` | `/api/icon/pick`, `/api/icon/reset` | `app`, `pick` |
| `halotv.avatar_image` / `avatar_remove` | `/api/halo/avatar`, `/api/halo/avatar/remove` | `content_b64` |
| `halotv.upload_photo` / `upload_icon` | `/api/upload`, `/api/icon` | `file` 或 `content_b64`, `app` |
| `halotv.upload_video` / `upload_video_poster` | `/api/videos/send`, `/api/videos/poster` | `name` / `id`, `content_b64` |
| `halotv.kids_allow` | `/api/kids/allow` | `minutes`（0 表示放行到当日结束） |
| `halotv.kids_unlock` / `kids_start` / `kids_leave` | `/api/kids/*` | `pin` |
| `halotv.kids_config` | `/api/kids/config` | 完整规则集，见下例 |
| `halotv.kids_questions` | `/api/kids/questions` | `fields` 字典 |
| `halotv.bing_apply` / `halo_video` | `/api/halo/bing/apply`, `/api/halo/video` | `date`, `category` / `id` |
| `halotv.api_post` | 任意 `api/...` | `path`, `data`, `params`, `pin`, `content_b64`, `headers`, `timeout` |

### 自动化示例：放学后按工作日设置时长规则

```yaml
automation:
  - alias: "HaloTV 工作日观看规则"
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
          end: 1290           # 21:30；0 表示不限时段
          breakEvery: 30      # 单次时长
          breakMinutes: 5     # 强制休息 5 分钟
          breakRequiresQuiz: false
          quizDailyLimit: 3
          allowed:
            - "com.example.kidsapp"
```

### 自动化示例：睡前提醒并临时加时

```yaml
automation:
  - alias: "HaloTV 临时加时 15 分钟"
    trigger:
      - platform: state
        entity_id: sensor.halotv_kids_remaining_minutes
        to: "0"
    action:
      - service: halotv.kids_allow
        data:
          minutes: 15
```

> `kids_config` 与手机端一致，需要完整规则集且受家长密码保护；修改时间规则会立即清除旧的临时放行与答题奖励。服务被拒绝时集成会抛出明确错误（`kidsLocked` / `desktopLocked`）。

## 安全与限制

- 电视端令牌是访问凭据，请勿公开 HA 配置或包含令牌的日志；诊断下载已脱敏。
- 写入型家长接口依赖 `X-Aerial-Pin`；连续输错 5 次密码会被电视限流 1 分钟。
- `upload_video` / `avatar_image` 等二进制接口需要 base64 内容，较大的视频文件会占用 HA 内存，建议仅上传小体积素材，或直接用手机网页上传大视频。
- 电视进入屏保或 HaloTV 退出后 PhoneServer 不再提供接口，此时实体会标记为不可用，恢复后自动重连。

## 开发与测试

无需安装 Home Assistant 即可运行独立单元测试，验证 API 客户端、服务映射、布尔编码与实体唯一性：

```sh
python3 -m unittest discover -s tests -p 'test_halotv.py'
```
