"""
寵物買房基金：模擬股票交易遊戲（計算的部分，沒有畫面，方便測試）

玩法（使用者 2026-12-22 決定）：
  - 本金 1,000 元遊戲幣，目標 100,000 元的「寵物買房基金」，沒有時間限制
  - 每個交易日 10:00 看手上的股票：照現在用的策略決定續抱還是賣掉（不當沖）
  - 最多同時抱 2 支（v1.43；設定可以改回 1 支），錢分成兩份；有空位的話 11:00 從上市股票挑一支買零股；休息的日子也報告最看好的標的
  - 扣真實成本：元大手續費 0.1425% × 折扣（使用者買 4,750 元收 4 元 ≈ 6 折，零股最低 1 元）、
    賣出證交稅 0.3%、零股價差
  - 電腦沒開 → 一樣交易：用證交所當天公布的開盤價和均價估算「當時的股價」
  - 賠光（剩不到 100 元）→ 直接開始下一輪，模型學到的東西留著
  - 每週末復盤報告

模型（用 2015～2026 年上市股票的真實股價訓練，檢驗的方法和成績見 docs/HOUSE_FUND_RESEARCH.md）：
  - 30 個看最近三個月的線索：波動、有沒有暴漲暴跌過、漲勢順不順、成交熱不熱絡、跟大盤的連動、現在的位置、隔夜跳空
  - 5 個看過去一年走勢的線索（v1.38 加的）：一年和半年的漲幅、去年這個時候的漲跌、每個月的起伏、離一年最高點多遠。
    只要過去 13 個月底的收盤價，配息、減資、換面額都換算好
  - 全部只用前一個交易日以前的證交所資料算，換成「當天在所有股票裡的排名」
  - 「老師傅」= 兩組小決策樹（一共 300 棵）、「神經網路」= 兩個很小的神經網路，都用 11 年資料離線訓練好，
    放在 house_model.json（訓練方法在 docs/HOUSE_FUND_RESEARCH.md）
  - 「合議」= 老師傅和神經網路各打一次分數、各佔一半（v1.44）：兩種老師學的方法完全不同，比較不會一起看走眼
  - 「合議＋公司成績」（v1.48 起的預設）= 合議的分數，再加 0.45 倍的公司成績：每月營收成長得快不快（5 個線索）、
    股價跟獲利、股利、淨值比便不便宜（3 個線索），各換成當天的名次再平均。沒有另外訓練，直接加分
  - 另外 6 種學法陪著比（合議、老師傅、神經網路自己來，每天更新的 2 種、最簡單的對照），每天記錄誰預測得準
  - 賣法有 7 種，預設「先抱滿 20 天，之後掉出前 3 成才賣」；7 種都有假帳戶每天跟著真的股價買賣
  - 換學法、換賣法：十年歷史＋上線以後的成績一起算，明顯比較好才換。
    只看最近幾個月的成績就換，十年檢驗下來反而比較差（v1.32～v1.36 的做法）
  - 安全規則：平常日子只有它自己跌停過的股票不買，手上的也賣掉
  - 美股保險（v1.41，使用者選的，預設不開）：S&P 500 低於最近 200 天的平均，就先不買新的；手上的照原本的賣法

資料用臺灣證券交易所：www.twse.com.tw（每日收盤行情、除權除息表、減資和變更面額的參考價、每月營業收入彙總表、本益比和淨值比）、
mis.twse.com.tw（即時行情）。
打開美股保險才會另外查 Yahoo Finance（query1／query2.finance.yahoo.com）的 S&P 500 收盤價。
這是遊戲：不連券商、不會真的下單，也不是投資建議。
"""
import copy
import datetime
import io
import json
import math
import os
import re
import ssl
import struct
import threading
import time
import urllib.error
import urllib.request
import zipfile
from operator import mul
from pathlib import Path

TW_TZ = datetime.timezone(datetime.timedelta(hours=8))
MODEL_PATH = Path(__file__).resolve().with_name("house_model.json")

MI_URLS = ("https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date={date}&type=ALLBUT0999&response=json",
           "https://www.twse.com.tw/exchangeReport/MI_INDEX?response=json&date={date}&type=ALLBUT0999")
EX_URLS = ("https://www.twse.com.tw/rwd/zh/exRight/TWT49U?startDate={start}&endDate={end}&response=json",
           "https://www.twse.com.tw/exchangeReport/TWT49U?response=json&strDate={start}&endDate={end}")
CUT_URLS = ("https://www.twse.com.tw/rwd/zh/reducation/TWTAUU?startDate={start}&endDate={end}&response=json",)     # 減資以後恢復買賣的參考價
PAR_URLS = ("https://www.twse.com.tw/rwd/zh/change/TWTB8U?startDate={start}&endDate={end}&response=json",)         # 變更股票面額以後恢復買賣的參考價
TABLE_URLS = {"ex": EX_URLS, "old_ex": EX_URLS, "cut": CUT_URLS, "par": PAR_URLS}       # 一次查一段日期的表
REV_URL = "https://www.twse.com.tw/staticFiles/inspection/inspection/04/003/{ym}_C04003.zip"      # 上市公司每月營業收入彙總表（壓縮檔，裡面是舊式 Excel）
VAL_URLS = ("https://www.twse.com.tw/rwd/zh/afterTrading/BWIBBU_d?date={date}&selectType=ALL&response=json",)        # 每支股票的本益比、殖利率、股價淨值比
MIS_URL = "https://mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch={ch}&json=1&delay=0"
MIS_REFERER = "https://mis.twse.com.tw/stock/index.jsp"
US_URLS = tuple(f"https://{h}.finance.yahoo.com/v8/finance/chart/%5EGSPC?range=2y&interval=1d" for h in ("query1", "query2"))      # S&P 500 最近兩年每天的收盤價（打開美股保險才查）

START_CASH = 1000
GOAL = 100000
BROKE_BELOW = 100                 # 剩不到 100 元就算賠光 → 下一輪
FEE_RATE = 0.001425               # 手續費（打折前）
TAX_RATE = 0.003                  # 證券交易稅（賣出時收；不是當沖，所以是 0.3%）
SLOTS = 2                         # 最多同時抱幾支（錢平分）：五張考卷都是抱 2 支比抱 1 支好或一樣，而且比較不會大賠
DEFAULT_CFG = {"discount": 0.6, "fee_min": 1, "slip": 0.001, "margin": 1.0, "strategy": "auto", "us": False, "slots": SLOTS}
MIN_PART = 0.15                   # 手上已經有一支、剩的錢不到全部的 15%：太少了，先不買第二支，等手上的賣掉再平分
STATE_V = 2                       # 遊戲存檔（v1.29 的舊存檔會封存，歸零重新開始）
MODEL_V = 8                       # 模型的版本：house_model.json 和 brain.json（5 = v1.37，沒有「過去一年的走勢」；6 = v1.38，沒有神經網路；7 = v1.44，沒有公司成績）

KEEP_DAYS = 130                   # 電腦裡留幾個交易日的全市場資料
NEED_DAYS = 85                    # 第一次下載幾個交易日：算線索 61 天＋等 20 天的答案＋幾天預備
FETCH_SPAN = 220                  # 最多往回找幾天（130 個交易日＋過年等連假）
HISTORY_NEED = 61                 # 算線索要 61 個交易日
RECENT_NEED = 21                  # 而且最近 21 個交易日每天都要有成交
MONTHS_BACK = 13                  # 「過去一年的走勢」要看以前 13 個月底的收盤價
OLD_KEEP_DAYS = 600               # 月底、休市日、除權除息留幾天（最早要算線索的日子大約 100 天前，再往回 13 個月）
REV_DAY = 18                       # 營收彙總表大約每月 16、17 日公布上個月的：18 日起才用（不會用到當時還不知道的營收）
REV_BACK = 12                      # 營收線索要看這個月和以前 12 個月
REV_KEEP = 20                      # 電腦裡留幾個月的營收、幾張月底的本益比表
FIRM_W = 0.45                      # 「公司成績」加多少分：股價模型的分數（標準差 1）＋0.45 × 公司成績（標準差 1）
MIN_PRICE = 10
MIN_VOLUME = 500_000              # 成交量至少 500 張，零股才比較買得到、賣得掉
LIMIT = 0.09                      # 一天漲跌 9% 以上：當成漲停、跌停
MOVE_MAX = 0.115                  # 一天漲跌超過 11.5%：不是正常漲跌（減資、分割、剛上市），不算
LOCKED = 0.093                    # 當天均價比參考價高 9.3% 以上：幾乎整天鎖漲停，買不到
N_CANDIDATES = 20                 # 11:00 看前幾名的即時行情（買不到、買不起就換下一名）
RANK_MIN = 20                     # 至少要有幾支股票有這個線索，才拿來排名
REQUEST_GAP = 5.0                 # 證交所有頻率限制：每次查詢間隔 5 秒（2026-12-22 用真的連線試：每 3.5 秒一次，大約 20 次就被擋）
GAP_MAX = 30.0                    # 被擋就放慢，最慢 30 秒一次
BLOCK_WAIT = 5 * 60               # 被擋先停 5 分鐘再繼續；連續被擋等更久（最多 40 分鐘）
SPEED_UP_AFTER = 40               # 連續這麼多次都很順，再稍微快一點
RETRY_SEC = 15 * 60
FIRM_RETRY = 6 * 3600             # 公司成績試了 3 次都抓不到，隔 6 小時再問一次
EX_TIMEOUT = 60                   # 除權除息表一次查 5 個月，證交所要算一陣子（2026-12-22 量到 19 秒），多等一下
EX_SPAN = 150                     # 所以一次最多往回查 150 天，更早的分幾次查
GIVE_UP = 3                       # 同一份資料試了 3 次都沒有：先不等它（之後還是會再試）
SELL_START = 10 * 60
BUY_START, BUY_END = 11 * 60, 13 * 60 + 25
MARKET_CLOSE = 13 * 60 + 30
MI_READY = 14 * 60 + 30           # 每日收盤行情大約這時候出來
EX_READY = 8 * 60                 # 除權除息表：每個平日早上 8 點以後看一次（當天的前一晚就公布了）

HORIZONS = (5, 10, 20)            # 對答案：預測的排名跟抱 5、10、20 天的真正漲跌比
PRED_H = 20                       # 卡片上的「預估」是抱 20 天
LEARN_H = 20                      # 每天學的學法：學「抱 20 天」的漲跌排名
EVAL_TOP = 5                      # 假帳戶每種賣法有 5 格（同時抱前 5 名）
EVAL_COST = 0.0070                # 假帳戶一次買賣的成本（手續費＋稅＋零股價差）
MONTH_DAYS = 21                   # 一個月大約 21 個交易日
LIVE_MIN = 60                     # 上線後至少要有 60 個交易日的成績才會考慮換
TOUR_GAIN = 0.005                 # 換學法：十年歷史＋上線後合起來，準度要多 0.5 分以上
SWITCH_MARGIN = 0.002             # 換賣法：合起來每個月要多賺 0.2 個百分點以上
TOUR_DAYS = 40                    # 每天準度小圖畫最近幾個交易日
KEEP_HIST = 1500                  # 每個交易日的總資產留幾天（大約 6 年；金額走勢圖用）
IC_KEEP = 260                     # 每天的準度留大約一年
IC_AVG = 10                       # 每天準度小圖的粗線：最近幾個交易日的平均
IC_AVG_MIN = 5                    # 至少有幾天成績才畫粗線
RANK_KEEP = 25                    # 每天的名次留 25 天（等抱 20 天的答案）
LEARN_SCALE = 0.04 * math.sqrt(LEARN_H)      # 每天學的學法：排名差一個標準差 ≈ 抱 20 天多漲 18%（只是單位，不影響排名）
OLD_KEEP = 0.30                   # 舊模型挑的股票，新模型排在前 3 成才留著
GONE_DAYS = 20                    # 手上的股票連續 20 個交易日都沒有成交（可能下市）→ 用最後的價格結算
US_AVG = 200                      # 美股保險：S&P 500 跟最近 200 天的平均比
US_KEEP = 10                      # 查不到新的，最多沿用 10 天前的 S&P 500；再舊就當作不知道
US_READY = 8 * 60                 # 每個平日早上 8 點以後查一次（美股台北時間清晨 4 點收盤，冬天 5 點）
US_CLOSE = datetime.time(5, 10)   # 台北時間隔天 5:10 以後，那天的美股一定收盤了
SAFE_SHARE = 0.20                 # 跌停過的股票佔兩成以上 = 大盤一起崩；不到兩成 = 平常日子（只有它自己有問題）

STAGES = [(1000, "空地"), (2000, "打地基"), (5000, "蓋牆壁"), (10000, "蓋屋頂"),
          (20000, "裝門窗"), (50000, "小花園"), (100000, "搬進新家")]
STAGE_SHORT = ["1千", "2千", "5千", "1萬", "2萬", "5萬", "10萬"]

# 線索：(代號, 名稱, 哪一類, 說明)。順序要跟 house_model.json 一樣
FEATURES = [
    ("ndn20", "最近跌停過", "jump", "最近 20 個交易日跌停幾次（大盤一起崩的時候，跌停過的之後常反彈；平常日子只有它自己跌停的，安全規則一律不買）"),
    ("nup20", "最近漲停過", "jump", "最近 20 個交易日漲停幾次（飆過頭的股票之後比較差）"),
    ("beta", "跟大盤的連動", "market", "最近 60 天，大盤漲 1% 時它平均漲多少"),
    ("price", "股價高低", "place", "一股多少錢"),
    ("mom40", "40 天漲幅", "trend", "最近 40 個交易日漲了多少"),
    ("vwap60", "比平均成本高多少", "place", "收盤價比最近 60 天大家買進的平均價格高多少"),
    ("risk60", "60 天的波動", "calm", "最近 60 天，每天漲跌的幅度"),
    ("trend60", "漲得順不順", "trend", "最近 60 天的股價像不像一條往上的直線（研究：慢慢漲的比暴衝的更能延續）"),
    ("rng20", "每天高低差", "calm", "最近 20 天，每天最高價和最低價平均差多少"),
    ("low60", "離 60 天最低點多遠", "place", "現在比最近 60 天的最低價高多少"),
    ("on20", "隔夜跳空加起來", "night", "最近 20 天的開盤跳空加起來（台股研究：常常跳空開高的，之後比較弱）"),
    ("dhigh60", "幾天前創新高", "place", "最近 60 天的最高價是幾天前出現的"),
    ("volt20_60", "成交量變多還變少", "volume", "最近 20 天的平均成交量跟最近 60 天比"),
    ("mom60", "60 天漲幅", "trend", "最近 60 個交易日漲了多少"),
    ("idv60", "自己的波動", "calm", "扣掉大盤的影響以後，每天自己漲跌的幅度（研究：低波動的股票長期比較好）"),
    ("max60", "60 天最大單日漲幅", "jump", "最近 60 天漲最多的那一天漲多少（研究：暴漲過的「樂透股」之後比較差）"),
    ("risk20", "20 天的波動", "calm", "最近 20 天，每天漲跌的幅度"),
    ("mom10", "10 天漲幅", "trend", "最近 10 個交易日漲了多少"),
    ("mom60_20", "前兩個月的漲幅", "trend", "60 天前到 20 天前漲了多少（不看最近一個月）"),
    ("wvma20", "量價穩不穩", "volume", "最近 20 天的「漲跌 × 成交量」是平均的，還是集中在幾天爆出來"),
    ("amihud", "冷門程度", "volume", "成交 1 億元平均會讓股價動多少：越小代表越熱門、越好買賣"),
    ("cord20", "漲的時候量有沒有放大", "volume", "最近 20 天的漲跌跟成交量變化的關係（一窩蜂追高的，之後比較差）"),
    ("high60", "離 60 天最高點多遠", "place", "現在比最近 60 天的最高價低多少"),
    ("min20", "20 天最大單日跌幅", "jump", "最近 20 天跌最多的那一天跌多少"),
    ("mom60_5", "60 天漲幅（不含最近一週）", "trend", "60 天前到 5 天前漲了多少"),
    ("max", "20 天最大單日漲幅", "jump", "最近 20 天漲最多的那一天漲多少"),
    ("low20", "離 20 天最低點多遠", "place", "現在比最近 20 天的最低價高多少"),
    ("close5", "最近一週收高還收低", "place", "最近 5 天的收盤價在當天高低價之間的位置"),
    ("risk", "10 天的波動", "calm", "最近 10 天，每天漲跌的幅度"),
    ("limdn", "昨天跌停", "jump", "昨天是不是跌停"),
    # 下面 5 個看過去一年：只用以前 13 個月底的收盤價（long_clues）
    ("m12", "過去一年的漲幅", "year", "一年前的月底到上個月底漲了多少，不看這個月（漲太多和跌太多的，之後都比較差）"),
    ("m6", "過去半年的漲幅", "year", "半年前的月底到上個月底漲了多少，不看這個月"),
    ("sea", "去年這個時候的漲跌", "year", "去年同一段時間漲了多少（去年這時候大漲過的，之後比較差）"),
    ("vol12", "每個月的起伏", "year", "過去 12 個月，每個月的漲跌差多少（越穩的，之後越好）"),
    ("h52", "離一年最高點多遠", "year", "現在比過去一年的最高點低多少（越接近一年高點的，之後越強）"),
]
KEYS = [f[0] for f in FEATURES]
NAMES = {f[0]: f[1] for f in FEATURES}
FAMILY = {f[0]: f[2] for f in FEATURES}
DESC = {f[0]: f[3] for f in FEATURES}
FAMILIES = [("calm", "走得穩不穩（波動）"), ("jump", "有沒有暴漲暴跌過"), ("trend", "漲勢順不順"), ("volume", "成交熱不熱絡"),
            ("market", "跟大盤的連動"), ("place", "現在的位置"), ("night", "隔夜跳空"), ("year", "過去一年的走勢")]
# 公司成績（v1.48）：不放進模型裡訓練，直接換成名次加分（docs/HOUSE_FUND_RESEARCH.md 第七節「第六輪」）
FIRM = [
    ("ry1", "營收比去年同月", "sales", "最新一個月的營收，比去年同一個月多多少"),
    ("ry3", "三個月的營收", "sales", "最近三個月的營收加起來，比去年同期多多少"),
    ("racc", "成長有沒有加速", "sales", "最新一個月比去年同月多的比例，跟前三個月的平均比"),
    ("rhi", "營收創新高", "sales", "最新一個月的營收，跟過去 12 個月裡最高的那個月比"),
    ("rsue", "營收的驚喜", "sales", "最新一個月比去年同月多的比例，比它自己過去一年的步調好多少"),
    ("ep", "獲利 ÷ 股價", "cheap", "花 100 元買這支股票，公司一年幫你賺幾元（本益比倒過來看，越高越便宜）"),
    ("dy", "殖利率", "cheap", "花 100 元買這支股票，一年大約領多少現金股利"),
    ("bp", "淨值 ÷ 股價", "cheap", "花 100 元買這支股票，分到多少公司的淨值（股價淨值比倒過來看，越高越便宜）"),
]
FIRM_KEYS = [f[0] for f in FIRM]
FIRM_PARTS = ((0, 5), (5, 8))       # 營收 5 個、便宜程度 3 個，兩類各佔一半
NAMES.update({f[0]: f[1] for f in FIRM})
FAMILY.update({f[0]: f[2] for f in FIRM})
DESC.update({f[0]: f[3] for f in FIRM})
FIRM_FAMILIES = [("sales", "公司的營收"), ("cheap", "股價便不便宜")]
SQ12 = math.sqrt(12)                # 名次換成「平均 0、標準差 1」的分數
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


def months_before(day, n):
    """那天（或那個月）往前 n 個月：20261222 往前 1 個月 = 202611"""
    k = int(day[:4]) * 12 + int(day[4:6]) - 1 - n
    return f"{k // 12}{k % 12 + 1:02d}"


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


def http_bytes(url, referer=None, timeout=20):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) desktop-pet",
               "Accept": "application/json,text/plain,*/*"}
    if referer:
        headers["Referer"] = referer
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout, context=_twse_context()) as r:
        return r.read()


def http_json(url, referer=None, timeout=20):
    return json.loads(http_bytes(url, referer, timeout).decode("utf-8", "replace"))


HTTP = http_json
HTTP_FILE = http_bytes
SLEEP = time.sleep


def too_fast(err):
    """證交所說「查太快了」：回 307／403／429（內容是「因為安全性考量，您所執行的頁面無法呈現」）"""
    return isinstance(err, urllib.error.HTTPError) and err.code in (307, 403, 429)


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


def _first_price(text):
    for part in str(text or "").split("_"):
        v = num(part)
        if v and v > 0:
            return v
    return None


def parse_mis(js):
    """即時行情 → {"date": 'YYYYMMDD', "q": {代號: {price, open, prev, up, ...}}}
    z=成交價（沒有就用最佳買賣價的中間）、o=開盤、y=昨收（除權息那天是參考價）、u=漲停價、w=跌停價、d=日期"""
    q, date = {}, None
    for m in (js or {}).get("msgArray") or []:
        code = str(m.get("c", "")).strip()
        if not code:
            continue
        date = date or m.get("d")
        z = num(m.get("z"))
        bid, ask = _first_price(m.get("b")), _first_price(m.get("a"))
        price = z if z and z > 0 else ((bid + ask) / 2 if bid and ask else (bid or ask))
        q[code] = {"price": price, "open": num(m.get("o")), "prev": num(m.get("y")), "up": num(m.get("u")), "down": num(m.get("w")),
                   "bid": bid, "ask": ask, "name": m.get("n") or code, "time": m.get("t", "")}
    return {"date": date, "q": q}


def roc_date(text):
    """'115年12月23日' 或 '115/12/23' → '20261223'；看不懂回傳 None"""
    m = re.match(r"\s*(\d{2,3})[年/](\d{1,2})[月/](\d{1,2})", str(text or ""))
    return f"{int(m[1]) + 1911:04d}{int(m[2]):02d}{int(m[3]):02d}" if m else None


def parse_ex(js):
    """除權除息計算結果表 → {日期: {代號: [前一天收盤價, 參考價]}}（只留 4 位數的個股）；讀不到回傳 None。
    參考價用「減除股利參考價」（只扣配息配股，不含現金增資）"""
    if not isinstance(js, dict):
        return None
    if js.get("stat") != "OK":
        return {} if "沒有符合" in str(js.get("stat") or "") else None      # 這段時間沒有公司除權息
    fields, data = find_table(js, ("股票代號", "參考價"))
    if not fields:
        return None if js.get("data") else {}
    idt, ic = _col(fields, "資料日期", "日期"), _col(fields, "股票代號")
    ip, ir = _col(fields, "除權息前收盤價"), _col(fields, "減除股利參考價", "除權息參考價")
    if None in (idt, ic, ip, ir):
        return None
    out = {}
    for row in data:
        try:
            day, code, prev, ref = roc_date(row[idt]), str(row[ic]).strip(), num(row[ip]), num(row[ir])
        except (IndexError, TypeError):
            continue
        if day and len(code) == 4 and code.isdigit() and code[0] != "0" and prev and ref and 0 < ref <= prev:
            out.setdefault(day, {})[code] = [prev, ref]
    return out


def parse_cut(js):
    """減資、變更面額以後恢復買賣的參考價 → {恢復買賣那天: {代號: [停止買賣前的收盤價, 參考價]}}（只留 4 位數的個股）；讀不到回傳 None"""
    if not isinstance(js, dict):
        return None
    if js.get("stat") != "OK":
        return {} if "沒有符合" in str(js.get("stat") or "") else None
    fields, data = find_table(js, ("股票代號", "恢復買賣參考價"))
    if not fields:
        return None if js.get("data") else {}
    idt, ic, ip, ir = _col(fields, "恢復買賣日期"), _col(fields, "股票代號"), _col(fields, "停止買賣前收盤價格"), _col(fields, "恢復買賣參考價")
    if None in (idt, ic, ip, ir):
        return None
    out = {}
    for row in data:
        try:
            day, code, prev, ref = roc_date(row[idt]), str(row[ic]).strip(), num(row[ip]), num(row[ir])
        except (IndexError, TypeError):
            continue
        if day and len(code) == 4 and code.isdigit() and code[0] != "0" and prev and ref and prev > 0 and ref > 0:
            out.setdefault(day, {})[code] = [prev, ref]
    return out


# ---------------- 公司成績：每月營收（舊式 Excel：自己讀，不用另外安裝套件）和本益比 ----------------
def _rk(v):
    """Excel 的省空間數字：最低 2 個位元說明是不是整數、要不要除以 100"""
    x = float(struct.unpack("<i", struct.pack("<I", v & 0xFFFFFFFC))[0] >> 2) if v & 2 \
        else struct.unpack("<d", b"\0\0\0\0" + struct.pack("<I", v & 0xFFFFFFFC))[0]
    return x / 100 if v & 1 else x


def _sst(parts):
    """整本共用的字串表。太長會切成好幾段：一個字串可能被切成兩半，下一段的第一個位元組說明文字是 1 還是 2 個位元組"""
    k, p, out = 0, 8, []

    def take(n):
        nonlocal k, p
        got = b""
        while n:
            if p >= len(parts[k]):
                k, p = k + 1, 0
            part = parts[k][p:p + n]
            got, p, n = got + part, p + len(part), n - len(part)
        return got
    for _ in range(struct.unpack_from("<I", parts[0], 4)[0]):
        n, flag = struct.unpack("<HB", take(3))
        extra = struct.unpack("<H", take(2))[0] * 4 if flag & 8 else 0
        extra += struct.unpack("<I", take(4))[0] if flag & 4 else 0
        size, text = 1 + (flag & 1), ""
        while n:
            if p >= len(parts[k]):
                k, p = k + 1, 1
                size = 1 + (parts[k][0] & 1)
            m = min(n, (len(parts[k]) - p) // size)
            if not m:
                raise ValueError("字串表看不懂")
            text += parts[k][p:p + m * size].decode("utf-16-le" if size == 2 else "latin-1")
            p, n = p + m * size, n - m
        take(extra)
        out.append(text)
    return out


def xls_cells(b):
    """舊式 Excel（.xls）第一張表的文字和數字 → {(第幾列, 第幾欄): 值}，都從 0 開始"""
    if b[:8] != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        raise ValueError("不是 .xls 檔")
    size = 1 << struct.unpack_from("<H", b, 30)[0]
    n_fat, first_dir = struct.unpack_from("<I", b, 44)[0], struct.unpack_from("<I", b, 48)[0]
    sector = lambda i: b[(i + 1) * size:(i + 2) * size]
    fat = [x for i in struct.unpack_from(f"<{min(n_fat, 109)}I", b, 76) for x in struct.unpack(f"<{size // 4}I", sector(i))]

    def chain(i):                                          # 檔案內容切成一塊一塊，照順序接起來
        out = []
        while i < 0xFFFFFFFA and len(out) <= len(fat):
            out.append(sector(i))
            i = fat[i]
        return b"".join(out)
    folder, book = chain(first_dir), b""
    for p in range(0, len(folder) - 127, 128):
        if folder[p:p + 64].decode("utf-16-le", "replace").split("\0")[0] == "Workbook":
            start, n = struct.unpack_from("<II", folder, p + 116)
            book = chain(start)[:n]
    recs, p = [], 0
    while p + 4 <= len(book):
        kind, n = struct.unpack_from("<HH", book, p)
        recs.append((kind, book[p + 4:p + 4 + n]))
        p += 4 + n
    words, out, depth, part = [], {}, 0, 0
    for i, (kind, r) in enumerate(recs):
        if kind == 0x0809:                                 # 一段的開始：第 1 段是整本共用的，第 2 段是第一張表
            depth += 1
            part += depth == 1
        elif kind == 0x000A:
            depth -= 1
        elif kind == 0x00FC:
            j = i + 1
            while j < len(recs) and recs[j][0] == 0x003C:
                j += 1
            words = _sst([x for _, x in recs[i:j]])
        elif part == 2 and depth == 1 and kind in (0x00FD, 0x0203, 0x027E, 0x00BD, 0x0006):
            y, x = struct.unpack_from("<HH", r)
            if kind == 0x00FD:
                out[y, x] = words[struct.unpack_from("<I", r, 6)[0]]
            elif kind == 0x027E:
                out[y, x] = _rk(struct.unpack_from("<I", r, 6)[0])
            elif kind == 0x00BD:                           # 同一列連續好幾格
                for j in range((len(r) - 6) // 6):
                    out[y, x + j] = _rk(struct.unpack_from("<I", r, 6 + j * 6)[0])
            elif kind == 0x0203 or r[12:14] != b"\xff\xff":  # 數字，或結果是數字的公式
                out[y, x] = struct.unpack_from("<d", r, 6)[0]
    if not out:
        raise ValueError("找不到表格")
    return out


def parse_revenue(data):
    """證交所「上市公司每月營業收入彙總表」（壓縮檔，裡面一個 .xls）→ ("202611", {代號: [這個月, 去年同月]})，單位千元"""
    if data[:2] != b"PK":                                          # 還沒公布的月份，證交所回的是「找不到」的網頁
        raise ValueError("還沒有這個月的營收檔")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        info = z.infolist()[0]
        if info.file_size > 5_000_000:
            raise ValueError("營收檔太大")
        cells = xls_cells(z.read(info))
    ym, out = None, {}
    for (y, x), v in sorted(cells.items()):
        if x == 0 and isinstance(v, float) and ym is None and 30000 < v < 90000:                    # 表頭的日期：1899/12/30 以後的第幾天
            ym = (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(v))).strftime("%Y%m")
        m = re.match(r"\s*([1-9]\d{3})(\s|$)", v) if x == 0 and isinstance(v, str) else None
        if m:
            now, ago = cells.get((y, 2)), cells.get((y, 4))
            if isinstance(now, float) and isinstance(ago, float):
                out[m[1]] = [round(now), round(ago)]
    if not ym or len(out) < 100:
        raise ValueError("營收表看不懂")
    return ym, out


def rev_month(day):
    """day 那天收盤以後，最新可以用哪個月的營收（隔月 18 日起用新的月份）"""
    return months_before(day, 1 if int(day[6:8]) >= REV_DAY else 2)


def parse_value(js):
    """證交所的本益比、殖利率、股價淨值比 → {代號: [獲利÷股價, 殖利率（%）, 淨值÷股價]}；虧錢的公司獲利÷股價 = 0，淨值不知道 = None"""
    f, rows = find_table(js, ("證券代號", "本益比", "淨值比"))
    if not rows:
        return {}
    c, pe, dy, pb = _col(f, "證券代號"), _col(f, "本益比"), _col(f, "殖利率(%)", "殖利率"), _col(f, "股價淨值比")
    out = {}
    for r in rows:
        a, b, d = num(r[pe]), num(r[dy]), num(r[pb])
        out[str(r[c]).strip()] = [round(1 / a, 6) if a and a > 0 else 0.0, b or 0.0, round(1 / d, 6) if d and d > 0 else None]
    return out


def revenue_clues(rows):
    """一家公司這個月和以前 12 個月的 [營收, 去年同月]（新 → 舊，沒有 = (0, 0)）→ 5 個營收線索（算不出來 = None）"""
    y = [clip(math.log(a / b), -1.5, 1.5) if a > 0 and b > 0 else None for a, b in rows]           # 每個月比去年同月多多少
    last3, past, r = [v for v in y[1:4] if v is not None], [v for v in y[1:] if v is not None], [y[0]] + [None] * 4
    if None not in y[:3]:
        r[1] = clip(math.log(sum(a for a, _ in rows[:3]) / sum(b for _, b in rows[:3])), -1.5, 1.5)
    if y[0] is not None and last3:
        r[2] = y[0] - sum(last3) / len(last3)
    if len(past) >= 8:
        if rows[0][0] > 0:
            r[3] = clip(math.log(rows[0][0] / max(a for a, _ in rows[1:])), -1.5, 1.5)
        if y[0] is not None:
            m = sum(past) / len(past)
            r[4] = clip((y[0] - m) / (math.sqrt(sum((v - m) ** 2 for v in past) / len(past)) + 0.02), -5, 5)
    return r


# ---------------- 全市場資料（存在電腦裡）----------------
def morning_of(D):
    """D 那天台北時間清晨 5:10：前一天晚上的美股已經收盤"""
    return datetime.datetime.combine(to_date(D), US_CLOSE, TW_TZ)


def parse_sp500(js, now):
    """Yahoo Finance 的日線 → {美國日期: S&P 500 收盤價}（還沒收盤的那一天不算）；看不懂回傳 {}"""
    res = (((js or {}).get("chart") or {}).get("result") or [{}])[0]
    off = int((res.get("meta") or {}).get("gmtoffset", -5 * 3600))
    px = ((res.get("indicators") or {}).get("quote") or [{}])[0].get("close") or []
    out = {}
    for t, c in zip(res.get("timestamp") or [], px):
        day = (datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=t + off)).date()
        if c and now >= morning_of(ymd(day + datetime.timedelta(days=1))):
            out[ymd(day)] = round(float(c), 2)
    return out


def us_text(us):
    """美股保險現在看到什麼（白話）；us = us_known() 的結果，{} = 查不到"""
    if not us:
        return "查不到 S&P 500，照平常買"
    gap = us["close"] / us["avg"] - 1
    return (f"S&P 500 {mmdd(us['date'])} 收 {us['close']:,.0f}，比最近 {US_AVG} 天的平均 {us['avg']:,.0f} "
            f"{'低' if us['below'] else '高'} {abs(gap) * 100:.1f}%，{'先不買新的' if us['below'] else '可以買'}")


class Market:
    def __init__(self, data=None):
        d = data if isinstance(data, dict) and data.get("v") == 1 else {}
        self.d = {"v": 1, "days": d.get("days") or {}, "closed": d.get("closed") or [],
                  "names": d.get("names") or {}, "tries": d.get("tries") or {},
                  "ex": d.get("ex") or {}, "ex_from": d.get("ex_from") or "", "ex_upto": d.get("ex_upto") or "",   # 除權除息表（從哪天查到哪天）
                  "cut": d.get("cut") or {}, "cut_from": d.get("cut_from") or "", "cut_upto": d.get("cut_upto") or "",      # 減資
                  "par": d.get("par") or {}, "par_from": d.get("par_from") or "", "par_upto": d.get("par_upto") or "",      # 變更面額
                  "months": d.get("months") or {},                                                                 # 以前的月底 {年月: [日期, {代號: 收盤價}]}
                  "rev": d.get("rev") or {},                                                                       # 每月營收 {年月: {代號: [這個月, 去年同月]}}，千元
                  "val": d.get("val") or {},                                                                       # 月底的 {日期: {代號: [獲利÷股價, 殖利率, 淨值÷股價]}}
                  "us": d.get("us") or {"close": {}, "at": 0},                                                     # 美股保險：{美國日期: S&P 500 收盤價}、什麼時候查的
                  "pace": d.get("pace") or {"gap": REQUEST_GAP, "until": 0, "hits": 0, "ok": 0}}
        for x in self.d["days"].values():
            x.pop("i", None)                              # v1.36 以前存的三大法人：新模型不用了
        self.sales = {}                                   # 算過的營收線索（不存檔）

    @property
    def days(self):
        return self.d["days"]

    @property
    def ex(self):
        return self.d["ex"]

    def dates(self):
        return sorted(self.days)

    def closed(self):
        return set(self.d["closed"])

    def name(self, code):
        return self.d["names"].get(code, code)

    def row(self, date, code):
        return (self.days.get(date) or {}).get("s", {}).get(code)

    def add_day(self, date, parsed):
        self.days[date] = {"s": parsed["s"], "idx": parsed.get("idx")}
        self.d["names"].update(parsed.get("names") or {})
        if date in self.d["closed"]:
            self.d["closed"].remove(date)

    def add_ex(self, table, start, end):
        """start～end 的除權除息表（跟原本的接起來；接不起來就從 start 重新算）"""
        for day, rows in table.items():
            self.ex.setdefault(day, {}).update(rows)
        joined = self.d["ex_upto"] and start <= self.d["ex_upto"] and end >= self.d["ex_from"]
        self.d["ex_from"] = min(start, self.d["ex_from"]) if joined else start
        self.d["ex_upto"] = max(end, self.d["ex_upto"]) if joined else end

    def set_cuts(self, kind, table, start, end):
        """減資（cut）、變更面額（par）：一年只有幾十筆，每次都整段重查，直接換掉"""
        self.d[kind], self.d[kind + "_from"], self.d[kind + "_upto"] = table, start, end

    def month_end(self, ym):
        """ym 那個月最後一個交易日 → (日期, {代號: 收盤價})；還沒有那天的資料 → (要去查哪一天, None)"""
        if ym in self.d["months"]:
            return tuple(self.d["months"][ym])
        d = to_date(months_before(ym, -1) + "01")
        while True:                                       # 從那個月最後一個平日往回找：休市的跳過
            d = prev_weekday(d)
            s = ymd(d)
            if s[:6] != ym:
                return "", None
            x = self.days.get(s)
            if x:
                return s, {c: r[3] for c, r in x["s"].items()}
            if s not in self.d["closed"]:
                return s, None

    def add_month(self, day, parsed):
        """很久以前的月底：只留收盤價"""
        self.d["months"][day[:6]] = [day, {c: r[3] for c, r in parsed["s"].items()}]

    def past(self, P):
        """P 那天的收盤價，比以前第 1～13 個月底高多少（對數；中間的配息、配股、減資、換面額都換算好）→ {代號: 13 個數字}。
        那個月底沒有成交、還沒上市、或那天的資料沒抓到 = None"""
        ends = [self.month_end(months_before(P, k)) for k in range(1, MONTHS_BACK + 1)]
        first, events = min((day for day, px in ends if px), default="9"), {}
        for k in ("ex", "cut", "par"):
            for E, rows in self.d[k].items():
                if first < E <= P:
                    for c, (a, b) in rows.items():
                        events.setdefault(c, []).append((E, math.log(a / b)))
        out = {}
        for c, r in self.days[P]["s"].items():
            now, todo, g = math.log(r[3]), sorted(events.get(c, ())), []
            for day, px in ends:
                old = px.get(c) if px else None
                while old and todo and todo[-1][0] > day:
                    now += todo.pop()[1]                                # 那個月底以後的配息、減資
                g.append(now - math.log(old) if old else None)
            out[c] = g
        return out

    def add_revenue(self, ym, table):
        self.d["rev"][ym] = table
        self.sales = {}

    def firm(self, P):
        """P 那天收盤以後知道的公司成績 → {代號: 8 個線索（照 FIRM 的順序，不知道 = None）}。
        營收：18 日起用上個月的（還沒抓到就先用再前一個月的）；本益比那張表：用上個月底的"""
        new, rev = rev_month(P), self.d["rev"]
        ym = next((m for m in (new, months_before(new, 1)) if m in rev), "")
        if ym not in self.sales:
            months = [rev.get(months_before(ym, n)) or {} for n in range(REV_BACK + 1)] if ym else [{}]
            self.sales[ym] = {c: revenue_clues([m.get(c) or (0, 0) for m in months]) for c in months[0]}
        day = max((x for x in self.d["val"] if x[:6] < P[:6] and x[:6] >= months_before(P, 2)), default="")
        val, sales = self.d["val"].get(day) or {}, self.sales[ym]
        return {c: sales.get(c, [None] * 5) + val.get(c, [None] * 3) for c in set(sales) | set(val)}

    def dividend(self, code, after, upto):
        """after 那天收盤還抱著、upto 那天（含）以前除權息：每 1 股一共配多少錢（配股照當時的股價換成錢）"""
        return sum(self.ex[E][code][0] - self.ex[E][code][1] for E in list(self.ex) if after < E <= upto and code in self.ex[E])      # list：畫面在問的時候，背景可能正在存新的

    # ---- 查詢速度：被證交所擋就停一下、放慢；一直很順再慢慢加快 ----
    def slow_down(self, ts):
        p = self.d["pace"]
        p["hits"] += 1
        p["ok"] = 0
        p["gap"] = round(min(GAP_MAX, max(REQUEST_GAP, p["gap"]) * 1.5), 1)
        p["until"] = ts + min(BLOCK_WAIT * 2 ** (p["hits"] - 1), 40 * 60)
        return p

    def went_ok(self):
        p = self.d["pace"]
        p["hits"] = 0
        p["ok"] += 1
        if p["ok"] >= SPEED_UP_AFTER:
            p["ok"], p["gap"] = 0, round(max(REQUEST_GAP, p["gap"] * 0.85), 1)

    def mark_closed(self, date):
        if date not in self.d["closed"] and date not in self.days:
            self.d["closed"].append(date)
            self.d["closed"].sort()

    def trim(self):
        ds = self.dates()
        for ym in sorted({s[:6] for s in ds})[:-1]:         # 每天的資料清掉以前，先把月底的收盤價記下來
            day, px = self.month_end(ym)
            if px and ym not in self.d["months"]:
                self.d["months"][ym] = [day, px]
        for old in ds[:-KEEP_DAYS]:
            del self.days[old]
        ds = self.dates()
        if ds:
            cut = ymd(to_date(ds[-1]) - datetime.timedelta(days=OLD_KEEP_DAYS))
            self.d["closed"] = [c for c in self.d["closed"] if c >= cut]
            self.d["months"] = {ym: x for ym, x in self.d["months"].items() if x[0] >= cut}
            for old in [E for E in self.ex if E < cut]:
                del self.ex[old]
            self.d["ex_from"] = max(self.d["ex_from"], cut) if self.d["ex_from"] else ""
        for k, n in (("rev", REV_KEEP), ("val", REV_KEEP)):
            for old in sorted(self.d[k])[:-n]:
                del self.d[k][old]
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
def est_open_price(row):
    """電腦沒開時估 10:00 的價格：開盤價和當天均價的中間"""
    return (row[0] + row[5] / row[4]) / 2 if row and row[4] else None


def est_noon_price(row):
    """電腦沒開時估 11:00 的價格：當天均價（成交金額 ÷ 成交股數）"""
    return row[5] / row[4] if row and row[4] else None


def day_moves(mk, dates, i):
    """第 i 天每支股票的 (漲跌, 開盤跳空, 參考價)。除權息那天跟證交所公布的參考價比，配息不會變成假的下跌；
    漲跌超過 11.5% 不是正常漲跌（減資、分割、剛上市）→ None"""
    prev = mk.days[dates[i - 1]]["s"] if i > 0 else {}
    ex = mk.ex.get(dates[i]) or {}
    out = {}
    for code, r in mk.days[dates[i]]["s"].items():
        c, chg = r[3], r[6]
        if code in ex:
            ref = ex[code][1]
        elif chg is not None and c - chg > 0:
            ref = c - chg
        else:
            ref = prev[code][3] if code in prev else None
        if not ref:
            out[code] = (None, None, None)
            continue
        q, g = c / ref - 1, r[0] / ref - 1
        out[code] = (q if abs(q) <= MOVE_MAX else None, g if abs(g) <= MOVE_MAX else None, ref)
    return out


def _sd(xs):
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def _cor(xs, ys):
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    a, b = [x - mx for x in xs], [y - my for y in ys]
    return sum(map(mul, a, b)) / math.sqrt(sum(map(mul, a, a)) * sum(map(mul, b, b)) + 1e-18)


def long_clues(f, g, part, near):
    """5 個看過去一年的線索，加進 f。g = 現在比以前第 1～13 個月底高多少（對數、含息；不知道 = None）、
    part = 這個月過了多少（0～1）、near = 現在比最近 60 天的最高價高多少（0 或負的）"""
    a, b = g[0], g[11]                                     # 上個月底、一年前的月底
    if a is not None and b is not None:
        f["m12"] = b - a
        if g[5] is not None:
            f["m6"] = g[5] - a
    if None not in g[10:]:                                 # 去年接下來這一個月的漲跌：月初看去年的同一個月，越到月底越看去年的下一個月
        f["sea"] = (1 - part) * (g[12] - b) + part * (b - g[10])
    if None not in g[:12]:
        f["h52"] = min(near, min(g[:12]))
    if None not in g:
        m = [y - x for x, y in zip(g, g[1:])]              # 過去 12 個月，每個月漲跌多少
        mean = sum(m) / 12
        f["vol12"] = math.sqrt(sum((x - mean) ** 2 for x in m) / 12)


def clues(rows, mv, tx, g=(None,) * MONTHS_BACK, part=0.0):
    """一支股票最近 61 天的資料（舊 → 新，沒有成交的日子是 None）→ 35 個線索（照 KEYS 的順序，算不出來 = None）。
    mv = 每天的 (漲跌, 開盤跳空, 參考價)、tx = 最近 60 天大盤的漲跌。第 60 格是最新的一天；g、part 見 long_clues"""
    log = math.log
    r = [m[0] for m in mv]
    lc, acc = [], 0.0                                      # 還原股價（對數）：每天的漲跌加起來
    for q in r:
        acc += math.log1p(q) if q is not None else 0.0
        lc.append(acc)
    now, c = lc[60], rows[60][3]
    d20, d60 = rows[41:], rows[1:]
    r20, r60, gap20 = r[41:], r[1:], [m[1] for m in mv[41:]]
    ok20, ok60, w60 = None not in r20, None not in r60, None not in d60
    f = {}

    def mom(a, b):                                         # 第 a 天比第 b 天高多少
        return lc[a] - lc[b] if rows[a] is not None and rows[b] is not None else None
    f["mom10"], f["mom40"], f["mom60"] = mom(60, 50), mom(60, 20), mom(60, 0)
    f["mom60_5"], f["mom60_20"] = mom(55, 0), mom(40, 0)
    hi = [lc[i] + log(x[1] / x[3]) if x else None for i, x in enumerate(rows)]
    lo = [lc[i] + log(x[2] / x[3]) if x else None for i, x in enumerate(rows)]
    f["low20"] = now - min(lo[41:])
    top, at = -9e9, 0
    for i in range(1, 61):
        if hi[i] is not None and hi[i] > top + 1e-9:
            top, at = hi[i], i - 1
    f["dhigh60"] = 59 - at
    v20 = sum(x[4] for x in d20)
    if w60:
        v60 = sum(x[4] for x in d60)
        f["high60"], f["low60"] = now - max(hi[1:]), now - min(lo[1:])
        f["volt20_60"] = log((v20 / 20) / (v60 / 60))
        f["vwap60"] = log(c) - log(sum(x[5] for x in d60) / v60)
        f["trend60"] = _cor(lc[1:], range(60))
    am = [abs(q) / (x[5] / 1e8) for q, x in zip(r20, d20) if q is not None]
    f["amihud"] = log(sum(am) / len(am) + 1e-6) if am else None
    f["rng20"] = sum(log(x[1] / x[2]) for x in d20) / 20
    f["on20"] = sum(gap20) if None not in gap20 else None
    f["close5"] = sum((x[3] - x[2]) / (x[1] - x[2]) if x[1] > x[2] else 0.5 for x in rows[56:]) / 5
    f["price"] = log(c)
    f["nup20"] = sum(1 for q in r20 if q is not None and q >= LIMIT)
    f["ndn20"] = sum(1 for q in r20 if q is not None and q <= -LIMIT)
    f["limdn"] = 1 if r[60] is not None and r[60] <= -LIMIT else 0
    if None not in r[51:]:
        f["risk"] = _sd(r[51:])
    if ok20:
        f["risk20"], f["max"], f["min20"] = _sd(r20), max(r20), min(r20)
        f["cord20"] = _cor(r20, [log(rows[i][4] / rows[i - 1][4]) for i in range(41, 61)])
        w = [abs(q) * x[4] for q, x in zip(r20, d20)]
        m = sum(w) / 20
        f["wvma20"] = math.sqrt(sum((x - m) ** 2 for x in w) / 20) / m if m > 0 else None
    if ok60:
        f["risk60"], f["max60"] = _sd(r60), max(r60)
        mt, mr = sum(tx) / 60, sum(r60) / 60
        a, b = [x - mr for x in r60], [x - mt for x in tx]
        va = sum(map(mul, b, b)) / 60
        if va > 0:
            f["beta"] = sum(map(mul, a, b)) / 60 / va
            f["idv60"] = math.sqrt(max(sum(map(mul, a, a)) / 60 - f["beta"] ** 2 * va, 0.0))
    long_clues(f, g, part, now - max(x for x in hi[1:] if x is not None))
    return [f.get(k) for k in KEYS]


def clue_table(mk, dates, p, moves):
    """用到第 p 天（含）為止的資料 → {代號: 35 個線索}。
    只看收盤 10 元以上、成交 500 張以上、最近 21 天每天都有成交的股票；moves(i) = 第 i 天的 day_moves"""
    if p < HISTORY_NEED - 1:
        return {}
    span = range(p - HISTORY_NEED + 1, p + 1)
    days, mv = [mk.days[dates[i]]["s"] for i in span], [moves(i) for i in span]
    idx = [mk.days[dates[i]].get("idx") for i in span]
    tx = [b / a - 1 if a and b else 0.0 for a, b in zip(idx, idx[1:])]
    out, none, past = {}, (None, None, None), mk.past(dates[p])
    part = min(sum(dates[i][:6] == dates[p][:6] for i in span) / MONTH_DAYS, 1.0)       # 這個月過了幾個交易日（一個月大約 21 天）
    for code in sorted(days[-1]):
        x = days[-1][code]
        if x[3] < MIN_PRICE or x[4] < MIN_VOLUME:
            continue
        rows = [d.get(code) for d in days]
        if None in rows[-RECENT_NEED:]:
            continue
        out[code] = clues(rows, [m.get(code, none) for m in mv], tx, past[code], part)
    return out


def rank(xs):
    """排名（從 0 開始，同分取平均名次）"""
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


def rank_scores(table, width=len(KEYS)):
    """每個線索換成當天在所有股票裡的名次分數（-1.73 最小～+1.73 最大，平均 0）；算不出來的 = 0（中間）"""
    codes = list(table)
    X = {c: [0.0] * width for c in codes}
    for k in range(width):
        have = [c for c in codes if table[c][k] is not None]
        if len(have) >= RANK_MIN:
            for c, q in zip(have, rank([table[c][k] for c in have])):
                X[c][k] = (q / (len(have) - 1) - 0.5) * SQ12
    return X


def firm_scores(table):
    """公司成績的分數。table = {代號: 8 個線索}。營收 5 個、便宜程度 3 個的名次分數各自平均、換成標準差 1，加起來再換成標準差 1
    → ({代號: 分數}, {代號: 每個線索加減多少})；都不知道的公司 = 中間（0 分左右）"""
    codes, X = list(table), rank_scores(table, len(FIRM))
    if not codes:
        return {}, {}
    parts, unit = [], []
    for a, b in FIRM_PARTS:
        m = [sum(X[c][a:b]) / (b - a) for c in codes]
        parts.append(zscore(m))
        unit += [1 / (b - a) / (spread(m) or 1e9)] * (b - a)
    both = [x + y for x, y in zip(*parts)]
    sd = spread(both) or 1e9
    return dict(zip(codes, zscore(both))), {c: [x * u / sd for x, u in zip(X[c], unit)] for c in codes}


def rank_ic(pred, real):
    """預測準度：預測的排名跟真正漲跌的排名有多像（-1～1，0 = 跟亂猜一樣）"""
    if len(pred) < 10:
        return None
    return corr(rank(pred), rank(real))


def reason_text(k, v):
    """一個線索的白話說明（v = 這支股票的數字，不是排名）"""
    pct = f"{abs(v) * 100:.1f}%"
    up = "漲" if v >= 0 else "跌"
    if k == "ndn20":
        return f"最近一個月跌停過 {v:.0f} 次（大盤一起崩完以後常常反彈）" if v else "最近一個月沒有跌停過"
    if k == "nup20":
        return f"最近一個月漲停過 {v:.0f} 次" if v else "最近一個月沒有漲停過（沒有飆過頭）"
    if k == "beta":
        return f"跟著大盤動：大盤漲 1% 時，它平均{up} {abs(v):.1f}%"
    if k == "price":
        return f"股價大約 {math.exp(v):,.0f} 元"
    if k in ("mom10", "mom40", "mom60"):
        return f"最近 {k[3:]} 天{up}了 {abs(math.expm1(v)) * 100:.1f}%"
    if k == "mom60_20":
        return f"前兩個月（不看最近一個月）{up}了 {abs(math.expm1(v)) * 100:.1f}%"
    if k == "mom60_5":
        return f"最近 60 天（不看最近一週）{up}了 {abs(math.expm1(v)) * 100:.1f}%"
    if k == "vwap60":
        return f"比最近 60 天大家買進的平均價{'高' if v >= 0 else '低'} {abs(math.expm1(v)) * 100:.1f}%"
    if k in ("risk", "risk20", "risk60"):
        return f"最近 {k[4:] or 10} 天，每天大約漲跌 {pct}"
    if k == "idv60":
        return (f"走得穩：扣掉大盤的影響，自己每天只漲跌大約 {pct}" if v < 0.02 else f"扣掉大盤的影響，自己每天還是漲跌大約 {pct}")
    if k == "rng20":
        gap = f"{abs(math.expm1(v)) * 100:.1f}%"
        return f"走得穩：每天最高價和最低價平均只差 {gap}" if v < 0.03 else f"每天最高價和最低價平均差 {gap}"
    if k == "trend60":
        return "最近 60 天慢慢往上走，走勢很順" if v > 0.5 else "最近 60 天沒有明顯往上" if v > -0.5 else "最近 60 天一路往下"
    if k == "low60" or k == "low20":
        return f"離最近 {k[3:]} 天的最低點 {abs(math.expm1(v)) * 100:.1f}%"
    if k == "high60":
        gap = f"{abs(math.expm1(v)) * 100:.1f}%"
        return f"離最近 60 天的最高點只差 {gap}" if v > -0.05 else f"比最近 60 天的最高點低 {gap}"
    if k == "dhigh60":
        return "昨天剛創 60 天新高" if v == 0 else f"{v + 1:.0f} 天前創 60 天新高"
    if k == "on20":
        return f"沒有被追高：最近一個月的開盤跳空加起來 {v * 100:+.1f}%" if v < 0.03 else f"最近一個月的開盤跳空加起來 {v * 100:+.1f}%"
    if k == "volt20_60":
        return f"最近一個月的成交量比之前{'多' if v >= 0 else '少'} {abs(math.expm1(v)) * 100:.0f}%"
    if k in ("max60", "max"):
        return f"{'60' if k == 'max60' else '20'} 天裡單日最多漲 {pct}" + ("（沒有暴漲過）" if v < 0.05 else "")
    if k == "min20":
        return f"20 天裡單日最多跌 {pct}"
    if k == "wvma20":
        return "每天的漲跌和成交量很平均，沒有突然爆量" if v < 1 else "最近有幾天突然爆量"
    if k == "amihud":
        return f"成交熱絡、好買好賣：每成交 1 億元，股價平均只動 {math.exp(v) * 100:.2f}%" if math.exp(v) < 0.02 else f"成交比較冷清：每成交 1 億元，股價平均動 {math.exp(v) * 100:.1f}%"
    if k == "cord20":
        return "漲的時候成交量沒有跟著暴增（不是一窩蜂）" if v < 0.2 else "漲的時候成交量也變大"
    if k == "close5":
        return f"最近一週平均收在當天高低價之間的 {v * 100:.0f}% 位置"
    if k == "limdn":
        return "昨天跌停" if v else "昨天沒有跌停"
    if k in ("m12", "m6"):
        return f"過去{'一年' if k == 'm12' else '半年'}（不看這個月）{up}了 {abs(math.expm1(v)) * 100:.0f}%"
    if k == "sea":
        return f"去年這個時候{up}了 {abs(math.expm1(v)) * 100:.0f}%"
    if k == "vol12":
        return f"過去一年，每個月的漲跌大約差 {v * 100:.0f}%"
    if k == "h52":
        return "就在過去一年的最高點附近" if v > -0.02 else f"比過去一年的最高點低 {abs(math.expm1(v)) * 100:.0f}%"
    if k in ("ry1", "ry3"):
        when, ago = ("最新一個月", "去年同月") if k == "ry1" else ("最近三個月", "去年同期")
        return f"{when}的營收比{ago}{'多' if v >= 0 else '少'} {abs(math.expm1(v)) * 100:.0f}%"
    if k == "racc":
        return "營收成長變快了" if v > 0.02 else "營收成長變慢了" if v < -0.02 else "營收成長的速度跟前三個月差不多"
    if k == "rhi":
        return "最新一個月的營收是一年來最高的" if v > 0 else f"最新一個月的營收比一年內最高的月份少 {abs(math.expm1(v)) * 100:.0f}%"
    if k == "rsue":
        return "最新一個月的營收比平常的步調好很多" if v > 1 else "最新一個月的營收比平常的步調差很多" if v < -1 else "最新一個月的營收跟平常的步調差不多"
    if k == "ep":
        return f"本益比大約 {1 / v:,.0f} 倍（花 100 元買，公司一年幫你賺 {v * 100:.1f} 元）" if v > 0 else "公司最近一年是虧錢的"
    if k == "dy":
        return f"殖利率 {v:.1f}%（花 100 元買，去年領 {v:.1f} 元現金股利）" if v > 0 else "去年沒有配現金股利"
    if k == "bp":
        return f"股價是公司淨值的 {1 / v:.1f} 倍" if v > 0 else "不知道公司的淨值"
    return NAMES.get(k, k)


# ---------------- 離線訓練好的模型（house_model.json）----------------
_MODEL_CACHE = {}


def model_data():
    """樹、神經網路、每天學的起點、十年成績。檔案不見或版本不對回傳 None"""
    path = str(MODEL_PATH)
    if path not in _MODEL_CACHE:
        js = _read_json(path)
        ok = isinstance(js, dict) and js.get("v") == MODEL_V and js.get("keys") == KEYS and js.get("trees") and js.get("nets")
        _MODEL_CACHE[path] = js if ok else None
    return _MODEL_CACHE[path]


def evidence():
    return (model_data() or {}).get("evidence") or {}


def old_exam():
    """現在的模型拿去考它沒學過的年份（2006～2014 年，docs/HOUSE_FUND_RESEARCH.md 第六節）。換了新模型、還沒重考就是 {}"""
    return evidence().get("old") or {}


def us_exam():
    """美股保險用以前的股價模擬的成績（docs/HOUSE_FUND_RESEARCH.md 第七節）。換了新模型、還沒重算就是 {}"""
    return evidence().get("us") or {}


def tree_score(trees, x):
    """每棵樹的分數加起來；x = 35 個線索的名次分數。樹 = [第幾個線索, 切點, 平均, 小於等於走這邊, 大於走這邊] 或一個數字"""
    s = 0.0
    for n in trees:
        while type(n) is list:
            n = n[3] if x[n[0]] <= n[1] else n[4]
        s += n
    return s


def tree_why(trees, x):
    """每個線索讓分數加減多少（走到下一層平均變多少，就算在那一層看的線索上）"""
    out = [0.0] * len(x)
    for n in trees:
        v = n[2] if type(n) is list else n
        while type(n) is list:
            nxt = n[3] if x[n[0]] <= n[1] else n[4]
            w = nxt[2] if type(nxt) is list else nxt
            out[n[0]] += w - v
            n, v = nxt, w
    return out


def net_score(net, x):
    """小型神經網路的分數：35 個線索 → 32 格 → 16 格 → 1 個分數。每一格 = 上一層乘上比重加起來，小於 0 的當成 0。
    net = 每一層的 [每一格的比重, 每一格的起點]"""
    for rows, base in net[:-1]:
        x = [v if v > 0 else 0.0 for v in [sum(map(mul, w, x)) + b for w, b in zip(rows, base)]]
    rows, base = net[-1]
    return sum(map(mul, rows[0], x)) + base[0]


def net_why(net, x):
    """每個線索讓神經網路的分數加減多少：從「每個線索都普通」（全部 0）分 NET_STEPS 步走到 x，
    把每一步「這個線索多一點，分數變多少」平均起來（全部加起來 = 比普通的股票多幾分）"""
    total = [0.0] * len(x)
    for s in range(NET_STEPS):
        t, on = (s + 0.5) / NET_STEPS, []
        v = [a * t for a in x]
        for rows, base in net[:-1]:
            v = [sum(map(mul, w, v)) + b for w, b in zip(rows, base)]
            on.append([a > 0 for a in v])
            v = [a if a > 0 else 0.0 for a in v]
        g = net[-1][0][0]                                 # 從分數往回推，每一格多一點分數變多少
        for (rows, _), live in zip(reversed(net[:-1]), reversed(on)):
            use = [(q, w) for q, w, ok in zip(g, rows, live) if ok]
            g = [sum(q * w[k] for q, w in use) for k in range(len(rows[0]))]
        total = [a + b for a, b in zip(total, g)]
    return [a * b / NET_STEPS for a, b in zip(total, x)]


def rank_gain(r, h=PRED_H, exam=None):
    """過去十年（或 exam 那次考試），排第 r 名的股票抱 h 天平均漲幾 %、賺錢的機率 → (平均, 機率)；沒有資料回傳 (None, None)"""
    t = ((evidence() if exam is None else exam).get("ranks") or {}).get(str(h))
    if not t or not r:
        return None, None
    i = next((i for i, top in enumerate(t["to"]) if r <= top), len(t["to"]) - 1)
    return t["avg"][i], t["win"][i]


def clue_info():
    """線索畫面用：每一類、每個線索佔多少（%）、越大越加分還是越小越加分（從模型算出來的）"""
    md = model_data() or {}
    imp, shape = md.get("imp") or {}, md.get("shape") or {}
    out = []
    for fam, title in FAMILIES + FIRM_FAMILIES:
        rows = []
        for k in KEYS + FIRM_KEYS:
            if FAMILY[k] == fam:
                s = shape.get(k) or [0.0] * 5
                diff = s[-1] - s[0]
                how = "影響很小" if max(s) - min(s) < 0.06 else "越大越加分" if diff > 0.05 else "越小越加分" if diff < -0.05 else "中間比較好"
                rows.append({"key": k, "name": NAMES[k], "desc": DESC[k], "imp": imp.get(k, 0.0), "how": how, "sign": diff})
        rows.sort(key=lambda x: -x["imp"])
        out.append({"key": fam, "title": title, "imp": sum(x["imp"] for x in rows), "rows": rows})
    return sorted(out, key=lambda x: -x["imp"])


# ---------------- 賣法：什麼時候賣 ----------------
STRATEGIES = [
    {"key": "rank30", "name": "前 3 成就續抱", "exit": "rank", "min": 20, "keep": 0.30, "max": 120,
     "desc": "先抱滿 20 個交易日，之後每天 10:00 看名次，掉出前 3 成就賣（最多抱 120 天）"},
    {"key": "rank15", "name": "前 15% 才續抱", "exit": "rank", "min": 10, "keep": 0.15, "max": 120,
     "desc": "先抱滿 10 個交易日，之後掉出前 15% 就賣（換得比較快，最多抱 120 天）"},
    {"key": "check20", "name": "每 20 天檢查", "exit": "check", "every": 20, "keep": 0.10, "max": 120,
     "desc": "每抱滿 20 個交易日檢查一次：還在前 10% 就再抱 20 天，不然就賣（最多抱 120 天）"},
    {"key": "hold20", "name": "抱 20 天", "exit": "time", "max": 20, "desc": "買進後第 20 個交易日 10:00 賣"},
    {"key": "hold40", "name": "抱 40 天", "exit": "time", "max": 40, "desc": "買進後第 40 個交易日 10:00 賣"},
    {"key": "hold60", "name": "抱 60 天", "exit": "time", "max": 60, "desc": "買進後第 60 個交易日 10:00 賣"},
    {"key": "stop15", "name": "前 3 成＋停損", "exit": "rank", "min": 20, "keep": 0.30, "max": 120, "stop": 0.15,
     "desc": "跟「前 3 成就續抱」一樣，但是跌 15% 就先停損"},
]
STRAT = {s["key"]: s for s in STRATEGIES}
DEFAULT_STRATEGY = "rank30"

# ---------------- 學法：7 種方法同時預測，每天記錄誰比較準 ----------------
MODELS = [
    {"key": "firm", "name": "合議＋公司成績",
     "desc": "先用「合議」看股價走勢打分數，再加上公司成績：每月營收成長得快不快、股價跟獲利和淨值比便不便宜。走勢好、公司也好的排前面"},
    {"key": "duo", "name": "合議",
     "desc": "「老師傅」和「神經網路」各打一次分數、各佔一半。兩種老師學的方法完全不同，比較不會一起看走眼"},
    {"key": "tree", "name": "老師傅",
     "desc": "兩組小決策樹（一共 300 棵），用 11 年、一千多支上市股票的真實股價訓練好的。平常不會變，有新版才換"},
    {"key": "net", "name": "神經網路",
     "desc": "兩個很小的神經網路（35 個線索 → 32 格 → 16 格 → 1 個分數），跟老師傅用一樣的 11 年資料訓練。平常也不會變"},
    {"key": "steady", "name": "記性長", "hl": 5000,
     "desc": "一個線索一個比重，每個交易日用剛出來的答案更新一次；11 年的經驗幾乎都記得，所以改得很慢"},
    {"key": "nimble", "name": "記性短", "hl": 250,
     "desc": "也是每個交易日更新，但是一年前的資料只算一半：市場變了跟得比較快，也比較容易被運氣騙"},
    {"key": "calm", "name": "只挑最穩的", "desc": "完全不用學，只看最近 60 天誰的波動最小（最簡單的規則，拿來對照模型有沒有用）"},
]
MODEL = {m["key"]: m for m in MODELS}
DEFAULT_MODEL = "firm"
OLD_MODELS = {"mix": "合議（老師傅＋記性長）", "fixed": "不再學"}         # v1.43 以前有、現在拿掉的學法（「換過」的紀錄裡可能還有）
LEARNERS = {m["key"]: m["hl"] for m in MODELS if "hl" in m}      # 每天學的學法：幾個交易日前的資料只算一半
RIDGE = 30.0                      # 每天學的學法：比重往 0 拉多緊
NET_STEPS = 16                    # 說明神經網路為什麼看好一支股票：分幾步算


def exit_rule(s, held, k, info, chg, top=1):
    """照賣法 s 決定 10:00 要不要賣 → (賣不賣, 原因)。held = 抱了幾天、k = 從上次重新計算到現在幾天、
    info = 今天的名次 {"rank", "n", "pct", "flag"}（沒有名次是 None）、chg = 買進到現在漲跌（含息）、top = 同時抱幾支"""
    if info and info["flag"]:
        return True, "limdn"
    if s.get("stop") and chg <= -s["stop"]:
        return True, "stop"
    best = bool(info) and 0 < (info["rank"] or 0) <= top      # 時間到了但還是最前面（同時抱 2 支就是前 2 名）：賣掉也會再買回來，不如直接續抱
    if s["exit"] == "rank":
        if held >= s["min"] and info and info["pct"] > s["keep"]:
            return True, "rank"
        if k >= s["max"]:
            return (False, "again") if best else (True, "max")
        return False, "early" if held < s["min"] else "rank_ok" if info else "norank"
    if s["exit"] == "check":
        if k and k % s["every"] == 0 and not (info and info["pct"] <= s["keep"]):
            return True, "check"
        if k >= s["max"]:
            return (False, "again") if best else (True, "max")
        return False, "check_ok" if k and k % s["every"] == 0 else "wait"
    if k >= s["max"]:
        return (False, "again") if best else (True, "time")
    return False, "wait"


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


def rank_text(info):
    """「第 12 名（共 540 支，前 2%）」"""
    if not info:
        return "沒有名次（成交量太少或資料不夠）"
    return f"第 {info['rank']} 名（共 {info['n']} 支，前 {max(1, math.ceil(info['pct'] * 100 - 1e-9))}%）"


def plan_text(skey, buy_date):
    """買進時說明之後怎麼賣"""
    s = STRAT.get(skey) or STRAT[DEFAULT_STRATEGY]
    if s["exit"] == "time":
        return f"賣法「{s['name']}」：預計 {day_label(add_weekdays(buy_date, s['max']))} 10:00 賣（遇到休市往後延）"
    if s["exit"] == "check":
        return (f"賣法「{s['name']}」：大約 {day_label(add_weekdays(buy_date, s['every']))} 檢查名次，"
                f"還在前 {s['keep'] * 100:.0f}% 就再抱 {s['every']} 天，不然就賣")
    text = (f"賣法「{s['name']}」：先抱到大約 {day_label(add_weekdays(buy_date, s['min']))}（{s['min']} 個交易日），"
            f"之後掉出前 {s['keep'] * 100:.0f}% 就賣，最多抱 {s['max']} 天")
    return text + (f"；跌 {s['stop'] * 100:.0f}% 先停損" if s.get("stop") else "")


def exit_text(why, s=None, info=None, chg=None):
    """為什麼賣、為什麼續抱（白話）"""
    s = s or STRAT[DEFAULT_STRATEGY]
    where = "今天" + rank_text(info)
    keep = f"前 {s.get('keep', 0) * 100:.0f}%"
    return {
        "rank": f"{where}，掉出{keep}了",
        "max": f"已經抱到最多的 {s['max']} 天，{where}",
        "time": f"抱滿 {s['max']} 天（賣法「{s['name']}」）",
        "check": f"抱滿 {s.get('every', 20)} 天檢查：{where}，不在{keep}了",
        "stop": f"跌了 {abs(chg or 0) * 100:.1f}%，碰到停損線 {s.get('stop', 0) * 100:.0f}%",
        "limdn": "安全規則：最近跌停過，而且不是大盤一起崩（只有它自己有問題）",
        "early": f"還沒抱滿 {s.get('min', 20)} 天，先不看名次（十年歷史：抱久一點，賺的才夠付手續費和稅）",
        "rank_ok": f"{where}，還在{keep}",
        "norank": f"{where}，先續抱",
        "check_ok": f"抱滿 {s.get('every', 20)} 天檢查：{where}，還在{keep}，再抱 {s.get('every', 20)} 天",
        "wait": f"每 {s['every']} 天檢查一次，還沒到檢查的日子" if s.get("every") else f"還沒抱滿 {s['max']} 天",
        "again": f"時間到了，但是它今天還是第 {(info or {}).get('rank') or 1} 名：賣掉也會買回來，直接續抱，省一次手續費和稅",
        "nodata": "那天沒有成交（可能暫停交易），先續抱",
        "gone": f"已經 {GONE_DAYS} 個交易日沒有成交（可能下市），用最後的價格結算",
        "lockdn": "今天鎖跌停賣不掉，下一個交易日再賣",
        "old": f"舊模型挑的，新模型不看好：{where}，不在前 {OLD_KEEP * 100:.0f}% → 換成新模型看好的",
        "adopt": f"舊模型挑的，新模型也看好：{where} → 留著",
    }.get(why, "")


# ---------------- 成績 ----------------
def value_series(st, now, day):
    """金額走勢圖的資料（這一輪）：從本金開始，每個交易日記一點（那天收盤的總資產），最後一點是現在。
    now = 現在的總資產（現金＋股票現值）、day = 那是哪一天的股價。
    回傳 [{"date", "value", "trade": 那天賣掉的或 None, "also": 同一天賣掉的另一支}]"""
    rnd = st["rounds"][-1]                                # 上一輪的不算
    hist = {D: v for D, v in st["value_hist"] if D > rnd["start"]}         # 今天剛賣掉，還沒有收盤的金額
    hist.update((D, v) for D, v in st.get("daily") or [] if D >= rnd["start"])
    sells = lambda D: [t for t in st["trades"] if t["sell_date"] == D and t.get("round", 1) == rnd["round"]]
    out = [{"date": ymd(prev_weekday(to_date(rnd["start"]))), "value": float(START_CASH), "trade": None}]
    out += [{"date": D, "value": v, "trade": (sells(D) or [None])[-1], "also": sells(D)[:-1]} for D, v in sorted(hist.items())]
    if bag(st) and day > out[-1]["date"]:
        out.append({"date": day, "value": round(now, 2), "trade": None})
    elif len(out) > 1:
        out[-1]["value"] = round(now, 2)                  # 最後一點要跟上面寫的總資產一樣
    return out


def day_ic(x):
    """一天的準度 = 抱 5、10、20 天三個答案的平均（還沒出來的不算）"""
    v = [i for i in x or [] if i is not None]
    return sum(v) / len(v) if v else None


def ic_series(brain):
    """每天準度小圖的資料（上線以後，最近 TOUR_DAYS 天）。
    回傳 {"days": [買進日], "final": [答案全部出來了嗎], "v": {學法: [那天的準度或 None]}, "avg": {學法: [最近 IC_AVG 天平均或 None]}}"""
    ic = (brain or {}).get("ic") or {}
    order = sorted(ic)
    vals = {m["key"]: [day_ic((ic[D].get("c") or {}).get(m["key"])) for D in order] for m in MODELS}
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
    """小圖的刻度（最上面和最下面是幾分）：每種學法用同一個，才能互相比"""
    top = max((abs(x) * 100 for v in series["v"].values() for x in v if x is not None), default=0)
    return next((s for s in (5, 10, 15, 20, 30, 40, 50, 60, 80) if top <= s), 100)


def model_table(brain):
    """每種學法的成績 → {學法: {"hist": 十年歷史的準度, "hit0", "month", "live": 上線後的準度, "n": 幾天, "hit", "all": 合起來}}"""
    ev, tot, out = evidence().get("models") or {}, (brain or {}).get("tot") or {}, {}
    for m in MODELS:
        e = ev.get(m["key"]) or {}
        s, n, hit = tot.get(m["key"]) or (0.0, 0, 0)
        n0 = e.get("n", 0)
        out[m["key"]] = {"hist": e.get("ic"), "hit0": e.get("hit"), "month": e.get("month"), "live": s / n if n else None, "n": n,
                         "hit": hit / n if n else None, "all": (e.get("ic", 0.0) * n0 + s) / (n0 + n) if n0 + n else None}
    return out


def paper_rate(a):
    """假帳戶的成績 → (每個月大約賺幾 %, 幾個月的份量)；還抱著的用最近的價格算"""
    s = a["sum"] + sum(math.log(max(q["last"] / q["price"], 0.02)) + math.log(1 - EVAL_COST) for q in a["slots"])
    d = a["days"] + sum(q["held"] for q in a["slots"])
    return (s / d * MONTH_DAYS, d / (EVAL_TOP * MONTH_DAYS)) if d else (None, 0.0)


def strategy_table(brain):
    """每種賣法的成績 → {賣法: 十年歷史（month、er、days、win、years…）＋ "live"、"months"、"trades"、"all"}"""
    ev, paper, out = evidence().get("strategies") or {}, (brain or {}).get("paper") or {}, {}
    m0 = evidence().get("months", 0)
    for s in STRATEGIES:
        e, a = ev.get(s["key"]) or {}, paper.get(s["key"])
        live, m = paper_rate(a) if a else (None, 0.0)
        base = e.get("month")
        out[s["key"]] = dict(e, live=live, months=m, trades=a["n"] if a else 0,
                             all=((base or 0.0) * m0 + (live or 0.0) * m) / (m0 + m) if m0 + m else None)
    return out


def live_days(brain):
    """上線以後有幾天的成績（答案全部出來的）"""
    return max((x[1] for x in ((brain or {}).get("tot") or {}).values()), default=0)


# ---------------- 每天學的學法 ----------------
def spread(xs):
    """標準差（全部的平均，不是抽樣的）"""
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


def zscore(xs):
    """平均 0、標準差 1（兩種學法的分數單位不同，合起來之前先換成一樣的單位）"""
    m, sd = sum(xs) / len(xs), spread(xs) + 1e-12
    return [(x - m) / sd for x in xs]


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


def lin_weights(tri, b, lam=RIDGE):
    """每天累加的 X'X（只存上三角）和 X'y → 每個線索的比重（往 0 拉一點，不會學出奇怪的答案）"""
    n = len(b)
    a, i = [[0.0] * n for _ in range(n)], 0
    for r in range(n):
        for c in range(r, n):
            a[r][c] = a[c][r] = tri[i]
            i += 1
        a[r][r] += lam
    return solve(a, b)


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


def bag(st):
    """手上的股票，最多 2 支，先買的在前面（pos、pos2；v1.42 以前的存檔只有 pos）"""
    return [p for p in ((st or {}).get("pos"), (st or {}).get("pos2")) if p]


def state_value(st):
    """現金＋買股票花的錢"""
    return float((st or {}).get("cash", 0)) + sum(float(p.get("cost", 0)) for p in bag(st))


def last_hold(st, pos):
    """這支股票最近一次 10:00 決定續抱的紀錄；還沒有就是 None"""
    return next((h for h in ((st or {}).get("last_hold"), (st or {}).get("last_hold2"))
                 if h and h["pos"]["code"] == pos["code"] and h["pos"]["date"] == pos["date"]), None)


def new_state(now):
    today = now.date()
    late = today.weekday() < 5 and now.hour * 60 + now.minute > BUY_END    # 今天已經過了買股票的時間 → 從下一個交易日開始
    return {"v": STATE_V, "round": 1, "cash": float(START_CASH), "pos": None, "pos2": None, "trades": [], "days": {},
            "created": ymd(today), "last_day": ymd(today if late else today - datetime.timedelta(days=1)),
            "stage": 0, "best_stage": 0, "peak": float(START_CASH), "goal_done": "",
            "rounds": [{"round": 1, "start": ymd(today), "end": "", "peak": float(START_CASH)}],
            "reports": {}, "value_hist": [], "last_pick": None, "last_sell": None, "last_hold": None, "restart": None}


def new_lin():
    """每天學的學法從哪裡開始：11 年資料已經加好的總和"""
    lin = (model_data() or {}).get("lin") or {}
    out = {"last": lin.get("last", ""), "w": {}}
    n = len(KEYS)
    for k in LEARNERS:
        e = lin.get(k) or {}
        out[k] = {"A": list(e.get("A") or [0.0] * (n * (n + 1) // 2)), "b": list(e.get("b") or [0.0] * n)}
        out["w"][k] = [round(x, 7) for x in lin_weights(out[k]["A"], out[k]["b"]) or [0.0] * n]
    return out


def new_brain():
    """模型的記憶（brain.json）：現在用的學法和賣法、每天學的比重、每天的名次、準度、假帳戶。遊戲歸零也會留著"""
    return {"v": MODEL_V, "made": (model_data() or {}).get("made", ""), "champ": DEFAULT_MODEL, "champ_since": "",
            "active": DEFAULT_STRATEGY, "active_since": "", "done": "", "lin": new_lin(), "w": {}, "ranks": {}, "ic": {},
            "tot": {}, "clue": {}, "paper": {}, "hist": [], "check": None}


def blank_view(now=None):
    """還沒有存檔的時候，畫面用的資料"""
    return add_info(new_state(now or now_tw()), new_brain(), None)


def add_info(view, brain, locked):
    """畫面要用的資料：遊戲存檔＋模型的成績（_ 開頭的）"""
    act = locked or (brain["active"] if brain["active"] in STRAT else DEFAULT_STRATEGY)
    view.update(_ranked=bool(brain["ranks"]), _active=act, _locked=bool(locked),
                _champ=brain["champ"] if brain["champ"] in MODEL else DEFAULT_MODEL, _since=brain["active_since"],
                _models=model_table(brain), _strats=strategy_table(brain), _ic=ic_series(brain), _live=live_days(brain),
                _hist=[dict(x) for x in brain["hist"]], _check=copy.deepcopy(brain["check"]), _learned=brain["lin"]["last"],
                _ready=model_data() is not None)
    return view


class HouseFund:
    """買房基金遊戲的大腦。run() 在背景執行緒做事（連網、學習、交易、復盤），回傳要顯示的事件"""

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
            self.upgrade_state(self.state)
        self.market = Market(_read_json(self.dir / "market.json"))
        self.market_dirty = False
        self.brain = self.load_brain()
        if self.state is not None:
            self.state["daily"] = self.daily()             # 以前沒有每天記總資產（v1.54.0 以前）：打開就補上
        self.view = self.quote = None                      # quote = 手上股票最新問到的即時股價（只放在記憶體，資產總覽用）
        self.refresh_view()

    def upgrade_state(self, st):
        """v1.36 以前的存檔：錢、手上的股票、交易紀錄、復盤報告都留著；舊模型的資料新模型用不到，拿掉（原本的存檔複製一份到 archive/）"""
        old = [k for k in ("model", "wh", "strat", "tour") if k in st]
        if not old:
            return
        self.archive(st, "v1.36", move=False)
        for k in old:
            del st[k]
        if st.get("pos"):
            st["pos"]["old"] = True                       # 舊模型挑的股票：下一次 10:00 用新模型重新看
        st["notice"] = "model"

    def load_brain(self):
        """模型的記憶；沒有、壞掉或模型換新了 → 從 11 年資料學到的地方重新開始（以前換過哪些學法、賣法的紀錄留著）"""
        b, md = _read_json(self.dir / "brain.json"), model_data()
        self.brain_dirty = False
        if isinstance(b, dict) and b.get("v") == MODEL_V and (md is None or b.get("made") == md.get("made")):
            return b
        self.brain_dirty = True
        new = new_brain()
        if isinstance(b, dict) and b.get("v") in (5, 6, 7, MODEL_V):
            new["hist"] = list(b.get("hist") or [])
            if self.state is not None:
                self.state["notice"] = "model"
        return new

    # ---------- 存檔 ----------
    def ensure_state(self, now=None):
        if self.state is None:
            now = now or now_tw()
            self.state = new_state(now)
            if self.pending_restart:
                self.state["restart"] = dict(self.pending_restart, date=ymd(now.date()), shown=False)
                self.pending_restart = None
        return self.state

    def save_market(self):
        if self.market_dirty:
            _write_json(self.dir / "market.json", self.market.d, compact=True)
            self.market_dirty = False

    def save(self):
        if self.state is not None:
            self.state["daily"] = self.daily()
            _write_json(self.dir / "state.json", self.state)
        if self.brain_dirty or not (self.dir / "brain.json").exists():
            _write_json(self.dir / "brain.json", self.brain, compact=True)
            self.brain_dirty = False
        self.save_market()
        self.refresh_view()

    def refresh_view(self):
        v = add_info(copy.deepcopy(self.state), self.brain, self.locked()) if self.state else None
        if v:
            v["_total"] = self.overview(v)["total"]         # 手機通知用的總資產
        self.view = v

    def cfg(self):
        c = dict(DEFAULT_CFG)
        c.update(self.cfg_func() or {})
        return c

    def archive(self, st, tag, move=True):
        """舊的存檔（和復盤報告）放到 house_fund/archive/（不會刪掉）"""
        try:
            arc = self.dir / "archive"
            arc.mkdir(parents=True, exist_ok=True)
            path = arc / f"state-{tag}.json"
            if not path.exists():
                _write_json(path, st)
            rep = self.dir / "reports"
            if move and rep.is_dir() and any(rep.iterdir()):
                dest, k = arc / f"reports-{tag}", 2
                while dest.exists():
                    dest, k = arc / f"reports-{tag}-{k}", k + 1
                os.replace(rep, dest)
        except OSError as err:
            print("[買房基金] 封存舊存檔失敗：", err)

    def restart(self, now=None):
        """歸零重新開始：錢、房子、交易紀錄、復盤報告重來（舊的封存在 archive/）；
        模型學到的東西（brain.json）和證交所資料都留著。背景正在做事時回傳 False（等一下再試）"""
        now = now or now_tw()
        if not self.lock.acquire(blocking=False):
            return False
        try:
            old, new = self.state, new_state(now)
            if old:
                self.archive(old, "restart-" + now.strftime("%Y%m%d-%H%M%S"))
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

    # ---------- 現在用的賣法和學法 ----------
    def locked(self):
        """使用者在設定裡指定的賣法；auto（或看不懂的舊設定）回傳 None"""
        k = str(self.cfg().get("strategy") or "auto")
        return k if k in STRAT else None

    def active(self):
        return STRAT[self.locked() or (self.brain["active"] if self.brain["active"] in STRAT else DEFAULT_STRATEGY)]

    def champ(self):
        return self.brain["champ"] if self.brain["champ"] in MODEL else DEFAULT_MODEL

    # ---------- 要不要做事 ----------
    def due(self, now=None):
        now = now or now_tw()
        if self.state is None:
            return True
        return bool(self.plan_fetch(now)) or self.us_due(now) or self.study_due(now) or self.trade_due(now) or self.report_due(now)

    def trade_due(self, now):
        st, mk = self.state, self.market
        today, mins = ymd(now.date()), now.hour * 60 + now.minute
        later = [d for d in mk.dates() if d > st["last_day"]]
        if later:
            return self.ready(later[0], now)[1] != "wait" and bool(self.unseen(later[0]) or not self.us_wait(later[0]))
        if now.weekday() >= 5 or today <= st["last_day"] or today in mk.closed():
            return False
        if not (self.unseen(today) and SELL_START <= mins < MARKET_CLOSE) and (not BUY_START <= mins <= BUY_END or self.us_wait(today)):
            return False
        return self.ready(today, now)[1] != "wait"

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
            if st.pop("notice", None):
                ev.append({"type": "upgrade", "made": (model_data() or {}).get("made", "")})
            self.fetch_us(now)
            got = self.fetch_market(now, budget=60)        # 第一次要抓很多天的資料（分幾次抓，每次大約 5 分鐘），之後每天 4 次
            self.study(now)                               # 有新的一天的收盤資料 → 學習、排名、對答案、假帳戶
            ev += self.advance(now)
            ev += self.weekly(now)
            self.tidy()
            self.memo = {}
            if got or self.market_dirty or self.brain_dirty or not (self.dir / "state.json").exists() or \
                    json.dumps(st, sort_keys=True, default=str) != before:
                self.save()
            return ev

    # ---------- 抓證交所資料 ----------
    def can_try(self, key, now):
        t = self.market.d["tries"].get(key)
        slow = t and t[1] >= GIVE_UP and key.split(":")[0] in ("rev", "val")      # 公司成績試了 3 次都沒有：先照舊的算，之後 6 小時再問一次
        return t is None or now.timestamp() - t[0] >= (FIRM_RETRY if slow else RETRY_SEC)

    def note_try(self, key, now):
        t = self.market.d["tries"].get(key) or [0, 0]
        self.market.d["tries"][key] = [now.timestamp(), t[1] + 1]
        self.market_dirty = True
        return t[1] + 1

    def want_days(self, now):
        """要有哪些交易日的資料（新 → 舊；知道是休市的不算）：平常 85 天，電腦關比較久就多抓一點"""
        closed = self.market.closed()
        today, mins = now.date(), now.hour * 60 + now.minute
        d = today if today.weekday() < 5 and mins >= MI_READY else prev_weekday(today)
        last = (self.state or {}).get("last_day") or ymd(d)
        out, todo, oldest = [], 0, d - datetime.timedelta(days=FETCH_SPAN)
        while d >= oldest and len(out) < min(KEEP_DAYS, max(NEED_DAYS, todo + HISTORY_NEED + 1)):
            s = ymd(d)
            if s not in closed:
                out.append(s)
                todo += s > last                         # 還沒補做的日子
            d = prev_weekday(d)
        return out

    def missing(self, now):
        return [s for s in self.want_days(now) if s not in self.market.days]

    def want_months(self, now):
        """「過去一年的走勢」要看哪些月底（新 → 舊）：從上個月，到最早要算線索的那天往前 13 個月"""
        want = self.want_days(now)
        days = sorted(set(want) | set(self.market.dates()))
        if not want or not days:
            return []
        i = next((i for i, D in enumerate(days) if D > self.brain["done"]), len(days))      # 第一個還沒學過的日子：每天學的學法會用到再往前 21 天的線索
        first = days[min(max(i - LEARN_H - 1, HISTORY_NEED - 1), len(days) - 1)]
        out, stop = [months_before(max(want[0], days[-1]), 1)], months_before(first, MONTHS_BACK)
        while out[-1] > stop:
            out.append(months_before(out[-1], 1))
        return out

    def want_firm(self, now):
        """公司成績要有哪些 → (哪幾個月的營收, 哪幾個月底的本益比表)，新 → 舊：從最新的一天，到最早還要排名次的那一天"""
        want = self.want_days(now)
        days = sorted(set(want) | set(self.market.dates()))
        if not want or not days:
            return [], []
        new = max(want[0], days[-1])
        since = min((model_data() or {}).get("upto") or new, (self.state or {}).get("last_day") or new, new)
        old = next((D for D in days if D > self.brain["done"] and D >= since), new)       # 第一個還沒排名次的日子（study 的規則）
        rev, val = [rev_month(new)], [months_before(new, 1)]
        while rev[-1] > months_before(rev_month(old), REV_BACK):
            rev.append(months_before(rev[-1], 1))
        while val[-1] > months_before(old, 1):
            val.append(months_before(val[-1], 1))
        return rev, val

    def firm_tasks(self, now):
        """公司成績還缺什麼 → [("rev", 年月) 或 ("val", 月底是哪一天)]"""
        mk, (rev, val) = self.market, self.want_firm(now)
        ends = [mk.month_end(ym) for ym in val]
        return [("rev", ym) for ym in rev if ym not in mk.d["rev"]] + [("val", day) for day, px in ends if px and day not in mk.d["val"]]

    def old_tasks(self, now):
        """算「過去一年的走勢」和「公司成績」還缺什麼 → [(種類, 查哪天或哪一段)]：以前的月底（只要那天的收盤價）、更早的除權除息、減資、變更面額、
        每月營收、月底的本益比表"""
        mk, months, daily = self.market, self.want_months(now), set(self.want_days(now))
        if not months:
            return []
        out = [("month", day) for day, px in map(mk.month_end, months) if px is None and day and day not in daily]
        start, end = months[-1] + "15", self.ex_end(now)                     # 每個月最後一個交易日都在 15 日以後
        out += [(k, (start, end)) for k in ("cut", "par") if not mk.d[k + "_from"] or mk.d[k + "_from"] > start or mk.d[k + "_upto"] < end]
        if mk.d["ex_from"] > start:                                          # 最近幾個月的查完以後，再一段一段往回查
            out.append(("old_ex", (max(start, ymd(to_date(mk.d["ex_from"]) - datetime.timedelta(days=EX_SPAN))), mk.d["ex_from"])))
        return out + self.firm_tasks(now)

    def fetched(self, now=None):
        """下載到哪裡了 → (有幾天的股價, 要幾天, 有幾個以前的月底, 要幾個, 有幾份公司成績, 要幾份)；畫面用，隨時可以問"""
        now, mk = now or now_tw(), self.market
        months, firm = self.want_months(now), sum(map(len, self.want_firm(now)))
        return (min(len(mk.days), NEED_DAYS), NEED_DAYS, sum(mk.month_end(ym)[1] is not None for ym in months), len(months),
                firm - sum(self.firm_left(now)), firm)

    def firm_left(self, now):
        """公司成績還有幾份沒抓到 → (營收, 本益比表)"""
        mk, (rev, val) = self.market, self.want_firm(now)
        return sum(ym not in mk.d["rev"] for ym in rev), sum(mk.month_end(ym)[0] not in mk.d["val"] for ym in val)

    def ex_end(self, now):
        """除權除息、減資的表要查到哪一天：平日早上 8 點以後 = 今天"""
        today = now.date()
        return ymd(today if today.weekday() < 5 and now.hour * 60 + now.minute >= EX_READY else prev_weekday(today))

    def ex_range(self, now):
        """最近幾個月的除權除息表要查哪一段日期；都查過了回傳 None"""
        mk, end = self.market, self.ex_end(now)
        first = min(self.want_days(now)[-1:] + mk.dates()[:1], default=end)
        if mk.d["ex_upto"] and mk.d["ex_from"] <= first:
            return None if mk.d["ex_upto"] >= end else (ymd(to_date(mk.d["ex_upto"]) - datetime.timedelta(days=7)), end)
        return ymd(to_date(first) - datetime.timedelta(days=30)), end

    def plan_fetch(self, now):
        mk = self.market
        if now.timestamp() < mk.d["pace"]["until"]:                # 剛剛被證交所擋（查太快）→ 先休息
            return []
        ex = self.ex_range(now)
        tasks = ([("ex", ex)] if ex else []) + [("mi", s) for s in self.missing(now)] + self.old_tasks(now)
        return [t for t in tasks if self.can_try(self.task_key(*t), now)]

    @staticmethod
    def task_key(kind, s):
        """記「試過幾次」用的名字"""
        return f"{kind}:{s}" if kind in ("mi", "month", "rev", "val") else kind

    def get_json(self, urls, timeout=20, **kw):
        err = None
        for i, u in enumerate(urls):
            if i:
                SLEEP(REQUEST_GAP)
            try:
                return HTTP(u.format(**kw), timeout=timeout)
            except Exception as e:                       # 新網址失敗 → 試舊網址
                err = e
                if too_fast(e):                          # 查太快了：不要換網址再試，先停下來
                    break
        raise err

    def store(self, kind, s, js, now):
        """查到的資料記下來；看不懂、或今天的資料還沒出來 → 回傳 False（等一下再試）"""
        mk = self.market
        if kind in TABLE_URLS:
            table = parse_cut(js) if kind in ("cut", "par") else parse_ex(js)
            if table is None:
                return False
            mk.set_cuts(kind, table, *s) if kind in ("cut", "par") else mk.add_ex(table, *s)
            return True
        if kind == "rev":
            try:
                ym, table = parse_revenue(js)
            except (ValueError, LookupError, struct.error, zipfile.BadZipFile) as err:
                print(f"[買房基金] {s} 的營收檔看不懂：", err)
                return False
            if ym == s:
                mk.add_revenue(s, table)
            return ym == s
        if kind == "val":
            table = parse_value(js)
            if table:
                mk.d["val"][s] = table
            return bool(table)
        parsed = parse_mi_index(js)
        if parsed:
            mk.add_month(s, parsed) if kind == "month" else mk.add_day(s, parsed)
        elif s < ymd(now.date()) or now.hour >= 20:
            mk.mark_closed(s)                            # 那天沒有資料 → 休市（國定假日、颱風假）
        else:
            return False
        return True

    def fetch_market(self, now, budget=60):
        n, mk, t0, plan = 0, self.market, time.monotonic(), self.plan_fetch(now)
        while plan and n < budget:
            kind, s = plan.pop(0)
            if n:
                SLEEP(mk.d["pace"]["gap"])
            n += 1
            key = self.task_key(kind, s)
            try:
                js = HTTP_FILE(REV_URL.format(ym=s), timeout=EX_TIMEOUT) if kind == "rev" else self.get_json(VAL_URLS, date=s) if kind == "val" else \
                    self.get_json(TABLE_URLS[kind], EX_TIMEOUT, start=s[0], end=s[1]) if kind in TABLE_URLS else self.get_json(MI_URLS, date=s)
            except Exception as err:
                if too_fast(err):                        # 先存起來、停一下，等一下從這裡接著抓
                    self.market_dirty = True
                    ts = now.timestamp() + time.monotonic() - t0
                    pace = mk.slow_down(ts)
                    print(f"[買房基金] 證交所說查太快了，先休息 {(pace['until'] - ts) / 60:.0f} 分鐘，之後每 {pace['gap']:g} 秒抓一次")
                    break
                print(f"[買房基金] {s} {kind} 讀取失敗：", err)
                self.note_try(key, now)
                plan = plan or self.plan_fetch(now)
                continue
            mk.went_ok()
            self.market_dirty = True
            if self.store(kind, s, js, now):
                mk.d["tries"].pop(key, None)
            else:
                self.note_try(key, now)
            if n % 20 == 0:
                self.save_market()                       # 第一次要抓很久：每 20 次存一次，中途關機也不用從頭來（要在放進去以後存，不然最後一份會漏掉）
            plan = plan or self.plan_fetch(now)          # 月底剛好休市要再往前找一天、更早的除權除息要接著查
        if n:
            mk.trim()
            self.memo = {}
        return n

    # ---------- 美股保險（使用者打開才有）：S&P 500 低於最近 200 天的平均，就先不買新的 ----------
    def us_on(self):
        return bool(self.cfg().get("us"))

    def us_due(self, now):
        """每個平日早上 8 點以後查一次；失敗的話 15 分鐘後再試"""
        d = now.date()
        if d.weekday() >= 5 or now.hour * 60 + now.minute < US_READY:
            d = prev_weekday(d)
        at = self.market.d["us"]["at"]
        return self.us_on() and not morning_of(ymd(d)).timestamp() <= at <= now.timestamp() + 60 and self.can_try("us", now)

    def fetch_us(self, now):
        if not self.us_due(now):
            return
        for u in US_URLS:
            try:
                close = parse_sp500(HTTP(u), now)
            except Exception as err:                     # query1 連不到就換 query2
                print("[買房基金] S&P 500 讀取失敗：", err)
                continue
            if len(close) >= US_AVG:
                self.market.d["us"] = {"close": close, "at": now.timestamp()}
                self.market.d["tries"].pop("us", None)
                self.market_dirty = True
                return
        self.note_try("us", now)

    def us_known(self, D):
        """D 那天早上知道的 S&P 500 → {"date" 最新收盤是哪一天, "close" 收盤價, "avg" 最近 200 天平均, "below" 有沒有低於平均}；
        只用美國日期在 D 以前的（D 當天晚上的美股還沒開盤，不能偷看）。資料不夠、或最新的已經太舊 = {}"""
        close = self.market.d["us"]["close"]
        days = [x for x in sorted(close) if x < D][-US_AVG:]
        if len(days) < US_AVG or (to_date(D) - to_date(days[-1])).days > US_KEEP:
            return {}
        avg = sum(close[x] for x in days) / US_AVG
        return {"date": days[-1], "close": close[days[-1]], "avg": round(avg, 2), "below": close[days[-1]] < avg}

    def us_wait(self, D):
        """美股保險打開、D 那天早上的 S&P 500 還沒查到 → 11:00 先等一下；試了 3 次都查不到就不等了"""
        return self.us_on() and self.market.d["us"]["at"] < morning_of(D).timestamp() and not self.gave_up("us")

    def us_now(self, now=None):
        """美股保險現在的狀態（畫面用）：沒打開 = None、還沒查到 = {}"""
        return self.us_known(ymd((now or now_tw()).date() + datetime.timedelta(days=1))) if self.us_on() else None

    def insure(self, dec):
        """11:00 挑好股票以後：美股保險打開、而且 S&P 500 低於平均 → 改成休息（還是會說最看好哪一支）"""
        if self.us_on():
            dec["us"] = self.us_known(dec["date"])
            if dec["us"].get("below"):
                dec["rest"], dec["why"] = True, "us"
        return dec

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

    # ---------- 交易日 ----------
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

    def keep(self, key, make):
        """同一次 run() 裡算過的東西不用再算一次"""
        if key not in self.memo:
            self.memo[key] = make()
        return self.memo[key]

    def dates(self):
        return self.keep(("dates",), self.market.dates)

    def contig(self):
        """每個交易日往回數，連續有幾天的資料（中間沒有缺）"""
        def make():
            out = []
            for i, D in enumerate(self.dates()):
                out.append(out[-1] + 1 if i and self.prev_trading(D) == self.dates()[i - 1] else 1)
            return out
        return self.keep(("contig",), make)

    def moves(self, i):
        return self.keep(("moves", i), lambda: day_moves(self.market, self.dates(), i))

    def table(self, i):
        """第 i 個交易日收盤後，每支股票的 35 個線索"""
        return self.keep(("table", i), lambda: clue_table(self.market, self.dates(), i, self.moves)
                         if self.contig()[i] >= HISTORY_NEED else {})

    def scores(self, i):
        return self.keep(("scores", i), lambda: rank_scores(self.table(i)))

    def answers(self, d, h):
        """第 d 個交易日用均價買、第 h 個交易日 10:00（估計）賣，含息賺幾 % → {代號: 報酬}；
        中間有一天沒成交、減資、或買的那天鎖漲停的不算"""
        def make():
            mk, dates, out = self.market, self.dates(), {}
            if d + h >= len(dates) or self.contig()[d + h] < h + 1:
                return out
            buy, sell = mk.days[dates[d]]["s"], mk.days[dates[d + h]]["s"]
            between = [self.moves(j) for j in range(d + 1, d + h + 1)]
            exs = [mk.ex.get(dates[j]) or {} for j in range(d + 1, d + h + 1)]
            exs = [e for e in exs if e]
            for code, r in buy.items():
                x = sell.get(code)
                if x is None or any((m.get(code) or (None,))[0] is None for m in between):
                    continue
                px, ref = est_noon_price(r), (self.moves(d).get(code) or (None,) * 3)[2]
                if ref and px / ref - 1 >= LOCKED:
                    continue
                f = 1.0
                for e in exs:
                    if code in e:
                        f *= e[code][0] / e[code][1]
                out[code] = est_open_price(x) * f / px - 1
            return out
        return self.keep(("answers", d, h), make)

    # ---------- 每天的學習 ----------
    def ex_ready(self, D):
        """除權除息表查到 D 那天了沒（一直查不到就算了，用收盤價算）"""
        return self.market.d["ex_upto"] >= D or self.gave_up("ex")

    def gave_up(self, key):
        return (self.market.d["tries"].get(key) or [0, 0])[1] >= GIVE_UP

    def study_days(self, now):
        """還沒學過的交易日（舊 → 新）；更早的資料還在下載就先等"""
        if model_data() is None or any(not self.gave_up(self.task_key(*t)) for t in self.old_tasks(now)):
            return []                                    # 還在抓以前的月底（一直抓不到的就先當作不知道）
        miss = self.missing(now)
        old = min(miss, default="99999999")
        return [D for D in self.market.dates() if self.brain["done"] < D < old and self.ex_ready(D)]

    def study_due(self, now):
        return bool(self.study_days(now))

    def study(self, now):
        """每個新的交易日：①假帳戶照每種賣法買賣 ②對以前的答案（準度）③每天學的學法更新比重 ④每種學法重新排名。
        照日期順序一天一天做，每一步都只用到那天為止的資料"""
        b, upto = self.brain, (model_data() or {}).get("upto", "")
        last = self.state["last_day"]
        for D in self.study_days(now):
            i, dates = self.dates().index(D), self.dates()
            if i and self.contig()[i] >= 2 and dates[i - 1] >= upto and dates[i - 1] in b["ranks"]:
                self.paper_day(i)
            self.check_answers(i, upto)
            self.learn(i)
            if D >= upto or i + 1 >= len(dates) or dates[i + 1] > last:       # 訓練期間以前的日子，補做交易用得到才排名
                self.rank_day(i)
            b["done"] = D
            self.brain_dirty = True

    def learn(self, i):
        """20 個交易日前買的股票，今天知道答案了 → 每天學的學法更新比重"""
        b, dates, d = self.brain["lin"], self.dates(), i - LEARN_H
        if d < 1 or dates[d] <= b["last"] or self.contig()[i] < LEARN_H + 1 + HISTORY_NEED:
            return
        X, y = self.scores(d - 1), self.answers(d, LEARN_H)
        codes = [c for c in X if c in y]
        n = len(codes)
        if n < RANK_MIN:
            return
        t = [(r / (n - 1) - 0.5) * SQ12 * LEARN_SCALE for r in rank([y[c] for c in codes])]
        cols = []
        for k in range(len(KEYS)):
            v = [X[c][k] for c in codes]
            m = sum(v) / n
            cols.append([x - m for x in v])
        S = [sum(map(mul, cols[r], cols[c])) / n for r in range(len(cols)) for c in range(r, len(cols))]
        s = [sum(map(mul, col, t)) / n for col in cols]
        for key, hl in LEARNERS.items():
            f, e = 0.5 ** (1 / hl), b[key]
            e["A"] = [a * f + x for a, x in zip(e["A"], S)]
            e["b"] = [a * f + x for a, x in zip(e["b"], s)]
            b["w"][key] = [round(x, 7) for x in lin_weights(e["A"], e["b"]) or b["w"][key]]
        b["last"] = dates[d]
        sd = [math.sqrt(sum(map(mul, col, col)) / n) for col in cols]            # 線索檢討：每個線索跟答案的相關
        self.brain["clue"][dates[d]] = {"on": dates[i], "n": n, "c": [round(a / (v * LEARN_SCALE), 3) if v > 0 else 0.0 for a, v in zip(s, sd)]}

    def model_scores(self, X, codes, P):
        """每種學法給每支股票的分數；P = 用到哪一天收盤為止的資料"""
        md, lin = model_data(), self.brain["w"].get(P) or self.brain["lin"]["w"]
        dot = lambda w: [sum(map(mul, w, X[c])) for c in codes]
        s = {"tree": [tree_score(md["trees"], X[c]) for c in codes], "net": [sum(net_score(n, X[c]) for n in md["nets"]) for c in codes],
             "steady": dot(lin["steady"]), "nimble": dot(lin["nimble"]), "calm": [-X[c][KEYS.index("risk60")] for c in codes]}
        s["duo"] = [a + b for a, b in zip(zscore(s["tree"]), zscore(s["net"]))]
        firm = self.firm(P, codes)[0]
        s["firm"] = [a + FIRM_W * firm[c] for a, c in zip(zscore(s["duo"]), codes)]
        return s

    def firm(self, P, codes):
        """P 那天收盤以後，這些股票的公司成績 → (分數, 每個線索加減多少)"""
        def make():
            t = self.market.firm(P)
            return firm_scores({c: t.get(c) or [None] * len(FIRM) for c in codes})
        return self.keep(("firm", P, len(codes)), make)

    def rank_day(self, i):
        """用到第 i 個交易日收盤為止的資料，每種學法各排一次名次；順便記下「自己跌停過」的股票（安全規則）"""
        X, D = self.scores(i), self.dates()[i]
        codes = list(X)
        if len(codes) < RANK_MIN:
            return
        b = self.brain
        b["w"][D] = {k: list(b["lin"]["w"][k]) for k in LEARNERS}
        order = {k: "".join(c for _, c in sorted(zip([-x for x in v], codes))) for k, v in self.model_scores(X, codes, D).items()}
        down = {c for j in range(i - 19, i + 1) for c, m in self.moves(j).items() if m[0] is not None and m[0] <= -LIMIT}
        share = sum(1 for c in codes if c in down) / len(codes)
        b["ranks"][D] = {"n": len(codes), "o": order, "f": sorted(down) if share < SAFE_SHARE else []}

    def order(self, P, model=None):
        """P 那天收盤後的名次：最看好的排前面"""
        def make():
            s = self.brain["ranks"][P]["o"][model or self.champ()]
            return [s[j:j + 4] for j in range(0, len(s), 4)]
        return self.keep(("order", P, model or self.champ()), make)

    def info(self, P, code):
        """這支股票的名次 → {"rank", "n", "pct", "flag"}；不在名單裡（成交太少、資料不夠）回傳 None"""
        rk = self.brain["ranks"].get(P)
        if not rk:
            return None
        pos = self.keep(("pos", P, self.champ()), lambda: {c: j + 1 for j, c in enumerate(self.order(P))})
        flag = code in rk["f"]
        if code in pos:
            return {"rank": pos[code], "n": rk["n"], "pct": round(pos[code] / rk["n"], 4), "flag": flag}
        return {"rank": None, "n": rk["n"], "pct": None, "flag": True} if flag else None

    def check_answers(self, i, upto):
        """5、10、20 個交易日前買的股票今天知道答案了 → 記下每種學法的準度（只算模型訓練完以後的日子）"""
        b, dates = self.brain, self.dates()
        for hi, h in enumerate(HORIZONS):
            d = i - h
            if d < 1 or self.contig()[i] < h + 2 or dates[d - 1] < upto or dates[d - 1] not in b["ranks"]:
                continue
            D, P, y = dates[d], dates[d - 1], self.answers(d, h)
            e = b["ic"].setdefault(D, {"c": {}, "final": False})
            for m in MODELS:
                o = [c for c in self.order(P, m["key"]) if c in y]
                v = rank_ic([-j for j in range(len(o))], [y[c] for c in o])
                e["c"].setdefault(m["key"], [None] * len(HORIZONS))[hi] = round(v, 5) if v is not None else None
            if h == HORIZONS[-1] and not e["final"]:
                e["final"], e["on"] = True, dates[i]
                for k, v in e["c"].items():
                    x = day_ic(v)
                    if x is not None:
                        t = b["tot"].get(k) or [0.0, 0, 0]
                        b["tot"][k] = [round(t[0] + x, 6), t[1] + 1, t[2] + (x > 0)]
                bad = set(b["ranks"][P]["f"])            # 復盤用：20 天前看好的前 5 名，跟全部股票比
                best = [c for c in self.order(P) if c in y and c not in bad][:EVAL_TOP]
                if best:
                    e["top"] = {"codes": best, "avg": round(sum(y[c] for c in best) / len(best), 5), "all": round(sum(y.values()) / len(y), 5),
                                "one": round(y[best[0]], 5), "n": len(y), "beat": round(sum(1 for v in y.values() if v < y[best[0]]) / len(y), 3)}

    # ---------- 手上的股票（真的那支和假帳戶都用） ----------
    def follow(self, q, D, ref=None, op=None):
        """手上的股票過到 D 這天：除權息 → 股息記在 div（每 1 股）；減資、分割 → 股數跟著換算（adj），價值不會突然變"""
        mk, code = self.market, q["code"]
        adj = q.get("adj", 1.0)
        q["div"] = round(q.get("div", 0.0) + mk.dividend(code, q.get("seen") or q["date"], D) * adj, 4)
        q["seen"] = D
        if code in (mk.ex.get(D) or {}):
            return
        base, d = None, D
        while base is None:                              # 上一次有成交的收盤價（中間不能缺資料）
            d = self.prev_trading(d)
            if d is None:
                return
            base = (mk.row(d, code) or (None,) * 4)[3]
        for px in (ref, op):                             # 減資那天證交所的漲跌欄是「不比價」→ 沒有參考價，看開盤價
            if px and abs(px / base - 1) > MOVE_MAX:
                q["adj"] = round(adj * base / px, 6)
                break

    def morning(self, q, s, P, now_px, open_px=None):
        """10:00 看一支手上的股票 → (賣不賣, 原因, 名次, 含息漲跌)"""
        q["held"] = q.get("held", 0) + 1
        q["k"] = q.get("k", q["held"] - 1) + 1
        q["gone"] = 0
        worth = lambda px: (px * q.get("adj", 1.0) + q.get("div", 0.0)) / q["price"] - 1
        info = self.info(P, q["code"])
        if q.get("old"):                                 # v1.36 以前的舊模型挑的：新模型也看好才留著
            good = bool(info) and not info["flag"] and info["pct"] <= OLD_KEEP
            go, why = not good, "adopt" if good else "old"
            q["old"] = False
        else:
            go, why = exit_rule(s, q["held"], q["k"], info, worth(open_px or now_px), self.slots())
        if why == "again":
            q["k"] = 0
        return go, why, info, worth(now_px)

    def paper_day(self, i):
        """假帳戶：每種賣法 5 格，10:00 照規則賣、11:00 補上排名最前面的（價格都用估計的）"""
        mk, dates = self.market, self.dates()
        D, P, mv = dates[i], dates[i - 1], self.moves(i)
        bad = set(self.brain["ranks"][P]["f"])
        for s in STRATEGIES:
            a = self.brain["paper"].setdefault(s["key"], {"slots": [], "sum": 0.0, "days": 0, "n": 0})
            left = []
            for q in a["slots"]:
                r = mk.row(D, q["code"])
                if r is None:                            # 那天沒有成交
                    q["held"], q["k"], q["gone"] = q["held"] + 1, q["k"] + 1, q.get("gone", 0) + 1
                    go = q["gone"] >= GONE_DAYS
                else:
                    ref = (mv.get(q["code"]) or (None,) * 3)[2]
                    self.follow(q, D, ref, r[0])
                    go, _, _, chg = self.morning(q, s, P, est_open_price(r), r[0])
                    q["last"] = round(q["price"] * (1 + chg), 4)
                    if go and ref and est_noon_price(r) / ref - 1 <= -LOCKED:
                        go = False                       # 整天鎖跌停：賣不掉
                if go:
                    a["sum"] = round(a["sum"] + math.log(max(q["last"] / q["price"], 0.02)) + math.log(1 - EVAL_COST), 6)
                    a["days"] += q["held"]
                    a["n"] += 1
                else:
                    left.append(q)
            have = {q["code"] for q in left}
            for c in self.order(P):
                if len(left) >= EVAL_TOP:
                    break
                r = mk.row(D, c)
                if c in have or c in bad or r is None:
                    continue
                px, ref = est_noon_price(r), (mv.get(c) or (None,) * 3)[2]
                if ref and px / ref - 1 >= LOCKED:
                    continue
                left.append({"code": c, "date": D, "price": round(px, 4), "last": round(px, 4), "held": 0, "k": 0})
            a["slots"] = left

    def tidy(self):
        """舊的名次、比重、準度不用一直留著"""
        b = self.brain
        dates = [D for D in self.market.dates() if D <= b["done"]]                   # 剛抓到、還沒學過的日子不算（電腦關很久，補做還用得到舊的名次）
        cut = min(dates[-RANK_KEEP:] or [""]) if self.state["last_day"] >= b["done"] else ""      # 還有交易沒補做完：先都留著
        for name in ("ranks", "w"):
            for D in [D for D in b[name] if D < cut]:
                del b[name][D]
                self.brain_dirty = True
        for name, n in (("ic", IC_KEEP), ("clue", RANK_KEEP)):
            for D in sorted(b[name])[:-n]:
                del b[name][D]
                self.brain_dirty = True

    # ---------- 交易 ----------
    def slots(self):
        """最多同時抱幾支（使用者可以改成 1 支）"""
        return SLOTS if self.cfg()["slots"] == SLOTS else 1

    def free(self):
        """還可以再買幾支。只剩零頭的話先不買第二支（例如 v1.42 以前買的那一支花掉全部的錢），等手上的賣掉再平分"""
        st = self.state
        n = self.slots() - len(bag(st))
        return 0 if bag(st) and st["cash"] < state_value(st) * MIN_PART else max(n, 0)

    def vacant(self):
        """畫面用：手上有股票，而且還空著一份錢（隨時可以問，不會動到存檔）"""
        v = self.view or {}
        return bool(bag(v)) and len(bag(v)) < self.slots() and v["cash"] >= state_value(v) * MIN_PART

    def budget(self):
        """下一支最多花多少錢：現金照空位平分"""
        return self.state["cash"] / max(self.free(), 1)

    def unseen(self, D):
        """D 那天 10:00 還沒看過的股票（當天才買的不用看）"""
        return [p for p in bag(self.state) if p["date"] < D and p.get("am") != D]

    def ready(self, D, now):
        """D 那天可以交易了嗎 → (前一個交易日, "go"＝名次準備好了／"wait"＝還在等資料／"skip"＝電腦關太久，缺的資料補不回來)"""
        P = self.prev_trading(D)
        if model_data() is None:                         # 找不到模型檔：先暫停，等它回來
            return P, "wait"
        if P and P in self.brain["ranks"]:
            return P, "go"
        if any(s < D for s in self.missing(now)) or (P and P > self.brain["done"]):
            return P, "wait"
        return P, "skip"

    def advance(self, now):
        """把該做的交易依序做完：電腦沒開的日子用估算價格補做，今天的用即時價格。
        10:00 一支一支看手上的股票（續抱或賣），還有空位的話 11:00 挑新的"""
        st, mk = self.state, self.market
        ev = []
        today, mins = ymd(now.date()), now.hour * 60 + now.minute
        todo = [d for d in mk.dates() if d > st["last_day"]]
        if now.weekday() < 5 and today > st["last_day"] and today not in mk.days and today not in mk.closed():
            todo.append(today)

        def ask(codes):                                          # 今天的即時行情；連不到、今天其實休市 = None
            q = self.quotes(codes)
            if q and q["date"] and q["date"] != D:
                mk.mark_closed(D)
                self.market_dirty = True
                ev.append({"type": "closed", "date": D})
                return None
            return q

        for D in todo:
            P, state = self.ready(D, now)
            if state == "wait":
                break
            if state == "skip":
                for pos in bag(st):
                    if pos["date"] < D:
                        pos["held"] = pos.get("held", 0) + 1
                        self.follow(pos, D)
                st["last_day"] = D
                continue
            cached = D in mk.days
            s = self.active()
            old = self.unseen(D)
            if old:                                              # ---- 10:00 手上的股票：續抱還是賣 ----
                q = ask([p["code"] for p in old]) if not cached and SELL_START <= mins < MARKET_CLOSE else None
                if not cached and not q:
                    break
                ev += [e for e in [self.check(p, D, P, s, now, q) for p in old] if e]
                if self.unseen(D):                               # 還有股票沒有成交價：等一下再看
                    break
            if self.free() and self.us_wait(D):                  # 美股保險打開：先等昨晚的 S&P 500
                break
            while self.free():                                   # ---- 11:00 挑股票，把空位補滿 ----
                q = ask(self.short_list(P, N_CANDIDATES)) if not cached and BUY_START <= mins <= BUY_END else None
                if not cached and not q:                         # 還沒 11:00，或電腦 13:25 以後才開 → 等收盤資料出來再估算
                    return ev
                ev.append(self.apply_decision(self.insure(self.decide(D, P, q)), now, s))
                if ev[-1]["type"] == "rest":
                    break
            st["last_day"] = D
        return ev

    def check(self, pos, D, P, s, now, q=None):
        """10:00 看一支手上的股票，續抱還是賣。q = 即時行情；沒有就用那天的收盤資料估算。還沒有成交價回傳 None"""
        live = q is not None
        if live:
            one = q["q"].get(pos["code"]) or {}
            price, op, ref = one.get("price"), None, one.get("prev")
            if not price:
                return None
            stuck = bool(one.get("down")) and price <= one["down"] + 1e-6
        else:
            r = self.market.row(D, pos["code"])
            if r is None:                                        # 那天沒有成交（暫停交易）→ 續抱；一直沒有 → 可能下市了
                pos["am"], pos["gone"] = D, pos.get("gone", 0) + 1
                pos["held"], pos["k"] = pos.get("held", 0) + 1, pos.get("k", pos.get("held", 0)) + 1
                px = pos.get("last") or pos["price"]
                return (self.sell(pos, px, D, False, now, "gone", None, s) if pos["gone"] >= GONE_DAYS
                        else self.hold(pos, px, D, False, now, "nodata", None, s))
            ref = (self.moves(self.dates().index(D)).get(pos["code"]) or (None,) * 3)[2]
            price, op = est_open_price(r), r[0]
            stuck = bool(ref) and est_noon_price(r) / ref - 1 <= -LOCKED
        pos["am"] = D
        self.follow(pos, D, ref, op)
        go, why, info, chg = self.morning(pos, s, P, price, op)
        pos["last"] = round(price, 2)
        if go and stuck:                                         # 跌停鎖住，賣不掉
            go, why = False, "lockdn"
        return (self.sell if go else self.hold)(pos, price, D, live, now, why, info, s, chg)

    def short_list(self, P, n):
        """照排名往下數：安全規則沒擋、手上沒有、至少買得起 1 股的前 n 支"""
        cash, cfg = self.budget(), self.cfg()
        bad, out = set(self.brain["ranks"][P]["f"]) | {p["code"] for p in bag(self.state)}, []
        for c in self.order(P):
            px = (self.market.row(P, c) or (0, 0, 0, 0))[3] * 1.02 * (1 + cfg["slip"])
            if c not in bad and 0 < px and px + fee(px, cfg) <= cash + 1e-9:
                out.append(c)
                if len(out) >= n:
                    break
        return out

    def decide(self, D, P, quotes=None):
        """11:00 挑股票：照名次往下找，第一支買得到、買得起的。quotes = 即時行情；沒有就用那天的收盤資料估算"""
        mk, cfg, cash = self.market, self.cfg(), self.budget()
        live = quotes is not None
        own = [i["rank"] for i in (self.info(P, p["code"]) for p in bag(self.state)) if i and i["rank"]]      # 手上那一支今天第幾名
        res = {"date": D, "live": live, "P": P, "pick": None, "rest": True, "cost": None, "exp": None, "why": "money", "top": []}
        codes = self.short_list(P, N_CANDIDATES if live else 200)
        if not codes:
            return res
        res["why"] = "noquote"
        mv = {} if live else self.moves(self.dates().index(D))
        for c in codes:
            if live:
                q = quotes["q"].get(c) or {}
                price = q.get("price")
                if not price or (q.get("up") and price >= q["up"] - 1e-6):
                    continue                                     # 沒有報價，或漲停（零股幾乎買不到）
            else:
                r = mk.row(D, c)
                if not r:
                    continue
                price, ref = est_noon_price(r), (mv.get(c) or (None,) * 3)[2]
                if ref and price / ref - 1 >= LOCKED:
                    continue
            if plan_buy(cash, price, cfg)["shares"] < 1:
                res["why"] = "money"
                continue
            i = self.info(P, c)
            k = len(res["top"]) + 1 + sum(r < i["rank"] for r in own)
            gain, win = rank_gain(k)                             # 過去十年：買得到、買得起的第 k 名
            gain0, win0 = rank_gain(k, exam=old_exam())          # 模型沒學過的年份
            res["top"].append({"code": c, "name": mk.name(c), "price": round(price, 2), "rank": i["rank"], "n": i["n"],
                               "pct": i["pct"], "gain": gain, "win": win, "gain0": gain0, "win0": win0})
            if len(res["top"]) >= 3:
                break
        if not res["top"]:
            return res
        res["pick"] = res["top"][0]
        res["cost"] = cost_rate(cash, res["pick"]["price"], cfg)
        e = (evidence().get("strategies") or {}).get(self.active()["key"]) or {}
        if "er" in e:                                            # 過去十年，現在的賣法平均每筆賺幾 %（還沒扣成本）
            res["exp"] = e["er"] + EVAL_COST
        res["rest"] = res["exp"] is not None and res["exp"] < res["cost"] * float(cfg["margin"])
        res["why"] = "low" if res["rest"] else ""
        return res

    def reasons(self, P, code, n=4):
        """模型為什麼看好它 → (加分最多的線索, 最扣分的線索)。每一類線索最多說一個"""
        i = self.dates().index(P)
        X, raw = self.scores(i), self.table(i).get(code)
        if raw is None:
            return [], ""
        md, ch, x, w = model_data(), self.champ(), X[code], self.brain["w"].get(P) or self.brain["lin"]["w"]
        lin, keys = lambda v: [a * b for a, b in zip(v, x)], KEYS
        if ch in ("firm", "duo", "tree", "net"):
            c = tree_why(md["trees"], x)
            if ch != "tree":
                net = [sum(v) for v in zip(*(net_why(n, x) for n in md["nets"]))]
                s = self.model_scores(X, list(X), P)               # 兩種分數的單位不同，換成一樣的再加
                a, b = _sd(s["tree"]) or 1.0, _sd(s["net"]) or 1.0
                c = [p / a + q / b for p, q in zip(c, net)] if ch != "net" else net
            if ch == "firm":                                       # 股價走勢換成標準差 1 以後，再加公司成績
                sd, codes = spread(s["duo"]) or 1.0, list(X)
                c = [v / sd for v in c] + [FIRM_W * v for v in self.firm(P, codes)[1][code]]
                keys, raw = KEYS + FIRM_KEYS, raw + (self.market.firm(P).get(code) or [None] * len(FIRM))
        elif ch == "calm":
            c = [-v if k == "risk60" else 0.0 for k, v in zip(KEYS, x)]
        else:
            c = lin(w[ch])
        best, seen = [], set()
        for k in sorted(range(len(keys)), key=lambda k: -c[k]):
            if c[k] <= 0 or len(best) >= n:
                break
            if raw[k] is not None and FAMILY[keys[k]] not in seen:
                seen.add(FAMILY[keys[k]])
                best.append(reason_text(keys[k], raw[k]))
        low = min(range(len(keys)), key=lambda k: c[k])
        minus = reason_text(keys[low], raw[low]) if raw[low] is not None and c[low] < -0.25 * max(c) else ""
        return best, minus

    def note_day(self, D, rec):
        """每天做了什麼（復盤用）。同一天做好幾件事：最重要的留著（買 > 休息 > 賣 > 續抱），did 記全部"""
        days, order = self.state["days"], ("hold", "sell", "rest", "buy")
        was = days.get(D)
        did = (was.get("did") or [was["kind"]] if was else []) + [rec["kind"]]
        days[D] = dict(rec if not was or order.index(rec["kind"]) >= order.index(was["kind"]) else was, did=did)
        for old in sorted(days)[:-60]:
            del days[old]

    def apply_decision(self, dec, now, s=None):
        st, cfg = self.state, self.cfg()
        s = s or self.active()
        D, best, live = dec["date"], dec["pick"], dec["live"]
        rec = {"live": live, "cash": round(st["cash"], 2), "cost": dec["cost"], "strategy": s["key"]}
        ev = {"date": D, "live": live, "cost": dec["cost"], "exp": dec["exp"], "top": dec["top"], "time": now.strftime("%H:%M") if live else "11:00",
              "round": st["round"], "strategy": s["key"], "model": self.champ(),
              "have": len(bag(st)), "slots": self.slots()}       # 手上已經有幾支、最多同時抱幾支
        if "us" in dec:                                          # 美股保險打開的時候才有
            rec["us"] = ev["us"] = dec["us"]
        if best:
            good, minus = self.reasons(dec["P"], best["code"])
            rec["fav"] = ev["fav"] = dict(best, reasons=good, minus=minus)
        if best and not dec["rest"]:
            b = plan_buy(self.budget(), best["price"], cfg)
            st["no"] = st.get("no", 0) + 1                       # 第幾件買賣（手機通知照這個排順序）
            pos = {"code": best["code"], "name": best["name"], "date": D, "time": ev["time"], "price": best["price"],
                   "px": b["px"], "shares": b["shares"], "amount": b["amount"], "fee": b["fee"],
                   "cost": b["amount"] + b["fee"], "rank": best["rank"], "n": best["n"], "gain": best["gain"], "win": best["win"],
                   "reasons": ev["fav"]["reasons"], "est": not live, "round": st["round"], "held": 0, "k": 0, "seen": D,
                   "last": best["price"], "strategy": s["key"], "plan": plan_text(s["key"], D), "model": self.champ(), "no": st["no"]}
            st["cash"] -= pos["cost"]
            st["pos2" if st["pos"] else "pos"] = pos
            rec["kind"] = "buy"
            ev.update(type="buy", pos=copy.deepcopy(pos), cash=st["cash"], plan=pos["plan"])
        else:
            rec["kind"] = "rest"
            rec["why"] = dec["why"] or "low"
            ev.update(type="rest", why=rec["why"], cash=st["cash"])
        self.note_day(D, rec)
        was = st.get("last_pick") or {}
        if was.get("date") != D:
            st["last_pick"] = ev
        elif ev["type"] == "buy":                                # 同一天買第二支：兩張選股卡都留著；第二支休息的話，留著買的那張
            st["last_pick"] = dict(ev, prev=was if was["type"] == "buy" else None)
        return ev

    def first_pick(self, P):
        """今天排第 1 名的股票（續抱的時候一起說）"""
        rk = self.brain["ranks"].get(P)
        if not rk:
            return None
        bad = set(rk["f"])
        c = next((c for c in self.order(P) if c not in bad), None)
        return {"code": c, "name": self.market.name(c)} if c else None

    def hold(self, pos, price, D, live, now, why, info, s, chg=None):
        """10:00 決定續抱"""
        st, cfg = self.state, self.cfg()
        if chg is None:
            chg = (price * pos.get("adj", 1.0) + pos.get("div", 0.0)) / pos["price"] - 1
        net = sell_result(pos["shares"] * pos.get("adj", 1.0), price, cfg)["net"] + pos["shares"] * pos.get("div", 0.0)
        first = self.first_pick(self.prev_trading(D))
        if first and any(p is not pos and p["code"] == first["code"] for p in bag(st)):
            first = None                                         # 今天的第 1 名就是手上的另一支：不用說為什麼不換
        ev = {"type": "hold", "date": D, "live": live, "time": now.strftime("%H:%M") if live else "10:00",
              "pos": copy.deepcopy(pos), "price": round(price, 2), "chg": chg, "pnl": net - pos["cost"], "held": pos["held"], "why": why,
              "why_text": exit_text(why, s, info, chg), "info": info, "first": first, "strategy": s["key"],
              "left": max(s["max"] - pos.get("k", pos["held"]), 0), "cash": st["cash"], "round": st["round"]}
        self.note_day(D, {"kind": "hold", "live": live, "code": pos["code"], "name": pos["name"], "price": round(price, 2),
                          "chg": chg, "held": pos["held"], "why": why, "info": info, "strategy": s["key"]})
        st["last_hold2" if pos is st.get("pos2") else "last_hold"] = ev
        return ev

    def sell(self, pos, price, D, live, now, why, info, s, chg=None):
        """賣掉手上的一支；另一支（如果有）往前移"""
        st, cfg = self.state, self.cfg()
        shares, div = pos["shares"] * pos.get("adj", 1.0), round(pos["shares"] * pos.get("div", 0.0), 2)
        s_ = sell_result(shares, price, cfg)
        before = state_value(st)                                 # 另一支還沒賣的照買進的錢算
        net = s_["net"] + div
        pnl = net - pos["cost"]
        slip = pos["shares"] * (pos["px"] - pos["price"]) + shares * (price - s_["px"])
        if chg is None:
            chg = (price * pos.get("adj", 1.0) + pos.get("div", 0.0)) / pos["price"] - 1
        trade = dict(pos, sell_date=D, sell_time=now.strftime("%H:%M") if live else "10:00", sell_price=round(price, 2),
                     sell_px=s_["px"], sell_amount=s_["amount"], sell_fee=s_["fee"], tax=s_["tax"], net=net, dividend=div,
                     pnl=pnl, pnl_pct=pnl / pos["cost"] if pos["cost"] else 0.0, chg=chg, sell_est=not live, slip=slip,
                     held=pos.get("held", 1), why=why, why_text=exit_text(why, s, info, chg), sell_info=info, sell_strategy=s["key"])
        st["no"] = trade["sold"] = st.get("no", 0) + 1
        st["cash"] += net
        if pos is st["pos"]:
            st["pos"], st["last_hold"] = st.get("pos2"), st.get("last_hold2") or st["last_hold"]
        st["pos2"] = st["last_hold2"] = None
        st["trades"].append(trade)
        st["trades"] = st["trades"][-400:]
        cash = state_value(st)
        ev = {"type": "sell", "live": live, "trade": trade, "before": before, "after": cash, "rest": [f"{p['code']} {p['name']}" for p in bag(st)],
              "round": st["round"], "stage_up": "", "broke": 0, "goal": False}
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
        if cash < BROKE_BELOW and not bag(st):                   # 賠光 → 直接開始下一輪
            rnd["end"] = D
            st["round"] += 1
            st["cash"] = float(START_CASH)
            st["stage"] = st["best_stage"] = 0
            st["rounds"].append({"round": st["round"], "start": D, "end": "", "peak": float(START_CASH)})
            ev["broke"] = st["round"]
        self.note_day(D, {"kind": "sell", "live": live, "code": pos["code"], "name": pos["name"]})      # 同一天 11:00 挑新的會蓋掉
        st["value_hist"] = ([x for x in st["value_hist"] if x[0] != D] + [[D, round(state_value(st), 2)]])[-500:]      # 同一天賣兩支：記最後的
        was = st.get("last_sell") or {}
        st["last_sell"] = dict(ev, prev=was) if (was.get("trade") or {}).get("sell_date") == D and not was.get("prev") else ev
        return ev

    # ---------- 資產總覽（證券 App 常見的欄位；畫面用，隨時可以問） ----------
    def look(self):
        """問證交所手上股票的即時股價（視窗打開的時候在背景問）→ 有沒有問到"""
        codes = [p["code"] for p in bag(self.view)]
        r, now, got, ok = self.quotes(codes) if codes else None, now_tw(), dict(self.quote or {}), False
        for c in codes if r and r.get("date") else ():
            q = r["q"].get(c) or {}
            price = q.get("price") or q.get("prev")          # 開盤前還沒有成交：先用昨天的收盤價
            if price:                                        # 沒有寫時間就當作現在（以前的日子當作收盤）
                when = q.get("time") or (now.strftime("%H:%M:%S") if r["date"] == ymd(now.date()) else "13:30:00")
                got[c], ok = {"date": r["date"], "time": when, "price": price, "ref": q.get("prev")}, True
        self.quote = {c: x for c, x in got.items() if c in codes}
        return ok

    def ref_price(self, code, D):
        """D 那天漲跌是跟哪個價格比：前一個交易日的收盤價（除權息那天是參考價）；不知道 = None"""
        r, ex = self.market.row(D, code), (self.market.ex.get(D) or {}).get(code)
        if r and r[6] is not None:
            return r[3] - r[6]
        P = None if ex else self.prev_trading(D)
        return ex[1] if ex else (self.market.row(P, code) or (None,) * 4)[3] if P else None

    def newest_price(self, v, pos):
        """手上這支股票最新知道的價格 → {"date", "time", "price", "ref", "src"}：即時行情、收盤價、上次 10:00 看的、買進價，挑時間最晚的"""
        mk, lh, q = self.market, last_hold(v, pos), (self.quote or {}).get(pos["code"])
        out = [(pos["date"], pos.get("time") or "11:00", 0, pos["price"], None, "buy")]
        if lh and lh.get("why") != "nodata":               # 停牌那天沒有新的價格
            out.append((lh["date"], lh.get("time") or "10:00", 1, lh["price"], None, "look"))
        D = next((D for D in reversed(mk.dates()) if mk.row(D, pos["code"])), "")
        if D >= pos["date"]:
            out.append((D, "13:30:00", 2, mk.row(D, pos["code"])[3], None, "close"))
        if q:
            out.append((q["date"], q["time"], 3, q["price"], q["ref"], "live"))
        day, t, _, price, ref, src = max(out, key=lambda x: x[:3])
        return {"date": day, "time": t, "price": price, "ref": ref or self.ref_price(pos["code"], day), "src": src}

    def overview(self, v=None, now=None):
        """資產總覽：總資產 = 現金 + 股票現值。現值 = 現在賣掉拿得回多少（已經扣掉手續費、稅、零股價差，加上還沒領的股息），
        所以 總資產 = 本金 + 已實現損益 + 未實現損益，跟真的賣掉以後的錢接得起來"""
        now, cfg = now or now_tw(), self.cfg()
        v = v or self.view or blank_view(now)
        cash, own = float(v["cash"]), [(p, self.newest_price(v, p)) for p in bag(v)]
        D = max([x["date"] for _, x in own] or [ymd(now.date())])      # 今日損益是哪一天的
        old = cash                                               # 前一個交易日收盤時的總資產（算今天賺賠）
        o = {"cash": cash, "stock": 0.0, "real": state_value(v) - START_CASH,      # 賣掉的都已經變成現金了：現金＋買股票花的錢－本金
             "unreal": 0.0, "unreal_pct": 0.0, "list": [], "day": D,
             "sold": sum(t.get("round", 1) == v.get("round", 1) for t in v.get("trades") or [])}
        for pos, x in own:
            p, price, ref = dict(pos), x["price"], x["ref"]
            if x["date"] > (p.get("seen") or p["date"]):
                self.follow(p, x["date"], ref)                   # 除權息、減資：跟 10:00 看的時候算法一樣（改的是複製品）
            shares, div = p["shares"] * p.get("adj", 1.0), p["shares"] * p.get("div", 0.0)
            net = sell_result(shares, price, cfg)["net"] + div
            chg = price - ref if ref else None
            o["list"].append(dict(x, code=pos["code"], name=pos["name"], shares=shares, avg=pos["cost"] / shares, held=pos.get("held", 0), bought=pos["date"],
                                  chg=chg, chg_pct=chg / ref if ref else None, value=shares * price, div=div, cost=pos["cost"], net=net,
                                  unreal=net - pos["cost"], unreal_pct=net / pos["cost"] - 1))
            o["stock"] += net
            old += pos["cost"] if pos["date"] == D else sell_result(shares, ref or price, cfg)["net"] + div if x["date"] == D else net
        for t in v.get("trades") or []:
            if t["sell_date"] == D and t.get("round", 1) == v.get("round", 1):          # 今天 10:00 賣掉的
                old += sell_result(t["shares"] * t.get("adj", 1.0), self.ref_price(t["code"], D) or t["sell_price"], cfg)["net"] + t.get("dividend", 0) - t["net"]
        if own:
            cost = sum(p["cost"] for p, _ in own)
            o["unreal"], o["unreal_pct"] = o["stock"] - cost, o["stock"] / cost - 1
        o["total"] = cash + o["stock"]
        o["gain"], o["today"] = o["total"] - START_CASH, o["total"] - old
        o["today_pct"] = o["today"] / old
        return o

    def daily(self):
        """每個交易日收盤時的總資產 → [[日期, 金額]]。記過的不再改；還沒記的用買賣紀錄和電腦裡的股價算，
        算法跟資產總覽一樣：手上的股票算「那天收盤賣掉拿得回多少」"""
        st, mk, cfg = self.state, self.market, self.cfg()
        rnd = st["rounds"][-1]
        days = [D for D in mk.dates() if rnd["start"] <= D <= st["last_day"]]      # 那天的買賣做完了才算
        out = {D: state_value(st) for D in days}             # 從現在的錢往回推
        for p in [t for t in st["trades"] if t.get("round", 1) == rnd["round"]] + bag(st):
            last = dict(p, seen=p.get("seen") or p["date"])  # 配息、減資算到最後一次 10:00 看的那天
            q, net = dict(last, seen=p["date"], adj=1.0, div=0.0), p["cost"]      # 那天以前的，從買進重新算
            for D in days:
                if D >= p.get("sell_date", "9"):
                    break                                    # 已經賣掉：賺賠算在現金裡了
                out[D] -= p.get("pnl", 0.0)                  # 那天還沒賣，不知道會賺賠多少
                if D < p["date"]:
                    continue
                r = mk.row(D, p["code"])
                if r:                                        # 那天停牌、沒有成交：用上一次的收盤價
                    q = last if last["seen"] <= D else q
                    if D > q["seen"]:
                        self.follow(q, D, self.ref_price(p["code"], D), r[0])
                    net = sell_result(p["shares"] * q.get("adj", 1.0), r[3], cfg)["net"] + p["shares"] * q.get("div", 0.0)
                out[D] += net - p["cost"]
        out = {D: round(v, 2) for D, v in out.items()}
        out.update(st.get("daily") or [])
        return [[D, v] for D, v in sorted(out.items())][-KEEP_HIST:]

    def worth_now(self):
        """手上每一支照最新收盤價賣掉的話 → [(那一支, 含息漲跌, 扣掉成本以後賺賠幾元)]；沒有收盤價的不算"""
        out = []
        for pos in bag(self.state):
            r = next((x for x in (self.market.row(d, pos["code"]) for d in reversed(self.market.dates())) if x), None)
            if r:
                adj, div = pos.get("adj", 1.0), pos.get("div", 0.0)
                net = sell_result(pos["shares"] * adj, r[3], self.cfg())["net"] + pos["shares"] * div
                out.append((pos, (r[3] * adj + div) / pos["price"] - 1, net - pos["cost"]))
        return out

    # ---------- 每週：要不要換學法、換賣法，寫復盤報告 ----------
    def review(self, now):
        """十年歷史＋上線以後的成績合起來比。只看最近幾個月就換，十年檢驗下來準度反而少 1～2 分，所以門檻看的是合起來的成績"""
        b, today, n = self.brain, ymd(now.date()), live_days(self.brain)
        ev, chk = [], {"date": today, "n": n}
        mt, st = model_table(b), strategy_table(b)
        for kind, cur, table, need in (("model", self.champ(), mt, TOUR_GAIN), ("strategy", self.active()["key"], st, SWITCH_MARGIN)):
            v = {k: x["all"] for k, x in table.items() if x["all"] is not None}
            if cur not in v:
                continue
            best = max(v, key=lambda k: (v[k], k == cur))
            gain = v[best] - v[cur]
            go = best != cur and gain >= need and n >= LIVE_MIN and not (kind == "strategy" and self.locked())
            chk[kind] = {"cur": cur, "best": best, "gain": gain, "switched": go}
            if go:
                b["champ" if kind == "model" else "active"] = best
                b["champ_since" if kind == "model" else "active_since"] = today
                b["hist"] = (b["hist"] + [{"date": today, "kind": kind, "from": cur, "to": best, "gain": gain, "n": n}])[-30:]
                ev.append({"type": kind, "from": cur, "to": best, "gain": gain, "n": n})
        b["check"] = chk
        self.brain_dirty = True
        return ev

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
        st, ev = self.state, []
        pend = self.pending_weeks(now)
        for i, mon in enumerate(pend):
            wk = week_id(mon)
            sw = self.review(now) if i == len(pend) - 1 else []         # 每週六決定一次要不要換
            rep = self.make_report(mon, now, sw)
            st["reports"][wk] = rep
            for old in sorted(st["reports"])[:-30]:
                del st["reports"][old]
            try:
                (self.dir / "reports").mkdir(parents=True, exist_ok=True)
                (self.dir / "reports" / f"{wk}.txt").write_text(report_text(rep), encoding="utf-8")
            except OSError as err:
                print("[買房基金] 寫入復盤報告失敗：", err)
            ev += sw + [{"type": "report", "week": wk}]
        return ev

    def strategy_lines(self, sw):
        """賣法比較的白話說明"""
        b, act, ev = self.brain, self.active(), evidence()
        t = strategy_table(b)
        n = live_days(b)
        lines = [f"現在用的賣法：「{act['name']}」（{'你在設定裡指定的' if self.locked() else '寵物自己選的'}）：{act['desc']}"]
        for s in sorted(STRATEGIES, key=lambda s: -(t[s["key"]].get("all") or -9)):
            x = t[s["key"]]
            if x.get("month") is None:
                continue
            lines.append(strategy_line(s, x, n) + ("　← 現在用的" if s["key"] == act["key"] else ""))
        if ev.get("index") is not None:
            lines.append(f"（{ev['first']}～{ev['last']} 年每個交易日都假裝買前 {EVAL_TOP} 名、扣掉成本；同一段時間，大盤不算股息每個月 {ev['index'] * 100:+.1f}%、"
                         f"隨便選 {ev['random'] * 100:+.1f}%。這是用過去的股價模擬的，以後不一定一樣）")
        x = next((e for e in sw if e["type"] == "strategy"), None)
        c = (b.get("check") or {}).get("strategy") or {}
        if x:
            lines.append(f"這週換賣法：從「{STRAT[x['from']]['name']}」換成「{STRAT[x['to']]['name']}」"
                         f"（歷史＋上線後合起來，每個月多 {x['gain'] * 100:.2f} 個百分點）")
        elif self.locked():
            lines.append("你在設定裡指定了賣法，寵物只比較、不會自己換（house_strategy 改成 auto 就會自己選）")
        elif c and c["best"] != c["cur"]:
            lines.append(f"「{STRAT[c['best']]['name']}」每個月多 {c['gain'] * 100:.2f} 個百分點，還沒超過門檻"
                         f"（{SWITCH_MARGIN * 100:.1f} 個百分點、上線滿 {LIVE_MIN} 個交易日），先不換，避免只是運氣好")
        elif c:
            lines.append("現在用的賣法就是成績最好的，繼續用")
        return lines

    def model_lines(self, sw):
        """學法比較的白話說明"""
        b, ch = self.brain, self.champ()
        t = model_table(b)
        lines = [f"現在用的學法：「{MODEL[ch]['name']}」：{MODEL[ch]['desc']}"]
        for m in sorted(MODELS, key=lambda m: -(t[m["key"]]["all"] or -9)):
            if t[m["key"]]["hist"] is not None:
                lines.append(model_line(m, t[m["key"]]) + ("　← 現在用的" if m["key"] == ch else ""))
        lines.append("（準度 = 預測的排名跟真正漲跌的排名有多像：0 分跟亂猜一樣、100 分全對；好的選股模型大約 3～10 分。"
                     "右鍵 → 寵物買房基金 → 台股支線 → 模型比較 有每天的準度小圖）")
        x = next((e for e in sw if e["type"] == "model"), None)
        c = (b.get("check") or {}).get("model") or {}
        if x:
            lines.append(f"這週換學法：從「{MODEL[x['from']]['name']}」換成「{MODEL[x['to']]['name']}」"
                         f"（歷史＋上線後合起來，準度多 {x['gain'] * 100:.1f} 分）")
        elif c and c["best"] != c["cur"]:
            lines.append(f"「{MODEL[c['best']]['name']}」多 {c['gain'] * 100:.1f} 分，還沒超過門檻（{TOUR_GAIN * 100:.1f} 分、"
                         f"上線滿 {LIVE_MIN} 個交易日），先不換。用十年歷史試過：只看最近幾個月就換，準度反而會少 1～2 分")
        elif c:
            lines.append("現在用的學法就是最準的，繼續用")
        return lines

    def make_report(self, mon, now, sw=()):
        st, mk, b = self.state, self.market, self.brain
        act = self.active()
        wdates = [ymd(mon + datetime.timedelta(days=i)) for i in range(5)]
        fri = wdates[-1]
        week = lambda D: wdates[0] <= (D or "") <= fri
        decs = [(d, st["days"][d]) for d in wdates if d in st["days"]]
        trades = [t for t in st["trades"] if week(t["sell_date"])]
        pnl = sum(t["pnl"] for t in trades)
        fees, taxes = sum(t["fee"] + t["sell_fee"] for t in trades), sum(t["tax"] for t in trades)
        slips, divs = sum(t.get("slip", 0) for t in trades), sum(t.get("dividend", 0) for t in trades)
        wins = sum(1 for t in trades if t["pnl"] > 0)
        rest, did = [(d, r) for d, r in decs if r["kind"] == "rest"], [r.get("did") or [r["kind"]] for _, r in decs]
        value, own, sections = state_value(st), bag(st), []

        lines = []
        if any(week(r.get("end")) for r in st["rounds"]):
            lines.append(f"這週賠光了一次，第 {st['round']} 輪重新從 1,000 元開始")
        else:
            start = value - pnl
            lines.append(f"買房基金{'（只算已經賣掉的）' if own else ''}：{start:,.0f} → {value:,.0f} 元（{pnl:+,.0f} 元，{pnl / start * 100 if start else 0:+.2f}%）")
        worth = self.worth_now()
        total = value + sum(x[2] for x in worth)
        for pos, chg, gain in worth:
            lines.append(f"還沒賣的 {pos['code']} {pos['name']}：照最新收盤價 {chg * 100:+.2f}%，現在賣掉（扣成本）會{'賺' if gain >= 0 else '賠'} {abs(gain):,.0f} 元")
        if worth:
            lines.append(f"總資產（現金＋股票）：{total:,.0f} 元（比本金 {total - START_CASH:+,.0f} 元）")
        inside = [d for d in wdates if d in mk.days]
        P = self.prev_trading(inside[0]) if inside else None
        if P and mk.days[P].get("idx") and mk.days[inside[-1]].get("idx"):
            lines.append(f"大盤（加權指數）：{(mk.days[inside[-1]]['idx'] / mk.days[P]['idx'] - 1) * 100:+.2f}%")
        lines.append(f"賣出 {len(trades)} 筆（賺 {wins}、賠 {len(trades) - wins}），買進 {sum(x.count('buy') for x in did)} 筆、"
                     f"續抱 {sum('hold' in x for x in did)} 天、休息 {len(rest)} 天")
        if trades:
            lines.append(f"成本：手續費 {fees} 元、證交稅 {taxes} 元、零股價差約 {slips:.0f} 元" + (f"；領到股息 {divs:,.0f} 元" if divs else ""))
        if self.us_on():
            lines.append("美股保險開著：" + us_text(self.us_now(now)))
        lines.append(f"房子進度：{STAGES[stage_of(total)][1]}（{total:,.0f} / {GOAL:,} 元）")
        sections.append(("一、本週成績", lines))

        lines = []
        for t in trades:
            mark = "（估）" if t.get("est") or t.get("sell_est") else ""
            lines.append(f"{day_label(t['date'])} 買 {t['code']} {t['name']} {t['shares']} 股 @ {t['price']:,.2f} → "
                         f"{mmdd(t['sell_date'])} 賣 @ {t['sell_price']:,.2f}（抱 {t.get('held', 1)} 天）："
                         f"{t['pnl']:+,.0f} 元（{t['pnl_pct'] * 100:+.2f}%）{mark}")
            lines.append("　為什麼買：" + "、".join(t.get("reasons") or ["（沒有紀錄）"]))
            if t.get("why_text"):
                lines.append("　為什麼賣：" + t["why_text"])
        for pos in own:
            lines.append(f"還在手上：{pos['code']} {pos['name']} {pos['shares']} 股 @ {pos['price']:,.2f}"
                         f"（{day_label(pos['date'])} 買，已經抱 {pos.get('held', 0)} 天）")
            lh = last_hold(st, pos)
            if lh and lh.get("info") and week(lh["date"]):
                lines.append("　最近的名次：" + rank_text(lh["info"]))
        if own:
            lines.append(f"　之後怎麼賣（賣法「{act['name']}」）：{act['desc']}")
        sections.append(("二、每一筆交易", lines or ["這週沒有賣出的交易"]))

        lines = []
        for d, r in rest:
            why = {"nodata": "證交所資料還在下載", "money": "錢不夠買 1 股", "noquote": "看好的股票都買不到（漲停或沒有報價）",
                   "us": f"美股保險（S&P 500 低於最近 {US_AVG} 天的平均，先不買新的）"}.get(r.get("why"), "預估賺不過買賣成本")
            fav = r.get("fav")
            lines.append(f"{day_label(d)}：{why}，休息" + (f"。最看好 {fav['code']} {fav['name']}" if fav else ""))
        sections.append(("三、休息的日子", lines or ["這週沒有休息的日子"]))

        lines, beats = [], []
        for D in sorted(b["ic"]):
            e = b["ic"][D]
            t = e.get("top")
            if not t or not week(e.get("on")):
                continue
            beats.append(t["beat"])
            lines.append(f"{day_label(D)} 看好的前 {len(t['codes'])} 名，抱 20 天平均 {t['avg'] * 100:+.2f}%（全部 {t['n']} 支平均 {t['all'] * 100:+.2f}%）；"
                         f"第 1 名 {t['codes'][0]} {mk.name(t['codes'][0])} {t['one'] * 100:+.2f}%，贏過 {t['beat'] * 100:.0f}% 的股票")
        sections.append(("四、後見之明：20 個交易日前看好的股票", lines or ["答案還沒出來：要等模型上線滿 20 個交易日"]))

        lines, got = [], [e for e in b["clue"].values() if week(e.get("on"))]
        if got:
            c = {k: sum(e["c"][i] for e in got) / len(got) for i, k in enumerate(KEYS)}
            shape = (model_data() or {}).get("shape") or {}
            top = sorted(KEYS, key=lambda k: -abs(c[k]))[:6]
            for k in top:
                diff = (shape.get(k) or [0.0])[-1] - (shape.get(k) or [0.0])[0]
                same = "跟模型想的一樣" if diff * c[k] > 0 and abs(diff) > 0.05 else "跟模型想的相反" if abs(diff) > 0.05 else "模型不太看這個"
                lines.append(f"{NAMES[k]}：越大越{'漲' if c[k] > 0 else '跌'}（相關 {c[k] * 100:+.0f} 分，{same}）")
            lines.append(f"（這週剛知道答案的 {len(got)} 天、每天大約 {sum(e['n'] for e in got) // len(got)} 支股票，抱 20 天的漲跌；"
                         "只有幾天的資料很容易是運氣，所以老師傅和神經網路不會因為這個就改）")
        sections.append(("五、線索檢討", lines or ["資料還不夠，下週再檢討"]))

        lines, days = [], [D for D in sorted(b["w"]) if D <= fri]
        old = [D for D in days if D < wdates[0]]
        if old and days[-1] >= wdates[0]:
            for m in MODELS:
                if m["key"] not in LEARNERS:
                    continue
                a, z = b["w"][old[-1]][m["key"]], b["w"][days[-1]][m["key"]]
                ks = sorted(range(len(KEYS)), key=lambda i: -abs(z[i] - a[i]))[:3]
                lines.append(f"「{m['name']}」改最多的：" + "、".join(
                    f"{NAMES[KEYS[i]]} {a[i] * 100:+.2f} → {z[i] * 100:+.2f}" for i in ks if abs(z[i] - a[i]) >= 5e-6))
            lines = [x for x in lines if not x.endswith("：")]
            lines.append("（數字 = 這個線索在當天的排名往上一級，抱 20 天預估多漲幾 %；老師傅和神經網路不會每天變，有新版才會換）")
        sections.append(("六、每天學的學法改了什麼", lines or ["還沒有新的答案，比重沒有變"]))

        sections.append(("七、賣法比較", self.strategy_lines(sw)))
        sections.append(("八、學法比較", self.model_lines(sw)))

        tips, tab, n = [], model_table(b)[self.champ()], live_days(b)
        gross = pnl + fees + taxes + slips
        if trades and fees + taxes + slips > max(gross, 0):
            tips.append(f"手續費、稅和零股價差一共約 {fees + taxes + slips:,.0f} 元{'，比賺的還多' if gross > 0 else ''}："
                        "每次買賣成本大約 0.7%，所以新模型抱比較久、少換股")
        safe = [t for t in trades if t.get("why") == "limdn"]
        if safe:
            tips.append(f"有 {len(safe)} 筆是安全規則賣掉的（平常日子只有它自己跌停過）：先保護本金")
        if beats:
            x = sum(beats) / len(beats)
            tips.append(f"20 天前的第 1 名平均贏過 {x * 100:.0f}% 的股票" + ("，選股有用" if x > 0.55 else "，這幾天運氣不好或市場風格不一樣" if x < 0.45 else "，跟一般股票差不多"))
        if n >= 20 and tab["live"] is not None and tab["hist"] is not None and tab["live"] < tab["hist"] / 3:
            tips.append(f"上線後準度 {tab['live'] * 100:.1f} 分，比十年平均 {tab['hist'] * 100:.1f} 分低：十年裡有 {100 - tab['hit0'] * 100:.0f}% 的日子比亂猜差，"
                        "先觀察，不急著換")
        if any(t.get("est") or t.get("sell_est") for t in trades):
            tips.append("有交易是電腦沒開時用估計價格算的：電腦開著的話 10:00、11:00 會用即時價格")
        if trades and wins < len(trades):
            win = (evidence().get("strategies") or {}).get(act["key"], {}).get("win")
            if win:
                tips.append(f"十年歷史裡大約 {win * 100:.0f}% 的買賣會賺、{100 - win * 100:.0f}% 會賠：賠一兩筆很正常，要看長期")
        saved = sum(r.get("why") == "us" for _, r in rest)
        if saved:
            tips.append(f"這週有 {saved} 天是美股保險先不買：S&P 500 回到最近 {US_AVG} 天的平均以上就會再買（右鍵 → 寵物買房基金 → 台股支線 → 美股保險 可以關掉）")
        elif len(rest) >= 3:
            tips.append("這週休息很多天：大多是資料還沒到齊，或看好的股票買不到")
        sections.append(("九、可以做得更好", tips[:5] or ["這週沒有特別要改的地方，繼續觀察"]))
        return {"week": week_id(mon), "title": f"買房基金｜{wk_title(mon)}復盤（{mmdd(wdates[0])}～{mmdd(fri)}）", "sections": sections,
                "created": ymd(now.date()), "pnl": pnl, "value": value, "strategy": act["key"], "us": self.us_on()}


def strategy_line(s, x, n):
    """一種賣法的成績（白話）"""
    line = (f"{s['name']}：十年歷史每個月 {x['month'] * 100:+.1f}%（平均每筆 {x['er'] * 100:+.1f}%、抱 {x['days']:.0f} 天、"
            f"{x['win'] * 100:.0f}% 賺錢）")
    if x.get("live") is not None and n >= LIVE_MIN:
        line += f"；上線後每個月 {x['live'] * 100:+.1f}%（賣掉 {x['trades']} 筆）"
    return line


def model_line(m, x):
    """一種學法的成績（白話）"""
    line = f"{m['name']}：十年歷史準度 {x['hist'] * 100:.1f} 分（{x['hit0'] * 100:.0f}% 的日子比亂猜準），照它選股每個月 {x['month'] * 100:+.1f}%"
    if x["live"] is not None:
        line += f"；上線後 {x['live'] * 100:+.1f} 分（{x['n']} 天）"
    return line


def wk_title(mon):
    return f"{mon.year} 年第 {mon.isocalendar()[1]} 週"


def report_text(rep):
    out = [rep["title"], ""]
    for title, lines in rep["sections"]:
        out.append(title)
        out.extend(f"  - {x}" for x in lines)
        out.append("")
    out.append("模擬交易遊戲（遊戲幣），不是投資建議。資料來源：臺灣證券交易所" + ("、Yahoo Finance（S&P 500）" if rep.get("us") else ""))
    return "\n".join(out)
