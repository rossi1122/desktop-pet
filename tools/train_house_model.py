"""重新訓練寵物買房基金的模型（開發用：寵物自己不會執行，一般使用者不用安裝下面的套件）

    pip install numpy lightgbm
    python tools/train_house_model.py download 資料夾              從 Yahoo Finance 抓 2013 年底到今天的每日股價（大約 1,100 支、20 分鐘），
                                                              再從證交所抓公司成績（每月營收、月底的本益比表，大約 290 個檔、30 分鐘）；抓過的會跳過，要最新的就換一個新資料夾
    python tools/train_house_model.py full 資料夾 daily.parquet     補上已經下市的公司（Yahoo 沒有）：先自己下載 https://huggingface.co/datasets/ediblepesto/stock_tw 的 daily.parquet
                                                              （MIT 授權，要另外 pip install duckdb）。沒有這一步也可以訓練，但是模型只看過活到今天的公司
    python tools/train_house_model.py train 資料夾 新模型.json       檢驗（走一步學一步）＋用全部資料訓練，最後跟現在的 house_model.json 比

做法和理由寫在 docs/HOUSE_FUND_RESEARCH.md。
線索、名次、賣法都直接用 house_fund.py 的程式算，所以訓練的時候跟寵物實際用的時候一樣。
股價資料只放在你指定的資料夾，不要 commit。
新模型真的比較好才換掉 house_model.json：把最後印出來的兩排 12 個分數貼到 tests/smoke_test.py 的 GOLD37（樹）和 GOLD44（神經網路），完整測試要通過。
"""
import datetime
import gzip
import json
import math
import multiprocessing
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")            # 4 個程序同時算的時候，每個程序只用一顆 CPU
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import house_fund as hf  # noqa: E402

FIRST = 2015                       # 從哪一年開始學
DATA_FROM = "20131201"             # 股價從哪一天開始抓：「過去一年的走勢」要往前看 13 個月底
EVAL_FROM = "20170101"             # 從哪一天開始檢驗（前兩年只拿來學）
FIRM_FROM = "201510"               # 公司成績從哪個月開始抓：不用訓練、只有檢驗的時候用，營收要往前看 12 個月
LIST_FROM = "201312"               # 本益比表從哪個月開始抓：也拿來當「那個月有哪些上市公司」的名單
TARGET_HS = (10, 20, 40, 60)       # 樹學的答案：抱這幾種天數的漲跌排名，平均起來
EVERY = 500                        # 檢驗的時候每幾個交易日重新訓練一次（只用那天以前就知道的答案）
SEEDS = (1, 2)                     # 樹和神經網路各練兩次（亂數不同），分數加起來
ROUNDS = 150                       # 每一組幾棵樹
PARAMS = dict(objective="regression", learning_rate=0.03, num_leaves=15, min_data_in_leaf=2000, feature_fraction=0.3, bagging_fraction=0.5,
              bagging_freq=1, lambda_l2=100.0, max_bin=63, verbose=-1, force_col_wise=True)
NET = dict(hidden=(32, 16), epochs=8, rate=0.001, batch=4096, l2=0.0001)         # 神經網路：35 → 32 → 16 → 1，全部的資料看 8 遍（用韓國股票挑的）
RANDOM_RUNS = 5                    # 「隨便選」玩幾次取平均
OLD_LIMITS = (0.063, 0.0805, 0.0651)         # 2015-06-01 以前一天最多漲跌 7%：當成漲跌停、不正常的漲跌、整天鎖住的門檻都要小一點
NOW_LIMITS = (hf.LIMIT, hf.MOVE_MAX, hf.LOCKED)
G = {}                             # 整理好的資料（分給 4 個程序一起算）


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def parallel(func, jobs, n=4):
    """能分工就 4 個程序一起算（Windows 不行，就一個一個算）"""
    if "fork" not in multiprocessing.get_all_start_methods():
        return [func(j) for j in jobs]
    with multiprocessing.get_context("fork").Pool(n) as pool:
        return pool.map(func, jobs, 1)


def limits(day):
    """那一天的 (當成漲跌停, 不正常的漲跌, 整天鎖住) 門檻"""
    return OLD_LIMITS if day < "20150601" else NOW_LIMITS


# ---------------- 抓資料 ----------------
def parse_chart(js, index=False):
    """Yahoo 的每日股價 → {日期: [開, 高, 低, 收, 成交股數, 還原收盤價（配息加回去）]}；沒有成交的日子不要。index：大盤指數不看成交量。
    股票配股、分割以後，Yahoo 會把以前的股價都改小：換回當時真正的股價和股數（寵物看的是證交所當天的股價）"""
    r = js["chart"]["result"][0]
    q, adj, out = r["indicators"]["quote"][0], r["indicators"]["adjclose"][0]["adjclose"], {}
    date = lambda t: datetime.datetime.fromtimestamp(t, hf.TW_TZ).strftime("%Y%m%d")
    splits = [(date(x["date"]), x["numerator"] / x["denominator"]) for x in ((r.get("events") or {}).get("splits") or {}).values()
              if x.get("numerator") and x.get("denominator")]
    for t, *x in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"], adj):
        o, h, lo, c, v, a = x
        if c is None or not index and (None in x or min(o, h, lo, c, v, a) <= 0):
            continue
        f = math.prod(k for day, k in splits if day > date(t))
        out[date(t)] = [c, c, c, c, 0, c] if index else [o * f, max(h, o, c) * f, min(lo, o, c) * f, c * f, round(v / f), a]
    return out


def twse(url, get=None):
    """查一次證交所（get = 要檔案的時候用 hf.HTTP_FILE）；被擋（或沒連上）就等一下，換一條新的連線再試（雲端每次連線的對外位址可能不同，有些會被證交所擋）"""
    for k in range(20):
        hf.SLEEP(hf.REQUEST_GAP * min(k + 1, 4))           # 等太久沒有用，換一條連線才有用
        try:
            return (get or hf.HTTP)(url)
        except (OSError, ValueError) as err:
            log(url.split("/")[2], err, "等一下再試")
    raise SystemExit("一直連不上，晚一點再跑一次（抓過的會跳過）")


def stock_codes():
    """每年挑一天的證交所收盤行情 → 那時候的上市股票（現在已經下市的也在裡面，雖然 Yahoo 大多沒有它們的資料）"""
    codes, today = set(), datetime.date.today()
    for year in range(FIRST, today.year + 1):
        d = min(datetime.date(year, 12, 10), today - datetime.timedelta(days=1))
        for _ in range(12):                                # 遇到放假就往前找
            parsed = hf.parse_mi_index(twse(hf.MI_URLS[0].format(date=hf.ymd(d))))
            if parsed:
                codes |= set(parsed["s"])
                break
            d -= datetime.timedelta(days=1)
    return sorted(c for c in codes if len(c) == 4)


def download(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    list_file = folder / "codes.json"
    if not list_file.exists():
        list_file.write_text(json.dumps(stock_codes()), encoding="utf-8")
    codes = json.loads(list_file.read_text(encoding="utf-8"))
    start = int(datetime.datetime.strptime(DATA_FROM, "%Y%m%d").timestamp())
    log(f"{len(codes)} 支股票")
    for i, code in enumerate(["TWII"] + codes):
        path = folder / f"{code}.json.gz"
        if path.exists():
            continue
        symbol = "%5ETWII" if code == "TWII" else code + ".TW"
        for k in range(5):
            url = (f"https://query{1 + k % 2}.finance.yahoo.com/v8/finance/chart/{symbol}"
                   f"?period1={start}&period2={int(time.time())}&interval=1d&events=div%2Csplits")
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
                    rows = parse_chart(json.loads(r.read()), index=code == "TWII")
                path.write_bytes(gzip.compress(json.dumps(rows).encode(), 5))
                break
            except urllib.error.HTTPError as err:
                if err.code == 404:                        # Yahoo 沒有這支（大多是下市的）
                    break
                log(code, err.code, "等一下再試")
                time.sleep(20 * (k + 1))
            except (OSError, ValueError, KeyError, TypeError, IndexError) as err:
                log(code, "讀取失敗", err)
                time.sleep(2)
        time.sleep(0.8)
        if i % 200 == 0:
            log(i, "/", len(codes))
    log(f"抓好 {len(list(folder.glob('*.json.gz')))} 支")
    download_firm(folder)


def download_firm(folder):
    """公司成績（證交所）→ 資料夾/firm/：每個月的營收 rev_年月.json.gz、每個月底的本益比表 val_日期.json.gz（跟寵物存檔的格式一樣）"""
    last = {d[:6]: d for d in sorted(json.loads(gzip.decompress((folder / "TWII.json.gz").read_bytes())))}
    folder, new = folder / "firm", hf.rev_month(hf.ymd(hf.now_tw().date()))
    folder.mkdir(exist_ok=True)
    for ym in sorted(last)[:-1]:                           # 最後一個月還沒過完，不算
        path = folder / f"rev_{ym}.json.gz"
        if FIRM_FROM <= ym <= new and not path.exists():
            path.write_bytes(gzip.compress(json.dumps(hf.parse_revenue(twse(hf.REV_URL.format(ym=ym), hf.HTTP_FILE))[1]).encode(), 5))
        path = folder / f"val_{last[ym]}.json.gz"
        if LIST_FROM <= ym and not path.exists():
            path.write_bytes(gzip.compress(json.dumps(hf.parse_value(twse(hf.VAL_URLS[0].format(date=last[ym])))).encode(), 5))
    log(f"公司成績 {len(list(folder.glob('*.json.gz')))} 份")


def near_tick(price):
    """最近的一個跳動單位（10 元以下 0.01、50 元以下 0.05、100 元以下 0.1、500 元以下 0.5、1,000 元以下 1、以上 5）"""
    step = next((t for top, t in ((10, 0.01), (50, 0.05), (100, 0.1), (500, 0.5), (1000, 1)) if price < top), 5)
    return round(round(price / step) * step, 2)


def true_prices(days):
    """[[還原以後的開, 高, 低, 收, 成交股數, 成交金額]…]（照日期）→ [[當時真正的開, 高, 低, 收, 股數, 還原收盤價]…]。
    當時真正的均價 = 金額 ÷ 股數，一定在當天的高低之間 → 「真正 ÷ 還原」的倍數有一個範圍；配息、配股才會變，所以把每一天的範圍疊起來，連續 3 天對不上就是新的一段"""
    span, cuts, lo, hi, off, i = [], [], 0.0, math.inf, 0, 0
    for o, h, w, c, v, m in days:
        span.append((m / v / max(h, o, c) * 0.998, m / v / min(w, o, c) * 1.002))
    while i < len(span):
        a, b = max(lo, span[i][0]), min(hi, span[i][1])
        if a <= b:
            lo, hi, off = a, b, 0
        else:
            off += 1
            if off == 3:
                cuts.append((i - 2, (lo + hi) / 2))
                lo, hi, off, i = 0.0, math.inf, 0, i - 3
        i += 1
    cuts.append((len(span), (lo + hi) / 2))
    out, start = [], 0
    for end, f in cuts:
        for o, h, w, c, v, _ in days[start:end]:
            out.append([near_tick(x * f) for x in (o, max(h, o, c), min(w, o, c), c)] + [v, c])
        start = end
    return out


def listed(folder):
    """每個月有哪些公司 → {年月: {代號}}：看月底的本益比表，還沒有那張表的年代看每月營收。這個月和下個月都算（月中下市的才不會漏掉最後幾天）"""
    lists, files = {}, {k: {p.name[4:10]: p for p in (Path(folder) / "firm").glob(f"{k}_*.json.gz")} for k in ("rev", "val")}
    for ym, p in sorted({**files["rev"], **files["val"]}.items()):
        codes = set(json.loads(gzip.decompress(p.read_bytes())))
        for m in (ym, hf.months_before(ym + "01", -1)):
            lists[m] = lists.get(m, set()) | codes
    return lists


def full(folder, parquet, first=DATA_FROM, last="99999999", extra=("91",)):
    """用「包含已經下市公司」的完整股價換掉資料夾裡的股價（first～last 這一段）。只留那個月真的在名單裡的日子；比完整股價更新的日子接上原本的 Yahoo。
    extra = 不在名單裡也要的代號開頭（91 開頭 = 存託憑證，不在本益比表裡）"""
    import duckdb
    folder, lists = Path(folder), listed(folder)
    if not lists:
        raise SystemExit("還沒有上市名單（資料夾/firm/val_…），先跑一次 download")
    rows = duckdb.sql(f"""select stock_id, strftime(date, '%Y%m%d'), open, high, low, close, trading_volume, trading_money from read_parquet('{Path(parquet).as_posix()}')
        where length(stock_id) = 4 and stock_id >= '1' and least(open, high, low, close, trading_volume, trading_money) > 0 and strftime(date, '%Y%m%d') between '{first}' and '{last}'
        order by 1, 2""").fetchall()
    stocks, count = {}, dict(new=0, old=0)
    for code, day, *x in rows:
        stocks.setdefault(code, []).append((day, x))
    end = max(d[-1][0] for d in stocks.values())
    for code, d in stocks.items():
        good = {day: r for (day, _), r in zip(d, true_prices([x for _, x in d])) if code in lists.get(day[:6], ()) or code.startswith(extra)}
        path = folder / f"{code}.json.gz"
        yahoo = json.loads(gzip.decompress(path.read_bytes())) if path.exists() else {}
        same = [day for day in yahoo if day in good]
        if len(good) < 30:
            continue
        if same and abs(good[max(same)][3] / yahoo[max(same)][3] - 1) < 0.02:     # 差太多 = Yahoo 後來的分割換算錯了，不要接
            k = good[max(same)][5] / yahoo[max(same)][5]
            good.update({day: r[:5] + [r[5] * k] for day, r in yahoo.items() if day > end})
        path.write_bytes(gzip.compress(json.dumps(good).encode(), 5))
        count["old" if yahoo else "new"] += 1
    log(f"完整股價到 {end}：換掉 {count['old']} 支、補上 {count['new']} 支（Yahoo 沒有的，大多已經下市）")


# ---------------- 整理資料 ----------------
def pet_days(raw, index):
    """每支股票的每日股價 → 寵物存檔的格式 {日期: {"s": {代號: [開, 高, 低, 收, 股數, 金額, 漲跌]}, "idx": 大盤}}。
    金額用 (高＋低＋收) ÷ 3 × 股數估計；漲跌含息（除權息那天跟還原以後的昨天比）"""
    count = {}
    for rows in raw.values():
        for d in rows:
            count[d] = count.get(d, 0) + 1
    dates = sorted(d for d, n in count.items() if n > 0.3 * max(count.values()))      # 大部分股票都有成交才是交易日
    before = dict(zip(dates[1:], dates))
    days = {d: {"s": {}, "idx": None} for d in dates}
    for code, rows in raw.items():
        for d, (o, h, lo, c, v, a) in rows.items():
            if d in days:
                y = rows.get(before.get(d))
                days[d]["s"][code] = [o, h, lo, c, v, (h + lo + c) / 3 * v, c - c * y[5] / a if y else None]
    last = None
    for d in dates:
        last = index[d][3] if d in index else last
        days[d]["idx"] = last
    return days


def pet_months(raw, days):
    """「過去一年的走勢」用的資料，跟寵物存檔的格式一樣 → (每個月底的收盤價, 配息和不正常的跳動)。
    寵物用證交所公布的除權除息、減資參考價；這裡從 Yahoo 的還原股價反推。不正常的跳動（減資沒有還原、剛上市）當成沒有漲跌"""
    dates, months, events = sorted(days), {}, {}
    for d in dates:                                        # 後面的蓋掉前面的：留下每個月最後的收盤價（Yahoo 有些日子缺資料，就用前一天的）
        m = months.setdefault(d[:6], ["", {}])
        m[0] = d
        m[1].update({c: r[3] for c, r in days[d]["s"].items()})
    at = {d: i for i, d in enumerate(dates)}
    for code, rows in raw.items():
        have = [d for d in sorted(rows) if d in at]
        for y, d in zip(have, have[1:]):
            (c0, a0), (c1, a1) = ((rows[x][3], rows[x][5]) for x in (y, d))
            ref = a0 * c1 / a1                             # 昨天的收盤價扣掉配息
            if abs(a1 / a0 - 1) > min((1 + limits(d)[1]) ** (at[d] - at[y]) - 1, 0.4):
                ref = c1
            if abs(ref / c0 - 1) > 1e-5:
                events.setdefault(d, {})[code] = [c0, ref]
    return months, events


def firm_table(mk, P, codes):
    t = mk.firm(P)
    return {c: t.get(c) or [None] * len(hf.FIRM) for c in codes}


def clue_chunk(span):
    """第 a～b 天收盤以後的線索分數、公司成績的分數（用寵物自己的程式算）→ [(買進日, [第幾支股票], 線索分數, 公司分數)]"""
    np, days, dates, at = G["np"], G["days"], G["dates"], G["at"]
    mk, moves, out = hf.Market(), {}, []
    first = max(0, span[0] - hf.HISTORY_NEED)
    mk.d.update(days={d: days[d] for d in dates[first:span[1]]}, months=G["months"], cut=G["events"], **G["firms"])

    def mv(i):
        if i not in moves:
            hf.MOVE_MAX = limits(dates[i])[1]
            moves[i] = hf.day_moves(mk, dates, i) if i > first else {c: (None,) * 3 for c in days[dates[i]]["s"]}
        return moves[i]
    for p in range(max(span[0], hf.HISTORY_NEED - 1, G["start"] - 1), span[1]):
        hf.LIMIT = limits(dates[p])[0]
        table = hf.clue_table(mk, dates, p, mv)
        if len(table) >= hf.RANK_MIN:
            X = hf.rank_scores(table)
            firm = hf.firm_scores(firm_table(mk, dates[p], table))[0]
            out.append((p + 1, [at[c] for c in table], np.array([X[c] for c in table], np.float32), np.array([firm[c] for c in table])))
        moves.pop(p - hf.HISTORY_NEED, None)
    hf.LIMIT, hf.MOVE_MAX, _ = NOW_LIMITS
    return out


def prepare(folder):
    """讀檔 → G：每一筆 = 某一天可以買的某一支股票；X 線索分數、day／stock 第幾天第幾支、ptr 每天從第幾筆開始"""
    import numpy as np
    raw = {p.name[:-8]: json.loads(gzip.decompress(p.read_bytes())) for p in sorted(Path(folder).glob("*.json.gz"))}
    stocks = {c: r for c, r in raw.items() if c != "TWII" and r}
    days = pet_days(stocks, raw["TWII"])
    months, events = pet_months(stocks, days)
    dates, codes = sorted(days), sorted({c for d in days.values() for c in d["s"]})
    at, T, N = {c: j for j, c in enumerate(codes)}, len(dates), len(codes)
    firms = {k: {p.name[4:-8]: json.loads(gzip.decompress(p.read_bytes())) for p in (Path(folder) / "firm").glob(f"{k}_*.json.gz")} for k in ("rev", "val")}
    if not firms["rev"] or not firms["val"]:
        raise SystemExit("還沒有公司成績（資料夾/firm/），先跑一次 download")
    G.update(np=np, days=days, months=months, events=events, dates=dates, at=at, T=T, N=N, start=sum(d < f"{FIRST}0101" for d in dates), firms=firms, codes=codes)
    parts = [x for part in parallel(clue_chunk, [(a, min(a + 60, T - 1)) for a in range(0, T - 1, 60)]) for x in part]
    G["X"] = np.concatenate([x for _, _, x, _ in parts])
    G["firm"] = np.concatenate([f for _, _, _, f in parts])
    G["day"] = np.concatenate([np.full(len(j), d) for d, j, _, _ in parts])
    G["stock"] = np.concatenate([np.array(j) for _, j, _, _ in parts])
    G["ptr"] = np.searchsorted(G["day"], np.arange(T + 1))
    px = np.full((6, T, N), np.nan)                        # 還原（含息）以後的開盤、收盤、均價；原本的收盤、成交、漲跌
    for t, d in enumerate(dates):
        prev, most = days[dates[t - 1]]["s"] if t else {}, limits(d)[1]
        for c, r in days[d]["s"].items():
            f = raw[c][d][5] / r[3]
            move = most * 2 if r[6] is None else r[6] / (r[3] - r[6])
            px[:, t, at[c]] = r[0] * f, r[3] * f, hf.est_noon_price(r) * f, r[3], 1, move if c in prev and abs(move) <= most else np.nan
    op, cl, buy, close, _, ret = px
    before = np.vstack([np.full(N, np.nan), cl[:-1]])
    limit, _, locked = np.array([limits(d) for d in dates]).T[:, :, None]
    with np.errstate(invalid="ignore"):
        G["buy"] = np.where(buy / before - 1 >= locked, np.nan, buy)           # 整天鎖漲停：買不到
        G["ten"] = np.where(buy / before - 1 <= -locked, np.nan, (op + buy) / 2)     # 整天鎖跌停：賣不掉
        crash = np.cumsum(np.nan_to_num(ret) <= -limit, 0)
    G["sell"], G["open"], G["have"] = (op + buy) / 2, op, np.cumsum(np.isfinite(cl), 0)
    down = crash.copy()
    down[20:] -= crash[:-20]
    down = np.vstack([np.zeros((1, N), int), down[:-1]]) > 0                      # 買進日以前 20 天有沒有跌停過
    share = np.array([down[t, G["stock"][G["ptr"][t]:G["ptr"][t + 1]]].mean() if G["ptr"][t + 1] > G["ptr"][t] else 1.0 for t in range(T)])
    G["flag"] = down & (share < hf.SAFE_SHARE)[:, None]                           # 安全規則：平常日子只有它自己跌停過
    G["cheap"] = np.vstack([np.full(N, np.nan), close[:-1]]) * 1.0211 + 1 <= hf.START_CASH      # 1,000 元買得起
    G["index"] = np.array([days[d]["idx"] for d in dates], float)
    G["eval"] = [t for t in range(T) if dates[t] >= EVAL_FROM and G["ptr"][t + 1] > G["ptr"][t]]
    G["year"] = np.array([int(dates[t][:4]) for t in G["eval"]])
    log(f"{T} 天（{dates[0]}～{dates[-1]}）、{N} 支股票、{len(G['X']):,} 筆，平均每天 {len(G['X']) / len(parts):.0f} 支")


def answer(h):
    """每一筆：當天均價買、第 h 個交易日 10:00 賣，含息賺多少（中間沒有每天成交、鎖漲停買不到 = nan）"""
    np, T = G["np"], G["T"]
    y = np.full((T, G["N"]), np.nan)
    ok = (G["have"][h:] - G["have"][:-h]) == h
    y[:-h] = np.where(ok, G["sell"][h:] / G["buy"][:-h] - 1, np.nan)
    return y[G["day"], G["stock"]]


def by_day(f, *arrays):
    """每一天各自算（有答案的至少 20 支才算），其他是 nan"""
    np = G["np"]
    out = np.full(len(G["day"]), np.nan)
    for a, b in zip(G["ptr"], G["ptr"][1:]):
        g = np.isfinite(arrays[0][a:b])
        if g.sum() >= hf.RANK_MIN:
            out[a:b][g] = f(*(x[a:b][g] for x in arrays))
    return out


def rank_z(v):
    """當天的名次 → 平均 0、標準差 1 的分數"""
    np = G["np"]
    return (np.array(hf.rank(v.tolist())) / (len(v) - 1) - 0.5) * hf.SQ12


def day_z(v):
    return (v - v.mean()) / (v.std() + 1e-12)


# ---------------- 訓練 ----------------
def fit(rows, threads, seed):
    import lightgbm as lgb
    data = lgb.Dataset(G["X"][rows], G["target"][rows], params=dict(max_bin=PARAMS["max_bin"], verbose=-1))
    return lgb.train(dict(PARAMS, num_threads=threads, seed=seed), data, ROUNDS)


def fit_net(rows, seed):
    """小型神經網路（只用 numpy）：跟樹學一樣的答案（當天的漲跌排名），用 Adam 調整比重。
    回傳寵物用的格式：每一層 [每一格的比重, 每一格的起點]"""
    np = G["np"]
    rng = np.random.default_rng(seed)
    X, y = G["X"][rows].astype(np.float32), G["target"][rows]
    y = ((y - y.mean()) / y.std()).astype(np.float32)
    size = (X.shape[1],) + NET["hidden"] + (1,)
    W = [rng.normal(0, (2 / a) ** 0.5, (a, b)).astype(np.float32) for a, b in zip(size, size[1:])]
    B = [np.zeros(b, np.float32) for b in size[1:]]
    W[-1] *= 0.1
    slow, fast, k, n = [np.zeros_like(p) for p in W + B], [np.zeros_like(p) for p in W + B], 0, NET["batch"]
    for _ in range(NET["epochs"]):
        order = rng.permutation(len(X))
        for i in range(0, len(X) - n + 1, n):
            pick = order[i:i + n]
            layer = [X[pick]]
            for w, b in zip(W[:-1], B[:-1]):
                layer.append(np.maximum(layer[-1] @ w + b, 0))
            wrong = ((layer[-1] @ W[-1] + B[-1])[:, 0] - y[pick])[:, None] * (2 / n)
            gw, gb = [], []
            for j in range(len(W) - 1, -1, -1):            # 從最後一層往回推：每個比重要往哪邊改
                gw.append(layer[j].T @ wrong + NET["l2"] * W[j])
                gb.append(wrong.sum(0))
                if j:
                    wrong = (wrong @ W[j].T) * (layer[j] > 0)
            k += 1
            for q, (p, g) in enumerate(zip(W + B, gw[::-1] + gb[::-1])):
                slow[q] = 0.9 * slow[q] + 0.1 * g
                fast[q] = 0.999 * fast[q] + 0.001 * g * g
                p -= NET["rate"] * (slow[q] / (1 - 0.9 ** k)) / (np.sqrt(fast[q] / (1 - 0.999 ** k)) + 1e-8)
    five = lambda a: [five(x) for x in a] if a.ndim else float(f"{float(a):.6g}")
    return [[five(w.T), five(b)] for w, b in zip(W, B)]


def net_all(net, X):
    """很多筆一起算神經網路的分數（跟寵物的 net_score 一樣，只是比較快）"""
    np, v = G["np"], X
    for j, (rows, base) in enumerate(net):
        v = v @ np.array(rows).T + np.array(base)
        v = np.maximum(v, 0) if j < len(net) - 1 else v
    return v[:, 0]


def net_why_all(net, X):
    """很多筆一起算「每個線索讓分數加減多少」（跟寵物的 net_why 一樣，只是比較快）"""
    np, total = G["np"], 0
    for s in range(hf.NET_STEPS):
        v, on = X * ((s + 0.5) / hf.NET_STEPS), []
        for rows, base in net[:-1]:
            v = v @ np.array(rows).T + np.array(base)
            on.append(v > 0)
            v = np.maximum(v, 0)
        g = np.array(net[-1][0][0])[None, :]
        for (rows, _), live in zip(net[-2::-1], on[::-1]):
            g = (g * live) @ np.array(rows)
        total = total + g
    return total * X / hf.NET_STEPS


def walk(job):
    """檢驗：用第 i 段以前就知道的答案訓練，預測第 i 段（每段 EVERY 個交易日）；kind = tree 或 net"""
    kind, i, seed = job
    np, ev = G["np"], G["eval"]
    first, last = ev[i], ev[min(i + EVERY, len(ev)) - 1]
    known = np.arange(G["ptr"][first - max(TARGET_HS)])
    known = known[np.isfinite(G["target"][known])]
    a, b = G["ptr"][first], G["ptr"][last + 1]
    if kind == "net":
        return kind, a, b, net_all(fit_net(known, seed), G["X"][a:b])
    return kind, a, b, fit(known, 1, seed).predict(G["X"][a:b], num_threads=1)


def moments():
    """每天學的學法：每一天的 X'X、X'y（跟寵物的 learn() 一樣）"""
    np = G["np"]
    y = by_day(rank_z, answer(hf.LEARN_H)) * hf.LEARN_SCALE
    S, s, at = [], [], []
    for d in range(G["T"]):
        a, b = G["ptr"][d], G["ptr"][d + 1]
        g = np.isfinite(y[a:b])
        if g.sum() < hf.RANK_MIN:
            continue
        x, v = G["X"][a:b][g].astype(float), y[a:b][g]
        x, v = x - x.mean(0), v - v.mean()
        S.append(x.T @ x / len(v))
        s.append(x.T @ v / len(v))
        at.append(d)
    G.update(S=np.array(S), s=np.array(s), at_day=np.array(at))


def ridge(w, use):
    np = G["np"]
    return np.tensordot(w, G["S"][use], 1), w @ G["s"][use]


def walk_linear(hl, every=5):
    """每 5 個交易日重新算一次比重（只用已經知道的答案）"""
    np, ev, at = G["np"], G["eval"], G["at_day"]
    out = np.full(len(G["day"]), np.nan)
    for i in range(0, len(ev), every):
        use = at + hf.LEARN_H <= ev[i] - 1
        A, b = ridge(0.5 ** ((ev[i] - at[use]) / hl), use)
        a, z = G["ptr"][ev[i]], G["ptr"][ev[min(i + every, len(ev)) - 1] + 1]
        out[a:z] = G["X"][a:z] @ np.linalg.solve(A + hf.RIDGE * np.eye(len(b)), b)
    return out


# ---------------- 成績 ----------------
def accuracy(score, y):
    """每個檢驗日的準度（預測的排名跟真正漲跌的排名有多像）"""
    np, out = G["np"], []
    for t in G["eval"]:
        a, b = G["ptr"][t], G["ptr"][t + 1]
        g = np.isfinite(score[a:b]) & np.isfinite(y[a:b])
        out.append(np.corrcoef(rank_z(score[a:b][g]), rank_z(y[a:b][g]))[0, 1] if g.sum() >= hf.RANK_MIN else np.nan)
    return np.array(out)


def play(job):
    """每個交易日假裝買最看好的前 5 名，照賣法（跟寵物同一個 exit_rule）抱到賣掉 → 每一筆的 [第幾天, 第幾名, 對數報酬, 抱幾天]"""
    score, key, safe = job
    np, T, N, ptr, stock = G["np"], G["T"], G["N"], G["ptr"], G["stock"]
    s, S = hf.STRAT[key], G["scores"][score]
    place, count, top = np.zeros((T, N), int), [0] * T, {}
    for t in G["eval"]:
        a, b = ptr[t], ptr[t + 1]
        o = stock[a:b][np.argsort(-S[a:b], kind="stable")]
        place[t, o], count[t] = np.arange(1, len(o) + 1), len(o)
        can = np.isfinite(G["buy"][t, o]) & G["cheap"][t, o] & ~(G["flag"][t, o] & safe)
        top[t] = o[can][:hf.EVAL_TOP]
    cols, out = {}, []
    for t in G["eval"]:
        for r, j in enumerate(top[t].tolist()):
            if j not in cols:
                cols[j] = [x[:, j].tolist() for x in (G["ten"], G["open"], G["flag"], place)]
            ten, op, flag, pos = cols[j]
            buy = last = float(G["buy"][t, j])
            held = k = gone = 0
            for e in range(t + 1, T):
                held, k = held + 1, k + 1
                if ten[e] != ten[e]:                       # 沒有成交，或整天鎖跌停賣不掉
                    gone += 1
                    if gone >= hf.GONE_DAYS:
                        break
                    continue
                gone, last, info = 0, ten[e], None
                if safe and (pos[e] or flag[e]):
                    info = {"rank": pos[e] or None, "n": count[e], "pct": round(pos[e] / count[e], 4) if pos[e] else None, "flag": flag[e]}
                go, why = hf.exit_rule(s, held, k, info, op[e] / buy - 1)
                k = 0 if why == "again" else k
                if go:
                    break
            out.append((t, r, math.log(max(last / buy, 0.02)) + math.log(1 - hf.EVAL_COST), max(held, 1)))
    return np.array(out)


def summary(x):
    """一種做法的成績：month 每個月、se 誤差、one 只買第 1 名、er 每筆、days 抱幾天、win 賺錢的比例、bad 最差的 5%、years 每一年"""
    np = G["np"]
    rate = lambda q: float(q[:, 2].sum() / q[:, 3].sum() * hf.MONTH_DAYS)
    e, year, block = np.exp(x[:, 2]) - 1, np.array([int(G["dates"][int(t)][:4]) for t in x[:, 0]]), (x[:, 0] - x[0, 0]) // 60
    parts, rng = [x[block == b] for b in np.unique(block)], np.random.default_rng(0)
    boot = [rate(np.concatenate([parts[i] for i in rng.integers(0, len(parts), len(parts))])) for _ in range(300)]      # 60 天一塊重抽，估計誤差
    return dict(month=round(rate(x), 5), se=round(float(np.std(boot)), 5), one=round(rate(x[x[:, 1] == 0]), 5), er=round(float(e.mean()), 5),
                days=round(float(x[:, 3].mean()), 1), win=round(float((e > 0).mean()), 3), bad=round(float(np.percentile(e, 5)), 3),
                years=[round(rate(x[year == y]), 4) for y in np.unique(year)])


def rank_table(score):
    """第幾名的股票抱 h 天平均漲多少、賺錢的比例（選股卡用）"""
    np, ends, out = G["np"], [1, 3, 5, 10, 20, 40, 80, 160, 600], {}
    ok = ~G["flag"][G["day"], G["stock"]] & G["cheap"][G["day"], G["stock"]]
    for h in (20, 40, 60):
        y, bins, every = answer(h), [[] for _ in ends], []
        for t in G["eval"]:
            a, b = G["ptr"][t], G["ptr"][t + 1]
            g = ok[a:b] & np.isfinite(y[a:b])
            v = y[a:b][g][np.argsort(-score[a:b][g], kind="stable")]
            every.append(v)
            for i, (lo, hi) in enumerate(zip([0] + ends, ends)):
                bins[i].append(v[lo:hi])
        flat = [np.concatenate(b) for b in bins]
        out[str(h)] = dict(all=round(float(np.mean([v.mean() for v in every if len(v)])), 4), all_win=round(float((np.concatenate(every) > 0).mean()), 3),
                           to=ends, avg=[round(float(v.mean()), 4) for v in flat], win=[round(float((v > 0).mean()), 3) for v in flat])
    return out


def targets(y):
    """老師要學的答案：抱 10、20、40、60 天的漲跌排名平均（y = {抱幾天: answer()}）"""
    G["target"] = G["np"].mean([by_day(rank_z, y[h]) for h in TARGET_HS], 0) * 0.15
    G["target"] = by_day(lambda v: v - v.mean(), G["target"])


def check():
    """十年成績：每種學法的準度、每種賣法扣掉成本的成績、大盤、隨便選"""
    np, ev = G["np"], G["eval"]
    y = {h: answer(h) for h in TARGET_HS + hf.HORIZONS}
    targets(y)
    sums = {k: np.full(len(G["day"]), np.nan) for k in ("tree", "net")}
    for kind, a, b, p in parallel(walk, [(kind, i, seed) for i in reversed(range(0, len(ev), EVERY)) for kind in sums for seed in SEEDS]):
        sums[kind][a:b] = np.nan_to_num(sums[kind][a:b]) + p                      # 兩次的分數加起來
    tree, net = sums["tree"], sums["net"]
    log("樹和神經網路檢驗完了（走一步學一步）")
    moments()
    steady, nimble = (walk_linear(hf.LEARNERS[k]) for k in ("steady", "nimble"))
    duo = by_day(day_z, tree) + by_day(day_z, net)
    scores = dict(firm=by_day(day_z, duo) + hf.FIRM_W * G["firm"], duo=duo, tree=tree, net=net, steady=steady, nimble=nimble,
                  calm=np.where(np.isfinite(tree), -G["X"][:, hf.KEYS.index("risk60")], np.nan))
    rng = np.random.default_rng(1)
    scores.update({f"random{i}": rng.random(len(tree)) for i in range(RANDOM_RUNS)})
    G["scores"] = scores
    best = hf.DEFAULT_MODEL
    jobs = [(best, s["key"], True) for s in hf.STRATEGIES] + [(m["key"], hf.DEFAULT_STRATEGY, True) for m in hf.MODELS if m["key"] != best]
    jobs += [(f"random{i}", "hold40", False) for i in range(RANDOM_RUNS)]
    res = dict(zip(jobs, map(summary, parallel(play, jobs))))
    log("賣法比較完了")
    models = {}
    for m in hf.MODELS:
        ic = np.stack([accuracy(scores[m["key"]], y[h]) for h in hf.HORIZONS], 1)
        known = np.isfinite(ic).any(1)                     # 最近幾天買的還不知道答案
        ic, year, r = ic[known], G["year"][known], res[(m["key"], hf.DEFAULT_STRATEGY, True)]
        day = np.nanmean(ic, 1)
        models[m["key"]] = dict({k: r[k] for k in ("month", "se", "one", "years")}, ic=round(float(day.mean()), 5), n=len(day), hit=round(float((day > 0).mean()), 4),
                                h=[round(float(v), 4) for v in np.nanmean(ic, 0)], ic_years=[round(float(day[year == q].mean()), 4) for q in np.unique(year)])
    grow = lambda t: round(float(math.log(G["index"][t[-1]] / G["index"][t[0]]) / max(t[-1] - t[0], 1) * hf.MONTH_DAYS), 5)
    a, b = G["dates"][ev[0]], G["dates"][ev[-1]]
    return dict(first=int(a[:4]), last=int(b[:4]), months=(int(b[:4]) - int(a[:4])) * 12 + int(b[4:6]) - int(a[4:6]) + 1,
                strategies={s["key"]: res[(best, s["key"], True)] for s in hf.STRATEGIES}, models=models,
                random=round(sum(res[j]["month"] for j in jobs[-RANDOM_RUNS:]) / RANDOM_RUNS, 5), index=grow(ev),
                index_years=[grow([t for t, q in zip(ev, G["year"]) if q == k]) for k in sorted(set(G["year"].tolist()))], ranks=rank_table(scores[best]))


# ---------------- 寫出模型檔 ----------------
def pack_tree(n):
    """LightGBM 的樹 → 寵物用的格式 [第幾個線索, 切點, 平均, 小於等於走這邊, 大於走這邊] 或一個數字；回傳 (樹, 幾筆)"""
    if "leaf_value" in n:
        return round(n["leaf_value"], 7), n["leaf_count"]
    v = n["threshold"]
    v = round(v, 6) if abs(v) >= 1e-6 else math.copysign(1e-7, v)                 # 0 附近的切點要保留方向：沒有資料的線索 = 0
    (a, na), (b, nb) = pack_tree(n["left_child"]), pack_tree(n["right_child"])
    mean = lambda x: x if isinstance(x, float) else x[2]
    return [n["split_feature"], v, round((mean(a) * na + mean(b) * nb) / (na + nb), 7), a, b], na + nb


def why_day(d):
    """第 d 天每支股票：每個線索讓「合議＋公司成績」的分數加減多少"""
    np, x = G["np"], G["X"][G["ptr"][d]:G["ptr"][d + 1]].astype(float)
    if not len(x):
        return None
    tree = np.array([hf.tree_why(G["trees"], row) for row in x.tolist()])
    net = sum(net_why_all(n, x) for n in G["nets"])
    c = tree / tree.sum(1).std() + net / net.sum(1).std()
    mk = hf.Market()
    mk.d.update(G["firms"])
    table = firm_table(mk, G["dates"][d - 1], [G["codes"][j] for j in G["stock"][G["ptr"][d]:G["ptr"][d + 1]]])
    ranks, why = hf.rank_scores(table, len(hf.FIRM)), hf.firm_scores(table)[1]
    c = np.hstack([c / c.sum(1).std(), hf.FIRM_W * np.array([why[k] for k in table])])
    return c - c.mean(0), np.hstack([x, np.array([ranks[k] for k in table])])


def importance():
    """每個線索讓分數加減多少（最近兩年半，每 12 天看一天）→ (佔多少, 從小到大 5 段各加減多少)"""
    np, days = G["np"], [x for x in parallel(why_day, range(G["T"] - 600, G["T"], 12)) if x]
    why, X = np.vstack([w for w, _ in days]), np.vstack([x for _, x in days])
    imp, sd, shape = np.abs(why).mean(0), why.sum(1).std(), {}
    for j, k in enumerate(hf.KEYS + hf.FIRM_KEYS):
        cut = np.quantile(X[:, j], [0, .2, .4, .6, .8, 1])
        shape[k] = [round(float(why[(X[:, j] >= a) & (X[:, j] <= b), j].mean() / sd), 3) for a, b in zip(cut, cut[1:])]
    return {k: round(float(v), 4) for k, v in zip(hf.KEYS + hf.FIRM_KEYS, imp / imp.sum())}, shape


def sample_rows():
    """12 筆固定的假線索：tests/smoke_test.py 用它們檢查寵物算的分數跟 LightGBM 一樣"""
    return [[round(((i * 37 + k * 11 + i * k * 5) % 347) / 100 - 1.73, 2) for k in range(len(hf.KEYS))] for i in range(12)]


def final_net(seed):
    return fit_net(G["np"].where(G["np"].isfinite(G["target"]))[0], seed)


def train(folder, out):
    prepare(folder)
    np = G["np"]
    evidence = check()
    rows = np.where(np.isfinite(G["target"]))[0]
    models = [fit(rows, 4, seed) for seed in SEEDS]
    trees = [pack_tree(x["tree_structure"])[0] for m in models for x in m.dump_model()["tree_info"]]
    nets = parallel(final_net, SEEDS)
    G.update(trees=trees, nets=nets)
    some = np.random.default_rng(0).integers(0, len(G["X"]), 2000)
    X = G["X"][some].astype(float)
    predict = lambda x: sum(m.predict(x) for m in models)
    gap = [abs(hf.tree_score(trees, x) - p) for x, p in zip(X.tolist(), predict(G["X"][some]))]
    bad = sum(g > 1e-5 for g in gap) / len(gap)                                   # 切點只存 6 位小數：剛好落在切點上的會走到隔壁，非常少
    gap2 = max(abs(sum(hf.net_score(n, x) for n in nets) - p) for x, p in zip(X.tolist(), sum(net_all(n, X) for n in nets)))
    log(f"用全部 {len(rows):,} 筆訓練好了；寵物的算法跟 LightGBM 有 {bad * 100:.2f}% 的分數不一樣（最多差 {max(gap):.1e}），神經網路最多差 {gap2:.1e}")
    if bad > 0.005 or gap2 > 1e-9:
        raise SystemExit("算出來不一樣，先不要用")
    imp, shape = importance()
    tri, last = np.triu_indices(len(hf.KEYS)), G["at_day"][-1]
    lin = {"last": G["dates"][last], "days": len(G["at_day"])}
    everything = np.ones(len(G["at_day"]), bool)
    for key, hl in hf.LEARNERS.items():
        A, b = ridge(0.5 ** ((last - G["at_day"]) / hl), everything)
        lin[key] = dict(A=[float(f"{x:.7g}") for x in A[tri]], b=[float(f"{x:.7g}") for x in b])
    js = dict(v=hf.MODEL_V, made=hf.ymd(hf.now_tw().date()), first=G["dates"][G["day"].min()], upto=G["dates"][-1], last_buy=G["dates"][G["day"][rows].max()], rows=len(rows),                                       # made 要跟舊模型不一樣，寵物才知道換了
              days=len(np.unique(G["day"])),
              stocks=int(len(np.unique(G["stock"]))), keys=hf.KEYS, trees=trees, nets=nets, imp=imp, shape=shape, lin=lin, evidence=evidence)
    Path(out).write_text(json.dumps(js, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    log("寫好了：", out)
    compare(js, json.loads(hf.MODEL_PATH.read_text(encoding="utf-8")))
    rows = np.array(sample_rows())
    print("\n要換成新模型的話，tests/smoke_test.py 的 GOLD37 =", [round(float(v), 6) for v in predict(rows)])
    print("GOLD44 =", [round(float(v), 6) for v in sum(net_all(n, rows) for n in nets)])
    print("記得重算 evidence 的 old（沒學過的 2006～2014 年）和 us（美股保險），沒有的話畫面就不會寫")


def compare(new, old):
    """新模型和現在的模型並排比（準度：0 分 = 亂猜；成績：扣掉成本以後每個月）"""
    a, b = new["evidence"], old["evidence"]
    print(f"\n{'':14s}新（資料到 {new['upto']}）　現在的（到 {old['upto']}）")
    for m in hf.MODELS:
        x, y = a["models"][m["key"]], b["models"].get(m["key"])
        print(f"學法 {m['name']}：準度 {x['ic'] * 100:.1f} 分｜每個月 {x['month'] * 100:+.2f}%" + (f"　（現在的 {y['ic'] * 100:.1f} 分｜{y['month'] * 100:+.2f}%）" if y else ""))
    for s in hf.STRATEGIES:
        x, y = a["strategies"][s["key"]], b["strategies"][s["key"]]
        print(f"賣法 {s['name']}：每個月 {x['month'] * 100:+.2f}%（誤差 {x['se'] * 100:.2f}）　{y['month'] * 100:+.2f}%｜每筆 {x['er'] * 100:+.1f}%　{y['er'] * 100:+.1f}%")
    print(f"大盤（不算股息）每個月 {a['index'] * 100:+.2f}%　{b['index'] * 100:+.2f}%｜隨便選 {a['random'] * 100:+.2f}%　{b['random'] * 100:+.2f}%")


if __name__ == "__main__":
    if sys.argv[1:2] == ["download"] and len(sys.argv) == 3:
        download(sys.argv[2])
    elif sys.argv[1:2] == ["full"] and len(sys.argv) == 4:
        full(sys.argv[2], sys.argv[3])
    elif sys.argv[1:2] == ["train"] and len(sys.argv) == 4:
        train(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
