"""Base entity for HaloTV devices."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HaloTvDataUpdateCoordinator


NAME_MAP: dict[tuple[str, str], str] = {
    ('binary_sensor', 'Auto clean idle apps'): '自动清理闲置应用已启用',
    ('binary_sensor', 'Back starts screensaver'): '返回键启动屏保已启用',
    ('binary_sensor', 'Desktop appearance locked'): '桌面外观已锁定',
    ('binary_sensor', 'Dynamic island enabled'): '灵动岛已启用',
    ('binary_sensor', 'Dynamic island music'): '灵动岛音乐已启用',
    ('binary_sensor', 'Family mode active'): '家庭模式生效中',
    ('binary_sensor', 'Family mode enabled'): '家庭模式已启用',
    ('binary_sensor', 'Flip clock seconds'): '翻页时钟显示秒',
    ('binary_sensor', 'Home Guard running'): '桌面守护运行中',
    ('binary_sensor', 'Home layout ready'): '桌面布局就绪',
    ('binary_sensor', 'Kids block other apps'): '儿童模式限制其他应用',
    ('binary_sensor', 'Kids viewing locked'): '观看已锁定',
    ('binary_sensor', 'Online video enabled'): '在线视频已启用',
    ('binary_sensor', 'Parental PIN set'): '已设置家长密码',
    ('binary_sensor', 'Screensaver clock'): '屏保时钟已启用',
    ('binary_sensor', 'Screensaver sound'): '屏保音效已启用',
    ('binary_sensor', 'Show device capacity'): '显示设备容量',
    ('binary_sensor', 'Show home date'): '桌面显示日期',
    ('binary_sensor', 'Show home time'): '桌面显示时间',
    ('binary_sensor', 'Show lunar date'): '桌面显示农历',
    ('binary_sensor', 'Show network speed'): '显示网速',
    ('binary_sensor', 'Video wallpaper enabled'): '视频壁纸已启用',
    ('binary_sensor', 'Wallpaper always moves'): '壁纸动态效果已启用',
    ('binary_sensor', 'Weather auto location'): '天气自动定位已启用',
    ('binary_sensor', 'Weather shown'): '显示天气',
    ('button', 'Allow 15 more minutes'): '加时 15 分钟',
    ('button', 'Allow 30 more minutes'): '加时 30 分钟',
    ('button', 'Allow 60 more minutes'): '加时 60 分钟',
    ('button', 'Allow for rest of day'): '放行至当日结束',
    ('button', 'Exit family mode'): '退出家庭模式',
    ('button', 'Refresh TV state'): '刷新电视状态',
    ('button', 'Remove home avatar'): '移除桌面头像',
    ('button', 'Resume family mode'): '恢复家庭模式',
    ('button', 'Unlock parental PIN'): '验证家长密码',
    ('button', 'Use TV network location'): '自动定位天气',
    ('image', 'Desktop avatar'): '桌面头像',
    ('image', 'Home preview'): '桌面预览',
    ('number', 'Bing rotation interval'): '必应壁纸轮播间隔（分钟）',
    ('number', 'Home columns'): '桌面列数',
    ('number', 'Local photo rotation interval'): '本地照片轮播间隔（分钟）',
    ('number', 'Local video rotation interval'): '本地视频轮播间隔（分钟）',
    ('number', 'Online video rotation interval'): '在线视频轮播间隔（分钟）',
    ('select', 'Focus style'): '焦点样式',
    ('select', 'Screensaver'): '屏保模式',
    ('select', 'Wallpaper'): '壁纸',
    ('select', 'aerial_quality'): 'Aerial 画质',
    ('select', 'app_name_style'): '应用名称样式',
    ('select', 'clock_hours'): '时钟制式',
    ('select', 'clock_position'): '时钟位置',
    ('select', 'clock_size_mode'): '时钟尺寸模式',
    ('select', 'clock_text_color'): '时钟文字颜色',
    ('select', 'device_capacity_position'): '设备容量位置',
    ('select', 'dock_size'): '底栏尺寸',
    ('select', 'effects'): '特效模式',
    ('select', 'flip_clock_seconds_style'): '翻页时钟秒样式',
    ('select', 'home_layout'): '桌面布局',
    ('select', 'icon_shape'): '图标形状',
    ('select', 'plate_style'): '铭牌样式',
    ('select', 'screensaver_minutes'): '屏保等待时长',
    ('select', 'settings_icon_visibility'): '设置图标显示',
    ('select', 'ui_sounds'): '界面音效',
    ('select', 'weather_display'): '天气显示样式',
    ('sensor', 'Edition'): '版别',
    ('sensor', 'Family mode'): '家庭模式',
    ('sensor', 'Focus style'): '焦点样式',
    ('sensor', 'Hidden apps'): '隐藏应用数',
    ('sensor', 'Home columns'): '桌面列数',
    ('sensor', 'Kids allowed until'): '放行截止时刻',
    ('sensor', 'Kids break length'): '单次休息时长（分钟）',
    ('sensor', 'Kids daily limit'): '每日观看上限（分钟）',
    ('sensor', 'Kids daily quiz renewals'): '答题续看次数上限',
    ('sensor', 'Kids lock reason'): '锁定原因',
    ('sensor', 'Kids quiz reward'): '答题奖励时长（分钟）',
    ('sensor', 'Kids remaining today'): '今日剩余时长（分钟）',
    ('sensor', 'Kids session length'): '单次观看时长（分钟）',
    ('sensor', 'Kids used today'): '今日已用时长（分钟）',
    ('sensor', 'Kids weekday limit'): '工作日限额（分钟）',
    ('sensor', 'Kids weekend limit'): '周末限额（分钟）',
    ('sensor', 'Screensaver'): '当前屏保',
    ('sensor', 'Version'): '电视端版本',
    ('sensor', 'Video wallpaper state'): '视频壁纸状态',
    ('sensor', 'Wallpaper'): '当前壁纸',
    ('sensor', 'Weather city'): '天气城市',
    ('sensor', 'Weather condition'): '天气状况',
    ('sensor', 'Weather temperature'): '天气温度',
    ('switch', '24-hour clock'): '24 小时制时钟',
    ('switch', '24-hour flip clock'): '翻页时钟 24 小时制',
    ('switch', 'Auto clean idle apps'): '自动清理闲置应用',
    ('switch', 'Back starts screensaver'): '返回键启动屏保',
    ('switch', 'Builtin weather effect'): '内置天气动效',
    ('switch', 'Compact dock corners'): '紧凑底栏圆角',
    ('switch', 'Compact weather'): '简洁天气',
    ('switch', 'Dim flip clock text'): '翻页时钟暗色文字',
    ('switch', 'Dynamic island'): '灵动岛',
    ('switch', 'Dynamic island music'): '灵动岛音乐',
    ('switch', 'Fit video wallpaper'): '视频壁纸铺满适配',
    ('switch', 'Flip clock seconds'): '翻页时钟显示秒数',
    ('switch', 'Light clock weight'): '时钟细体字重',
    ('switch', 'Magic effect follows shape'): '神奇图标跟随形状',
    ('switch', 'Mute video wallpaper'): '视频壁纸静音',
    ('switch', 'Peek next row'): '预览下一行',
    ('switch', 'Random local videos'): '本地视频随机播放',
    ('switch', 'Screensaver clock'): '屏保时钟',
    ('switch', 'Screensaver sound'): '屏保音效',
    ('switch', 'Show all app names'): '显示所有应用名称',
    ('switch', 'Show device capacity'): '显示设备容量',
    ('switch', 'Show home avatar'): '显示桌面头像',
    ('switch', 'Show home date'): '显示桌面日期',
    ('switch', 'Show home greeting'): '显示桌面问候语',
    ('switch', 'Show home time'): '显示桌面时间',
    ('switch', 'Show lunar date'): '显示农历日期',
    ('switch', 'Show network speed'): '显示网速',
    ('switch', 'Show weather'): '显示天气',
    ('switch', 'Single-row home'): '单行桌面',
    ('switch', 'Wallpaper always moves'): '壁纸动态效果',
}


class HaloTvEntity(CoordinatorEntity[HaloTvDataUpdateCoordinator]):
    """Common device, unique ID and naming behavior for all HaloTV entities."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: HaloTvDataUpdateCoordinator,
        key: str,
        name: str,
    ) -> None:
        super().__init__(coordinator)
        platform = self.__module__.rsplit(".", 1)[-1]
        self._attr_unique_id = f"{coordinator.client.token}_{platform}_{key}"
        self._attr_name = NAME_MAP.get((platform, name), name)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.client.token)},
            name=coordinator.config_entry.title or "HaloTV",
            manufacturer="HaloTV",
            configuration_url=coordinator.client.base_url,
        )

    @property
    def device_info(self) -> DeviceInfo:
        """Expose firmware edition and version from the TV state."""
        halo = (self.coordinator.data or {}).get("halo") or {}
        info = self._attr_device_info.as_dict() if self._attr_device_info else {}
        if halo.get("edition"):
            info["model"] = str(halo["edition"])
        if halo.get("version"):
            info["sw_version"] = str(halo["version"])
        return DeviceInfo(**info)
