import asyncio
import base64
import hashlib
import io
import json
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image

APP_NAME_MAP = {
    "cloudmusic": "网易云音乐",
    "netease": "网易云音乐",
    "qqmusic": "QQ音乐",
    "kugou": "酷狗音乐",
    "kuwo": "酷我音乐",
    "spotify": "Spotify",
    "applemusic": "Apple Music",
    "chrome": "Chrome",
    "msedge": "Edge",
    "firefox": "Firefox",
    "potplayer": "PotPlayer",
    "foobar": "Foobar2000",
    "vlc": "VLC",
    "bilibili": "哔哩哔哩",
    "foliam": "Folia 音乐",
    "folia": "Folia 音乐",
    "yesplay": "YesPlayMusic",
    "lx-music": "洛雪音乐",
}

VIDEO_APP_HINTS = (
    "msedge", "chrome", "firefox", "brave", "opera", "vivaldi",
    "potplayer", "vlc", "bilibili", "mpv", "kodi", "douyin",
    "iqiyi", "youku", "qqvideo", "tencentvideo", "wmplayer", "movies",
)
MUSIC_APP_HINTS = (
    "cloudmusic", "netease", "qqmusic", "kugou", "kuwo",
    "spotify", "applemusic", "foobar", "foliam", "folia", "yesplay", "lx-music",
)

LRC_LINE_RE = re.compile(r"\[(\d{1,2}):(\d{2})(?:\.(\d{1,3}))?\]")


def _fmt_time(sec: float) -> str:
    s = max(0, int(round(sec)))
    h, rem = divmod(s, 3600)
    m, sec_i = divmod(rem, 60)
    if h > 0:
        return f"{h}:{m:02d}:{sec_i:02d}"
    return f"{m:02d}:{sec_i:02d}"


def _friendly_app_name(app_id: str) -> str:
    low = (app_id or "").lower()
    for k, v in APP_NAME_MAP.items():
        if k in low:
            return v
    if not app_id:
        return "媒体播放"
    base = app_id.split("!")[0].split("\\")[-1].replace(".exe", "")
    return base[:16] or "媒体播放"


def _parse_lrc(lrc_text: str) -> List[Tuple[float, str]]:
    lines: List[Tuple[float, str]] = []
    if not lrc_text:
        return lines
    for raw in lrc_text.splitlines():
        matches = list(LRC_LINE_RE.finditer(raw))
        if not matches:
            continue
        text = LRC_LINE_RE.sub("", raw).strip()
        if not text:
            continue
        for m in matches:
            mins = int(m.group(1))
            secs = int(m.group(2))
            frac = m.group(3) or "0"
            if len(frac) == 1:
                ms = int(frac) * 100
            elif len(frac) == 2:
                ms = int(frac) * 10
            else:
                ms = int(frac[:3])
            t = mins * 60.0 + secs + ms / 1000.0
            lines.append((t, text))
    lines.sort(key=lambda x: x[0])
    return lines


def _http_get_json(url: str, headers: Optional[Dict[str, str]] = None, timeout: float = 4.0) -> Any:
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="ignore"))


def _norm_text(s: str) -> str:
    s = (s or "").lower()
    s = re.sub(r"[\(\[（【].*?[\)\]）】]", "", s)
    s = re.sub(r"[\s\-_·.,!?'\"~`/:;，。！？、：；《》]+", "", s)
    return s


def _split_artists(artist: str) -> List[str]:
    parts = re.split(r"[/,&、，]+|\s+feat\.?\s+|\s+ft\.?\s+", artist or "", flags=re.IGNORECASE)
    return [_norm_text(p) for p in parts if _norm_text(p)]


def _score_candidate(
    cand_title: str,
    cand_artists: List[str],
    cand_dur_sec: float,
    want_title_raw: str,
    want_title_norm: str,
    want_artists: List[str],
    want_dur_sec: float,
) -> int:
    ct_norm = _norm_text(cand_title)
    if not ct_norm or not want_title_norm:
        return -999

    score = 0
    if ct_norm == want_title_norm:
        score += 60
    elif want_title_norm in ct_norm or ct_norm in want_title_norm:
        ratio = min(len(ct_norm), len(want_title_norm)) / float(max(len(ct_norm), len(want_title_norm)))
        if ratio >= 0.6:
            score += 32
        else:
            score -= 25
    else:
        return -999

    # Artist verification
    if want_artists:
        cand_a_norms = [_norm_text(a) for a in cand_artists if _norm_text(a)]
        matched_artist = any(
            (wa == ca or wa in ca or ca in wa)
            for wa in want_artists
            for ca in cand_a_norms
        )
        if matched_artist:
            score += 45
        else:
            score -= 40

    # Duration match (crucial to avoid Live / DJ / sped-up / wrong master)
    if want_dur_sec > 15.0 and cand_dur_sec > 15.0:
        diff = abs(cand_dur_sec - want_dur_sec)
        if diff <= 3.0:
            score += 40
        elif diff <= 7.0:
            score += 20
        elif diff <= 15.0:
            score += 0
        elif diff <= 30.0:
            score -= 25
        else:
            score -= 50

    # Penalize unwanted remix/live/cover/instrumental unless user's title has it
    low_want = (want_title_raw or "").lower()
    low_cand = (cand_title or "").lower()
    for tag in ("dj", "live", "翻唱", "伴奏", "纯音乐", "remix", "sped up", "加速", "降调"):
        if tag in low_cand and tag not in low_want:
            score -= 25

    return score


def fetch_lyrics_sync(title: str, artist: str, duration_sec: float = 0.0) -> List[Tuple[float, str]]:
    """Fetch synced LRC lyrics with strict title + artist + duration verification."""
    raw_title = (title or "").strip()
    raw_artist = (artist or "").strip()
    # Handle "Artist - Title" combined titles if artist is empty
    if not raw_artist and " - " in raw_title:
        p0, p1 = raw_title.split(" - ", 1)
        raw_artist, raw_title = p0.strip(), p1.strip()

    clean_title = re.sub(r"\s*[\(\[（【].*?[\)\]）】]\s*", " ", raw_title).strip() or raw_title
    clean_artist = (raw_artist.split("/")[0].split(",")[0].split("、")[0]).strip()
    want_title_norm = _norm_text(raw_title)
    want_artists = _split_artists(raw_artist)
    if not clean_title or not want_title_norm:
        return []

    # Source 1: NetEase Cloud Music search (top 10) with strict multi-factor scoring
    try:
        query = f"{clean_title} {clean_artist}".strip()
        s_url = "https://music.163.com/api/search/get/web?" + urllib.parse.urlencode(
            {"s": query, "type": 1, "offset": 0, "total": "true", "limit": 10}
        )
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Referer": "https://music.163.com/",
        }
        s_data = _http_get_json(s_url, headers=headers, timeout=4.5)
        songs = ((s_data or {}).get("result") or {}).get("songs") or []
        scored = []
        for song in songs:
            sid = song.get("id")
            if not sid:
                continue
            cname = song.get("name") or ""
            cartists = [a.get("name") or "" for a in (song.get("artists") or [])]
            cdur = float(song.get("duration") or 0) / 1000.0
            sc = _score_candidate(cname, cartists, cdur, raw_title, want_title_norm, want_artists, duration_sec)
            if sc >= 30:
                scored.append((sc, sid))
        scored.sort(key=lambda x: x[0], reverse=True)
        for _sc, sid in scored[:4]:
            l_url = f"https://music.163.com/api/song/lyric?id={sid}&lv=1&tv=-1"
            l_data = _http_get_json(l_url, headers=headers, timeout=4.0)
            lrc = ((l_data or {}).get("lrc") or {}).get("lyric") or ""
            parsed = _parse_lrc(lrc)
            if parsed:
                return parsed
    except Exception:
        pass

    # Source 2: LRCLIB open synced lyrics API (verified by title/artist/duration)
    try:
        params: Dict[str, Any] = {"track_name": clean_title}
        if clean_artist:
            params["artist_name"] = clean_artist
        if duration_sec > 15.0:
            params["duration"] = int(round(duration_sec))
        q = urllib.parse.urlencode(params)
        data = _http_get_json(f"https://lrclib.net/api/get?{q}", timeout=4.0)
        if isinstance(data, dict):
            synced = data.get("syncedLyrics") or ""
            ct = data.get("trackName") or ""
            ca = data.get("artistName") or ""
            cd = float(data.get("duration") or 0)
            sc = _score_candidate(ct, [ca], cd, raw_title, want_title_norm, want_artists, duration_sec)
            if sc >= 30 and synced:
                parsed = _parse_lrc(synced)
                if parsed:
                    return parsed
    except Exception:
        pass

    return []


def _extract_cover_and_color(raw_bytes: bytes) -> Tuple[str, str, bool]:
    """Resize album/video thumbnail preserving aspect ratio (up to 240px) and extract dark ambient tint."""
    img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    w, h = img.size
    is_wide = bool(h > 0 and (w / float(h)) >= 1.32)
    img_small = img.copy()
    img_small.thumbnail((240, 240), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img_small.save(buf, format="JPEG", quality=80, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    # Compute rich dark ambient accent from center-weighted average
    tiny = img_small.resize((8, 8), Image.Resampling.BILINEAR)
    pixels = list(tiny.getdata())
    r = sum(p[0] for p in pixels) / len(pixels)
    g = sum(p[1] for p in pixels) / len(pixels)
    b = sum(p[2] for p in pixels) / len(pixels)
    # Darken to keep white text crisp
    scale = 0.42
    r_d = max(24, min(115, int(r * scale)))
    g_d = max(24, min(115, int(g * scale)))
    b_d = max(30, min(125, int(b * scale)))
    color_hex = f"#{r_d:02X}{g_d:02X}{b_d:02X}"
    return b64, color_hex, is_wide


class MediaTracker:
    def __init__(self) -> None:
        self._manager = None
        self._winrt_ok = True
        self._current_key = ""
        self._cover_b64 = ""
        self._cover_id = ""
        self._cover_color = "#2A2438"
        self._cover_wide = False
        self._current_title = ""
        self._current_artist = ""
        self._lyrics_cache: Dict[str, List[Tuple[float, str]]] = {}
        self._lyrics_loading: set = set()
        self._last_pos_sec = 0.0
        self._last_pos_ts = time.monotonic()
        self._prev_raw_pos = -1.0
        self._prev_last_updated_iso = ""
        self._duration_sec = 0.0
        self._is_playing = False
        self.offset_sec: float = 0.55
        self.latest: Dict[str, Any] = self._empty_state()

    def _empty_state(self) -> Dict[str, Any]:
        return {
            "active": False,
            "media_type": "music",
            "has_lyrics": False,
            "app": "媒体控制",
            "title": "未播放媒体",
            "artist": "打开音乐或视频即可同步显示",
            "is_playing": False,
            "position": 0,
            "duration": 0,
            "pos_text": "00:00",
            "dur_text": "00:00",
            "progress": 0,
            "lyric_prev": "",
            "lyric": "",
            "lyric_next": "",
            "lyric_next2": "",
            "cover_id": "",
            "cover_b64": "",
            "cover_color": "#231E36",
        }

    def force_load_lyrics(self) -> None:
        if self._current_key and self._current_title:
            self._lyrics_cache.pop(self._current_key, None)
            asyncio.create_task(
                self._load_lyrics_bg(self._current_key, self._current_title, self._current_artist, self._duration_sec)
            )

    def _lookup_lyric_window(self, key: str, pos_sec: float) -> Tuple[bool, str, str, str, str]:
        if key in self._lyrics_loading:
            return False, "", "正在匹配歌词...", "", ""
        lines = self._lyrics_cache.get(key)
        if not lines:
            return False, "", "", "", ""
        target = pos_sec + self.offset_sec
        cur_idx = -1
        for i, (t, _) in enumerate(lines):
            if t <= target:
                cur_idx = i
            else:
                break
        if cur_idx < 0:
            c0 = lines[0][1]
            c1 = lines[1][1] if len(lines) > 1 else ""
            c2 = lines[2][1] if len(lines) > 2 else ""
            return True, "", c0, c1, c2
        prev_l = lines[cur_idx - 1][1] if cur_idx > 0 else ""
        cur_l = lines[cur_idx][1]
        next_l = lines[cur_idx + 1][1] if cur_idx + 1 < len(lines) else ""
        next2_l = lines[cur_idx + 2][1] if cur_idx + 2 < len(lines) else ""
        return True, prev_l, cur_l, next_l, next2_l

    def fast_tick(self) -> Optional[Dict[str, Any]]:
        """Lightweight 100ms interpolated lyric tick; returns delta payload only when lyric changes."""
        if not self.latest.get("active") or not self._current_key:
            return None
        now_mono = time.monotonic()
        if self._is_playing:
            est_pos = self._last_pos_sec + (now_mono - self._last_pos_ts)
        else:
            est_pos = self._last_pos_sec
        if self._duration_sec > 0:
            est_pos = min(est_pos, self._duration_sec)
            progress = int(round(max(0.0, min(100.0, (est_pos / self._duration_sec) * 100.0))))
        else:
            progress = self.latest.get("progress", 0)

        has_lrc, prev_l, cur_l, next_l, next2_l = self._lookup_lyric_window(self._current_key, est_pos)
        pos_txt = _fmt_time(est_pos)
        dur_txt = _fmt_time(self._duration_sec) if self._duration_sec > 0 else ""
        if cur_l != self.latest.get("lyric") or next_l != self.latest.get("lyric_next") or has_lrc != self.latest.get("has_lyrics"):
            self.latest["has_lyrics"] = has_lrc
            self.latest["lyric_prev"] = prev_l
            self.latest["lyric"] = cur_l
            self.latest["lyric_next"] = next_l
            self.latest["lyric_next2"] = next2_l
            self.latest["progress"] = progress
            self.latest["position"] = int(est_pos)
            self.latest["pos_text"] = pos_txt
            self.latest["dur_text"] = dur_txt
            return {
                "type": "lyric_tick",
                "has_lyrics": has_lrc,
                "lyric_prev": prev_l,
                "lyric": cur_l,
                "lyric_next": next_l,
                "lyric_next2": next2_l,
                "progress": progress,
                "pos_text": pos_txt,
                "dur_text": dur_txt,
                "is_playing": self._is_playing,
            }
        return None

    async def _load_lyrics_bg(self, key: str, title: str, artist: str, duration_sec: float = 0.0) -> None:
        if key in self._lyrics_cache or key in self._lyrics_loading:
            return
        self._lyrics_loading.add(key)
        try:
            loop = asyncio.get_running_loop()
            parsed = await loop.run_in_executor(None, fetch_lyrics_sync, title, artist, duration_sec)
            if len(self._lyrics_cache) > 25:
                self._lyrics_cache.pop(next(iter(self._lyrics_cache)))
            self._lyrics_cache[key] = parsed
        finally:
            self._lyrics_loading.discard(key)

    async def poll(self) -> Dict[str, Any]:
        if not self._winrt_ok:
            return self.latest
        try:
            from winrt.windows.media.control import (
                GlobalSystemMediaTransportControlsSessionManager as SessionManager,
                GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
            )
            from winrt.windows.storage.streams import Buffer, InputStreamOptions
        except Exception:
            self._winrt_ok = False
            return self.latest

        try:
            if self._manager is None:
                self._manager = await SessionManager.request_async()
            session = self._manager.get_current_session()
            if session is None:
                self._current_key = ""
                self.latest = self._empty_state()
                return self.latest

            props = await session.try_get_media_properties_async()
            pb = session.get_playback_info()
            tl = session.get_timeline_properties()

            title = (props.title or "").strip() if props else ""
            artist = (props.artist or "").strip() if props else ""
            app_id = session.source_app_user_model_id or ""
            app_name = _friendly_app_name(app_id)
            low_app_id = app_id.lower()
            is_music_app = any(k in low_app_id for k in MUSIC_APP_HINTS)
            is_video_app = any(k in low_app_id for k in VIDEO_APP_HINTS)
            is_playing = bool(pb and pb.playback_status == PlaybackStatus.PLAYING)

            if not title:
                self.latest = self._empty_state()
                return self.latest

            # Robust SMTC timeline sync:
            # Players like Folia update raw_pos continuously without refreshing last_updated_time,
            # while players like NetEase freeze raw_pos and only refresh on seek/track-change.
            raw_pos = tl.position.total_seconds() if (tl and tl.position) else 0.0
            duration = tl.end_time.total_seconds() if (tl and tl.end_time) else 0.0
            lu_iso = ""
            lu_elapsed: Optional[float] = None
            if tl and tl.last_updated_time:
                try:
                    lu = tl.last_updated_time
                    if isinstance(lu, datetime):
                        if lu.tzinfo is None:
                            lu = lu.replace(tzinfo=timezone.utc)
                        lu_iso = lu.isoformat()
                        el = (datetime.now(timezone.utc) - lu).total_seconds()
                        if 0.0 <= el <= 12.0:
                            lu_elapsed = el
                except Exception:
                    pass
            now_mono = time.monotonic()

            track_key = f"{title}||{artist}"
            if track_key != self._current_key:
                self._current_key = track_key
                self._current_title = title
                self._current_artist = artist
                # Guard against stale end-of-previous-track position right after song switch
                init_pos = max(0.0, raw_pos)
                if duration > 10.0 and init_pos >= duration - 1.5:
                    init_pos = 0.0
                elif is_playing and lu_elapsed is not None and init_pos > 0:
                    init_pos = min(duration, init_pos + lu_elapsed) if duration > 0 else (init_pos + lu_elapsed)
                self._last_pos_sec = init_pos
                self._last_pos_ts = now_mono
                self._prev_raw_pos = raw_pos
                self._prev_last_updated_iso = lu_iso
                self._cover_b64 = ""
                self._cover_id = ""
                self._cover_color = "#2A2438"
                self._cover_wide = False

                # Read album/video thumbnail once per track change
                if props and props.thumbnail:
                    try:
                        stream = await props.thumbnail.open_read_async()
                        size = int(stream.size)
                        if 0 < size < 8 * 1024 * 1024:
                            buf = Buffer(size)
                            await stream.read_async(buf, size, InputStreamOptions.READ_AHEAD)
                            raw_bytes = bytes(buf)
                            b64, color_hex, is_wide = _extract_cover_and_color(raw_bytes)
                            self._cover_b64 = b64
                            self._cover_id = hashlib.md5(raw_bytes[:2048]).hexdigest()[:10]
                            self._cover_color = color_hex
                            self._cover_wide = is_wide
                    except Exception:
                        pass

                media_type_init = "video" if (not is_music_app and (is_video_app or self._cover_wide)) else "music"
                if media_type_init == "music":
                    asyncio.create_task(self._load_lyrics_bg(track_key, title, artist, duration))
            else:
                raw_changed = abs(raw_pos - self._prev_raw_pos) > 0.05
                lu_changed = bool(lu_iso and lu_iso != self._prev_last_updated_iso)
                if raw_changed:
                    # Player actively reported a new position (real-time tick or user seek) -> trust raw_pos directly!
                    self._last_pos_sec = max(0.0, raw_pos)
                    self._last_pos_ts = now_mono
                elif lu_changed and is_playing and raw_pos >= 0:
                    # Player refreshed last_updated_time (e.g. resume/seek to same point)
                    synced = raw_pos + (lu_elapsed if lu_elapsed is not None else 0.0)
                    self._last_pos_sec = max(0.0, synced)
                    self._last_pos_ts = now_mono
                elif not is_playing:
                    # Freeze local estimate at current position while paused
                    if self._is_playing:
                        self._last_pos_sec = self._last_pos_sec + (now_mono - self._last_pos_ts)
                    elif raw_pos > 0 and abs(raw_pos - self._last_pos_sec) > 1.5:
                        self._last_pos_sec = raw_pos
                    self._last_pos_ts = now_mono
                elif not self._is_playing and is_playing:
                    # Just resumed from pause -> reset monotonic anchor without jumping
                    self._last_pos_ts = now_mono
                self._prev_raw_pos = raw_pos
                self._prev_last_updated_iso = lu_iso

            if is_playing:
                est_pos = self._last_pos_sec + (now_mono - self._last_pos_ts)
                if raw_pos == 0 and duration == 0:
                    self._last_pos_sec = est_pos
                    self._last_pos_ts = now_mono
            else:
                est_pos = self._last_pos_sec
            self._is_playing = is_playing
            self._duration_sec = duration
            if duration > 0:
                est_pos = min(est_pos, duration)
                progress = int(round(max(0.0, min(100.0, (est_pos / duration) * 100.0))))
            else:
                progress = 0

            media_type = "video" if (not is_music_app and (is_video_app or self._cover_wide)) else "music"
            has_lrc, lyric_prev, lyric_cur, lyric_next, lyric_next2 = self._lookup_lyric_window(track_key, est_pos)

            self.latest = {
                "active": True,
                "media_type": media_type,
                "has_lyrics": has_lrc,
                "app": app_name,
                "title": title,
                "artist": artist or app_name,
                "is_playing": is_playing,
                "position": int(est_pos),
                "duration": int(duration),
                "pos_text": _fmt_time(est_pos),
                "dur_text": _fmt_time(duration) if duration > 0 else "",
                "progress": progress,
                "lyric_prev": lyric_prev,
                "lyric": lyric_cur,
                "lyric_next": lyric_next,
                "lyric_next2": lyric_next2,
                "cover_id": self._cover_id,
                "cover_b64": self._cover_b64,
                "cover_color": self._cover_color,
            }
            return self.latest
        except Exception:
            return self.latest

    async def control_session(self, cmd: str) -> Tuple[bool, str]:
        """
        Control the active Windows SMTC media session directly via WinRT RPC.
        Completely bypasses keyboard SendInput, UIPI, DirectInput, and fullscreen game anti-cheat hooks.
        """
        c = (cmd or "").strip().lower()
        if c not in ("play_pause", "next", "prev", "stop"):
            return False, ""
        try:
            from winrt.windows.media.control import (
                GlobalSystemMediaTransportControlsSessionManager as SessionManager,
            )
            if self._manager is None:
                self._manager = await SessionManager.request_async()
            session = self._manager.get_current_session()
            if session is None:
                sessions = self._manager.get_sessions()
                if sessions and len(sessions) > 0:
                    session = sessions[0]
            if session is None:
                return False, ""

            ok = False
            label = c
            if c == "play_pause":
                ok = bool(await session.try_toggle_play_pause_async())
                label = "播放/暂停"
            elif c == "next":
                ok = bool(await session.try_skip_next_async())
                label = "下一曲"
            elif c == "prev":
                ok = bool(await session.try_skip_previous_async())
                label = "上一曲"
            elif c == "stop":
                ok = bool(await session.try_stop_async())
                label = "停止播放"
            if ok:
                return True, f"已执行: {label}"
        except Exception:
            pass
        return False, ""
