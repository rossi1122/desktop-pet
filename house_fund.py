"""
寵物買房基金：模擬股票交易遊戲（計算的部分，沒有畫面，方便測試）

玩法（使用者 2026-12-22 決定，v1.30 改成讓模型自己決定什麼時候賣）：
  - 本金 1,000 元遊戲幣，目標 100,000 元的「寵物買房基金」，沒有時間限制
  - 每個交易日 10:00 看手上的股票：照現在用的策略決定續抱還是賣掉（不當沖）
  - 手上沒有股票時，11:00 從上市股票挑一支買零股；預估賺不過成本 → 休息，但還是報告最看好的標的
  - 扣真實成本：元大手續費 0.1425% × 折扣（使用者買 4,750 元收 4 元 ≈ 6 折，零股最低 1 元）、
    賣出證交稅 0.3%、零股價差
  - 策略（什麼時候賣）有 7 種：隔天就賣、抱 3 天、抱 5 天、看好就續抱、停損停利、看波動停損停利、有更好的才換。
    每天假裝買模型最看好的前 5 支、照每種賣法算到賣出，每週比一次，明顯比較好才換
  - 電腦沒開 → 一樣交易：用證交所當天公布的開盤價和均價估算「當時的股價」
  - 賠光（剩不到 100 元）→ 直接開始下一輪，模型學到的東西留著
  - 每個交易日收盤資料出來就重新學每個線索的比重（抱 1／3／5 天各一組，v1.33 起；之前是每週一次）；每週末復盤報告
  - v1.34 預估校正（研究的 meta-labeling 簡化版）：看自己最近 40 天「預估 vs 真的漲跌」的成績，
    預估會多漲的真的有多漲就照原本的預估；沒有明顯多漲就把預估打折（幾乎都休息、少付手續費）
  - v1.32 照研究改良（使用者 2026-12-22 要求「模型要能一直優化自己」）：
    * 新線索：外資連續買超、最近暴漲過（樂透股效應）、成交金額；昨天的漲跌拆成「盤中」和「開盤跳空」
    * 模型錦標賽：6 種學法（穩健／標準／靈活／精簡／綜合／不學）同時學，每天用「那時候的比重」打分數，
      比預測的排名跟真正的漲跌排名有多像；明顯比較準、而且統計上夠可靠才換（一起比好幾個，門檻提高）

資料只用臺灣證券交易所：www.twse.com.tw（每日收盤行情、三大法人）、mis.twse.com.tw（即時行情）。
這是遊戲：不連券商、不會真的下單，也不是投資建議。
"""
import bisect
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
DEFAULT_CFG = {"discount": 0.6, "fee_min": 1, "slip": 0.001, "margin": 1.0, "strategy": "auto"}
STATE_V = 2                       # v1.30 的存檔（v1.29 的舊存檔會封存，歸零重新開始）

KEEP_DAYS = 90                    # 電腦裡留幾個交易日的全市場資料（算線索＋讓模型學＋比較策略）
INST_DAYS = 90                    # 三大法人抓最近幾天
FETCH_SPAN = 150                  # 最多往回找 150 天（90 個交易日＋過年等連假）
HISTORY_NEED = 21                 # 算線索要連續 21 個交易日（「最近一個月最大漲幅」要看 20 天）
TRAIN_DAYS = 30                   # 每週用最近 30 個交易日重新學
WARM_DAYS = 31                    # 第一次有這麼多天的資料就先學一次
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
RIDGE_N = 300                     # 研究給的起始比重，算 300 筆資料的份量
HALF_LIFE = 15                    # 越近的資料越重要：15 個交易日前的資料只算一半
HORIZONS = (1, 3, 5)              # 模型分別學「抱 1 天、3 天、5 天」會漲多少
EVAL_TOP = 5                      # 比較策略：每天假裝買模型最看好的前 5 支（比只看 1 支穩很多）
EVAL_WEEKS = 8                    # 看最近 8 週誰贏的週數比較多
KEEP_WEEKS = 26                   # 每週的策略成績留半年（證據慢慢累積）
DECAY_WEEKS = 8                   # 越近的週越重要：8 週前的成績只算一半
MIN_EVAL_WEEKS = 4                # 至少要有 4 週的成績才會換策略
SWITCH_MARGIN = 0.01              # 別的策略每個月要多賺 1 個百分點以上，
WIN_SHARE = 0.6                   # 而且最近 8 週裡有 6 成以上的週比較好，才換（避免只是運氣好）
MONTH_DAYS = 21                   # 一個月大約 21 個交易日
MODEL_V = 4                       # v1.34（預估校正：每天的成績要多記校正用的數字）；v1.33 每天學；v1.32 每週學；v1.31 以前線索不一樣
WH_KEEP = 60                      # 每天「那時候會用的比重」留最近 60 個交易日（模型比較、策略比較都用這些）
TOUR_DAYS = 40                    # 模型比較看最近 40 個交易日
TOUR_MIN = 20                     # 至少要有 20 天的成績才會換學法
TOUR_GAIN = 0.01                  # 預測準度要多 1 分以上，
TOUR_T = 2.33                     # 而且統計上夠可靠（一起比 5 個對手，門檻比一般的 1.65 高，避免只是運氣好）
TOUR_OVERLAP = 5                  # 每天的比重只差一天的資料、抱 5 天的答案也會重疊 → 有效天數只算 1/5（大約等於「幾週」，保守）
TOUR_KEEP = 70                    # 每天的預測準度留 70 天
IC_AVG = 10                       # 每天準度小圖的粗線：最近幾個交易日的平均（v1.35）
IC_AVG_MIN = 5                    # 至少有幾天成績才畫粗線
CAL_DAYS = 40                     # 預估校正：看自己最近 40 個交易日的成績（v1.34）
CAL_T = 1.0                       # 成績的可靠程度（t 值）到 1 以上 = 預估會多漲的真的有多漲 → 預估不打折；不到 → 照成績打折
CAL_PRIOR = 10                    # 打折時先算 10 天份量的「不打折」，成績越多越照成績
CAL_MIN = 3                       # 至少要有幾天成績才打折

STAGES = [(1000, "空地"), (2000, "打地基"), (5000, "蓋牆壁"), (10000, "蓋屋頂"),
          (20000, "裝門窗"), (50000, "小花園"), (100000, "搬進新家")]
STAGE_SHORT = ["1千", "2千", "5千", "1萬", "2萬", "5萬", "10萬"]

# 線索：(代號, 名稱, 研究給的起始比重, 說明)。比重 = 這個線索強 1 個標準差時，預估隔天多漲幾 %（抱 h 天乘上 √h）
FEATURES = [
    ("vol", "昨天爆量", 0.0010, "昨天成交量比前 5 天平均大很多（研究：成交量突然變大的股票之後常比較強）"),
    ("mom", "最近一週漲勢", 0.0005, "最近 5 個交易日漲了多少（研究：強勢股的報酬多半發生在晚上到隔天開盤）"),
    ("ret_in", "昨天盤中漲跌", 0.0003, "昨天從開盤到收盤漲跌多少（台股研究：盤中的漲跌之後比較會延續）"),
    ("ret_on", "昨天開盤跳空", -0.0003, "昨天開盤比前一天收盤高或低多少（台股研究：隔夜的跳空之後比較會拉回）"),
    ("inst", "外資投信買超", 0.0008, "昨天外資＋投信買超佔成交量的比例"),
    ("frn5", "外資連續買超", 0.0005, "最近 5 天外資一共買超佔成交量的比例（台股研究：外資的買賣是三大法人裡最有預測力的）"),
    ("max", "最近暴漲過", -0.0005, "最近 20 個交易日裡最大的單日漲幅（研究：暴漲過的「樂透股」之後的報酬比較差，台股也是）"),
    ("liq", "成交金額", 0.0000, "最近 20 天平均每天成交多少錢（研究：流動性是很重要的線索，方向讓寵物自己學）"),
    ("risk", "波動大小", -0.0005, "最近 10 天每天漲跌的幅度，太大扣分（避免隔天暴跌）"),
    ("flip", "漲停爆量", -0.0030, "昨天漲停又爆量：常有隔日沖大戶，隔天早上會賣"),
    ("close", "昨天收在高點", 0.0005, "昨天收盤價靠近當天最高價，代表買的人多"),
    ("gap", "今天跳空", -0.0005, "今天開盤比昨天收盤高或低多少（跳太多容易拉回）"),
    ("am", "早盤走勢", 0.0008, "今天開盤到 11 點的漲跌（研究：早盤方向對之後有一點預測力）。證交所沒有過去 11 點的價格，"
           "估算的話會偷看到下午的走勢，所以這個線索不學、比重固定，只在電腦開著拿得到即時價格時才算分"),
]
KEYS = [k for k, *_ in FEATURES]
NAMES = {k: n for k, n, *_ in FEATURES}
PRIOR = {k: w for k, _, w, _ in FEATURES}
DESC = {k: d for k, _, _, d in FEATURES}
BINARY = {"flip"}
INTRADAY = ("gap", "am")
DAILY_KEYS = [k for k in KEYS if k not in INTRADAY]
FIXED = {"am"}                     # 不學的線索（歷史資料估算不出來，比重固定用研究的值）
DAILY_CONT = [k for k in DAILY_KEYS if k not in BINARY]
DEFAULT_SCALES = {"vol": 0.5, "mom": 0.05, "ret_in": 0.015, "ret_on": 0.01, "inst": 0.05, "frn5": 0.03, "max": 0.02,
                  "liq": 1.0, "risk": 0.01, "close": 0.3, "gap": 0.01, "am": 0.01}
RESEARCH_KEYS = ("frn5", "max", "liq")   # v1.32 照研究新加的線索（「精簡」學法不用，拿來對照有沒有幫助）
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


def daily_feats(market, dates, p, only=None):
    """用到前一個交易日（dates[p]）為止的資料，算每支股票的日線索。
    only=代號：只算這一支，而且不管成交量門檻（手上抱著的股票每天要重新打分數）"""
    if p < HISTORY_NEED - 1 or p >= len(dates):
        return {}
    hist = [market.days[dates[k]]["s"] for k in range(p - HISTORY_NEED + 1, p + 1)]
    inst = market.days[dates[p]].get("i") or {}
    inst5 = [market.days[dates[k]].get("i") or {} for k in range(p - 4, p + 1)]
    out = {}
    items = [(only, hist[-1].get(only))] if only else hist[-1].items()
    for code, row in items:
        if row is None:
            continue
        o, h, lo, c, vol, val, chg = row
        if not only and (c < MIN_PRICE or vol < MIN_VOLUME):
            continue
        rows = [hd.get(code) for hd in hist]
        if any(r is None for r in rows):
            continue
        rets = [_ret(rows[k], rows[k - 1]) for k in range(1, len(rows))]
        base = sum(r[4] for r in rows[-6:-1]) / 5
        fi = inst.get(code)
        pc = c - chg if chg is not None and c - chg > 0 else rows[-2][3]      # 昨天的前一天收盤（除權息時用證交所的漲跌）
        f5 = [d5.get(code) for d5 in inst5]
        v5 = sum(r[4] for r in rows[-5:])
        f = {"vol": math.log(max(vol, 1) / max(base, 1)),
             "mom": c / rows[-6][3] - 1 if rows[-6][3] > 0 else 0.0,
             "ret_in": c / o - 1,
             "ret_on": o / pc - 1 if pc > 0 else 0.0,
             "inst": clip((fi[0] + fi[1]) / vol, -1.0, 1.0) if fi and vol else 0.0,
             "frn5": clip(sum(x[0] for x in f5 if x) / v5, -1.0, 1.0) if v5 and any(f5) else 0.0,
             "max": max(rets),
             "liq": math.log(max(sum(r[5] for r in rows[-20:]) / 20, 1.0)),
             "risk": stdev(rets[-10:]),
             "flip": 1.0 if rets[-1] >= 0.09 and vol >= 1.5 * base else 0.0,
             "close": (c - lo) / (h - lo) if h > lo else 0.5}
        out[code] = {"f": f, "c": c, "volx": vol / base if base else 1.0}
    return out


def medians(rows, keys):
    return {k: median([r[k] for r in rows]) for k in keys}


def standardize(rows, scales, keys, meds=None):
    """每個線索減掉當天的中位數、除以平常的幅度 → 大約 -3～3 的分數；不在 keys 裡的算 0"""
    meds = meds if meds is not None else medians(rows, keys)
    out = []
    for r in rows:
        z = {}
        for k in KEYS:
            if k in BINARY:
                z[k] = float(r.get(k, 0.0))
            elif k in keys:
                z[k] = clip((r[k] - meds.get(k, 0.0)) / (scales.get(k) or 1.0), -3.0, 3.0)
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
    if k == "ret_in":
        return f"昨天盤中（開盤到收盤）{'漲' if v >= 0 else '跌'}了 {abs(v) * 100:.1f}%"
    if k == "ret_on":
        return f"昨天開盤{'跳空上漲' if v >= 0 else '跳空下跌'} {abs(v) * 100:.1f}%"
    if k == "inst":
        return f"外資＋投信昨天{'買超' if v >= 0 else '賣超'}，佔成交量 {abs(v) * 100:.0f}%"
    if k == "frn5":
        return f"外資最近 5 天{'買超' if v >= 0 else '賣超'}，佔成交量 {abs(v) * 100:.0f}%"
    if k == "max":
        return f"最近一個月最大的單日漲幅 {v * 100:.1f}%（{'沒有暴漲過' if v < 0.05 else '暴漲過'}）"
    if k == "liq":
        return f"最近每天平均成交 {math.exp(v) / 1e8:.1f} 億元"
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


# ---------------- 策略：什麼時候賣 ----------------
STRATEGIES = [
    {"key": "next", "name": "隔天就賣", "h": 1, "max": 1, "exit": "time",
     "desc": "買進後的下一個交易日 10:00 一定賣（v1.29 的玩法）"},
    {"key": "hold3", "name": "抱 3 天", "h": 3, "max": 3, "exit": "time",
     "desc": "買進後第 3 個交易日 10:00 賣"},
    {"key": "hold5", "name": "抱 5 天", "h": 5, "max": 5, "exit": "time",
     "desc": "買進後第 5 個交易日 10:00 賣"},
    {"key": "score", "name": "看好就續抱", "h": 3, "max": 10, "exit": "score",
     "desc": "每天 10:00 重新打分數：還看好就續抱，不看好（預估會跌）就賣，最多抱 10 個交易日"},
    {"key": "guard", "name": "停損停利", "h": 5, "max": 10, "exit": "guard", "stop": -0.05, "take": 0.08,
     "desc": "跌 5% 就停損、漲 8% 就停利，都沒碰到的話最多抱 10 個交易日"},
    {"key": "vguard", "name": "看波動停損停利", "h": 5, "max": 10, "exit": "vguard", "kstop": 2.0, "ktake": 3.0,
     "desc": "停損停利線照這支股票平常的波動調整：跌超過平常單日幅度的 2 倍就停損、漲超過 3 倍就停利，"
             "最多抱 10 個交易日（研究：「三道關卡法」，穩的股票線比較近、波動大的比較遠）"},
    {"key": "switch", "name": "有更好的才換", "h": 3, "max": 10, "exit": "switch",
     "desc": "每天 10:00 比較：手上這支還看好、而且別支沒有好到值得多付一次手續費和稅，就續抱；最多抱 10 個交易日"
             "（研究：交易成本高的時候，要少換、慢慢換）"},
]
STRAT = {s["key"]: s for s in STRATEGIES}
DEFAULT_STRATEGY = "hold3"

# ---------------- 學法：同時用好幾種方法學，每天比誰預測得準（模型錦標賽）----------------
MODELS = [
    {"key": "prior", "name": "研究起點", "desc": "不學，一直用研究給的起始比重（拿來對照：學了到底有沒有比較準）"},
    {"key": "steady", "name": "穩健", "lam": 1000, "hl": 30,
     "desc": "記性長、改得慢：比重被研究的起始值拉得比較緊，30 個交易日前的資料還算一半"},
    {"key": "normal", "name": "標準", "lam": 300, "hl": 15,
     "desc": "一開始用的學法：15 個交易日前的資料算一半，研究的起始比重算 300 筆資料的份量"},
    {"key": "nimble", "name": "靈活", "lam": 100, "hl": 6,
     "desc": "記性短、改得快：最近 6 個交易日最重要，市場變了跟得比較快，但也比較容易被雜訊騙"},
    {"key": "basic", "name": "精簡", "lam": 300, "hl": 15, "off": RESEARCH_KEYS,
     "desc": "跟標準一樣，但不用 v1.32 新加的 3 個研究線索（外資連續買超、最近暴漲過、成交金額）：拿來對照新線索有沒有幫助"},
    {"key": "mix", "name": "綜合", "mix": ("steady", "normal", "nimble"),
     "desc": "穩健、標準、靈活三個的平均（研究：平均好幾個預測，常常比只挑一個準）"},
]
MODEL = {m["key"]: m for m in MODELS}
DEFAULT_MODEL = "normal"


def add_weekdays(D, n):
    """D 往後數 n 個平日（不知道以後的國定假日，遇到休市會再往後延）"""
    d = to_date(D)
    while n > 0:
        d += datetime.timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return ymd(d)


def horizon_text(h):
    return "到下個交易日 10:00" if int(h) == 1 else f"抱 {int(h)} 天"


def vbands(s, sig):
    """看波動停損停利的兩條線（最少 -3%、+4%）"""
    sig = sig if sig and sig > 0 else 0.02
    return -max(0.03, s["kstop"] * sig), max(0.04, s["ktake"] * sig)


def plan_text(skey, buy_date, sig=None):
    """買進時說明之後怎麼賣"""
    s = STRAT.get(skey) or STRAT[DEFAULT_STRATEGY]
    if s["exit"] == "time":
        return f"策略「{s['name']}」：預計 {day_label(add_weekdays(buy_date, s['max']))} 10:00 賣（遇到休市往後延）"
    if s["exit"] == "score":
        return f"策略「{s['name']}」：每天 10:00 重新打分數，不看好就賣（最多抱 {s['max']} 天）"
    if s["exit"] == "switch":
        return f"策略「{s['name']}」：每天 10:00 比較，不看好或有明顯更好的才賣（最多抱 {s['max']} 天）"
    if s["exit"] == "vguard":
        lo, hi = vbands(s, sig)
        return (f"策略「{s['name']}」：跌 {abs(lo) * 100:.1f}% 停損、漲 {hi * 100:.1f}% 停利（照這支股票的波動算），"
                f"不然最多抱 {s['max']} 天")
    return (f"策略「{s['name']}」：跌 {abs(s['stop']) * 100:.0f}% 停損、漲 {s['take'] * 100:.0f}% 停利，"
            f"不然最多抱 {s['max']} 天")


def value_series(st):
    """金額走勢小圖的資料（這一輪）：從本金開始，每賣掉一次記一點（扣掉手續費和稅以後的錢），最後延長到最近一個處理過的日子。
    手上還沒賣的股票用買進的錢算，所以最後一點跟視窗上面寫的金額一樣。
    回傳 [{"date", "value", "trade": 那次的交易或 None}]"""
    start = st["rounds"][-1]["start"]
    sells = {t["sell_date"]: t for t in st["trades"]}
    out = [{"date": start, "value": float(START_CASH), "trade": None}]
    out += [{"date": D, "value": v, "trade": sells.get(D)} for D, v in sorted(st["value_hist"]) if D > start]   # 上一輪的不算
    now = st["cash"] + (st["pos"]["cost"] if st.get("pos") else 0)
    if len(out) > 1 and st["last_day"] > out[-1]["date"]:
        out.append({"date": st["last_day"], "value": round(now, 2), "trade": None})
    return out


def ic_series(tour):
    """每天準度小圖的資料：跟「預測準度」用同一批日子（最近 TOUR_DAYS 天），所以小棒的平均就是那個分數。
    最新的一天要等下一個交易日才知道答案，還沒有任何成績的日子不畫。
    回傳 {"days": [日期], "final": [答案全部出來了嗎], "v": {學法: [那天的準度或 None]}, "avg": {學法: [最近 IC_AVG 天平均或 None]}}"""
    ic = (tour or {}).get("ic") or {}
    order = sorted(ic)
    vals = {m["key"]: [HouseFund.day_ic((ic[D].get("c") or {}).get(m["key"])) for D in order] for m in MODELS}
    out = {"days": [], "final": [], "v": {k: [] for k in vals}, "avg": {k: [] for k in vals}}
    for i in range(max(0, len(order) - TOUR_DAYS), len(order)):
        if all(v[i] is None for v in vals.values()):
            continue
        out["days"].append(order[i])
        out["final"].append(bool(ic[order[i]].get("final")))
        for k, v in vals.items():
            past = [x for x in v[:i + 1] if x is not None][-IC_AVG:]       # 小圖左邊外面的日子也算進平均
            out["v"][k].append(v[i])
            out["avg"][k].append(sum(past) / len(past) if len(past) >= IC_AVG_MIN else None)
    return out


def ic_scale(series):
    """小圖的刻度（最上面和最下面是幾分）：6 種學法用同一個，才能互相比"""
    top = max((abs(x) * 100 for v in series["v"].values() for x in v if x is not None), default=0)
    return next((s for s in (5, 10, 15, 20, 30, 40, 50, 60, 80) if top <= s), 100)


def cal_factor(rows, h):
    """rows = 每天的 [預估和真的一起變多少, 預估變多少]；回傳預估要乘的倍數（0～1）"""
    n = len(rows)
    if n < CAL_MIN:
        return 1.0
    slope = sum(a for a, _ in rows) / sum(b for _, b in rows)          # 預估比平均多 1% → 真的多幾 %
    each = [a / b for a, b in rows]
    se = stdev(each) / max(1.0, n / h) ** 0.5                          # 抱 h 天的答案會重疊 → 有效天數只算 n/h
    if slope > 0 and slope >= CAL_T * se:
        return 1.0
    return clip((n * slope + CAL_PRIOR) / (n + CAL_PRIOR), 0.0, 1.0)


def cal_text(cal, h=None):
    """預估校正的白話說明；cal = [倍數, 用了幾天]"""
    b, n = cal if cal else (1.0, 0)
    if n < CAL_MIN:
        return "成績還不夠，預估先不打折"
    head = f"最近 {n} 天" + (f"（{horizon_text(h)}）" if h else "") + "，"
    if b >= 0.995:
        return head + "預估會多漲的股票真的有多漲，預估不打折"
    if b <= 0.005:
        return head + "預估會多漲的股票沒有明顯多漲，預估先只看大盤平均 → 會多休息、少付手續費"
    return head + f"預估會多漲的股票沒有明顯多漲，預估先打 {b * 10:.1f} 折 → 會多休息、少付手續費"


def exit_text(why, s=None, chg=None, pred=None):
    """為什麼賣、為什麼續抱（白話）"""
    s = s or STRAT[DEFAULT_STRATEGY]
    chg = chg or 0.0
    if why == "time":
        return f"抱滿 {s['max']} 天（策略「{s['name']}」）"
    if why == "max":
        return f"已經抱到最多的 {s['max']} 天"
    if why == "score":
        return "重新打分數，不看好了" + (f"（預估 {pred * 100:+.2f}%）" if pred is not None else "")
    if why == "stop":
        return f"跌了 {abs(chg) * 100:.1f}%，碰到停損線 {abs(s.get('stop', 0)) * 100:.0f}%"
    if why == "take":
        return f"漲了 {chg * 100:.1f}%，碰到停利線 {s.get('take', 0) * 100:.0f}%"
    if why == "wait":
        return f"還沒抱滿 {s['max']} 天（策略「{s['name']}」）"
    if why == "score_ok":
        if pred is None:
            return "今天沒辦法重新打分數，先續抱"
        return f"重新打分數還是看好（預估{horizon_text(s['h'])} {pred * 100:+.2f}%）"
    if why == "guard_ok":
        return f"沒碰到停損（-{abs(s.get('stop', 0)) * 100:.0f}%）或停利（+{s.get('take', 0) * 100:.0f}%）"
    if why == "vstop":
        return f"跌了 {abs(chg) * 100:.1f}%，超過這支股票平常波動的 {s.get('kstop', 2):.0f} 倍（停損）"
    if why == "vtake":
        return f"漲了 {chg * 100:.1f}%，超過這支股票平常波動的 {s.get('ktake', 3):.0f} 倍（停利）"
    if why == "vguard_ok":
        return f"股價 {chg * 100:+.1f}%，還在這支股票平常的波動範圍裡"
    if why == "better":
        return "有別支股票預估比手上這支多賺，而且多出來的超過換股要付的手續費和稅，換掉" + \
            (f"（手上這支預估 {pred * 100:+.2f}%）" if pred is not None else "")
    if why == "keep":
        if pred is None:
            return "今天沒辦法重新打分數，先續抱"
        return f"手上這支還看好（預估{horizon_text(s['h'])} {pred * 100:+.2f}%），別支沒有好到值得付換股的成本"
    if why == "nodata":
        return "那天沒有成交（可能暫停交易），先續抱"
    return ""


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


def day_sums(samples):
    """把資料照日期加總（每天一組 Σxx'、Σxy）：之後不同的學法（記性長短、拉多緊）都可以直接拿來用，不用重算"""
    n = len(KEYS) + 1
    by = {}
    for d, z, y in samples:
        acc = by.get(d)
        if acc is None:
            acc = by[d] = ([[0.0] * n for _ in range(n)], [0.0] * n)
        S, t = acc
        x = [1.0] + [z[k] for k in KEYS]
        for i in range(n):
            xi = x[i]
            if xi:
                t[i] += xi * y
                row = S[i]
                for j in range(i, n):
                    row[j] += xi * x[j]
    order = sorted(by)
    out = []
    for i, d in enumerate(order):
        S, t = by[d]
        for a in range(n):
            for b in range(a):
                S[a][b] = S[b][a]
        out.append((len(order) - 1 - i, S, t))
    return out


def fit_sums(sums, prior, lam=RIDGE_N, half_life=HALF_LIFE, off=()):
    """加權最小平方法（越近的資料越重要），比重往研究給的起始值拉一點（不會學出奇怪的答案）；off 裡的線索不用（比重 0）"""
    if not sums:
        return None
    idx = [0] + [i for i, k in enumerate(KEYS, 1) if k not in off]
    m = len(idx)
    A = [[0.0] * m for _ in range(m)]
    b = [0.0] * m
    for age, S, t in sums:
        wt = 0.5 ** (age / half_life)
        for a, i in enumerate(idx):
            Si, Aa = S[i], A[a]
            b[a] += wt * t[i]
            for c, j in enumerate(idx):
                Aa[c] += wt * Si[j]
    for a, i in enumerate(idx[1:], 1):
        A[a][a] += lam
        b[a] += lam * prior[KEYS[i - 1]]
    beta = solve(A, b)
    if beta is None:
        return None
    w = {k: 0.0 for k in KEYS}
    for a, i in enumerate(idx[1:], 1):
        w[KEYS[i - 1]] = beta[a]
    return beta[0], w


def fit_ridge(samples, prior, lam=RIDGE_N, half_life=HALF_LIFE, off=()):
    return fit_sums(day_sums(samples), prior, lam, half_life, off)


def rank(xs):
    """排名（同分取平均名次）"""
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2
        i = j + 1
    return r


def rank_ic(pred, real):
    """預測準度：預測的排名跟真正漲跌的排名有多像（-1～1，0 = 跟亂猜一樣）"""
    if len(pred) < 10:
        return None
    return corr(rank(pred), rank(real))


def prior_for(h):
    """抱 h 天的起始比重：線索的效果大約跟著 √h 變大"""
    return {k: PRIOR[k] * math.sqrt(h) for k in KEYS}


def cand_prior(key, h):
    """學法的起始比重（「精簡」不用的線索是 0）"""
    off = MODEL.get(key, {}).get("off", ())
    return {k: 0.0 if k in off else v for k, v in prior_for(h).items()}


def start_weights(key):
    return {str(h): {"w": cand_prior(key, h), "a": 0.0} for h in HORIZONS}


def tidy(w, h):
    """存檔用：小數留 8 位；固定的線索（早盤走勢）一定等於研究的起始比重"""
    out = {k: round(v, 8) for k, v in w.items()}
    out.update({k: prior_for(h)[k] for k in FIXED})
    return out


def derive_c(c):
    """不用存的學法：研究起點（固定不學）和綜合（平均）直接算出來"""
    out = dict(c)
    for m in MODELS:
        if m["key"] in out:
            continue
        if "mix" in m:
            out[m["key"]] = {hk: {"w": tidy(x["w"], int(hk)), "a": round(x["a"], 8)}
                             for hk, x in mix_weights(out, m["mix"]).items()}
        elif "lam" not in m:
            out[m["key"]] = {str(h): {"w": tidy(cand_prior(m["key"], h), h), "a": 0.0} for h in HORIZONS}
    return out


def pack_c(c):
    """存檔時只存真的學出來的學法（研究起點和綜合可以算出來，省空間）"""
    return {k: v for k, v in c.items() if "lam" in MODEL.get(k, {})}


def mix_weights(c, keys):
    """好幾個學法的平均（線性模型：平均比重 = 平均預測）"""
    out = {}
    for hk in c[keys[0]]:
        ws = [c[k][hk] for k in keys]
        out[hk] = {"w": {f: sum(x["w"][f] for x in ws) / len(ws) for f in KEYS}, "a": sum(x["a"] for x in ws) / len(ws)}
    return out


def new_model():
    return {"v": MODEL_V, "m": start_weights(DEFAULT_MODEL), "c": {m["key"]: start_weights(m["key"]) for m in MODELS},
            "scales": dict(DEFAULT_SCALES), "warm": False, "log": []}


def new_tour(today=None):
    return {"champ": DEFAULT_MODEL, "since": ymd(today) if today else "", "ic": {}, "results": {}, "history": [],
            "last_check": None}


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


def state_value(st):
    pos = (st or {}).get("pos")
    return float((st or {}).get("cash", 0)) + (float(pos.get("cost", 0)) if pos else 0.0)


def new_strat(today):
    return {"active": DEFAULT_STRATEGY, "chosen": False, "since": ymd(today), "results": {}, "eval": None,
            "history": [], "last_check": None, "weeks": {}}


def new_state(now):
    today = now.date()
    late = today.weekday() < 5 and now.hour * 60 + now.minute > BUY_END    # 今天已經過了買股票的時間 → 從下一個交易日開始
    return {"v": STATE_V, "round": 1, "cash": float(START_CASH), "pos": None, "trades": [], "days": {},
            "created": ymd(today), "last_day": ymd(today if late else today - datetime.timedelta(days=1)),
            "stage": 0, "best_stage": 0, "peak": float(START_CASH), "goal_done": "",
            "rounds": [{"round": 1, "start": ymd(today), "end": "", "peak": float(START_CASH)}],
            "model": new_model(), "wh": {}, "strat": new_strat(today), "tour": new_tour(today), "reports": {}, "value_hist": [],
            "last_pick": None, "last_sell": None, "last_hold": None, "restart": None}


def week_rate(st):
    """一週（或好幾週加起來）的成績 → 平均每個交易日賺幾 %（考慮抱幾天、休息幾天）"""
    if not st:
        return -1.0
    n, rest = st.get("n", 0), st.get("rest", 0)
    ent = n - rest
    if n <= 0:
        return -1.0
    if ent <= 0:
        return 0.0                                   # 每天都休息：不賺不賠
    er, eh, p = st["sr"] / ent, st["sh"] / ent, rest / n
    cycle = max(eh, 1.0) + (p / (1 - p) if p < 1 else 0.0)   # 抱的天數＋賣掉後平均要等幾天才買下一支
    return er / cycle


def result_line(s, r):
    """策略成績的白話：每個月大約賺多少、平均每筆、抱幾天、休息幾成"""
    return (f"{s['name']}：每個月大約 {r['month'] * 100:+.1f}%（平均每筆 {r['er'] * 100:+.2f}%、"
            f"平均抱 {r['eh']:.1f} 天、休息 {r['rest'] * 100:.0f}% 的日子）")


def strategy_results(weeks):
    """把每週的成績加起來（越近的週越重要）→ 每種策略平均每筆賺多少、抱幾天、休息幾成、每個月大約賺多少"""
    order = sorted(weeks)
    out = {}
    for s in STRATEGIES:
        acc = {"n": 0.0, "rest": 0.0, "sr": 0.0, "sh": 0.0}
        for i, wk in enumerate(order):
            x = weeks[wk]["s"].get(s["key"])
            if not x:
                continue
            w = 0.5 ** ((len(order) - 1 - i) / DECAY_WEEKS)
            for k in acc:
                acc[k] += w * x[k]
        ent = acc["n"] - acc["rest"]
        if acc["n"] <= 0:
            continue
        rate = week_rate(acc)
        out[s["key"]] = {"rate": rate, "month": rate * MONTH_DAYS, "er": acc["sr"] / ent if ent > 0 else 0.0,
                         "eh": acc["sh"] / ent if ent > 0 else 0.0, "rest": acc["rest"] / acc["n"],
                         "days": sum(weeks[wk]["s"].get(s["key"], {}).get("n", 0) for wk in order)}
    if len(out) < len(STRATEGIES):
        return {}
    return out


class HouseFund:
    """買房基金遊戲的大腦。run() 在背景執行緒做事（連網、交易、復盤），回傳要顯示的事件"""

    def __init__(self, folder, cfg=None):
        self.dir = Path(folder)
        self.cfg_func = cfg or (lambda: dict(DEFAULT_CFG))
        self.lock = threading.RLock()
        self.memo = {}
        self.pending_restart = None
        st = _read_json(self.dir / "state.json")
        if isinstance(st, dict) and st.get("v") == 1:             # v1.29 的舊存檔：換新玩法 → 封存起來，歸零重新開始
            self.pending_restart = {"why": "upgrade", "from": round(state_value(st), 2), "round": st.get("round", 1)}
            self.archive(st, "v1.29")
            st = None
        self.state = st if isinstance(st, dict) and st.get("v") == STATE_V else None
        if self.state is not None:
            self.upgrade_model(self.state)
        self.market = Market(_read_json(self.dir / "market.json"))
        self.market_dirty = False
        self.view = None
        self.refresh_view()

    @staticmethod
    def upgrade_model(st):
        """舊的模型升級（錢、房子、交易紀錄都不動）：
        v1.32（每週學一次）→ 比重還能用、現在用的學法留著，每天的比重和預測準度、策略成績重算；
        v1.31 以前：線索換了，舊的比重不能用 → 重新學"""
        mv = (st.get("model") or {}).get("v")
        sd = st.setdefault("strat", new_strat(datetime.date.today()))
        if mv in (2, 3):
            t = st.setdefault("tour", new_tour())
            if mv == 2:                                  # v1.32：每週的比重 → 每天重算，換學法的檢查也重來
                st["wh"] = {}
                st["model"].pop("upto", None)
                t["last_check"] = None
            t.update(ic={}, results={}, eval={})         # 每天的成績重算（v1.34 要多記校正用的數字）
            st["model"]["v"] = MODEL_V
            sd["weeks"], sd["results"] = {}, {}
        elif mv != MODEL_V:
            st["model"] = new_model()
            st["wh"] = {}
            sd["weeks"], sd["results"] = {}, {}
            st["tour"] = new_tour()
        st.setdefault("tour", new_tour())

    # ---------- 存檔 ----------
    def ensure_state(self, now=None):
        if self.state is None:
            now = now or now_tw()
            self.state = new_state(now)
            if self.pending_restart:
                self.state["restart"] = dict(self.pending_restart, date=ymd(now.date()), shown=False)
                self.pending_restart = None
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
            v["_active"] = self.active()["key"]
            v["_locked"] = self.locked()
            v["_champ"] = self.champ()
        self.view = v

    def cfg(self):
        c = dict(DEFAULT_CFG)
        c.update(self.cfg_func() or {})
        return c

    def archive(self, st, tag):
        """舊的存檔和復盤報告搬到 house_fund/archive/（不會刪掉）"""
        try:
            arc = self.dir / "archive"
            arc.mkdir(parents=True, exist_ok=True)
            path = arc / f"state-{tag}.json"
            if not path.exists():
                _write_json(path, st)
            rep = self.dir / "reports"
            if rep.is_dir() and any(rep.iterdir()):
                dest, k = arc / f"reports-{tag}", 2
                while dest.exists():
                    dest, k = arc / f"reports-{tag}-{k}", k + 1
                os.replace(rep, dest)
        except OSError as err:
            print("[買房基金] 封存舊存檔失敗：", err)

    def restart(self, now=None):
        """歸零重新開始：錢、房子、交易紀錄、復盤報告重來（舊的封存在 archive/）；
        模型學到的比重、策略比較、證交所資料都留著。背景正在做事時回傳 False（等一下再試）"""
        now = now or now_tw()
        if not self.lock.acquire(blocking=False):
            return False
        try:
            old = self.state
            new = new_state(now)
            if old:
                self.archive(old, "restart-" + now.strftime("%Y%m%d-%H%M%S"))
                new["model"], new["wh"] = old["model"], old.get("wh") or {}
                new["tour"] = old.get("tour") or new["tour"]
                s = old.get("strat") or new["strat"]
                new["strat"] = dict(s, history=list(s.get("history") or []))
                new["restart"] = {"why": "manual", "from": round(state_value(old), 2), "round": old.get("round", 1),
                                  "date": ymd(now.date()), "shown": True}
            elif self.pending_restart:
                new["restart"] = dict(self.pending_restart, date=ymd(now.date()), shown=True)
                self.pending_restart = None
            self.state = new
            self.save()
            return True
        finally:
            self.lock.release()

    # ---------- 策略 ----------
    def locked(self):
        """使用者在設定裡指定了策略（不是 auto）"""
        return str(self.cfg().get("strategy") or "auto") in STRAT

    def active(self):
        k = str(self.cfg().get("strategy") or "auto")
        if k in STRAT:
            return STRAT[k]
        return STRAT.get(((self.state or {}).get("strat") or {}).get("active"), STRAT[DEFAULT_STRATEGY])

    def champ(self):
        """現在用的學法"""
        k = ((self.state or {}).get("tour") or {}).get("champ")
        return k if k in MODEL else DEFAULT_MODEL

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
            st = self.state
            before = json.dumps(st, sort_keys=True, default=str)
            self.memo = {}
            ev = []
            r = st.get("restart")
            if r and not r.get("shown"):
                r["shown"] = True
                ev.append(dict(r, type="restart"))
            self.fetch_market(now, budget=100)             # 第一次要抓 90 天的資料（分幾次抓，每次大約 6 分鐘），之後每天 2 次
            added = self.fill_history()                   # 有新的一天的資料 → 每種學法重新學一次
            self.sync_live(now)                           # 接下來的交易用最新學到的比重
            if st["model"]["warm"] and added:
                tour = st["tour"]                         # 每天更新各學法的準度；要不要換學法每週六才決定（第一次例外）
                mev = self.tournament(now, check=not tour.get("last_check"))
                ev += mev
                if mev or not st["strat"]["chosen"] or not st["strat"].get("results"):
                    ev += self.evaluate(now)              # 還沒選過策略、換了學法或剛升級（成績要重算）：比較一次策略
            ev += self.advance(now)
            ev += self.weekly(now)
            self.memo = {}
            if self.market_dirty or not (self.dir / "state.json").exists() or \
                    json.dumps(st, sort_keys=True, default=str) != before:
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
            self.memo = {}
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
        """把該做的交易依序做完：電腦沒開的日子用估算價格補做，今天的用即時價格。
        10:00 看手上的股票（續抱或賣），手上沒有股票時 11:00 挑新的"""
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
            s = self.active()
            wkey, wmodel = self.weights_for(D)                   # 只用 D 以前的資料學到的比重（補做的日子也不偷看）
            model, mkey = (wmodel, "wh:" + wkey) if wmodel else (st["model"], "live")
            pos = st["pos"]
            if pos and pos["date"] < D:                          # ---- 10:00 手上的股票：續抱還是賣 ----
                if cached:
                    price, live = est_open_price(mk.row(D, pos["code"])), False
                    if price is None:                            # 那天沒有成交（暫停交易）→ 續抱
                        pos["held"] = pos.get("held", 0) + 1
                        ev.append(self.hold(None, D, False, now, "nodata", None, s))
                        st["last_day"] = D
                        continue
                elif SELL_START <= mins < MARKET_CLOSE:
                    q = self.quotes([pos["code"]])
                    if q is None:
                        break
                    if q["date"] and q["date"] != D:
                        mk.mark_closed(D)
                        self.market_dirty = True
                        ev.append({"type": "closed", "date": D})
                        break
                    price, live = (q["q"].get(pos["code"]) or {}).get("price"), True
                    if not price:
                        break
                else:
                    break
                pos["held"] = pos.get("held", 0) + 1
                go, why, pred = self.exit_check(s, pos, D, P, price, model, mkey)
                if not go:
                    ev.append(self.hold(price, D, live, now, why, pred, s))
                    st["last_day"] = D
                    continue
                ev.append(self.sell(price, D, live, now, why=why, pred=pred, strat=s))
            if st["pos"]:
                st["last_day"] = D
                continue
            if cached:                                           # ---- 11:00 挑股票 ----
                dec = self.decide(D, P, model=model, h=s["h"], key=mkey)
            elif BUY_START <= mins <= BUY_END:
                cands = self.candidates(P, s["h"], model=model, key=mkey)
                q = self.quotes(cands) if cands else {"date": D, "q": {}}
                if q is None:
                    break
                if q["date"] and q["date"] != D:
                    mk.mark_closed(D)
                    self.market_dirty = True
                    ev.append({"type": "closed", "date": D})
                    break
                dec = self.decide(D, P, quotes=q, model=model, h=s["h"], key=mkey)
            else:
                break                    # 還沒 11:00，或電腦 13:25 以後才開 → 等收盤資料出來再估算
            ev.append(self.apply_decision(dec, now, s))
            st["last_day"] = D
        return ev

    def pack(self, P, model, key):
        """P（前一個交易日）全部股票的日線索和分數；同一次執行裡重複用"""
        mkey = ("pack", P, key)
        if mkey not in self.memo:
            mk = self.market
            dates = mk.dates()
            daily = daily_feats(mk, dates, dates.index(P)) if P in mk.days else {}
            codes = list(daily)
            rows = [daily[c]["f"] for c in codes]
            meds = medians(rows, DAILY_CONT) if rows else {}
            zd = standardize(rows, model["scales"], DAILY_CONT, meds) if rows else []
            self.memo[mkey] = {"daily": daily, "z": dict(zip(codes, zd)), "meds": meds, "pre": {}}
        return self.memo[mkey]

    @staticmethod
    def pre_scores(pk, model, h):
        hk = str(h)
        if hk not in pk["pre"]:
            m = model["m"][hk]
            w, a = m["w"], m["a"]
            pk["pre"][hk] = {c: a + sum(w[k] * z[k] for k in DAILY_KEYS) for c, z in pk["z"].items()}
        return pk["pre"][hk]

    def candidates(self, P, h, model=None, cash=None, key="live"):
        model = model or self.state["model"]
        cash = self.state["cash"] if cash is None else cash
        pk = self.pack(P, model, key)
        pre = self.pre_scores(pk, model, h)
        cfg = self.cfg()
        daily = pk["daily"]
        afford = []
        for c in daily:
            px = daily[c]["c"] * 1.02 * (1 + cfg["slip"])
            if px + fee(px, cfg) <= cash + 1e-9:                # 至少買得起 1 股
                afford.append(c)
        return sorted(afford, key=lambda c: -pre[c])[:N_CANDIDATES]

    def decide(self, D, P, quotes=None, model=None, cash=None, h=1, key="live"):
        mk, cfg = self.market, self.cfg()
        model = model or self.state["model"]
        cash = self.state["cash"] if cash is None else cash
        w = model["m"][str(h)]["w"]
        live = quotes is not None
        res = {"date": D, "live": live, "cands": [], "pick": None, "rest": True, "cost": None, "why": "", "h": h}
        pk = self.pack(P, model, key)
        daily, zmap = pk["daily"], pk["z"]
        if not daily:
            res["why"] = "nodata"
            return res
        pre = self.pre_scores(pk, model, h)
        cands = self.candidates(P, h, model, cash, key)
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
            am = price / op - 1 if live else 0.0                 # 估算的日子不知道 11 點真的價格 → 早盤走勢不算分
            rows.append((c, price, {"gap": op / daily[c]["c"] - 1, "am": am}))
        if not rows:
            res["why"] = "noquote"
            return res
        zi = standardize([x[2] for x in rows], model["scales"], INTRADAY)
        out = []
        for (c, price, fi), z in zip(rows, zi):
            zf = dict(zmap[c])
            zf["gap"], zf["am"] = z["gap"], z["am"]
            raw = dict(daily[c]["f"], **fi, volx=daily[c]["volx"])
            rp = pre[c] + w["gap"] * z["gap"] + w["am"] * z["am"]
            out.append({"code": c, "name": mk.name(c), "price": round(price, 2), "raw_pred": rp,
                        "pred": self.cal_pred(P, h, model, rp), "z": zf, "raw": raw})
        out.sort(key=lambda x: -x["raw_pred"])
        res["cal"] = self.calib(P, h)[0]
        best = next((x for x in out if plan_buy(cash, x["price"], cfg)["shares"] >= 1), None)
        res["cands"] = out
        if not best:
            res["why"] = "money"
            return res
        res["pick"] = best
        res["cost"] = cost_rate(cash, best["price"], cfg)
        res["rest"] = best["pred"] < res["cost"] * float(cfg["margin"])
        res["why"] = "low" if res["rest"] else ""
        return res

    def score_one(self, P, code, model, h, key):
        """手上抱著的股票重新打分數（只用到前一個交易日的資料）；算不出來回傳 None"""
        pk = self.pack(P, model, key)
        z = pk["z"].get(code)
        if z is None:
            mk = self.market
            dates = mk.dates()
            one = daily_feats(mk, dates, dates.index(P), only=code) if P in mk.days else {}
            if code not in one or not pk["meds"]:
                return None
            z = standardize([one[code]["f"]], model["scales"], DAILY_CONT, pk["meds"])[0]
        m = model["m"][str(h)]
        return self.cal_pred(P, h, model, m["a"] + sum(m["w"][k] * z[k] for k in DAILY_KEYS))

    def exit_check(self, s, pos, D, P, price, model, key):
        """照策略 s 決定 10:00 要不要賣 → (賣不賣, 原因, 重新打的分數)"""
        held = pos.get("held", 0)
        chg = price / pos["price"] - 1 if pos.get("price") else 0.0
        if s["exit"] == "guard":
            if chg <= s["stop"]:
                return True, "stop", None
            if chg >= s["take"]:
                return True, "take", None
            if held >= s["max"]:
                return True, "max", None
            return False, "guard_ok", None
        if s["exit"] == "vguard":
            lo, hi = vbands(s, pos.get("sig"))
            if chg <= lo:
                return True, "vstop", None
            if chg >= hi:
                return True, "vtake", None
            if held >= s["max"]:
                return True, "max", None
            return False, "vguard_ok", None
        if s["exit"] == "score":
            pred = self.score_one(P, pos["code"], model, s["h"], key)
            if held >= s["max"]:
                return True, "max", pred
            if pred is not None and pred < 0:
                return True, "score", pred
            return False, "score_ok", pred
        if s["exit"] == "switch":
            pred = self.score_one(P, pos["code"], model, s["h"], key)
            if held >= s["max"]:
                return True, "max", pred
            if pred is None:
                return False, "keep", None
            if pred < 0:
                return True, "score", pred
            pre = self.pre_scores(self.pack(P, model, key), model, s["h"])
            alt = max((v for c, v in pre.items() if c != pos["code"]), default=None)
            alt = self.cal_pred(P, s["h"], model, alt) if alt is not None else None
            cost = cost_rate(max(float(START_CASH), float(pos.get("cost") or START_CASH)), price, self.cfg()) or 0.007
            if alt is not None and alt - pred > cost:
                return True, "better", pred
            return False, "keep", pred
        if held >= s["max"]:
            return True, "time", None
        return False, "wait", None

    def trim_days(self):
        days = self.state["days"]
        for old in sorted(days)[:-60]:
            del days[old]

    def apply_decision(self, dec, now, s=None):
        st, cfg = self.state, self.cfg()
        s = s or self.active()
        D, best, h = dec["date"], dec["pick"], dec.get("h", s["h"])
        w = st["model"]["m"][str(h)]["w"]
        live = dec["live"]
        rec = {"live": live, "cash": round(st["cash"], 2), "cost": dec["cost"], "h": h, "strategy": s["key"],
               "cands": [[x["code"], x["price"], round(x["pred"], 6)] for x in dec["cands"]]}
        top = [{"code": x["code"], "name": x["name"], "price": x["price"], "pred": x["pred"]} for x in dec["cands"][:3]]
        ev = {"date": D, "live": live, "cost": dec["cost"], "top": top, "time": now.strftime("%H:%M") if live else "11:00",
              "round": st["round"], "h": h, "strategy": s["key"], "cal": dec.get("cal")}
        if best:
            rec["fav"] = {"code": best["code"], "name": best["name"], "price": best["price"], "pred": best["pred"],
                          "reasons": reasons(best, w, est=not live)}
            ev["fav"] = rec["fav"]
        if best and not dec["rest"]:
            b = plan_buy(st["cash"], best["price"], cfg)
            pos = {"code": best["code"], "name": best["name"], "date": D, "time": ev["time"], "price": best["price"],
                   "px": b["px"], "shares": b["shares"], "amount": b["amount"], "fee": b["fee"],
                   "cost": b["amount"] + b["fee"], "pred": best["pred"], "reasons": rec["fav"]["reasons"],
                   "est": not live, "flip": best["z"]["flip"], "round": st["round"], "held": 0, "h": h,
                   "strategy": s["key"], "sig": best["raw"].get("risk"), "plan": plan_text(s["key"], D, best["raw"].get("risk")),
                   "model": self.champ()}
            st["cash"] -= pos["cost"]
            st["pos"] = pos
            rec["kind"] = "buy"
            ev.update(type="buy", pos=pos, cash=st["cash"], plan=pos["plan"])
        else:
            rec["kind"] = "rest"
            rec["why"] = dec["why"] or "low"
            ev.update(type="rest", why=rec["why"], cash=st["cash"])
        st["days"][D] = rec
        self.trim_days()
        st["last_pick"] = ev
        return ev

    def hold(self, price, D, live, now, why, pred, s=None):
        """10:00 決定續抱"""
        st, cfg = self.state, self.cfg()
        s = s or self.active()
        pos = st["pos"]
        px = price or pos["price"]
        chg = px / pos["price"] - 1 if pos["price"] else 0.0
        pnl = sell_result(pos["shares"], px, cfg)["net"] - pos["cost"]
        ev = {"type": "hold", "date": D, "live": live, "time": now.strftime("%H:%M") if live else "10:00",
              "pos": dict(pos), "price": round(px, 2), "chg": chg, "pnl": pnl, "held": pos["held"], "why": why,
              "why_text": exit_text(why, s, chg, pred), "pred": pred, "strategy": s["key"],
              "left": max(s["max"] - pos["held"], 0), "cash": st["cash"], "round": st["round"]}
        st["days"][D] = {"kind": "hold", "live": live, "code": pos["code"], "name": pos["name"], "price": round(px, 2),
                         "chg": chg, "held": pos["held"], "why": why, "pred": pred, "strategy": s["key"]}
        self.trim_days()
        st["last_hold"] = ev
        return ev

    def sell(self, price, D, live, now, why="", pred=None, strat=None):
        st, cfg = self.state, self.cfg()
        pos = st["pos"]
        s = strat or STRAT.get(pos.get("strategy")) or self.active()
        s_ = sell_result(pos["shares"], price, cfg)
        before = st["cash"] + pos["cost"]
        pnl = s_["net"] - pos["cost"]
        slip = pos["shares"] * (pos["px"] - pos["price"]) + pos["shares"] * (price - s_["px"])
        chg = price / pos["price"] - 1 if pos["price"] else 0.0
        trade = dict(pos, sell_date=D, sell_time=now.strftime("%H:%M") if live else "10:00", sell_price=round(price, 2),
                     sell_px=s_["px"], sell_amount=s_["amount"], sell_fee=s_["fee"], tax=s_["tax"], net=s_["net"],
                     pnl=pnl, pnl_pct=pnl / pos["cost"] if pos["cost"] else 0.0, sell_est=not live, slip=slip,
                     held=pos.get("held", 1), why=why, why_text=exit_text(why, s, chg, pred), sell_strategy=s["key"])
        st["cash"] += s_["net"]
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
    def gapfree(self):
        """第 i 個交易日跟前一個交易日中間沒有缺資料"""
        if ("gapfree",) not in self.memo:
            dates = self.market.dates()
            self.memo[("gapfree",)] = [i > 0 and self.prev_trading(dates[i]) == dates[i - 1] for i in range(len(dates))]
        return self.memo[("gapfree",)]

    def day_data(self, d):
        """訓練資料的一天（第 d 個交易日 D）：所有夠活躍的股票的線索（用 D 的均價當買進價），
        和抱 1／3／5 天的答案（第 h 個交易日的估計 10:00 價格 ÷ 買進價 - 1）；還不知道的答案是 None"""
        key = ("day", d)
        if key in self.memo:
            return self.memo[key]
        mk = self.market
        dates = mk.dates()
        ok = self.gapfree()
        out = None
        if HISTORY_NEED <= d < len(dates) and ok[d]:
            D = dates[d]
            daily = daily_feats(mk, dates, d - 1)
            sd = mk.days[D]["s"]
            later = []
            for j in range(d + 1, min(d + max(HORIZONS), len(dates) - 1) + 1):
                if not ok[j]:
                    break
                later.append(mk.days[dates[j]]["s"])
            raws, ys = [], {h: [] for h in HORIZONS}
            for code, it in daily.items():
                rd = sd.get(code)
                buy = est_noon_price(rd)
                if not buy:
                    continue
                raws.append(dict(it["f"], gap=rd[0] / it["c"] - 1, am=0.0))   # 早盤走勢估算不出來 → 不學（見 FIXED）
                for h in HORIZONS:
                    y = None
                    if len(later) >= h:
                        rows = [ld.get(code) for ld in later[:h]]
                        if all(r is not None and r[6] is not None for r in rows):   # 中間停牌或除權息：答案不準，不拿來學
                            sell = est_open_price(rows[-1])
                            if sell:
                                lim = 0.1 * math.sqrt(h)
                                y = clip(sell / buy - 1, -lim, lim)
                    ys[h].append(y)
            if raws:
                out = (D, raws, ys)
        self.memo[key] = out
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

    def fit_at(self, last):
        """只用第 last 個交易日（含）以前的資料學一次，不偷看之後的價格。每種學法都學一組。
        回傳 {"c": {學法: 抱 1／3／5 天的比重}, "m": 標準學法的比重, "scales", "n", "days", "smp"}；資料不夠回傳 None"""
        days = []
        for d in range(max(HISTORY_NEED, last - TRAIN_DAYS), last):
            x = self.day_data(d)
            if x:
                days.append((d, x))
        if not days:
            return None
        scales = {k: round(v, 8) for k, v in self.estimate_scales([x for _, x in days]).items()}
        zs = [standardize(raws, scales, DAILY_CONT + list(INTRADAY)) for _, (_, raws, _) in days]
        c = {m["key"]: {} for m in MODELS if "lam" in m}
        n, smp = {}, {}
        for h in HORIZONS:
            hk = str(h)
            samples = []
            for (d, (D, raws, ys)), z in zip(days, zs):
                if d + h > last:
                    continue
                samples.extend((D, zz, y) for zz, y in zip(z, ys[h]) if y is not None)
            if h == 1 and len(samples) < 200:
                return None
            sums = day_sums(samples) if len(samples) >= 50 else []
            for m in MODELS:
                if "lam" not in m:
                    continue
                pr = cand_prior(m["key"], h)
                fit = fit_sums(sums, pr, m["lam"], m["hl"], m.get("off", ())) if sums else None
                a, w = fit if fit else (0.0, pr)
                c[m["key"]][hk] = {"w": tidy(w, h), "a": round(0.5 * a, 8)}       # 平均漲跌（大盤）只信一半
            n[hk], smp[hk] = len(samples), samples
        c = derive_c(c)
        return {"c": c, "m": c[DEFAULT_MODEL], "scales": scales, "n": n, "days": len(days), "smp": smp}

    def sync_live(self, now):
        """接下來的交易用「最新一天的資料學到的比重」（每個交易日收盤資料出來就更新一次）；有更新回傳 True"""
        st = self.state
        dates = self.market.dates()
        model = st["model"]
        if not dates or dates[-1] not in st["wh"] or model.get("upto") == dates[-1]:
            return False
        e = st["wh"][dates[-1]]
        c = self.fit_cands(dates[-1])
        ch = self.champ()
        if not model["warm"]:
            model["log"].append({"label": "第一次學習", "date": ymd(now.date()), "upto": dates[-1], "n": e.get("n", 0),
                                 "days": e.get("days", 0), "champ": ch,
                                 "w": {hk: {"old": dict(model["m"][hk]["w"]), "new": dict(c[ch][hk]["w"])} for hk in c[ch]}})
            model["log"] = model["log"][-30:]
        model.update(c=copy.deepcopy(c), m=copy.deepcopy(c[ch]), scales=dict(e["scales"]), warm=True, upto=dates[-1],
                     n=e.get("n", 0), days=e.get("days", 0))
        self.memo = {k: v for k, v in self.memo.items() if not (k[0] == "pack" and k[2] == "live")}
        return True

    def fit_cands(self, P):
        """用到 P 那天的資料學到的每種學法的比重（研究起點、綜合直接算出來）"""
        key = ("cands", P)
        if key not in self.memo:
            e = self.state["wh"].get(P)
            self.memo[key] = derive_c(e["c"]) if e else None
        return self.memo[key]

    def review_entry(self, mon, now, label):
        """這週比重的變化（現在用的學法）：這週一開始用的 → 這週最後一天學到的"""
        st = self.state
        dates = self.market.dates()
        ms, fri = ymd(mon), ymd(mon + datetime.timedelta(days=4))
        before = [d for d in dates if d < ms]
        upto = [d for d in dates if d <= fri]
        if not upto or upto[-1] not in st["wh"]:
            return None
        ch = self.champ()
        new = self.fit_cands(upto[-1])[ch]
        old_c = self.fit_cands(before[-1]) if before else None
        old = old_c[ch] if old_c else start_weights(ch)
        e = st["wh"][upto[-1]]
        entry = {"label": label, "date": ymd(now.date()), "upto": upto[-1], "n": e.get("n", 0), "days": e.get("days", 0),
                 "champ": ch, "w": {hk: {"old": dict(old[hk]["w"]), "new": dict(new[hk]["w"])} for hk in new}}
        st["model"]["log"].append(entry)
        st["model"]["log"] = st["model"]["log"][-30:]
        return entry

    def use_champ(self, key):
        """換學法：接下來用這個學法最新的比重"""
        st = self.state
        st["tour"]["champ"] = key
        c = st["model"].get("c") or {}
        if key in c:
            st["model"]["m"] = copy.deepcopy(c[key])
        self.memo = {k: v for k, v in self.memo.items() if not (k[0] == "pack" and k[2] == "live")}

    # ---------- 模型錦標賽：每天用「那時候的比重」打分數，看哪種學法預測得準 ----------
    def score_days(self):
        """每個交易日、每種學法的預測準度（用前一個交易日以前的資料學的比重，不偷看）；答案還沒全出來的日子之後會重算"""
        st, mk = self.state, self.market
        tour = st["tour"]
        ic = tour.setdefault("ic", {})
        dates = mk.dates()
        for d in range(HISTORY_NEED, len(dates)):
            D = dates[d]
            old = ic.get(D)
            if old and old.get("final"):
                continue
            e = st["wh"].get(dates[d - 1])                       # 前一個交易日以前的資料學到的比重
            x = self.day_data(d) if e else None
            if not x:
                continue
            _, raws, ys = x
            z = standardize(raws, e["scales"], DAILY_CONT + list(INTRADAY))
            row, final = {}, True
            for key, cw in self.fit_cands(dates[d - 1]).items():
                ics, tops, cals = [], [], []
                for h in HORIZONS:
                    m = cw[str(h)]
                    w, a = m["w"], m["a"]
                    pairs = [(a + sum(w[k] * zz[k] for k in KEYS), y) for zz, y in zip(z, ys[h]) if y is not None]
                    if len(pairs) < max(10, len(z) // 2):
                        final = False
                        ics.append(None)
                        tops.append(None)
                        cals.append(None)
                        continue
                    pr = [p for p, _ in pairs]
                    v = rank_ic(pr, [y for _, y in pairs])
                    ics.append(round(v, 5) if v is not None else None)
                    best = sorted(pairs, key=lambda t: -t[0])[:EVAL_TOP]
                    tops.append(round(sum(y for _, y in best) / len(best), 6))
                    mx, my = sum(pr) / len(pr), sum(y for _, y in pairs) / len(pairs)   # 校正用：當天的「預估高一點 → 真的多漲多少」
                    cals.append([round(sum((x - mx) * (y - my) for x, y in pairs), 12),
                                 round(sum((x - mx) ** 2 for x in pr), 12)])
                row[key] = {"ic": ics, "top": tops, "cal": cals}
            ic[D] = {"c": row, "final": final}
        for old in sorted(ic)[:-TOUR_KEEP]:
            del ic[old]
        self.memo = {k: v for k, v in self.memo.items() if k[0] != "cal"}
        return ic

    def calib(self, P, h, champ=None):
        """預估校正：資料用到 P 那天時，現在的學法的預估要打幾折 → (倍數, 用了幾天)。
        只看「答案在 P 以前就知道」的日子（不偷看）、最近 CAL_DAYS 天。
        預估會多漲的真的有多漲（可靠程度 CAL_T 以上）→ 不打折；沒有明顯多漲 → 照成績打折（真的一點訊號都沒有時大約 2 折，幾乎都休息）。
        一律照成績打折的做法試過：訊號很弱但真的有的時候會少賺，所以不用（見 docs/HOUSE_FUND_RESEARCH.md）"""
        ch = champ or self.champ()
        key = ("cal", P, ch, h)
        if key in self.memo:
            return self.memo[key]
        dates = self.market.dates()
        iP = bisect.bisect_right(dates, P) - 1
        hi = HORIZONS.index(h)
        got = []
        for D in sorted((self.state.get("tour") or {}).get("ic") or {}, reverse=True):
            i = bisect.bisect_left(dates, D)
            if i >= len(dates) or dates[i] != D or i + h > iP:
                continue
            c = (((self.state["tour"]["ic"][D].get("c") or {}).get(ch) or {}).get("cal") or [None] * len(HORIZONS))[hi]
            if c and c[1] > 0:
                got.append(c)
                if len(got) >= CAL_DAYS:
                    break
        self.memo[key] = out = (cal_factor(got, h), len(got))
        return out

    def cal_pred(self, P, h, model, raw):
        """校正後的預估：大盤平均（模型的常數項）不動，「比平均強多少」乘上校正倍數"""
        a = model["m"][str(h)]["a"]
        return a + self.calib(P, h)[0] * (raw - a)

    @staticmethod
    def day_ic(x):
        v = [i for i in (x or {}).get("ic", []) if i is not None]
        return sum(v) / len(v) if v else None

    def tournament(self, now, check=True):
        """比較每種學法的預測準度。要比現在用的「多 1 分以上、而且統計上夠可靠」才換（一起比好幾個，門檻提高）。
        check=False：只更新成績、不考慮換（每天看成績，但每週才決定一次，避免天天看、碰巧換掉）"""
        st = self.state
        tour = st["tour"]
        ic = self.score_days()
        days = sorted(ic)[-TOUR_DAYS:]
        ch = self.champ()
        res = {}
        for m in MODELS:
            vals = [self.day_ic(ic[D]["c"].get(m["key"])) for D in days]
            vals = [v for v in vals if v is not None]
            tops = {}
            for i, h in enumerate(HORIZONS):
                tv = [ic[D]["c"][m["key"]]["top"][i] for D in days
                      if m["key"] in ic[D]["c"] and ic[D]["c"][m["key"]]["top"][i] is not None]
                tops[str(h)] = sum(tv) / len(tv) if tv else None
            if vals:
                res[m["key"]] = {"ic": sum(vals) / len(vals), "n": len(vals), "top": tops,
                                 "hit": sum(1 for v in vals if v > 0) / len(vals)}
        tour["results"] = res
        dates = self.market.dates()
        if dates:
            tour["cal"] = {str(h): list(self.calib(dates[-1], h, ch)) for h in HORIZONS}
        tour["eval"] = {"date": ymd(now.date()), "days": len(days), "from": days[0] if days else "",
                        "to": days[-1] if days else ""}
        if not check:
            return []
        best, best_t, best_gain, best_n = None, 0.0, 0.0, 0
        for m in MODELS:
            if m["key"] == ch:
                continue
            diffs = []
            for D in days:
                a, b = self.day_ic(ic[D]["c"].get(m["key"])), self.day_ic(ic[D]["c"].get(ch))
                if a is not None and b is not None:
                    diffs.append(a - b)
            if len(diffs) < 2:
                continue
            mean = sum(diffs) / len(diffs)
            sd = stdev(diffs)
            t = mean / (sd / math.sqrt(max(len(diffs) / TOUR_OVERLAP, 1.0))) if sd > 0 else 0.0
            if best is None or t > best_t:
                best, best_t, best_gain, best_n = m["key"], t, mean, len(diffs)
        switch = (best is not None and best_n >= TOUR_MIN and best_gain >= TOUR_GAIN and best_t >= TOUR_T)
        today = ymd(now.date())
        tour["last_check"] = {"date": today, "best": best, "gain": best_gain, "t": best_t, "n": best_n,
                              "switched": switch}
        if not switch:
            return []
        self.use_champ(best)
        if dates:
            tour["cal"] = {str(h): list(self.calib(dates[-1], h, best)) for h in HORIZONS}
        tour["since"] = today
        tour["history"].append({"date": today, "from": ch, "to": best, "gain": best_gain, "t": best_t, "n": best_n})
        tour["history"] = tour["history"][-30:]
        sd_ = st["strat"]
        sd_["weeks"] = {}                       # 策略成績要用新的學法重算
        return [{"type": "model", "from": ch, "to": best, "gain": best_gain, "t": best_t, "n": best_n,
                 "results": res, "eval": dict(tour["eval"])}]

    # ---------- 比較策略：用過去的資料把每種策略重新跑一次 ----------
    def fill_history(self):
        """每個交易日「那時候會用的比重」：只用到那天（含）為止的資料學，key = 用到哪一天。
        第 D 天的交易用前一個交易日的那一組；回傳這次新學了幾天"""
        st, mk = self.state, self.market
        dates = mk.dates()
        wh = st["wh"]
        added = 0
        for last in range(len(dates) - 1, max(WARM_DAYS - 1, len(dates) - WH_KEEP) - 1, -1):
            if dates[last] in wh:
                continue
            fit = self.fit_at(last)
            if fit is None:
                continue
            wh[dates[last]] = {"c": pack_c(fit["c"]), "scales": fit["scales"], "n": fit["n"]["1"], "days": fit["days"]}
            self.memo.pop(("cands", dates[last]), None)
            added += 1
        for old in sorted(wh)[:-WH_KEEP]:
            del wh[old]
        return added

    def weights_for(self, D):
        """D 那天「那時候會用的比重」（前一個交易日以前的資料學的、現在用的學法）→ ("前一天:學法", {"m", "scales"})"""
        dates = self.market.dates()
        i = bisect.bisect_left(dates, D)
        P = dates[i - 1] if i > 0 else None
        c = self.fit_cands(P) if P else None
        if not c:
            return None, None
        ch = self.champ()
        key = ("whm", P, ch)
        if key not in self.memo:
            self.memo[key] = {"m": c.get(ch) or c[DEFAULT_MODEL], "scales": self.state["wh"][P]["scales"]}
        return P + ":" + ch, self.memo[key]

    def eval_weeks(self):
        """可以拿來比較策略的週：有「那時候的比重」、而且電腦裡還有那週的資料"""
        dates, wh = self.market.dates(), self.state["wh"]
        return sorted({week_id(week_monday(to_date(dates[i]))) for i in range(1, len(dates)) if dates[i - 1] in wh})

    def sim_exit(self, s, code, D, price, notional, cfg, sig=None):
        """D 11:00 用 price 買 notional 元，照策略 s 每個交易日 10:00 檢查（估算價格）
        → (扣成本後的報酬, 抱幾天, 是不是已經賣掉)；買不起回傳 None"""
        b = plan_buy(notional, price, cfg)
        if not b["shares"]:
            return None
        cost = b["amount"] + b["fee"]
        mk = self.market
        dates = mk.dates()
        ok = self.gapfree()
        pos = {"code": code, "price": price, "held": 0, "date": D, "sig": sig, "cost": cost}
        last = None
        for j in range(dates.index(D) + 1, len(dates)):
            if not ok[j]:
                break
            N = dates[j]
            pos["held"] += 1
            px = est_open_price(mk.row(N, code))
            if px is None:
                continue
            last = px
            wk, model = self.weights_for(N)
            if model is None:
                wk, model = self.weights_for(D)
            go, _, _ = self.exit_check(s, pos, N, dates[j - 1], px, model, "wh:" + wk)
            if go:
                return (sell_result(b["shares"], px, cfg)["net"] - cost) / cost, pos["held"], True
        if last is None:
            return None
        return (sell_result(b["shares"], last, cfg)["net"] - cost) / cost, pos["held"], False

    def score_week(self, wk, dates, notional):
        """把一週的每個交易日都假裝買模型最看好的前 5 支（賺得過成本的才買），照每種策略算到賣出"""
        cfg = self.cfg()
        out, unresolved = {}, 0
        for s in STRATEGIES:
            n = rest = 0
            sr = sh = 0.0
            for D in dates:
                P = self.prev_trading(D)
                wkey, model = self.weights_for(D)
                if P is None or model is None:
                    continue
                dec = self.decide(D, P, model=model, cash=notional, h=s["h"], key="wh:" + wkey)
                if not dec["cands"]:
                    continue
                n += 1
                picks = [x for x in dec["cands"]
                         if x["pred"] >= (cost_rate(notional, x["price"], cfg) or 1.0) * float(cfg["margin"])][:EVAL_TOP]
                rs, hs = [], []
                for x in picks:
                    r = self.sim_exit(s, x["code"], D, x["price"], notional, cfg, x["raw"].get("risk"))
                    if r:
                        rs.append(r[0])
                        hs.append(r[1])
                        unresolved += not r[2]
                if not rs:
                    rest += 1
                    continue
                sr += sum(rs) / len(rs)
                sh += sum(hs) / len(hs)
            out[s["key"]] = {"n": n, "rest": rest, "sr": sr, "sh": sh}
        return out, unresolved

    def evaluate(self, now):
        """比較每種策略：每週的成績存起來慢慢累積（越近的週越重要）。
        第一次直接選最好的；之後要每個月多賺 1 個百分點、而且最近幾週大多比較好，才換策略"""
        st = self.state
        sd = st["strat"]
        weeks = sd.setdefault("weeks", {})
        cached = self.eval_weeks()
        if not cached:
            return []
        notional = max(float(START_CASH), state_value(st))
        newest = cached[-1]
        by_wk = {}
        for d in self.market.dates():
            by_wk.setdefault(week_id(week_monday(to_date(d))), []).append(d)
        for i, wk in enumerate(cached):
            old = weeks.get(wk)
            if old and old.get("final"):
                continue
            scores, unresolved = self.score_week(wk, by_wk.get(wk, []), notional)
            weeks[wk] = {"s": scores, "final": unresolved == 0 or len(cached) - 1 - i >= 3}
        for old in sorted(weeks)[:-KEEP_WEEKS]:
            del weeks[old]
        res = strategy_results(weeks)
        today = ymd(now.date())
        sd["results"] = res
        sd["eval"] = {"date": today, "weeks": len(weeks), "from": sorted(weeks)[0], "to": newest}
        if self.locked() or len(weeks) < MIN_EVAL_WEEKS or not res:
            return []
        act = sd["active"] if sd["active"] in STRAT else DEFAULT_STRATEGY
        best = max(STRATEGIES, key=lambda s: (round(res[s["key"]]["month"], 9), s["key"] == act))["key"]
        gain = res[best]["month"] - res[act]["month"]
        recent = sorted(weeks)[-EVAL_WEEKS:]
        won = sum(1 for wk in recent if week_rate(weeks[wk]["s"].get(best)) > week_rate(weeks[wk]["s"].get(act)))
        first = not sd["chosen"]
        switch = best != act and (first or (gain >= SWITCH_MARGIN and won >= WIN_SHARE * len(recent)))
        sd["last_check"] = {"date": today, "best": best, "gain": gain, "won": won, "of": len(recent), "switched": switch}
        if not first and not switch:
            return []
        sd["chosen"] = True
        if switch:
            sd["active"], sd["since"] = best, today
        sd["history"].append({"date": today, "from": act, "to": sd["active"], "gain": gain, "won": won,
                              "of": len(recent), "first": first})
        sd["history"] = sd["history"][-30:]
        return [{"type": "strategy", "first": first, "from": act, "to": sd["active"], "gain": gain, "won": won,
                 "of": len(recent), "results": res, "eval": dict(sd["eval"])}]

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

    def pending_weeks(self, now):
        st = self.state
        return [mon for mon in sorted({week_monday(to_date(d)) for d in st["days"]})
                if week_id(mon) not in st["reports"] and now.date() >= mon + datetime.timedelta(days=5)
                and self.week_done(mon)]

    def report_due(self, now):
        return bool(self.pending_weeks(now))

    def weekly(self, now):
        st = self.state
        ev = []
        pend = self.pending_weeks(now)
        dates = self.market.dates()
        for i, mon in enumerate(pend):
            wk = week_id(mon)
            entry = self.review_entry(mon, now, wk)
            fit = self.fit_at(dates.index(entry["upto"])) if entry else None   # 線索檢討用的資料
            smp = fit["smp"] if fit else {}
            sev, mev = [], []
            if i == len(pend) - 1:
                mev = self.tournament(now)                  # 每週六決定一次要不要換學法
                sev = self.evaluate(now)
            rep = self.make_report(mon, entry, smp, now, sev, mev)
            st["reports"][wk] = rep
            for old in sorted(st["reports"])[:-30]:
                del st["reports"][old]
            try:
                (self.dir / "reports").mkdir(parents=True, exist_ok=True)
                (self.dir / "reports" / f"{wk}.txt").write_text(report_text(rep), encoding="utf-8")
            except OSError as err:
                print("[買房基金] 寫入復盤報告失敗：", err)
            ev += mev + sev
            ev.append({"type": "report", "week": wk})
        return ev

    def realized(self, D, code, price, h=1):
        """D 買、第 h 個交易日 10:00 賣（估計），漲跌幾 %；還不知道回傳 None"""
        N = D
        for _ in range(int(h)):
            N = self.next_trading(N)
            if not N:
                return None
        sell = est_open_price(self.market.row(N, code))
        return sell / price - 1 if sell and price else None

    def strategy_lines(self, sev):
        st = self.state
        sd = st["strat"]
        res = sd.get("results") or {}
        act = self.active()
        lines = [f"現在用的策略：「{act['name']}」（{'你在設定裡指定的' if self.locked() else '寵物自己選的'}，"
                 f"{mmdd(sd.get('since') or st['created'])} 開始）：{act['desc']}"]
        if not res:
            lines.append("證交所的資料還不夠，下週再比較")
            return lines
        e = sd.get("eval") or {}
        for s in sorted(STRATEGIES, key=lambda x: -res[x["key"]]["month"]):
            lines.append(result_line(s, res[s["key"]]) + ("　← 現在用的" if s["key"] == act["key"] else ""))
        lines.append(f"（每天假裝買模型最看好的前 {EVAL_TOP} 支，照每種賣法算到賣出、扣掉手續費和稅；"
                     f"用最近 {e.get('weeks', 0)} 週的證交所資料，越近的週算越重；價格是估算的）")
        if sev:
            x = sev[0]
            if x["from"] != x["to"]:
                why = "第一次比較，選成績最好的" if x.get("first") else \
                    f"每個月多賺約 {x['gain'] * 100:.1f} 個百分點，而且最近 {x['of']} 週有 {x['won']} 週比較好"
                lines.append(f"這週換策略：從「{STRAT[x['from']]['name']}」換成「{STRAT[x['to']]['name']}」（{why}）")
            else:
                lines.append(f"資料夠了，第一次比較：「{STRAT[x['to']]['name']}」就是最好的，繼續用")
        elif self.locked():
            lines.append("你在設定裡指定了策略，寵物只比較、不會自己換（house_strategy 改成 auto 就會自己選）")
        elif e.get("weeks", 0) < MIN_EVAL_WEEKS:
            lines.append(f"成績只有 {e.get('weeks', 0)} 週，至少要 {MIN_EVAL_WEEKS} 週才會換策略")
        else:
            lc = sd.get("last_check") or {}
            best = lc.get("best")
            if best and best != act["key"] and best in STRAT:
                lines.append(f"「{STRAT[best]['name']}」比較好（每個月多約 {lc.get('gain', 0) * 100:.1f} 個百分點，"
                             f"最近 {lc.get('of', 0)} 週贏 {lc.get('won', 0)} 週），還沒超過門檻"
                             f"（每個月多 {SWITCH_MARGIN * 100:.0f} 個百分點、而且 6 成以上的週比較好），先不換，避免只是運氣好")
            else:
                lines.append("現在用的策略就是成績最好的，繼續用")
        return lines

    def tour_lines(self, mev):
        """模型比較（學法錦標賽）的白話說明"""
        tour = self.state.get("tour") or {}
        res = tour.get("results") or {}
        ch = self.champ()
        act = self.active()
        hk = str(act["h"])
        lines = [f"現在用的學法：「{MODEL[ch]['name']}」（{mmdd(tour.get('since') or self.state['created'])} 開始）："
                 f"{MODEL[ch]['desc']}"]
        if not res:
            lines.append("資料還不夠，下週再比較")
            return lines
        e = tour.get("eval") or {}
        for m in sorted(MODELS, key=lambda x: -res.get(x["key"], {}).get("ic", -9)):
            r = res.get(m["key"])
            if not r:
                continue
            top = (r.get("top") or {}).get(hk)
            line = f"{m['name']}：預測準度 {r['ic'] * 100:+.1f} 分（{r['hit'] * 100:.0f}% 的日子比亂猜準）"
            if top is not None:
                line += f"，每天前 {EVAL_TOP} 名{horizon_text(act['h'])}平均 {top * 100:+.2f}%（扣成本前）"
            lines.append(line + ("　← 現在用的" if m["key"] == ch else ""))
        cal = (tour.get("cal") or {}).get(hk)
        if cal:
            lines.append("預估校正：" + cal_text(cal, act["h"]))
        lines.append(f"（用最近 {len(ic_series(tour)['days']) or e.get('days', 0)} 個交易日、每天全部夠活躍的上市股票比較，"
                     "右鍵 → 寵物買房基金 → 模型比較 有每天的準度小圖；每一天都只用前一個交易日以前的資料學到的比重，"
                     "不偷看。預測準度 = 預測的排名跟真正漲跌的排名有多像，0 分跟亂猜一樣；"
                     "研究和開源量化工具裡，好的模型大約 3～5 分）")
        if mev:
            x = mev[0]
            lines.append(f"這週換學法：從「{MODEL[x['from']]['name']}」換成「{MODEL[x['to']]['name']}」"
                         f"（最近 {x['n']} 天平均多 {x['gain'] * 100:.1f} 分，可靠程度 {x['t']:.1f}，超過門檻 {TOUR_T}）")
        else:
            lc = tour.get("last_check") or {}
            b = lc.get("best")
            if b and b in MODEL and lc.get("gain", 0) > 0:
                lines.append(f"「{MODEL[b]['name']}」比較準一點（多 {lc['gain'] * 100:.1f} 分、可靠程度 {lc.get('t', 0):.1f}、"
                             f"{lc.get('n', 0)} 天），還沒超過門檻（多 {TOUR_GAIN * 100:.0f} 分、可靠程度 {TOUR_T}、"
                             f"至少 {TOUR_MIN} 天），先不換，避免只是運氣好")
            else:
                lines.append("現在用的學法就是最準的，繼續用")
        return lines

    def make_report(self, mon, entry, smp, now, sev=None, mev=None):
        st, mk, cfg = self.state, self.market, self.cfg()
        act = self.active()
        hk = str(act["h"])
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
        holds = [(d, r) for d, r in decs if r["kind"] == "hold"]
        value = state_value(st)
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
        lines.append(f"賣出 {len(trades)} 筆（賺 {wins}、賠 {len(trades) - wins}），買進 {len(buys)} 天、"
                     f"續抱 {len(holds)} 天、休息 {len(rests)} 天")
        if trades:
            lines.append(f"成本：手續費 {fees} 元、證交稅 {taxes} 元、零股價差約 {slips:.0f} 元")
        lines.append(f"房子進度：{STAGES[stage_of(value)][1]}（{value:,.0f} / {GOAL:,} 元）")
        sections.append(("一、本週成績", lines))

        lines = []
        for t in trades:
            mark = "（估）" if t.get("est") or t.get("sell_est") else ""
            lines.append(f"{day_label(t['date'])} 買 {t['code']} {t['name']} {t['shares']} 股 @ {t['price']:,.2f} → "
                         f"{mmdd(t['sell_date'])} 賣 @ {t['sell_price']:,.2f}（抱 {t.get('held', 1)} 天）："
                         f"{t['pnl']:+,.0f} 元（{t['pnl_pct'] * 100:+.2f}%）{mark}")
            lines.append("　為什麼買：" + "、".join(t.get("reasons") or []))
            if t.get("why_text"):
                lines.append("　為什麼賣：" + t["why_text"])
        if st["pos"]:
            p = st["pos"]
            lines.append(f"還在手上：{p['code']} {p['name']} {p['shares']} 股 @ {p['price']:,.2f}"
                         f"（{day_label(p['date'])} 買，已經抱 {p.get('held', 0)} 天）")
            lines.append("　之後怎麼賣：" + plan_text(act["key"], p["date"]))
        sections.append(("二、每一筆交易", lines or ["這週沒有賣出的交易"]))

        lines, rest_good, rest_bad = [], 0, 0
        for d, r in rests:
            fav = r.get("fav")
            if not fav:
                why = {"nodata": "證交所資料還在下載", "money": "錢不夠買候選的 1 股", "noquote": "候選都沒有報價"}
                lines.append(f"{day_label(d)}：{why.get(r.get('why'), '沒有候選')}，休息")
                continue
            h = int(r.get("h", 1))
            line = (f"{day_label(d)}：最看好 {fav['code']} {fav['name']}（預估{horizon_text(h)} {fav['pred'] * 100:+.2f}%，"
                    f"成本約 {(r.get('cost') or 0) * 100:.2f}%）")
            rr = self.realized(d, fav["code"], fav["price"], h)
            if rr is not None:
                b = plan_buy(r["cash"], fav["price"], cfg)
                if b["shares"]:
                    s = sell_result(b["shares"], fav["price"] * (1 + rr), cfg)
                    net = s["net"] - b["amount"] - b["fee"]
                    line += f" → {'隔天' if h == 1 else f'抱 {h} 天'} {rr * 100:+.2f}%，如果買了{'會賺' if net > 0 else '會賠'}約 {abs(net):,.0f} 元"
                    rest_good += net <= 0
                    rest_bad += net > 0
            else:
                line += " → 結果之後才知道"
            lines.append(line)
        sections.append(("三、休息的日子", lines or ["這週沒有休息的日子"]))

        lines, ranks = [], []
        for d, r in decs:
            cands = r.get("cands") or []
            if len(cands) < 2 or not r.get("fav"):
                continue
            h = int(r.get("h", 1))
            real = [(self.realized(d, c, p, h), c) for c, p, _ in cands]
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
            line = (f"{day_label(d)}：{len(real)} 支候選裡{'隔天' if h == 1 else f'抱 {h} 天'}最會漲的是 "
                    f"{best_c} {mk.name(best_c)}（{best_r * 100:+.2f}%）")
            if rank and fr is not None:
                line += f"；寵物{who}的 {fav['code']} {fav['name']} 排第 {rank} 名（{fr * 100:+.2f}%）"
            lines.append(line)
        sections.append(("四、後見之明", lines or ["之後的價格還沒出來，下週再看"]))

        lines, ic = [], {}
        wk_smp = [s for s in (smp or {}).get(hk, []) if wdates[0] <= s[0] <= fri]
        if len(wk_smp) < 30:                                     # 抱比較久的答案還沒出來 → 看前一週
            wk_smp = [s for s in (smp or {}).get(hk, []) if s[0] < wdates[0]][-len(wdates) * 400:]
        if len(wk_smp) >= 30:
            ys = [s[2] for s in wk_smp]
            learn = [k for k in KEYS if k not in FIXED]
            for k in learn:
                xs = [s[1][k] for s in wk_smp]
                ic[k] = corr(xs, ys) if len(set(xs)) > 1 else 0.0
            good = [k for k in learn if ic[k] > 0.02]
            bad = [k for k in learn if ic[k] < -0.02]
            flat = [k for k in learn if -0.02 <= ic[k] <= 0.02]
            when = horizon_text(act["h"])
            if good:
                lines.append(f"有用（越強{when}越漲）：" + "、".join(f"{NAMES[k]}（{ic[k]:+.2f}）" for k in good))
            if bad:
                lines.append(f"反了（越強{when}越跌）：" + "、".join(f"{NAMES[k]}（{ic[k]:+.2f}）" for k in bad))
            if flat:
                lines.append("沒什麼差：" + "、".join(NAMES[k] for k in flat))
            lines.append(f"（看的是最近 {len(wk_smp)} 筆上市股票資料；括號是相關係數，越接近 ±1 越準）")
        sections.append(("五、線索檢討", lines or ["資料還不夠，下週再檢討"]))

        lines = []
        if entry:
            ww = entry["w"].get(hk) or {}
            for k in KEYS:
                o, n = ww["old"][k], ww["new"][k]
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
            lines.append(f"（每個交易日都用最近 30 個交易日的資料重新學，每種學法都學抱 1／3／5 天三組比重；上面是這週一開始用的 → "
                         f"{mmdd(entry['upto'])} 學到的（{entry['n']:,} 筆資料），現在用的學法「{MODEL[self.champ()]['name']}」、"
                         f"現在的策略用的「{horizon_text(act['h'])}」）")
        sections.append(("六、這週比重的變化", lines or ["資料還不夠，先用研究給的起始比重"]))

        sections.append(("七、策略比較", self.strategy_lines(sev or [])))
        sections.append(("八、模型比較", self.tour_lines(mev or [])))

        tips = []
        if trades and fees + taxes + slips > max(gross, 0):
            tips.append(f"手續費、稅和零股價差一共約 {fees + taxes + slips:,.0f} 元{'，比賺的還多' if gross > 0 else ''}："
                        "每次買賣成本大約 0.7%，抱久一點、少換幾次可以把成本攤薄")
        if rest_bad:
            tips.append(f"有 {rest_bad} 天休息，其實最看好的股票扣完成本還有賺：模型會自動學，之後會更敢買")
        elif rest_good:
            tips.append(f"休息的 {rest_good} 天都躲掉了虧損，休息得對")
        if ic:
            old_w = ((entry or {}).get("w", {}).get(hk) or {}).get("old") or prior_for(act["h"])
            pos_w = [k for k in ic if old_w.get(k, 0) > 0 and ic[k] < -0.02]
            if pos_w:
                k = min(pos_w, key=lambda x: ic[x])
                tips.append(f"「{NAMES[k]}」最近不準（越強反而越跌），比重已經調低")
            k = max(ic, key=lambda x: abs(ic[x]))
            if abs(ic[k]) > 0.03:
                tips.append(f"最近最有參考價值的線索是「{NAMES[k]}」（{'越強越漲' if ic[k] > 0 else '越強越跌'}）")
        flips = [t for t in trades if t.get("flip") and t["pnl"] < 0]
        if flips:
            tips.append("買到前一天漲停爆量的股票被倒貨：之後這種股票會扣更多分")
        stops = [t for t in trades if t.get("why") == "stop"]
        if stops:
            tips.append(f"有 {len(stops)} 筆碰到停損賣掉：停損讓虧損不會變更大，但太常停損代表選股要再改進")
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
        if not trades and not buys and not holds and rests:
            tips.append("整週都在休息：預估都賺不過買賣成本")
        res = (st.get("tour") or {}).get("results") or {}
        if "prior" in res and self.champ() in res and res["prior"]["n"] >= TOUR_MIN \
                and res["prior"]["ic"] > res[self.champ()]["ic"] + 0.005:
            tips.append("最近「不學、只用研究的起始比重」反而比較準：市場可能在變，學到的東西還沒跟上（寵物會繼續比較）")
        best_ic = max((r["ic"] for r in res.values()), default=None)
        if best_ic is not None and best_ic < 0.005 and len(res) == len(MODELS):
            tips.append("最近每種學法的預測準度都接近 0：這段時間的股價很難預測，休息多一點是正常的")
        cal = ((st.get("tour") or {}).get("cal") or {}).get(hk)
        if cal and cal[0] < 0.995:
            tips.append(f"最近預估會多漲的股票沒有明顯多漲：預估自動打 {cal[0] * 10:.1f} 折、多休息，等成績變好會自己恢復")
        sections.append(("九、可以做得更好", tips[:5] or ["這週沒有特別要改的地方，繼續觀察"]))

        title = f"買房基金｜{wk_title(mon)}復盤（{mmdd(wdates[0])}～{mmdd(fri)}）"
        return {"week": week_id(mon), "title": title, "sections": sections, "created": ymd(now.date()),
                "pnl": pnl, "value": value, "strategy": act["key"]}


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
