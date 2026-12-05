from __future__ import annotations

import os
import re
import sqlite3
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# Friendly display name + brand accent color + short badge glyph
APP_PROFILES: List[Tuple[str, str, str, str]] = [
    ("wechat", "微信", "#07C160", "微"),
    ("weixin", "微信", "#07C160", "微"),
    ("微信", "微信", "#07C160", "微"),
    ("tencent.qq", "QQ", "#12B7F5", "Q"),
    ("qqnt", "QQ", "#12B7F5", "Q"),
    ("qq", "QQ", "#12B7F5", "Q"),
    ("feishu", "飞书", "#3370FF", "飞"),
    ("lark", "飞书", "#3370FF", "飞"),
    ("飞书", "飞书", "#3370FF", "飞"),
    ("dingtalk", "钉钉", "#0089FF", "钉"),
    ("钉钉", "钉钉", "#0089FF", "钉"),
    ("wecom", "企业微信", "#2B7BFB", "企"),
    ("wxwork", "企业微信", "#2B7BFB", "企"),
    ("企业微信", "企业微信", "#2B7BFB", "企"),
    ("telegram", "Telegram", "#26A5E4", "TG"),
    ("discord", "Discord", "#5865F2", "DC"),
    ("slack", "Slack", "#E01E5A", "SL"),
    ("teams", "Teams", "#6264A7", "TM"),
    ("outlook", "Outlook", "#0078D4", "邮"),
    ("mail", "邮件", "#0078D4", "邮"),
    ("steam", "Steam", "#1B9CFC", "ST"),
    ("msedge", "Edge", "#0EA5E9", "E"),
    ("chrome", "Chrome", "#F59E0B", "C"),
    ("cloudmusic", "网易云音乐", "#E11D48", "乐"),
    ("qqmusic", "QQ音乐", "#22C55E", "乐"),
    ("bilibili", "哔哩哔哩", "#FB7299", "B"),
    ("antigravity", "Antigravity", "#818CF8", "AG"),
    ("code", "VS Code", "#007ACC", "VS"),
]


def _resolve_app_profile(primary_id: str, display_name: str) -> Tuple[str, str, str]:
    raw_combined = f"{display_name} {primary_id}".lower()
    for kw, friendly, color, badge in APP_PROFILES:
        if kw in raw_combined:
            return friendly, color, badge

    # Clean fallback name
    name = (display_name or "").strip()
    if not name:
        pid = (primary_id or "").strip()
        # Strip common prefixes/suffixes
        pid = re.sub(r"^electron\.app\.", "", pid, flags=re.IGNORECASE)
        if "!" in pid:
            pid = pid.split("!")[-1]
        if "\\" in pid:
            pid = pid.split("\\")[-1]
        if pid.lower().endswith(".exe"):
            pid = pid[:-4]
        if pid.startswith("{") and pid.endswith("}"):
            pid = "系统通知"
        name = pid or "系统通知"
    badge = name[0].upper() if name else "通"
    return name[:18], "#38BDF8", badge


def _parse_toast_xml(payload: Any) -> Tuple[str, str]:
    if not payload:
        return "", ""
    if isinstance(payload, bytes):
        try:
            text_xml = payload.decode("utf-8", errors="ignore")
        except Exception:
            return "", ""
    else:
        text_xml = str(payload)

    text_xml = text_xml.strip("\x00 \r\n\t")
    if not text_xml:
        return "", ""

    texts: List[str] = []
    try:
        root = ET.fromstring(text_xml)
        for elem in root.iter():
            tag = elem.tag.split("}")[-1].lower()
            if tag == "text":
                t = (elem.text or "").strip()
                if t:
                    texts.append(t)
    except Exception:
        # Regex fallback if XML has weird characters
        for m in re.findall(r"<text[^>]*>(.*?)</text>", text_xml, flags=re.DOTALL | re.IGNORECASE):
            cleaned = re.sub(r"<[^>]+>", "", m).strip()
            if cleaned:
                texts.append(cleaned)

    if not texts:
        return "", ""
    if len(texts) == 1:
        return texts[0][:80], ""
    title = texts[0][:80]
    body = " ".join(texts[1:])[:200]
    return title, body


class WindowsNotificationTracker:
    """
    Lightweight, zero-admin Windows 10/11 native Toast notification watcher.
    Reads %LOCALAPPDATA%\\Microsoft\\Windows\\Notifications\\wpndatabase.db in read-only mode
    only when the DB or WAL file changes.
    """

    def __init__(self):
        self.db_path = Path(
            os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Notifications\wpndatabase.db")
        )
        self.wal_path = Path(str(self.db_path) + "-wal")
        self._last_sig: Tuple[float, int, float, int] = (0.0, 0, 0.0, 0)
        self._seen_ids: set[int] = set()
        self._last_arrival: int = 0
        self._initialized: bool = False
        self.recent: List[Dict[str, Any]] = []
        self._test_seq: int = 0

    def _file_sig(self) -> Tuple[float, int, float, int]:
        try:
            st1 = self.db_path.stat()
            m1, s1 = st1.st_mtime, st1.st_size
        except Exception:
            m1, s1 = 0.0, 0
        try:
            st2 = self.wal_path.stat()
            m2, s2 = st2.st_mtime, st2.st_size
        except Exception:
            m2, s2 = 0.0, 0
        return (m1, s1, m2, s2)

    def _open_ro(self) -> Optional[sqlite3.Connection]:
        if not self.db_path.exists():
            return None
        try:
            uri = f"file:{self.db_path.as_posix()}?mode=ro"
            return sqlite3.connect(uri, uri=True, timeout=1.5)
        except Exception:
            return None

    def _query_recent_rows(self, limit: int = 25) -> List[Tuple[int, str, str, Any, int]]:
        con = self._open_ro()
        if not con:
            return []
        try:
            cur = con.cursor()
            rows = cur.execute(
                """
                SELECT n.Id,
                       COALESCE(h.PrimaryId, ''),
                       COALESCE((
                           SELECT a.AssetValue FROM HandlerAssets a
                           WHERE a.HandlerId = n.HandlerId AND a.AssetKey = 'DisplayName'
                           LIMIT 1
                       ), ''),
                       n.Payload,
                       COALESCE(n.ArrivalTime, 0)
                FROM Notification n
                LEFT JOIN NotificationHandler h ON n.HandlerId = h.RecordId
                WHERE n.Type = 'toast'
                ORDER BY n.ArrivalTime DESC, n.Id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return rows
        except Exception:
            return []
        finally:
            try:
                con.close()
            except Exception:
                pass

    def poll_new(self, config: Dict[str, Any]) -> List[Dict[str, Any]]:
        srv = config.get("server", {})
        if not srv.get("notifications_enabled", True):
            return []

        if not self._initialized:
            self._last_sig = self._file_sig()
            rows = self._query_recent_rows(50)
            for rid, _pid, _dn, _payload, arrival in rows:
                self._seen_ids.add(int(rid))
                if int(arrival) > self._last_arrival:
                    self._last_arrival = int(arrival)
            self._initialized = True
            return []

        sig = self._file_sig()
        if sig == self._last_sig:
            return []
        self._last_sig = sig

        rows = self._query_recent_rows(20)
        if not rows:
            return []

        privacy = bool(srv.get("notification_privacy", False))
        duration = max(3, min(15, int(srv.get("notification_duration", 6) or 6)))
        ignore_raw = str(srv.get("notification_ignore_apps", "") or "")
        ignore_kws = [x.strip().lower() for x in ignore_raw.replace("，", ",").split(",") if x.strip()]

        fresh: List[Dict[str, Any]] = []
        # Process oldest-first among newly arrived items
        for rid, primary_id, display_name, payload, arrival in reversed(rows):
            rid_int = int(rid)
            arr_int = int(arrival)
            if rid_int in self._seen_ids:
                continue
            self._seen_ids.add(rid_int)
            if arr_int and self._last_arrival and arr_int < self._last_arrival:
                continue
            if arr_int > self._last_arrival:
                self._last_arrival = arr_int

            title, body = _parse_toast_xml(payload)
            if not title and not body:
                continue

            app_name, color, badge = _resolve_app_profile(primary_id, display_name)
            haystack = f"{app_name} {primary_id} {display_name} {title}".lower()
            if any(kw in haystack for kw in ignore_kws):
                continue

            if privacy:
                title = f"{app_name} 新消息"
                body = "已开启隐私保护模式，请在电脑上查看内容"

            item = {
                "type": "notification",
                "id": f"win_{rid_int}_{int(time.time())}",
                "app": app_name,
                "badge": badge,
                "color": color,
                "title": title,
                "body": body,
                "time": datetime.now().strftime("%H:%M"),
                "duration": duration,
            }
            fresh.append(item)
            self.recent.insert(0, item)
            if len(self.recent) > 12:
                self.recent = self.recent[:12]

        # Keep seen set bounded
        if len(self._seen_ids) > 500:
            self._seen_ids = set(list(self._seen_ids)[-300:])

        return fresh

    def make_test_notification(self, config: Dict[str, Any]) -> Dict[str, Any]:
        srv = config.get("server", {})
        privacy = bool(srv.get("notification_privacy", False))
        duration = max(3, min(15, int(srv.get("notification_duration", 6) or 6)))
        samples = [
            ("微信", "微", "#07C160", "产品研发群 (3条新消息)", "产品经理：新版 DroidDeck 通知弹窗太帅了，什么时候发版？"),
            ("QQ", "Q", "#12B7F5", "极客小分队", "老王：今晚 8 点开黑吗，等你上号！"),
            ("飞书", "飞", "#3370FF", "日程提醒", "15 分钟后有【桌面生态需求评审】会议"),
        ]
        app, badge, color, title, body = samples[self._test_seq % len(samples)]
        self._test_seq += 1
        if privacy:
            title = f"{app} 新消息"
            body = "已开启隐私保护模式，请在电脑上查看内容"
        item = {
            "type": "notification",
            "id": f"test_{int(time.time() * 1000)}",
            "app": app,
            "badge": badge,
            "color": color,
            "title": title,
            "body": body,
            "time": datetime.now().strftime("%H:%M"),
            "duration": duration,
        }
        self.recent.insert(0, item)
        if len(self.recent) > 12:
            self.recent = self.recent[:12]
        return item
