# -*- coding: utf-8 -*-
"""
手機通知（Bark）：買房基金（模擬交易遊戲，台股、美股兩條支線）買進、賣出時，傳一則訊息到使用者的 iPhone。

- 只連 Bark 的推播伺服器 https://api.day.app（使用者 2026-12-23 同意）。
- 內容先在這台電腦加密（AES-128-CBC），Bark 和 Apple 的伺服器只看得到亂碼，手機上的 Bark 才解得開。
- 只傳：時間、股票、成交價、股數、賺賠、基金金額。
- Bark 的代碼、密碼、傳到哪一筆，都只存在這台電腦的 phone_token.json（不上傳、不進 GitHub、更新不會覆蓋）。
- 要傳什麼是看買房基金的存檔算出來的：傳到一半當機、斷線、重新開機都不會漏掉，也不會重複。
- 沒有用到 PySide6；測試時把 HTTP 換成假的，不會真的連線。
"""
import base64
import datetime
import hashlib
import http.client
import json
import os
import re
import secrets
import string
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import house_fund
import house_us

BARK_HOST = "api.day.app"
BARK_URL = f"https://{BARK_HOST}/push"
NOTE = "模擬交易遊戲，不是投資建議"
OUTER = "寵物傳來一則加密通知"             # 沒有加密的部分只有這一句；手機解開以後會換成真正的內容
GROUP = "寵物買房基金"
HOURS = (8, 22)                         # 早上 8 點到晚上 10 點才傳（半夜補做的交易、寫好的報告等天亮再說）
US_HOURS = (8, 24)                      # 美股支線晚上 10 點半（冬天 11 點半）才買賣：午夜以前都可以傳，但是用一般通知，不會打斷勿擾、睡眠模式
WEEK_HOUR = 10                          # 每週小報告：星期六 10 點以後
RETRY_MIN = (1, 2, 5, 10, 20, 30, 60)   # 傳不出去：幾分鐘後再試，越來越久，最久一小時一次
KEY_WAIT_MIN = 360                      # Bark 不認得代碼：要等使用者處理，6 小時才再試一次
TELL_AFTER = 3                          # 連續失敗幾次才在電腦上說（斷線一下子不用吵）
MAX_LINES = 8                           # 一次補很多筆：只寫最近幾筆（Apple 一則最多 4 KB）
WHY = {
    "net": "連不到 Bark（網路不通，或這裡的網路擋住 api.day.app）",
    "key": "Bark 不認得這個代碼（手機上的 Bark 刪掉重裝過，或代碼貼錯了）",
    "busy": "Bark 暫時不收（傳太多次或這裡的網路被限制）",
    "server": "Bark 的伺服器出了點問題",
}


# ---------------- 加密：AES-128-CBC＋PKCS7（Python 沒有內建；tests 用美國標準局和 Bark 官方的範例核對）----------------
def _make_sbox():
    box, p, q = [0] * 256, 1, 1
    while True:
        p ^= ((p << 1) ^ (0x1B if p & 0x80 else 0)) & 0xFF              # p 乘 3
        for k in (1, 2, 4):
            q ^= (q << k) & 0xFF                                        # q 除以 3（所以 q 永遠是 p 的倒數）
        q ^= 0x09 if q & 0x80 else 0
        x = q
        for k in (1, 2, 3, 4):
            x ^= ((q << k) | (q >> (8 - k))) & 0xFF
        box[p] = x ^ 0x63
        if p == 1:
            box[0] = 0x63
            return box


SBOX = _make_sbox()


def _double(a):
    return ((a << 1) ^ 0x1B) & 0xFF if a & 0x80 else a << 1


def _round_keys(key):
    w, rcon = [list(key[i:i + 4]) for i in range(0, 16, 4)], 1
    for i in range(4, 44):
        t = list(w[i - 1])
        if i % 4 == 0:
            t = [SBOX[b] for b in t[1:] + t[:1]]
            t[0] ^= rcon
            rcon = _double(rcon)
        w.append([a ^ b for a, b in zip(w[i - 4], t)])
    return [sum(w[i:i + 4], []) for i in range(0, 44, 4)]


def _block(keys, data):
    s = [a ^ b for a, b in zip(data, keys[0])]
    for r in range(1, 11):
        s = [SBOX[s[(i + 4 * (i % 4)) % 16]] for i in range(16)]        # 換字＋每一列往左移
        if r < 10:
            mixed = []
            for c in range(0, 16, 4):
                a = s[c:c + 4]
                t = a[0] ^ a[1] ^ a[2] ^ a[3]
                mixed += [a[k] ^ t ^ _double(a[k] ^ a[(k + 1) % 4]) for k in range(4)]
            s = mixed
        s = [a ^ b for a, b in zip(s, keys[r])]
    return bytes(s)


def aes_cbc(key, iv, data):
    if len(key) != 16 or len(iv) != 16:
        raise ValueError("密碼和開頭都要剛好 16 個字")
    pad = 16 - len(data) % 16
    data += bytes([pad]) * pad
    keys, prev, out = _round_keys(key), iv, []
    for i in range(0, len(data), 16):
        prev = _block(keys, bytes(a ^ b for a, b in zip(data[i:i + 16], prev)))
        out.append(prev)
    return b"".join(out)


def seal(password, data):
    """要傳的內容 → (密文, 這一則專用的亂數開頭)；跟 Bark「加密設置」的預設選項一樣：AES128、CBC、pkcs7"""
    iv = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(16))
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return base64.b64encode(aes_cbc(password.encode("ascii"), iv.encode("ascii"), raw)).decode("ascii"), iv


def new_password():
    """給使用者在手機上打的 16 個字。沒有容易看錯的 0 1 i l o；第一個是數字、英文不會連續超過 3 個：
    iPhone 才不會自動把字首變大寫，也不會當成英文單字自動改掉"""
    letters, digits = "abcdefghjkmnpqrstuvwxyz", "23456789"
    while True:
        s = secrets.choice(digits) + "".join(secrets.choice(letters + digits) for _ in range(15))
        if not re.search(r"[a-z]{4}", s):
            return s


def read_key(text):
    """使用者貼上的東西 → (代碼, 看不懂的原因)。整串網址、Bark 首頁複製的範例（curl …）、只有代碼都可以"""
    t = str(text or "").strip()
    m = re.search(r"(?:https?://)?((?:[\w-]+\.)+[a-z]{2,})(?::\d+)?(?:/([^\s'\"?#]*))?", t, re.I)
    if m:
        if m.group(1).lower() != BARK_HOST:
            return "", "server"
        key = (m.group(2) or "").split("/")[0]
        if key in ("", "push"):
            m = re.search(r"device_key[\"']?\s*[:=]\s*[\"']?([\w-]+)", t)
            key = m.group(1) if m else ""
    else:
        key = t.strip("'\"/ ")
    if key.lower() == "your_key":                         # Bark 還沒開通知的時候，範例裡寫的是 YOUR_KEY
        return "", "empty"
    return (key, "") if re.fullmatch(r"[A-Za-z0-9_-]{8,64}", key) else ("", "format")


# ---------------- 買房基金的存檔 → 通知的文字 ----------------
def is_us(view):
    """這是美股支線的資料嗎（台股、美股的錢和時間寫法不一樣）"""
    return (view or {}).get("_line") == "us"


def bag(view):
    return house_us.bag(view) if is_us(view) else house_fund.bag(view)


def _money(view, v):
    return f"{v:,.2f} 美元" if is_us(view) else f"{v:,.0f} 元"


def events(view):
    """一筆一筆的買賣，照實際做的先後排（no、sold = 第幾件；同時抱 2 支的話，先買的不一定先賣。v1.42 以前沒有記，照存檔的順序）。
    key 開頭是日期和時間"""
    out, v, us = [], view or {}, is_us(view)
    for t in list(v.get("trades") or []) + bag(v):
        b, s = (t["at"].split() + [""])[:2] if us else (t["date"], t.get("time") or "11:00"), ("", "")      # 美股記的是台灣時間
        if t.get("sell_date"):
            s = t["sell_at"].split() if us else (t["sell_date"], t.get("sell_time") or "10:00")
        for kind, date, hm, est in [("buy", b[0], b[1], t.get("est"))] + ([("sell", s[0], s[1], t.get("sell_est"))] if t.get("sell_date") else []):
            out.append({"kind": kind, "date": date, "time": hm, "est": bool(est), "t": t,
                        "key": f"{date} {hm} {kind} {t['code']}"})
    return sorted(out, key=lambda e: e["t"].get("no" if e["kind"] == "buy" else "sold", 0))


def _stock(t):
    return f"{t['code']} {t['name']}"


def _shares(t, kind):
    n = t["shares"] * (t.get("adj", 1.0) if kind == "sell" else 1)       # 抱的時候減資或分割過：賣掉的股數不一樣
    return f"{n:,.2f}".rstrip("0").rstrip(".")


def _pnl(view, t):
    v = round(t["pnl"], 2 if is_us(view) else None)
    text = "賺 " + _money(view, v) if v > 0 else "賠 " + _money(view, -v) if v < 0 else "不賺不賠"
    return text + (f"（{t['pnl_pct'] * 100:+.1f}%）" if v else "")


def _when(e):
    return f"{house_fund.mmdd(e['date'])} {e['time']}"


def _total(view):
    """現在一共有多少錢：現金＋股票現值（跟電腦上的資產總覽一樣）；舊的資料沒有就用買進的錢算"""
    t = view.get("_total")
    return house_fund.state_value(view) if t is None else t


def _fund(view):
    return ("美股支線現在 " if is_us(view) else "基金現在 ") + _money(view, _total(view))


def _extra(view, evs):
    """賠光重來、存到目標：多寫一行"""
    out = []
    if is_us(view):                                       # 美股支線的房子和輪數每天看，不是賣掉才看
        return out
    for e in evs:
        if e["kind"] == "sell" and view.get("goal_done") == e["date"]:
            out.append(f"存到 {house_fund.GOAL:,} 元，達成目標了！")
    last = next((e for e in reversed(events(view)) if e["kind"] == "sell"), None)
    if last and any(e["key"] == last["key"] for e in evs) and view.get("round", 1) > last["t"].get("round", 1):
        out.append(f"這一輪賠光了，第 {view['round']} 輪從 {house_fund.START_CASH:,} 元重新開始")
    return out


def trade_message(view, evs):
    """還沒傳的買賣 → 一則通知（好幾筆就合成一則：手機離線時，Apple 只會留最後一則）"""
    est, us = any(e["est"] for e in evs), is_us(view)
    if len(evs) == 1:
        e, t = evs[0], evs[0]["t"]
        title = ("買進 " if e["kind"] == "buy" else "賣出 ") + _stock(t)
        price = t["price"] if e["kind"] == "buy" else t["sell_price"]
        lines = [f"{_when(e)} 成交 {price:,.2f} {'美元' if us else '元'} × {_shares(t, e['kind'])} 股"]
        if e["kind"] == "sell":
            div = t.get("dividend") or 0
            lines.append(_pnl(view, t) + ("，含股息 " + _money(view, div) if div >= (0.005 if us else 0.5) else "") + "，" + _fund(view))
        else:
            now = any(p["date"] == t["date"] and p["code"] == t["code"] for p in bag(view))
            lines.append("共花 " + _money(view, t["cost"]) + ("，現金剩 " + _money(view, view["cash"]) if now else ""))
            sold = [x for x in events(view) if x["kind"] == "sell" and x["date"] == e["date"]]
            if sold:                                      # 同一天先賣再買：手機剛好漏掉上一則也看得到
                lines.append(f"今天 {sold[-1]['time']} 賣出 {_stock(sold[-1]['t'])}，{_pnl(view, sold[-1]['t'])}")
    else:
        same = len(evs) == 2 and evs[0]["date"] == evs[1]["date"]         # 同一天的兩筆：標題直接寫是哪兩支
        verb = {"buy": "買進 ", "sell": "賣出 "}
        title = (verb[evs[0]["kind"]] + _stock(evs[0]["t"]) + "、" + ("" if evs[0]["kind"] == evs[1]["kind"] else verb[evs[1]["kind"]])
                 + _stock(evs[1]["t"])) if same else f"{len(evs)} 筆買賣"
        lines = [f"（更早的 {len(evs) - MAX_LINES} 筆請看電腦）"] if len(evs) > MAX_LINES else []
        for e in evs[-MAX_LINES:]:
            t = e["t"]
            if e["kind"] == "buy":
                lines.append(f"{_when(e)} 買進 {_stock(t)}　{t['price']:,.2f} {'美元' if us else '元'} × {_shares(t, 'buy')} 股")
            else:
                lines.append(f"{_when(e)} 賣出 {_stock(t)}　{t['sell_price']:,.2f} {'美元' if us else '元'} × {_shares(t, 'sell')} 股，{_pnl(view, t)}")
        lines.append(_fund(view))
    lines += _extra(view, evs)
    if est:
        lines.append("這是補做的（當時電腦沒開或連不到網路），用的是那時候的真實股價" if us else "這是補做的（當時電腦沒開或連不到證交所），價格是估計的")
    return {"title": ("美股・" if us else "") + title, "body": "\n".join(lines + [NOTE]), "level": "active" if est or us else "timeSensitive",
            "tag": ("us " if us else "") + evs[0]["key"], "us_mark" if us else "mark": evs[-1]["key"]}


def _us_line(us):
    """小報告、測試通知裡的美股支線（一行）"""
    own, total = bag(us), _total(us)
    have = "手上 " + "、".join(f"{x['code']} {_shares(x, 'buy')} 股" for x in own) if own else "手上沒有股票"
    return f"美股支線 {_money(us, total)}（比本金 {(total / house_us.START_CASH - 1) * 100:+.1f}%），{have}" + ("（大盤保險擋著，先不買新的）" if us.get("_blocked") else "")


def week_message(view, week, us=None):
    """每週小報告：不管有沒有買賣都傳一則，沒收到就知道寵物停了"""
    y, w = week.split("-W")
    mon = datetime.date.fromisocalendar(int(y), int(w), 1)
    a, b = house_fund.ymd(mon), house_fund.ymd(mon + datetime.timedelta(days=4))
    sold = [t for t in view.get("trades") or [] if a <= t["sell_date"] <= b]
    pnl = round(sum(t["pnl"] for t in sold))
    span, own = f"{house_fund.mmdd(a)}～{house_fund.mmdd(b)}", house_fund.bag(view)
    lines = [f"{span} 賣出 {len(sold)} 筆，" + (f"賺 {pnl:,} 元" if pnl > 0 else f"賠 {-pnl:,} 元" if pnl < 0 else "不賺不賠") if sold
             else f"{span} 沒有賣出"]
    for pos in own:
        lh = house_fund.last_hold(view, pos)
        lines.append(f"手上 {_stock(pos)} {_shares(pos, 'buy')} 股，抱了 {pos.get('held', 0)} 天"
                     + (f"（{house_fund.mmdd(lh['date'])} 看是 {lh['chg'] * 100:+.1f}%）" if lh else ""))
    if not own:
        lp = view.get("last_pick") or {}
        lines.append("手上沒有股票" + ("（美股保險：S&P 500 轉弱，先不買新的）" if lp.get("type") == "rest" and lp.get("why") == "us" else ""))
    if us:
        lines.append(_us_line(us))
    return {"title": f"每週小報告：基金 {_total(view):,.0f} 元", "body": "\n".join(lines + [NOTE]),
            "level": "active", "tag": "week " + week, "week": week}


def test_message(view, us=None):
    lines = ["之後買進、賣出會像這樣跳出來"]
    if view:
        own = "、".join(f"{_stock(p)} {_shares(p, 'buy')} 股" for p in house_fund.bag(view))
        lines.append((f"現在手上：{own}，" if own else "現在手上沒有股票，")
                     + f"基金 {_total(view):,.0f} 元")
    if us:
        lines.append(_us_line(us))
    return {"title": "寵物連上你的手機了", "body": "\n".join(lines + [NOTE]), "level": "timeSensitive",
            "tag": "test " + secrets.token_hex(8), "test": True}


# ---------------- 連網（測試時換成假的 HTTP，不會真的連線）----------------
def http_post(data, timeout=15):
    """傳給 Bark → (狀態碼, 回應)；連不到就丟出 OSError"""
    req = urllib.request.Request(BARK_URL, data=json.dumps(data).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": "desktop-pet"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(4096)
    except urllib.error.HTTPError as err:
        with err:
            return err.code, err.read(4096)


HTTP = http_post


def read_answer(code, raw):
    """Bark 的回應 → 空字串＝成功，不然是 WHY 裡的原因"""
    try:
        js = json.loads(raw.decode("utf-8"))
        js = js if isinstance(js, dict) else {}
    except (ValueError, AttributeError):
        js = {}
    text = str(js.get("message") or "")
    if code == 200:
        return "" if js.get("code") == 200 else "net"     # 200 但不是 Bark 的回應：學校或公司的網路換成了擋網站的頁面
    if (code == 400 and js) or re.search(r"Unregistered|BadDeviceToken|ExpiredToken|device token", text):
        return "key"
    return "busy" if code in (403, 429) else "server" if js or code >= 500 else "net"


class Phone:
    """手機通知的設定和進度（phone_token.json）"""

    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.RLock()
        self.d = self.load()

    def load(self):
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            d = {}
        d = d if isinstance(d, dict) else {}
        out = {k: d[k] if isinstance(d.get(k), str) else "" for k in ("key", "password", "week", "ok")}
        out["mark"] = d["mark"] if isinstance(d.get("mark"), str) else None       # 傳到哪一筆；None = 還沒開始（以前的買賣不能傳）
        out["us_mark"] = d["us_mark"] if isinstance(d.get("us_mark"), str) else ""       # 美股支線傳到哪一筆；v1.44 以前沒有記 = 美股支線剛開始，全部都是新的
        if not re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d", out["ok"]):
            out["ok"] = ""
        f = d.get("fail")
        out["fail"] = f if isinstance(f, dict) and isinstance(f.get("n"), int) and isinstance(f.get("next"), (int, float)) \
            and 0 <= f["next"] < 1e11 and f.get("why") in WHY else None
        return out

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, self.path)
        except OSError as err:
            print("[手機通知] 寫入設定失敗：", err)

    # ---------- 設定 ----------
    def ready(self):
        return bool(self.d["key"]) and len(self.d["password"]) == 16 and self.d["password"].isascii()

    def started(self):
        """設定好、也開始通知了（begin 記過從哪一筆開始）"""
        return self.ready() and self.d["mark"] is not None

    def password(self, new=False):
        """手機和電腦共用的 16 個字；第一次打開視窗就存起來（關掉再開還是同一組）"""
        with self.lock:
            if new or len(self.d["password"]) != 16 or not self.d["password"].isascii():
                self.d["password"], self.d["ok"] = new_password(), ""
                self.save()
            return self.d["password"]

    def set_key(self, text):
        """存 Bark 的代碼 → 空字串＝好了，不然是看不懂的原因"""
        key, why = read_key(text)
        if key and key != self.d["key"]:
            with self.lock:
                self.d.update(key=key, ok="", fail=None)
                self.save()
        return why

    def begin(self, view, us=None):
        """打開通知：以前的買賣不用再傳，從現在開始"""
        evs, us_evs = events(view), events(us)
        with self.lock:
            self.d.update(mark=evs[-1]["key"] if evs else "", us_mark=us_evs[-1]["key"] if us_evs else "", week=max((view or {}).get("reports") or [""]), fail=None)
            self.save()

    def skip_weeks(self, view):
        """每週小報告重新打開：以前的不用補傳"""
        with self.lock:
            self.d["week"] = max((view or {}).get("reports") or [""])
            self.save()

    def forget(self):
        """取消連結：代碼、密碼、進度都刪掉"""
        with self.lock:
            for p in (self.path, self.path.with_suffix(".tmp")):
                try:
                    p.unlink()
                except OSError:
                    pass
            self.d = self.load()

    # ---------- 要傳什麼 ----------
    def pending(self, view):
        """還沒傳過的買賣（舊 → 新）"""
        evs, mark = events(view), self.d["us_mark" if is_us(view) else "mark"] or ""
        for i in range(len(evs) - 1, -1, -1):
            if evs[i]["key"] == mark:
                return evs[i + 1:]
        return [e for e in evs if e["key"][:14] > mark[:14]]             # 歸零重新開始過，找不到上次那一筆：只看比較晚的

    def next_message(self, view, now=None, weekly=True, us=None):
        """現在該傳哪一則（先台股、再美股、最後每週小報告）；沒有就回傳 None"""
        now = now or house_fund.now_tw()
        f, ts = self.d["fail"], now.timestamp()
        if not self.started() or f and 0 < f["next"] - ts <= KEY_WAIT_MIN * 60:      # 剛剛失敗：等一下再試（電腦時間亂跳的話不要一直等）
            return None
        day = HOURS[0] <= now.hour < HOURS[1]
        for v in ([view] if view and day else []) + ([us] if us and US_HOURS[0] <= now.hour < US_HOURS[1] else []):
            evs = self.pending(v)
            if evs:
                return trade_message(v, evs)
        weeks = [w for w in (view or {}).get("reports") or {} if w > self.d["week"]]
        if weekly and weeks and day and now.hour >= WEEK_HOUR:
            return week_message(view, max(weeks), us)
        return None

    # ---------- 傳出去（在背景執行緒）----------
    def packet(self, msg):
        inner = {"title": msg["title"], "body": msg["body"], "group": GROUP, "level": msg["level"]}
        cipher, iv = seal(self.d["password"], inner)
        # id：萬一其實有送到、只是回應斷掉，重傳會蓋掉手機上原本那一則，不會變成兩則（看不出內容的亂碼）
        tag = hashlib.sha256(f"{self.d['password']}|{msg['tag']}".encode("utf-8")).hexdigest()[:32]
        return {"device_key": self.d["key"], "id": tag, "body": OUTER, "ciphertext": cipher, "iv": iv}

    def send(self, msg, now=None):
        """→ (有沒有送到, 原因)。成功才記「傳到這一筆」"""
        if not self.ready():
            return False, "key"
        try:
            code, raw = HTTP(self.packet(msg))
            why = read_answer(code, raw)
        except (OSError, ValueError, http.client.HTTPException) as err:  # 斷線、逾時、憑證不對、被擋、回應亂七八糟
            print("[手機通知] 連不到 Bark：", type(err).__name__)
            why = "net"
        now = now or house_fund.now_tw()
        with self.lock:
            if not self.ready():                                         # 傳到一半按了「取消連結」：不要再寫回檔案
                return not why, why
            if not why:
                self.d.update(ok=now.strftime("%Y-%m-%d %H:%M"), fail=None)
                for k in ("mark", "us_mark", "week"):
                    if k in msg:
                        self.d[k] = msg[k]
            elif not msg.get("test"):
                f = self.d["fail"] or {"n": 0, "told": ""}
                n = f["n"] + 1
                wait = KEY_WAIT_MIN if why == "key" else RETRY_MIN[min(n, len(RETRY_MIN)) - 1] if why == "net" else 60 if why == "busy" \
                    else RETRY_MIN[min(n + 1, len(RETRY_MIN)) - 1]
                self.d["fail"] = {"n": n, "next": now.timestamp() + wait * 60, "why": why, "told": f.get("told") or ""}
            self.save()
        return not why, why

    def should_tell(self, now=None):
        """一直傳不出去 → 要不要在電腦上說一聲（一天最多一次）；回傳要說的原因"""
        f, today = self.d["fail"], house_fund.ymd((now or house_fund.now_tw()).date())
        if not f or f.get("told") == today or (f["why"] != "key" and f["n"] < TELL_AFTER):
            return ""
        with self.lock:
            f["told"] = today
            self.save()
        return WHY[f["why"]]

    def status(self, on, now=None):
        """設定視窗和選單上的一句話"""
        if not self.ready():
            return "還沒設定"
        f = self.d["fail"]
        if on and f:
            again = datetime.datetime.fromtimestamp(f["next"], house_fund.TW_TZ)
            return f"傳不出去：{WHY[f['why']]}，{again:%H:%M} 再試"
        ok = self.d["ok"]
        return ("開著" if on else "關著") + (f"，上次送到 {int(ok[5:7])}/{int(ok[8:10])} {ok[11:]}" if ok else "")
