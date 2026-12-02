import asyncio
import json
import time
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple


WMO_MAP: Dict[int, Tuple[str, str]] = {
    0: ("晴", "sun"),
    1: ("晴间多云", "sun"),
    2: ("多云", "cloud_sun"),
    3: ("阴", "cloud"),
    45: ("雾", "cloud"),
    48: ("雾凇", "cloud"),
    51: ("毛毛雨", "rain"),
    53: ("小雨", "rain"),
    55: ("中雨", "rain"),
    61: ("小雨", "rain"),
    63: ("中雨", "rain"),
    65: ("大雨", "rain"),
    71: ("小雪", "snow"),
    73: ("中雪", "snow"),
    75: ("大雪", "snow"),
    80: ("阵雨", "rain"),
    81: ("强阵雨", "rain"),
    82: ("暴雨", "rain"),
    95: ("雷阵雨", "storm"),
    96: ("雷阵雨", "storm"),
    99: ("强雷暴", "storm"),
}


def _http_json(url: str, timeout: float = 5.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "DroidDeck/2.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="ignore"))


def _wmo_info(code: int) -> Tuple[str, str]:
    return WMO_MAP.get(int(code), ("多云", "cloud_sun"))


def fetch_weather_by_coords(lat: float, lon: float, display_city: str) -> Optional[Dict[str, Any]]:
    try:
        fc_url = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(
            {
                "latitude": lat,
                "longitude": lon,
                "current_weather": "true",
                "daily": "weathercode,temperature_2m_max,temperature_2m_min",
                "timezone": "auto",
                "forecast_days": 3,
            }
        )
        fc = _http_json(fc_url, timeout=5.0)
        cur = (fc or {}).get("current_weather") or {}
        daily = (fc or {}).get("daily") or {}

        cur_temp = int(round(float(cur.get("temperature", 20))))
        cur_code = int(cur.get("weathercode", 0))
        cur_desc, cur_icon = _wmo_info(cur_code)

        mins = daily.get("temperature_2m_min") or []
        maxs = daily.get("temperature_2m_max") or []
        codes = daily.get("weathercode") or []
        labels = ["今天", "明天", "后天"]
        days: List[Dict[str, Any]] = []
        for i in range(min(3, len(mins), len(maxs))):
            c_i = int(codes[i]) if i < len(codes) else cur_code
            d_desc, d_icon = _wmo_info(c_i)
            days.append(
                {
                    "label": labels[i],
                    "min": int(round(float(mins[i]))),
                    "max": int(round(float(maxs[i]))),
                    "icon": d_icon,
                    "desc": d_desc,
                }
            )
        return {
            "ok": True,
            "city": display_city,
            "temp": cur_temp,
            "desc": cur_desc,
            "icon": cur_icon,
            "days": days,
        }
    except Exception:
        return None


def detect_location_sync() -> Optional[Tuple[str, float, float]]:
    """Auto-detect user city and coordinates via free IP geolocation (ip-api.com -> ipwho.is fallback)."""
    try:
        d = _http_json("http://ip-api.com/json/?lang=zh-CN", timeout=5.0)
        if d and d.get("status") == "success":
            city = (d.get("city") or d.get("regionName") or "").strip()
            lat = float(d.get("lat"))
            lon = float(d.get("lon"))
            if city:
                return city, lat, lon
    except Exception:
        pass
    try:
        d2 = _http_json("https://ipwho.is/", timeout=5.0)
        if d2 and d2.get("success"):
            city = (d2.get("city") or d2.get("region") or "").strip()
            lat = float(d2.get("latitude"))
            lon = float(d2.get("longitude"))
            if city:
                return city, lat, lon
    except Exception:
        pass
    return None


def fetch_weather_sync(city: str) -> Optional[Dict[str, Any]]:
    """Fetch real-time weather & 3-day forecast via Open-Meteo (zero API key required)."""
    q_city = (city or "北京").strip()
    if not q_city:
        q_city = "北京"
    try:
        geo_url = "https://geocoding-api.open-meteo.com/v1/search?" + urllib.parse.urlencode(
            {"name": q_city, "count": 1, "language": "zh", "format": "json"}
        )
        geo = _http_json(geo_url, timeout=5.0)
        results = (geo or {}).get("results") or []
        if not results:
            return None
        loc = results[0]
        lat = float(loc.get("latitude"))
        lon = float(loc.get("longitude"))
        display_city = loc.get("name") or q_city
        return fetch_weather_by_coords(lat, lon, display_city)
    except Exception:
        return None


class WeatherTracker:
    def __init__(self, city: str = "北京") -> None:
        self.city: str = (city or "北京").strip() or "北京"
        self._last_fetch_ts: float = 0.0
        self._fetching: bool = False
        self.latest: Dict[str, Any] = {
            "ok": False,
            "city": self.city,
            "temp": 22,
            "desc": "加载中",
            "icon": "cloud_sun",
            "days": [
                {"label": "今天", "min": 16, "max": 24, "icon": "sun", "desc": "晴"},
                {"label": "明天", "min": 15, "max": 23, "icon": "cloud_sun", "desc": "多云"},
                {"label": "后天", "min": 14, "max": 21, "icon": "rain", "desc": "小雨"},
            ],
        }

    def set_city(self, city: str) -> None:
        clean = (city or "北京").strip() or "北京"
        if clean != self.city:
            self.city = clean
            self.latest["city"] = clean
            self._last_fetch_ts = 0.0

    async def maybe_refresh(self) -> Dict[str, Any]:
        now = time.monotonic()
        if self._fetching:
            return self.latest
        interval = 900.0 if self.latest.get("ok") else 45.0
        if self._last_fetch_ts > 0 and (now - self._last_fetch_ts) < interval:
            return self.latest
        self._fetching = True
        self._last_fetch_ts = now
        try:
            loop = asyncio.get_running_loop()
            res = await loop.run_in_executor(None, fetch_weather_sync, self.city)
            if res:
                self.latest = res
        finally:
            self._fetching = False
        return self.latest
