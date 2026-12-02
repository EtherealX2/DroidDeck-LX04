package com.lx04deck.app;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

public class DeckModels {

    public static class DeckConfig {
        public int cols = 6;
        public int rows = 3;
        public boolean keepScreenOn = true;
        public List<PageItem> pages = new ArrayList<>();

        public static DeckConfig fromJson(JSONObject obj) {
            DeckConfig cfg = new DeckConfig();
            if (obj == null) return cfg;
            cfg.cols = Math.max(1, obj.optInt("cols", 6));
            cfg.rows = Math.max(1, obj.optInt("rows", 3));
            cfg.keepScreenOn = obj.optBoolean("keep_screen_on", true);
            JSONArray pagesArr = obj.optJSONArray("pages");
            if (pagesArr != null) {
                for (int i = 0; i < pagesArr.length(); i++) {
                    JSONObject pObj = pagesArr.optJSONObject(i);
                    if (pObj == null) continue;
                    PageItem page = new PageItem();
                    page.id = pObj.optString("id", "page_" + i);
                    page.name = pObj.optString("name", "页面 " + (i + 1));
                    page.mode = pObj.optString("mode", "bento");
                    page.cols = pObj.optInt("cols", 0);
                    page.rows = pObj.optInt("rows", 0);
                    JSONArray btns = pObj.optJSONArray("buttons");
                    if (btns != null) {
                        for (int j = 0; j < btns.length(); j++) {
                            JSONObject bObj = btns.optJSONObject(j);
                            if (bObj == null) continue;
                            ButtonItem b = new ButtonItem();
                            b.id = bObj.optString("id", "w_" + j);
                            b.row = bObj.optInt("row", 0);
                            b.col = bObj.optInt("col", 0);
                            b.rowSpan = Math.max(1, bObj.optInt("rowSpan", 1));
                            b.colSpan = Math.max(1, bObj.optInt("colSpan", 1));
                            b.type = bObj.optString("type", "action");
                            b.metric = bObj.optString("metric", "");
                            b.label = bObj.optString("label", "");
                            b.subtitle = bObj.optString("subtitle", "");
                            b.icon = bObj.optString("icon", "sparkles");
                            b.iconImage = bObj.optString("icon_image", "");
                            b.color = bObj.optString("color", "#16161A");
                            b.accent = bObj.optString("accent", "#22C55E");
                            b.agentView = bObj.optString("agentView", "auto");
                            b.agentTarget = bObj.optString("agentTarget", "all");
                            b.agentUnit = bObj.optString("agentUnit", "auto");
                            b.agentRate = bObj.optDouble("agentRate", 1.0);
                            b.agentLink = bObj.optBoolean("agentLink", true);
                            JSONArray metArr = bObj.optJSONArray("metrics");
                            if (metArr != null) {
                                for (int k = 0; k < metArr.length(); k++) {
                                    String mv = metArr.optString(k, "").trim();
                                    if (!mv.isEmpty()) b.metrics.add(mv);
                                }
                            }
                            page.buttons.add(b);
                        }
                    }
                    cfg.pages.add(page);
                }
            }
            return cfg;
        }
    }

    public static class PageItem {
        public String id;
        public String name;
        public String mode = "bento"; // bento | lyrics
        public int cols = 0; // 0 = inherit deckConfig.cols
        public int rows = 0; // 0 = inherit deckConfig.rows
        public List<ButtonItem> buttons = new ArrayList<>();
    }

    public static class ButtonItem {
        public String id;
        public int row;
        public int col;
        public int rowSpan = 1;
        public int colSpan = 1;
        public String type;     // action | sparkline | clock_card | volume_slider | system_overview | media_card | monitor
        public String metric;   // cpu | memory | network | disk
        public String label;
        public String subtitle;
        public String icon;
        public String iconImage = "";
        public String color;
        public String accent;
        public String agentView = "auto";
        public String agentTarget = "all";
        public String agentUnit = "auto";
        public double agentRate = 1.0;
        public boolean agentLink = true;
        public List<String> metrics = new ArrayList<>();
    }

    public static class AgentProviderState {
        public String id = "";
        public String name = "";
        public String symbol = "¥";
        public double balance = 0;
        public double usedToday = 0;
        public double used14d = 0;
        public double deltaPct = 0;
        public int activeDays = 0;
        public int streak = 0;
        public boolean ok = false;
        public float[] trend = new float[0];
        public int[] heatmapLevels = new int[0];
    }

    public static class AgentState {
        public boolean configured = false;
        public boolean demo = false;
        public double totalBalance = 0;
        public double usedToday = 0;
        public double used14d = 0;
        public double deltaPct = 0;
        public int activeDays = 0;
        public int streak = 0;
        public String symbol = "¥";
        public List<AgentProviderState> providers = new ArrayList<>();
        public float[] trend = new float[0];
        public int[] heatmapLevels = new int[168];

        public static AgentState fromJson(JSONObject obj) {
            AgentState a = new AgentState();
            if (obj == null) return a;
            a.configured = obj.optBoolean("configured", false);
            a.demo = obj.optBoolean("demo", false);
            a.totalBalance = obj.optDouble("total_balance", 0);
            a.usedToday = obj.optDouble("used_today", 0);
            a.used14d = obj.optDouble("used_14d", 0);
            a.deltaPct = obj.optDouble("delta_pct", 0);
            a.activeDays = obj.optInt("active_days", 0);
            a.streak = obj.optInt("streak", 0);
            a.symbol = obj.optString("symbol", "¥");
            JSONArray pArr = obj.optJSONArray("providers");
            if (pArr != null) {
                for (int i = 0; i < pArr.length(); i++) {
                    JSONObject po = pArr.optJSONObject(i);
                    if (po == null) continue;
                    AgentProviderState ps = new AgentProviderState();
                    ps.id = po.optString("id", "");
                    ps.name = po.optString("name", "API");
                    ps.symbol = po.optString("symbol", "¥");
                    ps.balance = po.optDouble("balance", 0);
                    ps.usedToday = po.optDouble("used_today", 0);
                    ps.used14d = po.optDouble("used_14d", 0);
                    ps.deltaPct = po.optDouble("delta_pct", 0);
                    ps.activeDays = po.optInt("active_days", 0);
                    ps.streak = po.optInt("streak", 0);
                    ps.ok = po.optBoolean("ok", false);
                    JSONArray ptArr = po.optJSONArray("trend");
                    if (ptArr != null && ptArr.length() > 0) {
                        ps.trend = new float[ptArr.length()];
                        for (int k = 0; k < ptArr.length(); k++) {
                            JSONObject to = ptArr.optJSONObject(k);
                            ps.trend[k] = to != null ? (float) to.optDouble("value", 0) : 0f;
                        }
                    }
                    JSONArray phArr = po.optJSONArray("heatmap");
                    if (phArr != null && phArr.length() > 0) {
                        ps.heatmapLevels = new int[phArr.length()];
                        for (int k = 0; k < phArr.length(); k++) {
                            JSONObject ho = phArr.optJSONObject(k);
                            ps.heatmapLevels[k] = ho != null ? ho.optInt("level", 0) : 0;
                        }
                    }
                    a.providers.add(ps);
                }
            }
            JSONArray tArr = obj.optJSONArray("trend");
            if (tArr != null && tArr.length() > 0) {
                a.trend = new float[tArr.length()];
                for (int i = 0; i < tArr.length(); i++) {
                    JSONObject to = tArr.optJSONObject(i);
                    a.trend[i] = to != null ? (float) to.optDouble("value", 0) : 0f;
                }
            }
            JSONArray hArr = obj.optJSONArray("heatmap");
            if (hArr != null && hArr.length() > 0) {
                a.heatmapLevels = new int[hArr.length()];
                for (int i = 0; i < hArr.length(); i++) {
                    JSONObject ho = hArr.optJSONObject(i);
                    a.heatmapLevels[i] = ho != null ? ho.optInt("level", 0) : 0;
                }
            }
            return a;
        }
    }

    public static class MediaState {
        public boolean active = false;
        public String mediaType = "music"; // music | video
        public boolean hasLyrics = false;
        public String app = "媒体控制";
        public String title = "未播放媒体";
        public String artist = "打开音乐或视频即可同步";
        public boolean isPlaying = false;
        public int progress = 0;
        public String posText = "00:00";
        public String durText = "";
        public String lyricPrev = "";
        public String lyric = "";
        public String lyricNext = "";
        public String lyricNext2 = "";
        public String coverId = "";
        public String coverColor = "#3B3044";

        public static MediaState fromJson(JSONObject obj) {
            MediaState ms = new MediaState();
            if (obj == null) return ms;
            ms.active = obj.optBoolean("active", false);
            ms.mediaType = obj.optString("media_type", "music");
            ms.hasLyrics = obj.optBoolean("has_lyrics", false);
            ms.app = obj.optString("app", "媒体控制");
            ms.title = obj.optString("title", "未播放媒体");
            ms.artist = obj.optString("artist", "");
            ms.isPlaying = obj.optBoolean("is_playing", false);
            ms.progress = obj.optInt("progress", 0);
            ms.posText = obj.optString("pos_text", "00:00");
            ms.durText = obj.optString("dur_text", "");
            ms.lyricPrev = obj.optString("lyric_prev", "");
            ms.lyric = obj.optString("lyric", "");
            ms.lyricNext = obj.optString("lyric_next", "");
            ms.lyricNext2 = obj.optString("lyric_next2", "");
            ms.coverId = obj.optString("cover_id", "");
            ms.coverColor = obj.optString("cover_color", "#3B3044");
            return ms;
        }
    }

    public static class WeatherDay {
        public String label = "";
        public int min = 15;
        public int max = 24;
        public String icon = "sun";
        public String desc = "";
    }

    public static class WeatherState {
        public boolean ok = false;
        public String city = "北京";
        public int temp = 22;
        public String desc = "晴";
        public String icon = "sun";
        public List<WeatherDay> days = new ArrayList<>();

        public static WeatherState fromJson(JSONObject obj) {
            WeatherState w = new WeatherState();
            if (obj == null) return w;
            w.ok = obj.optBoolean("ok", false);
            w.city = obj.optString("city", "北京");
            w.temp = obj.optInt("temp", 22);
            w.desc = obj.optString("desc", "晴");
            w.icon = obj.optString("icon", "sun");
            JSONArray arr = obj.optJSONArray("days");
            if (arr != null) {
                for (int i = 0; i < arr.length(); i++) {
                    JSONObject d = arr.optJSONObject(i);
                    if (d == null) continue;
                    WeatherDay wd = new WeatherDay();
                    wd.label = d.optString("label", "");
                    wd.min = d.optInt("min", 15);
                    wd.max = d.optInt("max", 24);
                    wd.icon = d.optString("icon", "sun");
                    wd.desc = d.optString("desc", "");
                    w.days.add(wd);
                }
            }
            return w;
        }
    }

    public static class PomodoroState {
        public boolean running = false;
        public boolean done = false;
        public String text = "25:00";
        public int progress = 0;
        public String state = "idle";

        public static PomodoroState fromJson(JSONObject obj) {
            PomodoroState p = new PomodoroState();
            if (obj == null) return p;
            p.running = obj.optBoolean("running", false);
            p.done = obj.optBoolean("done", false);
            p.text = obj.optString("text", "25:00");
            p.progress = obj.optInt("progress", 0);
            p.state = obj.optString("state", "idle");
            return p;
        }
    }

    public static class Metrics {
        public double cpuPercent;
        public double memPercent;
        public double gpuPercent;
        public double diskPercent;
        public int batteryPercent = -1;
        public boolean batteryCharging = false;
        public String netDownText = "0 B/s";
        public String netUpText = "0 B/s";
        public String timeStr = "--:--";
        public String dateStr = "";
        public int volume = 50;
        public boolean muted = false;
        public int[] cpuHistory = new int[]{20, 24, 22, 28, 34, 30, 36, 40};
        public int[] memHistory = new int[]{42, 43, 44, 43, 45, 46, 45, 46};
        public MediaState media = new MediaState();
        public WeatherState weather = new WeatherState();
        public PomodoroState pomodoro = new PomodoroState();
        public AgentState agents = new AgentState();

        public static Metrics fromJson(JSONObject obj) {
            Metrics m = new Metrics();
            if (obj == null) return m;
            m.cpuPercent = obj.optDouble("cpu_percent", 0);
            m.memPercent = obj.optDouble("mem_percent", 0);
            m.gpuPercent = obj.optDouble("gpu_percent", 0);
            m.diskPercent = obj.optDouble("disk_percent", 0);
            m.batteryPercent = obj.optInt("battery_percent", -1);
            m.batteryCharging = obj.optBoolean("battery_charging", false);
            m.netDownText = obj.optString("net_down_text", "0 B/s");
            m.netUpText = obj.optString("net_up_text", "0 B/s");
            m.timeStr = obj.optString("time_str", "--:--");
            m.dateStr = obj.optString("date_str", "");
            m.volume = obj.optInt("volume", 50);
            m.muted = obj.optBoolean("muted", false);
            m.cpuHistory = parseIntArray(obj.optJSONArray("cpu_history"), m.cpuHistory);
            m.memHistory = parseIntArray(obj.optJSONArray("mem_history"), m.memHistory);
            m.media = MediaState.fromJson(obj.optJSONObject("media"));
            m.weather = WeatherState.fromJson(obj.optJSONObject("weather"));
            m.pomodoro = PomodoroState.fromJson(obj.optJSONObject("pomodoro"));
            m.agents = AgentState.fromJson(obj.optJSONObject("agents"));
            return m;
        }

        private static int[] parseIntArray(JSONArray arr, int[] fallback) {
            if (arr == null || arr.length() < 2) return fallback;
            int[] out = new int[arr.length()];
            for (int i = 0; i < arr.length(); i++) {
                out[i] = arr.optInt(i, 0);
            }
            return out;
        }
    }
}
