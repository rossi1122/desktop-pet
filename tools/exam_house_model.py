"""考試工具：用同一把尺檢驗「新資料」對買房基金的台股模型有沒有用（開發用：寵物自己不會執行，一般使用者不用安裝下面的套件）

    pip install numpy lightgbm numba duckdb
    python tools/exam_house_model.py fit 資料夾 now                          模型走一步、學一步打分數（now、old、otc 各一次，先 now；各要 5～10 分鐘）
    python tools/exam_house_model.py clue 資料夾 now 名字 線索.csv            把新資料照名次加分，看每個月差多少（大約 1 分鐘）
    python tools/exam_house_model.py build 資料夾 old daily.parquet          準備正式卷（old、otc 各一次；證交所、櫃買中心慢慢抓，各要 30～45 分鐘）
    python tools/exam_house_model.py join 資料夾 名字                        正式卷接起來，說過不過

「資料夾」是訓練工具 download、full 做好的那一個，daily.parquet 也是同一個檔（docs/HOUSE_FUND_RESEARCH.md 第十二節）。三份考卷都包含後來下市的公司：
    now  練習卷：上市 2017 年到現在，可以看很多次
    old  正式卷：上市 2006～2014-09，模型沒學過（用 now 的資料教）
    otc  正式卷：上櫃 2013 年到現在，在上櫃自己走一步、學一步
線索.csv 每一行「公布日,代號,數字」，例如 20260310,2330,12.5。公布日的下一個交易日才開始用（不會偷看未來），用到下一次公布為止，最多 400 天。
後面可以再加：low = 數字越小越好；price = 數字是「每股多少」，要先除以前一天的股價（例如每股現金流量）；zero = 沒有列出來的公司當成 0（例如被公告幾次）。

順序很重要：先把來源、方向、標準寫死 → now 過了 → 才考 old 和 otc，而且只考一次。
"""
import csv
import datetime
import functools
import gzip
import json
import math
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_house_model as tool  # noqa: E402

try:
    import numpy as np
except ImportError:                # 沒有裝也可以載入（測試只用得到不需要 numpy 的部分）
    np = None
hf, log = tool.hf, tool.log
POWERS = (0.15, 0.3)               # 力道：模型的分數（標準差 1）＋ 力道 × 線索的名次分數；兩種平均起來看，不挑最好的
SEEDS = tuple(range(1, 17))        # 16 組亂數，減少模型本身的運氣
KEEP = 400                         # 線索的數字最多用幾天（日曆天）
PRACTICE = dict(top5=0.08, top2=0.0, fake=0.5)             # 練習卷的標準：前 5、前 2 名每個月至少多幾個百分點；張冠李戴最多是真的幾倍
FINAL = dict(top5=0.08, t=2.0, game=0.0, lose=0.02)        # 正式卷的標準：接起來前 5 名、t 值、整局；五年後還在賠錢的機會最多多 2 個百分點
SHEETS = {"now": dict(name="練習卷：上市 2017 年到現在", first=2015, start="20170101", end="99999999"),
          "old": dict(name="正式卷：上市 2006～2014-09", first=2005, start="20060101", end="20140930", data=("20040201", "20141231")),
          "otc": dict(name="正式卷：上櫃 2013 年到現在", first=2011, start="20130101", end="99999999", data=("20101201", "99999999"))}
OTC_VALUE = "https://www.tpex.org.tw/www/zh-tw/afterTrading/peQryDate?date={}%2F{}%2F{}&cate=&id=&response=json"        # 上櫃本益比表（2011-12 起）
OTC_LIST = "https://www.tpex.org.tw/www/zh-tw/insti/qfii?type=Daily&date={}%2F{}%2F{}&id=&response=json"                  # 更早的只拿來當名單
OTC_REVENUE = "https://mopsov.twse.com.tw/nas/t21/otc/t21sc03_{}_{}_0.html"                                               # 上櫃每月營收


# ---------------- 不用另外裝套件的部分（tests/smoke_test.py 有測）----------------
def number(text):
    text = str(text).replace(",", "").strip()
    return float(text) if re.fullmatch(r"-?\d+(\.\d+)?", text) else None


def latest(rows, dates, keep=KEEP):
    """一家公司的 [(公布日, 數字)…] → 每個買進日可以用的數字：公布日的下一個交易日才開始用，最多用 keep 天，沒有就是 None"""
    rows, out, i, now = sorted(rows), [], 0, None
    for day in dates:
        while i < len(rows) and rows[i][0] < day:                              # 公布日當天還不能用
            now, i = rows[i], i + 1
        old = now and (hf.to_date(day) - hf.to_date(now[0])).days > keep
        out.append(None if now is None or old else now[1])
    return out


def block_t(values, size=60):
    """每 60 天平均成一塊再算 t 值（每天的成績前後很像，不能當成各自獨立）"""
    values = [v for v in values if v == v]
    n = max(len(values) // size, 2)
    cut = [round(i * len(values) / n) for i in range(n + 1)]
    parts = [sum(values[a:b]) / (b - a) for a, b in zip(cut, cut[1:])]
    mean = sum(parts) / n
    sd = math.sqrt(sum((p - mean) ** 2 for p in parts) / (n - 1))
    return mean / (sd / math.sqrt(n)) if sd else 0.0


def practice_passed(r):
    """練習卷過不過 → [(標準, 過不過)…]。r 的單位都是「每個月差幾個百分點」"""
    return [(f"前 5 名 {r['top5']:+.3f}（要 {PRACTICE['top5']:+.2f} 以上）", r["top5"] >= PRACTICE["top5"]),
            (f"前 2 名 {r['top2']:+.3f}（要 {PRACTICE['top2']:+.2f} 以上）", r["top2"] >= PRACTICE["top2"]),
            (f"張冠李戴 {r['fake']:+.3f}（要在真的 {PRACTICE['fake']:.0%} 以下）", r["fake"] <= max(r["top5"], 0) * PRACTICE["fake"])]


def final_passed(parts, t):
    """正式卷過不過。parts = [每一份的結果]，t = 前 5 名接起來的 t 值"""
    days = sum(p["days"] for p in parts)
    joined = {k: sum(p[k] * p["days"] for p in parts) / days for k in ("top5", "game", "fake")}
    lose = max(p["lose"] - p["lose0"] for p in parts)
    return [(f"接起來前 5 名 {joined['top5']:+.3f}（要 {FINAL['top5']:+.2f} 以上）", joined["top5"] >= FINAL["top5"]),
            (f"t 值 {t:+.2f}（要 {FINAL['t']} 以上）", t >= FINAL["t"]),
            ("每一份的前 5 名都要是正的：" + "、".join(f"{p['top5']:+.3f}" for p in parts), all(p["top5"] >= 0 for p in parts)),
            (f"照遊戲規則玩整局 {joined['game']:+.3f}（要 {FINAL['game']:+.2f} 以上）", joined["game"] >= FINAL["game"]),
            (f"五年後還在賠錢最多多 {lose:+.1%}（要在 {FINAL['lose']:.0%} 以下）", lose <= FINAL["lose"]),
            (f"張冠李戴 {joined['fake']:+.3f}（要在真的 {PRACTICE['fake']:.0%} 以下）", joined["fake"] <= max(joined["top5"], 0) * PRACTICE["fake"])]


def parse_otc_value(js):
    """櫃買中心的本益比表 → {代號: [獲利÷股價, 殖利率（%）, 淨值÷股價]}（跟 hf.parse_value 一樣）；外資持股表只有名單 → 三個都是 None"""
    table = js["tables"][0]
    names = [str(x) for x in table["fields"]]
    at = {k: next((i for i, x in enumerate(names) if k in x), None) for k in ("代號", "本益比", "殖利率", "淨值比")}
    out = {}
    for r in table["data"]:
        code = str(r[at["代號"]]).strip()
        if not re.fullmatch(r"[1-9]\d{3}", code):
            continue
        if at["本益比"] is None:
            out[code] = [None] * 3
            continue
        pe, dy, pb = (number(r[at[k]]) for k in ("本益比", "殖利率", "淨值比"))
        out[code] = [1 / pe if pe and pe > 0 else 0.0, dy or 0.0, 1 / pb if pb and pb > 0 else None]
    return out


def parse_otc_revenue(data):
    """公開資訊觀測站的上櫃每月營收網頁 → {代號: [這個月, 去年同月]}，單位千元"""
    out = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", data.decode("cp950", "replace"), re.S | re.I):
        cell = [re.sub(r"<[^>]+>|&nbsp;|\s", "", x) for x in re.findall(r"<t[dh][^>]*>(.*?)(?=<t[dh]|$)", row, re.S | re.I)]
        if len(cell) >= 6 and re.fullmatch(r"\d{4}", cell[0]):
            now, ago = number(cell[2]), number(cell[4])
            if now is not None and ago is not None:
                out[cell[0]] = [round(now), round(ago)]
    return out


# ---------------- 準備正式卷 ----------------
def index_days(start):
    """大盤指數（Yahoo）→ {日期: [收, 收, 收, 收, 0, 收]}"""
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/%5ETWII?period1={int(datetime.datetime.strptime(start, '%Y%m%d').timestamp())}"
           f"&period2={int(time.time())}&interval=1d")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
        return tool.parse_chart(json.loads(r.read()), index=True)


def otc_page(url):
    data = hf.HTTP_FILE(url)
    if len(data) < 50_000:                                                     # 被擋的時候回的是很短的網頁
        raise ValueError("上櫃營收的網頁不完整")
    return data


def monthly(sheet, ym, day):
    """那個月的營收、月底（day 那天）的本益比表 → (營收, 本益比表)；還沒有本益比表的年代就是 {}"""
    if sheet == "old":
        rev = tool.twse(hf.REV_URL.format(ym=ym), lambda url: hf.parse_revenue(hf.HTTP_FILE(url))[1])
        return rev, hf.parse_value(tool.twse(hf.VAL_URLS[0].format(date=day))) if ym >= "200509" else {}
    rev = parse_otc_revenue(tool.twse(OTC_REVENUE.format(int(ym[:4]) - 1911, int(ym[4:])), otc_page))
    return rev, parse_otc_value(tool.twse((OTC_VALUE if ym >= "201112" else OTC_LIST).format(day[:4], day[4:6], day[6:])))


def build(folder, sheet, parquet):
    """抓名單、營收、本益比表（抓過的會跳過），再把完整股價換成訓練工具的格式 → 資料夾/考卷/"""
    where, (first, last) = Path(folder) / sheet, SHEETS[sheet]["data"]
    (where / "firm").mkdir(parents=True, exist_ok=True)
    index = {d: v for d, v in index_days("20031201").items() if first <= d <= last}
    (where / "TWII.json.gz").write_bytes(gzip.compress(json.dumps(index).encode(), 5))
    ends = {d[:6]: d for d in sorted(index)}
    for ym in sorted(ends)[:None if sheet == "old" else -2]:                   # 最近兩個月的營收可能還沒公布
        files = [where / "firm" / f"rev_{ym}.json.gz", where / "firm" / f"val_{ends[ym]}.json.gz"]
        if all(p.exists() for p in files[:1 if sheet == "old" and ym < "200509" else 2]):
            continue
        for path, data in zip(files, monthly(sheet, ym, ends[ym])):
            if data:
                path.write_bytes(gzip.compress(json.dumps(data).encode(), 5))
            elif "val" not in path.name or ym >= "200509":
                log(ym, path.name, "沒有資料")
        if ym.endswith("12"):
            log("抓到", ym)
    tool.full(where, parquet, first, last, ("91",) if sheet == "old" else ())


# ---------------- 讓模型打分數 ----------------
def walk(job):
    return job, tool.walk(job)


def teach(job):
    """old：用 now 的全部資料教一次，考從來沒學過的 2006～2014 年"""
    kind, _, seed = job
    G = tool.G
    rows = np.where(np.isfinite(G["target"]))[0]
    if kind == "net":
        return job, (kind, 0, len(G["ask"]), tool.net_all(tool.fit_net(rows, seed), G["ask"]))
    return job, (kind, 0, len(G["ask"]), tool.fit(rows, 1, seed).predict(G["ask"], num_threads=1))


def fit(folder, sheet):
    """算線索 → 16 組亂數的樹和神經網路打分數 → 資料夾/exam_考卷.npz"""
    s, folder = SHEETS[sheet], Path(folder)
    if sheet == "old" and not (folder / "exam_now.npz").exists():
        raise SystemExit("old 要用 now 的資料教，先跑 fit 資料夾 now")
    tool.FIRST, tool.EVAL_FROM = s["first"], s["start"]
    tool.prepare(folder if sheet == "now" else folder / sheet)
    G = tool.G
    G["eval"] = [t for t in G["eval"] if G["dates"][t] <= s["end"]]
    log(s["name"], f"{G['T']} 天、{G['N']} 支、{len(G['X']):,} 筆")
    tool.targets({h: tool.answer(h) for h in tool.TARGET_HS})
    raw = np.full((G["T"], G["N"]), np.nan)
    for t, d in enumerate(G["dates"]):
        for c, r in G["days"][d]["s"].items():
            raw[t, G["at"][c]] = hf.est_noon_price(r)
    keep = {k: G[k] for k in ("X", "firm", "day", "stock", "ptr", "buy", "ten", "flag", "cheap", "target")}
    keep.update(raw=raw, eval=np.array(G["eval"]), dates=np.array(G["dates"]), codes=np.array(G["codes"]))
    if sheet == "old":
        now = np.load(folder / "exam_now.npz")
        G.update(ask=G["X"], X=now["X"], target=now["target"])
        jobs, work = [(k, 0, seed) for seed in SEEDS for k in ("tree", "net")], teach
    else:
        jobs = [(k, i, seed) for i in reversed(range(0, len(G["eval"]), tool.EVERY)) for seed in SEEDS for k in ("tree", "net")]
        work = walk
    score = {k: np.full((len(SEEDS), len(keep["day"])), np.nan, np.float32) for k in ("tree", "net")}
    for (kind, _, seed), (_, a, b, p) in tool.parallel(work, jobs):
        score[kind][SEEDS.index(seed), a:b] = p
    np.savez(folder / f"exam_{sheet}.npz", **keep, **score)
    log("存好了", folder / f"exam_{sheet}.npz")


# ---------------- 考新資料 ----------------
def accounts(ev, order, count, buy, ten, pct, place, flag, T, mode):
    """每天假裝買前 5 名，抱到賣掉 → [天, 名次, (對數報酬, 抱幾天)]。mode 0 = 掉出前 3 成才賣（寵物的賣法）、1 = 抱 20 天、2 = 抱 40 天"""
    out = np.full((len(ev), 5, 2), np.nan)
    most = (120, 20, 40)[mode]
    for x in range(len(ev)):
        d = ev[x]
        for r in range(min(5, count[d])):
            j = order[d, r]
            paid = last = buy[d, j]
            held = k = gone = 0
            for e in range(d + 1, T):
                held += 1
                k += 1
                p = ten[e, j]
                if p != p:                                     # 沒有成交（或整天鎖跌停）
                    gone += 1
                    if gone >= 20:
                        break
                    continue
                gone, last = 0, p
                if flag[e, j] or (mode == 0 and place[e, j] > 0 and held >= 20 and pct[e, j] > 0.3):
                    break
                if k >= most:
                    if place[e, j] != 1:
                        break
                    k = 0
            out[x, r, 0] = np.log(max(last / paid, 0.02)) + np.log(1 - 0.007)
            out[x, r, 1] = max(held, 1)
    return out


def game(st, T, order, count, pct, place, raw, noon, ten, flag):
    """從第 st 天用 1,000 元開始，同時抱 2 支，手續費 6 折最低 1 元、賣出證交稅 0.3%、買賣各差 0.1% → 每天的總資產"""
    cash, own, n = 1000.0, np.full(2, -1), np.zeros(2)
    paid, price0, last, cost = np.zeros(2), np.zeros(2), np.zeros(2), np.zeros(2)
    held, k, gone, path = np.zeros(2, np.int64), np.zeros(2, np.int64), np.zeros(2, np.int64), np.full(T - st, np.nan)
    fee = lambda x: max(1.0, np.floor(x * 0.000855))
    for d in range(st, T):
        for s in range(2):
            if own[s] < 0:
                continue
            j, p, go = own[s], ten[d, own[s]], False
            held[s] += 1
            k[s] += 1
            if p != p:
                gone[s] += 1
                go = gone[s] >= 20
            else:
                gone[s], last[s], q = 0, price0[s] * p / paid[s], place[d, j]
                go = flag[d, j] or (q > 0 and held[s] >= 20 and pct[d, j] > 0.3)
                if not go and k[s] >= 120:
                    if 0 < q <= 2:
                        k[s] = 0
                    else:
                        go = True
            if go:
                x = n[s] * last[s] * 0.999
                cash += x - fee(x) - np.floor(x * 0.003)
                own[s] = -1
        while True:
            busy = (own[0] >= 0) + (own[1] >= 0)
            total = cash + (cost[0] if own[0] >= 0 else 0) + (cost[1] if own[1] >= 0 else 0)
            if busy == 2 or (busy == 1 and cash < 0.15 * total):       # 剩太少錢就等另一支賣掉
                break
            s, room, found = 0 if own[0] < 0 else 1, cash / (2 - busy), False
            for r in range(count[d]):
                j = order[d, r]
                if j == own[0] or j == own[1]:
                    continue
                px = raw[d, j] * 1.001
                m = np.floor(room / (px * 1.000855))
                while m > 0 and m * px + fee(m * px) > room:
                    m -= 1
                if m < 1:
                    continue
                cost[s] = m * px + fee(m * px)
                cash -= cost[s]
                own[s], n[s], paid[s], price0[s], last[s] = j, m, noon[d, j], raw[d, j], raw[d, j]
                held[s] = k[s] = gone[s] = 0
                found = True
                break
            if not found:
                break
        path[d - st] = cash + (n[0] * last[0] if own[0] >= 0 else 0) + (n[1] * last[1] if own[1] >= 0 else 0)
    return path


@functools.lru_cache(None)
def compiled():
    """上面兩個迴圈要算幾億次，用 numba 編譯過才夠快"""
    import numba
    return numba.njit(accounts), numba.njit(game)


def ranks(v):
    """跟 hf.rank_scores 一樣（最小 -1.73～最大 +1.73，同分拿平均名次），只是比較快"""
    _, at, count = np.unique(v, return_inverse=True, return_counts=True)
    return ((np.cumsum(count) - (count + 1) / 2)[at] / (len(v) - 1) - 0.5) * hf.SQ12


def day_scores(D, values, how=tool.day_z):
    """每天各自換成分數（day_z = 平均 0、標準差 1；ranks = 名次分數）；沒有資料 = 0（中間）"""
    out = np.zeros(len(D["day"]))
    for d in D["eval"]:
        a, b = D["ptr"][d], D["ptr"][d + 1]
        g = np.isfinite(values[a:b])
        if g.sum() >= hf.RANK_MIN:
            out[a:b][g] = how(values[a:b][g])
    return out


def tables(D, score):
    """分數 → 每天的名次、前幾成、可以買的（照名次排好）"""
    T, N = int(D["eval"][-1]) + 1, D["buy"].shape[1]
    place, pct, order, count = np.zeros((T, N), np.int64), np.ones((T, N)), np.zeros((T, 60), np.int64), np.zeros(T, np.int64)
    for d in D["eval"]:
        a, b = D["ptr"][d], D["ptr"][d + 1]
        o = D["stock"][a:b][np.argsort(-score[a:b], kind="stable")]
        place[d, o] = np.arange(1, len(o) + 1)
        pct[d, o] = place[d, o] / len(o)
        w = o[np.isfinite(D["buy"][d, o]) & D["cheap"][d, o] & ~D["flag"][d, o]][:60]
        order[d, :len(w)], count[d] = w, len(w)
    return T, order, count, pct, place


def play_top(job):
    """一種分數 → (準度, 三種賣法的前 5 名帳戶)"""
    D, play, score = tool.G["exam"], tool.G["accounts"], tool.G["ways"][job[0]][job[1]]
    T, order, count, pct, place = tables(D, score)
    ic = []
    for d in D["eval"]:
        y = D["target"][D["ptr"][d]:D["ptr"][d + 1]]
        g = np.isfinite(y)
        if g.sum() >= hf.RANK_MIN:
            ic.append(np.corrcoef(np.argsort(np.argsort(score[D["ptr"][d]:D["ptr"][d + 1]][g])), y[g])[0, 1])
    return job, np.mean(ic), [play(D["eval"], order, count, D["buy"], D["ten"], pct, place, D["flag"], T, m) for m in range(3)]


def play_game(job):
    """一種分數照遊戲規則玩整局：每 5 天開一局 → (每一天平均的對數報酬, 五年後剩幾倍)"""
    D, play, score = tool.G["exam"], tool.G["game"], tool.G["ways"][job[0]][job[1]]
    T, order, count, pct, place = tables(D, score)
    first = int(D["eval"][0])
    total, n, five = np.zeros(T - first), np.zeros(T - first), []
    for st in range(first, T - 250, 5):
        path = play(st, T, order, count, pct, place, D["raw"], D["buy"], D["ten"], D["flag"])
        total[st - first:] += np.diff(np.log(np.r_[1000.0, path]))
        n[st - first:] += 1
        if len(path) > 1250:
            five.append(path[1250] / 1000)
    return job, total / n, five


def read_clue(path, D, low=False, price=False, zero=False):
    """線索.csv → 每一筆（某一天可以買的某一支）的數字，越大越好"""
    rows = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.reader(f):
            if len(r) >= 3 and re.fullmatch(r"\d{8}", r[0].strip()) and number(r[2]) is not None:
                rows.setdefault(r[1].strip(), []).append((r[0].strip(), number(r[2])))
    dates, codes = [str(d) for d in D["dates"]], [str(c) for c in D["codes"]]
    table = np.full((len(dates), len(codes)), np.nan)
    for j, c in enumerate(codes):
        if c in rows:
            table[:, j] = [np.nan if v is None else v for v in latest(rows[c], dates)]
    if price:
        table[1:] /= D["raw"][:-1]                                             # 前一天的股價（當時真正的價格）
        table[0] = np.nan
    if zero:
        table = np.nan_to_num(table)
    return table[D["day"], D["stock"]] * (-1 if low else 1)


def result(path):
    return json.loads(str(np.load(path)["result"]))


def clue(folder, sheet, name, path, *how):
    """目前的模型 ＋ 力道 × 新線索的名次分數，跟目前的模型比"""
    folder = Path(folder)
    if sheet != "now":                                                         # 順序不對就不給考：正式卷看過就不是「沒看過的考卷」了
        before = folder / f"exam_now_{name}.npz"
        if not before.exists() or not all(ok for _, ok in practice_passed(result(before))):
            raise SystemExit("練習卷還沒過，不可以考正式卷")
        if (folder / f"exam_{sheet}_{name}.npz").exists():
            raise SystemExit("這一份考過了，正式卷只能考一次（用 join 看結果）")
    z = np.load(folder / f"exam_{sheet}.npz")
    D = {k: z[k] for k in z.files if k not in ("X", "tree", "net")}
    x = day_scores(D, read_clue(path, D, *(k in how for k in ("low", "price", "zero"))), ranks)
    rows = np.concatenate([np.arange(D["ptr"][d], D["ptr"][d + 1]) for d in D["eval"]])
    log(SHEETS[sheet]["name"], f"{len(D['eval'])} 天，有這個線索的 {np.mean(x[rows] != 0):.0%}")
    tree, net = ([day_scores(D, s.astype(float)) for s in z[k]] for k in ("tree", "net"))
    n, base = len(SEEDS), []
    for i in range(n):                                                         # 一組 = 2 組樹＋2 個網路（跟寵物一樣）＋ 0.45 × 公司成績
        both = tree[i] + tree[(i + 1) % n] + net[(i + 1) % n] + net[(i + 2) % n]
        base.append(day_scores(D, day_scores(D, both) + hf.FIRM_W * D["firm"]))
    swap, fake = np.full(D["buy"].shape[1], 0.0), []
    for seed in range(4):                                                      # 張冠李戴：把線索換給別家公司，應該要沒有用
        other, y = np.random.default_rng(900 + seed).permutation(len(swap)), np.zeros(len(x))
        for d in D["eval"]:
            a, b = D["ptr"][d], D["ptr"][d + 1]
            swap[:] = 0
            swap[D["stock"][a:b]] = x[a:b]
            y[a:b] = tool.day_z(swap[other[D["stock"][a:b]]]) * x[a:b].std()   # 換來的公司有些那天不在名單裡：放大到跟真的線索一樣的力道
        fake.append(y)
    add = {"現在": 0 * x, **{f"加 {p}": p * x for p in POWERS}, **{f"張冠李戴{i}": POWERS[-1] * y for i, y in enumerate(fake)}}
    ways = {w: [(b + v).astype(np.float32) for b in base] for w, v in add.items()}
    fast_accounts, fast_game = compiled()
    T = int(D["eval"][-1]) + 1
    tool.G.update(exam=D, ways=ways, accounts=fast_accounts, game=fast_game)
    fast_accounts(D["eval"][:1], np.zeros((T, 60), np.int64), np.zeros(T, np.int64), D["buy"], D["ten"], np.ones(D["buy"].shape), np.zeros(D["buy"].shape, np.int64), D["flag"], T, 0)
    top = {(w, i): (ic, acc) for (w, i), ic, acc in tool.parallel(play_top, [(w, i) for w in ways for i in range(n)])}
    rate = lambda acc, k: np.nansum(acc[:, :k, 0]) / np.nansum(acc[:, :k, 1]) * hf.MONTH_DAYS * 100
    month = lambda w, k: np.mean([rate(acc, k) for i in range(n) for acc in top[w, i][1]])

    def daily(w, k):
        """每天買的前 k 名比現在的模型多賺多少（扣掉「抱比較久本來就會多賺」的部分）"""
        out = []
        for i in range(n):
            for a, b in zip(top[w, i][1], top["現在", i][1]):
                g = rate(b, k) / hf.MONTH_DAYS / 100
                out.append(np.nanmean(a[:, :k, 0] - g * a[:, :k, 1], 1) - np.nanmean(b[:, :k, 0] - g * b[:, :k, 1], 1))
        return np.nanmean(out, 0)
    games = {}
    for (w, i), day, five in tool.parallel(play_game, [(w, i) for w in list(ways)[:3] for i in range(n)]):
        games.setdefault(w, []).append((day, five))
    base_ic = np.mean([top["現在", i][0] for i in range(n)])
    print(f"\n{'':12s}準度　　前 1／2／5 名每個月")
    for w in ways:
        print(f"{w:12s}{np.mean([top[w, i][0] for i in range(n)]) * 100:5.2f}　" + "／".join(f"{month(w, k):+.2f}%" for k in (1, 2, 5))
              + ("" if w == "現在" else f"　差 前 2 名 {month(w, 2) - month('現在', 2):+.3f}（t {block_t(daily(w, 2).tolist()):+.1f}）、前 5 名 {month(w, 5) - month('現在', 5):+.3f}（t {block_t(daily(w, 5).tolist()):+.1f}）"))
    real, fakes = [w for w in ways if w.startswith("加")], [w for w in ways if w.startswith("張冠")]
    gap = lambda ws, k: float(np.mean([month(w, k) - month("現在", k) for w in ws]))
    path_of = lambda w: np.mean([day for day, _ in games[w]], 0) * hf.MONTH_DAYS * 100
    lose = lambda ws: float(np.mean([v < 1 for w in ws for _, five in games[w] for v in five])) if games["現在"][0][1] else 0.0
    top5, whole = np.mean([daily(w, 5) for w in real], 0), np.mean([path_of(w) - path_of("現在") for w in real], 0)
    out = dict(name=name, sheet=sheet, days=len(D["eval"]), ic=float(np.mean([top[w, i][0] for w in real for i in range(n)]) - base_ic), top2=gap(real, 2), top5=gap(real, 5), fake=gap(fakes, 5),
               game=float(whole.mean()), lose=lose(real), lose0=lose(["現在"]))
    print(f"\n兩種力道平均：前 5 名 {out['top5']:+.3f}（t {block_t(top5.tolist()):+.2f}）、前 2 名 {out['top2']:+.3f}、張冠李戴 {out['fake']:+.3f}"
          f"｜整局 {out['game']:+.3f}（t {block_t(whole.tolist()):+.2f}）、五年後還在賠錢 {out['lose0']:.0%} → {out['lose']:.0%}")
    np.savez(folder / f"exam_{sheet}_{name}.npz", top5=top5, whole=whole, result=json.dumps(out, ensure_ascii=False))
    if sheet == "now":
        report(practice_passed(out), "練習卷過了，可以去考 old 和 otc（各只能考一次）", "練習卷沒過，到這裡就停")
    return out


def report(checks, good, bad):
    for text, ok in checks:
        print("  ✓" if ok else "  ✗", text)
    print(good if all(ok for _, ok in checks) else bad)


def join(folder, name):
    """考過的正式卷接起來看（有些資料只有其中一份有歷史）"""
    files = [p for p in (Path(folder) / f"exam_{sheet}_{name}.npz" for sheet in ("old", "otc")) if p.exists()]
    if not files:
        raise SystemExit("正式卷（old、otc）都還沒考")
    if len(files) == 1:
        print("只有一份正式卷，證據比較弱")
    parts = [result(p) for p in files]
    for p in parts:
        print(SHEETS[p["sheet"]]["name"], f"前 5 名 {p['top5']:+.3f}、前 2 名 {p['top2']:+.3f}、整局 {p['game']:+.3f}、五年賠錢 {p['lose0']:.0%} → {p['lose']:.0%}")
    report(final_passed(parts, block_t(np.concatenate([np.load(p)["top5"] for p in files]).tolist())), "過關", "沒過，這個線索永遠結束（正式卷只能考一次）")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "build" and len(sys.argv) == 5 and sys.argv[3] in ("old", "otc"):
        build(*sys.argv[2:])
    elif command == "fit" and len(sys.argv) == 4 and sys.argv[3] in SHEETS:
        fit(*sys.argv[2:])
    elif command == "clue" and len(sys.argv) >= 6 and sys.argv[3] in SHEETS and set(sys.argv[6:]) <= {"low", "price", "zero"}:
        clue(*sys.argv[2:])
    elif command == "join" and len(sys.argv) == 4:
        join(*sys.argv[2:])
    else:
        print(__doc__)
