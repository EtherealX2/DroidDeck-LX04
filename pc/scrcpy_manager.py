import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from config_store import ConfigStore, get_app_base_dir

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
ISOLATED_ADB_PORT = "15037"


class ScrcpyManager:
    def __init__(self, store: ConfigStore):
        self.store = store
        self._scrcpy_proc: Optional[subprocess.Popen] = None
        self._active_serial: Optional[str] = None
        self._active_mode: Optional[str] = None

    def _adb_env(self, extra_path_dir: Optional[Path] = None) -> Dict[str, str]:
        env = os.environ.copy()
        # Use a dedicated ADB server port so third-party tools on 5037 can never kill or hijack our connections
        env["ANDROID_ADB_SERVER_PORT"] = ISOLATED_ADB_PORT
        if extra_path_dir is not None:
            env["PATH"] = str(extra_path_dir) + os.pathsep + env.get("PATH", "")
        return env

    def _candidate_dirs(self) -> List[Path]:
        dirs: List[Path] = []
        custom = (self.store.data.get("scrcpy", {}).get("custom_dir") or "").strip()
        if custom:
            dirs.append(Path(custom))
        base = get_app_base_dir()
        dirs.append(base / "tools" / "scrcpy")
        dirs.append(base / "scrcpy")
        return dirs

    def find_binary(self, name: str) -> Optional[Path]:
        for d in self._candidate_dirs():
            p = d / name
            if p.exists():
                return p
            if d.exists() and d.is_dir():
                for child in d.rglob(name):
                    return child
        return None

    def get_adb_path(self) -> Optional[Path]:
        return self.find_binary("adb.exe")

    def get_scrcpy_path(self) -> Optional[Path]:
        return self.find_binary("scrcpy.exe")

    def _run_adb(self, args: List[str], timeout: int = 12) -> Tuple[int, str, str]:
        adb = self.get_adb_path()
        if not adb:
            return -1, "", "未找到 adb.exe，请检查 tools/scrcpy 目录或自定义路径"
        try:
            proc = subprocess.run(
                [str(adb), *args],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                env=self._adb_env(adb.parent),
                creationflags=CREATE_NO_WINDOW,
            )
            return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
        except subprocess.TimeoutExpired:
            return -2, "", "ADB 命令超时"
        except Exception as e:
            return -3, "", str(e)

    def _parse_devices(self, out: str) -> List[Dict[str, Any]]:
        devices: List[Dict[str, Any]] = []
        for line in out.splitlines()[1:]:
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            serial = parts[0]
            state = parts[1]
            model_match = re.search(r"model:(\S+)", line)
            model = model_match.group(1) if model_match else "Android 设备"
            is_wifi = ":" in serial
            devices.append(
                {
                    "serial": serial,
                    "state": state,
                    "model": model,
                    "transport": "wifi" if is_wifi else "usb",
                }
            )
        return devices

    def auto_connect_known_ips(self, extra_ips: Optional[List[str]] = None) -> None:
        port = int(self.store.data.get("scrcpy", {}).get("wifi_port", 5555))
        candidates: List[str] = []
        for ip in (extra_ips or []):
            ip = (ip or "").strip()
            if ip and not ip.startswith(("127.", "::1", "0.")) and ip not in candidates:
                candidates.append(ip)
        last_ip = (self.store.data.get("scrcpy", {}).get("last_wifi_ip") or "").strip()
        if last_ip and not last_ip.startswith(("127.", "::1", "0.")) and last_ip not in candidates:
            candidates.append(last_ip)
        for ip in candidates:
            target = ip if ":" in ip else f"{ip}:{port}"
            self._run_adb(["connect", target], timeout=3)

    def list_devices(self, known_ips: Optional[List[str]] = None) -> Dict[str, Any]:
        adb = self.get_adb_path()
        scrcpy = self.get_scrcpy_path()
        if not adb:
            return {
                "ok": False,
                "adb_found": False,
                "scrcpy_found": bool(scrcpy),
                "devices": [],
                "error": "未找到 adb.exe",
            }
        code, out, err = self._run_adb(["devices", "-l"])
        if code != 0:
            return {
                "ok": False,
                "adb_found": True,
                "scrcpy_found": bool(scrcpy),
                "devices": [],
                "error": err or out,
            }

        devices = self._parse_devices(out)

        # Clean up offline wifi zombies and auto-reconnect known LX04 IPs when no active device is present
        need_refresh = False
        for d in devices:
            if d["transport"] == "wifi" and d["state"] == "offline":
                self._run_adb(["disconnect", d["serial"]], timeout=3)
                need_refresh = True

        active_devices = [d for d in devices if d["state"] == "device"]
        if not active_devices:
            self.auto_connect_known_ips(known_ips)
            need_refresh = True

        if need_refresh:
            c2, o2, _ = self._run_adb(["devices", "-l"])
            if c2 == 0:
                devices = self._parse_devices(o2)

        return {
            "ok": True,
            "adb_found": True,
            "scrcpy_found": bool(scrcpy),
            "adb_port": ISOLATED_ADB_PORT,
            "adb_path": str(adb),
            "scrcpy_path": str(scrcpy) if scrcpy else "",
            "devices": devices,
        }

    def get_device_ip(self, serial: str) -> Optional[str]:
        code, out, _ = self._run_adb(["-s", serial, "shell", "ip", "route"])
        if code == 0 and out:
            m = re.search(r"src\s+(\d+\.\d+\.\d+\.\d+)", out)
            if m:
                return m.group(1)
        code, out, _ = self._run_adb(["-s", serial, "shell", "ifconfig", "wlan0"])
        if code == 0 and out:
            m = re.search(r"inet addr:(\d+\.\d+\.\d+\.\d+)", out)
            if m:
                return m.group(1)
        return None

    def enable_wifi_adb(self, serial: str, port: int = 5555) -> Dict[str, Any]:
        ip = self.get_device_ip(serial)
        code, out, err = self._run_adb(["-s", serial, "tcpip", str(port)])
        if code != 0:
            return {"ok": False, "message": f"开启 tcpip 失败: {err or out}"}

        result: Dict[str, Any] = {
            "ok": True,
            "ip": ip or "",
            "port": port,
            "message": f"已在设备 {serial} 开启无线调试端口 {port}",
        }
        if ip:
            self.store.data.setdefault("scrcpy", {})["last_wifi_ip"] = ip
            self.store.data["scrcpy"]["wifi_port"] = port
            self.store.save()
            c2, o2, e2 = self._run_adb(["connect", f"{ip}:{port}"])
            result["connect_output"] = o2 or e2
            if c2 == 0 and "connected" in (o2 or "").lower():
                result["message"] = f"无线 ADB 已开启并连接成功 ({ip}:{port})，现在可以拔掉数据线！"
        return result

    def connect_wifi(self, ip: str, port: int = 5555) -> Dict[str, Any]:
        ip = ip.strip()
        if not ip:
            return {"ok": False, "message": "请输入音箱 IP 地址"}
        target = ip if ":" in ip else f"{ip}:{port}"
        code, out, err = self._run_adb(["connect", target])
        ok = code == 0 and ("connected" in out.lower() or "already connected" in out.lower())
        if ok:
            self.store.data.setdefault("scrcpy", {})["last_wifi_ip"] = target.split(":")[0]
            self.store.save()
        return {"ok": ok, "message": out or err or "连接失败", "serial": target}

    def disconnect_wifi(self, serial: str) -> Dict[str, Any]:
        code, out, err = self._run_adb(["disconnect", serial])
        return {"ok": code == 0, "message": out or err}

    def setup_usb_reverse(self, serial: str, pc_port: int) -> Dict[str, Any]:
        code, out, err = self._run_adb(
            ["-s", serial, "reverse", f"tcp:{pc_port}", f"tcp:{pc_port}"]
        )
        if code == 0:
            return {
                "ok": True,
                "message": f"已建立 USB 有线通道 (127.0.0.1:{pc_port})，音箱端可直接点击「USB 有线连接」",
            }
        return {"ok": False, "message": f"建立有线通道失败: {err or out}"}

    def launch_app(self, serial: str = "", known_ips: Optional[List[str]] = None) -> Dict[str, Any]:
        target = serial.strip()
        if not target:
            dev_res = self.list_devices(known_ips=known_ips)
            online = [d for d in dev_res.get("devices", []) if d.get("state") == "device"]
            if not online:
                return {"ok": False, "message": "未检测到在线的安卓设备"}
            target = online[0]["serial"]

        # Wake screen if asleep, dismiss keyguard, and launch DroidDeck to foreground
        self._run_adb(["-s", target, "shell", "input", "keyevent", "KEYCODE_WAKEUP"], timeout=5)
        self._run_adb(["-s", target, "shell", "wm", "dismiss-keyguard"], timeout=4)
        code, out, err = self._run_adb(
            ["-s", target, "shell", "am", "start", "-n", "com.lx04deck.app/.MainActivity"],
            timeout=10,
        )
        ok = code == 0 and "error" not in (out + err).lower()
        return {
            "ok": ok,
            "serial": target,
            "message": f"已唤醒并在设备 ({target}) 启动 DroidDeck！" if ok else f"启动失败: {out} {err}".strip(),
        }

    def install_apk(self, serial: str, apk_path: Optional[str] = None) -> Dict[str, Any]:
        path = Path(apk_path) if apk_path else self.find_bundled_apk()
        if not path or not path.exists():
            return {"ok": False, "message": "未找到 DroidDeck.apk 文件"}
        code, out, err = self._run_adb(["-s", serial, "install", "-r", str(path)], timeout=60)
        ok = code == 0 and "success" in (out + err).lower()
        if ok:
            self.launch_app(serial)
            return {"ok": True, "message": "APK 安装成功，已自动在设备端启动 DroidDeck！"}
        return {
            "ok": False,
            "message": f"安装失败: {out} {err}".strip(),
        }

    def find_bundled_apk(self) -> Optional[Path]:
        base = get_app_base_dir()
        for candidate in [
            base / "DroidDeck.apk",
            base / "apk" / "DroidDeck.apk",
            base.parent / "dist" / "DroidDeck.apk",
            base / "LX04Deck.apk",
            base.parent / "dist" / "LX04Deck.apk",
        ]:
            if candidate.exists():
                return candidate
        return None

    def is_running(self) -> bool:
        if self._scrcpy_proc is None:
            return False
        if self._scrcpy_proc.poll() is not None:
            self._scrcpy_proc = None
            self._active_serial = None
            self._active_mode = None
            return False
        return True

    def status(self) -> Dict[str, Any]:
        running = self.is_running()
        return {
            "running": running,
            "serial": self._active_serial if running else None,
            "mode": self._active_mode if running else None,
            "bundled_apk": str(self.find_bundled_apk() or ""),
        }

    def get_device_sdk(self, serial: str) -> int:
        code, out, _ = self._run_adb(["-s", serial, "shell", "getprop", "ro.build.version.sdk"])
        if code == 0 and out.strip().isdigit():
            return int(out.strip())
        return 0

    def start_scrcpy(self, serial: str, overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        scrcpy = self.get_scrcpy_path()
        if not scrcpy:
            return {"ok": False, "message": "未找到 scrcpy.exe，请检查 tools/scrcpy 目录"}

        if self.is_running():
            self.stop_scrcpy()

        cfg = dict(self.store.data.get("scrcpy", {}))
        if overrides:
            cfg.update(overrides)

        display_mode = cfg.get("display_mode", "mirror")
        resolution = (cfg.get("resolution") or "1920x1080/240").strip()
        mode_label = "高码率镜像"
        fallback_note = ""

        if display_mode == "virtual" and resolution and resolution != "native":
            sdk = self.get_device_sdk(serial)
            if sdk > 0 and sdk < 29:
                # Android 8.1/9 does not support --new-display; auto-fallback to mirror so window always opens
                display_mode = "mirror"
                fallback_note = "（LX04 为 Android 8.1，不支持虚拟高分屏，已自动切换为高码率原生镜像）"

        cmd = [
            str(scrcpy),
            "-s",
            serial,
            "--max-fps",
            str(cfg.get("max_fps", 30)),
            "--video-bit-rate",
            str(cfg.get("video_bit_rate", "16M")),
        ]

        if display_mode == "virtual" and resolution and resolution != "native":
            cmd.append(f"--new-display={resolution}")
            mode_label = f"虚拟高分屏 {resolution.split('/')[0]}"

        cmd.extend(["--window-title", f"LX04 投屏 · {mode_label} ({serial})"])

        if cfg.get("no_audio", True):
            cmd.append("--no-audio")
        if cfg.get("always_on_top", False):
            cmd.append("--always-on-top")
        if cfg.get("stay_awake", True):
            cmd.append("--stay-awake")

        try:
            env = self._adb_env(scrcpy.parent)
            log_path = get_app_base_dir() / "scrcpy_last.log"
            log_file = log_path.open("w", encoding="utf-8", errors="replace")
            self._scrcpy_proc = subprocess.Popen(
                cmd,
                cwd=str(scrcpy.parent),
                env=env,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                creationflags=CREATE_NO_WINDOW,
            )
            log_file.close()
            self._active_serial = serial
            self._active_mode = mode_label

            # Wait slightly longer so scrcpy-server push + handshake completes
            time.sleep(1.8)
            if self._scrcpy_proc.poll() is not None:
                err_out = ""
                try:
                    err_out = log_path.read_text(encoding="utf-8", errors="replace").strip()
                except Exception:
                    pass
                self._scrcpy_proc = None
                self._active_serial = None
                self._active_mode = None
                last_lines = " | ".join([l.strip() for l in err_out.splitlines()[-3:] if l.strip()])
                return {"ok": False, "message": f"投屏启动退出: {last_lines or '未知错误'}"}

            return {"ok": True, "message": f"已启动投屏：{mode_label} ({serial}){fallback_note}"}
        except Exception as e:
            return {"ok": False, "message": f"启动 scrcpy 失败: {e}"}

    def stop_scrcpy(self) -> Dict[str, Any]:
        if self._scrcpy_proc is not None:
            try:
                self._scrcpy_proc.terminate()
                self._scrcpy_proc.wait(timeout=3)
            except Exception:
                try:
                    self._scrcpy_proc.kill()
                except Exception:
                    pass
            self._scrcpy_proc = None
            self._active_serial = None
            self._active_mode = None
            return {"ok": True, "message": "已停止投屏"}
        return {"ok": True, "message": "当前没有运行中的投屏"}
