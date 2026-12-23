"""
寵物買房基金・美股支線：模擬交易遊戲（計算的部分，沒有畫面，方便測試）

使用者 2026-12-23 決定：買房基金分成台股、美股兩條支線，美股的初始基金是 1,000 美元。
  - 跟台股支線（house_fund.py）完全分開：自己的錢（美元）、自己的紀錄、自己的房子。
    本金 1,000 美元，之後不再放錢；目標 100,000 美元（跟台股一樣是 100 倍）；沒有時間限制
  - 每個美股交易日的美東 10:30（台灣時間夏天 22:30、冬天 23:30）看一次，要買賣就在這時候一起做完
  - 電腦沒開 → 一樣交易：用那天美東 10:30 的真實股價補做
  - 買的是追蹤 S&P 500（美國 500 家大公司）的 ETF，只買整數股。兩種玩法，使用者自己選：
      hold   一直抱：SPYM（跟 S&P 500 一樣），買了就不動
      trend  趨勢 2 倍：每週看一次 4 個趨勢指標，3 個以上往上就抱 SSO（2 倍 S&P 500），
             只剩 1 個以下就換回 SPYM，剛好 2 個就不動
  - 扣真實成本：手續費（元大複委託，查到的說法不一樣，用比較貴的：0.1%＋每筆 3 美元，可以改）、賣出的規費、
    買賣價差、股息先扣 30% 稅
  - 剩不到 100 美元 → 直接開始下一輪；每週一份小報告

為什麼不像台股一樣挑個股：用真實股價考過 8 種做法（類股輪動、動能股、趨勢加倍、分散組合、把台股的模型拿去挑
美國大公司和中小型公司…），挑個股的全部輸給「直接買 S&P 500」。方法和成績見 docs/HOUSE_FUND_RESEARCH.md 第十四節。

資料只用 Yahoo Finance（query1／query2.finance.yahoo.com）。
這是遊戲：不連券商、不會真的下單，也不是投資建議。
"""
import copy
import datetime
import functools
import json
import math
import threading
from pathlib import Path

import house_fund
from house_fund import TW_TZ, _read_json, _write_json, mmdd, now_tw, stage_of, to_date, week_id, week_monday, ymd

HOSTS = ("query1.finance.yahoo.com", "query2.finance.yahoo.com")
DAILY_URL = "https://{host}/v8/finance/chart/{code}?range=2y&interval=1d&events=div%2Csplits"      # 兩年的每日股價＋配息、分割
HOUR_URL = "https://{host}/v8/finance/chart/{code}?range={span}&interval=60m"                      # 每小時一根（9:30、10:30…）：補做的時候看美東 10:30 的價格
NOW_URL = "https://{host}/v7/finance/spark?symbols={codes}&range=1d&interval=5m"                   # 現在的價格，一次可以問好幾支
HTTP = house_fund.http_json                 # 測試時換成假的，不會真的連線

START_CASH = 1000                           # 美元
GOAL = 100000
BROKE_BELOW = 100
INDEX = "^GSPC"                             # 看趨勢用的 S&P 500 指數
ONE, TWO = "SPYM", "SSO"                    # 1 倍、2 倍
NAMES = {ONE: "S&P 500 ETF", TWO: "2 倍 S&P 500 ETF"}
STYLES = [
    {"key": "hold", "name": "一直抱", "desc": "買追蹤 S&P 500 的 SPYM，買了就一直抱著",
     "how": "買了就不動，只有存到夠多股息的時候會再加買"},
    {"key": "trend", "name": "趨勢 2 倍", "desc": "美股往上的時候抱 2 倍的 SSO，轉弱就換回 1 倍的 SPYM",
     "how": "每週第一個交易日看 4 個趨勢指標：3 個以上往上就抱 2 倍，只剩 1 個以下就換回 1 倍，剛好 2 個就不動"},
]
STYLE = {s["key"]: s for s in STYLES}
DEFAULT_STYLE = "hold"
DEFAULT_CFG = {"style": DEFAULT_STYLE, "fee_pct": 0.001, "fee_usd": 3.0}
SLIP = 0.0005                               # 買賣價差：買貴 0.05%、賣便宜 0.05%
SEC_RATE, TAF_RATE = 0.0000206, 0.000195    # 賣出時美國收的規費：證管會照金額、FINRA 照股數
DIV_TAX = 0.30                              # 台灣人領美股股息先扣 30% 稅
ADD_SHARE, ADD_FEE = 0.10, 0.02             # 閒錢（大多是股息）到總資產的 10%，而且手續費不到 2% 才加買
UP_VOTES, DOWN_VOTES = 3, 1                 # 幾個指標往上才抱 2 倍、剩幾個就換回 1 倍（中間不動，才不會一直換）
LOOKS = [("avg", "現在比最近 200 天平均"), ("year", "現在比一年前"), ("half", "現在比半年前"), ("cross", "最近 50 天平均比 200 天平均")]
NEED_CLOSES = 253                           # 看一年前要 253 個交易日

TRADE_AT = 10 * 60 + 30                     # 美東時間（分鐘）
CLOSE_LEFT = 5                              # 離收盤不到 5 分鐘：不搶，收盤以後用 10:30 的價格補做
SETTLE = 15                                 # 收盤後 15 分鐘，當天的收盤價才算數
RETRY_MIN = (2, 3, 5, 10, 20, 30, 60, 120, 240)      # 連不到、Yahoo 還沒有資料：幾分鐘後再試，越來越久
MAX_GAP = 0.45                              # 跟前一天差超過 45%：資料怪怪的（例如分割還沒更新），先不要買賣
OLD_DAYS = 7                                # S&P 500 最新的收盤價比這天早超過 7 天：太舊了，當作還不知道趨勢
KEEP_HIST, KEEP_TRADES, KEEP_REPORTS = 1500, 400, 30
WEEKDAY = "一二三四五六日"

# 用以前的真實股價照這個遊戲的規則模擬（算法見 docs/HOUSE_FUND_RESEARCH.md 第十四節）
EVIDENCE = {
    "first": 1988, "last": 2026,            # S&P 500 含息指數；2 倍用每天漲跌 × 2、扣利息和內扣費用（跟真的 SSO 2006～2026 年每月只差 0.02%）
    "hold": {"month": 0.0079, "five": 1.72, "lose": 0.159, "dd": 0.55, "years": 48.5, "turns": 0.0},
    "trend": {"month": 0.0107, "five": 1.94, "lose": 0.167, "dd": 0.58, "years": 36.2, "turns": 1.26},
    "other": 9, "other_dd": (0.36, 0.58),   # 沒看過的 9 個國家：最深跌幅的中間值（一直抱、趨勢 2 倍）
}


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


def parse_daily(js, now):
    """兩年的每日股價 → {"days": 有開盤的日子, "bar": {日期: [開, 高, 低, 收]}, "div": {日期: 每股配息}, "split": {日期: 1 股變幾股}}。
    還沒收盤的那一天不算；Yahoo 有時候前一天會先空著（日子在、數字沒有），那天就只在 days 裡"""
    r, upto = _result(js), last_done(now)
    q = ((r.get("indicators") or {}).get("quote") or [{}])[0]
    out = {"days": [], "bar": {}, "div": {}, "split": {}}
    for i, t in enumerate(r.get("timestamp") or []):
        D = ymd(et_time(t).date())
        if D > upto:
            continue
        out["days"].append(D)
        row = [(q.get(k) or [None] * (i + 1))[i] for k in ("open", "high", "low", "close")]
        if row[3]:
            out["bar"][D] = [round(float(x or row[3]), 4) for x in row]
    ev = r.get("events") or {}
    for e in (ev.get("dividends") or {}).values():
        if e.get("amount"):
            out["div"][ymd(et_time(e["date"]).date())] = float(e["amount"])
    for e in (ev.get("splits") or {}).values():
        if e.get("numerator") and e.get("denominator"):
            out["split"][ymd(et_time(e["date"]).date())] = float(e["numerator"]) / float(e["denominator"])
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


def parse_now(js):
    """現在的價格 → {代號: {"price", "prev" 前一天收盤, "date" 美國日期, "mins" 美東幾分, "at" 台灣時間}}"""
    out = {}
    for r in ((js or {}).get("spark") or {}).get("result") or []:
        m = ((r.get("response") or [{}])[0] or {}).get("meta") or {}
        if not m.get("regularMarketPrice") or not m.get("regularMarketTime"):
            continue
        et = et_time(m["regularMarketTime"])
        tw = datetime.datetime.fromtimestamp(m["regularMarketTime"], TW_TZ)
        out[r.get("symbol") or m.get("symbol")] = {
            "price": float(m["regularMarketPrice"]), "prev": m.get("previousClose") or m.get("chartPreviousClose"),
            "date": ymd(et.date()), "mins": et.hour * 60 + et.minute, "at": tw.strftime("%Y%m%d %H:%M")}
    return out


# ---------------- 趨勢、成本 ----------------
def trend(closes):
    """S&P 500 每天的收盤價（舊 → 新）→ 4 個指標各往上還是往下；資料不夠回傳 None"""
    if len(closes) < NEED_CLOSES:
        return None
    c, avg200 = closes[-1], sum(closes[-200:]) / 200
    gap = {"avg": c / avg200 - 1, "year": c / closes[-253] - 1, "half": c / closes[-127] - 1, "cross": sum(closes[-50:]) / 50 / avg200 - 1}
    return {"close": round(c, 2), "gap": {k: round(v, 5) for k, v in gap.items()}, "votes": sum(v > 0 for v in gap.values())}


def trend_lines(t):
    """4 個指標（白話）"""
    return [f"{'✓' if t['gap'][k] > 0 else '✗'} {name}{'高' if t['gap'][k] > 0 else '低'} {abs(t['gap'][k]) * 100:.1f}%" for k, name in LOOKS]


def trend_text(t):
    return f"4 個趨勢指標有 {t['votes']} 個往上" if t else "趨勢資料還沒到齊"


def why_text(why, look=None):
    """為什麼買、為什麼換、為什麼不動（白話）"""
    n = (look or {}).get("votes", 0)
    return {"hold": "玩法「一直抱」：買了就不動，跟著美國 500 家大公司一起長大",
            "up": f"4 個趨勢指標有 {n} 個往上（{UP_VOTES} 個以上）→ 抱 2 倍",
            "down": f"4 個趨勢指標{f'只剩 {n} 個' if n else '沒有一個'}往上（{DOWN_VOTES} 個以下）→ 抱 1 倍就好",
            "mid": "4 個趨勢指標剛好一半往上：看不出方向，照原本的不動（剛開始的話先抱 1 倍）",
            "nodata": "趨勢的資料還沒到齊，先抱 1 倍，下一個交易日再看",
            "add": "領到的股息存夠多了（手續費不到 2%），拿去加買"}.get(why, "")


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


# ---------------- 一個帳戶（真的那一個，和陪著比的兩個假帳戶，規則都一樣）----------------
def new_account(D):
    return {"cash": float(START_CASH), "lots": [], "style": "", "lean": 0, "week": "", "start": D}


def shares_of(a):
    return sum(x["shares"] for x in a["lots"])


def account_value(a, price, cfg):
    """現金＋現在賣掉拿得回來的錢；price = {代號: 價格}"""
    s = sell_result(shares_of(a), price[a["lots"][0]["code"]], cfg)["net"] if a["lots"] else 0.0
    return round(a["cash"] + max(s, 0.0), 2)


def want(a, style, D, t):
    """今天要抱哪一支 → (代號, 為什麼)。趨勢 2 倍：每週只看一次；剛換玩法、還沒看過也會看"""
    if style != "trend":
        a.update(style="hold", lean=1)
        return ONE, "hold"
    wk = week_id(week_monday(to_date(D)))
    if a["style"] == "trend" and a["lean"] and a["week"] == wk:
        return (TWO if a["lean"] == 2 else ONE), "wait"
    if t is None:                                            # 趨勢資料還沒到齊：先照原本的（剛開始就先抱 1 倍），明天再看
        return (TWO if a["lean"] == 2 else ONE), "nodata"
    why = "up" if t["votes"] >= UP_VOTES else "down" if t["votes"] <= DOWN_VOTES else "mid"
    lean = {"up": 2, "down": 1}.get(why) or (a["lean"] if a["style"] == "trend" else 0) or 1
    a.update(style="trend", week=wk, lean=lean)
    return (TWO if lean == 2 else ONE), why


def buy(a, code, price, cfg, info):
    """用全部的現金買；info = 日期、時間那些要一起記的。買不起 1 股回傳 None"""
    p = plan_buy(a["cash"], price, cfg)
    if not p:
        return None
    lot = dict(info, code=code, name=NAMES[code], price=round(price, 4), dividend=0.0, divs=[], splits=[], **p)
    a["cash"] = round(a["cash"] - p["cost"], 2)
    a["lots"].append(lot)
    return lot


def sell_all(a, price, cfg, info):
    """全部賣掉（分好幾次買的，每一次各算一筆；手續費只收一次，照股數分）"""
    lots, a["lots"] = a["lots"], []
    all_ = sum(x["shares"] for x in lots)
    r, out = sell_result(all_, price, cfg), []
    for x in lots:
        k = x["shares"] / all_
        net = round(r["net"] * k, 2)
        out.append(dict(x, sell_price=round(price, 4), sell_px=r["px"], sell_amount=round(r["amount"] * k, 2), sell_fee=round(r["fee"] * k, 2),
                        tax=round(r["tax"] * k, 2), net=net, pnl=round(net + x["dividend"] - x["cost"], 2),
                        pnl_pct=(net + x["dividend"]) / x["cost"] - 1, **{"sell_" + q if q in ("date", "at", "est") else q: v for q, v in info.items()}))
    a["cash"] = round(a["cash"] + r["net"], 2)
    return out


def new_state(now):
    """從下一個還沒開始看的交易日開始（今天美東 10:30 以前更新的話，今天就會買）"""
    et = et_time(now)
    D = ymd(et.date())
    if is_open(D) and et.hour * 60 + et.minute >= close_at(D) - CLOSE_LEFT:
        last = D                                             # 今天已經來不及了
    else:
        last = step_day(D, -1)
    return dict(new_account(step_day(last, 1)), v=1, round=1, created=ymd(now.date()), last_day=last, no=0, trades=[], paid=[],
                stage=0, best_stage=0, peak=float(START_CASH), goal_done="", rounds=[{"round": 1, "start": step_day(last, 1), "end": ""}],
                value_hist=[], look=None, last_trade=None, reports={}, paper={s["key"]: new_account(step_day(last, 1)) for s in STYLES})


def blank_view(now=None):
    v = new_state(now or now_tw())
    return add_info(v, dict(DEFAULT_CFG))


def add_info(v, cfg):
    v.update(_line="us", _style=cfg["style"], _cfg=dict(cfg))
    return v


def bag(st):
    return list((st or {}).get("lots") or [])


class UsFund:
    """美股支線的大腦。run() 在背景執行緒做事（連網、交易、寫報告），回傳要顯示的事件"""

    def __init__(self, folder, cfg=None):
        self.dir = Path(folder)
        self.cfg_func = cfg or (lambda: dict(DEFAULT_CFG))
        self.lock = threading.RLock()
        st = _read_json(self.dir / "state.json")
        self.state = st if isinstance(st, dict) and st.get("v") == 1 else None
        mk = _read_json(self.dir / "market.json")
        good = isinstance(mk, dict) and isinstance(mk.get("data"), dict) and isinstance(mk.get("tries"), dict) and all(
            isinstance(x, dict) and isinstance(x.get("bar"), dict) and isinstance(x.get("days"), list) for x in mk["data"].values())
        self.mk = mk if good else {"data": {}, "tries": {}}  # 壞掉的話重抓就好
        self.mk_dirty = False
        self.hours, self.now_cache = {}, None                # 這一次 run 裡問過的，不用再問一次
        self.quote = {}                                      # 最新問到的價格（只放在記憶體，資產總覽用）
        self.view = None
        try:
            self.refresh_view()
        except Exception as err:                             # 存檔看不懂：收到 archive/ 重新開始，不能讓寵物打不開
            print("[美股支線] 存檔壞掉了，收起來重新開始：", type(err).__name__, err)
            self.archive("broken")
            self.state = self.view = None

    def cfg(self):
        c = dict(DEFAULT_CFG)
        c.update({k: v for k, v in (self.cfg_func() or {}).items() if v is not None})
        c["style"] = c["style"] if c["style"] in STYLE else DEFAULT_STYLE
        return c

    # ---------- 存檔 ----------
    def save(self):
        if self.state is not None:
            _write_json(self.dir / "state.json", self.state)
        if self.mk_dirty:
            _write_json(self.dir / "market.json", self.mk, compact=True)
            self.mk_dirty = False
        self.refresh_view()

    def refresh_view(self):
        v = add_info(copy.deepcopy(self.state), self.cfg()) if self.state else None
        if v:
            v["_total"] = self.overview(v)["total"]          # 手機通知用的總資產
        self.view = v

    def archive(self, tag):
        """現在的存檔複製一份到 archive/（不會刪掉）"""
        try:
            _write_json(self.dir / "archive" / f"state-{tag}.json", self.state)
        except OSError as err:
            print("[美股支線] 封存舊存檔失敗：", err)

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

    def closes(self, code, before=None):
        """每天的收盤價（舊 → 新）；before = 只要這一天以前的"""
        bar = (self.mk["data"].get(code) or {}).get("bar") or {}
        return [bar[D][3] for D in sorted(bar) if before is None or D < before]

    def close(self, code, D):
        return (((self.mk["data"].get(code) or {}).get("bar") or {}).get(D) or [None] * 4)[3]

    def stale(self, now):
        """最新一個收盤的日子，三支的收盤價到齊了沒"""
        E = last_done(now)
        return any(self.close(c, E) is None for c in (INDEX, ONE, TWO))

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
        if self.state is None or (self.stale(now) and self.can_try("daily", now)):
            return True
        D, how = self.todo(now)
        if how == "past":
            return self.known(D) and self.can_try("hours", now)
        return how == "live" and self.can_try("live", now) or bool(self.pending_weeks(now))

    def run(self, now=None):
        now = now or now_tw()
        with self.lock:
            ev, self.hours, self.now_cache = [], {}, None
            if self.state is None:
                self.state = new_state(now)
                ev.append({"type": "open", "first": self.state["start"]})
            before = json.dumps(self.state, sort_keys=True, default=str)
            self.update(now)
            ev += self.advance(now)
            ev += self.weekly(now)
            if ev or self.mk_dirty or not (self.dir / "state.json").exists() or json.dumps(self.state, sort_keys=True, default=str) != before:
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

    @staticmethod
    def safe(code):
        return code.replace("^", "%5E")

    def update(self, now):
        """每天收盤以後抓一次：S&P 500 指數和兩支 ETF 兩年的每日股價、配息、分割"""
        if not self.stale(now) or not self.can_try("daily", now):
            return
        E = last_done(now)
        try:
            got = {c: parse_daily(self.ask(DAILY_URL, code=self.safe(c)), now) for c in (INDEX, ONE, TWO)}
        except Exception as err:
            print("[美股支線] 每日股價讀取失敗：", err)
            self.note_try("daily", now)
            return
        if all(got[c]["bar"] for c in got):                  # 看不懂或空的就不要換掉舊的
            for c in got:                                    # 前幾天 Yahoo 空著、我們用報價補過的，留著
                was = (self.mk["data"].get(c) or {}).get("bar") or {}
                got[c]["bar"].update({D: was[D] for D in got[c]["days"][-10:] if D not in got[c]["bar"] and D in was})
            self.mk["data"], self.mk_dirty = got, True
            self.rebase()
        if self.stale(now):                                  # Yahoo 有時候最新一天先空著：用現在的報價補上
            q = self.prices(now) or {}
            for c in (INDEX, ONE, TWO):
                x, bar = q.get(c), (self.mk["data"].get(c) or {}).get("bar")
                if not x or bar is None or bar.get(E):
                    continue
                v = x["price"] if x["date"] == E else x["prev"] if x["date"] > E and step_day(x["date"], -1) == E else None
                if v:
                    bar[E] = [round(float(v), 4)] * 4
                    self.mk_dirty = True
        if self.stale(now):
            self.note_try("daily", now)
        else:
            self.went_ok("daily")

    def prices(self, now):
        """現在的價格（S&P 500 和兩支 ETF 一次問完）；連不到回傳 None"""
        if self.now_cache is None:
            try:
                self.now_cache = parse_now(self.ask(NOW_URL, codes=",".join(self.safe(c) for c in (INDEX, ONE, TWO))))
            except Exception as err:
                print("[美股支線] 即時股價讀取失敗：", err)
                self.now_cache = {}
            for c, x in self.now_cache.items():
                self.quote[c] = x
        return self.now_cache or None

    def at_1030(self, code, D, now):
        """以前某一天美東 10:30 的價格：每小時的資料（Yahoo 留兩年）；沒有的話用開盤價和當天均價估算"""
        if code not in self.hours:
            days = (et_time(now).date() - to_date(D)).days
            span = next((s for n, s in ((4, "5d"), (27, "1mo"), (85, "3mo"), (360, "1y")) if days <= n), "2y")
            try:
                self.hours[code] = parse_hours(self.ask(HOUR_URL, code=self.safe(code), span=span))
            except Exception as err:
                print("[美股支線] 以前的股價讀取失敗：", err)
                self.hours[code] = {}
        if self.hours[code].get(D):
            return self.hours[code][D]
        bar = ((self.mk["data"].get(code) or {}).get("bar") or {}).get(D)
        return (bar[0] + (bar[1] + bar[2] + bar[3]) / 3) / 2 if bar else None

    # ---------- 交易 ----------
    def rebase(self):
        """ETF 分割以後，Yahoo 會把以前的價格全部換成新的算法：手上的股數和買進價也要跟著換"""
        accs = [self.state] + list(self.state["paper"].values())
        for a in accs:
            for x in a["lots"]:
                for D, k in sorted(((self.mk["data"].get(x["code"]) or {}).get("split") or {}).items()):
                    if D > x["date"] and D not in x["splits"]:
                        x["shares"] = round(x["shares"] * k, 4)
                        x["price"], x["px"] = x["price"] / k, x["px"] / k
                        x["splits"].append(D)

    def dividends(self, a, D):
        """D 那天（含）以前除息、還沒算過的股息：扣 30% 稅以後變成現金；除息那天以前就買了才領得到"""
        out = []
        for x in a["lots"] + [t for t in a.get("trades", [])[-4:] if t["sell_date"] <= D]:
            for X, per in sorted(((self.mk["data"].get(x["code"]) or {}).get("div") or {}).items()):
                if x["date"] < X <= min(D, x.get("sell_date") or D) and X not in x["divs"]:
                    net = round(x["shares"] * per * (1 - DIV_TAX), 2)
                    x["divs"].append(X)
                    x["dividend"] = round(x["dividend"] + net, 2)
                    if x.get("sell_date"):                   # 剛賣掉才知道有配息：補進那一筆的賺賠
                        x["pnl"] = round(x["pnl"] + net, 2)
                        x["pnl_pct"] = (x["net"] + x["dividend"]) / x["cost"] - 1
                    a["cash"] = round(a["cash"] + net, 2)
                    out.append({"date": X, "code": x["code"], "shares": x["shares"], "per": per, "net": net})
        return out

    def known(self, D):
        """D 已經收盤：知道它有沒有開盤了嗎（每日資料裡有它，或已經有更晚的日子）"""
        days = (self.mk["data"].get(INDEX) or {}).get("days") or []
        return bool(days) and (D in days or days[-1] > D)

    def advance(self, now):
        """一天一天往前做；電腦沒開的日子用那天美東 10:30 的價格補做，今天的用現在的價格"""
        st, ev = self.state, []
        while True:
            D, how = self.todo(now)
            if not how:
                return ev
            if how == "live":
                if not self.can_try("live", now):
                    return ev
                q = self.prices(now)
                if not q or any(c not in q or q[c]["date"] != D or not self.sane(c, D, q[c]["price"]) for c in (ONE, TWO)):
                    self.note_try("live", now)               # 連不到、今天其實沒開盤、資料怪怪的：等一下再看
                    return ev
                self.fill_prev(D, q)
                px, at = {c: q[c]["price"] for c in (ONE, TWO)}, now.strftime("%Y%m%d %H:%M")
                self.went_ok("live")
            else:
                if not self.known(D):
                    return ev
                if D not in self.mk["data"][INDEX]["days"]:  # 那天沒有開盤（臨時休市）
                    st["last_day"] = D
                    continue
                if not self.can_try("hours", now):
                    return ev
                px, at = {c: self.at_1030(c, D, now) for c in (ONE, TWO)}, tw_time(D).strftime("%Y%m%d %H:%M")
                if None in px.values():
                    self.note_try("hours", now)
                    return ev
                self.went_ok("hours")
            ev += self.day(D, px, at, how == "live")
            st["last_day"] = D

    def sane(self, code, D, price):
        """跟最近的收盤價差太多：可能是分割，Yahoo 還沒換算好"""
        c = self.closes(code, D)
        return not c or abs(price / c[-1] - 1) <= MAX_GAP

    def fill_prev(self, D, q):
        """前一天的收盤價 Yahoo 還空著：用報價裡的「前一天收盤」補上，看趨勢才不會少一天"""
        P = step_day(D, -1)
        for c in (INDEX, ONE, TWO):
            d = self.mk["data"].get(c) or {}
            if P in (d.get("days") or []) and P not in d["bar"] and (q.get(c) or {}).get("prev"):
                d["bar"][P] = [round(float(q[c]["prev"]), 4)] * 4
                self.mk_dirty = True

    def day(self, D, px, at, live):
        """做完一個交易日：配息 → 看趨勢 → 要不要買賣 → 記下總資產"""
        st, cfg = self.state, self.cfg()
        self.final_marks(D)                                  # 前一天的總資產改用收盤價算
        t = self.trend_at(D)
        info, ev = {"date": D, "at": at, "est": not live}, []
        for key, a in list(st["paper"].items()) + [("", st)]:
            real = a is st
            style = cfg["style"] if real else key
            divs = self.dividends(a, D)
            code, why = want(a, style, D, t)
            have = a["lots"][0]["code"] if a["lots"] else ""
            before, sold, lot, add = account_value(a, px, cfg), [], None, False
            if have and have != code and plan_buy(sell_result(shares_of(a), px[have], cfg)["net"] + a["cash"], px[code], cfg):
                sold = sell_all(a, px[have], cfg, info)
            if not a["lots"]:
                lot = buy(a, code, px[code], cfg, dict(info, why=why))
            elif a["cash"] >= before * ADD_SHARE and cfg["fee_usd"] + a["cash"] * cfg["fee_pct"] <= a["cash"] * ADD_FEE:
                lot, add = buy(a, code, px[code], cfg, dict(info, why="add")), True
            if not real:
                continue
            for x in sold:
                st["no"] += 1
                x.update(sold=st["no"], round=st["round"], why_sold=why)
            st["trades"] = (st["trades"] + sold)[-KEEP_TRADES:]
            if lot:
                st["no"] += 1
                lot["no"] = st["no"]
            if divs:
                st["paid"] = (st["paid"] + divs)[-200:]
                ev.append({"type": "dividend", "list": divs, "net": sum(x["net"] for x in divs), "live": live, "date": D, "at": at})
            seen = dict(t, date=D, lean=a["lean"], why=why) if why in ("up", "down", "mid") else None
            st["look"] = seen or st["look"]
            now_v = account_value(a, px, cfg)
            base = {"live": live, "date": D, "at": at, "before": before, "after": now_v, "cash": a["cash"], "why": why, "style": style, "look": seen}
            if sold or lot:
                e = dict(base, type="switch" if sold else "add" if add else "buy", sold=copy.deepcopy(sold), pos=copy.deepcopy(lot))
                st["last_trade"] = e
                ev.append(e)
            elif seen:
                ev.append(dict(base, type="look", pos=copy.deepcopy(a["lots"][0]) if a["lots"] else None))
        ev += self.mark(D, account_value(st, px, cfg), 0)
        return ev

    def mark(self, D, value, final):
        """記下 D 的總資產；蓋到下一階段、存到目標、賠光都在這裡看"""
        st, ev = self.state, []
        st["value_hist"] = ([x for x in st["value_hist"] if x[0] != D] + [[D, value, final]])[-KEEP_HIST:]
        st["peak"], st["stage"] = max(st["peak"], value), stage_of(value)
        if st["stage"] > st["best_stage"]:
            st["best_stage"] = st["stage"]
            ev.append({"type": "stage", "stage": st["stage"], "value": value})
        if value >= GOAL and not st["goal_done"]:
            st["goal_done"] = D
            ev.append({"type": "goal", "value": value})
        if value < BROKE_BELOW:
            st["rounds"][-1]["end"] = D
            st["round"] += 1
            st["rounds"].append({"round": st["round"], "start": D, "end": ""})
            st.update(cash=float(START_CASH), lots=[], lean=0, week="", stage=0, best_stage=0)
            st["value_hist"][-1] = [D, float(START_CASH), 1]
            ev.append({"type": "broke", "round": st["round"]})
        return ev

    def final_marks(self, D):
        """已經收盤的日子：總資產改用收盤價算（10:30 記的只是當時的價格）"""
        st = self.state
        h = st["value_hist"]
        if h and not h[-1][2] and h[-1][0] < D:
            code = st["lots"][0]["code"] if st["lots"] else ONE
            c = self.close(code, h[-1][0])
            if c or not st["lots"]:
                h[-1] = [h[-1][0], account_value(st, {code: c}, self.cfg()), 1]

    # ---------- 資產總覽（畫面用，隨時可以問）----------
    def look(self):
        """問 Yahoo 現在的價格（視窗打開的時候在背景問）→ 有沒有問到"""
        self.now_cache = None
        return bool(self.prices(now_tw()))

    def newest(self, code, lot):
        """這支 ETF 最新知道的價格 → {"date" 美國日期, "at" 台灣時間, "price", "ref" 前一天收盤, "src"}"""
        out = [(lot["date"], 0, lot["price"], None, lot["at"], "buy")]
        bar = (self.mk["data"].get(code) or {}).get("bar") or {}
        ds = sorted(bar)
        if ds and ds[-1] >= lot["date"]:
            out.append((ds[-1], close_at(ds[-1]) + 1, bar[ds[-1]][3], bar[ds[-2]][3] if len(ds) > 1 else None, "", "close"))
        q = self.quote.get(code)
        if q:
            out.append((q["date"], q["mins"], q["price"], q["prev"], q["at"], "close" if q["mins"] >= close_at(q["date"]) else "live"))
        D, _, price, ref, at, src = max(out, key=lambda x: x[:2])
        return {"date": D, "price": price, "ref": ref, "at": at, "src": src}

    def overview(self, v=None, now=None):
        """總資產 = 現金 + 股票現值（現在賣掉拿得回多少，已經扣掉手續費和規費）"""
        now, cfg = now or now_tw(), self.cfg()
        v = v or self.view or blank_view(now)
        lots, cash = bag(v), float(v["cash"])
        o = {"cash": cash, "stock": 0.0, "unreal": 0.0, "unreal_pct": 0.0, "list": [], "day": ymd(et_time(now).date()),
             "sold": sum(t.get("round", 1) == v["round"] for t in v["trades"]), "divs": sum(x["net"] for x in v["paid"] if x["date"] >= v["rounds"][-1]["start"])}
        cost = sum(x["cost"] for x in lots)
        o["real"] = round(cash + cost - START_CASH, 2)       # 賣掉的、領到的股息都已經變成現金了
        if lots:
            code, n = lots[0]["code"], sum(x["shares"] for x in lots)
            x = self.newest(code, lots[-1])
            r = sell_result(n, x["price"], cfg)
            chg = x["price"] - x["ref"] if x["ref"] else None
            o.update(stock=r["net"], day=x["date"], unreal=round(r["net"] - cost, 2), unreal_pct=r["net"] / cost - 1)
            o["list"] = [dict(x, code=code, name=NAMES.get(code, code), shares=n, avg=cost / n, bought=lots[0]["date"], value=round(n * x["price"], 2), net=r["net"],
                              cost=cost, unreal=o["unreal"], unreal_pct=o["unreal_pct"], chg=chg, chg_pct=chg / x["ref"] if chg is not None else None,
                              div=sum(q["dividend"] for q in lots), held=self.days_held(lots[0]["date"], x["date"]))]
        o["total"] = round(cash + o["stock"], 2)
        o["gain"] = round(o["total"] - START_CASH, 2)
        old = [x[1] for x in v["value_hist"] if v["rounds"][-1]["start"] <= x[0] < o["day"]]
        old = old[-1] if old else float(START_CASH)
        o["today"], o["today_pct"] = round(o["total"] - old, 2), o["total"] / old - 1
        return o

    @staticmethod
    def days_held(a, b):
        n, D = 0, a
        while D < b and n < 5000:
            D, n = step_day(D, 1), n + 1
        return n

    def series(self, v, total, day):
        """金額走勢：每個交易日記一點（這一輪），最後是現在"""
        start = v["rounds"][-1]["start"]
        sold = {t["sell_date"]: t for t in v["trades"]}
        P = step_day(start, -1)
        out = [{"date": P, "value": float(START_CASH), "trade": None}]
        out += [{"date": D, "value": x, "trade": sold.get(D)} for D, x, _ in v["value_hist"] if D >= start]
        if len(out) > 1 and day >= out[-1]["date"]:
            if day == out[-1]["date"]:
                out[-1] = dict(out[-1], value=total)
            else:
                out.append({"date": day, "value": total, "trade": None})
        return out

    def trend_at(self, D):
        """D 那天早上看到的趨勢（只用前一天以前的收盤價）；資料不夠或太舊 = None"""
        known = [X for X in (self.mk["data"].get(INDEX) or {}).get("bar") or {} if X < D]
        return trend(self.closes(INDEX, D)) if known and (to_date(D) - to_date(max(known))).days <= OLD_DAYS else None

    def trend_now(self):
        """最新的 4 個趨勢指標（畫面用；一直抱的玩法也看得到）"""
        t = trend(self.closes(INDEX))
        return dict(t, date=max(self.mk["data"][INDEX]["bar"])) if t else None

    def styles(self, v=None):
        """上線以後兩種玩法各變成多少（假帳戶，跟真的同一天開始、規則一樣）"""
        v, cfg = v or self.view, self.cfg()
        out = {}
        for key, a in ((v or {}).get("paper") or {}).items():
            out[key] = account_value(a, {x["code"]: self.newest(x["code"], x)["price"] for x in a["lots"]}, cfg)
        return out

    # ---------- 每週小報告 ----------
    def pending_weeks(self, now):
        """星期五收盤以後（台灣時間星期六早上 8 點起）、交易也都做完的那幾週"""
        st = self.state
        out = []
        for mon in sorted({week_monday(to_date(x[0])) for x in st["value_hist"][-120:]}):
            days = [D for D in (ymd(mon + datetime.timedelta(days=i)) for i in range(5)) if is_open(D)]
            sat = datetime.datetime.combine(mon + datetime.timedelta(days=5), datetime.time(8), TW_TZ)
            if days and week_id(mon) not in st["reports"] and now >= sat and st["last_day"] >= days[-1] and not self.stale_day(days[-1]):
                out.append(mon)
        return out

    def stale_day(self, D):
        return any(self.close(c, D) is None for c in (INDEX, ONE, TWO)) and D in ((self.mk["data"].get(INDEX) or {}).get("days") or [])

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
        i0, i1 = self.closes(INDEX, days[0])[-1:], self.close(INDEX, inside[-1])
        if i0 and i1:
            lines.append(f"S&P 500 這週 {(i1 / i0[0] - 1) * 100:+.2f}%" + ("（基金的第一天是買進那天才開始，所以會不一樣）" if not old else ""))
        lines.append(f"房子進度：{house_fund.STAGES[stage_of(z)][1]}（{usd(z, cents=False)} / {usd(GOAL, cents=False)}，比本金 {usd(z - START_CASH, True)}）")
        out = [("一、這週的成績", lines)]
        lines = []
        for t in st["trades"]:
            if week(t["sell_date"]):
                lines.append(f"{mmdd(t['sell_date'])} 賣 {t['code']} {t['shares']:g} 股 @ {t['sell_price']:,.2f}：{usd(t['pnl'], True)}（{t['pnl_pct'] * 100:+.1f}%）")
        for x in st["lots"]:
            if week(x["date"]):
                lines.append(f"{mmdd(x['date'])} 買 {x['code']} {x['name']} {x['shares']:g} 股 @ {x['price']:,.2f}，一共花 {usd(x['cost'])}")
        got = [x for x in st["paid"] if week(x["date"])]
        if got:
            lines.append(f"領到股息 {usd(sum(x['net'] for x in got))}（已經扣 30% 稅）")
        o = self.overview(st, now)
        for x in o["list"]:
            lines.append(f"手上：{x['code']} {x['name']} {x['shares']:g} 股，成本 {usd(x['cost'])}，現在賣掉拿得回 {usd(x['net'])}（{x['unreal_pct'] * 100:+.1f}%）")
        out.append(("二、買賣和手上的股票", lines or ["這週沒有買賣，手上也沒有股票"]))
        t = self.trend_now()
        lines = ([f"{trend_text(t)}（S&P 500 收 {t['close']:,.0f}）"] + ["　" + x for x in trend_lines(t)]) if t else ["趨勢資料還沒到齊"]
        s = STYLE[cfg["style"]]
        lines.append(f"現在的玩法「{s['name']}」：{s['how']}")
        out.append(("三、美股的趨勢", lines))
        p = self.styles(st)
        out.append(("四、兩種玩法比一比（同一天開始、同樣的手續費）", [
            f"{x['name']}：{usd(START_CASH, cents=False)} → {usd(p[x['key']])}（{(p[x['key']] / START_CASH - 1) * 100:+.1f}%）" + ("　← 現在用" if x["key"] == cfg["style"] else "")
            for x in STYLES if x["key"] in p] + ["才幾週的差別大多是運氣，要看好幾年"]))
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
