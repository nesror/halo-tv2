# HaloTV Home Assistant 集成 1.0.0

标准 Home Assistant 自定义集成，支持通过 HACS 添加，代理 HaloTV 手机管理网页的全部局域网 HTTP 能力，无需手机常驻在线、无需改动电视 APK。

## 安装

- **HACS（推荐）**：HACS → 集成 → 右上角「⋮ → 自定义存储库」→ 输入 `https://github.com/nesror/halo-tv2`（类别选「集成」）→ 下载 **HaloTV** → 重启 HA。
- **手动**：将 `custom_components/halotv/` 复制到 HA 配置目录后重启 HA。

然后在 HA「设置 → 设备与服务 → 添加集成 → HaloTV」中填入电视「设置 → 手机扫码设置」二维码下方的完整地址（含 token），按需填写家长密码。

详见 [中文接入指南](../HOME_ASSISTANT.md) · [English guide](../HOME_ASSISTANT.en.md)。

## 主要功能

- **实体**：22 个传感器（含今日已用/上限/剩余分钟、锁定原因、放行截止时刻、答题续看参数）、25 个二进制传感器、30 个开关、20 个选择器、5 个数值、10 个按钮、2 个图片实体，以及脱敏诊断下载。
- **服务**：32 个服务覆盖 `PhoneServer` 的全部管理接口，含儿童/长辈模式规则与临时加时、壁纸与屏保、桌面布局与图标、应用/信号源/文件夹命名、天气城市、头像与素材上传、诊断摘要，并提供 `halotv.api_post` 通用入口。
- **鉴权**：家长操作通过 `X-Aerial-Pin` 请求头传递家长密码；写入后立即以电视返回的完整状态刷新实体。

## 边界

不覆盖手机助手通过 ADB 直连电视完成的 APK 安装、无线调试配对、桌面守护授权、默认桌面设置与恢复原厂桌面；电视离开 HaloTV 前台时接口不可用，实体自动恢复为不可用并在返回后重连。

## 校验

- 12 项独立单元测试全部通过（`python3 -m unittest discover -s tests -p 'test_halotv.py'`）。
- HACS 校验工作流（`.github/workflows/hacs.yml`）随 push/PR 自动运行。
