"""
寵物買房基金・美股支線：模擬交易遊戲（計算的部分，沒有畫面，方便測試）

使用者的規定：
  - 2026-12-23：買房基金分成台股、美股兩條支線，美股的初始基金是 1,000 美元，之後不再放錢；目標 100,000 美元（跟台股一樣是 100 倍）
  - 2026-12-24：「我都是要只能買個股不能買etf之類的」→ 只能買個別公司的股票。能買的公司都寫在 us_stocks.json：
    S&P 500 裡的公司，拿掉不動產信託（REIT）和同一家公司的第二種股票；名單裡沒有的一律不能買

怎麼挑、怎麼賣（考過六十幾種寫法選出來的，又拿 7 個沒看過的市場考過；成績和限制見 docs/HOUSE_FUND_RESEARCH.md 第十四節）：
  - 每個美股交易日的美東 10:30（台灣時間夏天 22:30、冬天 23:30）看一次，要買賣就在這時候一起做完
  - 挑「過去半年（126 個交易日）漲最多」的，最多同時抱 2 支（錢平分，只買整數股）
  - 買了先抱滿 60 個交易日，之後名次掉到後面一半才賣
  - 大盤保險：S&P 500 低於最近 200 天的平均，就先不買新的（手上的照原本的賣法）；可以關掉
  - 電腦沒開 → 一樣交易：用那天美東 10:30 的真實股價補做
  - 扣真實成本：手續費（元大複委託，查到的說法不一樣，用比較貴的：0.1%＋每筆 3 美元，可以改）、賣出的規費、買賣價差、
    股息先扣 30% 稅
  - 剩不到 100 美元 → 直接開始下一輪；每週一份小報告

跟台股支線（house_fund.py）完全分開：自己的錢（美元）、自己的紀錄、自己的房子。
資料只用 Yahoo Finance（query1／query2.finance.yahoo.com），一次可以問 20 支，一天大約 30 次。
這是遊戲：不連券商、不會真的下單，也不是投資建議。
"""
import bisect
import copy
import datetime
import functools
import math
import threading
import time
from pathlib import Path

import house_fund
from house_fund import TW_TZ, _read_json, _write_json, mmdd, now_tw, stage_of, to_date, week_id, week_monday, ymd

LIST_PATH = Path(__file__).resolve().with_name("us_stocks.json")
HOSTS = ("query1.finance.yahoo.com", "query2.finance.yahoo.com")
CLOSE_URL = "https://{host}/v8/finance/spark?symbols={codes}&range={span}&interval=1d"               # 每天的收盤價，一次 20 支
NOW_URL = "https://{host}/v7/finance/spark?symbols={codes}&range=1d&interval=5m"                    # 現在的價格，一次 20 支
HOUR_URL = "https://{host}/v8/finance/chart/{code}?range={span}&interval=60m"                       # 每小時一根（9:30、10:30…）：補做的時候看美東 10:30 的價格
DAILY_URL = "https://{host}/v8/finance/chart/{code}?range={span}&interval=1d&events=div%2Csplits"   # 一支股票的開高低收、配息、分割（手上的才問）
HTTP = house_fund.http_json                 # 測試時換成假的，不會真的連線
SLEEP = time.sleep
GAP_SEC = 0.6                               # 連續查好幾次的時候，每次間隔幾秒
MANY = 20                                   # Yahoo 一次最多問 20 支

START_CASH = 1000                           # 美元
GOAL = 100000
BROKE_BELOW = 100
INDEX = "^GSPC"                             # 大盤保險看的 S&P 500 指數（只看，不能買）
SLOTS = 2                                   # 最多同時抱幾支
LOOK = 126                                  # 看過去幾個交易日的漲幅（大約半年）
MIN_HOLD = 60                               # 先抱滿幾個交易日
KEEP = 0.5                                  # 之後名次掉出前面幾成才賣
NEED = 253                                  # 上市滿一年的才挑
GUARD_AVG = 200                             # 大盤保險：跟最近幾天的平均比
MIN_PRICE = 5                               # 不到 5 美元的不碰
MIN_PART = 0.15                             # 手上已經有一支、剩的錢不到 15%：先不買第二支
DEFAULT_CFG = {"slots": SLOTS, "guard": True, "fee_pct": 0.001, "fee_usd": 3.0}
SLIP = 0.0005                               # 買賣價差：買貴 0.05%、賣便宜 0.05%
SEC_RATE, TAF_RATE = 0.0000206, 0.000195    # 賣出時美國收的規費：證管會照金額、FINRA 照股數
DIV_TAX = 0.30                              # 台灣人領美股股息先扣 30% 稅
KEEP_DAYS = 320                             # 電腦裡留幾天的收盤價
ENOUGH = 100                                # 至少要有幾支排得出名次，才算資料到齊
THIN = 30                                   # 存檔裡不到幾天的股價（新加進名單、上次漏抓）→ 整段重抓

TRADE_AT = 10 * 60 + 30                     # 美東時間（分鐘）
CLOSE_LEFT = 5                              # 離收盤不到 5 分鐘：不搶，收盤以後用 10:30 的價格補做
SETTLE = 15                                 # 收盤後 15 分鐘，當天的收盤價才算數
RETRY_MIN = (2, 3, 5, 10, 20, 30, 60, 120, 240)      # 連不到、Yahoo 還沒有資料：幾分鐘後再試，越來越久
JUMP = 0.15                                 # 跟昨天收盤差超過 15%：先看看是不是分割，候選的就跳過不買
GONE_DAYS = 10                              # 手上的股票連續 10 個交易日沒有股價（被買走、下市）→ 用最後的價格結算
KEEP_HIST, KEEP_TRADES, KEEP_REPORTS = 1500, 400, 30
WEEKDAY = "一二三四五六日"

# 用 S&P 500 當時的成分股、照這個遊戲的規則模擬（算法和限制見 docs/HOUSE_FUND_RESEARCH.md 第十四節）
EVIDENCE = {
    "first": 2001, "last": 2026, "me": {"month": 0.0182, "five": 2.51, "lose": 0.09, "dd": 0.67},       # 隨機少四分之一公司的 24 份名單平均，比較不會剛好碰到飆股
    "rnd": {"month": 0.0063, "five": 1.46, "lose": 0.20, "dd": 0.47}, "idx": {"month": 0.0071, "five": 1.75, "lose": 0.07, "dd": 0.55},
    "off": {"month": 0.0128, "lose": 0.25},            # 沒有大盤保險
    "world": {"me": 0.0115, "rnd": 0.0069, "n": 7, "win": 5},      # 上線以後拿 7 個沒看過的市場（日本、英國、歐洲大陸、加拿大、澳洲、印度、香港）再考一次
    "honest": 0.010, "years": 38,                      # honest = 美國隨便挑的成績＋在沒看過的市場多賺的（越近的年份越少，取保守一點）；years = 照它存到 10 萬要幾年
}


# ---------------- 可以買的公司 ----------------
@functools.lru_cache(maxsize=1)
def stock_list():
    """us_stocks.json → {代號: (名字, 做什麼的)}；找不到檔案就是空的（什麼都不買）"""
    d = _read_json(LIST_PATH)
    rows = d.get("stocks") if isinstance(d, dict) else None
    return {x[0]: (x[1], x[2]) for x in rows or [] if isinstance(x, list) and len(x) == 3}


def name_of(code):
    return stock_list().get(code, (code, ""))[0]


def yahoo(code):
    """波克夏在 Yahoo 寫成 BRK-B，我們寫 BRK.B"""
    return code.replace(".", "-").replace("^", "%5E")


def ours(symbol):
    return symbol.replace("-", ".")


# ---------------- 美東時間、美股的交易日 ----------------
@functools.lru_cache(maxsize=None)
def nth_weekday(y, m, wd, n):
    """那個月的第 n 個星期幾（wd：0 = 星期一）；n = -1 → 最後一個"""
    if n < 0:
        d = datetime.date(y + m // 12, m % 12 + 1, 1) - datetime.timedelta(days=1)
        return d - datetime.timedelta(days=(d.weekday() - wd) % 7)
    d = datetime.date(y, m, 1)
    return d + datetime.timedelta(days=(wd - d.weekday()) % 7 + 7 * (n - 1))


def et_time(t):
    """台灣時間（有時區的時間）或 Unix 秒數 → 美東時間（沒有時區）。夏令時間：3 月第 2 個～11 月第 1 個星期日的凌晨 2 點"""
    u = datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=t) if isinstance(t, (int, float)) \
        else t.astimezone(datetime.timezone.utc).replace(tzinfo=None)
    a = datetime.datetime.combine(nth_weekday(u.year, 3, 6, 2), datetime.time(7))
    b = datetime.datetime.combine(nth_weekday(u.year, 11, 6, 1), datetime.time(6))
    return u - datetime.timedelta(hours=4 if a <= u < b else 5)


def tw_time(D, mins=TRADE_AT):
    """美國日期 D 的美東幾點幾分 → 台灣時間"""
    d = to_date(D)
    summer = nth_weekday(d.year, 3, 6, 2) <= d < nth_weekday(d.year, 11, 6, 1)
    return datetime.datetime.combine(d, datetime.time(), TW_TZ) + datetime.timedelta(minutes=mins + (12 if summer else 13) * 60)


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    x = h + k - 7 * m + 114
    return datetime.date(y, x // 31, x % 31 + 1)


@functools.lru_cache(maxsize=None)
def holidays(y):
    """紐約證交所固定的休市日。臨時休市（例如國喪）不在這裡：Yahoo 沒有那天的股價，會自動跳過"""
    day = datetime.timedelta(days=1)

    def shift(d):                                            # 遇到星期六提前到星期五、星期日延到星期一
        return d - day if d.weekday() == 5 else d + day if d.weekday() == 6 else d
    out = {nth_weekday(y, 1, 0, 3), nth_weekday(y, 2, 0, 3), easter(y) - 2 * day, nth_weekday(y, 5, 0, -1), shift(datetime.date(y, 7, 4)),
           nth_weekday(y, 9, 0, 1), nth_weekday(y, 11, 3, 4), shift(datetime.date(y, 12, 25))}
    if y >= 2022:                                            # 六月節 2022 年才開始休市
        out.add(shift(datetime.date(y, 6, 19)))
    if datetime.date(y, 1, 1).weekday() != 5:                # 元旦是星期六：不補休
        out.add(shift(datetime.date(y, 1, 1)))
    return frozenset(ymd(d) for d in out)


def is_open(D):
    return to_date(D).weekday() < 5 and D not in holidays(int(D[:4]))


def close_at(D):
    """那天美東幾點收盤（分鐘）：感恩節隔天、平安夜、國慶日前一天只開到下午 1 點"""
    d = to_date(D)
    half = d == nth_weekday(d.year, 11, 3, 4) + datetime.timedelta(days=1) \
        or (d.month, d.day) in ((12, 24), (7, 3)) and d.weekday() < 4
    return 13 * 60 if half else 16 * 60


def step_day(D, n):
    """往後（n = 1）或往前（n = -1）一個交易日"""
    d = to_date(D)
    while True:
        d += datetime.timedelta(days=n)
        if is_open(ymd(d)):
            return ymd(d)


def last_done(now):
    """已經收盤、收盤價也該出來了的最新一個交易日"""
    et = et_time(now)
    D = ymd(et.date())
    return D if is_open(D) and et.hour * 60 + et.minute >= close_at(D) + SETTLE else step_day(D, -1)


def next_look(D, now=None):
    """D 之後下一次看是什麼時候（台灣時間）"""
    X = step_day(D, 1)
    while now is not None and tw_time(X, close_at(X)) <= now:
        X = step_day(X, 1)
    return tw_time(X)


def when_text(t):
    """台灣時間 → 「12/24（四）23:30」"""
    return f"{t.month}/{t.day}（{WEEKDAY[t.weekday()]}）{t:%H:%M}"


# ---------------- 讀 Yahoo 的資料 ----------------
def _result(js):
    res = ((js or {}).get("chart") or {}).get("result") or []
    return res[0] if res and isinstance(res[0], dict) else {}


@functools.lru_cache(maxsize=4096)
def us_day(t):
    """Unix 秒數 → 美國日期（好幾百支股票的時間都一樣，記起來比較快）"""
    return ymd(et_time(t).date())


def parse_closes(js, now):
    """好幾支每天的收盤價 → {代號: {日期: 收盤}}（價格已經換算過分割；還沒收盤的那一天不算）"""
    out, upto = {}, last_done(now)
    for sym, r in (js or {}).items():
        if isinstance(r, dict):
            pairs = ((us_day(t), c) for t, c in zip(r.get("timestamp") or [], r.get("close") or []))
            out[ours(sym)] = {D: round(float(c), 4) for D, c in pairs if c and D <= upto}
    return out


def parse_now(js):
    """現在的價格 → {代號: {"price", "prev" 前一天收盤, "date" 美國日期, "mins" 美東幾分, "at" 台灣時間}}"""
    out = {}
    for r in ((js or {}).get("spark") or {}).get("result") or []:
        m = ((r.get("response") or [{}])[0] or {}).get("meta") or {}
        if not m.get("regularMarketPrice") or not m.get("regularMarketTime"):
            continue
        et = et_time(m["regularMarketTime"])
        tw = datetime.datetime.fromtimestamp(m["regularMarketTime"], TW_TZ)
        out[ours(r.get("symbol") or m.get("symbol") or "")] = {
            "price": float(m["regularMarketPrice"]), "prev": m.get("previousClose") or m.get("chartPreviousClose"),
            "date": ymd(et.date()), "mins": et.hour * 60 + et.minute, "at": tw.strftime("%Y%m%d %H:%M")}
    return out


def parse_hours(js):
    """每小時一根 → {日期: 美東 10:30 的價格}（10:30 那一根的開盤價）"""
    r, out = _result(js), {}
    q = ((r.get("indicators") or {}).get("quote") or [{}])[0].get("open") or []
    for t, x in zip(r.get("timestamp") or [], q):
        et = et_time(t)
        if x and (et.hour, et.minute) == (10, 30):
            out[ymd(et.date())] = float(x)
    return out


def parse_daily(js):
    """一支股票 → {"bar": {日期: [開, 高, 低, 收]}, "div": {日期: 每股配息}, "split": {日期: 1 股變幾股}}"""
    r = _result(js)
    q = ((r.get("indicators") or {}).get("quote") or [{}])[0]
    out = {"bar": {}, "div": {}, "split": {}}
    for i, t in enumerate(r.get("timestamp") or []):
        row = [(q.get(k) or [None] * (i + 1))[i] for k in ("open", "high", "low", "close")]
        if row[3]:
            out["bar"][us_day(t)] = [float(x or row[3]) for x in row]
    ev = r.get("events") or {}
    for e in (ev.get("dividends") or {}).values():
        if e.get("amount"):
            out["div"][us_day(e["date"])] = float(e["amount"])
    for e in (ev.get("splits") or {}).values():
        if e.get("numerator") and e.get("denominator"):
            out["split"][us_day(e["date"])] = float(e["numerator"]) / float(e["denominator"])
    return out


# ---------------- 成本 ----------------
def fee(amount, cfg):
    return round(amount * cfg["fee_pct"] + cfg["fee_usd"], 2)


def plan_buy(cash, price, cfg):
    """這些錢買得起幾股（整數股）；1 股都買不起回傳 None"""
    px = price * (1 + SLIP)
    n = math.floor((cash - cfg["fee_usd"]) / (px * (1 + cfg["fee_pct"])))
    while n > 0 and round(n * px, 2) + fee(n * px, cfg) > cash + 1e-9:
        n -= 1
    if n < 1:
        return None
    amount = round(n * px, 2)
    f = fee(amount, cfg)
    return {"shares": n, "px": px, "amount": amount, "fee": f, "cost": round(amount + f, 2)}


def sell_result(shares, price, cfg):
    """賣掉拿回多少：扣價差、手續費、美國的規費"""
    px = price * (1 - SLIP)
    amount = round(shares * px, 2)
    f, tax = fee(amount, cfg), max(0.01, round(amount * SEC_RATE + shares * TAF_RATE, 2))
    return {"px": px, "amount": amount, "fee": f, "tax": tax, "net": round(amount - f - tax, 2)}


def usd(v, sign=False, cents=True):
    """US$1,003.25；sign = 一定寫正負號（四捨五入以後是 0 就不寫）"""
    v = round(v, 2 if cents else 0)
    text = f"US${abs(v):,.2f}" if cents else f"US${abs(v):,.0f}"
    return ("+" if v > 0 else "") * bool(sign) + ("-" if v < 0 else "") + text


# ---------------- 白話 ----------------
def guard_text(g, short=False):
    """大盤保險現在看到什麼"""
    if not g:
        return "還不知道 S&P 500 的平均"
    gap = g["close"] / g["avg"] - 1
    return ("S&P 500 " if short else f"S&P 500 {mmdd(g['date'])} 收 {g['close']:,.0f}，") + f"比最近 {GUARD_AVG} 天的平均{'低' if g['below'] else '高'} {abs(gap) * 100:.1f}%"


def rank_text(rank, n):
    return f"第 {rank} 名（共 {n} 家）" if rank else "已經不在名單裡"


def why_lines(x):
    """為什麼挑它（x = 買的時候記下來的那幾個數字）"""
    out = [f"過去半年漲 {x['half'] * 100:.0f}%，在 {x['n']} 家大公司裡排第 {x['rank']}"]
    part = [f"{n}{'漲' if x[k] >= 0 else '跌'} {abs(x[k]) * 100:.0f}%" for k, n in (("m1", "最近一個月"), ("m3", "最近三個月")) if x.get(k) is not None]
    if part:
        out.append("、".join(part))
    if x.get("off") is not None:
        out.append("正在一年來的最高點" if x["off"] < 0.005 else f"離一年來的最高點還差 {x['off'] * 100:.0f}%")
    return out


def sold_text(why, rank, n):
    if why == "gone":
        return f"已經 {GONE_DAYS} 個交易日沒有股價（可能被買走或下市），用最後的價格結算"
    if why == "broke":
        return f"基金剩不到 {BROKE_BELOW} 美元，這一輪結束，全部賣掉"
    return f"抱滿 {MIN_HOLD} 個交易日以後，" + (f"過去半年的漲幅掉到{rank_text(rank, n)}，在後面一半" if rank else f"不能再排名了（離開名單，或股價不到 {MIN_PRICE} 美元）")


# ---------------- 存檔 ----------------
def new_state(now):
    """從下一個還沒開始看的交易日開始（今天美東 10:30 以前更新的話，今天就會看）"""
    et = et_time(now)
    D = ymd(et.date())
    late = is_open(D) and et.hour * 60 + et.minute >= close_at(D) - CLOSE_LEFT      # 今天已經來不及了
    last = D if late else step_day(D, -1)
    start = step_day(last, 1)
    return {"v": 2, "round": 1, "cash": float(START_CASH), "lots": [], "trades": [], "paid": [], "no": 0, "created": ymd(now.date()),
            "start": start, "last_day": last, "stage": 0, "best_stage": 0, "peak": float(START_CASH), "goal_done": "",
            "rounds": [{"round": 1, "start": start, "end": ""}], "value_hist": [], "last_trade": None, "reports": {}, "blocked": False}


def blank_view(now=None):
    return dict(new_state(now or now_tw()), _line="us")


def bag(st):
    return list((st or {}).get("lots") or [])


def last_known(a, k, back=6):
    """第 k 天的收盤價；那天空著就往前找幾天"""
    return next((a[i] for i in range(k, max(k - back, -1), -1) if a[i]), None) if k >= 0 else None


class UsFund:
    """美股支線的大腦。run() 在背景執行緒做事（連網、交易、寫報告），回傳要顯示的事件"""

    def __init__(self, folder, cfg=None):
        self.dir = Path(folder)
        self.cfg_func = cfg or (lambda: dict(DEFAULT_CFG))
        self.lock = threading.RLock()
        self.why = "new"                                     # 為什麼從頭開始：new 第一次玩、stocks 從 v1.45.0 的 ETF 版換過來、broken 存檔壞掉
        st = _read_json(self.dir / "state.json")
        self.state = st if isinstance(st, dict) and st.get("v") == 2 else None
        if isinstance(st, dict) and st.get("v") == 1:        # v1.45.0 買的是 ETF：使用者說只能買個股 → 舊的收起來，從 1,000 美元重新開始
            self.archive("etf", st)
            self.why = "stocks"
        mk = _read_json(self.dir / "market.json")
        good = isinstance(mk, dict) and mk.get("v") == 2 and all(isinstance(mk.get(k), t) for k, t in (("days", list), ("px", dict), ("ev", dict), ("tries", dict)))
        self.mk = mk if good else {"v": 2, "days": [], "px": {}, "ev": {}, "tries": {}, "upto": ""}      # 壞掉的話重抓就好
        self.mk_dirty = False
        self.hours, self.bars = {}, {}                       # 這一次 run 裡問過的，不用再問一次
        self.quote, self.cuts = {}, {}                       # 最新問到的價格（只放在記憶體，資產總覽用）；(代號, 哪一天) → (分割比例, 什麼時候問的)
        self.view = None
        try:
            self.refresh_view()
        except Exception as err:                             # 存檔看不懂：收到 archive/ 重新開始，不能讓寵物打不開
            print("[美股支線] 存檔壞掉了，收起來重新開始：", type(err).__name__, err)
            self.archive("broken")
            self.state, self.view, self.why = None, None, "broken"

    def cfg(self):
        c = dict(DEFAULT_CFG)
        c.update({k: v for k, v in (self.cfg_func() or {}).items() if v is not None})
        c["slots"] = c["slots"] if c["slots"] in (1, 2, 3) else SLOTS
        return c

    def archive(self, tag, st=None):
        """存檔複製一份到 archive/（不會刪掉）"""
        try:
            _write_json(self.dir / "archive" / f"state-{tag}.json", st or self.state)
        except OSError as err:
            print("[美股支線] 封存舊存檔失敗：", err)

    def save(self):
        if self.state is not None:
            _write_json(self.dir / "state.json", self.state)
        if self.mk_dirty:
            _write_json(self.dir / "market.json", self.mk, compact=True)
            self.mk_dirty = False
        self.refresh_view()

    def refresh_view(self):
        v = dict(copy.deepcopy(self.state), _line="us") if self.state else None
        if v:
            v["_total"] = self.overview(v)["total"]          # 手機通知用的總資產
            v["_blocked"] = bool(self.blocked())
        self.view = v

    def restart(self, now=None):
        """歸零重新開始（舊的紀錄搬到 archive/，不會刪掉）。背景正在做事時回傳 False"""
        now = now or now_tw()
        if not self.lock.acquire(blocking=False):
            return False
        try:
            if self.state:
                self.archive(f"{now:%Y%m%d-%H%M%S}")
            self.state = new_state(now)
            self.save()
            return True
        finally:
            self.lock.release()

    # ---------- 要不要做事 ----------
    def can_try(self, key, now):
        n, t = self.mk["tries"].get(key) or (0, 0)
        return not n or not 0 <= now.timestamp() - t < RETRY_MIN[min(n, len(RETRY_MIN)) - 1] * 60

    def note_try(self, key, now):
        self.mk["tries"][key] = [(self.mk["tries"].get(key) or [0])[0] + 1, now.timestamp()]
        self.mk_dirty = True

    def went_ok(self, key):
        if self.mk["tries"].pop(key, None):
            self.mk_dirty = True

    def fresh(self, now):
        """最新一個收盤的日子，全部股票的收盤價抓過了沒"""
        return (self.mk.get("upto") or "") >= last_done(now)

    def todo(self, now):
        """還沒做的交易日裡最早的一天，現在能不能做 → (日期, "past" 補做／"live" 用現在的價格)；沒有就是 (None, "")"""
        D, et = step_day(self.state["last_day"], 1), et_time(now)
        today, mins = ymd(et.date()), et.hour * 60 + et.minute
        if D < today or D == today and mins >= close_at(D) + SETTLE:
            return D, "past"
        if D == today and TRADE_AT <= mins < close_at(D) - CLOSE_LEFT:
            return D, "live"
        return None, ""

    def due(self, now=None):
        now = now or now_tw()
        if not stock_list():                                 # 名單檔不見了：什麼都不做，等更新補回來
            return False
        if self.state is None or (not self.fresh(now) and self.can_try("daily", now)):
            return True
        D, how = self.todo(now)
        if how == "past":
            return D <= (self.mk.get("upto") or "") and self.can_try("past", now)
        return how == "live" and self.can_try("live", now) and len(self.mk["days"]) >= NEED or bool(self.pending_weeks(now))

    def run(self, now=None):
        now = now or now_tw()
        with self.lock:
            ev, self.hours, self.bars = [], {}, {}
            if self.state is None:
                self.state = new_state(now)
                ev.append({"type": "open", "first": self.state["start"], "why": self.why})
            self.update(now)
            ev += self.advance(now)
            ev += self.weekly(now)
            self.save()
            return ev

    def next_time(self, now=None):
        """下一次看是什麼時候（台灣時間）"""
        now = now or now_tw()
        return next_look(self.state["last_day"] if self.state else new_state(now)["last_day"], now)

    # ---------- 連 Yahoo ----------
    def ask(self, url, **kw):
        """query1 連不到就換 query2；都不行就丟出最後一個錯誤"""
        for i, host in enumerate(HOSTS):
            try:
                return HTTP(url.format(host=host, **kw))
            except Exception:
                if i == len(HOSTS) - 1:
                    raise

    def ask_many(self, url, codes, parse, **kw):
        """好幾百支分成一次 20 支問，中間休息一下"""
        out = {}
        for i in range(0, len(codes), MANY):
            if i:
                SLEEP(GAP_SEC)
            try:
                out.update(parse(self.ask(url, codes=",".join(yahoo(c) for c in codes[i:i + MANY]), **kw)))
            except Exception as err:
                if getattr(err, "code", 0) != 404:           # 404 = 這一批全部都下市了，Yahoo 沒有資料（不是斷線）
                    raise
        return out

    def update(self, now):
        """每天收盤以後抓一次全部股票的收盤價：平常只抓最近 5 天，第一次、或電腦關很久就抓兩年"""
        if self.fresh(now) or not self.can_try("daily", now):
            return
        E, mk, held, redo = last_done(now), self.mk, {x["code"] for x in self.state["lots"]}, []
        codes, closes = [INDEX] + sorted(set(stock_list()) | held), lambda js: parse_closes(js, now)
        near = bool(mk.get("upto")) and (to_date(E) - to_date(mk["upto"])).days <= 4       # 只差幾天：抓 5 天就接得起來，還有重疊的日子可以核對
        try:
            idx = self.ask_many(NOW_URL, [INDEX], parse_now).get(INDEX) or {}
            if (idx.get("date") or "") < E:                  # 指數那天沒有開盤（臨時休市）、或還沒更新：先不用問全部的股票
                self.note_try("daily", now)
                return
            SLEEP(GAP_SEC)
            got = self.ask_many(CLOSE_URL, codes, closes, span="5d" if near else "2y")
            if near:                                         # 跟存的對一下：分割以後，Yahoo 會把以前的價格全部換算 → 那幾支整個重抓；新加進名單的也是
                old = {D: i for i, D in enumerate(mk["days"])}
                for c in codes:
                    a, b = mk["px"].get(c) or [], got.get(c) or {}
                    if b and (len(a) - a.count(None) < THIN or any(D in old and a[old[D]] and abs(v / a[old[D]] - 1) > 0.02 for D, v in b.items())):
                        redo.append(c)
                if redo:
                    SLEEP(GAP_SEC)
                    got.update(self.ask_many(CLOSE_URL, redo, closes, span="2y"))
            miss = sum(E in x for x in got.values()) < len(got) / 2
            shut = miss and idx["date"] > E and not self.traded(E)    # 後面的日子都有了、就是沒有那一天 = 臨時休市（例如國喪）
            if miss and not shut:                            # 有開盤，只是 Yahoo 最新一天先空著：用報價補上
                SLEEP(GAP_SEC)
                for c, x in self.ask_many(NOW_URL, codes, parse_now).items():
                    v = x["price"] if x["date"] == E else x["prev"] if x["date"] > E and step_day(x["date"], -1) == E else None
                    if v and c in got:
                        got[c].setdefault(E, round(float(v), 4))
            ev = self.events(now, set(redo) & held if near else held)
        except Exception as err:
            print("[美股支線] 每日收盤價讀取失敗：", err)
            self.note_try("daily", now)
            return
        self.merge(got, redo, ev)
        if shut or sum(E in x for x in got.values()) >= len(got) / 2:
            self.mk["upto"] = E
            self.went_ok("daily")
        else:                                                # 大部分還是沒有最新那一天：等一下再抓
            self.note_try("daily", now)
        self.mk_dirty = True

    def traded(self, D):
        """D 那天美股有沒有開盤：指數的每日圖裡有沒有那一天（收盤價還空著也算有）"""
        r = _result(self.ask(DAILY_URL, code=yahoo(INDEX), span="5d"))
        return D in {us_day(t) for t in r.get("timestamp") or []}

    def merge(self, got, redo, ev):
        """{代號: {日期: 收盤}} 併進存檔：每一支都對齊同一排日期（redo = 整段重抓的，舊的不要）；手上的股票照分割換算股數"""
        mk = self.mk
        days = sorted(set(mk["days"]).union(*(x for x in got.values())))[-KEEP_DAYS:]
        old, new, px = {D: i for i, D in enumerate(mk["days"])}, {D: i for i, D in enumerate(days)}, {}
        was = [old.get(D, -1) for D in days]                 # 每一天在舊的日期表裡是第幾個
        for c in {INDEX, *stock_list(), *(x["code"] for x in self.state["lots"])}:
            a = None if c in redo else mk["px"].get(c)
            px[c] = [a[i] if i >= 0 else None for i in was] if a else [None] * len(days)
            for D, v in (got.get(c) or {}).items():
                if D in new:
                    px[c][new[D]] = v
        self.mk = dict(mk, days=days, px=px, ev=ev)
        self.mk_dirty = True
        self.rebase()

    def events(self, now, must):
        """手上的（和剛賣掉的）股票：配息、分割。must = 以前的價格剛被換算過的，一定要問到分割比例，不然股數會對不上（問不到就丟出錯誤，等一下整個重來）"""
        codes = {x["code"] for x in self.state["lots"]} | {t["code"] for t in self.state["trades"][-4:]
                                                            if (et_time(now).date() - to_date(t["sell_date"])).days <= 10}
        ev = {c: x for c, x in self.mk["ev"].items() if c in codes}
        for c in sorted(codes):
            try:
                d = self.daily(c, "1y")
                ev[c] = {"div": d["div"], "split": d["split"]}
            except Exception as err:
                if c in must and getattr(err, "code", 0) != 404:      # 404 = 已經下市，Yahoo 沒有這支了
                    raise
                print("[美股支線] 配息和分割讀取失敗：", err)
        return ev

    def daily(self, code, span):
        if code not in self.bars:
            self.bars[code] = parse_daily(self.ask(DAILY_URL, code=yahoo(code), span=span))
        return self.bars[code]

    def rebase(self):
        """分割以後，Yahoo 會把以前的價格全部換成新的算法：手上的股數和買進價也要跟著換"""
        for x in self.state["lots"]:
            for D, k in sorted((self.mk["ev"].get(x["code"]) or {}).get("split", {}).items()):
                if D > x["date"] and D not in x["splits"]:
                    x["shares"] = round(x["shares"] * k, 4)
                    for q in ("price", "px", "last"):
                        x[q] = x[q] / k
                    x["splits"].append(D)

    def past_price(self, code, D, now):
        """以前某一天美東 10:30 的價格：每小時的資料（Yahoo 留兩年）；沒有的話用開盤價和當天均價估算；再沒有就用收盤價"""
        days = (et_time(now).date() - to_date(D)).days
        span = next((s for n, s in ((4, "5d"), (27, "1mo"), (85, "3mo"), (360, "1y")) if days <= n), "2y")
        if code not in self.hours:
            try:
                self.hours[code] = parse_hours(self.ask(HOUR_URL, code=yahoo(code), span=span))
            except Exception as err:
                print("[美股支線] 以前的股價讀取失敗：", err)
                self.hours[code] = {}
        if self.hours[code].get(D):
            return self.hours[code][D]
        try:
            b = self.daily(code, "1y")["bar"].get(D)
        except Exception as err:
            print("[美股支線] 以前的股價讀取失敗：", err)
            b = None
        return (b[0] + (b[1] + b[2] + b[3]) / 3) / 2 if b else self.close(code, D)

    # ---------- 排名、大盤保險 ----------
    def close(self, code, D):
        mk = self.mk                                         # 背景更新是整個換新的：先拿好同一份，畫面同時在看也不會對錯天
        a, i = mk["px"].get(code), bisect.bisect_left(mk["days"], D)
        return a[i] if a and i < len(a) and mk["days"][i] == D else None

    def before(self, D=None, mk=None):
        """D 那天早上看得到的最後一天，在日期表裡是第幾個；D = None → 最新"""
        days = (mk or self.mk)["days"]
        return (bisect.bisect_left(days, D) if D else len(days)) - 1

    def ranking(self, D=None):
        """D 那天早上的排名（只用前一天以前的收盤價）→ [(過去半年漲幅, 代號, 最新收盤)]，漲最多的在前面。只排名單裡的公司"""
        mk = self.mk
        k, px, out = self.before(D, mk), mk["px"], []
        if k < NEED - 1:
            return out
        for c in stock_list():
            a = px.get(c)
            if not a:
                continue
            new, old = last_known(a, k), last_known(a, k - LOOK)
            if new and old and new >= MIN_PRICE and any(a[:k - NEED + 2]):
                out.append((new / old - 1, c, new))
        return sorted(out, key=lambda x: (-x[0], x[1]))

    def facts(self, code, R, D=None):
        """選股卡、排名表要寫的數字"""
        a, k = self.mk["px"][code], self.before(D)
        i = next(j for j, x in enumerate(R) if x[1] == code)
        new, top = R[i][2], max(v for v in a[max(k - 251, 0):k + 1] if v)
        chg = lambda n: (new / last_known(a, k - n) - 1) if last_known(a, k - n) else None
        return {"rank": i + 1, "n": len(R), "half": R[i][0], "m1": chg(21), "m3": chg(63), "off": 1 - new / top}

    def guard(self, D=None):
        """大盤保險：D 那天早上知道的 S&P 500 跟最近 200 天平均比 → {"date", "close", "avg", "below"}；資料不夠 = {}"""
        mk = self.mk
        k, a = self.before(D, mk), mk["px"].get(INDEX) or []
        c = [(v, i) for i, v in enumerate(a[:k + 1]) if v][-GUARD_AVG:]
        if len(c) < GUARD_AVG:
            return {}
        avg = sum(v for v, _ in c) / GUARD_AVG
        return {"date": mk["days"][c[-1][1]], "close": c[-1][0], "avg": round(avg, 2), "below": c[-1][0] < avg}

    def blocked(self, D=None):
        """大盤保險現在擋著嗎 → 看到什麼（沒擋 = 空的）"""
        g = self.guard(D) if self.cfg()["guard"] else {}
        return g if g.get("below") else {}

    # ---------- 交易 ----------
    def advance(self, now):
        """一天一天往前做；電腦沒開的日子用那天美東 10:30 的價格補做，今天的用現在的價格"""
        st, ev = self.state, []
        while stock_list():
            D, how = self.todo(now)
            if not how or not self.can_try(how, now):
                return ev
            if how == "past" and D > (self.mk.get("upto") or ""):
                return ev
            if how == "past" and (D not in self.mk["days"] or self.before(D) < NEED - 1):      # 那天沒有開盤（臨時休市），或電腦關了好幾個月、太久以前的排不出名次：跳過
                if D in self.mk["days"] or D < self.mk["days"][0]:
                    for x in st["lots"]:                     # 太久以前的也算抱了一天
                        x["held"] += 1
                st["last_day"] = D
                continue
            got = self.day(D, now, how == "live")
            if got is None:                                  # 連不到、今天其實沒開盤、資料還沒到齊：等一下再看
                self.note_try(how, now)
                return ev
            self.went_ok(how)
            ev += got
            st["last_day"] = D
        return ev

    def split_on(self, code, D):
        """D 那天是不是剛好分割 → 1 股變幾股（不是 = 1）。同一支 10 分鐘內不重複問"""
        k, t = self.cuts.get((code, D)) or (1, 0)
        if k == 1 and not 0 <= now_tw().timestamp() - t < 600:
            k = parse_daily(self.ask(DAILY_URL, code=yahoo(code), span="5d"))["split"].get(D, 1)
            self.cuts[code, D] = k, now_tw().timestamp()
        return k

    def quotes(self, codes, lots):
        """問現在的價格，記下來給資產總覽用 → ({代號: 報價}, 手上今天剛好分割的那幾支)。
        分割當天，報價已經是新的、存的收盤價和股數還是舊的（收盤後才一起換）：先照舊的算法寫，總資產才不會突然少一大半"""
        q, cut = self.ask_many(NOW_URL, codes, parse_now) if codes else {}, set()
        for x in lots:
            v, a = q.get(x["code"]), self.mk["px"].get(x["code"]) or []
            if v and abs(v["price"] / (last_known(a, len(a) - 1) or x["last"]) - 1) > JUMP:
                k = self.split_on(x["code"], v["date"])
                if k != 1:
                    v.update(price=v["price"] * k, prev=None)
                    cut.add(x["code"])
        self.quote.update(q)
        return q, cut

    def day(self, D, now, live):
        """做完一個交易日：該賣的賣、空位補滿、記下總資產。None = 現在還做不了"""
        st, cfg, R = self.state, self.cfg(), self.ranking(D)
        n = len(R)
        if n < ENOUGH:
            return None
        lots, pos, block, k = st["lots"], {c: i + 1 for i, (_, c, _) in enumerate(R)}, self.blocked(D), self.before(D)
        seen = lambda x, back=6: last_known(self.mk["px"].get(x["code"]) or [], k, back)
        last = lambda x: seen(x) or x["last"]
        gone = [x for x in lots if x["gone"] + 1 >= GONE_DAYS and not seen(x, GONE_DAYS)]
        out = [x for x in lots if x not in gone and x["held"] + 1 >= MIN_HOLD and seen(x) and pos.get(x["code"], n + 1) / n > KEEP]      # 沒有股價的先不賣，等它回來或結算
        empty = cfg["slots"] - len(lots) + len(out) + len(gone)
        wish, best = [], []
        if empty > 0:                                        # 先用昨天的收盤價挑出買得起的，一次問 20 支才夠
            room = (st["cash"] + sum(x["shares"] * last(x) for x in out + gone)) / empty
            best = [c for _, c, p in R if p <= room * 1.1 and c not in {x["code"] for x in lots}][:MANY - len(lots)]
            wish = [] if block else best
        if live:
            try:
                q, cut = self.quotes([x["code"] for x in lots] + wish, lots)
            except Exception as err:
                print("[美股支線] 即時股價讀取失敗：", err)
                return None
            px = {c: x["price"] for c, x in q.items() if x["date"] == D}
            if cut or not px and (lots or wish):             # 手上的今天剛好分割：收盤後股數換算好再補做；沒有今天的價格 = 今天沒開盤
                return None
            price = lambda c: px.get(c)
        else:
            price = lambda c: self.past_price(c, D, now)
        at = now.strftime("%Y%m%d %H:%M") if live else tw_time(D).strftime("%Y%m%d %H:%M")
        self.final_marks(D)
        ev, sold, bought, divs = [], [], [], self.dividends(D)
        for x in lots:
            has = (x["code"] in px) if live else self.close(x["code"], D)
            x["held"], x["gone"] = x["held"] + 1, 0 if has else x["gone"] + 1
        before = self.worth(lambda x: (px.get(x["code"]) if live else self.close(x["code"], D)) or last(x))
        for x in gone + out:
            p = x["last"] if x in gone else price(x["code"])
            if p:                                            # 剛好暫停交易、沒有價格：明天再賣
                sold.append(self.sell(x, p, D, at, live, "gone" if x in gone else "rank", pos.get(x["code"], 0), n))
        while wish and len(lots) < cfg["slots"] and (not lots or st["cash"] >= MIN_PART * (st["cash"] + sum(x["cost"] for x in lots))):
            x = self.buy_next(wish, price, D, at, live, R)
            if not x:
                break
            bought.append(x)
        for x in lots:
            x["last"] = (px.get(x["code"]) if live else self.close(x["code"], D)) or x["last"]
        after = self.worth(lambda x: x["last"])
        if divs:
            st["paid"] = (st["paid"] + divs)[-200:]
            ev.append({"type": "dividend", "list": divs, "net": sum(x["net"] for x in divs), "live": live, "date": D, "at": at})
        if sold or bought:
            e = {"type": "trade", "live": live, "date": D, "at": at, "sold": copy.deepcopy(sold), "bought": copy.deepcopy(bought), "before": before, "after": after,
                 "cash": st["cash"], "own": len(lots), "guard": block or None}
            st["last_trade"] = e
            ev.append(e)
        if block and len(lots) < cfg["slots"] and not st["blocked"]:      # 剛被大盤保險擋住：說一聲就好，不用天天說
            ev.append({"type": "guard", "guard": block, "live": live, "date": D, "wish": best[:empty]})
        st["blocked"] = bool(block)
        return ev + self.mark(D, after, at, live)

    def worth(self, price):
        """現金＋手上每一支現在賣掉拿得回來的錢；price(那一支) → 價格"""
        cfg = self.cfg()
        return round(self.state["cash"] + sum(max(sell_result(x["shares"], price(x), cfg)["net"], 0.0) for x in self.state["lots"]), 2)

    def buy_next(self, wish, price, D, at, live, R):
        """照名次往下找：買得起、有價格、今天沒有突然大漲大跌的第一支"""
        st, cfg = self.state, self.cfg()
        room, have = st["cash"] / (cfg["slots"] - len(st["lots"])), {x["code"] for x in st["lots"]}
        for c in wish:
            p = None if c in have else price(c)
            if not p or abs(p / (last_known(self.mk["px"][c], self.before(D)) or p) - 1) > JUMP:
                continue
            plan = plan_buy(room, p, cfg)
            if not plan:
                continue
            st["no"] += 1
            name, what = stock_list()[c]
            x = dict(plan, code=c, name=name, what=what, price=round(p, 4), date=D, at=at, est=not live, held=0, gone=0, last=p, dividend=0.0, divs=[], splits=[],
                     round=st["round"], no=st["no"], why=self.facts(c, R, D))
            if not live:                                     # 補做：以前的價格已經照後來的分割換算過，那些分割不能再算一次；後來的配息也一起記下來
                try:
                    d = self.daily(c, "1y")
                    x["splits"] = [X for X in d["split"] if X > D]
                    self.mk = dict(self.mk, ev=dict(self.mk["ev"], **{c: {"div": d["div"], "split": d["split"]}}))
                    self.mk_dirty = True
                except Exception as err:
                    print("[美股支線] 配息和分割讀取失敗：", err)
            st["cash"] = round(st["cash"] - plan["cost"], 2)
            st["lots"].append(x)
            return x
        return None

    def sell(self, x, p, D, at, live, why, rank, n):
        st = self.state
        r = sell_result(x["shares"], p, self.cfg())
        st["no"] += 1
        t = dict(x, sell_date=D, sell_at=at, sell_est=not live, sell_price=round(p, 4), sell_px=r["px"], sell_amount=r["amount"], sell_fee=r["fee"], tax=r["tax"], net=r["net"],
                 pnl=round(r["net"] + x["dividend"] - x["cost"], 2), pnl_pct=(r["net"] + x["dividend"]) / x["cost"] - 1, sold=st["no"], why_sold=sold_text(why, rank, n))
        st["cash"] = round(st["cash"] + r["net"], 2)
        st["lots"].remove(x)
        st["trades"] = (st["trades"] + [t])[-KEEP_TRADES:]
        return t

    def dividends(self, D):
        """D 那天（含）以前除息、還沒算過的股息：扣 30% 稅以後變成現金；除息那天以前就買了才領得到"""
        st, out = self.state, []
        for x in st["lots"] + [t for t in st["trades"][-4:] if t["round"] == st["round"]]:
            for X, per in sorted((self.mk["ev"].get(x["code"]) or {}).get("div", {}).items()):
                if x["date"] < X <= min(D, x.get("sell_date") or D) and X not in x["divs"]:
                    net = round(x["shares"] * per * (1 - DIV_TAX), 2)
                    x["divs"].append(X)
                    x["dividend"] = round(x["dividend"] + net, 2)
                    if x.get("sell_date"):                   # 剛賣掉才知道有配息：補進那一筆的賺賠
                        x["pnl"] = round(x["pnl"] + net, 2)
                        x["pnl_pct"] = (x["net"] + x["dividend"]) / x["cost"] - 1
                    st["cash"] = round(st["cash"] + net, 2)
                    out.append({"date": X, "code": x["code"], "name": x["name"], "shares": x["shares"], "per": per, "net": net})
        return out

    def mark(self, D, value, at, live):
        """記下 D 的總資產；蓋到下一階段、存到目標、賠光都在這裡看"""
        st, ev = self.state, []
        st["value_hist"] = ([x for x in st["value_hist"] if x[0] != D] + [[D, value, 0 if live else 1]])[-KEEP_HIST:]
        st["peak"], st["stage"] = max(st["peak"], value), stage_of(value)
        if st["stage"] > st["best_stage"]:
            st["best_stage"] = st["stage"]
            ev.append({"type": "stage", "stage": st["stage"], "value": value})
        if value >= GOAL and not st["goal_done"]:
            st["goal_done"] = D
            ev.append({"type": "goal", "value": value})
        if value < BROKE_BELOW:
            for x in list(st["lots"]):                       # 手上的也賣掉，買賣紀錄才完整
                self.sell(x, x["last"], D, at, live, "broke", 0, 0)
            st["rounds"][-1]["end"] = D
            st["round"] += 1
            st["rounds"].append({"round": st["round"], "start": D, "end": ""})
            st.update(cash=float(START_CASH), lots=[], stage=0, best_stage=0)
            st["value_hist"][-1] = [D, float(START_CASH), 1]
            ev.append({"type": "broke", "round": st["round"]})
        return ev

    def final_marks(self, D):
        """已經收盤的日子：總資產改用收盤價算（10:30 記的只是當時的價格）"""
        h = self.state["value_hist"]
        if h and not h[-1][2] and h[-1][0] < D and h[-1][0] in self.mk["days"]:
            for x in self.state["lots"]:
                x["last"] = self.close(x["code"], h[-1][0]) or x["last"]
            h[-1] = [h[-1][0], self.worth(lambda x: x["last"]), 1]

    # ---------- 資產總覽（畫面用，隨時可以問）----------
    def look(self):
        """問 Yahoo 手上每一支現在的價格（視窗打開的時候在背景問）→ 有沒有問到"""
        lots = bag(self.view)
        try:
            return bool(self.quotes(sorted({x["code"] for x in lots}), lots)[0])
        except Exception as err:
            print("[美股支線] 即時股價讀取失敗：", err)
            return False

    def newest(self, x):
        """手上這支最新知道的價格 → {"date" 美國日期, "at" 台灣時間, "price", "ref" 前一天收盤, "src"}"""
        out, mk = [(x["date"], 0, x["price"], None, x["at"], "buy")], self.mk
        a, days = mk["px"].get(x["code"]) or [], mk["days"]
        k = next((i for i in range(len(a) - 1, -1, -1) if a[i]), None)
        if k is not None and days[k] >= x["date"]:
            out.append((days[k], close_at(days[k]) + 1, a[k], last_known(a, k - 1), "", "close"))
        q = self.quote.get(x["code"])
        if q:
            ref = q["prev"] or last_known(a, bisect.bisect_left(days, q["date"]) - 1)
            out.append((q["date"], q["mins"], q["price"], ref, q["at"], "close" if q["mins"] >= close_at(q["date"]) else "live"))
        D, _, price, ref, at, src = max(out, key=lambda v: v[:2])
        return {"date": D, "price": price, "ref": ref, "at": at, "src": src}

    def overview(self, v=None, now=None):
        """總資產 = 現金 + 股票現值（現在賣掉拿得回多少，已經扣掉手續費和規費）"""
        now, cfg = now or now_tw(), self.cfg()
        v = v or self.view or blank_view(now)
        cash, first = float(v["cash"]), v["rounds"][-1]["start"]
        o = {"cash": cash, "stock": 0.0, "unreal": 0.0, "unreal_pct": 0.0, "list": [], "day": ymd(et_time(now).date()),
             "sold": sum(t["round"] == v["round"] for t in v["trades"]), "divs": sum(x["net"] for x in v["paid"] if x["date"] >= first)}
        R = {c: i + 1 for i, (_, c, _) in enumerate(self.ranking())} if v["lots"] else {}
        cost = sum(x["cost"] for x in v["lots"])
        o["real"] = round(cash + cost - START_CASH, 2)       # 賣掉的、領到的股息都已經變成現金了
        for x in v["lots"]:
            q = self.newest(x)
            r = sell_result(x["shares"], q["price"], cfg)
            chg = q["price"] - q["ref"] if q["ref"] else None
            o["list"].append(dict(q, code=x["code"], name=x["name"], what=x.get("what", ""), shares=x["shares"], avg=x["cost"] / x["shares"], bought=x["date"], held=x["held"],
                                  value=round(x["shares"] * q["price"], 2), net=r["net"], cost=x["cost"], div=x["dividend"], unreal=round(r["net"] - x["cost"], 2),
                                  unreal_pct=r["net"] / x["cost"] - 1, chg=chg, chg_pct=chg / q["ref"] if chg is not None else None, rank=R.get(x["code"], 0), n=len(R)))
        if o["list"]:
            o["stock"], o["day"] = round(sum(x["net"] for x in o["list"]), 2), max(x["date"] for x in o["list"])
            o["unreal"], o["unreal_pct"] = round(o["stock"] - cost, 2), o["stock"] / cost - 1
        o["total"] = round(cash + o["stock"], 2)
        o["gain"] = round(o["total"] - START_CASH, 2)
        old = [x[1] for x in v["value_hist"] if first <= x[0] < o["day"]]
        old = old[-1] if old else float(START_CASH)
        o["today"], o["today_pct"] = round(o["total"] - old, 2), o["total"] / old - 1
        return o

    def series(self, v, total, day):
        """金額走勢：每個交易日記一點（這一輪），最後是現在"""
        start = v["rounds"][-1]["start"]
        sells = lambda D: [t for t in v["trades"] if t["sell_date"] == D]
        out = [{"date": step_day(start, -1), "value": float(START_CASH), "trade": None}]
        out += [{"date": D, "value": x, "trade": (sells(D) or [None])[-1], "also": sells(D)[:-1]} for D, x, _ in v["value_hist"] if D >= start]
        if len(out) > 1 and day >= out[-1]["date"]:
            if day == out[-1]["date"]:
                out[-1] = dict(out[-1], value=total)
            else:
                out.append({"date": day, "value": total, "trade": None})
        return out

    def index_gain(self, v=None):
        """同一段時間 S&P 500 指數漲多少（只是拿來比；不能買）；還不知道 = None"""
        v, mk = v or self.view, self.mk
        a, days = mk["px"].get(INDEX) or [], mk["days"]
        i = bisect.bisect_left(days, v["rounds"][-1]["start"]) - 1 if v else -1
        first, new = last_known(a, i) if 0 <= i < len(a) else None, last_known(a, len(a) - 1)
        return new / first - 1 if first and new and len(a) - 1 > i else None

    # ---------- 每週小報告 ----------
    def pending_weeks(self, now):
        """星期五收盤以後（台灣時間星期六早上 8 點起）、交易也都做完的那幾週"""
        st, out = self.state, []
        for mon in sorted({week_monday(to_date(x[0])) for x in st["value_hist"][-120:]}):
            days = [D for D in (ymd(mon + datetime.timedelta(days=i)) for i in range(5)) if is_open(D)]
            sat = datetime.datetime.combine(mon + datetime.timedelta(days=5), datetime.time(8), TW_TZ)
            if days and week_id(mon) not in st["reports"] and now >= sat and st["last_day"] >= days[-1] and (self.mk.get("upto") or "") >= days[-1]:
                out.append(mon)
        return out

    def weekly(self, now):
        st, ev = self.state, []
        for mon in self.pending_weeks(now):
            wk = week_id(mon)
            self.final_marks("99999999")
            rep = self.make_report(mon, now)
            st["reports"][wk] = rep
            for old in sorted(st["reports"])[:-KEEP_REPORTS]:
                del st["reports"][old]
            try:
                (self.dir / "reports").mkdir(parents=True, exist_ok=True)
                (self.dir / "reports" / f"{wk}.txt").write_text(report_text(rep), encoding="utf-8")
            except OSError as err:
                print("[美股支線] 寫入小報告失敗：", err)
            ev.append({"type": "report", "week": wk})
        return ev

    def make_report(self, mon, now):
        st, cfg = self.state, self.cfg()
        days = [ymd(mon + datetime.timedelta(days=i)) for i in range(5)]
        week = lambda D: days[0] <= (D or "") <= days[-1]
        hist = {x[0]: x[1] for x in st["value_hist"]}
        inside = [D for D in days if D in hist]
        old = [x for D, x in sorted(hist.items()) if D < days[0] and D >= st["rounds"][-1]["start"]]
        a, z = old[-1] if old else float(START_CASH), hist[inside[-1]]
        lines = [f"買房基金：{usd(a)} → {usd(z)}（{usd(z - a, True)}，{(z / a - 1) * 100:+.2f}%）"]
        i0, i1 = last_known(self.mk["px"].get(INDEX) or [], self.before(days[0])), self.close(INDEX, inside[-1])
        if i0 and i1:
            lines.append(f"S&P 500 這週 {(i1 / i0 - 1) * 100:+.2f}%")
        whole = self.index_gain(st)
        if whole is not None:
            lines.append(f"從開始到現在：基金 {(z / START_CASH - 1) * 100:+.1f}%，S&P 500 指數 {whole * 100:+.1f}%")
        lines.append(f"房子進度：{house_fund.STAGES[stage_of(z)][1]}（{usd(z, cents=False)} / {usd(GOAL, cents=False)}，比本金 {usd(z - START_CASH, True)}）")
        out, lines, o = [("一、這週的成績", lines)], [], self.overview(st, now)
        for t in st["trades"]:
            if week(t["sell_date"]):
                lines += [f"{mmdd(t['sell_date'])} 賣 {t['code']} {t['name']} {t['shares']:g} 股 @ {t['sell_price']:,.2f}：{usd(t['pnl'], True)}（{t['pnl_pct'] * 100:+.1f}%）", "　" + t["why_sold"]]
        for x in st["lots"]:
            if week(x["date"]):
                lines += [f"{mmdd(x['date'])} 買 {x['code']} {x['name']} {x['shares']:g} 股 @ {x['price']:,.2f}，一共花 {usd(x['cost'])}"] + ["　" + q for q in why_lines(x["why"])]
        got = [x for x in st["paid"] if week(x["date"])]
        if got:
            lines.append(f"領到股息 {usd(sum(x['net'] for x in got))}（已經扣 30% 稅）")
        for x in o["list"]:
            lines.append(f"手上：{x['code']} {x['name']} {x['shares']:g} 股，抱了 {x['held']} 天，現在賣掉{'賺' if x['unreal'] >= 0 else '賠'} {usd(abs(x['unreal']))}（{x['unreal_pct'] * 100:+.1f}%），現在{rank_text(x['rank'], x['n'])}")
        out.append(("二、買賣和手上的股票", lines or ["手上沒有股票"]))
        R, g, lines = self.ranking(), self.guard(), []
        for i, (h, c, p) in enumerate(R[:5]):
            lines.append(f"第 {i + 1} 名 {c} {name_of(c)}：過去半年 {h * 100:+.0f}%，{usd(p)}")
        out.append(("三、現在過去半年漲最多的前 5 名", lines or ["股價還沒到齊"]))
        if g:
            out.append(("四、大盤保險", [guard_text(g) + ("：先不買新的，手上的照原本的賣法" if g["below"] and cfg["guard"] else "，可以買" if not g["below"] else "。保險關著，照常買")]))
        out.append(("五、下週", [f"下次看：{when_text(next_look(st['last_day'], now))}（美東 10:30）。電腦沒開也會用當時的價格補做"]))
        return {"week": week_id(mon), "title": f"美股支線｜{house_fund.wk_title(mon)}小報告（{mmdd(days[0])}～{mmdd(days[-1])}）", "sections": out,
                "created": ymd(now.date()), "value": z, "line": "us"}


def report_text(rep):
    out = [rep["title"], ""]
    for title, lines in rep["sections"]:
        out.append(title)
        out.extend(f"  - {x}" for x in lines)
        out.append("")
    out.append("模擬交易遊戲（遊戲幣），不是投資建議。資料來源：Yahoo Finance")
    return "\n".join(out)
