import json
import math
import random
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from config_store import get_app_base_dir

PROVIDER_PRESETS: Dict[str, Dict[str, str]] = {
    "workbuddy": {
        "label": "WorkBuddy",
        "base_url": "",
        "currency": "PTS",
    },
    "qoder": {
        "label": "Qoder",
        "base_url": "https://api.qoder.com.cn",
        "currency": "PTS",
    },
    "zcode": {
        "label": "ZCode",
        "base_url": "https://zcode.z.ai/api/v1/zcode-plan/billing/balance",
        "currency": "PTS",
    },
    "deepseek": {
        "label": "DeepSeek",
        "base_url": "https://api.deepseek.com",
        "currency": "CNY",
    },
    "openrouter": {
        "label": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "currency": "USD",
    },
    "siliconflow": {
        "label": "硅基流动",
        "base_url": "https://api.siliconflow.cn",
        "currency": "CNY",
    },
    "moonshot": {
        "label": "Moonshot Kimi",
        "base_url": "https://api.moonshot.cn",
        "currency": "CNY",
    },
    "oneapi": {
        "label": "OneAPI / NewAPI 中转",
        "base_url": "",
        "currency": "USD",
    },
    "custom": {
        "label": "自定义 OpenAI 兼容",
        "base_url": "",
        "currency": "USD",
    },
}


def _http_get_json(url: str, headers: Dict[str, str], timeout: float = 10.0) -> Tuple[bool, Any, str]:
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            return True, json.loads(raw), ""
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", errors="ignore")[:120]
        except Exception:
            body = ""
        return False, None, f"HTTP {e.code} {body}".strip()
    except Exception as e:
        return False, None, str(e)[:100]


def _currency_symbol(cur: str) -> str:
    c = (cur or "USD").upper()
    if c in ("CNY", "RMB", "¥"):
        return "¥"
    if c in ("EUR", "€"):
        return "€"
    if c in ("PTS", "POINTS", "CREDITS", "积分"):
        return "pts"
    return "$"


def _extract_generic_balance(data: Any) -> Tuple[Optional[float], Optional[float]]:
    """Extracts (balance, used_total) from common Agent/LLM billing JSON schemas."""
    if not isinstance(data, dict):
        return None, None
    candidates = [data]
    if isinstance(data.get("data"), dict):
        candidates.insert(0, data["data"])
    if isinstance(data.get("result"), dict):
        candidates.insert(0, data["result"])

    bal_keys = (
        "remaining_credits", "remaining_points", "remaining", "available_balance",
        "total_available", "totalBalance", "credits", "points", "balance", "quota", "available",
    )
    used_keys = ("used_credits", "used_points", "total_usage", "total_used", "used", "usage")
    limit_keys = ("total_credits", "total_points", "total_quota", "hard_limit_usd", "limit", "total")

    bal = None
    used = None
    limit = None
    for obj in candidates:
        if bal is None:
            for k in bal_keys:
                if k in obj and obj[k] is not None:
                    try:
                        bal = float(obj[k])
                        break
                    except Exception:
                        pass
        if used is None:
            for k in used_keys:
                if k in obj and obj[k] is not None:
                    try:
                        used = float(obj[k])
                        break
                    except Exception:
                        pass
        if limit is None:
            for k in limit_keys:
                if k in obj and obj[k] is not None:
                    try:
                        limit = float(obj[k])
                        break
                    except Exception:
                        pass
    if bal is None and limit is not None and used is not None:
        bal = max(0.0, limit - used)
    return bal, used


def _query_provider(cfg: Dict[str, Any]) -> Dict[str, Any]:
    pid = str(cfg.get("id") or "")
    ptype = str(cfg.get("provider") or "deepseek").strip().lower()
    name = str(cfg.get("name") or PROVIDER_PRESETS.get(ptype, {}).get("label") or ptype).strip()
    api_key = str(cfg.get("api_key") or "").strip()
    base_url = str(cfg.get("base_url") or PROVIDER_PRESETS.get(ptype, {}).get("base_url") or "").strip().rstrip("/")
    currency = str(cfg.get("currency") or PROVIDER_PRESETS.get(ptype, {}).get("currency") or "USD").upper()

    base_res = {
        "id": pid,
        "name": name,
        "provider": ptype,
        "currency": currency,
        "symbol": _currency_symbol(currency),
        "balance": None,
        "used_total": None,
        "ok": False,
        "error": "",
        "updated_at": datetime.now().strftime("%H:%M"),
    }
    if not api_key:
        base_res["error"] = "未填写 API Key"
        return base_res

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
        "User-Agent": "DroidDeck/2.0",
    }

    try:
        if ptype == "deepseek":
            url = f"{base_url or 'https://api.deepseek.com'}/user/balance"
            ok, data, err = _http_get_json(url, headers)
            if not ok:
                base_res["error"] = err
                return base_res
            infos = data.get("balance_infos") or []
            if infos:
                chosen = infos[0]
                bal = float(chosen.get("total_balance", 0) or 0)
                cur = str(chosen.get("currency") or currency).upper()
                base_res["balance"] = round(bal, 4)
                base_res["currency"] = cur
                base_res["symbol"] = _currency_symbol(cur)
                base_res["ok"] = True
                return base_res
            base_res["error"] = "返回无余额字段"
            return base_res

        if ptype == "openrouter":
            root = base_url or "https://openrouter.ai/api/v1"
            ok, data, err = _http_get_json(f"{root}/credits", headers)
            if ok and isinstance(data, dict) and isinstance(data.get("data"), dict):
                d = data["data"]
                total_c = float(d.get("total_credits", 0) or 0)
                total_u = float(d.get("total_usage", 0) or 0)
                base_res["balance"] = round(max(0.0, total_c - total_u), 4)
                base_res["used_total"] = round(total_u, 4)
                base_res["currency"] = "USD"
                base_res["symbol"] = "$"
                base_res["ok"] = True
                return base_res
            # Fallback to /auth/key
            ok2, d2, err2 = _http_get_json(f"{root}/auth/key", headers)
            if ok2 and isinstance(d2, dict) and isinstance(d2.get("data"), dict):
                d = d2["data"]
                usage = float(d.get("usage", 0) or 0)
                limit = d.get("limit")
                rem = d.get("limit_remaining")
                if rem is not None:
                    bal = float(rem)
                elif limit is not None:
                    bal = max(0.0, float(limit) - usage)
                else:
                    bal = 0.0
                base_res["balance"] = round(bal, 4)
                base_res["used_total"] = round(usage, 4)
                base_res["currency"] = "USD"
                base_res["symbol"] = "$"
                base_res["ok"] = True
                return base_res
            base_res["error"] = err or err2
            return base_res

        if ptype == "siliconflow":
            url = f"{base_url or 'https://api.siliconflow.cn'}/v1/user/info"
            ok, data, err = _http_get_json(url, headers)
            if not ok:
                base_res["error"] = err
                return base_res
            d = data.get("data") if isinstance(data, dict) else {}
            if isinstance(d, dict):
                bal = float(d.get("totalBalance", d.get("balance", 0)) or 0)
                base_res["balance"] = round(bal, 4)
                base_res["currency"] = "CNY"
                base_res["symbol"] = "¥"
                base_res["ok"] = True
                return base_res
            base_res["error"] = "解析失败"
            return base_res

        if ptype == "moonshot":
            url = f"{base_url or 'https://api.moonshot.cn'}/v1/users/me/balance"
            ok, data, err = _http_get_json(url, headers)
            if not ok:
                base_res["error"] = err
                return base_res
            d = data.get("data") if isinstance(data, dict) else {}
            if isinstance(d, dict):
                bal = float(d.get("available_balance", 0) or 0)
                base_res["balance"] = round(bal, 4)
                base_res["currency"] = "CNY"
                base_res["symbol"] = "¥"
                base_res["ok"] = True
                return base_res
            base_res["error"] = "解析失败"
            return base_res

        if ptype == "zcode":
            urls = []
            if base_url:
                urls.append(base_url)
            for u in (
                "https://zcode.z.ai/api/v1/zcode-plan/billing/balance",
                "https://api.z.ai/api/monitor/usage/quota/limit",
            ):
                if u not in urls:
                    urls.append(u)
            last_err = ""
            for u in urls:
                ok, data, err = _http_get_json(u, headers)
                if ok:
                    bal, used = _extract_generic_balance(data)
                    if bal is not None:
                        base_res["balance"] = round(bal, 4)
                        if used is not None:
                            base_res["used_total"] = round(used, 4)
                        base_res["ok"] = True
                        return base_res
                last_err = err or "未找到余额/积分字段"
            base_res["error"] = last_err
            return base_res

        if ptype in ("workbuddy", "qoder"):
            if not base_url:
                base_res["error"] = "请填写接口 Base URL 或余额查询地址"
                return base_res
            root = base_url[:-3] if base_url.endswith("/v1") else base_url
            urls = [base_url]
            for suffix in ("/v1/dashboard/billing/credit_grants", "/v1/credits", "/api/user/balance"):
                cand = f"{root}{suffix}"
                if cand not in urls:
                    urls.append(cand)
            last_err = ""
            for u in urls:
                ok, data, err = _http_get_json(u, headers)
                if ok:
                    bal, used = _extract_generic_balance(data)
                    if bal is not None:
                        base_res["balance"] = round(bal, 4)
                        if used is not None:
                            base_res["used_total"] = round(used, 4)
                        base_res["ok"] = True
                        return base_res
                last_err = err or "接口不支持余额查询"
            base_res["error"] = last_err
            return base_res

        # oneapi / newapi / custom OpenAI-compatible billing endpoints
        if not base_url:
            base_res["error"] = "请填写接口 Base URL"
            return base_res
        root = base_url[:-3] if base_url.endswith("/v1") else base_url
        ok_sub, sub, err_sub = _http_get_json(f"{root}/v1/dashboard/billing/subscription", headers)
        if ok_sub and isinstance(sub, dict) and ("hard_limit_usd" in sub or "soft_limit_usd" in sub):
            limit_usd = float(sub.get("hard_limit_usd", sub.get("soft_limit_usd", 0)) or 0)
            start = (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")
            end = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
            ok_u, usage_data, _ = _http_get_json(
                f"{root}/v1/dashboard/billing/usage?start_date={start}&end_date={end}",
                headers,
            )
            used_usd = 0.0
            if ok_u and isinstance(usage_data, dict):
                used_usd = float(usage_data.get("total_usage", 0) or 0) / 100.0
            base_res["balance"] = round(max(0.0, limit_usd - used_usd), 4)
            base_res["used_total"] = round(used_usd, 4)
            base_res["ok"] = True
            return base_res

        ok_cg, cg, err_cg = _http_get_json(f"{root}/v1/dashboard/billing/credit_grants", headers)
        if ok_cg and isinstance(cg, dict) and ("total_available" in cg or "total_granted" in cg):
            avail = float(cg.get("total_available", 0) or 0)
            used = float(cg.get("total_used", 0) or 0)
            base_res["balance"] = round(avail, 4)
            base_res["used_total"] = round(used, 4)
            base_res["ok"] = True
            return base_res

        base_res["error"] = err_sub or err_cg or "接口不支持余额查询"
        return base_res
    except Exception as e:
        base_res["error"] = str(e)[:100]
        return base_res


class AgentBalanceTracker:
    """Polls configured LLM/Agent API providers, persists daily usage history, and builds Tremor curves & heatmaps."""

    def __init__(self, store) -> None:
        self.store = store
        self._lock = threading.Lock()
        self._hist_path: Path = get_app_base_dir() / "agent_usage_history.json"
        self._history: Dict[str, Any] = self._load_history()
        self._results: List[Dict[str, Any]] = []
        self._last_sync_ts: float = 0.0
        self._stop = False
        self._demo_enabled: bool = len(store.data.get("agents") or []) == 0
        self._demo_providers: List[Dict[str, Any]] = []
        self._demo_daily_by_prov: Dict[str, List[float]] = {}
        self._init_demo_data()
        self.latest: Dict[str, Any] = self._build_snapshot()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _init_demo_data(self) -> None:
        rng = random.Random(20261202)
        self._demo_providers = [
            {"id": "demo_deepseek", "name": "DeepSeek", "provider": "deepseek", "currency": "CNY", "symbol": "¥", "balance": 128.64, "used_today": 4.82, "used_total": 86.4, "ok": True, "error": ""},
            {"id": "demo_openrouter", "name": "OpenRouter", "provider": "openrouter", "currency": "USD", "symbol": "$", "balance": 24.50, "used_today": 1.35, "used_total": 42.1, "ok": True, "error": ""},
            {"id": "demo_siliconflow", "name": "硅基流动", "provider": "siliconflow", "currency": "CNY", "symbol": "¥", "balance": 64.20, "used_today": 2.18, "used_total": 31.5, "ok": True, "error": ""},
        ]
        # Distinct 168-day (24-week) usage profiles per platform so switching platforms visibly changes curves & heatmaps
        ds_vals: List[float] = []
        or_vals: List[float] = []
        sf_vals: List[float] = []
        for i in range(168):
            # DeepSeek: heavy daily driver with strong active streak
            if i < 150 and rng.random() < 0.12:
                ds_vals.append(0.0)
            else:
                ds_vals.append(round(max(0.5, 4.2 + 2.6 * math.sin(i * 0.28) + rng.uniform(0.4, 3.8)), 2))
            # OpenRouter: sparse bursts with tall spikes
            if rng.random() < 0.52 and i < 164:
                or_vals.append(0.0)
            else:
                spike = rng.uniform(3.5, 9.8) if rng.random() < 0.35 else rng.uniform(0.4, 2.8)
                or_vals.append(round(spike, 2))
            # SiliconFlow: workday rhythm (active Mon-Fri, lighter weekends)
            if (i % 7) in (5, 6) and rng.random() < 0.72:
                sf_vals.append(0.0)
            else:
                sf_vals.append(round(max(0.3, 1.8 + 1.5 * math.cos(i * 0.45) + rng.uniform(0.3, 2.6)), 2))

        ds_vals[-1] = float(self._demo_providers[0]["used_today"])
        or_vals[-1] = float(self._demo_providers[1]["used_today"])
        sf_vals[-1] = float(self._demo_providers[2]["used_today"])
        self._demo_daily_by_prov = {
            "demo_deepseek": ds_vals,
            "demo_openrouter": or_vals,
            "demo_siliconflow": sf_vals,
        }

    def set_demo_mode(self, enabled: bool) -> Dict[str, Any]:
        with self._lock:
            self._demo_enabled = bool(enabled)
            if self._demo_enabled and not self._demo_daily_by_prov:
                self._init_demo_data()
            self.latest = self._build_snapshot()
            return self.latest

    def simulate_demo_tick(self) -> Dict[str, Any]:
        with self._lock:
            if not self._demo_providers:
                self._init_demo_data()
            p = random.choice(self._demo_providers)
            delta = round(random.uniform(0.18, 1.25), 2)
            p["balance"] = round(max(1.20, float(p["balance"]) - delta), 2)
            p["used_today"] = round(float(p["used_today"]) + delta, 2)
            p["updated_at"] = datetime.now().strftime("%H:%M:%S")
            series = self._demo_daily_by_prov.get(p["id"])
            if series:
                series[-1] = round(float(series[-1]) + delta, 2)
            self._demo_enabled = True
            self._last_sync_ts = time.time()
            self.latest = self._build_snapshot()
            return self.latest

    def _compute_series(self, vals_168: List[float], today_dt) -> Dict[str, Any]:
        vals = vals_168 if len(vals_168) == 168 else ([0.0] * max(0, 168 - len(vals_168)) + list(vals_168[-168:]))
        max_v = max(vals) if vals else 0.0
        heatmap: List[Dict[str, Any]] = []
        for idx, v in enumerate(vals):
            d_str = (today_dt - timedelta(days=167 - idx)).strftime("%Y-%m-%d")
            lv = 0
            if max_v > 0 and v > 0:
                ratio = v / max_v
                lv = 1 if ratio < 0.25 else (2 if ratio < 0.50 else (3 if ratio < 0.78 else 4))
            heatmap.append({"date": d_str, "value": round(float(v), 4), "level": lv})
        trend: List[Dict[str, Any]] = []
        for idx in range(154, 168):
            dt = today_dt - timedelta(days=167 - idx)
            trend.append({"label": dt.strftime("%m/%d"), "value": round(float(vals[idx]), 4)})
        active_days = sum(1 for c in heatmap if c["value"] > 0)
        streak = 0
        for c in reversed(heatmap):
            if c["value"] > 0:
                streak += 1
            else:
                break
        used_14d = round(sum(float(t["value"] or 0) for t in trend), 2)
        prev_val = float(trend[-2]["value"]) if len(trend) >= 2 else 0.0
        cur_val = float(trend[-1]["value"]) if trend else 0.0
        delta_pct = round(((cur_val - prev_val) / prev_val) * 100.0, 1) if prev_val > 0.01 else 0.0
        return {
            "trend": trend,
            "heatmap": heatmap,
            "used_14d": used_14d,
            "delta_pct": delta_pct,
            "active_days": active_days,
            "streak": streak,
        }

    def _load_history(self) -> Dict[str, Any]:
        if self._hist_path.exists():
            try:
                data = json.loads(self._hist_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    data.setdefault("daily", {})
                    data.setdefault("last_state", {})
                    return data
            except Exception:
                pass
        return {"daily": {}, "last_state": {}}

    def _save_history(self) -> None:
        try:
            self._hist_path.write_text(
                json.dumps(self._history, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    def _record_usage(self, res: Dict[str, Any]) -> None:
        if not res.get("ok"):
            return
        pid = res["id"]
        today = datetime.now().strftime("%Y-%m-%d")
        prev = self._history["last_state"].get(pid)
        cur_bal = res.get("balance")
        cur_used = res.get("used_total")
        delta = 0.0
        if isinstance(prev, dict):
            if cur_used is not None and prev.get("used_total") is not None:
                d = float(cur_used) - float(prev["used_total"])
                if d > 0:
                    delta = d
            elif cur_bal is not None and prev.get("balance") is not None:
                d = float(prev["balance"]) - float(cur_bal)
                if d > 0:
                    delta = d
        self._history["last_state"][pid] = {
            "balance": cur_bal,
            "used_total": cur_used,
            "ts": time.time(),
        }
        day_map = self._history["daily"].setdefault(today, {})
        if delta > 0:
            day_map[pid] = round(float(day_map.get(pid, 0.0)) + delta, 4)
        elif pid not in day_map:
            day_map[pid] = float(day_map.get(pid, 0.0))

    def _build_snapshot(self) -> Dict[str, Any]:
        today_dt = datetime.now().date()
        has_real = len(self.store.data.get("agents") or []) > 0
        use_demo = self._demo_enabled

        providers_out: List[Dict[str, Any]] = []
        agg_vals: List[float] = [0.0] * 168

        if use_demo:
            for p in self._demo_providers:
                p_vals = self._demo_daily_by_prov.get(p["id"]) or [0.0] * 168
                for i in range(min(168, len(p_vals))):
                    agg_vals[i] += float(p_vals[i] or 0.0)
                item = dict(p)
                item.update(self._compute_series(p_vals, today_dt))
                providers_out.append(item)
            total_balance = round(sum(float(p["balance"]) for p in providers_out), 2)
            used_today = round(sum(float(p["used_today"]) for p in providers_out), 2)
            primary_symbol = "¥"
            configured = True
        else:
            daily = self._history.get("daily", {})
            today_str = today_dt.strftime("%Y-%m-%d")
            today_map = daily.get(today_str) or {}
            for i in range(168):
                d_str = (today_dt - timedelta(days=167 - i)).strftime("%Y-%m-%d")
                d_obj = daily.get(d_str) or {}
                agg_vals[i] = round(sum(float(v or 0) for v in d_obj.values()), 4)
            used_today = round(sum(float(v or 0) for v in today_map.values()), 2)
            ok_items = [r for r in self._results if r.get("ok") and r.get("balance") is not None]
            total_balance = round(sum(float(r["balance"]) for r in ok_items), 2)
            primary_symbol = ok_items[0]["symbol"] if ok_items else "¥"
            for r in self._results:
                pid = r["id"]
                p_vals = [
                    float((daily.get((today_dt - timedelta(days=167 - i)).strftime("%Y-%m-%d")) or {}).get(pid, 0.0))
                    for i in range(168)
                ]
                item = dict(r)
                item["used_today"] = round(float(today_map.get(pid, 0.0)), 4)
                item.update(self._compute_series(p_vals, today_dt))
                providers_out.append(item)
            configured = has_real

        agg_series = self._compute_series(agg_vals, today_dt)

        return {
            "configured": configured,
            "demo": use_demo,
            "total_balance": total_balance,
            "used_today": used_today,
            "used_14d": agg_series["used_14d"],
            "delta_pct": agg_series["delta_pct"],
            "active_days": agg_series["active_days"],
            "streak": agg_series["streak"],
            "symbol": primary_symbol,
            "providers": providers_out,
            "trend": agg_series["trend"],
            "heatmap": agg_series["heatmap"],
            "updated_at": datetime.now().strftime("%H:%M:%S") if self._last_sync_ts else "",
        }

    def refresh_sync(self) -> Dict[str, Any]:
        cfgs = list(self.store.data.get("agents") or [])
        if cfgs:
            self._demo_enabled = False
        results: List[Dict[str, Any]] = []
        for c in cfgs:
            if not isinstance(c, dict):
                continue
            if c.get("enabled") is False:
                continue
            res = _query_provider(c)
            results.append(res)
        with self._lock:
            self._results = results
            for r in results:
                self._record_usage(r)
            self._save_history()
            self._last_sync_ts = time.time()
            self.latest = self._build_snapshot()
            return self.latest

    def refresh_async(self) -> None:
        threading.Thread(target=self.refresh_sync, daemon=True).start()

    def _loop(self) -> None:
        time.sleep(1.5)
        tick = 0
        while not self._stop:
            has_real = bool(self.store.data.get("agents"))
            if has_real:
                if tick % 300 == 0:
                    try:
                        self.refresh_sync()
                    except Exception:
                        pass
            elif self._demo_enabled:
                if tick % 5 == 0:
                    try:
                        self.simulate_demo_tick()
                    except Exception:
                        pass
            else:
                with self._lock:
                    self._results = []
                    self.latest = self._build_snapshot()
            tick += 1
            time.sleep(1.0)
