"""
寵物買房基金：模擬股票交易遊戲（計算的部分，沒有畫面，方便測試）

玩法（使用者 2026-12-22 決定）：
  - 本金 1,000 元遊戲幣，目標 100,000 元的「寵物買房基金」，沒有時間限制
  - 每個交易日 11:00 從上市股票挑一支買零股，下一個交易日 10:00 賣掉（隔夜，不當沖）
  - 扣真實成本：元大手續費 0.1425% × 折扣（使用者買 4,750 元收 4 元 ≈ 6 折，零股最低 1 元）、
    賣出證交稅 0.3%、零股價差
  - 預估賺不過成本 → 休息一天，但還是報告最看好的標的
  - 電腦沒開 → 一樣交易：用證交所當天公布的開盤價和均價估算「當時的股價」
  - 賠光（剩不到 100 元）→ 直接開始下一輪，模型學到的東西留著
  - 每週末：復盤報告＋重新調整每個線索的比重（每次只往新答案走一部分，越來越準）

資料只用臺灣證券交易所：www.twse.com.tw（每日收盤行情、三大法人）、mis.twse.com.tw（即時行情）。
這是遊戲：不連券商、不會真的下單，也不是投資建議。
"""
import copy
import datetime
import json
import math
import os
import re
import ssl
import threading
import time
import urllib.request
from pathlib import Path

TW_TZ = datetime.timezone(datetime.timedelta(hours=8))

MI_URLS = ("https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date={date}&type=ALLBUT0999&response=json",
           "https://www.twse.com.tw/exchangeReport/MI_INDEX?response=json&date={date}&type=ALLBUT0999")
T86_URLS = ("https://www.twse.com.tw/rwd/zh/fund/T86?date={date}&selectType=ALLBUT0999&response=json",
            "https://www.twse.com.tw/fund/T86?response=json&date={date}&selectType=ALLBUT0999")
MIS_URL = "https://mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch={ch}&json=1&delay=0"
MIS_REFERER = "https://mis.twse.com.tw/stock/index.jsp"

START_CASH = 1000
GOAL = 100000
BROKE_BELOW = 100                 # 剩不到 100 元就算賠光 → 下一輪
FEE_RATE = 0.001425               # 手續費（打折前）
TAX_RATE = 0.003                  # 證券交易稅（賣出時收；不是當沖，所以是 0.3%）
DEFAULT_CFG = {"discount": 0.6, "fee_min": 1, "slip": 0.001, "margin": 1.0}

KEEP_DAYS = 45                    # 電腦裡留幾個交易日的全市場資料（算線索＋讓模型學）
INST_DAYS = 30                    # 三大法人抓最近幾天
FETCH_SPAN = 80                   # 最多往回找 80 天（45 個交易日＋過年等連假）
HISTORY_NEED = 11                 # 算線索要連續 11 個交易日
TRAIN_DAYS = 30                   # 每週用最近 30 個交易日重新學
WARM_DAYS = 25                    # 第一次有這麼多天的資料就先學一次
MIN_PRICE = 10
MIN_VOLUME = 2_000_000            # 成交量至少 2,000 張，零股才比較買得到、賣得掉
N_CANDIDATES = 40
REQUEST_GAP = 3.5                 # 證交所有頻率限制：每次查詢間隔 3.5 秒
RETRY_SEC = 15 * 60
SELL_START = 10 * 60
BUY_START, BUY_END = 11 * 60, 13 * 60 + 25
MARKET_CLOSE = 13 * 60 + 30
MI_READY = 14 * 60 + 30           # 每日收盤行情大約這時候出來
T86_READY = 16 * 60 + 30          # 三大法人大約這時候出來
BLEND = 0.3                       # 每週只往新答案走 30%（不會因為一週運氣就整個亂改）
RIDGE_N = 300                     # 研究給的起始比重，算 300 筆資料的份量
HALF_LIFE = 15                    # 越近的資料越重要：15 個交易日前的資料只算一半

STAGES = [(1000, "空地"), (2000, "打地基"), (5000, "蓋牆壁"), (10000, "蓋屋頂"),
          (20000, "裝門窗"), (50000, "小花園"), (100000, "搬進新家")]
STAGE_SHORT = ["1千", "2千", "5千", "1萬", "2萬", "5萬", "10萬"]

# 線索：(代號, 名稱, 研究給的起始比重, 說明)。比重 = 這個線索強 1 個標準差時，預估隔天多漲幾 %
FEATURES = [
    ("vol", "昨天爆量", 0.0010, "昨天成交量比前 5 天平均大很多（研究：成交量突然變大的股票之後常比較強）"),
    ("mom", "最近一週漲勢", 0.0005, "最近 5 個交易日漲了多少（研究：強勢股的報酬多半發生在晚上到隔天開盤）"),
    ("ret1", "昨天漲跌", 0.0000, "昨天漲或跌了多少（先不給分，讓寵物自己學）"),
    ("inst", "外資投信買超", 0.0008, "昨天外資＋投信買超佔成交量的比例"),
    ("risk", "波動大小", -0.0005, "最近 10 天每天漲跌的幅度，太大扣分（避免隔天暴跌）"),
    ("flip", "漲停爆量", -0.0030, "昨天漲停又爆量：常有隔日沖大戶，隔天早上會賣"),
    ("close", "昨天收在高點", 0.0005, "昨天收盤價靠近當天最高價，代表買的人多"),
    ("gap", "今天跳空", -0.0005, "今天開盤比昨天收盤高或低多少（跳太多容易拉回）"),
    ("am", "早盤走勢", 0.0008, "今天開盤到 11 點的漲跌（研究：早盤方向對之後有一點預測力）"),
]
KEYS = [k for k, *_ in FEATURES]
NAMES = {k: n for k, n, *_ in FEATURES}
PRIOR = {k: w for k, _, w, _ in FEATURES}
DESC = {k: d for k, _, _, d in FEATURES}
BINARY = {"flip"}
INTRADAY = ("gap", "am")
DAILY_KEYS = [k for k in KEYS if k not in INTRADAY]
DAILY_CONT = [k for k in DAILY_KEYS if k not in BINARY]
DEFAULT_SCALES = {"vol": 0.5, "mom": 0.05, "ret1": 0.025, "inst": 0.05, "risk": 0.01, "close": 0.3,
                  "gap": 0.01, "am": 0.01}
WEEKDAY = "一二三四五六日"


# ---------------- 小工具 ----------------
def ymd(d):
    return d.strftime("%Y%m%d")


def to_date(s):
    return datetime.date(int(s[:4]), int(s[4:6]), int(s[6:8]))


def prev_weekday(d):
    d -= datetime.timedelta(days=1)
    while d.weekday() >= 5:
        d -= datetime.timedelta(days=1)
    return d


def week_monday(d):
    return d - datetime.timedelta(days=d.weekday())


def week_id(monday):
    y, w, _ = monday.isocalendar()
    return f"{y}-W{w:02d}"


def day_label(s):
    d = to_date(s)
    return f"{d.month}/{d.day}（{WEEKDAY[d.weekday()]}）"


def mmdd(s):
    return f"{int(s[4:6])}/{int(s[6:8])}"


def now_tw():
    return datetime.datetime.now(TW_TZ)


def strip_tags(text):
    return re.sub(r"<[^>]*>", "", str(text or ""))


def num(text):
    """'1,234.50' → 1234.5；'--'、'-'、空白 → None"""
    t = strip_tags(text).replace(",", "").strip()
    try:
        v = float(t)
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def clip(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def median(xs):
    s = sorted(xs)
    if not s:
        return 0.0
    m = len(s) // 2
    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2


def stdev(xs):
    if len(xs) < 2:
        return 0.0
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def corr(xs, ys):
    n = len(xs)
    if n < 3:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    return sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else 0.0


def _read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _write_json(path, data, compact=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")) if compact \
        else json.dumps(data, ensure_ascii=False, indent=1)
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)                       # 先寫暫存檔再換掉：當機也不會把存檔弄壞


# ---------------- 連網（測試時換成假的 HTTP，不會真的連線）----------------
def _twse_context():
    ctx = ssl.create_default_context()
    if hasattr(ssl, "VERIFY_X509_STRICT"):        # 證交所憑證在 Python 3.13+ 的嚴格檢查下會失敗（仍然驗證憑證）
        ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return ctx


def http_json(url, referer=None, timeout=20):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) desktop-pet",
               "Accept": "application/json,text/plain,*/*"}
    if referer:
        headers["Referer"] = referer
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout, context=_twse_context()) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


HTTP = http_json
SLEEP = time.sleep


# ---------------- 解析證交所資料 ----------------
def find_table(js, need):
    """新版（tables）和舊版（fields9/data9）格式都看，找到欄位名稱包含 need 的那張表"""
    cands = []
    for t in js.get("tables") or []:
        if isinstance(t, dict):
            cands.append((t.get("fields") or [], t.get("data") or []))
    for i in range(1, 12):
        cands.append((js.get(f"fields{i}") or [], js.get(f"data{i}") or []))
    cands.append((js.get("fields") or [], js.get("data") or []))
    for fields, data in cands:
        if fields and all(any(n in str(f) for f in fields) for n in need):
            return [str(f) for f in fields], data
    return None, None


def _col(fields, *names):
    for name in names:
        for i, f in enumerate(fields):
            if name in f:
                return i
    return None


def parse_mi_index(js):
    """每日收盤行情（全部上市股票）→ {"s": {代號: [開, 高, 低, 收, 成交股數, 成交金額, 漲跌]}, "names", "idx"}
    只留 4 位數、不是 0 開頭的個股（排除 ETF、權證）。沒有資料（放假）回傳 None"""
    if not isinstance(js, dict) or js.get("stat") != "OK":
        return None
    fields, data = find_table(js, ("證券代號", "收盤價"))
    if not fields:
        return None
    ic, inm = _col(fields, "證券代號"), _col(fields, "證券名稱")
    iv, ia = _col(fields, "成交股數"), _col(fields, "成交金額")
    io, ih, il, icl = _col(fields, "開盤價"), _col(fields, "最高價"), _col(fields, "最低價"), _col(fields, "收盤價")
    isg, ich = _col(fields, "漲跌(+/-)", "漲跌"), _col(fields, "漲跌價差")
    if None in (ic, iv, ia, io, ih, il, icl):
        return None
    stocks, names = {}, {}
    for row in data:
        try:
            code = str(row[ic]).strip()
            if not (len(code) == 4 and code.isdigit() and code[0] != "0"):
                continue
            o, h, lo, c = num(row[io]), num(row[ih]), num(row[il]), num(row[icl])
            vol, val = num(row[iv]), num(row[ia])
            if not (o and h and lo and c and vol and val):
                continue                                  # 今天沒有成交
            chg = num(row[ich]) if ich is not None else None
            sign = strip_tags(row[isg]) if isg is not None else ""
            if "X" in sign.upper() or chg is None:
                chg = None                                # 除權息：漲跌要另外算
            elif "-" in sign:
                chg = -abs(chg)
            stocks[code] = [o, h, lo, c, int(vol), int(val), chg]
            if inm is not None:
                names[code] = str(row[inm]).strip()
        except (IndexError, TypeError):
            continue
    if not stocks:
        return None
    idx = None
    f2, d2 = find_table(js, ("指數", "收盤指數"))
    if f2:
        for row in d2:
            if row and "發行量加權股價指數" in str(row[0]):
                idx = num(row[_col(f2, "收盤指數")])
                break
    return {"s": stocks, "names": names, "idx": idx}


def parse_t86(js):
    """三大法人買賣超 → {代號: [外資買賣超股數, 投信買賣超股數]}；沒有資料回傳 None"""
    if not isinstance(js, dict) or js.get("stat") != "OK":
        return None
    fields, data = find_table(js, ("證券代號", "投信買賣超"))
    if not fields:
        return None
    ic = _col(fields, "證券代號")
    ifr = _col(fields, "外陸資買賣超股數(不含外資自營商)", "外陸資買賣超", "外資買賣超")
    itr = _col(fields, "投信買賣超")
    out = {}
    for row in data:
        try:
            code = str(row[ic]).strip()
            if len(code) != 4 or not code.isdigit():
                continue
            out[code] = [int(num(row[ifr]) or 0) if ifr is not None else 0, int(num(row[itr]) or 0)]
        except (IndexError, TypeError):
            continue
    return out


def _first_price(text):
    for part in str(text or "").split("_"):
        v = num(part)
        if v and v > 0:
            return v
    return None


def parse_mis(js):
    """即時行情 → {"date": 'YYYYMMDD', "q": {代號: {price, open, prev, up, ...}}}
    z=成交價（沒有就用最佳買賣價的中間）、o=開盤、y=昨收、u=漲停價、d=日期"""
    q, date = {}, None
    for m in (js or {}).get("msgArray") or []:
        code = str(m.get("c", "")).strip()
        if not code:
            continue
        date = date or m.get("d")
        z = num(m.get("z"))
        bid, ask = _first_price(m.get("b")), _first_price(m.get("a"))
        price = z if z and z > 0 else ((bid + ask) / 2 if bid and ask else (bid or ask))
        q[code] = {"price": price, "open": num(m.get("o")), "prev": num(m.get("y")), "up": num(m.get("u")),
                   "bid": bid, "ask": ask, "name": m.get("n") or code, "time": m.get("t", "")}
    return {"date": date, "q": q}


# ---------------- 全市場資料（存在電腦裡）----------------
class Market:
    def __init__(self, data=None):
        d = data if isinstance(data, dict) and data.get("v") == 1 else {}
        self.d = {"v": 1, "days": d.get("days") or {}, "closed": d.get("closed") or [],
                  "names": d.get("names") or {}, "tries": d.get("tries") or {}}

    @property
    def days(self):
        return self.d["days"]

    def dates(self):
        return sorted(self.days)

    def closed(self):
        return set(self.d["closed"])

    def name(self, code):
        return self.d["names"].get(code, code)

    def row(self, date, code):
        return (self.days.get(date) or {}).get("s", {}).get(code)

    def add_day(self, date, parsed):
        old = self.days.get(date) or {}
        self.days[date] = {"s": parsed["s"], "idx": parsed.get("idx"), "i": old.get("i")}
        self.d["names"].update(parsed.get("names") or {})
        if date in self.d["closed"]:
            self.d["closed"].remove(date)

    def add_inst(self, date, inst):
        if date in self.days:
            self.days[date]["i"] = inst

    def mark_closed(self, date):
        if date not in self.d["closed"] and date not in self.days:
            self.d["closed"].append(date)
            self.d["closed"].sort()

    def trim(self):
        ds = self.dates()
        for old in ds[:-KEEP_DAYS]:
            del self.days[old]
        ds = self.dates()
        if ds:
            cut = ymd(to_date(ds[-1]) - datetime.timedelta(days=FETCH_SPAN + 10))
            self.d["closed"] = [c for c in self.d["closed"] if c >= cut]
        now = time.time()
        self.d["tries"] = {k: v for k, v in self.d["tries"].items() if now - v[0] < 3 * 86400}


# ---------------- 成本 ----------------
def fee(amount, cfg):
    """手續費：成交金額 × 0.1425% × 折扣，元以下捨去，最低 fee_min 元"""
    if amount <= 0:
        return 0
    return max(int(cfg["fee_min"]), int(math.floor(amount * FEE_RATE * cfg["discount"] + 1e-9)))


def tax(amount):
    return int(math.floor(amount * TAX_RATE + 1e-9))


def plan_buy(cash, price, cfg):
    """用手上的錢最多能買幾股（零股）"""
    px = price * (1 + cfg["slip"])
    shares = int(cash // (px * (1 + FEE_RATE * cfg["discount"]))) if px > 0 else 0
    while shares > 0 and shares * px + fee(shares * px, cfg) > cash + 1e-9:
        shares -= 1
    amt = shares * px
    return {"shares": shares, "px": px, "amount": amt, "fee": fee(amt, cfg) if shares else 0}


def sell_result(shares, price, cfg):
    px = price * (1 - cfg["slip"])
    amt = shares * px
    f, t = fee(amt, cfg), tax(amt)
    return {"px": px, "amount": amt, "fee": f, "tax": t, "net": amt - f - t}


def cost_rate(cash, price, cfg):
    """價格不變的話，買進再賣出會賠掉幾 %（手續費＋稅＋零股價差）"""
    b = plan_buy(cash, price, cfg)
    if not b["shares"]:
        return None
    s = sell_result(b["shares"], price, cfg)
    spent = b["amount"] + b["fee"]
    return (spent - s["net"]) / spent


# ---------------- 線索 ----------------
def _ret(row, prev):
    c, chg = row[3], row[6]
    if chg is not None and c - chg > 0:
        return chg / (c - chg)
    return c / prev[3] - 1 if prev and prev[3] > 0 else 0.0


def daily_feats(market, dates, p):
    """用到前一個交易日（dates[p]）為止的資料，算每支股票的日線索"""
    if p < HISTORY_NEED - 1 or p >= len(dates):
        return {}
    hist = [market.days[dates[k]]["s"] for k in range(p - HISTORY_NEED + 1, p + 1)]
    inst = market.days[dates[p]].get("i") or {}
    out = {}
    for code, row in hist[-1].items():
        o, h, lo, c, vol, val, chg = row
        if c < MIN_PRICE or vol < MIN_VOLUME:
            continue
        rows = [hd.get(code) for hd in hist]
        if any(r is None for r in rows):
            continue
        rets = [_ret(rows[k], rows[k - 1]) for k in range(1, len(rows))]
        base = sum(r[4] for r in rows[-6:-1]) / 5
        fi = inst.get(code)
        f = {"vol": math.log(max(vol, 1) / max(base, 1)),
             "mom": c / rows[-6][3] - 1 if rows[-6][3] > 0 else 0.0,
             "ret1": rets[-1],
             "inst": clip((fi[0] + fi[1]) / vol, -1.0, 1.0) if fi else 0.0,
             "risk": stdev(rets),
             "flip": 1.0 if rets[-1] >= 0.09 and vol >= 1.5 * base else 0.0,
             "close": (c - lo) / (h - lo) if h > lo else 0.5}
        out[code] = {"f": f, "c": c, "volx": vol / base if base else 1.0}
    return out


def standardize(rows, scales, keys):
    """每個線索減掉當天的中位數、除以平常的幅度 → 大約 -3～3 的分數；不在 keys 裡的算 0"""
    meds = {k: median([r[k] for r in rows]) for k in keys}
    out = []
    for r in rows:
        z = {}
        for k in KEYS:
            if k in BINARY:
                z[k] = float(r.get(k, 0.0))
            elif k in keys:
                z[k] = clip((r[k] - meds[k]) / (scales.get(k) or 1.0), -3.0, 3.0)
            else:
                z[k] = 0.0
        out.append(z)
    return out


def est_open_price(row):
    """電腦沒開時估 10:00 的價格：開盤價和當天均價的中間"""
    return (row[0] + row[5] / row[4]) / 2 if row and row[4] else None


def est_noon_price(row):
    """電腦沒開時估 11:00 的價格：當天均價（成交金額 ÷ 成交股數）"""
    return row[5] / row[4] if row and row[4] else None


def reason_text(k, raw, est=False):
    v = raw.get(k, 0.0)
    if k == "vol":
        return f"昨天爆量（成交量是前 5 天平均的 {raw.get('volx', 1):.1f} 倍）"
    if k == "mom":
        return f"最近一週{'漲' if v >= 0 else '跌'}了 {abs(v) * 100:.1f}%"
    if k == "ret1":
        return f"昨天{'漲' if v >= 0 else '跌'}了 {abs(v) * 100:.1f}%"
    if k == "inst":
        return f"外資＋投信昨天{'買超' if v >= 0 else '賣超'}，佔成交量 {abs(v) * 100:.0f}%"
    if k == "risk":
        return f"走勢比較穩（最近每天大約漲跌 {v * 100:.1f}%）"
    if k == "flip":
        return "昨天漲停又爆量"
    if k == "close":
        return f"昨天收在接近最高價的位置（{v * 100:.0f}%）"
    if k == "gap":
        return f"今天開盤{'跳空上漲' if v >= 0 else '跳空下跌'} {abs(v) * 100:.1f}%"
    if k == "am":
        return f"今天{'（估算）' if est else '開盤到 11 點'}{'漲' if v >= 0 else '跌'}了 {abs(v) * 100:.1f}%"
    return NAMES.get(k, k)


def reasons(cand, w, est=False, n=3):
    contrib = sorted(((w[k] * cand["z"][k], k) for k in KEYS), reverse=True)
    out = [reason_text(k, cand["raw"], est) for val, k in contrib if val > 0][:n]
    return out or ["其他候選都更不看好，它相對最好"]


# ---------------- 模型：每週重新學 ----------------
def solve(a, b):
    """解 a x = b（高斯消去法）；解不出來回傳 None"""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-12:
            return None
        m[col], m[piv] = m[piv], m[col]
        for r in range(n):
            if r != col and m[r][col]:
                f = m[r][col] / m[col][col]
                for c in range(col, n + 1):
                    m[r][c] -= f * m[col][c]
    return [m[i][n] / m[i][i] for i in range(n)]


def fit_ridge(samples, prior, lam=RIDGE_N, half_life=HALF_LIFE):
    """加權最小平方法（越近的資料越重要），比重往研究給的起始值拉一點（不會學出奇怪的答案）"""
    if not samples:
        return None
    order = sorted({s[0] for s in samples})
    age = {d: len(order) - 1 - i for i, d in enumerate(order)}
    n = len(KEYS) + 1
    A = [[0.0] * n for _ in range(n)]
    b = [0.0] * n
    for d, z, y in samples:
        wt = 0.5 ** (age[d] / half_life)
        x = [1.0] + [z[k] for k in KEYS]
        for i in range(n):
            xi = x[i] * wt
            if xi:
                b[i] += xi * y
                row = A[i]
                for j in range(n):
                    row[j] += xi * x[j]
    for i, k in enumerate(KEYS, 1):
        A[i][i] += lam
        b[i] += lam * prior[k]
    beta = solve(A, b)
    if beta is None:
        return None
    return beta[0], {k: beta[i] for i, k in enumerate(KEYS, 1)}


def new_model():
    return {"w": dict(PRIOR), "a": 0.0, "scales": dict(DEFAULT_SCALES), "warm": False, "log": []}


def stage_of(value):
    idx = 0
    for i, (v, _) in enumerate(STAGES):
        if value >= v:
            idx = i
    return idx


def progress(value):
    """進度條位置（0～1）：照「翻倍」分段，1 千→2 千跟 5 萬→10 萬一樣長"""
    if value <= START_CASH:
        return 0.0
    return clip(math.log(value / START_CASH) / math.log(GOAL / START_CASH), 0.0, 1.0)


def new_state(now):
    return {"v": 1, "round": 1, "cash": float(START_CASH), "pos": None, "trades": [], "days": {},
            "created": ymd(now.date()), "last_day": ymd(now.date() - datetime.timedelta(days=1)),
            "stage": 0, "best_stage": 0, "peak": float(START_CASH), "goal_done": "",
            "rounds": [{"round": 1, "start": ymd(now.date()), "end": "", "peak": float(START_CASH)}],
            "model": new_model(), "reports": {}, "value_hist": [], "last_pick": None, "last_sell": None}


class HouseFund:
    """買房基金遊戲的大腦。run() 在背景執行緒做事（連網、交易、復盤），回傳要顯示的事件"""

    def __init__(self, folder, cfg=None):
        self.dir = Path(folder)
        self.cfg_func = cfg or (lambda: dict(DEFAULT_CFG))
        self.lock = threading.RLock()
        st = _read_json(self.dir / "state.json")
        self.state = st if isinstance(st, dict) and st.get("v") == 1 else None
        self.market = Market(_read_json(self.dir / "market.json"))
        self.market_dirty = False
        self.view = copy.deepcopy(self.state) if self.state else None

    # ---------- 存檔 ----------
    def ensure_state(self, now=None):
        if self.state is None:
            self.state = new_state(now or now_tw())
        return self.state

    def save(self):
        if self.state is not None:
            _write_json(self.dir / "state.json", self.state)
        if self.market_dirty:
            _write_json(self.dir / "market.json", self.market.d, compact=True)
            self.market_dirty = False
        self.refresh_view()

    def refresh_view(self):
        v = copy.deepcopy(self.state) if self.state else None
        if v is not None:
            v["_market_days"] = len(self.market.days)
            v["_need_days"] = HISTORY_NEED + 1
        self.view = v

    def cfg(self):
        c = dict(DEFAULT_CFG)
        c.update(self.cfg_func() or {})
        return c

    # ---------- 要不要做事 ----------
    def due(self, now=None):
        now = now or now_tw()
        if self.state is None:
            return True
        return bool(self.plan_fetch(now)) or self.trade_due(now) or self.report_due(now)

    def trade_due(self, now):
        st, mk = self.state, self.market
        today, mins = ymd(now.date()), now.hour * 60 + now.minute
        if any(d > st["last_day"] for d in mk.days):
            return True
        if now.weekday() >= 5 or today <= st["last_day"] or today in mk.closed():
            return False
        pos = st["pos"]
        if pos and pos["date"] < today and SELL_START <= mins < MARKET_CLOSE:
            return True
        return BUY_START <= mins <= BUY_END

    def run(self, now=None):
        now = now or now_tw()
        with self.lock:
            self.ensure_state(now)
            before = json.dumps(self.state, sort_keys=True, default=str)
            self.fetch_market(now, budget=100)             # 第一次要抓 45 天的資料（大約 4～5 分鐘），之後每天 2 次
            if not self.state["model"]["warm"] and len(self.market.days) >= WARM_DAYS:
                self.refit(now, label="第一次學習")         # 先學一次再開始挑股票
            ev = self.advance(now)
            ev += self.weekly(now)
            if self.market_dirty or not (self.dir / "state.json").exists() or \
                    json.dumps(self.state, sort_keys=True, default=str) != before:
                self.save()
            return ev

    # ---------- 抓證交所資料 ----------
    def can_try(self, key, now):
        t = self.market.d["tries"].get(key)
        return t is None or now.timestamp() - t[0] >= RETRY_SEC

    def note_try(self, key, now):
        t = self.market.d["tries"].get(key) or [0, 0]
        self.market.d["tries"][key] = [now.timestamp(), t[1] + 1]
        self.market_dirty = True
        return t[1] + 1

    def plan_fetch(self, now):
        mk = self.market
        closed = mk.closed()
        today, mins = now.date(), now.hour * 60 + now.minute
        end = today if today.weekday() < 5 and mins >= MI_READY else prev_weekday(today)
        tasks, d, got = [], end, 0
        oldest = end - datetime.timedelta(days=FETCH_SPAN)
        while got < KEEP_DAYS and d >= oldest:
            s = ymd(d)
            if s not in closed:
                got += 1
                t86_ok = got <= INST_DAYS and (d < today or mins >= T86_READY)
                if s not in mk.days:
                    if self.can_try("mi:" + s, now):
                        tasks.append(("mi", s))
                        if t86_ok:
                            tasks.append(("t86", s))
                elif mk.days[s].get("i") is None and t86_ok and self.can_try("t86:" + s, now):
                    tasks.append(("t86", s))
            d = prev_weekday(d)
        return tasks

    def get_json(self, urls, **kw):
        err = None
        for i, u in enumerate(urls):
            if i:
                SLEEP(REQUEST_GAP)
            try:
                return HTTP(u.format(**kw))
            except Exception as e:                       # 新網址失敗 → 試舊網址
                err = e
        raise err

    def fetch_market(self, now, budget=100):
        n = 0
        today = ymd(now.date())
        for kind, s in self.plan_fetch(now):
            if n >= budget:
                break
            if kind == "t86" and s not in self.market.days:
                continue
            if n:
                SLEEP(REQUEST_GAP)
            n += 1
            try:
                js = self.get_json(MI_URLS if kind == "mi" else T86_URLS, date=s)
            except Exception as err:
                print(f"[買房基金] {s} {kind} 讀取失敗：", err)
                self.note_try(f"{kind}:{s}", now)
                continue
            self.market_dirty = True
            if kind == "mi":
                parsed = parse_mi_index(js)
                if parsed:
                    self.market.add_day(s, parsed)
                elif s < today or now.hour >= 20:
                    self.market.mark_closed(s)           # 那天沒有資料 → 休市（國定假日、颱風假）
                else:
                    self.note_try("mi:" + s, now)        # 今天的資料還沒出來，等一下再試
            else:
                inst = parse_t86(js)
                if inst is not None:
                    self.market.add_inst(s, inst)
                elif self.note_try("t86:" + s, now) >= 3 and s < today:
                    self.market.add_inst(s, {})          # 試了 3 次都沒有 → 算 0，不再一直問
        if n:
            self.market.trim()
        return n

    def quotes(self, codes):
        """即時行情（一次最多 20 支）；失敗回傳 None"""
        out = {"date": None, "q": {}}
        try:
            for i in range(0, len(codes), 20):
                if i:
                    SLEEP(1.0)
                ch = "%7C".join(f"tse_{c}.tw" for c in codes[i:i + 20])
                part = parse_mis(HTTP(MIS_URL.format(ch=ch), referer=MIS_REFERER))
                out["date"] = out["date"] or part["date"]
                out["q"].update(part["q"])
        except Exception as err:
            print("[買房基金] 即時行情失敗：", err)
            return None
        return out

    def prev_trading(self, D):
        """D 的前一個交易日；中間有還沒抓到的日子就回傳 None（等資料）"""
        mk, closed = self.market, self.market.closed()
        d = to_date(D)
        for _ in range(30):
            d = prev_weekday(d)
            s = ymd(d)
            if s in mk.days:
                return s
            if s not in closed:
                return None
        return None

    def next_trading(self, D):
        later = [d for d in self.market.dates() if d > D]
        if not later:
            return None
        return later[0] if self.prev_trading(later[0]) == D else None

    # ---------- 交易 ----------
    def advance(self, now):
        """把該做的交易依序做完：電腦沒開的日子用估算價格補做，今天的用即時價格"""
        st, mk = self.state, self.market
        ev = []
        today, mins = ymd(now.date()), now.hour * 60 + now.minute
        todo = [d for d in mk.dates() if d > st["last_day"]]
        if now.weekday() < 5 and today > st["last_day"] and today not in mk.days and today not in mk.closed():
            todo.append(today)
        for D in todo:
            P = self.prev_trading(D)
            if P is None:
                break
            cached = D in mk.days
            pos = st["pos"]
            if pos and pos["date"] < D:                          # ---- 10:00 賣掉昨天買的 ----
                if cached:
                    price = est_open_price(mk.row(D, pos["code"]))
                    if price is None:                            # 那天沒有成交（暫停交易）→ 明天再賣
                        st["last_day"] = D
                        continue
                    ev.append(self.sell(price, D, live=False, now=now))
                elif SELL_START <= mins < MARKET_CLOSE:
                    q = self.quotes([pos["code"]])
                    if q is None:
                        break
                    if q["date"] and q["date"] != D:
                        mk.mark_closed(D)
                        self.market_dirty = True
                        ev.append({"type": "closed", "date": D})
                        break
                    price = (q["q"].get(pos["code"]) or {}).get("price")
                    if not price:
                        break
                    ev.append(self.sell(price, D, live=True, now=now))
                else:
                    break
            if cached:                                           # ---- 11:00 挑股票 ----
                dec = self.decide(D, P)
            elif BUY_START <= mins <= BUY_END:
                cands = self.candidates(P)
                q = self.quotes(cands) if cands else {"date": D, "q": {}}
                if q is None:
                    break
                if q["date"] and q["date"] != D:
                    mk.mark_closed(D)
                    self.market_dirty = True
                    ev.append({"type": "closed", "date": D})
                    break
                dec = self.decide(D, P, quotes=q)
            else:
                break                    # 還沒 11:00，或電腦 13:25 以後才開 → 等收盤資料出來再估算
            ev.append(self.apply_decision(dec, now))
            st["last_day"] = D
        return ev

    def _daily(self, P):
        mk = self.market
        dates = mk.dates()
        p = dates.index(P)
        daily = daily_feats(mk, dates, p)
        model = self.state["model"]
        codes = list(daily)
        zd = standardize([daily[c]["f"] for c in codes], model["scales"], DAILY_CONT)
        zmap = dict(zip(codes, zd))
        pre = {c: model["a"] + sum(model["w"][k] * zmap[c][k] for k in DAILY_KEYS) for c in codes}
        return daily, zmap, pre

    def candidates(self, P, daily_pack=None):
        daily, zmap, pre = daily_pack or self._daily(P)
        cfg, cash = self.cfg(), self.state["cash"]
        afford = [c for c in daily if plan_buy(cash, daily[c]["c"] * 1.02, cfg)["shares"] >= 1]
        return sorted(afford, key=lambda c: -pre[c])[:N_CANDIDATES]

    def decide(self, D, P, quotes=None):
        mk, st, cfg = self.market, self.state, self.cfg()
        model = st["model"]
        w = model["w"]
        live = quotes is not None
        res = {"date": D, "live": live, "cands": [], "pick": None, "rest": True, "cost": None, "why": ""}
        pack = self._daily(P)
        daily, zmap, pre = pack
        if not daily:
            res["why"] = "nodata"
            return res
        cands = self.candidates(P, pack)
        if not cands:
            res["why"] = "money"
            return res
        rows = []
        for c in cands:
            if live:
                qq = quotes["q"].get(c)
                if not qq or not qq["price"] or not qq["open"]:
                    continue
                if qq["up"] and qq["price"] >= qq["up"] - 1e-6:
                    continue                                     # 漲停：零股幾乎買不到
                price, op = qq["price"], qq["open"]
            else:
                r = mk.row(D, c)
                if not r:
                    continue
                price, op = est_noon_price(r), r[0]
            rows.append((c, price, {"gap": op / daily[c]["c"] - 1, "am": price / op - 1}))
        if not rows:
            res["why"] = "noquote"
            return res
        zi = standardize([x[2] for x in rows], model["scales"], INTRADAY)
        out = []
        for (c, price, fi), z in zip(rows, zi):
            zf = dict(zmap[c])
            zf["gap"], zf["am"] = z["gap"], z["am"]
            raw = dict(daily[c]["f"], **fi, volx=daily[c]["volx"])
            out.append({"code": c, "name": mk.name(c), "price": round(price, 2),
                        "pred": pre[c] + w["gap"] * z["gap"] + w["am"] * z["am"], "z": zf, "raw": raw})
        out.sort(key=lambda x: -x["pred"])
        best = next((x for x in out if plan_buy(st["cash"], x["price"], cfg)["shares"] >= 1), None)
        res["cands"] = out
        if not best:
            res["why"] = "money"
            return res
        res["pick"] = best
        res["cost"] = cost_rate(st["cash"], best["price"], cfg)
        res["rest"] = best["pred"] < res["cost"] * float(cfg["margin"])
        res["why"] = "low" if res["rest"] else ""
        return res

    def apply_decision(self, dec, now):
        st, cfg = self.state, self.cfg()
        D, best = dec["date"], dec["pick"]
        w = st["model"]["w"]
        live = dec["live"]
        rec = {"live": live, "cash": round(st["cash"], 2), "cost": dec["cost"],
               "cands": [[x["code"], x["price"], round(x["pred"], 6)] for x in dec["cands"]]}
        top = [{"code": x["code"], "name": x["name"], "price": x["price"], "pred": x["pred"]} for x in dec["cands"][:3]]
        ev = {"date": D, "live": live, "cost": dec["cost"], "top": top, "time": now.strftime("%H:%M") if live else "11:00",
              "round": st["round"]}
        if best:
            rec["fav"] = {"code": best["code"], "name": best["name"], "price": best["price"], "pred": best["pred"],
                          "reasons": reasons(best, w, est=not live)}
            ev["fav"] = rec["fav"]
        if best and not dec["rest"]:
            b = plan_buy(st["cash"], best["price"], cfg)
            pos = {"code": best["code"], "name": best["name"], "date": D, "time": ev["time"], "price": best["price"],
                   "px": b["px"], "shares": b["shares"], "amount": b["amount"], "fee": b["fee"],
                   "cost": b["amount"] + b["fee"], "pred": best["pred"], "reasons": rec["fav"]["reasons"],
                   "est": not live, "flip": best["z"]["flip"], "round": st["round"]}
            st["cash"] -= pos["cost"]
            st["pos"] = pos
            rec["kind"] = "buy"
            ev.update(type="buy", pos=pos, cash=st["cash"])
        else:
            rec["kind"] = "rest"
            rec["why"] = dec["why"] or "low"
            ev.update(type="rest", why=rec["why"], cash=st["cash"])
        st["days"][D] = rec
        for old in sorted(st["days"])[:-40]:
            del st["days"][old]
        st["last_pick"] = ev
        return ev

    def sell(self, price, D, live, now):
        st, cfg = self.state, self.cfg()
        pos = st["pos"]
        s = sell_result(pos["shares"], price, cfg)
        before = st["cash"] + pos["cost"]
        pnl = s["net"] - pos["cost"]
        slip = pos["shares"] * (pos["px"] - pos["price"]) + pos["shares"] * (price - s["px"])
        trade = dict(pos, sell_date=D, sell_time=now.strftime("%H:%M") if live else "10:00", sell_price=round(price, 2),
                     sell_px=s["px"], sell_amount=s["amount"], sell_fee=s["fee"], tax=s["tax"], net=s["net"],
                     pnl=pnl, pnl_pct=pnl / pos["cost"] if pos["cost"] else 0.0, sell_est=not live, slip=slip)
        st["cash"] += s["net"]
        st["pos"] = None
        st["trades"].append(trade)
        st["trades"] = st["trades"][-400:]
        ev = {"type": "sell", "live": live, "trade": trade, "before": before, "after": st["cash"],
              "round": st["round"], "stage_up": "", "broke": 0, "goal": False}
        cash = st["cash"]
        st["peak"] = max(st.get("peak", START_CASH), cash)
        rnd = st["rounds"][-1]
        rnd["peak"] = max(rnd.get("peak", START_CASH), cash)
        stage = stage_of(cash)
        if stage > st.get("best_stage", 0):
            st["best_stage"] = stage
            ev["stage_up"] = STAGES[stage][1]
        st["stage"] = stage
        if cash >= GOAL and not st.get("goal_done"):
            st["goal_done"] = D
            ev["goal"] = True
        if cash < BROKE_BELOW:                                   # 賠光 → 直接開始下一輪
            rnd["end"] = D
            st["round"] += 1
            st["cash"] = float(START_CASH)
            st["stage"] = st["best_stage"] = 0
            st["rounds"].append({"round": st["round"], "start": D, "end": "", "peak": float(START_CASH)})
            ev["broke"] = st["round"]
        st["value_hist"].append([D, round(st["cash"], 2)])
        st["value_hist"] = st["value_hist"][-500:]
        st["last_sell"] = ev
        return ev

    # ---------- 學習 ----------
    def raw_days(self, d_from, d_to):
        """訓練資料：每個交易日 D，所有夠活躍的股票的線索（用 D 的均價當買進價），
        答案 = 下一個交易日的估計 10:00 價格 ÷ 買進價 - 1"""
        mk = self.market
        dates = mk.dates()
        out = []
        for d in range(max(HISTORY_NEED, d_from), min(d_to, len(dates) - 1)):
            P, D, N = dates[d - 1], dates[d], dates[d + 1]
            if self.prev_trading(D) != P or self.prev_trading(N) != D:
                continue                                         # 中間有缺資料的日子
            daily = daily_feats(mk, dates, d - 1)
            sd, sn = mk.days[D]["s"], mk.days[N]["s"]
            raws, ys = [], []
            for code, it in daily.items():
                rd, rn = sd.get(code), sn.get(code)
                if not rd or not rn or rn[6] is None:
                    continue                                     # 隔天除權息：答案不準，不拿來學
                buy, sell = est_noon_price(rd), est_open_price(rn)
                if not buy or not sell:
                    continue
                f = dict(it["f"], gap=rd[0] / it["c"] - 1, am=buy / rd[0] - 1)
                raws.append(f)
                ys.append(clip(sell / buy - 1, -0.1, 0.1))
            if raws:
                out.append((D, raws, ys))
        return out

    @staticmethod
    def estimate_scales(days):
        sc = {}
        for k in DAILY_CONT + list(INTRADAY):
            mads = []
            for _, raws, _ in days:
                xs = [r[k] for r in raws]
                m = median(xs)
                mads.append(median([abs(x - m) for x in xs]) * 1.4826)
            v = sum(mads) / len(mads) if mads else 0.0
            sc[k] = v if v > 1e-6 else DEFAULT_SCALES[k]
        return sc

    def samples(self, days, scales):
        out = []
        for D, raws, ys in days:
            zs = standardize(raws, scales, DAILY_CONT + list(INTRADAY))
            out.extend((D, z, y) for z, y in zip(zs, ys))
        return out

    def refit(self, now, label=""):
        """重新學一次：用最近 30 個交易日的全部上市股票，算出新的比重，再只往新答案走 30%"""
        model = self.state["model"]
        dates = self.market.dates()
        if len(dates) < WARM_DAYS:
            return None, []
        days = self.raw_days(len(dates) - 1 - TRAIN_DAYS, len(dates) - 1)
        if sum(len(x[1]) for x in days) < 200:
            return None, []
        scales = self.estimate_scales(days)
        smp = self.samples(days, scales)
        fit = fit_ridge(smp, PRIOR)
        if fit is None:
            return None, smp
        a_fit, w_fit = fit
        blend = BLEND if model["warm"] else 1.0
        old = dict(model["w"])
        model["w"] = {k: old[k] + blend * (w_fit[k] - old[k]) for k in KEYS}
        model["a"] = model["a"] + blend * (0.5 * a_fit - model["a"])
        model["scales"] = scales
        model["warm"] = True
        entry = {"label": label, "date": ymd(now.date()), "old": old, "new": dict(model["w"]),
                 "n": len(smp), "days": len(days)}
        model["log"].append(entry)
        model["log"] = model["log"][-30:]
        return entry, smp

    # ---------- 每週復盤 ----------
    def week_done(self, monday):
        """那一週的交易都做完了（星期五也處理了）"""
        mk, st = self.market, self.state
        closed = mk.closed()
        for i in range(5):
            s = ymd(monday + datetime.timedelta(days=i))
            if s < st["created"]:
                continue
            if s not in mk.days and s not in closed:
                return False
            if s in mk.days and st["last_day"] < s:
                return False
        return True

    def report_due(self, now):
        st = self.state
        for mon in sorted({week_monday(to_date(d)) for d in st["days"]}):
            if week_id(mon) not in st["reports"] and now.date() >= mon + datetime.timedelta(days=5) \
                    and self.week_done(mon):
                return True
        return False

    def weekly(self, now):
        st = self.state
        ev = []
        for mon in sorted({week_monday(to_date(d)) for d in st["days"]}):
            wk = week_id(mon)
            if wk in st["reports"] or now.date() < mon + datetime.timedelta(days=5) or not self.week_done(mon):
                continue
            entry, smp = self.refit(now, label=wk)
            rep = self.make_report(mon, entry, smp, now)
            st["reports"][wk] = rep
            for old in sorted(st["reports"])[:-30]:
                del st["reports"][old]
            try:
                (self.dir / "reports").mkdir(parents=True, exist_ok=True)
                (self.dir / "reports" / f"{wk}.txt").write_text(report_text(rep), encoding="utf-8")
            except OSError as err:
                print("[買房基金] 寫入復盤報告失敗：", err)
            ev.append({"type": "report", "week": wk})
        return ev

    def realized(self, D, code, price):
        """D 買、下一個交易日 10:00 賣（估計），漲跌幾 %；還不知道回傳 None"""
        N = self.next_trading(D)
        if not N or not price:
            return None
        sell = est_open_price(self.market.row(N, code))
        return sell / price - 1 if sell else None

    def make_report(self, mon, entry, smp, now):
        st, mk, cfg = self.state, self.market, self.cfg()
        wdates = [ymd(mon + datetime.timedelta(days=i)) for i in range(5)]
        fri = wdates[-1]
        decs = [(d, st["days"][d]) for d in wdates if d in st["days"]]
        trades = [t for t in st["trades"] if wdates[0] <= t["sell_date"] <= fri]
        pnl = sum(t["pnl"] for t in trades)
        fees = sum(t["fee"] + t["sell_fee"] for t in trades)
        taxes = sum(t["tax"] for t in trades)
        slips = sum(t.get("slip", 0) for t in trades)
        gross = pnl + fees + taxes + slips
        wins = sum(1 for t in trades if t["pnl"] > 0)
        rests = [(d, r) for d, r in decs if r["kind"] == "rest"]
        buys = [(d, r) for d, r in decs if r["kind"] == "buy"]
        value = st["cash"] + (st["pos"]["cost"] if st["pos"] else 0)
        broke = [r for r in st["rounds"] if wdates[0] <= (r.get("end") or "") <= fri]
        sections = []

        lines = []
        if broke:
            lines.append(f"這週賠光了一次，第 {st['round']} 輪重新從 1,000 元開始")
        else:
            start = value - pnl
            pct = pnl / start * 100 if start else 0.0
            lines.append(f"買房基金：{start:,.0f} → {value:,.0f} 元（{pnl:+,.0f} 元，{pct:+.2f}%）")
        wd_in = [d for d in wdates if d in mk.days]
        before = self.prev_trading(wd_in[0]) if wd_in else None
        if wd_in and before and mk.days[before].get("idx") and mk.days[wd_in[-1]].get("idx"):
            lines.append(f"大盤（加權指數）：{(mk.days[wd_in[-1]]['idx'] / mk.days[before]['idx'] - 1) * 100:+.2f}%")
        lines.append(f"賣出 {len(trades)} 筆（賺 {wins}、賠 {len(trades) - wins}），買進 {len(buys)} 天、休息 {len(rests)} 天")
        if trades:
            lines.append(f"成本：手續費 {fees} 元、證交稅 {taxes} 元、零股價差約 {slips:.0f} 元")
        lines.append(f"房子進度：{STAGES[stage_of(value)][1]}（{value:,.0f} / {GOAL:,} 元）")
        sections.append(("一、本週成績", lines))

        lines = []
        for t in trades:
            mark = "（估）" if t.get("est") or t.get("sell_est") else ""
            lines.append(f"{day_label(t['date'])} 買 {t['code']} {t['name']} {t['shares']} 股 @ {t['price']:,.2f} → "
                         f"{mmdd(t['sell_date'])} 賣 @ {t['sell_price']:,.2f}：{t['pnl']:+,.0f} 元（{t['pnl_pct'] * 100:+.2f}%）{mark}")
            lines.append("　為什麼買：" + "、".join(t.get("reasons") or []))
        if st["pos"] and wdates[0] <= st["pos"]["date"] <= fri:
            p = st["pos"]
            lines.append(f"還在手上：{p['code']} {p['name']} {p['shares']} 股 @ {p['price']:,.2f}（{day_label(p['date'])} 買），"
                         f"下一個交易日 10:00 賣")
        sections.append(("二、每一筆交易", lines or ["這週沒有賣出的交易"]))

        lines, rest_good, rest_bad = [], 0, 0
        for d, r in rests:
            fav = r.get("fav")
            if not fav:
                why = {"nodata": "證交所資料還在下載", "money": "錢不夠買候選的 1 股", "noquote": "候選都沒有報價"}
                lines.append(f"{day_label(d)}：{why.get(r.get('why'), '沒有候選')}，休息")
                continue
            line = f"{day_label(d)}：最看好 {fav['code']} {fav['name']}（預估 {fav['pred'] * 100:+.2f}%，成本約 {(r.get('cost') or 0) * 100:.2f}%）"
            rr = self.realized(d, fav["code"], fav["price"])
            if rr is not None:
                b = plan_buy(r["cash"], fav["price"], cfg)
                if b["shares"]:
                    s = sell_result(b["shares"], fav["price"] * (1 + rr), cfg)
                    net = s["net"] - b["amount"] - b["fee"]
                    line += f" → 隔天 {rr * 100:+.2f}%，如果買了{'會賺' if net > 0 else '會賠'}約 {abs(net):,.0f} 元"
                    rest_good += net <= 0
                    rest_bad += net > 0
            else:
                line += " → 結果下週才知道"
            lines.append(line)
        sections.append(("三、休息的日子", lines or ["這週每天都有買"]))

        lines, ranks = [], []
        for d, r in decs:
            cands = r.get("cands") or []
            if len(cands) < 2 or not r.get("fav"):
                continue
            real = [(self.realized(d, c, p), c) for c, p, _ in cands]
            real = [(x, c) for x, c in real if x is not None]
            if not real:
                continue
            real.sort(reverse=True)
            best_r, best_c = real[0]
            fav = r["fav"]
            rank = next((i + 1 for i, (_, c) in enumerate(real) if c == fav["code"]), None)
            if rank:
                ranks.append((rank, len(real)))
            fr = next((x for x, c in real if c == fav["code"]), None)
            who = "挑" if r["kind"] == "buy" else "最看好"
            line = f"{day_label(d)}：{len(real)} 支候選裡隔天最會漲的是 {best_c} {mk.name(best_c)}（{best_r * 100:+.2f}%）"
            if rank and fr is not None:
                line += f"；寵物{who}的 {fav['code']} {fav['name']} 排第 {rank} 名（{fr * 100:+.2f}%）"
            lines.append(line)
        sections.append(("四、後見之明", lines or ["隔天的價格還沒出來，下週再看"]))

        lines, ic = [], {}
        wk_smp = [s for s in smp if wdates[0] <= s[0] <= fri]
        if len(wk_smp) >= 30:
            ys = [s[2] for s in wk_smp]
            for k in KEYS:
                xs = [s[1][k] for s in wk_smp]
                ic[k] = corr(xs, ys) if len(set(xs)) > 1 else 0.0
            good = [k for k in KEYS if ic[k] > 0.02]
            bad = [k for k in KEYS if ic[k] < -0.02]
            flat = [k for k in KEYS if -0.02 <= ic[k] <= 0.02]
            if good:
                lines.append("有用（越強隔天越漲）：" + "、".join(f"{NAMES[k]}（{ic[k]:+.2f}）" for k in good))
            if bad:
                lines.append("反了（越強隔天越跌）：" + "、".join(f"{NAMES[k]}（{ic[k]:+.2f}）" for k in bad))
            if flat:
                lines.append("沒什麼差：" + "、".join(NAMES[k] for k in flat))
            lines.append(f"（看的是這週全部 {len(wk_smp)} 筆上市股票資料；括號是相關係數，越接近 ±1 越準）")
        sections.append(("五、線索檢討", lines or ["這週的資料還不夠，下週再檢討"]))

        lines = []
        if entry:
            for k in KEYS:
                o, n = entry["old"][k], entry["new"][k]
                if abs(n - o) < 0.00005:
                    continue
                if o >= 0 > n:
                    how = "改成扣分"
                elif o < 0 <= n:
                    how = "改成加分"
                else:
                    how = "加重" if abs(n) > abs(o) else "減輕"
                lines.append(f"{NAMES[k]}：{o * 100:+.3f}% → {n * 100:+.3f}%（{how}）")
            if not lines:
                lines.append("比重幾乎不變（這週的結果跟原本想的差不多）")
            lines.append(f"（用最近 {entry['days']} 個交易日、{entry['n']:,} 筆資料重新學，每次只往新答案走 30%）")
        sections.append(("六、下週調整", lines or ["資料還不夠，先用研究給的起始比重"]))

        tips = []
        if trades and fees + taxes + slips > max(gross, 0):
            tips.append(f"手續費、稅和零股價差一共約 {fees + taxes + slips:,.0f} 元{'，比賺的還多' if gross > 0 else ''}："
                        "每次買賣成本大約 0.7%，預估漲不夠多的日子休息比較划算")
        if rest_bad:
            tips.append(f"有 {rest_bad} 天休息，其實最看好的股票隔天扣完成本還有賺：模型會自動學，之後會更敢買")
        elif rest_good:
            tips.append(f"休息的 {rest_good} 天都躲掉了虧損，休息得對")
        if ic:
            pos_w = [k for k in KEYS if (entry or {}).get("old", PRIOR).get(k, 0) > 0 and ic[k] < -0.02]
            if pos_w:
                k = min(pos_w, key=lambda x: ic[x])
                tips.append(f"「{NAMES[k]}」這週不準（越強隔天反而越跌），下週比重已經調低")
            k = max(KEYS, key=lambda x: abs(ic[x]))
            if abs(ic[k]) > 0.03:
                tips.append(f"這週最有參考價值的線索是「{NAMES[k]}」（{'越強越漲' if ic[k] > 0 else '越強越跌'}）")
        flips = [t for t in trades if t.get("flip") and t["pnl"] < 0]
        if flips:
            tips.append("買到前一天漲停爆量的股票被倒貨：之後這種股票會扣更多分")
        est = [t for t in trades if t.get("est") or t.get("sell_est")]
        if est:
            tips.append(f"有 {len(est)} 筆是電腦沒開時用估計價格算的：電腦開著的話 10:00、11:00 會用即時價格")
        if ranks:
            avg = sum(r for r, _ in ranks) / len(ranks)
            tot = sum(n for _, n in ranks) / len(ranks)
            if avg > tot / 2:
                tips.append(f"寵物看好的股票平均排在候選的第 {avg:.0f} 名（共 {tot:.0f} 支）：選股還有很大的進步空間")
            elif avg <= tot / 4:
                tips.append(f"選股排名不錯：寵物看好的股票平均排在第 {avg:.0f} 名（共 {tot:.0f} 支）")
        if not trades and not buys and rests:
            tips.append("整週都在休息：預估都賺不過買賣成本")
        sections.append(("七、可以做得更好", tips[:5] or ["這週沒有特別要改的地方，繼續觀察"]))

        title = f"買房基金｜{wk_title(mon)}復盤（{mmdd(wdates[0])}～{mmdd(fri)}）"
        return {"week": week_id(mon), "title": title, "sections": sections, "created": ymd(now.date()),
                "pnl": pnl, "value": value}


def wk_title(mon):
    return f"{mon.year} 年第 {mon.isocalendar()[1]} 週"


def report_text(rep):
    out = [rep["title"], ""]
    for title, lines in rep["sections"]:
        out.append(title)
        out.extend(f"  - {x}" for x in lines)
        out.append("")
    out.append("模擬交易遊戲（遊戲幣），不是投資建議。資料來源：臺灣證券交易所")
    return "\n".join(out)
