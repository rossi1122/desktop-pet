"""
大蛇丸桌面寵物 Desktop Pet  (Windows + Python + PySide6)
GitHub: https://github.com/rossi1122/desktop-pet

一般使用不需要直接執行這個檔案：安裝後開機會透過 launcher.pyw 自動啟動，
並且會自動從 GitHub 下載新版本，更新完跳出視窗告訴你更新了什麼。

手動執行（除錯用，會看到訊息）：
    python desktop_pet.py

個人設定請改 user_settings.json（第一次執行時自動建立，更新時不會被覆蓋）。
"""
import sys
import os
import json
import math
import random
import shutil
import tempfile
import threading
import time
import traceback
import urllib.request
import zipfile
import py_compile
import subprocess
import ssl
import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, QObject, Signal, QLockFile, QDir
from PySide6.QtGui import (QPainter, QColor, QPixmap, QIcon, QAction, QActionGroup,
                           QPainterPath, QPen, QFont, QFontMetrics, QTransform, QCursor)
from PySide6.QtWidgets import (QApplication, QWidget, QMenu, QSystemTrayIcon, QDialog,
                               QLabel, QPushButton, QVBoxLayout, QHBoxLayout)

try:
    from PySide6.QtMultimedia import QMediaDevices
except ImportError:
    QMediaDevices = None

# ======================= 路徑與 GitHub =======================
if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).parent
else:
    APP_DIR = Path(__file__).resolve().parent
SPRITE_DIR = APP_DIR / "sprites"
VERSION_FILE = APP_DIR / "version.json"
SETTINGS_FILE = APP_DIR / "user_settings.json"
STATE_FILE = APP_DIR / "local_state.json"
BACKUP_DIR = APP_DIR / "backup"
ERROR_LOG = APP_DIR / "error.log"

REPO = "rossi1122/desktop-pet"
BRANCH = "main"
RAW_VERSION_URL = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/version.json"
ZIP_URL = f"https://codeload.github.com/{REPO}/zip/refs/heads/{BRANCH}"
RESTART_CODE = 3                                   # launcher.pyw 看到這個代碼就重新啟動
PROTECTED = {"user_settings.json", "local_state.json", "backup", "error.log", "__pycache__", ".git"}

# ======================= 使用者設定（user_settings.json）=======================
DEFAULT_SETTINGS = {
    "_說明": "這個檔案是你的個人設定，自動更新不會覆蓋它。改完存檔後，對寵物按右鍵 → 重新啟動。",
    "character": "gecko",
    "_character 可用值": "gecko(大蛇丸) / cat(小咪)，也可以從右鍵 → 切換角色",
    "collar_text": "大蛇丸",
    "cat_name": "小咪",
    "size": 192,
    "pixel_art": True,
    "walk_speed": 2,
    "sleep_after_sec": 30,
    "accessory_mode": "auto",
    "_accessory_mode 可用值": "auto(自動偵測) / overear(耳罩式) / wired(有線) / base(不戴)",
    "device_rules": [],
    "_device_rules 範例": [["WH-1000XM5", "overear"], ["Realtek", "wired"]],
    "auto_update": True,
    "update_check_hours": 3,
    "weather_outfit": True,
    "outfit_mode": "auto",
    "_outfit_mode 可用值": "auto(依溫度) / short(短袖) / long(長袖) / none(不穿)",
    "weather_city": "台南",
    "latitude": 22.9969,
    "longitude": 120.2196,
    "temp_threshold": 20,
    "_temp_threshold 說明": "溫度大於等於這個值穿短袖，低於這個值穿長袖（攝氏）",
    "weather_check_minutes": 30,
    "stock_chest": True,
    "stocks": [["0050", "元大台灣50"], ["2330", "台積電"]],
}


def load_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save_json(path, data):
    try:
        Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as err:
        print("寫入失敗：", path, err)


def load_settings():
    user = load_json(SETTINGS_FILE, {})
    merged = dict(DEFAULT_SETTINGS)
    merged.update(user)
    if merged != user:                     # 新版本加了新設定 → 補進檔案（保留使用者原本的值）
        save_json(SETTINGS_FILE, merged)
    return merged


S = load_settings()
SIZE = int(S["size"])
PIXEL_ART = bool(S["pixel_art"])
WALK_SPEED = S["walk_speed"]
SLEEP_AFTER = S["sleep_after_sec"]
COLLAR_TEXT = S["collar_text"]
CHARACTERS = ["gecko", "cat"]


def char_name(char):
    return S["cat_name"] if char == "cat" else S["collar_text"]


def save_setting(key, value):
    data = load_json(SETTINGS_FILE, {})
    data[key] = value
    save_json(SETTINGS_FILE, data)
    S[key] = value
DEVICE_RULES = [tuple(r) for r in S["device_rules"] if len(r) == 2]
FPS = 30
GRAVITY = 1.5
COLLAR_TEXT_COLOR = QColor(255, 236, 205)
BODY_COLOR = QColor(255, 196, 120)


# ======================= 版本 =======================
def parse_ver(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return (0,)


def local_version_info():
    return load_json(VERSION_FILE, {"version": "0.0.0", "changes": {}})


LOCAL = local_version_info()
VERSION = LOCAL.get("version", "0.0.0")

# ======================= 耳機判斷 =======================
SPEAKER_WORDS = ["喇叭", "揚聲器", "speaker", "hdmi", "displayport", "顯示器", "monitor",
                 "digital audio", "s/pdif", "數位音訊"]
EAR_WORDS = ["耳機", "headphone", "headset", "earphone", "耳麥", "airpods", "buds", "hands-free", "免持"]
WIRED_WORDS = ["realtek", "usb-c", "type-c", "jack", "adapter", "3.5", "line out", "有線"]
ACCESSORY_NAMES = {"auto": "自動偵測", "overear": "耳罩式耳機", "wired": "有線耳機", "base": "不戴"}


def classify_device(name: str) -> str:
    n = name.lower()
    for keyword, acc in DEVICE_RULES:
        if keyword.lower() in n:
            return acc
    if any(w in n for w in SPEAKER_WORDS):
        return "base"
    if any(w in n for w in EAR_WORDS):
        return "wired" if any(w in n for w in WIRED_WORDS) else "overear"
    return "base"


def current_audio_device() -> str:
    if QMediaDevices is None:
        return ""
    return QMediaDevices.defaultAudioOutput().description()


# ======================= 開機自動啟動 =======================
def startup_shortcut():
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "DesktopPet.lnk"


def autostart_enabled():
    lnk = startup_shortcut()
    return bool(lnk and lnk.exists())


def set_autostart(enable: bool):
    lnk = startup_shortcut()
    if lnk is None or sys.platform != "win32":
        return False
    if not enable:
        try:
            lnk.unlink()
        except OSError:
            pass
        return True
    pyw = Path(sys.executable).with_name("pythonw.exe")
    launcher = APP_DIR / "launcher.pyw"
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{lnk}');"
          "$s.TargetPath='{pyw}';$s.Arguments=[char]34+'{launcher}'+[char]34;"
          "$s.WorkingDirectory='{wd}';$s.Save()").format(lnk=lnk, pyw=pyw, launcher=launcher, wd=APP_DIR)
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return True
    except (OSError, subprocess.CalledProcessError) as err:
        print("設定開機啟動失敗：", err)
        return False


# ======================= 自動更新 =======================
def fetch_remote_version():
    req = urllib.request.Request(f"{RAW_VERSION_URL}?t={int(time.time())}",
                                 headers={"Cache-Control": "no-cache", "User-Agent": "desktop-pet"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def download_and_apply(remote_version):
    """下載新版 → 檢查 → 備份目前版本 → 覆蓋。成功回傳 True。"""
    tmp = Path(tempfile.mkdtemp(prefix="desktop-pet-"))
    try:
        zpath = tmp / "update.zip"
        req = urllib.request.Request(ZIP_URL, headers={"User-Agent": "desktop-pet"})
        with urllib.request.urlopen(req, timeout=60) as r, open(zpath, "wb") as f:
            shutil.copyfileobj(r, f)
        with zipfile.ZipFile(zpath) as z:
            z.extractall(tmp / "x")
        roots = [p for p in (tmp / "x").iterdir() if p.is_dir()]
        if not roots:
            raise RuntimeError("壓縮檔內容不正確")
        new = roots[0]
        # 基本檢查：必要檔案存在、版本正確、程式能編譯
        info = load_json(new / "version.json", {})
        if info.get("version") != remote_version:
            raise RuntimeError("下載到的版本號不符")
        for must in ("desktop_pet.py", "launcher.pyw", "sprites"):
            if not (new / must).exists():
                raise RuntimeError(f"缺少 {must}")
        py_compile.compile(str(new / "desktop_pet.py"), doraise=True)

        # 備份目前版本（失敗時 launcher 會自動還原）
        if BACKUP_DIR.exists():
            shutil.rmtree(BACKUP_DIR, ignore_errors=True)
        BACKUP_DIR.mkdir()
        for item in APP_DIR.iterdir():
            if item.name in PROTECTED or item.name.startswith("sprites_"):
                continue
            dst = BACKUP_DIR / item.name
            if item.is_dir():
                shutil.copytree(item, dst)
            else:
                shutil.copy2(item, dst)

        # 覆蓋新檔案（使用者設定不動）
        for item in new.iterdir():
            if item.name in PROTECTED:
                continue
            dst = APP_DIR / item.name
            if item.is_dir():
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.copytree(item, dst)
            else:
                shutil.copy2(item, dst)
        return True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class Updater(QObject):
    updated = Signal(str)           # 新版本號
    status = Signal(str)            # 給「檢查更新」按鈕用的訊息

    def __init__(self, parent=None):
        super().__init__(parent)
        self.busy = False

    def check(self, manual=False):
        if self.busy:
            return
        self.busy = True
        threading.Thread(target=self._run, args=(manual,), daemon=True).start()

    def _run(self, manual):
        try:
            remote = fetch_remote_version()
            rv = remote.get("version", "0.0.0")
            state = load_json(STATE_FILE, {})
            if parse_ver(rv) <= parse_ver(VERSION):
                if manual:
                    self.status.emit(f"已經是最新版本 v{VERSION}")
                return
            if rv == state.get("skip_version") and not manual:
                return
            print(f"[更新] 發現新版本 v{rv}，下載中…")
            if download_and_apply(rv):
                self.updated.emit(rv)
        except Exception as err:          # 網路不通等狀況：安靜地等下次再試
            print("[更新] 失敗：", err)
            if manual:
                self.status.emit(f"檢查更新失敗：{err}")
        finally:
            self.busy = False


def restart_app():
    """更新完重新啟動：透過 launcher 執行時交給 launcher，否則自己重開。"""
    if os.environ.get("DESKTOPPET_LAUNCHER") == "1":
        QApplication.exit(RESTART_CODE)
    else:
        subprocess.Popen([sys.executable, str(APP_DIR / "desktop_pet.py")], cwd=str(APP_DIR))
        QApplication.exit(0)


# ======================= 更新內容視窗 =======================
class ChangelogDialog(QDialog):
    def __init__(self, title, versions, icon_pm=None):
        super().__init__(None)
        self.setWindowTitle("大蛇丸更新通知")
        self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumWidth(380)

        card = QWidget(self)
        card.setObjectName("card")
        card.setStyleSheet("""
            #card { background: #FFF8F2; border: 3px solid #5A3A2E; border-radius: 16px; }
            QLabel { color: #4A2E26; }
            QPushButton { background: #F08024; color: white; border: none; border-radius: 10px;
                          padding: 8px 28px; font-size: 15px; font-weight: bold; }
            QPushButton:hover { background: #FF9640; }
        """)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(card)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(22, 18, 22, 18)
        lay.setSpacing(10)

        head = QHBoxLayout()
        if icon_pm is not None:
            ic = QLabel()
            ic.setPixmap(icon_pm.scaled(72, 72, Qt.KeepAspectRatio, Qt.FastTransformation))
            head.addWidget(ic)
        t = QLabel(title)
        t.setStyleSheet("font-size: 19px; font-weight: bold;")
        t.setWordWrap(True)
        head.addWidget(t, 1)
        lay.addLayout(head)

        html = ""
        for ver, items in versions:
            html += f"<p style='margin:6px 0 2px 0; font-weight:bold; color:#C0601A;'>v{ver}</p><ul style='margin:0;'>"
            html += "".join(f"<li style='margin:3px 0;'>{x}</li>" for x in items)
            html += "</ul>"
        body = QLabel(html)
        body.setTextFormat(Qt.RichText)
        body.setWordWrap(True)
        body.setStyleSheet("font-size: 14px;")
        lay.addWidget(body)

        btn = QPushButton("確認")
        btn.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(btn)
        row.addStretch()
        lay.addLayout(row)

    def showEvent(self, e):
        super().showEvent(e)
        scr = QApplication.primaryScreen().availableGeometry()
        self.adjustSize()
        self.move(scr.center().x() - self.width() // 2, scr.center().y() - self.height() // 2)

    # 無邊框視窗也可以拖著移動
    def mousePressEvent(self, e):
        self._drag = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if getattr(self, "_drag", None) is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag)


def pending_changes():
    """回傳 (標題, [(版本, [更新項目])]) ；沒有要顯示的就回傳 None"""
    state = load_json(STATE_FILE, {})
    seen = state.get("last_seen_version")
    changes = LOCAL.get("changes", {})
    if seen is None:
        title = f"大蛇丸安裝完成！目前版本 v{VERSION}"
        vers = [(VERSION, changes.get(VERSION, ["歡迎使用大蛇丸桌面寵物！"]))]
    elif parse_ver(VERSION) > parse_ver(seen):
        title = f"大蛇丸更新了！ v{seen} → v{VERSION}"
        vers = sorted(((v, c) for v, c in changes.items()
                       if parse_ver(seen) < parse_ver(v) <= parse_ver(VERSION)),
                      key=lambda x: parse_ver(x[0]), reverse=True)
        if not vers:
            vers = [(VERSION, ["程式已更新到最新版本"])]
    else:
        return None
    return title, vers


def mark_seen():
    state = load_json(STATE_FILE, {})
    state["last_seen_version"] = VERSION
    save_json(STATE_FILE, state)


# ======================= 天氣 → 衣服 =======================
OUTFIT_NAMES = {"auto": "依溫度自動", "short": "短袖", "long": "長袖", "none": "不穿"}
WEATHER_URL = ("https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
               "&current=temperature_2m&timezone=Asia%2FTaipei")


def outfit_for_temp(temp, threshold=None):
    if temp is None:
        return "none"
    threshold = S["temp_threshold"] if threshold is None else threshold
    return "short" if temp >= threshold else "long"


def fetch_temperature():
    url = WEATHER_URL.format(lat=S["latitude"], lon=S["longitude"])
    req = urllib.request.Request(url, headers={"User-Agent": "desktop-pet"})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8"))
    return float(data["current"]["temperature_2m"])


# ======================= 台股收盤 =======================
TW_TZ = datetime.timezone(datetime.timedelta(hours=8))
STOCK_DAY_URL = "https://www.twse.com.tw/exchangeReport/STOCK_DAY?response=json&date={ym}01&stockNo={code}"


def twse_context():
    """證交所憑證在 Python 3.13+ 的嚴格檢查下會失敗，只關掉 strict 旗標（仍然驗證憑證）"""
    ctx = ssl.create_default_context()
    if hasattr(ssl, "VERIFY_X509_STRICT"):
        ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return ctx


def to_num(text):
    t = str(text).replace(",", "").replace("X", "").replace("+", "").strip()
    try:
        return float(t)
    except ValueError:
        return 0.0


def parse_stock_day(js, code, default_name):
    """解析證交所 STOCK_DAY 回傳的 JSON，回傳最後一個交易日的資料，沒有資料回傳 None"""
    if js.get("stat") != "OK" or not js.get("data"):
        return None
    row = js["data"][-1]
    y, m, d = (int(x) for x in row[0].split("/"))
    close = to_num(row[6])
    change = to_num(row[7])
    if str(row[7]).strip().startswith("-"):
        change = -abs(change)
    prev = close - change
    name = default_name
    parts = str(js.get("title", "")).split()
    if code in parts and parts.index(code) + 1 < len(parts):
        name = parts[parts.index(code) + 1]
    return {"code": code, "name": name, "date": f"{y + 1911:04d}{m:02d}{d:02d}",
            "close": close, "change": change, "pct": (change / prev * 100) if prev else 0.0}


def fetch_stock(code, name):
    now = datetime.datetime.now(TW_TZ)
    months = [now.strftime("%Y%m")]
    first = now.replace(day=1) - datetime.timedelta(days=1)
    months.append(first.strftime("%Y%m"))           # 月初還沒有資料時改看上個月
    ctx = twse_context()
    for ym in months:
        req = urllib.request.Request(STOCK_DAY_URL.format(ym=ym, code=code),
                                     headers={"User-Agent": "Mozilla/5.0 desktop-pet"})
        with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
            js = json.loads(r.read().decode("utf-8"))
        info = parse_stock_day(js, code, name)
        if info:
            return info
        time.sleep(1.5)
    return None


def fetch_stocks():
    result = []
    for code, name in S["stocks"]:
        info = fetch_stock(code, name)
        if info:
            result.append(info)
        time.sleep(1.5)                             # 證交所有頻率限制，慢慢查
    if not result:
        return None
    return {"date": max(x["date"] for x in result), "items": result}


def stock_check_due(cached_date):
    """要不要現在查收盤價：還沒有今天的資料，而且已經過了 13:40（收盤後）"""
    now = datetime.datetime.now(TW_TZ)
    today = now.strftime("%Y%m%d")
    if cached_date == today:
        return False
    if now.weekday() >= 5:                          # 週末只在沒有任何資料時查一次
        return cached_date is None
    return now.hour * 60 + now.minute >= 13 * 60 + 40 or cached_date is None


class InfoFetcher(QObject):
    """在背景執行緒抓天氣和股價，抓到後用 signal 通知主畫面"""
    weather = Signal(float)
    stocks = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.busy = set()

    def _bg(self, key, func):
        if key in self.busy:
            return
        self.busy.add(key)

        def run():
            try:
                func()
            except Exception as err:
                print(f"[{key}] 失敗：", err)
            finally:
                self.busy.discard(key)
        threading.Thread(target=run, daemon=True).start()

    def check_weather(self):
        def job():
            t = fetch_temperature()
            print(f"[天氣] {S['weather_city']} {t:.1f}°C")
            self.weather.emit(t)
        self._bg("weather", job)

    def check_stocks(self, force=False):
        cached = load_json(STATE_FILE, {}).get("stock_data")
        if not force and not stock_check_due(cached and cached.get("date")):
            return

        def job():
            data = fetch_stocks()
            if data:
                print(f"[台股] {data['date']} " + "、".join(f"{x['code']} {x['close']}" for x in data["items"]))
                st = load_json(STATE_FILE, {})
                st["stock_data"] = data
                save_json(STATE_FILE, st)
                self.stocks.emit(data)
        self._bg("stocks", job)


# ======================= 台股寶箱 =======================
CHEST_DIR = SPRITE_DIR / "items"


class Chest(QWidget):
    """從天上掉下來的寶箱，點一下打開顯示收盤價"""
    def __init__(self, pet, data):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.pet, self.data = pet, data
        scale = max(2, min(3, round(SIZE / 64) + 1))
        self.cs = 32 * scale
        self.setFixedSize(self.cs, self.cs)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("台股收盤寶箱，點我打開！")
        self.pm = {}
        for kind in ("closed", "open"):
            pm = QPixmap(str(CHEST_DIR / f"chest_{kind}.png"))
            if not pm.isNull():
                self.pm[kind] = pm.scaled(self.cs, self.cs, Qt.KeepAspectRatio, Qt.FastTransformation)
        self.opened = False
        self.vy = 0.0
        self.bounced = False
        self.landed = False
        self.frame = 0
        geo = pet.screen_geo()
        side = 1 if pet.x() + SIZE + self.cs + 20 < geo.right() else -1
        x = pet.x() + SIZE + 10 if side > 0 else pet.x() - self.cs - 10
        self.move(int(x), geo.top() - self.cs)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)

    def ground(self):
        return self.pet.screen_geo().bottom() - self.cs + 1

    def tick(self):
        self.frame += 1
        if not self.landed:
            self.vy += GRAVITY
            y = self.y() + self.vy
            if y >= self.ground():
                y = self.ground()
                if not self.bounced and self.vy > 6:
                    self.vy = -self.vy * 0.35
                    self.bounced = True
                else:
                    self.vy, self.landed = 0, True
                    self.pet.set_state("happy", 1.5)
            self.move(self.x(), int(y))
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        pm = self.pm.get("open" if self.opened else "closed")
        if pm is None:
            p.setBrush(QColor(156, 96, 52))
            p.setPen(QPen(QColor(70, 40, 26), 3))
            p.drawRect(4, self.cs // 3, self.cs - 8, self.cs * 2 // 3 - 4)
        else:
            dx = 0
            if self.landed and not self.opened and (self.frame // 3) % 30 in (0, 2):
                dx = 2                                    # 沒打開時偶爾抖一下
            elif self.landed and not self.opened and (self.frame // 3) % 30 == 1:
                dx = -2
            p.drawPixmap(dx, 0, pm)
        p.end()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or not self.landed:
            return
        self.opened = True
        self.update()
        self.pet.set_state("happy", 2)
        QTimer.singleShot(350, self.show_card)

    def show_card(self):
        dlg = StockDialog(self.data, pet_icon_pixmap(self.pet))
        dlg.finished.connect(lambda _: self.finish())
        dlg.show()
        self._dlg = dlg

    def finish(self):
        st = load_json(STATE_FILE, {})
        st["chest_opened_date"] = self.data["date"]
        save_json(STATE_FILE, st)
        self.close()
        self.deleteLater()
        self.pet.chest = None


def card_widget(dialog, min_width=380):
    dialog.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
    dialog.setAttribute(Qt.WA_TranslucentBackground)
    dialog.setMinimumWidth(min_width)
    card = QWidget(dialog)
    card.setObjectName("card")
    card.setStyleSheet("""
        #card { background: #FFF8F2; border: 3px solid #5A3A2E; border-radius: 16px; }
        QLabel { color: #4A2E26; }
        QPushButton { background: #F08024; color: white; border: none; border-radius: 10px;
                      padding: 8px 28px; font-size: 15px; font-weight: bold; }
        QPushButton:hover { background: #FF9640; }
    """)
    outer = QVBoxLayout(dialog)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.addWidget(card)
    lay = QVBoxLayout(card)
    lay.setContentsMargins(22, 18, 22, 18)
    lay.setSpacing(10)
    return lay


class StockDialog(QDialog):
    def __init__(self, data, icon_pm=None):
        super().__init__(None)
        self.setWindowTitle("台股收盤寶箱")
        lay = card_widget(self, 360)
        head = QHBoxLayout()
        chest_pm = QPixmap(str(CHEST_DIR / "chest_open.png"))
        if not chest_pm.isNull():
            ic = QLabel()
            ic.setPixmap(chest_pm.scaled(64, 64, Qt.KeepAspectRatio, Qt.FastTransformation))
            head.addWidget(ic)
        dt = datetime.datetime.strptime(data["date"], "%Y%m%d")
        wd = "一二三四五六日"[dt.weekday()]
        t = QLabel(f"台股收盤寶箱<br><span style='font-size:14px; font-weight:normal;'>"
                   f"{dt.year}/{dt.month:02d}/{dt.day:02d}（{wd}）收盤</span>")
        t.setTextFormat(Qt.RichText)
        t.setStyleSheet("font-size: 19px; font-weight: bold;")
        head.addWidget(t, 1)
        lay.addLayout(head)

        rows = ""
        for x in data["items"]:
            ch, pct = x["change"], x["pct"]
            if ch > 0:
                color, sign = "#D6303A", f"▲ {ch:,.2f}（+{pct:.2f}%）"     # 台股：紅漲
            elif ch < 0:
                color, sign = "#1E9A4A", f"▼ {abs(ch):,.2f}（{pct:.2f}%）"  # 綠跌
            else:
                color, sign = "#777777", "— 0.00（0.00%）"
            rows += (f"<tr><td style='padding:6px 10px 6px 0;'><b>{x['name']}</b><br>"
                     f"<span style='color:#8A6A5E;'>{x['code']}</span></td>"
                     f"<td align='right' style='padding:6px 0;'><span style='font-size:20px; font-weight:bold;'>"
                     f"{x['close']:,.2f}</span><br><span style='color:{color}; font-weight:bold;'>{sign}</span></td></tr>")
        body = QLabel(f"<table width='100%'>{rows}</table>")
        body.setTextFormat(Qt.RichText)
        body.setStyleSheet("font-size: 14px;")
        lay.addWidget(body)
        note = QLabel("資料來源：臺灣證券交易所")
        note.setStyleSheet("font-size: 11px; color: #A08878;")
        lay.addWidget(note)

        btn = QPushButton("確認")
        btn.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch(); row.addWidget(btn); row.addStretch()
        lay.addLayout(row)

    def showEvent(self, e):
        super().showEvent(e)
        scr = QApplication.primaryScreen().availableGeometry()
        self.adjustSize()
        self.move(scr.center().x() - self.width() // 2, scr.center().y() - self.height() // 2)

    def mousePressEvent(self, e):
        self._drag = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if getattr(self, "_drag", None) is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag)


# ======================= 圖片載入 =======================
STATES = ["idle", "walk", "sleep", "drag", "fall", "happy", "chase"]
FALLBACK = {"chase": "walk"}


def frame_no(path):
    tail = path.stem.split("_")[-1]
    return int(tail) if tail.isdigit() else 0


def load_folder(folder: Path):
    sprites = {}
    mode = Qt.FastTransformation if PIXEL_ART else Qt.SmoothTransformation
    for state in STATES:
        frames = []
        for f in sorted(folder.glob(f"{state}_*.png"), key=frame_no):
            pm = QPixmap(str(f))
            if not pm.isNull():
                frames.append(pm.scaled(SIZE, SIZE, Qt.KeepAspectRatio, mode))
        if frames:
            sprites[state] = frames
    return sprites


def load_variants(char=None):
    """讀取一個角色的所有造型：sprites/<角色>/<造型>/；舊版的 sprites/<造型>/ 也支援"""
    variants, meta = {}, {}
    root = SPRITE_DIR / char if char and (SPRITE_DIR / char).is_dir() else SPRITE_DIR
    if not root.is_dir():
        return variants, meta
    flat = load_folder(root)
    if flat:
        variants["base"] = flat
    for sub in sorted(p for p in root.iterdir() if p.is_dir()):
        if sub.name in CHARACTERS or sub.name == "items":
            continue
        s = load_folder(sub)
        if s:
            variants[sub.name] = s
    meta = load_json(root / "meta.json", {})
    return variants, meta


EGG_FRAMES = ["egg_0", "egg_1", "egg_2", "egg_crack_0", "egg_crack_1", "egg_bottom", "egg_top"]
HATCH_SWITCH = 120          # 第幾格換成新角色（30 FPS → 4 秒）
HATCH_END = 185


def load_egg():
    mode = Qt.FastTransformation if PIXEL_ART else Qt.SmoothTransformation
    eggs = {}
    for name in EGG_FRAMES:
        pm = QPixmap(str(SPRITE_DIR / "items" / f"{name}.png"))
        if not pm.isNull():
            eggs[name] = pm.scaled(SIZE, SIZE, Qt.KeepAspectRatio, mode)
    return eggs


def draw_fallback(p: QPainter, frame: int):
    """找不到 sprites 時畫一個簡單的圓形，避免程式空白"""
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(BODY_COLOR.darker(150), 3))
    p.setBrush(BODY_COLOR)
    bob = 3 * math.sin(frame * 0.12)
    p.drawEllipse(QRectF(SIZE * 0.2, SIZE * 0.35 + bob, SIZE * 0.6, SIZE * 0.6))


# ======================= 寵物視窗 =======================
class Pet(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(SIZE, SIZE)

        self.chars = {}
        for c in CHARACTERS:
            v, m = load_variants(c)
            if v and (SPRITE_DIR / c).is_dir():
                self.chars[c] = (v, m)
        if not self.chars:                                 # 舊版圖片結構
            self.chars["gecko"] = load_variants()
        want = S.get("character", "gecko")
        self.character = want if want in self.chars else next(iter(self.chars))
        self.variants, self.meta = self.chars[self.character]
        self.eggs = load_egg()
        self.hatch = None                                  # 孵蛋換場動畫進行中時是 dict
        self.state = "idle"
        self.state_left = FPS * 2
        self.direction = 1
        self.frame = 0
        self.vy = 0.0
        self.idle_time = 0
        self.press_pos = None
        self.drag_offset = None

        self.acc_mode = S["accessory_mode"] if S["accessory_mode"] in ACCESSORY_NAMES else "auto"
        self.device_name = ""
        self.accessory = "base" if self.acc_mode == "auto" else self.acc_mode
        self.on_status_changed = None

        # 衣服（依溫度）與寶箱
        self.outfit_mode = S["outfit_mode"] if S["outfit_mode"] in OUTFIT_NAMES else "auto"
        self.temperature = load_json(STATE_FILE, {}).get("last_temperature")
        self.outfit = "none"
        self.refresh_outfit(react=False)
        self.chest = None

        geo = self.screen_geo()
        self.move(geo.center().x() - SIZE // 2, self.ground_y())

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)

        if QMediaDevices is not None:
            self.media = QMediaDevices(self)
            self.media.audioOutputsChanged.connect(self.check_audio)
            self.audio_timer = QTimer(self)
            self.audio_timer.timeout.connect(self.check_audio)
            self.audio_timer.start(2000)
        self.check_audio(first=True)

    # ---------- 配件 ----------
    def check_audio(self, first=False):
        name = current_audio_device()
        if name != self.device_name:
            self.device_name = name
            print(f"[音訊裝置] {name or '(偵測不到)'}  →  {ACCESSORY_NAMES[classify_device(name)]}")
            if self.on_status_changed:
                self.on_status_changed()
        if self.acc_mode == "auto":
            self.set_accessory(classify_device(name), react=not first)

    def set_accessory(self, acc, react=True):
        if acc == self.accessory:
            return
        self.accessory = acc
        if react and self.state not in ("drag", "fall"):
            self.set_state("happy", 1.2)
        if self.on_status_changed:
            self.on_status_changed()
        self.update()

    def set_acc_mode(self, mode):
        self.acc_mode = mode
        self.set_accessory(classify_device(self.device_name) if mode == "auto" else mode)
        if self.on_status_changed:
            self.on_status_changed()

    def status_text(self):
        temp = f"{self.temperature:.1f}°C" if self.temperature is not None else "(還沒取得)"
        return (f"{char_name(self.character)}（桌面寵物 v{VERSION}）\n音訊裝置：{self.device_name or '(偵測不到)'}\n"
                f"配件：{ACCESSORY_NAMES[self.accessory]}（{ACCESSORY_NAMES[self.acc_mode]}）\n"
                f"{S['weather_city']}氣溫：{temp} → {OUTFIT_NAMES[self.outfit]}")

    # ---------- 切換角色（孵蛋動畫）----------
    def switch_character(self, char):
        if char == self.character or char not in self.chars or self.hatch:
            return
        self.hatch = {"t": 0, "to": char}
        self.state = "idle"
        self.drag_offset = None

    def finish_switch(self, char):
        self.character = char
        self.variants, self.meta = self.chars[char]
        save_setting("character", char)
        if self.on_status_changed:
            self.on_status_changed()

    # ---------- 衣服 ----------
    def refresh_outfit(self, react=True):
        if self.outfit_mode == "auto":
            new = outfit_for_temp(self.temperature) if S["weather_outfit"] else "none"
        else:
            new = self.outfit_mode
        if new != self.outfit:
            self.outfit = new
            if react and self.state not in ("drag", "fall"):
                self.set_state("happy", 1.2)
            if self.on_status_changed:
                self.on_status_changed()
            self.update()

    def on_weather(self, temp):
        self.temperature = temp
        st = load_json(STATE_FILE, {})
        st["last_temperature"] = temp
        save_json(STATE_FILE, st)
        self.refresh_outfit()
        if self.on_status_changed:
            self.on_status_changed()

    def set_outfit_mode(self, mode):
        self.outfit_mode = mode
        self.refresh_outfit()

    # ---------- 寶箱 ----------
    def on_stocks(self, data, force=False):
        if not S["stock_chest"] and not force:
            return
        opened = load_json(STATE_FILE, {}).get("chest_opened_date") or ""
        if (data["date"] > opened or force) and self.chest is None:
            self.chest = Chest(self, data)
            self.chest.show()

    # ---------- 位置 ----------
    def screen_geo(self):
        scr = self.screen() or QApplication.primaryScreen()
        return scr.availableGeometry()

    def ground_y(self):
        return self.screen_geo().bottom() - SIZE + 1

    # ---------- 狀態機 ----------
    def set_state(self, state, seconds=None):
        self.state = state
        if seconds is None:
            seconds = random.uniform(2, 5)
        self.state_left = int(seconds * FPS)
        if state == "walk":
            self.direction = random.choice([-1, 1])

    def choose_next(self):
        if self.idle_time > SLEEP_AFTER * FPS and random.random() < 0.5:
            self.set_state("sleep")
        elif self.state == "idle" and random.random() < 0.6:
            self.set_state("walk", random.uniform(2, 6))
        else:
            self.set_state("idle", random.uniform(1.5, 4))

    def tick(self):
        self.frame += 1
        self.idle_time += 1
        geo = self.screen_geo()
        x, y = self.x(), self.y()
        ground = self.ground_y()

        if self.hatch:                                  # 孵蛋中：停在地上不動
            self.hatch["t"] += 1
            t = self.hatch["t"]
            if t == HATCH_SWITCH:
                self.finish_switch(self.hatch["to"])
            if t >= HATCH_END:
                self.hatch = None
                self.idle_time = 0
                self.set_state("happy", 1.5)
            self.vy = 0
            self.move(int(x), int(ground))
            self.update()
            return

        if self.state in ("drag", "sleep"):
            pass
        elif self.state == "fall":
            self.vy += GRAVITY
            y += self.vy
            if y >= ground:
                y, self.vy = ground, 0
                self.set_state("idle", 1)
        else:
            if y < ground - 1:
                self.vy = 0
                self.set_state("fall")
            else:
                y = ground
                if self.state == "walk":
                    x += self.direction * WALK_SPEED
                    if x <= geo.left():
                        x, self.direction = geo.left(), 1
                    elif x + SIZE >= geo.right():
                        x, self.direction = geo.right() - SIZE, -1
                elif self.state == "chase":
                    target = QCursor.pos().x() - SIZE // 2
                    if abs(target - x) > 6:
                        self.direction = 1 if target > x else -1
                        x += self.direction * WALK_SPEED * 2
                    x = max(geo.left(), min(x, geo.right() - SIZE))
                self.state_left -= 1
                if self.state_left <= 0:
                    self.choose_next()

        self.move(int(x), int(y))
        self.update()

    # ---------- 繪圖 ----------
    def pick_frames(self):
        o = self.outfit
        order = [f"{self.accessory}_{o}", f"base_{o}", self.accessory, "base"] if o != "none" \
            else [self.accessory, "base"]
        order += list(self.variants)
        states = [self.state, FALLBACK.get(self.state), "idle"]
        for var in order:
            sprites = self.variants.get(var)
            if not sprites:
                continue
            for st in states:
                if st and st in sprites:
                    return sprites[st], st
        return None, None

    def sprite_to_screen(self, pm, x, y, w=0.0, h=0.0):
        sw, sh = self.meta.get("size", [pm.width(), pm.height()])
        scale = pm.width() / sw
        if self.direction < 0:
            x = sw - x - w
        ox = (SIZE - pm.width()) / 2
        oy = SIZE - pm.height()
        return QRectF(ox + x * scale, oy + y * scale, w * scale, h * scale)

    def paintEvent(self, event):
        p = QPainter(self)
        if self.hatch and self.eggs:
            self.paint_hatch(p)
        else:
            self.paint_character(p)
        p.end()

    def paint_egg(self, p, name, dx=0.0, dy=0.0, scale=1.0, opacity=1.0, rot=0.0):
        pm = self.eggs.get(name)
        if pm is None or opacity <= 0 or scale <= 0:
            return
        w, h = pm.width() * scale, pm.height() * scale
        p.save()
        p.setOpacity(max(0.0, min(1.0, opacity)))
        p.translate(SIZE / 2 + dx, SIZE + dy)           # 以蛋的底部中央為基準
        p.rotate(rot)
        p.drawPixmap(QRectF(-w / 2, -h, w, h), pm, QRectF(pm.rect()))
        p.restore()

    def paint_hatch(self, p):
        t = self.hatch["t"]
        if t < 18:                                       # 舊角色淡出，蛋「啵」一聲變出來
            self.paint_character(p, opacity=1 - t / 18)
            k = t / 18
            self.paint_egg(p, "egg_0", scale=min(1.0, k * 1.25) - max(0.0, k - 0.8) * 1.25)
        elif t < 78:                                     # 左右搖晃
            name = ["egg_1", "egg_0", "egg_2", "egg_0"][((t - 18) // 5) % 4]
            self.paint_egg(p, name)
        elif t < 98:                                     # 出現裂痕
            self.paint_egg(p, "egg_crack_0", dx=(1 if t % 4 < 2 else -1) * SIZE / 64)
        elif t < HATCH_SWITCH:
            self.paint_egg(p, "egg_crack_1", dx=(2 if t % 4 < 2 else -2) * SIZE / 64)
        else:                                            # 破殼而出！
            u = t - HATCH_SWITCH
            rise = max(0.0, 1 - u / 14)
            self.paint_character(p, oy=SIZE * 0.35 * rise)
            fade = 1.0 if u < 40 else 1 - (u - 40) / 20
            self.paint_egg(p, "egg_bottom", opacity=fade)
            if u < 40:
                s64 = SIZE / 64
                self.paint_egg(p, "egg_top", dx=-u * 1.6 * s64, dy=(-u * 2.6 + 0.09 * u * u) * s64,
                               rot=-u * 9, opacity=1 - u / 40)
            if u < 30:                                   # 閃亮亮的小星星
                p.save()
                p.setOpacity(1 - u / 30)
                p.setPen(QPen(QColor(255, 214, 90), max(1.0, SIZE / 64)))
                for k in range(6):
                    ang = k * math.pi / 3 + 0.4
                    r = SIZE * (0.18 + u * 0.012)
                    cx = SIZE / 2 + math.cos(ang) * r
                    cy = SIZE * 0.55 + math.sin(ang) * r * 0.7
                    a = SIZE * 0.04
                    p.drawLine(QPointF(cx - a, cy), QPointF(cx + a, cy))
                    p.drawLine(QPointF(cx, cy - a), QPointF(cx, cy + a))
                p.restore()

    def paint_character(self, p, oy=0.0, opacity=1.0):
        frames, st = self.pick_frames()
        if not frames:
            draw_fallback(p, self.frame)
            return
        p.save()
        p.setOpacity(opacity)
        p.translate(0, oy)

        idx = (self.frame // 6) % len(frames)
        pm = frames[idx]
        if self.direction < 0:
            pm = pm.transformed(QTransform().scale(-1, 1))
        p.drawPixmap((SIZE - pm.width()) // 2, SIZE - pm.height(), pm)

        dy = self.meta.get("dy", {}).get(f"{st}_{idx}", 0)
        p.setRenderHint(QPainter.TextAntialiasing)

        # 項圈上的名字（翻轉之後才畫，所以文字不會左右顛倒）
        tag = self.meta.get("tag")
        collar = char_name(self.character)
        if collar and tag:
            tx, ty, tw, th = tag
            rect = self.sprite_to_screen(pm, tx, ty + dy, tw, th)
            font = QFont()
            font.setFamilies(["Microsoft JhengHei", "Noto Sans CJK TC", "PingFang TC"])
            font.setBold(True)
            size = max(6, int(rect.height() * self.meta.get("tag_font", 0.72)))
            font.setPixelSize(size)
            while size > 6 and QFontMetrics(font).horizontalAdvance(collar) > rect.width() - 2:
                size -= 1
                font.setPixelSize(size)
            p.setFont(font)
            p.setPen(QColor(*self.meta["tag_color"]) if "tag_color" in self.meta else COLLAR_TEXT_COLOR)
            p.drawText(rect, Qt.AlignCenter, collar)

        zzz = self.meta.get("zzz")
        if self.state == "sleep" and zzz:
            pt = self.sprite_to_screen(pm, zzz[0], zzz[1] + dy)
            p.setPen(QColor(90, 110, 220))
            for i, fs in enumerate((12, 15, 18)):
                phase = (self.frame * 0.6 + i * 18) % 54
                font = QFont("Arial", 1, QFont.Bold)
                font.setPixelSize(fs)
                p.setFont(font)
                p.drawText(QPointF(pt.x() + i * 8 * (1 if self.direction > 0 else -1),
                                   pt.y() - phase * 0.4), "z")
        p.restore()

    # ---------- 滑鼠互動 ----------
    def mousePressEvent(self, e):
        if self.hatch:
            return
        if e.button() == Qt.LeftButton:
            gp = e.globalPosition().toPoint()
            self.press_pos = gp
            self.drag_offset = gp - self.pos()
            self.idle_time = 0

    def mouseMoveEvent(self, e):
        if self.drag_offset is None or not (e.buttons() & Qt.LeftButton):
            return
        gp = e.globalPosition().toPoint()
        if self.state != "drag" and (gp - self.press_pos).manhattanLength() > 5:
            self.state = "drag"
        if self.state == "drag":
            self.move(gp - self.drag_offset)

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or self.drag_offset is None:
            return
        self.drag_offset = None
        if self.state == "drag":
            self.vy = 0
            self.set_state("fall")
        else:
            self.set_state("happy", 1.5)

    def contextMenuEvent(self, e):
        self.idle_time = 0
        menu = build_menu(self, QApplication.instance().property("updater"))
        menu.exec(e.globalPos())


# ======================= 選單 =======================
def build_menu(pet: Pet, updater=None, parent=None):
    menu = QMenu(parent)
    for text, func in (("跳一下", lambda: pet.set_state("happy", 1.5)),
                       ("追滑鼠", lambda: pet.set_state("chase", 8)),
                       ("去睡覺", lambda: pet.set_state("sleep"))):
        act = QAction(text, menu)
        act.triggered.connect(func)
        menu.addAction(act)
    menu.addSeparator()

    acc_menu = menu.addMenu("耳機配件")
    group = QActionGroup(acc_menu)
    for mode in ("auto", "overear", "wired", "base"):
        label = ACCESSORY_NAMES[mode]
        if mode == "auto":
            label += f"（目前：{ACCESSORY_NAMES[classify_device(pet.device_name)]}）"
        act = QAction(label, acc_menu, checkable=True)
        act.setChecked(pet.acc_mode == mode)
        act.triggered.connect(lambda _=False, m=mode: pet.set_acc_mode(m))
        group.addAction(act)
        acc_menu.addAction(act)
    acc_menu.addSeparator()
    info = QAction(f"音訊裝置：{pet.device_name or '(偵測不到)'}", acc_menu)
    info.setEnabled(False)
    acc_menu.addAction(info)

    ch_menu = menu.addMenu("切換角色")
    cg = QActionGroup(ch_menu)
    for c in CHARACTERS:
        if c not in pet.chars:
            continue
        act = QAction(char_name(c), ch_menu, checkable=True)
        act.setChecked(pet.character == c)
        act.setEnabled(pet.hatch is None)
        act.triggered.connect(lambda _=False, cc=c: pet.switch_character(cc))
        cg.addAction(act)
        ch_menu.addAction(act)

    out_menu = menu.addMenu("衣服")
    og = QActionGroup(out_menu)
    for mode in ("auto", "short", "long", "none"):
        label = OUTFIT_NAMES[mode]
        if mode == "auto":
            t = f"{pet.temperature:.1f}°C" if pet.temperature is not None else "還沒取得氣溫"
            label += f"（{S['weather_city']} {t}）"
        act = QAction(label, out_menu, checkable=True)
        act.setChecked(pet.outfit_mode == mode)
        act.triggered.connect(lambda _=False, m=mode: pet.set_outfit_mode(m))
        og.addAction(act)
        out_menu.addAction(act)

    cached = load_json(STATE_FILE, {}).get("stock_data")
    if cached:
        again = QAction("再看一次台股收盤", menu)
        again.triggered.connect(lambda: StockDialog(cached, pet_icon_pixmap(pet)).exec())
        menu.addAction(again)
    menu.addSeparator()

    set_menu = menu.addMenu("設定")
    auto = QAction("開機自動啟動", set_menu, checkable=True)
    auto.setChecked(autostart_enabled())
    auto.triggered.connect(lambda on: set_autostart(on))
    set_menu.addAction(auto)
    if updater is not None:
        chk = QAction("立即檢查更新", set_menu)
        chk.triggered.connect(lambda: updater.check(manual=True))
        set_menu.addAction(chk)
    log = QAction("查看更新紀錄", set_menu)
    log.triggered.connect(lambda: show_full_changelog(pet))
    set_menu.addAction(log)
    opn = QAction("打開設定檔 user_settings.json", set_menu)
    opn.triggered.connect(lambda: os.startfile(str(SETTINGS_FILE)) if hasattr(os, "startfile") else None)
    set_menu.addAction(opn)
    rst = QAction("重新啟動", set_menu)
    rst.triggered.connect(restart_app)
    set_menu.addAction(rst)
    ver = QAction(f"目前版本 v{VERSION}", set_menu)
    ver.setEnabled(False)
    set_menu.addAction(ver)

    menu.addSeparator()
    quit_act = QAction("結束", menu)
    quit_act.triggered.connect(QApplication.quit)
    menu.addAction(quit_act)
    return menu


def pet_icon_pixmap(pet: Pet):
    frames, _ = pet.pick_frames()
    if frames:
        return frames[0]
    pm = QPixmap(SIZE, SIZE)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    draw_fallback(p, 0)
    p.end()
    return pm


def show_full_changelog(pet: Pet):
    changes = LOCAL.get("changes", {})
    vers = sorted(changes.items(), key=lambda x: parse_ver(x[0]), reverse=True)[:8]
    dlg = ChangelogDialog(f"大蛇丸更新紀錄（目前 v{VERSION}）", vers, pet_icon_pixmap(pet))
    dlg.exec()


# ======================= 主程式 =======================
def log_exception(exc_type, exc, tb):
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    try:
        with open(ERROR_LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("[%Y-%m-%d %H:%M:%S] v") + VERSION + "\n" + text + "\n")
    except OSError:
        pass
    sys.__excepthook__(exc_type, exc, tb)


def main():
    sys.excepthook = log_exception
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # 只允許同時執行一隻
    lock = QLockFile(QDir.tempPath() + "/desktop_pet_orochimaru.lock")
    if not lock.tryLock(100):
        print("大蛇丸已經在執行中了")
        return 0

    pet = Pet()
    pet.show()

    tray = QSystemTrayIcon(QIcon(pet_icon_pixmap(pet)), app)
    tray.setToolTip(pet.status_text())
    def on_status():
        tray.setToolTip(pet.status_text())
        tray.setIcon(QIcon(pet_icon_pixmap(pet)))
    pet.on_status_changed = on_status

    # 自動更新
    updater = Updater(app)
    app.setProperty("updater", updater)
    updater.updated.connect(lambda v: restart_app())
    updater.status.connect(lambda msg: tray.showMessage("大蛇丸", msg))
    tray_menu = build_menu(pet, updater)
    tray.setContextMenu(tray_menu)
    tray.activated.connect(lambda r: pet.setVisible(not pet.isVisible())
                           if r == QSystemTrayIcon.DoubleClick else None)
    tray.show()

    if S["auto_update"] and os.environ.get("DESKTOPPET_NO_UPDATE") != "1":
        QTimer.singleShot(5000, updater.check)                       # 開機 5 秒後檢查
        upd_timer = QTimer(app)
        upd_timer.timeout.connect(updater.check)
        upd_timer.start(int(float(S["update_check_hours"]) * 3600 * 1000))

    # 天氣與台股
    fetcher = InfoFetcher(app)
    app.setProperty("fetcher", fetcher)
    fetcher.weather.connect(pet.on_weather)
    fetcher.stocks.connect(pet.on_stocks)
    if os.environ.get("DESKTOPPET_NO_NETWORK") != "1":
        if S["weather_outfit"]:
            QTimer.singleShot(3000, fetcher.check_weather)
            w_timer = QTimer(app)
            w_timer.timeout.connect(fetcher.check_weather)
            w_timer.start(int(float(S["weather_check_minutes"]) * 60 * 1000))
        if S["stock_chest"]:
            cached = load_json(STATE_FILE, {}).get("stock_data")
            if cached:                                   # 有還沒打開的寶箱 → 開機就掉下來
                QTimer.singleShot(4000, lambda: pet.on_stocks(cached))
            QTimer.singleShot(8000, fetcher.check_stocks)
            s_timer = QTimer(app)
            s_timer.timeout.connect(fetcher.check_stocks)
            s_timer.start(20 * 60 * 1000)

    # 更新完第一次啟動 → 跳出更新內容
    pend = pending_changes()
    if pend:
        def show_changes():
            dlg = ChangelogDialog(pend[0], pend[1], pet_icon_pixmap(pet))
            dlg.finished.connect(lambda _: mark_seen())
            dlg.show()
            app.setProperty("changelog_dialog", dlg)
            pet.set_state("happy", 2)
        QTimer.singleShot(800, show_changes)

    code = app.exec()
    lock.unlock()
    return code


if __name__ == "__main__":
    sys.exit(main())
