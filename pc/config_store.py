import json
import os
import sys
from pathlib import Path
from typing import Any, Dict


def get_app_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def get_resource_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


DEFAULT_CONFIG: Dict[str, Any] = {
    "schema_version": 2,
    "server": {
        "port": 18191,
        "discovery_port": 18192,
        "device_name": "我的电脑",
        "auto_switch_pages": True,
        "auto_wake_device": False,
        "media_auto_apps": [],
        "weather_city": "北京",
        "notifications_enabled": True,
        "notification_privacy": False,
        "notification_duration": 6,
        "notification_ignore_apps": "",
    },
    "agents": [],
    "scrcpy": {
        "custom_dir": "",
        "last_wifi_ip": "",
        "wifi_port": 5555,
        "display_mode": "mirror",
        "resolution": "1920x1080/240",
        "max_fps": 30,
        "video_bit_rate": "8M",
        "always_on_top": False,
        "no_audio": True,
        "stay_awake": True,
    },
    "deck": {
        "cols": 6,
        "rows": 3,
        "keep_screen_on": True,
        "brightness": 85,
        "pages": [
            {
                "id": "page_bento_home",
                "name": "主仪表盘",
                "cols": 6,
                "rows": 3,
                "buttons": [
                    {
                        "id": "w_media",
                        "row": 0,
                        "col": 0,
                        "rowSpan": 2,
                        "colSpan": 2,
                        "type": "media_card",
                        "label": "媒体控制",
                        "subtitle": "点击播放 / 暂停",
                        "icon": "play",
                        "color": "#16161A",
                        "action": {"kind": "media", "value": "play_pause"},
                    },
                    {
                        "id": "w_sys_rings",
                        "row": 2,
                        "col": 0,
                        "rowSpan": 1,
                        "colSpan": 2,
                        "type": "system_rings",
                        "label": "系统监控",
                        "icon": "cpu",
                        "color": "#141417",
                        "metrics": ["cpu", "memory", "gpu", "battery"],
                    },
                    {
                        "id": "w_clock",
                        "row": 0,
                        "col": 2,
                        "rowSpan": 1,
                        "colSpan": 2,
                        "type": "clock_card",
                        "label": "时钟",
                        "icon": "clock",
                        "color": "#16161A",
                    },
                    {
                        "id": "w_vol_slider",
                        "row": 1,
                        "col": 2,
                        "rowSpan": 2,
                        "colSpan": 1,
                        "type": "volume_slider",
                        "label": "音量",
                        "icon": "volume",
                        "color": "#16161A",
                        "accent": "#3B82F6",
                    },
                    {
                        "id": "w_mute",
                        "row": 1,
                        "col": 3,
                        "rowSpan": 1,
                        "colSpan": 1,
                        "type": "action",
                        "label": "静音",
                        "icon": "volume",
                        "color": "#E5534B",
                        "action": {"kind": "media", "value": "mute"},
                    },
                    {
                        "id": "w_live",
                        "row": 2,
                        "col": 3,
                        "rowSpan": 1,
                        "colSpan": 1,
                        "type": "action",
                        "label": "播放/暂停",
                        "icon": "radio",
                        "color": "#8B5CF6",
                        "action": {"kind": "media", "value": "play_pause"},
                    },
                    {
                        "id": "w_weather",
                        "row": 0,
                        "col": 4,
                        "rowSpan": 2,
                        "colSpan": 2,
                        "type": "weather_card",
                        "label": "天气",
                        "icon": "cloud_sun",
                        "color": "#161822",
                    },
                    {
                        "id": "w_desktop",
                        "row": 2,
                        "col": 4,
                        "rowSpan": 1,
                        "colSpan": 2,
                        "type": "action",
                        "label": "显示桌面",
                        "icon": "monitor",
                        "color": "#10B981",
                        "action": {"kind": "system", "value": "show_desktop"},
                    },
                ],
            },
            {
                "id": "page_bento_tools",
                "name": "效率与媒体",
                "cols": 4,
                "rows": 2,
                "buttons": [
                    {
                        "id": "t_pomodoro",
                        "row": 0,
                        "col": 0,
                        "rowSpan": 1,
                        "colSpan": 2,
                        "type": "pomodoro_card",
                        "label": "番茄专注",
                        "icon": "timer",
                        "color": "#2B1822",
                    },
                    {
                        "id": "t_taskmgr",
                        "row": 0,
                        "col": 2,
                        "rowSpan": 1,
                        "colSpan": 1,
                        "type": "action",
                        "label": "任务管理",
                        "icon": "sliders",
                        "color": "#0EA5E9",
                        "action": {"kind": "hotkey", "value": "ctrl+shift+esc"},
                    },
                    {
                        "id": "t_prev",
                        "row": 0,
                        "col": 3,
                        "rowSpan": 1,
                        "colSpan": 1,
                        "type": "action",
                        "label": "上一曲",
                        "icon": "skip_prev",
                        "color": "#27272A",
                        "action": {"kind": "media", "value": "prev"},
                    },
                    {
                        "id": "t_ai_heat",
                        "row": 1,
                        "col": 0,
                        "rowSpan": 1,
                        "colSpan": 2,
                        "type": "agent_balance",
                        "label": "AI 活跃热力图",
                        "icon": "sparkles",
                        "color": "#131918",
                        "agentView": "heatmap_only",
                        "agentTarget": "all",
                        "agentUnit": "auto",
                        "agentRate": 1,
                        "agentLink": True,
                    },
                    {
                        "id": "t_lock",
                        "row": 1,
                        "col": 2,
                        "rowSpan": 1,
                        "colSpan": 1,
                        "type": "action",
                        "label": "锁屏",
                        "icon": "moon",
                        "color": "#3B82F6",
                        "action": {"kind": "system", "value": "lock"},
                    },
                    {
                        "id": "t_next",
                        "row": 1,
                        "col": 3,
                        "rowSpan": 1,
                        "colSpan": 1,
                        "type": "action",
                        "label": "下一曲",
                        "icon": "skip_next",
                        "color": "#27272A",
                        "action": {"kind": "media", "value": "next"},
                    },
                ],
            },
            {
                "id": "page_ai_usage",
                "name": "AI用量",
                "cols": 6,
                "rows": 3,
                "buttons": [
                    {
                        "id": "w_ai_balance",
                        "row": 0,
                        "col": 0,
                        "rowSpan": 2,
                        "colSpan": 2,
                        "type": "agent_balance",
                        "label": "AI 余额",
                        "icon": "sparkles",
                        "color": "#151821",
                        "agentView": "balance_only",
                        "agentTarget": "all",
                        "agentUnit": "auto",
                        "agentRate": 1,
                        "agentLink": True,
                    },
                    {
                        "id": "w_ai_heatmap",
                        "row": 0,
                        "col": 2,
                        "rowSpan": 2,
                        "colSpan": 4,
                        "type": "agent_balance",
                        "label": "AI 活跃热力图",
                        "icon": "sparkles",
                        "color": "#131918",
                        "agentView": "heatmap_only",
                        "agentTarget": "all",
                        "agentUnit": "auto",
                        "agentRate": 1,
                        "agentLink": True,
                    },
                    {
                        "id": "w_ai_chart",
                        "row": 2,
                        "col": 0,
                        "rowSpan": 1,
                        "colSpan": 6,
                        "type": "agent_balance",
                        "label": "AI 用量曲线",
                        "icon": "activity",
                        "color": "#141824",
                        "agentView": "chart_only",
                        "agentTarget": "all",
                        "agentUnit": "auto",
                        "agentRate": 1,
                        "agentLink": True,
                    },
                ],
            },
        ],
    },
}


class ConfigStore:
    def __init__(self, path: Path | None = None):
        self.path = path or (get_app_base_dir() / "config.json")
        self.data: Dict[str, Any] = self._load()

    def _deep_merge(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        result = json.loads(json.dumps(base))
        for k, v in override.items():
            if isinstance(v, dict) and isinstance(result.get(k), dict):
                result[k] = self._deep_merge(result[k], v)
            else:
                result[k] = v
        return result

    def _load(self) -> Dict[str, Any]:
        if self.path.exists():
            try:
                with self.path.open("r", encoding="utf-8") as f:
                    loaded = json.load(f)
                # Upgrade legacy v1 4x2 config to v2 Bento layout while preserving server/scrcpy settings
                if loaded.get("schema_version", 1) < 2:
                    upgraded = json.loads(json.dumps(DEFAULT_CONFIG))
                    if isinstance(loaded.get("server"), dict):
                        upgraded["server"] = self._deep_merge(upgraded["server"], loaded["server"])
                    if isinstance(loaded.get("scrcpy"), dict):
                        upgraded["scrcpy"] = self._deep_merge(upgraded["scrcpy"], loaded["scrcpy"])
                    self.save(upgraded)
                    return upgraded
                merged = self._deep_merge(DEFAULT_CONFIG, loaded)
                pages = merged.get("deck", {}).get("pages", [])
                changed = False
                if isinstance(pages, list):
                    # Migrate standalone lyrics page back to overlay + server.media_auto_apps
                    kept = []
                    migrated_media_apps = list(merged.get("server", {}).get("media_auto_apps") or [])
                    for p in pages:
                        if p.get("mode") == "lyrics" or p.get("id") == "page_lyrics":
                            changed = True
                            for b in (p.get("bind_apps") or []):
                                if b and b not in migrated_media_apps:
                                    migrated_media_apps.append(b)
                        else:
                            kept.append(p)
                    if changed:
                        merged["deck"]["pages"] = kept or json.loads(json.dumps(DEFAULT_CONFIG["deck"]["pages"]))
                        merged["server"]["media_auto_apps"] = migrated_media_apps
                    # Ensure per-page cols/rows: home & AI usage stay 6x3, non-home app pages upgrade to 4x2
                    for p in merged["deck"]["pages"]:
                        if not p.get("cols") or not p.get("rows"):
                            if p.get("id") in ("page_bento_home", "page_ai_usage"):
                                p["cols"] = 6
                                p["rows"] = 3
                            else:
                                p["cols"] = 4
                                p["rows"] = 2
                                # Re-pack existing buttons cleanly into 4x2 grid without losing user apps
                                occ = [[False] * 4 for _ in range(2)]
                                new_btns = []
                                for b in (p.get("buttons") or []):
                                    b = dict(b)
                                    if b.get("type", "action") == "action":
                                        b["rowSpan"] = 1
                                        b["colSpan"] = 1
                                    else:
                                        b["rowSpan"] = min(2, max(1, int(b.get("rowSpan", 1))))
                                        b["colSpan"] = min(4, max(1, int(b.get("colSpan", 1))))
                                    rs, cs = b["rowSpan"], b["colSpan"]
                                    placed = False
                                    for rr in range(0, 2 - rs + 1):
                                        for cc in range(0, 4 - cs + 1):
                                            if all(not occ[rr + dr][cc + dc] for dr in range(rs) for dc in range(cs)):
                                                for dr in range(rs):
                                                    for dc in range(cs):
                                                        occ[rr + dr][cc + dc] = True
                                                b["row"] = rr
                                                b["col"] = cc
                                                placed = True
                                                break
                                        if placed:
                                            break
                                    if placed:
                                        new_btns.append(b)
                                p["buttons"] = new_btns
                            changed = True
                    if changed:
                        self.save(merged)
                return merged
            except Exception:
                pass
        data = json.loads(json.dumps(DEFAULT_CONFIG))
        self.save(data)
        return data

    def save(self, new_data: Dict[str, Any] | None = None) -> Dict[str, Any]:
        if new_data is not None:
            new_data["schema_version"] = 2
            self.data = new_data
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)
        return self.data

    def find_button(self, button_id: str) -> Dict[str, Any] | None:
        for page in self.data.get("deck", {}).get("pages", []):
            for btn in page.get("buttons", []):
                if btn.get("id") == button_id:
                    return btn
        return None
