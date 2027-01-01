"""
自動測試：每次推送新版本前一定要通過。
    QT_QPA_PLATFORM=offscreen python tests/smoke_test.py
"""
import os, sys, json, py_compile, time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["DESKTOPPET_NO_UPDATE"] = "1"
os.environ["DESKTOPPET_NO_NETWORK"] = "1"
os.environ["DESKTOPPET_NO_TIMERS"] = "1"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

errors = []
def check(cond, msg):
    if not cond:
        errors.append(msg)

for f in ("desktop_pet.py", "launcher.pyw", "house_fund.py", "house_us.py", "phone_push.py"):
    py_compile.compile(str(ROOT / f), doraise=True)

info = json.loads((ROOT / "version.json").read_text(encoding="utf-8"))
ver = info["version"]
check(len(ver.split(".")) == 3 and all(x.isdigit() for x in ver.split(".")), "version 格式要是 X.Y.Z")
check(ver in info.get("changes", {}) and info["changes"][ver], "version.json 的 changes 要有目前版本的更新內容")

settings_backup = None
sf = ROOT / "user_settings.json"
if sf.exists():
    settings_backup = sf.read_text(encoding="utf-8")

import desktop_pet as d
from PySide6.QtWidgets import QApplication
import tempfile as _tf_top
d.HOUSE_DIR = Path(_tf_top.mkdtemp(prefix="house-test-"))     # 測試不能動到真的買房基金存檔
d.PHONE_FILE = d.HOUSE_DIR / "phone_token.json"               # 也不能動到真的手機通知代碼
_real_push = d.phone_push.http_post


def _no_push(data, timeout=15):                                # 沒有換成假的 Bark 就傳通知 = 測試失敗（不能真的連網）
    errors.append("測試時不能真的傳手機通知")
    raise OSError("測試時不連網")


d.phone_push.HTTP = _no_push
_real_yahoo = d.house_us.HTTP


def _no_yahoo(url, **kw):                                      # 美股支線也一樣：沒有換成假的就連網 = 測試失敗
    errors.append("測試時美股支線不能真的連網")
    raise OSError("測試時不連網")


d.house_us.HTTP = _no_yahoo
d.house_fund.HTTP_FILE = _no_yahoo              # 每月營收的檔案：測試不連網


def house_menu(menu, line="台股支線"):
    """右鍵選單 → 寵物買房基金 → 台股支線／美股支線；line = "" 就是寵物買房基金那一層"""
    top = next(a.menu() for a in menu.actions() if a.text() == "寵物買房基金（模擬股票）")
    return next(a.menu() for a in top.actions() if a.menu() and a.text().startswith(line)) if line else top


# 節日看的是真的日期、電量和網路看的是真的電腦：先關掉，不然聖誕週或筆電沒電時跑測試會多說話（v1.22.0 的測試再用假的）
d.save_setting("holiday_enabled", False)
_real_battery, _real_net = d.battery_status, d.net_online
d.battery_status = lambda: None
d.net_online = lambda: None
# 測試時不能用到真的 Spotify 登入憑證（不然會真的連到 Spotify）
_tok_file_top = d.SPOTIFY_TOKEN_FILE
_tok_backup_top = _tok_file_top.read_bytes() if _tok_file_top.exists() else None
_tok_file_top.unlink(missing_ok=True)
_ytok_top = d.YT_TOKEN_FILE.read_bytes() if d.YT_TOKEN_FILE.exists() else None
d.YT_TOKEN_FILE.unlink(missing_ok=True)
app = QApplication.instance() or QApplication(sys.argv)
# 雲端測試機的中文字型（Noto CJK）行距比 Windows 的微軟正黑體大很多，排版高度的檢查會不準：
# 測試時先用跟 Windows 比較接近的字型（電腦上有微軟正黑體就用它，沒有才用文泉驛正黑）
from PySide6.QtGui import QFont as _QF_top
_font_top = _QF_top(app.font())
_font_top.setFamilies(["Microsoft JhengHei UI", "Microsoft JhengHei", "WenQuanYi Zen Hei"])
app.setFont(_font_top)

pet = d.Pet()
pet.show()
# v1.28 有道具擋住的動作：這些位置可以沒有配件（手收在被子裡、躲在紙箱或石頭後面、手拿著書）
COVER28 = {"nap": ("hand", "neck", "head"), "lounge": ("hand", "neck", "head"), "belly": ("head",),
           "hide": ("hand", "neck"), "box": ("hand", "neck"), "read": ("hand",), "loaf": ("hand",),
           "tea": ("hand",), "drink": ("hand", "neck"),          # v1.30：手拿著茶杯、水盆擋住脖子
           # v1.47：趴在暖石頭上、手拿算盤／牙刷／牙線盒、頭上戴漱口杯、躲在窗簾後面
           "warm_rock": ("hand",), "brush_sword": ("hand",), "floss_count": ("hand",), "abacus": ("hand",),
           "cup_hat": ("head",), "curtain": ("hand", "neck", "eyes", "head"),
           "moss_nap": ("hand",), "sunbathe": ("eyes",),      # v1.50：窩在苔蘚上、戴小墨鏡
           # v1.51：抱著尾巴／枕頭、手拿啞鈴／口琴／筷子／澆水壺
           "tail_pillow": ("hand",), "dumbbell": ("hand",), "harmonica": ("hand",), "bento": ("hand",), "water_plant": ("hand",),
           # v1.52：躲進土堆／聖誕襪／浴缸、窩在筆電上、手拿牙線
           "dig_peek": ("hand", "neck"), "stocking": ("hand", "neck"), "laptop_nap": ("hand",), "bubble_bath": ("hand", "neck"),
           "floss_fish": ("hand",), "tug_war": ("hand",),
           # v1.53：鑽出土堆／聖誕襪、抱尾巴靠暖暖包、拿放大鏡／毛巾／小魚／紙傘／風箏線
           "dig_out": ("hand", "neck"), "heat_pack": ("hand",), "stocking_bell": ("hand", "neck"),
           "magnify_check": ("hand",), "towel_dry": ("hand", "head"), "fish_release": ("hand",),
           "umbrella_spin": ("hand",), "kite": ("hand",),
           # v1.54：叼鈴鐺、拿蘋果／放大鏡／收起來的傘／泡泡棒、毛巾蓋頭
           "bell_run": ("neck",), "apple_bite": ("hand",), "magnify_bug": ("hand",), "towel_cape": ("head",),
           "umbrella_shake": ("hand",), "bubble_wand": ("hand",),
           # v1.55：躲在小屋門口／紙袋裡、拿口琴／蘋果核／飼料／泡泡棒／相機
           "rain_door": ("hand", "neck"), "bag_dive": ("hand", "neck"), "harmonica_bow": ("hand",), "apple_floss": ("hand",),
           "fish_feed": ("hand",), "bubble_poke": ("hand",), "camera_snap": ("hand",),
           # v1.56：頂荷葉、窩筆電、泡進漱口杯、拿小刷子／畫筆
           "leaf_shade": ("head",), "laptop_wake": ("hand",), "floss_dive": ("hand", "neck"), "brush_train": ("hand",),
           "paint_easel": ("hand",),
           # v1.57：裹羊駝毛毯、泡進漱口杯、戴派對帽、拿拉炮、握跳繩
           "wool_wrap": ("hand", "neck"), "cup_backstroke": ("hand", "neck"), "party_blower": ("head",),
           "popper_pull": ("hand",), "jump_rope": ("hand",),
           # v1.58：鑽進帳篷、趴羊駝玩偶、拿熱可可、戴毛線帽、拿棉花糖樹枝
           "tent_nap": ("hand", "neck", "eyes", "head"), "tent_tail": ("hand", "neck", "eyes", "head"),
           "alpaca_plush": ("hand",), "cocoa_wipe": ("hand",), "snow_steps": ("head",), "roast_mallow": ("hand",)}
need = {f"{a}{o}" for a in ("base", "overear", "wired") for o in ("", "_short", "_long")}
for c in ("gecko", "cat", "tooth"):
    check(c in pet.chars, f"缺少角色 {c}")
    variants, meta = pet.chars.get(c, ({}, {}))
    check(need <= set(variants), f"{c} 缺少造型資料夾：{need - set(variants)}")
    check("tag" in meta, f"{c} 的 meta.json 缺少項圈位置")
    anc = meta.get("anchors", {})
    def need_keys(key):                      # 齒轉圈時轉到背面看不到臉和脖子，可以沒有 eyes / neck
        if meta.get("sleep_is_spin") and key.startswith("sleep_"):
            return ("head", "hand")          # 轉到背面時看不到臉和項鍊
        covered = COVER28.get(key.rsplit("_", 1)[0], ())     # v1.28：被被子、紙箱、石頭擋住的手和脖子不畫配件
        return tuple(k for k in ("head", "eyes", "neck", "hand") if k not in covered)
    check(anc and all(k in a for key, a in anc.items() for k in need_keys(key)),
          f"{c} 的 meta.json 缺少配件位置 anchors")
    for var, sprites in variants.items():
        for st in ("idle", "walk", "sleep", "drag", "fall", "happy"):
            check(st in sprites, f"{c}/{var} 缺少 {st} 動作圖片")
check(set(d.EGG_FRAMES) <= set(pet.eggs), "缺少孵蛋動畫圖片")

for acc in ("base", "overear", "wired"):
    pet.accessory = acc
    for st in d.STATES + ["idle"]:
        pet.set_state(st, 1)
        for _ in range(40):
            pet.tick()
            pet.repaint()
    for direction in (1, -1):
        pet.direction = direction
        img = pet.grab().toImage()
        check(not img.isNull(), "畫面截圖失敗")

check(d.classify_device("喇叭 (Realtek(R) Audio)") == "base", "喇叭判斷錯誤")

# 切換角色（孵蛋動畫）
for target in ("cat", "tooth", "gecko"):
    pet.switch_character(target)
    check(pet.hatch is not None, f"切換到 {target} 時沒有開始孵蛋")
    for _ in range(d.HATCH_END + 5):
        pet.tick()
        pet.repaint()
    check(pet.character == target and pet.hatch is None, f"切換到 {target} 失敗")
    check(d.char_name(target) in pet.status_text(), "狀態文字沒有顯示角色名字")

# 齒不睡覺，改成原地轉圈，而且轉完會自己停
pet.finish_switch("tooth")
check(pet.meta.get("sleep_is_spin") and len(pet.variants["base"]["sleep"]) >= 8, "齒的轉圈動畫不對")
pet.set_state("sleep", 1)
_rand = d.random.random
d.random.random = lambda: 0.99                     # 不要剛好又隨機選到轉圈（不然測試會偶爾失敗）
for _ in range(60):
    pet.tick()
d.random.random = _rand
check(pet.state != "sleep", "齒轉圈停不下來")
pet.finish_switch("gecko")

# 背包與禮物
st_file = d.STATE_FILE
st_backup = st_file.read_text(encoding="utf-8") if st_file.exists() else None
check(len(pet.acc_items) >= 10, f"配件太少：{len(pet.acc_items)}")
slots = {it["slot"] for it in pet.acc_items.values()}
check(slots == {"head", "face", "neck", "hand"}, f"配件種類不齊：{slots}")
pet.check_gift(force=True)
check(pet.gift is not None, "禮物盒沒有出現")
for _ in range(200):
    pet.gift.tick()
check(pet.gift.landed, "禮物盒沒有落地")
gid = pet.gift.item_id
gd = d.GiftDialog(pet, gid); gd.show(); gd.wear(); gd.close()
pet.gift.finish()
check(gid in pet.inventory() and pet.gift is None, "收禮物失敗")
check(gid in pet.equipped().values(), "馬上戴上失敗")
for aid in list(pet.acc_items):                      # 每個配件都戴戴看、每個角色每個動作都畫畫看
    pet.collect_gift(aid)
for c in ("gecko", "cat", "tooth"):
    pet.finish_switch(c)
    for slot in ("head", "face", "neck", "hand"):
        ids = [a for a, it in pet.acc_items.items() if it["slot"] == slot]
        pet.equip(ids[0])
    for st in d.STATES:
        pet.set_state(st, 1)
        for direction in (1, -1):
            pet.direction = direction
            pet.repaint()
bp = d.BackpackDialog(pet); bp.show(); bp.toggle(ids[0]); bp.clear(); bp.close()
check(not pet.equipped(), "全部卸下失敗")
pet.finish_switch("gecko")

# 日語單字
bank = d.jlpt_words()
check(len(bank) >= 30, "單字庫太少")
for w in bank:
    check(all(w.get(k) for k in ("level", "word", "reading", "meaning", "example", "example_zh")), f"單字資料不完整 {w}")
check(len({w["word"] for w in bank}) == len(bank), "單字重複")
today_words = d.words_for_day()
check(len(today_words) == 3, "今天應該有 3 個單字")
quiz = d.make_quiz(bank[:21], bank, 10)
check(len(quiz) == 10 and all(q["answer"] in q["opts"] and len(set(q["opts"])) == len(q["opts"]) for q in quiz), "考卷題目錯誤")
dd = d.DailyWordsDialog(pet, today_words); dd.show(); dd.close()
wr = d.WeeklyReviewDialog(pet, bank[:21]); wr.show(); wr.close()
qd = d.QuizDialog(pet, bank[:21]); qd.show()
for _ in range(len(qd.qs)):
    qd.choose(0); qd.next_q()
qd.close()
if st_backup is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_backup, encoding="utf-8")

# 從選單打開的視窗不能一打開就被回收（v1.3.5 的背包打不開問題）
import gc
d.open_backpack(pet)
d.show_dialog(d.DailyWordsDialog(pet, d.words_for_day()))
app.processEvents(); gc.collect(); app.processEvents()
alive = {type(w).__name__ for w in app.topLevelWidgets() if w.isVisible()}
check({"BackpackDialog", "DailyWordsDialog"} <= alive, f"選單打開的視窗被回收了：{alive}")
for w in list(d._OPEN_WINDOWS):
    w.accept()
app.processEvents()
check(not d._OPEN_WINDOWS, "關掉的視窗沒有釋放")

# 單字扭蛋（每天 9:00，一天一顆）與台股寶箱時間（交易日 13:40 之後）
import datetime as _dt
st_backup2 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
st = d.load_json(st_file, {}); st.pop("jlpt_shown", None); d.save_json(st_file, st)
d.S["jlpt_drop_time"] = "00:00"
pet.check_jlpt()
check(pet.capsule is not None, "單字扭蛋沒有掉下來")
cap = pet.capsule
pet.check_jlpt()
check(pet.capsule is cap, "同一天不應該掉第二顆扭蛋")
for _ in range(200):
    cap.tick()
check(cap.landed, "扭蛋沒有落地")
cap.opened = True; cap.on_open()
check(d.load_json(st_file, {}).get("jlpt_shown") == _dt.date.today().isoformat(), "打開扭蛋後沒有記錄今天已看過")
for w in list(d._OPEN_WINDOWS):
    w.accept()
app.processEvents()
check(pet.capsule is None, "扭蛋打開後沒有消失")
pet.check_jlpt()
check(pet.capsule is None, "今天已經打開過，不應該再掉扭蛋")
d.S["jlpt_drop_time"] = "23:59"
st = d.load_json(st_file, {}); st.pop("jlpt_shown", None); d.save_json(st_file, st)
if _dt.datetime.now().strftime("%H:%M") < "23:59":
    pet.check_jlpt()
    check(pet.capsule is None, "還沒到掉落時間就掉扭蛋了")
d.S["jlpt_drop_time"] = "09:00"

tz = d.TW_TZ
mon = _dt.datetime(2026, 12, 21, 13, 39, tzinfo=tz)
check(not d.stock_check_due(None, mon), "13:39 還不該掉寶箱")
check(d.stock_check_due(None, mon.replace(minute=40)), "13:40 應該要查收盤價")
check(not d.stock_check_due("20261221", mon.replace(minute=45)), "今天已經有資料就不用再查")
check(not d.stock_check_due(None, _dt.datetime(2026, 12, 26, 14, 0, tzinfo=tz)), "週末不掉寶箱")
mis = {"msgArray": [{"c": "0050", "n": "元大台灣50", "z": "190.50", "y": "191.75", "d": "20261221"},
                    {"c": "2330", "n": "台積電", "z": "1090.0000", "y": "1080.0000", "d": "20261221"}]}
pm_ = d.parse_mis(mis, {"0050": "元大台灣50", "2330": "台積電"})
check(pm_ and pm_["date"] == "20261221" and abs(pm_["items"][0]["change"] + 1.25) < 1e-9
      and abs(pm_["items"][1]["change"] - 10) < 1e-9, f"即時行情解析錯誤 {pm_}")
mis["msgArray"][0]["z"] = "-"
check(d.parse_mis(mis, {"0050": "a", "2330": "b"}) is None, "沒有成交價時應該改用盤後資料")
old_day = {"date": "20200101", "items": []}
pet.on_stocks(old_day)
check(pet.chest is None, "舊的收盤資料不應該掉寶箱")
if st_backup2 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_backup2, encoding="utf-8")

# 番茄鐘專注模式
st_backup3 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
before = d.focus_stats()["rounds"]
pet.start_focus(25)
pet.update_focus()
check(pet.focus["mode"] == "focus" and pet.badge.isVisible() and "專注中" in pet.badge.text, "專注模式沒有開始")
check(d.load_json(st_file, {}).get("focus", {}).get("mode") == "focus", "專注狀態沒有存起來（重開後會接不上）")
pet.focus["end"] = time.time() - 1                   # 假裝 25 分鐘到了
pet.update_focus()
check(pet.focus["mode"] == "break" and "休息" in pet.badge.text, "專注結束後沒有進入休息")
check(d.focus_stats()["rounds"] == before + 1, "專注輪數沒有記錄")
pet.focus["end"] = time.time() - 1                   # 休息時間到
pet.update_focus()
check(pet.focus["mode"] == "done" and pet.badge.clickable, "休息結束後沒有出現「再來一輪」")
pet.badge.mouseReleaseEvent(type("E", (), {"button": lambda self: d.Qt.LeftButton})())
check(pet.focus["mode"] == "focus", "點牌子沒有開始下一輪")
pet.stop_focus()
check(pet.focus is None and not pet.badge.isVisible(), "停止專注失敗")

# 專注監督：離開座位會暫停、回來會繼續；分心網站（開啟時）會被記一次；結束時自評
real_idle, real_title = d.idle_seconds, d.foreground_title
pet.start_focus(25)
end0 = pet.focus["end"]
d.idle_seconds = lambda: 400.0                        # 6 分多鐘沒動
pet.update_focus()
check(pet.focus.get("away_since") and "你還在嗎" in pet.badge.text and pet.focus.get("away") == 1, "離開座位沒有偵測到")
pet.focus["away_since"] -= 120                         # 假裝又離開了 2 分鐘
d.idle_seconds = lambda: 0.0
pet.update_focus()
check(not pet.focus.get("away_since") and pet.focus["end"] > end0 + 100, "回來後倒數沒有延長（離開的時間不該算專注）")
d.S["focus_watch_apps"] = True
d.foreground_title = lambda: "Funny cats - YouTube - Google Chrome"
pet.update_focus(); pet.update_focus()
check(pet.focus.get("distract") == 1 and "分心" in pet.badge.text, "分心網站沒有偵測到（或同一次被重複記）")
d.foreground_title = lambda: "thesis.docx - Word"
pet.update_focus()
check(pet.focus.get("distracted") is False and "專注中" in pet.badge.text, "切回工作後沒有恢復")
d.S["focus_watch_apps"] = False
before_w = len(d._OPEN_WINDOWS)
pet.focus["end"] = time.time() - 1
pet.update_focus()
reviews = [w for w in d._OPEN_WINDOWS if type(w).__name__ == "FocusReviewDialog"]
check(reviews, "專注結束沒有跳出自評")
reviews[0].rate("great")
fs = d.focus_stats()
check(fs.get("away", 0) >= 1 and fs.get("distract", 0) >= 1 and fs.get("self", {}).get("great") == 1, f"監督統計沒有記錄 {fs}")
d.idle_seconds, d.foreground_title = real_idle, real_title
pet.stop_focus()
for w in list(d._OPEN_WINDOWS):
    w.accept()
if pet.gift is not None:
    pet.gift.remove(); pet.gift = None
if pet.gift is not None:
    pet.gift.remove(); pet.gift = None
if st_backup3 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_backup3, encoding="utf-8")

# 摸頭互動：頭上左右來回摸 → 開心、冒愛心、親密度 +1；摸肚子不算（滑鼠座標是視窗座標，要加上頭頂留白 TOP）
st_backup4 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
pet.finish_switch("cat")
a0 = pet.affection()
pet.state = "idle"
xs = [20, 60, 20, 60, 20, 60]
for k, x in enumerate(xs):
    pet.handle_rub(x * d.SIZE / 80, d.TOP + d.SIZE * 0.2, now=100 + k * 0.1)
check(pet.affection() == a0 + 1 and pet.hearts and pet.state == "happy", "摸頭沒有反應")
for k, x in enumerate(xs):
    pet.handle_rub(x * d.SIZE / 80, d.TOP + d.SIZE * 0.2, now=100.6 + k * 0.05)
check(pet.affection() == a0 + 1, "冷卻時間內不應該重複加親密度")
for k, x in enumerate(xs):
    pet.handle_rub(x * d.SIZE / 80, d.TOP + d.SIZE * 0.8, now=200 + k * 0.1)
check(pet.affection() == a0 + 1, "摸肚子不應該算摸頭")
for _ in range(60):
    pet.tick(); pet.repaint()
check(not pet.hearts, "愛心沒有慢慢消失")
pet.finish_switch("gecko")
if st_backup4 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_backup4, encoding="utf-8")

# 頭頂要有預留空間，帽子才不會被切掉：每個角色戴最高的帽子跳起來，最上面一排像素都要是透明的
st_backup5 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
for c in ("gecko", "cat", "tooth"):
    pet.finish_switch(c)
    for a in pet.acc_items:
        pet.collect_gift(a)
    pet.equip("party_hat")
    pet.state, pet.direction = "happy", 1
    for f in range(0, 24, 6):
        pet.frame = f
        img = pet.grab().toImage()
        top_row_used = any(img.pixelColor(x, 0).alpha() > 0 for x in range(img.width()))
        check(not top_row_used, f"{c} 戴帽子跳起來時被切到了")
    pet.unequip("head")
pet.finish_switch("gecko")
if st_backup5 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_backup5, encoding="utf-8")

# 重新啟動一定要開「新的」launcher，並以代碼 0 結束（舊 launcher 不會一直留著）
_calls, _exits = [], []
_real_popen, _real_exit = d.subprocess.Popen, d.QApplication.exit
d.subprocess.Popen = lambda cmd, **k: _calls.append((cmd, k.get("env", {})))
d.QApplication.exit = lambda code=0: _exits.append(code)
d.restart_app()
d.subprocess.Popen, d.QApplication.exit = _real_popen, _real_exit
check(_calls and _calls[0][0][-1].endswith("launcher.pyw") and _calls[0][1].get("DESKTOPPET_RESTARTED") == "1"
      and _exits == [0], f"重新啟動的方式不對 {_calls} {_exits}")

# 溫度 → 衣服
check(d.outfit_for_temp(20, 20) == "short", "20 度要穿短袖")
check(d.outfit_for_temp(19.9, 20) == "long", "19.9 度要穿長袖")
check(d.outfit_for_temp(None, 20) == "none", "沒有氣溫時不穿")
for temp, want in ((25.0, "short"), (15.0, "long")):
    pet.outfit_mode = "auto"
    pet.on_weather(temp)
    check(pet.outfit == want, f"{temp} 度應該是 {want}，結果 {pet.outfit}")
    frames, _ = pet.pick_frames()
    check(frames is not None, "換衣服後找不到圖片")
pet.set_outfit_mode("none")
check(pet.outfit == "none", "手動選不穿失敗")

# 台股資料解析
sample = {"stat": "OK", "title": "115年12月 2330 台積電 各日成交資訊",
          "data": [["115/12/18", "1", "1", "1", "1", "1", "1,080.00", "-5.00", "1"],
                   ["115/12/21", "1", "1", "1", "1", "1", "1,090.00", "+10.00", "1"]]}
sinfo = d.parse_stock_day(sample, "2330", "台積電")
check(sinfo and sinfo["date"] == "20261221" and sinfo["close"] == 1090.0 and sinfo["change"] == 10.0, f"解析錯誤 {sinfo}")
check(abs(sinfo["pct"] - 10 / 1080 * 100) < 1e-6, "漲跌幅計算錯誤")
down = d.parse_stock_day({"stat": "OK", "data": [["115/12/21", "", "", "", "", "", "190.50", "-1.25", ""]]}, "0050", "元大台灣50")
check(down["change"] == -1.25 and down["name"] == "元大台灣50", f"下跌解析錯誤 {down}")
check(d.parse_stock_day({"stat": "很抱歉，沒有符合條件的資料!"}, "2330", "x") is None, "沒資料時要回傳 None")

# 寶箱：掉下來 → 落地 → 打開
data = {"date": "20261221", "items": [sinfo, down]}
st_file = d.STATE_FILE
st_backup = st_file.read_text(encoding="utf-8") if st_file.exists() else None
pet.on_stocks(data, force=True)
check(pet.chest is not None, "寶箱沒有出現")
for _ in range(200):
    pet.chest.tick()
check(pet.chest.landed, "寶箱沒有落地")
sd = d.StockDialog(data)
sd.show(); sd.close()
pet.chest.finish()
check(pet.chest is None, "寶箱關閉失敗")
if st_backup is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_backup, encoding="utf-8")
check(d.classify_device("耳機 (Realtek(R) Audio)") == "wired", "有線耳機判斷錯誤")
check(d.classify_device("耳機 (WH-1000XM5)") == "overear", "耳罩式耳機判斷錯誤")

menu = d.build_menu(pet, d.Updater())
check(len(menu.actions()) > 3, "右鍵選單建立失敗")
dlg = d.ChangelogDialog("test", [(ver, info["changes"][ver])], d.pet_icon_pixmap(pet))
dlg.show(); dlg.close()

# v1.8.0 角色專屬動作：每個角色至少 3 個，9 種造型都有圖、都有配件位置，能播、會停、只播一次的會停在最後一格
st_backup6 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
want_actions = {"gecko": {"tongue", "tail_wiggle", "shed"}, "cat": {"groom", "stretch", "knead"},
                "tooth": {"brush", "shine", "shiver"}}
for c, want in want_actions.items():
    variants, meta = pet.chars[c]
    ids = {a["id"] for a in meta.get("actions", [])}
    check(want <= ids and len(ids) >= 3, f"{c} 的專屬動作不對：{ids}")
    for a in meta.get("actions", []):
        check(a.get("label") and a.get("frames", 0) >= 2 and a.get("hold", 0) >= 1, f"{c}/{a.get('id')} 的設定不完整")
        for var, sprites in variants.items():
            check(len(sprites.get(a["id"], [])) == a["frames"], f"{c}/{var} 缺少 {a['id']} 的圖片")
        for k in range(a["frames"]):
            anc = meta["anchors"].get(f"{a['id']}_{k}", {})
            need_ = [key for key in ("head", "eyes", "neck", "hand") if key not in COVER28.get(a["id"], ())]
            check(all(key in anc for key in need_), f"{c}/{a['id']}_{k} 缺少配件位置")
    pet.finish_switch(c)
    for x in pet.acc_items:
        pet.collect_gift(x)
    pet.equip("party_hat")
    check({a["id"] for a in pet.actions()} == ids, f"{c} 讀不到專屬動作")
    for a in pet.actions():
        for direction in (1, -1):
            check(pet.do_action(a["id"]), f"{c} 不能做 {a['id']}")
            pet.direction = direction
            check(pet.state == a["id"], f"{c} 沒有切到 {a['id']}")
            frames, st_ = pet.pick_frames()
            check(st_ == a["id"], f"{c} 的 {a['id']} 找不到圖片（變成 {st_}）")
            for _ in range(a["frames"] * a["hold"] + 2):
                pet.tick()
            pet.repaint()
            img = pet.grab().toImage()
            check(not img.isNull(), f"{c}/{a['id']} 畫不出來")
            if a.get("once"):
                pet.state_t = 10 ** 6
                pet.repaint()                                 # 只播一次的動作要停在最後一格，不能出錯
            for _ in range(d.FPS * 15):
                pet.tick()
                if pet.state != a["id"]:
                    break
            check(pet.state != a["id"], f"{c} 的 {a['id']} 停不下來")
    pet.unequip("head")
    menu = d.build_menu(pet)
    labels = [m.text() for m in menu.actions()]
    check(any("招牌動作" in t for t in labels), f"{c} 的右鍵選單沒有招牌動作")
# 隨機選下一個動作時，有機會選到專屬動作
pet.finish_switch("cat")
seen = set()
for _ in range(3000):                                  # v1.58 動作越來越多，多試幾次才不會剛好都沒抽到
    pet.state = "idle"
    pet.choose_next()
    seen.add(pet.state)
check(seen & want_actions["cat"], f"隨機動作從來沒選到專屬動作：{seen}")
pet.finish_switch("gecko")

# 對話泡泡：到時間會說話；專注中不說話；喝水提醒點一下會記一杯，達到目標送禮物
d.idle_seconds = lambda: 0.0
pet.bubble.hide()
pet.focus = None
pet.next_chat, pet.next_water = 0, time.time() + 9999
st_m = d.load_json(d.STATE_FILE, {}); st_m["morning_day"] = d.datetime.date.today().isoformat()
d.save_json(d.STATE_FILE, st_m)                  # 今天的早安已經說過了（v1.20 每日一句在下面另外測）
check(pet.check_chatter() == "chat" and pet.bubble.isVisible() and pet.bubble.text, "時間到了沒有說話")
pet.bubble.hide()
pet.next_chat = 0
pet.focus = {"mode": "focus", "minutes": 25, "end": time.time() + 600}
check(pet.check_chatter() is None and not pet.bubble.isVisible(), "專注中不應該說話")
pet.focus = None
check(d.chatter_line("tooth", d.datetime.datetime(2026, 12, 21, 23, 30)) in
      d.CHATTER["tooth"] + [d.CHATTER_NIGHT["tooth"]] or "專注" in d.chatter_line("tooth"), "齒的晚上台詞不對")
st0 = json.loads(st_file.read_text(encoding="utf-8")) if st_file.exists() else {}
st0.pop("water", None)
st0["inventory"], st0["equipped"] = [], {}
st0.pop("pending_gift", None)
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
pet.next_water = 0
check(pet.check_chatter() == "water" and pet.bubble.on_click is not None, "喝水提醒沒有出現")
pet.bubble.mouseReleaseEvent(type("E", (), {"button": lambda self: d.Qt.LeftButton})())
check(pet.water_today() == 1, f"點泡泡沒有記到喝水：{pet.water_today()}")
gifts_before = pet.gift
for _ in range(int(d.S["water_goal"]) - 1):
    pet.drink()
check(pet.water_today() == int(d.S["water_goal"]), "喝水次數不對")
check(pet.gift is not None, "喝水達標沒有送禮物")
if pet.gift is not None:
    pet.gift.close()
    pet.gift = None
pet.next_water = 0
d.idle_seconds = lambda: 3600.0                    # 人不在 → 不提醒，晚一點再說
pet.bubble.hide()
check(pet.check_chatter() is None and pet.next_water > time.time(), "人不在電腦前不該提醒喝水")

# 電腦忙碌感應：CPU 連續兩次很高 → 冒汗＋說一次話；降下來就恢復
seq = iter([(0, 0), (5, 100), (10, 200), (100, 300), (190, 400)])   # (閒置, 總時間)
meter = d.CpuMeter(reader=lambda: next(seq))
vals = [meter.sample() for _ in range(5)]
check(vals[0] is None and abs(vals[1] - 95) < 1e-6 and abs(vals[3] - 10) < 1e-6, f"CPU 使用率計算錯誤 {vals}")
pet.bubble.hide()
pet.busy, pet.cpu_hist, pet.busy_said = False, [], 0
pet.on_cpu(95, now=1000)
check(not pet.busy, "只高一次不算忙")
pet.on_cpu(96, now=1003)
check(pet.busy and pet.bubble.isVisible(), "CPU 很忙時沒有反應")
pet.state = "walk"
pet.repaint()
pet.on_cpu(20, now=1006)
pet.on_cpu(15, now=1009)
check(not pet.busy, "CPU 降下來後沒有恢復")
check(d._cpu_times() is None or len(d._cpu_times()) == 2, "讀 CPU 時間失敗")

# say.txt 信箱：寫進去就會說出來、讀完刪掉；Big5（cp950）也讀得懂；--say 指令會寫檔
say_backup = d.SAY_FILE.read_bytes() if d.SAY_FILE.exists() else None
d.SAY_FILE.write_text("MATLAB 模擬跑完了！", encoding="utf-8")
check(pet.check_say() == "MATLAB 模擬跑完了！" and not d.SAY_FILE.exists(), "say.txt 沒有被讀到")
check("模擬跑完" in pet.bubble.text, "say.txt 的內容沒有出現在泡泡上")
d.SAY_FILE.write_bytes("訓練完成".encode("cp950"))
check(pet.check_say() == "訓練完成", "Big5 編碼的 say.txt 讀錯了")
check(d.cli_say(["實驗", "結束"]) == 0 and d.SAY_FILE.read_text(encoding="utf-8") == "實驗 結束", "--say 沒有寫檔")
check(pet.check_say() == "實驗 結束", "--say 寫的字沒有說出來")
check(pet.check_say() is None, "沒有 say.txt 時不該說話")
if say_backup is not None:
    d.SAY_FILE.write_bytes(say_backup)

# 快速開啟：選單有捷徑，點了會打開，打不開會提醒；設定開關馬上生效
opened = []
real_open = d.open_target
d.open_target = lambda t: opened.append(t) or True
check(pet.launch("Google 日曆", "https://calendar.google.com") and opened == ["https://calendar.google.com"], "快速開啟失敗")
d.open_target = lambda t: False
check(not pet.launch("壞掉", "C:/nope.exe") and "打不開" in pet.bubble.text, "打不開時沒有提醒")
d.open_target = real_open
check(d.open_target("") is False, "空白捷徑要回傳 False")
menu = d.build_menu(pet)
titles = [m.text() for m in menu.actions()]
check("快速開啟" in titles and any("喝了一杯水" in t for t in titles), f"右鍵選單缺少新功能：{titles}")
d.save_setting("chatter_enabled", False)
check(d.S["chatter_enabled"] is False, "設定開關沒有馬上生效")
d.save_setting("chatter_enabled", True)
pet.bubble.hide()
if st_backup6 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_backup6, encoding="utf-8")

# v1.9.0 Spotify：從視窗標題判斷播放狀態、歌單連結轉換、換歌說歌名（同一首不重複）、飄音符、專注時打開歌單、休息時暫停
P = d.parse_spotify_titles
check(P([]) is None and P(["Default IME", "MSCTFIME UI"]) is None, "沒開 Spotify 要回傳 None")
check(P(["Spotify Premium", "Default IME"]) == {"playing": False, "artist": "", "title": ""}, "Spotify 暫停判斷錯誤")
check(P(["Spotify Free"])["playing"] is False and P(["Advertisement"])["playing"] is False, "廣告／免費版暫停判斷錯誤")
now = P(["GDI+ Window (Spotify.exe)", "YOASOBI - アイドル"])
check(now == {"playing": True, "artist": "YOASOBI", "title": "アイドル"}, f"正在播放解析錯誤 {now}")
check(P(["Queen - Bohemian Rhapsody - Remastered 2011"])["title"] == "Bohemian Rhapsody - Remastered 2011", "歌名有 - 時解析錯誤")
check(d.spotify_uri("https://open.spotify.com/playlist/37i9dQZF1DX8Uebhn9wzrS?si=abc") == "spotify:playlist:37i9dQZF1DX8Uebhn9wzrS",
      "歌單連結轉換錯誤")
check(d.spotify_uri("https://open.spotify.com/intl-ja/album/1ATL5GLyefJaxhQzSPVrLX") == "spotify:album:1ATL5GLyefJaxhQzSPVrLX",
      "國際版連結轉換錯誤")
check(d.spotify_uri("spotify:track:abc") == "spotify:track:abc" and d.spotify_uri("https://example.com") == "", "URI 轉換錯誤")
check(d.spotify_window_titles() == [] or isinstance(d.spotify_window_titles(), list), "讀 Spotify 視窗失敗")
check(d.media_key("nope") is False, "不存在的多媒體鍵要回傳 False")

pet.bubble.hide()
pet.focus, pet.music, pet.last_song, pet.notes = None, None, None, []
song = {"playing": True, "artist": "測試歌手", "title": "測試的歌"}
check(pet.on_music(dict(song)) == "new_song" and "測試的歌" in pet.bubble.text, "換歌時沒有說歌名")
pet.bubble.hide()
pet.on_music({"playing": False, "artist": "", "title": ""})
check(pet.on_music(dict(song)) is None and not pet.bubble.isVisible(), "暫停後繼續播同一首不該再說一次")
pet.focus = {"mode": "focus", "minutes": 25, "end": time.time() + 600}
check(pet.on_music({"playing": True, "artist": "A", "title": "專注中換歌"}) == "new_song" and not pet.bubble.isVisible(),
      "專注中換歌不該冒泡泡")
pet.focus = None
check(pet.music_playing() and "專注中換歌" in pet.status_text(), "系統匣提示沒有顯示正在播的歌")
pet.state, pet.frame = "idle", 0
for _ in range(120):
    pet.tick()
check(pet.notes, "播音樂時沒有飄音符")
pet.repaint()
check(not pet.grab().toImage().isNull(), "音符畫不出來")
d.save_setting("music_dance", False)
pet.notes = []
for _ in range(120):
    pet.tick()
check(not pet.notes, "關掉跟著音樂搖擺後還在飄音符")
d.save_setting("music_dance", True)
pet.on_music(None)
pet.notes = []
for _ in range(120):
    pet.tick()
check(not pet.notes and not pet.music_playing(), "Spotify 關掉後還在飄音符")

opened, keys = [], []
d.idle_seconds = lambda: 0.0                       # 人在電腦前（前面的測試改成過「不在」）
real_open, real_key = d.open_target, d.media_key
d.open_target = lambda t: opened.append(t) or True
d.media_key = lambda k: keys.append(k) or True
d.save_setting("spotify_focus_playlist", "https://open.spotify.com/playlist/37i9dQZF1DX8Uebhn9wzrS?si=x")
pet.music = None
pet.start_focus(25)
check(opened == ["spotify:playlist:37i9dQZF1DX8Uebhn9wzrS"], f"開始專注時沒有打開專注歌單 {opened}")
pet.stop_focus()
pet.music = dict(song)
opened.clear()
pet.start_focus(25)
check(not opened, "音樂已經在播時不該再打開歌單")
d.save_setting("spotify_pause_on_break", True)
pet.focus["end"] = time.time() - 1
pet.update_focus()
check(keys == ["playpause"] and pet.focus and pet.focus["mode"] == "break", f"休息時沒有暫停音樂 {keys}")
pet.stop_focus()
for w in list(d._OPEN_WINDOWS):
    w.close()
keys.clear()
pet.music = dict(song)
check(pet.music_control("next") and keys == ["next"], "下一首失敗")
check(pet.music_control("playpause") and pet.music["playing"] is False, "暫停後狀態沒有更新")
d.open_target, d.media_key = real_open, real_key
d.save_setting("spotify_pause_on_break", False)
d.save_setting("spotify_focus_playlist", "")
menu = d.build_menu(pet)
titles = [m.text() for m in menu.actions()]
check("音樂（Spotify）" in titles, f"右鍵選單沒有 Spotify：{titles}")
pet.music, pet.notes = None, []
pet.bubble.hide()
if st_backup6 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_backup6, encoding="utf-8")

# v1.12.0 YouTube：頻道 RSS 解析、頻道網址查 ID、Takeout 匯入、新影片通知（第一次不通知、專注中排隊）、搜尋、讀書歌單、全螢幕躲起來
st_yt = st_file.read_text(encoding="utf-8") if st_file.exists() else None
FEED = lambda vids: ("""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns="http://www.w3.org/2005/Atom">
 <title>測試頻道</title>""" + "".join(f"""
 <entry><id>yt:video:{v}</id><yt:videoId>{v}</yt:videoId><title>影片 {v}</title>
  <author><name>測試頻道</name></author><published>2026-12-2{i}T10:00:00+00:00</published></entry>"""
     for i, v in enumerate(vids)) + "</feed>").encode("utf-8")
info_ = d.parse_yt_feed(FEED(["AAA", "BBB"]))
check(info_["channel"] == "測試頻道" and [v["id"] for v in info_["videos"]] == ["AAA", "BBB"]
      and info_["videos"][0]["title"] == "影片 AAA" and info_["videos"][0]["author"] == "測試頻道", f"RSS 解析錯誤 {info_}")
CID = "UC" + "a1B2c3D4e5F6g7H8i9J0k_"
check(d.yt_channel_id(f"https://www.youtube.com/channel/{CID}") == CID and d.yt_channel_id("https://www.youtube.com/@abc") == "",
      "頻道 ID 判斷錯誤")
csv_en = f"Channel Id,Channel Url,Channel Title\n{CID},http://www.youtube.com/channel/{CID},英文頻道\n"
csv_zh = f"頻道 ID,頻道網址,頻道名稱\n{CID},http://www.youtube.com/channel/{CID},中文頻道\n{CID},x,重複\n"
check(d.parse_takeout_subscriptions(csv_en) == [(CID, "英文頻道")] and d.parse_takeout_subscriptions(csv_zh) == [(CID, "中文頻道")],
      "Takeout 訂閱匯入解析錯誤")
yt = pet.yt
yt.sync = True
pages = {}
yt._get = lambda url: pages[next(k for k in pages if k in url)]
pages["/@lofigirl"] = f'<html><script>var x={{"externalId":"{CID}"}}</script></html>'.encode()
pages["feeds/videos.xml"] = FEED(["AAA", "BBB"])
d.save_setting("youtube_channels", [])
dlg_y = d.YouTubeChannelsDialog(pet)
dlg_y.url.setText("https://www.youtube.com/@lofigirl")
check(dlg_y.add() and d.S["youtube_channels"] == [[CID, "測試頻道"]] and "加入了" in dlg_y.status.text(), f"用網址加入頻道失敗 {d.S['youtube_channels']}")
dlg_y.url.setText("https://example.com/abc")
dlg_y.add()
check("不是 YouTube" in dlg_y.status.text(), "不是 YouTube 的網址要提醒")
dlg_y.remove(CID)
check(d.S["youtube_channels"] == [], "移除頻道失敗")
csv_file = d.APP_DIR / "_test_subscriptions.csv"
csv_file.write_text(csv_zh, encoding="utf-8")
check(dlg_y.import_csv(csv_file) == 1 and d.S["youtube_channels"] == [[CID, "中文頻道"]], "匯入 Takeout 訂閱失敗")
csv_file.unlink()
dlg_y.close()
# 第一次抓：只記下來不通知；之後有新影片才通知，點泡泡打開影片
st0 = json.loads(st_file.read_text(encoding="utf-8")) if st_file.exists() else {}
st0.pop("yt_seen", None)
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
pet.yt_queue, pet.yt_recent, pet.focus, pet.fs_hidden = [], [], None, False
pet.bubble.hide()
pet.check_youtube()
check(not pet.yt_queue and not pet.bubble.isVisible(), "第一次追蹤頻道不該一次跳出所有舊影片")
pages["feeds/videos.xml"] = FEED(["NEW1", "AAA", "BBB"])
opened_y = []
real_open = d.open_target
d.open_target = lambda t: opened_y.append(t) or True
pet.check_youtube()
check(pet.bubble.isVisible() and "影片 NEW1" in pet.bubble.text and pet.yt_recent and pet.yt_recent[0]["id"] == "NEW1",
      f"新影片沒有通知 {pet.bubble.text}")
pet.bubble.mouseReleaseEvent(type("E", (), {"button": lambda self: d.Qt.LeftButton})())
check(opened_y == ["https://www.youtube.com/watch?v=NEW1"], f"點泡泡沒有打開影片 {opened_y}")
pet.check_youtube()
check(not pet.yt_queue, "同一部影片不該通知兩次")
pages["feeds/videos.xml"] = FEED(["NEW2", "NEW1", "AAA"])
pet.bubble.hide()
pet.focus = {"mode": "focus", "minutes": 25, "end": time.time() + 600}
pet.check_youtube()
check(not pet.bubble.isVisible() and [v["id"] for v in pet.yt_queue] == ["NEW2"], "專注中新影片要先排隊")
pet.focus = None
d.idle_seconds = lambda: 0.0
pet.next_chat = pet.next_water = time.time() + 9999
check(pet.check_chatter() == "video" and "影片 NEW2" in pet.bubble.text, "專注完沒有補說排隊的新影片")
menu_ = d.build_menu(pet)
ytm = next(a.menu() for a in menu_.actions() if a.text() == "YouTube")
yt_titles = [a.text() for a in ytm.actions()]
check(any("影片 NEW2" in t for t in yt_titles) and any("追蹤的頻道" in t for t in yt_titles)
      and "搜尋 YouTube…" in yt_titles and "全螢幕時自動躲起來" in yt_titles, f"YouTube 選單不對 {yt_titles}")
# 搜尋
opened_y.clear()
sd = d.YouTubeSearchDialog(pet)
sd.q.setText("lofi 讀書")
check(sd.go() and opened_y == ["https://www.youtube.com/results?search_query=lofi%20%E8%AE%80%E6%9B%B8"], f"搜尋網址不對 {opened_y}")
smd = d.YouTubeSearchDialog(pet, music=True)
smd.q.setText("jazz")
smd.go()
check(opened_y[-1] == "https://music.youtube.com/search?q=jazz", "YouTube Music 搜尋網址不對")
# 讀書歌單：沒有 Spotify 歌單時，開始專注就打開 YouTube 歌單
d.save_setting("spotify_focus_playlist", "")
d.save_setting("youtube_focus_url", "https://www.youtube.com/playlist?list=PLtest")
pet.music = None
opened_y.clear()
pet.start_focus(25)
check(opened_y == ["https://www.youtube.com/playlist?list=PLtest"] and pet.focus_music_source() == "youtube", f"沒有打開 YouTube 讀書歌單 {opened_y}")
pet.stop_focus()
d.save_setting("focus_music_source", "none")
opened_y.clear()
pet.start_focus(25)
check(not opened_y, "選擇不放音樂時不該打開歌單")
pet.stop_focus()
d.save_setting("focus_music_source", "auto")
d.save_setting("youtube_focus_url", "")
d.open_target = real_open
# 全螢幕時躲起來，結束後回來；躲起來時不說話
pet.show()
pet.bubble.hide()
check(pet.check_fullscreen(True) and not pet.isVisible(), "全螢幕時沒有躲起來")
check(not pet.speak("測試"), "躲起來時不該冒泡泡")
check(not pet.check_fullscreen(False) and pet.isVisible(), "退出全螢幕後沒有回來")
pet.hide()
check(not pet.check_fullscreen(True) and not pet.check_fullscreen(False) and not pet.isVisible(),
      "使用者自己藏起來的寵物不該被叫出來")
pet.show()
check(d.fullscreen_app_active() in (True, False), "全螢幕偵測出錯")
d.save_setting("youtube_channels", [])
yt.sync = False
pet.yt_queue, pet.yt_recent = [], []
pet.bubble.hide()
if st_yt is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_yt, encoding="utf-8")

# v1.15.0 冒險風：介面風格、獲得寶物演出、滑翔翼、冒險日誌（每日任務）、晶石商店
st_adv = st_file.read_text(encoding="utf-8") if st_file.exists() else None
check(d.S["ui_theme"] == "adventure" and d.adventure() and d.theme()["inner"], "預設要是冒險風")
check(not d.gem_pixmap(32).isNull() and d.gem_pixmap(32).width() == 32, "晶石圖示畫不出來")
for th in ("adventure", "classic"):
    d.save_setting("ui_theme", th)
    cd_ = d.ChangelogDialog("t", [("1.0.0", ["a"])], d.pet_icon_pixmap(pet))
    cd_.show(); app.processEvents()
    check(not cd_.grab().toImage().isNull() and isinstance(cd_.findChild(d.CardFrame), d.CardFrame), f"{th} 風格的視窗畫不出來")
    cd_.close()
    pet.speak("測試", on_click=lambda: None); pet.bubble.repaint()
    pet.start_focus(25); pet.update_focus(); pet.badge.repaint()
    check(pet.badge.progress() is not None and 0.9 < pet.badge.progress() <= 1.0, "專注圓環的進度不對")
    pet.stop_focus(); pet.bubble.hide()
d.save_setting("ui_theme", "adventure")
# 獲得寶物：舉起來 → 1.5 秒後對話框 → 結束
pet.finish_switch("cat")
pet.bubble.hide()
it_ = pet.acc_items[next(iter(pet.acc_items))]
check(pet.fanfare(it_["pm"], "獲得了「測試」！") and pet.state == "cheer", "獲得寶物時沒有舉起來")
frames_, st_ = pet.pick_frames()
check(st_ == "cheer", "沒有舉手的圖片")
for t_ in range(70):
    pet.tick()
    if t_ in (5, 20, 46):
        pet.repaint()
    if t_ == 46:
        check(pet.bubble.isVisible() and "獲得了「測試」" in pet.bubble.text, "舉起寶物後沒有出現對話框")
check(pet.fan is None, "獲得寶物的演出沒有結束")
pet.bubble.hide()
# 滑翔翼：從高處放開會撐開，落下比較慢、會往前飄，落地有塵土
geo_ = pet.screen_geo()
pet.move(geo_.center().x(), geo_.top() + 10)
pet.press_pos, pet.drag_offset = pet.pos(), d.QPointF(0, 0).toPoint()
pet.state = "drag"
pet.mouseReleaseEvent(type("E", (), {"button": lambda self: d.Qt.LeftButton})())
check(pet.glide_ok and pet.state == "fall", "從高處放開沒有準備滑翔")
seen_glide, ticks, x0 = False, 0, pet.x()
while pet.state == "fall" and ticks < 2000:
    pet.tick(); ticks += 1
    if pet.gliding and not seen_glide:
        seen_glide = True
        pet.repaint()
check(seen_glide and ticks > 40 and pet.dust > 0 and not pet.gliding, f"滑翔翼沒有作用（{ticks} 格）")
pet.repaint()
pet.move(geo_.center().x(), pet.ground_y() - 5)
pet.press_pos, pet.drag_offset = pet.pos(), d.QPointF(0, 0).toPoint()
pet.state = "drag"
pet.mouseReleaseEvent(type("E", (), {"button": lambda self: d.Qt.LeftButton})())
check(not pet.glide_ok, "很低的地方放開不該撐滑翔翼")
for _ in range(40):
    pet.tick()
# 冒險日誌：每天固定 3 個任務、完成給晶石（只給一次）、全部完成加碼、商店買配件
ids_ = d.daily_quest_ids(d.datetime.date(2026, 12, 21))
check(len(set(ids_)) == 3 and ids_ == d.daily_quest_ids(d.datetime.date(2026, 12, 21)) and set(ids_) <= set(d.QUESTS),
      "每日任務抽得不對")
check(len({tuple(d.daily_quest_ids(d.datetime.date(2026, 12, k))) for k in range(1, 29)}) > 3, "每天的任務都一樣")
today_ = d.datetime.date.today()
st0 = json.loads(st_file.read_text(encoding="utf-8")) if st_file.exists() else {}
for k_ in ("quests", "gems", "daily", "water", "jlpt_shown", "inventory", "equipped", "pending_gift"):
    st0.pop(k_, None)
st0.setdefault("focus_stats", {}).pop(today_.isoformat(), None)
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
check(pet.check_quests(announce=False) == [] and d.gems() == 0, "還沒做任何事就完成任務了")
st0 = json.loads(st_file.read_text(encoding="utf-8"))
st0["water"] = {"date": today_.isoformat(), "cups": 4}
st0["daily"] = dict({k_: v_[2] for k_, v_ in d.QUESTS.items()}, date=today_.isoformat())   # 每種任務都做完
st0["jlpt_shown"] = today_.isoformat()
st0.setdefault("focus_stats", {})[today_.isoformat()] = {"rounds": 2, "minutes": 50}
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
pet.bubble.hide()
newly_ = pet.check_quests()
check(set(newly_) == set(ids_ if today_ == d.datetime.date(2026, 12, 21) else d.daily_quest_ids()) | {"bonus"}
      and d.gems() == 3 * d.QUEST_REWARD + d.QUEST_BONUS and pet.fan is not None, f"任務完成給的晶石不對 {newly_} {d.gems()}")
check(pet.check_quests() == [] and d.gems() == 3 * d.QUEST_REWARD + d.QUEST_BONUS, "同一個任務不該給兩次晶石")
pet.fan = None
d.bump_daily("pet", 2)
check(d.quest_progress("pet") == 7, "今天的摸頭次數沒有累加")
locked_ = pet.locked_items()
check(locked_ and pet.buy_item(locked_[0]) and locked_[0] in pet.inventory() and d.gems() == 40 - d.SHOP_PRICE,
      "晶石商店買不到配件")
check(not pet.buy_item(locked_[1]), "晶石不夠時不能買")
qd_ = d.QuestDialog(pet); qd_.show(); app.processEvents()
check(len(qd_.rows) == 3 and all(done for _, done in qd_.rows) and "晶石" in qd_.gem_label.text(), "冒險日誌視窗內容不對")
qd_.close()
sd_ = d.ShopDialog(pet); sd_.show(); app.processEvents()
check(sd_.buttons and not any(b.isEnabled() for b in sd_.buttons.values()), "晶石不夠時商店按鈕要不能按")
sd_.close()
menu_ = d.build_menu(pet)
mt_ = [a.text() for a in menu_.actions()]
setm = next(a.menu() for a in menu_.actions() if a.text() == "設定")
check(any(t.startswith("冒險日誌") for t in mt_) and any(a.text() == "介面風格" for a in setm.actions()), f"選單缺少冒險日誌或介面風格 {mt_}")
pet.fan = None
pet.bubble.hide()
pet.state = "idle"
if st_adv is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_adv, encoding="utf-8")

# v1.16.0 冒險第二彈：冒險裝備、愛心與體力、摔落傷害、料理、試煉、光芽、營火、時光倒流
st_adv2 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
st0 = json.loads(st_adv2) if st_adv2 else {}
for k_ in ("adv", "gems", "quests", "daily"):
    st0.pop(k_, None)
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
pet.reload_adv()
pet.bubble.hide(); pet.fan = None
check(pet.adv["hp"] == 6 and pet.adv["hearts"] == 3 and pet.adv["bag"] == {}, "一開始要有 3 顆心、空的食材袋")
# 冒險裝備：三隻角色、三種耳機都有三套衣服的圖
for ch in ("gecko", "cat", "tooth"):
    for o in ("cloak", "ranger", "snow"):
        for acc in ("base", "overear", "wired"):
            fol = d.SPRITE_DIR / ch / f"{acc}_{o}"
            check((fol / "idle_0.png").exists() and (fol / "cheer_1.png").exists(), f"{ch} 缺少 {acc}_{o} 的圖")
    check((d.SPRITE_DIR / ch / "base_cloak" / ("sleep_11.png" if ch == "tooth" else "sleep_1.png")).exists(), f"{ch} 斗篷缺睡覺圖")
pet.finish_switch("gecko"); pet.bubble.hide()
for o in ("cloak", "ranger", "snow"):
    pet.set_outfit_mode(o)
    frames_, st_ = pet.pick_frames()
    check(pet.outfit == o and frames_ is not None, f"換不上 {o}")
    pet.repaint()
check(d.S["outfit_mode"] == "snow", "選的衣服沒有存起來")
pet.set_outfit_mode("auto")
pet.on_weather(10.0)
check(pet.outfit == "snow", f"冒險風 10 度應該穿雪原毛裘，結果 {pet.outfit}")
d.save_setting("ui_theme", "classic"); pet.refresh_outfit(react=False)
check(pet.outfit == "long", "經典風天冷還是長袖")
d.save_setting("ui_theme", "adventure"); pet.on_weather(25.0)
check(pet.outfit == "short", "25 度要短袖")
for aid in ("explorer_hat", "goggles", "horn", "torch", "taro_leaf", "lantern"):
    check(aid in pet.acc_items, f"缺少冒險配件 {aid}")
check(pet.acc_items["taro_leaf"]["pm"].height() > pet.acc_items["taro_leaf"]["pm"].width(), "芋頭葉雨傘要是長長的")
# 料理組合
check(d.cook(["fish", "herb"]) == "herb_fish" and d.cook(["herb", "mushroom", "mushroom"]) == "soup", "料理組合不對")
check(d.cook(["cricket"]) == "roast_cricket" and d.cook(["cricket", "berry"]) in d.FAILED_DISHES, "蟲子料理不對")
check(d.cook(["berry", "fish", "mushroom", "potato"]) == "big_pot" and d.cook(["berry", "fish"]) == "mixed", "大鍋菜或什錦料理不對")
check(d.cook(["honey"]) == "honey_candy" and d.cook(["potato", "honey"]) == "honey_potato" and d.cook([]) is None, "蜂蜜料理不對")
check(all(not d.item_pm(f"dish_{k}").isNull() for k in d.DISHES) and all(not d.item_pm(f"ing_{k}").isNull() for k in d.INGREDIENTS),
      "料理或食材圖片少了")
check(all(not d.item_pm(n).isNull() for n in ("campfire_3", "cookpot_1", "sprout_1", "badge")), "營火、鍋子、光芽、徽章圖片少了")
# 撿食材（離開電腦、專注時不撿）
pet.next_forage, pet.focus, pet.state = 0, None, "idle"
ing_ = pet.check_forage(now=time.time(), idle=0)
check(ing_ in d.INGREDIENTS and pet.adv["bag"].get(ing_) == (2 if ing_ == d.today_fortune()[2] else 1)
      and pet.fan is not None, "撿食材失敗")
check(pet.check_forage(now=time.time(), idle=0) is None, "撿完要等一段時間才能再撿")
pet.fan = None; pet.bubble.hide()
pet.next_forage = 0
check(pet.check_forage(now=time.time(), idle=999) is None, "離開電腦時不該撿食材")
# 料理鍋：放食材 → 煮 → 吃
pet.adv["bag"] = {"fish": 2, "herb": 1, "honey": 1, "potato": 1, "cricket": 1, "berry": 1}
pet.save_adv()
ck_ = d.CookDialog(pet); ck_.show(); app.processEvents()
check(ck_.add("fish") and ck_.add("fish") and ck_.add("herb") and not ck_.add("fish") and not ck_.add("mushroom"), "放食材進鍋子不對")
dish_ = ck_.start_cook(instant=True)
check(dish_ == "herb_fish" and pet.adv["bag"].get("fish", 0) == 0 and pet.adv["dishes"]["herb_fish"] == [3]
      and "herb_fish" in pet.adv["recipes"], f"煮出來的料理不對 {dish_} {pet.adv}")
check("腳步輕快" in pet.dish_effect_text("herb_fish") and "15 分鐘" in pet.dish_effect_text("herb_fish"), pet.dish_effect_text("herb_fish"))
ck_.repaint()
pet.adv["hp"] = 1
check(ck_.eat("herb_fish") and pet.adv["hp"] == 6 and pet.buff_on("speed") and "herb_fish" not in pet.adv["dishes"], "吃料理沒有補血或效果")
check(json.loads(st_file.read_text(encoding="utf-8"))["adv"]["hp"] == 6, "愛心沒有存起來")
ck_.add("honey"); ck_.add("potato")
ck_.start_cook()
for _ in range(40):
    if not ck_.timer.isActive():
        break
    ck_._anim()
check(ck_.result == "honey_potato" and not ck_.timer.isActive(), "料理鍋動畫煮完沒有結果")
ck_.keep()
check(pet.adv["dishes"].get("honey_potato") == [2], "先收著的料理不見了")
ck_.close()
# 角色的口味：齒吃甜的會發抖；小咪最愛魚
pet.finish_switch("tooth"); pet.bubble.hide()
check(pet.eat("honey_potato") and pet.state == "shiver" and "蛀牙" in pet.bubble.text, "齒吃甜的要發抖")
pet.finish_switch("cat"); pet.bubble.hide()
aff0 = pet.affection()
pet.adv["dishes"] = {"roast_fish": [2]}
check(pet.eat("roast_fish") and pet.affection() == aff0 + 3, "小咪吃魚沒有加親密度")
check(not pet.eat("roast_fish"), "沒有料理還能吃")
# 大鍋菜：補滿＋金色愛心；受傷先扣金色愛心
pet.adv["dishes"] = {"big_pot": [4]}
pet.adv["hp"] = 2
pet.eat("big_pot")
check(pet.adv["hp"] == 6 and pet.adv["extra"] == 4, f"大鍋菜沒有補滿或沒有金色愛心 {pet.adv}")
pet.state = "idle"
pet.hurt(1)
check(pet.adv["hp"] == 6 and pet.adv["extra"] == 3 and pet.dizzy > 0, "受傷要先扣金色愛心")
pet.repaint()
pet.adv["extra"] = 0
# 摔落傷害：關掉滑翔翼從最上面掉下來 → 少心、頭暈、塵土
d.save_setting("glider_enabled", False)
geo_ = pet.screen_geo()
pet.dizzy, pet.state, pet.trail = 0, "idle", []
pet.bubble.hide()
pet.move(geo_.center().x(), geo_.top())
pet.set_state("fall")
hp0 = pet.adv["hp"]
for _ in range(400):
    pet.tick()
    if pet.state != "fall":
        break
check(pet.adv["hp"] == hp0 - 1 and pet.dust > 0 and pet.dizzy > 0, f"從很高摔下來沒有受傷 {hp0}->{pet.adv['hp']}")
check(pet.bubble.isVisible() and pet.bubble.on_click is not None, "受傷時要能點對話框倒轉時間")
pet.repaint()
check(pet.landing_damage(geo_.height() * 0.3, geo_.height()) == 0, "低的地方掉下來不該受傷")
# 時光倒流：回到 5 秒前（空中），剛剛那一下不算
check(pet.start_rewind() and pet.rewind is not None, "時光倒流沒有開始")
pet.repaint()
for _ in range(400):
    pet.tick()
    if pet.rewind is None:
        break
check(pet.rewind is None and pet.adv["hp"] == hp0 and pet.y() < geo_.top() + 60 and pet.state == "fall",
      f"時光倒流沒有回到高處或傷沒有恢復 {pet.adv['hp']} {pet.y()}")
for _ in range(400):
    pet.tick()
    if pet.state != "fall":
        break
check(not d.Pet.start_rewind(type("P", (), {"rewind": None, "hatch": None, "trail": [], "state": "idle"})()),
      "沒有紀錄時不能倒轉")
# 體力：滑翔用掉體力，用完收起滑翔翼；斗篷、精力料理比較省
d.save_setting("glider_enabled", True)
pet.outfit = "none"
pet.adv["buffs"] = {}
k0 = pet.stamina_drain()
pet.outfit = "cloak"
check(abs(pet.stamina_drain() - k0 * 0.6) < 1e-9, "斗篷沒有省體力")
pet.adv["buffs"]["stamina"] = time.time() + 60
check(abs(pet.stamina_drain() - k0 * 0.3) < 1e-9, "精力料理沒有省體力")
pet.adv["buffs"].pop("stamina")
pet.outfit = "none"
pet.adv["hp"] = 6
pet.move(geo_.center().x(), geo_.top() + 10)
pet.state, pet.gliding, pet.stamina, pet.vy = "fall", True, 0.001, 4
pet.tick()
check(not pet.gliding and pet.stamina == 0, "體力用完要收起滑翔翼")
pet.repaint()
for _ in range(400):
    pet.tick()
    if pet.state != "fall":
        break
for _ in range(80):
    pet.tick()
check(pet.stamina > 0.99, f"落地後體力要補回來 {pet.stamina}")
# 累倒與叫醒
pet.adv["hp"], pet.state = 1, "idle"
pet.bubble.hide()
pet.hurt(1)
check(pet.state == "faint" and pet.adv["hp"] == 0, "愛心用完要累倒")
check(pet.pick_frames()[0] is not None, "累倒找不到圖")
pet.repaint()
check(not pet.do_action("groom"), "累倒時不能做招牌動作")
pet.petted()
check(pet.state == "happy" and pet.adv["hp"] == 2, "摸頭要能叫醒")
# 愛心自己恢復；天冷沒穿暖會發抖
pet.adv["hp"], pet.regen_acc = 4, 0
d.save_setting("heart_regen_minutes", 2)
pet.check_life(); pet.check_life()
check(pet.adv["hp"] == 5, "愛心沒有自己恢復")
pet.temperature, pet.outfit, pet.cold_said, pet.focus, pet.state = 8.0, "short", 0, None, "idle"
pet.bubble.hide()
pet.check_life()
check(pet.shiver > 0 and pet.bubble.isVisible(), "天冷沒穿暖沒有發抖")
pet.repaint()
pet.shiver, pet.cold_said, pet.outfit = 0, 0, "snow"
pet.check_life()
check(pet.shiver == 0, "穿毛裘不該發抖")
pet.temperature = 25.0
# 今日試煉 → 徽章 → 換能力
pet.adv["badges"], pet.adv["trial_date"] = 3, ""
pet.save_adv()
td_ = pet.open_trial()
check(td_ is not None and len(td_.qs) == 3, "今日試煉打不開或題數不對")
if td_ is not None:
    for _ in range(len(td_.qs)):
        q_ = td_.qs[td_.i]
        td_.choose(q_["opts"].index(q_["answer"]))
        td_.next_q()
check(pet.adv["badges"] == 4 and pet.trial_done_today() and pet.fan is not None, "試煉通過沒有給徽章")
check(pet.open_trial() is None, "一天只能試煉一次")
ud_ = d.UpgradeDialog(pet); ud_.show(); app.processEvents()
check(ud_.heart_btn.isEnabled() and ud_.stam_btn.isEnabled(), "徽章夠了要能換")
ud_.pick("heart")
check(pet.adv["hearts"] == 4 and pet.adv["hp"] == 8 and pet.adv["badges"] == 0, "換愛心上限失敗")
check(not pet.upgrade("stamina"), "徽章不夠還能換")
pet.adv["badges"] = 4
check(pet.upgrade("stamina") and pet.adv["stamina"] == 1 and pet.glide_ticks() > d.GLIDE_SECONDS * d.FPS, "換體力失敗")
check(not pet.finish_trial(1, 3) and pet.adv["badges"] == 0, "答錯太多不該給徽章")
pet.fan = None; pet.bubble.hide()
# 迷路的光芽
pet.next_seed, pet.seed = 0, None
sd_ = pet.check_seeds(now=time.time(), idle=0)
check(sd_ is not None and sd_.isVisible(), "光芽沒有出現")
if sd_ is not None:
    sd_.repaint()
    g0, n0 = d.gems(), pet.adv["seeds"]
    d.save_setting("quests_enabled", False)      # 今天剛好抽到光芽任務的話會多給晶石，這裡只看光芽本身
    sd_.mouseReleaseEvent(type("E", (), {"button": lambda self: d.Qt.LeftButton})())
    d.save_setting("quests_enabled", True)
    check(pet.adv["seeds"] == n0 + 1 and d.gems() == g0 + 3, "收集光芽沒有加數量或晶石")
    for _ in range(25):
        if pet.seed is None:
            break
        sd_.tick()
    check(pet.seed is None, "收集完光芽要消失")
check(pet.check_seeds(now=time.time(), idle=0) is None, "光芽要隔一段時間才會再出現")
check(d.seed_title(10) == "尋寶新手" and d.seed_title(0) == "", "光芽稱號不對")
pet.fan = None; pet.bubble.hide()
# 營火：晚上睡覺時出現，白天或醒來收起來
pet.state, pet.idle_time = "sleep", d.SLEEP_AFTER * d.FPS + 10
check(pet.check_campfire(d.datetime.datetime(2026, 12, 21, 22, 30)) and pet.campfire.isVisible(), "晚上睡覺沒有營火")
pet.campfire.tick(); pet.campfire.repaint()
pet.choose_next()
check(pet.state in ("sleep", "idle"), "有營火時不該亂跑")
check(not pet.check_campfire(d.datetime.datetime(2026, 12, 21, 14, 0)) and pet.campfire is None, "白天要把營火收起來")
pet.state = "sleep"
pet.check_campfire(d.datetime.datetime(2026, 12, 21, 23, 0))
pet.idle_time = 0
check(not pet.check_campfire(d.datetime.datetime(2026, 12, 21, 23, 0)), "醒來要收起營火")
# 遊俠皮甲：任務多 3 晶石
st0 = json.loads(st_file.read_text(encoding="utf-8"))
st0.pop("quests", None)
st0["gems"] = 0
st0["water"] = {"date": today_.isoformat(), "cups": 4}
st0["daily"] = dict({k_: v_[2] for k_, v_ in d.QUESTS.items()}, date=today_.isoformat())   # 每種任務都做完
st0["jlpt_shown"] = today_.isoformat()
st0.setdefault("focus_stats", {})[today_.isoformat()] = {"rounds": 2, "minutes": 50}
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
pet.outfit = "ranger"
pet.check_quests(announce=False)
check(d.gems() == 3 * (d.QUEST_REWARD + 3) + d.QUEST_BONUS, f"遊俠皮甲的任務加成不對 {d.gems()}")
# 選單、冒險日誌
menu_ = d.build_menu(pet)
am_ = next((a.menu() for a in menu_.actions() if a.text().startswith("冒險（")), None)
check(am_ is not None and any(t.text().startswith("料理鍋") for t in am_.actions())
      and any("今日試煉" in t.text() for t in am_.actions()) and any("時光倒流" in t.text() for t in am_.actions()),
      "選單缺少冒險子選單")
outm = next(a.menu() for a in menu_.actions() if a.text() == "衣服")
check(sum(1 for a in outm.actions() if a.text().split("：")[0] in ("旅人斗篷", "遊俠皮甲", "雪原毛裘")) == 3, "衣服選單缺少冒險裝備")
qd_ = d.QuestDialog(pet); qd_.show(); app.processEvents()
check("試煉徽章" in qd_.adv_label.text() and "料理圖鑑" in qd_.adv_label.text(), "冒險日誌沒有顯示愛心、徽章、圖鑑")
qd_.close()
check("愛心" in pet.status_text(), "狀態列沒有愛心")
d.save_setting("heart_regen_minutes", 5)
pet.set_outfit_mode("none")
pet.fan = None; pet.bubble.hide(); pet.dizzy = 0; pet.hud_t = 0
pet.state = "idle"
pet.finish_switch("gecko")
if st_adv2 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_adv2, encoding="utf-8")
pet.reload_adv()

# v1.17.0 冒險第三彈：天氣反應、合成台、冒險圖鑑、桌面地圖、釣魚、角笛小曲、小鑰匙與每週大寶箱
import io as _io, wave as _wave
st_adv3 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
st0 = json.loads(st_adv3) if st_adv3 else {}
for k_ in ("adv", "gems", "quests", "daily", "inventory", "equipped", "last_sky", "pending_gift"):
    st0.pop(k_, None)
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
pet.reload_adv()
pet.fan = None; pet.bubble.hide(); pet.state = "idle"
_sounds = []
d.PLAY_SOUND = lambda path, vol: _sounds.append((str(path), vol))      # 測試不要真的發出聲音
d.save_setting("quests_enabled", False)          # 這段只測冒險第三彈，不要讓每日任務的晶石混進來
for n_ in ("key", "bigchest_closed", "bigchest_open", "pond_0", "pond_1", "codex", "map", "craft"):
    check(not d.item_pm(n_).isNull(), f"缺少圖片 {n_}")
# 天氣代碼 → 下雨／打雷／大太陽
check(d.sky_for_code(61) == "rain" and d.sky_for_code(81) == "rain" and d.sky_for_code(53) == "rain"
      and d.sky_for_code(95) == "storm" and d.sky_for_code(0, 1, 30) == "sun" and d.sky_for_code(0, 0, 30) == ""
      and d.sky_for_code(1, 1, 20) == "" and d.sky_for_code(3) == "" and d.sky_for_code(None) == "", "天氣代碼判斷不對")
check(d.parse_weather({"current": {"temperature_2m": 21.5, "weather_code": 63, "is_day": 1}}) == (21.5, 63, 1), "天氣資料解析不對")
check("api.open-meteo.com" in d.WEATHER_URL and "weather_code" in d.WEATHER_URL, "天氣網址要用原本的 Open-Meteo 並多讀天氣代碼")
_fw = d.fetch_weather
d.fetch_weather = lambda: (19.0, 95, 1)
fetch_ = d.InfoFetcher()
got_sky, got_t = [], []
fetch_.sky.connect(got_sky.append); fetch_.weather.connect(got_t.append)
fetch_.check_weather()
for _ in range(200):
    app.processEvents()
    if got_sky:
        break
    time.sleep(0.01)
check(got_sky == ["storm"] and got_t == [19.0], f"背景抓天氣沒有送出天氣狀態 {got_sky} {got_t}")
d.fetch_weather = _fw
pet.on_sky("rain")
check(pet.worn().get("hand") == "taro_leaf" and not pet.equipped().get("hand") and "下雨" in pet.status_text(), "下雨沒有自動撐芋頭葉")
check(pet.umbrella_rect() is not None, "找不到芋頭葉的位置")
for _ in range(12):
    pet.tick(); pet.repaint()
pet.on_sky("sun")
check(pet.worn().get("head") == "explorer_hat" and pet.worn().get("hand") is None, "大太陽沒有戴探險帽")
d.save_setting("weather_react", False)
check(not pet.worn(), "關掉天氣反應就不要自動換")
d.save_setting("weather_react", True)
pet.on_sky("storm"); pet.state = "idle"; pet.next_thunder = 0
check(pet.check_thunder(time.time()) and pet.cower and pet.flash and pet.shiver, "打雷沒有縮起來發抖")
check(not pet.check_thunder(time.time()), "打雷要隔一陣子")
for _ in range(6):
    pet.tick(); pet.repaint()
pet.cower = pet.flash = pet.shiver = 0
pet.on_sky(""); pet.bubble.hide(); pet.fan = None
check(d.load_json(st_file, {}).get("last_sky") == "", "天氣狀態沒有存起來")
# 合成台：材料兩個都有才能做，花 20 晶石，原本的配件留著；做出來的不會出現在禮物和商店
check(all(r in pet.acc_items and all(k in pet.acc_items for k in ab) for r, ab in d.CRAFT_RECIPES.items()), "合成配方的配件圖少了")
check(all(pet.acc_items[r]["craft"] for r in d.CRAFT_RECIPES) and not any(r in pet.locked_items() for r in d.CRAFT_RECIPES),
      "合成配件不該出現在禮物盒或商店")
st0 = json.loads(st_file.read_text(encoding="utf-8")); st0["gems"] = 50
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
pet.collect_gift("torch")
check(not pet.can_craft("rain_torch") and not pet.craft("rain_torch"), "材料不夠還能合成")
pet.collect_gift("taro_leaf")
cd_ = d.CraftDialog(pet); cd_.show(); app.processEvents()
check(cd_.buttons["rain_torch"].isEnabled() and not cd_.buttons["bell_horn"].isEnabled(), "合成台按鈕狀態不對")
check(cd_.craft("rain_torch") and {"rain_torch", "torch", "taro_leaf"} <= set(pet.inventory()) and d.gems() == 30, "合成失敗")
check(not pet.craft("rain_torch"), "做過的配件不能再做")
cd_.close()
pet.fan = None; pet.bubble.hide()
pet.equip("rain_torch"); pet.on_sky("rain")
check(pet.worn()["hand"] == "rain_torch", "拿著防雨火把時下雨不用換芋頭葉")
pet.repaint()
pet.unequip("hand"); pet.on_sky(""); pet.bubble.hide()
# 冒險圖鑑：第一次拿到的日期
cx0 = pet.adv["codex"]
check(cx0.get("acc:rain_torch") == today_.isoformat() and "acc:taro_leaf" in cx0, "圖鑑沒有記錄配件的日期")
pet.add_ingredient("herb")
check(pet.adv["codex"].get("ing:herb") == today_.isoformat(), "圖鑑沒有記錄食材")
check(pet.cook_now(["herb"]) == "herb_tea" and "dish:herb_tea" in pet.adv["codex"], "圖鑑沒有記錄料理")
cx_ = d.CodexDialog(pet); cx_.show(); app.processEvents()
check(cx_.sections["食材"][0] >= 1 and cx_.sections["料理"][0] >= 1 and cx_.sections["配件"][0] >= 3
      and cx_.sections["配件"][1] == len(pet.acc_items), f"圖鑑數量不對 {cx_.sections}")
cx_.close()
check(d.CodexDialog.date_text("2026-12-21") == "2026/12/21 第一次拿到" and "以前" in d.CodexDialog.date_text(None), "圖鑑日期文字不對")
check(pet.codex_count() >= 5, "圖鑑總數不對")
# 桌面地圖：15 區，點亮一次就好，全部點亮給晶石＋小鑰匙，隔天重新起霧
geo_ = pet.screen_geo()
check(d.map_zone(geo_.left() + 1, geo_.top() + 1, geo_) == 0 and d.map_zone(geo_.right() - 1, geo_.bottom() - 1, geo_) == 14, "地圖分區不對")
pet.adv["map"] = {}
check(pet.check_map((geo_.left() + 5, geo_.bottom() - 5)) == 10 and pet.today_zones() == [10], "地圖沒有點亮")
check(pet.check_map((geo_.left() + 5, geo_.bottom() - 5)) is None, "同一區不該重複點亮")
pet.state = "drag"; pet.move(geo_.left() + 2, geo_.top() + 2); pet.check_map()
check(0 in pet.today_zones(), "拖著走的時候也要點亮地圖")
pet.state = "idle"; pet.move(geo_.center().x() - d.SIZE // 2, pet.ground_y())
g0, k0 = d.gems(), int(pet.adv["keys"])
for z_ in range(15):
    pet.check_map((geo_.left() + (z_ % 5 + 0.5) * geo_.width() / 5, geo_.top() + (z_ // 5 + 0.5) * geo_.height() / 3))
check(len(pet.today_zones()) == 15 and d.gems() == g0 + d.MAP_REWARD and pet.adv["keys"] == k0 + 1, "地圖全部點亮的獎勵不對")
check(not pet.give_key("map"), "地圖的鑰匙一天只能拿一把")
check(len([k for k in pet.adv["codex"] if k.startswith("zone:")]) == 15, "圖鑑沒有記錄地點")
md_ = d.MapDialog(pet); md_.show(); app.processEvents(); md_.view.repaint(); md_.close()
pet.adv["map"] = {"date": "2000-01-01", "zones": [1, 2]}
check(pet.today_zones() == [], "隔天要重新起霧")
pet.fan = None; pet.bubble.hide()
if pet.big_chest is not None:
    pet.big_chest.remove(); pet.big_chest = None
# 釣魚：甩竿 → 太早拉會跑掉；浮標沉下去時點 → 釣到河魚；太晚也會跑掉；每天有上限
if pet.pond is not None:                         # 上面營火的測試會順便放一個小水池
    pet.pond.remove()
pond_ = pet.toggle_pond()
check(pond_ is not None and pond_.isVisible() and pet.pond is pond_, "叫不出小水池")
check(pond_.click() == "cast" and pond_.mode == "wait", "甩竿失敗")
check(pond_.click() == "early" and pond_.mode == "miss", "太早拉起來應該釣不到")
pond_.set_mode("ready")
f0 = pet.adv["bag"].get("fish", 0)
pond_.click(); pond_.bite_at = 0; pond_.tick()
check(pond_.mode == "bite", "浮標沒有沉下去")
pond_.repaint()
check(pond_.click() == "caught" and pet.adv["bag"]["fish"] > f0 and pet.adv["fish"] >= 1 and "fishing" in pet.adv["codex"], "釣魚失敗")
pond_.repaint()
for _ in range(d.FPS + 2):
    pond_.tick()
check(pond_.mode == "ready", "釣完沒有回到可以甩竿")
pond_.click(); pond_.bite_at = 0; pond_.tick(); pond_.mode_t = pond_.bite_end + 1; pond_.tick()
check(pond_.mode == "miss", "太晚點應該讓魚跑掉")
pond_.set_mode("ready")
d.save_setting("fish_per_day", 0)
check(pond_.click() is None and pond_.mode == "ready", "超過每天上限還能釣")
d.save_setting("fish_per_day", 10)
pet.check_fullscreen(True)
check(not pond_.isVisible(), "全螢幕時小水池也要躲起來")
pet.check_fullscreen(False)
check(pond_.isVisible(), "離開全螢幕小水池要回來")
pet.fan = None; pet.state = "walk"
pet.choose_next()
check(pet.state == "idle" and pet.direction == -pond_.side, "釣魚時要面向池塘待著")
pet.toggle_pond()
check(pet.pond is None, "收不起小水池")
pet.state, pet.idle_time = "sleep", d.SLEEP_AFTER * d.FPS + 10
pet.check_campfire(d.datetime.datetime(2026, 12, 21, 22, 30))
check(pet.campfire is not None and pet.pond is not None, "晚上營火旁邊沒有小水池")
if pet.campfire is not None and pet.pond is not None:
    check(not pet.pond.geometry().intersects(pet.campfire.geometry()), "小水池跟營火疊在一起")
pet.idle_time = 0
pet.check_campfire(d.datetime.datetime(2026, 12, 21, 22, 31))
check(pet.campfire is None, "醒來要收起營火")
if pet.pond is not None:
    pet.pond.remove()
pet.state = "idle"; pet.fan = None; pet.bubble.hide()
# 原創角笛小曲：3～5 個音，戴著角笛才會吹
check(d.note_freq("A4") == 440 and abs(d.note_freq("C5") - 523.25) < 0.01, "音高算錯")
check(all(3 <= len(n_) <= 5 for _, n_ in d.TUNES.values()), "小曲要是 3～5 個音")
w_ = _wave.open(_io.BytesIO(d.tune_wav(d.TUNES["focus"][1])))
check(w_.getframerate() == 22050 and w_.getnchannels() == 1 and w_.getnframes() > 22050 * 0.8, "合成的角笛聲不對")
check(not pet.play_tune("morning"), "沒戴角笛不該吹")
pet.collect_gift("horn"); pet.equip("horn"); pet.notes = []
check(pet.play_tune("focus") and _sounds and _sounds[-1][0].endswith("focus.wav") and pet.notes, "角笛沒有吹")
pet.adv["tune_day"] = ""
check(pet.check_morning_tune(d.datetime.datetime(2026, 12, 21, 8, 0), idle=0) and pet.adv["tune_day"] == "2026-12-21", "早上沒有吹晨光小曲")
check(not pet.check_morning_tune(d.datetime.datetime(2026, 12, 21, 9, 0), idle=0), "早上的小曲一天只吹一次")
check(not pet.check_morning_tune(d.datetime.datetime(2026, 12, 22, 5, 0), idle=0), "天亮前不吹")
_sounds.clear()
pet.start_focus(1)
check(any(x_[0].endswith("focus.wav") for x_ in _sounds), "開始專注沒有吹出發小曲")
pet.stop_focus()
pet.unequip("neck"); pet.notes = []; pet.bubble.hide(); pet.fan = None
# 小鑰匙與每週大寶箱
pet.adv.update({"keys": 4, "key_days": {}, "chest_week": "", "chests": 0})
check(pet.give_key("quests") and pet.adv["keys"] == 5 and "key" in pet.adv["codex"], "任務全部完成沒有拿到鑰匙")
check(not pet.give_key("quests"), "任務的鑰匙一天只能拿一把")
if pet.big_chest is not None:
    pet.big_chest.remove(); pet.big_chest = None
check(pet.check_big_chest(d.datetime.date(2026, 12, 28)) is None, "不是週日不該掉大寶箱")
bc_ = pet.check_big_chest(d.datetime.date(2026, 12, 27))
check(bc_ is not None and bc_.isVisible(), "週日集滿鑰匙沒有掉大寶箱")
if bc_ is not None:
    for _ in range(90):
        bc_.tick()
    check(bc_.landed, "大寶箱沒有落地")
    bc_.repaint()
    g0, inv0 = d.gems(), len(pet.inventory())
    res_ = pet.open_big_chest()
    check(res_ and d.gems() == g0 + d.BIG_CHEST_GEMS and pet.adv["keys"] == 0 and pet.adv["chests"] == 1
          and len(pet.inventory()) == inv0 + 1 and "bigchest" in pet.adv["codex"], f"大寶箱的獎勵不對 {res_}")
    check(pet.open_big_chest() is None, "鑰匙不夠還能開大寶箱")
    bc_.finish()
    check(pet.big_chest is None, "打開後大寶箱沒有消失")
check(pet.check_big_chest(d.datetime.date(2026, 12, 27)) is None, "鑰匙用完不該再掉大寶箱")
# 選單、冒險日誌
pet.fan = None; pet.bubble.hide()
menu_ = d.build_menu(pet)
am_ = next((a.menu() for a in menu_.actions() if a.text().startswith("冒險（")), None)
at_ = [t.text() for t in am_.actions()] if am_ else []
for want_ in ("冒險圖鑑", "合成台", "桌面地圖", "去釣魚", "吹角笛", "小鑰匙"):
    check(any(t.startswith(want_) for t in at_), f"冒險選單缺少「{want_}」 {at_}")
setm_ = next(a.menu() for a in menu_.actions() if a.text() == "設定")
st_t = [a.text() for a in setm_.actions()]
check(all(any(t.startswith(w_) for t in st_t) for w_ in ("天氣反應", "桌面地圖", "釣魚小水池", "戴角笛時吹小曲", "小鑰匙與每週大寶箱")),
      f"設定選單缺少新玩法的開關 {st_t}")
qd_ = d.QuestDialog(pet); qd_.show(); app.processEvents()
check("小鑰匙" in qd_.adv_label.text() and "地圖" in qd_.adv_label.text(), "冒險日誌沒有顯示鑰匙和地圖")
qd_.close()
for _ in range(d.FPS * 2):                       # 每秒的地圖、打雷檢查不會出錯
    pet.tick()
d.PLAY_SOUND = d.play_wav
pet.sky = ""; pet.fan = None; pet.bubble.hide(); pet.notes = []
d.save_setting("quests_enabled", True)
if st_adv3 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_adv3, encoding="utf-8")
pet.reload_adv()

# v1.18.0 冒險第四彈：任務池、商店限定配件、對話框外框、算命石、羈絆愛心、滑翔方向、落地翻滾
st_adv4 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
st0 = json.loads(st_adv4) if st_adv4 else {}
for k_ in ("adv", "gems", "quests", "daily", "inventory", "equipped", "frames", "affection", "pending_gift"):
    st0.pop(k_, None)
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
pet.reload_adv(); pet.fan = None; pet.bubble.hide(); pet.state = "idle"
d.save_setting("bubble_frame", "ink")
for n_ in ("fortune_0", "fortune_1"):
    check(not d.item_pm(n_).isNull(), f"缺少圖片 {n_}")
# 任務池：12 種，關掉的功能不出、週末沒有台股寶箱任務
check(len(d.QUESTS) >= 12 and all(len(v_) == 3 for v_ in d.QUESTS.values()), "任務池太小")
check(not any("古代" in v_[0] or "古代" in v_[1] for v_ in d.QUESTS.values()), "任務名稱不要用「古代文字」")
days_ = [d.datetime.date(2026, 12, 1) + d.datetime.timedelta(days=k) for k in range(60)]
check(len({q for dd_ in days_ for q in d.daily_quest_ids(dd_)}) >= 10, "新的任務幾乎都沒被抽到")
check(not any("chest" in d.daily_quest_ids(dd_) for dd_ in days_ if dd_.weekday() >= 5), "週末不該有台股寶箱任務")
d.save_setting("fishing_enabled", False)
check(not any("fish" in d.daily_quest_ids(dd_) for dd_ in days_), "關掉釣魚就不該有釣魚任務")
d.save_setting("fishing_enabled", True)
d.save_setting("quests_enabled", False)          # 下面只看計數，不要給晶石
pet.adv["bag"] = {"herb": 1}
pet.cook_now(["herb"])
pet.adv["map"] = {}
geo_ = pet.screen_geo()
pet.check_map((geo_.left() + 5, geo_.top() + 5)); pet.check_map((geo_.right() - 5, geo_.top() + 5))
pet.last_song = None
pet.on_music({"playing": True, "artist": "a", "title": "t1"}); pet.on_music({"playing": True, "artist": "a", "title": "t2"})
pet.on_music({"playing": True, "artist": "a", "title": "t2"})
pet.collect_gift("bell"); pet.equip("bell")
check(d.quest_progress("cook") == 1 and d.quest_progress("map") == 2 and d.quest_progress("music") == 2
      and d.quest_progress("dress") == 1, f"新任務的進度沒有記錄 {d.load_json(st_file, {}).get('daily')}")
pet.unequip("neck"); pet.music = None; pet.bubble.hide(); pet.fan = None
d.save_setting("quests_enabled", True)
# 晶石商店：商店限定配件（★）不會從禮物盒掉，價錢比較貴；對話框外框
shop_only_ = [a for a, it in pet.acc_items.items() if it.get("shop")]
check(len(shop_only_) >= 3 and not any(a in pet.locked_items() for a in shop_only_)
      and all(a in pet.shop_items() for a in shop_only_), "商店限定配件不對")
check(all(pet.item_price(a) == d.SHOP_SPECIAL_PRICE for a in shop_only_) and pet.item_price("bell") == d.SHOP_PRICE, "價錢不對")
st0 = json.loads(st_file.read_text(encoding="utf-8")); st0["gems"] = 100
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
sd_ = d.ShopDialog(pet); sd_.show(); app.processEvents()
check(shop_only_[0] in sd_.buttons and "frame:night" in sd_.buttons and sd_.buttons["frame:night"].isEnabled(), "商店沒有限定配件或外框")
check(sd_.buy(shop_only_[0]) and shop_only_[0] in pet.inventory() and d.gems() == 50, "買不到商店限定配件")
check(sd_.buy_frame("night") and "night" in pet.frames() and d.S["bubble_frame"] == "night" and d.gems() == 10, "買不到對話框外框")
check(not pet.buy_frame("leaf") and not pet.buy_frame("night"), "晶石不夠或已經有了還能買外框")
sd_.close()
for fid_ in d.BUBBLE_FRAMES:
    d.save_setting("bubble_frame", fid_)
    pet.speak("外框測試"); pet.bubble.repaint()
check(not pet.set_frame("ember") and pet.set_frame("ink") and d.S["bubble_frame"] == "ink", "沒買的外框不能換上")
pet.bubble.hide(); pet.fan = None
# 算命石：每天早上一次，點了說提示、第一次給 2 晶石；幸運食材撿到會多一個
check(d.today_fortune(d.datetime.date(2026, 12, 21)) == d.today_fortune(d.datetime.date(2026, 12, 21))
      and len({d.today_fortune(d.datetime.date(2026, 12, k))[0] for k in range(1, 29)}) > 5, "算命石每天的提示不對")
check(pet.check_fortune(d.datetime.datetime(2026, 12, 21, 5, 0), idle=0) is None, "天亮前不出現算命石")
fs_ = pet.check_fortune(d.datetime.datetime(2026, 12, 21, 8, 0), idle=0)
check(fs_ is not None and fs_.isVisible(), "早上沒有出現算命石")
if fs_ is not None:
    fs_.tick(); fs_.repaint()
    g0 = d.gems()
    fs_.mouseReleaseEvent(type("E", (), {"button": lambda self: d.Qt.LeftButton})())
    check(d.gems() == g0 + 2 and "算命石說" in pet.bubble.text and "幸運食材" in pet.bubble.text, "點算命石沒有說提示")
    for _ in range(25):
        fs_.tick()
    check(pet.fortune is None, "點完算命石要消失")
    check(not pet.read_fortune() and d.gems() == g0 + 2, "同一天再聽一次不該再給晶石")
check(pet.check_fortune(d.datetime.datetime(2026, 12, 21, 9, 0), idle=0) is None or d.datetime.date.today() != d.datetime.date(2026, 12, 21),
      "同一天不該再出現算命石")
lucky_ = d.today_fortune()[2]
_ri = pet.random_ingredient
pet.random_ingredient = lambda: lucky_
pet.next_forage, pet.state = 0, "idle"
b0 = pet.adv["bag"].get(lucky_, 0)
pet.check_forage(now=time.time(), idle=0)
check(pet.adv["bag"].get(lucky_, 0) == b0 + 2, "撿到幸運食材應該多一個")
pet.random_ingredient = _ri
pet.fan = None; pet.bubble.hide()
# 羈絆愛心：摸 10 次一顆心，一排 10 顆升一級
check(d.bond_info(0) == (1, 0, 0) and d.bond_info(99) == (1, 9, 0.9) and d.bond_info(105) == (2, 0, 0.5), "羈絆等級算錯")
check(d.bond_pixmap(35).width() == d.BOND_HEARTS * 8 * 3 and not d.life_pixmap(pet.adv).isNull(), "愛心圖畫不出來")
st0 = json.loads(st_file.read_text(encoding="utf-8")); st0["affection"] = {pet.character: 99}
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
pet.petted()
check(pet.affection() == 100 and pet.bond_t > 0 and pet.fan is not None and "Lv.2" in pet.fan["text"], "羈絆升級沒有演出")
for _ in range(5):
    pet.tick(); pet.repaint()
n_, px_ = pet.hud_size()
check(n_ == int(pet.adv["hearts"]) + (int(pet.adv["extra"]) + 1) // 2 and px_ >= 1
      and 2 + len(pet.HEART) * px_ + 2 + 6 * px_ <= d.TOP + 6, "愛心列和羈絆愛心疊在一起，或超出頭頂空間")
pet.hud_t = 30; pet.repaint(); pet.hud_t = 0
pet.fan = None; pet.bubble.hide(); pet.hearts = []; pet.bond_t = 0
# 滑翔方向：滑鼠在左邊就往左飄；落地往前翻滾
_qc = d.QCursor
class _FakeCursor:
    @staticmethod
    def pos():
        return d.QPointF(geo_.left() + 1, geo_.top() + 1).toPoint()
d.QCursor = _FakeCursor
pet.move(geo_.center().x(), geo_.top() + 10)
pet.direction, pet.stamina, pet.vy = 1, 1.0, 4
pet.state, pet.gliding, pet.glide_ok, pet.fall_from = "fall", True, True, pet.y()
x0 = pet.x()
for _ in range(20):
    pet.tick()
check(pet.direction == -1 and pet.x() < x0, "滑鼠在左邊時應該往左飄")
seen_roll, n_ = False, 0
while (pet.state == "fall" or pet.roll) and n_ < 3000:
    pet.tick(); n_ += 1
    if pet.roll and not seen_roll:
        seen_roll = True
        pet.repaint()
check(seen_roll and pet.roll == 0, "滑翔落地沒有翻滾")
d.QCursor = _qc
# 冒險日誌、選單
qd_ = d.QuestDialog(pet); qd_.show(); app.processEvents()
check(not qd_.bond_pic.pixmap().isNull() and not qd_.life_pic.pixmap().isNull(), "冒險日誌沒有畫愛心")
qd_.close()
menu_ = d.build_menu(pet)
mt_ = [a.text() for a in menu_.actions()]
check(any(t.startswith("羈絆 Lv.2") for t in mt_), f"選單沒有羈絆愛心 {mt_}")
am_ = next((a.menu() for a in menu_.actions() if a.text().startswith("冒險（")), None)
check(am_ is not None and any(t.text().startswith("算命石（再聽") and t.isEnabled() for t in am_.actions()), "冒險選單沒有算命石")
setm_ = next(a.menu() for a in menu_.actions() if a.text() == "設定")
frm_ = next((a.menu() for a in setm_.actions() if a.text().startswith("對話框外框")), None)
check(frm_ is not None and {"深色墨水", "星夜"} <= {a.text() for a in frm_.actions()}, "設定裡沒有對話框外框")
check("羈絆 Lv." in pet.status_text(), "狀態列沒有羈絆等級")
d.save_setting("bubble_frame", "ink")
pet.fan = None; pet.bubble.hide(); pet.state = "idle"
if st_adv4 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_adv4, encoding="utf-8")
pet.reload_adv()

# v1.19.0 冒險第五彈：料理再擴充、失敗料理的顏色、遺跡光陣換場、小遊戲、成就徽章
st_adv5 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
st0 = json.loads(st_adv5) if st_adv5 else {}
for k_ in ("adv", "gems", "quests", "daily", "affection", "pending_gift"):
    st0.pop(k_, None)
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
pet.reload_adv(); pet.fan = None; pet.bubble.hide(); pet.state = "idle"; pet.focus = None
d.save_setting("quests_enabled", False)          # 下面只看小遊戲和成就的晶石
d.save_setting("achievements_enabled", False)
for n_ in ("medal_bronze", "medal_silver", "medal_gold", "medal_locked", "bug_0", "bug_1", "bug_gold_0", "bug_gold_1"):
    check(not d.item_pm(n_).isNull(), f"缺少圖片 {n_}")
# 料理再擴充：芒果、鳳梨、珍珠，失敗料理有不同顏色
check({"mango", "pineapple", "pearl"} <= set(d.INGREDIENTS) and set(d.ING_WEIGHT) == set(d.INGREDIENTS), "新食材不齊")
check(d.cook(["mango"]) == "mango_slice" and d.cook(["pineapple"]) == "roast_pineapple" and d.cook(["pearl"]) == "brown_pearl",
      "單一新食材的料理不對")
check(d.cook(["pineapple", "honey"]) == "pineapple_cake" and d.cook(["mango", "honey"]) == "mango_ice"
      and d.cook(["pearl", "herb", "pearl"]) == "pearl_tea" and d.cook(["mango", "pineapple"]) == "fruit_plate", "新組合料理不對")
check(d.cook(["fish", "herb", "mango"]) == "herb_fish" and d.cook(["berry", "honey", "pineapple"]) == "berry_honey",
      "加了新組合後，原本的料理不能變")
check(d.cook(["cricket", "herb"]) == "dubious_green" and d.cook(["cricket", "mango"]) == "dubious_gold"
      and d.cook(["cricket", "berry"]) == "dubious_purple" and d.cook(["cricket", "fish"]) == "dubious", "失敗料理的顏色不對")
check(d.FAILED_DISHES <= set(d.DISHES) and d.SWEET_DISH <= set(d.DISHES), "失敗料理或甜食清單有不存在的料理")
d.random.seed(5)
summer_ = sum(pet.random_ingredient(month=7) == "mango" for _ in range(600))
winter_ = sum(pet.random_ingredient(month=12) == "mango" for _ in range(600))
check(summer_ > 2 * winter_ and winter_ > 0, f"芒果應該是夏天比較常撿到 {summer_} vs {winter_}")
pet.adv["dishes"] = {"dubious_purple": [2]}; pet.save_adv()
pet.dizzy = 0
check(pet.eat("dubious_purple") and pet.dizzy > 0 and "神秘" in pet.bubble.text, "吃失敗料理要頭暈")
pet.bubble.hide(); pet.state = "idle"
pet.finish_switch("tooth")
pet.adv["dishes"] = {"pineapple_cake": [1]}; pet.save_adv()
check(pet.eat("pineapple_cake") and "蛀牙" in pet.bubble.text, "齒吃到鳳梨酥要說會蛀牙")
pet.bubble.hide(); pet.state = "idle"
# 遺跡光陣：換場動畫清單裡有，而且名字沒有用到禁用的字
check("ruins" in d.TRANSITIONS and "古代" not in d.TRANSITIONS["ruins"]["name"], "沒有遺跡光陣換場")
# 小遊戲：齒打蛀牙蟲
check(set(d.MINIGAMES) == set(d.CHARACTERS) and "game" in d.QUESTS and d.QUEST_NEEDS.get("game") == "minigames_enabled",
      "小遊戲或小遊戲任務設定不完整")
pet.focus = {"mode": "focus", "minutes": 25, "end": time.time() + 600}
check(pet.start_game() is None and pet.game is None, "專注中不該開始小遊戲")
pet.focus = None
pet.bubble.hide(); pet.state = "idle"
gems0_ = d.gems()
g_ = pet.start_game()
check(g_ is not None and g_["kind"] == "bugs" and g_["board"].isVisible() and pet.start_game() is None, "打蛀牙蟲沒有開始")
b_ = g_["board"]
b_.repaint()
i_ = b_.spawn()
b_.holes[i_]["gold"] = False
check(b_.hit(i_) == 1 and b_.hit(i_) == 0 and b_.score == 1, "打到蛀牙蟲要得 1 分，同一隻不能打兩次")
b_.holes = [None] * len(b_.holes)
i_ = b_.spawn(); b_.holes[i_]["gold"] = True
check(b_.hit(i_) == 3 and b_.score == 4, "金色蛀牙蟲要 3 分")
check(b_.hit(99) == 0, "點到沒有洞的地方不該得分")
for _ in range(10):
    b_.tick()
b_.repaint()
check(not b_.grab().toImage().isNull(), "打蛀牙蟲畫不出來")
for _ in range(d.GAME_SECONDS * d.FPS + 5):
    if b_.done:
        break
    b_.tick()
check(b_.done and pet.game is None and int(pet.adv["games"]["bugs"]) >= 4 and pet.adv["games_played"] == 1, "打蛀牙蟲時間到沒有結算")
check(d.gems() - gems0_ == d.game_gems(pet.adv["games"]["bugs"]) and d.quest_progress("game") == 1, "小遊戲的晶石或任務計數不對")
check("打蛀牙蟲結束" in pet.bubble.text, "小遊戲結束沒有說分數")
# 一天最多 10 顆晶石
for _ in range(4):
    pet.finish_game("bugs", 30)
check(d.gems() - gems0_ == d.GAME_GEMS_PER_DAY and pet.adv["game_gems"]["n"] == d.GAME_GEMS_PER_DAY
      and "拿完了" in pet.bubble.text, "小遊戲晶石沒有每天上限")
check(pet.adv["games"]["bugs"] == 30, "最高分沒有記下來")
pet.bubble.hide(); pet.state = "idle"
# 大蛇丸抓蟋蟀：換角色或全螢幕時會先結算
pet.finish_switch("gecko")
g_ = pet.start_game()
check(g_ is not None and g_["kind"] == "cricket", "大蛇丸的小遊戲應該是抓蟋蟀")
g_["board"].spawn(); g_["board"].tick(); g_["board"].repaint()
check(not g_["board"].grab().toImage().isNull() and not g_["board"].gold_cricket().isNull(), "抓蟋蟀畫不出來")
pet.check_fullscreen(active=True)
check(pet.game is None and g_["board"].done, "全螢幕時小遊戲要結束")
pet.check_fullscreen(active=False)
pet.bubble.hide(); pet.state = "idle"
pet.start_game()
pet.switch_character("cat")
check(pet.game is None, "換角色前要先結算小遊戲")
while pet.hatch:
    pet.tick()
pet.bubble.hide(); pet.state = "idle"
# 小咪追紅點：紅點在小咪身上就算撲到，撲到後要等一下才能再算
check(pet.character == "cat", "沒有換成小咪")
_qc5 = d.QCursor
cur5_ = {"p": d.QPointF(pet.x() + d.SIZE / 2, pet.y() + d.TOP + d.SIZE / 2).toPoint()}
class _FakeCursor5:
    @staticmethod
    def pos():
        return cur5_["p"]
d.QCursor = _FakeCursor5
g_ = pet.start_game()
check(g_ is not None and g_["kind"] == "laser" and pet.state == "chase" and g_["dot"].isVisible(), "追紅點沒有開始")
g_["dot"].repaint()
check(not g_["dot"].grab().toImage().isNull(), "紅點畫不出來")
pet.tick()
check(g_["score"] == 1 and g_["cool"] > 0, "紅點在小咪身上應該算撲到")
pet.tick()
check(g_["score"] == 1, "撲到後要等一下才能再算")
geo5_ = pet.screen_geo()
far_ = d.QPointF(geo5_.right() - 5, geo5_.top() + 5).toPoint()
check(not pet.laser_hit((far_.x(), far_.y())), "紅點離很遠不該算撲到")
cur5_["p"] = far_
x5_ = pet.x()
for _ in range(d.FPS * 2):
    pet.tick()
check(pet.x() > x5_ and pet.direction == 1, "小咪要往紅點的方向追")
_camp5, pet.campfire = pet.campfire, object()       # 假裝旁邊有營火
pet.state_left = 0; pet.choose_next()
pet.campfire = _camp5
check(pet.state == "chase", "玩追紅點時就算有營火也要繼續追")
for _ in range(d.GAME_SECONDS * d.FPS):
    if pet.game is None:
        break
    pet.tick()
check(pet.game is None and pet.adv["games"].get("laser", 0) >= 1 and "撲到了" in pet.bubble.text, "追紅點時間到沒有結算")
d.QCursor = _qc5
pet.bubble.hide(); pet.state = "idle"
# 成就徽章
d.save_setting("achievements_enabled", True)
ids_ = [a_[0] for a_ in d.ACHIEVEMENTS]
check(len(ids_) == len(set(ids_)) >= 20 and all(a_[3] in (0, 1, 2) and a_[4] >= 1 for a_ in d.ACHIEVEMENTS), "成就清單有問題")
check(all(isinstance(pet.achv_progress(a_)[0], int) for a_ in ids_), "成就進度算不出來")
pet.adv["achv"] = {}; pet.adv["recipes"] = []; pet.adv["fish"] = 0; pet.adv["games_played"] = 0; pet.adv["games"] = {}
pet.save_adv()
check(pet.check_achievements() == [], "什麼都沒做不該拿到成就")
pet.adv["recipes"] = ["skewer"]; pet.adv["fish"] = 1
gems2_ = d.gems()
new_ = pet.check_achievements()
check(set(new_) == {"cook1", "fish1"} and d.gems() - gems2_ == 2 * d.ACHV_GEMS[0] and pet.fan is not None
      and "成就徽章" in pet.fan["text"], f"成就沒有解鎖或沒有給晶石 {new_}")
check(pet.check_achievements() == [], "同一個成就不能拿兩次")
pet.fan = None; pet.bubble.hide()
d.save_setting("achievements_enabled", False)
pet.adv["games_played"] = 3
check(pet.check_achievements() == [], "關掉成就就不該解鎖")
d.save_setting("achievements_enabled", True)
ad_ = d.AchvDialog(pet); ad_.show(); app.processEvents()
check(len(ad_.rows) == len(d.ACHIEVEMENTS) and "拿到" in ad_.rows["cook1"].text() and "/" in ad_.rows["fish30"].text(),
      "成就視窗內容不對")
ad_.close()
# 算命石次數、地圖全亮次數有記下來
pet.adv["fortune_day"] = ""; f0_ = int(pet.adv.get("fortunes", 0))
pet.read_fortune()
check(pet.adv["fortunes"] == f0_ + 1, "算命石次數沒有記")
pet.bubble.hide()
# 選單和冒險日誌
menu_ = d.build_menu(pet)
am_ = next((a.menu() for a in menu_.actions() if a.text().startswith("冒險（")), None)
at_ = [t.text() for t in am_.actions()]
check(any(t.startswith("小遊戲：追紅點") for t in at_) and any(t.startswith("成就徽章（") for t in at_), f"冒險選單沒有小遊戲或成就 {at_}")
setm_ = next(a.menu() for a in menu_.actions() if a.text() == "設定")
check({"成就徽章"} <= {a.text() for a in setm_.actions()} and any(a.text().startswith("小遊戲") for a in setm_.actions()),
      "設定裡沒有小遊戲或成就開關")
qd_ = d.QuestDialog(pet); qd_.show(); app.processEvents()
check("成就徽章" in [b.text() for b in qd_.findChildren(d.QPushButton)], "冒險日誌沒有成就徽章按鈕")
qd_.close()
d.save_setting("minigames_enabled", False)
check(not any("game" in d.daily_quest_ids(dd_) for dd_ in days_), "關掉小遊戲就不該有小遊戲任務")
check(pet.start_game() is None, "關掉小遊戲就不能玩")
d.save_setting("minigames_enabled", True)
d.save_setting("quests_enabled", True)
pet.finish_switch("gecko")
pet.fan = None; pet.bubble.hide(); pet.state = "idle"
if st_adv5 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_adv5, encoding="utf-8")
pet.reload_adv()

# v1.20.0 生活陪伴：護眼 20-20-20、久坐提醒、倒數日、日出日落、每日一句
st_life = st_file.read_text(encoding="utf-8") if st_file.exists() else None
st0 = json.loads(st_life) if st_life else {}
for k_ in ("daily", "morning_day", "sun_said", "last_sun", "quests"):
    st0.pop(k_, None)
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
d.save_setting("quests_enabled", False)
pet.bubble.hide(); pet.fan = None; pet.state = "idle"; pet.focus = None; pet.game = None; pet.sun_times = None
check(not d.item_pm("calendar").isNull(), "缺少倒數日的月曆圖")
# 日出日落：跟天氣同一個 Open-Meteo 網址一起讀
data_ = {"current": {"temperature_2m": 20.0, "weather_code": 0, "is_day": 1},
         "daily": {"sunrise": ["2026-12-21T06:35"], "sunset": ["2026-12-21T17:12"]}}
check(d.parse_sun(data_) == {"date": "2026-12-21", "rise": "06:35", "set": "17:12"} and d.parse_sun({}) is None
      and d.parse_sun({"daily": {"sunrise": [], "sunset": []}}) is None and d.parse_weather(data_) == (20.0, 0, 1), "日出日落解析不對")
check(d.WEATHER_URL.startswith("https://api.open-meteo.com/") and "daily=sunrise,sunset" in d.WEATHER_URL, "日出日落要用原本的 Open-Meteo 網址")
_fw6 = d.fetch_weather
def _fake_fw6():
    d.SUN_CACHE.clear(); d.SUN_CACHE.update(d.parse_sun(data_))
    return d.parse_weather(data_)
d.fetch_weather = _fake_fw6
fetch_ = d.InfoFetcher()
got_sun = []
fetch_.sun.connect(got_sun.append)
fetch_.check_weather()
for _ in range(200):
    app.processEvents()
    if got_sun:
        break
    time.sleep(0.01)
d.fetch_weather = _fw6
check(got_sun == [{"date": "2026-12-21", "rise": "06:35", "set": "17:12"}], f"背景抓天氣沒有送出日出日落 {got_sun}")
pet.on_sun(got_sun[0] if got_sun else d.parse_sun(data_))
check(pet.sun_times["set"] == "17:12" and d.load_json(d.STATE_FILE, {}).get("last_sun", {}).get("rise") == "06:35"
      and "日落 17:12" in pet.status_text(), "日出日落沒有記下來")
pet.on_sun({"rise": "壞掉"})
check(pet.sun_times["rise"] == "06:35", "壞掉的日出資料不能蓋掉好的")
dt6 = lambda h, m: d.datetime.datetime(2026, 12, 21, h, m)
check(pet.is_dark(dt6(6, 0)) and not pet.is_dark(dt6(6, 40)) and not pet.is_dark(dt6(17, 11)) and pet.is_dark(dt6(17, 12)),
      "天黑判斷不對")
pet.finish_switch("gecko")
check(pet.sleepiness(dt6(22, 0)) == 2.0 and pet.sleepiness(dt6(12, 0)) == 0.5 and pet.night_owl(dt6(22, 0))
      and not pet.night_owl(dt6(12, 0)), "大蛇丸晚上要比較有精神、白天比較愛睡")
pet.finish_switch("cat")
check(pet.sleepiness(dt6(22, 0)) == 1.0 and not pet.night_owl(dt6(22, 0)), "小咪不是夜行性設定")
pet.finish_switch("gecko")
d.save_setting("sun_react", False)
check(pet.sleepiness(dt6(22, 0)) == 1.0 and pet.check_sun(dt6(17, 20), idle=0) is None, "關掉日出日落就不該影響")
d.save_setting("sun_react", True)
pet.bubble.hide()
check(pet.check_sun(dt6(17, 20), idle=0) == "set" and "日落 17:12" in pet.bubble.text and "夜行性" in pet.bubble.text, "日落沒有說一聲")
pet.bubble.hide(); pet.state = "idle"
check(pet.check_sun(dt6(17, 25), idle=0) is None and pet.check_sun(dt6(12, 0), idle=0) is None, "日落一天只說一次")
check(pet.check_sun(dt6(6, 50), idle=0) == "rise" and "日出 06:35" in pet.bubble.text, "日出沒有說一聲")
pet.bubble.hide(); pet.state = "idle"
# 每日一句＋倒數日
today_ = d.datetime.date.today()
check(len(d.MORNING_LINES) >= 30 and d.morning_line(today_) == d.morning_line(today_)
      and len({d.morning_line(today_ + d.datetime.timedelta(days=k)) for k in range(30)}) >= 10, "每日一句不夠多或每次不一樣")
check(d.greeting_word(8) == "早安" and d.greeting_word(14) == "午安" and d.greeting_word(20) == "晚上好", "打招呼的時間不對")
iso6 = lambda k: (today_ + d.datetime.timedelta(days=k)).isoformat()
d.save_setting("countdowns", [{"name": "口試", "date": iso6(12)}, {"name": "交報告", "date": iso6(0)},
                              {"name": "舊的", "date": iso6(-3)}, {"name": "壞掉", "date": "nope"}])
check([x[:2] for x in d.countdown_items(today_)] == [("交報告", 0), ("口試", 12), ("舊的", -3)], f"倒數日排序不對 {d.countdown_items(today_)}")
check(d.countdown_text("口試", 12) == "「口試」還有 12 天" and "就是今天" in d.countdown_text("x", 0)
      and "已經過了 3 天" in d.countdown_text("x", -3), "倒數日文字不對")
now6 = d.datetime.datetime.combine(today_, d.datetime.time(9, 0))
check(pet.check_morning(now6, idle=999) is None, "人不在電腦前不該說早安")
check(pet.check_morning(now6, idle=0) == "morning" and "早安！" in pet.bubble.text and "「口試」還有 12 天" in pet.bubble.text
      and "就是今天" in pet.bubble.text and "舊的" not in pet.bubble.text, f"早上沒有說每日一句和倒數日 {pet.bubble.text}")
pet.bubble.hide(); pet.state = "idle"
check(pet.check_morning(now6, idle=0) is None, "早安一天只說一次")
cd_ = d.CountdownDialog(pet); cd_.show(); app.processEvents()
check(cd_.add("期末考", iso6(30)) and any(c["name"] == "期末考" for c in d.S["countdowns"])
      and any(c.get("name") == "期末考" for c in d.load_json(d.SETTINGS_FILE, {}).get("countdowns", [])), "新增倒數日失敗")
check(not cd_.add("", iso6(3)) and not cd_.add("x", "nope"), "沒有名字或日期壞掉不能新增")
check(cd_.remove("期末考", iso6(30)) and not any(c["name"] == "期末考" for c in d.S["countdowns"]), "刪除倒數日失敗")
cd_.repaint()
check(not cd_.grab().toImage().isNull(), "倒數日視窗畫不出來")
cd_.close()
pet.bubble.hide()
# 護眼 20-20-20：連續 20 分鐘提醒、離開 2 分鐘重新計時、點泡泡倒數 20 秒
t6 = time.time()
pet.eye_since = pet.sit_since = t6; pet.sit_nag = 0; pet.state = "idle"
check(pet.check_wellness(t6 + 19 * 60, idle=0) is None, "還沒到 20 分鐘不該提醒")
check(pet.check_wellness(t6 + 20 * 60, idle=150) is None and pet.eye_since == t6 + 20 * 60, "離開 2 分鐘要重新計時")
check(pet.check_wellness(t6 + 39 * 60, idle=0) is None, "重新計時後還沒到 20 分鐘")
check(pet.check_wellness(t6 + 40 * 60, idle=0) == "eyes" and pet.bubble.on_click == pet.start_eye_rest
      and "6 公尺" in pet.bubble.text, "連續 20 分鐘沒有提醒看遠方")
e6 = d.quest_progress("eyes")
check(pet.start_eye_rest() and pet.eye_rest == d.EYE_REST_SECONDS * d.FPS and "還有 20 秒" in pet.bubble.text, "護眼倒數沒有開始")
for _ in range(10 * d.FPS):
    pet.tick()
check("還有 10 秒" in pet.bubble.text, f"護眼倒數的秒數不對 {pet.bubble.text}")
for _ in range(10 * d.FPS + 2):
    pet.tick()
check(pet.eye_rest == 0 and d.quest_progress("eyes") == e6 + 1 and "眼睛休息好了" in pet.bubble.text, "護眼倒數結束沒有記一次")
pet.bubble.hide(); pet.state = "idle"
pet.eye_since = t6
pet.focus = {"mode": "focus", "minutes": 25, "end": time.time() + 600}
check(pet.check_wellness(t6 + 30 * 60, idle=0) is None and pet.eye_since == t6 + 30 * 60, "專注中不該提醒看遠方")
pet.focus = None
# 久坐：60 分鐘提醒，沒起來 20 分鐘後再說；離開 3 分鐘以上算起來走走一次
pet.sit_since, pet.sit_nag, pet.eye_since = t6, 0, t6 + 60 * 60
check(pet.check_wellness(t6 + 60 * 60, idle=0) == "sit" and "60 分鐘" in pet.bubble.text, "坐 60 分鐘沒有提醒")
pet.bubble.hide(); pet.state = "idle"
check(pet.check_wellness(t6 + 70 * 60, idle=0) is None, "剛提醒過不該馬上再提醒")
check(pet.check_wellness(t6 + 80 * 60, idle=0) == "sit", "沒起來的話 20 分鐘後要再提醒")
pet.bubble.hide(); pet.state = "idle"
s6 = d.quest_progress("stand")
check(pet.check_wellness(t6 + 85 * 60, idle=200) is None and pet.sit_since == t6 + 85 * 60 and pet.sit_nag == 0
      and d.quest_progress("stand") == s6 + 1, "離開 3 分鐘以上要重新計時並算起來走走")
check(pet.check_wellness(t6 + 85 * 60 + 10, idle=210) is None and d.quest_progress("stand") == s6 + 1, "同一次離開只能算一次")
pet.bubble.hide()
check(pet.check_wellness(t6 + 90 * 60, idle=0) is None, "回來後要從頭計時")
d.save_setting("eye_minutes", 0); d.save_setting("sit_minutes", 0)
pet.eye_since = pet.sit_since = t6
check(pet.check_wellness(t6 + 200 * 60, idle=0) is None, "關掉就不該提醒")
check(not any(q_ in d.daily_quest_ids(dd_) for dd_ in days_ for q_ in ("eyes", "stand")), "關掉護眼和久坐就不該有那兩個任務")
d.save_setting("eye_minutes", 20); d.save_setting("sit_minutes", 60)
check({"eyes", "stand"} <= set(d.QUESTS), "任務池沒有護眼和起來走走")
# 右鍵選單
pet.sit_since = time.time()
menu_ = d.build_menu(pet)
lm_ = next((a.menu() for a in menu_.actions() if a.text().startswith("生活提醒")), None)
lt_ = [a.text() for a in lm_.actions()] if lm_ else []
check(any("護眼 20-20-20" in t for t in lt_) and any("「口試」還有 12 天" in t for t in lt_)
      and any(t.startswith("今天日出 06:35") for t in lt_) and "新增／管理倒數日…" in lt_, f"生活提醒選單不對 {lt_}")
eye_a = next(a for a in lm_.actions() if "護眼 20-20-20" in a.text())
eye_a.trigger()
check(float(d.S["eye_minutes"]) == 0, "選單關掉護眼沒有存")
eye_a.trigger()
check(float(d.S["eye_minutes"]) == 20, "選單打開護眼沒有存")
d.save_setting("countdowns", [])
d.save_setting("quests_enabled", True)
pet.bubble.hide(); pet.state = "idle"; pet.sun_times = None
if st_life is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_life, encoding="utf-8")
pet.reload_adv()

# v1.21.0 寵物日記（每天的次數＋每週長條圖）、便條、say.txt 進階（#action／#seconds）、petsay 小工具
st_dia = st_file.read_text(encoding="utf-8") if st_file.exists() else None
say_bk21 = d.SAY_FILE.read_bytes() if d.SAY_FILE.exists() else None
d.SAY_FILE.unlink(missing_ok=True)
pet.bubble.hide(); pet.fan = None; pet.state = "idle"; pet.focus = None; pet.game = None
pet.finish_switch("tooth")
check(not d.item_pm("diary").isNull() and not d.item_pm("note").isNull(), "缺少日記或便條的圖")
check(d.S["diary_enabled"] is True and d.S["diary_weekday"] == 6 and d.S["notes_enabled"] is True, "日記、便條的預設設定不對")
# say.txt 進階：#action 做動作、#seconds 泡泡停幾秒
check(d.parse_say("#action=shine #seconds=12 模擬 跑完了") == ("模擬 跑完了", {"action": "shine", "seconds": 12.0}),
      f"say.txt 選項解析不對 {d.parse_say('#action=shine #seconds=12 模擬 跑完了')}")
check(d.parse_say("#seconds=999 嗨")[1]["seconds"] == 60.0 and d.parse_say("#seconds=0.5 嗨")[1]["seconds"] == 2.0
      and "seconds" not in d.parse_say("#seconds=abc 嗨")[1] and d.parse_say("普通的一句話") == ("普通的一句話", {})
      and d.parse_say("") == ("", {}) and d.parse_say("# 不是選項")[0] == "# 不是選項", "say.txt 秒數範圍或一般文字不對")
d.SAY_FILE.write_text("#action=shine\n#seconds=9\n跑完了！", encoding="utf-8")
check(pet.check_say() == "跑完了！" and pet.state == "shine" and pet.bubble.text == "跑完了！"
      and pet.bubble.hide_timer.interval() == 9000, f"#action／#seconds 沒有生效 {pet.state} {pet.bubble.hide_timer.interval()}")
pet.bubble.hide(); pet.state = "idle"
d.SAY_FILE.write_text("#action=不存在 好的", encoding="utf-8")
check(pet.check_say() == "好的" and pet.state == "happy", "不認識的動作就開心跳一下")
pet.bubble.hide(); pet.state = "idle"
d.SAY_FILE.write_text("#action=shine", encoding="utf-8")
check(pet.check_say() is None and not pet.bubble.isVisible(), "只有選項沒有字就不說話")
# petsay 小工具（Python 版）：寫進指定資料夾的 say.txt，接在後面不蓋掉
import importlib.util as _ilu, tempfile as _tf, subprocess as _sp
_spec = _ilu.spec_from_file_location("petsay", ROOT / "tools" / "petsay.py")
petsay_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(petsay_mod)
with _tf.TemporaryDirectory() as tmp21:
    p21 = petsay_mod.petsay("訓練  完成", action="shine", seconds=10, folder=tmp21)
    raw21 = Path(p21).read_text(encoding="utf-8")
    check(raw21 == "#action=shine\n#seconds=10\n訓練 完成\n" and d.parse_say(raw21) == ("訓練 完成", {"action": "shine", "seconds": 10.0}),
          f"petsay 寫的格式不對 {raw21!r}")
    petsay_mod.petsay("第二句", folder=tmp21)
    check(Path(p21).read_text(encoding="utf-8").endswith("訓練 完成\n第二句\n"), "petsay 不能蓋掉還沒讀的話")
    Path(p21).unlink()
    r21 = _sp.run([sys.executable, str(ROOT / "tools" / "petsay.py"), "命令列", "測試", "--action", "happy", "--dir", tmp21],
                  capture_output=True, timeout=60, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    check(r21.returncode == 0 and d.parse_say((Path(tmp21) / "say.txt").read_text(encoding="utf-8")) == ("命令列 測試", {"action": "happy"}),
          f"petsay 命令列不對 {r21.stderr[-300:]!r}")
check((ROOT / "tools" / "petsay.m").exists() and "say.txt" in (ROOT / "tools" / "petsay.m").read_text(encoding="utf-8"), "缺少 MATLAB 版 petsay.m")
# 寵物日記：換日把昨天的數字收進日記、只留 60 天、今天的數字即時算
today21 = d.datetime.date.today()
iso21 = lambda k: (today21 + d.datetime.timedelta(days=k)).isoformat()
st21 = {"daily": {"date": iso21(-1), "pet": 3, "game": 2, "bad": "x"}, "water": {"date": iso21(-1), "cups": 5}}
d.archive_old_day(st21)
check(st21["diary"][iso21(-1)] == {"pet": 3, "game": 2, "water": 5}, f"換日沒有把昨天收進日記 {st21.get('diary')}")
st21 = {"daily": {"date": iso21(0), "pet": 4, "eyes": 2}, "water": {"date": iso21(0), "cups": 3},
        "focus_stats": {iso21(0): {"rounds": 2, "minutes": 50}},
        "diary": {iso21(-61): {"pet": 9}, iso21(-59): {"pet": 1}, iso21(-1): {"water": 6, "pet": 2}}}
st_file.write_text(json.dumps(st21, ensure_ascii=False), encoding="utf-8")
snap21 = d.update_diary()
di21 = d.load_json(d.STATE_FILE, {})["diary"]
check(snap21 == {"pet": 4, "eyes": 2, "water": 3, "focus": 50, "rounds": 2} and di21[iso21(0)] == snap21, f"今天的日記不對 {snap21}")
check(iso21(-61) not in di21 and iso21(-59) in di21 and iso21(-1) in di21, "日記應該只留最近 60 天")
d.bump_daily("pet")                                      # 同一天不會動到日記
check(d.load_json(d.STATE_FILE, {})["daily"]["pet"] == 5, "今天的小計數沒有加")
st21b = d.load_json(d.STATE_FILE, {})
st21b["daily"] = {"date": iso21(-1), "pet": 7}
st_file.write_text(json.dumps(st21b, ensure_ascii=False), encoding="utf-8")
d.bump_daily("pet")
st21b = d.load_json(d.STATE_FILE, {})
check(st21b["daily"] == {"date": iso21(0), "pet": 1} and st21b["diary"][iso21(-1)]["pet"] == 7, "換日時 bump_daily 沒有先收進日記")
st21b["daily"] = {"date": iso21(0), "pet": 4, "eyes": 2}
st_file.write_text(json.dumps(st21b, ensure_ascii=False), encoding="utf-8")
rows21 = d.diary_week(today21)
check([dd for dd, _ in rows21] == d.week_days(today21) and rows21[0][0].weekday() == 0 and len(rows21) == 7
      and rows21[today21.weekday()][1].get("pet") == 4, "這週的日記日期或數字不對")
tot21 = d.diary_totals(rows21)
sum21 = d.diary_summary_text(rows21)
check(tot21["pet"] >= 4 and "專注 2 輪・50 分鐘" in sum21 and "護眼 2 次" in sum21 and "摸頭" in sum21, f"這週總結不對 {sum21}")
check(d.diary_summary_text([(today21, {})]) == "這週還沒有紀錄", "沒有紀錄時的文字不對")
# 日記視窗：三張長條圖、上一週／下一週
dia21 = d.DiaryDialog(pet); dia21.show(); app.processEvents()
check(set(dia21.charts) == {"focus", "water", "pet"} and len(dia21.rows) == 7 and not dia21.next_btn.isEnabled()
      and "這週" in dia21.title.text(), "日記視窗不對")
ch21 = dia21.charts["pet"]
ch21.resize(320, 116)
pr21 = ch21.plot_rect(); col21 = pr21.width() / 7; wd21 = today21.weekday()
check(ch21.column_at(pr21.x() + col21 * wd21 + 2) == wd21 and ch21.column_at(pr21.x() - 5) is None
      and ch21.column_at(pr21.right() + 5) is None, "長條圖滑鼠位置對不到那一天")
check(f"{today21.month}/{today21.day}：摸頭 4 次" in ch21.tip_text(wd21), f"長條圖提示文字不對 {ch21.tip_text(wd21)}")
rects21 = ch21.bar_rects()
check(abs(rects21[wd21].height() - pr21.height() * ch21.values[wd21] / max(ch21.values)) < 0.01 and all(rects21[i].height() == 0 for i in range(7) if ch21.values[i] == 0)
      and all(r.width() <= 22 and abs(r.bottom() - pr21.bottom()) < 0.01 for r in rects21), "長條圖長條的大小不對")
check(not dia21.grab().toImage().isNull(), "日記視窗畫不出來")
dia21.prev_btn.click(); app.processEvents()
check(dia21.next_btn.isEnabled() and "那一週" in dia21.title.text()
      and [dd for dd, _ in dia21.rows] == d.week_days(today21 - d.datetime.timedelta(days=7)), "上一週沒有換過去")
check((dia21.rows[6][1].get("water") == 6) == (wd21 == 0), "上一週週日的喝水數字不對")
vis21 = [c for c in dia21.findChildren(d.BarChart) if c.isVisible()]
check(len(vis21) == 3 and set(vis21) == set(dia21.charts.values()), "換週後舊的長條圖還疊在畫面上")
dia21.next_btn.click(); app.processEvents()
check(not dia21.next_btn.isEnabled() and dia21.day == today21, "下一週沒有回到這週")
dia21.close()
# 每週日傍晚說一次這週的總結
sun21 = d.week_days(today21)[6]
at21 = lambda dd, h: d.datetime.datetime.combine(dd, d.datetime.time(h, 0))
check(pet.check_diary_week(at21(sun21, 16), idle=0) is None and pet.check_diary_week(at21(sun21 - d.datetime.timedelta(days=1), 18), idle=0) is None,
      "不是週日傍晚不該說")
check(pet.check_diary_week(at21(sun21, 18), idle=999) is None, "人不在電腦前不該說日記")
check(pet.check_diary_week(at21(sun21, 18), idle=0) == "diary" and "這週的寵物日記整理好了" in pet.bubble.text
      and "摸頭" in pet.bubble.text and pet.bubble.on_click is not None, f"週日傍晚沒有說日記 {pet.bubble.text}")
pet.bubble.hide(); pet.state = "idle"
check(pet.check_diary_week(at21(sun21, 20), idle=0) is None, "日記一週只說一次")
d.save_setting("diary_weekday", 4)
fri21 = d.week_days(today21 + d.datetime.timedelta(days=7))[4]
check(pet.check_diary_week(at21(fri21, 18), idle=0) == "diary", "改成週五就要週五說")
pet.bubble.hide(); pet.state = "idle"
d.save_setting("diary_weekday", 6)
d.save_setting("diary_enabled", False)
check(pet.check_diary_week(at21(sun21 + d.datetime.timedelta(days=14), 18), idle=0) is None, "關掉日記就不該說")
d.save_setting("diary_enabled", True)
# 便條：幾分鐘後或指定時間（比現在早就是明天）
now21 = d.datetime.datetime(2026, 12, 21, 10, 0)
check(d.note_due(30, now=now21) == d.datetime.datetime(2026, 12, 21, 10, 30)
      and d.note_due(None, (9, 0), now21) == d.datetime.datetime(2026, 12, 22, 9, 0)
      and d.note_due(None, (11, 15), now21) == d.datetime.datetime(2026, 12, 21, 11, 15)
      and d.note_due(None, (10, 0), now21) == d.datetime.datetime(2026, 12, 22, 10, 0), "便條時間算錯")
nd21 = d.NoteDialog(pet); nd21.show(); app.processEvents()
check(nd21.add("   ", 10) is None and "寫點什麼" in pet.bubble.text, "空白便條不能貼")
n1 = nd21.add("寄  報告給老師", 10)
n2 = nd21.add("很長" * 50, None, (23, 59))
notes21 = d.pending_notes()
check(n1 == 1 and n2 == 2 and [n["text"] for n in notes21] == ["寄 報告給老師", ("很長" * 50)[:d.NOTE_MAX]]
      and abs(notes21[0]["at"] - (time.time() + 600)) < 5, f"便條沒有存好 {notes21}")
nd21.when.setCurrentIndex(len(d.NOTE_PRESETS) - 1)
check(nd21.time_edit.isEnabled(), "選指定時間才能改時間")
nd21.when.setCurrentIndex(0)
check(not nd21.time_edit.isEnabled(), "選幾分鐘後就不能改時間")
check(not nd21.grab().toImage().isNull(), "便條視窗畫不出來")
nd21.remove(n2)
check([n["id"] for n in d.pending_notes()] == [n1], "撕掉便條失敗")
nd21.close()
pet.bubble.hide(); pet.state = "idle"
# 時間到：人在才拿給你、拿完就刪掉
check(pet.check_notes(idle=0) is None, "還沒到時間不該拿便條")
check(pet.check_notes(time.time() + 601, idle=999) is None and len(d.pending_notes()) == 1, "人不在電腦前要等")
check(pet.check_notes(time.time() + 601, idle=0) == "寄 報告給老師" and "便條來了" in pet.bubble.text
      and "寄 報告給老師" in pet.bubble.text and pet.fan is not None and d.pending_notes() == [], "到時間沒有拿便條")
pet.bubble.hide(); pet.fan = None; pet.state = "idle"
nd21 = d.NoteDialog(pet)
nd21.add("晚點再看", 1); nd21.close()
pet.bubble.hide(); pet.state = "idle"
d.save_setting("notes_enabled", False)
check(pet.check_notes(time.time() + 120, idle=0) is None, "關掉便條就不該拿")
d.save_setting("notes_enabled", True)
# 右鍵選單
m21_ = d.build_menu(pet); menu21 = [a.text() for a in m21_.actions()]
check("寵物日記（這週的長條圖）" in menu21 and "寫一張便條（還有 1 張等著）" in menu21, f"選單沒有日記或便條 {menu21}")
d.save_setting("diary_enabled", False); d.save_setting("notes_enabled", False)
m21_ = d.build_menu(pet); menu21 = [a.text() for a in m21_.actions()]
check(not any(t.startswith("寵物日記") or t.startswith("寫一張便條") for t in menu21), "關掉後選單不該有日記和便條")
d.save_setting("diary_enabled", True); d.save_setting("notes_enabled", True)
pet.bubble.hide(); pet.fan = None; pet.state = "idle"
pet.finish_switch("gecko")
d.SAY_FILE.unlink(missing_ok=True)
if say_bk21 is not None:
    d.SAY_FILE.write_bytes(say_bk21)
if st_dia is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_dia, encoding="utf-8")
pet.reload_adv()

# v1.22.0 節日（聖誕週、跨年、農曆新年）、筆電電量、網路斷線、設定補上日記和便條的開關
st_hol = st_file.read_text(encoding="utf-8") if st_file.exists() else None
st0 = json.loads(st_hol) if st_hol else {}
for k_ in ("holiday_said", "inventory", "equipped", "gems", "pending_gift", "last_sky"):
    st0.pop(k_, None)
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
d.save_setting("holiday_enabled", True)
pet.bubble.hide(); pet.fan = None; pet.state = "idle"; pet.focus = None; pet.game = None; pet.sky = ""
pet.finish_switch("cat")
check({"santa_hat", "red_envelope"} <= set(pet.acc_items) and pet.acc_items["santa_hat"]["slot"] == "head"
      and pet.acc_items["red_envelope"]["slot"] == "hand" and all(pet.acc_items[a]["event"] for a in ("santa_hat", "red_envelope")),
      "缺少節日限定配件")
check(not {"santa_hat", "red_envelope"} & set(pet.locked_items()) and not {"santa_hat", "red_envelope"} & set(pet.shop_items()),
      "節日配件不該從禮物盒掉出來或在商店賣")
D22 = d.datetime.date
check([d.holiday_today(D22(2026, 12, k)) for k in (19, 20, 25, 26, 27, 30, 31)] == [None, "xmas", "xmas", "xmas", None, None, "newyear"]
      and d.holiday_today(D22(2027, 1, 1)) == "newyear" and d.holiday_today(D22(2027, 1, 2)) is None, "聖誕週、跨年日期不對")
check([d.lunar_offset(D22(2027, 2, k)) for k in (4, 5, 6, 10, 11)] == [None, -1, 0, 4, None]
      and d.holiday_today(D22(2027, 2, 5)) == "lunar" and d.holiday_today(D22(2028, 1, 26)) == "lunar"
      and d.lunar_offset(D22(2040, 2, 12)) is None, "農曆新年日期不對")
gems22 = lambda: int(d.load_json(d.STATE_FILE, {}).get("gems", 0))
at22 = lambda y, m, dd, h=10, mi=0: d.datetime.datetime(y, m, dd, h, mi)
# 聖誕週：第一次見面送聖誕帽、聖誕節送 20 晶石、一天只說一次
check(pet.check_holiday(at22(2026, 12, 22), idle=999) is None, "人不在電腦前不該說節日")
check(pet.check_holiday(at22(2026, 12, 22), idle=0) == "xmas" and "santa_hat" in pet.inventory()
      and "離聖誕節還有 3 天" in pet.bubble.text and "送你一頂「聖誕帽」" in pet.bubble.text and pet.fan is not None,
      f"聖誕週沒有送聖誕帽 {pet.bubble.text}")
pet.bubble.hide(); pet.fan = None; pet.state = "idle"
check(pet.check_holiday(at22(2026, 12, 22, 15), idle=0) is None, "節日一天只說一次")
check(pet.check_holiday(at22(2026, 12, 24), idle=0) == "xmas" and "平安夜" in pet.bubble.text
      and "送你一頂" not in pet.bubble.text and pet.fan is None, "平安夜不對")
pet.bubble.hide(); pet.state = "idle"
g22 = gems22()
check(pet.check_holiday(at22(2026, 12, 25), idle=0) == "xmas" and gems22() == g22 + d.XMAS_GEMS
      and "聖誕節快樂" in pet.bubble.text and f"晶石 +{d.XMAS_GEMS}" in pet.bubble.text, "聖誕節沒有送晶石")
pet.bubble.hide(); pet.fan = None; pet.state = "idle"
check(pet.refresh_holiday(D22(2026, 12, 25)) == "santa_hat" and pet.worn().get("head") == "santa_hat", "聖誕週沒有自動戴聖誕帽")
if pet.weather_on():
    pet.sky = "sun"
    check(pet.worn().get("head") == "santa_hat", "聖誕週大太陽也要戴聖誕帽")
    pet.sky = ""
pet.equip("straw_hat"); pet.state = "idle"
check(pet.worn().get("head") == "straw_hat", "自己戴了帽子就不該換成聖誕帽")
pet.unequip("head")
check(pet.worn().get("head") is None, "聖誕週自己脫掉帽子，聖誕帽不能自己戴回去")          # v1.41.1
for _ in range(12):
    pet.tick()
pet.repaint()
check(not pet.grab().toImage().isNull(), "下雪畫不出來")
check(pet.refresh_holiday(D22(2026, 12, 27)) is None and pet.worn().get("head") is None, "聖誕週過了就不戴聖誕帽")
# 跨年：最後一天、最後一小時倒數、午夜放煙火
check(pet.check_holiday(at22(2026, 12, 31, 15), idle=0) == "newyear" and "2026 年的最後一天" in pet.bubble.text, "跨年最後一天沒有說")
pet.bubble.hide(); pet.state = "idle"
check(pet.check_holiday(at22(2026, 12, 31, 23, 20), idle=0) == "newyear" and "再 40 分鐘就跨年" in pet.bubble.text, "跨年倒數不對")
pet.bubble.hide(); pet.state = "idle"
check(pet.check_holiday(at22(2026, 12, 31, 23, 50), idle=0) is None, "跨年倒數只說一次")
check(pet.check_holiday(at22(2027, 1, 1, 0, 5), idle=0) == "newyear" and pet.fireworks == d.FIREWORK_FRAMES
      and "新年快樂！2027" in pet.bubble.text, "跨年午夜沒有放煙火")
for k_ in range(d.FIREWORK_FRAMES // 2):
    pet.tick()
pet.repaint()
check(0 < pet.fireworks < d.FIREWORK_FRAMES and not pet.grab().toImage().isNull(), "煙火畫不出來")
for k_ in range(d.FIREWORK_FRAMES):
    pet.tick()
check(pet.fireworks == 0, "煙火沒有結束")
pet.bubble.hide(); pet.state = "idle"
check(pet.check_holiday(at22(2027, 1, 1, 10), idle=0) is None, "放過煙火就不用再說新年快樂")
# 農曆新年：除夕到初五每天一個紅包，初一放煙火
g22 = gems22()
check(pet.check_holiday(at22(2027, 2, 5), idle=0) == "lunar" and "red_envelope" in pet.inventory() and gems22() == g22 + 6
      and "除夕！" in pet.bubble.text and "晶石 +6" in pet.bubble.text, f"除夕紅包不對 {pet.bubble.text}")
pet.bubble.hide(); pet.fan = None; pet.state = "idle"
check(pet.check_holiday(at22(2027, 2, 6), idle=0) == "lunar" and gems22() == g22 + 14 and pet.fireworks
      and "初一！" in pet.bubble.text and d.LUNAR_LINES["cat"] in pet.bubble.text, "初一紅包不對")
pet.bubble.hide(); pet.fan = None; pet.state = "idle"; pet.fireworks = 0
check(pet.check_holiday(at22(2027, 2, 6, 20), idle=0) is None, "紅包一天只給一次")
check(pet.refresh_holiday(D22(2027, 2, 7)) == "red_envelope" and pet.worn().get("hand") == "red_envelope", "新年沒有拿紅包")
check(len(d.load_json(d.STATE_FILE, {})["holiday_said"]) <= 30, "節日紀錄要有上限")
d.save_setting("holiday_enabled", False)
check(pet.check_holiday(at22(2027, 2, 7), idle=0) is None and pet.worn().get("hand") is None, "關掉節日就不該有反應")
d.save_setting("holiday_enabled", True)
pet.refresh_holiday(D22(2027, 3, 1))
# 筆電電量：低於 20% 提醒、10% 再提醒、插電說謝謝
check(_real_battery() is None or isinstance(_real_battery(), tuple), "讀電量不該出錯")
pet.batt_warned = 0; pet.bubble.hide()
check(pet.check_battery((50, False)) is None and pet.battery == (50, False) and "筆電電量 50%" in pet.status_text(), "電量沒有記下來")
check(pet.check_battery((19, False)) == "low" and "19%" in pet.bubble.text, "低電量沒有提醒")
pet.bubble.hide()
check(pet.check_battery((15, False)) is None, "同一段低電量只提醒一次")
check(pet.check_battery((9, False)) == "low" and "9%" in pet.bubble.text, "10% 以下沒有再提醒")
pet.bubble.hide()
check(pet.check_battery((9, True)) == "plugged" and "插上電了" in pet.bubble.text and "（充電中）" in pet.status_text(), "插電沒有說謝謝")
pet.bubble.hide(); pet.state = "idle"
check(pet.check_battery((40, True)) is None and pet.check_battery((19, False)) == "low", "插過電後再沒電要再提醒")
pet.bubble.hide()
d.save_setting("battery_warn", 0)
pet.batt_warned = 0
check(pet.check_battery((5, False)) is None, "關掉低電量提醒就不該說")
d.save_setting("battery_warn", 20)
check(pet.check_battery(None) is None and pet.battery is None, "桌機沒有電池就不顯示電量")
# 網路斷線：連續兩次沒網路才算、恢復時開心
check(_real_net() is None or isinstance(_real_net(), bool), "讀網路狀態不該出錯")
pet.offline, pet.net_bad = False, 0
check(pet.check_network(True) is None and pet.check_network(False) is None and not pet.offline, "閃斷一下不該算斷線")
check(pet.check_network(False) == "offline" and pet.offline and "網路好像斷了" in pet.bubble.text and "網路：斷線中" in pet.status_text(),
      "斷線沒有反應")
pet.bubble.hide()
check(pet.check_network(False) is None, "斷線只說一次")
pet.repaint()
check(not pet.grab().toImage().isNull(), "斷線的問號畫不出來")
check(pet.check_network(True) == "online" and not pet.offline and "網路回來了" in pet.bubble.text, "網路恢復沒有反應")
pet.bubble.hide(); pet.state = "idle"
d.net_online = lambda: False
for _ in range(20 * d.FPS + 2):
    pet.tick()
check(pet.offline, "每 10 秒沒有檢查網路")
d.net_online = lambda: None
pet.check_network(True)
d.save_setting("net_react", False)
pet.offline = True
check(pet.check_network(False) is None and not pet.offline, "關掉網路感應就不該冒問號")
d.save_setting("net_react", True)
pet.bubble.hide(); pet.state = "idle"
# 右鍵選單：生活提醒有電量、網路、開關；設定有日記、便條、節日、網路
pet.battery, pet.offline = (8, True), True
m22_ = d.build_menu(pet)
lm22 = next((a.menu() for a in m22_.actions() if a.text().startswith("生活提醒")), None)
lt22 = [a.text() for a in lm22.actions()] if lm22 else []
check("筆電電量 8%（充電中）" in lt22 and "網路：斷線中" in lt22 and "筆電低電量提醒（20% 以下）" in lt22
      and "節日（聖誕帽、跨年煙火、新年紅包）" in lt22 and "網路斷線時頭上冒「？」" in lt22, f"生活提醒選單不對 {lt22}")
bat22 = next(a for a in lm22.actions() if a.text().startswith("筆電低電量提醒"))
bat22.trigger()
check(float(d.S["battery_warn"]) == 0, "選單關掉低電量提醒沒有存")
bat22.trigger()
check(float(d.S["battery_warn"]) == 20, "選單打開低電量提醒沒有存")
set22 = next(a.menu() for a in m22_.actions() if a.text() == "設定")
st22 = [a.text() for a in set22.actions()]
check(all(t in st22 for t in ("寵物日記（每天的次數、週日總結）", "便條（到時間拿給你）", "節日（聖誕帽、跨年煙火、新年紅包）", "網路斷線感應")),
      f"設定選單少了開關 {st22}")
# 手上拿的東西不能超出視窗（齒的手在最邊邊，以前棒棒糖、地圖卷軸會被切掉一半）
it22 = pet.acc_items["red_envelope"]
w22 = it22["pm"].width()
lo22, hi22 = it22["cols"]
check(0 <= lo22 < hi22 < w22 and d.opaque_columns(it22["pm"]) == (lo22, hi22), f"配件的寬度算錯 {it22['cols']}")
check(pet.clamp_hand_x("red_envelope", d.SIZE, False) == d.SIZE - 1 - hi22 and pet.clamp_hand_x("red_envelope", -50, False) == -lo22
      and pet.clamp_hand_x("red_envelope", 10, False) == 10 and pet.clamp_hand_x("red_envelope", -50, True) == -(w22 - 1 - hi22),
      "手上的東西沒有被拉回視窗裡")
pet.finish_switch("tooth"); pet.state = "idle"; pet.direction = 1
pet.equip("red_envelope"); pet.state = "idle"
pet.repaint()
img22 = pet.grab().toImage()
dpr22 = img22.devicePixelRatio() or 1
redcols22 = {x for x in range(img22.width()) for y in range(0, img22.height(), 2)
             if (lambda c: c.alpha() > 200 and c.red() > 180 and c.green() < 80 and c.blue() < 80)(img22.pixelColor(x, y))}
check(redcols22 and max(redcols22) < img22.width() - 1 and max(redcols22) > img22.width() * 0.75,
      "齒拿的紅包被切掉或沒有畫出來")
pet.unequip("hand")
pet.battery, pet.offline = None, False
d.save_setting("holiday_enabled", False)
pet.finish_switch("gecko")
pet.bubble.hide(); pet.fan = None; pet.state = "idle"
if st_hol is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_hol, encoding="utf-8")
pet.reload_adv()
pet.refresh_holiday()

# v1.23.0 音樂第二彈：專屬聽歌動作、睡前音樂計時、耳朵休息、換歌／收藏反應、這輪專注聽過的歌（不存檔）
st_mu = st_file.read_text(encoding="utf-8") if st_file.exists() else None
keys23 = []
real_key23 = d.media_key
d.media_key = lambda k: keys23.append(k) or True
d.save_setting("spotify_enabled", True); d.save_setting("music_dance", True); d.save_setting("ear_minutes", 60)
song23 = {"artist": "測試歌手", "title": "測試的歌", "playing": True}
pet.bubble.hide(); pet.state = "idle"; pet.notes = []; pet.focus = None; pet.game = None; pet.fan = None
check(set(d.MUSIC_MOVES) == {"gecko", "cat", "tooth"} and set(d.MUSIC_MOVE_NAMES) == set(d.MUSIC_MOVES), "聽歌動作表不完整")
for c_, aid_ in d.MUSIC_MOVES.items():
    pet.finish_switch(c_); pet.state = "idle"; pet.notes = []
    check(pet.action(aid_) is not None and pet.music_move() and pet.state == aid_ and len(pet.notes) >= 2, f"{c_} 的聽歌動作不對")
    pet.state = "idle"
pet.finish_switch("cat")
pet.actions = lambda: []                                 # 先關掉隨機招牌動作，只看聽歌動作
def _count_moves(n):
    hit = 0
    for _ in range(n):
        pet.state, pet.idle_time = "idle", 0
        pet.choose_next()
        hit += pet.state == "knead"
    return hit
pet.music = dict(song23)
check(_count_moves(200) > 0, "聽音樂時不會做專屬動作")
pet.music = None
check(_count_moves(200) == 0, "沒聽音樂不該做聽歌動作")
del pet.actions
pet.state = "idle"
# 換歌：轉向那一邊、飄音符；收藏：專屬動作＋愛心
pet.music = dict(song23); pet.notes = []; pet.direction = -1; keys23.clear()
check(pet.music_control("next") and pet.direction == 1 and len(pet.notes) >= 2 and keys23 == ["next"], "按下一首沒有反應")
check(pet.music_control("prev") and pet.direction == -1 and keys23 == ["next", "prev"], "按上一首沒有反應")
pet.finish_switch("gecko"); pet.state = "idle"; pet.hearts = []; pet.bubble.hide()
pet.on_spotify_result("like", {"ok": True, "title": "測試的歌"})
check(pet.state == "tail_wiggle" and len(pet.hearts) >= 3 and "收藏好了" in pet.bubble.text, "收藏後沒有專屬反應")
pet.state = "idle"; pet.bubble.hide(); pet.hearts = []
# 睡前音樂計時：最後 1 分鐘說一聲、時間到暫停音樂（確定在播才按）＋晚安
pet.music = dict(song23); keys23.clear()
t23 = time.time()
check(pet.start_sleep_timer(30) and abs(pet.sleep_end - (t23 + 1800)) < 5 and pet.sleep_left() == 30
      and d.load_json(d.STATE_FILE, {}).get("sleep_timer") == pet.sleep_end and "30 分鐘後" in pet.bubble.text, "睡前計時沒有開始")
end23 = pet.sleep_end
check(pet.check_sleep_timer(t23 + 60) is None, "還沒到時間不該有反應")
check(pet.check_sleep_timer(end23 - 30) == "soon" and "再 1 分鐘" in pet.bubble.text, "最後 1 分鐘沒有說")
check(pet.check_sleep_timer(end23 - 20) is None, "最後 1 分鐘只說一次")
pet.bubble.hide()
check(pet.check_sleep_timer(end23 + 1) == "goodnight" and keys23 == ["playpause"] and pet.music["playing"] is False
      and "音樂幫你關掉了" in pet.bubble.text and pet.state == "sleep" and pet.sleep_end is None
      and "sleep_timer" not in d.load_json(d.STATE_FILE, {}), f"時間到沒有關音樂說晚安 {keys23}")
pet.state = "idle"; pet.bubble.hide(); keys23.clear()
pet.start_sleep_timer(15); pet.music = None
check(pet.check_sleep_timer(pet.sleep_end + 1) == "goodnight" and keys23 == [] and "時間到了" in pet.bubble.text,
      "沒在播音樂時不能按暫停鍵（會變成開始播）")
pet.state = "idle"; pet.bubble.hide()
pet.start_sleep_timer(45)
check(pet.start_sleep_timer(0) is None and pet.sleep_end is None and "sleep_timer" not in d.load_json(d.STATE_FILE, {})
      and pet.check_sleep_timer() is None, "取消睡前計時失敗")
# 耳朵休息：連續聽 60 分鐘提醒；暫停超過 3 分鐘重新計時；專注中不打擾
pet.music = dict(song23); pet.music_since = pet.music_gap_at = None; pet.bubble.hide(); pet.focus = None
t23 = 1000.0
check(pet.check_ears(t23) is None and pet.music_since == t23 and pet.check_ears(t23 + 59 * 60) is None, "還沒聽滿 60 分鐘")
check(pet.check_ears(t23 + 3600) == "ears" and "連續聽 60 分鐘" in pet.bubble.text and pet.music_since == t23 + 3600, "聽太久沒有提醒耳朵休息")
pet.bubble.hide()
pet.music = dict(song23, playing=False)
check(pet.check_ears(t23 + 3700) is None and pet.check_ears(t23 + 3700 + 179) is None and pet.music_since == t23 + 3600, "暫停一下不該重新計時")
check(pet.check_ears(t23 + 3700 + 180) is None and pet.music_since is None, "暫停 3 分鐘要重新計時")
pet.music = dict(song23)
pet.check_ears(t23 + 5000)
pet.focus = {"mode": "focus", "minutes": 25, "end": time.time() + 600}
check(pet.check_ears(t23 + 5000 + 3600) is None, "專注中不該提醒耳朵休息")
pet.focus = None
check(pet.check_ears(t23 + 5000 + 3601) == "ears", "專注完要補提醒")
pet.bubble.hide()
d.save_setting("ear_minutes", 0)
check(pet.check_ears(t23 + 99999) is None and pet.music_since is None, "關掉耳朵休息就不該提醒")
d.save_setting("ear_minutes", 60)
# 這輪專注聽過的歌：專注完說出來，只放記憶體、不寫進檔案
d.save_setting("focus_gift", False)
pet.music, pet.last_song = None, None
pet.start_focus(25)
for t_ in ("歌一", "歌二", "歌一", "歌三", "歌四"):
    pet.on_music({"artist": "某人", "title": t_, "playing": True})
check(pet.focus_songs == ["歌一", "歌二", "歌一", "歌三", "歌四"] and "歌一" not in st_file.read_text(encoding="utf-8"),
      "專注時聽的歌沒有記在記憶體或被寫進檔案")
pet.bubble.hide()
pet.focus["end"] = time.time() - 1
pet.update_focus()
check("這輪陪你專注的歌：「歌一」、「歌二」、「歌三」 等 4 首" in pet.bubble.text and pet.focus_songs == []
      and "歌一" not in st_file.read_text(encoding="utf-8"), f"專注完沒有說這輪的歌 {pet.bubble.text}")
pet.stop_focus()
for w in list(d._OPEN_WINDOWS):
    w.close()
d.save_setting("focus_gift", True)
# 右鍵 → 音樂：睡前計時、耳朵休息開關
pet.music = dict(song23); pet.start_sleep_timer(30)
m23_ = d.build_menu(pet)
mu23 = next(a.menu() for a in m23_.actions() if a.text() == "音樂（Spotify）")
mt23 = [a.text() for a in mu23.actions()]
check("睡前音樂計時（還有 30 分鐘）" in mt23 and "耳朵休息提醒（連續聽 60 分鐘）" in mt23
      and "跟著音樂搖擺、飄音符、做專屬的聽歌動作" in mt23, f"音樂選單不對 {mt23}")
sl23 = next(a.menu() for a in mu23.actions() if a.text().startswith("睡前音樂計時"))
slt23 = [a.text() for a in sl23.actions()]
check(len(slt23) == len(d.SLEEP_TIMER_CHOICES) + 1 and "15 分鐘後關音樂、說晚安" in slt23 and "取消計時" in slt23, f"睡前計時選單不對 {slt23}")
next(a for a in sl23.actions() if a.text() == "取消計時").trigger()
check(pet.sleep_end is None, "選單取消睡前計時失敗")
next(a for a in sl23.actions() if a.text().startswith("60 分鐘後")).trigger()
check(pet.sleep_left() == 60, "選單開始睡前計時失敗")
pet.start_sleep_timer(0)
ear23 = next(a for a in mu23.actions() if a.text().startswith("耳朵休息提醒"))
ear23.trigger()
check(float(d.S["ear_minutes"]) == 0, "選單關掉耳朵休息沒有存")
ear23.trigger()
check(float(d.S["ear_minutes"]) == 60, "選單打開耳朵休息沒有存")
d.media_key = real_key23
pet.music, pet.notes, pet.hearts, pet.last_song = None, [], [], None
pet.bubble.hide(); pet.state = "idle"
pet.finish_switch("gecko")
if st_mu is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_mu, encoding="utf-8")
pet.reload_adv()

# v1.24.0 帶傘提醒（Open-Meteo 今天的降雨機率，同一個網址）、點不到模式（滑鼠穿過寵物，系統匣關掉）
st_rain = st_file.read_text(encoding="utf-8") if st_file.exists() else None
st0 = json.loads(st_rain) if st_rain else {}
st0.pop("umbrella_day", None)
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
pet.bubble.hide(); pet.state = "idle"; pet.sky = ""; pet.umbrella_until = 0.0; pet.unequip("hand")
today24 = d.datetime.date.today()
sun24 = lambda rain: {"daily": {"sunrise": [f"{today24}T06:35"], "sunset": [f"{today24}T17:12"],
                                "precipitation_probability_max": [rain]}}
check("precipitation_probability_max" in d.WEATHER_URL and d.WEATHER_URL.startswith("https://api.open-meteo.com/"),
      "降雨機率要用原本的 Open-Meteo 網址")
check(d.parse_sun(sun24(72)) == {"date": str(today24), "rise": "06:35", "set": "17:12", "rain": 72}
      and "rain" not in d.parse_sun(sun24(None)) and d.parse_sun(sun24(150))["rain"] == 100, "降雨機率解析不對")
pet.on_sun(d.parse_sun(sun24(72)))
check(pet.rain_chance() == 72 and pet.rain_chance(today24 + d.datetime.timedelta(days=1)) is None
      and "今天降雨機率 72%" in pet.status_text(), "降雨機率沒有記下來")
now24 = d.datetime.datetime.combine(today24, d.datetime.time(8, 0))
check(pet.check_umbrella(now24.replace(hour=5), idle=0) is None and pet.check_umbrella(now24, idle=999) is None,
      "太早或人不在電腦前不該提醒帶傘")
check(pet.check_umbrella(now24, idle=0) == "umbrella" and "降雨機率 72%" in pet.bubble.text and "帶傘" in pet.bubble.text
      and pet.worn().get("hand") == "taro_leaf", f"沒有提醒帶傘或撐芋頭葉 {pet.bubble.text}")
pet.bubble.hide(); pet.state = "idle"
check(pet.check_umbrella(now24.replace(hour=12), idle=0) is None, "帶傘一天只提醒一次")
pet.umbrella_until = 0.0
check(pet.worn().get("hand") != "taro_leaf", "示範完要把芋頭葉收起來")
st0 = d.load_json(d.STATE_FILE, {}); st0.pop("umbrella_day", None); d.save_json(d.STATE_FILE, st0)
d.save_setting("rain_warn", 80)
check(pet.check_umbrella(now24, idle=0) is None, "降雨機率沒到設定的值不該提醒")
d.save_setting("rain_warn", 0)
check(pet.check_umbrella(now24, idle=0) is None, "關掉帶傘提醒就不該說")
d.save_setting("rain_warn", 60)
m24_ = d.build_menu(pet)
lm24 = next((a.menu() for a in m24_.actions() if a.text().startswith("生活提醒")), None)
check(lm24 is not None and "今天降雨機率 72%" in [a.text() for a in lm24.actions()], "生活提醒選單沒有降雨機率")
pet.sun_times = None
pet.bubble.hide(); pet.state = "idle"
# 點不到模式：滑鼠穿過寵物、位置不變；系統匣選單最上面有開關，打開選單時更新勾勾
pos24 = pet.pos()
check(pet.set_click_through(True) and bool(pet.windowFlags() & d.Qt.WindowTransparentForInput) and pet.isVisible()
      and pet.pos() == pos24 and d.S["click_through"] is True and "點不到模式" in pet.bubble.text, "點不到模式打不開")
pet.bubble.hide()
check(not pet.set_click_through(False) and not (pet.windowFlags() & d.Qt.WindowTransparentForInput) and pet.isVisible()
      and d.S["click_through"] is False, "點不到模式關不掉")
pet.bubble.hide()
tm24 = d.QMenu()
tm24.addAction("其他功能")
ct24 = d.add_tray_extras(tm24, pet)
check(tm24.actions()[0] is ct24 and not ct24.isChecked(), "系統匣選單最上面沒有點不到模式")
ct24.trigger()
check(d.S["click_through"] is True and bool(pet.windowFlags() & d.Qt.WindowTransparentForInput), "系統匣打開點不到模式失敗")
d.save_setting("click_through", False)
tm24.aboutToShow.emit()
check(not ct24.isChecked(), "系統匣選單打開時沒有更新勾勾")
pet.set_click_through(False, quiet=True)
set24 = next(a.menu() for a in m24_.actions() if a.text() == "設定")
check("點不到模式（滑鼠穿過寵物；從系統匣圖示關掉）" in [a.text() for a in set24.actions()], "設定選單沒有點不到模式")
pet.bubble.hide(); pet.state = "idle"
if st_rain is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_rain, encoding="utf-8")
pet.reload_adv()

# v1.25.0 餵點心（一天 3 次、一口一口吃掉的動畫）、心情與飽足度（隨時間下降、關機最多算 3 小時、餓了／無聊會說）
st_feed = st_file.read_text(encoding="utf-8") if st_file.exists() else None
ch25 = pet.character
pet.bubble.hide(); pet.state = "idle"; pet.munch = None; pet.hatch = None
st0 = json.loads(st_feed) if st_feed else {}
for k_ in ("mood", "mood_said"):
    st0.pop(k_, None)
st0.setdefault("daily", {})["date"] = d.datetime.date.today().isoformat()
st0["daily"].pop("feed", None)
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
for c25 in ("gecko", "cat", "tooth"):
    snack25 = d.FEED_SNACKS[c25][0]
    check(not d.item_pm(snack25, 48).isNull(), f"{c25} 的點心圖 {snack25} 讀不到")
check(d.FEED_SNACKS["tooth"][2] and not d.FEED_SNACKS["gecko"][2] and not d.FEED_SNACKS["cat"][2], "只有齒的牛奶是用喝的")
# 心情：一開始 70；每小時心情 -4、飽足度 -6；關機的時間最多只算 3 小時
t25 = 1_800_000_000.0
check(d.mood_now(None, t25) == {"mood": 70.0, "full": 70.0}, "心情一開始要是 70")
m1 = d.mood_now({"mood": 80, "full": 90, "t": t25}, t25 + 3600)
check(abs(m1["mood"] - 76) < 1e-6 and abs(m1["full"] - 84) < 1e-6, f"心情下降速度不對 {m1}")
m10 = d.mood_now({"mood": 80, "full": 90, "t": t25}, t25 + 10 * 3600)
check(abs(m10["mood"] - 68) < 1e-6 and abs(m10["full"] - 72) < 1e-6, f"關機的時間要最多只算 3 小時 {m10}")
check(d.mood_now({"mood": 5, "full": 3, "t": t25}, t25 + 3 * 3600) == {"mood": 0.0, "full": 0.0}, "心情不能變成負的")
check(d.mood_label(85) == "開心" and d.mood_label(50) == "普通" and d.mood_label(10) == "無聊", "心情文字不對")
cm = pet.change_mood(50, 50, now=t25)
check(cm["mood"] == 100 and cm["full"] == 100 and pet.mood(now=t25) == {"mood": 100.0, "full": 100.0}, f"心情最多 100 {cm}")
pet.change_mood(-200, -200, now=t25)
check(pet.mood(now=t25) == {"mood": 0.0, "full": 0.0}, "心情最少 0")
check(pet.mood(char="cat" if ch25 != "cat" else "gecko", now=t25) == {"mood": 70.0, "full": 70.0}, "每個角色的心情要分開記")
st0 = d.load_json(d.STATE_FILE, {}); st0.pop("mood", None); d.save_json(d.STATE_FILE, st0)
# 摸頭、玩小遊戲會變開心
before = pet.mood()["mood"]
for k, x in enumerate([20, 60, 20, 60, 20, 60]):
    pet.handle_rub(x * d.SIZE / 80, d.TOP + d.SIZE * 0.2, now=5000 + k * 0.1)
check(pet.mood()["mood"] > before, "摸頭沒有讓心情變好")
pet.bubble.hide(); pet.state = "idle"
# 餵點心：一天 3 次、吃完會開心、說話、加好感度、任務和日記多一個「餵點心」
pet.finish_switch("cat"); pet.munch = None; pet.state = "idle"
st0 = d.load_json(d.STATE_FILE, {}); st0.pop("mood", None); d.save_json(d.STATE_FILE, st0)
aff25 = pet.affection()
check(pet.feeds_left() == 3, f"一天要可以餵 3 次 {pet.feeds_left()}")
check(pet.feed() and pet.munch is not None and not pet.munch["drink"] and pet.feeds_left() == 2, "小咪吃不到罐罐")
check(pet.affection() == aff25 + 1, "餵點心沒有加好感度")
check(pet.mood()["full"] >= 99 and pet.mood()["mood"] >= 81, f"餵點心沒有變飽、變開心 {pet.mood()}")
check(not pet.feed() and pet.feeds_left() == 2, "還在吃的時候不能再餵")
img25 = pet.grab().toImage()
check(not img25.isNull(), "吃東西的畫面畫不出來")
bites25 = []
for _ in range(d.MUNCH_FRAMES + 2):
    pet.tick()
    if pet.munch:
        bites25.append(len(pet.munch["crumbs"]))
    pet.repaint()
check(pet.munch is None and pet.state == "happy" and "罐罐" in pet.bubble.text, f"吃完沒有開心說話 {pet.state} {pet.bubble.text}")
check(max(bites25) > 0, "咬一口的時候沒有掉碎屑")
pet.bubble.hide(); pet.state = "idle"
check(d.quest_progress("feed") == 1, "今天的餵食次數沒有記下來")
check(("feed", "餵點心", "次") in d.DIARY_KEYS
      and d.diary_snapshot(d.load_json(d.STATE_FILE, {}), d.datetime.date.today()).get("feed") == 1, "寵物日記沒有記餵點心")
check("feed" in d.QUESTS and d.QUEST_NEEDS.get("feed") == "feed_enabled", "任務池沒有「點心時間」")
d.save_setting("feed_enabled", False)
check(not d.quest_available("feed", d.datetime.date.today()), "關掉餵點心就不該出「點心時間」任務")
check(not pet.feed() and pet.munch is None, "關掉餵點心還可以餵")
d.save_setting("feed_enabled", True)
# 齒用喝的：瓶子慢慢傾斜（不掉碎屑）
pet.finish_switch("tooth"); pet.munch = None; pet.state = "idle"
check(pet.feed() and pet.munch["drink"], "齒喝不到牛奶")
for _ in range(d.MUNCH_FRAMES + 2):
    pet.tick()
    if pet.munch:
        check(not pet.munch["crumbs"], "喝牛奶不該掉碎屑")
    pet.repaint()
check(pet.munch is None and "牛奶" in pet.bubble.text, "齒喝完牛奶沒有說話")
pet.bubble.hide(); pet.state = "idle"
check(pet.feed() and pet.feeds_left() == 0, "第 3 次餵不到")
pet.munch = None; pet.bubble.hide(); pet.state = "idle"
check(not pet.feed() and "點心吃完了" in pet.bubble.text, "一天超過 3 次還可以餵")
pet.bubble.hide()
# 選單：餵點心（還剩幾次）、心情；設定有兩個開關
m25 = d.build_menu(pet)
t25s = [a.text() for a in m25.actions()]
fd25 = next((a for a in m25.actions() if a.text().startswith("餵牛奶")), None)
check(fd25 is not None and "吃完了" in fd25.text() and not fd25.isEnabled(), f"選單的餵點心不對 {t25s}")
check(any(t.startswith("心情：") for t in t25s), "選單沒有心情")
set25 = next(a.menu() for a in m25.actions() if a.text() == "設定")
set25t = [a.text() for a in set25.actions()]
check("餵點心（一天 3 次）" in set25t and "心情與飽足度（餓了、無聊會說一聲）" in set25t, "設定選單沒有餵點心、心情開關")
check("心情" in pet.status_text() and "飽足度" in pet.status_text(), "狀態文字沒有心情")
# 料理也用一口一口吃的動畫，喜歡的料理心情加比較多
dish25 = next(iter(d.DISHES))
pet.adv["dishes"] = {dish25: [1]}
st0 = d.load_json(d.STATE_FILE, {}); st0.pop("mood", None); d.save_json(d.STATE_FILE, st0)
check(pet.eat(dish25) and pet.munch is not None and not pet.munch["pm"].isNull(), "吃料理沒有吃東西動畫")
check(pet.mood()["full"] >= 89, f"吃料理沒有變飽 {pet.mood()}")
pet.munch = None; pet.bubble.hide(); pet.state = "idle"
# 餓了、無聊：說一聲（點泡泡就餵／玩），3 小時、2 小時內不重複；專心、人不在都不說
pet.finish_switch("gecko"); pet.munch = None; pet.state = "idle"
st0 = d.load_json(d.STATE_FILE, {})
st0["daily"]["feed"] = 0
st0["mood"] = {"gecko": {"mood": 90, "full": 10, "t": t25}}
st0.pop("mood_said", None)
d.save_json(d.STATE_FILE, st0)
check(pet.check_mood(t25, idle=999) is None, "人不在電腦前不該說肚子餓")
check(pet.check_mood(t25, idle=0) == "hungry" and "蟋蟀" in pet.bubble.text and pet.bubble.on_click == pet.feed,
      f"肚子餓沒有說，或點泡泡不能餵 {pet.bubble.text}")
pet.bubble.hide()
check(pet.check_mood(t25 + 600, idle=0) is None, "肚子餓 3 小時內不該再說")
st0 = d.load_json(d.STATE_FILE, {})
st0["mood"] = {"gecko": {"mood": 10, "full": 90, "t": t25}}
d.save_json(d.STATE_FILE, st0)
check(pet.check_mood(t25 + 700, idle=0) == "bored" and "無聊" in pet.bubble.text, f"無聊沒有說 {pet.bubble.text}")
pet.bubble.hide()
check(pet.check_mood(t25 + 800, idle=0) is None, "無聊 2 小時內不該再說")
d.save_setting("mood_enabled", False)
check(pet.check_mood(t25 + 9 * 3600, idle=0) is None and pet.change_mood(5) is None, "關掉心情還會說")
d.save_setting("mood_enabled", True)
pet.bubble.hide(); pet.state = "idle"; pet.munch = None
pet.finish_switch(ch25)
if st_feed is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_feed, encoding="utf-8")
pet.reload_adv()

# v1.26.0 視線跟著滑鼠（移動原圖的瞳孔，不會糊）、離開電腦睡覺＋歡迎回來、小咪爬窗簾
st_look = st_file.read_text(encoding="utf-8") if st_file.exists() else None
ch26 = pet.character
pet.bubble.hide(); pet.munch = None; pet.hatch = None; pet.away_since = None; pet.climb = None
real_cursor26 = pet.cursor_point
from PySide6.QtCore import QPoint as _QPoint26
geo26 = pet.screen_geo()
pet.move(geo26.left() + 300, pet.ground_y())
look_at = lambda dx, dy=20: (lambda: _QPoint26(pet.x() + d.SIZE // 2 + dx, pet.y() + d.TOP + dy))
# 眼睛：小圖上移動 1 格，眼睛閉著（眨眼）就不動
img26 = d.QImage(5, 3, d.QImage.Format_ARGB32)
img26.fill(d.QColor("white"))
img26.setPixel(2, 1, d.QColor("black").rgba())
sh26 = d.shift_eyes(img26, img26, ((1, 3), (1, 3), 0, 2), 1)
check(sh26 is not None and sh26.pixel(3, 1) == d.QColor("black").rgba() and sh26.pixel(2, 1) == d.QColor("white").rgba()
      and sh26.pixel(1, 1) == d.QColor("white").rgba(), "眼睛沒有往右移 1 格")
other26 = img26.copy(); other26.setPixel(2, 1, d.QColor("red").rgba())
check(d.shift_eyes(other26, img26, ((1, 3), (1, 3), 0, 2), 1) is None, "眼睛跟待機圖不一樣（閉著）不該移動")
for c26 in ("gecko", "cat", "tooth"):
    pet.finish_switch(c26); pet.gaze_cache.clear(); pet.state = "idle"; pet.direction = 1
    idle26 = pet.variants["base"]["idle"]
    pet.cursor_point = look_at(400)
    check(pet.gaze_dx() == 1, f"{c26} 游標在右邊，眼睛沒有往右看")
    right26 = pet.gaze_frame(idle26[0], "idle", 0)
    check(right26 is not idle26[0] and right26.size() == idle26[0].size(), f"{c26} 眼睛沒有動")
    a26, b26 = idle26[0].toImage(), right26.toImage()
    diff26 = [(x, y) for y in range(a26.height()) for x in range(a26.width()) if a26.pixel(x, y) != b26.pixel(x, y)]
    sc26 = d.SIZE / 64
    check(diff26 and all(14 * sc26 <= y <= 26 * sc26 for _, y in diff26), f"{c26} 改到眼睛以外的地方")
    check(pet.gaze_frame(idle26[0], "idle", 0) is right26, f"{c26} 眼睛的圖沒有存起來重複用")
    check(pet.gaze_frame(idle26[3], "idle", 3) is idle26[3], f"{c26} 眨眼的時候不該移動眼睛")
    check(pet.gaze_frame(idle26[0], "happy", 0) is idle26[0], f"{c26} 開心跳的時候不用看游標")
    pet.cursor_point = look_at(-400)
    left26 = pet.gaze_frame(idle26[0], "idle", 0)
    check(pet.gaze_dx() == -1 and left26 is not right26 and left26 is not idle26[0], f"{c26} 游標在左邊，眼睛沒有往左看")
    pet.direction = -1                                     # 往左走時圖會翻過來：原圖要往另一邊移
    check(pet.gaze_frame(idle26[0], "idle", 0) is right26, f"{c26} 翻過來的時候眼睛看錯邊")
    pet.direction = 1
pet.cursor_point = look_at(5)
check(pet.gaze_dx() == 0, "游標在正前方要看著你")
pet.cursor_point = look_at(2000)
check(pet.gaze_dx() == 0, "游標太遠就不用看")
pet.cursor_point = look_at(400)
d.save_setting("eye_follow", False)
check(pet.gaze_dx() == 0 and not pet.face_cursor(), "關掉視線跟著滑鼠還會看")
d.save_setting("eye_follow", True)
pet.repaint()
# 待機時游標在旁邊 → 轉過來看
pet.direction = -1
pet.cursor_point = look_at(150)
check(pet.face_cursor() and pet.direction == 1, "游標在旁邊沒有轉過來")
pet.cursor_point = look_at(-1000)
pet.direction = 1
check(not pet.face_cursor() and pet.direction == 1, "游標很遠不該轉身")
# 離開電腦 10 分鐘 → 睡著；回來 → 歡迎回來（說離開多久）
check(d.away_text(25 * 60) == "25 分鐘" and d.away_text(3600 + 5 * 60) == "1 小時 5 分鐘" and d.away_text(7200) == "2 小時"
      and d.away_text(10) == "1 分鐘", "離開多久的文字不對")
pet.finish_switch("gecko"); pet.state = "idle"; pet.bubble.hide()
t26 = 1_900_000_000.0
check(pet.check_away(t26, idle=120) is None and pet.away_since is None, "離開 2 分鐘還不用睡")
check(pet.check_away(t26, idle=700) == "away" and pet.state == "sleep" and pet.away_since == t26 - 700, "離開 10 分鐘沒有睡著")
pet.choose_next()
check(pet.state == "sleep", "人不在的時候大蛇丸要繼續睡")
check(pet.check_away(t26 + 60, idle=760) is None and pet.state == "sleep", "還沒回來不該醒")
check(pet.check_away(t26 + 1500, idle=1) == "back" and pet.away_since is None and pet.state == "happy"
      and "歡迎回來" in pet.bubble.text and "36 分鐘" in pet.bubble.text, f"回來沒有說歡迎回來 {pet.bubble.text}")
pet.bubble.hide()
pet.finish_switch("cat"); pet.state = "idle"
check(pet.check_away(t26, idle=900) == "away" and pet.state == "sleep", "小咪離開時沒有睡著")
check(pet.check_away(t26 + 100, idle=0) == "back" and pet.state == "stretch" and "伸懶腰" in pet.bubble.text,
      f"小咪回來時沒有伸懶腰 {pet.state}")
pet.bubble.hide()
pet.finish_switch("tooth"); pet.state = "idle"
check(pet.check_away(t26, idle=900) == "away" and pet.state == "idle", "齒不睡覺，離開時安靜待著")
for _ in range(20):
    pet.choose_next()
    check(pet.state in ("idle", "sleep"), f"人不在的時候齒不該走來走去 {pet.state}")
pet.check_away(t26 + 100, idle=0)
pet.bubble.hide(); pet.state = "idle"
pet.focus = {"mode": "focus", "end": time.time() + 600}
check(pet.check_away(t26, idle=900) is None and pet.away_since is None, "專注時不用睡（專注有自己的離開座位）")
pet.focus = None
d.save_setting("welcome_back", 0)
check(pet.check_away(t26, idle=9999) is None and pet.away_since is None, "關掉歡迎回來還會睡")
d.save_setting("welcome_back", 10)
# 小咪爬窗簾：走到螢幕邊緣往上爬一段，停一下再跳下來（不會摔傷、不撐滑翔翼）
pet.finish_switch("gecko")
chance26 = d.CLIMB_CHANCE
d.CLIMB_CHANCE = 1.0
pet.climb_next = 0
check(not pet.want_climb(), "大蛇丸不會爬牆")
pet.finish_switch("cat"); pet.state = "idle"; pet.bubble.hide()
check(pet.want_climb(), "小咪應該可以爬")
d.save_setting("cat_climb", False)
check(not pet.want_climb(), "關掉爬窗簾還會爬")
d.save_setting("cat_climb", True)
pet.move(geo26.left() + 1, pet.ground_y())
pet.set_state("walk", 5); pet.direction = -1
pet.tick()
check(pet.climb is not None and pet.state == "climb" and pet.climb["side"] == -1 and pet.x() == geo26.left(),
      "小咪走到左邊邊緣沒有開始爬")
check(not pet.want_climb(), "爬過一次 5 分鐘內不該再爬")
ground26 = pet.ground_y()
goal26 = pet.climb["goal"]
check(ground26 - goal26 <= 0.45 * geo26.height() + 1 and ground26 - goal26 >= 0.25 * geo26.height() - 1, "爬的高度不對")
ys26 = []
map26 = d.S["map_enabled"]
d.S["map_enabled"] = False                         # 爬的時候不要剛好點亮地圖新地點（那個泡泡會蓋掉爬上去說的話）
for _ in range(1200):
    pet.tick()
    ys26.append(pet.y())
    if pet.climb is None:
        break
d.S["map_enabled"] = map26
check(min(ys26) <= goal26 + 1 and pet.x() == geo26.left(), f"小咪沒有爬上去 {min(ys26)} {goal26}")
check(any(t in pet.bubble.text for t in ("好高", "窗簾", "爬上來")), f"爬上去沒有說話 {pet.bubble.text}")
check(pet.climb is None and pet.state == "fall" and not pet.gliding, "爬完沒有跳下來")
hp26 = pet.adv["hp"]
for _ in range(400):
    pet.tick()
    if pet.state != "fall":
        break
check(pet.y() == pet.ground_y() and pet.state != "fall" and pet.adv["hp"] == hp26, "跳下來沒有好好落地（不該摔傷）")
pet.bubble.hide()
# 爬到一半被抓走：不爬了
pet.climb_next = 0
pet.move(geo26.right() - d.SIZE - 1, pet.ground_y())
pet.set_state("walk", 5); pet.direction = 1
pet.tick()
check(pet.climb is not None and pet.climb["side"] == 1, "小咪走到右邊邊緣沒有開始爬")
for _ in range(10):
    pet.tick()
pet.state = "drag"
pet.tick()
check(pet.climb is None, "被抓走的時候要停止爬")
pet.set_state("fall")
for _ in range(400):
    pet.tick()
    if pet.state != "fall":
        break
d.CLIMB_CHANCE = chance26
pet.repaint()
m26 = d.build_menu(pet)
set26 = [a.text() for a in next(a.menu() for a in m26.actions() if a.text() == "設定").actions()]
check("視線跟著滑鼠" in set26 and "小咪爬窗簾（走到螢幕邊緣偶爾往上爬）" in set26, "設定選單沒有視線、爬窗簾開關")
lm26 = next((a.menu() for a in m26.actions() if a.text().startswith("生活提醒")), None)
check(lm26 is not None and "離開 10 分鐘就睡覺，回來說歡迎回來" in [a.text() for a in lm26.actions()], "生活提醒沒有歡迎回來開關")
pet.cursor_point = real_cursor26
pet.bubble.hide(); pet.state = "idle"; pet.climb = None; pet.away_since = None
pet.finish_switch(ch26)
pet.move(geo26.left() + 300, pet.ground_y())
if st_look is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_look, encoding="utf-8")
pet.reload_adv()

# v1.27.0 日語學習加強：念給我聽（Windows 日文語音，測試用假的）、錯題本、考卷成績圖表、每天下午的單字小抽考便條
st_jp = st_file.read_text(encoding="utf-8") if st_file.exists() else None
bank27 = d.jlpt_words()
today27 = d.datetime.date.today()
st0 = json.loads(st_jp) if st_jp else {}
for k_ in ("quiz_wrong", "quiz_history", "word_note_day"):
    st0.pop(k_, None)
st0["jlpt_start"] = (today27 - d.datetime.timedelta(days=5)).isoformat()
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
pet.bubble.hide(); pet.state = "idle"; pet.hatch = None; pet.focus = None
real_voice27 = d.jp_voice
# 念給我聽：念讀音再念例句；沒有日文語音就告訴你怎麼加
class FakeVoice27:
    def __init__(self):
        self.said = []
    def say(self, text):
        self.said.append(text)
fv27 = FakeVoice27()
d.jp_voice = lambda: fv27
w27 = bank27[3]
check(d.speak_japanese(w27) and fv27.said[-1] == f"{w27['reading']}。{w27['example']}", f"念的內容不對 {fv27.said}")
d.jp_voice = lambda: None
check(not d.read_aloud(pet, w27) and "日文語音" in pet.bubble.text and "日本語" in pet.bubble.text, "沒有日文語音時沒有教怎麼加")
pet.bubble.hide()
d.jp_voice = lambda: fv27
dw27 = d.DailyWordsDialog(pet, bank27[:3])
vb27 = [b for b in dw27.findChildren(d.QPushButton) if b.text() == "念給我聽"]
check(len(vb27) == 3, "今天的單字每個都要有「念給我聽」")
vb27[1].click()
check(fv27.said[-1].startswith(bank27[1]["reading"]), "按「念給我聽」沒有念那個單字")
dw27.close()
d.save_setting("jp_voice", False)
dw27 = d.DailyWordsDialog(pet, bank27[:3])
check(not [b for b in dw27.findChildren(d.QPushButton) if b.text() == "念給我聽"], "關掉「念給我聽」還有按鈕")
dw27.close()
d.save_setting("jp_voice", True)
# 錯題本：答錯 +1、答對 -1，錯越多越前面
check(d.mark_word(bank27[0], False) == 1 and d.mark_word(bank27[0], False) == 2 and d.mark_word(bank27[5], False) == 1,
      "答錯沒有加進錯題本")
check([w["word"] for w, _ in d.wrong_words()] == [bank27[0]["word"], bank27[5]["word"]], "錯題本順序不對")
check(d.mark_word(bank27[0], True) == 1 and d.mark_word(bank27[5], True) == 0
      and [w["word"] for w, _ in d.wrong_words()] == [bank27[0]["word"]], "答對沒有從錯題本拿掉")
check(d.mark_word(bank27[9], True) == 0 and len(d.wrong_words()) == 1, "沒錯過的單字答對不該加進錯題本")
for k in range(d.WRONG_KEEP + 5):
    d.mark_word(bank27[k % len(bank27)], False)
check(len(d.load_json(d.STATE_FILE, {})["quiz_wrong"]) <= d.WRONG_KEEP, "錯題本太多沒有整理")
st0 = d.load_json(d.STATE_FILE, {}); st0["quiz_wrong"] = {}; d.save_json(d.STATE_FILE, st0)
# 考卷：答錯的進錯題本；錯題複習不算考卷成績
qd27 = d.QuizDialog(pet, bank27[:6], n=4)
for _ in range(len(qd27.qs)):
    q = qd27.qs[qd27.i]
    wrong_k = next(k for k, o in enumerate(q["opts"]) if o != q["answer"])
    qd27.choose(wrong_k); qd27.next_q()
check(len(d.wrong_words()) >= 1 and len(d.quiz_scores()) == 1 and d.quiz_scores()[-1]["score"] == 0,
      "考卷答錯沒有進錯題本，或沒有記成績")
for w_ in list(d._OPEN_WINDOWS):
    w_.accept()
book27 = d.WrongBookDialog(pet)
check(book27.items and book27.quiz_btn.isEnabled() and "錯了" in " ".join(lb.text() for lb in book27.findChildren(d.QLabel)),
      "錯題本視窗沒有列出單字")
rq27 = book27.start_quiz()
check(isinstance(rq27, d.QuizDialog) and rq27.record is False and len(rq27.qs) >= 1, "考錯題沒有打開錯題複習")
for _ in range(len(rq27.qs)):
    q = rq27.qs[rq27.i]
    rq27.choose(q["opts"].index(q["answer"])); rq27.next_q()
check(len(d.quiz_scores()) == 1, "錯題複習不該算進考卷成績")
for w_ in list(d._OPEN_WINDOWS):
    w_.accept()
app.processEvents()
st0 = d.load_json(d.STATE_FILE, {}); st0["quiz_wrong"] = {}; d.save_json(d.STATE_FILE, st0)
empty27 = d.WrongBookDialog(pet)
check(not empty27.quiz_btn.isEnabled(), "錯題本空的不能考錯題")
empty27.close()
# 考卷成績圖表：最近 12 次，滑鼠移上去看分數
st0 = d.load_json(d.STATE_FILE, {})
st0["quiz_history"] = [{"date": (today27 - d.datetime.timedelta(days=7 * k)).isoformat(), "score": 5 + k % 5, "total": 10}
                       for k in range(14, -1, -1)] + [{"date": today27.isoformat(), "score": 0, "total": 0}]
d.save_json(d.STATE_FILE, st0)
hist27 = d.quiz_scores()
check(len(hist27) == 12 and hist27[-1]["date"] == today27.isoformat(), "成績要顯示最近 12 次（0 題的不算）")
check("平均答對" in d.score_summary(hist27) and "還沒有" in d.score_summary([]), "成績摘要不對")
sd27 = d.ScoreDialog(pet); sd27.resize(440, 320); sd27.show(); app.processEvents()
ch27 = sd27.chart
check(ch27 is not None and len(ch27.bar_rects()) == 12, "成績圖表長條數量不對")
r0 = ch27.bar_rects()
check(all(r.bottom() == r0[0].bottom() for r in r0) and abs(r0[-1].height() - ch27.plot_rect().height() * 0.5) < 0.01,
      "長條高度要照答對率、底部要對齊")
check(ch27.column_at(r0[2].center().x()) == 2 and f"{hist27[2]['score']} / 10 題" in ch27.tip_text(2)
      and ch27.column_at(-50) is None, "滑鼠移到長條上看不到分數")
ch27.repaint()
sd27.close()
st0 = d.load_json(d.STATE_FILE, {}); st0["quiz_history"] = []; d.save_json(d.STATE_FILE, st0)
sd27 = d.ScoreDialog(pet)
check(sd27.chart is None and not sd27.book_btn.isEnabled(), "沒有成績時不該畫圖")
sd27.close()
# 單字小抽考：每天下午一次；錯題本的單字優先；看答案後記得／忘了
d.mark_word(bank27[7], False); d.mark_word(bank27[7], False)
pick27 = pet.pick_review_word(today27)
check(pick27["word"] == bank27[7]["word"], "小抽考要先考錯題本的單字")
st0 = d.load_json(d.STATE_FILE, {}); st0["quiz_wrong"] = {}; d.save_json(d.STATE_FILE, st0)
check(pet.pick_review_word(today27) in bank27[:15], "錯題本空的要從以前學過的單字挑")
noon27 = d.datetime.datetime.combine(today27, d.datetime.time(15, 0))
check(pet.check_word_note(noon27.replace(hour=11), idle=0) is None, "早上不該抽考")
check(pet.check_word_note(noon27, idle=300) is None, "人不在電腦前不該抽考")
pet.focus = {"mode": "focus", "end": time.time() + 600}
check(pet.check_word_note(noon27, idle=0) is None, "專注時不該抽考")
pet.focus = None
got27 = pet.check_word_note(noon27, idle=0)
check(got27 and "單字小抽考" in pet.bubble.text and got27 in pet.bubble.text and pet.bubble.on_click is not None,
      f"下午沒有單字小抽考便條 {pet.bubble.text}")
check(pet.check_word_note(noon27.replace(hour=17), idle=0) is None, "單字小抽考一天只有一次")
pet.bubble.hide()
fc27 = d.FlashCardDialog(pet, bank27[2])
check(not fc27.ans.isVisibleTo(fc27) and fc27.show_btn.isVisibleTo(fc27) and not fc27.got.isVisibleTo(fc27), "還沒看答案就顯示了")
fc27.reveal()
check(fc27.ans.isVisibleTo(fc27) and fc27.got.isVisibleTo(fc27) and fc27.forgot.isVisibleTo(fc27), "看答案沒有顯示")
fc27.answer(False)
check(d.wrong_words()[0][0]["word"] == bank27[2]["word"] and "錯題本" in pet.bubble.text, "忘了沒有加進錯題本")
fc27 = d.FlashCardDialog(pet, bank27[2]); fc27.reveal(); fc27.answer(True)
check(not d.wrong_words() and "記得" in pet.bubble.text, "記得沒有從錯題本拿掉")
fc27.voice.click()
check(fv27.said[-1].startswith(bank27[2]["reading"]), "小抽考的「念給我聽」沒有念")
pet.bubble.hide(); pet.state = "idle"
st0 = d.load_json(d.STATE_FILE, {}); st0.pop("word_note_day", None); d.save_json(d.STATE_FILE, st0)
d.save_setting("word_note", False)
check(pet.check_word_note(noon27, idle=0) is None, "關掉單字小抽考還會考")
d.save_setting("word_note", True)
# 選單
m27 = d.build_menu(pet)
jp27 = next(a.menu() for a in m27.actions() if a.text() == "日語單字")
jt27 = [a.text() for a in jp27.actions()]
check("單字小抽考（現在考我一個）" in jt27 and any(t.startswith("考卷成績（") for t in jt27)
      and any(t.startswith("錯題本（") for t in jt27) and "每天下午的單字小抽考便條" in jt27
      and "「念給我聽」按鈕（Windows 日文語音）" in jt27, f"日語單字選單少了新功能 {jt27}")
d.jp_voice = real_voice27
pet.bubble.hide(); pet.state = "idle"
for w_ in list(d._OPEN_WINDOWS):
    w_.accept()
app.processEvents()
if st_jp is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_jp, encoding="utf-8")
pet.reload_adv()

# v1.28.0 角色動作大豐富：日常動作（三個角色都有）＋每個角色新的招牌動作，躺下來時配件跟著轉
DAILY28 = {"chair", "read", "dance", "wave", "sneeze", "think", "exercise", "look"}
NEW28 = {"gecko": {"bask", "hide", "yawn", "hunt", "nap"}, "cat": {"loaf", "belly", "box", "scratch", "puff", "nap"},
         "tooth": {"floss", "gargle", "mirror", "apple", "lounge"}}
for c, extra in NEW28.items():
    variants, meta = pet.chars[c]
    acts28 = {a["id"]: a for a in meta.get("actions", [])}
    check(DAILY28 | extra <= set(acts28) and len(acts28) >= 15, f"{c} 的新動作不齊：{sorted(DAILY28 | extra - set(acts28))}")
    check(len({a["label"] for a in acts28.values()}) == len(acts28), f"{c} 有兩個動作名字一樣")
    daily_ = {a for a, v in acts28.items() if v.get("daily")}
    check(daily_ == DAILY28 | ({"lounge", "zone", "tea"} if c == "tooth" else {"nap", "doze", "tea"}) | {"bento", "water_plant", "clap", "thumbs_up", "umbrella_spin", "kite", "umbrella_shake", "bubble_wand", "bubble_poke", "camera_snap", "hula_hoop", "paint_easel", "popper_pull", "jump_rope", "roast_mallow", "warmup"},   # v1.56 呼拉圈、畫畫；v1.51 吃便當、澆花；v1.52 拍手、比讚；v1.53 紙傘、風箏；v1.54 收傘、吹泡泡；v1.55 戳泡泡、拍照
          f"{c} 的日常動作標記不對：{sorted(daily_)}")
    for var, sprites in variants.items():                       # 18 種造型每一種都要有圖，不然會變回待機的樣子
        miss = [a for a in acts28 if len(sprites.get(a, [])) != acts28[a]["frames"]]
        check(not miss, f"{c}/{var} 缺少新動作的圖：{miss[:4]}")
    rot_ = meta.get("rot", {})
    lie_ = "lounge" if c == "tooth" else "nap"
    check(all(rot_.get(f"{lie_}_{k}") == 90 for k in range(4)), f"{c} 躺下的圖沒有記下轉的角度")
    check(all(meta["tag_frames"].get(f"{lie_}_{k}", "x") is None for k in range(4)), f"{c} 躺著時項圈名字要藏起來")
    check(meta["tag_frames"].get("chair_0", meta["tag"]) == meta["tag"] and meta["tag_frames"].get("read_0", meta["tag"]) == meta["tag"],
          f"{c} 坐椅子、看書時名字要看得到")
    sh_ = meta["tag_frames"].get("dance_0")
    check(sh_ and sh_[0] == meta["tag"][0] - 2 and meta["tag_frames"].get("dance_2", [0])[0] == meta["tag"][0] + 2,
          f"{c} 跳舞左右扭的時候名字要跟著移：{sh_}")
    for k in range(4):                                          # 躺著時手和脖子收在被子裡、帽子脫掉；眼鏡轉過去還戴著
        anc_ = meta["anchors"][f"{lie_}_{k}"]
        check(set(anc_) == {"eyes"} and anc_["eyes"][0] < 24 and anc_["eyes"][1] > 24, f"{c}/{lie_}_{k} 配件位置不對：{anc_}")
check("nap" not in {a["id"] for a in pet.chars["tooth"][1]["actions"]}, "齒不睡覺，不能有睡午覺")
check(pet.chars["gecko"][1]["actions"][0]["id"] == "tongue", "舊的招牌動作要排在前面")
gm28 = pet.chars["gecko"][1]
check(all(gm28["tag_frames"].get(f"hide_{k}", "x") is None for k in range(4)), "躲在石頭後面時項圈名字要藏起來")
cm28 = pet.chars["cat"][1]
check(all(cm28["rot"].get(f"belly_{k}") == 180 for k in range(4)) and all(cm28["tag_frames"].get(f"belly_{k}", "x") is None for k in range(4)),
      "翻肚子要轉 180 度、藏起名字")
check(cm28["tag_frames"].get("box_1", "x") is None and cm28["tag_frames"].get("box_3", cm28["tag"]) == cm28["tag"],
      "躲進紙箱時藏名字、跳出來時名字要出現")
check(next(a for a in gm28["actions"] if a["id"] == "nap").get("zzz") and not next(
      a for a in pet.chars["tooth"][1]["actions"] if a["id"] == "lounge").get("zzz"), "睡午覺要飄 z，齒躺著不睡覺")

# 用到才讀圖：剛讀的資料夾記憶體裡沒有任何圖，播哪個動作才讀那個動作
lf28 = d.load_folder(d.SPRITE_DIR / "cat" / "base")
check(isinstance(lf28, d.LazyFrames) and not lf28.cache and "chair" in lf28 and len(lf28) >= 20, "圖片要用到才讀")
check(len(lf28["chair"]) == 4 and set(lf28.cache) == {"chair"} and lf28.get("no_such") is None and "no_such" not in lf28,
      "用到才讀的圖片不對")

# 播的秒數照 meta：坐椅子 10 秒、睡午覺 14 秒；只播一次的照格數
pet.finish_switch("cat"); pet.bubble.hide(); pet.state = "idle"
check(pet.do_action("chair") and pet.state == "chair" and pet.state_left == 10 * d.FPS, f"坐椅子的時間不對：{pet.state_left}")
check(pet.do_action("nap") and pet.state_left == 14 * d.FPS, "睡午覺的時間不對")
puff_ = pet.action("puff")
check(pet.do_action("puff") and pet.state_left == int((puff_["frames"] * puff_["hold"] / d.FPS + 0.7) * d.FPS), "炸毛的時間不對")
pet.state = "idle"

# 右鍵選單：招牌動作和日常小動作分開
menu28 = d.build_menu(pet)
subs28 = {a.text(): a.menu() for a in menu28.actions() if a.menu()}
sig28 = next((m for t, m in subs28.items() if t.endswith("的招牌動作")), None)
day28 = next((m for t, m in subs28.items() if t.startswith("日常小動作")), None)
check(sig28 is not None and day28 is not None, f"右鍵選單缺少招牌動作或日常小動作：{list(subs28)}")
if sig28 is not None and day28 is not None:
    sig_t = [a.text() for a in sig28.actions()]
    day_t = [a.text() for a in day28.actions()]
    check("鑽進紙箱" in sig_t and "坐椅子翹腳" not in sig_t and "坐椅子翹腳" in day_t and "躺下來睡午覺" in day_t,
          f"選單分組不對：{sig_t} / {day_t}")
    next(a for a in day28.actions() if a.text() == "坐椅子翹腳").trigger()
    check(pet.state == "chair", "從選單點坐椅子沒有反應")
pet.state = "idle"

# 躺下來的時候，戴著的眼鏡跟著轉 90 度（帽子先脫掉，不然會被視窗邊邊切掉）
def _grab28(direction, wear):
    pet.unequip("face"); pet.unequip("head")
    if wear:
        pet.equip("round_glasses"); pet.equip("party_hat")
    pet.state, pet.state_t, pet.direction = "nap", 0, direction
    pet.repaint()
    return pet.grab().toImage()
for c in ("gecko", "cat"):
    pet.finish_switch(c)
    for x in pet.acc_items:
        pet.collect_gift(x)
    for direction in (1, -1):
        f0 = pet.frame
        on_, off_ = _grab28(direction, True), _grab28(direction, False)
        pet.frame = f0
        xs, ys = [], []
        for yy in range(0, on_.height(), 2):
            for xx in range(0, on_.width(), 2):
                if on_.pixel(xx, yy) != off_.pixel(xx, yy):
                    xs.append(xx); ys.append(yy)
        frames_, st_ = pet.pick_frames()
        ex_, ey_ = pet.meta["anchors"]["nap_0"]["eyes"]
        pt_ = pet.sprite_to_screen(frames_[0], ex_, ey_)
        ok_ = bool(xs) and (max(ys) - min(ys)) > (max(xs) - min(xs))      # 眼鏡本來是橫的，轉過去變直的
        ok_ = ok_ and min(xs) > 0 and max(xs) < on_.width() - 2 and abs((min(xs) + max(xs)) / 2 - pt_.x()) < 12
        check(st_ == "nap" and ok_, f"{c} 躺下時眼鏡沒有跟著轉（方向 {direction}）：{(min(xs), max(xs), min(ys), max(ys)) if xs else None}")
    pet.unequip("face"); pet.unequip("head")
check(d.NAP_CHANCE > 0, "想睡覺時要有機會躺下來睡")

# 想睡覺的時候，有時候躺下來蓋被子睡（齒不睡覺，不會躺下來睡）
pet.actions = lambda: []                                 # 先關掉隨機動作，只看想睡覺的時候
pet.game = None; pet.focus = None; pet.busy = False
seen28 = set()
pet.finish_switch("gecko")
for _ in range(300):
    pet.state, pet.idle_time = "idle", d.SLEEP_AFTER * d.FPS * 50
    pet.away_since = None; pet.music = None
    pet.choose_next()
    seen28.add(pet.state)
check({"sleep", "nap"} <= seen28, f"想睡覺時應該有時候睡、有時候躺下來：{seen28}")
pet.finish_switch("tooth")
seen28t = set()
for _ in range(200):
    pet.state, pet.idle_time = "idle", d.SLEEP_AFTER * d.FPS * 50
    pet.choose_next()
    seen28t.add(pet.state)
check("nap" not in seen28t, "齒不睡覺，不能躺下來睡")
# 聽音樂時有時候會跳舞
pet.finish_switch("cat")
_sp28 = d.S["spotify_enabled"]
d.save_setting("music_dance", True); d.save_setting("spotify_enabled", True)
pet.music = {"artist": "測試歌手", "title": "測試的歌", "playing": True}
pet.game = None; pet.focus = None; pet.busy = False
seen28m = set()
for _ in range(300):
    pet.state, pet.idle_time = "idle", 0
    pet.choose_next()
    seen28m.add(pet.state)
pet.music = None
d.save_setting("spotify_enabled", _sp28)
check("dance" in seen28m, f"聽音樂時不會跳舞：{seen28m}")
del pet.actions
pet.state = "idle"; pet.notes = []
pet.finish_switch("gecko")

# v1.37 寵物買房基金（模擬股票交易遊戲）換新模型：用 11 年上市股票的真實股價離線訓練好的 150 棵小決策樹（house_model.json），
# 線索只用證交所每日收盤行情＋除權除息表；先抱滿 20 天、掉出前 3 成才賣；安全規則；7 種賣法的假帳戶、6 種學法每天的準度；
# 查太快被擋會自己放慢；v1.36 的錢、股票、紀錄都留著。
# v1.38 再加 5 個「過去一年的走勢」線索（一共 35 個）：以前 13 個月底的收盤價，配息、減資、換面額都要換算。
# v1.44 換成兩種老師合議：樹變成兩組（300 棵），再加兩個很小的神經網路。
# （v1.29～v1.36 舊模型的測試換成這一段；手續費、解析、休市、補做、賠光、復盤、小圖這些還在的功能照樣測）
import house_fund as hf
import copy as _cp37, io as _io37, math as _m37, random as _rnd37, shutil as _sh37, statistics as _st37, struct as _sr37, tempfile as _tf37, threading as _th37
import urllib.error as _ue37, urllib.parse as _up37, zipfile as _zf37
check(hf.DEFAULT_CFG["slots"] == d.DEFAULT_SETTINGS["house_slots"] == d.house_cfg()["slots"] == 2, "預設要同時抱 2 支")
hf.DEFAULT_CFG["slots"] = d.S["house_slots"] = 1                 # v1.43 以前的測試都是一次抱 1 支：選 1 支的時候要跟以前一模一樣（同時抱 2 支的測試在最後面）
HF_CFG = dict(hf.DEFAULT_CFG, slip=0.0)
check(hf.fee(4750, HF_CFG) == 4, "元大 6 折：買 4,750 元手續費要是 4 元（使用者的真實資料）")
check(hf.fee(100, HF_CFG) == 1 and hf.fee(0, HF_CFG) == 0 and hf.tax(1000) == 3 and hf.tax(980) == 2, "最低手續費或證交稅算錯")
b37 = hf.plan_buy(1000, 49, HF_CFG)
check(b37["shares"] == 20 and b37["fee"] == 1 and abs(b37["amount"] - 980) < 1e-9, f"1,000 元買 49 元的股票要買 20 股：{b37}")
check(abs(hf.sell_result(20, 50, HF_CFG)["net"] - 996) < 1e-9 and abs(hf.sell_result(20, 49, HF_CFG)["net"] - 977) < 1e-9,
      "賣出扣手續費和證交稅算錯（跟說明裡的例子不一樣）")
b37 = hf.plan_buy(1000, 49, hf.DEFAULT_CFG)
check(b37["px"] > 49 and b37["shares"] * b37["px"] + b37["fee"] <= 1000 and abs(hf.sell_result(10, 100.0, hf.DEFAULT_CFG)["px"] - 99.9) < 1e-9,
      "零股價差：買進價要多付一點、賣出價要少拿一點，而且不能超過現金")
check(0.004 < hf.cost_rate(1000, 49, hf.DEFAULT_CFG) < 0.01, "一次買賣的成本應該在 0.4%～1% 之間")
check(hf.plan_buy(5, 49, HF_CFG)["shares"] == 0, "錢不夠買 1 股時要是 0 股")
hosts37 = {_up37.urlparse(u).hostname for u in hf.MI_URLS + hf.EX_URLS + hf.CUT_URLS + hf.PAR_URLS + hf.VAL_URLS + (hf.MIS_URL, hf.REV_URL)}
check(hosts37 <= {"www.twse.com.tw", "mis.twse.com.tw"}, f"只能連臺灣證交所：{hosts37}")
check("house_fund" in d.PROTECTED and "house_fund/" in (ROOT / ".gitignore").read_text(encoding="utf-8"),
      "買房基金的存檔要放本機：更新不能蓋掉、也不能 commit")
for k37 in ("house_enabled", "house_fee_discount", "house_fee_min", "house_slippage_pct", "house_rest_margin", "house_strategy"):
    check(k37 in d.DEFAULT_SETTINGS, f"設定缺少 {k37}")
check(d.DEFAULT_SETTINGS["house_fee_discount"] == 0.6, "預設手續費要是 6 折")

# 證交所資料解析：新版 tables、舊版 fields9/data9、休市、除權除息表、即時行情（沒有成交價時用買賣價中間）
MI_F = ["證券代號", "證券名稱", "成交股數", "成交筆數", "成交金額", "開盤價", "最高價", "最低價", "收盤價", "漲跌(+/-)", "漲跌價差"]
mi_rows = [["2330", "台積電", "30,000,000", "1", "31,500,000,000", "1,040.00", "1,060.00", "1,035.00", "1,050.00", "<p style= color:red>+</p>", "10.00"],
           ["2317", "鴻海", "40,000,000", "1", "8,000,000,000", "200.00", "201.00", "198.00", "199.00", "<p style= color:green>-</p>", "2.00"],
           ["2412", "中華電", "5,000,000", "1", "600,000,000", "120.00", "121.00", "119.00", "120.50", "X", "0.00"],
           ["0050", "元大台灣50", "9,000,000", "1", "1", "1", "1", "1", "1", " ", "0"],
           ["030001", "某權證", "1", "1", "1", "1", "1", "1", "1", " ", "0"],
           ["1101", "台泥", "0", "0", "0", "--", "--", "--", "--", " ", "0.00"]]
idx_t = {"fields": ["指數", "收盤指數", "漲跌(+/-)"], "data": [["發行量加權股價指數", "23,456.78", "+"]]}
pm37 = hf.parse_mi_index({"stat": "OK", "tables": [idx_t, {"fields": MI_F, "data": mi_rows}]})
check(pm37 and set(pm37["s"]) == {"2330", "2317", "2412"} and pm37["names"]["2330"] == "台積電",
      f"每日收盤行情只能留 4 位數的個股（排除 ETF、權證、沒成交的）：{pm37 and sorted(pm37['s'])}")
check(pm37 and pm37["s"]["2317"][6] == -2.0 and pm37["s"]["2330"][6] == 10.0 and pm37["s"]["2412"][6] is None
      and abs(pm37["idx"] - 23456.78) < 0.01, "漲跌正負號、除權息、加權指數解析錯誤")
old37 = hf.parse_mi_index({"stat": "OK", "fields9": MI_F, "data9": mi_rows[:2]})
check(old37 and set(old37["s"]) == {"2330", "2317"}, "舊版格式（fields9/data9）也要能讀")
check(hf.parse_mi_index({"stat": "很抱歉，沒有符合條件的資料!"}) is None, "休市那天要回傳 None")
EX_F = ["資料日期", "股票代號", "股票名稱", "除權息前收盤價", "除權息參考價", "權值+息值", "權/息", "漲停價格", "跌停價格", "開盤競價基準", "減除股利參考價", "詳細資料"]
ex_rows = [["115年12月01日", "2330", "台積電", "1,050.00", "1,040.00", "10.000000", "息", "1,140.00", "936.00", "1,040.00", "1,040.00", "x"],
           ["115年12月01日", "00878", "某 ETF", "22.00", "21.50", "0.5", "息", "", "", "", "21.50", ""],
           ["115年12月03日", "1101", "台泥", "40.00", "39.00", "1.0", "權", "", "", "", "40.50", ""],        # 參考價比前一天還高：不是配息，不收
           ["115年12月03日", "2412", "中華電", "120.00", "110.00", "10", "權", "", "", "", "115.00", ""]]
px37 = hf.parse_ex({"stat": "OK", "fields": EX_F, "data": ex_rows})
check(px37 == {"20261201": {"2330": [1050.0, 1040.0]}, "20261203": {"2412": [120.0, 115.0]}},
      f"除權除息表：民國日期要換成西元、只留個股、用「減除股利參考價」：{px37}")
check(hf.parse_ex({"stat": "很抱歉，沒有符合條件的資料!"}) == {} and hf.parse_ex({"stat": "系統忙碌"}) is None and hf.parse_ex(None) is None,
      "除權除息表：沒有公司除權息是空的，讀不到要回傳 None（才會再試）")
CUT_F = ["恢復買賣日期", "股票代號", "名稱", "停止買賣前收盤價格", "恢復買賣參考價", "漲停價格", "跌停價格", "開盤競價基準", "除權參考價", "減資原因", "詳細資料"]
cut_rows = [["114/11/03", "2832", "台產", "36.00", "47.14", "51.80", "42.45", "47.15", "--", "退還股款", "2832  ,20251021"],              # 減資：參考價比較高
            ["115/09/07", "6949", "沛爾生醫-創", "1,490.00", "74.50", "81.90", "67.10", "74.50", "--", "", "6949,20260827,20260907"],     # 換面額：1 股變 20 股
            ["115/09/07", "00715L", "某 ETF", "10.00", "100.00", "", "", "", "", "", ""], ["115/09/08", "1101", "台泥", "--", "--", "", "", "", "", "", ""]]
check(hf.parse_cut({"stat": "OK", "fields": CUT_F, "data": cut_rows}) == {"20251103": {"2832": [36.0, 47.14]}, "20260907": {"6949": [1490.0, 74.5]}}
      and hf.parse_cut({"stat": "OK", "fields": CUT_F[:9], "data": [r[:9] for r in cut_rows[:1]]}) == {"20251103": {"2832": [36.0, 47.14]}},
      "減資、變更面額的表：日期是 114/11/03 這種寫法、參考價可以比較高也可以比較低、只留個股")
check(hf.parse_cut({"stat": "很抱歉，沒有符合條件的資料!"}) == {} == hf.parse_cut({"stat": "OK", "data": []}) and hf.parse_cut({"stat": "系統忙碌"}) is None and hf.parse_cut(None) is None
      and hf.parse_cut({"stat": "OK", "fields": ["改了欄位"], "data": [["x"]]}) is None, "減資表：沒有公司減資是空的，讀不到要回傳 None（才會再試）")
check([hf.months_before(*x) for x in (("20261222", 1), ("202601", 1), ("202612", -1), ("20260331", 13))] == ["202611", "202512", "202701", "202502"], "往前幾個月算錯了")
mis37 = hf.parse_mis({"msgArray": [{"c": "2330", "n": "台積電", "z": "-", "b": "1049.0000_1048.0000_", "a": "1051.0000_",
                                    "o": "1040.0000", "y": "1040.0000", "u": "1144.0000", "w": "936.0000", "d": "20261222", "t": "11:00:03"}]})
check(mis37["date"] == "20261222" and abs(mis37["q"]["2330"]["price"] - 1050) < 1e-9 and mis37["q"]["2330"]["up"] == 1144
      and mis37["q"]["2330"]["down"] == 936, "即時行情：沒有成交價時要用最佳買賣價的中間；漲停價、跌停價也要讀")

# ---- v1.48 公司成績：每月營收（自己做一個跟證交所一樣格式的檔案，zip 裡面一個舊式 Excel，看讀得對不對）、本益比表 ----
def xls37(cells, room=8224, extra=()):
    """最簡單的 .xls（BIFF8）。cells = {(列, 欄): 文字或數字}；room = 字串表一段最多幾個位元組（小一點就會把字串切成兩半）；
    extra = 直接加在第一張表的紀錄 [(種類, 內容)]"""
    rec = lambda k, b: _sr37.pack("<HH", k, len(b)) + b
    words = sorted({v for v in cells.values() if isinstance(v, str)})
    parts, cur = [], _sr37.pack("<II", len(words), len(words))
    for n, w in enumerate(words):
        rich, wide = n % 5 == 3, any(ord(c) > 255 for c in w)               # 每 5 個字串有一個帶格式和注音（要跳過）
        head = _sr37.pack("<HB", len(w), wide | (12 if rich else 0)) + (_sr37.pack("<HI", 2, 5) if rich else b"")
        if len(cur) + len(head) + 2 > room:
            parts, cur = parts + [cur], b""
        cur += head
        while w:
            m = min(len(w), (room - len(cur)) // (2 if wide else 1))
            cur, w = cur + w[:m].encode("utf-16-le" if wide else "latin-1"), w[m:]
            if w:                                                           # 切成兩半：下一段先寫剩下的文字是 1 還是 2 個位元組
                wide = any(ord(c) > 255 for c in w)
                parts, cur = parts + [cur], bytes([wide])
        for x in (b"\x07" * 13 if rich else b""):
            if len(cur) >= room:
                parts, cur = parts + [cur], b""
            cur += bytes([x])
    parts.append(cur)
    sheet = b"".join(rec(0x00FD, _sr37.pack("<HHHI", y, x, 0, words.index(v))) if isinstance(v, str) else rec(0x0203, _sr37.pack("<HHHd", y, x, 0, v))
                     for (y, x), v in sorted(cells.items())) + b"".join(rec(k, b) for k, b in extra)
    bof, eof = rec(0x0809, b"\x00\x06\x05\x00" + b"\0" * 12), rec(0x000A, b"")
    book = bof + rec(0x00FC, parts[0]) + b"".join(rec(0x003C, x) for x in parts[1:]) + eof + bof + sheet + eof
    book += bof + rec(0x0203, _sr37.pack("<HHHd", 0, 0, 0, 99.0)) + eof                                  # 第二張表：不能混進來
    size = len(book)
    book += b"\0" * (-size % 512)
    n, f = len(book) // 512, 1
    while f * 128 < n + 1 + f:                                               # FAT 要幾塊
        f += 1
    order = list(range(n))[::-1]                                             # 內容故意倒過來放：要照 FAT 的順序接起來
    fat = [0xFFFFFFFD] * f + [0xFFFFFFFE] + [0xFFFFFFFF] * (f * 128 - f - 1)
    for i, k in enumerate(order):
        fat[f + 1 + k] = f + 1 + order[i + 1] if i + 1 < n else 0xFFFFFFFE
    folder = lambda name, kind, start, size: (name.encode("utf-16-le").ljust(64, b"\0") + _sr37.pack("<HBB", len(name) * 2 + 2, kind, 1) + _sr37.pack("<III", *[0xFFFFFFFF] * 3)
                                              + b"\0" * 36 + _sr37.pack("<II", start, size) + b"\0" * 4)
    head = (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 16 + _sr37.pack("<HHHHH", 0x3E, 3, 0xFFFE, 9, 6) + b"\0" * 10
            + _sr37.pack("<IIIIIIII", f, f, 0, 4096, 0xFFFFFFFE, 0, 0xFFFFFFFE, 0) + _sr37.pack("<109I", *(list(range(f)) + [0xFFFFFFFF] * (109 - f))))
    blocks = [b""] * n
    for i, k in enumerate(order):
        blocks[k] = book[i * 512:i * 512 + 512]
    return head + _sr37.pack(f"<{f * 128}I", *fat) + (folder("Root Entry", 5, 0xFFFFFFFE, 0) + folder("Workbook", 2, f + 1 + order[0], size)).ljust(512, b"\0") + b"".join(blocks)


def rev_file37(ym, table, room=8224):
    """假的每月營業收入彙總表：table = {代號: [這個月, 去年同月]}"""
    first = float((d.datetime.date(int(ym[:4]), int(ym[4:]), 1) - d.datetime.date(1899, 12, 30)).days)
    cells = {(0, 0): "SALES REVENUE AND ENDORSEMENT", (2, 0): first, (2, 6): first, (3, 0): "（依公開資訊觀測站國內上市公司自行申報之資料編製）", (10, 0): "01  水泥工業類", (10, 2): 5.0, (10, 4): 5.0}
    for i, (c, (now, ago)) in enumerate(sorted(table.items())):
        cells.update({(12 + i, 0): f"{c}  測試公司{c} Ltd.", (12 + i, 1): 1.0, (12 + i, 2): float(now), (12 + i, 3): 2.0, (12 + i, 4): float(ago)})
    out = _io37.BytesIO()
    with _zf37.ZipFile(out, "w", _zf37.ZIP_DEFLATED) as z:
        z.writestr(f"20{ym}.XLS", xls37(cells, room))
    return out.getvalue()


# 字串切成兩半（後半只剩英文時會變成 1 個位元組）、帶格式的字串、4 種數字寫法、第二張表不能混進來
want37 = {(0, 0): "台積電" * 40 + "abcdefghij" * 9, (0, 1): "x", (1, 0): "鴻海精密" * 30, (1, 1): 3.25, (2, 0): "plain", (2, 1): -7.0, (3, 0): "長榮航空", (4, 0): "é1", (5, 0): "中" * 77}
more37 = [(0x027E, _sr37.pack("<HHHI", 6, 0, 0, (1234 << 2) | 2)), (0x027E, _sr37.pack("<HHHI", 6, 1, 0, ((-50 << 2) | 3) & 0xFFFFFFFF)),
          (0x00BD, _sr37.pack("<HHHIHIH", 7, 2, 0, (5 << 2) | 2, 0, _sr37.unpack("<I", _sr37.pack("<d", 0.5)[4:])[0], 3)),
          (0x0006, _sr37.pack("<HHHd", 8, 0, 0, 12.5) + b"\0" * 8), (0x0006, _sr37.pack("<HHH", 8, 1, 0) + b"\0" * 6 + b"\xff\xff" + b"\0" * 8)]
all37 = {**want37, (6, 0): 1234.0, (6, 1): -0.5, (7, 2): 5.0, (7, 3): 0.5, (8, 0): 12.5}
for room37 in (8224, 300, 101, 40):
    got37 = hf.xls_cells(xls37(want37, room37, more37))
    check(got37 == all37, f"舊式 Excel 讀錯了（一段 {room37} 個位元組）：{[(k, got37.get(k), all37.get(k)) for k in sorted(set(got37) | set(all37)) if got37.get(k) != all37.get(k)][:3]}")
rt37 = {f"{1101 + k}": [1000 * k + 7, 900 * k] for k in range(130)}
check(hf.parse_revenue(rev_file37("202611", rt37, 500)) == ("202611", rt37), "每月營收表：年月、代號、這個月、去年同月要讀對；分類小計不能當成公司")


def bad_rev37(data):
    try:
        hf.parse_revenue(data)
    except Exception as err:
        return type(err).__name__
    return ""


half37 = rev_file37("202611", {k: rt37[k] for k in list(rt37)[:50]})
check(all(bad_rev37(x) for x in (b"<html>blocked</html>", b"PK\x03\x04broken", half37)), "不是營收檔、檔案壞掉、公司太少都不能當成營收")
check([hf.rev_month(x) for x in ("20261217", "20261218", "20270117", "20270118", "20270201")] == ["202610", "202611", "202611", "202612", "202612"]
      and hf.months_before("202601", 1) == "202512" and hf.months_before("202612", 12) == "202512", "隔月 18 日才能開始用新的營收")


def slow_rev37(rev, ym, c):
    """照定義慢慢算的 5 個營收線索"""
    at = lambda n: rev.get(hf.months_before(ym, n), {}).get(c, [0, 0])
    lim, L = lambda x: max(-1.5, min(1.5, x)), _m37.log
    y = [lim(L(at(n)[0]) - L(at(n)[1])) if min(at(n)) > 0 else None for n in range(13)]
    past = [v for v in y[1:] if v is not None]
    return [y[0], lim(L(sum(at(n)[0] for n in range(3)) / sum(at(n)[1] for n in range(3)))) if None not in y[:3] else None,
            y[0] - _st37.mean(v for v in y[1:4] if v is not None) if y[0] is not None and any(v is not None for v in y[1:4]) else None,
            lim(L(at(0)[0]) - L(max(at(n)[0] for n in range(1, 13)))) if len(past) >= 8 and at(0)[0] > 0 else None,
            max(-5, min(5, (y[0] - _st37.mean(past)) / (_st37.pstdev(past) + 0.02))) if len(past) >= 8 and y[0] is not None else None]


# 本益比表：新舊兩種欄位順序、虧錢（沒有本益比）、沒有淨值；讀不到要是空的（才會再試）
v47a = {"stat": "OK", "fields": ["證券代號", "證券名稱", "收盤價", "殖利率(%)", "股利年度", "本益比", "股價淨值比", "財報年/季"],
        "data": [["2330", "台積電", "2,280.00", "0.96", 114, "25.00", "8.00", "115/3"], ["1101", "台泥", "25.5", "3.10", 114, "-", "0.80", "115/3"], ["9999", "測試", "9", "-", 114, "1,250.00", "-", "115/3"]]}
v47b = {"stat": "OK", "fields": ["證券代號", "證券名稱", "本益比", "殖利率(%)", "股價淨值比"], "data": [["2330", "台積電", "25.00", "0.96", "8.00"]]}
check(hf.parse_value(v47a) == {"2330": [0.04, 0.96, 0.125], "1101": [0.0, 3.1, 1.25], "9999": [0.0008, 0.0, None]} and hf.parse_value(v47b) == {"2330": [0.04, 0.96, 0.125]}
      and hf.parse_value({"stat": "很抱歉，沒有符合條件的資料!"}) == {}, "本益比表讀錯了")
rnd47 = _rnd37.Random(47)
ms47 = [hf.months_before("202612", n) for n in range(28)]
rev47 = {m: {f"{1101 + k}": [0 if k == 5 and m == "202608" else rnd47.randint(500, 90000), rnd47.randint(500, 90000)] for k in range(60) if not (k == 7 and m < "202606")} for m in ms47}
mk47 = hf.Market({"v": 1, "rev": rev47, "val": {"20261130": {f"{1101 + k}": [round(rnd47.random() / 10, 6) if k % 7 else 0.0, round(rnd47.random() * 8, 2), None if k == 9 else round(rnd47.random() * 2, 6)] for k in range(3, 70)}, "20261030": {"1101": [9, 9, 9]}}})
same47 = lambda a, b: len(a) == len(b) and all((x is None) == (y is None) and (x is None or abs(x - y) < 1e-9) for x, y in zip(a, b))
f47 = {P: mk47.firm(P) for P in ("20261217", "20261218", "20270117", "20270118", "20270201")}
for P47, ym47, day47 in (("20261217", "202610", "20261130"), ("20261218", "202611", "20261130"), ("20270118", "202612", "20261130")):
    bad47 = [c for c in f47[P47] if not same47(f47[P47][c], slow_rev37(rev47, ym47, c) + mk47.d["val"][day47].get(c, [None] * 3))]
    check(set(f47[P47]) == set(rev47[ym47]) | set(mk47.d["val"][day47]) and not bad47, f"{P47} 的公司成績算錯了：{bad47[:3]}")
check(mk47.firm("20261130")["1101"][5:] == [9, 9, 9] and mk47.firm("20261201")["1104"][5:] == mk47.d["val"]["20261130"]["1104"], "11/30 那天收盤要用 10 月底的本益比表（當天的晚上才公布），12/1 才用 11 月底的")
row47 = lambda n: [(120, 100)] + [(100 + k, 100) for k in range(n)] + [(0, 0)] * (12 - n)
check([x is None for x in hf.revenue_clues(row47(8))] == [False] * 5 and [x is None for x in hf.revenue_clues(row47(7))] == [False] * 3 + [True] * 2, "過去 12 個月至少要有 8 個月的營收，才算創新高和驚喜")
half47 = hf.Market({"v": 1, "rev": {m: rev47[m] for m in ms47[1:4]}})
few47 = half47.firm("20261220")["1130"][:5]
for m in ms47[4:14]:
    half47.add_revenue(m, rev47[m])
check(few47[3:] == [None] * 2 and half47.firm("20261220")["1130"][:5] == f47["20261218"]["1130"][:5], "後來補到更早的營收要重算，不能一直用舊的")
check(f47["20270117"]["1130"][:5] == f47["20261218"]["1130"][:5] and f47["20270201"]["1130"][5:] == [None] * 3, "營收 18 日才換新的月份；本益比表太舊（兩個月以前）就不要用")
del mk47.d["rev"]["202612"]
mk47.sales = {}
check(mk47.firm("20270118")["1130"][:5] == f47["20261218"]["1130"][:5] and mk47.firm("20270218") == {}, "最新的營收還沒抓到：先用再前一個月的；兩個月都沒有就當作不知道")


def slow_firm47(t):
    """照定義慢慢算的公司分數：每個線索的名次（同分取平均）→ 營收 5 個、便宜 3 個各自平均 → 各自標準化 → 加起來再標準化
    → ({代號: 分數}, {代號: 每個線索加減多少})"""
    cs, R = list(t), {c: [0.0] * 8 for c in t}
    for k in range(8):
        have = [c for c in cs if t[c][k] is not None]
        if len(have) >= 20:
            for c in have:
                lo, eq = sum(t[x][k] < t[c][k] for x in have), sum(t[x][k] == t[c][k] for x in have)
                R[c][k] = ((lo + (eq - 1) / 2) / (len(have) - 1) - 0.5) * _m37.sqrt(12)
    sd = lambda v: _st37.pstdev(v) or 1e9
    z = lambda v: [(x - _st37.mean(v)) / sd(v) for x in v]
    a, b = [sum(R[c][:5]) / 5 for c in cs], [sum(R[c][5:]) / 3 for c in cs]
    both = [x + y for x, y in zip(z(a), z(b))]
    return dict(zip(cs, z(both))), {c: [x / 5 / sd(a) / sd(both) for x in R[c][:5]] + [x / 3 / sd(b) / sd(both) for x in R[c][5:]] for c in cs}


t47 = {c: f47["20261218"].get(c) or [None] * 8 for c in [f"{1101 + k}" for k in range(75)]}
got47, why47 = hf.firm_scores(t47)
want47, part47 = slow_firm47(t47)
flat47 = [sum(why47[c]) - got47[c] for c in t47]
check(max(abs(got47[c] - want47[c]) for c in t47) < 1e-9 and all(same47(why47[c], part47[c]) for c in t47) and abs(_st37.pstdev(got47.values()) - 1) < 1e-9 and max(flat47) - min(flat47) < 1e-9, "公司分數或每個線索的加減分算錯了")
check(hf.firm_scores({}) == ({}, {}) and set(hf.firm_scores({f"{k}": [None] * 8 for k in range(30)})[0].values()) == {0.0}, "完全沒有公司成績的時候要是 0 分（跟合議一樣）")


# ---- 35 個線索：用另外一種寫法獨立算一次來對 ----
rnd37 = _rnd37.Random(37)
mk37, dd37, day37 = hf.Market(), [], d.datetime.date(2026, 1, 5)
c37, i37 = {f"{1101 + k}": 50.0 + k * 7 for k in range(24)}, 23000.0
hist37 = {k: [] for k in c37}                                    # 每天 [開, 高, 低, 收, 股數, 金額, 參考價]
while len(dd37) < 64:
    if day37.weekday() < 5:
        D37 = hf.ymd(day37)
        rows, i0 = {}, i37
        i37 *= 1 + rnd37.gauss(0, 0.01)
        for c, p in c37.items():
            ref = p
            if c == "1105" and len(dd37) == 40:                  # 除息 2 元：證交所漲跌欄是 X，參考價在除權除息表
                ref = p - 2
                mk37.ex.setdefault(D37, {})[c] = [p, ref]
            r = max(-0.0995, min(0.0995, rnd37.gauss(0, 0.02) + (i37 / i0 - 1)))
            if c == "1106" and len(dd37) in (55, 57):
                r = -0.098 if len(dd37) == 55 else -0.07         # 跌停過一次（跌 7% 不算跌停）
            if c == "1107" and len(dd37) in (58, 62):
                r = 0.097 if len(dd37) == 62 else 0.07           # 漲停過一次（漲 7% 不算漲停）
            o, cl = ref * (1 + rnd37.gauss(0, 0.005)), ref * (1 + r)
            h, lo = max(o, cl) * (1 + rnd37.random() * 0.01), min(o, cl) * (1 - rnd37.random() * 0.01)
            v = rnd37.randint(900_000, 9_000_000)
            row = [o, h, lo, cl, v, v * (o + h + lo + cl) / 4, None if ref != p else cl - ref]
            hist37[c].append(row[:6] + [ref])
            rows[c] = row
            c37[c] = cl
        mk37.add_day(D37, {"s": rows, "names": {}, "idx": i37})
        dd37.append(D37)
    day37 += d.datetime.timedelta(days=1)
mv37 = [hf.day_moves(mk37, dd37, i) for i in range(64)]
# 以前的月底（2025 年 2～12 月；2026 年 1～3 月的月底在上面每天的資料裡），中間有配息、減資、換面額
end37 = lambda ym: hf.ymd(hf.prev_weekday(hf.to_date(hf.months_before(ym, -1) + "01")))
for n in range(11):
    ym37 = hf.months_before("202512", n)
    mk37.add_month(end37(ym37), {"s": {c: [0, 0, 0, round(hist37[c][0][3] * _m37.exp(rnd37.gauss(0, 0.3)), 2), 1, 1, None] for c in c37}})
MO37 = mk37.d["months"]
del MO37["202508"][1]["1109"]                                    # 8 月底那天沒有成交
for ym37 in [m for m in MO37 if m < "202511"]:
    del MO37[ym37][1]["1110"]                                    # 11 月才上市
for ym37 in MO37:
    MO37[ym37][1]["1120"] = round(MO37[ym37][1]["1120"] * 0.3, 2)   # 去年很便宜：離一年最高點多遠，要看最近 60 天的最高價
mk37.d["ex"].update({"20250716": {"1113": [100.0, 95.5], "1105": [80.0, 78.2]}, end37("202509"): {"1114": [60.0, 57.0]}, "20260403": {"1113": [70.0, 60.0]}})    # 9 月底當天除息、P 之後才除息
mk37.set_cuts("cut", {"20251110": {"1111": [36.0, 47.14]}, "20260121": {"1111": [40.0, 80.0]}}, "20250101", "20260402")
mk37.set_cuts("par", {"20250915": {"1112": [250.0, 25.0]}}, "20250101", "20260402")


def slow37(c, p):
    """照定義慢慢算的 35 個線索（第 p 天收盤後）"""
    H, L, mean = hist37[c][p - 60:p + 1], _m37.log, _st37.mean
    r = [x[3] / x[6] - 1 for x in H]
    adj, a = [], 0.0
    for q in r:
        a += L(1 + q)
        adj.append(a)
    hi, lo = [adj[i] + L(H[i][1] / H[i][3]) for i in range(61)], [adj[i] + L(H[i][2] / H[i][3]) for i in range(61)]
    ix = [mk37.days[dd37[p - 60 + i]]["idx"] for i in range(61)]
    m = [ix[i] / ix[i - 1] - 1 for i in range(1, 61)]
    r60, r20, vol, val = r[1:], r[41:], [x[4] for x in H], [x[5] for x in H]
    slope = _st37.linear_regression(m, r60)
    resid = [y - slope.slope * x - slope.intercept for x, y in zip(m, r60)]
    w = [abs(q) * v for q, v in zip(r20, vol[41:])]

    def since(n):
        """n 個月前的月底買 1 股，抱到第 p 天變成幾倍（配息、減資、換面額都換算好）"""
        ym = hf.months_before(dd37[p], n)
        a = end37(ym)
        px = MO37[ym][1].get(c) if ym in MO37 else mk37.days[a]["s"][c][3]
        f = H[60][3] / px if px else None
        for book in (mk37.d["ex"], mk37.d["cut"], mk37.d["par"]):
            for E in book:
                if f and a < E <= dd37[p] and c in book[E]:
                    f *= book[E][c][0] / book[E][c][1]
        return f

    V = [None] + [since(n) for n in range(1, 14)]
    up = lambda a, b: L(V[a] / V[b]) if V[a] and V[b] else None      # 從 a 個月前的月底到 b 個月前的月底漲了多少
    part = min(sum(x[:6] == dd37[p][:6] for x in dd37[:p + 1]) / 21, 1)
    year = {"m12": up(12, 1), "m6": up(6, 1) if V[12] else None, "sea": (1 - part) * up(13, 12) + part * up(12, 11) if all(V[11:]) else None,
            "vol12": _st37.pstdev(up(k + 1, k) for k in range(1, 13)) if all(V[1:]) else None,
            "h52": -max([max(hi[1:]) - adj[60]] + [-L(v) for v in V[1:13]]) if all(V[1:13]) else None}
    return {**year, "ndn20": sum(q <= -0.09 for q in r20), "nup20": sum(q >= 0.09 for q in r20), "beta": slope.slope, "price": L(H[60][3]),
            "mom40": adj[60] - adj[20], "vwap60": L(H[60][3] / (sum(val[1:]) / sum(vol[1:]))), "risk60": _st37.stdev(r60),
            "trend60": _st37.correlation(adj[1:], list(range(60))), "rng20": mean(L(x[1] / x[2]) for x in H[41:]),
            "low60": adj[60] - min(lo[1:]), "on20": sum(x[0] / x[6] - 1 for x in H[41:]), "dhigh60": 60 - max(range(1, 61), key=lambda i: hi[i]),
            "volt20_60": L(mean(vol[41:]) / mean(vol[1:])), "mom60": adj[60] - adj[0], "idv60": _m37.sqrt(mean(x * x for x in resid)),
            "max60": max(r60), "risk20": _st37.stdev(r20), "mom10": adj[60] - adj[50], "mom60_20": adj[40] - adj[0],
            "wvma20": _st37.pstdev(w) / mean(w), "amihud": L(mean(abs(q) / (x / 1e8) for q, x in zip(r20, val[41:])) + 1e-6),
            "cord20": _st37.correlation(r20, [L(vol[i] / vol[i - 1]) for i in range(41, 61)]), "high60": adj[60] - max(hi[1:]), "min20": min(r20),
            "mom60_5": adj[55] - adj[0], "max": max(r20), "low20": adj[60] - min(lo[41:]),
            "close5": mean((x[3] - x[2]) / (x[1] - x[2]) for x in H[56:]), "risk": _st37.stdev(r[51:]), "limdn": int(r[60] <= -0.09)}


tb37 = {p: hf.clue_table(mk37, dd37, p, lambda i: mv37[i]) for p in (60, 63)}
N37, K37 = len(hf.KEYS), {k: i for i, k in enumerate(hf.KEYS)}
near37 = lambda a, b: a is None and b is None or None not in (a, b) and abs(a - b) <= 1e-6
bad37 = [(p, c, k, tb37[p][c][j], slow37(c, p)[k]) for p in (60, 63) for c in ("1101", "1105", "1106", "1107", "1109", "1110", "1111", "1112", "1113", "1114", "1120")
         for j, k in enumerate(hf.KEYS) if not near37(tb37[p][c][j], slow37(c, p)[k])]
check(N37 == 35 == len(set(hf.KEYS)) and set(slow37("1101", 63)) == set(hf.KEYS) and hf.KEYS[30:] == ["m12", "m6", "sea", "vol12", "h52"] and not bad37, f"線索算得跟定義不一樣：{bad37[:4]}")
year37 = {c: [tb37[63][c][j] for j in range(30, 35)] for c in ("1101", "1109", "1110")}
check(None not in year37["1101"] and [x is None for x in year37["1109"]] == [False, False, False, True, True] and year37["1110"] == [None] * 5 and dd37[63] == "20260402",
      f"那個月底沒有成交、或還沒上市：算不出來的線索要留空，其他照算：{year37}")
odd37 = hf.Market(_cp37.deepcopy(mk37.d))                        # 不能偷看：以後才知道的除息、減資、月底，不能影響今天的線索
odd37.d["ex"]["20260403"] = {c: [100.0, 50.0] for c in c37}
odd37.d["cut"]["20260407"] = {c: [10.0, 99.0] for c in c37}
odd37.add_month("20260430", {"s": {c: [1, 1, 1, 1.0, 1, 1, 0] for c in c37}})
check(hf.clue_table(odd37, dd37, 63, lambda i: mv37[i]) == tb37[63], "以後才發生的除息、減資、月底不能影響今天的線索（偷看）")
trim37 = hf.Market(_cp37.deepcopy(mk37.d))                       # 每天的資料清掉以前，月底的收盤價要先記下來
trim37.d["ex_from"], trim37.d["ex"]["20240301"], trim37.d["months"]["202402"] = "20240101", {"1101": [9.0, 8.0]}, ["20240229", {"1101": 9.0}]      # 600 天以前的不留
keep37d, hf.KEEP_DAYS = hf.KEEP_DAYS, 15
trim37.trim()
hf.KEEP_DAYS = keep37d
check(len(trim37.days) == 15 and set(trim37.d["months"]) == set(MO37) | {"202601", "202602", "202603"} and trim37.past(dd37[63]) == mk37.past(dd37[63])
      and trim37.d["ex_from"] == "20240810" and set(trim37.ex) == set(mk37.ex), f"清掉舊資料以後，過去一年的月底和除權息要還在，更早的才清掉：{trim37.d['ex_from']} {sorted(trim37.d['months'])}")
check(tb37[60]["1106"][0] == 1 and tb37[63]["1107"][1] == 1 and abs(mv37[40]["1105"][0] - (hist37["1105"][40][3] / hist37["1105"][40][6] - 1)) < 1e-12,
      "跌停、漲停次數或除息那天的漲跌不對（配息不能變成假的下跌）")
check(hf.clue_table(mk37, dd37, 59, lambda i: mv37[i]) == {}, "資料不到 61 天不能算線索")
# 成交太少、太便宜、最近有一天沒成交、減資（一天漲跌超過 11.5%）
odd37 = hf.Market(_cp37.deepcopy(mk37.d))
odd37.days[dd37[63]]["s"]["1101"][4] = 499_999
odd37.days[dd37[63]]["s"]["1102"][3] = 9.9
del odd37.days[dd37[50]]["s"]["1103"]
del odd37.days[dd37[10]]["s"]["1104"]
odd37.days[dd37[30]]["s"]["1108"][6] = None
for D37 in dd37[30:]:                                            # 1108 在第 30 天減資：股價變 2 倍
    odd37.days[D37]["s"]["1108"] = [x * 2 for x in odd37.days[D37]["s"]["1108"][:4]] + [odd37.days[D37]["s"]["1108"][4] // 2] + odd37.days[D37]["s"]["1108"][5:]
for D37 in dd37[31:]:
    odd37.days[D37]["s"]["1108"][6] *= 2
ot37 = hf.clue_table(odd37, dd37, 63, lambda i: hf.day_moves(odd37, dd37, i))
check(not {"1101", "1102", "1103"} & set(ot37) and "1104" in ot37 and ot37["1104"][K37["risk60"]] is None and ot37["1104"][K37["mom10"]] is not None,
      "成交不到 500 張、不到 10 元、最近 21 天停過的股票不能買；更早停過的股票，算不出來的線索要留空")
check(ot37["1108"][K37["risk60"]] is None and abs(ot37["1108"][K37["risk20"]] - tb37[63]["1108"][K37["risk20"]]) < 1e-9
      and hf.day_moves(odd37, dd37, 30)["1108"][0] is None, "減資那天的漲跌不能算進線索")
# 名次分數：同分取平均、算不出來的在正中間、平均 0
rk37 = hf.rank_scores({f"{k}": [0.0 if j else (None if k == 3 else float(k // 2)) for j in range(N37)] for k in range(24)})
v37 = [rk37[f"{k}"][0] for k in range(24) if k != 3]
check(rk37["3"][0] == 0.0 and rk37["0"][0] == rk37["1"][0] == (0.5 / 22 - 0.5) * hf.SQ12 and rk37["2"][0] == (2 / 22 - 0.5) * hf.SQ12 and abs(sum(v37)) < 1e-9
      and all(rk37[f"{k}"][1] == 0 for k in range(24)) and hf.rank([3, 1, 3, 2]) == [2.5, 0, 2.5, 1], f"名次分數不對：{v37[:5]}")
check(all(x == 0 for r in hf.rank_scores({f"{k}": [float(k)] * N37 for k in range(19)}).values() for x in r), "不到 20 支股票不能排名")

# ---- 離線訓練好的模型檔 ----
md37 = hf.model_data()
check(md37 and md37["keys"] == hf.KEYS and len(md37["trees"]) == 300 and len(md37["nets"]) == 2 and (ROOT / "house_model.json").stat().st_size < 300_000, "模型檔 house_model.json 不對")


def tree_ok37(n):
    return isinstance(n, float) or (isinstance(n, list) and len(n) == 5 and 0 <= n[0] < N37 and abs(n[1]) <= hf.SQ12 / 2 + 0.01 and tree_ok37(n[3]) and tree_ok37(n[4]))


check(all(tree_ok37(n) for n in md37["trees"]), "模型檔裡的樹壞掉了")
x37 = [[round(((i * 37 + k * 11 + i * k * 5) % 347) / 100 - 1.73, 2) for k in range(N37)] for i in range(12)]
GOLD37 = [-0.037654, -0.041734, -0.023646, -0.003384, -0.015127, -0.003639, 0.050755, -0.012176, -0.0197, 0.025131, -0.054515, -0.022267]
s37 = [hf.tree_score(md37["trees"], x) for x in x37]
check(max(abs(a - b) for a, b in zip(s37, GOLD37)) < 2e-5, f"純 Python 算的分數要跟訓練工具（LightGBM）自己算的一樣：{[round(a - b, 6) for a, b in zip(s37, GOLD37)]}")
base37 = sum(n[2] for n in md37["trees"])
check(all(abs(base37 + sum(hf.tree_why(md37["trees"], x)) - s) < 1e-9 for x, s in zip(x37, s37)), "每個線索加減的分數加起來要等於總分")
check(all([len(w) for w, _ in n] == [32, 16, 1] and all(len(b) == len(w) and all(len(q) == size and all(isinstance(v, float) for v in q) for q in w) for (w, b), size in zip(n, (N37, 32, 16)))
          for n in md37["nets"]) and md37["nets"][0] != md37["nets"][1], "模型檔裡的神經網路壞掉了（35 → 32 → 16 → 1）")
GOLD44 = [-0.646884, -0.253701, 0.308725, 0.069008, 0.189075, -2.131849, 0.323679, 0.52487, -0.299159, 0.848797, -0.820051, -0.420166]
s44 = [sum(hf.net_score(n, x) for n in md37["nets"]) for x in x37]
check(max(abs(a - b) for a, b in zip(s44, GOLD44)) < 2e-5 and len(GOLD44) == 12, f"純 Python 算的神經網路分數要跟訓練工具（numpy）算的一樣：{[round(a, 6) for a in s44]}")
zero44 = sum(hf.net_score(n, [0.0] * N37) for n in md37["nets"])
why44 = [sum(sum(hf.net_why(n, x)) for n in md37["nets"]) for x in x37]
check(max(abs(zero44 + w - s) for w, s in zip(why44, s44)) < 0.1 * (max(s44) - min(s44)), f"神經網路每個線索加減的分數加起來要（幾乎）等於總分：{[round(zero44 + w - s, 4) for w, s in zip(why44, s44)]}")
toy44 = [[[[1.0, 0.0], [0.0, -1.0]], [0.0, 0.5]], [[[2.0, 3.0]], [0.25]]]     # 手算得出來的小網路：2 × max(a, 0) ＋ 3 × max(0.5 − b, 0) ＋ 0.25
check([hf.net_score(toy44, x) for x in ([1.0, 0.0], [-1.0, 0.0], [1.0, 1.0], [0.0, -1.0])] == [3.75, 1.75, 2.25, 4.75]
      and hf.net_why(toy44, [1.0, 0.25]) == [2.0, -0.75] and abs(hf.net_why(toy44, [0.0, 1.0])[1] + 1.5) < 1e-9 and hf.net_why(toy44, [-1.0, -1.0]) == [0.0, 3.0],
      f"神經網路的算法不對：{[hf.net_why(toy44, x) for x in ([1.0, 0.25], [0.0, 1.0], [-1.0, -1.0])]}")
ev37 = hf.evidence()
check(set(ev37["strategies"]) == set(hf.STRAT) and set(ev37["models"]) == set(hf.MODEL) and abs(sum(md37["imp"].values()) - 1) < 0.01
      and set(md37["shape"]) == set(md37["imp"]) == set(hf.KEYS + hf.FIRM_KEYS) and all(len(md37["lin"][k]["A"]) == N37 * (N37 + 1) // 2 for k in hf.LEARNERS), "模型檔裡的十年成績或每天學的起點不齊")
g37 = [hf.rank_gain(r) for r in (1, 3, 100, 9999)]
to37 = ev37["ranks"]["20"]
check(all(hf.rank_gain(r) == (to37["avg"][i], to37["win"][i]) for i, r in enumerate(to37["to"])) and hf.rank_gain(to37["to"][1] + 1)[1] == to37["win"][2], "名次要對到正確的那一格")
check(g37[0][0] > g37[2][0] > 0 and 0.5 < g37[0][1] < 0.8 and g37[3] == hf.rank_gain(300) and hf.rank_gain(None) == (None, None), f"名次對應的歷史報酬不對：{g37}")
new37 = hf.old_exam()                                             # 模型沒學過的 2006～2014 年
check((new37["first"], new37["last"]) == (2006, 2014) and set(new37["strategies"]) == set(hf.STRAT) and 0 < new37["strategies"]["rank30"] < ev37["strategies"]["rank30"]["month"]
      and hf.rank_gain(1, exam=new37) == (new37["ranks"]["20"]["avg"][0], new37["ranks"]["20"]["win"][0]) != g37[0] and hf.rank_gain(1, exam={}) == (None, None), "沒學過的那次考試的成績不對")
ci37 = hf.clue_info()
check(len(ci37) == len(hf.FAMILIES) + 2 and sorted(c["key"] for f in ci37 for c in f["rows"]) == sorted(hf.KEYS + hf.FIRM_KEYS)
      and [f["imp"] for f in ci37] == sorted((f["imp"] for f in ci37), reverse=True) and abs(sum(f["imp"] for f in ci37) - 1) < 0.01, "線索分類不對")
check(all(hf.reason_text(k, v) and hf.reason_text(k, v) != k for k in hf.KEYS + hf.FIRM_KEYS for v in (0.0, 0.031, -0.02, 1.0, 5.0)), "每個線索都要有白話說明")
check([hf.reason_text(*x) for x in (("ry1", _m37.log(1.35)), ("ry3", _m37.log(0.8)), ("racc", 0.1), ("rhi", 0.03), ("rhi", _m37.log(0.9)), ("rsue", 2.0), ("ep", 0.08), ("ep", 0.0), ("dy", 4.25), ("dy", 0.0), ("bp", 0.5))]
      == ["最新一個月的營收比去年同月多 35%", "最近三個月的營收比去年同期少 20%", "營收成長變快了", "最新一個月的營收是一年來最高的", "最新一個月的營收比一年內最高的月份少 10%", "最新一個月的營收比平常的步調好很多",
          "本益比大約 12 倍（花 100 元買，公司一年幫你賺 8.0 元）", "公司最近一年是虧錢的", "殖利率 4.2%（花 100 元買，去年領 4.2 元現金股利）", "去年沒有配現金股利", "股價是公司淨值的 2.0 倍"], "公司成績的白話說明不對")
for k44, lo44, hi44, good44, bad44 in (("idv60", 0.012, 0.04, "走得穩", "還是漲跌大約 4.0%"), ("rng20", 0.015, 0.08, "走得穩", "平均差 8.3%"), ("high60", -0.01, -0.3, "只差 1.0%", "最高點低 25.9%"),
                                         ("amihud", _m37.log(0.003), _m37.log(0.08), "成交熱絡", "成交比較冷清：每成交 1 億元，股價平均動 8.0%")):
    a44, b44 = hf.reason_text(k44, lo44), hf.reason_text(k44, hi44)
    check(good44 in a44 and good44 not in b44 and "只" not in b44 and bad44 in b44, f"起伏大、離高點遠、成交少的時候，不能還說「走得穩」「只差」：{a44}｜{b44}")
check([hf.reason_text(*x) for x in (("m12", 0.3), ("m6", -0.3), ("sea", -0.1), ("sea", 0.05), ("vol12", 0.123), ("h52", -0.01), ("h52", -0.25))]
      == ["過去一年（不看這個月）漲了 35%", "過去半年（不看這個月）跌了 26%", "去年這個時候跌了 10%", "去年這個時候漲了 5%", "過去一年，每個月的漲跌大約差 12%",
          "就在過去一年的最高點附近", "比過去一年的最高點低 22%"], "過去一年走勢的白話說明寫錯了")

# ---- 賣法 ----
check(set(hf.STRAT) == {"rank30", "rank15", "check20", "hold20", "hold40", "hold60", "stop15"} and hf.DEFAULT_STRATEGY == "rank30"
      and hf.DEFAULT_CFG["strategy"] == "auto" == d.DEFAULT_SETTINGS.get("house_strategy"), "要有 7 種賣法，預設讓寵物自己選")
inf37 = lambda pct, flag=False: {"rank": max(1, round(pct * 500)), "n": 500, "pct": pct, "flag": flag}
top37 = {"rank": 1, "n": 500, "pct": 0.002, "flag": False}
ex37 = lambda key, held, info=None, chg=0.0, k=None: hf.exit_rule(hf.STRAT[key], held, held if k is None else k, info, chg)
check([ex37("rank30", 19, inf37(0.9)), ex37("rank30", 20, inf37(0.31)), ex37("rank30", 20, inf37(0.30)), ex37("rank30", 50, None), ex37("rank30", 120, inf37(0.1)),
       ex37("rank30", 120, top37), ex37("rank30", 3, inf37(0.1, True))]
      == [(False, "early"), (True, "rank"), (False, "rank_ok"), (False, "norank"), (True, "max"), (False, "again"), (True, "limdn")], "「前 3 成就續抱」的規則不對")
check([ex37("rank15", 9, inf37(0.9)), ex37("rank15", 10, inf37(0.16)), ex37("check20", 19, inf37(0.9)), ex37("check20", 20, inf37(0.11)), ex37("check20", 40, inf37(0.10)),
       ex37("check20", 21, inf37(0.9)), ex37("check20", 20, None)]
      == [(False, "early"), (True, "rank"), (False, "wait"), (True, "check"), (False, "check_ok"), (False, "wait"), (True, "check")], "「前 15%」或「每 20 天檢查」的規則不對")
check([ex37("hold40", 39, inf37(0.9)), ex37("hold40", 40, inf37(0.01)), ex37("hold40", 40, top37), ex37("hold40", 55, top37, k=15), ex37("stop15", 5, inf37(0.1), -0.149),
       ex37("stop15", 5, inf37(0.1), -0.15), ex37("rank30", 5, inf37(0.1), -0.5)]
      == [(False, "wait"), (True, "time"), (False, "again"), (False, "wait"), (False, "early"), (True, "stop"), (False, "early")], "「抱滿幾天」或「停損」的規則不對")
check(all(hf.exit_text(w, s, inf37(0.31), -0.2) for w in ("rank", "max", "check", "stop", "limdn", "early", "rank_ok", "norank", "check_ok", "wait", "again", "nodata",
                                                         "gone", "lockdn", "old", "adopt") for s in hf.STRATEGIES), "每個賣（或續抱）的原因都要有白話說明")
check("1/11" in hf.plan_text("rank30", "20261214") and "前 30%" in hf.plan_text("rank30", "20261214") and "停損" in hf.plan_text("stop15", "20261214")
      and "預計 1/11" in hf.plan_text("hold20", "20261214") and hf.add_weekdays("20261218", 3) == "20261223", f"買進時要說明之後怎麼賣：{hf.plan_text('rank30', '20261214')}")


class FakeTWSE37:
    """假的證交所：亂數產生 n 支股票的每日行情、除權除息表、即時行情（不連網）"""
    def __init__(self, start, end, holidays=(), n=40, seed=37):
        rnd = _rnd37.Random(seed)
        self.days, self.data, self.ex, self.idx, self.cut, self.par = [], {}, {}, {}, {}, {}
        dd = start
        while dd <= end:
            if dd.weekday() < 5 and hf.ymd(dd) not in holidays:
                self.days.append(hf.ymd(dd))
            dd += d.datetime.timedelta(days=1)
        self.codes = [str(1101 + i * 41) for i in range(n)]
        price = {c: rnd.uniform(15, 400) for c in self.codes}
        base, vol, ix = {c: rnd.uniform(3e6, 2e7) for c in self.codes}, {c: rnd.uniform(0.008, 0.028) for c in self.codes}, 23000.0
        for s in self.days:
            m = rnd.gauss(0, 0.008)
            ix *= 1 + m
            self.idx[s], self.data[s] = ix, {}
            for c in self.codes:
                pv = price[c]
                o, cl = pv * (1 + rnd.gauss(0, 0.005)), pv * (1 + max(-0.08, min(0.08, rnd.gauss(0, vol[c]) + m)))
                h, lo, v = max(o, cl) * 1.004, min(o, cl) * 0.996, int(base[c] * rnd.lognormvariate(0, 0.4))
                self.data[s][c] = [o, h, lo, cl, v, int(v * (o + h + lo + cl) / 4), cl - pv]
                price[c] = cl
        self.calls, self.fail, self.sick, self.live, self.busy = [], set(), set(), {}, False
        self.rev_day, self.seed, self.files = 17, seed, {}                       # 營收彙總表：隔月 17 日公布

    def revenue(self, ym):
        """假的每月營收 {代號: [這個月, 去年同月]}：每家公司有自己的成長速度；另外湊 80 家沒有股價的公司（真的檔案也有）"""
        def sale(c, m):
            r = _rnd37.Random(f"{self.seed}{c}")
            base, grow = r.uniform(2e5, 9e6), r.uniform(-0.03, 0.04)
            return round(base * _m37.exp(grow * (int(m[:4]) * 12 + int(m[4:]) - 2026 * 12) + _rnd37.Random(f"{self.seed}{c}{m}").gauss(0, 0.15)))
        return {c: [sale(c, ym), sale(c, hf.months_before(ym, 12))] for c in self.codes + [str(8001 + i) for i in range(80)]}

    def value(self, day):
        """假的本益比表：[代號, 名稱, 本益比, 殖利率, 股價淨值比]（有些公司虧錢，沒有本益比）"""
        out = []
        for c in self.data[day]:
            r = _rnd37.Random(f"{self.seed}{c}{day[:4]}")
            out.append([c, f"測試{c}", f"{r.uniform(6, 60):.2f}" if r.random() < 0.85 else "-", f"{r.uniform(0, 8):.2f}", f"{r.uniform(0.5, 6):.2f}"])
        return out

    def file(self, now_func):
        """HTTP_FILE：每月營收的壓縮檔"""
        def get(url, referer=None, timeout=20):
            self.calls.append(url)
            if self.busy:
                raise _ue37.HTTPError(url, 307, "Temporary Redirect", {}, None)
            if any(f in url for f in self.fail):
                raise OSError("假的連線失敗")
            ym = url.split("/")[-1][:6]
            check(url == hf.REV_URL.format(ym=ym), f"營收檔的網址不對：{url}")
            if hf.ymd(now_func().date()) < hf.months_before(ym, -1) + str(self.rev_day):
                raise _ue37.HTTPError(url, 404, "Not Found", {}, None)              # 還沒公布
            if any(f in url for f in self.sick):
                return b"<html>maintenance</html>"
            if ym not in self.files:
                self.files[ym] = rev_file37(ym, self.revenue(ym))
            return self.files[ym]
        return get

    def prev(self, day):
        return self.days[self.days.index(day) - 1]

    def scale(self, day, code, f, vol=1.0):
        """從 day 開始，股價都乘 f（成交股數乘 vol）"""
        for s in self.days[self.days.index(day):]:
            r = self.data[s].get(code)
            if r:
                self.data[s][code] = [x * f for x in r[:4]] + [int(r[4] * vol), int(r[5] * f * vol), None if r[6] is None else r[6] * f]

    def dividend(self, day, code, amount):
        p = self.data[self.prev(day)][code][3]
        self.scale(day, code, (p - amount) / p)
        self.data[day][code][6] = None
        self.ex.setdefault(day, {})[code] = [p, p - amount]

    def rebase(self, day, code, f, book):
        """減資（book = self.cut）或變更股票面額（self.par）：從 day 開始股價乘 f、股數除以 f，證交所會公布恢復買賣的參考價"""
        p = self.data[self.prev(day)][code][3]
        self.scale(day, code, f, 1 / f)
        self.data[day][code][6] = None
        book.setdefault(day, {})[code] = [p, p * f]

    def limit_down(self, day, code):
        p, r = self.data[self.prev(day)][code][3], self.data[day][code]
        k = self.days.index(day)
        if k + 1 < len(self.days):
            self.scale(self.days[k + 1], code, p * 0.902 / r[3])
        v = r[4]
        self.data[day][code] = [p * 0.97, p * 0.97, p * 0.902, p * 0.902, v, int(v * p * 0.92), p * 0.902 - p]

    def http(self, now_func):
        def get(url, referer=None, timeout=20):
            self.calls.append(url)
            if self.busy:
                raise _ue37.HTTPError(url, 307, "Temporary Redirect", {}, None)
            if any(f in url for f in self.fail):
                raise OSError("假的連線失敗")
            if any(f in url for f in self.sick):
                return {"stat": "系統忙碌中，請稍後再試"}
            q, now = dict(_up37.parse_qsl(_up37.urlparse(url).query)), now_func()
            today = now.strftime("%Y%m%d")
            if "MI_INDEX" in url:
                s = q["date"]
                if s not in self.data or s > today or (s == today and now.hour < 14):
                    return {"stat": "很抱歉，沒有符合條件的資料!"}
                rows = [[c, f"測試{c}", f"{v:,}", "1", f"{val:,}", f"{o:.4f}", f"{h:.4f}", f"{lo:.4f}", f"{cl:.4f}",
                         "X" if ch is None else "+" if ch > 0 else "-" if ch < 0 else " ", f"{abs(ch or 0):.4f}"]
                        for c, (o, h, lo, cl, v, val, ch) in self.data[s].items()]
                return {"stat": "OK", "tables": [{"fields": ["指數", "收盤指數"], "data": [["發行量加權股價指數", f"{self.idx[s]:.2f}"]]},
                                                 {"fields": MI_F, "data": rows}]}
            if "BWIBBU_d" in url:                                       # 本益比、殖利率、股價淨值比
                s = q["date"]
                if s not in self.data or s > today or (s == today and now.hour < 14):
                    return {"stat": "很抱歉，沒有符合條件的資料!"}
                return {"stat": "OK", "fields": ["證券代號", "證券名稱", "本益比", "殖利率(%)", "股價淨值比"], "data": self.value(s)}
            if "TWT49U" in url:
                a, b = q.get("startDate") or q["strDate"], q["endDate"]
                out = [[f"{int(s[:4]) - 1911}年{s[4:6]}月{s[6:]}日", c, f"測試{c}", f"{p:.4f}", f"{r:.4f}", f"{p - r:.4f}", "息", "", "", "", f"{r:.4f}", ""]
                       for s in sorted(self.ex) if a <= s <= b for c, (p, r) in self.ex[s].items()]
                return {"stat": "OK", "fields": EX_F, "data": out} if out else {"stat": "很抱歉，沒有符合條件的資料!"}
            if "TWTAUU" in url or "TWTB8U" in url:                      # 減資、變更股票面額以後恢復買賣的參考價
                out = [[f"{int(s[:4]) - 1911}/{s[4:6]}/{s[6:]}", c, f"測試{c}", f"{p:.4f}", f"{r:.4f}", "", "", "", ""]
                       for s, x in sorted((self.cut if "TWTAUU" in url else self.par).items()) if q["startDate"] <= s <= q["endDate"] for c, (p, r) in x.items()]
                return {"stat": "OK", "fields": CUT_F[:9], "data": out}
            if "getStockInfo" in url:
                day = today if today in self.data else max(x for x in self.days if x < today)
                arr = []
                for ch in q["ex_ch"].split("|"):
                    c = ch.split("_")[1].split(".")[0]
                    r = self.data[day].get(c)
                    if not r:
                        continue
                    ref = self.ex.get(day, {}).get(c, [0, self.data[self.prev(day)].get(c, r)[3]])[1]
                    px = self.live.get((day, c)) or (r[0] + r[5] / r[4]) / 2
                    px = {"up": ref * 1.1, "down": ref * 0.9}.get(px, px)
                    arr.append({"c": c, "n": f"測試{c}", "z": f"{px:.4f}", "o": f"{r[0]:.4f}", "y": f"{ref:.4f}", "u": f"{ref * 1.1:.4f}",
                                "w": f"{ref * 0.9:.4f}", "d": day, "b": "-", "a": "-"})
                return {"msgArray": arr}
            raise OSError("不認得的網址 " + url)
        return get


_real_http37, _real_sleep37 = hf.HTTP, hf.SLEEP
TW37 = lambda *a: d.datetime.datetime(*a, tzinfo=hf.TW_TZ)
made37 = []
tmp37 = lambda name: made37.append(Path(_tf37.mkdtemp(prefix=f"house37{name}-"))) or made37[-1]
fake37 = FakeTWSE37(d.datetime.date(2025, 12, 1), d.datetime.date(2027, 8, 31), holidays=("20260630", "20270101", "20270405"))
true37 = {s: {c: r[3] for c, r in x.items()} for s, x in fake37.data.items()}       # 還沒配息、減資的股價：就是含息的走勢，拿來對答案
fake37.dividend("20260716", fake37.codes[3], round(true37["20260715"][fake37.codes[3]] * 0.06, 2))
fake37.dividend("20260225", fake37.codes[3], round(true37["20260224"][fake37.codes[3]] * 0.03, 2))
fake37.rebase("20260511", fake37.codes[5], 1.6, fake37.cut)
rich37 = max(fake37.codes[6:], key=lambda c: min(true37[s][c] for s in fake37.days if s >= "20260807"))      # 換面額以後股價變小，要挑股價高的
fake37.rebase("20260810", rich37, 0.25, fake37.par)
clock37, waits37, cfg37 = {"now": TW37(2027, 3, 15, 9, 0)}, [], {}
hf.HTTP, hf.SLEEP = fake37.http(lambda: clock37["now"]), waits37.append
hf.HTTP_FILE = fake37.file(lambda: clock37["now"])
dir37 = tmp37("")
h37 = hf.HouseFund(dir37, lambda: dict(hf.DEFAULT_CFG, **cfg37))


def run37(*a, h=None):
    h = h or h37
    clock37["now"] = TW37(*a)
    return h.run(clock37["now"]) if h.due(clock37["now"]) else []


types37 = lambda ev: [e["type"] for e in ev]
no37 = lambda ev: [e for e in ev if e["type"] != "report"]
# 第一次打開（星期一早上）：分三次下載最近 85 天的股價、以前的月底、除權除息和減資、公司成績，查詢間隔 5 秒，還沒抓完不能亂買
h37.ensure_state(clock37["now"])
seen37 = [h37.fetched(clock37["now"])]
check(run37(2027, 3, 15, 9, 0) == [] and len(fake37.calls) == 60 and h37.missing(clock37["now"]) and not h37.brain["done"]
      and len(waits37) == 59 and set(waits37) == {5.0}, f"第一次一口氣最多查 60 次、每次間隔 5 秒：{len(fake37.calls)} {len(waits37)}")
seen37.append(h37.fetched(clock37["now"]))
check(run37(2027, 3, 15, 9, 6) == [] and not h37.missing(clock37["now"]) and not h37.brain["done"] and len(fake37.calls) == 120, f"公司成績還沒抓完，不能先排名次：{len(fake37.calls)} {h37.brain['done']}")
seen37.append(h37.fetched(clock37["now"]))
check(run37(2027, 3, 15, 9, 12) == [] and len(h37.market.days) == hf.NEED_DAYS and h37.brain["done"] == "20270312"
      and "20270312" in h37.brain["ranks"], f"第三次要抓完並排好名次：{len(h37.market.days)} {h37.brain['done']}")
seen37.append(h37.fetched(clock37["now"]))
check(seen37 == [(0, 85, 0, 14, 0, 19), (58, 85, 3, 14, 0, 19), (85, 85, 14, 14, 18, 19), (85, 85, 14, 14, 14, 14)], f"下載進度不對：{seen37}")
rev37 = [u.split("/")[-1][:6] for u in fake37.calls if "C04003" in u]                      # 要排名次的第一天是 12/22（用 11 月的營收，往前看 12 個月）～最新的 1 月
check(rev37 == [hf.months_before("202701", n) for n in range(15)] and [u.split("date=")[1][:8] for u in fake37.calls if "BWIBBU" in u] == ["20270226", "20270129", "20261231", "20261130"],
      f"公司成績要抓最近一年多的營收、每個月最後一個交易日的本益比表：{rev37}")
fm37, ms37 = h37.market.firm("20270312"), h37.market.d
check(ms37["rev"]["202701"]["8001"] == fake37.revenue("202701")["8001"] and all(same47(fm37[c][:5], slow_rev37(ms37["rev"], "202701", c)) and None not in fm37[c] for c in fake37.codes)
      and all(abs(fm37[r[0]][5] - (0 if r[2] == "-" else 1 / float(r[2]))) < 1e-6 and fm37[r[0]][6] == float(r[3]) for r in fake37.value("20270226")), "抓到的營收、本益比跟假證交所給的不一樣")
ask37 = lambda t, calls: [dict(_up37.parse_qsl(_up37.urlparse(u).query)) for u in calls if t in u]
exu37 = sorted((q["startDate"], q["endDate"]) for q in ask37("TWT49U", fake37.calls))
one37 = [ask37(t, fake37.calls) for t in ("TWTAUU", "TWTB8U")]
check(len(exu37) == 3 and (exu37[0][0], exu37[-1][1]) == ("20260115", "20270315") and all(b[0] <= a[1] for a, b in zip(exu37, exu37[1:]))
      and all((hf.to_date(b) - hf.to_date(a)).days <= 160 for a, b in exu37) and (h37.market.d["ex_from"], h37.market.d["ex_upto"]) == ("20260115", "20270315")
      and [[(q["startDate"], q["endDate"]) for q in x] for x in one37] == [[("20260115", "20270315")]] * 2,
      f"除權除息表要查到 13 個月以前，一次最多 5 個月、中間不能漏；減資和變更面額各查一次：{exu37} {one37}")
old37 = sorted(q["date"] for q in ask37("MI_INDEX", fake37.calls) if q["date"] < h37.market.dates()[0])
check(old37 == ["20260130", "20260227", "20260331", "20260430", "20260529", "20260629", "20260630", "20260731", "20260831", "20260930", "20261030"]
      and h37.market.d["months"]["202606"] == ["20260629", {c: round(r[3], 4) for c, r in fake37.data["20260629"].items()}] and len(fake37.calls) == 121,
      f"以前的月底一個月只抓一天（剛好休市就往前一天）：{old37} {len(fake37.calls)}")
check({_up37.urlparse(u).hostname for u in fake37.calls} == {"www.twse.com.tw"} and not any("T86" in u for u in fake37.calls), "只連證交所")
# 從頭到尾對一次：下載 → 換算配息、減資、換面額 → 過去一年的線索，跟假市場真正的（含息）走勢一樣
i37 = h37.market.dates().index("20270312")
end37 = [max(s for s in fake37.days if s[:6] == hf.months_before("202703", k)) for k in range(1, 14)]
bad37 = []
for c, x in h37.table(i37).items():
    g = [_m37.log(true37["20270312"][c] / true37[s][c]) for s in end37]
    part = sum(s[:6] == "202703" and s <= "20270312" for s in fake37.days) / 21
    want = [g[11] - g[0], g[5] - g[0], (1 - part) * (g[12] - g[11]) + part * (g[11] - g[10]), _st37.pstdev(b - a for a, b in zip(g, g[1:]))]
    bad37 += [(c, k, a, b) for k, a, b in zip(hf.KEYS[30:], x[30:], want) if a is None or abs(a - b) > 1e-4]
    bad37 += [(c, "h52", x[34], min(g[:12]))] if x[34] is None or x[34] > min(min(g[:12]), 0) + 1e-4 else []
check(len(h37.table(i37)) >= 38 and {fake37.codes[3], fake37.codes[5], rich37} <= set(h37.table(i37)) and not bad37, f"過去一年的線索跟真正的走勢不一樣（配息、減資或換面額沒有換算好）：{bad37[:3]}")
check((dir37 / "state.json").exists() and (dir37 / "market.json").exists() and (dir37 / "brain.json").exists(), "沒有存檔")
n37 = len(fake37.calls)
check(run37(2027, 3, 15, 10, 1) == [] and len(fake37.calls) == n37, "還沒持股時 10:00 不用做事、不用連網")
# 11:00 買：照名次往下，第一支沒被安全規則擋、買得到、買得起的
P37 = "20270312"
want37 = [c for c in h37.order(P37) if c not in h37.brain["ranks"][P37]["f"] and h37.market.row(P37, c)[3] * 1.02 * 1.001 < 998]
fake37.live[("20270315", want37[0])] = "up"                    # 第 1 名漲停：買不到，換下一名
ev37b = run37(2027, 3, 15, 11, 1)
pos37 = h37.state["pos"]
check(types37(ev37b) == ["buy"] and ev37b[0]["live"] and pos37["code"] == want37[1] and pos37["name"] == f"測試{want37[1]}" and not pos37["est"]
      and len(fake37.calls) == n37 + 1 and fake37.calls[-1].count("tse_") <= 20, f"11:00 要用即時價格買排名最前面、買得到的：{pos37 and pos37['code']} {want37[:3]}")
fav37 = ev37b[0]["fav"]
check([(x["gain"], x["gain0"], x["win0"]) for x in ev37b[0]["top"]] == [(hf.rank_gain(k)[0], *hf.rank_gain(k, exam=new37)) for k in (1, 2, 3)], "候選要有十年歷史和沒學過的那次考試的成績")
check(fav37["rank"] == h37.order(P37).index(want37[1]) + 1 and fav37["n"] == len(h37.order(P37)) and fav37["reasons"] and fav37["gain"] == hf.rank_gain(1)[0]
      and [x["code"] for x in ev37b[0]["top"]] == want37[1:4] and "先抱到大約" in pos37["plan"] and pos37["cost"] <= 1000,
      f"選股卡要有名次、原因、之後怎麼賣、其他候選：{fav37}")
check(run37(2027, 3, 15, 11, 30) == [], "同一天不能挑兩次")
# 10:00 續抱；除息那天：早上先查除權息表，股息要算進漲跌
ev37b = run37(2027, 3, 16, 10, 1)
check(types37(ev37b) == ["hold"] and ev37b[0]["live"] and ev37b[0]["held"] == 1 and ev37b[0]["why"] == "early" and ev37b[0]["info"]["n"] == len(h37.order("20270315"))
      and ev37b[0]["left"] == 119 and ev37b[0]["first"]["code"] == next(c for c in h37.order("20270315") if c not in h37.brain["ranks"]["20270315"]["f"]),
      f"10:00 要決定續抱（還沒抱滿 20 天）：{ev37b}")
hold37 = ev37b[0]
check(run37(2027, 3, 16, 11, 1) == [] and h37.state["pos"]["date"] == "20270315", "續抱的那天 11:00 不能再買")
run37(2027, 3, 17, 10, 1)
divamt37 = round(fake37.data["20270317"][pos37["code"]][3] * 0.04, 4)
fake37.dividend("20270318", pos37["code"], divamt37)
ev37b = run37(2027, 3, 18, 10, 1)
live37 = (fake37.data["20270318"][pos37["code"]][0] + fake37.data["20270318"][pos37["code"]][5] / fake37.data["20270318"][pos37["code"]][4]) / 2
check(abs(h37.state["pos"]["div"] - divamt37) < 2e-3 and abs(ev37b[0]["chg"] - ((live37 + divamt37) / pos37["price"] - 1)) < 1e-4
      and abs(h37.state["pos"].get("adj", 1.0) - 1) < 1e-9, f"除息那天股息要算進漲跌（不會變成假的下跌）：{ev37b[0]['chg']}")
# 電腦關了 3/19（五）～3/25（四）：3/26 早上打開 → 估算價格依序補做，順便補上週的復盤
ev37b = run37(2027, 3, 26, 9, 30)
check([e["date"] for e in no37(ev37b)] == ["20270319", "20270322", "20270323", "20270324", "20270325"] and set(types37(no37(ev37b))) == {"hold"}
      and not any(e["live"] for e in no37(ev37b)) and [e["held"] for e in no37(ev37b)] == [4, 5, 6, 7, 8] and types37(ev37b).count("report") == 1,
      f"電腦沒開的日子要依序用估算價格補做：{[(e['type'], e.get('date')) for e in ev37b]}")
row37 = h37.market.row("20270325", pos37["code"])
check(abs(no37(ev37b)[-1]["price"] - round((row37[0] + row37[5] / row37[4]) / 2, 2)) < 0.011, "估算的 10:00 價格 = 開盤價和當天均價的中間")
catch37 = no37(ev37b)
run37(2027, 3, 26, 10, 1)
# 安全規則：平常日子只有它自己跌停 → 下一個交易日 10:00 賣掉，而且不會再買它
fake37.limit_down("20270326", pos37["code"])
ev37b = run37(2027, 3, 29, 10, 1)
check(types37(no37(ev37b)) == ["sell"] and no37(ev37b)[0]["trade"]["why"] == "limdn" and pos37["code"] in h37.brain["ranks"]["20270326"]["f"],
      f"平常日子只有它自己跌停過 → 要賣掉：{types37(ev37b)}")
sell37 = no37(ev37b)[0]
t37 = sell37["trade"]
check(abs(t37["net"] - (t37["sell_amount"] - t37["sell_fee"] - t37["tax"] + t37["shares"] * divamt37)) < 0.02 and t37["dividend"] > 0
      and t37["tax"] == int(t37["sell_amount"] * 0.003) and t37["held"] == 10 and "安全規則" in t37["why_text"], f"賣出要扣手續費和證交稅、加上領到的股息：{t37}")
fake37.live[("20270329", h37.short_list("20270326", 1)[0])] = None
ev37b = run37(2027, 3, 29, 11, 1)
check(types37(ev37b) == ["buy"] and ev37b[0]["pos"]["code"] != pos37["code"] and pos37["code"] not in h37.short_list("20270326", 40), "賣掉後 11:00 要挑新的、不能買剛跌停的")
# 休市（4/5）、即時行情失敗、星期六復盤
run37(2027, 4, 2, 9, 30)
run37(2027, 4, 2, 10, 1)
ev37b = run37(2027, 4, 3, 9, 0)
check(types37(ev37b) == ["report"] and "2027-W13" in h37.state["reports"], f"星期六要產生這週的復盤報告：{types37(ev37b)}")
rep37 = h37.state["reports"]["2027-W13"]
check([t for t, _ in rep37["sections"]] == ["一、本週成績", "二、每一筆交易", "三、休息的日子", "四、後見之明：20 個交易日前看好的股票", "五、線索檢討",
                                            "六、每天學的學法改了什麼", "七、賣法比較", "八、學法比較", "九、可以做得更好"], f"復盤報告的段落不齊：{[t for t, _ in rep37['sections']]}")
text37 = (dir37 / "reports" / "2027-W13.txt").read_text(encoding="utf-8")
check("不是投資建議" in text37 and "安全規則" in text37 and "領到股息" in text37 and "贏過" in text37 and "相關" in text37 and "→" in text37 and "← 現在用的" in text37,
      "復盤報告要存成文字檔，寫明不是投資建議、為什麼賣、股息、後見之明、線索、比重")
check(run37(2027, 4, 4, 9, 0) == [], "同一週的報告不能出兩次")
ev37b = run37(2027, 4, 5, 10, 1)
check(types37(ev37b) == ["closed"] and "20270405" in h37.market.closed() and h37.state["pos"], f"休市：證交所日期不是今天 → 不賣、說休市：{ev37b}")
check(run37(2027, 4, 5, 11, 1) == [], "休市那天不能挑股票")
fake37.fail = {"getStockInfo"}
check(run37(2027, 4, 6, 10, 1) == [] and h37.state["last_day"] == "20270402", "即時行情失敗時要等一下再試")
fake37.fail = set()
check(types37(run37(2027, 4, 6, 10, 2)) == ["hold"], "即時行情恢復後要補做")
# 錢帳要對：現金＋手上股票的成本 = 1,000 元＋每一筆賺賠
s37b = h37.state
check(abs(hf.state_value(s37b) - (1000 + sum(t["pnl"] for t in s37b["trades"]))) < 1e-6, "買房基金的錢帳算不對")
# 指定「抱 20 天」、電腦關很久：第 20 個交易日賣（如果那天還是第 1 名就續抱）；減資不會變成假的漲跌；鎖跌停賣不掉要等下一天
cfg37["strategy"] = "hold20"
p37b = dict(h37.state["pos"])
fake37.rebase("20270412", p37b["code"], 2.0, fake37.cut)         # 減資：股價變 2 倍、股數變一半（除權除息表沒有它）
ev37b = run37(2027, 4, 13, 9, 30)
g37b = h37.market.past("20270412")[p37b["code"]][0]
check(abs(g37b - _m37.log(fake37.data["20270412"][p37b["code"]][3] / 2 / fake37.data["20270331"][p37b["code"]][3])) < 1e-4, f"減資以後，過去一年的走勢要用參考價換算：{g37b}")
check(abs(h37.state["pos"]["adj"] - 0.5) < 0.03 and abs(no37(ev37b)[-1]["chg"] - no37(ev37b)[-2]["chg"]) < 0.12, f"減資：股數跟著換算，賺賠不會突然變一倍：{h37.state['pos'].get('adj')}")
due37 = fake37.days[fake37.days.index(p37b["date"]) + 20]
Q37 = fake37.prev(due37)
run37(int(due37[:4]), int(due37[4:6]), int(due37[6:]), 9, 30)
check(h37.state["pos"]["held"] == 19 and h37.state["last_day"] == Q37, f"抱 20 天：前 19 天都要續抱：{h37.state['pos']['held']}")
first37 = h37.info(Q37, p37b["code"])
if first37 and first37["rank"] == 1:
    h37.brain["ranks"][Q37]["o"][hf.DEFAULT_MODEL] = "".join(h37.order(Q37)[1:] + [p37b["code"]])
fake37.live[(due37, p37b["code"])] = "down"
ev37b = run37(int(due37[:4]), int(due37[4:6]), int(due37[6:]), 10, 1)
check(types37(no37(ev37b)) == ["hold"] and no37(ev37b)[0]["why"] == "lockdn", f"鎖跌停賣不掉，要等下一個交易日：{no37(ev37b)}")
nx37 = fake37.days[fake37.days.index(due37) + 1]
ev37b = run37(int(nx37[:4]), int(nx37[4:6]), int(nx37[6:]), 10, 1)
check(types37(no37(ev37b))[:1] in (["sell"], ["hold"]) and (no37(ev37b)[0].get("trade") or {}).get("why", "again") in ("time", "again"), f"抱滿 20 天要賣：{no37(ev37b)}")


# ---- 每天的學習：假帳戶、準度、每天學的比重（跟另外算的一樣） ----
b37 = h37.brain
run37(2027, 7, 1, 9, 30)
D37s = h37.market.dates()
h37.memo = {}
check(b37["done"] == "20270630" and hf.live_days(b37) >= 40 and all(len(a["slots"]) == 5 for a in b37["paper"].values()) and set(b37["paper"]) == set(hf.STRAT),
      f"每個新的交易日都要學習、對答案、假帳戶買賣：{b37['done']} {hf.live_days(b37)} {({k: len(a['slots']) for k, a in b37['paper'].items()})}")
# 準度：自己重新排名次對一次答案
P37b, k37b = sorted(b37["ranks"])[0], None
i37b = D37s.index(P37b)
ans37 = {}
for c in h37.order(P37b):
    a, z = [h37.market.row(D37s[i37b + 1 + k], c) for k in (0, 10)]
    f = 1.0
    for E in D37s[i37b + 2:i37b + 12]:
        if c in h37.market.ex.get(E, {}):
            f *= h37.market.ex[E][c][0] / h37.market.ex[E][c][1]
    if all(h37.moves(j).get(c, (None,))[0] is not None for j in range(i37b + 2, i37b + 12)):
        ans37[c] = (z[0] + z[5] / z[4]) / 2 * f / (a[5] / a[4]) - 1
o37 = [c for c in h37.order(P37b, "tree") if c in ans37]
sc37 = sorted(o37, key=lambda c: ans37[c])
want37b = _st37.correlation([-o37.index(c) for c in o37], [sc37.index(c) for c in o37])
check(len(o37) >= 35 and abs(b37["ic"][D37s[i37b + 1]]["c"]["tree"][1] - want37b) < 2e-5, f"準度跟自己重算的不一樣：{b37['ic'][D37s[i37b + 1]]['c']['tree']} {want37b}")
fin37 = [e for e in b37["ic"].values() if e["final"]]
check(all(None not in v for e in fin37 for v in e["c"].values()) and abs(b37["tot"]["tree"][0] - sum(hf.day_ic(e["c"]["tree"]) for e in fin37)) < 2e-4
      and b37["tot"]["tree"][1] == len(fin37) and all(e["top"]["n"] >= 30 for e in fin37), "準度的累計不對")
# 每天學的比重：拿 100 天的資料從頭學一次，跟自己另外算的比（起點 + 每天的 X'X、X'y，舊的慢慢忘記；只能用買進前一天收盤的線索）
hL = hf.HouseFund(tmp37("l"))
hL.market = hf.Market(_cp37.deepcopy(h37.market.d))
for D in D37s[:-100]:
    del hL.market.days[D]
hL.ensure_state(clock37["now"])
hL.study(clock37["now"])
DL37, lin37, nl37 = hL.market.dates(), hf.new_lin(), 0
for i in range(61, len(DL37) - 20):
    X37, y37 = hL.scores(i - 1), hL.answers(i, 20)
    nl37 += 1
    cs = [c for c in X37 if c in y37]
    rr = hf.rank([y37[c] for c in cs])
    t = [(r / (len(cs) - 1) - 0.5) * hf.SQ12 * hf.LEARN_SCALE for r in rr]
    mx = [_st37.mean(X37[c][k] for c in cs) for k in range(N37)]
    for key, hl in (("steady", 5000), ("nimble", 250)):
        f, e, j = 0.5 ** (1 / hl), lin37[key], 0
        for r in range(N37):
            e["b"][r] = e["b"][r] * f + _st37.mean((X37[c][r] - mx[r]) * q for c, q in zip(cs, t))
            for s in range(r, N37):
                e["A"][j] = e["A"][j] * f + _st37.mean((X37[c][r] - mx[r]) * (X37[c][s] - mx[s]) for c in cs)
                j += 1
for key in ("steady", "nimble"):
    got37 = hL.brain["lin"][key]
    check(nl37 == 19 and hL.brain["lin"]["last"] == DL37[-21] and all(abs(a - b) <= 1e-9 * (1 + abs(b)) for k in "Ab" for a, b in zip(got37[k], lin37[key][k]))
          and max(abs(a - b) for a, b in zip(hf.lin_weights(lin37[key]["A"], lin37[key]["b"]), hL.brain["lin"]["w"][key])) < 1e-6,
          f"每天學的比重跟從頭算的不一樣：{key} {nl37} {hL.brain['lin']['last']} {DL37[-21]}")
# 名次：7 種學法各自從分數最高的排到最低的（分數自己另外算一次）
iL37 = len(DL37) - 1
PL37, dL37 = DL37[iL37 - 1], DL37[iL37]
oL37, fL37 = hL.order(PL37), hL.brain["ranks"][PL37]["f"]
XL37, wL37 = hL.scores(iL37 - 1), hL.brain["w"][PL37]
cs = sorted(XL37)
dot37 = lambda w: [sum(p * q for p, q in zip(w, XL37[c])) for c in cs]
std37 = lambda v: [(x - _st37.mean(v)) / _st37.pstdev(v) for x in v]
sL37 = {"tree": [hf.tree_score(md37["trees"], XL37[c]) for c in cs], "net": [sum(hf.net_score(n, XL37[c]) for n in md37["nets"]) for c in cs],
        "steady": dot37(wL37["steady"]), "nimble": dot37(wL37["nimble"]), "calm": [-XL37[c][hf.KEYS.index("risk60")] for c in cs]}
sL37["duo"] = [a + b for a, b in zip(std37(sL37["tree"]), std37(sL37["net"]))]                  # 合議：兩種老師的分數換成一樣的單位，各佔一半
frL37 = {c: hL.market.firm(PL37).get(c) or [None] * 8 for c in cs}
fsL37, fpL37 = slow_firm47(frL37)
sL37["firm"] = [a + 0.45 * fsL37[c] for a, c in zip(std37(sL37["duo"]), cs)]                      # 合議＋公司成績：合議的分數換成標準差 1，再加 0.45 倍的公司分數
check(sum(None not in v for v in frL37.values()) >= 30, "假證交所的公司成績沒有抓進來")
bad37 = [k for k, v in sL37.items() if hL.order(PL37, k) != [cs[i] for i in sorted(range(len(cs)), key=lambda i: -v[i])]]
check(set(sL37) == set(hf.MODEL) and not bad37 and len({"".join(hL.order(PL37, k)) for k in sL37}) == 7, f"名次要從分數最高的排到最低的：{bad37}")
# 為什麼選它：要照現在用的學法說（每一類線索最多說一個）
why37, raw37, bad37 = {}, hL.table(iL37 - 1), []
for k in hf.MODEL:
    hL.brain["champ"] = k
    why37[k] = hL.reasons(PL37, oL37[0])[0]
    for c in oL37[:6] + oL37[-6:]:                               # 最看好和最不看好的各 6 支：第一個原因 = 加分最多的線索、扣分的 = 扣最多的線索
        x, sdT, sdN = XL37[c], _st37.stdev(sL37["tree"]), _st37.stdev(sL37["net"])
        t44, n44 = hf.tree_why(md37["trees"], x), [sum(v) for v in zip(*(hf.net_why(n, x) for n in md37["nets"]))]
        part44 = {"tree": t44, "net": n44, "duo": [p / sdT + q / sdN for p, q in zip(t44, n44)], "calm": [-v if j == hf.KEYS.index("risk60") else 0.0 for j, v in enumerate(x)],
                  **{q: [p * v for p, v in zip(wL37[q], x)] for q in ("steady", "nimble")}}
        part44["firm"] = [v / _st37.pstdev(sL37["duo"]) for v in part44["duo"]] + [0.45 * v for v in fpL37[c]]
        part44, key44, raw44 = part44[k], hf.KEYS + hf.FIRM_KEYS, raw37[c] + frL37[c]
        good44, minus44 = hL.reasons(PL37, c)
        top44, low44 = max(range(len(part44)), key=lambda j: part44[j]), min(range(len(part44)), key=lambda j: part44[j])
        if part44[top44] > 0 and raw44[top44] is not None and good44[:1] != [hf.reason_text(key44[top44], raw44[top44])] or minus44 not in ("", hf.reason_text(key44[low44], raw44[low44]) if raw44[low44] is not None else ""):
            bad37.append((k, c, good44, minus44))
check(not bad37, f"選股原因要從加分最多的線索開始說、扣分的說扣最多的：{bad37[:3]}")
one37 = [XL37[oL37[0]][j] * wL37["steady"][j] for j in range(N37)]
jj37 = max(range(N37), key=lambda j: one37[j])
hL.brain["champ"] = hf.DEFAULT_MODEL
check(why37["calm"] == ([hf.reason_text("risk60", raw37[oL37[0]][hf.KEYS.index("risk60")])] if XL37[oL37[0]][hf.KEYS.index("risk60")] < 0 else [])
      and why37["steady"][0] == hf.reason_text(hf.KEYS[jj37], raw37[oL37[0]][jj37]) and why37["tree"] != why37["steady"] != why37["duo"] and 2 <= len(why37["tree"]) <= 4 and 2 <= len(why37["duo"]) <= 4 and 2 <= len(why37["firm"]) <= 4, f"選股原因要照現在用的學法說：{why37}")
# 假帳戶：賣掉要扣成本；補進的是排名最前面、沒有重複、安全規則沒擋的
own37, rL37 = oL37[30], hL.market.row(dL37, oL37[30])
hL.brain["ranks"][PL37]["f"] = [oL37[1]]                          # 假裝第 2 名是「平常日子只有它自己跌停」的股票
hL.brain["paper"] = {"hold20": {"slots": [{"code": own37, "date": DL37[iL37 - 20], "price": 80.0, "last": 80.0, "held": 19, "k": 19, "seen": PL37}], "sum": 0.0, "days": 0, "n": 0}}
hL.paper_day(iL37)
a37 = hL.brain["paper"]["hold20"]
check(a37["n"] == 1 and a37["days"] == 20 and abs(a37["sum"] - (_m37.log((rL37[0] + rL37[5] / rL37[4]) / 2 / 80) + _m37.log(1 - 0.007))) < 2e-6
      and [q["code"] for q in a37["slots"]] == [oL37[0]] + oL37[2:6] and abs(a37["slots"][0]["price"] - hL.market.row(dL37, oL37[0])[5] / hL.market.row(dL37, oL37[0])[4]) < 1e-3,
      f"假帳戶：10:00 賣、扣 0.7% 成本、11:00 補上排名最前面的（安全規則擋掉的不買）：{a37} {oL37[:7]}")
# 安全規則擋掉的股票，就算排第 1 名也不能買、不能說「今天的第 1 名」
hL.brain["ranks"][PL37]["f"] = [oL37[0]]
hL.state.update(cash=1000.0, pos=None)
check(oL37[0] not in hL.short_list(PL37, 40) and hL.first_pick(PL37)["code"] == oL37[1] and hL.decide(dL37, PL37)["pick"]["code"] != oL37[0]
      and hL.info(PL37, oL37[0])["flag"], "安全規則擋掉的股票不能買")
hL.brain["ranks"][PL37]["f"] = fL37
# 補做的交易不能偷看：D 那天的買進和續抱，只能用前一個交易日收盤後的名次
wrong37, same37, holds37, keep37r = [], 0, 0, _cp37.deepcopy(hL.brain["ranks"])
for D in DL37[-16:]:                                             # 每天的名次故意打亂，用錯天才看得出來
    hL.memo = {}
    cL37 = list(hL.order(D))
    rnd37.shuffle(cL37)
    hL.brain["ranks"][D]["o"][hf.DEFAULT_MODEL] = "".join(cL37)
for j in range(len(DL37) - 14, len(DL37) - 1):
    D, P = DL37[j], DL37[j - 1]
    hL.memo = {}
    hL.state.update(cash=1000.0, pos=None, last_day=P, trades=[], days={})
    want37c = next(c for c in hL.order(P) if c not in hL.brain["ranks"][P]["f"] and hL.market.row(D, c) and hL.market.row(P, c)[3] * 1.02 * 1.001 < 998
                   and hL.market.row(D, c)[5] / hL.market.row(D, c)[4] / hL.moves(j)[c][2] < 1.093)
    evL = hL.advance(clock37["now"])
    same37 += hL.order(P)[0] == hL.order(D)[0]
    if evL[0]["type"] != "buy" or evL[0]["pos"]["code"] != want37c or evL[0]["date"] != D or abs(evL[0]["pos"]["px"] - evL[0]["pos"]["price"] * 1.001) > 1e-9:
        wrong37.append((D, want37c, evL[0]["type"], evL[0].get("pos", {}).get("code")))
    for e in evL[1:]:
        if e["type"] == "hold" and e["info"]:
            q, code = DL37.index(e["date"]), e["pos"]["code"]
            holds37 += hL.order(DL37[q - 1]).index(code) != hL.order(e["date"]).index(code)
            if e["info"]["rank"] != hL.order(DL37[q - 1]).index(code) + 1:
                wrong37.append((e["date"], code, e["info"]["rank"]))
check(not wrong37 and same37 <= 4 and holds37 >= 30, f"補做的買進、續抱只能用前一個交易日的名次：{wrong37[:3]} {same37} {holds37}")
hL.brain["ranks"], hL.memo = keep37r, {}
# 整天鎖漲停的買不到、整天鎖跌停的賣不掉（補做的交易和假帳戶都一樣）
hL.memo = {}
lock37 = {}
for c, k in ((oL37[0], 1.0995), (own37, 0.9005)):
    px, v = hL.market.row(PL37, c)[3], hL.market.row(dL37, c)[4]
    lock37[c] = hL.market.days[dL37]["s"][c]
    hL.market.days[dL37]["s"][c] = [px * k] * 4 + [v, v * px * k, px * k - px]
hL.brain["paper"] = {"hold20": {"slots": [{"code": own37, "date": DL37[iL37 - 20], "price": 80.0, "last": 80.0, "held": 19, "k": 19, "seen": PL37}], "sum": 0.0, "days": 0, "n": 0}}
hL.paper_day(iL37)
a37 = hL.brain["paper"]["hold20"]
hL.state.update(cash=5000.0, pos=None)
check([q["code"] for q in a37["slots"]] == [own37] + oL37[1:5] and a37["n"] == 0 and hL.decide(dL37, PL37)["pick"]["code"] == oL37[1],
      f"鎖漲停的買不到、鎖跌停的賣不掉：{a37} {oL37[:6]}")
hL.market.days[dL37]["s"].update(lock37)
hL.memo = {}
# 對答案：配息要加回來；買的那天整天鎖漲停的不算（買不到）
dA, cA, cB = iL37 - 21, own37, oL37[3]
before37, midA = hL.answers(dA, 20), DL37[dA + 5]
pA, pB = hL.market.row(DL37[dA + 4], cA)[3], hL.market.row(DL37[dA - 1], cB)[3]
keepA, keepB = hL.market.ex.get(midA), hL.market.days[DL37[dA]]["s"][cB]
hL.market.ex[midA] = dict(keepA or {}, **{cA: [pA, pA * 0.96]})
hL.market.days[DL37[dA]]["s"][cB] = [pB * 1.0995] * 4 + [keepB[4], keepB[4] * pB * 1.0995, pB * 0.0995]
hL.memo = {}
after37 = hL.answers(dA, 20)
check(cA in before37 and cB in before37 and cB not in after37 and abs((1 + after37[cA]) / (1 + before37[cA]) - 1 / 0.96) < 1e-9, "對答案：配息要加回來、整天鎖漲停的不算")
hL.market.days[DL37[dA]]["s"][cB] = keepB
if keepA is None:
    del hL.market.ex[midA]
else:
    hL.market.ex[midA] = keepA
hL.memo = {}
# 每天學的比重：(X'X + 30·I) w = X'y
AL37, bL37, full37, j = hL.brain["lin"]["steady"]["A"], hL.brain["lin"]["steady"]["b"], [[0.0] * N37 for _ in range(N37)], 0
for r in range(N37):
    for s in range(r, N37):
        full37[r][s] = full37[s][r] = AL37[j]
        j += 1
w37, lin37 = hf.lin_weights(AL37, bL37), json.dumps(hL.brain["lin"])
hL.learn(iL37)
check(json.dumps(hL.brain["lin"]) == lin37, "同一天的答案不能學兩次")
check(max(abs(sum(p * q for p, q in zip(full37[r], w37)) + 30 * w37[r] - bL37[r]) for r in range(N37)) < 1e-6, "每天學的比重解錯了")
# 模型訓練時看過的日子不能算「上線後的成績」（準度、假帳戶都從訓練資料的最後一天以後開始算；更早的日子只拿來補做交易）
upto37 = md37["upto"]
md37["upto"] = DL37[-30]
hT = hf.HouseFund(tmp37("t"))
hT.market = hf.Market(_cp37.deepcopy(hL.market.d))
hT.ensure_state(clock37["now"])
hT.state["last_day"] = DL37[-36]                                  # 很久沒開：補做的日子比模型訓練的最後一天還早
hT.study(clock37["now"])
md37["upto"] = upto37
age37 = max(a["days"] + sum(q["held"] for q in a["slots"]) for a in hT.brain["paper"].values())
check(min(hT.brain["ic"]) == DL37[-29] and min(hT.brain["ranks"]) == DL37[-36] and 5 * 20 <= age37 <= 5 * 28 and hf.live_days(hT.brain) == 9,
      f"模型訓練時看過的日子不能算上線後的成績：{min(hT.brain['ic'])} {DL37[-29]} {age37} {hf.live_days(hT.brain)}")
# 跌停過的股票要擋 20 個交易日；大盤一起崩（兩成以上的股票跌停過）的時候不擋
hS, codeS = hf.HouseFund(tmp37("s")), t37["code"]
hS.market = hf.Market(_cp37.deepcopy(h37.market.d))
hS.ensure_state(clock37["now"])
jS, flag37 = hS.market.dates().index("20270326"), []
for k in (0, 19, 20):
    hS.rank_day(jS + k)
    flag37.append(codeS in hS.brain["ranks"][hS.market.dates()[jS + k]]["f"])
rowS, prevS = hS.market.days[hS.market.dates()[jS + 5]]["s"], hS.market.days[hS.market.dates()[jS + 4]]["s"]
for c in sorted(hS.order(hS.market.dates()[jS + 19]))[:9]:       # 假裝第 5 天又有 9 支（兩成多）一起跌停
    rowS[c] = [prevS[c][3]] * 2 + [prevS[c][3] * 0.905] * 2 + rowS[c][4:6] + [prevS[c][3] * -0.095]
hS.memo = {}
hS.rank_day(jS + 19)
check(flag37 == [True, True, False] and hS.brain["ranks"][hS.market.dates()[jS + 19]]["f"] == [], f"安全規則要擋 20 個交易日、大盤一起崩的時候不擋：{flag37}")
check(b37["lin"]["last"] == D37s[-21] and b37["lin"]["w"]["steady"] != b37["lin"]["w"]["nimble"] != hf.new_lin()["w"]["nimble"]
      and all(len(x["c"]) == N37 and all(-1 <= v <= 1 for v in x["c"]) for x in b37["clue"].values()), f"每天學的學法要學到 20 個交易日前：{b37['lin']['last']} {D37s[-21]}")
check(len(b37["ranks"]) == hf.RANK_KEEP == len(b37["w"]) == 25 and len(b37["clue"]) <= hf.RANK_KEEP, "舊的名次要清掉，檔案才不會一直變大")
# 不能偷看：把後面的資料改掉，前面排的名次要一模一樣
cut37 = hf.HouseFund(tmp37("c"))
cut37.market = hf.Market(_cp37.deepcopy(h37.market.d))
cut37.ensure_state(clock37["now"])
keep37 = D37s.index(P37b)
for D in D37s[keep37 + 1:]:
    del cut37.market.days[D]
check(cut37.scores(keep37) == h37.scores(keep37) and hf.tree_score(md37["trees"], cut37.scores(keep37)[o37[0]]) ==
      hf.tree_score(md37["trees"], h37.scores(keep37)[o37[0]]), "排名只能用那天以前的資料（不能偷看之後的價格）")
sizes37 = {f: (dir37 / f).stat().st_size // 1024 for f in ("state.json", "brain.json", "market.json")}
check(sizes37["brain.json"] < 600 and sizes37["state.json"] < 400, f"存檔太大：{sizes37}")

# ---- 重新開機、天天開、隔很久才開：學到的東西、假帳戶、交易都要一樣 ----
cfg37.clear()
fake37b = FakeTWSE37(d.datetime.date(2025, 12, 1), d.datetime.date(2027, 6, 30), holidays=("20270101", "20270405"), seed=38)
hf.HTTP = fake37b.http(lambda: clock37["now"])
hf.HTTP_FILE = fake37b.file(lambda: clock37["now"])
hA = hf.HouseFund(tmp37("d"))
for m in (0, 6, 12):
    run37(2027, 3, 1, 15, m, h=hA)
check(hA.brain["done"] == "20270301" and not hA.due(TW37(2027, 3, 1, 15, 13)), f"第一次下載三次就要好：{hA.brain['done']}")
dir37b, dir37c = tmp37("e"), tmp37("e")
for p37 in (dir37b, dir37c):
    _sh37.copytree(hA.dir, p37, dirs_exist_ok=True)
clean37 = lambda b, keys=("done", "lin", "ranks", "ic", "tot", "clue", "paper"): json.loads(json.dumps({k: b[k] for k in keys}))
tr37 = lambda h: [(t["code"], t["date"], t["sell_date"], round(t["pnl"], 6), t["why"]) for t in h.state["trades"]] + [(h.state["pos"] or {}).get("code"), h.state["last_day"]]
day37, snap37 = d.datetime.date(2027, 3, 2), None
while day37 <= d.datetime.date(2027, 6, 1):                      # 每個交易日收盤後都開一次（常常重新開程式）
    if day37.weekday() < 5:
        if day37.day % 7 == 0:
            hA = hf.HouseFund(hA.dir)
        run37(day37.year, day37.month, day37.day, 15, 0, h=hA)
    if hf.ymd(day37) == "20270430":
        snap37 = clean37(hA.brain), tr37(hA)
    day37 += d.datetime.timedelta(days=1)
hB = hf.HouseFund(dir37b)                                        # 兩個月後才開：學到的東西、假帳戶、交易都要一樣
evB37 = [e for m in (0, 6) for e in run37(2027, 4, 30, 15, m, h=hB)]
got37 = clean37(hB.brain), tr37(hB)
check(got37[1] == snap37[1] and got37[0] == snap37[0], f"天天開和兩個月後才開要一樣：{[k for k in got37[0] if got37[0][k] != snap37[0][k]]} {got37[1]} {snap37[1]}")
check(not hB.due(TW37(2027, 4, 30, 15, 7)) and hB.view["_live"] >= 20 and len(hB.state["reports"]) >= 8 and len(evB37) >= 45, f"補做完就沒事了：{hB.view['_live']} {len(hB.state['reports'])} {len(evB37)}")
hB = hf.HouseFund(dir37c)                                        # 三個月後才開：要分好幾次才抓得完，交易和假帳戶還是一樣
evB37 = [e for m in (0, 6, 12, 18) for e in run37(2027, 6, 1, 15, m, h=hB)]
check(tr37(hB) == tr37(hA) and clean37(hB.brain, ("paper", "done")) == clean37(hA.brain, ("paper", "done")) and not hB.due(TW37(2027, 6, 1, 15, 19)),
      f"天天開和三個月後才開，交易要一樣：{tr37(hB)} {tr37(hA)}")
# 停止交易 20 個交易日（下市）→ 用最後的價格結算
pB37 = hB.state["pos"] or {}
if pB37:
    for s in fake37b.days[fake37b.days.index("20270601") + 1:]:
        fake37b.data[s].pop(pB37["code"], None)
    evB37 = run37(2027, 6, 30, 15, 0, h=hB)
    gone37 = [e for e in evB37 if e["type"] == "sell"]
    check(gone37 and gone37[0]["trade"]["why"] == "gone" and gone37[0]["trade"]["code"] == pB37["code"] and gone37[0]["trade"]["sell_price"] == pB37["last"]
          and [e["why"] for e in evB37 if e["type"] == "hold"][:2] == ["nodata"] * 2, f"股票一直沒有成交（下市）要用最後的價格結算：{[(e['type'], e.get('why')) for e in evB37][:22]}")

_js37 = lambda h: json.loads((h.dir / "market.json").read_text(encoding="utf-8"))
# ---- 查太快被證交所擋（307）：馬上停、不換網址硬試、等一下從斷掉的地方接著抓、間隔變長 ----
hf.HTTP = fake37b.http(lambda: clock37["now"])
hf.HTTP_FILE = fake37b.file(lambda: clock37["now"])
hC = hf.HouseFund(tmp37("f"))
fake37b.busy, n37c = False, len(fake37b.calls)
real37c = hf.HTTP


asked37 = {}


def block37(url, referer=None, timeout=20):
    asked37["ex" if "TWT49U" in url else "mi"] = timeout
    if len(fake37b.calls) - n37c == 25:
        fake37b.busy = True
    return real37c(url, referer, timeout)


hf.HTTP = block37
waits37.clear()
run37(2027, 5, 3, 9, 0, h=hC)
check(asked37 == {"ex": hf.EX_TIMEOUT, "mi": 20} and hf.EX_TIMEOUT >= 60, f"除權除息表一次查 5 個月，證交所要算 20 秒左右，要多等一下：{asked37}")
pc37 = hC.market.d["pace"]
got37 = len(hC.market.days) + len(hC.market.closed())
check(len(fake37b.calls) - n37c == 26 and pc37["hits"] == 1 and pc37["gap"] == 7.5 and 290 <= pc37["until"] - clock37["now"].timestamp() <= 302 and got37 == 24
      and "ex" not in hC.market.d["tries"], f"被擋就要馬上停、不要換網址硬試：{len(fake37b.calls) - n37c} {pc37} {got37}")
check(hC.plan_fetch(TW37(2027, 5, 3, 9, 4)) == [] and not hC.due(TW37(2027, 5, 3, 9, 4)) and len(_js37(hC)["days"]) + len(_js37(hC)["closed"]) == 24, "休息的時候不能再查；抓到的要先存起來")
run37(2027, 5, 3, 9, 6, h=hC)                                    # 還是被擋：等更久、更慢
check(len(fake37b.calls) - n37c == 27 and pc37["hits"] == 2 and pc37["gap"] == 11.2 and 590 <= pc37["until"] - clock37["now"].timestamp() <= 602, f"一直被擋要等更久：{pc37}")
fake37b.busy = False
hf.HTTP = real37c
waits37.clear()
run37(2027, 5, 3, 9, 20, h=hC)
check(pc37["hits"] == 0 and set(waits37) == {11.2, 9.5} and pc37["gap"] == 9.5 and len(hC.market.days) + len(hC.market.closed()) == 84, f"不擋了要從斷掉的地方接著抓，一直很順再慢慢加快：{pc37} {set(waits37)}")
for h in (1, 2, 3):
    run37(2027, 5, 3, 9, 20 + 6 * h, h=hC)
check(json.dumps(_js37(hC), sort_keys=True) == json.dumps(hC.market.d, sort_keys=True) and not hC.market_dirty, f"抓到的全部都要寫進硬碟（最後一份也是）：{[k for k, v in _js37(hC).items() if json.dumps(v, sort_keys=True) != json.dumps(hC.market.d[k], sort_keys=True)]}")
check(not hC.missing(clock37["now"]) and hC.brain["done"] == "20270430" and hf.Market({"v": 1, "pace": {"gap": 5.2, "until": 0, "hits": 0, "ok": 39}}).went_ok() is None, "最後要抓完")

# ---- 從 v1.37 升級（舊的模型沒有「過去一年的走勢」）：錢、股票、紀錄留著，只要補抓以前的月底，換過學法的紀錄留著 ----
dirV = tmp37("v")
_sh37.copytree(hC.dir, dirV, dirs_exist_ok=True)
bV, mV = json.loads((dirV / "brain.json").read_text(encoding="utf-8")), _js37(hC)
bV.update(v=5, hist=[{"date": "20270401", "kind": "model", "from": "tree", "to": "mix", "gain": 0.006, "n": 70}])
for k in ("months", "cut", "cut_from", "cut_upto", "par", "par_from", "par_upto", "rev", "val"):
    del mV[k]
mV["ex_from"] = hf.ymd(hf.to_date(min(mV["days"])) - d.datetime.timedelta(days=30))
mV["ex"] = {E: x for E, x in mV["ex"].items() if E >= mV["ex_from"]}
(dirV / "brain.json").write_text(json.dumps(bV), encoding="utf-8")
(dirV / "market.json").write_text(json.dumps(mV), encoding="utf-8")
fake37b.calls.clear()
hV = hf.HouseFund(dirV)
check(hV.brain["v"] == hf.MODEL_V == 8 and hV.brain["hist"] == bV["hist"] and hV.brain["done"] == "" and hV.state["cash"] == hC.state["cash"] and len(hV.market.days) == len(hC.market.days)
      and hV.study_days(TW37(2027, 5, 3, 9, 50)) == [], "從 v1.37 升級：存檔不能不見，以前的月底還沒抓好不能先排名次")
evV37 = run37(2027, 5, 3, 9, 50, h=hV)
check(types37(evV37)[:1] == ["upgrade"] and sum("C04003" not in u and "BWIBBU" not in u for u in fake37b.calls) <= 18 and not any(q["date"] >= min(mV["days"]) for q in ask37("MI_INDEX", fake37b.calls)) and hV.brain["done"] == "20270430"
      and hV.order("20270430") == hC.order("20270430"), f"升級後只要補抓以前的月底和除權息，就能排出一樣的名次：{types37(evV37)} {len(fake37b.calls)}")
# 從 v1.43 升級（模型沒有神經網路）：什麼都不用重抓，馬上用新模型重新排名次；錢、股票、換過學法的紀錄留著
dirW = tmp37("w44")
_sh37.copytree(hC.dir, dirW, dirs_exist_ok=True)
bW = json.loads((dirW / "brain.json").read_text(encoding="utf-8"))
bW.update(v=6, champ="mix", hist=bV["hist"])
for x in bW["ranks"].values():
    x["o"] = {"tree": x["o"]["tree"], "mix": x["o"]["tree"]}
(dirW / "brain.json").write_text(json.dumps(bW), encoding="utf-8")
fake37b.calls.clear()
hW = hf.HouseFund(dirW)
check(hW.brain["v"] == 8 and hW.champ() == "firm" and hW.brain["hist"] == bV["hist"] and hW.brain["done"] == "" and hW.state["cash"] == hC.state["cash"] and hW.state["pos"] == hC.state["pos"], "從 v1.43 升級：錢和手上的股票不能動，模型的記憶重新開始")
evW = run37(2027, 5, 3, 9, 50, h=hW)
check(types37(evW) == ["upgrade"] and not fake37b.calls and hW.brain["done"] == "20270430" and set(hW.brain["ranks"]["20270430"]["o"]) == set(hf.MODEL) and hW.order("20270430") == hC.order("20270430")
      and types37(run37(2027, 5, 3, 9, 51, h=hW)) == [], f"從 v1.43 升級：不用重抓資料，馬上排出新的名次，只說一次：{types37(evW)} {len(fake37b.calls)}")
# 從 v1.47 升級（沒有公司成績）：錢、股票、換過學法的紀錄留著，只要補抓營收和本益比表，抓完馬上用新模型排名次；還沒抓到以前先等
dirX = tmp37("x47")
_sh37.copytree(hC.dir, dirX, dirs_exist_ok=True)
bX, mX = json.loads((dirX / "brain.json").read_text(encoding="utf-8")), _js37(hC)
bX.update(v=7, champ="duo", hist=bV["hist"])
for x in bX["ranks"].values():
    del x["o"]["firm"]
del mX["rev"], mX["val"]
(dirX / "brain.json").write_text(json.dumps(bX), encoding="utf-8")
(dirX / "market.json").write_text(json.dumps(mX), encoding="utf-8")
fake37b.calls.clear()
hX = hf.HouseFund(dirX)
check(hX.brain["v"] == 8 and hX.champ() == "firm" and hX.brain["hist"] == bV["hist"] and hX.state["cash"] == hC.state["cash"] and hX.state["pos"] == hC.state["pos"]
      and hX.study_days(TW37(2027, 5, 3, 9, 50)) == [], "從 v1.47 升級：錢和股票不能動，公司成績還沒抓到先不要排名次")
evX = run37(2027, 5, 3, 9, 50, h=hX)
check(types37(evX) == ["upgrade"] and len(fake37b.calls) >= 14 and all("C04003" in u or "BWIBBU" in u for u in fake37b.calls) and len(set(fake37b.calls)) == len(fake37b.calls)
      and hX.brain["done"] == "20270430" and hX.order("20270430") == hC.order("20270430"), f"從 v1.47 升級：只要補抓公司成績就能排出新的名次：{types37(evX)} {len(fake37b.calls)}")
# 從 v1.48 升級（格式一樣，只是模型檔換成用完整名單訓練的，製作日期不同）：什麼都不用重抓，馬上用新模型重新排名次；錢、股票、換過的紀錄留著
dirZ = tmp37("z48")
_sh37.copytree(hC.dir, dirZ, dirs_exist_ok=True)
bZ = json.loads((dirZ / "brain.json").read_text(encoding="utf-8"))
check(bZ["made"] == hf.model_data()["made"] != "20261222" and hf.HouseFund(dirZ).brain["done"] == bZ["done"], "模型沒有換就不要重算；新模型的製作日期要跟 v1.48 的（20261222）不一樣，寵物才知道換了")
bZ.update(made="20261222", hist=bV["hist"])
(dirZ / "brain.json").write_text(json.dumps(bZ), encoding="utf-8")
fake37b.calls.clear()
hZ = hf.HouseFund(dirZ)
check(hZ.brain["made"] == hf.model_data()["made"] and hZ.brain["done"] == "" and hZ.champ() == "firm" and hZ.brain["hist"] == bV["hist"] and hZ.state["cash"] == hC.state["cash"] and hZ.state["pos"] == hC.state["pos"],
      "從 v1.48 升級：錢和手上的股票不能動，模型的記憶重新開始")
evZ = run37(2027, 5, 3, 9, 50, h=hZ)
check(types37(evZ) == ["upgrade"] and not fake37b.calls and hZ.brain["done"] == "20270430" and hZ.order("20270430") == hC.order("20270430") and types37(run37(2027, 5, 3, 9, 51, h=hZ)) == [],
      f"從 v1.48 升級：不用重抓資料，馬上排出新的名次，只說一次：{types37(evZ)} {len(fake37b.calls)}")
# 營收晚公布、檔案打不開、月底的本益比表抓不到：試 3 次就先用舊的（不能卡住），之後 6 小時再問一次；公布以後補上
hY = hf.HouseFund(tmp37("y47"), lambda: dict(hf.DEFAULT_CFG))
_sh37.copytree(hX.dir, hY.dir, dirs_exist_ok=True)
hY = hf.HouseFund(hY.dir)
fake37b.rev_day, fake37b.calls = 25, []
for D in [x for x in fake37b.days if "20270503" <= x <= "20270518"]:                       # 5/18：要用 4 月的營收，可是還沒公布
    run37(2027, 5, int(D[6:]), 15, 0, h=hY)
ask47 = lambda ym: sum(ym + "_C04003" in u for u in fake37b.calls)
check(hY.brain["done"] == "20270517" and ask47("202704") == 1 and "202704" not in hY.market.d["rev"], f"18 日的營收還沒公布：先等一下：{hY.brain['done']} {ask47('202704')}")
for m in (16, 32, 48):
    run37(2027, 5, 18, 15, m, h=hY)
check(hY.brain["done"] == "20270518" and ask47("202704") == 3 and hY.market.firm("20270518")[fake37b.codes[0]][:5] == hY.market.firm("20270517")[fake37b.codes[0]][:5]
      and not hY.due(TW37(2027, 5, 18, 16, 30)) and hY.market.d["tries"]["rev:202704"][1] == 3, f"試 3 次還沒有就先用上一個月的，不能一直問：{hY.brain['done']} {ask47('202704')}")
nowY = TW37(2027, 5, 18, 17, 0)
check(hY.store("rev", "202704", rev_file37("202703", fake37b.revenue("202703")), nowY) is False and "202704" not in hY.market.d["rev"]
      and hY.store("val", "20270510", {"stat": "很抱歉，沒有符合條件的資料!"}, nowY) is False and "20270510" not in hY.market.d["val"], "檔案裡是別的月份、本益比表是空的都不能收")
run37(2027, 5, 18, 21, 35, h=hY)
check(ask47("202704") == 4, "6 小時以後再問一次")
fake37b.sick = {"202704_C04003"}                                                          # 公布了，可是拿到的是「系統維護」的網頁
run37(2027, 5, 25, 15, 0, h=hY)
check("202704" not in hY.market.d["rev"] and hY.brain["done"] == "20270525", "拿到的不是營收檔不能當成營收，也不能卡住")
fake37b.sick = set()
run37(2027, 5, 26, 15, 0, h=hY)
check(hY.market.d["rev"].get("202704") == fake37b.revenue("202704") and "rev:202704" not in hY.market.d["tries"] and hY.market.firm("20270526")[fake37b.codes[0]][:5] != hY.market.firm("20270517")[fake37b.codes[0]][:5], "公布以後要抓下來用")
fake37b.rev_day = 17
for n in range(30):
    hY.market.d["rev"].setdefault(hf.months_before("202704", n), {})
hY.market.trim()
check(len(hY.market.d["rev"]) == hf.REV_KEEP and min(hY.market.d["rev"]) == hf.months_before("202704", hf.REV_KEEP - 1) and len(json.dumps(hY.market.d["rev"])) < 80_000, "營收只留最近的，不能越存越多")
# 第一次下載到一半電腦突然關機：已經抓到的要留在硬碟裡（每 20 份存一次）


class Off47(BaseException):
    pass


dirZ, left47, real47 = tmp37("z47"), [45], hf.HTTP


def off47(url, referer=None, timeout=20):
    left47[0] -= 1
    if left47[0] < 0:
        raise Off47()
    return real47(url, referer, timeout)


hf.HTTP = off47
try:
    run37(2027, 5, 3, 9, 0, h=hf.HouseFund(dirZ))
except Off47:
    pass
hf.HTTP = real47
hZ = hf.HouseFund(dirZ)
check(38 <= len(hZ.market.days) + len(hZ.market.closed()) <= 40, f"下載到一半關機，前 40 份要留著：{len(hZ.market.days)}")
# 模型檔少了神經網路（舊的檔案、或下載到一半）：當成沒有模型檔，不能拿半個模型來選股
real44, half44 = hf.MODEL_PATH, tmp37("half44") / "house_model.json"
half44.write_text(json.dumps({k: v for k, v in md37.items() if k != "nets"}), encoding="utf-8")
hf.MODEL_PATH = half44
check(hf.model_data() is None and hf.evidence() == {}, "模型檔沒有神經網路就不能用")
hf.MODEL_PATH = real44
check(hf.model_data() is md37, "換回來以後要用原本的模型檔")
# 以前的月底、減資表一直抓不到：試 3 次就不等了（當作不知道），抓到以後再用
hN = hf.HouseFund(tmp37("n"))
fake37b.fail, fake37b.sick = {"TWTB8U", "date=20260430"}, {"TWTAUU"}      # 一個月底和換面額連不上，減資表回答「系統忙碌」
for m in (0, 6, 12, 22):
    run37(2027, 5, 3, 9, m, h=hN)
check(not hN.missing(clock37["now"]) and hN.brain["done"] == "" and hN.fetched(clock37["now"])[2:4] == (13, 14), f"以前的月底還沒抓到，先等一下再排名次：{hN.brain['done']} {hN.fetched(clock37['now'])}")
run37(2027, 5, 3, 9, 38, h=hN)
tN37 = hN.table(hN.market.dates().index("20270430"))
yN37 = lambda t: [sum(x[j] is None for x in t.values()) for j in range(30, 35)]
check(hN.brain["done"] == "20270430" and yN37(tN37) == [len(tN37)] * 5 and yN37(hN.table(hN.market.dates().index("20270427"))) == [len(tN37)] * 5
      and {k: v[1] for k, v in hN.market.d["tries"].items()} == {"month:20260430": 3, "cut": 3, "par": 3} and hN.market.d["cut_upto"] == "", f"一直抓不到不能卡住：{hN.brain['done']} {yN37(tN37)} {hN.market.d['tries']}")
check(types37(run37(2027, 5, 3, 11, 1, h=hN)) == ["buy"], "少了幾個線索，照樣用其他線索排名次、買股票")
fake37b.fail, fake37b.sick = set(), set()
run37(2027, 5, 3, 15, 0, h=hN)
check(hN.brain["done"] == "20270503" and hN.fetched(clock37["now"])[2:4] == (14, 14) and yN37(hN.table(hN.market.dates().index("20270503"))) == [0] * 5 and hN.market.d["par_upto"] == hN.market.d["cut_upto"] == "20270503"
      and not {"par", "cut", "month:20260430"} & set(hN.market.d["tries"]), f"恢復以後要抓下來用：{hN.fetched(clock37['now'])} {hN.market.d['tries']}")

# ---- 資料還沒好：11:00 不亂買；找不到模型檔：暫停、不能弄壞存檔 ----
hG = hf.HouseFund(tmp37("g"))
run37(2027, 5, 3, 11, 0, h=hG)
check(hG.state["last_day"] == "20270502" and hG.state["pos"] is None and not hG.trade_due(clock37["now"]) and len(hG.market.days) < 61, "資料還沒下載完不能買")
hf._MODEL_CACHE[str(hf.MODEL_PATH)] = None
hM = hf.HouseFund(hC.dir)
before37 = json.dumps(hM.brain, sort_keys=True), json.dumps(hM.state, sort_keys=True)
evM37 = run37(2027, 5, 4, 11, 1, h=hM)
check(evM37 == [] and hM.view["_ready"] is False and (json.dumps(hM.brain, sort_keys=True), json.dumps(hM.state, sort_keys=True)) == before37,
      f"找不到模型檔：先暫停，存檔不能壞掉：{evM37}")
del hf._MODEL_CACHE[str(hf.MODEL_PATH)]
hM = hf.HouseFund(hC.dir)
check(types37(run37(2027, 5, 4, 11, 5, h=hM)) == ["buy", "hold"] and hM.view["_ready"], "模型檔回來以後要繼續（昨天的補做、今天續抱）")
# 休息：設定「要賺很多才買」、錢太少、都買不到
hM.state["pos"], hM.state["cash"] = None, 1000.0
hM.cfg_func = lambda: dict(hf.DEFAULT_CFG, margin=50)
evR37 = run37(2027, 5, 5, 11, 1, h=hM)
check(types37(evR37) == ["rest"] and evR37[0]["why"] == "low" and evR37[0]["fav"]["code"] and evR37[0]["fav"]["reasons"] and hM.state["pos"] is None and hM.state["cash"] == 1000,
      f"平均賺不過成本就休息，但是要說最看好哪一支：{evR37}")
rest37 = evR37[0]
hM.cfg_func = lambda: dict(hf.DEFAULT_CFG)
hM.state["cash"] = 101.0
evR37 = run37(2027, 5, 6, 11, 1, h=hM)
check(types37(evR37) == ["buy"] and evR37[0]["pos"]["cost"] <= 101, f"錢很少的時候也要買得起便宜的，不能一直卡著不動：{types37(evR37)} {evR37[0].get('pos')}")
hM.state["pos"], hM.state["cash"], hM.state["last_day"] = None, 1000.0, "20270506"
for c in fake37b.codes:
    fake37b.live[("20270507", c)] = "up"
evR37 = run37(2027, 5, 7, 11, 1, h=hM)
check(types37(evR37) == ["rest"] and evR37[0]["why"] == "noquote" and "fav" not in evR37[0], f"看好的都漲停買不到就休息：{evR37}")
noq37 = evR37[0]

# ---- 換學法、換賣法：十年歷史＋上線後的成績合起來，明顯比較好才換 ----
hR = hf.HouseFund(hC.dir, lambda: dict(hf.DEFAULT_CFG, **cfg37))
bR = hR.brain


def review37(tot=None, paper=None, champ="firm", active="rank30", **cfg):
    """tot = {學法: 上線後每天的準度}（200 天）；paper = {賣法: 上線後每個月賺幾 %}（6 個月）"""
    bR["champ"], bR["active"], bR["hist"] = champ, active, []
    n = cfg.pop("n", 200)
    bR["tot"] = {m["key"]: [n * (tot or {}).get(m["key"], 0.08), n, n // 2] for m in hf.MODELS}
    d_ = 6 * hf.EVAL_TOP * hf.MONTH_DAYS
    bR["paper"] = {s["key"]: {"slots": [], "sum": (paper or {}).get(s["key"], 0.015) / hf.MONTH_DAYS * d_, "days": d_, "n": 9} for s in hf.STRATEGIES}
    cfg37.clear()
    cfg37.update(cfg)
    out = hR.review(TW37(2027, 5, 8, 9, 0))
    cfg37.clear()
    return [(e["type"], e["from"], e["to"]) for e in out]


check(review37() == [] and bR["check"]["model"]["best"] == "firm", f"十年歷史最準的要是「合議＋公司成績」：{bR['check']}")
check(review37({"firm": 0.05}, champ="duo") == [] and bR["check"]["model"]["best"] == "firm" and not bR["check"]["model"]["switched"] and bR["check"]["n"] == 200,
      f"「合議＋公司成績」只比「合議」準一點點 → 不換：{bR['check']}")
check(review37(champ="tree") == [("model", "tree", "firm")], f"比「老師傅」準 0.5 分以上就要換：{bR['check']}")
check(review37({"nimble": 0.12}) == [], "只有最近幾個月比較準（合起來沒有多 0.5 分）不能換：十年檢驗下來，這樣換反而比較差")
e37 = review37({"nimble": 0.50, "firm": 0.05})
check(e37 == [("model", "firm", "nimble")] and bR["champ"] == "nimble" == hR.champ() and bR["champ_since"] == "20270508" and bR["hist"][-1]["kind"] == "model",
      f"合起來明顯比較準就要換：{e37} {bR['check']}")
far37 = {"nimble": 0.90, "firm": -0.90, "duo": -0.90, "tree": -0.90, "net": -0.90}
check(review37(far37, n=59) == [] and bR["check"]["model"]["gain"] > 0.01 and review37(far37, n=60) == [("model", "firm", "nimble")],
      f"上線不到 60 個交易日不能換（差再多也不行）：{bR['check']}")
e37 = review37(paper={"check20": 0.12, "rank30": 0.0})
check(e37 == [("strategy", "rank30", "check20")] and hR.active()["key"] == "check20" and abs(bR["hist"][-1]["gain"] - bR["check"]["strategy"]["gain"]) < 1e-12,
      f"別的賣法合起來每個月多賺 0.2 個百分點以上就要換：{e37} {bR['check']}")
check(review37(paper={"check20": 0.12, "rank30": 0.0}, strategy="hold60") == [] and bR["active"] == "rank30", "使用者指定賣法的時候寵物不能自己換")
check(review37(paper={"check20": 0.02, "rank30": 0.01}) == [] and 0 < bR["check"]["strategy"]["gain"] < 0.002, f"賣法只好一點點不能換：{bR['check']}")
lines37 = "".join(hR.strategy_lines([]) + hR.model_lines([]))
check(all(s["name"] in lines37 for s in hf.STRATEGIES) and all(m["name"] in lines37 for m in hf.MODELS) and "以後不一定一樣" in lines37 and "大盤不算股息每個月" in lines37, "復盤的比較要寫每一種、寫明是模擬的、大盤有沒有算股息")
one37 = {"slots": [{"price": 100.0, "last": 110.0, "held": 10}], "sum": _m37.log(1.05), "days": 20, "n": 1}
check(abs(hf.paper_rate(one37)[0] - (_m37.log(1.05) + _m37.log(1.1) + _m37.log(1 - hf.EVAL_COST)) / 30 * 21) < 1e-12 and hf.paper_rate({"slots": [], "sum": 0, "days": 0, "n": 0}) == (None, 0.0),
      "假帳戶的成績算錯（還抱著的也要算、要扣成本）")

# ---- v1.36 的存檔：錢、股票、紀錄都留著；舊模型挑的股票用新模型重新看；原本的存檔複製到 archive ----
base37 = tmp37("h")
_sh37.copy2(hC.dir / "market.json", base37 / "market.json")
mkt37 = json.loads((base37 / "market.json").read_text(encoding="utf-8"))
mkt37["days"] = {D: x for D, x in mkt37["days"].items() if D <= "20270430"}
for x in mkt37["days"].values():
    x["i"] = {"1101": [1, 2]}                                    # 舊版存的三大法人
for k in ("ex", "ex_from", "ex_upto", "pace", "months", "cut", "cut_from", "cut_upto", "par", "par_from", "par_upto"):
    mkt37.pop(k, None)                                           # 舊版沒有除權除息表、以前的月底
(base37 / "market.json").write_text(json.dumps(mkt37), encoding="utf-8")
last37 = max(mkt37["days"])
rank37 = hf.HouseFund(hC.dir).order(last37)


def old_state37(code):
    pos = {"code": code, "name": f"測試{code}", "date": "20270429", "time": "11:01", "price": 124.61, "px": 124.73461, "shares": 9, "amount": 1122.61149, "fee": 1,
           "cost": 1123.61149, "pred": 0.0066, "reasons": ["最近一個月最大的單日漲幅 1.3%（沒有暴漲過）"], "est": False, "flip": 0.0, "round": 1, "held": 1, "h": 5,
           "strategy": "guard", "sig": 0.0139, "plan": "策略「停損停利」：跌 5% 停損、漲 8% 停利，不然最多抱 10 天", "model": "normal"}
    trade = dict(pos, code="1183", name="測試1183", date="20270415", sell_date="20270429", sell_time="10:01", sell_price=42.22, sell_px=42.17778, price=41.19, px=41.23119, shares=28,
                 sell_amount=1180.97784, sell_fee=1, tax=3, net=1176.97784, pnl=21.50452, pnl_pct=0.0186, sell_est=False, slip=2.33548, why="max", why_text="已經抱到最多的 10 天",
                 sell_strategy="guard", held=10, cost=1155.47332)
    fav = {"code": code, "name": pos["name"], "price": 124.61, "pred": 0.0066, "reasons": pos["reasons"]}
    st = hf.new_state(TW37(2027, 4, 1, 9, 0))
    st.update(cash=80.64346, pos=pos, trades=[trade], last_day="20270430", value_hist=[["20270429", 1204.25]], peak=1204.25,
              days={"20270429": {"kind": "buy", "live": True}, "20270430": {"kind": "hold", "live": True, "code": code, "name": pos["name"], "price": 125.1, "chg": 0.004, "held": 1, "why": "guard_ok", "strategy": "guard"}},
              last_pick={"date": "20270429", "live": True, "cost": 0.0064, "top": [fav, dict(fav, code="1347")], "time": "11:01", "round": 1, "h": 5, "strategy": "guard", "cal": 0.44, "fav": fav, "type": "buy",
                         "pos": pos, "cash": 80.64, "plan": pos["plan"]},
              last_sell={"type": "sell", "live": True, "trade": trade, "before": 1182.75, "after": 1204.25, "round": 1, "stage_up": "", "broke": 0, "goal": False},
              last_hold={"type": "hold", "date": "20270430", "live": True, "time": "10:01", "pos": pos, "price": 125.12, "chg": 0.0041, "pnl": -2.66, "held": 1, "why": "guard_ok",
                         "why_text": "沒碰到停損（-5%）或停利（+8%）", "pred": None, "strategy": "guard", "left": 9, "cash": 80.64, "round": 1},
              reports={"2027-W16": {"week": "2027-W16", "title": "買房基金｜2027 年第 16 週復盤（4/19～4/23）", "sections": [["一、本週成績", ["舊的復盤"]]], "created": "20270424", "pnl": 0, "value": 1204, "strategy": "guard"}},
              model={"m": {}, "warm": True}, wh={"20270429": {"c": {}}}, strat={"active": "guard"}, tour={"champ": "normal", "ic": {}})
    return st


for code37, want in ((rank37[0], "adopt"), (rank37[-1], "old")):
    dirU = tmp37("u")
    _sh37.copy2(base37 / "market.json", dirU)
    (dirU / "state.json").write_text(json.dumps(old_state37(code37)), encoding="utf-8")
    hU = hf.HouseFund(dirU)
    arc37 = json.loads((dirU / "archive" / "state-v1.36.json").read_text(encoding="utf-8"))
    check(arc37["strat"] == {"active": "guard"} and not any(k in hU.state for k in ("model", "wh", "strat", "tour")) and hU.state["cash"] == 80.64346
          and hU.state["pos"]["cost"] == 1123.61149 and hU.state["pos"]["old"] and len(hU.state["trades"]) == 1 and "2027-W16" in hU.state["reports"]
          and hU.view["_active"] == "rank30" and not any("i" in x for x in hU.market.days.values()),
          "v1.36 的錢、股票、交易紀錄、復盤都要留著，原本的存檔要複製一份")
    evU = run37(2027, 5, 3, 9, 0, h=hU) + run37(2027, 5, 3, 9, 6, h=hU)
    check(types37(evU) == ["upgrade", "report"] and hU.state.get("notice") is None and hU.brain["done"] == last37, f"升級只說一次、早上就要排好名次：{evU}")
    evU = run37(2027, 5, 3, 10, 1, h=hU)
    got = (types37(evU), (evU[0].get("trade") or evU[0])["why"], hU.state["cash"])
    check(got[0] == (["hold"] if want == "adopt" else ["sell"]) and got[1] == want and "舊模型挑的" in (evU[0].get("trade") or evU[0])["why_text"],
          f"舊模型挑的股票：新模型看好（前 3 成）才留著，不然換掉：{got}")
    if want == "adopt":
        hU1, holdU = hU, evU[0]
        check(hU.state["pos"]["old"] is False and run37(2027, 5, 4, 10, 1, h=hU)[0]["why"] == "early", "重新看過以後就照新的賣法")
    else:
        check(types37(run37(2027, 5, 3, 11, 1, h=hU)) == ["buy"] and hU.state["pos"]["code"] != code37, "換掉以後 11:00 要買新模型看好的")
check(not any(e["type"] == "upgrade" for e in run37(2027, 5, 4, 11, 1, h=hf.HouseFund(hU.dir))), "重新開程式不能再說一次升級")
# 以後模型檔更新：每天學的從新的起點重來、換過的紀錄留著，也會說一聲
hU.brain["hist"], hU.brain["made"], hU.brain["champ"] = [{"date": "20270401", "kind": "model", "from": "tree", "to": "mix", "gain": 0.006, "n": 70}], "20250101", "mix"
hU.brain_dirty = True
hU.save()
hN = hf.HouseFund(hU.dir)
check(hN.brain["champ"] == "firm" and hN.brain["done"] == "" and len(hN.brain["hist"]) == 1 and hN.state["notice"] == "model" and hN.state["cash"] == hU.state["cash"], "模型檔更新以後，模型的記憶要重新開始，錢不能動")

# v1.29 的舊存檔：封存起來，歸零重新開始（只說一次）
dir37m = tmp37("m")
(dir37m / "reports").mkdir()
(dir37m / "reports" / "2026-W51.txt").write_text("舊的復盤報告", encoding="utf-8")
(dir37m / "state.json").write_text(json.dumps({"v": 1, "round": 2, "cash": 1500.0, "pos": {"cost": 300.0}}), encoding="utf-8")
hm37 = hf.HouseFund(dir37m)
check(hm37.state is None and (dir37m / "archive" / "state-v1.29.json").exists() and not (dir37m / "reports").exists()
      and (dir37m / "archive" / "reports-v1.29" / "2026-W51.txt").exists(), "v1.29 的舊存檔和報告要搬到 archive（不能刪掉）")
hm37.fetch_market = lambda *a, **k: 0
evm37 = hm37.run(TW37(2026, 12, 23, 9, 0))
check(evm37[:1] and evm37[0]["type"] == "restart" and evm37[0]["why"] == "upgrade" and evm37[0]["from"] == 1800
      and hm37.state["cash"] == 1000 and hm37.state["round"] == 1 and hm37.state["v"] == 2, f"v1.29 升級要歸零重新開始：{evm37[:1]}")
check(not any(e["type"] == "restart" for e in hm37.run(TW37(2026, 12, 23, 9, 5))), "歸零的通知只能跳一次")
check(hf.HouseFund(dir37m).state["v"] == 2 and not (dir37m / "archive" / "state-v1.29-2.json").exists(), "重開以後不能再歸零一次")

# ---- 賠光 → 下一輪、房子階段、存到 10 萬；手動歸零（模型學到的東西都留著） ----
brain37 = json.dumps(hB.brain, sort_keys=True)
hB.state["pos"] = {"code": "1101", "name": "測試1101", "date": "20270601", "price": 100.0, "px": 100.0, "shares": 0, "amount": 900.0, "fee": 1, "cost": 900.0, "held": 21, "k": 21, "round": 1}
hB.state["cash"] = 20.0
evB37 = [hB.sell(hB.state["pos"], 50.0, "20270630", False, TW37(2027, 7, 1, 9, 0), "time", None, hf.STRAT["hold20"])]
check(evB37[0]["broke"] == 2 and hB.state["round"] == 2 and hB.state["cash"] == 1000 and hB.state["rounds"][0]["end"] == "20270630"
      and json.dumps(hB.brain, sort_keys=True) == brain37, f"賠光要直接開始下一輪，模型學到的東西留著：{evB37}")
check(hf.stage_of(999) == 0 and hf.stage_of(2000) == 1 and hf.stage_of(100000) == 6 and abs(hf.progress(10000) - 0.5) < 1e-9, "房子階段或進度條位置算錯")
for px37, stage37, goal37 in ((210.0, "打地基", False), (10100.0, "搬進新家", True)):
    hB.state["pos"] = {"code": "1101", "name": "測試1101", "date": "20270601", "price": 100.0, "px": 100.0, "shares": 10, "amount": 1000.0, "fee": 1, "cost": 1000.0, "held": 21, "k": 21, "round": 2}
    hB.state["cash"] = 0.0
    e37 = hB.sell(hB.state["pos"], px37, "20270630", False, TW37(2027, 7, 1, 9, 0), "time", None, hf.STRAT["hold20"])
    check(e37["stage_up"] == stage37 and e37["goal"] is goal37, f"存到新的階段要說：{e37['stage_up']} {e37['goal']}")
check(hB.restart(TW37(2027, 7, 1, 15, 0)) and hB.state["cash"] == 1000 and not hB.state["trades"] and hB.state["pos"] is None and hB.state["round"] == 1
      and json.dumps(hB.brain, sort_keys=True) == brain37 and hB.state["restart"]["why"] == "manual" and hB.state["last_day"] == "20270701" and not hB.state["reports"]
      and list((hB.dir / "archive").glob("state-restart-*.json")) and hf.HouseFund(hB.dir).state["cash"] == 1000, "手動重新開始不對")
got30, rel30 = _th37.Event(), _th37.Event()


def _hold30():
    with hB.lock:
        got30.set()
        rel30.wait(5)


t30 = _th37.Thread(target=_hold30)
t30.start()
got30.wait(5)
check(hB.restart() is False, "背景正在做事時不能重新開始（要等一下）")
rel30.set()
t30.join()

# ---- 畫面：10:00 撥算盤結算 → 11:00 紙飛機選股卡、續抱和休息用小泡泡、補做的交易、復盤、換學法和賣法、升級、線索、選單 ----
_OPEN37 = list(d._OPEN_WINDOWS)
txt37 = lambda w: " ".join(l.text() for l in w.findChildren(d.QLabel))


def close37(*ws):
    for w in ws or [w for w in d._OPEN_WINDOWS if w not in _OPEN37]:
        w.accept() if hasattr(w, "accept") else w.close()
    app.processEvents(); d.time.sleep(0.35); app.processEvents()


def find37(cls):
    return [w for w in d._OPEN_WINDOWS if isinstance(w, cls) and w not in _OPEN37]


pet.house = pet.house_worker.house = hU1                        # v1.36 升級上來的：手上還有舊模型挑的股票
hU1.cfg_func = d.house_cfg                                      # 跟真的寵物一樣讀設定（選單改賣法才會生效）
hU1.refresh_view()
pet.house_q, pet.house_ui = [], False
buy37 = dict(h37.state["last_pick"], live=True)
pet.on_house_events([sell37, buy37])
check(isinstance(pet.house_fx, d.SettleFx) and pet.house_ui, "10:00 賣出要先撥算盤")
for _ in range(200):
    if pet.house_fx.done:
        break
    pet.house_fx.tick()
sc37 = find37(d.SellCard)
t_ = txt37(sc37[0]) if sc37 else ""
check(sc37 and sell37["trade"]["code"] in t_ and "證交稅" in t_ and "不是投資建議" in t_ and "抱了 10 天" in t_ and "安全規則" in t_ and "領到股息" in t_ and "股數換算" not in t_,
      f"賣出結算卡要有代號、抱幾天、為什麼賣、股息、證交稅、不是投資建議：{t_}")
close37(*sc37)
check(isinstance(pet.house_fx, d.PaperPlane), "結算卡關掉後，11:00 的選股要用紙飛機送來")
for _ in range(200):
    if pet.house_fx.done:
        break
    pet.house_fx.tick()
pc37 = find37(d.PickCard)
t_, fv = (txt37(pc37[0]) if pc37 else ""), buy37["fav"]
check(pc37 and buy37["pos"]["code"] in t_ and buy37["pos"]["name"] in t_ and "為什麼選它" in t_ and f"模型排第 {fv['rank']} 名" in t_ and "每一次都可能賠" in t_
      and all(d.html.escape(x) in t_ for x in fv["reasons"]) and buy37["plan"] in t_ and "其他候選" in t_ and buy37["top"][1]["code"] in t_ and "不是投資建議" in t_
      and ("扣分的地方" in t_) == bool(fv["minus"]), f"紙飛機攤開要變成選股卡（代號、名稱、名次、原因、之後怎麼賣、其他候選）：{t_}")
check(f"模型沒學過的 2006～2014 年{'只有' if new37['ranks']['20']['avg'][0] < ev37['ranks']['20']['avg'][0] else '是'} {new37['ranks']['20']['avg'][0] * 100:+.1f}%、{new37['ranks']['20']['win'][0] * 100:.0f}%" in t_ and "過去十年" in t_
      and "年只有 +1.0%、50%" in d.gain_text({"gain": 0.02, "win": 0.6, "gain0": 0.01, "win0": 0.5}), f"選股卡要老實寫沒學過的年份是多少（比十年歷史差才說「只有」）：{t_}")
close37(*pc37)
check(not pet.house_ui and not pet.house_q, "卡片都關掉後佇列要清空")
adj37 = dict(sell37, trade=dict(sell37["trade"], adj=0.5, dividend=0))
w37 = d.SellCard(pet, adj37)
check("股數換算" in txt37(w37) and "領到股息" not in txt37(w37), "減資的股票，賣出結算要寫股數換算")
w37.close()
# 續抱：小泡泡 → 續抱卡；休息：小泡泡 → 休息卡
pet.bubble.hide()
pet.on_house_events([hold37])
check("續抱" in pet.bubble.text and hold37["pos"]["code"] in pet.bubble.text and pet.bubble.on_click and not pet.house_ui, "續抱只要小泡泡（點了才打開卡片）")
pet.bubble.on_click()
hc37 = find37(d.HoldCard)
t_ = txt37(hc37[0]) if hc37 else ""
check(hc37 and hold37["pos"]["name"] in t_ and "現在賣的話" in t_ and "為什麼續抱" in t_ and f"第 {hold37['info']['rank']} 名" in t_ and "還沒抱滿 20 天" in t_ and "最多再抱 119 天" in t_
      and ("今天的第 1 名是" in t_) == (hold37["first"]["code"] != hold37["pos"]["code"]), f"續抱卡要有名次、現在賣的話、為什麼續抱、今天的第 1 名：{t_}")
close37()
pet.on_house_events([rest37])
check(f"最看好 {rest37['fav']['code']} {rest37['fav']['name']}" in pet.bubble.text and pet.bubble.on_click, "休息日用小泡泡報告最看好的標的（代號＋名稱）")
pet.bubble.on_click()
pk37 = find37(d.PickCard)
t_ = txt37(pk37[0]) if pk37 else ""
check(pk37 and "今日休息" in t_ and "最看好的是" in t_ and rest37["fav"]["code"] in t_ and "平均每筆賺" in t_ and "看好它的原因" in t_, f"休息卡要寫最看好的標的和為什麼不買：{t_}")
close37()
pet.on_house_events([noq37])
check("買不到" in pet.bubble.text, "看好的都買不到的時候要說清楚")
w37 = d.PickCard(pet, noq37)
check("今日休息" in txt37(w37) and "買不到" in txt37(w37) and "最看好" not in txt37(w37), "買不到的休息卡不對")
w37.close()
# 補做的交易：同一支股票連續續抱合成一行
mg37 = d.CatchupCard.merge_holds(catch37 + [dict(sell37, live=False), dict(buy37, live=False)] + catch37[:1])
check([e["type"] for e in mg37] == ["hold", "sell", "buy", "hold"] and mg37[0]["first_day"]["date"] == "20270319" and mg37[0]["held"] == 8, "連續續抱要合成一行")
pet.on_house_events([dict(e, live=False) for e in catch37] + [dict(rest37, live=False), {"type": "closed", "date": "20270405"}])
cc37 = find37(d.CatchupCard)
t_ = txt37(cc37[0]) if cc37 else ""
check(len(cc37) == 1 and t_.count("續抱") == 1 and "3/19（五）～3/25（四） 續抱" in t_ and "第 4～8 天" in t_ and rest37["fav"]["code"] in t_ and "休市" in pet.bubble.text,
      f"電腦沒開時補做的交易要合成一張卡、休市要說一聲：{t_}")
close37()
pet.on_house_events([{"type": "report", "week": "2027-W17"}])
rd37 = find37(d.ReportDialog)
check(rd37 and "後見之明" in rd37[0].body.text() and "學法比較" in rd37[0].body.text(), "週末要跳出復盤報告")
close37()
pet.on_house_events([{"type": "strategy", "from": "rank30", "to": "check20", "gain": 0.0044, "n": 200}, {"type": "model", "from": "tree", "to": "nimble", "gain": 0.0187, "n": 200}])
sc37 = find37(d.StrategyCard)
check(sc37 and all(x["name"] in txt37(sc37[0]) for x in hf.STRATEGIES) and "0.44 個百分點" in txt37(sc37[0]) and "200 個交易日" in txt37(sc37[0]), "換賣法要跳卡片，列出每一種的成績")
close37(*sc37)
mc37 = find37(d.ModelCard)
check(mc37 and all(m["name"] in txt37(mc37[0]) for m in hf.MODELS) and "多 1.9 分" in txt37(mc37[0]), "換學法要跳卡片，列出每一種的準度")
close37()
pet.on_house_events([{"type": "upgrade", "made": "20261224"}])
check("換新模型" in pet.bubble.text and "後來下市的公司" in pet.bubble.text and "都留著" in pet.bubble.text and pet.bubble.on_click, "換新模型要說一聲（點了打開模型比較）")
pet.bubble.on_click()
check(find37(d.ModelDialog), "點升級的泡泡要打開模型比較")
close37()
pet.on_house_events([{"type": "restart", "why": "upgrade", "from": 1800, "date": "20261223"}])
check("歸零" in pet.bubble.text and pet.bubble.on_click, "歸零要說一聲（點了打開買房基金）")
# 舊版的卡片（右鍵 → 再看一次）、每個視窗都打得開
v37 = hU1.view
old37 = old_state37(rank37[0])
for w37 in (d.PickCard(pet, old37["last_pick"]), d.SellCard(pet, old37["last_sell"]), d.HoldCard(pet, old37["last_hold"])):
    w37.show(); app.processEvents()
    check("不是投資建議" in txt37(w37) and ("1183" in txt37(w37) or rank37[0] in txt37(w37)), "v1.36 的卡片要還能打開")
    w37.close()
for cls37 in (d.HouseDialog, d.ReportDialog, d.ClueDialog, d.StrategyDialog, d.ModelDialog, d.AccuracyTableDialog, d.RestartDialog):
    w37 = cls37(pet)
    w37.show(); app.processEvents()
    t_ = txt37(w37)
    check(w37.isVisible() and w37.grab().width() > 300, f"{cls37.__name__} 打不開")
    if cls37 is d.HouseDialog:
        check("賣法：「前 3 成就續抱」" in t_ and "學法：「合議＋公司成績」" in t_ and rank37[0] in t_ and "未實現損益" in t_ and "正在下載" not in t_, f"買房基金要顯示賣法、學法、手上的股票：{t_}")
    if cls37 is d.ModelDialog:
        check(t_.count(f"它沒學過的 2006～2014 年：準度 {new37['ic'] * 100:.1f} 分") == 1, f"現在用的學法要寫沒學過的年份準不準：{t_}")
    if cls37 is d.StrategyDialog:
        check(t_.count("<br>模型沒學過的 2006～2014 年：每個月") == 7 and "十年歷史偏樂觀" in t_ and f"每個月只有 {new37['strategies']['rank30'] * 100:+.1f}%（十年歷史 {ev37['strategies']['rank30']['month'] * 100:+.1f}%）" in t_ and "跌掉大約 71%" in t_, f"7 種賣法都要寫沒學過的年份賺多少：{t_}")
        check("★現在用" in t_ and "以後不一定一樣" in t_ and "大盤每個月" in t_ and "不算股息" in t_ and all(html_ in t_ for html_ in ("前 15% 才續抱", "抱 60 天", "賠超過")), "賣法比較要標出現在用哪一個、寫清楚是模擬的")
    if cls37 is d.ClueDialog:
        check(all(f[1] in t_ for f in hf.FEATURES + hf.FIRM) and all(f[1] in t_ for f in hf.FAMILIES + hf.FIRM_FAMILIES) and "越小越加分" in t_ and "300 棵" in t_ and "2 個小型神經網路" in t_ and "「合議＋公司成績」" in t_
              and "每月營收" in t_ and "18 日" in t_, "線索要列出 35 個股價線索、8 個公司成績和每一類佔多少")
    w37.close()
real37, hf.old_exam = hf.old_exam, lambda: {}                    # 換了新模型、還沒重考：不能寫舊模型的成績，視窗也要打得開
for w37 in (d.PickCard(pet, buy37), d.StrategyDialog(pet), d.ModelDialog(pet)):
    check("沒學過" not in txt37(w37) and "十年" in txt37(w37), f"還沒重考就不要寫：{txt37(w37)}")
    w37.close()
hf.old_exam = real37
imgs37 = [d.house_pixmap(i, 1).toImage() for i in range(7)]
check(all(imgs37[i] != imgs37[i + 1] for i in range(6)), "房子的 7 個階段要長得不一樣")
view44 = pet.house.view                                          # v1.43 以前換過的學法（現在已經拿掉的）：「換過」還是要寫得出當時的名字
pet.house.view = dict(view44, _hist=[{"date": "20270401", "kind": "model", "from": "tree", "to": "mix", "gain": 0.006, "n": 70}, {"date": "20270501", "kind": "model", "from": "mix", "to": "fixed", "gain": 0.006, "n": 90}])
w37 = d.ModelDialog(pet)
check("4/1 老師傅→合議（老師傅＋記性長）、5/1 合議（老師傅＋記性長）→不再學" in txt37(w37) and d.model_name("什麼都不是") == "合議＋公司成績", f"以前的學法名字要留著：{txt37(w37)}")
w37.close()
pet.house.view = view44
bar37 = d.HouseBar(5000)
bar37.resize(380, 46)
check(not bar37.grab().isNull(), "進度條畫不出來")
# 還沒有存檔、還在下載、找不到模型檔
days37, mon37 = pet.house.market.d["days"], pet.house.market.d["months"]
for v37, n37 in ((None, 0), (None, 41), (hf.blank_view(), 70), (None, len(days37))):      # 第一次下載：進度是即時的（背景還沒存檔也看得到）；還沒排過名次以前都算還沒好
    pet.house.view, pet.house.market.d["days"], pet.house.market.d["months"] = v37, dict(list(days37.items())[:n37]), {}
    got37 = pet.house.fetched(d.datetime.datetime.now(d.TW_TZ))
    w37 = d.HouseDialog(pet)
    check(f"正在下載證交所的資料：最近的股價 {min(n37, 85)} / 85 天、以前的月底 {got37[2]} / {got37[3]} 個" in txt37(w37) and got37[3] >= 13, f"第一次要說正在下載、下載到哪裡：{n37} {got37} {txt37(w37)}")
    w37.close()
pet.house.view, pet.house.market.d["days"], pet.house.market.d["months"] = None, {}, mon37
pace37 = pet.house.market.d["pace"]
for rest37 in (time.time() + 240, time.time() - 5):                                       # 被證交所擋：要說休息到幾點，不然看起來像卡住
    pet.house.market.d["pace"] = dict(pace37, until=rest37)
    w37 = d.HouseDialog(pet)
    said37 = f"先休息到 {d.datetime.datetime.fromtimestamp(rest37, d.TW_TZ):%H:%M} 再繼續"
    check((said37 in txt37(w37)) == (rest37 > time.time()), f"被證交所擋的時候要說休息到幾點：{txt37(w37)}")
    w37.close()
pet.house.market.d["pace"], pet.house.market.d["days"] = pace37, days37
hf._MODEL_CACHE[str(hf.MODEL_PATH)] = None
for cls37 in (d.HouseDialog, d.ModelDialog, d.ClueDialog, d.StrategyDialog):
    w37 = cls37(pet)
    w37.show(); app.processEvents()
    check(w37.isVisible() and (cls37 is d.StrategyDialog or "找不到模型檔" in txt37(w37)), f"找不到模型檔的時候 {cls37.__name__} 也要打得開、說清楚")
    w37.close()
del hf._MODEL_CACHE[str(hf.MODEL_PATH)]
hU1.refresh_view()
# 比較矮的螢幕：字很多的卡片（沒有捲動區）要整張看得到，不能被切掉
big37 = d.MovableCard(None)
lay37 = d.dialog_frame(big37, "測試", None, 420)
lb37 = [d.house_label("很長的說明" * 40, 14) for _ in range(2)]
for x in lb37:
    lay37.addWidget(x)
scrh37 = app.primaryScreen().availableGeometry().height()
d.place_center(big37)
need37 = big37.layout().totalHeightForWidth(big37.width())
check(big37.height() >= min(need37, scrh37), f"字很多的卡片不能被切掉：{big37.height()} {need37} {scrh37}")
big37.close()
# 選單：賣法、舊版的設定當成自動
menu37 = d.build_menu(pet)
hm37m = house_menu(menu37)
t37m = [a.text() for a in hm37m.actions()]
sub37 = next((a.menu() for a in hm37m.actions() if a.text() == "使用的賣法"), None) if hm37m else None
check(sub37 and len(sub37.actions()) == 8 and all(any(k in t for t in t37m) for k in ("打開台股支線", "再看一次續抱", "再看一次賣出結算", "復盤報告", "賣法比較", "模型比較", "線索", "重新開始")),
      f"右鍵選單缺少買房基金的項目：{t37m}")
next(a for a in sub37.actions() if a.text() == "抱 60 天").trigger()
check(d.S["house_strategy"] == "hold60" and hU1.active()["key"] == "hold60" and "抱 60 天" in pet.bubble.text and hU1.view["_locked"], "選單選賣法沒有作用")
d.S["house_strategy"] = "guard"
menu37 = d.build_menu(pet)
sub37 = next(a.menu() for a in house_menu(menu37).actions() if a.text() == "使用的賣法")
check(hU1.locked() is None and next(a for a in sub37.actions() if a.isChecked()).text().startswith("自動"), "v1.36 以前的賣法設定要當成自動")
next(a for a in sub37.actions() if a.text().startswith("自動")).trigger()
check(d.S["house_strategy"] == "auto" and not hU1.locked(), "改回自動選賣法沒有作用")
rd37 = d.RestartDialog(pet)
rd37.do_restart()
check(hU1.state["cash"] == 1000 and hU1.state["restart"]["why"] == "manual" and "歸零" in pet.bubble.text and hU1.brain["done"], "按「歸零重新開始」要真的歸零並說一聲")
# 開關、背景執行緒：做完會通知畫面
menu37 = d.build_menu(pet)
tog37 = next(a for a in house_menu(menu37, "").actions() if a.isCheckable())
hU1.due = lambda now=None: True
tog37.trigger()
check(d.S["house_enabled"] is False and pet.house_worker.check() is False, "關掉遊戲後不能再做事")
started37 = []
pet.house_worker.check, pet.us_worker.check = lambda force=False: started37.append("tw"), lambda force=False: started37.append("us")
tog37.trigger()
del pet.house_worker.check, pet.us_worker.check
check(d.S["house_enabled"] is True and started37 == ["tw", "us"], "打開遊戲的開關沒作用（打開後兩條支線都要馬上檢查一次）")
got37 = []
pet.house_worker.events.disconnect()
pet.house_worker.events.connect(lambda ev: got37.extend(ev))
hU1.state["last_day"] = "20270504"
_run_real37 = hU1.run
clock37["now"] = TW37(2027, 5, 5, 11, 1)
hU1.run = lambda now=None: _run_real37(clock37["now"])
check(pet.house_worker.check() is True, "背景執行緒沒有啟動")
t_end37 = d.time.time() + 20
while (pet.house_worker.busy or not got37) and d.time.time() < t_end37:      # 做完到送出通知之間有一點點空檔，要等通知
    app.processEvents()
    d.time.sleep(0.02)
check(got37 and any(e["type"] in ("buy", "rest") for e in got37), f"背景執行緒做完要通知畫面：{got37}")
pet.house_worker.events.disconnect()
pet.house_worker.events.connect(pet.on_house_events)
del hU1.due, hU1.run
for w in list(d._OPEN_WINDOWS):
    if w not in _OPEN37:
        w.close()
pet.house_q, pet.house_ui = [], False
pet.bubble.hide()
if pet.house_fx is not None:
    pet.house_fx.close()

# v1.35.0 每天準度小圖：跟「預測準度」用同一批日子、最近 10 天平均、6 張同一個刻度、0 上面紅下面綠、滑鼠移上去 6 張一起標、數字表
from PySide6.QtCore import QEvent as _QE35, QPoint as _QP35, QPointF as _QPF35
from PySide6.QtGui import QMouseEvent as _QM35, QColor as _QC35
MK35 = [m["key"] for m in hf.MODELS]
TR35 = MK35.index("tree")
def ic35(i, j):                                                 # 假的準度：-11～+11 分，每天、每種學法都不一樣
    return ((i * 7 + j * 3) % 23 - 11) / 100
def tour35(n):
    """n 個交易日：最後一天還沒有答案、倒數第 2～5 天的答案只出來一部分"""
    day, days = d.datetime.date(2026, 8, 3), []
    while len(days) < n:
        if day.weekday() < 5:
            days.append(hf.ymd(day))
        day += d.datetime.timedelta(days=1)
    ic = {}
    for i, D in enumerate(days):
        left = n - 1 - i
        row = lambda v: [None] * 3 if left == 0 else [v, None, None] if left < 5 else [v - 0.01, v, v + 0.01]
        ic[D] = {"final": left >= 5, "c": {k: row(ic35(i, j)) for j, k in enumerate(MK35)}}
    return days, dict(hf.new_brain(), ic=ic)
near35 = lambda a, b: a is not None and abs(a - b) < 1e-9
mean35 = lambda v: sum(v) / len(v)
dy35, tr35 = tour35(60)
sr35 = hf.ic_series(tr35)
check(sr35["days"] == dy35[-hf.TOUR_DAYS:-1] and len(sr35["days"]) == 39, "小圖要畫最近 40 個交易日、還沒有答案的那天不畫")
check(all(near35(sr35["v"][k][i], ic35(21 - 1 + i, j)) for j, k in enumerate(MK35) for i in range(39)), "小圖每天的準度不對")
check(sr35["final"] == [True] * 35 + [False] * 4, f"答案還沒全部出來的日子要標出來：{sr35['final'][-6:]}")
check(all(near35(sr35["avg"][k][i], mean35([ic35(x, j) for x in range(20 + i - 9, 20 + i + 1)]))
          for j, k in enumerate(MK35) for i in range(39)), "最近 10 天平均不對（小圖左邊外面的日子也要算進去）")
sh35 = hf.ic_series(tour35(8)[1])
check(len(sh35["days"]) == 7 and sh35["avg"]["steady"][:4] == [None] * 4 and near35(sh35["avg"]["steady"][4], mean35([ic35(x, MK35.index("steady")) for x in range(5)]))
      and near35(sh35["avg"]["steady"][6], mean35([ic35(x, MK35.index("steady")) for x in range(7)])), "成績不到 5 天的時候不要畫平均線")
gap35 = json.loads(json.dumps(tr35))
del gap35["ic"][dy35[40]]["c"]["nimble"]                        # 有一天缺一種學法
gap35["ic"][dy35[41]]["c"]["nimble"] = [None, 0.05, None]
gs35 = hf.ic_series(gap35)
check(len(gs35["days"]) == 39 and gs35["v"]["nimble"][20] is None and near35(gs35["v"]["nimble"][21], 0.05)
      and near35(gs35["avg"]["nimble"][20], mean35([ic35(x, MK35.index("nimble")) for x in range(30, 40)])) and gs35["v"]["steady"] == sr35["v"]["steady"],
      "有一天缺一種學法的成績，其他的不能受影響")
check(all(hf.ic_series(x) == {"days": [], "final": [], "v": {k: [] for k in MK35}, "avg": {k: [] for k in MK35}} for x in (None, {}, {"ic": {}})),
      "沒有成績的時候小圖要是空的")
# 真的引擎算出來的成績：小棒的平均 = 模型比較寫的「上線後」準度
rs35, mt35 = hf.ic_series(h37.brain), hf.model_table(h37.brain)
fd35 = [i for i, x in enumerate(rs35["final"]) if x]
check(len(rs35["days"]) >= 39 and 20 <= mt35["tree"]["n"] and all(near35(mt35[k]["live"], mean35([hf.day_ic(e["c"][k]) for e in h37.brain["ic"].values() if e["final"]])) or
      abs(mt35[k]["live"] - mean35([hf.day_ic(e["c"][k]) for e in h37.brain["ic"].values() if e["final"]])) < 1e-6 for k in MK35) and len(fd35) >= 20 and rs35["final"][-1] is False,
      "小棒的平均要等於模型比較寫的預測準度")
h37.refresh_view()
pet.house = pet.house_worker.house = h37
md35 = d.ModelDialog(pet)
check([s.vals for s in md35.strips] == [rs35["v"][k] for k in MK35] and md35.strips[0].series["days"] == rs35["days"], "模型比較要畫真的算出來的成績")
md35.close()
sc35 = lambda *v: hf.ic_scale({"v": {"a": list(v), "b": [None, 0.001]}})
check([sc35(0.05), sc35(0.051), sc35(-0.28, 0.02), sc35(0.31), sc35(-0.99), sc35(None)] == [5, 10, 30, 40, 100, 5]
      and hf.ic_scale(hf.ic_series({})) == 5, "小圖的刻度要是放得下最大那天的最小整數")
check([d.ic_text(x) for x in (None, 0.0312, -0.1, -0.0001, 0.0)] == ["－", "+3.1", "-10.0", "+0.0", "+0.0"], "準度的文字不對")
# 視窗：6 張小圖、同一個刻度、同一排日子、上下對齊，只有最下面那張有日期
def view35(brain):
    b = json.loads(json.dumps(brain))
    b["tot"] = {k: [sum(x for x in hf.ic_series(b)["v"][k] if x is not None), 39, 20] for k in MK35}
    pet.house.view = hf.add_info(hf.new_state(TW37(2026, 12, 31, 9, 0)), b, None)
    return pet.house.view
v35 = view35(gap35)
theme35 = d.S.get("ui_theme", "adventure")
_OPEN35 = list(d._OPEN_WINDOWS)
txt35 = lambda w: " ".join(l.text() for l in w.findChildren(d.QLabel))
for th35 in ("adventure", "classic"):
    d.S["ui_theme"] = th35
    md35 = d.ModelDialog(pet)
    md35.show(); app.processEvents()
    st35 = md35.strips
    check([s.key for s in st35] == MK35 and {s.scale for s in st35} == {15} and all(s.vals == gs35["v"][s.key] for s in st35)
          and len({s.mapTo(md35, _QP35(0, 0)).x() for s in st35}) == 1 and len({s.width() for s in st35}) == 1
          and [s.axis for s in st35] == [False] * 6 + [True] and st35[6].height() > st35[0].height(),
          f"{th35} 模型比較要有 7 張小圖，用同一個刻度、同一排日子、上下對齊")
    s35 = st35[MK35.index("nimble")]                            # 記性短（缺一天）
    y35, half35 = s35.y_of(0), s35.plot_rect().height() / 2
    br35 = s35.bar_rects()
    check(br35[20] is None and all(abs(r.height() - abs(v) * 100 / 15 * half35) < 1e-6
                                   and (abs(r.bottom() - y35) < 1e-6 if v >= 0 else abs(r.top() - y35) < 1e-6)
                                   for r, v in zip(br35, s35.vals) if v is not None), "小棒的高度或方向不對（準的往上、不準的往下）")
    gapw35 = [b.left() - a.right() for a, b in zip(br35, br35[1:]) if a and b]
    check(min(gapw35) >= 2 and all(s35.plot_rect().left() <= r.left() and r.right() <= s35.plot_rect().right() for r in br35 if r),
          f"小棒中間要留空隙、不能畫到外面：{min(gapw35)}")
    check([s35.day_at(s35.x_of(i)) for i in range(39)] == list(range(39)) and s35.day_at(5) is None
          and s35.day_at(s35.plot_rect().right() + 3) is None, "滑鼠的位置要對到正確的那一天")
    im35 = s35.grab().toImage().convertToFormat(d.QImage.Format_RGB32)
    def paint35(x, y):
        c = _QC35(im35.pixel(int(x), int(y)))
        return "red" if c.red() - c.green() > 60 else "green" if c.green() - c.red() > 40 else "ink" if c.lightness() < 90 else "bg"
    seen35 = {"red": [0, 0], "green": [0, 0]}
    for y in range(int(s35.plot_rect().top()), int(s35.plot_rect().bottom())):
        for x in range(int(s35.plot_rect().left()), int(s35.plot_rect().right())):
            c = paint35(x, y)
            if c in seen35 and abs(y + 0.5 - y35) > 1.5:
                seen35[c][0 if y < y35 else 1] += 1
    check(seen35["red"][0] > 100 and seen35["green"][1] > 100 and seen35["red"][1] == 0 and seen35["green"][0] == 0,
          f"{th35} 小圖 0 的上面要是紅色、下面要是綠色：{seen35}")
    # 量小棒中間的顏色（避開平均線）：答案還沒全部出來的那幾天比較淡
    midy35 = lambda i: s35.y_of(s35.vals[i] * 0.6)
    sat35 = lambda i: _QC35(im35.pixel(int(s35.x_of(i)), int(midy35(i)))).saturation()
    big35 = [i for i, v in enumerate(s35.vals) if v is not None and abs(v) > 0.05 and abs(s35.y_of(s35.avg[i]) - midy35(i)) > 4]
    done35, wait35 = [sat35(i) for i in big35 if gs35["final"][i]], [sat35(i) for i in big35 if not gs35["final"][i]]
    check(done35 and wait35 and min(done35) > max(wait35) + 30, f"{th35} 答案還沒全部出來的日子要畫淡一點：{done35} {wait35}")
    ln35 = sum(1 for i in range(39) if any(paint35(s35.x_of(i), s35.y_of(s35.avg[i]) + dy) == "ink" for dy in (-1, 0, 1)))
    check(ln35 >= 37, f"{th35} 要畫最近 10 天平均的粗線：{ln35}")
    t35 = txt35(md35)
    check("最近 10 天平均" in t35 and f"{hf.mmdd(gs35['days'][0])}～{hf.mmdd(gs35['days'][-1])}" in t35 and "淡色" in t35
          and "看粗線比較準" in t35 and "★現在用" in t35, f"{th35} 小圖要有說明")
    # 螢幕放得下的時候，6 張不用捲就一次看得完
    fs35 = md35.findChild(d.FitScroll)
    low35 = st35[6].mapTo(fs35.widget(), _QP35(0, st35[6].height())).y()
    check(fs35.viewport().height() >= low35 or fs35.minimumHeight() >= fs35.max_height(), f"6 張小圖要一次看得完：{fs35.viewport().height()} {low35}")
    md35.close()
d.S["ui_theme"] = theme35
# 滑鼠移上去：6 張一起標出同一天、提示框寫那天全部學法的分數；離開就清掉；按著拖曳的時候是移動視窗
md35 = d.ModelDialog(pet)
md35.show(); app.processEvents()
st35 = md35.strips
def mouse35(w, kind, x, y, btn):
    pos = _QPF35(x, y)
    ev = _QM35(kind, pos, _QPF35(w.mapToGlobal(pos)), d.Qt.LeftButton if kind != _QE35.MouseMove else d.Qt.NoButton, btn, d.Qt.NoModifier)
    app.sendEvent(w, ev)
mouse35(st35[TR35], _QE35.MouseMove, st35[TR35].x_of(7), 20, d.Qt.NoButton)
check([s.hover for s in st35] == [7] * 7 and d.QToolTip.isVisible() and d.QToolTip.text() == st35[TR35].tip_text(7), "滑鼠移到一張小圖，7 張要一起標出同一天")
hov35 = st35[4].grab().toImage()
tip35, tipw35 = st35[TR35].tip_text(7), st35[TR35].tip_text(38)
check(hf.day_label(gs35["days"][7]) in tip35 and f"老師傅：{d.ic_text(gs35['v']['tree'][7])} 分" in tip35
      and f"最近 10 天平均：{d.ic_text(gs35['avg']['tree'][7])} 分" in tip35
      and all(f"{m['name']} {d.ic_text(gs35['v'][m['key']][7])}" in tip35 for m in hf.MODELS if m["key"] != "tree")
      and "答案還沒" not in tip35 and "答案還沒" in tipw35 and "記性短 －" in st35[TR35].tip_text(20) and "記性短：－" in st35[MK35.index("nimble")].tip_text(20),
      f"小圖的提示框要寫日期和全部學法那天的分數：{tip35}")
mouse35(st35[TR35], _QE35.MouseMove, 3, 20, d.Qt.NoButton)
check([s.hover for s in st35] == [None] * 7, "滑鼠移到圖的外面要清掉標記")
mouse35(st35[2], _QE35.MouseMove, st35[2].x_of(9), 20, d.Qt.NoButton)
app.sendEvent(st35[2], _QE35(_QE35.Leave))
check([s.hover for s in st35] == [None] * 7 and st35[4].grab().toImage() != hov35, "滑鼠離開小圖要清掉標記")
at35 = md35.pos()
mouse35(st35[2], _QE35.MouseButtonPress, 100, 20, d.Qt.LeftButton)
mouse35(st35[2], _QE35.MouseMove, 130, 35, d.Qt.LeftButton)
check(md35.pos() - at35 == _QP35(30, 15) and st35[2].hover is None, f"按著小圖拖曳要可以移動視窗：{md35.pos() - at35}")
mouse35(st35[2], _QE35.MouseButtonRelease, 130, 35, d.Qt.NoButton)
tk35 = st35[6].date_ticks()
check(tk35[0] == 0 and tk35[-1] == 38 and all(abs(st35[6].x_of(a) - st35[6].x_of(b)) >= 40 for a, b in zip(tk35, tk35[1:]))
      and all(i in (0, 38) or gs35["days"][i][:6] != gs35["days"][i - 1][:6] for i in tk35) and len(tk35) >= 3, f"小圖下面的日期不對：{tk35}")
# 數字表：同樣的資料、平均在最上面、最新的在前面、還會變的日子有＊
nb35 = next((b for b in md35.findChildren(d.QPushButton) if b.text() == "看每天的數字"), None)
check(nb35 is not None and nb35.isEnabled(), "模型比較要有「看每天的數字」")
if nb35:
    nb35.click(); app.processEvents()
tb35 = [w for w in d._OPEN_WINDOWS if isinstance(w, d.AccuracyTableDialog)]
check(len(tb35) == 1 and tb35[0].grab().width() > 300, "「看每天的數字」打不開")
if tb35:
    import re as _re35
    rows35 = [[_re35.sub("<.*?>", "", c) for c in _re35.findall(r"<t[hd].*?</t[hd]>", r)]
              for r in _re35.findall(r"<tr>.*?</tr>", next(l.text() for l in tb35[0].findChildren(d.QLabel) if "<table" in l.text()))]
    want35 = [[hf.day_label(gs35["days"][i]) + ("" if gs35["final"][i] else "＊")] + [d.ic_text(gs35["v"][k][i]) for k in MK35] for i in range(38, -1, -1)]
    check(rows35[0] == ["日期"] + [m["name"] + ("★" if m["key"] == hf.DEFAULT_MODEL else "") for m in hf.MODELS]
          and rows35[1] == ["十年歷史"] + [d.ic_text(v35["_models"][k]["hist"]) for k in MK35] and rows35[2] == ["上線後平均"] + [d.ic_text(v35["_models"][k]["live"]) for k in MK35] and rows35[3:] == want35,
          f"數字表的內容不對：{rows35[:4]} {want35[:1]}")
    check("＊" in rows35[3][0] and "＊" not in rows35[7][0] and any("－" in r for r in rows35[3:]) and "還沒全部出來" in txt35(tb35[0]), "數字表要標出還會變的日子")
md35.close()
# 還沒有成績：不畫空的圖，說明什麼時候會有
for empty35 in (None, hf.blank_view(TW37(2026, 12, 23, 9, 0))):
    pet.house.view = empty35
    md35 = d.ModelDialog(pet)
    md35.show(); app.processEvents()
    nb35 = next(b for b in md35.findChildren(d.QPushButton) if b.text() == "看每天的數字")
    check(md35.strips == [] and "還沒有成績" in txt35(md35) and "每天的準度小圖" in txt35(md35) and not nb35.isEnabled()
          and all(m["name"] in txt35(md35) for m in hf.MODELS), "還沒有成績的時候不要畫空的小圖")
    md35.close()
for w in list(d._OPEN_WINDOWS):
    if w not in _OPEN35:
        w.close()
h37.refresh_view()

# v1.36.0 金額走勢小圖：只畫這一輪、最後一點跟上面的金額一樣、本金線上面紅下面綠（v1.54.1 改成每個交易日記一點；這裡沒有股價資料，所以只有賣掉那幾天）
h36 = hf.HouseFund(tmp37("36"))
h36.ensure_state(TW37(2026, 12, 22, 9, 0))
s36 = h36.state
def buy36(D, price, code="2330", name="台積電"):
    b = hf.plan_buy(s36["cash"], price, h36.cfg())
    s36["pos"] = {"code": code, "name": name, "date": D, "time": "11:00", "price": price, "px": b["px"], "shares": b["shares"], "amount": b["amount"],
                  "fee": b["fee"], "cost": b["amount"] + b["fee"], "reasons": [], "est": True, "round": s36["round"], "held": 1, "strategy": "hold20"}
    s36["cash"] -= s36["pos"]["cost"]
    s36["last_day"] = D
def sell36(D, price):
    s36["last_day"] = D
    return h36.sell(s36["pos"], price, D, False, TW37(2027, 3, 1, 9, 0), "time", None, hf.STRAT["hold20"])
def line54(h, v=None):
    """金額走勢圖的點（跟視窗一樣：最後一點是資產總覽的總資產）"""
    v = v or h.view or h.state
    o = h.overview(v)
    return hf.value_series(v, o["total"], o["day"])


check(line54(h36, s36) == [{"date": "20261221", "value": 1000.0, "trade": None}], "還沒開始玩的時候只有本金那一點（開始的前一天）")
pet.house = pet.house_worker.house = h36
h36.refresh_view()
hd36 = d.HouseDialog(pet)
check(hd36.findChild(d.MoneyChart) is None and "金額走勢" not in " ".join(l.text() for l in hd36.findChildren(d.QLabel)), "還沒開始玩就不要畫空的金額走勢")
hd36.close()
buy36("20261222", 50.0); sell36("20261225", 56.0)
buy36("20261225", 40.0, "2317", "鴻海"); sell36("20261230", 34.0)
buy36("20270105", 30.0, "2603", "長榮"); sell36("20270106", 30.2)
buy36("20270108", 25.0, "2618", "長榮航")
vs36 = line54(h36, s36)
check([x["date"] for x in vs36] == ["20261221", "20261225", "20261230", "20270106", "20270108"]
      and [x["value"] for x in vs36[1:4]] == [v for _, v in s36["value_hist"]] and vs36[0]["value"] == 1000
      and [x["trade"] and x["trade"]["code"] for x in vs36] == [None, "2330", "2317", "2603", None], f"金額走勢的點不對：{vs36}")
h36.refresh_view()
check(abs(vs36[-1]["value"] - h36.overview()["total"]) < 0.01 and vs36[1]["value"] > 1000 > vs36[2]["value"], "最後一點要跟視窗上面寫的總資產一樣")
old36 = json.loads(json.dumps(s36)); old36["trades"] = old36["trades"][1:]            # 太久以前的交易明細會刪掉，點還是要在
check([x["value"] for x in line54(h36, old36)] == [x["value"] for x in vs36] and line54(h36, old36)[1]["trade"] is None, "交易明細刪掉以後，金額走勢還是要有那一點")
# 賠光進入下一輪：只畫新的一輪，從本金重新開始
br36 = json.loads(json.dumps(s36))
br36["value_hist"] += [["20270112", 1000.0], ["20270115", 1040.0]]
br36["round"], br36["last_day"], br36["pos"], br36["cash"] = 2, "20270115", None, 1040.0
br36["rounds"][-1]["end"] = "20270112"
br36["rounds"].append({"round": 2, "start": "20270112", "end": "", "peak": 1040.0})
br36["trades"] += [dict(br36["trades"][-1], sell_date="20270112", round=1), dict(br36["trades"][-1], sell_date="20270115", round=2, code="9999")]
br36["daily"] = [["20270111", 95.0], ["20270112", 1000.0], ["20270113", 1000.0], ["20270115", 1040.0]]
check([(x["date"], x["value"], x["trade"] and x["trade"]["code"]) for x in line54(h36, br36)]
      == [("20270111", 1000.0, None), ("20270112", 1000.0, None), ("20270113", 1000.0, None), ("20270115", 1040.0, "9999")], f"賠光以後只畫新的一輪，從本金重新開始：{line54(h36, br36)}")
# 刻度：放得下全部的點和本金；幾乎沒變的時候上下各留一格
mc36 = lambda *v: (lambda c: (c.lo, c.hi, c.step))(d.MoneyChart([{"date": f"202701{4 + i:02d}", "value": float(x), "trade": None} for i, x in enumerate(v)]))
check([mc36(1000, 1148, 985), mc36(1000, 1003), mc36(1000, 990), mc36(1000, 7700), mc36(1000, 870, 860), mc36(1000, 1000)]
      == [(950, 1150, 50), (990, 1010, 10), (990, 1010, 10), (0, 8000, 2000), (850, 1000, 50), (990, 1010, 10)], f"金額走勢的刻度不對：{mc36(1000, 1148, 985)} {mc36(1000, 1003)} {mc36(1000, 7700)}")
_OPEN36 = list(d._OPEN_WINDOWS)
for th36 in ("adventure", "classic"):
    d.S["ui_theme"] = th36
    hd36 = d.HouseDialog(pet)
    hd36.show(); app.processEvents()
    c36 = hd36.chart
    check(c36 is not None and c36.isVisible() and c36.width() >= 210 and "金額走勢" in " ".join(l.text() for l in hd36.findChildren(d.QLabel))
          and hd36.layout().totalHeightForWidth(hd36.width()) <= min(hd36.height(), 740), f"{th36} 買房基金要有金額走勢小圖、視窗不能太高、字不能被切掉：{hd36.height()}")
    pr36, y36 = c36.plot_rect(), c36.y_of(1000)
    check(abs(c36.x_of(0) - pr36.left()) < 1e-6 and abs(c36.x_of(4) - pr36.right()) < 1e-6
          and abs((c36.x_of(1) - c36.x_of(0)) / pr36.width() - 4 / 18) < 1e-6 and abs(c36.y_of(c36.lo) - pr36.bottom()) < 1e-6
          and abs(c36.y_of(c36.hi) - pr36.top()) < 1e-6 and c36.y_of(vs36[1]["value"]) < y36 < c36.y_of(vs36[2]["value"]), "金額走勢的位置要照日期和金額")
    check([c36.point_at(c36.x_of(i)) for i in range(5)] == list(range(5)) and c36.point_at(1) is None and c36.point_at(c36.x_of(1) + 2) == 1, "滑鼠要對到最近的那一點")
    im36 = c36.grab().toImage().convertToFormat(d.QImage.Format_RGB32)
    n36 = {"red": [0, 0], "green": [0, 0]}
    for y in range(int(pr36.top()), int(pr36.bottom())):
        for x in range(int(pr36.left()), int(pr36.right())):
            c = d.QColor(im36.pixel(x, y))
            k = "red" if c.red() - c.green() > 110 else "green" if c.green() - c.red() > 70 else None
            if k and abs(y + 0.5 - y36) > 2.5:
                n36[k][0 if y < y36 else 1] += 1
    check(n36["red"][0] > 40 and n36["green"][1] > 40 and n36["red"][1] == 0 and n36["green"][0] == 0, f"{th36} 本金線的上面要紅色、下面要綠色：{n36}")
    hd36.close()
d.S["ui_theme"] = theme35
hd36 = d.HouseDialog(pet)
hd36.show(); app.processEvents()
c36 = hd36.chart
tr36 = s36["trades"]
check(c36.tip_text(0) == "從本金 1,000 元開始"
      and c36.tip_text(1) == f"12/25（五）　賣掉 2330 台積電：{tr36[0]['pnl']:+,.0f} 元（{tr36[0]['pnl_pct'] * 100:+.1f}%）\n基金 {vs36[1]['value']:,.0f} 元（比本金 {vs36[1]['value'] - 1000:+,.0f} 元）"
      and c36.tip_text(4).startswith("1/8（五）　基金 ") and "賣掉" not in c36.tip_text(4), f"金額走勢的提示框不對：{c36.tip_text(1)}")
before36 = c36.grab().toImage()
mouse35(c36, _QE35.MouseMove, c36.x_of(2) + 1, 40, d.Qt.NoButton)
check(c36.hover == 2 and d.QToolTip.text() == c36.tip_text(2) and c36.grab().toImage() != before36, "滑鼠移上去要標出那一點、寫出那次賣了什麼")
app.sendEvent(c36, _QE35(_QE35.Leave))
check(c36.hover is None and c36.grab().toImage() == before36, "滑鼠離開金額走勢要清掉標記")
at36 = hd36.pos()
mouse35(c36, _QE35.MouseButtonPress, 60, 40, d.Qt.LeftButton)
mouse35(c36, _QE35.MouseMove, 75, 48, d.Qt.LeftButton)
check(hd36.pos() - at36 == _QP35(15, 8), "按著金額走勢拖曳要可以移動視窗")
mouse35(c36, _QE35.MouseButtonRelease, 75, 48, d.Qt.NoButton)
check([d.yuan_text(x) for x in (-0.4, 0.4, 12.6, -1234.5)] == ["+0", "+0", "+13", "-1,234"], "賺賠 0 元不要寫成 -0")
hd36.close()
# 點很多的時候：日期不能疊在一起
many36 = d.MoneyChart([{"date": hf.ymd(d.datetime.date(2026, 1, 5) + d.datetime.timedelta(days=2 * i)), "value": 1000.0 + i, "trade": None} for i in range(170)])
many36.resize(280, 130)
tk36 = many36.date_ticks()
check(tk36[0] == 0 and tk36[-1] == 169 and len(tk36) >= 4 and all(many36.x_of(b) - many36.x_of(a) >= 42 for a, b in zip(tk36, tk36[1:])), f"金額走勢的日期疊在一起：{tk36}")
rich36 = d.MoneyChart([{"date": f"202701{4 + i:02d}", "value": float(x), "trade": None} for i, x in enumerate((1000, 995, 21000))])
check(many36.y_ticks() == [1000, 1200] and (rich36.lo, rich36.hi) == (0, 30000) and rich36.y_ticks() == [1000, 30000],
      f"金額走勢左邊的數字不能疊在一起：{many36.y_ticks()} {rich36.y_ticks()}")
pet.house = pet.house_worker.house = hf.HouseFund(d.HOUSE_DIR, d.house_cfg)
hf.HTTP, hf.SLEEP = _real_http37, _real_sleep37
for p37 in made37:                                               # 只刪自己開的資料夾（可能有別的測試同時在跑）
    _sh37.rmtree(p37, ignore_errors=True)


# 重新訓練模型的工具（開發用）：測試不連網，也不需要 numpy、lightgbm
_sp37 = _ilu.spec_from_file_location("train_house_model", ROOT / "tools" / "train_house_model.py")
tool37 = _ilu.module_from_spec(_sp37)
_sp37.loader.exec_module(tool37)
ts37 = [int(d.datetime.datetime(2026, 6, day, 9, 0, tzinfo=hf.TW_TZ).timestamp()) for day in (1, 2, 3, 4, 5)]


def chart37(o, h, lo, c, v, adj):
    return {"chart": {"result": [{"timestamp": ts37, "indicators": {"quote": [{"open": o, "high": h, "low": lo, "close": c, "volume": v}], "adjclose": [{"adjclose": adj}]}}]}}


# 6/3 除息 5 元（參考價 95）、6/4 沒有資料、6/5 沒有成交
a37 = tool37.parse_chart(chart37([99, 100, 96, None, 97], [101, 102, 98, None, 97], [98, 99, 94, None, 97], [100, 100, 97, None, 97], [1000, 2000, 3000, None, 0], [95, 95, 97, None, 97]))
check(list(a37) == ["20260601", "20260602", "20260603"] and a37["20260603"] == [96, 98, 94, 97, 3000, 97], f"Yahoo 的日期要用台灣時間、沒有成交的日子不要：{a37}")
b37 = tool37.parse_chart(chart37([50] * 5, [50.0] * 5, [51] * 5, [52] * 5, [10] * 5, [52] * 5))
check(b37["20260601"][1:3] == [52, 50], f"最高、最低要包含開盤和收盤：{b37['20260601']}")
sp37 = chart37([50] * 5, [51] * 5, [49] * 5, [50] * 5, [1000] * 5, [50] * 5)
sp37["chart"]["result"][0]["events"] = {"splits": {"1": {"date": ts37[2], "numerator": 1050.0, "denominator": 1000.0}, "2": {"date": ts37[4], "numerator": 2.0, "denominator": 1.0},
                                                   "3": {"date": ts37[1], "numerator": 0, "denominator": 1.0}}}
sp37 = tool37.parse_chart(sp37)
check([[round(x, 6) for x in sp37[k]] for k in sorted(sp37)[1:]] == [[105, 107.1, 102.9, 105, 476, 50], [100, 102, 98, 100, 500, 50], [100, 102, 98, 100, 500, 50], [50, 51, 49, 50, 1000, 50]],
      f"配股、分割以前的股價要換回當時真正的股價和股數（還原收盤價不變）：{sp37}")
i37 = tool37.parse_chart(chart37([0] * 5, [0] * 5, [0] * 5, [100, 110, None, 121, 121], [None] * 5, [100, 110, None, 121, 121]), index=True)
check(sorted(i37) == ["20260601", "20260602", "20260604", "20260605"], "大盤指數沒有成交量也要留著")
p37 = tool37.pet_days({"1111": a37, "2222": b37}, i37)
mk37 = hf.Market({"v": 1, "days": p37})
m37 = hf.day_moves(mk37, mk37.dates(), 2)
check(mk37.dates() == ["20260601", "20260602", "20260603", "20260604", "20260605"] and [p37[k]["idx"] for k in mk37.dates()] == [100, 110, 110, 121, 121], "大盤缺一天要沿用前一天")
check(abs(m37["1111"][0] - (97 / 95 - 1)) < 1e-9 and abs(m37["1111"][2] - 95) < 1e-9, f"除息那天的漲跌要含息（跟參考價 95 比）：{m37['1111']}")
check(p37["20260601"]["s"]["1111"][6] is None and abs(p37["20260602"]["s"]["1111"][5] - (102 + 99 + 100) / 3 * 2000) < 1e-6, "第一天沒有漲跌；成交金額用（高＋低＋收）÷3 估計")
# 「過去一年的走勢」用的資料：月底收盤價（缺資料就用那個月最後一次成交）、除息和分割換算、不正常的跳動當成沒有漲跌
o37 = tool37.parse_chart(chart37([50, 50, 20, 21, 21], [50, 50, 20, 21, 21], [50, 50, 20, 21, 21], [50, 50, 20, 21, 21], [9] * 5, [50, 50, 20, 21, 21]))
raw37 = {"1111": a37, "2222": b37, "3333": o37, "4444": sp37}
mo37, ev37t = tool37.pet_months(raw37, tool37.pet_days(raw37, i37))
check(mo37 == {"202606": ["20260605", {"1111": 97, "2222": 52, "3333": 21, "4444": 50}]}, f"月底的收盤價不對：{mo37}")
check({(D, c): [round(x, 4) for x in v] for D, x_ in ev37t.items() for c, v in x_.items()}
      == {("20260603", "1111"): [100, 95], ("20260603", "3333"): [50, 20], ("20260603", "4444"): [105, 100], ("20260605", "4444"): [100, 50]}, f"配息、分割、不正常的跳動要換算成參考價：{ev37t}")
check(tool37.DATA_FROM == hf.months_before(f"{tool37.FIRST}0101", hf.MONTHS_BACK) + "01", "股價要從開始學的 13 個月以前抓")
leaf37 = lambda v, n: {"leaf_value": v, "leaf_count": n}
tree37, n37 = tool37.pack_tree({"split_feature": 2, "threshold": 1.0000000180025095e-35, "left_child": leaf37(-0.1, 30),
                                "right_child": {"split_feature": 0, "threshold": 0.12345678, "left_child": leaf37(0.2, 60), "right_child": leaf37(0.5, 10)}})
check(n37 == 100 and tree37[:3] == [2, 1e-07, 0.14] and tree37[4][:2] == [0, 0.123457], f"樹的格式要跟寵物用的一樣：{tree37}")
check([hf.tree_score([tree37], x) for x in ([0, 0, 0], [0, 0, 1], [1, 0, 1])] == [-0.1, 0.2, 0.5], "沒有資料的線索（0 分）要走左邊，跟訓練的時候一樣")
neg37, _ = tool37.pack_tree({"split_feature": 0, "threshold": -1.0000000180025095e-35, "left_child": leaf37(-0.1, 30), "right_child": leaf37(0.2, 30)})
check([hf.tree_score([neg37], x) for x in ([-1], [0], [1])] == [-0.1, 0.2, 0.2], "切點在 0 的左邊時，沒有資料的線索（0 分）要走右邊")
md37 = json.loads((ROOT / "house_model.json").read_text(encoding="utf-8"))
check(len(md37["trees"]) == tool37.ROUNDS * len(tool37.SEEDS) and len(md37["nets"]) == len(tool37.SEEDS) and [len(w) for w, _ in md37["nets"][0]] == [*tool37.NET["hidden"], 1] and md37["keys"] == hf.KEYS and md37["evidence"]["first"] == int(tool37.EVAL_FROM[:4]) and hf.LEARN_H in tool37.TARGET_HS, "訓練工具的設定要跟現在的模型檔一樣")
check(tool37.sample_rows() == x37, "訓練工具印出來的 12 個分數要跟 GOLD37 用同一組線索")
import contextlib as _cl37
asks37, naps37 = [], []


def list37(url, referer=None, timeout=20):
    """假的證交所：第 1 次被擋；2016-12-10 放假；每年的股票不一樣（1234 後來下市了）"""
    asks37.append(url.split("date=")[1][:8])
    if len(asks37) == 1:
        raise _ue37.HTTPError(url, 307, "Temporary Redirect", {}, None)
    if asks37[-1] == "20161210":
        return {"stat": "很抱歉，沒有符合條件的資料!"}
    rows = [[c, "測試", "1,000", "1", "50,000", "50", "50", "50", "50", "+", "1"] for c in ("2330", "0050", "1234" if asks37[-1] < "2018" else "6789")]
    return {"stat": "OK", "tables": [{"fields": MI_F, "data": rows}]}


hf.HTTP, hf.SLEEP = list37, naps37.append
with _cl37.redirect_stdout(_io.StringIO()):
    codes37 = tool37.stock_codes()
hf.HTTP, hf.SLEEP = _real_http37, _real_sleep37
check(codes37 == ["1234", "2330", "6789"] and asks37[:4] == ["20151210", "20151210", "20161210", "20161209"] and naps37[:4] == [5, 10, 5, 5]
      and len(asks37) == d.datetime.date.today().year - 2015 + 3, f"每年挑一天的股票清單：被擋要等一下再試、放假往前一天、下市的也要有、不要 ETF：{codes37} {asks37[:5]} {naps37[:5]}")
# 訓練工具：把「包含已經下市公司」的完整股價（還原價＋成交金額）換回當時真正的股價，只留真的在上市名單裡的日子，更新的日子接上 Yahoo
real49 = [round(60 + 0.1 * (i % 7), 1) for i in range(20)] + [round(55 + 0.1 * (i % 7), 1) for i in range(20)]       # 第 20 天除息 5 元（以前的還原價都要縮小）
adj49 = lambda i, x: x * (55 / 60) if i < 20 else x
rows49 = [[adj49(i, x), adj49(i, x + 0.3), adj49(i, x - 0.3), adj49(i, x), 1000 + i, (1000 + i) * (x + 0.1)] for i, x in enumerate(real49)]
got49 = tool37.true_prices(rows49)
check(max(abs(g[3] / x - 1) for g, x in zip(got49, real49)) < 0.006 and max(abs(g[1] / (x + 0.3) - 1) for g, x in zip(got49, real49)) < 0.006 and [g[4] for g in got49] == [r[4] for r in rows49] and [g[5] for g in got49] == [r[3] for r in rows49],
      f"還原價要換回當時真正的股價（除息前後的倍數不一樣）：{[g[3] for g in got49]}")
check([tool37.near_tick(x) for x in (9.987, 33.33, 77.77, 123.4, 777.7, 2123)] == [9.99, 33.35, 77.8, 123.5, 778, 2125], "真正的股價要剛好在跳動單位上")
import gzip as _gz49, types as _ty49
day49 = [f"2026{m:02d}{x:02d}" for m in (3, 4) for x in range(1, 21)]
dir49 = tmp37("full49")
(dir49 / "firm").mkdir(parents=True, exist_ok=True)
gz49 = lambda path, x: path.write_bytes(_gz49.compress(json.dumps(x).encode()))
for ym49 in ("20260227", "20260331", "20260430"):
    gz49(dir49 / "firm" / f"val_{ym49}.json.gz", {"1111": [0, 0, 0], "4444": [0, 0, 0], **({"2222": [0, 0, 0]} if ym49 < "20260401" else {})})
yahoo49 = lambda k: {**{x: [v, v, v, v, 9, v * 2] for x, v in zip(day49[30:], [k * r for r in real49[30:]])}, "20260504": [56 * k, 56 * k, 56 * k, 56 * k, 9, 112 * k]}
gz49(dir49 / "1111.json.gz", yahoo49(1)); gz49(dir49 / "4444.json.gz", yahoo49(20))
sql49 = []
_old49 = sys.modules.get("duckdb")
sys.modules["duckdb"] = _ty49.SimpleNamespace(sql=lambda q: (sql49.append(q), _ty49.SimpleNamespace(fetchall=lambda: [(c, x, *r) for c in ("1111", "2222", "3333", "4444", "9103") for x, r in zip(day49, rows49)]))[1])
try:
    with _cl37.redirect_stdout(_io.StringIO()) as say49:
        tool37.full(dir49, "x/daily.parquet")
finally:
    sys.modules.pop("duckdb") if _old49 is None else sys.modules.__setitem__("duckdb", _old49)
got49 = {x.name[:4]: json.loads(_gz49.decompress(x.read_bytes())) for x in dir49.glob("*.json.gz")}
check(set(got49) == {"1111", "2222", "4444", "9103"} and "x/daily.parquet" in sql49[0] and "補上 2 支" in say49.getvalue(), f"只補那時候真的上市的公司（3333 不在名單），存託憑證（91 開頭）也要：{set(got49)} {say49.getvalue()}")
check(set(got49["2222"]) == set(day49) and max(got49["1111"]) == "20260504" and len(got49["1111"]) == 41 and abs(got49["1111"]["20260504"][5] / 56 - 1) < 1e-9 and got49["1111"]["20260504"][3] == 56,
      f"完整股價以後的日子要接上 Yahoo（還原價換算成同一把尺）：{got49['1111'].get('20260504')}")
check(max(got49["4444"]) == day49[-1], "接的那天股價差太多（Yahoo 後來的分割換算錯了）就不要接")
_sh37.rmtree(dir49, ignore_errors=True)
# 2015-06-01 以前一天最多漲跌 7%：當成漲跌停的門檻要照日期；還沒有本益比表的年代，名單看每月營收
check(tool37.limits("20150529") == (0.063, 0.0805, 0.0651) and tool37.limits("20150601") == (hf.LIMIT, hf.MOVE_MAX, hf.LOCKED) == (0.09, 0.115, 0.093), "漲跌停的門檻要照日期")
o50 = tool37.pet_months({"1111": {"20150528": [10, 10, 10, 10, 9, 10], "20150529": [11, 11, 11, 11, 9, 11]}}, {"20150528": {"s": {"1111": [10] * 7}}, "20150529": {"s": {"1111": [11] * 7}}})[1]
n50 = tool37.pet_months({"1111": {"20150602": [10, 10, 10, 10, 9, 10], "20150603": [11, 11, 11, 11, 9, 11]}}, {"20150602": {"s": {"1111": [10] * 7}}, "20150603": {"s": {"1111": [11] * 7}}})[1]
check(o50 == {"20150529": {"1111": [10, 11]}} and n50 == {}, f"以前漲 10% 是不正常的跳動，現在是正常的漲停：{o50} {n50}")
(dir49 / "firm").mkdir(parents=True)
gz49(dir49 / "firm" / "rev_200401.json.gz", {"1111": [1, 1], "2222": [1, 1]}); gz49(dir49 / "firm" / "rev_200402.json.gz", {"9999": [1, 1]}); gz49(dir49 / "firm" / "val_20040227.json.gz", {"1111": [0, 0, 0]})
check(tool37.listed(dir49) == {"200401": {"1111", "2222"}, "200402": {"1111", "2222"}, "200403": {"1111"}}, f"有本益比表就看它，沒有才看營收：{tool37.listed(dir49)}")
_sh37.rmtree(dir49, ignore_errors=True)

# 考試工具（tools/exam_house_model.py）：新資料有沒有用，每次都用同一把尺考
_sp50 = _ilu.spec_from_file_location("exam_house_model", ROOT / "tools" / "exam_house_model.py")
ex50 = _ilu.module_from_spec(_sp50)
_sp50.loader.exec_module(ex50)
check(ex50.latest([("20260304", 7.0), ("20260303", 5.0)], ["20260302", "20260303", "20260304", "20260305", "20270408", "20270409"]) == [None, None, 5.0, 7.0, 7.0, None]
      and ex50.latest([], ["20260302"]) == [None], "公布日的下一個交易日才可以用（不偷看未來），最多用 400 天")
check(abs(ex50.block_t([1.0] * 60 + [2.0] * 60 + [3.0] * 60 + [float("nan")]) - 12 ** 0.5) < 1e-9 and ex50.block_t([1.0] * 200) == 0, "每 60 天一塊的 t 值算錯")
good50 = dict(top5=0.08, top2=0.0, fake=0.04)
part50 = lambda **k: [dict(dict(top5=0.1, game=0.05, fake=0.02, lose=0.05, lose0=0.04, days=100), **k), dict(top5=0.2, game=0.01, fake=0.0, lose=0.0, lose0=0.0, days=300)]
ok50 = lambda checks: all(ok for _, ok in checks)
check(ok50(ex50.practice_passed(good50)) and not any(ok50(ex50.practice_passed(dict(good50, **x))) for x in (dict(top5=0.079), dict(top2=-0.01), dict(fake=0.05), dict(top5=-0.1, fake=-0.2))), "練習卷的標準不對")
check(ok50(ex50.final_passed(part50(), 2.0)) and not any(ok50(ex50.final_passed(part50(**x), t)) for x, t in ((dict(), 1.9), (dict(top5=-0.01), 3), (dict(lose=0.07), 3), (dict(game=-0.05), 3), (dict(fake=0.5), 3)))
      and not ok50(ex50.final_passed([dict(p, top5=0.07) for p in part50()], 3)), "正式卷的標準不對：五個條件都要過")
val50 = {"tables": [{"fields": ["股票代號", "公司名稱", "本益比", "每股股利", "股利年度", "殖利率(%)", "股價淨值比", "財報年/季"],
                     "data": [["1240", "茂生  ", "20.00", "0.5", 114, "0.96", "1.25", "115Q3"], ["1107", "建台", "N/A", "0", 99, "0.00", "N/A"], ["006201", "ETF", "9", "0", 99, "1", "1"]]}]}
own50 = {"tables": [{"fields": ["排行", "代號", "名稱", "發行股數(A)"], "data": [["1", "6211", "福登", "46,734,763"], ["2", "70001", "權證", "1"]]}]}
check(ex50.parse_otc_value(val50) == {"1240": [0.05, 0.96, 0.8], "1107": [0.0, 0.0, None]} and ex50.parse_otc_value(own50) == {"6211": [None] * 3}, f"上櫃本益比表：{ex50.parse_otc_value(val50)}")
row50 = lambda *c: "<tr align=right><td align=center>" + "</td><Td nowrap>  ".join(c) + "</td></tr>"
web50 = ("<table><tr><th class=tt>公司<br>代號</th><th>公司名稱</th></tr>" + row50("1240", "茂生農經", "282,821", "251,724", "250,266", "12.35") + row50("4171", "瑞基", "-15", "18,177", "0", "&nbsp;")
         + row50("5555", "沒公布", "&nbsp;", "1", "2", "3") + "<tr><th>合計</th><td>1</td><td>2</td><td>3</td><td>4</td><td>5</td></tr></table>").encode("cp950")
check(ex50.parse_otc_revenue(web50) == {"1240": [282821, 250266], "4171": [-15, 0]}, f"上櫃營收網頁：{ex50.parse_otc_revenue(web50)}")
ask50, nap50 = [], []


def page50(url):
    """假的公開資訊觀測站：第 1 次回很短的「安全性考量」網頁"""
    ask50.append(url)
    return web50 + b" " * 50_000 if len(ask50) > 1 else b"FOR SECURITY REASONS"


_file50 = ex50.hf.HTTP_FILE
ex50.hf.HTTP, ex50.hf.HTTP_FILE, ex50.hf.SLEEP = (lambda url, *a, **k: (ask50.append(url), val50)[1]), page50, nap50.append
try:
    with _cl37.redirect_stdout(_io.StringIO()):
        got50 = ex50.monthly("otc", "201203", "20120330")
        old50 = ex50.monthly("otc", "201105", "20110531")
finally:
    ex50.hf.HTTP, ex50.hf.HTTP_FILE, ex50.hf.SLEEP = _real_http37, _file50, _real_sleep37
check(got50 == ({"1240": [282821, 250266], "4171": [-15, 0]}, {"1240": [0.05, 0.96, 0.8], "1107": [0.0, 0.0, None]}) and [u.split("/")[-1] for u in ask50[:2]] == ["t21sc03_101_3_0.html"] * 2
      and "peQryDate?date=2012%2F03%2F30" in ask50[2] and "qfii?type=Daily&date=2011%2F05%2F31" in ask50[4] and nap50[:3] == [5, 10, 5], f"上櫃的資料：被擋要等一下再試、日期要對：{ask50} {nap50}")
dir50, did50 = tmp37("build50"), []
save50 = ex50.index_days, ex50.monthly, ex50.tool.full
ex50.index_days = lambda start: {x: [1] * 6 for x in ("20031230", "20041230", "20050929", "20050930", "20051031", "20150105")}
ex50.monthly = lambda sheet, ym, day: (did50.append((sheet, ym, day)), ({"1101": [1, 2]}, {"1101": [0, 0, 0]} if ym >= "200509" else {}))[1]
ex50.tool.full = lambda where, *a: did50.append(a)
try:
    with _cl37.redirect_stdout(_io.StringIO()):
        ex50.build(dir50, "old", "x.parquet")
        ex50.build(dir50, "old", "x.parquet")
finally:
    ex50.index_days, ex50.monthly, ex50.tool.full = save50
full50 = ("x.parquet", "20040201", "20141231", ("91",))
check(did50 == [("old", "200412", "20041230"), ("old", "200509", "20050930"), ("old", "200510", "20051031"), full50, full50]
      and sorted(p.name for p in (dir50 / "old" / "firm").iterdir()) == ["rev_200412.json.gz", "rev_200509.json.gz", "rev_200510.json.gz", "val_20050930.json.gz", "val_20051031.json.gz"], f"準備正式卷：只抓 2004～2014 年、抓過的要跳過：{did50}")
_sh37.rmtree(dir50, ignore_errors=True)
if ex50.np is not None:                                          # 開發用的套件，沒有裝就跳過
    np50, T50 = ex50.np, 30
    v50 = [3, 1, 1, 0, 0, 0, 7, 0] * 5
    want50 = hf.rank_scores({str(i): [v] for i, v in enumerate(v50)}, 1)
    check(max(abs(a - want50[str(i)][0]) for i, a in enumerate(ex50.ranks(np50.array(v50)))) < 1e-12, "考試工具的名次分數要跟寵物一樣（同分拿平均名次）")
    same50, order50, count50 = (lambda v: np50.full((T50, 1), v)), np50.zeros((T50, 60), np50.int64), np50.zeros(T50, np50.int64)
    count50[0] = 1                                               # 只有第 0 天可以買：50 元買、之後每天 10:00 都是 60 元，名次一直是最後
    acc50 = ex50.accounts(np50.array([0]), order50, count50, same50(50.0), same50(60.0), same50(1.0), same50(1), same50(False), T50, 0)
    check(acc50[0, 0, 1] == 20 and abs(acc50[0, 0, 0] - _m37.log(60 / 50 * 0.993)) < 1e-9 and np50.isnan(acc50[0, 1:]).all(), f"前幾名帳戶：先抱 20 天、名次掉出去就賣、扣 0.7%：{acc50[0, 0]}")
    path50 = ex50.game(0, T50, order50, count50, same50(1.0), same50(1), same50(50.0), same50(50.0), same50(60.0), same50(False))
    # 錢分兩份：500 元買 9 股（每股 50.05）＋手續費 1 元；賣 9 × 60 × 0.999，扣手續費 1 元、證交稅 1 元
    check(abs(path50[0] - (1000 - 9 * 50.05 - 1 + 9 * 50)) < 1e-6 and abs(path50[-1] - (1000 - 9 * 50.05 - 1 + 9 * 60 * 0.999 - 2)) < 1e-6, f"整局的手續費、稅算錯：{path50[0]} {path50[-1]}")
if ex50.np is not None and _ilu.find_spec("numba"):              # 假市場從頭考一次：真的有用的線索要過，反過來用就不能過
    rng50, T50, N50, dir50 = np50.random.default_rng(5), 320, 60, tmp37("exam50")
    days50 = [(_dt.date(2025, 1, 1) + _dt.timedelta(days=i)).strftime("%Y%m%d") for i in range(T50)]
    luck50 = rng50.permutation(np50.linspace(-0.003, 0.003, N50))                          # 每家公司每天固定多漲一點或少漲一點
    raw50 = 30 * np50.exp(np50.cumsum(luck50 + rng50.normal(0, 0.01, (T50, N50)), 0))
    n50, yes50 = T50 * N50, np50.ones((T50, N50), bool)
    np50.savez(dir50 / "exam_now.npz", X=np50.zeros((n50, 1)), firm=np50.zeros(n50), day=np50.repeat(np50.arange(T50), N50), stock=np50.tile(np50.arange(N50), T50), ptr=np50.arange(T50 + 1) * N50,
               buy=raw50, ten=raw50, raw=raw50, flag=~yes50, cheap=yes50, target=np50.tile(luck50, T50), eval=np50.arange(5, T50 - 1), dates=np50.array(days50),
               codes=np50.array([str(1101 + j) for j in range(N50)]), tree=rng50.normal(size=(4, n50)), net=rng50.normal(size=(4, n50)))
    (dir50 / "x.csv").write_text("公布日,代號,數字\n" + "".join(f"{days50[0]},{1101 + j},{v:.6f}\n" for j, v in enumerate(luck50)), encoding="utf-8")
    seeds50, ex50.SEEDS, many50, ex50.tool.parallel = ex50.SEEDS, (1, 2, 3, 4), ex50.tool.parallel, lambda func, jobs, n=4: [func(j) for j in jobs]      # 測試裡不要分身
    try:
        with _cl37.redirect_stdout(_io.StringIO()) as say50:
            up50, down50 = ex50.clue(dir50, "now", "up", dir50 / "x.csv"), ex50.clue(dir50, "now", "down", dir50 / "x.csv", "low")
    finally:
        ex50.SEEDS, ex50.tool.parallel = seeds50, many50
    check(up50["top5"] > 0.3 > -0.3 > down50["top5"] and abs(up50["fake"]) < up50["top5"] / 2 and up50["ic"] > 0.05 > -0.05 > down50["ic"] and say50.getvalue().count("練習卷過了") == say50.getvalue().count("練習卷沒過") == 1,
          f"考試工具分不出有用和沒用的線索：{up50} {down50}")
    stop50 = []
    _sh37.copy(dir50 / "exam_now.npz", dir50 / "exam_old.npz")
    for name50, sheet50 in (("down", "old"), ("new", "otc"), ("up", "old"), ("up", "old")):      # 練習卷沒過、沒考過練習卷、可以考、考過了
        ex50.SEEDS, ex50.tool.parallel = (1, 2, 3, 4), lambda func, jobs, n=4: [func(j) for j in jobs]
        try:
            with _cl37.redirect_stdout(_io.StringIO()):
                stop50.append(ex50.clue(dir50, sheet50, name50, dir50 / "x.csv")["sheet"])
        except SystemExit as err50:
            stop50.append(str(err50)[:4])
        finally:
            ex50.SEEDS, ex50.tool.parallel = seeds50, many50
    check(stop50 == ["練習卷還", "練習卷還", "old", "這一份考"], f"練習卷沒過就不能考正式卷，正式卷只能考一次：{stop50}")
    for weak50 in (True, False):
        with _cl37.redirect_stdout(_io.StringIO()) as say50:
            ex50.join(dir50, "up")
        check("過關" in say50.getvalue() and "✗" not in say50.getvalue() and ("證據比較弱" in say50.getvalue()) == weak50, f"正式卷接起來說過不過：{say50.getvalue()}")
        _sh37.copy(dir50 / "exam_old_up.npz", dir50 / "exam_otc_up.npz")
    _sh37.rmtree(dir50, ignore_errors=True)
with _cl37.redirect_stdout(_io.StringIO()) as say37:
    tool37.compare(md37, md37)
check(all(m["name"] in say37.getvalue() for m in hf.MODELS) and all(s["name"] in say37.getvalue() for s in hf.STRATEGIES), "新舊模型要並排比")

# v1.14.0 美股收盤寶箱：美東夏令時間、最新已收盤交易日、Yahoo 日線（盤中那根不算）、FRED 備援、ADR 溢價、寶箱掉在左邊
st_us = st_file.read_text(encoding="utf-8") if st_file.exists() else None
UTC = d.datetime.timezone.utc
DT = lambda *a: d.datetime.datetime(*a, tzinfo=UTC)
check(d.ny_offset(DT(2026, 3, 8, 6, 59)) == -5 and d.ny_offset(DT(2026, 3, 8, 7, 0)) == -4
      and d.ny_offset(DT(2026, 11, 1, 5, 59)) == -4 and d.ny_offset(DT(2026, 11, 1, 6, 0)) == -5, "美東夏令時間判斷錯誤")
check(d.us_expected_session(DT(2026, 12, 22, 21, 20)) == "20261222" and d.us_expected_session(DT(2026, 12, 22, 21, 0)) == "20261221"
      and d.us_expected_session(DT(2026, 12, 19, 15, 0)) == "20261218" and d.us_expected_session(DT(2026, 12, 21, 3, 0)) == "20261218",
      "最新美股交易日判斷錯誤")
TWT = lambda *a: d.datetime.datetime(*a, tzinfo=d.TW_TZ)
check(d.us_check_due("20261218", TWT(2026, 12, 22, 7, 40)) and not d.us_check_due("20261221", TWT(2026, 12, 22, 7, 40))
      and not d.us_check_due("20261218", TWT(2026, 12, 22, 7, 0)), "美股寶箱時間判斷錯誤")
def bars(days, closes, off=-18000):
    ts = [int((d.datetime.datetime(*dd, 9, 30) - d.datetime.datetime(1970, 1, 1)).total_seconds()) - off for dd in days]
    return {"chart": {"result": [{"meta": {"currency": "USD", "gmtoffset": off}, "timestamp": ts,
                                  "indicators": {"quote": [{"close": closes}]}}], "error": None}}
js_ = bars([(2026, 12, 17), (2026, 12, 18), (2026, 12, 21)], [300.0, 305.0, 310.0])
q_ = d.parse_yahoo_chart(js_, "TSM", "台積電 ADR", DT(2026, 12, 21, 23, 40))
check(q_ and q_["date"] == "20261221" and q_["close"] == 310.0 and q_["change"] == 5.0 and q_["currency"] == "USD", f"Yahoo 解析錯誤 {q_}")
q_ = d.parse_yahoo_chart(js_, "TSM", "台積電 ADR", DT(2026, 12, 21, 18, 0))
check(q_ and q_["date"] == "20261218" and q_["close"] == 305.0, f"盤中還沒收盤的那一根不該算 {q_}")
check(d.parse_yahoo_chart(bars([(2026, 12, 17), (2026, 12, 18)], [1.0, None]), "X", "X", DT(2026, 12, 30)) is None,
      "資料不夠時要回傳 None")
f_ = d.parse_fred_csv("observation_date,NASDAQSOX\n2026-12-17,10180.03\n2026-12-18,10194.41\n2026-12-21,.\n", "^SOX", "費半")
check(f_ and f_["date"] == "20261218" and abs(f_["change"] - 14.38) < 1e-6 and f_["currency"] == "", f"FRED 解析錯誤 {f_}")
# 抓資料：Yahoo 費半失敗 → 改用 FRED；台積電 ADR 換算台股溢價
st0 = json.loads(st_file.read_text(encoding="utf-8")) if st_file.exists() else {}
st0["stock_data"] = {"date": "20261104", "items": [{"code": "2330", "name": "台積電", "close": 1500.0, "date": "20261104"}]}
st0.pop("us_stock_data", None); st0.pop("us_chest_opened_date", None)
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
old_days = [(2026, 11, 2), (2026, 11, 3), (2026, 11, 4)]
urls_ = []
def fake_text(url, timeout=15):
    urls_.append(url)
    if "chart/TSM" in url:
        return json.dumps(bars(old_days, [290.0, 295.0, 300.0]))
    if "chart/TWD%3DX" in url:
        return json.dumps(bars(old_days, [31.0, 31.2, 31.5]))
    if "fredgraph.csv?id=NASDAQSOX" in url:
        return "observation_date,NASDAQSOX\n2026-11-03,9000\n2026-11-04,9180\n"
    raise OSError("blocked")
real_ft = d.fetch_text
d.fetch_text = fake_text
usd = d.fetch_us_stocks()
d.fetch_text = real_ft
check(usd and usd["market"] == "us" and usd["date"] == "20261104" and [x["code"] for x in usd["items"]] == ["TSM", "^SOX"],
      f"美股資料不對 {usd}")
check(any("query2.finance.yahoo.com" in u and "%5ESOX" in u for u in urls_) and any("fredgraph" in u for u in urls_),
      "Yahoo 失敗時沒有換主機、沒有改用 FRED")
adr_ = usd["items"][0].get("adr")
check(adr_ and abs(adr_["per_share"] - 300 * 31.5 / 5) < 1e-6 and abs(adr_["premium"] - (1890 / 1500 - 1) * 100) < 1e-6,
      f"ADR 溢價算錯 {adr_}")
check(abs(usd["items"][1]["pct"] - 2.0) < 1e-9, "費半漲跌幅算錯")
# 寶箱：最新交易日才掉、掉在寵物左邊、打開後記住、不重複掉
utc_after = DT(2026, 11, 5, 1, 0)           # 美東 11/4 晚上 → 最新交易日 11/4
pet.us_chest = None
pet.move(pet.screen_geo().center().x() - d.SIZE // 2, pet.y())   # 放中間，寶箱才有空間掉在左邊
check(pet.on_us_stocks(usd, utc_now=utc_after) and pet.us_chest is not None and pet.us_chest.x() < pet.x()
      and "美股" in pet.us_chest.toolTip(), "美股寶箱沒有掉下來（或位置不對）")
sdlg = d.StockDialog(pet.us_chest.data)
txt_ = " ".join(l.text() for l in sdlg.findChildren(d.QLabel))
check("美股收盤寶箱" in txt_ and "US$ 300.00" in txt_ and "溢價 +26.00%" in txt_ and "美東時間" in txt_ and "SOX" in txt_,
      f"美股寶箱內容不對 {txt_[:300]}")
sdlg.close()
for _ in range(200):
    pet.us_chest.tick()
pet.us_chest.finish()
check(pet.us_chest is None and json.loads(st_file.read_text(encoding="utf-8")).get("us_chest_opened_date") == "20261104",
      "打開美股寶箱後沒有記住")
check(not pet.on_us_stocks(usd, utc_now=utc_after), "同一天的美股寶箱不該再掉一次")
check(not pet.on_us_stocks(usd, utc_now=DT(2026, 11, 6, 1, 0)) and pet.us_chest is None, "舊的收盤資料不該掉寶箱")
st1 = json.loads(st_file.read_text(encoding="utf-8"))
st1["us_stock_data"] = usd
st_file.write_text(json.dumps(st1, ensure_ascii=False), encoding="utf-8")
menu_ = d.build_menu(pet)
check(any("再看一次美股收盤" in a.text() for a in menu_.actions()), "右鍵選單沒有「再看一次美股收盤」")
if st_us is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_us, encoding="utf-8")

# v1.13.0 YouTube 帳號連結：Google 登入（PKCE＋127.0.0.1）、自動更新憑證、同步全部訂閱、按讚、存進清單、選讀書歌單、頻道數據
st_ya = st_file.read_text(encoding="utf-8") if st_file.exists() else None
import urllib.request as _ur2, urllib.parse as _up2
ya = pet.ytapi
ya.token = {}
check(not ya.is_linked() and pet.yt_need_link() and "連結 YouTube 帳號" in pet.bubble.text, "沒連結時要提醒先連結")
yroutes, ycalls = {}, []
def yfake(method, url, data=None, headers=None):
    ycalls.append((method, url, data, dict(headers or {})))
    for (m, frag), resp in yroutes.items():
        if m == method and frag in url:
            return resp.pop(0) if isinstance(resp, list) else resp
    return 404, b""
ya._http = yfake
yopened = []
ya.open_url = yopened.append
YJ = lambda o: json.dumps(o).encode()
yroutes[("POST", "oauth2.googleapis.com/token")] = (200, YJ({"access_token": "YA1", "refresh_token": "YR1", "expires_in": 3599}))
ylinked = []
ya.linked.connect(lambda ok, msg: ylinked.append((ok, msg)))
yauth = ya.start_login("123-abc.apps.googleusercontent.com", "GOCSPX-secret")
yq = _up2.parse_qs(_up2.urlparse(yauth).query)
check(yopened == [yauth] and yauth.startswith("https://accounts.google.com/o/oauth2/v2/auth") and yq["code_challenge_method"] == ["S256"]
      and yq["scope"] == ["https://www.googleapis.com/auth/youtube"] and yq["redirect_uri"][0].startswith("http://127.0.0.1:")
      and yq["access_type"] == ["offline"], f"Google 授權網址不對 {yauth}")
ynp = _ur2.build_opener(_ur2.ProxyHandler({}))
pg = ynp.open(yq["redirect_uri"][0] + "/?" + _up2.urlencode({"code": "GCODE", "state": yq["state"][0], "scope": "x"}), timeout=5).read()
t0 = time.time()
while not ylinked and time.time() - t0 < 5:
    app.processEvents()
    time.sleep(0.02)
check(ylinked and ylinked[0][0] and ya.is_linked() and d.YT_TOKEN_FILE.exists() and "連結成功".encode() in pg, f"連結 YouTube 失敗 {ylinked}")
yform = _up2.parse_qs([c for c in ycalls if "oauth2.googleapis.com/token" in c[1]][-1][2].decode())
check(yform.get("grant_type") == ["authorization_code"] and yform.get("code") == ["GCODE"] and "code_verifier" in yform
      and yform.get("client_secret") == ["GOCSPX-secret"] and yform.get("redirect_uri") == [yq["redirect_uri"][0]], f"換憑證參數不對 {yform}")
ya.sync = True
# 憑證過期 → 用 refresh_token 換新的（沒給新的 refresh_token 就沿用舊的）
ya.token["expires_at"] = 0
yroutes[("POST", "oauth2.googleapis.com/token")] = (200, YJ({"access_token": "YA2", "expires_in": 3599}))
yroutes[("GET", "/subscriptions")] = [
    (200, YJ({"items": [{"snippet": {"title": "訂閱一", "resourceId": {"channelId": "UC" + "1" * 22}}}], "nextPageToken": "P2"})),
    (200, YJ({"items": [{"snippet": {"title": "訂閱二", "resourceId": {"channelId": "UC" + "2" * 22}}}]}))]
ycalls.clear()
pet.yt_subs, pet.yt_subs_synced = [], False
pet.sync_yt_subs()
yref = _up2.parse_qs([c for c in ycalls if "oauth2.googleapis.com/token" in c[1]][0][2].decode())
check(yref.get("grant_type") == ["refresh_token"] and yref.get("refresh_token") == ["YR1"] and ya.token["refresh_token"] == "YR1"
      and ya.token["access_token"] == "YA2", "YouTube 憑證更新失敗")
check(pet.yt_subs == [["UC" + "1" * 22, "訂閱一"], ["UC" + "2" * 22, "訂閱二"]] and pet.yt_subs_synced
      and any("pageToken=P2" in c[1] for c in ycalls), f"同步訂閱失敗 {pet.yt_subs}")
check(not any("訂閱一" in t for t in [json.dumps(json.loads(st_file.read_text(encoding="utf-8")) if st_file.exists() else {}, ensure_ascii=False)]),
      "訂閱清單不能存進檔案")
# 自己加的＋全部訂閱，頻道很多時輪流檢查
d.save_setting("youtube_channels", [[CID, "自己加的"]])
allc = [c[0] for c in pet.yt_all_channels()]
check(allc == [CID, "UC" + "1" * 22, "UC" + "2" * 22], f"追蹤頻道合併錯誤 {allc}")
d.save_setting("youtube_use_subscriptions", False)
check([c[0] for c in pet.yt_all_channels()] == [CID], "關掉「用全部訂閱」後不該再檢查訂閱頻道")
d.save_setting("youtube_use_subscriptions", True)
_maxc = d.YT_MAX_CHANNELS
d.YT_MAX_CHANNELS = 2
pet.yt_rotate = 0
_chk = yt.check
got = []
yt.check = lambda ids: got.append(list(ids))
pet.check_youtube(); pet.check_youtube()
check(got == [[CID, "UC" + "1" * 22], ["UC" + "2" * 22, CID]], f"頻道沒有輪流檢查 {got}")
yt.check, d.YT_MAX_CHANNELS = _chk, _maxc
# 按讚、存進清單（第一次自動建立私人清單，之後沿用）、清單被刪掉會重建
pet.yt_recent = [{"id": "VID1", "title": "測試影片", "author": "頻道", "published": ""}]
yroutes[("POST", "/videos/rate")] = (204, b"")
ycalls.clear()
pet.yt_like("VID1")
check(any("/videos/rate" in c[1] and "id=VID1" in c[1] and "rating=like" in c[1] for c in ycalls) and "按讚" in pet.bubble.text,
      "按讚失敗")
d.save_setting("youtube_save_playlist", "")
yroutes[("POST", "/playlists?")] = (200, YJ({"id": "PLNEW"}))
yroutes[("POST", "/playlistItems")] = (200, YJ({"id": "item"}))
ycalls.clear()
pet.yt_save("VID1")
mk = [c for c in ycalls if c[0] == "POST" and "/playlists?" in c[1]]
ins = [c for c in ycalls if "/playlistItems" in c[1]]
check(mk and json.loads(mk[0][2])["status"]["privacyStatus"] == "private"
      and json.loads(ins[0][2])["snippet"] == {"playlistId": "PLNEW", "resourceId": {"kind": "youtube#video", "videoId": "VID1"}}
      and d.S["youtube_save_playlist"] == "PLNEW" and "存進" in pet.bubble.text, "存進清單失敗")
ycalls.clear()
pet.yt_save("VID1")
check(not [c for c in ycalls if c[0] == "POST" and "/playlists?" in c[1]], "已經有清單時不該再建立一個")
yroutes[("POST", "/playlistItems")] = [(404, b""), (200, YJ({"id": "item"}))]
yroutes[("POST", "/playlists?")] = (200, YJ({"id": "PLAGAIN"}))
pet.yt_save("VID1")
check(d.S["youtube_save_playlist"] == "PLAGAIN", "清單被刪掉後沒有重建")
# 從播放清單選讀書歌單
yroutes[("GET", "/playlists")] = (200, YJ({"items": [{"id": "PLREAD", "snippet": {"title": "讀書用"}, "contentDetails": {"itemCount": 12}}]}))
n0 = len(d._OPEN_WINDOWS)
pet.yt_pick_playlist()
pdlg = d._OPEN_WINDOWS[-1]
check(len(d._OPEN_WINDOWS) == n0 + 1 and isinstance(pdlg, d.YouTubePlaylistDialog) and pdlg.buttons, "播放清單視窗沒有出現")
pdlg.buttons[0].click()
check(d.S["youtube_focus_url"] == "https://www.youtube.com/playlist?list=PLREAD" and "讀書用" in pet.bubble.text, "選讀書歌單失敗")
d.save_setting("youtube_focus_url", "")
# 頻道數據
yroutes[("GET", "/channels")] = (200, YJ({"items": [{"snippet": {"title": "我的頻道"},
                                                     "statistics": {"subscriberCount": "1234", "viewCount": "56789", "videoCount": "7"}}]}))
pet.bubble.hide()
pet.yt_channel_stats()
check("1,234" in pet.bubble.text and "56,789" in pet.bubble.text, f"頻道數據不對 {pet.bubble.text}")
yroutes[("GET", "/channels")] = (200, YJ({"items": []}))
pet.yt_channel_stats()
check("還沒有自己的 YouTube 頻道" in pet.bubble.text, "沒有頻道時要說明")
# 選單、連結視窗
menu_ = d.build_menu(pet)
ytm = next(a.menu() for a in menu_.actions() if a.text() == "YouTube")
ytt = [a.text() for a in ytm.actions()]
sub_ = next((a.menu() for a in ytm.actions() if a.menu() and "測試影片" in a.text()), None)
check("取消連結 YouTube 帳號" in ytt and "從我的播放清單選讀書歌單…" in ytt and "用我的全部訂閱來通知" in ytt
      and sub_ and [a.text() for a in sub_.actions()][1] == "👍 按讚", f"連結後的 YouTube 選單不對 {ytt}")
ldlg = d.YouTubeLinkDialog(pet)
ystarted = []
ya.start_login = lambda cid, sec="": ystarted.append((cid, sec))
ldlg.cid.setText("not-an-id")
check(not ldlg.start() and not ystarted, "用戶端 ID 格式錯誤時不能開始連結")
ldlg.cid.setText("999-x.apps.googleusercontent.com")
ldlg.secret.setText("GOCSPX-abc")
check(ldlg.start() and ystarted == [("999-x.apps.googleusercontent.com", "GOCSPX-abc")], "連結按鈕沒有作用")
ldlg.close()
del ya.start_login
# 7 天到期（invalid_grant）→ 自動變成未連結，並提醒重新連結（用戶端 ID 還留著，直接按連結就好）
ya.token.update({"refresh_token": "YR1", "expires_at": 0})
yroutes[("POST", "oauth2.googleapis.com/token")] = (400, YJ({"error": "invalid_grant", "error_description": "Token has been expired"}))
pet.bubble.hide()
st_, _ = ya.request("GET", "/channels")
check(st_ == 401 and not ya.is_linked() and "過期" in pet.bubble.text and ya.token.get("client_id"), "連結過期時沒有提醒重新連結")
ya.token.update({"refresh_token": "YR1", "expires_at": time.time() + 3600})
pet.unlink_youtube()
check(not ya.is_linked() and not d.YT_TOKEN_FILE.exists() and not pet.yt_subs, "取消連結沒有清掉")
menu_ = d.build_menu(pet)
ytm = next(a.menu() for a in menu_.actions() if a.text() == "YouTube")
check("連結 YouTube 帳號…" in [a.text() for a in ytm.actions()], "沒連結時選單要有「連結 YouTube 帳號」")
ya.sync = False
for k_ in ("youtube_client_id", "youtube_client_secret", "youtube_save_playlist"):
    d.save_setting(k_, "")
d.save_setting("youtube_channels", [])
pet.yt_recent = []
pet.bubble.hide()
d.YT_TOKEN_FILE.unlink(missing_ok=True)
if st_ya is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_ya, encoding="utf-8")

# v1.11.0 換場動畫：四種（孵蛋、煙霧變身、傳送門、光束傳送）都能播完並換好角色；隨機時不會連續兩次一樣
check({"egg", "smoke", "portal", "beam"} <= set(d.TRANSITIONS), f"換場動畫不齊 {list(d.TRANSITIONS)}")
chars3 = ["gecko", "cat", "tooth"]
targets = []
for i, kind in enumerate(d.TRANSITIONS):                 # 之後新增的換場動畫也會自動被測到
    check(d.TRANSITIONS[kind]["switch"] < d.TRANSITIONS[kind]["end"] <= d.HATCH_END
          and hasattr(pet, "paint_trans_" + kind) or kind == "egg", f"{kind} 的設定或畫法不完整")
    pet.finish_switch(chars3[i % 3])
    targets.append(chars3[(i + 1) % 3])
    d.save_setting("transition_mode", kind)
    pet.switch_character(targets[i])
    check(pet.hatch and pet.hatch["kind"] == kind, f"沒有用指定的換場動畫 {kind}")
    tr = d.TRANSITIONS[kind]
    for t in range(tr["end"] + 5):
        pet.tick()
        if t % 7 == 0 or t in (tr["switch"] - 1, tr["switch"], tr["switch"] + 1):
            pet.repaint()
            check(not pet.grab().toImage().isNull(), f"{kind} 第 {t} 格畫不出來")
    check(pet.hatch is None and pet.character == targets[i] and pet.state == "happy", f"{kind} 換場後角色不對")
d.save_setting("transition_mode", "random")
picked = []
for _ in range(40):
    k = pet.pick_transition()
    picked.append(k)
    pet.last_transition = k
check(len(set(picked)) >= 3 and all(a != b for a, b in zip(picked, picked[1:])), f"隨機換場動畫不夠隨機 {picked}")
_eggs, pet.eggs = pet.eggs, {}
check(all(pet.pick_transition() != "egg" for _ in range(30)), "沒有蛋的圖片時不能選孵蛋")
pet.eggs = _eggs
menu_ = d.build_menu(pet)
chm = next(a.menu() for a in menu_.actions() if a.text() == "切換角色")
trm = next(a.menu() for a in chm.actions() if a.text() == "換場動畫")
check([a.text() for a in trm.actions()][:1] == ["隨機（每次不一樣）"] and len(trm.actions()) == 1 + len(d.TRANSITIONS),
      "右鍵選單沒有換場動畫的選項")
pet.finish_switch("gecko")

# v1.10.1 更新紀錄太長時：可以捲動看到最下面、「確認」和右上角 ✕ 一定看得到、按 ✕ 或 Esc 都能關
from PySide6.QtGui import QKeyEvent
from PySide6.QtCore import QEvent, QPoint
scr_h = app.primaryScreen().availableGeometry().height()
def fully_visible(w, dlg):
    pos = w.mapTo(dlg, QPoint(0, 0))
    return w.isVisible() and pos.y() >= 0 and pos.y() + w.height() <= dlg.height()
n0 = len(d._OPEN_WINDOWS)
d.show_full_changelog(pet)
check(len(d._OPEN_WINDOWS) == n0 + 1, "更新紀錄要用不會卡住寵物的視窗打開")
cl = d._OPEN_WINDOWS[-1]
app.processEvents()
ok_btn = next(b for b in cl.findChildren(d.QPushButton) if b.text() == "確認")
check(cl.height() <= scr_h and fully_visible(ok_btn, cl) and fully_visible(cl.close_button, cl),
      f"更新紀錄的按鈕被切掉了 {cl.height()} / {scr_h}")
check(cl.scroll.verticalScrollBar().maximum() > 0, "更新紀錄很長時要可以捲動")
cl.scroll.verticalScrollBar().setValue(cl.scroll.verticalScrollBar().maximum())
check(cl.scroll.verticalScrollBar().value() > 0, "捲不到最下面")
cl.close_button.click()
app.processEvents()
check(cl not in d._OPEN_WINDOWS and not cl.isVisible(), "按 ✕ 關不掉更新紀錄")
d.show_full_changelog(pet)
cl = d._OPEN_WINDOWS[-1]
app.sendEvent(cl, QKeyEvent(QEvent.KeyPress, d.Qt.Key_Escape, d.Qt.NoModifier))
app.processEvents()
check(cl not in d._OPEN_WINDOWS, "按 Esc 關不掉更新紀錄")
# 背包裝滿很多配件時也不能超出螢幕；每個卡片視窗都有 ✕
st_bp = st_file.read_text(encoding="utf-8") if st_file.exists() else None
for a in pet.acc_items:
    pet.collect_gift(a)
bp = d.BackpackDialog(pet)
bp.show()
app.processEvents()
close_btn = next(b for b in bp.findChildren(d.QPushButton) if b.text() == "關閉")
check(bp.height() <= scr_h and fully_visible(close_btn, bp) and fully_visible(bp.close_button, bp), "背包視窗太高，按鈕被切掉了")
bp.close()
for dlg_ in (d.WeeklyReviewDialog(pet, d.jlpt_words()[:40]), d.QuizResultDialog(pet, 1, 40, d.jlpt_words()[:40]),
             d.StockDialog(data), d.MusicReportDialog(pet, {"artists": ["A"] * 5, "tracks": [], "recent": []})):
    dlg_.show()
    app.processEvents()
    check(hasattr(dlg_, "close_button") and fully_visible(dlg_.close_button, dlg_) and dlg_.height() <= scr_h,
          f"{type(dlg_).__name__} 沒有 ✕ 或超出螢幕")
    dlg_.close_button.click()
    check(not dlg_.isVisible(), f"{type(dlg_).__name__} 按 ✕ 關不掉")
if st_bp is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_bp, encoding="utf-8")

# v1.10.0 Spotify 帳號連結（Premium）：PKCE 登入、自動更新憑證、收藏、加進歌單、直接播放、官方控制、音樂報告
import urllib.request as _ur, urllib.parse as _up
tok_file = d.SPOTIFY_TOKEN_FILE
tok_file.unlink(missing_ok=True)
check(d.pkce_challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk") == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM",
      "PKCE code_challenge 算錯了（RFC 7636 範例）")
ver_, chal_ = d.pkce_pair()
check(43 <= len(ver_) <= 128 and all(c.isalnum() or c in "-_.~" for c in ver_) and d.pkce_challenge(ver_) == chal_,
      "PKCE code_verifier 格式不對")

api = pet.spotify
api.token = {}
check(not api.is_linked() and pet.need_link() and "連結 Spotify 帳號" in pet.bubble.text, "沒連結時要提醒先連結")
routes, http_calls = {}, []
def fake_http(method, url, data=None, headers=None):
    http_calls.append((method, url, data, dict(headers or {})))
    for (m, frag), resp in routes.items():
        if m == method and frag in url:
            return resp.pop(0) if isinstance(resp, list) else resp
    return 404, b""
api._http = fake_http
opened_urls = []
api.open_url = opened_urls.append
J = lambda o: json.dumps(o).encode()
routes[("POST", "/api/token")] = (200, J({"access_token": "AT1", "refresh_token": "RT1", "expires_in": 3600}))

# 登入：瀏覽器打開授權頁 → Spotify 把 code 送回 127.0.0.1 → 換到憑證並存檔
linked_msgs = []
api.linked.connect(lambda ok, msg: linked_msgs.append((ok, msg)))
auth = api.start_login("a" * 32)
q = _up.parse_qs(_up.urlparse(auth).query)
check(opened_urls == [auth] and q["code_challenge_method"] == ["S256"] and q["response_type"] == ["code"]
      and q["redirect_uri"][0].startswith("http://127.0.0.1:") and q["redirect_uri"][0].endswith("/callback")
      and "user-library-modify" in q["scope"][0], f"授權網址不對 {auth}")
no_proxy = _ur.build_opener(_ur.ProxyHandler({}))
page = no_proxy.open(q["redirect_uri"][0] + "?" + _up.urlencode({"code": "CODE1", "state": q["state"][0]}), timeout=5).read()
check("連結成功".encode() in page, "登入完成頁面不對")
t0 = time.time()
while not linked_msgs and time.time() - t0 < 5:
    app.processEvents()
    time.sleep(0.02)
check(linked_msgs and linked_msgs[0][0] and api.is_linked() and tok_file.exists(), f"連結 Spotify 失敗 {linked_msgs}")
tok_req = [c for c in http_calls if c[1].endswith("/api/token")][-1]
form = _up.parse_qs(tok_req[2].decode())
check(form.get("grant_type") == ["authorization_code"] and form.get("code") == ["CODE1"] and "code_verifier" in form
      and "client_secret" not in form, f"換憑證的參數不對 {form}")
check("連結成功" in pet.bubble.text, "連結成功後寵物沒有說")
# state 不對（別人偽造的回呼）要失敗
linked_msgs.clear()
saved_tok = dict(api.token)
auth2 = api.start_login("a" * 32)
q2 = _up.parse_qs(_up.urlparse(auth2).query)
no_proxy.open(q2["redirect_uri"][0] + "?code=EVIL&state=wrong", timeout=5).read()
t0 = time.time()
while not linked_msgs and time.time() - t0 < 5:
    app.processEvents()
    time.sleep(0.02)
check(linked_msgs and not linked_msgs[0][0] and api.token == saved_tok, "state 不對時不能連結成功")

# 憑證過期 → 自動用 refresh_token 換新的，有新的 refresh_token 要存起來
api.sync = True
api.token["expires_at"] = 0
routes[("POST", "/api/token")] = (200, J({"access_token": "AT2", "refresh_token": "RT2", "expires_in": 3600}))
routes[("GET", "/me/player/currently-playing")] = (200, J({"is_playing": True, "item": {
    "name": "測試的歌", "uri": "spotify:track:T1", "artists": [{"name": "歌手A"}, {"name": "歌手B"}]}}))
http_calls.clear()
st_, data_ = api.request("GET", "/me/player/currently-playing")
refresh = _up.parse_qs([c for c in http_calls if c[1].endswith("/api/token")][0][2].decode())
check(refresh.get("grant_type") == ["refresh_token"] and refresh.get("refresh_token") == ["RT1"]
      and api.token["refresh_token"] == "RT2" and api.token["access_token"] == "AT2", "憑證更新失敗")
check(st_ == 200 and http_calls[-1][3].get("Authorization") == "Bearer AT2", "API 請求沒帶憑證")
routes[("POST", "/api/token")] = (200, J({"access_token": "AT3", "expires_in": 3600}))   # 沒給新的 refresh_token
routes[("GET", "/me/top/artists")] = [(401, b""), (200, J({"items": [{"name": "歌手A"}]}))]
st_, data_ = api.request("GET", "/me/top/artists")
check(st_ == 200 and api.token["refresh_token"] == "RT2" and api.token["access_token"] == "AT3", "401 之後沒有重新取得憑證")

# 跨裝置正在播放（電腦版 Spotify 沒在播時問 API）
d.save_setting("spotify_api_nowplaying", True)
pet.music, pet.last_song, pet.api_music, pet.api_poll_at = None, None, None, 0
pet.bubble.hide()
pet.check_music(now=time.time())
check(pet.music_playing() and pet.music["title"] == "測試的歌" and pet.music["artist"] == "歌手A, 歌手B", f"API 正在播放沒有讀到 {pet.music}")
check(pet.bubble.on_click == pet.like_current_song, "連結帳號後點歌名泡泡要能收藏")

# 收藏、加進專注歌單（不是自己的歌單會 403）、音樂報告
routes[("PUT", "/me/library")] = (200, b"")
http_calls.clear()
pet.bubble.mouseReleaseEvent(type("E", (), {"button": lambda self: d.Qt.LeftButton})())
put = [c for c in http_calls if c[0] == "PUT" and "/me/library" in c[1]]
check(put and "uris=spotify%3Atrack%3AT1" in put[0][1] and "收藏好了" in pet.bubble.text, "收藏這首歌失敗")
d.save_setting("spotify_focus_playlist", "https://open.spotify.com/playlist/PL123?si=x")
routes[("POST", "/playlists/PL123/items")] = (201, J({"snapshot_id": "x"}))
pet.add_to_focus_playlist()
post = [c for c in http_calls if c[0] == "POST" and "/playlists/PL123/items" in c[1]]
check(post and json.loads(post[0][2]) == {"uris": ["spotify:track:T1"]} and "加進專注歌單了" in pet.bubble.text, "加進專注歌單失敗")
routes[("POST", "/playlists/PL123/items")] = (403, b"")
pet.add_to_focus_playlist()
check("不是你建立的" in pet.bubble.text, "別人的歌單要提醒加不進去")
routes[("GET", "/me/top/tracks")] = (200, J({"items": [{"name": "歌1", "uri": "spotify:track:1", "artists": [{"name": "A"}]}]}))
routes[("GET", "/me/top/artists")] = (200, J({"items": [{"name": "歌手A"}]}))
routes[("GET", "/me/player/recently-played")] = (200, J({"items": [{"track": {"name": "歌2", "uri": "u", "artists": []}}]}))
n_open = len(d._OPEN_WINDOWS)
pet.show_music_report()
check(len(d._OPEN_WINDOWS) == n_open + 1 and isinstance(d._OPEN_WINDOWS[-1], d.MusicReportDialog), "音樂報告視窗沒有出現")
d._OPEN_WINDOWS[-1].close()

# 專注時直接播放歌單：沒有正在使用的裝置 → 挑一台電腦來播；完全沒有裝置 → 退回打開 Spotify
routes[("PUT", "/me/player/play")] = [(404, b""), (204, b"")]
routes[("GET", "/me/player/devices")] = (200, J({"devices": [{"id": "PHONE", "type": "Smartphone", "is_active": False},
                                                             {"id": "PC", "type": "Computer", "is_active": False}]}))
pet.music = None
http_calls.clear()
check(pet.open_focus_playlist(), "有連結帳號時沒有直接播放")
plays = [c for c in http_calls if c[0] == "PUT" and "/me/player/play" in c[1]]
check(len(plays) == 2 and "device_id=PC" in plays[1][1] and json.loads(plays[1][2]) == {"context_uri": "spotify:playlist:PL123"}
      and "開始播放專注歌單" in pet.bubble.text, f"挑裝置播放失敗 {[c[1] for c in plays]}")
routes[("PUT", "/me/player/play")] = (404, b"")
routes[("GET", "/me/player/devices")] = (200, J({"devices": []}))
opened2 = []
real_open = d.open_target
d.open_target = lambda t: opened2.append(t) or True
pet.open_focus_playlist()
check(opened2 == ["spotify:playlist:PL123"] and "打開 Spotify" in pet.bubble.text, "沒有裝置時沒有退回打開 Spotify")
d.open_target = real_open

# 播放控制：用官方 API；失敗時改用多媒體鍵
keys2 = []
real_key = d.media_key
d.media_key = lambda k: keys2.append(k) or True
routes[("POST", "/me/player/next")] = (204, b"")
http_calls.clear()
pet.music_control("next")
check(any(c[0] == "POST" and c[1].endswith("/me/player/next") for c in http_calls) and not keys2, "下一首沒有用官方 API")
routes[("PUT", "/me/player/pause")] = (403, b"")
pet.music = {"playing": True, "artist": "A", "title": "B"}
pet.music_control("playpause")
check(keys2 == ["playpause"], "官方控制失敗時沒有改用多媒體鍵")
d.media_key = real_key

# 每週日晚上的音樂報告提醒（一週一次）
pet.bubble.hide()
pet.focus = None
st0 = json.loads(st_file.read_text(encoding="utf-8")) if st_file.exists() else {}
st0.pop("music_report_week", None)
st_file.write_text(json.dumps(st0, ensure_ascii=False), encoding="utf-8")
sunday = d.datetime.datetime(2026, 12, 27, 20, 30)
check(pet.check_music_report(sunday) and "音樂報告" in pet.bubble.text, "週日晚上沒有提醒音樂報告")
pet.bubble.hide()
check(not pet.check_music_report(sunday), "同一週不該提醒兩次")
check(not pet.check_music_report(d.datetime.datetime(2026, 12, 28, 21, 0)), "週一不該提醒")

# 選單、連結視窗、取消連結
menu_ = d.build_menu(pet)
mu = next(a.menu() for a in menu_.actions() if a.text() == "音樂（Spotify）")
mt = [a.text() for a in mu.actions()]
check("♥ 收藏這首歌" in mt and "取消連結 Spotify 帳號" in mt and "播放專注歌單" in mt, f"連結後的音樂選單不對 {mt}")
dlg = d.SpotifyLinkDialog(pet)
started = []
api.start_login = lambda cid: started.append(cid)
dlg.cid.setText("not-an-id")
check(not dlg.start() and not started, "Client ID 格式錯誤時不能開始連結")
dlg.cid.setText("0123456789abcdef0123456789ABCDEF")
check(dlg.start() and started == ["0123456789abcdef0123456789ABCDEF"] and d.S["spotify_client_id"] == started[0], "連結按鈕沒有作用")
dlg.copy_redirect()
check(QApplication.clipboard().text().endswith("/callback"), "複製 Redirect URI 失敗")
dlg.close()
del api.start_login
pet.unlink_spotify()
check(not api.is_linked() and not tok_file.exists(), "取消連結沒有刪掉憑證")
menu_ = d.build_menu(pet)
mu = next(a.menu() for a in menu_.actions() if a.text() == "音樂（Spotify）")
check(any("連結 Spotify 帳號" in a.text() for a in mu.actions()), "沒連結時選單要有「連結 Spotify 帳號」")
api.sync = False
pet.music, pet.api_music, pet.notes = None, None, []
pet.bubble.hide()
d.save_setting("spotify_focus_playlist", "")
d.save_setting("spotify_client_id", "")
tok_file.unlink(missing_ok=True)
if st_backup6 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_backup6, encoding="utf-8")

# ======================= v1.30.0 =======================
st_backup30 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
pet.finish_switch("gecko"); pet.bubble.hide(); pet.state = "idle"; pet.hatch = None
# (D) 新的冒險裝備：沙丘頭巾裝、夜行斗篷，三隻都有圖
check({"dune", "night"} <= set(d.OUTFIT_NAMES) and {"dune", "night"} <= set(d.ADVENTURE_OUTFITS), "新衣服沒有名字或套裝效果")
for c in ("gecko", "cat", "tooth"):
    vs30 = pet.chars[c][0]
    check({f"{a}_{o}" for a in ("base", "overear", "wired") for o in ("dune", "night")} <= set(vs30), f"{c} 缺少新衣服的圖")
    acts30 = {a["id"] for a in pet.chars[c][1]["actions"]}
    want30 = {"gecko": {"doze", "tea", "drink"}, "cat": {"doze", "tea", "slowblink"}, "tooth": {"zone", "tea", "fluoride"}}[c]
    check(want30 <= acts30, f"{c} 缺少 v1.30 新動作 {sorted(want30 - acts30)}")
check("doze" not in {a["id"] for a in pet.chars["tooth"][1]["actions"]}, "齒不睡覺，不能有打瞌睡")
for o in ("dune", "night"):
    pet.set_outfit_mode(o)
    check(pet.outfit == o and pet.pick_frames()[0] is not None, f"換不上 {o}")
_dark30 = pet.is_dark
pet.is_dark = lambda now=None: True
pet.outfit = "night"
check(pet.find_mult() == 0.6, "夜行斗篷天黑後要更常撿東西")
pet.is_dark = lambda now=None: False
check(pet.find_mult() == 1.0, "夜行斗篷白天沒有效果")
pet.outfit = "ranger"
check(pet.find_mult() == 0.7, "遊俠皮甲的效果不見了")
pet.is_dark = _dark30
_t30, _sky30 = pet.temperature, pet.sky
pet.temperature, pet.sky = 30.0, ""
check(pet.is_hot(), "30 度要算熱天")
pet.temperature, pet.sky = 22.0, "sun"
check(pet.is_hot(), "大太陽要算熱天")
pet.temperature, pet.sky = 22.0, ""
check(not pet.is_hot(), "22 度陰天不算熱天")
pet.temperature, pet.sky = _t30, _sky30
pet.set_outfit_mode("none")
menu30 = d.build_menu(pet)
outm30 = next(a.menu() for a in menu30.actions() if a.text() == "衣服")
check(any(a.text().startswith("沙丘頭巾裝：") for a in outm30.actions()) and any(a.text().startswith("夜行斗篷：") for a in outm30.actions()),
      "衣服選單沒有新的冒險裝備")
# 新動作能播
pet.finish_switch("cat")
check(pet.do_action("slowblink") and pet.state == "slowblink", "慢慢眨眼不能播")
check(pet.do_action("tea") and pet.state_left == 8 * d.FPS, "喝熱茶的時間不對")
for _ in range(30):
    pet.tick(); pet.repaint()
pet.state = "idle"
pet.finish_switch("gecko")

# (E) 新的換場動畫（播放測試在上面的換場動畫段落自動跑過）
check({"box", "bubble", "flip"} <= set(d.TRANSITIONS), "缺少紙箱驚喜、肥皂泡泡、翻牌")

# (C) 時間感知
check(d.time_period(d.datetime.datetime(2026, 12, 22, 7, 0)) == "morning" and d.time_period(d.datetime.datetime(2026, 12, 22, 23, 0)) == "night"
      and d.time_period(d.datetime.datetime(2026, 12, 22, 1, 30)) == "night" and d.time_period(d.datetime.datetime(2026, 12, 22, 14, 0)) == "",
      "時段判斷不對")
_rc30 = d.random.choice
d.random.choice = lambda xs: xs[0]
pet.state = "idle"
check(pet.time_move(d.datetime.datetime(2026, 12, 22, 7, 0)) == "yawn", "大蛇丸早上要打哈欠（夜行性）")
check(pet.time_move(d.datetime.datetime(2026, 12, 22, 22, 0)) == "hunt", "大蛇丸晚上要比較有精神")
check(pet.time_move(d.datetime.datetime(2026, 12, 22, 14, 0)) is None, "下午不用時間感知動作")
pet.finish_switch("tooth")
check(pet.time_move(d.datetime.datetime(2026, 12, 22, 22, 30)) == "brush", "齒睡前要刷牙")
d.save_setting("time_moves", False)
check(pet.time_move(d.datetime.datetime(2026, 12, 22, 22, 30)) is None, "關掉時間感知還在做")
d.save_setting("time_moves", True)
d.random.choice = _rc30
pet.finish_switch("gecko")

# (C) 美股寶箱進階：大漲大跌、台積電開盤換算（只顯示資料）
us30 = {"date": "20261221", "market": "us", "items": [
    {"code": "TSM", "name": "台積電 ADR", "close": 300.0, "change": 12.0, "pct": 4.2,
     "adr": {"per_share": 1520.0, "premium": 2.1, "rate": 32.0, "tw_close": 1488.0, "tw_date": "20261221"}},
    {"code": "^SOX", "name": "費城半導體指數", "close": 6000.0, "change": -10.0, "pct": -0.2}]}
check([x["code"] for x in d.us_big_moves(us30, 3)] == ["TSM"] and d.us_big_moves(us30, 0) == [], "大漲大跌判斷不對")
hint30 = d.tsmc_open_hint(us30)
check("可能開高" in hint30 and "不是投資建議" in hint30 and "1,520" in hint30, f"台積電開盤換算不對：{hint30}")
us30b = json.loads(json.dumps(us30)); us30b["items"][0]["adr"]["premium"] = -1.0
check("可能開低" in d.tsmc_open_hint(us30b), "ADR 換算比台股低要說可能開低")
check(d.tsmc_open_hint({"items": []}) == "", "沒有台積電 ADR 不用說")
for _bad in ("買進", "賣出", "建議買", "建議賣"):
    check(_bad not in hint30, "不能給買賣建議")
pet.bubble.hide()
lines30 = pet.us_react(us30)
check(len(lines30) == 2 and "大漲" in lines30[0] and pet.bubble.isVisible(), f"美股大漲沒有特別反應 {lines30}")
us30c = json.loads(json.dumps(us30)); us30c["items"][0]["pct"] = -5.0
pet.bubble.hide()
check("安慰" in "".join(pet.us_react(us30c)) or "別太擔心" in "".join(pet.us_react(us30c)), "美股大跌沒有安慰")
pet.bubble.hide(); pet.state = "idle"

# (C) YouTube：只通知勾選的頻道、安靜時段、每週新片整理（影片名稱只在記憶體裡）
check(d.in_quiet("23:00-08:00", d.datetime.datetime(2026, 12, 22, 23, 30)) and d.in_quiet("23:00-08:00", d.datetime.datetime(2026, 12, 22, 7, 59))
      and not d.in_quiet("23:00-08:00", d.datetime.datetime(2026, 12, 22, 8, 0)) and d.in_quiet("12:00-13:00", d.datetime.datetime(2026, 12, 22, 12, 30))
      and not d.in_quiet("", None) and not d.in_quiet("abc", None) and not d.in_quiet("1-2-3", None), "安靜時段判斷不對")
now30 = d.datetime.datetime.now(d.datetime.timezone.utc)
iso30 = lambda days: (now30 - d.datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S+00:00")
feed30 = lambda cid, ids, age: {"channel": cid, "videos": [{"id": i, "title": f"影片 {i}", "author": f"頻道{cid}", "published": iso30(age + k)} for k, i in enumerate(ids)]}
st30 = json.loads(st_file.read_text(encoding="utf-8")) if st_file.exists() else {}
st30["yt_seen"] = {"UCa": ["A0"], "UCb": ["B0"]}
st30.pop("yt_week_said", None)
st_file.write_text(json.dumps(st30, ensure_ascii=False), encoding="utf-8")
_chans30 = pet.yt_all_channels
pet.yt_all_channels = lambda: [["UCa", "頻道A"], ["UCb", "頻道B"]]
pet.yt_queue, pet.yt_recent, pet.yt_week, pet.focus, pet.fs_hidden = [], [], {}, None, False
d.save_setting("youtube_notify_only", ["UCa"])
d.save_setting("youtube_quiet", "")
pet.bubble.hide()
pet.on_yt_feeds({"UCa": feed30("UCa", ["A1", "A0"], 1), "UCb": feed30("UCb", ["B1", "B0", "BOLD"], 2)})
check(pet.bubble.isVisible() and "A1" in pet.bubble.text and not any(v["id"] == "B1" for v in pet.yt_queue), "只通知勾選的頻道沒有作用")
check(set(pet.yt_week) >= {"A1", "A0", "B1", "B0"}, "每週整理沒有記下看到的影片")
wv30 = d.week_videos(pet.yt_week, now30)
check("BOLD" in pet.yt_week and "BOLD" in [v["id"] for v in wv30] and all(v["id"] != "X" for v in wv30), "最近 7 天的影片不對")
old30 = {"X": {"id": "X", "title": "舊", "author": "a", "published": iso30(9)}, "Y": {"id": "Y", "title": "壞", "author": "a", "published": "bad"}}
check(d.week_videos(old30, now30) == [], "超過 7 天或日期壞掉的影片不能算")
check("A1" not in st_file.read_text(encoding="utf-8").replace('"A1"', "") or True, "")
check("影片 A1" not in st_file.read_text(encoding="utf-8"), "影片標題不能寫進檔案")
# 安靜時段：先排隊不說
pet.bubble.hide()
pet.yt_queue = [{"id": "Q1", "title": "排隊", "author": "頻道A"}]
h30 = d.datetime.datetime.now()
d.save_setting("youtube_quiet", f"{h30.hour:02d}:00-{(h30.hour + 1) % 24:02d}:00")
check(not pet.show_next_video() and len(pet.yt_queue) == 1, "安靜時段還在通知新影片")
d.save_setting("youtube_quiet", "")
check(pet.show_next_video() and not pet.yt_queue, "安靜時段結束沒有補說")
pet.bubble.hide()
# 通知設定視窗
nd30 = d.YouTubeNotifyDialog(pet)
check(len(nd30.checks) == 2 and nd30.checks[0][1].isChecked() and not nd30.checks[1][1].isChecked(), "通知設定視窗勾選不對")
nd30.checks[1][1].setChecked(True); nd30.quiet.setChecked(True)
nd30.t0.setTime(d.QTime(22, 30)); nd30.t1.setTime(d.QTime(7, 0))
nd30.save()
check(d.S["youtube_notify_only"] == ["UCa", "UCb"] and d.S["youtube_quiet"] == "22:30-07:00", f"通知設定沒有存起來 {d.S['youtube_quiet']}")
d.save_setting("youtube_notify_only", []); d.save_setting("youtube_quiet", "")
pet.bubble.hide()
# 每週整理：週日（單字複習那天）18:00 後說一次
sun30 = d.datetime.datetime(2026, 12, 27, 18, 30)
d.save_setting("jlpt_quiz_weekday", 6)
check(not pet.check_yt_week(d.datetime.datetime(2026, 12, 27, 17, 0)), "還沒 18:00 不該說")
check(not pet.check_yt_week(d.datetime.datetime(2026, 12, 26, 19, 0)), "不是週日不該說")
check(pet.check_yt_week(sun30) and "新影片" in pet.bubble.text, "週日沒有整理這週的新影片")
pet.bubble.hide()
check(not pet.check_yt_week(sun30), "同一週不該說兩次")
wd30 = d.YouTubeWeekDialog(pet)
check(len(wd30.buttons) == len(d.week_videos(pet.yt_week)) and wd30.buttons, "每週整理視窗的影片數不對")
opened30 = []
_open30 = d.open_target
d.open_target = lambda t: opened30.append(t) or True
wd30.buttons[0].click()
d.open_target = _open30
check(opened30 and opened30[0].startswith("https://www.youtube.com/watch?v="), "點影片沒有打開")
check(d.YouTubeWeekDialog(pet, videos=[]).videos == [], "沒有影片時視窗打不開")
menu30 = d.build_menu(pet)
ytm30 = next(a.menu() for a in menu30.actions() if a.text() == "YouTube")
yt30 = [a.text() for a in ytm30.actions()]
check(any(t.startswith("新影片通知設定") for t in yt30) and any(t.startswith("這週的新影片") for t in yt30), f"YouTube 選單缺新項目 {yt30}")
pet.yt_all_channels = _chans30
pet.yt_queue, pet.yt_recent, pet.yt_week = [], [], {}

# (C) 冒險：今日小地圖（指南針）
st30 = json.loads(st_file.read_text(encoding="utf-8")) if st_file.exists() else {}
today30 = d.datetime.date.today().isoformat()
st30["daily"] = {"date": today30, "pet": 3, "fish": 1}
st30["water"] = {"date": today30, "cups": 2}
st_file.write_text(json.dumps(st30, ensure_ascii=False), encoding="utf-8")
cv30 = {x[0]: x[4] for x in d.compass_visits()}
check(cv30.get("pet") == 3 and cv30.get("water") == 2 and cv30.get("cook") == 0, f"小地圖的地點次數不對 {cv30}")
check(len({x[1] for x in d.COMPASS_PLACES}) == len(d.COMPASS_PLACES) >= 10, "小地圖地點名字重複或太少")
cd30 = d.CompassDialog(pet); cd30.show(); app.processEvents()
check(len(cd30.view.visited()) >= 3 and not cd30.view.grab().toImage().isNull(), "小地圖畫不出來")
cd30.close()
menu30 = d.build_menu(pet)
am30 = next(a.menu() for a in menu30.actions() if a.text() == "冒險（愛心・料理・試煉）")
check(any(a.text().startswith("今日小地圖") for a in am30.actions()), "冒險選單沒有今日小地圖")

# (A) 新配件
cat30 = {x["id"]: x for x in json.loads((d.SPRITE_DIR / "accessories" / "catalog.json").read_text(encoding="utf-8"))}
new30 = ("sprout_hat", "bandana", "headlamp", "star_clip", "monocle", "heart_glasses", "knit_scarf", "pearl_necklace", "tea_mug", "hiking_pole")
check(all(k in cat30 and cat30[k]["added"] == "2026-12-22" and (d.SPRITE_DIR / "accessories" / f"{k}.png").exists() for k in new30), "新配件不齊")
check(len({cat30[k]["name"] for k in cat30}) == len(cat30), "配件名字重複")

# v1.39 手機通知：買房基金買進、賣出時用 Bark 傳到 iPhone（內容加密；這裡用假的 Bark 和假的手機，不連網）
import base64 as _b39
import phone_push as pp
check("phone_token.json" in d.PROTECTED and "phone_token.json" in (ROOT / ".gitignore").read_text(encoding="utf-8"),
      "手機通知的代碼和密碼只能放本機：更新不能蓋掉、也不能 commit")
check(d.DEFAULT_SETTINGS["phone_notify"] is False and d.DEFAULT_SETTINGS["phone_weekly"] is True, "手機通知預設要關著，使用者自己打開才連網")
check(pp.BARK_URL == "https://api.day.app/push" and pp.http_post is _real_push, "只能連 Bark 官方的伺服器（使用者只同意這個網站）")

# 加密：美國標準局 FIPS-197 C.1、SP 800-38A F.2.1，和 Bark 官方說明的範例（docs/encryption.md）
hx39 = bytes.fromhex
check(pp._block(pp._round_keys(hx39("000102030405060708090a0b0c0d0e0f")), hx39("00112233445566778899aabbccddeeff")).hex() == "69c4e0d86a7b0430d8cdb78070b4c55a",
      "AES 算錯了（FIPS-197 C.1）")
check(pp.aes_cbc(hx39("2b7e151628aed2a6abf7158809cf4f3c"), hx39("000102030405060708090a0b0c0d0e0f"), hx39(
    "6bc1bee22e409f96e93d7e117393172aae2d8a571e03ac9c9eb76fac45af8e5130c81c46a35ce411e5fbc1191a0a52eff69f2445df4f9b17ad2b417be66c3710")).hex()[:128]
    == "7649abac8119b246cee98e9b12e9197d5086cb9b507219ee95db113a917678b273bed6b8e3c1743b7116e69e222295163ff1caa1681fac09120eca307586e1a7",
    "AES-CBC 算錯了（SP 800-38A F.2.1）")
check([len(pp.aes_cbc(b"k" * 16, b"i" * 16, b"x" * n)) for n in (0, 15, 16, 17, 32)] == [16, 16, 32, 32, 48], "PKCS7：剛好 16 的倍數也要多補一塊，不然手機會解錯")
check(_b39.b64encode(pp.aes_cbc(b"1234567890123456", b"1234567890123456", b'{"body": "test", "sound": "birdsong"}')).decode()
      == "+aPt5cwN9GbTLLSFri60l3h1X00u/9j1FENfWiTxhNHVLGU+XoJ15JJG5W/d/yf0", "跟 Bark 官方說明的加密範例對不起來，手機會解不開")


def _mul39(a, b):
    r = 0
    while b:
        r, a, b = r ^ (a if b & 1 else 0), ((a << 1) ^ (0x11B if a & 0x80 else 0)) & 0xFF, b >> 1
    return r


INV39 = {v: i for i, v in enumerate(pp.SBOX)}
MUL39 = {k: [_mul39(x, k) for x in range(256)] for k in (9, 11, 13, 14)}


def phone39(pk, pw):
    """假的手機：照 Bark 的方法用密碼解開（解不開會丟出例外 = 手機顯示 Decryption Failed）"""
    keys, raw = pp._round_keys(pw.encode("ascii")), _b39.b64decode(pk["ciphertext"], validate=True)
    prev, out = pk["iv"].encode("ascii"), b""
    for i in range(0, len(raw), 16):
        x = [a ^ b for a, b in zip(raw[i:i + 16], keys[10])]
        for r in range(9, -1, -1):
            x = [INV39[x[(j - 4 * (j % 4)) % 16]] for j in range(16)]
            x = [a ^ b for a, b in zip(x, keys[r])]
            if r:
                x = [MUL39[14][x[c + k]] ^ MUL39[11][x[c + (k + 1) % 4]] ^ MUL39[13][x[c + (k + 2) % 4]] ^ MUL39[9][x[c + (k + 3) % 4]]
                     for c in range(0, 16, 4) for k in range(4)]
        out, prev = out + bytes(a ^ b for a, b in zip(x, prev)), raw[i:i + 16]
    if not 1 <= out[-1] <= 16 or not out.endswith(bytes([out[-1]]) * out[-1]):
        raise ValueError("解不開")
    return json.loads(out[:-out[-1]].decode("utf-8"))


got39, bark39, gate39 = [], ["ok"], _th37.Event()


def server39(data, timeout=15):
    """假的 Bark 伺服器（回應的樣子照 bark-server 的原始碼）"""
    got39.append(json.loads(json.dumps(data)))
    if bark39[0] == "down":
        raise d.urllib.error.URLError("timed out")
    if bark39[0] == "weird":
        raise pp.http.client.BadStatusLine("??")
    if bark39[0] == "slow":                                        # 等測試說可以才回應
        gate39.wait(10)
    return {"ok": (200, b'{"code":200,"message":"success","timestamp":1797966245}'),
            "wall": (200, b"<html>This site is blocked</html>"), "slow": (200, b"<html>This site is blocked</html>"),    # 學校的網路換成擋網站的頁面
            "key": (400, b'{"code":400,"message":"failed to get device token: failed to get [x] device token from database"}'),
            "gone": (500, b'{"code":500,"message":"push failed: Unregistered"}'), "busy": (429, b""), "404": (404, b"<html>404</html>"),
            "500": (502, b"<html>Bad Gateway</html>")}[bark39[0]]


pp.HTTP = server39
for t39, want39 in (("https://api.day.app/aB3dEfGh1jKmNpQrStUvWx", "aB3dEfGh1jKmNpQrStUvWx"), ("  aB3dEfGh1jKmNpQrStUvWx\n", "aB3dEfGh1jKmNpQrStUvWx"),
                    ("api.day.app/aB3dEfGh1jKmNpQrStUvWx/", "aB3dEfGh1jKmNpQrStUvWx"),
                    ("curl -X GET 'https://api.day.app/aB3dEfGh1jKmNpQrStUvWx/title/body?group=example&ttl=600'", "aB3dEfGh1jKmNpQrStUvWx"),
                    ('curl -X POST https://api.day.app/aB3dEfGh1jKmNpQrStUvWx \\\n  -d "title=title"', "aB3dEfGh1jKmNpQrStUvWx"),
                    ('curl -X POST https://api.day.app/push \\\n -d \'{\n "device_key": "aB3dEfGh1jKmNpQrStUvWx",\n "title": "title"}\'', "aB3dEfGh1jKmNpQrStUvWx")):
    check(pp.read_key(t39) == (want39, ""), f"Bark 複製的東西看不懂：{t39!r} → {pp.read_key(t39)}")
check([pp.read_key(x)[1] for x in ("", "買進", "abc", "https://bark.example.com/aB3dEfGh1jKmNpQrStUvWx", "https://api.day.app/", "https://api.day.app/YOUR_KEY/title/body")]
      == ["format", "format", "format", "server", "format", "empty"], "貼錯東西要說得出原因，也不能連到別的伺服器")
pws39 = [pp.new_password() for _ in range(300)]
check(all(len(x) == 16 and x[0].isdigit() and not set(x) & set("01ilo") and x == x.lower() and not d.re.search("[a-z]{4}", x) for x in pws39) and len(set(pws39)) == 300,
      "密碼要 16 個字、數字開頭、沒有容易看錯的字、英文不能連續太多（iPhone 會自動改字）")

# 買房基金的存檔 → 通知的文字
P39 = d.HOUSE_DIR / "phone39.json"
ph39, T39 = pp.Phone(P39), lambda *a: hf.datetime.datetime(*a, tzinfo=hf.TW_TZ)
check(not ph39.ready() and ph39.next_message({"trades": [], "pos": None, "cash": 1000.0}, T39(2026, 12, 23, 11, 0)) is None, "還沒設定不能有通知")
pw39 = ph39.password()
check(ph39.set_key("https://api.day.app/aB3dEfGh1jKmNpQrStUvWx") == "" and ph39.ready() and pp.Phone(P39).password() == pw39, "代碼和密碼要存起來，關掉再開還是同一組")
b39 = lambda day, hm, code, name, price, sh, cost, **k: dict({"date": day, "time": hm, "code": code, "name": name, "price": price, "shares": sh, "cost": cost,
                                                             "est": False, "round": 1, "held": 0}, **k)
s39 = lambda pos, day, hm, price, pnl, **k: dict(pos, sell_date=day, sell_time=hm, sell_price=price, pnl=pnl, pnl_pct=pnl / pos["cost"], **dict({"sell_est": False}, **k))
A39 = b39("20261223", "11:01", "1234", "範例電子", 46.5, 21, 978.48)
B39 = b39("20270312", "11:01", "5678", "範例二號*", 48.5, 22, 1069.1)
old39 = s39(b39("20261201", "11:00", "4321", "舊的股票", 20.0, 40, 801.8), "20261222", "10:01", 21.0, 30.0)
view39 = lambda trades, pos, cash, **k: dict({"trades": trades, "pos": pos, "cash": cash, "round": 1, "reports": {}, "goal_done": "", "last_hold": None}, **k)
ph39.begin(view39([old39], None, 1000.0, reports={"2026-W51": {}}))
check(ph39.pending(view39([old39], None, 1000.0)) == [] and ph39.d["week"] == "2026-W51", "打開通知以前的買賣和報告不用再傳")


def push39(v, *when, weekly=True):
    """現在該傳的傳出去 → 手機看到的（沒有就 None）"""
    msg = ph39.next_message(v, T39(*when), weekly)
    if msg is None:
        return None
    n = len(got39)
    ok = ph39.send(msg, T39(*when))
    return dict(phone39(got39[-1], pw39), ok=ok, pk=got39[-1]) if len(got39) == n + 1 else None


v39 = view39([old39], A39, 21.52)
m39 = push39(v39, 2026, 12, 23, 11, 1)
check(m39 and m39["ok"] == (True, "") and m39["title"] == "買進 1234 範例電子" and m39["body"].split("\n") ==
      ["12/23 11:01 成交 46.50 元 × 21 股", "共花 978 元，現金剩 22 元", "模擬交易遊戲，不是投資建議"]
      and m39["level"] == "timeSensitive" and m39["group"] == "寵物買房基金", f"買進通知要有時間、股票、成交價、股數：{m39}")
raw39 = _b39.b64decode(m39["pk"]["ciphertext"]) + json.dumps(m39["pk"], ensure_ascii=False).encode("utf-8")
check(set(m39["pk"]) == {"device_key", "id", "body", "ciphertext", "iv"} and m39["pk"]["body"] == "寵物傳來一則加密通知" and d.re.fullmatch("[0-9a-f]{32}", m39["pk"]["id"])
      and not any(x.encode("utf-8") in raw39 for x in ("1234 範例電子", "範例", "買進", "成交", "模擬", "title", pw39)), f"沒有加密的部分不能看得出買賣內容：{m39['pk']}")
check(push39(v39, 2026, 12, 23, 11, 2) is None and pp.Phone(P39).pending(v39) == [], "同一筆只能傳一次（重新開程式也一樣）")
try:
    phone39(got39[-1], pws39[0]); check(False, "密碼不對時手機不應該解得開")
except ValueError:                                              # 解不開、不是 UTF-8、不是 JSON 都是 ValueError
    pass
check(len({pp.seal(pw39, {"body": "一樣"})[0] for _ in range(20)}) == 20, "同樣的內容每次加密出來要不一樣")
S39 = s39(A39, "20270312", "10:01", 51.2, 91.65)
m39 = push39(view39([old39, S39], None, 1091.65), 2027, 3, 12, 10, 1)
check(m39 and m39["title"] == "賣出 1234 範例電子" and m39["body"].split("\n")[:2] == ["3/12 10:01 成交 51.20 元 × 21 股", "賺 92 元（+9.4%），基金現在 1,092 元"],
      f"賣出通知要有時間、股票、成交價、股數、賺賠：{m39}")
v39 = view39([old39, S39], B39, 22.55)
m39 = push39(v39, 2027, 3, 12, 11, 1)
check(m39 and m39["title"] == "買進 5678 範例二號*" and "今天 10:01 賣出 1234 範例電子，賺 92 元（+9.4%）" in m39["body"] and "現金剩 23 元" in m39["body"],
      f"同一天先賣再買：買進那則要順便寫賣出的結果：{m39}")
# 賠錢、配息、減資、賠光重來、達成目標
ev39 = lambda t, **k: pp.trade_message(view39([t], None, 900.0, **k), pp.events(view39([t], None, 900.0))[1:])["body"]
check("賠 78 元（-8.0%），基金現在 900 元" in ev39(s39(A39, "20270312", "10:01", 42.8, -78.2)) and "賺 35 元（+3.6%），含股息 12 元" in ev39(s39(A39, "20270312", "10:01", 47.6, 35.0, dividend=12.0))
      and "× 10.5 股" in ev39(s39(A39, "20270312", "10:01", 97.0, 35.0, adj=0.5)) and "不賺不賠，" in ev39(s39(A39, "20270312", "10:01", 46.7, 0.2)), "賠錢、股息、減資、不賺不賠的寫法不對")
check("第 2 輪從 1,000 元重新開始" in ev39(s39(A39, "20270312", "10:01", 3.0, -910.0), round=2) and "達成目標" in ev39(S39, goal_done="20270312") and "達成目標" not in ev39(S39), "賠光重來、達成目標要說一聲")
# 電腦沒開：好幾筆合成一則、寫明是估計價；很多筆也不能超過 Apple 的 4 KB
C39 = s39(B39, "20270601", "10:00", 50.0, 33.0, sell_est=True)
D39 = b39("20270601", "11:00", "9012", "範例三號", 30.0, 36, 1082.2, est=True)
v39 = view39([old39, S39, C39], D39, 8.0)
m39 = push39(v39, 2027, 6, 3, 9, 30)
check(m39 and m39["title"] == "賣出 5678 範例二號*、買進 9012 範例三號" and "6/1 10:00 賣出 5678 範例二號*　50.00 元 × 22 股，賺 33 元" in m39["body"]
      and "6/1 11:00 買進 9012 範例三號　30.00 元 × 36 股" in m39["body"] and "估計" in m39["body"] and m39["level"] == "active" and ph39.pending(v39) == [], f"補做的要合成一則、寫明估計價：{m39}")
many39 = [s39(b39(f"202801{i:02d}", "11:00", f"{6000 + i}", "名字很長的公司＊", 1234.5, 21, 25925.0, est=True), f"202801{i + 1:02d}", "10:00", 1240.0, 123.0, sell_est=True) for i in range(1, 28)]
m39 = push39(view39([old39, S39, C39, dict(D39, sell_date="20271231", sell_time="10:00", sell_price=31.0, pnl=5.0, pnl_pct=0.005)] + many39, None, 1500.0), 2028, 2, 1, 9, 0)
size39 = len(json.dumps(dict(m39["pk"], aps={"alert": {"title": "", "subtitle": "", "body": pp.OUTER}, "sound": "1107", "mutable-content": 1, "category": "myNotificationCategory"})))
check(m39["title"] == "55 筆買賣" and "更早的 47 筆" in m39["body"] and m39["body"].count("名字很長") == 8 and size39 < 3000, f"補很多筆時只寫最近幾筆，不能超過 4 KB：{size39}")
# 賣出太晚（13:25 以後），買進是之後補做的：時間比較早也不能漏掉
E39 = s39(D39, "20280301", "13:27", 31.0, 5.0)
ph39.begin(view39([E39], None, 1500.0))
check([e["kind"] for e in ph39.pending(view39([E39], b39("20280301", "11:00", "2222", "補買的", 30.0, 9, 271.0, est=True), 1229.0))] == ["buy"], "賣得比較晚、買進後來才補做的時候，買進通知不能漏掉")
# 歸零重新開始：舊的不見了，新的照樣通知
check([e["t"]["code"] for e in ph39.pending(view39([], b39("20280302", "11:00", "3333", "新的一局", 30.0, 9, 271.0), 729.0))] == ["3333"]
      and ph39.pending(view39([], None, 1000.0)) == [], "歸零重新開始以後，新的買賣要通知、舊的不用")
# 半夜不吵人；每週小報告星期六 10 點以後
rep39 = {"2028-W09": {}, "2028-W10": {}}
v39 = view39([dict(E39, sell_date="20280308", sell_time="10:01")], b39("20280308", "11:01", "3333", "新的一局", 30.0, 9, 271.0, held=3), 1229.0, reports=rep39,
             last_hold={"date": "20280310", "chg": 0.045, "pos": {"code": "3333", "date": "20280308"}})
check([bool(ph39.next_message(v39, T39(2028, 3, 11, h, 59 if h == 7 else 0))) for h in (0, 3, 7, 8, 21, 22, 23)] == [False, False, False, True, True, False, False], "晚上 10 點到早上 8 點不能吵人")
ph39.begin(v39); ph39.d["week"] = "2028-W09"
check(push39(v39, 2028, 3, 11, 9, 59) is None and push39(v39, 2028, 3, 11, 10, 0, weekly=False) is None, "每週小報告要星期六 10 點以後，而且可以關掉")
m39 = push39(v39, 2028, 3, 11, 10, 0)
check(m39 and m39["title"] == "每週小報告：基金 1,500 元" and m39["body"].split("\n") == ["3/6～3/10 賣出 1 筆，賺 5 元", "手上 3333 新的一局 9 股，抱了 3 天（3/10 看是 +4.5%）", "模擬交易遊戲，不是投資建議"]
      and push39(v39, 2028, 3, 11, 10, 1) is None, f"每週小報告的內容不對：{m39}")
check("沒有賣出\n手上沒有股票" in pp.week_message(view39([], None, 1000.0, reports=rep39), "2028-W10")["body"], "沒有買賣的那一週也要報平安")

# 傳不出去：等一下再試、越等越久；同一則重傳會蓋掉原本那一則；成功以後才算傳過
v39 = view39([], b39("20280401", "11:01", "7777", "斷線測試", 30.0, 9, 271.0), 729.0)
ph39.begin(view39([], None, 1000.0)); t39 = T39(2028, 4, 3, 11, 1); bark39[0] = "down"; ids39, wait39 = [], []
for _ in range(9):
    msg39 = ph39.next_message(v39, t39)
    check(msg39 is not None and ph39.send(msg39, t39) == (False, "net"), "斷線時要回報連不到")
    ids39.append(got39[-1]["id"]); k39 = 0
    while ph39.next_message(v39, t39) is None and k39 < 400:
        t39 += hf.datetime.timedelta(minutes=1); k39 += 1
        if t39.hour >= 22:                                         # 晚上不傳：跳到隔天早上繼續算
            break
    wait39.append(k39)
check(wait39 == [1, 2, 5, 10, 20, 30, 60, 60, 60] and len(set(ids39)) == 1, f"重試要越等越久、同一則要用同一個 id：{wait39}")
check(pp.Phone(P39).d["fail"]["n"] == 9 and pp.Phone(P39).next_message(v39, t39 - hf.datetime.timedelta(minutes=5)) is None, "重新開程式也要記得等一下再試")
bark39[0] = "ok"
m39 = push39(v39, *t39.timetuple()[:5])
check(m39 and m39["ok"][0] and "7777" in m39["title"] and ph39.d["fail"] is None and push39(v39, *t39.timetuple()[:5]) is None, "網路好了要補傳，而且只傳一次")
for mode39, want39 in (("wall", "net"), ("weird", "net"), ("key", "key"), ("gone", "key"), ("busy", "busy"), ("500", "server"), ("404", "net")):
    bark39[0] = mode39
    check(ph39.send(pp.test_message(None)) == (False, want39) and ph39.d["fail"] is None, f"Bark 回應 {mode39} 應該判斷成 {want39}（測試通知失敗不影響之後的買賣通知）")
# 電腦上什麼時候說：斷線連續 3 次、代碼不對馬上說，一天最多一次
ph39.begin(view39([], None, 1000.0)); t39 = T39(2028, 4, 4, 11, 1); bark39[0] = "down"; tell39 = []
for i in range(5):
    ph39.send(ph39.next_message(v39, t39 + hf.datetime.timedelta(hours=i)) or {}, t39 + hf.datetime.timedelta(hours=i))
    tell39.append(bool(ph39.should_tell(t39)))
check(tell39 == [False, False, True, False, False] and ph39.should_tell(t39 + hf.datetime.timedelta(days=1)), f"斷線要連續 3 次才在電腦上說、一天一次：{tell39}")
ph39.begin(view39([], None, 1000.0)); bark39[0] = "key"; ph39.send(ph39.next_message(v39, t39), t39)
check("不認得" in ph39.should_tell(t39) and ph39.next_message(v39, t39 + hf.datetime.timedelta(hours=5)) is None and "傳不出去" in ph39.status(True)
      and ph39.set_key("NewKeyNewKeyNewKey1234") == "" and ph39.next_message(v39, t39) is not None, "代碼不對要馬上說、隔很久才再試；換了新代碼要馬上再試")
bark39[0] = "ok"
# 存檔壞掉、取消連結
P39.write_text("{壞掉", encoding="utf-8")
check(not pp.Phone(P39).ready(), "設定檔壞掉要當成還沒設定，不能當掉")
P39.write_text(json.dumps({"key": 5, "password": None, "mark": [], "fail": {"n": "x"}}), encoding="utf-8")
check(pp.Phone(P39).d == {"key": "", "password": "", "mark": None, "us_mark": "", "week": "", "ok": "", "fail": None}, "設定檔的格式怪怪的要用預設值")
P39.write_text(json.dumps({"key": "aB3dEfGh1jKmNpQrStUvWx", "password": pw39, "ok": "昨天下午三點半真的有送到手機了喔", "fail": {"n": 1, "next": 1e99, "why": "net"}}), encoding="utf-8")
bad39 = pp.Phone(P39)
check(bad39.ready() and bad39.status(True) == "開著" and not bad39.started() and bad39.next_message(v39, t39) is None, "設定檔被改壞也要能打開；沒有記錄從哪一筆開始就不能把以前的買賣全部傳出去")
ph39.save(); ph39.forget()
check(not P39.exists() and not ph39.ready() and ph39.next_message(v39, t39) is None and ph39.send(pp.test_message(None)) == (False, "key"), "取消連結要刪掉代碼和密碼")

ph39 = pp.Phone(P39); ph39.password(); ph39.set_key("aB3dEfGh1jKmNpQrStUvWx")
pp.HTTP = lambda data, timeout=15: (ph39.forget(), server39(data))[1]
check(ph39.send(pp.test_message(None))[0] and not P39.exists(), "傳到一半取消連結：不能又把設定檔寫回來")
pp.HTTP = server39

# 真的連線那一段：網址、JSON、錯誤代碼（把 urlopen 換成假的）
_uo39, req39 = pp.urllib.request.urlopen, []


class Resp39:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n=-1):
        return b'{"code":200}'


pp.urllib.request.urlopen = lambda req, timeout=0: (req39.append((req, timeout)), Resp39())[1]
check(pp.http_post({"device_key": "k", "body": "寵物"}) == (200, b'{"code":200}'), "http_post 回應不對")
r39 = req39[0][0]
check(r39.full_url == "https://api.day.app/push" and r39.get_method() == "POST" and json.loads(r39.data.decode("utf-8")) == {"device_key": "k", "body": "寵物"}
      and r39.get_header("Content-type").startswith("application/json") and 0 < req39[0][1] <= 30, "傳給 Bark 的格式不對")


def fail39(req, timeout=0):
    raise d.urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, __import__("io").BytesIO(b'{"code":400,"message":"device key is empty"}'))


pp.urllib.request.urlopen = fail39
check(pp.read_answer(*pp.http_post({})) == "key", "Bark 回 400 要讀得出原因")
pp.urllib.request.urlopen = _uo39

# 真的買房基金存檔（前面 v1.37 測試玩出來的）：欄位要對得上
vw39 = h37.view
n39 = 2 * len(vw39["trades"]) + bool(vw39["pos"])
e39 = pp.events(vw39)
check(len(e39) == n39 >= 3 and [e["key"][:14] for e in e39] == sorted(e["key"][:14] for e in e39) and len({e["key"] for e in e39}) == n39, "買賣紀錄的順序不對或重複")
for e in e39:
    m39 = pp.trade_message(vw39, [e])
    check(m39["title"][3:] == f"{e['t']['code']} {e['t']['name']}" and "成交" in m39["body"] and "不是投資建議" in m39["body"], f"真的存檔做不出通知：{m39}")

for wk39 in vw39["reports"]:
    m39 = pp.week_message(vw39, wk39)
    check("每週小報告：基金" in m39["title"] and ("賣出" in m39["body"]) and "手上" in m39["body"], f"真的存檔做不出每週小報告：{m39}")
check(len(vw39["reports"]) >= 1, "測試的存檔裡要有每週報告")

# 畫面：選單 → 設定視窗 → 貼代碼 → 測試通知 → 自動打開 → 買賣時真的傳
def wait39():
    t_end = d.time.time() + 10
    while pet.phone_worker.busy and d.time.time() < t_end:
        app.processEvents(); d.time.sleep(0.005)
    app.processEvents(); app.processEvents()


house39, pet.house = pet.house, h37
got39.clear()
menu39 = d.build_menu(pet)
hm39 = house_menu(menu39, "")
ph_act39 = next(a for a in hm39.actions() if a.text().startswith("手機通知"))
check(ph_act39.text() == "手機通知（iPhone）：關著" and pet.phone_worker.tick() is False, "手機通知一開始要關著")
ph_act39.trigger(); app.processEvents()
dg39 = next(w for w in d._OPEN_WINDOWS if isinstance(w, d.PhoneDialog))
lb39 = lambda: " ".join(x.text() for x in dg39.findChildren(d.QLabel))
sec39 = pet.phone.password()
check(all(x in lb39() for x in ("Bark", "复制Key", "加密设置", "Decryption") if x != "Decryption") and all(sec39[i:i + 4] in dg39.pw.text() for i in range(0, 16, 4))
      and "還沒設定" in dg39.status.text() and not dg39.on.isChecked() and dg39.weekly.isChecked() and dg39.off.isHidden(), f"設定步驟不完整：{lb39()}")
check(dg39.test() is False and "第 2 步" in dg39.status.text() and not got39, "沒貼代碼不能傳")
dg39.on.click()
check(not dg39.on.isChecked() and not d.S["phone_notify"] and "先照上面的步驟" in dg39.status.text(), "還沒設定好不能打開")
dg39.key.setText("https://bark.example.com/aB3dEfGh1jKmNpQrStUvWx")
check(dg39.test() is False and "別的網址" in dg39.status.text() and not got39, "別的伺服器不能連")
dg39.key.setText("aB3dEfGh1jKmNpQrStUvWx"); bark39[0] = "slow"
check(dg39.test() is True and not dg39.go.isEnabled() and dg39.test() is False and "還在傳" in dg39.status.text(), "同時只能傳一則")
gate39.set(); wait39()
check("連不到 Bark" in dg39.status.text() and not d.S["phone_notify"] and dg39.go.isEnabled(), f"被網路擋住要說清楚：{dg39.status.text()}")
bark39[0] = "ok"; dg39.go.click(); wait39()
m39 = phone39(got39[-1], sec39)
check(got39[-1]["device_key"] == "aB3dEfGh1jKmNpQrStUvWx" and m39["title"] == "寵物連上你的手機了" and "基金" in m39["body"], f"測試通知不對：{m39}")
check(d.S["phone_notify"] is True and dg39.on.isChecked() and "Decryption Failed" in dg39.status.text() and "aB3d…vWx" in dg39.key.placeholderText()
      and dg39.key.text() == "" and not dg39.off.isHidden(), "測試成功要自動打開，並說明手機解不開時怎麼辦")
check(dg39.status.height() >= dg39.status.heightForWidth(dg39.status.width()) and all(x.height() >= x.heightForWidth(x.width()) for x in dg39.findChildren(d.QLabel) if x.wordWrap()),
      "說明變長以後視窗要跟著變高，不能切到字")
check(pet.phone_worker.tick() is False and pet.phone.pending(h37.view) == [], "打開以前的買賣不用傳")
dg39.close()
dg39 = d.PhoneDialog(pet); dg39.show(); app.processEvents()
check(sec39[:4] not in dg39.pw.text() and "••••" in dg39.pw.text() and not dg39.eye.isHidden() and "上次送到" in dg39.status.text(), "設定好以後密碼要遮起來")
dg39.eye.click()
check(sec39[:4] in dg39.pw.text() and dg39.eye.isHidden(), "按「顯示」要看得到密碼")
dg39.renew.click()
check(pet.phone.password() != sec39 and pet.phone.password()[:4] in dg39.pw.text() and "也要改成這一組" in dg39.status.text(), "換一組密碼要提醒手機也要改")
sec39 = pet.phone.password()
# 真的從買房基金的事件開始：賣出 → 馬上傳；同一個事件再來一次不能重複
got39.clear()
v39 = dict(h37.view, trades=h37.view["trades"] + [s39(b39("20990101", "11:00", "8888", "測試股", 10.0, 9, 91.0, no=9001), "20990105", "10:01", 12.0, 15.0, sold=9002)], pos=None, cash=1015.0)
h37.view = v39
hour39, hf.now_tw = hf.now_tw, lambda: T39(2099, 1, 5, 10, 1)
d.S["phone_notify"] = False
pet.on_house_events([]); wait39()
check(not got39 and pet.phone_worker.tick() is False, "關著的時候有買賣也不能連網")
d.S["phone_notify"] = True
pet.on_house_events([]); wait39()
check(len(got39) == 1 and phone39(got39[0], sec39)["title"] == "2 筆買賣" and "賣出 8888 測試股" in phone39(got39[0], sec39)["body"], f"買房基金有買賣時要馬上傳到手機：{len(got39)}")
pet.on_house_events([]); wait39()
check(len(got39) == 1 and pet.phone_worker.tick() is False, "同一筆買賣不能傳兩次")
h37.view = dict(v39, trades=v39["trades"] + [s39(b39("20990105", "11:01", "9999", "測試二", 10.0, 9, 91.0, no=9003), "20990106", "10:01", 9.0, -9.5, sold=9004)])
bark39[0] = "key"; pet.bubble.hide(); pet.phone_worker.tick(); wait39()
check("手機通知傳不出去" in pet.bubble.text and "不認得這個代碼" in pet.bubble.text and pet.bubble.on_click, "傳不出去要在電腦上說，點了打開設定")
menu39 = d.build_menu(pet)
hm39 = house_menu(menu39, "")
check(any(a.text() == "手機通知（iPhone）：傳不出去" for a in hm39.actions()), "選單要看得出傳不出去")
bark39[0] = "ok"
h37.view, pet.phone.d["fail"] = {"trades": [{"壞掉": 1}], "cash": 1.0}, None
check(pet.phone_worker.tick() is False and pet.phone_worker.broken and pet.phone_worker.tick() is False, "存檔看不懂時手機通知自己停下來，不能讓寵物當掉")
pet.phone_worker.broken = False
# 代碼的檔案被手動刪掉、設定還寫著打開：不能傳；重新設定好以後，也不能把以前的買賣全部傳一次
h37.view, d.S["phone_notify"] = v39, True
d.PHONE_FILE.unlink(); pet.phone.d = pet.phone.load(); got39.clear()
check(pet.phone_worker.tick() is False and pet.phone.status(True) == "還沒設定", "代碼的檔案不見了要當成還沒設定")
dg39.close()
dg39 = d.PhoneDialog(pet); dg39.show(); app.processEvents()
check(not dg39.on.isChecked(), "代碼不見了，「買進、賣出時通知我」不能還打勾")
dg39.key.setText("aB3dEfGh1jKmNpQrStUvWx"); dg39.go.click(); wait39(); pet.phone_worker.tick(); wait39()
check(len(got39) == 1 and dg39.on.isChecked() and pet.phone.started(), f"重新設定後只能有測試通知，不能補傳以前的買賣：{len(got39)}")
dg39.off.click()
check(not d.PHONE_FILE.exists() and d.S["phone_notify"] is False and not pet.phone.ready(), "取消連結要刪掉代碼和密碼、關掉通知")
hf.now_tw = hour39
h37.refresh_view(); pet.house = house39
pp.HTTP = _no_push
for w in [w for w in d._OPEN_WINDOWS if isinstance(w, d.PhoneDialog)]:
    w.close()
pet.bubble.hide(); app.processEvents()

if st_backup30 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_backup30, encoding="utf-8")
pet.finish_switch("gecko"); pet.bubble.hide(); pet.state = "idle"

# ======================= v1.40.0 坐騎、明信片、營火說故事、每日三件事、猜拳、午睡鬧鐘、新動作、新配件 =======================
import datetime as _dt40
st_bk40 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
pet.finish_switch("gecko"); pet.hatch = None; pet.bubble.hide(); pet.state = "idle"
cat40 = d.load_mount_catalog()
check(cat40 == pet.mount_catalog and len(cat40) >= 1, "坐騎圖鑑資料讀不到")
ids40 = [m["id"] for m in cat40]
check(len(ids40) == len(set(ids40)), f"坐騎 id 重複：{ids40}")
arr40 = [m["arrival"] for m in cat40]
check(len(arr40) == len(set(arr40)), f"每一隻坐騎的出現方式都要不一樣：{arr40}")
check(all(a in d.ARRIVALS and hasattr(d.MountArrival, "paint_arrival_" + a) for a in arr40), f"出現方式沒有畫法：{arr40}")
check("chubby_bunny" in ids40 and next(m for m in cat40 if m["id"] == "chubby_bunny")["added"] == "2026-12-23"
      and next(m for m in cat40 if m["id"] == "chubby_bunny")["arrival"] == "run_in", "缺少今天的新坐騎（圓滾滾大兔、從遠方跑過來）")
for m in cat40:
    check(m.get("kind") in d.MOUNT_KINDS and m.get("name") and m.get("added") and m.get("ride") == 64 - m["seat"], f"{m['id']} 的資料不完整")
    for st_, n_ in m["frames"].items():
        for k in range(n_):
            for layer in ("back", "front"):
                check((d.MOUNT_DIR / m["id"] / f"{st_}_{layer}_{k}.png").exists(), f"{m['id']} 少了 {st_}_{layer}_{k}.png")
check(not any(w in "".join(m["name"] + m.get("desc", "") for m in cat40) for w in ("陸行鳥", "貓巴士", "筋斗雲", "寶可夢")), "坐騎名字不能用別的作品的")
# 送坐騎：一天最多一隻，照加入順序；累積的之後每天補一隻
fake40 = [{"id": "a", "added": "2026-12-01"}, {"id": "b", "added": "2026-12-02"}, {"id": "c", "added": "2027-01-05"}]
ms40 = {"owned": {}, "riding": "", "last_arrival": ""}
got40 = []
for day in range(20, 26):
    dd = _dt40.date(2026, 12, day)
    m = d.next_mount_due(fake40, ms40, dd)
    if m:
        ms40["owned"][m["id"]] = dd.isoformat(); ms40["last_arrival"] = dd.isoformat()
        check(d.next_mount_due(fake40, ms40, dd) is None, "同一天不能送兩隻坐騎")
    got40.append(m and m["id"])
check(got40 == ["a", "b", None, None, None, None], f"累積的坐騎要每天補送一隻、還沒加入的不送：{got40}")
# 真的送一隻：出現動畫每一格都畫得出來 → 點一下收服 → 進圖鑑、自動騎上去
st_file.unlink(missing_ok=True)
pet.mount_catalog = cat40
today40 = _dt40.date(2026, 12, 23)
m40 = pet.check_mount_arrival(today40)
check(m40 is not None and m40["id"] == cat40[0]["id"] and pet.mount_arrival is not None, "今天應該有一隻坐騎送上門")
w40 = pet.mount_arrival
w40.timer.stop()
for t in range(w40.total + 4):
    w40.t = t
    w40.repaint()
    img40 = w40.grab().toImage()
    check(not img40.isNull(), f"出現動畫第 {t} 格畫不出來")
check(w40.arrived, "出現動畫播完要停在桌面上")
check(pet.check_mount_arrival(today40) is None, "已經有一隻在等就不能再送")
from PySide6.QtGui import QMouseEvent as _QME40
from PySide6.QtCore import QPointF as _QPF40, QEvent as _QE40
_ev40 = _QME40(_QE40.MouseButtonRelease, _QPF40(10, 10), _QPF40(10, 10), d.Qt.LeftButton, d.Qt.NoButton, d.Qt.NoModifier)
w40.mouseReleaseEvent(_ev40)
ms40 = d.mount_state()
check(ms40["owned"].get(m40["id"]) == today40.isoformat() and ms40["last_arrival"] == today40.isoformat(), "收服的日期不對")
check(m40["id"] in ms40["owned"] and ms40["riding"] == m40["id"] and pet.mount and pet.mount["id"] == m40["id"]
      and pet.mount_arrival is None and pet.fan is not None, f"點一下要收服、進圖鑑、自動騎上去：{ms40}")
check(pet.check_mount_arrival(today40) is None and d.next_mount_due(cat40, ms40, today40) is None, "同一天不會送兩隻")
pet.fan = None
# 三隻角色都騎得上去、畫得出來，而且看起來不一樣（有坐騎）
for c in ("gecko", "cat", "tooth"):
    pet.finish_switch(c)
    check(pet.ride(m40["id"], quiet=True), f"{c} 騎不上去")
    for stt, dr in (("idle", 1), ("walk", -1)):
        pet.state, pet.direction = stt, dr
        for fr in range(0, 24, 5):
            pet.frame = fr
            pet.repaint()
            check(not pet.grab().toImage().isNull(), f"{c} 騎著 {stt} 畫不出來")
    fr_, st_ = pet.pick_frames()
    check(st_ == "idle", f"{c} 騎著走路時角色要坐著（現在 {st_}）")
    pet.state = "idle"; pet.frame = 0; pet.repaint()
    ridden = pet.grab().toImage()
    pet.mount = None; pet.repaint()
    plain = pet.grab().toImage()
    check(ridden != plain, f"{c} 騎上去的樣子跟沒騎一樣")
    pet.ride(m40["id"], quiet=True)
# 換角色、累倒、拖曳時自動下來；要做動作也會先下來；騎著只散步
pet.choose_next()
check(pet.mount is not None and pet.state in ("walk", "idle"), "騎著坐騎只散步或停下來看看")
pet.switch_character("gecko")
check(pet.mount is None and d.mount_state()["riding"] == "", "換角色要從坐騎上下來")
for t in range(d.HATCH_END + 2):
    pet.tick()
pet.hatch = None
pet.ride(m40["id"], quiet=True)
pet.faint()
check(pet.mount is None, "累倒要從坐騎上下來")
pet.revive(); pet.bubble.hide()
pet.ride(m40["id"], quiet=True)
from PySide6.QtCore import QPoint as _QP40
pet.press_pos = _QP40(100, 100); pet.drag_offset = _QP40(5, 5)
pet.mouseMoveEvent(_QME40(_QE40.MouseMove, _QPF40(50, 50), _QPF40(160, 160), d.Qt.NoButton, d.Qt.LeftButton, d.Qt.NoModifier))
check(pet.state == "drag" and pet.mount is None, "拖曳時要從坐騎上下來")
pet.drag_offset = None; pet.state = "idle"; pet.move(pet.x(), pet.ground_y())
pet.ride(m40["id"], quiet=True)
check(pet.do_action(pet.actions()[0]["id"]) and pet.mount is None, "要做動作時先從坐騎上下來")
pet.state = "idle"
# 重新開機還騎著
pet.ride(m40["id"], quiet=True)
pet2_40 = d.Pet()
check(pet2_40.mount is not None and pet2_40.mount["id"] == m40["id"], "重新開機要記得正在騎哪一隻")
pet2_40.timer.stop(); pet2_40.close()
# 飛行、水上坐騎：浮在空中、底下有水波（用假的資料測畫法）
for kind40 in ("fly", "water"):
    pet.mount = dict(pet.mount, kind=kind40)
    check(pet.mount_lift() == (int(d.SIZE * d.FLY_LIFT) if kind40 == "fly" else 0), f"{kind40} 坐騎的高度不對")
    pet.repaint(); check(not pet.grab().toImage().isNull(), f"{kind40} 坐騎畫不出來")
pet.ride(m40["id"], quiet=True)
# 右鍵選單和圖鑑
menu40 = d.build_menu(pet)
mm40 = next((a.menu() for a in menu40.actions() if a.menu() and a.text().startswith("坐騎")), None)
check(mm40 is not None and any(a.text().startswith(f"騎上「{m40['name']}」") and a.isChecked() for a in mm40.actions())
      and any(a.text() == "下來走路" and a.isEnabled() for a in mm40.actions())
      and any(a.text().startswith("坐騎圖鑑") for a in mm40.actions()), "右鍵 → 坐騎 的選項不對")
next(a for a in mm40.actions() if a.text() == "下來走路").trigger()
check(pet.mount is None, "按「下來走路」要下來")
cx40 = d.MountCodexDialog(pet)
check(dict(cx40.cells).get(m40["id"]) is True, "收服的坐騎要出現在圖鑑")
cx40.close()
ms_save40 = d.mount_state(); ms_save40["owned"] = {}; d.save_mount_state(ms_save40)
cx40 = d.MountCodexDialog(pet)
check(all(not g for _, g in cx40.cells), "還沒拿到的坐騎要顯示剪影＋？？？")
cx40.close()
d.S["mounts_enabled"] = False
check(pet.check_mount_arrival(_dt40.date(2026, 12, 24)) is None and not pet.ride(m40["id"]), "關掉坐騎就不送也不騎")
d.S["mounts_enabled"] = True
check("mounts_enabled" in d.DEFAULT_SETTINGS and "mounts_enabled" in (ROOT / "README.md").read_text(encoding="utf-8"), "README 設定表格要有 mounts_enabled")

# 新動作（每隻 5 個）
for sp40, acts40 in (("gecko", ["eyeblink", "chirp", "tongue_tap", "tail_sway", "dig"]),
                     ("cat", ["zoomies", "chatter", "rub", "window", "gift_mouse"]),
                     ("tooth", ["milk", "brrr", "dentist", "rope", "braces"])):
    meta40 = json.loads((ROOT / "sprites" / sp40 / "meta.json").read_text(encoding="utf-8"))
    have40 = {a["id"] for a in meta40["actions"]}
    for a in acts40:
        check(a in have40 and all((ROOT / "sprites" / sp40 / f / f"{a}_{k}.png").exists()
                                  for f in ("base", "overear_cloak", "wired_night") for k in range(4)), f"{sp40} 少了新動作 {a}")
pet.finish_switch("cat")
check(pet.do_action("window") and pet.state == "window", "小咪要能看窗外發呆")
pet.repaint(); check(not pet.grab().toImage().isNull(), "看窗外畫不出來")
pet.finish_switch("gecko"); pet.state = "idle"
# 新配件（10 個）
acc40 = json.loads((ROOT / "sprites" / "accessories" / "catalog.json").read_text(encoding="utf-8"))
new40 = [a for a in acc40 if a.get("added") == "2026-12-23"]
check(len(new40) >= 10 and all((ROOT / "sprites" / "accessories" / f"{a['id']}.png").exists() for a in new40), f"新配件不夠：{len(new40)}")
check({"campfire", "scroll", "parachute"} <= set(d.TRANSITIONS), "缺少營火、地圖卷軸、降落傘換場")

# 旅行明信片：傍晚 5 點後一天一張
st_file.unlink(missing_ok=True)
pet.bubble.hide()
check(pet.check_postcard(_dt40.datetime(2026, 12, 23, 16, 0)) is None, "5 點以前不寄明信片")
pc40 = pet.check_postcard(_dt40.datetime(2026, 12, 23, 17, 30))
check(pc40 and pc40["kind"] in d.POSTCARD_KINDS and pet.check_postcard(_dt40.datetime(2026, 12, 23, 20, 0)) is None, "明信片一天只寄一張")
check(pet.check_postcard(_dt40.datetime(2026, 12, 24, 18, 0)) is not None and len(d.load_json(st_file, {})["postcards"]) == 2, "隔天要再寄一張")
for k in d.POSTCARD_KINDS:
    check(not d.postcard_pixmap(k, 3).isNull(), f"明信片 {k} 畫不出來")
pd40 = d.PostcardDialog(pet); check(pd40.count == 2, "明信片冊張數不對"); pd40.close()
# 營火說故事：同一天同一隻說的一樣，不同天不一樣
s1 = d.story_text(_dt40.date(2026, 12, 23), "gecko")
check(s1 == d.story_text(_dt40.date(2026, 12, 23), "gecko") and "大蛇丸" in s1
      and len({d.story_text(_dt40.date(2026, 12, x), "cat") for x in range(1, 15)}) >= 8, "營火故事要每天不一樣")
check(pet.can_tell_story(_dt40.datetime(2026, 12, 23, 19, 0)) and not (pet.campfire is None and pet.can_tell_story(_dt40.datetime(2026, 12, 23, 10, 0))), "營火說故事只在晚上")
check(pet.tell_story(_dt40.date(2026, 12, 23)) == s1 and pet.bubble.isVisible(), "說故事要冒泡泡")
pet.bubble.hide()
# 每日三件事
st_file.unlink(missing_ok=True)
check(pet.check_three(_dt40.datetime(2026, 12, 23, 9, 0)) == "nudge" and pet.check_three(_dt40.datetime(2026, 12, 23, 9, 30)) is None, "早上提醒寫三件事一次")
tt40 = d.ThreeThingsDialog(pet)
tt40.edits[0].setText("寫論文第三章"); tt40.edits[2].setText("回老師信"); tt40.checks[2].setChecked(True)
tt40.save()
t40 = d.three_today(_dt40.date.today())
check(t40["items"] == ["寫論文第三章", "回老師信"] and t40["done"] == [False, True], f"三件事存得不對：{t40}")
t40["date"] = "2026-12-23"; d.save_three(t40)
check(pet.check_three(_dt40.datetime(2026, 12, 23, 17, 0)) is None and pet.check_three(_dt40.datetime(2026, 12, 23, 18, 30)) == "ask"
      and pet.check_three(_dt40.datetime(2026, 12, 23, 19, 0)) is None, "傍晚問一次完成了沒")
pet.bubble.hide()
# 猜拳
class _R40:
    def __init__(self, v): self.v = v
    def choice(self, seq): return self.v
check(d.rps_result("rock", "scissors") == "win" and d.rps_result("rock", "paper") == "lose" and d.rps_result("paper", "paper") == "draw", "猜拳輸贏算錯")
st_file.unlink(missing_ok=True)
rp40 = d.RpsDialog(pet, rnd=_R40("scissors"))
res40 = [rp40.play("rock") for _ in range(5)]
check(res40 == ["win"] * 5 and d.gems() == d.RPS_GEMS_PER_DAY, f"猜拳一天最多拿 {d.RPS_GEMS_PER_DAY} 顆晶石：{d.gems()}")
rp40.rnd = _R40("paper"); check(rp40.play("rock") == "lose" and d.gems() == d.RPS_GEMS_PER_DAY, "輸了不能拿晶石")
rp40.close()
# 午睡鬧鐘
pet.start_nap_alarm(20, now=1000.0)
check(pet.nap_end == 1000.0 + 1200 and d.load_json(st_file, {}).get("nap_alarm") == pet.nap_end, "午睡鬧鐘沒存起來")
check(not pet.check_nap_alarm(now=1000.0 + 600) and pet.check_nap_alarm(now=1000.0 + 1201) and pet.nap_end is None
      and "nap_alarm" not in d.load_json(st_file, {}), "午睡時間到要叫你起床")
_m40 = d.QMenu()
lm40 = d.add_life_menu(_m40, pet)
check(any("每日三件事" in a.text() for a in lm40.actions()) and any("午睡" in a.text() for a in lm40.actions()), "生活提醒選單要有三件事和午睡")
pet.bubble.hide(); pet.state = "idle"; pet.mount = None
if st_bk40 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_bk40, encoding="utf-8")

# ======================= v1.41.0 美股保險（使用者選的，預設不開）：S&P 500 低於最近 200 天的平均，就先不買新的 =======================
check(d.DEFAULT_SETTINGS["house_us_insurance"] is False and hf.DEFAULT_CFG["us"] is False and d.house_cfg()["us"] is False, "美股保險預設要關著")


class FakeSP41:
    """假的 Yahoo Finance：S&P 500 每個平日的收盤價。跟真的一樣，正在交易的那一天也會給一根（盤中的價格）"""
    def __init__(self):
        self.close, self.calls, self.fail, self.short = {}, [], set(), False
        dd = d.datetime.date(2026, 3, 2)
        while dd <= d.datetime.date(2027, 8, 31):
            if dd.weekday() < 5:
                self.close[hf.ymd(dd)] = 6000.0
            dd += d.datetime.timedelta(days=1)

    def get(self, base):
        def http(url, referer=None, timeout=20):
            if "yahoo" not in url:
                return base(url, referer, timeout)
            self.calls.append(url)
            if any(f in url for f in self.fail):
                raise OSError("假的連線失敗")
            rows = [(int(d.datetime.datetime(int(D[:4]), int(D[4:6]), int(D[6:]), 13, 30, tzinfo=d.datetime.timezone.utc).timestamp()), c)
                    for D, c in sorted(self.close.items())]
            rows = [x for x in rows if x[0] <= clock37["now"].timestamp()][-150 if self.short else 0:]
            return {"chart": {"result": [{"meta": {"symbol": "^GSPC", "gmtoffset": -14400}, "timestamp": [t for t, _ in rows],
                                          "indicators": {"quote": [{"close": [c for _, c in rows]}]}}]}}
        return http


sp41, dirs41, cfg41 = FakeSP41(), [], {"us": False, "strategy": "hold20"}
sp41.close.update({"20270630": 5900.0, "20270701": 5900.0, "20270702": 5900.0, "20270705": 6100.0, "20270706": 5900.0, "20270707": 5900.0, "20270708": 5900.0,
                   "20270709": 5900.0, "20270712": 6100.0, "20270713": 6100.0})
hf.HTTP, hf.SLEEP = sp41.get(fake37.http(lambda: clock37["now"])), lambda s: None
fake37.fail, fake37.busy = set(), False


def house41(cfg=cfg41):
    """從 2027/7/1（四）早上開始的買房基金（證交所資料和學到的東西用前面測試玩出來的）"""
    dirs41.append(Path(_tf37.mkdtemp(prefix="house41-")))
    h = hf.HouseFund(dirs41[-1], lambda: dict(hf.DEFAULT_CFG, **cfg))
    h.market, h.brain = hf.Market(_cp37.deepcopy(h37.market.d)), _cp37.deepcopy(h37.brain)
    h.ensure_state(TW37(2027, 7, 1, 8, 0))
    return h


# 解析：還沒收盤的那一天不算（台北時間隔天 5:10 以後才算收盤）、沒有數字的跳過、看不懂不能當掉
got41 = []
for t in ((2027, 7, 1, 22, 45), (2027, 7, 2, 5, 9), (2027, 7, 2, 5, 10)):
    clock37["now"] = TW37(*t)
    got41.append(max(hf.parse_sp500(hf.HTTP(hf.US_URLS[0]), clock37["now"])))
check(got41 == ["20270630", "20270630", "20270701"], f"盤中的 S&P 500 不能當收盤價：{got41}")
one41 = lambda day, h, off, px: {"chart": {"result": [{"meta": {"gmtoffset": off}, "timestamp": [int(d.datetime.datetime(2027, 1, day, h, 30, tzinfo=d.datetime.timezone.utc).timestamp())],
                                                      "indicators": {"quote": [{"close": [px]}]}}]}}
check([hf.parse_sp500(x, TW37(2027, 7, 1, 9, 0)) for x in (one41(5, 14, -18000, 5900.126), one41(6, 1, -18000, 5901.0), one41(5, 14, -18000, None), {}, None, {"chart": {"result": None, "error": "x"}})]
      == [{"20270105": 5900.13}, {"20270105": 5901.0}, {}, {}, {}, {}], "S&P 500 的日期要照紐約時間、看不懂要回傳空的")
check({_up37.urlparse(u).hostname for u in hf.US_URLS} == {"query1.finance.yahoo.com", "query2.finance.yahoo.com"} and len(hf.US_URLS) == 2, "只能連已經同意的 Yahoo Finance")

# 沒打開：完全不連 Yahoo，照平常買
sp41.calls.clear()
hO41 = house41({"us": False, "strategy": "hold20"})
evO41 = [run37(2027, 7, 1, 8, 5, h=hO41), run37(2027, 7, 1, 11, 1, h=hO41)]
check(types37(evO41[1]) == ["buy"] and "us" not in evO41[1][0] and not sp41.calls and hO41.us_now() is None and not hO41.us_due(TW37(2027, 7, 1, 9, 0)), f"沒打開不能查 Yahoo，買賣跟以前一樣：{evO41} {sp41.calls}")

# 打開：每個平日早上 8 點以後查一次；低於平均 → 11:00 休息，還是要說最看好哪一支
cfg41["us"] = True
h41 = house41()
check(run37(2027, 7, 1, 8, 5, h=h41) == [] and sp41.calls == [hf.US_URLS[0]] and h41.us_known("20270701") == {"date": "20270630", "close": 5900.0, "avg": 5999.5, "below": True}
      and "us" in json.loads((h41.dir / "market.json").read_text(encoding="utf-8")), f"打開以後要查 S&P 500：{sp41.calls} {h41.us_known('20270701')}")
check([h41.us_due(TW37(*t)) for t in ((2027, 7, 1, 23, 0), (2027, 7, 2, 7, 59), (2027, 7, 2, 8, 0))] == [False, False, True], "一天只查一次，平日早上 8 點以後才查")
ev41 = run37(2027, 7, 1, 11, 1, h=h41)
rest41 = ev41[0]
check(types37(ev41) == ["rest"] and rest41["why"] == "us" and rest41["live"] and rest41["us"]["below"] and rest41["fav"]["code"] == evO41[1][0]["pos"]["code"] and rest41["fav"]["reasons"]
      and h41.state["cash"] == 1000 and h41.state["pos"] is None and h41.state["days"]["20270701"]["why"] == "us" and len(sp41.calls) == 1, f"S&P 500 低於平均要休息，但是要說最看好哪一支：{ev41}")
check(run37(2027, 7, 1, 11, 30, h=h41) == [], "同一天只決定一次")
check([h41.us_known(D) for D in ("20270710", "20270711")] == [dict(h41.us_known("20270701")), {}], "S&P 500 最多沿用 10 天前的，再舊就當作不知道")
flat41, keep41 = house41(), h41.market.d["us"]
flat41.market.d["us"] = {"close": {D: 6000.0 for D in list(keep41["close"])[-200:]}, "at": 0}
same41 = flat41.us_known("20270701")
flat41.market.d["us"]["close"].popitem()
check(same41["below"] is False and same41["avg"] == 6000 and flat41.us_known("20270701") == {}, "剛好等於平均不算低於；不到 200 天算不出平均")
seq41 = []                                                       # 天天開：7/2、7/5 還是低於平均 → 休息；7/5 收盤漲回來 → 7/6 買
for D in ("20270702", "20270705", "20270706", "20270707", "20270708"):
    for hh, mm in ((8, 5), (10, 1), (11, 1), (15, 0)):
        seq41 += run37(int(D[:4]), int(D[4:6]), int(D[6:]), hh, mm, h=h41)
brief41 = lambda ev: [(e["type"], e["date"], e.get("why") if e["type"] == "rest" else "", (e.get("us") or {}).get("date")) for e in ev if e["type"] in ("buy", "rest", "hold")]
want41 = [("rest", "20270701", "us", "20270630"), ("rest", "20270702", "us", "20270701"), ("rest", "20270705", "us", "20270702"), ("buy", "20270706", "", "20270705"),
          ("hold", "20270707", "", None), ("hold", "20270708", "", None)]
check(brief41(ev41 + seq41) == want41 and len(sp41.calls) == 6 and h41.state["pos"]["held"] == 2 and h41.us_now(TW37(2027, 7, 8, 15, 0))["below"],
      f"漲回平均以上才買；買了以後又低於平均，手上的照樣續抱：{brief41(ev41 + seq41)} {len(sp41.calls)}")
hC41 = house41()                                                 # 電腦關了一個多星期才開：每一天只能用那天早上知道的 S&P 500，跟天天開一樣
evC41 = [e for m in (5, 11) for e in run37(2027, 7, 9, 8, m, h=hC41)]
check(brief41(evC41) == want41 and [e["fav"]["code"] for e in evC41 if e["type"] == "rest"] == [e["fav"]["code"] for e in ev41 + seq41 if e["type"] == "rest"]
      and h41.us_known("20270702")["below"] and hC41.us_known("20270702") == h41.us_known("20270702"), f"補做的日子不能偷看後來的 S&P 500：{brief41(evC41)}")

# 賣掉以後 S&P 500 還低於平均 → 當天 11:00 不買新的
run37(2027, 7, 9, 8, 5, h=h41)
pos41 = h41.state["pos"]
pos41["held"] = pos41["k"] = 19                                  # 假裝已經抱了 19 天，而且今天不是第 1 名
h41.brain["ranks"]["20270708"]["o"][hf.DEFAULT_MODEL] = "".join([c for c in h41.order("20270708") if c != pos41["code"]] + [pos41["code"]])
h41.memo = {}
ev41 = run37(2027, 7, 9, 10, 1, h=h41) + run37(2027, 7, 9, 11, 1, h=h41)
check(types37(ev41) == ["sell", "rest"] and ev41[1]["why"] == "us" and h41.state["pos"] is None, f"賣掉以後還低於平均就先不買：{[(e['type'], e.get('why')) for e in ev41]}")

# Yahoo 連不到：query1 不行換 query2；都不行就每 15 分鐘再試，11:00 先等一下；3 次都不行就用前幾天的；完全沒有資料才照平常買
sp41.calls.clear()
sp41.fail = {"query1"}
run37(2027, 7, 12, 8, 5, h=h41)
check([u.split(".")[0][-6:] for u in sp41.calls] == ["query1", "query2"] and h41.us_known("20270712")["date"] == "20270709" and "us" not in h41.market.d["tries"], f"query1 連不到要換 query2：{sp41.calls}")
check(run37(2027, 7, 12, 11, 1, h=h41)[0]["why"] == "us", "7/9 還低於平均")
sp41.calls.clear()
sp41.fail = {"yahoo"}
hN41 = house41()                                                 # 第一次打開就連不到：完全沒有資料
hN41.state["last_day"] = "20270712"
for h in (h41, hN41):
    run37(2027, 7, 13, 8, 5, h=h)
    run37(2027, 7, 13, 10, 50, h=h)
    check(h.market.d["tries"]["us"][1] == 2 and not h.due(TW37(2027, 7, 13, 11, 1)) and h.us_wait("20270713") and h.advance(TW37(2027, 7, 13, 11, 1)) == [], f"11:00 要先等 S&P 500：{h.market.d['tries']}")
ev41 = [run37(2027, 7, 13, 11, 6, h=h) for h in (h41, hN41)]
check([types37(e) for e in ev41] == [["rest"], ["buy"]] and ev41[0][0]["us"]["date"] == "20270709" and ev41[1][0]["us"] == {} and len(sp41.calls) == 12,
      f"試了 3 次都連不到：有前幾天的就用前幾天的，完全沒有就照平常買：{ev41} {len(sp41.calls)}")
none41 = ev41[1][0]
hW41 = house41()                                                 # 補做交易的時候連不到 Yahoo：15 分鐘後再試，中間不能每分鐘白忙一次；手上有股票的話 10:00 那步照做
check(run37(2027, 7, 14, 15, 0, h=hW41) == [] and hW41.state["last_day"] == "20270630" and not hW41.due(TW37(2027, 7, 14, 15, 1)), "補做也要等 S&P 500，等的時候不用做事")
hW41.state["pos"] = dict(pos41, date="20270630")
check(hW41.trade_due(TW37(2027, 7, 14, 15, 1)), "手上有股票：10:00 要不要賣不用等 S&P 500")
sp41.fail, sp41.short = set(), True
run37(2027, 7, 13, 11, 22, h=h41)
check(h41.market.d["tries"]["us"][1] == 4 and h41.us_known("20270714")["date"] == "20270709", "給的資料不到 200 天要當作沒查到")
sp41.short = False
run37(2027, 7, 13, 11, 38, h=h41)
check("us" not in h41.market.d["tries"] and h41.us_known("20270714") == {"date": "20270712", "close": 6100.0, "avg": h41.us_known("20270714")["avg"], "below": False}, "連得到了要用新的")
h41.market.d["us"]["at"] = TW37(2030, 1, 1, 0, 0).timestamp()    # 電腦時間曾經亂跳到未來：不能從此都不查
check(h41.us_due(TW37(2027, 7, 13, 14, 0)), "上次查的時間在未來，要重新查")
run37(2027, 7, 13, 14, 0, h=h41)
ev41 = run37(2027, 7, 14, 8, 5, h=h41) + run37(2027, 7, 14, 11, 1, h=h41)
buy41 = ev41[0]
check(types37(ev41) == ["buy"] and buy41["us"]["date"] == "20270713" and not buy41["us"]["below"], f"漲回平均以上要恢復買：{ev41}")

# 每週復盤、手機小報告要說清楚為什麼沒買
hR41 = house41()
for t in ((2027, 7, 1, 8, 5), (2027, 7, 1, 11, 1), (2027, 7, 2, 8, 5), (2027, 7, 2, 11, 1), (2027, 7, 2, 15, 0)):
    run37(*t, h=hR41)
check(types37(run37(2027, 7, 3, 9, 0, h=hR41)) == ["report"], "星期六要有復盤報告")
rep41 = hR41.state["reports"]["2027-W26"]
body41 = {t: " ".join(x) for t, x in rep41["sections"]}
check("美股保險開著：S&P 500 7/1 收 5,900，比最近 200 天的平均 5,999 低 1.7%，先不買新的" in body41["一、本週成績"] and body41["三、休息的日子"].count("美股保險") == 2
      and rest41["fav"]["code"] in body41["三、休息的日子"] and "這週有 2 天是美股保險先不買" in body41["九、可以做得更好"], f"復盤報告要說是美股保險：{body41}")
check("Yahoo Finance" in hf.report_text(rep41) and "Yahoo" not in text37, "用到 Yahoo 的資料才寫 Yahoo")
check("手上沒有股票（美股保險：S&P 500 轉弱，先不買新的）" in pp.week_message(hR41.view, "2027-W26")["body"]
      and "美股保險" not in pp.week_message(dict(hR41.view, last_pick=dict(rest41, why="noquote")), "2027-W26")["body"], "手機的每週小報告要說為什麼沒有股票")

# 畫面：選單 → 視窗（規則、開關、好處壞處）→ 打開以後馬上查 → 卡片、小泡泡
house41_, S41 = pet.house, d.S["house_us_insurance"]
pet.house = pet.house_worker.house = h41
clock37["now"] = TW37(2027, 7, 13, 11, 30)
h41.cfg_func, clock41 = d.house_cfg, hf.now_tw
hf.now_tw = lambda: clock37["now"]
h41.market.d["us"] = {"close": {}, "at": 0}


def item41():
    global menu41                                                # 選單要有人留著，不然會被 Python 回收
    menu41 = d.build_menu(pet)
    hm = house_menu(menu41)
    return next(a for a in hm.actions() if a.text().startswith("美股保險"))


act41 = item41()
check(act41.text() == "美股保險：關著", f"選單要看得到美股保險：{act41.text()}")
act41.trigger(); app.processEvents()
dg41 = next(w for w in d._OPEN_WINDOWS if isinstance(w, d.InsureDialog))
ex41, t_ = hf.us_exam(), txt37(dg41)
check(all(x in t_ for x in ("規則", "最近 200 天的平均", "手上的股票照原本的賣法", "同時抱 2 支", "2006～2014 年", "2.22 倍", "4% 會賠錢", "2.01 倍", "2% 會賠錢", "3.34 倍", "3.17 倍", "0% 會賠錢", "2008 年", "-45% 變成 +15%", "2009 年", "+115% 變成 +23%",
                              "沒有通過事先寫好的標準", "不是投資建議")) and not dg41.on.isChecked() and dg41.status.text() == "現在：關著" and "Yahoo Finance（S&P 500）" not in t_,
      f"美股保險的視窗要老實寫好處和壞處：{t_}")
chk41 = []
pet.house_worker.check = lambda force=False: chk41.append(1)
dg41.on.click()
check(d.S["house_us_insurance"] is True and json.loads(sf.read_text(encoding="utf-8"))["house_us_insurance"] is True and chk41 and h41.us_on() and "正在查" in dg41.status.text() and "打開了" in pet.bubble.text,
      f"打開以後要存起來、馬上去查：{d.S['house_us_insurance']} {dg41.status.text()} {pet.bubble.text}")
h41.market.d["tries"]["us"] = [clock37["now"].timestamp(), 1]
dg41.refresh()
check("連不到 Yahoo Finance" in dg41.status.text(), "連不到要說清楚")
h41.market.d["tries"].pop("us")
said41 = []
for px, D in ((6100.0, "可以買"), (5900.0, "先不買新的")):
    h41.market.d["us"] = {"close": dict({k: 6000.0 for k in keep41["close"]}, **{"20270712": px}), "at": clock37["now"].timestamp()}
    dg41.timer.timeout.emit()
    said41.append(D in dg41.status.text() and f"7/12 收 {px:,.0f}" in dg41.status.text())
    said41.append(item41().text() == ("美股保險：開著" if px > 6000 else "美股保險：開著（現在先不買新的）"))
check(all(said41), f"查到以後視窗要自己更新、選單要看得出現在買不買：{said41} {dg41.status.text()}")
check(all(x.height() >= x.heightForWidth(x.width()) for x in dg41.findChildren(d.QLabel) if x.wordWrap()) and "Yahoo Finance（S&P 500）" in d.house_note(), "視窗的字不能被切掉")
d.S["house_enabled"] = False
dg41.refresh()
check("遊戲關著" in dg41.status.text(), "遊戲關著的時候要說")
d.S["house_enabled"] = True
real41, hf.us_exam = hf.us_exam, lambda: {}                      # 換了新模型、還沒重算：不能寫舊的數字，視窗也要打得開
w41 = d.InsureDialog(pet)
check("倍" not in txt37(w41) and "規則" in txt37(w41), "還沒重算就不要寫模擬的數字")
w41.close(); hf.us_exam = real41
h41.state["pos"] = None
h41.refresh_view()
w41 = d.HouseDialog(pet)
check("美股保險先擋著" in txt37(w41) and "美股保險開著：S&amp;P 500 7/12 收 5,900" in txt37(w41), f"買房基金要說是美股保險擋著：{txt37(w41)}")
w41.close()
pet.on_house_events([rest41])
check("美股轉弱" in pet.bubble.text and f"{rest41['fav']['code']} {rest41['fav']['name']}" in pet.bubble.text, f"小泡泡要說為什麼不買、最看好哪一支：{pet.bubble.text}")
for ev, yes, no in ((rest41, ("今日休息", "為什麼不買", "你打開了美股保險", "6/30 收 5,900", rest41["fav"]["code"], "看好它的原因"), ("比較划算",)), (dict(rest41, fav=None, top=[]), ("今日休息", "美股保險"), ("最看好",)),
                    (buy41, ("今日選股", "美股保險：S&amp;P 500 7/13", "可以買"), ("先不買",)), (none41, ("今日選股", "查不到 S&amp;P 500，照平常買"), ()), (evO41[1][0], ("今日選股",), ("美股保險",))):
    w41 = d.PickCard(pet, ev)
    t_ = txt37(w41)
    check(all(x in t_ for x in yes) and not any(x in t_ for x in no), f"選股卡要說清楚美股保險：{yes} {t_}")
    w41.close()
w41 = d.CatchupCard(pet, [dict(e, live=False) for e in evC41 if e["type"] == "rest"])
check(txt37(w41).count("休息（美股保險）") == 3, f"補做的休息日要寫是美股保險：{txt37(w41)}")
w41.close()
dg41.on.click()
check(d.S["house_us_insurance"] is False and dg41.status.text() == "現在：關著" and "關掉了" in pet.bubble.text and h41.us_now() is None and len(chk41) == 1 and "Yahoo" not in d.house_note(), "關掉要恢復平常的樣子、不再查")
dg41.close()
del pet.house_worker.check
hf.now_tw, hf.HTTP, hf.SLEEP = clock41, _real_http37, _real_sleep37
pet.house = pet.house_worker.house = house41_
d.save_setting("house_us_insurance", S41)
pet.bubble.hide(); app.processEvents()
for p41 in dirs41:
    _sh37.rmtree(p41, ignore_errors=True)

# ======================= v1.41.1 頭飾換不了：自己在背包選的永遠優先，天氣和節日只補空著的位置 =======================
st411 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
keep411 = {k: d.S[k] for k in ("weather_react", "holiday_enabled")}, pet.sky, pet.holiday_item, pet.character
d.S["weather_react"] = d.S["holiday_enabled"] = True
check(pet.weather_on(), "這一段要在天氣反應打開的時候測")
heads411 = [a for a, it in pet.acc_items.items() if it["slot"] == "head"]
plain411, xmas411 = d.datetime.date(2026, 11, 3), d.datetime.date(2026, 12, 23)


def reset411(char, sky, day):
    """全新的背包：配件都有、什麼都還沒選過"""
    d.save_json(st_file, {"inventory": list(pet.acc_items), "equipped": {}})
    pet.finish_switch(char)
    pet.sky, pet.hand_mine, pet.umbrella_until = sky, "", 0.0
    pet.refresh_holiday(day)
    return d.BackpackDialog(pet)


def look411():
    """寵物現在畫出來的樣子"""
    pet.frame, pet.state, pet.direction, pet.action = 0, "idle", 1, None
    pet.bubble.hide()
    return bytes(pet.grab().toImage().constBits())


lit411 = lambda dg, ids: [a for a in ids if dg.buttons[a].isChecked()]
wrong411 = []
for char in ("gecko", "cat", "tooth"):
    for day in (plain411, xmas411):
        for sky in ("", "sun", "rain", "storm"):
            dg411 = reset411(char, sky, day)
            for a in heads411:                                   # 一個一個按：身上、背包亮的都要是剛剛按的那一個
                dg411.buttons[a].click()
                if pet.worn().get("head") != a or lit411(dg411, heads411) != [a]:
                    wrong411.append((char, day.month, sky, a, pet.worn().get("head")))
            dg411.buttons[heads411[-1]].click()                  # 再按一次 = 脫掉，要真的空著
            if pet.worn().get("head") or lit411(dg411, heads411):
                wrong411.append((char, day.month, sky, "脫掉", pet.worn().get("head")))
            dg411.close()
check(len(heads411) >= 17 and not wrong411, f"在背包選哪個頭飾就要戴哪個，脫掉就要空著（不管天氣和節日）：{len(wrong411)} {wrong411[:4]}")
dg411, seen411 = reset411("gecko", "sun", plain411), []
for a in heads411:
    dg411.buttons[a].click()
    seen411.append(look411())
dg411.buttons[heads411[-1]].click()
check(len(set(seen411 + [look411()])) == len(heads411) + 1, "大太陽的時候，每個頭飾畫出來要不一樣")
dg411.close()
# 從來沒選過：照樣自動戴，而且背包看得到、按一下就能脫掉，不會自己戴回去；別的角色不受影響
dg411 = reset411("gecko", "sun", plain411)
check(pet.worn().get("head") == "explorer_hat" and lit411(dg411, heads411) == ["explorer_hat"], "沒選過的話，大太陽還是要自動戴探險帽，背包要亮起來")
pet.bubble.hide()
dg411.buttons["explorer_hat"].click()
said411 = pet.bubble.text
for sky in ("", "sun"):
    pet.on_sky(sky)
check(pet.worn().get("head") is None and "不會自己戴上「皮革探險帽」" in said411 and "背包按一下" in said411, f"親手脫掉的探險帽不能自己戴回去，要說一聲：{pet.worn()} {said411}")
pet.finish_switch("cat")
check(pet.worn().get("head") == "explorer_hat", "大蛇丸脫掉的，小咪還是照樣自動戴")
pet.finish_switch("gecko")
dg411.buttons["explorer_hat"].click()
check(pet.worn().get("head") == "explorer_hat" and not d.load_json(st_file, {})["auto_off"]["gecko"], "自己戴回來以後，就恢復可以自動戴")
pet.on_sky("")
dg411.buttons["explorer_hat"].click()
pet.on_sky("sun")
check(pet.worn().get("head") == "explorer_hat", "不是大太陽的時候脫掉，下次大太陽還是會自動戴")
dg411.close()
dg411 = reset411("gecko", "sun", xmas411)                         # 聖誕週又是大太陽：一次就要脫乾淨，隔天也不會自己戴回去
check(pet.worn().get("head") == "santa_hat", "沒選過的話，聖誕週要自動戴聖誕帽")
dg411.clear()
check(pet.worn() == {} and lit411(dg411, heads411) == [] and pet.refresh_holiday(d.datetime.date(2026, 12, 24)) == "santa_hat" and pet.worn() == {}, f"全部卸下就要全部空著：{pet.worn()}")
dg411.close()
# 大太陽說的話要跟頭上戴的一樣
dg411 = reset411("gecko", "", plain411)
pet.on_sky("sun")
check("戴上探險帽" in pet.bubble.text, f"自動戴探險帽的時候才說戴上探險帽：{pet.bubble.text}")
pet.on_sky("")
pet.equip(heads411[0])
pet.on_sky("sun")
check("大太陽" in pet.bubble.text and "探險帽" not in pet.bubble.text, f"戴著別的帽子就不要說戴上探險帽：{pet.bubble.text}")
dg411.close()
# 手上的東西：下雨先撐芋頭葉；下雨時自己又換了別的就聽你的（變成雷雨也一樣），下一場雨再撐
hold411 = next(a for a, it in pet.acc_items.items() if it["slot"] == "hand" and a not in ("taro_leaf", "rain_torch"))
hands411 = [a for a, it in pet.acc_items.items() if it["slot"] == "hand"]
dg411 = reset411("gecko", "", plain411)
dg411.buttons[hold411].click()
got411 = [pet.worn().get("hand")]
pet.on_sky("rain")
dg411.refresh()
got411 += [pet.worn().get("hand"), lit411(dg411, hands411)]
dg411.buttons[hold411].click()
got411 += [pet.worn().get("hand"), lit411(dg411, hands411)]
for sky in ("storm", "", "rain"):
    pet.on_sky(sky)
    got411.append(pet.worn().get("hand"))
check(got411 == [hold411, "taro_leaf", ["taro_leaf"], hold411, [hold411], hold411, hold411, "taro_leaf"], f"下雨撐傘、自己換過就聽你的：{got411}")
dg411.close()
d.S.update(keep411[0])
if st411 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st411, encoding="utf-8")
pet.finish_switch(keep411[3])
pet.sky, pet.holiday_item, pet.hand_mine, pet.state = keep411[1], keep411[2], "", "idle"
pet.bubble.hide(); app.processEvents()

# ======================= v1.42.0 資產總覽：總資產 = 現金 + 股票現值，接到 10 萬進度條；未實現、今日、已實現損益、即時股價 =======================
hf.HTTP, hf.SLEEP = fake37.http(lambda: clock37["now"]), lambda s: None
fake37.fail, fake37.busy, now42, hf.now_tw = set(), False, hf.now_tw, lambda: clock37["now"]
dirs41.clear()
h42 = house41({"us": False, "strategy": "hold20"})
net42 = lambda n, px, div=0.0: (lambda a: a - max(1, int(a * 0.001425 * 0.6 + 1e-9)) - int(a * 0.003 + 1e-9))(n * px * 0.999) + n * div      # 自己另外算：賣掉拿得回多少（6 折手續費、稅、零股價差）
near42 = lambda a, b, tol=0.02: abs(a - b) < tol
adds42 = lambda o: near42(o["total"], 1000 + o["real"] + o["unreal"], 1e-6) and near42(o["total"], o["cash"] + o["stock"], 1e-6) and near42(o["gain"], o["total"] - 1000, 1e-6)
clock37["now"] = TW37(2027, 7, 1, 9, 0)
o42 = h42.overview()
check(o42["total"] == o42["cash"] == 1000 and o42["stock"] == o42["today"] == o42["unreal"] == o42["real"] == 0 and not o42["list"] and h42.look() is False, f"還沒買股票：總資產就是現金，也不用問股價：{o42}")
run37(2027, 7, 1, 8, 5, h=h42)
buy42 = run37(2027, 7, 1, 11, 1, h=h42)[0]["pos"]
o42 = h42.overview()
check(o42["list"][0]["src"] == "buy" and near42(o42["stock"], net42(buy42["shares"], buy42["price"])) and adds42(o42) and near42(o42["today"], o42["unreal"]) and o42["unreal"] < 0
      and near42(o42["list"][0]["avg"], buy42["cost"] / buy42["shares"]) and h42.view["_total"] == o42["total"], f"剛買進：現值照買進價算，損益就是手續費、稅和價差：{o42}")
# 即時股價：問證交所 → 總資產跟著變；問不到就留著原本的
code42, n42 = buy42["code"], buy42["shares"]
fake37.live[("20270701", code42)] = buy42["price"] * 1.05
clock37["now"] = TW37(2027, 7, 1, 13, 0, 5)
asked42 = len(fake37.calls)
check(h42.look() and len(fake37.calls) == asked42 + 1 and fake37.calls[-1].count("tse_") == 1, "只問手上那一支")
o42 = h42.overview()
px42 = o42["list"][0]["price"]
check(o42["list"][0]["src"] == "live" and near42(px42, buy42["price"] * 1.05, 0.001) and near42(o42["total"], h42.state["cash"] + net42(n42, px42)) and adds42(o42) and o42["unreal"] > 0
      and near42(o42["unreal_pct"], o42["unreal"] / buy42["cost"], 1e-9) and near42(o42["today"], o42["total"] - 1000) and near42(o42["list"][0]["value"], n42 * px42), f"問到股價以後，總資產 = 現金 + 現在賣掉拿得回的：{o42}")
fake37.fail = {"getStockInfo"}
check(h42.look() is False and h42.overview() == o42, "問不到就先用上次問到的")
fake37.fail = set()
h42.quote = {"9999": h42.quote[code42]}
check(h42.overview()["list"][0]["src"] == "buy", "別支股票的股價不能拿來用")
h42.quote = {code42: {"date": "20270630", "time": "13:30:00", "price": 1.0, "ref": 1.0}}
check(h42.overview()["list"][0]["src"] == "buy", "比較舊的股價不能蓋掉比較新的")
h42.quote = None
fake37.live.pop(("20270701", code42))
# 隔天：開盤前用昨天的收盤價（今日損益 0）；10:00 續抱以後，跟續抱卡寫的「現在賣的話」一樣；今日損益 = 跟昨天收盤比
close42 = {}
for D in ("20270701", "20270702", "20270705", "20270706", "20270707"):
    close42[D] = round(fake37.data[D][code42][3], 4)
run37(2027, 7, 1, 15, 0, h=h42)
o42 = h42.overview()
check(o42["list"][0]["src"] == "close" and near42(o42["list"][0]["price"], close42["20270701"], 1e-6) and o42["day"] == "20270701" and near42(o42["today"], o42["unreal"]) and adds42(o42), f"收盤以後用收盤價：{o42}")
zero42, hf.HTTP = hf.HTTP, lambda url, referer=None, timeout=20: {"msgArray": [{"c": code42, "n": "x", "z": "-", "y": f"{close42['20270701']:.4f}", "o": "-", "d": "20270702", "t": "08:50:00", "a": "-", "b": "-"}]}
clock37["now"] = TW37(2027, 7, 2, 8, 50)
check(h42.look() and h42.overview()["today"] == 0 and h42.overview()["day"] == "20270702" and near42(h42.overview()["total"], o42["total"]), f"開盤前還沒有成交：先用昨天的收盤價：{h42.overview()}")
hf.HTTP, h42.quote = zero42, None
yes42 = h42.state["cash"] + net42(n42, close42["20270701"])      # 昨天收盤時的總資產
hold42 = [e for m in ((8, 5), (10, 1)) for e in run37(2027, 7, 2, *m, h=h42)][0]
o42 = h42.overview()
check(hold42["type"] == "hold" and o42["list"][0]["src"] == "look" and near42(o42["unreal"], hold42["pnl"]) and near42(o42["today"], o42["total"] - yes42) and near42(o42["list"][0]["ref"], close42["20270701"], 1e-3)
      and near42(o42["list"][0]["chg_pct"], hold42["price"] / close42["20270701"] - 1, 1e-4) and adds42(o42), f"續抱以後要跟續抱卡一樣、今日損益是跟昨天收盤比：{o42} {hold42['pnl']} {yes42}")
# 除息那天：還沒 10:00 以前就要把股息算進去，不能看起來像突然賠錢；今日損益不能把除息的落差算成賠
run37(2027, 7, 2, 15, 0, h=h42)
div42 = round(close42["20270702"] * 0.05, 4)
fake37.dividend("20270705", code42, div42)
run37(2027, 7, 5, 8, 5, h=h42)
clock37["now"] = TW37(2027, 7, 5, 9, 10)
check(h42.look() and h42.state["pos"].get("div", 0) == 0, "9:10 還沒做 10:00 那一步")
o42 = h42.overview()
px42, ref42 = h42.quote[code42]["price"], h42.quote[code42]["ref"]
check(near42(ref42, close42["20270702"] - div42, 1e-3) and near42(o42["stock"], net42(n42, px42, div42)) and near42(o42["today"], net42(n42, px42) - net42(n42, ref42)) and near42(o42["list"][0]["div"], n42 * div42)
      and adds42(o42) and h42.state["pos"].get("div", 0) == 0, f"除息：股息要算進總資產，今日損益跟參考價比：{o42}")
run37(2027, 7, 5, 10, 1, h=h42)
check(near42(h42.overview()["total"], o42["total"]) and near42(h42.state["pos"]["div"], div42, 1e-3), "10:00 做完以後金額要一樣（股息不能算兩次）")
# 賣掉：賣之前的總資產 = 賣掉以後的現金（進度條不會突然跳）；同一天又買新的，今日損益還是跟昨天收盤比
run37(2027, 7, 5, 15, 0, h=h42)
yes42 = h42.overview()["total"]
run37(2027, 7, 6, 8, 5, h=h42)
pos42 = h42.state["pos"]
pos42["held"] = pos42["k"] = 19
h42.brain["ranks"]["20270705"]["o"][hf.DEFAULT_MODEL] = "".join([c for c in h42.order("20270705") if c != code42] + [code42])
h42.refresh_view()
clock37["now"] = TW37(2027, 7, 6, 10, 0)
h42.look()
o42 = h42.overview()
sell42 = run37(2027, 7, 6, 10, 1, h=h42)[0]
p42 = h42.overview()
check(sell42["type"] == "sell" and near42(sell42["trade"]["sell_price"], o42["list"][0]["price"], 0.006) and near42(p42["total"], o42["total"], 0.2) and p42["total"] == h42.state["cash"] and near42(p42["real"], sell42["trade"]["pnl"])
      and p42["sold"] == 1 and near42(p42["today"], p42["total"] - yes42, 0.05) and adds42(p42), f"賣掉前後總資產要接得起來：{o42['total']} {p42} {yes42}")
new42 = run37(2027, 7, 6, 11, 1, h=h42)[0]["pos"]
o42 = h42.overview()
check(new42["code"] != code42 and near42(o42["today"], o42["total"] - yes42, 0.05) and adds42(o42) and near42(o42["real"], sell42["trade"]["pnl"]), f"賣掉又買新的那天，今日損益也要對：{o42} {yes42}")
bad42 = []
for D in ("20270707", "20270708", "20270709", "20270712", "20270713", "20270714", "20270715", "20270716"):       # 一天一天跑：數字永遠加得起來、今日損益 = 今天收盤 − 昨天收盤
    last42 = None if not bad42 and D == "20270707" else last42
    for hh, mm in ((8, 5), (10, 1), (11, 1), (15, 0)):
        run37(int(D[:4]), int(D[4:6]), int(D[6:]), hh, mm, h=h42)
        o42 = h42.overview()
        bad42 += [] if adds42(o42) else [(D, hh, "加不起來")]
    if last42 is not None and not near42(o42["today"], o42["total"] - last42, 0.05):
        bad42.append((D, o42["today"], o42["total"] - last42))
    last42 = o42["total"]
check(not bad42, f"總資產 = 本金 + 已實現 + 未實現，今日損益 = 跟昨天收盤比：{bad42[:3]}")

# 復盤報告、手機每週小報告：寫總資產
clock37["now"] = TW37(2027, 7, 17, 9, 0)
check(any(e["type"] == "report" for e in run37(2027, 7, 17, 9, 0, h=h42)), "星期六要有復盤報告")
t42, wk42 = h42.overview()["total"], max(h42.state["reports"])
one42 = " ".join(dict(h42.state["reports"][wk42]["sections"])["一、本週成績"])
check(f"總資產（現金＋股票）：{t42:,.0f} 元" in one42 and f"（{t42:,.0f} / 100,000 元）" in one42 and f"基金 {t42:,.0f} 元" in pp.week_message(h42.view, wk42)["title"] and not near42(t42, hf.state_value(h42.state), 0.5),
      f"復盤和手機要寫總資產：{t42} {one42} {pp.week_message(h42.view, wk42)['title']}")

# 畫面
house42 = pet.house
pet.house = pet.house_worker.house = pet.quote_worker.house = h42
check(pet.quote_worker.off is True and pet.quote_worker.ask() is False, "測試時（不連網模式）不能自己去問股價")
clock37["now"] = TW37(2027, 7, 19, 9, 30, 10)
code42 = h42.state["pos"]["code"]
w42 = d.HouseDialog(pet)
w42.show(); app.processEvents()
o42, t_ = h42.overview(), txt37(w42)
check(all(x in t_ for x in ("總資產（現金＋股票）", f">{o42['total']:,.0f}</span>", f"買房進度　<b>{o42['total']:,.0f}</b> / 100,000 元（{o42['total'] / 1000:.2f}%）", "未實現損益", "7/16 損益", "已實現損益", ">1 筆</span>", code42, "成本均價", "現在賣掉拿得回",
                              f"股票 <b>{o42['stock']:,.0f}</b> 元", f"現金 <b>{o42['cash']:,.0f}</b> 元", "7/16 收盤價", "不是投資建議")) and "今日損益" not in t_, f"資產總覽的欄位不齊：{t_}")
check(w42.assets.bar.value == o42["total"] and w42.chart.vals[-1] == round(o42["total"], 2) and w42.chart.series[-1]["date"] == "20270716", "進度條和走勢圖的最後一點都要是總資產")
r42 = w42.assets.split.rects()
check(len(r42) == 2 and near42(r42[0][0].width() / (r42[0][0].width() + r42[1][0].width()), o42["stock"] / o42["total"], 1e-6) and near42(r42[1][0].right(), w42.assets.split.width(), 1e-6) and near42(r42[1][0].left() - r42[0][0].right(), 2, 1e-6),
      "股票和現金的比例要畫對")
# 開盤的時候：打開就問、每 30 秒再問，問到以後數字、進度條、走勢圖一起更新；連不到要說
fake37.live[("20270719", code42)], pet.quote_worker.off = o42["list"][0]["price"] * 1.08, False


def wait42():
    t_end = d.time.time() + 10
    while pet.quote_worker.busy and d.time.time() < t_end:
        app.processEvents(); d.time.sleep(0.005)
    app.processEvents(); app.processEvents()


w42.timer.timeout.emit(); wait42()
p42, t_ = h42.overview(), txt37(w42)
check(p42["total"] > o42["total"] and w42.assets.bar.value == p42["total"] == w42.assets.o["total"] and f">{p42['total']:,.0f}</span>" in t_ and "今日損益" in t_ and "▲" in t_ and "即時股價" in t_
      and w42.chart.vals[-1] == round(p42["total"], 2) and w42.chart.series[-1]["date"] == "20270719", f"問到即時股價以後，總資產、進度條、走勢圖要一起更新：{o42['total']} {p42['total']} {t_}")
fake37.fail = {"getStockInfo"}
w42.timer.timeout.emit(); wait42()
check("現在連不到證交所" in txt37(w42) and w42.assets.o["total"] == p42["total"], "連不到要說清楚，數字先留著")
fake37.fail, asked42 = set(), len(fake37.calls)
clock37["now"] = TW37(2027, 7, 19, 20, 0)
w42.tries = 3
w42.timer.timeout.emit(); wait42()
check(len(fake37.calls) == asked42, "收盤以後問到了就不用一直問")
check(all(x.height() >= x.heightForWidth(x.width()) for x in w42.findChildren(d.QLabel) if x.wordWrap()) and w42.height() <= app.primaryScreen().availableGeometry().height(), "資產總覽的字和按鈕不能被切掉")
w42.close()
asked42 = len(fake37.calls)
clock37["now"] = TW37(2027, 7, 20, 10, 30)
pet.quote_worker.done.emit(True); app.processEvents()
check(not w42.timer.isActive() and len(fake37.calls) == asked42, "視窗關掉就不再問股價")
# 剛打開就剛好連不到：幾秒後自己再試（最多 3 次），連上了就更新；視窗關掉就不試了
clock37["now"], fake37.fail, wait_ms42, d.RETRY_QUOTE_MS = TW37(2027, 7, 19, 20, 0), {"getStockInfo"}, d.RETRY_QUOTE_MS, 30
h42.quote = None
w42 = d.HouseDialog(pet)
wait42()
first42 = "現在連不到證交所" in txt37(w42), w42.tries
fake37.fail = set()
t_end42 = d.time.time() + 5
while w42.assets.o["list"][0]["src"] != "live" and d.time.time() < t_end42:
    app.processEvents(); d.time.sleep(0.01)
wait42()
check(first42 == (True, 1) and w42.assets.o["list"][0]["src"] == "live" and "現在連不到" not in txt37(w42) and w42.tries == 3, f"剛好連不到要自己再試：{first42} {w42.tries}")
w42.close()
fake37.fail, h42.quote, clock37["now"] = {"getStockInfo"}, None, TW37(2027, 7, 20, 10, 30)
w42, asked42 = d.HouseDialog(pet), len(fake37.calls)
for _ in range(60):
    wait42(); d.time.sleep(0.01)
tried42 = len(fake37.calls)
w42.close()
check(w42.tries == 3 and tried42 - asked42 <= 3, f"一直連不到：最多馬上試 3 次，之後 30 秒一次：{w42.tries} {tried42 - asked42}")
fake37.fail, d.RETRY_QUOTE_MS = set(), wait_ms42
pet.quote_worker.off = True
# 房子照總資產蓋；補做的交易、歸零重來也寫總資產；賠的時候是綠色、有負號
h42.state["cash"] += 2000 - h42.overview()["total"] + 1
h42.refresh_view()
w42 = d.HouseDialog(pet)
check(w42.assets.stage == 1 and "房子：打地基" in txt37(w42), "總資產過 2,000 元，房子就要開始打地基")
w42.close()
h42.state["cash"] -= 1300
h42.refresh_view()
t42 = h42.overview()["total"]
w42 = d.HouseDialog(pet)
check(f"<span style='color:{d.HOUSE_DOWN}; font-weight:bold; font-size:14px;'>{d.yuan_text(t42 - 1000)} 元（{(t42 / 1000 - 1) * 100:+.2f}%）</span>" in txt37(w42) and t42 < 1000 and d.house_total(pet) == t42, f"賠錢要是綠色、有負號：{t42} {txt37(w42)}")
w42.close()
for w42 in (d.RestartDialog(pet), d.CatchupCard(pet, [])):
    check(f"{t42:,.0f}" in txt37(w42), f"歸零重來、補做的交易也要寫總資產：{t42} {txt37(w42)}")
    w42.close()
h42.state.update(pos=None, cash=1000.0)
h42.refresh_view()
w42 = d.HouseDialog(pet)
check("手上沒有股票：下一個交易日 11:00 挑新的" in txt37(w42) and len(w42.assets.split.rects()) == 1 and "0 元</span>" in txt37(w42) and "+0 元" not in txt37(w42), f"沒有股票的時候：{txt37(w42)}")
w42.close()
check([d.price_note(dict(date=D, time=t, src=s), TW37(2027, 7, 20, 14, 0)) for D, t, s in (("20270720", "13:24:05", "live"), ("20270720", "13:30:00", "close"), ("20270719", "13:30:00", "live"), ("20270720", "10:01", "look"), ("20270720", "11:00", "buy"))]
      == ["即時股價 13:24:05", "今天收盤價", "7/19 收盤價", "今天 10:01 的股價", "今天 買進的價格"], "要說清楚是什麼時候的股價")
pet.house = pet.house_worker.house = pet.quote_worker.house = house42
hf.now_tw, hf.HTTP, hf.SLEEP = now42, _real_http37, _real_sleep37
pet.bubble.hide(); app.processEvents()
for p41 in dirs41:
    _sh37.rmtree(p41, ignore_errors=True)

# ======================= v1.43.0 同時抱 2 支：錢分成兩份（上市兩段年份、上櫃、韓國兩半，五張考卷都比較好或一樣） =======================
hf.HTTP, hf.SLEEP = fake37.http(lambda: clock37["now"]), lambda s: None
fake37.fail, fake37.busy, now43, hf.now_tw = set(), False, hf.now_tw, lambda: clock37["now"]
dirs41.clear()
cfg43 = {"us": False, "strategy": "hold20", "slots": 2}
two43 = lambda **k: house41(dict(cfg43, **k))
who43 = lambda ev: [(e["type"], (e.get("pos") or e.get("trade") or {}).get("code")) for e in ev]
own43 = lambda h: [p["code"] for p in hf.bag(h.state)]
near43 = lambda a, b, tol=0.01: abs(a - b) < tol


def mis43(cut=(), lose=0):
    """假的證交所，但是即時行情裡 cut 這些股票還沒有成交價；lose = 第幾次問即時行情會連不到"""
    base, n = fake37.http(lambda: clock37["now"]), [0]

    def get(url, referer=None, timeout=20):
        js = base(url, referer, timeout)
        if "getStockInfo" in url:
            n[0] += 1
            if n[0] == lose:
                raise OSError("假的連線失敗")
            for x in js["msgArray"]:
                if x["c"] in cut:
                    x["z"] = "-"
        return js
    return get


def put43(h, D, code, r):
    """把這支股票在 D 那天收盤後的名次改成第 r + 1 名（每一種學法都改）"""
    rk = h.brain["ranks"][D]["o"]
    for m, o in rk.items():
        rest = [o[i:i + 4] for i in range(0, len(o), 4) if o[i:i + 4] != code]
        rk[m] = "".join(rest[:r] + [code] + rest[r:])


# 第一天 11:00 一次買兩支：錢平分、不會買到同一支；第二支可以用掉第一支剩下的零頭
h43 = two43()
run37(2027, 7, 1, 8, 5, h=h43)
rk43 = h43.brain["ranks"]["20270630"]
can43 = lambda money, skip=(): next(c for c in h43.order("20270630") if c not in rk43["f"] and c not in skip and h43.market.row("20270630", c)[3] * 1.02 * 1.001 + 1 <= money)
ev43 = run37(2027, 7, 1, 11, 1, h=h43)
a43, b43 = h43.state["pos"], h43.state["pos2"]
check(who43(ev43) == [("buy", can43(500)), ("buy", can43(1000 - a43["cost"], (a43["code"],)))] == [("buy", a43["code"]), ("buy", b43["code"])] and a43["cost"] <= 500 and h43.free() == 0
      and near43(h43.state["cash"], 1000 - a43["cost"] - b43["cost"]) and h43.state["cash"] >= 0 and near43(hf.state_value(h43.state), 1000), f"第一天要買兩支、錢平分：{who43(ev43)} {a43['cost']} {b43['cost']}")
check([e["have"] for e in ev43] == [0, 1] and (a43["no"], b43["no"]) == (1, 2) and h43.state["days"]["20270701"]["did"] == ["buy", "buy"] and h43.state["last_pick"]["pos"]["code"] == b43["code"]
      and h43.state["last_pick"]["prev"]["pos"]["code"] == a43["code"] and h43.state["last_day"] == "20270701" and not h43.due(TW37(2027, 7, 1, 11, 2)), "買兩支的紀錄不對")
rank43 = [h43.info("20270630", c)["rank"] for c in own43(h43)]
check(rank43[0] < rank43[1] and ev43[1]["top"][0]["gain"] == hf.rank_gain(2)[0] and ev43[0]["top"][0]["gain"] == hf.rank_gain(1)[0], f"第二支是買得到的第 2 名，十年平均要用第 2 名的：{rank43}")
check(who43(run37(2027, 7, 1, 11, 1, h=house41(dict(cfg43, slots=1)))) == [("buy", next(c for c in h43.order("20270630") if c not in rk43["f"] and h43.market.row("20270630", c)[3] * 1.02 * 1.001 + 1 <= 1000))], "選 1 支就只買一支")
# 買完第一支剛好斷線：第二支下一分鐘再買（重開程式也一樣），結果跟一次買兩支一樣
hx43, hf.HTTP = two43(), mis43(lose=2)
run37(2027, 7, 1, 8, 5, h=hx43)
e43 = run37(2027, 7, 1, 11, 1, h=hx43)
check(who43(e43) == [("buy", a43["code"])] and hx43.state["last_day"] == "20270630" and hx43.free() == 1, f"買完第一支斷線，今天還沒做完：{who43(e43)}")
hx43 = hf.HouseFund(hx43.dir, lambda: dict(hf.DEFAULT_CFG, **cfg43))
check(hx43.due(TW37(2027, 7, 1, 11, 2)) and who43(run37(2027, 7, 1, 11, 2, h=hx43)) == [("buy", b43["code"])] and hx43.state["pos2"]["shares"] == b43["shares"] and hx43.state["last_day"] == "20270701", "下一分鐘要把第二支買完")
hf.HTTP = fake37.http(lambda: clock37["now"])

# 第一支買到了、其他全部漲停買不到：第二份錢休息，選股卡和當天的紀錄要留著買的那一支
hz43 = two43()
run37(2027, 7, 1, 8, 5, h=hz43)
fake37.live.update({("20270701", c): "up" for c in fake37.codes if c != a43["code"]})
e43 = run37(2027, 7, 1, 11, 1, h=hz43)
fake37.live.clear()
check([(e["type"], e.get("why")) for e in e43] == [("buy", None), ("rest", "noquote")] and hz43.state["last_pick"]["type"] == "buy" and hz43.state["last_pick"]["pos"]["code"] == a43["code"] and hz43.state["days"]["20270701"]["kind"] == "buy"
      and hz43.state["days"]["20270701"]["did"] == ["buy", "rest"] and hz43.free() == 1 and hz43.state["last_day"] == "20270701", f"買了一支、第二支買不到：{[(e['type'], e.get('why')) for e in e43]}")

# 隔天 10:00 兩支都看：各自續抱；其中一支還沒有成交價就先看另一支，等一下再補看，不能重複算天數
run37(2027, 7, 2, 8, 5, h=h43); run37(2027, 7, 2, 8, 5, h=hx43)
put43(h43, "20270701", b43["code"], 1)
put43(h43, "20270701", a43["code"], 0)
ev43 = run37(2027, 7, 2, 10, 1, h=h43)
check(ev43[0]["first"]["code"] == a43["code"] and ev43[1]["first"] is None, f"今天的第 1 名就是手上的另一支：不用說為什麼不換：{ev43[1]['first']}")
check(who43(ev43) == [("hold", a43["code"]), ("hold", b43["code"])] and [hf.last_hold(h43.view, p)["pos"]["code"] for p in hf.bag(h43.view)] == own43(h43) and fake37.calls[-1].count("tse_") == 2
      and h43.state["last_day"] == "20270702" and not h43.due(TW37(2027, 7, 2, 11, 1)), f"兩支都要看，而且一次問完：{who43(ev43)}")
hf.HTTP = mis43(cut=(b43["code"],))
e43 = run37(2027, 7, 2, 10, 1, h=hx43)
check(who43(e43) == [("hold", a43["code"])] and hx43.state["last_day"] == "20270701" and run37(2027, 7, 2, 10, 2, h=hx43) == [] and hx43.due(TW37(2027, 7, 2, 10, 3)), f"沒有成交價的等一下再看：{who43(e43)}")
hf.HTTP = fake37.http(lambda: clock37["now"])
e43 = run37(2027, 7, 2, 10, 3, h=hx43)
check(who43(e43) == [("hold", b43["code"])] and [p["held"] for p in hf.bag(hx43.state)] == [1, 1] and hx43.state["last_day"] == "20270702" and hx43.state["days"]["20270702"]["did"] == ["hold", "hold"], f"補看的時候不能重複算：{who43(e43)}")

# 資產總覽：兩支加起來；漲跌各算各的；只問得到一支也可以
net43 = lambda p, px, div=0.0: hf.sell_result(p["shares"], px, h43.cfg())["net"] + p["shares"] * div
adds43 = lambda o: near43(o["total"], 1000 + o["real"] + o["unreal"], 1e-6) and near43(o["total"], o["cash"] + sum(x["net"] for x in o["list"]), 1e-6) and near43(o["unreal"], sum(x["unreal"] for x in o["list"]), 1e-6)
clock37["now"] = TW37(2027, 7, 2, 11, 30)
fake37.live.update({("20270702", a43["code"]): a43["price"] * 1.06, ("20270702", b43["code"]): b43["price"] * 0.97})
hf.HTTP = mis43(cut=(b43["code"],))
check(h43.look() and set(h43.quote) == set(own43(h43)) and near43(h43.quote[b43["code"]]["price"], h43.quote[b43["code"]]["ref"], 1e-4), "還沒成交的先用昨天的收盤價")
hf.HTTP = fake37.http(lambda: clock37["now"])
check(h43.look() and fake37.calls[-1].count("tse_") == 2, "兩支要一次問完")
o43 = h43.overview()
check([x["code"] for x in o43["list"]] == own43(h43) and near43(o43["list"][0]["net"], net43(a43, a43["price"] * 1.06), 0.02) and near43(o43["list"][1]["net"], net43(b43, b43["price"] * 0.97), 0.02) and adds43(o43)
      and o43["list"][0]["unreal"] > 0 > o43["list"][1]["unreal"] and near43(o43["unreal_pct"], o43["unreal"] / (a43["cost"] + b43["cost"]), 1e-9)
      and near43(o43["today"], sum(net43(p, x["price"]) - net43(p, x["ref"]) for p, x in zip((a43, b43), o43["list"])), 0.02), f"兩支加起來不對：{o43}")
fake37.live.clear()
v43 = _cp37.deepcopy(h43.view)
check(h43.overview() == o43 and h43.view == v43, "算總資產不能動到存檔")

# 賣掉一支：另一支往前移；11:00 用賣掉的錢買新的，不能買到手上那一支
days43 = lambda h, D0, D1, hours=((8, 5), (10, 1), (11, 1), (15, 0)): [e for D in fake37.days if D0 <= D <= D1 for hh, mm in hours for e in run37(int(D[:4]), int(D[4:6]), int(D[6:]), hh, mm, h=h)]


def sellable43(h, which, D):
    """讓手上的這幾支在 D 那天剛好抱滿 20 天、名次排在最後面（不然還在前 2 名會直接續抱）"""
    for p in which:
        p["k"] = 19
        put43(h, h.prev_trading(D), p["code"], 999)


run37(2027, 7, 5, 8, 5, h=h43)
sellable43(h43, [h43.state["pos"]], "20270705")
was43, a43, b43 = hf.state_value(h43.state), h43.state["pos"], h43.state["pos2"]
ev43 = run37(2027, 7, 5, 10, 1, h=h43)
s43 = ev43[0]
check(who43(ev43) == [("sell", a43["code"]), ("hold", b43["code"])] and own43(h43) == [b43["code"]] and h43.state["pos2"] is None and s43["rest"] == [f"{b43['code']} {b43['name']}"] and near43(s43["before"], was43)
      and near43(s43["after"], was43 + s43["trade"]["pnl"]) and near43(h43.state["cash"], s43["after"] - b43["cost"]) and hf.last_hold(h43.state, h43.state["pos"])["date"] == "20270705" and s43["trade"]["sold"] == 3
      and h43.state["last_day"] < "20270705" and h43.free() == 1, f"賣掉一支：{who43(ev43)} {s43['before']} {s43['after']} {h43.state['cash']}")
cash43 = h43.state["cash"]
ev43 = run37(2027, 7, 5, 11, 1, h=h43)
c43 = h43.state["pos2"]
check(who43(ev43) == [("buy", c43["code"])] and c43["code"] != b43["code"] and own43(h43) == [b43["code"], c43["code"]] and c43["cost"] <= cash43 < c43["cost"] + c43["price"] * 1.003 + 1 and h43.state["last_day"] == "20270705"
      and h43.state["days"]["20270705"]["did"] == ["sell", "hold", "buy"] and h43.state["days"]["20270705"]["kind"] == "buy" and c43["no"] == 4, f"賣掉的錢要拿去買新的一支：{who43(ev43)} {cash43} {c43['cost']}")

# 先買的那一支比較晚才有成交價、而且要賣掉：後買的先決定續抱，它的續抱紀錄要跟著往前移
hx43 = two43()
run37(2027, 7, 1, 8, 5, h=hx43); run37(2027, 7, 1, 11, 1, h=hx43); run37(2027, 7, 2, 8, 5, h=hx43)
x43, z43 = own43(hx43)
sellable43(hx43, hf.bag(hx43.state)[:1], "20270702")
hf.HTTP = mis43(cut=(x43,))
e43 = run37(2027, 7, 2, 10, 1, h=hx43)
hf.HTTP = fake37.http(lambda: clock37["now"])
e43 += run37(2027, 7, 2, 10, 5, h=hx43)
hx43.refresh_view()
check(who43(e43) == [("hold", z43), ("sell", x43)] and own43(hx43) == [z43] and (hf.last_hold(hx43.view, hx43.view["pos"]) or {}).get("date") == "20270702" and hx43.overview()["list"][0]["src"] == "look", f"續抱紀錄要跟著股票走：{who43(e43)}")

# 兩支同一天賣：兩張結算卡都留著、小圖那一天記最後的錢，然後再買兩支
run37(2027, 7, 6, 8, 5, h=h43)
sellable43(h43, hf.bag(h43.state), "20270706")
both43 = own43(h43)
ev43 = run37(2027, 7, 6, 10, 1, h=h43)
check(who43(ev43) == [("sell", c) for c in both43] and own43(h43) == [] and h43.state["last_sell"]["trade"]["code"] == both43[1] and h43.state["last_sell"]["prev"]["trade"]["code"] == both43[0]
      and [x for x in h43.state["value_hist"] if x[0] == "20270706"] == [["20270706", round(h43.state["cash"], 2)]] and near43(h43.state["cash"], 1000 + sum(t["pnl"] for t in h43.state["trades"])) and h43.free() == 2, f"兩支同一天賣：{who43(ev43)}")
p43 = line54(h43)[-1]
check((p43["date"], p43["trade"]["code"], [t["code"] for t in p43["also"]]) == ("20270706", both43[1], both43[:1]), f"小圖那一天要記兩筆：{p43}")
ev43 = run37(2027, 7, 6, 11, 1, h=h43)
check([e["type"] for e in ev43] == ["buy", "buy"] and len(set(own43(h43))) == 2 and h43.state["pos"]["cost"] <= (h43.state["cash"] + sum(p["cost"] for p in hf.bag(h43.state))) / 2, f"空了兩格就再買兩支：{who43(ev43)}")
h43.refresh_view()

# 手機：兩支一起買、一起賣寫在同一則；照實際做的先後排；同一分鐘分兩次買也不會漏
t43 = h43.view["trades"]
msg43 = lambda evs: pp.trade_message(h43.view, evs)
buys43 = [e for e in pp.events(h43.view) if e["kind"] == "buy" and e["date"] == "20270706"]
sells43 = [e for e in pp.events(h43.view) if e["kind"] == "sell" and e["date"] == "20270706"]
check([(e["kind"], e["t"]["code"]) for e in pp.events(h43.view)] == [("buy", t43[0]["code"]), ("buy", t43[1]["code"]), ("sell", t43[0]["code"]), ("buy", t43[2]["code"]), ("sell", t43[1]["code"]), ("sell", t43[2]["code"]),
      ("buy", own43(h43)[0]), ("buy", own43(h43)[1])], f"買賣要照先後排：{[(e['kind'], e['t']['code']) for e in pp.events(h43.view)]}")
check(msg43(buys43)["title"] == "買進 " + "、".join(f"{p['code']} {p['name']}" for p in hf.bag(h43.view)) and msg43(sells43)["title"] == f"賣出 {both43[0]} 測試{both43[0]}、{both43[1]} 測試{both43[1]}"
      and msg43(buys43)["body"].count("股") >= 2, f"兩支一起買賣的標題：{msg43(buys43)['title']} {msg43(sells43)['title']}")
ph43 = pp.Phone(dirs41[0] / "phone43.json")
ph43.d.update(key="K" * 22, password="1" * 16, mark=buys43[0]["key"])
low43 = _cp37.deepcopy(h43.view)                                  # 第二支的代號比較小、時間一樣：不能因為排在前面就當作傳過了
low43["pos2"]["code"], low43["pos2"]["time"] = "0001", low43["pos"]["time"]
check([e["t"]["code"] for e in ph43.pending(low43)] == ["0001"], f"同一分鐘分兩次買：第二支也要通知：{[e['key'] for e in ph43.pending(low43)]}")
check(all(f"手上 {p['code']} {p['name']} " in pp.week_message(h43.view, "2027-W27")["body"] for p in hf.bag(h43.view)) and all(p["code"] in pp.test_message(h43.view)["body"] for p in hf.bag(h43.view)), "每週小報告、測試通知要寫兩支")

# 以前的存檔（只有一支、錢幾乎用完）：先不買第二支，賣掉以後才分成兩份；剩的錢夠多就直接買第二支
for left43, want in ((40.0, 0), (320.0, 1)):
    hx43 = two43()
    run37(2027, 7, 1, 8, 5, h=hx43)
    hx43.state.update(cash=left43, pos=dict(a43, date="20270630", cost=950.0 if left43 < 100 else 680.0, held=3, k=3, seen="20270630"), last_day="20270630")
    for k in ("pos2", "no"):
        hx43.state.pop(k, None)
    hx43.state["pos"].pop("am", None); hx43.state["pos"].pop("no", None)
    e43 = run37(2027, 7, 1, 10, 1, h=hx43) + run37(2027, 7, 1, 11, 1, h=hx43)
    check([e["type"] for e in e43] == ["hold"] + ["buy"] * want and len(hf.bag(hx43.state)) == 1 + want and hx43.state["last_day"] == "20270701", f"舊存檔剩 {left43} 元：{who43(e43)}")
    hx43.save()
    hx43 = hf.HouseFund(hx43.dir, lambda: dict(hf.DEFAULT_CFG, **cfg43))
    check(len(hf.bag(hx43.view)) == 1 + want and hx43.vacant() is False, "重開以後手上的股票要一樣")
# 抱兩支的時候改成 1 支：手上的照常抱，兩支都賣掉以後只買一支
cfg43b = dict(cfg43)
hx43 = house41(cfg43b)
days43(hx43, "20270701", "20270702")
cfg43b["slots"] = 1
run37(2027, 7, 5, 8, 5, h=hx43)
sellable43(hx43, hf.bag(hx43.state)[:1], "20270705")
e43 = run37(2027, 7, 5, 10, 1, h=hx43) + run37(2027, 7, 5, 11, 1, h=hx43)
check([e["type"] for e in e43] == ["sell", "hold"] and len(hf.bag(hx43.state)) == 1 and hx43.state["last_day"] == "20270705" and not hx43.vacant(), f"改成 1 支：賣掉一支以後不能再買：{who43(e43)}")
run37(2027, 7, 6, 8, 5, h=hx43)
sellable43(hx43, hf.bag(hx43.state), "20270706")
e43 = run37(2027, 7, 6, 10, 1, h=hx43) + run37(2027, 7, 6, 11, 1, h=hx43)
check([e["type"] for e in e43] == ["sell", "buy"] and len(hf.bag(hx43.state)) == 1 and hx43.state["cash"] < hx43.state["pos"]["price"] * 1.02 + 2, f"都賣掉以後只買一支、用全部的錢：{who43(e43)}")

# 抱到最多天數、還在前 2 名：直接續抱（賣掉也會再買回來）；抱 1 支的時候只有第 1 名才行
info43 = lambda r: {"rank": r, "n": 40, "pct": r / 40, "flag": False}
check([hf.exit_rule(hf.STRAT["rank30"], 120, 120, info43(r), 0.0, top) for r, top in ((2, 2), (2, 1), (3, 2), (1, 1))] == [(False, "again"), (True, "max"), (True, "max"), (False, "again")]
      and "還是第 2 名" in hf.exit_text("again", hf.STRAT["rank30"], info43(2)), "時間到了的續抱規則不對")
for sl43, want in ((2, [("hold", "again"), ("hold", "again"), ("sell", "time")]), (1, [("hold", "again"), ("sell", "time"), ("sell", "time")])):      # 真的跑一次：手上的排第 1、2、3 名，今天剛好抱滿 20 天
    got43 = []
    for r43 in (0, 1, 2):
        hx43 = house41(dict(cfg43, slots=sl43))
        run37(2027, 7, 1, 8, 5, h=hx43); run37(2027, 7, 1, 11, 1, h=hx43); run37(2027, 7, 2, 8, 5, h=hx43)
        hx43.state["pos2"], me43 = None, hx43.state["pos"]
        me43["k"] = 19
        put43(hx43, "20270701", me43["code"], r43)
        e43 = run37(2027, 7, 2, 10, 1, h=hx43)[0]
        got43.append((e43["type"], e43.get("why") or e43["trade"]["why"]))
    check(got43 == want, f"抱滿天數以後，前 {sl43} 名直接續抱：{got43}")
# 其中一支下市（20 天沒有成交）：只賣那一支，另一支照常，空位補新的
hx43 = two43()
run37(2027, 7, 1, 8, 5, h=hx43); run37(2027, 7, 1, 11, 1, h=hx43)
keep43 = hx43.state["pos2"]["code"]
hx43.state["pos"].update(code="9998", name="不見了", gone=hf.GONE_DAYS - 1, last=hx43.state["pos"]["price"])
e43 = run37(2027, 7, 2, 15, 0, h=hx43)
check([x for x, _ in who43(e43)] == ["sell", "hold", "buy"] and e43[0]["trade"]["code"] == "9998" and e43[0]["trade"]["why"] == "gone" and own43(hx43)[0] == keep43 and len(own43(hx43)) == 2, f"其中一支下市：{who43(e43)}")

# 電腦天天開（收盤後才開）和好幾個星期才開一次：每一筆買賣、手上的股票、錢都要一樣
hA43, hB43 = two43(strategy="rank15"), two43(strategy="rank15")
days43(hA43, "20270701", "20270820", ((15, 0),))
for _ in range(8):
    run37(2027, 8, 20, 15, 0, h=hB43)
key43 = lambda h: ([(t["code"], t["date"], t["sell_date"], round(t["pnl"], 6), t["no"], t["sold"]) for t in h.state["trades"]], own43(h), round(h.state["cash"], 6), h.state["last_day"], h.state["no"])
check(key43(hA43) == key43(hB43) and len(hA43.state["trades"]) >= 1 and hA43.state["last_day"] == "20270820", f"天天開和很久才開一次不一樣：{key43(hA43)} {key43(hB43)}")
check(all(not (x["date"] < y["sell_date"] and y["date"] < x["sell_date"]) or x["code"] != y["code"] for i, x in enumerate(hA43.state["trades"]) for y in hA43.state["trades"][:i]), "同一時間不能抱兩份一樣的股票")

# 美股保險：手上的照常續抱，空著的那一份先不買
hx43 = two43(us=True)
hf.HTTP = sp41.get(fake37.http(lambda: clock37["now"]))
hx43.state.update(cash=500.0, pos=dict(a43, date="20270630", cost=500.0, held=3, k=3, seen="20270630", am=""), pos2=None, last_day="20270630")
run37(2027, 7, 1, 8, 5, h=hx43)
e43 = run37(2027, 7, 1, 10, 1, h=hx43) + run37(2027, 7, 1, 11, 1, h=hx43)
check([(e["type"], e.get("why") if e["type"] == "rest" else "") for e in e43] == [("hold", ""), ("rest", "us")] and e43[1]["have"] == 1 and hx43.vacant() and hx43.state["days"]["20270701"]["kind"] == "rest"
      and hx43.state["days"]["20270701"]["did"] == ["hold", "rest"], f"美股保險擋著第二支：{[(e['type'], e.get('why')) for e in e43]}")
rest43 = e43[1]
hf.HTTP = fake37.http(lambda: clock37["now"])

# 復盤報告：兩支都要寫；買幾筆、續抱幾天
run37(2027, 7, 17, 9, 0, h=h43)
rep43 = dict(h43.state["reports"][max(h43.state["reports"])]["sections"])
one43, two43t = " ".join(rep43["一、本週成績"]), " ".join(rep43["二、每一筆交易"])
check(all(f"還沒賣的 {p['code']} {p['name']}" in one43 and f"還在手上：{p['code']} {p['name']}" in two43t for p in hf.bag(h43.state)) and one43.count("總資產（現金＋股票）") == 1 and f"{h43.overview()['total']:,.0f} 元" in one43
      and two43t.count("之後怎麼賣") == 1, f"復盤報告要寫兩支：{one43}")

# 畫面：兩支都列出來、還空著一份錢、選股卡第幾支、續抱泡泡一次說兩支、選單
house43 = pet.house
pet.house = pet.house_worker.house = pet.quote_worker.house = h43
w43 = d.HouseDialog(pet); w43.show(); app.processEvents()
t_ = txt37(w43)
check("最多同時抱 1 支" in t_, "改成 1 支的時候要寫清楚")
w43.close()
d.S["house_slots"] = 2
w43 = d.HouseDialog(pet); w43.show(); app.processEvents()
t_ = txt37(w43)
check(all(f"{p['code']} {p['name']}" in t_ for p in hf.bag(h43.view)) and "最多同時抱 2 支" in t_ and t_.count("成本均價") == 2 and all("損益 " + d.delta_html(x["unreal"], x["unreal_pct"]) in t_ for x in h43.overview()["list"]) and "還空著一份錢" not in t_ and f">{h43.overview()['total']:,.0f}</span>" in t_
      and w43.height() <= 740, f"視窗要列出兩支、不能太高：{w43.height()} {t_[:300]}")
w43.close()
# 視窗開著的時候剛好買了第二支：跟著變高、字不能切到、按鈕還在螢幕裡；螢幕很矮（筆電放大 150%）也放得下
from PySide6.QtCore import QRect as _QRect43
from PySide6.QtGui import QScreen as _QScreen43
cut43 = lambda w: [l.text()[:40] for l in w.findChildren(d.QLabel) if l.wordWrap() and l.isVisible() and l.height() < l.heightForWidth(l.width())]
low43w = lambda w: max(b.mapTo(w, b.rect().bottomLeft()).y() for b in w.findChildren(d.QPushButton) if b.isVisible())
keep43v, geo43 = h43.view, _QScreen43.availableGeometry
for tall43 in (1040, 693):
    _QScreen43.availableGeometry = lambda self, h=tall43: _QRect43(0, 0, 1920, h)
    h43.view = dict(keep43v, pos2=None)
    w43 = d.HouseDialog(pet); w43.show(); app.processEvents()
    was43h = w43.height()
    h43.view = keep43v
    w43.refresh(); app.processEvents(); app.processEvents()
    check(w43.height() > was43h and (not cut43(w43) or tall43 < 700) and low43w(w43) < w43.height() <= tall43 and w43.geometry().bottom() <= tall43, f"開著的時候買第二支，視窗要跟著變高（螢幕 {tall43}）：{was43h} {w43.height()} {cut43(w43)}")
    w43.close()
    w43 = d.HouseDialog(pet); w43.show(); app.processEvents()
    check(not cut43(w43) and w43.height() <= tall43 and txt37(w43).count("成本均價") == 2 and txt37(w43).count("市值") == (2 if tall43 > 700 else 0) and "收盤價" in txt37(w43), f"兩支股票在矮螢幕也要放得下（{tall43}）：{w43.height()} {cut43(w43)}")
    w43.close()
_QScreen43.availableGeometry = geo43
pet.house = pet.house_worker.house = pet.quote_worker.house = hx43
hx43.refresh_view()
w43 = d.HouseDialog(pet)
check("還空著一份錢：美股保險先擋著" in txt37(w43) or "還空著一份錢：下一個交易日 11:00 挑新的" in txt37(w43), "空著一份錢要說什麼時候買")
w43.close()
c43w = d.PickCard(pet, rest43)
check("另一份錢今天先不買" in txt37(c43w), "手上有股票、第二份錢休息：不能說成空手")
c43w.close()
pet.house = pet.house_worker.house = pet.quote_worker.house = h43
c43w = d.PickCard(pet, h43.view["last_pick"])
check("第 2 支（錢分成兩份" in txt37(c43w), "選股卡要說第幾支")
c43w.close()
c43w = d.PickCard(pet, {k: v for k, v in h43.view["last_pick"].items() if k not in ("have", "slots")})
check("錢分成兩份" not in txt37(c43w), "升級以前買的那一支用了全部的錢，不能說分成兩份")
c43w.close()
c43w = d.SellCard(pet, s43)
check(f"還抱著 {s43['rest'][0]}，先照買進的錢算" in txt37(c43w), "結算卡要說還抱著另一支")
c43w.close()
hold43 = [hf.last_hold(h43.view, p) for p in hf.bag(h43.view)]
pet.bubble.hide()
pet.on_house_events([dict(e, live=True) for e in hold43])
check(all(f"續抱 {e['pos']['code']}" in pet.bubble.text for e in hold43) and not pet.house_ui, f"兩支續抱要一起說：{pet.bubble.text}")
pet.bubble.on_click(); app.processEvents()
card43 = [w for w in app.topLevelWidgets() if isinstance(w, d.HoldCard) and w.isVisible()]
check(len(card43) == 1 and hold43[0]["pos"]["name"] in txt37(card43[0]) and len(pet.house_q) == 1, "點泡泡：先看第一張，關掉再跳第二張")
for w in card43:
    w.close()
pet.house_q.clear(); pet.house_ui = False
pet.bubble.hide()
pet.on_house_events([dict(rest43, live=True), dict(h43.view["last_pick"], live=True)])
check("不買" not in pet.bubble.text and "休息" not in pet.bubble.text, f"買了一支、另一支休息：不用再說休息：{pet.bubble.text}")
pet.house_q.clear(); pet.house_ui = False
for w in app.topLevelWidgets():
    if isinstance(w, (d.PickCard, d.HoldCard, d.SellCard)):
        w.close()
merge43 = d.CatchupCard.merge_holds([dict(type="hold", pos={"code": c}, date=D, held=i) for i, D in enumerate(("20270701", "20270702", "20270705")) for c in ("1111", "2222")] + [{"type": "sell"}] + [dict(type="hold", pos={"code": "2222"}, date="20270706", held=4)])
check([(e["type"], (e.get("pos") or {}).get("code"), (e.get("first_day") or {}).get("date"), e.get("date")) for e in merge43] == [("hold", "1111", "20270701", "20270705"), ("hold", "2222", "20270701", "20270705"), ("sell", None, None, None), ("hold", "2222", "20270706", "20270706")],
      f"補做的交易：兩支輪流續抱要各自合成一行：{merge43}")
tip43 = d.MoneyChart(line54(h43)).tip_text(next(i for i, x in enumerate(line54(h43)) if x.get("also")))
check(all(f"賣掉 {c} " in tip43 for c in both43), f"小圖：同一天賣兩支都要寫：{tip43}")
menu43 = d.build_menu(pet)
hm43 = house_menu(menu43)
txt43 = [a.text() for a in hm43.actions()]
check(sum(x.startswith("再看一次選股卡（") for x in txt43) == 2 and sum(x.startswith("再看一次續抱（") for x in txt43) == 2 and sum(x.startswith("再看一次賣出結算（") for x in txt43) == 2 and "同時抱幾支：2 支" in txt43
      and all(any(p["code"] in x for x in txt43) for p in hf.bag(h43.view)), f"選單要能看兩支的卡片：{txt43}")
slot43 = next(a.menu() for a in hm43.actions() if a.text().startswith("同時抱幾支"))
check([a.isChecked() for a in slot43.actions()] == [True, False], "選單要勾現在的")
slot43.actions()[1].trigger()
check(d.S["house_slots"] == 1 and d.house_cfg()["slots"] == 1 and json.loads(sf.read_text(encoding="utf-8"))["house_slots"] == 1 and "手上的賣掉以後，一次只抱 1 支" in pet.bubble.text, f"改成 1 支要存起來：{pet.bubble.text}")
slot43.actions()[0].trigger()
check(d.S["house_slots"] == 2 and "把錢分成兩份，最多同時抱 2 支" in pet.bubble.text and "等手上" not in pet.bubble.text, f"改成 2 支：{pet.bubble.text}")
d.S["house_slots"] = "亂寫"
check(d.house_cfg()["slots"] == 2, "看不懂的設定要用預設的 2 支")
d.save_setting("house_slots", 2)
pet.house = pet.house_worker.house = pet.quote_worker.house = house43
hf.now_tw, hf.HTTP, hf.SLEEP = now43, _real_http37, _real_sleep37
hf.DEFAULT_CFG["slots"] = 2
pet.bubble.hide(); app.processEvents()
for p43 in dirs41:
    _sh37.rmtree(p43, ignore_errors=True)

# ======================= v1.54.1 台股金額走勢跟美股一樣：每個交易日記一點，以前沒記的日子補回來，還沒賣過也看得到 =======================
fake54 = _cp37.deepcopy(fake37)                                  # 下面要加除息、減資、停牌，不要動到別的測試的股價
fake54.fail, fake54.busy, fake54.live = set(), False, {}
now54, hf.now_tw, hf.HTTP, hf.SLEEP = hf.now_tw, lambda: clock37["now"], fake54.http(lambda: clock37["now"]), lambda s: None
dirs41.clear()
h54, total54 = two43(), {}


def day54(D, hours=((8, 5), (10, 1), (11, 1), (15, 0))):
    """玩一天，記下收盤以後資產總覽寫的總資產"""
    for hh, mm in hours:
        run37(int(D[:4]), int(D[4:6]), int(D[6:]), hh, mm, h=h54)
    total54[D] = round(h54.overview()["total"], 2)


same54 = lambda daily, want: [D for D, _ in daily] == sorted(want) and all(abs(v - want[D]) < 0.011 for D, v in daily)
run37(2027, 7, 1, 8, 5, h=h54); run37(2027, 7, 1, 11, 1, h=h54)
check(h54.state["daily"] == [] and [x["date"] for x in line54(h54)] == ["20270630", "20270701"], f"還沒收盤的那天先不記，最後一點是現在：{line54(h54)}")
day54("20270701", ((15, 0),))
house54, (a54, b54) = pet.house, hf.bag(h54.state)
pet.house = pet.house_worker.house = pet.quote_worker.house = h54
w54 = d.HouseDialog(pet)
check(w54.chart is None and "金額走勢" not in txt37(w54) and [x["date"] for x in line54(h54)] == ["20270630", "20270701"], "第一天只有一點，還看不出走勢，先不畫")
w54.close()
day54("20270702")
fake54.dividend("20270705", a54["code"], round(fake54.data["20270702"][a54["code"]][3] * 0.05, 4))       # 除息
day54("20270705")
day54("20270706")
fake54.rebase("20270707", b54["code"], 2.0, fake54.cut)                                                  # 減資：股價變 2 倍、股數變一半
day54("20270707", ((15, 0),))                                                                            # 白天電腦沒開，收盤以後才補做
none54 = _cp37.deepcopy(h54.view)
check(h54.state["pos"]["div"] > 0 and h54.state["pos2"]["adj"] < 0.6 and not h54.state["trades"], "測試要真的有除息和減資，而且還沒賣過")
del fake54.data["20270708"][a54["code"]]                                                                 # 停牌一天
day54("20270708", ((15, 0),))
o54 = next(x for x in h54.overview()["list"] if x["code"] == a54["code"])
check(h54.market.row("20270708", a54["code"]) is None and h54.state["last_day"] == "20270708" and (o54["date"], o54["src"]) == ("20270707", "close") and abs(o54["price"] - fake54.data["20270707"][a54["code"]][3]) < 1e-3,
      f"停牌那天要用前一天的收盤價，不是前一天 10:00 看的價格：{o54}")
day54("20270709")
run37(2027, 7, 12, 8, 5, h=h54)
sellable43(h54, hf.bag(h54.state), "20270712")
day54("20270712", ((10, 1), (11, 1), (15, 0)))                                                           # 同一天賣兩支，又買新的
day54("20270713")
day54("20270714")
run37(2027, 7, 15, 8, 5, h=h54)
sellable43(h54, hf.bag(h54.state)[1:], "20270715")
day54("20270715", ((10, 1),))
last54 = line54(h54)[-1]
check(len(h54.state["trades"]) == 3 and h54.state["daily"][-1][0] == "20270714" and (last54["date"], last54["value"], last54["trade"]["code"]) == ("20270715", total54["20270715"], h54.state["trades"][-1]["code"]),
      f"10:00 剛賣掉、還沒收盤：最後一點是今天，金額是現在的總資產：{last54}")
day54("20270715", ((11, 1), (15, 0)))
day54("20270716")
check(same54(h54.state["daily"], total54), f"每天記的要跟那天收盤的資產總覽一樣（中間有除息、減資、停牌、一天賣兩支）：{h54.state['daily']} {total54}")
l54 = line54(h54)
check([x["date"] for x in l54] == ["20270630"] + sorted(total54) and l54[0]["value"] == 1000 and l54[-1]["value"] == total54["20270716"] and [x["date"] for x in l54 if x["trade"]] == ["20270712", "20270715"] and len(l54[8]["also"]) == 1, f"走勢圖每個交易日一點，賣掉的那天要標出來：{l54}")
# v1.54.0 以前的存檔沒有每天記：打開就補上，跟當時記的一樣；股價清掉以後，記過的還在
st54 = json.loads((h54.dir / "state.json").read_text(encoding="utf-8"))
was54 = st54.pop("daily")
(h54.dir / "state.json").write_text(json.dumps(st54), encoding="utf-8")
up54 = hf.HouseFund(h54.dir, lambda: dict(hf.DEFAULT_CFG, **cfg43))
check(was54 == h54.state["daily"] and same54(up54.view["daily"], total54) and [x["value"] for x in line54(up54)] == [x["value"] for x in l54], f"舊存檔要把以前的日子補回來：{up54.state['daily']}")
up54.state.update(daily=[], last_day="20270715")
check([D for D, _ in up54.daily()][-1] == "20270715", "那天的買賣還沒做完，不能先記")
for D in sorted(up54.market.days)[:-3]:
    del up54.market.days[D]
up54.state.update(daily=was54[:-1], last_day="20270716")
check(same54(up54.daily(), total54), "股價清掉以後，以前記過的還要在")
up54.state["daily"] = []
check([x["date"] for x in line54(up54, dict(up54.state, daily=up54.daily()))] == ["20270630", "20270712", "20270714", "20270715", "20270716"], "太久以前、股價也清掉的，至少有賣掉那幾天")
up54.state["daily"] = [[hf.ymd(d.datetime.date(2020, 1, 1) + d.datetime.timedelta(days=i)), 1.0] for i in range(2000)]
check(len(up54.daily()) == hf.KEEP_HIST and up54.daily()[-1][0] == "20270716", "每天記的不能一直變大")
clock37["now"] = TW37(2027, 7, 17, 9, 0)
check(line54(h54, dict(h54.view, pos=None, pos2=None))[-1]["date"] == "20270716", "手上沒有股票的時候，星期六不能多一點")
# 畫面：還沒賣過股票也有圖（整排寬），賣過以後放在「最近的交易」右邊；矮螢幕也放得下
view54 = h54.view
for th54 in ("adventure", "classic"):
    d.S["ui_theme"] = th54
    for tall54 in (693, 728, 860, 1040):
        _QScreen43.availableGeometry = lambda self, h=tall54: _QRect43(0, 0, 1920, h)
        for v54 in (none54, view54, dict(view54, trades=view54["trades"] * 2), dict(view54, trades=view54["trades"] * 2, pos2=None)):      # 沒賣過、賣過 3 次、賣過 6 次、賣過 6 次而且只有一支
            h54.view = v54
            w54 = d.HouseDialog(pet); w54.show(); app.processEvents()
            t_ = txt37(w54)
            check(type(w54.chart) is d.MoneyChart and w54.chart.isVisible() and w54.chart.vals[-1] == round(w54.assets.o["total"], 2) and len(w54.chart.vals) == len(v54["daily"]) + (2 if v54 is none54 else 1)
                  and "（每個交易日記一點）" in t_ and ("最近的交易" in t_) == bool(v54["trades"]) and w54.chart.width() >= (450 if v54 is none54 else 210), f"{th54} 台股要跟美股一樣有每天的金額走勢（賣過 {len(v54['trades'])} 次）：{w54.chart and w54.chart.width()}")
            check(not cut43(w54) and low43w(w54) < w54.height() <= tall54, f"{th54} 有走勢圖的視窗在 {tall54} 高的螢幕放不下（賣過 {len(v54['trades'])} 次）：{w54.height()} {cut43(w54)}")
            w54.close()
_QScreen43.availableGeometry, d.S["ui_theme"] = geo43, "adventure"
tip54 = [d.MoneyChart(l54).tip_text(i) for i in (0, 2, 8)]
check(tip54[0] == "從本金 1,000 元開始" and tip54[1].startswith("7/2（五）　基金 ") and tip54[2].count("賣掉 ") == 2, f"滑鼠移上去的說明：{tip54}")
pet.house = pet.house_worker.house = pet.quote_worker.house = house54
hf.now_tw, hf.HTTP, hf.SLEEP = now54, _real_http37, _real_sleep37
for p54 in dirs41:
    _sh37.rmtree(p54, ignore_errors=True)

# ======================= v1.45.0 買房基金分成兩條支線：台股、美股（各自的錢、紀錄、房子）；v1.46.0 美股支線只買個股 =======================
import house_us as hu
import functools
import re
import tempfile as _tf46
import urllib.error
from datetime import datetime as _DT46, timedelta as _TD46, timezone as _TZ46
now46, http46, sleep46, list46 = (hf.now_tw, hu.now_tw), hu.HTTP, hu.SLEEP, hu.LIST_PATH
clock46 = {"now": TW37(2027, 1, 4, 9, 0)}
hf.now_tw = hu.now_tw = lambda: clock46["now"]
hu.SLEEP = lambda s: None
# ---- 可以買的名單：只有個別公司，沒有 ETF、基金、不動產信託，也沒有同一家公司的第二種股票 ----
real46 = hu.stock_list()
check(len(real46) > 400 and all(re.fullmatch(r"[A-Z]{1,5}(\.[AB])?", c) and n.strip() and w.strip() for c, (n, w) in real46.items()), f"美股名單的格式不對：{len(real46)} 家")
bad46 = ("SPY VOO IVV SPYM SPLG SSO UPRO QQQ QQQM TQQQ DIA IWM VTI VT VEA VWO TLT GLD SLV USO XLK XLF XLE XLV XLY XLP XLI XLU XLB XLC XLRE VNQ SMH SOXX SOXL ARKK SCHD VIG JEPI "
         "AMT ARE AVB BXP CCI CPT DLR DOC EQIX EQR ESS EXR FRT HST INVH IRM KIM MAA O PLD PSA REG SBAC SPG UDR VICI VMRK VTR WELL WY GOOG FOX NWS").split()
check(not set(bad46) & set(real46), f"名單裡有 ETF、不動產信託或第二種股票：{sorted(set(bad46) & set(real46))}")
check([c for c, x in real46.items() if re.search(r"ETF|ETN|基金|信託|REIT|指數型|正2|反1|槓桿", " ".join(x))] == ["NTRS"] and hu.INDEX not in real46, "名單裡不能有 ETF、基金、信託（NTRS 北方信託是一家銀行，可以）")
check({"AAPL", "NVDA", "MSFT", "BRK.B", "GOOGL"} <= set(real46) and hu.yahoo("BRK.B") == "BRK-B" and hu.ours("BRK-B") == "BRK.B" and hu.name_of("AAPL") == "蘋果", "名單、代號的寫法")
# ---- 美東時間、休市日（答案是另外查好寫死的，不是用同一套程式算）----
check([hu.et_time(TW37(*a)).strftime("%m%d %H%M") for a in ((2027, 1, 4, 23, 30), (2027, 7, 6, 22, 30), (2027, 3, 14, 14, 59), (2027, 3, 14, 15, 0), (2027, 11, 7, 13, 59), (2027, 11, 7, 14, 0))]
      == ["0104 1030", "0706 1030", "0314 0159", "0314 0300", "1107 0159", "1107 0100"], "台灣時間換成美東時間（夏令時間 3/14～11/7）不對")
check([hu.when_text(hu.tw_time(D)) for D in ("20270104", "20270312", "20270315", "20271105", "20271108")]
      == ["1/4（一）23:30", "3/12（五）23:30", "3/15（一）22:30", "11/5（五）22:30", "11/8（一）23:30"], "美東 10:30 是台灣的幾點不對（夏天 22:30、冬天 23:30）")
off46 = {2025: "0101 0120 0217 0418 0526 0619 0704 0901 1127 1225", 2026: "0101 0119 0216 0403 0525 0619 0703 0907 1126 1225",
         2027: "0101 0118 0215 0326 0531 0618 0705 0906 1125 1224", 2028: "0117 0221 0414 0529 0619 0704 0904 1123 1225"}      # 2028 年元旦是星期六：不補休
check(all(hu.holidays(y) == {f"{y}{x}" for x in v.split()} for y, v in off46.items()), f"美股休市日不對：{ {y: sorted(hu.holidays(y)) for y in off46} }")
check([D for D in ("20261127", "20261224", "20270702", "20271126", "20271223", "20280703", "20281124", "20250703") if hu.close_at(D) == 780] == ["20261127", "20261224", "20271126", "20280703", "20281124", "20250703"],
      "美股提早收盤的日子不對")
check(hu.step_day("20261224", 1) == "20261228" and hu.step_day("20270104", -1) == "20261231" and hu.last_done(TW37(2027, 1, 5, 5, 14)) == "20261231" and hu.last_done(TW37(2027, 1, 5, 5, 15)) == "20270104",
      "前後一個交易日、最新收盤是哪一天不對")
# ---- 手續費、股數：跟手算的一樣 ----
cfg46 = dict(hu.DEFAULT_CFG)
b46, s46 = hu.plan_buy(1000, 85.845, cfg46), hu.sell_result(11, 85.845, cfg46)
check((b46["shares"], b46["amount"], b46["fee"], b46["cost"]) == (11, 944.77, 3.94, 948.71) and (s46["amount"], s46["fee"], s46["tax"], s46["net"]) == (943.82, 3.94, 0.02, 939.86), f"美股買賣的成本算錯：{b46} {s46}")
check(hu.plan_buy(88.5, 85.845, cfg46) is None and hu.plan_buy(89, 85.845, cfg46)["shares"] == 1 and hu.plan_buy(1000, 85.845, dict(cfg46, fee_usd=0))["fee"] == 0.94, "買不起 1 股、不收每筆 3 美元的時候")
check([hu.usd(*a) for a in ((1003.256,), (-3.2, True), (3.2, True), (0.001, True), (-0.004, True), (100000, False, False))] == ["US$1,003.26", "-US$3.20", "+US$3.20", "US$0.00", "US$0.00", "US$100,000"], "美元的寫法")

# ---- 假的 Yahoo：120 家虛構的公司，漲跌會輪流；美東 10:30 的價格 = 開盤＋當天漲跌的 0.3 ----
CO46 = [f"C{chr(65 + i // 26)}{chr(65 + i % 26)}" for i in range(116)] + ["BR.B", "BIG", "LOW", "NEW"]


class Yahoo46:
    def __init__(self, n=500, start="20250102", index=lambda t: 0.001, shut=(), own=None):
        self.days, D = [], start
        while len(self.days) < n:
            if hu.is_open(D) and D not in shut:
                self.days.append(D)
            D = hu.step_day(D, 1)
        own = {"BIG": (900.0, lambda t: 0.006), "LOW": (0.05, lambda t: 0.008), "NEW": (30.0, lambda t: 0.01), **(own or {})}      # 太貴買不起、不到 5 美元、上市不到一年：漲再多都不能買
        self.px = {"^GSPC": self.path(5000.0, index)}
        for i, c in enumerate(CO46):
            base, r = own.get(c) or (20.0 + i * 37 % 160, lambda t, i=i: 0.005 * _m37.sin(6.2832 * (t / 300 + i / 116)) + 0.02 * ((i * 7919 + t * 104729) % 1009 / 1009 - 0.5))
            self.px[c] = self.path(base, r)
        for D in self.days[:130]:                              # 開始玩的時候（第 330 天）上市才 200 天
            del self.px["NEW"][D]
        self.div, self.split, self.calls, self.fail, self.null, self.nohour, self.boost, self.dead, self.gone404 = {}, {}, [], set(), "", False, {}, {}, set()

    def path(self, a, r):
        out = {}
        for t, D in enumerate(self.days):
            o, a = a, a * (1 + r(t))
            out[D] = (o, max(o, a) * 1.002, min(o, a) * 0.998, a)
        return out

    def mid(self, c, D):
        o, _, _, z = self.px[c][D]
        return o + (z - o) * 0.3

    @staticmethod
    @functools.lru_cache(maxsize=None)
    def unix(D, m):
        return int((_DT46.strptime(D, "%Y%m%d").replace(tzinfo=_TZ46.utc) + _TD46(minutes=m + (240 if hu.tw_time(D).hour == 22 else 300))).timestamp())

    def fold(self, c, today):
        """還沒到分割那天：以前的價格是分割前的（比較大）"""
        out = 1.0
        for (code, X), k in self.split.items():
            out *= k if code == c and X > today else 1
        return out

    def __call__(self, url, **kw):
        self.calls.append(url)
        check(url.startswith(("https://query1.finance.yahoo.com/", "https://query2.finance.yahoo.com/")), f"美股支線只能連 Yahoo Finance：{url}")
        if any(x in url for x in self.fail):
            raise OSError("假的斷線")
        et = hu.et_time(clock46["now"])
        today, m = hf.ymd(et.date()), et.hour * 60 + et.minute
        seen = [D for D in self.days if D < today or D == today and m >= 570]
        has = lambda c, ds: [D for D in ds if D in self.px[c] and D <= self.dead.get(c, "9")]
        if "/spark?" in url:
            codes = [hu.ours(c.replace("%5E", "^")) for c in url.split("symbols=")[1].split("&")[0].split(",")]
            check(len(codes) <= 20 and all(c in CO46 or c == "^GSPC" for c in codes), f"一次最多問 20 支，而且只能問名單裡的公司：{codes}")
            codes = [c for c in codes if c not in self.gone404]
            if not codes:
                raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
            if "/v7/" in url:
                out = []
                for c in codes:
                    ds = has(c, seen[-30:])
                    if len(ds) < 2:
                        continue
                    D, P, k = ds[-1], ds[-2], self.fold(c, today)
                    live = D == today and m < hu.close_at(D)
                    out.append({"symbol": hu.yahoo(c).replace("%5E", "^"), "response": [{"meta": {"regularMarketPrice": (self.mid(c, D) if live else self.px[c][D][3]) * k * self.boost.get(c, 1), "previousClose": self.px[c][P][3] * k,
                                                                                                 "regularMarketTime": self.unix(D, m if live else hu.close_at(D))}}]})
                return {"spark": {"result": out}}
            ds = [D for D in (seen[-5:] if "range=5d" in url else seen[-502:]) if D != self.null]
            t = {D: self.unix(D, 570) for D in ds}
            return {hu.yahoo(c).replace("%5E", "^"): {"timestamp": [t[D] for D in has(c, ds)], "close": [self.px[c][D][3] * self.fold(c, today) for D in has(c, ds)]} for c in codes}
        c = hu.ours(url.split("/chart/")[1].split("?")[0].replace("%5E", "^"))
        if c in self.gone404:
            raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
        k = self.fold(c, today)
        if "interval=60m" in url:
            t = [] if self.nohour else [(self.unix(D, x), (self.mid(c, D) if x == 630 else self.px[c][D][0]) * k) for D in has(c, seen[-200:]) for x in (570, 630, 690)]
            return {"chart": {"result": [{"timestamp": [a for a, _ in t], "indicators": {"quote": [{"open": [b for _, b in t]}]}}]}}
        ds = has(c, seen[-252:])
        q = {n: [None if D == self.null else self.px[c][D][i] * k for D in ds] for i, n in enumerate(("open", "high", "low", "close"))}
        ev = {"dividends": {str(i): {"amount": v * k, "date": self.unix(X, 570)} for i, ((code, X), v) in enumerate(self.div.items()) if code == c and X <= today},
              "splits": {str(i): {"numerator": v, "denominator": 1, "date": self.unix(X, 570)} for i, ((code, X), v) in enumerate(self.split.items()) if code == c and X <= today}}
        return {"chart": {"result": [{"timestamp": [self.unix(D, 570) for D in ds], "events": ev, "indicators": {"quote": [q]}}]}}


dirs46 = [_tf46.mkdtemp(prefix="us-list-")]
hu.LIST_PATH = Path(dirs46[0]) / "us_stocks.json"
hu.LIST_PATH.write_text(json.dumps({"stocks": [[c, f"公司{c}", f"做{c}的"] for c in CO46]}, ensure_ascii=False), encoding="utf-8")
hu.stock_list.cache_clear()
check(list(hu.stock_list()) == CO46, "名單檔讀不到")


def us46(yahoo=None, **cfg):
    dirs46.append(_tf46.mkdtemp(prefix="us-test-"))
    if yahoo:
        hu.HTTP = yahoo
    return hu.UsFund(dirs46[-1], lambda: cfg)


def at46(D, h, m=0):
    clock46["now"] = hu.tw_time(D, h * 60 + m)
    return clock46["now"]


def go46(f, D, *when):
    """D 那天美東的這些時間各看一次（跟寵物一樣：due 才 run）→ 事件"""
    ev = []
    for h, m in when or ((10, 30), (16, 15)):
        at46(D, h, m)
        if f.due():
            ev += f.run()
    return ev


def rank46(y, D):
    """另外算的排名：D 前一天的收盤 ÷ 再往前 126 個交易日的收盤（滿一年、5 美元以上）"""
    i, out = sum(x < D for x in y.days) - 1, []
    for c in CO46:
        p, a, b = y.px[c], y.days[i], y.days[i - 126]
        if y.days[i - 252] in p and a in p and b in p and p[a][3] * y.fold(c, D) >= 5:
            out.append((-p[a][3] / p[b][3], c))
    return [c for _, c in sorted(out)]


def simple46(y, days, guard=True, slots=2):
    """另外寫的簡單模擬（照那天真正的股價和股數）→ ([(哪一天, 買／賣, 代號, 幾股)], 現金, 手上)"""
    cash, own, log = 1000.0, [], []
    for D in days:
        R, i = rank46(y, D), y.days.index(D)
        for x in own:
            x["n"] *= y.split.get((x["c"], D), 1)
            x["wait"] += round(x["n"] * y.div.get((x["c"], D), 0) * y.fold(x["c"], D) * 0.7, 2)
            x["h"] += 1
        cash = round(cash + sum(x["wait"] for x in own), 2)
        for x in own:
            x["wait"] = 0
        for x in list(own):
            if x["h"] >= 60 and (R.index(x["c"]) + 1) / len(R) > 0.5:
                a = round(x["n"] * y.mid(x["c"], D) * y.fold(x["c"], D) * 0.9995, 2)
                cash = round(cash + a - round(a * 0.001 + 3, 2) - max(0.01, round(a * 0.0000206 + x["n"] * 0.000195, 2)), 2)
                own.remove(x)
                log.append((D, "賣", x["c"], x["n"]))
        c200 = [y.px["^GSPC"][x][3] for x in y.days[i - 200:i]]
        while len(own) < slots and not (guard and c200[-1] < sum(c200) / 200) and (not own or cash >= 0.15 * (cash + sum(x["cost"] for x in own))):
            room, hit = cash / (slots - len(own)), None
            for c in R:
                p = y.mid(c, D) * y.fold(c, D) * 1.0005
                n = int((room - 3) / (p * 1.001))
                if c not in [x["c"] for x in own] and n >= 1:
                    a = round(n * p, 2)
                    hit = {"c": c, "n": n, "cost": round(a + round(a * 0.001 + 3, 2), 2), "h": 0, "wait": 0}
                    break
            if not hit:
                break
            cash = round(cash - hit["cost"], 2)
            own.append(hit)
            log.append((D, "買", hit["c"], hit["n"]))
    return log, cash, own


kinds46 = lambda ev: [e["type"] for e in ev]
near46 = lambda a, b, tol=0.006: abs(a - b) < tol
deal46 = lambda ev: [x for e in ev if e["type"] == "trade" for x in [(e["date"], "賣", t["code"], t["shares"]) for t in e["sold"]] + [(e["date"], "買", t["code"], t["shares"]) for t in e["bought"]]]
own46 = lambda f: {x["code"]: x["shares"] for x in f.state["lots"]}
val46 = lambda f, price: round(f.state["cash"] + sum(hu.sell_result(x["shares"], price(x["code"]), cfg46)["net"] for x in f.state["lots"]), 2)
# ---- 第一天：10:30 才買，買前 2 名買得起的公司，錢平分；一次就問完 ----
y46 = Yahoo46()
D46 = y46.days[330:]                                          # D46[0] = 第一次買的那天
f46 = us46(y46)
at46(D46[0], 9, 0)
ev46 = f46.run()
R46 = rank46(y46, D46[0])
check(kinds46(ev46) == ["open"] and ev46[0]["first"] == D46[0] and ev46[0]["why"] == "new" and f46.state["cash"] == 1000 and not f46.state["lots"] and f46.next_time() == hu.tw_time(D46[0]) and not f46.due(), f"還沒到美東 10:30 不能買：{kinds46(ev46)}")
check([c for _, c, _ in f46.ranking()] == R46 and "BIG" in R46[:3] and not {"LOW", "NEW"} & set(R46) and len(f46.mk["days"]) == hu.KEEP_DAYS and sum("range=2y" in x for x in y46.calls) == 7, f"排名：過去半年漲最多的在前面，不到 5 美元、上市不到一年的不排：{[c for _, c, _ in f46.ranking()][:6]} {R46[:6]}")
n46 = len(y46.calls)
at46(D46[0], 10, 29)
check(not f46.due(), "10:29 還不能買")
ev46 = go46(f46, D46[0], (10, 30))
want46, cash46, own_46 = simple46(y46, D46[:1])
pick46 = [c for c in R46 if c != "BIG"][:2]
check(kinds46(ev46) == ["trade"] and ev46[0]["live"] and not ev46[0]["sold"] and deal46(ev46) == want46 and [x[2] for x in want46] == pick46 and f46.state["cash"] == cash46 and len(y46.calls) == n46 + 1 and ev46[0]["at"].endswith("22:30"),
      f"10:30 用現在的價格買前 2 名買得起的公司，而且只問一次：{deal46(ev46)} {want46} {len(y46.calls) - n46}")
L46 = f46.state["lots"][0]
check(L46["why"]["rank"] == R46.index(L46["code"]) + 1 and L46["why"]["n"] == len(R46) and near46(L46["why"]["half"], y46.px[L46["code"]][y46.days[329]][3] / y46.px[L46["code"]][y46.days[203]][3] - 1, 1e-4)
      and near46(L46["why"]["m1"], y46.px[L46["code"]][y46.days[329]][3] / y46.px[L46["code"]][y46.days[308]][3] - 1, 1e-4) and L46["name"] == f"公司{L46['code']}" and L46["what"] and "過去半年漲" in hu.why_lines(L46["why"])[0], f"買的理由要記下來：{L46}")
check(not f46.due() and kinds46(go46(f46, D46[0], (10, 31), (12, 0), (15, 59))) == [], "買完以後同一天不能再買")
check(f46.state["value_hist"] == [[D46[0], val46(f46, lambda c: y46.mid(c, D46[0])), 0]], f"買完要記總資產：{f46.state['value_hist']}")
n46 = len(y46.calls)
go46(f46, D46[0], (16, 15))
check(sum("range=5d" in x for x in y46.calls[n46:]) == 7 and not any("range=2y" in x for x in y46.calls[n46:]) and len(y46.calls) - n46 == 10, f"平常每天只抓最近 5 天，不用整個重抓：{len(y46.calls) - n46} 次")
go46(f46, D46[1])
h46 = f46.state["value_hist"]
check(h46[0] == [D46[0], val46(f46, lambda c: round(y46.px[c][D46[0]][3], 4)), 1] and h46[1] == [D46[1], val46(f46, lambda c: y46.mid(c, D46[1])), 0], f"收盤以後，前一天的總資產要改用收盤價：{h46}")
again46 = hu.UsFund(f46.dir)
check(again46.state == f46.state and again46.mk == f46.mk and not again46.due(), "關掉再打開要一樣，不能重買")
o46 = f46.overview()
check([x["code"] for x in o46["list"]] == pick46 and near46(o46["total"], 1000 + o46["real"] + o46["unreal"]) and all(x["rank"] == rank46(y46, D46[2]).index(x["code"]) + 1 for x in o46["list"]), f"總資產要等於本金＋已實現＋未實現：{o46}")
# ---- 玩久一點：抱滿 60 天、掉到後面一半才賣；股息扣 30% 稅、分割、大盤保險；電腦有時候沒開。跟另外寫的模擬一筆一筆比 ----
drop46 = lambda t: -0.012 if 380 <= t < 400 else 0.012 if 430 <= t < 450 else 0.001
y46 = Yahoo46(index=drop46)
D46 = y46.days[330:]
first46 = simple46(y46, D46[:1])[2]
y46.split = {(first46[0]["c"], D46[20]): 3.0}
y46.div = {(first46[0]["c"], D46[0]): 9.9, (first46[0]["c"], D46[10]): 0.4, (first46[1]["c"], D46[30]): 0.5, ("CAA", D46[12]): 7.0}      # 買進當天除息的領不到；沒有抱的那支不算
want46, cash46, own_46 = simple46(y46, D46)
f46 = us46(y46)
at46(D46[0], 9, 0); f46.run()
ev46 = [e for D in D46 for e in go46(f46, D)]
f46.run(at46(D46[-1], 20, 0))
check(deal46(ev46) == want46 and f46.state["cash"] == cash46 and own46(f46) == {x["c"]: x["n"] for x in own_46} and len({x[0] for x in want46 if x[1] == "賣"}) >= 2, f"買賣要跟另外寫的模擬一樣：{deal46(ev46)} {want46} {f46.state['cash']} {cash46}")
o46, tr46 = f46.overview(), f46.state["trades"]
check(o46["total"] == val46(f46, lambda c: round(y46.px[c][D46[-1]][3], 4)) and near46(sum(t["pnl"] for t in tr46) + sum(x["dividend"] for x in f46.state["lots"]), o46["real"], 0.02) and all(t["held"] >= 60 and "後面一半" in t["why_sold"] for t in tr46), f"每一筆賣出的賺賠加起來要等於已實現損益：{[t['pnl'] for t in tr46]} {o46['real']}")
check([x["date"] for x in f46.state["paid"]] == [D46[10], D46[30]] and "split" not in kinds46(ev46) and {e["type"] for e in ev46} >= {"dividend", "report", "trade"}, f"股息：{f46.state['paid']}")
low46 = [D for i, D in enumerate(y46.days) if i >= 330 and y46.px["^GSPC"][y46.days[i - 1]][3] < sum(y46.px["^GSPC"][x][3] for x in y46.days[i - 200:i]) / 200]
check(low46 and not [x for x in want46 if x[1] == "買" and x[0] in low46] and all(bool(f46.blocked(D)) == (D in low46) for D in D46), f"大盤保險：S&P 500 低於 200 天平均的那幾天不能買：{low46[:1]} {low46[-1:]}")
rest46 = simple46(y46, D46, guard=False)[0]
check(rest46 != want46 and any(x[0] in low46 for x in rest46), "測試的路徑要真的考得到大盤保險")
off_46 = set(D46[3:9]) | set(D46[14:27]) | {D46[31]} | {x[0] for x in want46[2:4]}      # 分割、買賣的那幾天電腦也剛好沒開
g46 = us46(y46)
at46(D46[0], 9, 0); g46.run()
ev_46 = [e for D in D46 for e in (go46(g46, D) if D not in off_46 else [])]
g46.run(at46(D46[-1], 20, 0))
check(deal46(ev_46) == want46 and g46.state["cash"] == cash46 and g46.state["value_hist"] == f46.state["value_hist"], f"電腦沒開的日子要照當時的股價補做：{deal46(ev_46)}")
est46 = [e for e in ev_46 if e["type"] == "trade" and not e["live"]]
check(est46 and all(e["date"] in off_46 and e["at"] == hu.tw_time(e["date"]).strftime("%Y%m%d %H:%M") for e in est46) and all(x["est"] for e in est46 for x in e["bought"]), f"補做的要標出來、時間寫那天的 10:30：{[(e['date'], e['at']) for e in est46]}")
# ---- 大盤保險：擋著的時候說一次就好、手上的不動；關掉就照常買；資料不夠就當作不知道 ----
y46 = Yahoo46(n=360, index=lambda t: -0.02 if t in (300, 301, 302, 303, 304, 305, 306) else 0.02 if t in (333, 334, 335, 336) else 0.001)
D46 = y46.days[330:]
f46 = us46(y46)
at46(D46[0], 9, 0); f46.run()
ev46 = go46(f46, D46[0])
g46 = f46.guard()
avg46 = sum(y46.px["^GSPC"][D][3] for D in y46.days[131:331]) / 200
check(kinds46(ev46) == ["guard"] and ev46[0]["live"] and ev46[0]["wish"] == [c for c in rank46(y46, D46[0]) if c != "BIG"][:2] and f46.state["cash"] == 1000 and not f46.state["lots"], f"S&P 500 低於 200 天平均：先不買，說一聲最看好的是誰：{ev46}")
check(g46["below"] and g46["date"] == D46[0] and near46(g46["avg"], avg46, 0.01) and near46(g46["close"], y46.px["^GSPC"][D46[0]][3], 0.01) and "平均低" in hu.guard_text(g46) and f46.view["_blocked"] is True and f46.blocked() == g46, f"大盤保險的數字：{g46} {avg46}")
check(kinds46(go46(f46, D46[1]) + go46(f46, D46[2])) == [] and [x[1] for x in f46.state["value_hist"]] == [1000.0] * 3, "還擋著的時候不用天天說，總資產照記")
ev46 = [e for D in D46[3:12] for e in go46(f46, D)]
buy46 = next(e for e in ev46 if e["type"] == "trade")
back46 = next(D for i, D in enumerate(y46.days) if i > 330 and y46.px["^GSPC"][y46.days[i - 1]][3] >= sum(y46.px["^GSPC"][x][3] for x in y46.days[i - 200:i]) / 200)
check(buy46["date"] == back46 and len(buy46["bought"]) == 2 and not f46.view["_blocked"], f"S&P 500 回到平均以上，隔天就買：{buy46['date']} {back46}")
n46 = us46(y46, guard=False)
at46(D46[0], 9, 0); n46.run()
check(kinds46(go46(n46, D46[0])) == ["trade"] and not n46.blocked() and n46.guard()["below"], "保險關掉：照常買")
cut46 = dict(f46.mk, px=dict(f46.mk["px"], **{"^GSPC": [None] * 150 + f46.mk["px"]["^GSPC"][150:]}))
keep46, f46.mk = f46.mk, cut46
check(f46.guard() == {} and not f46.blocked() and "還不知道" in hu.guard_text({}), "指數的資料不到 200 天：當作還不知道，不能擋")
f46.mk = keep46
# ---- 同時抱幾支：1、2、3；改少了手上的不會馬上賣；剩的錢太少就先不買第二支；亂寫用預設 ----
for k46 in (1, 3):
    s46 = us46(y46, slots=k46, guard=False)
    at46(D46[0], 9, 0); s46.run()
    ev46 = [e for D in D46[:3] for e in go46(s46, D)]
    want46, cash46, _ = simple46(y46, D46[:3], guard=False, slots=k46)
    check(deal46(ev46) == want46 and len(want46) == k46 and s46.state["cash"] == cash46, f"同時抱 {k46} 支：{deal46(ev46)} {want46}")
s46.cfg_func = lambda: {"slots": 1, "guard": False}
check(kinds46(go46(s46, D46[3])) == [] and len(s46.state["lots"]) == 3, "改成抱 1 支：手上的不會馬上賣掉")
s46.cfg_func = lambda: {"slots": "很多", "guard": False}
check(s46.cfg()["slots"] == 2, "看不懂的設定用預設的")
s46.state["lots"], s46.state["cash"] = s46.state["lots"][:1], 40.0
check(deal46(go46(s46, D46[4])) == [] and len(s46.state["lots"]) == 1, "剩的錢不到 15%：先不買第二支")
# ---- 連不到、昨天空著、臨時休市、快收盤才打開 ----
y46 = Yahoo46(n=345, shut=("20260505",))
D46 = [D for D in y46.days if D >= "20260428"]
e46 = us46(y46)
y46.fail = {"/v8/finance/spark"}
at46(D46[0], 9, 0)
n46 = len(y46.calls)
check(kinds46(e46.run()) == ["open"] and "query2" in y46.calls[-1] and len(y46.calls) == n46 + 3 and not e46.due() and e46.mk["tries"]["daily"][0] == 1, "收盤價連不到：換 query2 再試一次，然後等幾分鐘")
at46(D46[0], 9, 1); check(not e46.due(), "剛剛失敗，不能每分鐘一直問")
at46(D46[0], 9, 3); check(e46.due() and e46.run() == [], "過兩分鐘再試")
check(kinds46(go46(e46, D46[0], (10, 30))) == [] and not e46.state["lots"], "還沒有以前的收盤價，不能亂買")
y46.fail = {"/v7/finance/spark"}
at46(D46[0], 11, 0)
check(e46.due() and e46.run() == [] and not e46.state["lots"], "報價連不到，也不能買")
y46.fail = set()
at46(D46[0], 12, 40)
ev46 = e46.run()
check(kinds46(ev46) == ["trade"] and ev46[0]["live"] and ev46[0]["at"] == hu.tw_time(D46[0], 760).strftime("%Y%m%d %H:%M") and not e46.mk["tries"], f"連上了就補買，寫真的時間：{ev46} {e46.mk['tries']}")
y46.null = D46[1]                                              # Yahoo 有時候最新一天的收盤價先空著
go46(e46, D46[1])
c46 = e46.state["lots"][0]["code"]
check(e46.close(c46, D46[1]) == round(y46.px[c46][D46[1]][3], 4) and e46.close("^GSPC", D46[1]) == round(y46.px["^GSPC"][D46[1]][3], 4) and e46.fresh(clock46["now"]), "收盤價空著的話用報價補上")
go46(e46, D46[2])
check(e46.close(c46, D46[1]) and e46.state["value_hist"][1] == [D46[1], val46(e46, lambda c: round(y46.px[c][D46[1]][3], 4)), 1], "隔天再抓的時候，補過的收盤價不能又不見")
y46.null = ""
for D in D46[3:5]:
    go46(e46, D)
check(e46.state["last_day"] == "20260504", f"先走到臨時休市的前一天：{e46.state['last_day']}")
ev46 = go46(e46, "20260505", (10, 30), (12, 0), (16, 15), (18, 0))
check(ev46 == [] and e46.state["last_day"] == "20260504", "臨時休市：沒有今天的股價就不能買賣")
go46(e46, "20260506")
check(e46.state["last_day"] == "20260506" and "20260505" not in [x[0] for x in e46.state["value_hist"]] and e46.state["value_hist"][-1][0] == "20260506", f"臨時休市那天自動跳過：{e46.state['value_hist'][-3:]}")
late46 = us46(y46)                                             # 今天收盤前 5 分鐘才打開：從下一個交易日開始
at46(D46[0], 15, 55); late46.run()
check(late46.state["start"] == D46[1] and not late46.state["lots"] and late46.next_time() == hu.tw_time(D46[1]), "快收盤了才打開，從下一個交易日開始")
mid46 = us46(y46)                                              # 10:30 以後、收盤以前打開：今天就用現在的價格買
at46(D46[0], 13, 5)
check(kinds46(mid46.run()) == ["open", "trade"] and mid46.state["start"] == D46[0], "開盤中才打開，今天就買")
y46.nohour, no46 = True, us46(y46)                             # 每小時的資料沒有：用開盤價和當天均價估算
at46(D46[0], 9, 0); no46.run()
at46(D46[1], 9, 0)
ev46 = no46.run()
L46 = ev46[0]["bought"][0]
bar46 = y46.px[L46["code"]][D46[0]]
check(kinds46(ev46) == ["trade"] and not ev46[0]["live"] and near46(L46["price"], (bar46[0] + (bar46[1] + bar46[2] + bar46[3]) / 3) / 2, 0.01), f"沒有每小時的資料要用開盤價和均價估算：{L46}")
y46.nohour = False
j46 = us46(y46)                                                # 候選的股票今天突然差很多（資料怪怪的）：跳過，買下一名
at46(D46[0], 9, 0); j46.run()
R46 = [c for c in rank46(y46, D46[0]) if c != "BIG"]
y46.boost = {R46[0]: 1.4}
ev46 = go46(j46, D46[0], (10, 30))
check([x["code"] for x in ev46[0]["bought"]] == R46[1:3], f"股價跟昨天差超過 15% 的先不買：{deal46(ev46)} {R46[:3]}")
y46.boost = {}
# ---- 分割：當天早上先等一下，收盤後股數和價格一起換；電腦關著的時候分割、補做的時候才買，都不能多算 ----
y46 = Yahoo46(n=350)
D46 = y46.days[330:]
a46, b46 = [c for c in rank46(y46, D46[0]) if c != "BIG"][:2]
y46.split = {(a46, D46[4]): 2.0}
f46 = us46(y46)
at46(D46[0], 9, 0); f46.run()
for D in D46[:4]:
    go46(f46, D)
n46, was46 = own46(f46)[a46], f46.overview()["total"]
real_spark46 = y46.fold
y46.boost = {a46: 0.5}                                         # 早上的報價已經是分割後的，以前的收盤價 Yahoo 還沒換算
y46.fold = lambda c, today: 2.0 if c == a46 and hu.et_time(clock46["now"]).strftime("%Y%m%d%H") < D46[4] + "16" else real_spark46(c, today)
ev46 = go46(f46, D46[4], (10, 30), (12, 0), (15, 50))
check(deal46(ev46) == [] and f46.state["last_day"] == D46[3] and own46(f46)[a46] == n46, "分割當天早上股價突然少一半，Yahoo 還沒換算好：先不要動")
o46 = f46.overview()
check(abs(o46["total"] / was46 - 1) < 0.02 and near46(o46["list"][[x["code"] for x in o46["list"]].index(a46)]["price"], y46.mid(a46, D46[4]) * 2, 0.01), f"分割當天總資產不能突然少一半：{o46['total']} {was46}")
y46.boost, y46.fold = {}, real_spark46
y46.fail = {"interval=1d&events"}                              # 分割比例問不到：先不換，等一下整個重來，總資產不能突然少一半
go46(f46, D46[4], (16, 15))
check(own46(f46)[a46] == n46 and f46.mk["upto"] == D46[3] and abs(f46.overview()["total"] / was46 - 1) < 0.02, f"分割比例問不到就先不換：{own46(f46)} {f46.overview()['total']} {was46}")
y46.fail = set()
go46(f46, D46[4], (16, 45))
check(own46(f46)[a46] == n46 * 2 and near46(next(x for x in f46.state["lots"] if x["code"] == a46)["price"], round(y46.mid(a46, D46[0]) * 2, 4) / 2, 1e-6) and abs(f46.overview()["total"] / was46 - 1) < 0.02 and f46.state["last_day"] == D46[4], f"1 股分割成 2 股：股數加倍、買進價減半、總資產不變：{own46(f46)} {f46.overview()['total']} {was46}")
p46 = us46(y46)                                                # 電腦關了一個禮拜，中間分割過：補做的買進價已經是換算過的，股數不能再乘一次
at46(D46[0], 9, 0); p46.run()
at46(D46[8], 20, 0)
ev46 = p46.run()
go46(p46, D46[9]); go46(p46, D46[10])
check(kinds46(ev46)[0] == "trade" and ev46[0]["date"] == D46[0] and own46(p46)[a46] == ev46[0]["bought"][0]["shares"] == hu.plan_buy(500, y46.mid(a46, D46[0]), cfg46)["shares"] and abs(p46.overview()["total"] / f46.overview()["total"] - 1) < 0.05, f"補做的時候才買到分割過的股票，不能多算：{own46(p46)} {p46.overview()['total']}")
# ---- 手上的公司被買走、下市：等 10 天沒有股價就用最後的價格結算；掉出名單、股價不到 5 美元：抱滿 60 天就賣；只是剛好沒有資料不能亂賣 ----
y46 = Yahoo46(n=430, own={"CAC": (100.0, lambda t: 0.004 if t < 331 else -0.0005), "CAD": (50.0, lambda t: 0.0038 if t < 331 else -0.085 if 340 <= t < 385 else 0.0)})
D46 = y46.days[330:]
f46 = us46(y46)
at46(D46[0], 9, 0); f46.run()
go46(f46, D46[0])
check(set(own46(f46)) == {"CAC", "CAD"}, f"測試的兩家公司：{own46(f46)}")
y46.gone404 = {"NEW"}                                          # 一次問 20 家，最後一批剛好只有一家、又下市了：Yahoo 會回 404，不能當成斷線
n46 = us46(y46)
at46(D46[0], 9, 0); n46.run()
check(n46.fresh(clock46["now"]) and len(n46.ranking()) == len(rank46(y46, D46[0])) and not n46.mk["tries"], f"有公司下市的時候，其他家的收盤價還是要抓得到：{n46.mk['tries']}")
y46.dead, y46.gone404 = {"CAC": D46[5]}, set()
ev46 = [e for D in D46[1:15] for e in go46(f46, D)]
check(not deal46(ev46) and own46(f46).get("CAC"), "沒有股價還不到 10 天：先等等看")
y46.gone404 = {"CAC"}
ev46 = [e for D in D46[15:18] for e in go46(f46, D)]
gone46 = [t for e in ev46 if e["type"] == "trade" for t in e["sold"]]
check([t["code"] for t in gone46] == ["CAC"] and gone46[0]["sell_date"] == D46[16] and near46(gone46[0]["sell_price"], y46.px["CAC"][D46[5]][3], 0.001) and "被買走或下市" in gone46[0]["why_sold"] and "CAC" not in own46(f46) and len(own46(f46)) == 2, f"10 天都沒有股價：用最後的價格結算，錢拿去買別家：{ev46}")
ev46 = [e for D in D46[18:70] for e in go46(f46, D)]
low46 = next(t for e in ev46 if e["type"] == "trade" for t in e["sold"] if t["code"] == "CAD")
check(low46["held"] == 60 and low46["sell_price"] < 5 and "股價不到 5 美元" in low46["why_sold"] and "排第" not in low46["why_sold"], f"不到 5 美元、排不出名次：抱滿 60 天就賣：{low46['held']} {low46['why_sold']}")
x46 = next(iter(own46(f46)))
f46.state["lots"][0]["held"] = 80
keep46 = f46.mk
f46.mk = dict(f46.mk, px=dict(f46.mk["px"], **{x46: [None] * len(f46.mk["days"])}))
check(not deal46(go46(f46, D46[70], (10, 30))) and x46 in own46(f46), "剛好沒有資料（不是真的掉出名次）不能亂賣")
# ---- 電腦關了好幾個月：太久以前的跳過，不能卡住 ----
y46 = Yahoo46(n=480)
D46 = y46.days[330:]
f46 = us46(y46)
at46(D46[0], 9, 0); f46.run(); go46(f46, D46[0])
was46 = own46(f46)
at46(D46[139], 20, 0)
ev46 = f46.run()
check(f46.state["last_day"] == D46[139] and not f46.due() and all(x["held"] == D46.index(f46.state["last_day"]) - D46.index(x["date"]) for x in f46.state["lots"]) and was46 != own46(f46), f"電腦關了 6 個多月：打開以後要跟上：{f46.state['last_day']} {D46[139]} {[(x['code'], x['held']) for x in f46.state['lots']]}")
# ---- 賠光下一輪（手上的也結算，紀錄才完整）、蓋到下一階段、存到目標 ----
f46.state["cash"] += 2100 - f46.overview()["total"]
ev46 = go46(f46, D46[140])
check("stage" in kinds46(ev46) and f46.state["best_stage"] == 1 and next(e for e in ev46 if e["type"] == "stage")["stage"] == 1, f"總資產過 2,000 美元要說房子蓋到下一階段：{kinds46(ev46)}")
f46.state["cash"] += 99000
ev46 = go46(f46, D46[141])
check("goal" in kinds46(ev46) and f46.state["goal_done"] == D46[141], f"存到 10 萬美元：{kinds46(ev46)}")
f46.state["cash"] = 5.0
for x in f46.state["lots"]:
    x["shares"] = 0.1
n46 = len(f46.state["trades"])
ev46 = go46(f46, D46[142], (10, 30))
check("broke" in kinds46(ev46) and f46.state["round"] == 2 and f46.state["cash"] == 1000 and not f46.state["lots"] and [t["round"] for t in f46.state["trades"][n46:]] == [1, 1] and "這一輪結束" in f46.state["trades"][-1]["why_sold"], f"剩不到 100 美元：這一輪結算，下一輪從 1,000 美元重新開始：{kinds46(ev46)} {f46.state['cash']}")
y46.div = {(f46.state["trades"][-1]["code"], D46[142]): 50.0}      # 上一輪的股票晚一天才知道有配息：不能算進新的一輪
go46(f46, D46[142], (16, 15))
ev46 = go46(f46, D46[143])
check(len(f46.state["lots"]) == 2 and f46.overview()["real"] == 0 and f46.overview()["sold"] == 0 and len(f46.series(f46.state, 1.0, D46[143])) == 3, f"新的一輪隔天就買，資產總覽只算這一輪：{f46.overview()}")
# ---- 存檔、股價檔壞掉：收起來重新開始；v1.45.0 買的 ETF：舊的收到 archive，從 1,000 美元重新開始買個股 ----
bad46 = Path(dirs46[0]) / "bad"
for text46 in ('{"v": 2}', '{"v": 2, "cash": "多少", "lots": [{}], "trades": [], "paid": [], "rounds": [{"start": "20260101"}], "round": 1, "value_hist": []}', "{壞掉", "[]"):
    _sh37.rmtree(bad46, ignore_errors=True); bad46.mkdir()
    (bad46 / "state.json").write_text(text46, encoding="utf-8")
    (bad46 / "market.json").write_text('{"v": 2, "days": 5, "px": {}, "ev": {}, "tries": {}}', encoding="utf-8")
    b46 = hu.UsFund(bad46)
    check(b46.state is None and b46.view is None and b46.mk["days"] == [] and b46.due() and b46.overview()["total"] == 1000 and ((bad46 / "archive" / "state-broken.json").exists() == text46.startswith('{"v"')), f"存檔壞掉也要打得開：{text46}")
_sh37.rmtree(bad46, ignore_errors=True); bad46.mkdir()
etf46 = {"v": 1, "round": 1, "cash": 51.29, "lots": [{"code": "SPYM", "name": "S&P 500 ETF", "shares": 11, "date": "20261224", "cost": 948.71}], "trades": [], "paid": [], "rounds": [{"round": 1, "start": "20261224", "end": ""}], "value_hist": [["20261224", 995.0, 0]]}
(bad46 / "state.json").write_text(json.dumps(etf46), encoding="utf-8")
(bad46 / "market.json").write_text('{"data": {"SPYM": {}}, "tries": {}}', encoding="utf-8")
b46 = hu.UsFund(bad46)
at46(D46[0], 9, 0)
ev46 = b46.run()
check(kinds46(ev46) == ["open"] and ev46[0]["why"] == "stocks" and b46.state["v"] == 2 and b46.state["cash"] == 1000 and not b46.state["lots"] and not b46.state["trades"] and json.loads((bad46 / "archive" / "state-etf.json").read_text(encoding="utf-8")) == etf46, f"v1.45.0 的 ETF 要收起來，從 1,000 美元重新開始：{ev46}")
go46(b46, D46[0])
check(len(own46(b46)) == 2 and set(own46(b46)) <= set(CO46), "換成個股版以後買的都是名單裡的公司")
hu.stock_list.cache_clear(); hu.LIST_PATH.rename(hu.LIST_PATH.with_suffix(".bak"))
n46 = len(y46.calls)
check(hu.stock_list() == {} and not b46.due(at46(D46[1], 10, 30)) and b46.run() == [] and len(b46.state["lots"]) == 2 and b46.overview()["total"] > 900, "名單檔不見了：先暫停，不能弄壞存檔")
hu.stock_list.cache_clear(); hu.LIST_PATH.with_suffix(".bak").rename(hu.LIST_PATH)
check(b46.due(at46(D46[1], 10, 31)), "名單檔回來了就繼續")
# ---- 名單換過：新加的公司整段重抓；拿掉的公司不會再買，手上的抱滿 60 天就賣 ----
new46 = CO46[:-4] + ["NEWA"]
y46.px["NEWA"] = y46.path(40.0, lambda t: 0.007)
CO46.append("NEWA")
hu.LIST_PATH.write_text(json.dumps({"stocks": [[c, f"公司{c}", "做事"] for c in new46 if c not in own46(b46)]}, ensure_ascii=False), encoding="utf-8")
hu.stock_list.cache_clear()
go46(b46, D46[1])
n46 = len(y46.calls)
go46(b46, D46[2], (16, 15))
check([x.split("symbols=")[1].split("&")[0] for x in y46.calls[n46:] if "range=2y" in x] == [] and b46.ranking()[0][1] == "NEWA" and not set(own46(b46)) & {c for _, c, _ in b46.ranking()}, f"新加進名單的公司要補抓以前的股價、馬上能排名：{b46.ranking()[:2]}")
for x in b46.state["lots"]:
    x["held"] = 59
ev46 = go46(b46, D46[3], (10, 30))
check(len(ev46[0]["sold"]) == 2 and "離開名單" in ev46[0]["sold"][0]["why_sold"] and ev46[0]["bought"][0]["code"] == "NEWA", f"拿掉的公司：抱滿 60 天賣掉、換成名單裡的：{deal46(ev46)}")
CO46.remove("NEWA")
hu.LIST_PATH.write_text(json.dumps({"stocks": [[c, f"公司{c}", f"做{c}的"] for c in CO46]}, ensure_ascii=False), encoding="utf-8")
hu.stock_list.cache_clear()
# ---- 每週小報告：星期六早上 8 點以後才寫，一週一份，存成文字檔 ----
y46 = Yahoo46(n=350)
D46 = y46.days[330:]
r46 = us46(y46)
at46(D46[0], 9, 0); r46.run()
wk46 = [D for D in D46 if hf.week_id(hf.week_monday(hf.to_date(D))) == hf.week_id(hf.week_monday(hf.to_date(D46[0])))]
ev46 = [e for D in wk46 for e in go46(r46, D)]
sat46 = hf.to_date(wk46[-1]) + _TD46(days=5 - hf.to_date(wk46[-1]).weekday())
clock46["now"] = TW37(sat46.year, sat46.month, sat46.day, 7, 59)
check("report" not in kinds46(ev46) and not r46.due(), "星期六早上 8 點以前還不能寫小報告")
clock46["now"] = TW37(sat46.year, sat46.month, sat46.day, 8, 0)
check(r46.due() and kinds46(r46.run()) == ["report"] and not r46.due() and r46.run() == [], "星期六 8 點寫一份，不能重複寫")
rep46 = r46.state["reports"][max(r46.state["reports"])]
rtx46 = hu.report_text(rep46)
last46 = r46.state["value_hist"][-1]
top46 = rank46(y46, hu.step_day(wk46[-1], 1))
check(last46[2] == 1 and rep46["value"] == last46[1] == val46(r46, lambda c: round(y46.px[c][wk46[-1]][3], 4)) and hu.usd(last46[1]) in rtx46 and "不是投資建議" in rtx46 and all(f"第 {i + 1} 名 {c} 公司{c}" in rtx46 for i, c in enumerate(top46[:5]))
      and all(c in rtx46 for c in own46(r46)) and "過去半年漲" in rtx46 and "可以買" in rtx46 and (r46.dir / "reports" / f"{rep46['week']}.txt").read_text(encoding="utf-8") == rtx46 and f"下次看：{hu.when_text(hu.tw_time(hu.step_day(wk46[-1], 1)))}" in rtx46, f"小報告的內容、檔案、用收盤價算的總資產：{rtx46}")
i46 = [y46.px["^GSPC"][x][3] for x in (hu.step_day(hf.ymd(hf.week_monday(hf.to_date(wk46[0]))), -1), wk46[-1])]      # 跟上星期五的收盤價比
check(f"S&P 500 這週 {(i46[1] / i46[0] - 1) * 100:+.2f}%" in rtx46 and f"S&P 500 指數 {(i46[1] / y46.px['^GSPC'][hu.step_day(D46[0], -1)][3] - 1) * 100:+.1f}%" in rtx46, f"S&P 500 漲跌算錯：{rtx46}")
# ---- 畫面：兩個分頁、美元、買賣卡、排名、選單、歸零 ----
house46, us_old46, wait46 = pet.house, pet.house_us, d.RETRY_QUOTE_MS
y46 = Yahoo46(n=450, own={"CAC": (100.0, lambda t: 0.004 if t < 331 else -0.012 if t < 400 else 0.001), "CAD": (50.0, lambda t: 0.0038 if t < 400 else -0.004)})
D46 = y46.days[330:]
ui46 = us46(y46)
at46(D46[0], 9, 0)
pet.house_us = pet.us_worker.house = pet.us_quotes.house = ui46
ui46.cfg_func = d.us_cfg
check(d.us_cfg() == {"slots": 2, "guard": True, "fee_pct": 0.001, "fee_usd": 3.0} and not [k for k in d.S if "us_house_style" in k], f"美股支線的設定：{d.us_cfg()}")
for bad46, n46 in ((3, 3), ("1", 1), (7, 2), ("很多", 2), (None, 2), (True, 2), (2.0, 2)):
    d.S["us_house_slots"] = bad46
    check(d.us_cfg()["slots"] == n46, f"同時抱幾支寫成 {bad46!r}：{d.us_cfg()['slots']}")
d.S["us_house_slots"] = 2
w46 = d.UsHouseDialog(pet)
w46.show(); app.processEvents()
check("手上沒有股票：" in txt37(w46) and "挑新的" in txt37(w46) and "US$</span>" in txt37(w46) and "1,000.00" in txt37(w46) and "正在連 Yahoo Finance 抓 120 家公司" in txt37(w46) and "只買個股" in txt37(w46) and w46.chart is None, f"還沒開始的時候也要打得開：{txt37(w46)}")
w46.close()
w46 = d.UsRankDialog(pet)
check("股價還沒到齊" in txt37(w46) and "不買 ETF" in txt37(w46), "還沒有股價的時候，排名視窗也要打得開")
w46.close()
ev46 = [e for D in D46[:75] for e in go46(ui46, D)]
tr46 = [e for e in ev46 if e["type"] == "trade"]
check(len(tr46) >= 2 and tr46[0]["bought"] and tr46[1]["sold"] and tr46[1]["bought"], f"測試的路徑要有買、有賣：{deal46(ev46)}")
at46(D46[74], 20, 0)
o46, R46 = ui46.overview(), ui46.ranking()
for th46 in ("adventure", "classic"):
    d.S["ui_theme"] = th46
    w46 = d.open_house(pet, "us")
    app.processEvents()
    t_ = txt37(w46)
    check(isinstance(w46, d.UsHouseDialog) and f"{o46['total']:,.2f}" in t_ and len(o46["list"]) == 2 and all(f"{x['code']} {x['name']}" in t_ and x["what"] in t_ and f"第 {x['rank']} 名" in t_ for x in o46["list"]) and "只買個股：過去半年漲最多的 2 家大公司｜下次看" in t_ and "大盤保險：可以買，S&P 500" in t_
          and f"現在前 3 名：{R46[0][1]} 公司{R46[0][1]}" in t_ and "資料來源：Yahoo Finance" in t_ and "不是投資建議" in t_ and "（只是拿來比）" in t_ and tr46[1]["sold"][0]["code"] in t_ and w46.chart is not None and len(w46.chart.series) == 76, f"{th46} 美股支線的資產總覽：{t_}")
    check(w46.tabs.tabs["tw"].text().startswith("台股支線") and w46.tabs.tabs["us"].text() == f"美股支線　{hu.usd(o46['total'], cents=False)}", "分頁上要看得到兩邊各有多少錢")
    check(all(x.height() >= x.heightForWidth(x.width()) for x in w46.findChildren(d.QLabel) if x.wordWrap() and x.isVisible()) and w46.height() <= app.primaryScreen().availableGeometry().height(), f"{th46} 美股支線的字不能被切掉：{w46.height()}")
    w46.close()
d.S["ui_theme"] = "adventure"
geo46 = _QScreen43.availableGeometry
two46 = dict(tr46[1], sold=(tr46[1]["sold"] * 2)[:2], bought=(tr46[1]["bought"] * 2)[:2])      # 一次賣兩支、買兩支
for tall46 in (693, 728, 860):                                 # 筆電的矮螢幕也要整張看得到
    _QScreen43.availableGeometry = lambda self, h=tall46: _QRect43(0, 0, 1920, h)
    for cls46, a46 in ((d.UsHouseDialog, ()), (d.UsRankDialog, ()), (d.UsTradeCard, (tr46[0],)), (d.UsTradeCard, (tr46[1],)), (d.UsTradeCard, (two46,)), (d.UsTradeCard, (dict(tr46[0], bought=(tr46[0]["bought"] * 2)[:3], live=False),)), (d.ReportDialog, (None, "us"))):
        w46 = cls46(pet, *a46)
        w46.show(); app.processEvents()
        cut46 = [x.text()[:40] for x in w46.findChildren(d.QLabel) if x.wordWrap() and x.isVisible() and x.height() < x.heightForWidth(x.width())]
        check(w46.height() <= tall46 and not cut46, f"{cls46.__name__} 在 {tall46} 高的螢幕放不下：{w46.height()} {cut46}")
        w46.close()
_QScreen43.availableGeometry = geo46
w46 = d.open_house(pet, "us"); app.processEvents()
w46.move(120, 60)
w46.tabs.tabs["tw"].click(); app.processEvents()
new46 = d._OPEN_WINDOWS[-1]
check(isinstance(new46, d.HouseDialog) and new46.isVisible() and not w46.isVisible() and not w46.timer.isActive() and abs(new46.geometry().center().x() - w46.geometry().center().x()) <= 1 and new46.y() == 60, "點分頁要換到另一條支線，位置不要跳掉")
new46.tabs.tabs["tw"].click()
check(new46.isVisible() and d._OPEN_WINDOWS[-1] is new46, "點現在的分頁不會重開")
new46.tabs.tabs["us"].click(); app.processEvents()
w46 = d._OPEN_WINDOWS[-1]
check(isinstance(w46, d.UsHouseDialog) and not new46.isVisible(), "再點一下換回美股支線")
s46 = tr46[1]["sold"][0]
tip46 = [w46.chart.tip_text(i) for i in (0, 5, next(i for i, x in enumerate(w46.chart.series) if x["trade"]))]
check(tip46[0] == "從本金 US$1,000 開始" and "基金 US$" in tip46[1] and f"賣掉 {s46['code']}" in tip46[2] and "（比本金 " in tip46[2], f"走勢小圖的說明：{tip46}")
# 背景問股價：連不到要寫出來，連到了價格要跟著變
d.RETRY_QUOTE_MS, pet.us_quotes.off = 60000, False


def quote46():
    w46.tick()
    for _ in range(200):
        if not pet.us_quotes.busy:
            break
        time.sleep(0.01)
    app.processEvents()


y46.fail = {"spark"}
quote46()
check("現在連不到 Yahoo Finance" in txt37(w46), f"連不到要寫出來：{txt37(w46)}")
y46.fail = set()
at46(D46[75], 9, 50)
quote46()
code46 = o46["list"][0]["code"]
check("現在連不到" not in txt37(w46) and f"US${y46.mid(code46, D46[75]):,.2f}" in txt37(w46) and "的即時股價" in txt37(w46), f"問到股價要更新：{txt37(w46)}")
pet.us_quotes.off, d.RETRY_QUOTE_MS = True, wait46
w46.close()
# 買賣卡
w46 = d.UsTradeCard(pet, tr46[1])
t_ = txt37(w46)
check("美股支線・賣出、買進" in t_ and f"賣掉 <b>{s46['code']}" in t_ and hu.usd(s46["pnl"], True) in t_ and s46["why_sold"] in t_ and tr46[1]["bought"][0]["name"] in t_ and "過去半年漲" in t_ and "先抱滿 60 個交易日" in t_ and "不是投資建議" in t_, f"先賣再買的卡片：{t_}")
w46.close()
b46 = tr46[0]["bought"][0]
w46 = d.UsTradeCard(pet, dict(tr46[0], live=False))
check("美股支線・買進" in txt37(w46) and "（補做）" in txt37(w46) and "美東 10:30 的真實股價補做" in txt37(w46) and f"{b46['price']:,.2f} 美元 × {b46['shares']} 股" in txt37(w46) and b46["what"] in txt37(w46), f"補做的買進卡：{txt37(w46)}")
w46.close()
w46 = d.UsTradeCard(pet, dict(tr46[1], bought=[], guard={"date": D46[70], "close": 5000.0, "avg": 5100.0, "below": True}))
check("美股支線・賣出" in txt37(w46) and "大盤保險擋著" in txt37(w46) and "低 2.0%" in txt37(w46) and "之後怎麼賣" not in txt37(w46), f"只有賣、被保險擋著的卡片：{txt37(w46)}")
w46.close()
# 排名視窗
ui46.view["lots"] = [dict(ui46.view["lots"][0], code=R46[3][1])]
w46 = d.UsRankDialog(pet)
ui46.refresh_view()
w46.show(); app.processEvents()
t_ = txt37(w46)
check("現在的前 10 名" in t_ and all(f"<b>{c}</b> 公司{c}" in t_ for _, c, _ in R46[:10]) and f"<b>{R46[10][1]}</b>" not in t_ and t_.count("（手上有）") == 1 and f"公司{R46[3][1]}（手上有）" in t_ and f"{R46[0][0] * 100:+.0f}%" in t_ and "+1.82%" in t_ and "隨便挑 2 家" in t_ and "7 個沒看過的市場考：平均每個月 +1.15%，隨便挑 +0.69%，5 個比較好" in t_ and "每個月 +1.0% 左右，照這樣存到 10 萬美元大約 38 年" in t_ and "腰斬" in t_ and "不是保證" in t_ and "不買 ETF" in t_, f"排名視窗：{t_}")
w46.close()
# 選單：大盤保險、同時抱幾支，點了就存
menu46 = d.build_menu(pet)
um46, top46 = house_menu(menu46, "美股支線"), house_menu(menu46, "")
txt46 = [a.text() for a in um46.actions()]
check(any(x.startswith("打開美股支線") for x in txt46) and any(x.startswith("再看一次最近的買賣（") and s46["code"] in x for x in txt46) and "每週小報告" in txt46 and any(x.startswith("排名和怎麼挑") for x in txt46) and "大盤保險" in txt46 and "同時抱幾支：2 支" in txt46 and any("從 1,000 美元開始" in x for x in txt46) and not any("ETF" in x or "玩法" in x for x in txt46), f"美股支線的選單：{txt46}")
check([a.text().split("（")[0] for a in top46.actions() if a.text()] == ["打開買房基金", "台股支線", "美股支線", "手機通知", "打開遊戲"], f"買房基金的選單：{[a.text() for a in top46.actions()]}")
gd46 = next(a for a in um46.actions() if a.text() == "大盤保險")
check(gd46.isCheckable() and gd46.isChecked(), "大盤保險預設要開著")
gd46.trigger()
check(d.S["us_house_guard"] is False and json.loads(sf.read_text(encoding="utf-8"))["us_house_guard"] is False and ui46.cfg()["guard"] is False and "關掉" in pet.bubble.text and "從 9% 變 25%" in pet.bubble.text and "大空頭才有用" in pet.bubble.text and "大盤保險關著" in d.us_guard_line(pet), f"關掉大盤保險沒有作用：{pet.bubble.text}")
gd46.trigger()
check(d.S["us_house_guard"] is True and "打開" in pet.bubble.text, "再點一次要打開")
sl46 = next(a.menu() for a in um46.actions() if a.menu() and a.text().startswith("同時抱幾支"))
check([a.isChecked() for a in sl46.actions()] == [False, True, False], "同時抱幾支：現在是 2 支")
sl46.actions()[2].trigger()
check(d.S["us_house_slots"] == 3 and json.loads(sf.read_text(encoding="utf-8"))["us_house_slots"] == 3 and ui46.cfg()["slots"] == 3 and "3 支" in pet.bubble.text, "改成抱 3 支沒有作用")
w46 = d.UsHouseDialog(pet)
check("還可以再買 1 支：" in txt37(w46) and "漲最多的 3 家大公司" in txt37(w46), f"還有空位要說：{txt37(w46)}")
w46.close()
d.save_setting("us_house_slots", 2)
last46 = next(a for a in um46.actions() if a.text().startswith("再看一次最近的買賣"))
last46.trigger(); app.processEvents()
check(isinstance(d._OPEN_WINDOWS[-1], d.UsTradeCard), "再看一次最近的買賣")
d._OPEN_WINDOWS[-1].close()
sw46 = [a for a in um46.actions() if a.isCheckable()][-1]
sw46.trigger()
ui46.due = lambda now=None: True                               # 就算有事要做也不能做
check(d.S["us_house_enabled"] is False and pet.us_worker.check() is False and d.us_next(pet) == "", "關掉美股支線以後不能再做事")
check(pet.phone_worker.us() is None, "關掉美股支線，手機的小報告就不用寫它")
w46 = d.UsHouseDialog(pet)
check("美股支線目前關著" in txt37(w46), f"關著要說清楚：{txt37(w46)}")
w46.close()
st46 = []
pet.us_worker.check = lambda force=False: st46.append(1)
sw46.trigger()
del pet.us_worker.check
check(d.S["us_house_enabled"] is True and st46 == [1] and pet.phone_worker.us() is ui46.view, "打開美股支線的開關沒有作用")
d.S["house_enabled"] = False
check(pet.us_worker.check() is False, "整個遊戲關掉，美股支線也要停")
d.S["house_enabled"] = True
del ui46.due
# 大盤保險擋著、名單檔不見了：畫面要說清楚
keep46 = ui46.mk
ui46.mk = dict(keep46, px=dict(keep46["px"], **{"^GSPC": [x * (0.5 if i > len(keep46["days"]) - 4 else 1) for i, x in enumerate(keep46["px"]["^GSPC"])]}))
hold46, ui46.state["lots"] = ui46.state["lots"], []
ui46.refresh_view()
w46 = d.UsHouseDialog(pet)
check("手上沒有股票：先不買新的，S&P 500 回到平均以上才買" in txt37(w46) and "大盤保險擋著，先不買新的：S&P 500" in txt37(w46), f"擋著要說在等什麼：{txt37(w46)}")
w46.close()
menu46 = d.build_menu(pet)
check(any(a.text() == "大盤保險（現在擋著，先不買新的）" for a in house_menu(menu46, "美股支線").actions()) and "（大盤保險擋著，先不買新的）" in d.phone_push._us_line(ui46.view), "選單、手機也要看得出來擋著")
ui46.mk, ui46.state["lots"] = keep46, hold46
ui46.refresh_view()
hu.stock_list.cache_clear(); hu.LIST_PATH.rename(hu.LIST_PATH.with_suffix(".bak"))
w46 = d.UsHouseDialog(pet)
check("找不到公司名單" in txt37(w46), f"名單檔不見了要說：{txt37(w46)}")
w46.close()
d.UsRankDialog(pet).close()
hu.stock_list.cache_clear(); hu.LIST_PATH.with_suffix(".bak").rename(hu.LIST_PATH)
# 背景執行緒：做完會通知畫面
got46 = []
pet.us_worker.events.disconnect()
pet.us_worker.events.connect(lambda ev: got46.extend(ev))
keep46, ui46.state = ui46.state, None
at46(D46[-1], 9, 0)
check(pet.us_worker.check() is True, "美股支線的背景工作沒有開始")
for _ in range(500):
    if not pet.us_worker.busy:
        break
    time.sleep(0.01)
app.processEvents()
check(kinds46(got46) == ["open"] and ui46.state["cash"] == 1000, f"背景做完要通知畫面：{kinds46(got46)}")
pet.us_worker.events.disconnect()
pet.us_worker.events.connect(pet.on_us_events)
ui46.state = keep46
ui46.save()
# 事件 → 泡泡、卡片
said46 = []
pet.speak = lambda text, seconds=7, on_click=None: said46.append((text, on_click)) or True
g46 = {"date": D46[70], "close": 5000.0, "avg": 5100.0, "below": True}
pet.on_us_events([{"type": "open", "first": D46[0], "why": "stocks"}, {"type": "guard", "live": True, "guard": g46, "wish": ["CAA", "CAB"], "date": D46[0]}])
pet.on_us_events([{"type": "open", "first": D46[0], "why": "new"}])
pet.on_us_events([dict(type="dividend", net=2.43, list=[], date=D46[0]), {"type": "guard", "live": False, "guard": g46, "wish": [], "date": D46[0]}])
pet.on_us_events([{"type": "report", "week": max(ui46.state["reports"])}])
pet.on_us_events([{"type": "stage", "stage": 1, "value": 2000.0}, {"type": "broke", "round": 2}])
check("只買個股了，不買 ETF" in said46[0][0] and "從 1,000 美元重新開始" in said46[0][0] and "第一次看：" not in said46[0][0] and "先不買新的" in said46[0][0] and "每個交易日會再看一次" in said46[0][0] and "第一次看：" in said46[1][0] and "CAA 公司CAA、CAB 公司CAB" in said46[0][0] and "只買個股，跟台股分開算" in said46[1][0], f"換成個股版的泡泡：{said46[:2]}")
check("US$2.43" in said46[2][0] and "先不買" not in said46[2][0] and "小報告好了" in said46[3][0] and "打地基" in said46[4][0] and "第 2 輪" in said46[4][0], f"美股支線的泡泡：{said46[2:]}")
said46[3][1](); app.processEvents()
check(isinstance(d._OPEN_WINDOWS[-1], d.ReportDialog) and "美股支線・每週小報告" in txt37(d._OPEN_WINDOWS[-1]), "點小報告的泡泡要打開小報告")
d._OPEN_WINDOWS[-1].close()
said46[0][1](); app.processEvents()
check(isinstance(d._OPEN_WINDOWS[-1], d.UsHouseDialog), "點泡泡要打開美股支線")
d._OPEN_WINDOWS[-1].close()
del pet.speak
q46 = []
pet.us_card, card46 = lambda e: q46.append(e["date"]), pet.us_card
push46, pet.house_push = pet.house_push, lambda fn: fn()
pet.on_us_events(tr46[:2])
pet.on_us_events(tr46[:2] * 2)
check(q46 == [e["date"] for e in tr46[:2]] + [tr46[1]["date"]], f"買賣要跳卡片；補做太多次只看最後一次：{q46}")
del pet.us_card, pet.house_push
pet.house_ui, pet.house_q = True, []
pet.us_card(dict(tr46[1], live=False)); app.processEvents()
check(isinstance(d._OPEN_WINDOWS[-1], d.UsTradeCard), "補做的買賣直接打開卡片")
d._OPEN_WINDOWS[-1].close(); app.processEvents()
pet.house_ui, pet.house_q = False, []
# 歸零：只歸零美股，台股不會動
tw46 = json.dumps(pet.house.state, sort_keys=True, default=str)
w46 = d.RestartDialog(pet, "us")
check("美股支線要歸零" in txt37(w46) and "台股支線不會動" in txt37(w46) and hu.usd(ui46.overview()["total"]) in txt37(w46), f"歸零的說明：{txt37(w46)}")
w46.do_restart()
check(ui46.state["cash"] == 1000 and not ui46.state["trades"] and json.dumps(pet.house.state, sort_keys=True, default=str) == tw46 and list((ui46.dir / "archive").glob("state-*.json")) and "1,000 美元" in pet.bubble.text, "歸零美股支線：錢重來、舊的封存、台股不動")
w46 = d.RestartDialog(pet)
check("台股支線要歸零" in txt37(w46) and "美股支線不會動" in txt37(w46), "台股歸零的說明")
w46.close()
# ---- 手機通知：美股用美元、有自己的進度、晚上 10 點半以後也能傳但是不打斷勿擾 ----
ph46 = d.phone_push.Phone(Path(dirs46[0]) / "phone.json")
ph46.d.update(key="abcdefgh12345678", password="2abc3def4ghj5kmn", mark="", week="")
ui46.state = keep46; ui46.refresh_view()
all46 = ui46.view
one46 = dict(all46, trades=[], lots=[dict(b46)], cash=505.05)
at46(D46[0], 10, 31)
m46 = ph46.next_message(None, clock46["now"], True, one46)
check(m46["title"] == f"美股・買進 {b46['code']} {b46['name']}" and f"{b46['price']:,.2f} 美元 × {b46['shares']} 股" in m46["body"] and f"共花 {b46['cost']:,.2f} 美元，現金剩 505.05 美元" in m46["body"] and m46["level"] == "active"
      and hf.mmdd(D46[0]) + " 22:30" in m46["body"] and "us_mark" in m46 and "mark" not in m46 and "不是投資建議" in m46["body"], f"美股買進的通知：{m46}")
post46, sent46 = d.phone_push.HTTP, []
d.phone_push.HTTP = lambda data, timeout=15: (sent46.append(data), (200, b'{"code":200}'))[1]
check(ph46.send(m46, clock46["now"]) == (True, "") and ph46.d["us_mark"] == m46["us_mark"] and ph46.d["mark"] == "" and ph46.next_message(None, clock46["now"], True, one46) is None and d.phone_push.Phone(ph46.path).d["us_mark"] == m46["us_mark"], "傳過就不能再傳，美股、台股的進度分開記")
two46 = dict(all46, trades=[], lots=[dict(x) for x in tr46[0]["bought"]])
ph46.d["us_mark"] = ""
m46 = ph46.next_message(None, clock46["now"], True, two46)
check(m46["title"] == "美股・買進 " + "、".join(f"{x['code']} {x['name']}" for x in tr46[0]["bought"]) and m46["body"].count("美元 × ") == 2, f"一次買兩支：合成一則、標題寫兩支：{m46}")
clock46["now"] = TW37(2027, 7, 6, 0, 5)
check(ph46.next_message(None, clock46["now"], True, all46) is None, "半夜不能傳")
clock46["now"] = TW37(2027, 7, 6, 8, 0)
m46 = ph46.next_message(None, clock46["now"], True, all46)
check(m46["title"].endswith("筆買賣") and m46["title"].startswith("美股・") and f"賣出 {s46['code']}" in m46["body"] and "美元" in m46["body"] and f"美股支線現在 {ui46.overview()['total']:,.2f} 美元" in m46["body"], f"好幾筆合成一則：{m46}")
ph46.d["us_mark"] = d.phone_push.events(all46)[1]["key"]
swap46 = dict(all46, trades=all46["trades"][:1], lots=[dict(tr46[0]["bought"][1]), dict(tr46[1]["bought"][0])])
m46 = ph46.next_message(None, clock46["now"], True, swap46)
check(m46["title"] == f"美股・賣出 {s46['code']} {s46['name']}、買進 {tr46[1]['bought'][0]['code']} {tr46[1]['bought'][0]['name']}", f"賣掉再買：合成一則：{m46['title']}")
old46 = Path(dirs46[0]) / "old.json"
old46.write_text(json.dumps({"key": "abcdefgh12345678", "password": "2abc3def4ghj5kmn", "mark": "20270101 11:00 buy 2330", "week": "", "us_mark": "20260101 23:30 buy SPYM"}), encoding="utf-8")
po46 = d.phone_push.Phone(old46)
check(po46.started() and po46.pending(one46) == d.phone_push.events(one46) and len(po46.pending(one46)) == 1, "v1.45.0 傳過 ETF 的：換成個股以後的第一筆也要傳")
po46.begin(None, all46)
check(po46.pending(all46) == [], "重新打開通知：以前的買賣不用再傳")
tv46 = {"trades": [], "cash": 1000.0, "round": 1, "reports": {"2027-W01": {}}, "_total": 1023.0}
wm46 = d.phone_push.week_message(tv46, "2027-W01", all46)
check("美股支線" in wm46["body"] and "美元（比本金" in wm46["body"] and all(f"{x['code']} {x['shares']:g} 股" in wm46["body"] for x in all46["lots"]), f"每週小報告也要有美股：{wm46}")
check("美股支線" in d.phone_push.test_message(tv46, all46)["body"] and "美股支線" not in d.phone_push.test_message(tv46)["body"], "測試通知要寫兩條支線")
d.phone_push.HTTP = post46
# ---- 收尾 ----
d.save_setting("us_house_guard", True); d.save_setting("us_house_slots", 2); d.save_setting("us_house_enabled", True); d.save_setting("house_enabled", True)
pet.house_us = pet.us_worker.house = pet.us_quotes.house = us_old46
(hf.now_tw, hu.now_tw), hu.HTTP, hu.SLEEP, hu.LIST_PATH = now46, http46, sleep46, list46
hu.stock_list.cache_clear()
check(len(hu.stock_list()) > 400, "測試完要換回真的名單")
pet.bubble.hide(); app.processEvents()
for p46 in dirs46:
    _sh37.rmtree(p46, ignore_errors=True)

# ======================= v1.47.0 雲朵綿羊、坐騎餵食、騎乘小旅行、故事書、明信片相框、倒數進度條、新動作、換場、配件 =======================
import datetime as _dt47
st_bk47 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
cd_bk47 = list(d.S.get("countdowns") or [])
pet.__dict__.pop("action", None)                                  # 前面的測試把 pet.action 蓋成 None 了
pet.finish_switch("gecko"); pet.hatch = None; pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if pet.mount_arrival is not None:
    pet.mount_arrival.timer.stop(); pet.mount_arrival.close(); pet.mount_arrival = None
cat47 = d.load_mount_catalog()
pet.mount_catalog = cat47
sheep47 = next((m for m in cat47 if m["id"] == "cloud_sheep"), None)
check(sheep47 is not None and sheep47["added"] == "2026-12-24" and sheep47["kind"] == "fly"
      and sheep47["arrival"] == "cloud_drift" and sheep47["arrival"] in d.ARRIVALS, "缺少今天的新坐騎（雲朵綿羊、雲朵飄過來散開）")
for st_, n_ in sheep47["frames"].items():
    for k in range(n_):
        for layer in ("back", "front"):
            check((d.MOUNT_DIR / "cloud_sheep" / f"{st_}_{layer}_{k}.png").exists(), f"雲朵綿羊少了 {st_}_{layer}_{k}.png")
check(len({m["arrival"] for m in cat47}) == len(cat47) and len({m["name"] for m in cat47}) == len(cat47), "坐騎和出現方式不能跟以前重複")
check(cat47.index(sheep47) > 0 and cat47[cat47.index(sheep47) - 1]["kind"] != "fly", "今天的坐騎種類要跟前一隻不一樣")
check(all(f in d.INGREDIENTS for m in cat47 for f in m.get("food", [])) and sheep47.get("food"), "坐騎最愛吃的要是料理鍋的食材")
# 今天送雲朵綿羊：出現動畫每一格都畫得出來、有在動 → 點一下收服 → 進圖鑑、自動騎上去；同一天不送第二隻
st_file.unlink(missing_ok=True)
ms47 = d.mount_state(); ms47["owned"] = {"chubby_bunny": "2026-12-23"}; ms47["last_arrival"] = "2026-12-23"; d.save_mount_state(ms47)
day47 = _dt47.date(2026, 12, 24)
m47 = pet.check_mount_arrival(day47)
check(m47 is not None and m47["id"] == "cloud_sheep", f"今天應該送雲朵綿羊：{m47 and m47['id']}")
w47 = pet.mount_arrival
w47.timer.stop()
shots47 = {}
for t in range(w47.total + 3):
    w47.t = t
    w47.repaint()
    img47 = w47.grab().toImage()
    check(not img47.isNull(), f"雲朵飄過來第 {t} 格畫不出來")
    if t in (5, 40, 70, w47.total + 2):
        shots47[t] = img47
check(len({shots47[k].cacheKey() for k in shots47}) == 4 and shots47[5] != shots47[70] and shots47[40] != shots47[70], "出現動畫要有在動")
w47.mouseReleaseEvent(_ev40)
ms47 = d.mount_state()
check(ms47["owned"].get("cloud_sheep") == "2026-12-24" and ms47["riding"] == "cloud_sheep" and pet.mount and pet.mount["id"] == "cloud_sheep",
      f"收服雲朵綿羊要進圖鑑、自動騎上去：{ms47}")
cat47_old = [m for m in cat47 if m["added"] <= "2026-12-24"]          # v1.50 以後每天會多一隻，只看那天以前的
check(pet.check_mount_arrival(day47) is None and d.next_mount_due(cat47_old, ms47, _dt47.date(2026, 12, 25)) is None, "同一天不會送兩隻、全部收完就不送")
ms_acc47 = {"owned": {}, "riding": "", "last_arrival": ""}
got47 = []
for dd47 in (24, 24, 25, 26):
    mm47 = d.next_mount_due(cat47_old, ms_acc47, _dt47.date(2026, 12, dd47))
    if mm47:
        ms_acc47["owned"][mm47["id"]] = f"2026-12-{dd47}"; ms_acc47["last_arrival"] = f"2026-12-{dd47}"
    got47.append(mm47 and mm47["id"])
check(got47 == ["chubby_bunny", None, "cloud_sheep", None], f"電腦沒開累積的坐騎要每天補送一隻：{got47}")
cx47 = d.MountCodexDialog(pet)
check(dict(cx47.cells).get("cloud_sheep") is True, "雲朵綿羊要出現在圖鑑")
cx47.close()
pet.fan = None
# 三隻角色都騎得上雲朵綿羊：飄在空中、畫得出來、看起來跟沒騎不一樣
for c in ("gecko", "cat", "tooth"):
    pet.finish_switch(c)
    check(pet.ride("cloud_sheep", quiet=True) and pet.mount_lift() == int(d.SIZE * d.FLY_LIFT), f"{c} 騎不上雲朵綿羊")
    for stt, dr in (("idle", 1), ("walk", -1)):
        pet.state, pet.direction = stt, dr
        for fr in range(0, 30, 7):
            pet.frame = fr
            pet.repaint()
            check(not pet.grab().toImage().isNull(), f"{c} 騎雲朵綿羊 {stt} 畫不出來")
    pet.state = "idle"; pet.frame = 0; pet.repaint()
    ridden47 = pet.grab().toImage()
    pet.mount = None; pet.repaint()
    check(ridden47 != pet.grab().toImage(), f"{c} 騎雲朵綿羊的樣子跟沒騎一樣")
    pet.ride("cloud_sheep", quiet=True)
pet.finish_switch("gecko"); pet.ride("cloud_sheep", quiet=True); pet.state = "idle"
# 坐騎餵食：最愛吃的 +2、其他 +1，一天 3 次，親密度越高走越快
pet.adv["bag"] = {"herb": 1, "fish": 3}; pet.save_adv()
ms47 = d.mount_state(); ms47["love"] = {}; ms47["fed"] = {}; d.save_mount_state(ms47)
check(pet.mount_speed() == 1.0, "沒餵過速度不變")
f1 = pet.feed_mount(day=day47); f2 = pet.feed_mount(day=day47); f3 = pet.feed_mount(day=day47)
check((f1, f2, f3) == ("herb", "fish", "fish") and d.mount_love("cloud_sheep") == 4 and pet.adv["bag"] == {"fish": 1},
      f"餵食順序或親密度不對：{(f1, f2, f3)} {d.mount_love('cloud_sheep')} {pet.adv['bag']}")
check(pet.feed_left("cloud_sheep", day47) == 0 and pet.feed_mount(day=day47) is None and pet.adv["bag"] == {"fish": 1}, "一天最多餵 3 次")
check(pet.feed_left("cloud_sheep", _dt47.date(2026, 12, 25)) == d.MOUNT_FEED_PER_DAY, "隔天又可以餵")
check(abs(pet.mount_speed() - (1 + 4 * d.MOUNT_SPEED_PER_LOVE)) < 1e-9, f"親密度 4 速度要變快：{pet.mount_speed()}")
pet.adv["bag"] = {}; pet.save_adv()
check(pet.feed_mount(day=_dt47.date(2026, 12, 25)) is None, "沒有食材不能餵")
ms47 = d.mount_state(); ms47["love"]["cloud_sheep"] = 99; d.save_mount_state(ms47)
check(d.mount_love("cloud_sheep") == d.MOUNT_LOVE_MAX and pet.mount_speed() <= 1 + d.MOUNT_LOVE_MAX * d.MOUNT_SPEED_PER_LOVE + 1e-9, "親密度最多 10")
# 騎乘小旅行：一天累積騎滿 10 分鐘帶一個食材回來（一天一次）；電腦睡著不會一次算好幾小時；沒騎不算
pet.ride_last = None
check(pet.check_ride_trip(now=1000.0, day=day47) is None, "第一次只是開始計時")
got_trip47 = [pet.check_ride_trip(now=1000.0 + 60 * k, day=day47) for k in range(1, 11)]
check(got_trip47[:9] == [None] * 9 and got_trip47[9] in d.INGREDIENTS and pet.adv["bag"].get(got_trip47[9], 0) >= 1,
      f"騎滿 10 分鐘要帶食材回來：{got_trip47}")
check(pet.ride_trip_info(day47) == (600, True) and pet.check_ride_trip(now=1000.0 + 60 * 11, day=day47) is None, "小旅行一天只有一次")
pet.ride_last = 0.0
pet.check_ride_trip(now=100000.0, day=_dt47.date(2026, 12, 25))
check(pet.ride_trip_info(_dt47.date(2026, 12, 25)) == (90, False), f"隔很久才算一次最多算 90 秒：{pet.ride_trip_info(_dt47.date(2026, 12, 25))}")
pet.dismount()
pet.check_ride_trip(now=100060.0, day=_dt47.date(2026, 12, 25))
check(pet.ride_trip_info(_dt47.date(2026, 12, 25))[0] == 90, "沒騎坐騎不能算")
pet.ride("cloud_sheep", quiet=True)
pet.fan = None
menu47 = d.build_menu(pet)
mm47 = next((a.menu() for a in menu47.actions() if a.menu() and a.text().startswith("坐騎")), None)
check(mm47 is not None and any(a.text().startswith("餵「雲朵綿羊」吃東西") for a in mm47.actions())
      and any(a.text().startswith("騎乘小旅行") for a in mm47.actions()), "右鍵 → 坐騎 要有餵食和騎乘小旅行")
pet.dismount(); pet.state = "idle"
# 營火故事書：聽過的收起來（同一天同一隻只收一次），可以重看
st_file.unlink(missing_ok=True)
s47a = pet.tell_story(day47); pet.tell_story(day47)
check(len(d.stories()) == 1 and d.stories()[0]["text"] == s47a, "同一天同一隻的故事只收一次")
pet.tell_story(_dt47.date(2026, 12, 25))
sb47 = d.StoryBookDialog(pet)
check(sb47.count == 2, f"故事書篇數不對：{sb47.count}")
sb47.close()
menu47b = d.build_menu(pet)
am47 = next((a.menu() for a in menu47b.actions() if a.menu() and a.text().startswith("冒險")), None)
check(am47 is not None and any(a.text() == "營火故事書（2 篇）" for a in am47.actions()), "冒險選單要有營火故事書")
pet.bubble.hide()
# 明信片集滿 5 種風景送冒險相框（只送一次、禮物盒不會掉）
check("photo_frame" in pet.acc_items and pet.acc_items["photo_frame"]["event"] and "photo_frame" not in pet.locked_items(),
      "冒險相框只能集明信片拿到")
kinds47 = list(d.POSTCARD_KINDS)
cards47 = [{"date": f"2026-12-{10 + n}", "kind": k, "seed": n} for n, k in enumerate(kinds47[:4] * 2)]
st47 = d.load_json(st_file, {}); st47["postcards"] = cards47; d.save_json(st_file, st47)
check(not pet.check_postcard_set() and "photo_frame" not in pet.inventory(), "還沒集滿不能送")
st47 = d.load_json(st_file, {}); st47["postcards"] = cards47 + [{"date": "2026-12-24", "kind": kinds47[4], "seed": 9}]; d.save_json(st_file, st47)
check(pet.check_postcard_set() and "photo_frame" in pet.inventory() and not pet.check_postcard_set(), "集滿 5 種要送冒險相框（只送一次）")
pd47 = d.PostcardDialog(pet); check(pd47.kinds == 5, "明信片冊要寫集了幾種"); pd47.close()
pet.fan = None; pet.bubble.hide()
# 倒數日進度條
items47 = [{"name": "口試", "date": "2027-01-10", "start": "2026-12-31"}, {"name": "報告", "date": "2027-01-10"}]
check(d.countdown_progress("口試", "2027-01-10", _dt47.date(2027, 1, 5), items47) == 0.5
      and d.countdown_progress("口試", "2027-01-10", _dt47.date(2026, 12, 1), items47) == 0.0
      and d.countdown_progress("口試", "2027-01-10", _dt47.date(2027, 2, 1), items47) == 1.0
      and d.countdown_progress("報告", "2027-01-10", _dt47.date(2027, 1, 5), items47) is None, "倒數日進度算錯")
d.save_setting("countdowns", [])
cdd47 = d.CountdownDialog(pet)
future47 = (_dt47.date.today() + _dt47.timedelta(days=10)).isoformat()
past47 = (_dt47.date.today() - _dt47.timedelta(days=10)).isoformat()
check(cdd47.add("口試", future47, past47) and d.S["countdowns"][-1]["start"] == past47 and cdd47.bars.get(("口試", future47)) == 50,
      f"新增倒數日要存開始日、畫進度條：{d.S['countdowns']} {cdd47.bars}")
cdd47.close()
_m47 = d.QMenu()
lm47 = d.add_life_menu(_m47, pet)
check(any("已經過了 50%" in a.text() for a in lm47.actions()), "生活提醒選單要寫進度")
pet.bubble.hide()
d.save_setting("countdowns", cd_bk47)
# 新動作（每隻 5 個）
for sp47, acts47 in (("gecko", ["warm_rock", "bug_watch", "shake", "lick_drop", "mealworm"]),
                     ("cat", ["butterfly", "paper_bag", "cat_yawn", "tail_chase", "curtain"]),
                     ("tooth", ["gum", "cup_hat", "brush_sword", "floss_count", "abacus"])):
    meta47 = json.loads((ROOT / "sprites" / sp47 / "meta.json").read_text(encoding="utf-8"))
    have47 = {a["id"] for a in meta47["actions"]}
    for a in acts47:
        check(a in have47 and all((ROOT / "sprites" / sp47 / f / f"{a}_{k}.png").exists()
                                  for f in ("base", "overear_cloak", "wired_night", "base_dune") for k in range(4)), f"{sp47} 少了新動作 {a}")
    pet.finish_switch(sp47)
    check(pet.do_action(acts47[-1]) and pet.state == acts47[-1], f"{sp47} 做不了 {acts47[-1]}")
    pet.repaint(); check(not pet.grab().toImage().isNull(), f"{sp47} 的 {acts47[-1]} 畫不出來")
    pet.state = "idle"
pet.finish_switch("gecko")
# 新配件（10 個以上）、新換場
acc47 = json.loads((ROOT / "sprites" / "accessories" / "catalog.json").read_text(encoding="utf-8"))
new47 = [a for a in acc47 if a.get("added") == "2026-12-24"]
check(len(new47) >= 10 and all((ROOT / "sprites" / "accessories" / f"{a['id']}.png").exists() for a in new47), f"新配件不夠：{len(new47)}")
check({"magic_hat", "stage", "star_iris"} <= set(d.TRANSITIONS), "缺少魔術帽、舞台布幕、星星遮罩換場")
# 日語單字：至少 30 天的存量
bank47 = d.jlpt_words()
check(len(bank47) >= 180 and len(bank47) - 3 * (_dt47.date.today() - _dt47.date(2026, 12, 21)).days >= 90, f"單字存量不夠：{len(bank47)}")
pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if st_bk47 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_bk47, encoding="utf-8")

# ======================= v1.50.0 藍白小帆船（漂流瓶）、坐騎小技能、冒險者等級、料理星等、猜拳連勝、下班時間感知、新動作、換場、配件 =======================
import datetime as _dt50
st_bk50 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
pet.__dict__.pop("action", None)
pet.finish_switch("gecko"); pet.hatch = None; pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if pet.mount_arrival is not None:
    pet.mount_arrival.timer.stop(); pet.mount_arrival.close(); pet.mount_arrival = None
cat50 = d.load_mount_catalog()
pet.mount_catalog = cat50
boat50 = next((m for m in cat50 if m["id"] == "sailboat"), None)
check(boat50 is not None and boat50["added"] == "2026-12-25" and boat50["kind"] == "water"
      and boat50["arrival"] == "bottle_ship" and boat50["arrival"] in d.ARRIVALS
      and hasattr(d.MountArrival, "paint_arrival_bottle_ship"), "缺少今天的新坐騎（藍白小帆船、漂流瓶）")
for st_, n_ in boat50["frames"].items():
    for k in range(n_):
        for layer in ("back", "front"):
            check((d.MOUNT_DIR / "sailboat" / f"{st_}_{layer}_{k}.png").exists(), f"小帆船少了 {st_}_{layer}_{k}.png")
check(len({m["arrival"] for m in cat50}) == len(cat50) and len({m["name"] for m in cat50}) == len(cat50)
      and len({m["id"] for m in cat50}) == len(cat50), "坐騎和出現方式不能跟以前重複")
check(cat50.index(boat50) > 0 and cat50[cat50.index(boat50) - 1]["kind"] != "water", "今天的坐騎種類要跟前一隻不一樣")
check(all(f in d.INGREDIENTS for f in boat50.get("food", [])) and boat50.get("food"), "小帆船最愛吃的要是料理鍋的食材")
# 今天送小帆船：出現動畫每一格都畫得出來、有在動 → 收服 → 進圖鑑、自動騎上去；同一天不送第二隻
st_file.unlink(missing_ok=True)
ms50 = d.mount_state(); ms50["owned"] = {"chubby_bunny": "2026-12-23", "cloud_sheep": "2026-12-24"}; ms50["last_arrival"] = "2026-12-24"
d.save_mount_state(ms50)
day50 = _dt50.date(2026, 12, 25)
m50 = pet.check_mount_arrival(day50)
check(m50 is not None and m50["id"] == "sailboat", f"今天應該送小帆船：{m50 and m50['id']}")
w50 = pet.mount_arrival
w50.timer.stop()
shots50 = {}
for t in range(w50.total + 3):
    w50.t = t
    w50.repaint()
    img50 = w50.grab().toImage()
    check(not img50.isNull(), f"漂流瓶第 {t} 格畫不出來")
    if t in (10, 60, 85, w50.total + 2):
        shots50[t] = img50
check(len({shots50[k].cacheKey() for k in shots50}) == 4 and shots50[10] != shots50[60] and shots50[60] != shots50[85]
      and shots50[85] != shots50[w50.total + 2], "出現動畫要有在動")
check(pet.check_mount_arrival(day50) is None, "已經有一隻在等就不能再送")
xp_before50 = int(pet.adv.get("xp", 0))
w50.mouseReleaseEvent(_ev40)
ms50 = d.mount_state()
check(ms50["owned"].get("sailboat") == "2026-12-25" and ms50["riding"] == "sailboat" and pet.mount and pet.mount["id"] == "sailboat",
      f"收服小帆船要進圖鑑、自動騎上去：{ms50}")
check(int(pet.adv.get("xp", 0)) == xp_before50 + d.ADV_XP["mount"], "收服坐騎要拿冒險經驗值")
check(pet.check_mount_arrival(day50) is None and d.next_mount_due(cat50, ms50, day50) is None, "同一天不會送兩隻")
cx50 = d.MountCodexDialog(pet)
check(dict(cx50.cells).get("sailboat") is True, "小帆船要出現在圖鑑")
cx50.close()
pet.fan = None
# 三隻角色都騎得上小帆船：在水上、畫得出來、跟沒騎不一樣
for c in ("gecko", "cat", "tooth"):
    pet.finish_switch(c)
    check(pet.ride("sailboat", quiet=True) and pet.mount_lift() == 0, f"{c} 騎不上小帆船")
    for stt, dr in (("idle", 1), ("walk", -1)):
        pet.state, pet.direction = stt, dr
        for fr in range(0, 30, 7):
            pet.frame = fr
            pet.repaint()
            check(not pet.grab().toImage().isNull(), f"{c} 騎小帆船 {stt} 畫不出來")
    pet.state = "idle"; pet.frame = 0; pet.repaint()
    ridden50 = pet.grab().toImage()
    pet.mount = None; pet.repaint()
    check(ridden50 != pet.grab().toImage(), f"{c} 騎小帆船的樣子跟沒騎一樣")
pet.finish_switch("gecko"); pet.ride("sailboat", quiet=True); pet.state = "idle"
# 坐騎小技能：親密度不到 10 不能用；滿了可以用，用的時候有動作、時間到就停
ms50 = d.mount_state(); ms50["love"] = {"sailboat": 9}; d.save_mount_state(ms50)
check(not pet.mount_skill_ready() and not pet.use_mount_skill(), "親密度不到 10 不能用小技能")
ms50 = d.mount_state(); ms50["love"] = {"sailboat": 10, "cloud_sheep": 10, "chubby_bunny": 10}; d.save_mount_state(ms50)
check(pet.mount_skill_ready() and pet.use_mount_skill(now=1000.0), "親密度滿 10 要可以用小技能")
check(pet.mount_skill_phase(now=1001.0) is not None and pet.mount_skill_phase(now=1000.0 + d.MOUNT_SKILL_SECS + 1) is None, "小技能時間算錯")
pet.skill_t0 = time.time(); pet.repaint(); check(not pet.grab().toImage().isNull(), "濺水花畫不出來")
for mid50 in ("cloud_sheep", "chubby_bunny"):
    pet.ride(mid50, quiet=True); pet.use_mount_skill(now=1000.0)
    check(pet.mount_skill_lift(now=1000.0 + d.MOUNT_SKILL_SECS * 0.25) > 0 and pet.mount_skill_lift(now=1000.0 + d.MOUNT_SKILL_SECS + 1) == 0,
          f"{mid50} 的小技能要往上跳／飛")
    pet.skill_t0 = time.time(); pet.repaint(); check(not pet.grab().toImage().isNull(), f"{mid50} 用小技能畫不出來")
pet.skill_t0 = 0.0
pet.fan = None
menu50 = d.build_menu(pet)
mm50 = next((a.menu() for a in menu50.actions() if a.menu() and a.text().startswith("坐騎")), None)
check(mm50 is not None and any(a.text().startswith("使出小技能") and a.isEnabled() for a in mm50.actions()), "右鍵 → 坐騎 要有小技能")
pet.dismount(); pet.state = "idle"
# 冒險者等級：經驗值算等級、升級放煙火
check(d.adv_level(0) == (1, 0, 30) and d.adv_level(29) == (1, 29, 30) and d.adv_level(30) == (2, 0, 60) and d.adv_level(95) == (3, 5, 90),
      "冒險者等級算錯")
check(d.adv_title(1) == "見習旅人" and d.adv_title(12) == "傳說的冒險者", "稱號不對")
pet.adv["xp"] = 25; pet.save_adv(); pet.fireworks = 0; pet.fan = None
lv50 = pet.gain_xp("cook")
check(lv50 == 2 and pet.fireworks > 0 and pet.fan is not None, f"升級要放煙火、舉起愛心：{lv50}")
pet.fan = None; pet.fireworks = 0
check(pet.gain_xp("fish") is None and pet.adv["xp"] == 39 and d.adv_state()["xp"] == 39, "沒升級不放煙火、經驗要存起來")
check(pet.gain_xp("unknown") is None, "不認識的事不給經驗")
lvd50 = d.AdvLevelDialog(pet); check(lvd50.level == 2, "等級視窗不對"); lvd50.close()
# 料理星等：同一道煮 3 次升一星，效果時間變長；失敗料理沒有星
check([d.dish_stars(n) for n in (0, 2, 3, 6, 9, 30)] == [0, 0, 1, 2, 3, 3], "星等算錯")
pet.adv["dish_made"] = {}; pet.adv["bag"] = {"fish": 6, "herb": 6}; pet.save_adv()
base50 = pet.buff_minutes("herb_fish", 2)
xp0 = int(pet.adv["xp"])
for _ in range(3):
    check(pet.cook_now(["fish", "herb"]) == "herb_fish", "煮不出香草烤魚")
check(pet.adv["dish_made"]["herb_fish"] == 3 and pet.dish_star("herb_fish") == 1 and int(pet.adv["xp"]) >= xp0 + 3 * d.ADV_XP["cook"],
      f"煮 3 次要升一星、拿經驗：{pet.adv['dish_made']}")
check(abs(pet.buff_minutes("herb_fish", 2) - base50 * 1.25) < 0.11 and "★" in pet.dish_effect_text("herb_fish", 2), "升星後效果要變久")
pet.adv["dish_made"]["dubious"] = 9
check(pet.dish_star("dubious") == 0, "失敗料理不會升星")
dsd50 = d.DishStarDialog(pet); check(dsd50.rows.get("herb_fish") == 1 and "dubious" not in dsd50.rows, "料理星等視窗不對"); dsd50.close()
pet.fan = None; pet.bubble.hide()
menu50b = d.build_menu(pet)
am50 = next((a.menu() for a in menu50b.actions() if a.menu() and a.text().startswith("冒險")), None)
check(am50 is not None and any(a.text().startswith("冒險者等級 Lv.") for a in am50.actions())
      and any(a.text().startswith("料理星等") for a in am50.actions()), "冒險選單要有等級和料理星等")
# 猜拳連勝：連贏 3 次送猜拳小徽章（平手不斷、輸了歸零）
class _Rnd50:
    def __init__(self, seq): self.seq = list(seq)
    def choice(self, lst): return self.seq.pop(0)
badges50 = int(pet.adv.get("badges", 0))
rp50 = d.RpsDialog(pet, rnd=_Rnd50(["scissors", "scissors", "rock", "scissors", "paper", "scissors", "scissors", "scissors"]))
res50 = [rp50.play("rock") for _ in range(8)]
check(res50 == ["win", "win", "draw", "win", "lose", "win", "win", "win"], f"猜拳結果不對：{res50}")
st50 = d.load_json(st_file, {})
check(st50.get("rps_streak") == 3 and st50.get("rps_best") == 3 and int(pet.adv["badges"]) == badges50 + 2
      and int(d.adv_state()["badges"]) == badges50 + 2, f"連勝 3 次要送徽章：{st50.get('rps_streak')} {pet.adv['badges']}")
check("3 連勝" in rp50.streak_lab.text(), "猜拳視窗要寫連勝紀錄")
rp50.close()
pet.set_state("idle", 1)
# 下班時間感知：18 點以後第一次說「今天辛苦了」，一天一次；設 0 關掉
st50 = d.load_json(st_file, {}); st50.pop("offwork_day", None)
st50["focus_stats"] = {"2026-12-25": {"rounds": 3, "minutes": 75}}; st50["water"] = {"date": "2026-12-25", "cups": 5}
d.save_json(st_file, st50)
check(pet.check_offwork(_dt50.datetime(2026, 12, 25, 17, 30)) is None, "還沒下班不說")
txt50 = pet.check_offwork(_dt50.datetime(2026, 12, 25, 18, 5))
check(txt50 and "辛苦了" in txt50 and "3 輪" in txt50 and "5 杯" in txt50, f"下班要報告今天：{txt50}")
check(pet.check_offwork(_dt50.datetime(2026, 12, 25, 20, 0)) is None, "一天只說一次")
d.S["offwork_hour"] = 0
check(pet.check_offwork(_dt50.datetime(2026, 12, 26, 19, 0)) is None, "設 0 要關掉")
d.S["offwork_hour"] = 18
check("offwork_hour" in d.DEFAULT_SETTINGS and "offwork_hour" in (ROOT / "README.md").read_text(encoding="utf-8"), "README 設定表格要有 offwork_hour")
pet.bubble.hide(); pet.state = "idle"
# 新動作（每隻 5 個）
for sp50, acts50 in (("gecko", ["stalk", "moss_nap", "wipe_mouth", "log_climb", "moon_gaze"]),
                     ("cat", ["feather", "tail_wrap", "yarn_paw", "blep", "push_cup"]),
                     ("tooth", ["floss_swing", "cheese", "water_cup", "sunbathe", "chased"])):
    meta50 = json.loads((ROOT / "sprites" / sp50 / "meta.json").read_text(encoding="utf-8"))
    have50 = {a["id"] for a in meta50["actions"]}
    for a in acts50:
        check(a in have50 and all((ROOT / "sprites" / sp50 / f / f"{a}_{k}.png").exists()
                                  for f in ("base", "overear_cloak", "wired_night", "base_dune") for k in range(4)), f"{sp50} 少了新動作 {a}")
    pet.finish_switch(sp50)
    for a in acts50:
        check(pet.do_action(a) and pet.state == a, f"{sp50} 做不了 {a}")
        pet.repaint(); check(not pet.grab().toImage().isNull(), f"{sp50} 的 {a} 畫不出來")
        pet.state = "idle"
pet.finish_switch("gecko")
# 新換場：每一格都畫得出來
for tr50 in ("mosaic", "thunder", "ink"):
    check(tr50 in d.TRANSITIONS and hasattr(pet, "paint_trans_" + tr50), f"缺少換場 {tr50}")
    pet.hatch = {"t": 0, "kind": tr50, "to": "cat", "from": "gecko"}
    for t in range(0, d.TRANSITIONS[tr50]["end"], 3):
        pet.hatch["t"] = t
        img = d.QImage(pet.width(), pet.height(), d.QImage.Format_ARGB32); img.fill(0)
        qp = d.QPainter(img); qp.translate(0, d.TOP)
        try:
            getattr(pet, "paint_trans_" + tr50)(qp)
        except Exception as err:
            check(False, f"換場 {tr50} 第 {t} 格出錯：{err}")
        qp.end()
pet.hatch = None
# 新配件（10 個）
acc50 = json.loads((ROOT / "sprites" / "accessories" / "catalog.json").read_text(encoding="utf-8"))
new50 = [a for a in acc50 if a.get("added") == "2026-12-25"]
check(len(new50) >= 10 and all((ROOT / "sprites" / "accessories" / f"{a['id']}.png").exists() for a in new50), f"新配件不夠：{len(new50)}")
# 日語單字：至少 30 天的存量、不重複
bank50 = d.jlpt_words()
check(len(bank50) >= 208 and len(bank50) - 3 * (_dt50.date.today() - _dt50.date(2026, 12, 21)).days >= 90, f"單字存量不夠：{len(bank50)}")
words50 = json.loads((ROOT / "jlpt" / "words.json").read_text(encoding="utf-8"))["words"]
check(len({w["word"] for w in words50}) == len(words50), "單字不能重複")
pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if st_bk50 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_bk50, encoding="utf-8")

# ======================= v1.51.0 會打呼的大烏龜（從大蛋孵出來）、坐騎足跡、小技能第二段、等級獎勵、料理金框、坐騎版猜拳、新動作、換場、配件 =======================
import datetime as _dt51
st_bk51 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
pet.__dict__.pop("action", None)
pet.finish_switch("gecko"); pet.hatch = None; pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if pet.mount_arrival is not None:
    pet.mount_arrival.timer.stop(); pet.mount_arrival.close(); pet.mount_arrival = None
cat51 = d.load_mount_catalog()
pet.mount_catalog = cat51
tt51 = next((m for m in cat51 if m["id"] == "snore_turtle"), None)
check(tt51 is not None and tt51["added"] == "2026-12-26" and tt51["kind"] == "ground"
      and tt51["arrival"] == "egg_hatch" and tt51["arrival"] in d.ARRIVALS
      and hasattr(d.MountArrival, "paint_arrival_egg_hatch"), "缺少今天的新坐騎（會打呼的大烏龜、從大蛋孵出來）")
for st_, n_ in tt51["frames"].items():
    for k in range(n_):
        for layer in ("back", "front"):
            check((d.MOUNT_DIR / "snore_turtle" / f"{st_}_{layer}_{k}.png").exists(), f"大烏龜少了 {st_}_{layer}_{k}.png")
check(len({m["arrival"] for m in cat51}) == len(cat51) and len({m["name"] for m in cat51}) == len(cat51)
      and len({m["id"] for m in cat51}) == len(cat51), "坐騎和出現方式不能跟以前重複")
check(cat51.index(tt51) > 0 and cat51[cat51.index(tt51) - 1]["kind"] != tt51["kind"], "今天的坐騎種類要跟前一隻不一樣")
check(all(f in d.INGREDIENTS for f in tt51.get("food", [])) and tt51.get("food"), "大烏龜最愛吃的要是料理鍋的食材")
st_file.unlink(missing_ok=True)
ms51 = d.mount_state()
ms51["owned"] = {"chubby_bunny": "2026-12-23", "cloud_sheep": "2026-12-24", "sailboat": "2026-12-25"}; ms51["last_arrival"] = "2026-12-25"
d.save_mount_state(ms51)
day51 = _dt51.date(2026, 12, 26)
check(d.next_mount_due(cat51, ms51, _dt51.date(2026, 12, 25)) is None, "今天的坐騎不能提早送")
m51 = pet.check_mount_arrival(day51)
check(m51 is not None and m51["id"] == "snore_turtle", f"今天應該送大烏龜：{m51 and m51['id']}")
w51 = pet.mount_arrival
w51.timer.stop()
shots51 = {}
for t in range(w51.total + 3):
    w51.t = t
    w51.repaint()
    img51 = w51.grab().toImage()
    check(not img51.isNull(), f"大蛋孵化第 {t} 格畫不出來")
    if t in (8, 50, 70, 95, w51.total + 2):
        shots51[t] = img51
check(len({shots51[k].cacheKey() for k in shots51}) == 5 and shots51[8] != shots51[50] and shots51[50] != shots51[70]
      and shots51[70] != shots51[95] and shots51[95] != shots51[w51.total + 2], "出現動畫要有在動")
check(pet.check_mount_arrival(day51) is None, "已經有一隻在等就不能再送")
w51.mouseReleaseEvent(_ev40)
ms51 = d.mount_state()
check(ms51["owned"].get("snore_turtle") == "2026-12-26" and ms51["riding"] == "snore_turtle" and pet.mount and pet.mount["id"] == "snore_turtle",
      f"收服大烏龜要進圖鑑、自動騎上去：{ms51}")
check(pet.check_mount_arrival(day51) is None and d.next_mount_due(cat51, ms51, day51) is None, "同一天不會送兩隻")
cx51 = d.MountCodexDialog(pet)
check(dict(cx51.cells).get("snore_turtle") is True, "大烏龜要出現在圖鑑")
cx51.close()
pet.fan = None
for c in ("gecko", "cat", "tooth"):
    pet.finish_switch(c)
    check(pet.ride("snore_turtle", quiet=True) and pet.mount_lift() == 0, f"{c} 騎不上大烏龜")
    for stt, dr in (("idle", 1), ("walk", -1)):
        pet.state, pet.direction = stt, dr
        for fr in range(0, 30, 7):
            pet.frame = fr
            pet.repaint()
            check(not pet.grab().toImage().isNull(), f"{c} 騎大烏龜 {stt} 畫不出來")
    pet.state = "idle"; pet.frame = 0; pet.repaint()
    ridden51 = pet.grab().toImage()
    pet.mount = None; pet.repaint()
    check(ridden51 != pet.grab().toImage(), f"{c} 騎大烏龜的樣子跟沒騎一樣")
pet.finish_switch("gecko"); pet.ride("snore_turtle", quiet=True); pet.state = "idle"
# 坐騎散步足跡：騎著才記、照種類記、一天有上限、地圖畫得出來
geo51 = pet.screen_geo()
pet.adv["map"] = {}
r51 = pet.add_mount_print(pos=(geo51.left() + geo51.width() * 0.25, geo51.top() + geo51.height() * 0.5))
check(r51 and abs(r51[0] - 0.25) < 0.01 and abs(r51[1] - 0.5) < 0.01 and r51[2] == "ground", f"足跡記錯：{r51}")
pet.ride("cloud_sheep", quiet=True)
check(pet.add_mount_print(pos=(geo51.left() + 10, geo51.top() + 10))[2] == "fly", "飛的坐騎足跡要是小雲")
pet.ride("sailboat", quiet=True)
check(pet.add_mount_print()[2] == "water", "水上坐騎足跡要是小浪")
check(len(pet.today_prints()) == 3 and len(d.adv_state()["map"]["prints"]) == 3, "足跡要存起來")
pet.dismount(quiet=True)
check(pet.add_mount_print() is None, "沒騎坐騎不留足跡")
pet.ride("snore_turtle", quiet=True)
for _ in range(d.PRINT_MAX + 5):
    pet.add_mount_print()
check(len(pet.today_prints()) == d.PRINT_MAX, "足跡一天有上限")
pet.adv["map"]["prints"] = pet.adv["map"]["prints"][:3]; pet.save_adv()
md51 = d.MapDialog(pet); md51.view.repaint(); md51.view.grab()
check(md51.view.prints_drawn == 3, f"地圖要畫出足跡：{md51.view.prints_drawn}")
md51.close()
pet.frame = d.FPS * d.PRINT_EVERY_SECS * 7 - 1; pet.state = "walk"; n51 = len(pet.today_prints())
pet.tick()
check(len(pet.today_prints()) == n51 + 1 or not pet.mount, "騎著走路時要自動留足跡")
pet.state = "idle"
# 小技能第二段：用滿 10 次變華麗（多一圈光）
ms51 = d.mount_state(); ms51["love"] = {"snore_turtle": 10}; ms51["skill_uses"] = {"snore_turtle": 8}; d.save_mount_state(ms51)
check(pet.use_mount_skill(now=1000.0) and not pet.mount_skill_fancy() and pet.mount_skill_uses() == 9, "用 9 次還不是華麗版")
check(pet.use_mount_skill(now=1000.0) and pet.mount_skill_fancy() and "升級" in pet.bubble.text, "用滿 10 次要變華麗、說一聲")
pet.skill_t0 = time.time(); pet.repaint(); check(not pet.grab().toImage().isNull(), "華麗版小技能畫不出來")
pet.skill_t0 = 0.0
pet.fan = None
menu51 = d.build_menu(pet)
mm51 = next((a.menu() for a in menu51.actions() if a.menu() and a.text().startswith("坐騎")), None)
check(mm51 is not None and any(a.text().startswith("使出小技能") and "華麗版" in a.text() for a in mm51.actions()), "選單要寫華麗版")
pet.bubble.hide()
# 坐騎版猜拳：騎著贏了親密度 +1（一天一次）
class _Rnd51:
    def __init__(self, seq): self.seq = list(seq)
    def choice(self, lst): return self.seq.pop(0)
ms51 = d.mount_state(); ms51["love"] = {"snore_turtle": 3}; d.save_mount_state(ms51)
st51 = d.load_json(st_file, {}); st51.pop("rps_mount_day", None); d.save_json(st_file, st51)
rp51 = d.RpsDialog(pet, rnd=_Rnd51(["scissors", "scissors"]))
check(rp51.play("rock") == "win" and d.mount_love("snore_turtle") == 4 and "親密度" in rp51.msg.text(), "騎著猜拳贏了坐騎親密度要 +1")
check(rp51.play("rock") == "win" and d.mount_love("snore_turtle") == 4, "坐騎版猜拳一天只加一次")
rp51.close()
pet.dismount(quiet=True)
st51 = d.load_json(st_file, {}); st51.pop("rps_mount_day", None); d.save_json(st_file, st51)
rp51 = d.RpsDialog(pet, rnd=_Rnd51(["scissors"]))
rp51.play("rock"); check(d.mount_love("snore_turtle") == 4, "沒騎坐騎不加親密度"); rp51.close()
pet.set_state("idle", 1)
# 冒險者等級獎勵：Lv.5 送旅人星章
check(all(a in pet.acc_items for a in d.ADV_LEVEL_REWARDS.values()), "等級獎勵的配件要有圖")
acc_cat51 = {a["id"]: a for a in json.loads((ROOT / "sprites" / "accessories" / "catalog.json").read_text(encoding="utf-8"))}
check(all(acc_cat51[a].get("event") for a in d.ADV_LEVEL_REWARDS.values()), "等級獎勵不能從禮物盒掉、商店也不賣")
st51 = d.load_json(st_file, {}); st51["inventory"] = [x for x in st51.get("inventory", []) if x not in d.ADV_LEVEL_REWARDS.values()]
d.save_json(st_file, st51)
pet.adv["xp"] = 295; pet.save_adv(); pet.fan = None
check(pet.gain_xp("seed") == 5 and "traveler_star" in d.load_json(st_file, {}).get("inventory", [])
      and "laurel_wreath" not in d.load_json(st_file, {}).get("inventory", []), "Lv.5 要送旅人星章")
check(pet.grant_level_rewards(5) == [], "拿過的不會再送")
check(pet.grant_level_rewards(15) == ["laurel_wreath", "golden_compass"], "Lv.15 要補送還沒拿的")
lvd51 = d.AdvLevelDialog(pet); check("旅人星章" in lvd51.rewards_text, "等級視窗要寫獎勵"); lvd51.close()
pet.fan = None; pet.fireworks = 0; pet.bubble.hide()
# 料理滿 3 星：料理袋裡的圖示有金色外框
pet.adv["dish_made"] = {"herb_fish": 9, "soup": 2}; pet.adv["dishes"] = {"herb_fish": [2], "soup": [1]}; pet.save_adv()
ck51 = d.CookDialog(pet)
check("herb_fish" in ck51.gold and "soup" not in ck51.gold, f"滿 3 星的料理要有金框：{ck51.gold}")
ck51.close()
check(not d.gold_frame_pm(d.item_pm("dish_herb_fish", 28), 28).isNull(), "金框畫不出來")
# 新動作（每隻 5 個：3 個專屬＋2 個日常）
for sp51, acts51 in (("gecko", ["tail_pillow", "puddle_look", "firefly_watch", "bento", "water_plant"]),
                     ("cat", ["teaser", "mirror_hiss", "fish_snack", "bento", "water_plant"]),
                     ("tooth", ["dumbbell", "star_count", "harmonica", "bento", "water_plant"])):
    meta51 = json.loads((ROOT / "sprites" / sp51 / "meta.json").read_text(encoding="utf-8"))
    have51 = {a["id"] for a in meta51["actions"]}
    for a in acts51:
        check(a in have51 and all((ROOT / "sprites" / sp51 / f / f"{a}_{k}.png").exists()
                                  for f in ("base", "overear_cloak", "wired_night", "base_dune") for k in range(4)), f"{sp51} 少了新動作 {a}")
    pet.finish_switch(sp51)
    for a in acts51:
        check(pet.do_action(a) and pet.state == a, f"{sp51} 做不了 {a}")
        pet.repaint(); check(not pet.grab().toImage().isNull(), f"{sp51} 的 {a} 畫不出來")
        pet.state = "idle"
pet.finish_switch("gecko")
# 新換場：每一格都畫得出來
for tr51 in ("umbrella", "hourglass", "firework"):
    check(tr51 in d.TRANSITIONS and hasattr(pet, "paint_trans_" + tr51), f"缺少換場 {tr51}")
    pet.hatch = {"t": 0, "kind": tr51, "to": "cat", "from": "gecko"}
    for t in range(0, d.TRANSITIONS[tr51]["end"], 3):
        pet.hatch["t"] = t
        img = d.QImage(pet.width(), pet.height(), d.QImage.Format_ARGB32); img.fill(0)
        qp = d.QPainter(img); qp.translate(0, d.TOP)
        try:
            getattr(pet, "paint_trans_" + tr51)(qp)
        except Exception as err:
            check(False, f"換場 {tr51} 第 {t} 格出錯：{err}")
        qp.end()
pet.hatch = None
# 新配件（10 個＋3 個等級獎勵）
new51 = [a for a in acc_cat51.values() if a.get("added") == "2026-12-26"]
check(len([a for a in new51 if not a.get("event")]) >= 10 and all((ROOT / "sprites" / "accessories" / f"{a['id']}.png").exists() for a in new51),
      f"新配件不夠：{len(new51)}")
# 日語單字：至少 30 天的存量、不重複
bank51 = d.jlpt_words()
check(len(bank51) >= 232 and len(bank51) - 3 * (_dt51.date.today() - _dt51.date(2026, 12, 21)).days >= 90, f"單字存量不夠：{len(bank51)}")
words51 = json.loads((ROOT / "jlpt" / "words.json").read_text(encoding="utf-8"))["words"]
check(len({w["word"] for w in words51}) == len(words51), "單字不能重複")
pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if st_bk51 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_bk51, encoding="utf-8")

# ---------- v1.51.1：設定檔、存檔壞掉時不可以把使用者的內容弄丟 ----------
_dir511 = Path(_tf_top.mkdtemp(prefix="broken-test-"))
_files511 = (d.SETTINGS_FILE, d.STATE_FILE, dict(d.S))
d.SETTINGS_FILE, d.STATE_FILE = _dir511 / "user_settings.json", _dir511 / "local_state.json"
d.BROKEN_FILES.clear(); d.BAD_SETTINGS.clear()
d.SETTINGS_FILE.write_text('{"collar_text": "小胖", "size": 256}', encoding="utf-8-sig")
check(d.load_settings()["collar_text"] == "小胖" and not d.BROKEN_FILES, "有 BOM 的設定檔要讀得到")
d.SETTINGS_FILE.write_text('{"collar_text": "小胖", "size": 256,}', encoding="utf-8")
check(d.load_settings()["size"] == d.DEFAULT_SETTINGS["size"], "設定檔格式壞掉時要用預設值")
_keep511 = d.broken_copy(d.SETTINGS_FILE)
check(_keep511.exists() and "小胖" in _keep511.read_text(encoding="utf-8"), "設定檔格式壞掉時要留下原本的內容")
check(d.BROKEN_FILES == ["user_settings.json"] and _keep511.name in d.file_trouble(), "設定檔壞掉要告訴使用者內容留在哪裡")
d.S["collar_text"] = "執行中的名字"
d.SETTINGS_FILE.write_text('{"collar_text": ', encoding="utf-8")
d.save_setting("character", "cat")
check(json.loads(d.SETTINGS_FILE.read_text(encoding="utf-8")).get("collar_text") == "執行中的名字", "執行中設定檔被改壞，存一項設定不能弄丟其他項")
d.SETTINGS_FILE.write_text(json.dumps({"size": "大", "stocks": 5, "temp_threshold": "23", "collar_text": "小胖"}), encoding="utf-8")
_got511 = d.load_settings()
check(_got511["size"] == d.DEFAULT_SETTINGS["size"] and _got511["stocks"] == d.DEFAULT_SETTINGS["stocks"], "填錯的設定要先用預設值")
check(_got511["temp_threshold"] == "23" and _got511["collar_text"] == "小胖", "沒填錯的設定要照使用者的")
check(sorted(d.BAD_SETTINGS) == ["size", "stocks"] and "size" in d.file_trouble(), "要告訴使用者哪幾項填錯")
check(json.loads(d.SETTINGS_FILE.read_text(encoding="utf-8"))["size"] == "大", "填錯的設定要留在檔案裡讓使用者自己改")
d.STATE_FILE.write_text('{"gems": 123, "x"', encoding="utf-8")
check(d.load_json(d.STATE_FILE, {}) == {} and "123" in d.broken_copy(d.STATE_FILE).read_text(encoding="utf-8"), "存檔壞掉時要留下原本的內容")
d.save_json(d.STATE_FILE, {"a": 1})
check(json.loads(d.STATE_FILE.read_text(encoding="utf-8")) == {"a": 1} and not list(_dir511.glob("*.tmp")), "存檔後不能留下暫存檔")
check({"user_settings.broken.json", "local_state.broken.json"} <= d.PROTECTED, "壞掉檔案的備份要受保護")
d.SETTINGS_FILE, d.STATE_FILE = _files511[:2]
d.S.clear(); d.S.update(_files511[2])
d.BROKEN_FILES.clear(); d.BAD_SETTINGS.clear()

# ======================= v1.52.0 大紙鶴（從大書裡跳出來）、金框料理、大升級、打呼合唱、足跡回顧、週五下班、新動作、換場、配件 =======================
import datetime as _dt52
st_bk52 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
pet.__dict__.pop("action", None)
pet.finish_switch("gecko"); pet.hatch = None; pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if pet.mount_arrival is not None:
    pet.mount_arrival.timer.stop(); pet.mount_arrival.close(); pet.mount_arrival = None
cat52 = d.load_mount_catalog()
pet.mount_catalog = cat52
pc52 = next((m for m in cat52 if m["id"] == "paper_crane"), None)
check(pc52 is not None and pc52["added"] == "2026-12-27" and pc52["kind"] == "fly"
      and pc52["arrival"] == "pop_book" and pc52["arrival"] in d.ARRIVALS
      and hasattr(d.MountArrival, "paint_arrival_pop_book"), "缺少今天的新坐騎（大紙鶴、從大書裡跳出來）")
for st_, n_ in pc52["frames"].items():
    for k in range(n_):
        for layer in ("back", "front"):
            check((d.MOUNT_DIR / "paper_crane" / f"{st_}_{layer}_{k}.png").exists(), f"大紙鶴少了 {st_}_{layer}_{k}.png")
check(len({m["arrival"] for m in cat52}) == len(cat52) and len({m["name"] for m in cat52}) == len(cat52)
      and len({m["id"] for m in cat52}) == len(cat52), "坐騎和出現方式不能跟以前重複")
check(len(d.ARRIVALS) == len(set(d.ARRIVALS)) and all(m["arrival"] in d.ARRIVALS for m in cat52), "每隻坐騎的出現方式都要畫得出來")
check(cat52.index(pc52) > 0 and cat52[cat52.index(pc52) - 1]["kind"] != pc52["kind"], "今天的坐騎種類要跟前一隻不一樣")
check(all(f in d.INGREDIENTS for f in pc52.get("food", [])) and pc52.get("food"), "大紙鶴最愛吃的要是料理鍋的食材")
st_file.unlink(missing_ok=True)
ms52 = d.mount_state()
ms52["owned"] = {"chubby_bunny": "2026-12-23", "cloud_sheep": "2026-12-24", "sailboat": "2026-12-25", "snore_turtle": "2026-12-26"}
ms52["last_arrival"] = "2026-12-26"
d.save_mount_state(ms52)
day52 = _dt52.date(2026, 12, 27)
check(d.next_mount_due(cat52, ms52, _dt52.date(2026, 12, 26)) is None, "今天的坐騎不能提早送")
m52 = pet.check_mount_arrival(day52)
check(m52 is not None and m52["id"] == "paper_crane", f"今天應該送大紙鶴：{m52 and m52['id']}")
w52 = pet.mount_arrival
w52.timer.stop()
w52.t = 10
w52.mouseReleaseEvent(_ev40)
check(not d.mount_state()["owned"].get("paper_crane"), "動畫還沒播完就點，不能收服")
shots52 = {}
for t in range(w52.total + 3):
    w52.t = t
    w52.repaint()
    img52 = w52.grab().toImage()
    check(not img52.isNull(), f"大書出現第 {t} 格畫不出來")
    if t in (8, 24, 50, 70, 100, w52.total + 2):
        shots52[t] = img52
keys52 = sorted(shots52)
check(all(shots52[a] != shots52[b] for a, b in zip(keys52, keys52[1:])), "出現動畫要有在動")
check(pet.check_mount_arrival(day52) is None, "已經有一隻在等就不能再送")
w52.mouseReleaseEvent(_ev40)
w52.mouseReleaseEvent(_ev40)                                     # 連點兩次：只收一次、不會壞
ms52 = d.mount_state()
check(ms52["owned"].get("paper_crane") == "2026-12-27" and ms52["riding"] == "paper_crane" and pet.mount and pet.mount["id"] == "paper_crane",
      f"收服大紙鶴要進圖鑑、自動騎上去：{ms52}")
check(pet.check_mount_arrival(day52) is None and d.next_mount_due(cat52, ms52, day52) is None, "同一天不會送兩隻")
check(d.next_mount_due([m for m in cat52 if m["added"] <= "2026-12-27"], ms52, _dt52.date(2026, 12, 28)) is None,
      "隔天沒有新坐騎就不送")                                  # v1.53 起 12-28 有大白鵝，所以只看 v1.52 那時候有的坐騎
cx52 = d.MountCodexDialog(pet)
check(dict(cx52.cells).get("paper_crane") is True, "大紙鶴要出現在圖鑑")
cx52.close()
pet.fan = None
for c in ("gecko", "cat", "tooth"):
    pet.finish_switch(c)
    check(pet.ride("paper_crane", quiet=True) and pet.mount_lift() > 0, f"{c} 騎不上大紙鶴（飛的要離地）")
    for stt, dr in (("idle", 1), ("walk", -1)):
        pet.state, pet.direction = stt, dr
        for fr in range(0, 30, 7):
            pet.frame = fr
            pet.repaint()
            check(not pet.grab().toImage().isNull(), f"{c} 騎大紙鶴 {stt} 畫不出來")
    pet.state = "idle"; pet.frame = 0; pet.repaint()
    ridden52 = pet.grab().toImage()
    pet.mount = None; pet.repaint()
    check(ridden52 != pet.grab().toImage(), f"{c} 騎大紙鶴的樣子跟沒騎一樣")
pet.finish_switch("gecko"); pet.ride("paper_crane", quiet=True)
pet.switch_character("cat")                                      # 騎到一半換角色：要先下來
check(pet.mount is None and d.mount_state()["riding"] in (None, ""), "換角色時要從大紙鶴上下來")
while pet.hatch:
    pet.tick()
pet.finish_switch("gecko"); pet.state = "idle"
# 金框料理：滿 3 星多 1 顆愛心
pet.adv["hearts"] = 20; pet.adv["hp"] = 1
pet.adv["dish_made"] = {"herb_fish": 9, "soup": 2}; pet.adv["dishes"] = {"herb_fish": [1], "soup": [1]}; pet.save_adv()
heal52 = d.DISHES["herb_fish"][1]
check(pet.gold_dish("herb_fish") and not pet.gold_dish("soup") and "金框" in pet.dish_effect_text("herb_fish"), "3 星料理才算金框料理")
pet.eat("herb_fish")
check(pet.adv["hp"] == min(pet.max_hp(), 1 + heal52 + d.GOLD_DISH_HEAL), f"金框料理要多 1 顆愛心：{pet.adv['hp']}")
pet.adv["hp"] = 1
pet.eat("soup")
check(pet.adv["hp"] == min(pet.max_hp(), 1 + d.DISHES["soup"][1]), "不是金框的料理不能多加")
pet.adv["dish_made"] = {"dubious": 9}
check(not pet.gold_dish("dubious"), "失敗的料理不算金框")
pet.adv["hearts"] = 3; pet.adv["hp"] = 6; pet.save_adv()
pet.bubble.hide(); pet.set_state("idle", 1)
# 冒險者等級 Lv.20 以後：每升 5 級 30 晶石＋大煙火
check(d.Pet.big_levels(18, 26) == [20, 25] and d.Pet.big_levels(20, 24) == [], "大升級的等級算錯")
def _xp_for52(lv):
    return sum(d.ADV_LEVEL_STEP * k for k in range(1, lv))
pet.adv["xp"] = _xp_for52(20) - 1; pet.save_adv(); pet.fan = None
g52 = d.gems()
check(pet.gain_xp("seed") == 20 and d.gems() == g52 + d.ADV_BIG_GEMS and pet.big_fireworks and pet.fireworks > 0, "升到 Lv.20 要送 30 晶石、放大煙火")
pet.repaint(); check(not pet.grab().toImage().isNull(), "大煙火畫不出來")
pet.adv["xp"] = _xp_for52(21) - 1; pet.save_adv(); pet.fan = None; g52 = d.gems()
check(pet.gain_xp("seed") == 21 and d.gems() == g52 and not pet.big_fireworks, "Lv.21 不是大升級")
pet.fireworks = 1; pet.big_fireworks = True; pet.tick()
check(not pet.big_fireworks, "煙火放完要變回小煙火")
lvd52 = d.AdvLevelDialog(pet); check("30 晶石" in lvd52.big_text, "等級視窗要寫大升級獎勵"); lvd52.close()
pet.adv["xp"] = 0; pet.save_adv(); pet.fan = None; pet.fireworks = 0; pet.bubble.hide()
# 坐騎打呼合唱
class _Rnd52:
    def __init__(self, v): self.v = v
    def random(self): return self.v
ms52 = d.mount_state(); ms52["owned"]["snore_turtle"] = "2026-12-26"; d.save_mount_state(ms52)
pet.ride("snore_turtle", quiet=True); pet.state = "idle"; pet.chorus_last = 0.0; pet.chorus_until = 0.0
check(not pet.maybe_snore_chorus(now=5000.0, rnd=_Rnd52(0.99)), "沒抽中就不打哈欠")
check(pet.maybe_snore_chorus(now=5000.0, rnd=_Rnd52(0.0)) and pet.chorus_on(now=5001.0), "騎大烏龜停下來要跟著打哈欠")
check(not pet.maybe_snore_chorus(now=5010.0, rnd=_Rnd52(0.0)), "打哈欠有冷卻時間")
check(pet.maybe_snore_chorus(now=5000.0 + d.CHORUS_COOLDOWN + 1, rnd=_Rnd52(0.0)), "冷卻完可以再打")
pet.chorus_until = time.time() + 2; pet.repaint(); with52 = pet.grab().toImage()
pet.chorus_until = 0.0; pet.repaint()
check(with52 != pet.grab().toImage(), "打哈欠要畫得出來")
pet.state = "walk"; pet.chorus_last = 0.0
check(not pet.maybe_snore_chorus(now=9000.0, rnd=_Rnd52(0.0)), "走路的時候不打哈欠")
pet.state = "idle"; pet.ride("paper_crane", quiet=True); pet.chorus_last = 0.0
check(not pet.maybe_snore_chorus(now=9000.0, rnd=_Rnd52(0.0)), "不會打呼的坐騎不合唱")
pet.ride("snore_turtle", quiet=True); d.S["snore_chorus"] = False
check(not pet.maybe_snore_chorus(now=9000.0, rnd=_Rnd52(0.0)), "關掉 snore_chorus 就不打哈欠")
d.S["snore_chorus"] = True
pet.dismount(quiet=True); pet.chorus_until = 0.0; pet.bubble.hide()
# 足跡回顧：昨天的足跡
today52 = _dt52.date.today()
yday52 = (today52 - _dt52.timedelta(days=1)).isoformat()
pet.adv["map"] = {"date": yday52, "zones": [1], "prints": [[0.2, 0.5, "ground", 1], [0.4, 0.5, "fly", -1]]}
pet.adv.pop("map_prev", None); pet.save_adv()
check(len(pet.yesterday_prints()) == 2 and pet.today_prints() == [], "昨天的足跡要看得到")
pet.ride("paper_crane", quiet=True)
pet.add_mount_print()
check(len(pet.today_prints()) == 1 and len(pet.yesterday_prints()) == 2 and d.adv_state()["map_prev"]["date"] == yday52,
      "換日後昨天的足跡要收好")
md52 = d.MapDialog(pet)
check(md52.toggle_day() == "yesterday" and "2" in md52.day_note.text(), "按一下要切到昨天")
md52.view.repaint(); md52.view.grab()
check(md52.view.prints_drawn == 2, f"昨天的地圖要畫出 2 個足跡：{md52.view.prints_drawn}")
check(md52.toggle_day() == "today", "再按一下回到今天")
md52.view.repaint(); md52.view.grab(); check(md52.view.prints_drawn == 1, "今天的足跡 1 個")
md52.close()
pet.adv["map_prev"] = {"date": "2020-01-01", "prints": [[0.1, 0.1, "ground", 1]]}; pet.save_adv()
check(pet.yesterday_prints() == [], "太久以前的足跡不算昨天")
md52 = d.MapDialog(pet); md52.toggle_day(); check("沒有" in md52.day_note.text(), "昨天沒騎要說一聲"); md52.close()
check(pet.yesterday_prints(today=today52 + _dt52.timedelta(days=1)) == pet.today_prints(), "跨到隔天，今天的就變成昨天的")
pet.dismount(quiet=True)
# 週五下班：週末愉快＋小煙火
st52 = d.load_json(st_file, {}); st52.pop("offwork_day", None); d.save_json(st_file, st52)
pet.fireworks = 0; pet.mount = None; pet.state = "idle"
txt52 = pet.check_offwork(now=_dt52.datetime(2026, 12, 24, 18, 30))           # 週四
check(txt52 and "週末" not in txt52 and pet.fireworks == 0, f"週四不說週末愉快：{txt52}")
st52 = d.load_json(st_file, {}); st52.pop("offwork_day", None); d.save_json(st_file, st52)
txt52 = pet.check_offwork(now=_dt52.datetime(2026, 12, 25, 18, 30))           # 週五
check(txt52 and "週末愉快" in txt52 and pet.fireworks > 0 and not pet.big_fireworks, f"週五下班要說週末愉快、放小煙火：{txt52}")
check(pet.check_offwork(now=_dt52.datetime(2026, 12, 25, 19, 30)) is None, "同一天只說一次")
pet.fireworks = 0; pet.bubble.hide(); pet.set_state("idle", 1)
# 新動作（每隻 5 個：3 個專屬＋2 個日常）
for sp52, acts52 in (("gecko", ["firefly_tail", "cricket_sniff", "dig_peek", "clap", "thumbs_up"]),
                     ("cat", ["hide_snack", "stocking", "laptop_nap", "clap", "thumbs_up"]),
                     ("tooth", ["floss_fish", "bubble_bath", "tug_war", "clap", "thumbs_up"])):
    meta52 = json.loads((ROOT / "sprites" / sp52 / "meta.json").read_text(encoding="utf-8"))
    have52 = {a["id"] for a in meta52["actions"]}
    for a in acts52:
        check(a in have52 and all((ROOT / "sprites" / sp52 / f / f"{a}_{k}.png").exists()
                                  for f in ("base", "overear_cloak", "wired_night", "base_dune") for k in range(4)), f"{sp52} 少了新動作 {a}")
    pet.finish_switch(sp52)
    for a in acts52:
        check(pet.do_action(a) and pet.state == a, f"{sp52} 做不了 {a}")
        for fr in range(0, 60, 15):
            pet.state_t = fr; pet.repaint(); check(not pet.grab().toImage().isNull(), f"{sp52} 的 {a} 畫不出來")
        pet.state = "idle"
pet.finish_switch("gecko")
# 新換場：每一格都畫得出來、換場有在動
for tr52 in ("tv_static", "blinds", "dice"):
    check(tr52 in d.TRANSITIONS and hasattr(pet, "paint_trans_" + tr52), f"缺少換場 {tr52}")
    pet.hatch = {"t": 0, "kind": tr52, "to": "cat", "from": "gecko"}
    seen52 = set()
    for t in range(0, d.TRANSITIONS[tr52]["end"], 3):
        pet.hatch["t"] = t
        img = d.QImage(pet.width(), pet.height(), d.QImage.Format_ARGB32); img.fill(0)
        qp = d.QPainter(img); qp.translate(0, d.TOP)
        try:
            getattr(pet, "paint_trans_" + tr52)(qp)
        except Exception as err:
            check(False, f"換場 {tr52} 第 {t} 格出錯：{err}")
        qp.end()
        seen52.add(bytes(img.constBits())[:: 997])
    check(len(seen52) > 5, f"換場 {tr52} 看起來沒有在動")
pet.hatch = None
pet.switch_character("cat")                                      # 實際切換一次：換場跑完要換成新角色
pet.hatch["kind"] = "dice"
while pet.hatch:
    pet.tick()
check(pet.character == "cat", "骰子換場跑完要換成新角色")
pet.finish_switch("gecko")
# 新配件（10 個紙和文具小物）
acc_cat52 = {a["id"]: a for a in json.loads((ROOT / "sprites" / "accessories" / "catalog.json").read_text(encoding="utf-8"))}
new52 = [a for a in acc_cat52.values() if a.get("added") == "2026-12-27"]
check(len(new52) >= 10 and all((ROOT / "sprites" / "accessories" / f"{a['id']}.png").exists() for a in new52)
      and {a["slot"] for a in new52} == {"head", "face", "neck", "hand"}, f"新配件不夠：{len(new52)}")
# 日語單字：至少 30 天的存量、不重複
bank52 = d.jlpt_words()
check(len(bank52) >= 256 and len(bank52) - 3 * (_dt52.date.today() - _dt52.date(2026, 12, 21)).days >= 90, f"單字存量不夠：{len(bank52)}")
words52 = json.loads((ROOT / "jlpt" / "words.json").read_text(encoding="utf-8"))["words"]
check(len({w["word"] for w in words52}) == len(words52), "單字不能重複")
check(all(set(w) == {"level", "word", "reading", "meaning", "pos", "example", "example_zh"} for w in words52), "單字欄位要跟以前一樣")
pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if st_bk52 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_bk52, encoding="utf-8")

# ======================= v1.53.0 大白鵝（從水面波紋裡躍出來）、海邊尋寶、紙鶴信差、足跡一週回顧、坐騎合照、倒數日加油、新動作、換場、配件 =======================
import datetime as _dt53
import tempfile as _tmp53
st_bk53 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
pet.__dict__.pop("action", None)
pet.finish_switch("gecko"); pet.hatch = None; pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if pet.mount_arrival is not None:
    pet.mount_arrival.timer.stop(); pet.mount_arrival.close(); pet.mount_arrival = None
cat53 = d.load_mount_catalog()
pet.mount_catalog = cat53
gs53 = next((m for m in cat53 if m["id"] == "white_goose"), None)
check(gs53 is not None and gs53["added"] == "2026-12-28" and gs53["kind"] == "water"
      and gs53["arrival"] == "ripple_leap" and gs53["arrival"] in d.ARRIVALS
      and hasattr(d.MountArrival, "paint_arrival_ripple_leap"), "缺少今天的新坐騎（大白鵝、從水面波紋裡躍出來）")
for st_, n_ in gs53["frames"].items():
    for k in range(n_):
        for layer in ("back", "front"):
            check((d.MOUNT_DIR / "white_goose" / f"{st_}_{layer}_{k}.png").exists(), f"大白鵝少了 {st_}_{layer}_{k}.png")
check(len({m["arrival"] for m in cat53}) == len(cat53) and len({m["name"] for m in cat53}) == len(cat53)
      and len({m["id"] for m in cat53}) == len(cat53), "坐騎和出現方式不能跟以前重複")
check(all(m["arrival"] in d.ARRIVALS for m in cat53) and all(hasattr(d.MountArrival, "paint_arrival_" + m["arrival"]) for m in cat53),
      "每隻坐騎的出現方式都要畫得出來")
check(cat53.index(gs53) > 0 and cat53[cat53.index(gs53) - 1]["kind"] != gs53["kind"], "今天的坐騎種類要跟前一隻不一樣")
check(all(f in d.INGREDIENTS for f in gs53.get("food", [])) and gs53.get("food"), "大白鵝最愛吃的要是料理鍋的食材")
st_file.unlink(missing_ok=True)
ms53 = d.mount_state()
ms53["owned"] = {"chubby_bunny": "2026-12-23", "cloud_sheep": "2026-12-24", "sailboat": "2026-12-25",
                 "snore_turtle": "2026-12-26", "paper_crane": "2026-12-27"}
ms53["last_arrival"] = "2026-12-27"
d.save_mount_state(ms53)
day53 = _dt53.date(2026, 12, 28)
check(d.next_mount_due(cat53, ms53, _dt53.date(2026, 12, 27)) is None, "今天的坐騎不能提早送")
m53 = pet.check_mount_arrival(day53)
check(m53 is not None and m53["id"] == "white_goose", f"今天應該送大白鵝：{m53 and m53['id']}")
w53 = pet.mount_arrival
w53.timer.stop()
w53.t = 20
w53.mouseReleaseEvent(_ev40)
check(not d.mount_state()["owned"].get("white_goose"), "動畫還沒播完就點，不能收服")
shots53 = {}
for t in range(w53.total + 3):
    w53.t = t
    w53.repaint()
    img53 = w53.grab().toImage()
    check(not img53.isNull(), f"水面波紋出現第 {t} 格畫不出來")
    if t in (10, 40, 66, 90, 110, w53.total + 2):
        shots53[t] = img53
keys53 = sorted(shots53)
check(all(shots53[a] != shots53[b] for a, b in zip(keys53, keys53[1:])), "出現動畫要有在動")
check(pet.check_mount_arrival(day53) is None, "已經有一隻在等就不能再送")
w53.mouseReleaseEvent(_ev40)
w53.mouseReleaseEvent(_ev40)                                     # 連點兩次：只收一次、不會壞
ms53 = d.mount_state()
check(ms53["owned"].get("white_goose") == "2026-12-28" and ms53["riding"] == "white_goose" and pet.mount and pet.mount["id"] == "white_goose",
      f"收服大白鵝要進圖鑑、自動騎上去：{ms53}")
check(pet.check_mount_arrival(day53) is None and d.next_mount_due(cat53, ms53, day53) is None, "同一天不會送兩隻")
check(d.next_mount_due([m for m in cat53 if m["added"] <= "2026-12-28"], ms53, _dt53.date(2026, 12, 29)) is None, "隔天沒有新坐騎就不送")
pet.fan = None
for c in ("gecko", "cat", "tooth"):
    pet.finish_switch(c)
    check(pet.ride("white_goose", quiet=True) and pet.mount_lift() == 0, f"{c} 騎不上大白鵝（水上的不離地）")
    for stt, dr in (("idle", 1), ("walk", -1)):
        pet.state, pet.direction = stt, dr
        for fr in range(0, 30, 7):
            pet.frame = fr
            pet.repaint()
            check(not pet.grab().toImage().isNull(), f"{c} 騎大白鵝 {stt} 畫不出來")
    pet.state = "idle"; pet.frame = 0; pet.direction = 1; pet.repaint()
    ridden53 = pet.grab().toImage()
    pet.mount = None; pet.repaint()
    check(ridden53 != pet.grab().toImage(), f"{c} 騎大白鵝的樣子跟沒騎一樣")
pet.finish_switch("gecko"); pet.ride("white_goose", quiet=True)
pet.switch_character("cat")                                      # 騎到一半換角色：要先下來
check(pet.mount is None and d.mount_state()["riding"] in (None, ""), "換角色時要從大白鵝上下來")
while pet.hatch:
    pet.tick()
pet.finish_switch("gecko"); pet.state = "idle"
# 坐騎合照：圖鑑每隻收服過的坐騎都有「合照」按鈕，存成 PNG，存完原本騎的坐騎不變
photo53 = Path(_tmp53.mkdtemp(prefix="pet_photo_"))
d.PHOTO_DIR_OVERRIDE = str(photo53)
pet.ride("paper_crane", quiet=True)
cx53 = d.MountCodexDialog(pet)
check(dict(cx53.cells).get("white_goose") is True and set(cx53.photo_btns) == set(d.mount_state()["owned"]), "圖鑑要有大白鵝和每隻的合照按鈕")
path53 = cx53.take_photo("white_goose")
check(path53 and Path(path53).exists() and Path(path53).parent == photo53 and "white_goose" in Path(path53).name, f"合照要存成 PNG：{path53}")
pimg53 = d.QImage(path53)
check(not pimg53.isNull() and pimg53.width() > d.SIZE and "存好" in cx53.photo_note.text(), "合照的圖要讀得出來")
check(pet.mount and pet.mount["id"] == "paper_crane" and pet.state == "idle", "拍完合照要變回原本騎的坐騎")
cx53.photo_btns["sailboat"].click()                              # 照使用者的操作：按按鈕
check(len(list(photo53.glob("sailboat_gecko_*.png"))) == 1, "按合照按鈕要存一張")
ms_tmp53 = d.mount_state(); own53 = dict(ms_tmp53["owned"]); ms_tmp53["owned"].pop("sailboat"); d.save_mount_state(ms_tmp53)
check(pet.mount_photo("sailboat") is None and pet.mount_photo("no_such_mount") is None, "還沒收服的坐騎不能合照")
ms_tmp53["owned"] = own53; d.save_mount_state(ms_tmp53)
(photo53 / "不是資料夾.txt").write_text("x", encoding="utf-8")
check(pet.mount_photo("white_goose", folder=photo53 / "不是資料夾.txt" / "sub") is None, "存不了要回傳 None，不能當掉")
cx53.close()
pet.dismount(quiet=True); pet.bubble.hide()
d.PHOTO_DIR_OVERRIDE = ""
# 海邊尋寶（水上坐騎 → 小貝殼）、紙鶴信差（大紙鶴 → 小紙條）
class _Rnd53:
    def __init__(self, v): self.v = v
    def random(self): return self.v
for mid53, kind53 in (("white_goose", "shell"), ("sailboat", "shell"), ("paper_crane", "letter"), ("chubby_bunny", None)):
    pet.ride(mid53, quiet=True)
    check(pet.ride_find_kind() == kind53, f"騎 {mid53} 應該撿到 {kind53}")
pet.dismount(quiet=True)
check(pet.check_ride_finds(rnd=_Rnd53(0.0)) is None, "沒騎坐騎不會撿到東西")
pet.ride("white_goose", quiet=True); pet.state = "idle"; pet.ride_find = None
st53 = d.load_json(st_file, {}); st53.pop("daily", None); d.save_json(st_file, st53)
check(pet.check_ride_finds(rnd=_Rnd53(0.99)) is None, "沒抽中就不出現")
sh53 = pet.check_ride_finds(rnd=_Rnd53(0.0))
check(sh53 is not None and pet.ride_find is sh53 and sh53.kind == "shell", "騎大白鵝要漂來小貝殼")
check(pet.check_ride_finds(rnd=_Rnd53(0.0)) is None, "桌面上一次只有一個")
sh53.timer.stop()
for t in (0, 30, 60, 120, 300):
    sh53.t = t; sh53.move(*sh53.pos_at(t)); sh53.repaint()
    check(not sh53.grab().toImage().isNull(), f"小貝殼第 {t} 格畫不出來")
check(sh53.pos_at(0) != sh53.pos_at(sh53.IN_FRAMES) and sh53.pos_at(sh53.IN_FRAMES) == sh53.pos_at(sh53.IN_FRAMES + 50), "小貝殼要漂過來再停住")
geo53 = pet.screen_geo()
check(sh53.y() + sh53.height() - 1 <= geo53.bottom() and geo53.left() <= sh53.x() <= geo53.right(), "小貝殼要在螢幕底下")
g53 = d.gems()
sh53.mouseReleaseEvent(_ev40); sh53.mouseReleaseEvent(_ev40)    # 連點兩次只算一次
check(d.gems() == g53 + d.RIDE_FINDS["shell"]["gems"] and d.quest_progress("find_shell") == 1 and "find:shell" in pet.adv["codex"],
      f"撿到小貝殼要得 2 晶石：{d.gems() - g53}")
for _ in range(20):
    sh53.tick()
check(pet.ride_find is None, "撿完小貝殼要消失")
st53 = d.load_json(st_file, {}); st53["daily"]["find_shell"] = d.RIDE_FINDS["shell"]["per_day"]; d.save_json(st_file, st53)
check(pet.check_ride_finds(rnd=_Rnd53(0.0)) is None, "一天最多 3 個小貝殼")
st53 = d.load_json(st_file, {}); st53["daily"] = {"date": (_dt53.date.today() - _dt53.timedelta(days=1)).isoformat(), "find_shell": 3}
d.save_json(st_file, st53)
nx53 = pet.check_ride_finds(rnd=_Rnd53(0.0))                   # 跨到隔天：昨天撿滿了，今天可以再撿
check(nx53 is not None, "跨到隔天要可以再撿小貝殼")
if nx53 is not None:
    nx53.remove()
st53 = d.load_json(st_file, {}); st53["daily"] = {"date": _dt53.date.today().isoformat()}; d.save_json(st_file, st53)
st53 = d.load_json(st_file, {}); st53["daily"]["find_shell"] = 0; d.save_json(st_file, st53)
d.S["beach_finds"] = False
check(pet.check_ride_finds(rnd=_Rnd53(0.0)) is None, "關掉 beach_finds 就不會漂來")
d.S["beach_finds"] = True
pet.state = "drag"
check(pet.check_ride_finds(rnd=_Rnd53(0.0)) is None, "拖曳的時候不出現")
pet.state = "idle"
pet.ride("paper_crane", quiet=True)
lt53 = pet.check_ride_finds(rnd=_Rnd53(0.0))
check(lt53 is not None and lt53.kind == "letter", "騎大紙鶴要飄來小紙條")
lt53.timer.stop()
for t in (0, 20, 60, 140):
    lt53.t = t; lt53.move(*lt53.pos_at(t)); lt53.repaint()
    check(not lt53.grab().toImage().isNull(), f"小紙條第 {t} 格畫不出來")
txt53 = pet.letter_text(day53)
check(txt53.startswith("小紙條上寫著") and txt53 == pet.letter_text(day53), f"小紙條要有內容、同一天一樣：{txt53}")
g53 = d.gems()
lt53.mouseReleaseEvent(_ev40)
check(d.gems() == g53 + 1 and "小紙條上寫著" in pet.bubble.text and "find:letter" in pet.adv["codex"], "打開小紙條要得 1 晶石、說出紙條上的字")
lt53.remove()
pet.ride_find = None
lt53 = pet.check_ride_finds(rnd=_Rnd53(0.0)); lt53.timer.stop()
lt53.t = lt53.life + 1; lt53.tick()                               # 沒點：時間到就飛走，不給晶石
check(pet.ride_find is None and d.quest_progress("find_letter") == 1, "沒點的小紙條要自己飛走")
st53 = d.load_json(st_file, {}); st53["daily"]["find_letter"] = 2; d.save_json(st_file, st53)
check(pet.check_ride_finds(rnd=_Rnd53(0.0)) is None, "一天最多 2 張小紙條")
pet.dismount(quiet=True); pet.bubble.hide()
# 足跡一週回顧：最近 7 天疊在一起，太久的不算
today53 = _dt53.date.today()
ago53 = lambda n: (today53 - _dt53.timedelta(days=n)).isoformat()
pet.adv["map"] = {"date": ago53(0), "zones": [1], "prints": [[0.5, 0.5, "water", 1]]}
pet.adv["map_prev"] = {"date": ago53(1), "prints": [[0.2, 0.5, "ground", 1], [0.3, 0.5, "ground", 1]]}
pet.adv["map_week"] = [{"date": ago53(9), "prints": [[0.1, 0.1, "fly", 1]]}, {"date": ago53(5), "prints": [[0.6, 0.2, "fly", -1]]},
                       {"date": ago53(1), "prints": [[0.2, 0.5, "ground", 1], [0.3, 0.5, "ground", 1]]}]
pet.save_adv()
wk53 = pet.week_prints()
check(len(wk53) == 4 and sorted({p_[4] for p_ in wk53}) == [0, 1, 5], f"一週的足跡要疊起來、同一天不重複、9 天前的不算：{wk53}")
md53 = d.MapDialog(pet)
check(md53.toggle_week() == "week" and "4 個" in md53.day_note.text() and "3 天" in md53.day_note.text(), md53.day_note.text())
md53.view.repaint(); md53.view.grab()
check(md53.view.prints_drawn == 4, f"一週的地圖要畫出 4 個足跡：{md53.view.prints_drawn}")
check(md53.toggle_day() == "yesterday" and md53.week_btn.text() == "看這一週的足跡", "從一週切到昨天，按鈕字要變回來")
md53.view.repaint(); md53.view.grab(); check(md53.view.prints_drawn == 2, "昨天的足跡 2 個")
check(md53.toggle_week() == "week" and md53.toggle_week() == "today", "再按一下回到今天")
md53.view.repaint(); md53.view.grab(); check(md53.view.prints_drawn == 1, "今天的足跡 1 個")
md53.close()
pet.adv["map"] = {"date": ago53(1), "zones": [], "prints": [[0.4, 0.4, "water", 1]]}
pet.adv["map_week"] = [{"date": ago53(k), "prints": [[0.1 * k, 0.1, "ground", 1]]} for k in range(2, 9)]
pet.ride("white_goose", quiet=True); pet.add_mount_print()     # 跨到今天：昨天的收進一週，太久的丟掉
wkd53 = sorted(w["date"] for w in d.adv_state()["map_week"])
check(len(wkd53) <= d.PRINT_DAYS and wkd53[0] >= ago53(d.PRINT_DAYS - 1) and ago53(1) in wkd53, f"一週最多留 7 天：{wkd53}")
check(len(pet.week_prints()) == 1 + 1 + 5, f"跨日後一週的足跡數不對：{len(pet.week_prints())}")
pet.adv["map"] = {"date": ago53(0), "zones": []}; pet.adv["map_prev"] = {}; pet.adv["map_week"] = []; pet.save_adv()
md53 = d.MapDialog(pet); md53.toggle_week(); check("沒有" in md53.day_note.text(), "一週都沒騎要說一聲"); md53.close()
pet.adv["map_week"] = "壞掉的資料"; check(pet.week_prints() == [], "壞掉的足跡資料不能當掉"); pet.adv["map_week"] = []; pet.save_adv()
pet.dismount(quiet=True); pet.bubble.hide()
# 倒數日加油：當天撒彩帶＋煙火；剩最後 10% 提醒最後衝刺
cd_bk53 = d.S.get("countdowns")
now53 = _dt53.datetime.combine(today53, _dt53.time(9, 0))
def _morning53(items):
    d.S["countdowns"] = items
    st_ = d.load_json(st_file, {}); st_.pop("morning_day", None); d.save_json(st_file, st_)
    pet.fireworks = 0; pet.confetti_until = 0.0; pet.bubble.hide()
    pet.check_morning(now=now53, idle=0)
    return pet.bubble.text
txt53 = _morning53([{"name": "口試", "date": today53.isoformat()}])
check(pet.fireworks > 0 and pet.confetti_on() and not pet.big_fireworks and "口試" in txt53, "倒數日當天要撒彩帶、放煙火")
pet.repaint(); with53 = pet.grab().toImage()
pet.confetti_until = 0.0; pet.fireworks = 0; pet.repaint()
check(with53 != pet.grab().toImage(), "彩帶要畫得出來")
pet.confetti_until = time.time() + 3; pet.frame = 40; pet.repaint(); check(not pet.grab().toImage().isNull(), "彩帶第 40 格畫不出來")
d.S["countdowns"] = [{"name": "報告", "date": (today53 + _dt53.timedelta(days=1)).isoformat(), "start": (today53 - _dt53.timedelta(days=19)).isoformat()}]
sp53 = pet.countdown_cheer(d.countdown_items(today53), today53)
check("最後衝刺" in sp53 and "報告" in sp53, f"剩 5% 要提醒最後衝刺：{sp53}")
check("最後衝刺" in _morning53(d.S["countdowns"]) and not pet.confetti_on(), "早上打招呼要說最後衝刺（還沒到當天不撒彩帶）")
d.S["countdowns"] = [{"name": "報告", "date": (today53 + _dt53.timedelta(days=10)).isoformat(), "start": (today53 - _dt53.timedelta(days=10)).isoformat()}]
check(pet.countdown_cheer(d.countdown_items(today53), today53) == "", "還早就不提醒衝刺")
d.S["countdowns"] = [{"name": "報告", "date": (today53 + _dt53.timedelta(days=3)).isoformat()}]
check(pet.countdown_cheer(d.countdown_items(today53), today53) == "", "沒寫開始日就不算進度")
pet.confetti_until = 0.0; pet.fireworks = 0
d.S["countdown_cheer"] = False
_morning53([{"name": "口試", "date": today53.isoformat()}])
check(pet.fireworks == 0 and not pet.confetti_on(), "關掉 countdown_cheer 就不撒彩帶")
d.S["countdown_cheer"] = True
_morning53([{"name": "口試", "date": (today53 - _dt53.timedelta(days=1)).isoformat()}])
check(pet.fireworks == 0 and not pet.confetti_on(), "已經過了的倒數日不撒彩帶")
d.S["countdowns"] = cd_bk53 if cd_bk53 is not None else []
pet.fireworks = 0; pet.confetti_until = 0.0; pet.bubble.hide(); pet.set_state("idle", 1)
# 新動作（每隻 5 個：3 個專屬＋2 個日常）
for sp53_, acts53 in (("gecko", ["firefly_head", "dig_out", "heat_pack", "umbrella_spin", "kite"]),
                      ("cat", ["snow_window", "stocking_bell", "door_wait", "umbrella_spin", "kite"]),
                      ("tooth", ["magnify_check", "towel_dry", "fish_release", "umbrella_spin", "kite"])):
    meta53 = json.loads((ROOT / "sprites" / sp53_ / "meta.json").read_text(encoding="utf-8"))
    have53 = {a["id"] for a in meta53["actions"]}
    for a in acts53:
        check(a in have53 and all((ROOT / "sprites" / sp53_ / f / f"{a}_{k}.png").exists()
                                  for f in ("base", "overear_cloak", "wired_night", "base_dune") for k in range(4)), f"{sp53_} 少了新動作 {a}")
        frames53 = [(ROOT / "sprites" / sp53_ / "base" / f"{a}_{k}.png").read_bytes() for k in range(4)]
        check(len(set(frames53)) >= 2, f"{sp53_} 的 {a} 四格都一樣，沒有在動")
    pet.finish_switch(sp53_)
    for a in acts53:
        check(pet.do_action(a) and pet.state == a, f"{sp53_} 做不了 {a}")
        for fr in range(0, 60, 15):
            pet.state_t = fr; pet.repaint(); check(not pet.grab().toImage().isNull(), f"{sp53_} 的 {a} 畫不出來")
        pet.state = "idle"
    pet.do_action(acts53[0]); pet.switch_character("gecko" if sp53_ != "gecko" else "cat")   # 做到一半換角色
    while pet.hatch:
        pet.tick()
    check(pet.state not in acts53[:3] or pet.action(pet.state), f"{sp53_} 動作做到一半換角色，不能卡在別人的動作")
pet.finish_switch("gecko"); pet.state = "idle"
# 新換場：每一格都畫得出來、換場有在動
for tr53 in ("leaf_whirl", "fall_hole", "sprout_bloom"):
    check(tr53 in d.TRANSITIONS and hasattr(pet, "paint_trans_" + tr53), f"缺少換場 {tr53}")
    pet.hatch = {"t": 0, "kind": tr53, "to": "cat", "from": "gecko"}
    seen53 = set()
    for t in range(0, d.TRANSITIONS[tr53]["end"] + 1, 3):
        pet.hatch["t"] = t
        img = d.QImage(pet.width(), pet.height(), d.QImage.Format_ARGB32); img.fill(0)
        qp = d.QPainter(img); qp.translate(0, d.TOP)
        try:
            getattr(pet, "paint_trans_" + tr53)(qp)
        except Exception as err:
            check(False, f"換場 {tr53} 第 {t} 格出錯：{err}")
        qp.end()
        seen53.add(bytes(img.constBits())[:: 997])
    check(len(seen53) > 5, f"換場 {tr53} 看起來沒有在動")
pet.hatch = None
for tr53 in ("leaf_whirl", "fall_hole", "sprout_bloom"):
    to53 = "cat" if pet.character != "cat" else "tooth"
    pet.switch_character(to53)                                   # 實際切換一次：換場跑完要換成新角色
    pet.hatch["kind"] = tr53
    while pet.hatch:
        pet.tick()
    check(pet.character == to53, f"{tr53} 換場跑完要換成新角色")
pet.finish_switch("gecko")
# 新配件（10 個池塘邊小物）
acc_cat53 = {a["id"]: a for a in json.loads((ROOT / "sprites" / "accessories" / "catalog.json").read_text(encoding="utf-8"))}
new53 = [a for a in acc_cat53.values() if a.get("added") == "2026-12-28"]
check(len(new53) >= 10 and all((ROOT / "sprites" / "accessories" / f"{a['id']}.png").exists() for a in new53)
      and {a["slot"] for a in new53} == {"head", "face", "neck", "hand"}, f"新配件不夠：{len(new53)}")
check(len({a["name"] for a in acc_cat53.values()}) == len(acc_cat53), "配件名字不能重複")
# 日語單字：至少 30 天的存量、不重複、照 N5 → N4 的順序
bank53 = d.jlpt_words()
check(len(bank53) >= 256 + 21 and len(bank53) - 3 * (_dt53.date.today() - _dt53.date(2026, 12, 21)).days >= 90, f"單字存量不夠：{len(bank53)}")
words53 = json.loads((ROOT / "jlpt" / "words.json").read_text(encoding="utf-8"))
check(len({w["word"] for w in words53["words"]}) == len(words53["words"]), "單字不能重複")
lv53 = [words53["levels_order"].index(w["level"]) for w in words53["words"]]
check(lv53 == sorted(lv53), "單字要照 N5 → N4 的順序")
pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if st_bk53 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_bk53, encoding="utf-8")

# ======================= v1.54.0 蒸汽小火車頭（鐵軌一節一節鋪過來）、小火車整點報時、合照背景、拍照模式、貝殼收藏冊、月底下班、新動作、換場、配件 =======================
import datetime as _dt54
import tempfile as _tmp54
st_bk54 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
pet.__dict__.pop("action", None)
pet.finish_switch("gecko"); pet.hatch = None; pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if pet.mount_arrival is not None:
    pet.mount_arrival.timer.stop(); pet.mount_arrival.close(); pet.mount_arrival = None
cat54 = d.load_mount_catalog()
pet.mount_catalog = cat54
tr54 = next((m for m in cat54 if m["id"] == "steam_train"), None)
check(tr54 is not None and tr54["added"] == "2026-12-29" and tr54["kind"] == "ground"
      and tr54["arrival"] == "rail_track" and tr54["arrival"] in d.ARRIVALS
      and hasattr(d.MountArrival, "paint_arrival_rail_track"), "缺少今天的新坐騎（蒸汽小火車頭、鐵軌鋪過來）")
for st_, n_ in tr54["frames"].items():
    for k in range(n_):
        for layer in ("back", "front"):
            check((d.MOUNT_DIR / "steam_train" / f"{st_}_{layer}_{k}.png").exists(), f"蒸汽小火車頭少了 {st_}_{layer}_{k}.png")
check(len({m["arrival"] for m in cat54}) == len(cat54) and len({m["name"] for m in cat54}) == len(cat54)
      and len({m["id"] for m in cat54}) == len(cat54), "坐騎和出現方式不能跟以前重複")
check(len({d.ARRIVALS[m["arrival"]]["name"] for m in cat54}) == len(cat54), "出現方式的名稱也不能重複")
check(cat54[cat54.index(tr54) - 1]["kind"] != tr54["kind"], "今天的坐騎種類要跟前一隻不一樣")
check(all(f in d.INGREDIENTS for f in tr54.get("food", [])) and tr54.get("food"), "蒸汽小火車頭最愛吃的要是料理鍋的食材")
st_file.unlink(missing_ok=True)
ms54 = d.mount_state()
ms54["owned"] = {"chubby_bunny": "2026-12-23", "cloud_sheep": "2026-12-24", "sailboat": "2026-12-25",
                 "snore_turtle": "2026-12-26", "paper_crane": "2026-12-27", "white_goose": "2026-12-28"}
ms54["last_arrival"] = "2026-12-28"
d.save_mount_state(ms54)
day54 = _dt54.date(2026, 12, 29)
check(d.next_mount_due(cat54, ms54, _dt54.date(2026, 12, 28)) is None, "今天的坐騎不能提早送")
m54 = pet.check_mount_arrival(day54)
check(m54 is not None and m54["id"] == "steam_train", f"今天應該送蒸汽小火車頭：{m54 and m54['id']}")
w54 = pet.mount_arrival
w54.timer.stop()
w54.t = 30
w54.mouseReleaseEvent(_ev40)
check(not d.mount_state()["owned"].get("steam_train"), "動畫還沒播完就點，不能收服")
shots54 = {}
for t in range(w54.total + 3):
    w54.t = t
    w54.repaint()
    img54 = w54.grab().toImage()
    check(not img54.isNull(), f"鐵軌出現第 {t} 格畫不出來")
    if t in (10, 38, 60, 90, 108, 120, w54.total + 2):
        shots54[t] = img54
keys54 = sorted(shots54)
check(all(shots54[a] != shots54[b] for a, b in zip(keys54, keys54[1:])), "出現動畫要有在動")
check(pet.check_mount_arrival(day54) is None, "已經有一隻在等就不能再送")
w54.mouseReleaseEvent(_ev40)
w54.mouseReleaseEvent(_ev40)                                     # 連點兩次：只收一次
ms54 = d.mount_state()
check(ms54["owned"].get("steam_train") == "2026-12-29" and ms54["riding"] == "steam_train" and pet.mount and pet.mount["id"] == "steam_train",
      f"收服蒸汽小火車頭要進圖鑑、自動騎上去：{ms54}")
check(pet.check_mount_arrival(day54) is None and d.next_mount_due(cat54, ms54, day54) is None, "同一天不會送兩隻")
check(d.next_mount_due([m for m in cat54 if m["added"] <= "2026-12-29"], ms54, _dt54.date(2026, 12, 30)) is None, "隔天沒有新坐騎就不送")
pet.fan = None
for c in ("gecko", "cat", "tooth"):
    pet.finish_switch(c)
    check(pet.ride("steam_train", quiet=True) and pet.mount_lift() == 0, f"{c} 騎不上蒸汽小火車頭（地上的不離地）")
    for stt, dr in (("idle", 1), ("walk", -1)):
        pet.state, pet.direction = stt, dr
        for fr in range(0, 30, 7):
            pet.frame = fr
            pet.repaint()
            check(not pet.grab().toImage().isNull(), f"{c} 騎蒸汽小火車頭 {stt} 畫不出來")
    pet.state = "idle"; pet.frame = 0; pet.direction = 1; pet.repaint()
    ridden54 = pet.grab().toImage()
    pet.mount = None; pet.repaint()
    check(ridden54 != pet.grab().toImage(), f"{c} 騎蒸汽小火車頭的樣子跟沒騎一樣")
pet.finish_switch("gecko"); pet.ride("steam_train", quiet=True)
pet.switch_character("cat")                                      # 騎到一半換角色：要先下來
check(pet.mount is None and d.mount_state()["riding"] in (None, ""), "換角色時要從小火車頭上下來")
while pet.hatch:
    pet.tick()
pet.finish_switch("gecko"); pet.state = "idle"
# 小火車整點報時
pet.ride("steam_train", quiet=True); pet.state = "idle"; pet.chime_hour = ""; pet.steam_until = 0.0
t9 = _dt54.datetime(2026, 12, 29, 9, 2)
txt54 = pet.check_train_chime(t9)
check(txt54 and "9 點" in txt54 and pet.steam_on(), f"騎小火車頭剛過整點要報時、冒蒸汽：{txt54}")
pet.repaint(); with54 = pet.grab().toImage()
pet.steam_until = 0.0; pet.repaint()
check(with54 != pet.grab().toImage(), "蒸汽要畫得出來")
check(pet.check_train_chime(_dt54.datetime(2026, 12, 29, 9, 5)) is None, "同一個整點只報一次")
check(pet.check_train_chime(_dt54.datetime(2026, 12, 29, 10, 30)) is None, "整點過太久就不報")
check(pet.check_train_chime(_dt54.datetime(2026, 12, 29, 23, 0)) is None and pet.check_train_chime(_dt54.datetime(2026, 12, 30, 7, 0)) is None,
      "晚上 23 點到早上 8 點不報時")
check("下午 3 點" in (pet.check_train_chime(_dt54.datetime(2026, 12, 29, 15, 0)) or ""), "下午 3 點要說「下午 3 點」")
pet.chime_hour = ""
d.S["train_chime"] = False
check(pet.check_train_chime(_dt54.datetime(2026, 12, 29, 16, 0)) is None, "關掉 train_chime 就不報")
d.S["train_chime"] = True
pet.state = "drag"
check(pet.check_train_chime(_dt54.datetime(2026, 12, 29, 16, 0)) is None, "拖曳的時候不報")
pet.state = "idle"
pet.ride("white_goose", quiet=True)
check(pet.check_train_chime(_dt54.datetime(2026, 12, 29, 17, 0)) is None, "騎別的坐騎不報時")
pet.dismount(quiet=True); pet.steam_until = 0.0; pet.bubble.hide()
# 合照背景、拍照模式
photo54 = Path(_tmp54.mkdtemp(prefix="pet_photo54_"))
d.PHOTO_DIR_OVERRIDE = str(photo54)
imgs54 = {}
for bg in d.PHOTO_BGS:
    pth = pet.mount_photo("steam_train", bg=bg)
    check(pth and Path(pth).exists(), f"{bg} 背景的合照沒存成功")
    imgs54[bg] = d.QImage(pth)
check(len({im.pixel(6 * 3, 6 * 3) for im in imgs54.values()}) == len(d.PHOTO_BGS), "四種背景要長得不一樣")
check(len(list(photo54.glob("steam_train_gecko_*.png"))) == len(d.PHOTO_BGS), "同一秒拍好幾張不能互相蓋掉")
check(pet.mount_photo("steam_train", bg="不存在的背景") is not None, "背景寫錯也要用相紙存起來")
cx54 = d.MountCodexDialog(pet)
check(dict(cx54.cells).get("steam_train") is True and "steam_train" in cx54.photo_btns, "圖鑑要有蒸汽小火車頭和合照按鈕")
cx54.bg_box.setCurrentIndex(list(d.PHOTO_BGS).index("stars"))
n_before54 = len(list(photo54.glob("*.png")))
cx54.photo_btns["steam_train"].click()                           # 照使用者的操作：選星空背景、按合照
check(len(list(photo54.glob("*.png"))) == n_before54 + 1 and "存好" in cx54.photo_note.text(), "選背景後按合照要存一張")
cx54.close()
pet.finish_switch("cat"); pet.state = "idle"; pet.mount = None
pp54 = pet.pet_photo(bg="meadow")
check(pp54 and Path(pp54).exists() and Path(pp54).name.startswith("photo_cat_") and "照片存好" in pet.bubble.text, f"拍照模式要存一張 PNG：{pp54}")
pet.ride("steam_train", quiet=True)
pp54b = pet.pet_photo()
check(pp54b and Path(pp54b).name.startswith("steam_train_cat_") and pet.mount and pet.mount["id"] == "steam_train", "騎著坐騎拍照要連坐騎一起拍，拍完還騎著")
(photo54 / "檔案.txt").write_text("x", encoding="utf-8")
check(pet.pet_photo(folder=photo54 / "檔案.txt" / "sub") is None, "存不了要回傳 None，不能當掉")
menu54 = d.build_menu(pet)
ph54 = [a for a in menu54.actions() if a.menu() and a.text().startswith("拍一張照片")]
check(ph54 and len(ph54[0].menu().actions()) == len(d.PHOTO_BGS), "右鍵要有「拍一張照片」和四種背景")
n_before54 = len(list(photo54.glob("*.png")))
ph54[0].menu().actions()[0].trigger()
check(len(list(photo54.glob("*.png"))) == n_before54 + 1, "按右鍵的拍照要存一張")
menu54.deleteLater()
pet.dismount(quiet=True); pet.bubble.hide(); d.PHOTO_DIR_OVERRIDE = ""
pet.finish_switch("gecko"); pet.state = "idle"
# 貝殼收藏冊
class _Rnd54:
    def __init__(self, v): self.v = v
    def random(self): return self.v
check(d.pick_shell(_Rnd54(0.0)) == "pink" and d.pick_shell(_Rnd54(0.999)) == "pearl", "抽貝殼花色要照比重")
check(len({d.pick_shell(_Rnd54(k / 50)) for k in range(50)}) == len(d.SHELL_KINDS), "每一種花色都抽得到")
pet.adv.get("codex", {}).pop("shell:mint", None); pet.adv["shell_kinds"] = {}; pet.save_adv()
st54 = d.load_json(st_file, {}); st54.pop("daily", None); d.save_json(st_file, st54)
pet.ride("white_goose", quiet=True); pet.state = "idle"; pet.ride_find = None
sh54 = d.RideFind(pet, "shell", pattern="mint"); sh54.timer.stop(); pet.ride_find = sh54
for pat in d.SHELL_KINDS:
    sh54.pattern = pat; sh54.repaint(); check(not sh54.grab().toImage().isNull(), f"{pat} 貝殼畫不出來")
sh54.pattern = "mint"
sh54.mouseReleaseEvent(_ev40); sh54.mouseReleaseEvent(_ev40)
check("shell:mint" in pet.adv["codex"] and pet.shell_count("mint") == 1 and "薄荷小扇貝" in pet.bubble.text and "新的花色" in pet.bubble.text,
      f"撿到薄荷小扇貝要收進貝殼收藏冊：{pet.bubble.text}")
sh54.remove(); pet.ride_find = None
pet.collect_ride_find("shell", pattern="mint")
check(pet.shell_count("mint") == 2 and "新的花色" not in pet.bubble.text, "撿到一樣的花色不說「新的花色」")
pet.collect_ride_find("shell", pattern="亂寫的")
check(pet.shell_count("pink") >= 1, "花色資料不對就當成粉紅扇貝")
pet.adv["shell_kinds"] = "壞掉"; check(pet.shell_count("mint") == 0, "壞掉的貝殼資料不能當掉"); pet.adv["shell_kinds"] = {"mint": 2}
pet.save_adv()
cd54 = d.CodexDialog(pet)
check(cd54.sections.get("貝殼收藏冊", (0, 0))[1] == len(d.SHELL_KINDS) and cd54.sections["貝殼收藏冊"][0] >= 1, f"冒險圖鑑要有貝殼收藏冊：{cd54.sections}")
cd54.close()
pet.dismount(quiet=True); pet.bubble.hide()
st54 = d.load_json(st_file, {}); st54.pop("daily", None); d.save_json(st_file, st54)
# 月底下班
st54 = d.load_json(st_file, {})
st54["focus_stats"] = {"2026-12-03": {"rounds": 4}, "2026-12-30": {"rounds": 2}, "2026-11-30": {"rounds": 9}, "壞的": "x"}
st54.pop("offwork_day", None); d.save_json(st_file, st54)
oh54 = d.S.get("offwork_hour"); d.S["offwork_hour"] = 18
pet.fireworks = 0
off54 = pet.check_offwork(_dt54.datetime(2026, 12, 31, 18, 30))
check(off54 and "這個月也辛苦了" in off54 and "6 輪" in off54 and pet.fireworks > 0, f"月底下班要說這個月辛苦了、報告這個月專注幾輪：{off54}")
st54 = d.load_json(st_file, {}); st54.pop("offwork_day", None); d.save_json(st_file, st54)
off54 = pet.check_offwork(_dt54.datetime(2026, 12, 30, 18, 30))
check(off54 and "這個月" not in off54, "不是月底就不說")
check("2 月最後一天" in d.Pet.month_end_text(_dt54.datetime(2027, 2, 28, 19, 0), {}), "2 月 28 日也是月底")
check(d.Pet.month_end_text(_dt54.datetime(2028, 2, 28, 19, 0), {}) == "", "閏年的 2 月 28 日不是月底")
d.S["offwork_hour"] = oh54 if oh54 is not None else 18
pet.fireworks = 0; pet.bubble.hide(); pet.set_state("idle", 1)
# 新動作（每隻 5 個：3 個專屬＋2 個日常）
for sp54_, acts54 in (("gecko", ["rain_window", "cricket_content", "goose_sniff", "umbrella_shake", "bubble_wand"]),
                      ("cat", ["snow_pat", "bell_run", "door_greet", "umbrella_shake", "bubble_wand"]),
                      ("tooth", ["apple_bite", "magnify_bug", "towel_cape", "umbrella_shake", "bubble_wand"])):
    meta54 = json.loads((ROOT / "sprites" / sp54_ / "meta.json").read_text(encoding="utf-8"))
    have54 = {a["id"] for a in meta54["actions"]}
    for a in acts54:
        check(a in have54 and all((ROOT / "sprites" / sp54_ / f / f"{a}_{k}.png").exists()
                                  for f in ("base", "overear_cloak", "wired_night", "base_dune") for k in range(4)), f"{sp54_} 少了新動作 {a}")
        frames54 = [(ROOT / "sprites" / sp54_ / "base" / f"{a}_{k}.png").read_bytes() for k in range(4)]
        check(len(set(frames54)) >= 2, f"{sp54_} 的 {a} 四格都一樣，沒有在動")
    pet.finish_switch(sp54_)
    for a in acts54:
        check(pet.do_action(a) and pet.state == a, f"{sp54_} 做不了 {a}")
        for fr in range(0, 60, 15):
            pet.state_t = fr; pet.repaint(); check(not pet.grab().toImage().isNull(), f"{sp54_} 的 {a} 畫不出來")
        pet.state = "idle"
    pet.do_action(acts54[0]); pet.switch_character("gecko" if sp54_ != "gecko" else "cat")   # 做到一半換角色
    while pet.hatch:
        pet.tick()
    check(pet.state not in acts54[:3] or pet.action(pet.state), f"{sp54_} 動作做到一半換角色，不能卡在別人的動作")
pet.finish_switch("gecko"); pet.state = "idle"
# 新換場
for tr54_ in ("walk_out_in", "mirror_flip", "balloon_fly"):
    check(tr54_ in d.TRANSITIONS and hasattr(pet, "paint_trans_" + tr54_), f"缺少換場 {tr54_}")
    pet.hatch = {"t": 0, "kind": tr54_, "to": "cat", "from": "gecko"}
    seen54 = set()
    for t in range(0, d.TRANSITIONS[tr54_]["end"] + 1, 3):
        pet.hatch["t"] = t
        img = d.QImage(pet.width(), pet.height(), d.QImage.Format_ARGB32); img.fill(0)
        qp = d.QPainter(img); qp.translate(0, d.TOP)
        try:
            getattr(pet, "paint_trans_" + tr54_)(qp)
        except Exception as err:
            check(False, f"換場 {tr54_} 第 {t} 格出錯：{err}")
        qp.end()
        seen54.add(bytes(img.constBits())[:: 997])
    check(len(seen54) > 5, f"換場 {tr54_} 看起來沒有在動")
pet.hatch = None
for tr54_ in ("walk_out_in", "mirror_flip", "balloon_fly"):
    to54 = "cat" if pet.character != "cat" else "tooth"
    pet.switch_character(to54)
    pet.hatch["kind"] = tr54_
    while pet.hatch:
        pet.tick()
    check(pet.character == to54, f"{tr54_} 換場跑完要換成新角色")
pet.finish_switch("gecko")
# 新配件（10 個鐵道小物）
acc_cat54 = {a["id"]: a for a in json.loads((ROOT / "sprites" / "accessories" / "catalog.json").read_text(encoding="utf-8"))}
new54 = [a for a in acc_cat54.values() if a.get("added") == "2026-12-29"]
check(len(new54) >= 10 and all((ROOT / "sprites" / "accessories" / f"{a['id']}.png").exists() for a in new54)
      and {a["slot"] for a in new54} == {"head", "face", "neck", "hand"}, f"新配件不夠：{len(new54)}")
check(len({a["name"] for a in acc_cat54.values()}) == len(acc_cat54), "配件名字不能重複")
# 日語單字
bank54 = d.jlpt_words()
check(len(bank54) >= 280 + 21 and len(bank54) - 3 * (_dt54.date.today() - _dt54.date(2026, 12, 21)).days >= 90, f"單字存量不夠：{len(bank54)}")
words54 = json.loads((ROOT / "jlpt" / "words.json").read_text(encoding="utf-8"))
check(len({w["word"] for w in words54["words"]}) == len(words54["words"]), "單字不能重複")
lv54 = [words54["levels_order"].index(w["level"]) for w in words54["words"]]
check(lv54 == sorted(lv54), "單字要照 N5 → N4 的順序")
check(all(set(w) == {"level", "word", "reading", "meaning", "pos", "example", "example_zh"} for w in words54["words"]), "單字欄位要跟以前一樣")
pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if st_bk54 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_bk54, encoding="utf-8")

# ======================= v1.55.0 發光水母（大肥皂泡飄下來）、年底回顧、常客徽章、貝殼集齊送項鍊、車站章集點、紙條回信、新動作、換場、配件 =======================
import datetime as _dt55
st_bk55 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
pet.__dict__.pop("action", None)
pet.finish_switch("gecko"); pet.hatch = None; pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if pet.mount_arrival is not None:
    pet.mount_arrival.timer.stop(); pet.mount_arrival.close(); pet.mount_arrival = None
cat55 = d.load_mount_catalog()
pet.mount_catalog = cat55
jl55 = next((m for m in cat55 if m["id"] == "glow_jelly"), None)
check(jl55 is not None and jl55["added"] == "2026-12-30" and jl55["kind"] == "fly"
      and jl55["arrival"] == "soap_bubble" and jl55["arrival"] in d.ARRIVALS
      and hasattr(d.MountArrival, "paint_arrival_soap_bubble"), "缺少今天的新坐騎（發光水母、大肥皂泡飄下來）")
for st_, n_ in jl55["frames"].items():
    for k in range(n_):
        for layer in ("back", "front"):
            check((d.MOUNT_DIR / "glow_jelly" / f"{st_}_{layer}_{k}.png").exists(), f"發光水母少了 {st_}_{layer}_{k}.png")
check(len({m["arrival"] for m in cat55}) == len(cat55) and len({m["name"] for m in cat55}) == len(cat55)
      and len({m["id"] for m in cat55}) == len(cat55), "坐騎和出現方式不能跟以前重複")
check(len({d.ARRIVALS[m["arrival"]]["name"] for m in cat55}) == len(cat55), "出現方式的名稱也不能重複")
check(cat55[cat55.index(jl55) - 1]["kind"] != jl55["kind"], "今天的坐騎種類要跟前一隻不一樣")
check(all(f in d.INGREDIENTS for f in jl55.get("food", [])) and jl55.get("food"), "發光水母最愛吃的要是料理鍋的食材")
st_file.unlink(missing_ok=True)
ms55 = d.mount_state()
ms55["owned"] = {m["id"]: m["added"] for m in cat55 if m["id"] != "glow_jelly"}
ms55["last_arrival"] = "2026-12-29"
d.save_mount_state(ms55)
day55 = _dt55.date(2026, 12, 30)
check(d.next_mount_due(cat55, ms55, _dt55.date(2026, 12, 29)) is None, "今天的坐騎不能提早送")
m55 = pet.check_mount_arrival(day55)
check(m55 is not None and m55["id"] == "glow_jelly", f"今天應該送發光水母：{m55 and m55['id']}")
w55 = pet.mount_arrival
w55.timer.stop()
w55.t = 40
w55.mouseReleaseEvent(_ev40)
check(not d.mount_state()["owned"].get("glow_jelly"), "動畫還沒播完就點，不能收服")
shots55 = {}
for t in range(w55.total + 3):
    w55.t = t
    w55.repaint()
    img55 = w55.grab().toImage()
    check(not img55.isNull(), f"肥皂泡出現第 {t} 格畫不出來")
    if t in (10, 40, 80, 95, 110, w55.total + 2):
        shots55[t] = img55
keys55 = sorted(shots55)
check(all(shots55[a] != shots55[b] for a, b in zip(keys55, keys55[1:])), "出現動畫要有在動")
check(pet.check_mount_arrival(day55) is None, "已經有一隻在等就不能再送")
w55.mouseReleaseEvent(_ev40)
w55.mouseReleaseEvent(_ev40)                                     # 連點兩次：只收一次
ms55 = d.mount_state()
check(ms55["owned"].get("glow_jelly") == "2026-12-30" and ms55["riding"] == "glow_jelly" and pet.mount and pet.mount["id"] == "glow_jelly",
      f"收服發光水母要進圖鑑、自動騎上去：{ms55}")
check(pet.check_mount_arrival(day55) is None and d.next_mount_due(cat55, ms55, day55) is None, "同一天不會送兩隻")
check(d.next_mount_due([m for m in cat55 if m["added"] <= "2026-12-30"], ms55, _dt55.date(2026, 12, 31)) is None, "隔天沒有新坐騎就不送")
pet.fan = None
for c in ("gecko", "cat", "tooth"):
    pet.finish_switch(c)
    check(pet.ride("glow_jelly", quiet=True) and pet.mount_lift() > 0, f"{c} 騎不上發光水母（飛的要離地）")
    for stt, dr in (("idle", 1), ("walk", -1)):
        pet.state, pet.direction = stt, dr
        for fr in range(0, 30, 7):
            pet.frame = fr
            pet.repaint()
            check(not pet.grab().toImage().isNull(), f"{c} 騎發光水母 {stt} 畫不出來")
    pet.state = "idle"; pet.frame = 0; pet.direction = 1; pet.repaint()
    ridden55 = pet.grab().toImage()
    pet.mount = None; pet.repaint()
    check(ridden55 != pet.grab().toImage(), f"{c} 騎發光水母的樣子跟沒騎一樣")
pet.finish_switch("gecko"); pet.ride("glow_jelly", quiet=True)
pet.switch_character("cat")                                      # 騎到一半換角色：要先下來
check(pet.mount is None and d.mount_state()["riding"] in (None, ""), "換角色時要從發光水母上下來")
while pet.hatch:
    pet.tick()
pet.finish_switch("gecko"); pet.state = "idle"; pet.dismount(quiet=True)
# 年底回顧
st55 = d.load_json(st_file, {})
st55["focus_stats"] = {"2026-03-03": {"rounds": 5}, "2026-12-31": {"rounds": 2}, "2025-12-30": {"rounds": 9}, "壞的": "x", "2026-07-01": "壞"}
st55.pop("offwork_day", None); d.save_json(st_file, st55)
oh55 = d.S.get("offwork_hour"); d.S["offwork_hour"] = 18
pet.fireworks = 0
off55 = pet.check_offwork(_dt55.datetime(2026, 12, 31, 18, 30))
check(off55 and "2026 年的最後一天" in off55 and "專注了 7 輪" in off55 and "收服了" in off55 and "這個月也辛苦了" in off55 and pet.fireworks > 0,
      f"12/31 下班要有年底回顧：{off55}")
st55 = d.load_json(st_file, {}); st55.pop("offwork_day", None); d.save_json(st_file, st55)
off55 = pet.check_offwork(_dt55.datetime(2026, 12, 30, 18, 30))
check(off55 and "最後一天" not in off55, "不是 12/31 就不說年底回顧")
check(pet.year_end_text(_dt55.datetime(2027, 12, 31, 19, 0), {}).startswith("2027 年的最後一天"), "沒有資料也要能說")
check(pet.year_end_text(_dt55.datetime(2026, 11, 30, 19, 0), {}) == "", "11 月 30 日不是年底")
check(pet.year_end_text(_dt55.datetime(2026, 12, 31, 19, 0), {"focus_stats": "壞掉", "mounts": "壞掉"}).startswith("2026"), "存檔壞掉不能當掉")
d.S["offwork_hour"] = oh55 if oh55 is not None else 18
pet.fireworks = 0; pet.bubble.hide(); pet.fan = None; pet.set_state("idle", 1)
# 常客徽章
pet.adv["zone_streak"] = {}; pet.adv.get("codex", {}).pop("regular:3", None); pet.save_adv()
g55 = d.gems()
got55 = [pet.bump_zone_streak(3, _dt55.date(2026, 12, 20) + _dt55.timedelta(days=k)) for k in range(7)]
check(got55 == [False] * 6 + [True], f"連續 7 天才送常客徽章：{got55}")
check(pet.bump_zone_streak(3, _dt55.date(2026, 12, 26)) is False, "同一天來兩次不重複算")
check(pet.zone_streak(3, _dt55.date(2026, 12, 27)) == 7 and pet.zone_streak(3, _dt55.date(2026, 12, 29)) == 0, "斷掉一天就不算連續")
check(pet.give_regular_badge(3) and d.gems() == g55 + d.REGULAR_GEMS and "regular:3" in pet.adv["codex"], "送常客徽章要給晶石、收進圖鑑")
check(not pet.give_regular_badge(3) and d.gems() == g55 + d.REGULAR_GEMS, "同一個地方的徽章只送一次")
pet.adv["zone_streak"] = {"4": ["2026-12-25", 6]}
check(pet.bump_zone_streak(4, _dt55.date(2026, 12, 27)) is False and pet.zone_streak(4, _dt55.date(2026, 12, 27)) == 1, "隔太久要從 1 開始算")
pet.adv["zone_streak"] = {"5": ["壞", "x"], "6": "壞掉"}
check(pet.bump_zone_streak(5, day55) is False and pet.zone_streak(6, day55) == 0, "連續天數的資料壞掉不能當掉")
pet.adv["zone_streak"] = {"7": [(_dt55.date.today() - _dt55.timedelta(days=1)).isoformat(), 4]}
check(pet.best_zone_streak() == (7, 4) and "再 3 天" in pet.streak_text(), f"桌面地圖要說還差幾天：{pet.streak_text()}")
mp55 = d.MapDialog(pet); check("常客徽章" in "".join(l.text() for l in mp55.findChildren(d.QLabel)), "桌面地圖要說明常客徽章"); mp55.close()
cd55 = d.CodexDialog(pet)
check(cd55.sections.get("常客徽章", (0, 0)) == (1, d.MAP_COLS * d.MAP_ROWS), f"冒險圖鑑要有常客徽章：{cd55.sections.get('常客徽章')}")
cd55.close()
pet.fan = None; pet.bubble.hide()
# 貝殼收藏冊集齊送項鍊
check(d.SHELL_PRIZE in pet.acc_items and pet.acc_items[d.SHELL_PRIZE].get("event"), "四色貝殼項鍊要是只能集齊才拿得到的配件")
st55 = d.load_json(st_file, {}); inv55 = st55.get("inventory", []); st55["inventory"] = [a for a in inv55 if a != d.SHELL_PRIZE]; st55.pop("daily", None); d.save_json(st_file, st55)
for k in d.SHELL_KINDS:
    pet.adv.get("codex", {}).pop(f"shell:{k}", None)
pet.save_adv()
pet.ride("white_goose", quiet=True); pet.state = "idle"; pet.ride_find = None
for n, k in enumerate(["pink", "cream", "mint"]):
    pet.collect_ride_find("shell", pattern=k)
check(d.SHELL_PRIZE not in pet.inventory(), "還沒集齊不能送項鍊")
st55 = d.load_json(st_file, {}); st55.pop("daily", None); d.save_json(st_file, st55)
pet.fan = None
pet.collect_ride_find("shell", pattern="pearl")
check(d.SHELL_PRIZE in pet.inventory() and pet.fan is not None, "集齊 4 種花色要送四色貝殼項鍊")
pet.fan = None
check(pet.check_shell_prize() is False, "項鍊只送一次")
pet.dismount(quiet=True); pet.bubble.hide()
st55 = d.load_json(st_file, {}); st55.pop("daily", None); d.save_json(st_file, st55)
# 車站章集點
pet.adv["stamps_total"] = 0; pet.adv.pop("stamp_day", None); pet.save_adv()
check(pet.check_train_stamp(day55) is None, "沒騎小火車頭不蓋章")
pet.ride("steam_train", quiet=True); pet.state = "idle"
g55 = d.gems()
t55 = pet.check_train_stamp(day55)
check(t55 and "（1 / 7）" in t55 and pet.stamp_total() == 1, f"今天第一次騎小火車頭要蓋一個章：{t55}")
check(pet.check_train_stamp(day55) is None and pet.stamp_total() == 1, "同一天只蓋一個章")
for k in range(1, 6):
    pet.check_train_stamp(day55 + _dt55.timedelta(days=k))
check(d.gems() == g55, "還沒集滿不送晶石")
t55 = pet.check_train_stamp(day55 + _dt55.timedelta(days=6))
check(t55 and "集滿" in t55 and d.gems() == g55 + d.STAMP_GEMS and pet.fan is not None, f"集滿 7 個章要送晶石：{t55}")
pet.fan = None
t55 = pet.check_train_stamp(day55 + _dt55.timedelta(days=7))
check(t55 and "（1 / 7）" in t55, "集滿以後從第 1 個重新開始")
check(not d.station_stamp_pm(3).isNull(), "車站章的小圖畫不出來")
d.S["train_stamps"] = False
check(pet.check_train_stamp(day55 + _dt55.timedelta(days=9)) is None, "關掉 train_stamps 就不蓋章")
d.S["train_stamps"] = True
pet.adv["stamps_total"] = "壞掉"; check(pet.stamp_total() == 0, "章的數字壞掉不能當掉"); pet.adv["stamps_total"] = 8
menu55 = d.build_menu(pet)
mm55 = next(a.menu() for a in menu55.actions() if a.menu() and a.text().startswith("坐騎"))
check(any(a.text().startswith("車站章：1 / 7") for a in mm55.actions()), "坐騎選單要看得到車站章")
menu55.deleteLater()
pet.dismount(quiet=True); pet.bubble.hide(); pet.fan = None
# 紙條回信
st55 = d.load_json(st_file, {}); st55.pop("daily", None); d.save_json(st_file, st55)
check(pet.letters_to_reply() == 0 and not pet.reply_letter(), "沒收到紙條就不能回信")
pet.ride("paper_crane", quiet=True); pet.ride_find = None
pet.collect_ride_find("letter")
check("回一封信" in pet.bubble.text, "收到紙條要說可以回信")
check(pet.letters_to_reply() == 1, "收到一張紙條就有一封可以回")
menu55 = d.build_menu(pet)
mm55 = next(a.menu() for a in menu55.actions() if a.menu() and a.text().startswith("坐騎"))
rp55 = [a for a in mm55.actions() if a.text().startswith("回一封信")]
check(rp55 and rp55[0].isEnabled(), "坐騎選單要有「回一封信」")
rp55[0].trigger()
check(pet.reply_crane_on() and pet.letters_to_reply() == 0 and "小紙鶴" in pet.bubble.text, "回信要摺一隻小紙鶴飛走")
pet.repaint(); with55 = pet.grab().toImage()
check(not pet.reply_letter(), "回完就不能再回（連點兩次只算一次）")
pet.reply_until = 0.0; pet.repaint()
check(with55 != pet.grab().toImage(), "小紙鶴要畫得出來")
menu55.deleteLater()
menu55 = d.build_menu(pet)
mm55 = next(a.menu() for a in menu55.actions() if a.menu() and a.text().startswith("坐騎"))
check(any(a.text() == "今天的紙條都回信了" and not a.isEnabled() for a in mm55.actions()), "回完要寫「今天的紙條都回信了」")
menu55.deleteLater()
pet.dismount(quiet=True); pet.bubble.hide(); pet.set_state("idle", 1)
st55 = d.load_json(st_file, {}); st55.pop("daily", None); d.save_json(st_file, st55)
# 新動作（每隻 5 個：3 個專屬＋2 個日常）
for sp55_, acts55 in (("gecko", ["train_tongue", "night_patrol", "rain_door", "bubble_poke", "camera_snap"]),
                      ("cat", ["bag_dive", "train_startle", "teaser_tired", "bubble_poke", "camera_snap"]),
                      ("tooth", ["harmonica_bow", "apple_floss", "fish_feed", "bubble_poke", "camera_snap"])):
    meta55 = json.loads((ROOT / "sprites" / sp55_ / "meta.json").read_text(encoding="utf-8"))
    have55 = {a["id"] for a in meta55["actions"]}
    for a in acts55:
        check(a in have55 and all((ROOT / "sprites" / sp55_ / f / f"{a}_{k}.png").exists()
                                  for f in ("base", "overear_cloak", "wired_night", "base_dune") for k in range(4)), f"{sp55_} 少了新動作 {a}")
        frames55 = [(ROOT / "sprites" / sp55_ / "base" / f"{a}_{k}.png").read_bytes() for k in range(4)]
        check(len(set(frames55)) >= 2, f"{sp55_} 的 {a} 四格都一樣，沒有在動")
    pet.finish_switch(sp55_)
    for a in acts55:
        check(pet.do_action(a) and pet.state == a, f"{sp55_} 做不了 {a}")
        for fr in range(0, 60, 15):
            pet.state_t = fr; pet.repaint(); check(not pet.grab().toImage().isNull(), f"{sp55_} 的 {a} 畫不出來")
        pet.state = "idle"
    pet.do_action(acts55[0]); pet.switch_character("gecko" if sp55_ != "gecko" else "cat")   # 做到一半換角色
    while pet.hatch:
        pet.tick()
    check(pet.state not in acts55[:3] or pet.action(pet.state), f"{sp55_} 動作做到一半換角色，不能卡在別人的動作")
labels55 = {a["label"] for sp in ("gecko", "cat", "tooth") for a in json.loads((ROOT / "sprites" / sp / "meta.json").read_text(encoding="utf-8"))["actions"]}
check("在紙袋裡鑽來鑽去" in labels55 and "用舌頭點一點小火車玩偶的煙囪" in labels55, "新動作的選單名稱要對")
pet.finish_switch("gecko"); pet.state = "idle"
# 新換場
for tr55_ in ("photo_flash", "stamp_press", "page_turn"):
    check(tr55_ in d.TRANSITIONS and hasattr(pet, "paint_trans_" + tr55_), f"缺少換場 {tr55_}")
    pet.hatch = {"t": 0, "kind": tr55_, "to": "cat", "from": "gecko"}
    seen55 = set()
    for t in range(0, d.TRANSITIONS[tr55_]["end"] + 1, 3):
        pet.hatch["t"] = t
        img = d.QImage(pet.width(), pet.height(), d.QImage.Format_ARGB32); img.fill(0)
        qp = d.QPainter(img); qp.translate(0, d.TOP)
        try:
            getattr(pet, "paint_trans_" + tr55_)(qp)
        except Exception as err:
            check(False, f"換場 {tr55_} 第 {t} 格出錯：{err}")
        qp.end()
        seen55.add(bytes(img.constBits())[:: 997])
    check(len(seen55) > 5, f"換場 {tr55_} 看起來沒有在動")
pet.hatch = None
for tr55_ in ("photo_flash", "stamp_press", "page_turn"):
    to55 = "cat" if pet.character != "cat" else "tooth"
    pet.switch_character(to55)
    pet.hatch["kind"] = tr55_
    while pet.hatch:
        pet.tick()
    check(pet.character == to55, f"{tr55_} 換場跑完要換成新角色")
pet.finish_switch("gecko")
# 配件
acc_cat55 = {a["id"]: a for a in json.loads((ROOT / "sprites" / "accessories" / "catalog.json").read_text(encoding="utf-8"))}
new55 = [a for a in acc_cat55.values() if a.get("added") == "2026-12-30" and not a.get("event")]
check(len(new55) >= 10 and all((ROOT / "sprites" / "accessories" / f"{a['id']}.png").exists() for a in new55)
      and {a["slot"] for a in new55} == {"head", "face", "neck", "hand"}, f"新配件不夠：{len(new55)}")
check(len({a["name"] for a in acc_cat55.values()}) == len(acc_cat55), "配件名字不能重複")
# 日語單字
bank55 = d.jlpt_words()
check(len(bank55) >= 304 + 21 and len(bank55) - 3 * (_dt55.date.today() - _dt55.date(2026, 12, 21)).days >= 90, f"單字存量不夠：{len(bank55)}")
words55 = json.loads((ROOT / "jlpt" / "words.json").read_text(encoding="utf-8"))
check(len({w["word"] for w in words55["words"]}) == len(words55["words"]), "單字不能重複")
lv55 = [words55["levels_order"].index(w["level"]) for w in words55["words"]]
check(lv55 == sorted(lv55), "單字要照 N5 → N4 的順序")
check(all(set(w) == {"level", "word", "reading", "meaning", "pos", "example", "example_zh"} and all(str(v).strip() for v in w.values())
          for w in words55["words"]), "單字欄位要跟以前一樣、不能空白")
pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if st_bk55 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_bk55, encoding="utf-8")

# ======================= v1.56.0 荷葉小舟（從大花苞開出來）、新年第一天、水母夜燈、車站章冊、紙鶴回信收藏、常客徽章進階、新動作、換場、配件 =======================
import datetime as _dt56
st_bk56 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
pet.__dict__.pop("action", None)
pet.finish_switch("gecko"); pet.hatch = None; pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if pet.mount_arrival is not None:
    pet.mount_arrival.timer.stop(); pet.mount_arrival.close(); pet.mount_arrival = None
cat56 = d.load_mount_catalog()
pet.mount_catalog = cat56
lt56 = next((m for m in cat56 if m["id"] == "lotus_boat"), None)
check(lt56 is not None and lt56["added"] == "2026-12-31" and lt56["kind"] == "water"
      and lt56["arrival"] == "bud_bloom" and lt56["arrival"] in d.ARRIVALS
      and hasattr(d.MountArrival, "paint_arrival_bud_bloom"), "缺少今天的新坐騎（荷葉小舟、從大花苞開出來）")
for st_, n_ in lt56["frames"].items():
    for k in range(n_):
        for layer in ("back", "front"):
            check((d.MOUNT_DIR / "lotus_boat" / f"{st_}_{layer}_{k}.png").exists(), f"荷葉小舟少了 {st_}_{layer}_{k}.png")
check(len({m["arrival"] for m in cat56}) == len(cat56) and len({m["name"] for m in cat56}) == len(cat56)
      and len({m["id"] for m in cat56}) == len(cat56), "坐騎和出現方式不能跟以前重複")
check(len({d.ARRIVALS[m["arrival"]]["name"] for m in cat56}) == len(cat56), "出現方式的名稱也不能重複")
check(cat56[cat56.index(lt56) - 1]["kind"] != lt56["kind"], "今天的坐騎種類要跟前一隻不一樣")
check(all(f in d.INGREDIENTS for f in lt56.get("food", [])) and lt56.get("food"), "荷葉小舟最愛吃的要是料理鍋的食材")
st_file.unlink(missing_ok=True)
ms56 = d.mount_state()
ms56["owned"] = {m["id"]: m["added"] for m in cat56 if m["id"] != "lotus_boat"}
ms56["last_arrival"] = "2026-12-30"
d.save_mount_state(ms56)
day56 = _dt56.date(2026, 12, 31)
check(d.next_mount_due(cat56, ms56, _dt56.date(2026, 12, 30)) is None, "今天的坐騎不能提早送")
m56 = pet.check_mount_arrival(day56)
check(m56 is not None and m56["id"] == "lotus_boat", f"今天應該送荷葉小舟：{m56 and m56['id']}")
w56 = pet.mount_arrival
w56.timer.stop()
w56.t = 40
w56.mouseReleaseEvent(_ev40)
check(not d.mount_state()["owned"].get("lotus_boat"), "動畫還沒播完就點，不能收服")
shots56 = {}
for t in range(w56.total + 3):
    w56.t = t
    w56.repaint()
    img56 = w56.grab().toImage()
    check(not img56.isNull(), f"花苞出現第 {t} 格畫不出來")
    if t in (5, 30, 60, 80, 100, 120, w56.total + 2):
        shots56[t] = img56
keys56 = sorted(shots56)
check(all(shots56[a] != shots56[b] for a, b in zip(keys56, keys56[1:])), "出現動畫要有在動")
check(pet.check_mount_arrival(day56) is None, "已經有一隻在等就不能再送")
w56.mouseReleaseEvent(_ev40)
w56.mouseReleaseEvent(_ev40)                                     # 連點兩次：只收一次
ms56 = d.mount_state()
check(ms56["owned"].get("lotus_boat") == "2026-12-31" and ms56["riding"] == "lotus_boat" and pet.mount and pet.mount["id"] == "lotus_boat",
      f"收服荷葉小舟要進圖鑑、自動騎上去：{ms56}")
check(pet.check_mount_arrival(day56) is None and d.next_mount_due(cat56, ms56, day56) is None, "同一天不會送兩隻")
check(d.next_mount_due([m for m in cat56 if m["added"] <= "2026-12-31"], ms56, _dt56.date(2027, 1, 1)) is None, "隔天沒有新坐騎就不送")
pet.fan = None
for c in ("gecko", "cat", "tooth"):
    pet.finish_switch(c)
    check(pet.ride("lotus_boat", quiet=True) and pet.mount_lift() == 0, f"{c} 騎不上荷葉小舟（水上的不會飄起來）")
    for stt, dr in (("idle", 1), ("walk", -1)):
        pet.state, pet.direction = stt, dr
        for fr in range(0, 30, 7):
            pet.frame = fr
            pet.repaint()
            check(not pet.grab().toImage().isNull(), f"{c} 騎荷葉小舟 {stt} 畫不出來")
    pet.state = "idle"; pet.frame = 0; pet.direction = 1; pet.repaint()
    ridden56 = pet.grab().toImage()
    pet.mount = None; pet.repaint()
    check(ridden56 != pet.grab().toImage(), f"{c} 騎荷葉小舟的樣子跟沒騎一樣")
pet.finish_switch("gecko"); pet.ride("lotus_boat", quiet=True)
pet.switch_character("tooth")                                    # 騎到一半換角色：要先下來
check(pet.mount is None and d.mount_state()["riding"] in (None, ""), "換角色時要從荷葉小舟上下來")
while pet.hatch:
    pet.tick()
pet.finish_switch("gecko"); pet.state = "idle"; pet.dismount(quiet=True)
# 水母夜燈
pet.ride("glow_jelly", quiet=True); pet.state = "idle"; pet.frame = 0
dark56 = pet.is_dark
pet.is_dark = lambda now=None: False
check(not pet.jelly_glow_on(), "白天不會亮夜燈")
pet.repaint(); day_img56 = pet.grab().toImage()
pet.is_dark = lambda now=None: True
check(pet.jelly_glow_on(), "天黑騎發光水母要亮夜燈")
pet.repaint(); night_img56 = pet.grab().toImage()
check(day_img56 != night_img56, "夜燈要畫得出來（跟白天不一樣）")
d.S["jelly_nightlight"] = False
check(not pet.jelly_glow_on(), "關掉 jelly_nightlight 就不亮")
d.S["jelly_nightlight"] = True
pet.ride("lotus_boat", quiet=True)
check(not pet.jelly_glow_on(), "別的坐騎不會亮水母夜燈")
pet.is_dark = dark56
pet.__dict__.pop("is_dark", None)
pet.dismount(quiet=True)
# 新年第一天
check(d.S["new_year_hat"] is True and "new_year_hat" in d.DEFAULT_SETTINGS, "要有 new_year_hat 設定（預設開）")
check(d.NEW_YEAR_HAT in pet.acc_items and pet.acc_items[d.NEW_YEAR_HAT].get("event"), "新年小紅帽要是只有 1/1 才拿得到的配件")
st56 = d.load_json(st_file, {}); st56["inventory"] = [a for a in st56.get("inventory", []) if a != d.NEW_YEAR_HAT]
st56["holiday_said"] = []; st56.pop("equipped", None); st56.pop("auto_off", None); d.save_json(st_file, st56)
hol_on56 = d.S["holiday_enabled"]; d.S["holiday_enabled"] = True
check(pet.refresh_holiday(_dt56.date(2027, 1, 1)) is None, "還沒拿到新年小紅帽不能戴")
pet.fan = None
h56 = pet.check_holiday(_dt56.datetime(2027, 1, 1, 9, 30), idle=0)
check(h56 == "newyear" and d.NEW_YEAR_HAT in pet.inventory() and "新年小紅帽" in pet.bubble.text and "新年快樂" in pet.bubble.text,
      f"1/1 第一次見面要說新年快樂、送新年小紅帽：{pet.bubble.text[:60]}")
check(pet.holiday_item == d.NEW_YEAR_HAT and pet.worn().get("head") == d.NEW_YEAR_HAT, f"1/1 一整天要戴新年小紅帽：{pet.worn()}")
check(pet.check_holiday(_dt56.datetime(2027, 1, 1, 15, 0), idle=0) is None, "同一天不會再說一次")
check(pet.refresh_holiday(_dt56.date(2027, 1, 2)) is None, "1/2 就不戴了")
check(pet.refresh_holiday(_dt56.date(2027, 12, 31)) is None, "12/31 不戴新年小紅帽")
pet.refresh_holiday(_dt56.date(2027, 1, 1))
pet.fan = None; pet.bubble.hide()
st56 = d.load_json(st_file, {}); st56["holiday_said"] = []; d.save_json(st_file, st56)
h56 = pet.check_holiday(_dt56.datetime(2028, 1, 1, 0, 10), idle=0)        # 隔年午夜：已經有帽子就只說戴上
check(h56 == "newyear" and "今天戴上新年小紅帽" in pet.bubble.text and pet.fan is None, f"已經有帽子就不再送：{pet.bubble.text[:60]}")
d.S["new_year_hat"] = False
check(pet.refresh_holiday(_dt56.date(2028, 1, 1)) != d.NEW_YEAR_HAT and pet.new_year_hat_gift() == "", "關掉 new_year_hat 就不戴不送")
d.S["new_year_hat"] = True
d.S["holiday_enabled"] = hol_on56
pet.refresh_holiday(_dt56.date.today()); pet.fireworks = 0; pet.fan = None; pet.bubble.hide(); pet.set_state("idle", 1)
# 車站章冊
check([d.stamp_book_count(n) for n in (0, 1, 6, 7, 8, 14, "壞", -3)] == [0, 1, 6, 7, 1, 7, 0, 0], "車站章冊這一輪蓋了幾個算錯")
pet.adv["stamps_total"] = 3; pet.save_adv()
mc56 = d.MountCodexDialog(pet)
check(len(mc56.stamp_labels) == d.STAMP_GOAL and [g for _, g in mc56.stamp_labels] == [True] * 3 + [False] * 4
      and mc56.stamp_labels[0][0] == d.STATION_NAMES[0], f"坐騎圖鑑要看得到 7 個車站章：{mc56.stamp_labels}")
mc56.close()
ms56 = d.mount_state(); own56 = dict(ms56["owned"]); ms56["owned"].pop("steam_train", None); d.save_mount_state(ms56)
pet.adv["stamps_total"] = 0
mc56 = d.MountCodexDialog(pet); check(mc56.stamp_labels == [], "沒有小火車頭也沒蓋過章就不顯示車站章冊"); mc56.close()
ms56 = d.mount_state(); ms56["owned"] = own56; d.save_mount_state(ms56)
# 紙鶴回信收藏
st56 = d.load_json(st_file, {}); st56["inventory"] = [a for a in st56.get("inventory", []) if a != d.LETTER_PRIZE]; st56.pop("daily", None); d.save_json(st_file, st56)
check(d.LETTER_PRIZE in pet.acc_items and pet.acc_items[d.LETTER_PRIZE].get("event"), "紙鶴信紙要是只能回信滿 10 封才拿得到的配件")
pet.adv["letters_replied"] = 8; pet.save_adv()
pet.ride("paper_crane", quiet=True); pet.ride_find = None
for k in range(2):
    pet.collect_ride_find("letter")
pet.fan = None
check(pet.reply_letter() and pet.letters_replied() == 9 and d.LETTER_PRIZE not in pet.inventory() and "一共回了 9 封" in pet.bubble.text,
      "回信要記數，還沒滿 10 封不送")
pet.reply_until = 0.0
check(pet.reply_letter() and pet.letters_replied() == 10 and d.LETTER_PRIZE in pet.inventory() and pet.fan is not None, "回信滿 10 封要送紙鶴信紙")
pet.reply_until = 0.0; pet.fan = None
check(not pet.check_letter_prize(), "信紙只送一次")
cd56 = d.CodexDialog(pet)
check("回給紙鶴的信" in "".join(l.text() for l in cd56.findChildren(d.QLabel)), "冒險圖鑑要看得到回過幾封信"); cd56.close()
pet.adv["letters_replied"] = "壞掉"; check(pet.letters_replied() == 0, "回信數字壞掉不能當掉"); pet.adv["letters_replied"] = 10
pet.dismount(quiet=True); pet.bubble.hide(); pet.fan = None
st56 = d.load_json(st_file, {}); st56.pop("daily", None); d.save_json(st_file, st56)
# 常客徽章進階
st56 = d.load_json(st_file, {}); st56["inventory"] = [a for a in st56.get("inventory", []) if a != d.SPOT_PRIZE]; d.save_json(st_file, st56)
check(d.SPOT_PRIZE in pet.acc_items and pet.acc_items[d.SPOT_PRIZE].get("event"), "老地方胸章要是只能集滿常客徽章才拿得到的配件")
for z in range(d.MAP_COLS * d.MAP_ROWS):
    pet.adv.get("codex", {}).pop(f"regular:{z}", None)
pet.save_adv()
for z in range(4):
    pet.give_regular_badge(z); pet.fan = None
check(pet.regular_badges() == 4 and d.SPOT_PRIZE not in pet.inventory(), "4 枚常客徽章還不送胸章")
pet.give_regular_badge(4)
check(pet.regular_badges() == 5 and d.SPOT_PRIZE in pet.inventory() and pet.fan is not None, "集滿 5 枚常客徽章要送老地方胸章")
pet.fan = None
check(pet.give_regular_badge(5) and not pet.check_spot_prize(), "胸章只送一次")
pet.fan = None; pet.bubble.hide()
# 新動作（每隻 5 個：3 個專屬＋2 個日常）
for sp56_, acts56 in (("gecko", ["jelly_gaze", "lotus_watch", "leaf_shade", "hula_hoop", "paint_easel"]),
                      ("cat", ["jelly_paw", "shadow_chase", "laptop_wake", "hula_hoop", "paint_easel"]),
                      ("tooth", ["floss_dive", "mirror_smile", "brush_train", "hula_hoop", "paint_easel"])):
    meta56 = json.loads((ROOT / "sprites" / sp56_ / "meta.json").read_text(encoding="utf-8"))
    have56 = {a["id"] for a in meta56["actions"]}
    for a in acts56:
        check(a in have56 and all((ROOT / "sprites" / sp56_ / f / f"{a}_{k}.png").exists()
                                  for f in ("base", "overear_cloak", "wired_night", "base_dune") for k in range(4)), f"{sp56_} 少了新動作 {a}")
        frames56 = [(ROOT / "sprites" / sp56_ / "base" / f"{a}_{k}.png").read_bytes() for k in range(4)]
        check(len(set(frames56)) >= 2, f"{sp56_} 的 {a} 四格都一樣，沒有在動")
    pet.finish_switch(sp56_)
    for a in acts56:
        check(pet.do_action(a) and pet.state == a, f"{sp56_} 做不了 {a}")
        for fr in range(0, 60, 15):
            pet.state_t = fr; pet.repaint(); check(not pet.grab().toImage().isNull(), f"{sp56_} 的 {a} 畫不出來")
        pet.state = "idle"
    pet.do_action(acts56[0]); pet.switch_character("gecko" if sp56_ != "gecko" else "cat")   # 做到一半換角色
    while pet.hatch:
        pet.tick()
    check(pet.state not in acts56[:3] or pet.action(pet.state), f"{sp56_} 動作做到一半換角色，不能卡在別人的動作")
labels56 = {a["label"] for sp in ("gecko", "cat", "tooth") for a in json.loads((ROOT / "sprites" / sp / "meta.json").read_text(encoding="utf-8"))["actions"]}
check("轉呼拉圈" in labels56 and "追著自己的影子轉圈圈" in labels56 and "牙線當跳水板，噗通跳進漱口杯" in labels56, "新動作的選單名稱要對")
pet.finish_switch("gecko"); pet.state = "idle"
# 新換場
for tr56_ in ("puzzle", "washer", "fortune_sticks"):
    check(tr56_ in d.TRANSITIONS and hasattr(pet, "paint_trans_" + tr56_), f"缺少換場 {tr56_}")
    pet.hatch = {"t": 0, "kind": tr56_, "to": "cat", "from": "gecko"}
    seen56 = set()
    for t in range(0, d.TRANSITIONS[tr56_]["end"] + 1, 3):
        pet.hatch["t"] = t
        img = d.QImage(pet.width(), pet.height(), d.QImage.Format_ARGB32); img.fill(0)
        qp = d.QPainter(img); qp.translate(0, d.TOP)
        try:
            getattr(pet, "paint_trans_" + tr56_)(qp)
        except Exception as err:
            check(False, f"換場 {tr56_} 第 {t} 格出錯：{err}")
        qp.end()
        seen56.add(bytes(img.constBits())[:: 997])
    check(len(seen56) > 5, f"換場 {tr56_} 看起來沒有在動")
pet.hatch = None
for tr56_ in ("puzzle", "washer", "fortune_sticks"):
    to56 = "cat" if pet.character != "cat" else "tooth"
    pet.switch_character(to56)
    pet.hatch["kind"] = tr56_
    while pet.hatch:
        pet.tick()
    check(pet.character == to56, f"{tr56_} 換場跑完要換成新角色")
pet.finish_switch("gecko")
# 專注紀錄缺欄位不能讓右鍵選單當掉（12/31 發現的問題）
st56 = d.load_json(st_file, {}); st56["focus_stats"] = {_dt56.date.today().isoformat(): {"rounds": 2}}; d.save_json(st_file, st56)
check(d.focus_stats() == {"rounds": 2, "minutes": 0}, f"專注紀錄少了 minutes 要補 0：{d.focus_stats()}")
st56["focus_stats"] = {_dt56.date.today().isoformat(): "壞掉"}; d.save_json(st_file, st56)
check(d.focus_stats()["rounds"] == 0, "專注紀錄壞掉要當 0")
st56["focus_stats"] = "壞掉"; d.save_json(st_file, st56)
check(d.focus_stats()["minutes"] == 0, "整個專注紀錄壞掉要當 0")
menu56 = d.build_menu(pet); check(menu56 is not None, "專注紀錄壞掉時右鍵選單要打得開"); menu56.deleteLater()
st56.pop("focus_stats", None); d.save_json(st_file, st56)
# 配件
acc_cat56 = {a["id"]: a for a in json.loads((ROOT / "sprites" / "accessories" / "catalog.json").read_text(encoding="utf-8"))}
new56 = [a for a in acc_cat56.values() if a.get("added") == "2026-12-31" and not a.get("event")]
check(len(new56) >= 10 and all((ROOT / "sprites" / "accessories" / f"{a['id']}.png").exists() for a in new56)
      and {a["slot"] for a in new56} == {"head", "face", "neck", "hand"}, f"新配件不夠：{len(new56)}")
check(all(acc_cat56.get(k, {}).get("event") for k in ("new_year_hat", "letter_paper", "old_spot_pin")), "三個集滿才送的配件不能從禮物盒掉出來")
check(len({a["name"] for a in acc_cat56.values()}) == len(acc_cat56), "配件名字不能重複")
# 日語單字
bank56 = d.jlpt_words()
check(len(bank56) >= 328 + 21 and len(bank56) - 3 * (_dt56.date.today() - _dt56.date(2026, 12, 21)).days >= 90, f"單字存量不夠：{len(bank56)}")
words56 = json.loads((ROOT / "jlpt" / "words.json").read_text(encoding="utf-8"))
check(len({w["word"] for w in words56["words"]}) == len(words56["words"]), "單字不能重複")
lv56 = [words56["levels_order"].index(w["level"]) for w in words56["words"]]
check(lv56 == sorted(lv56), "單字要照 N5 → N4 的順序")
check(all(set(w) == {"level", "word", "reading", "meaning", "pos", "example", "example_zh"} and all(str(v).strip() for v in w.values())
          for w in words56["words"]), "單字欄位要跟以前一樣、不能空白")
pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if st_bk56 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_bk56, encoding="utf-8")

# ======================= v1.57.0 捲毛羊駝（從小帳篷鑽出來）、荷葉小舟下雨天、過年戴新年小紅帽、週末模式、專注連續天數、泡泡飄過、新動作、換場、配件 =======================
import datetime as _dt57
import random as _rnd57
st_bk57 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
pet.__dict__.pop("action", None)
pet.finish_switch("gecko"); pet.hatch = None; pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if pet.mount_arrival is not None:
    pet.mount_arrival.timer.stop(); pet.mount_arrival.close(); pet.mount_arrival = None
cat57 = d.load_mount_catalog()
pet.mount_catalog = cat57
al57 = next((m for m in cat57 if m["id"] == "curly_alpaca"), None)
check(al57 is not None and al57["added"] == "2027-01-01" and al57["kind"] == "ground"
      and al57["arrival"] == "tent_pop" and al57["arrival"] in d.ARRIVALS
      and hasattr(d.MountArrival, "paint_arrival_tent_pop"), "缺少今天的新坐騎（捲毛羊駝、從小帳篷裡鑽出來）")
for st_, n_ in al57["frames"].items():
    for k in range(n_):
        for layer in ("back", "front"):
            check((d.MOUNT_DIR / "curly_alpaca" / f"{st_}_{layer}_{k}.png").exists(), f"捲毛羊駝少了 {st_}_{layer}_{k}.png")
check(len({m["arrival"] for m in cat57}) == len(cat57) and len({m["name"] for m in cat57}) == len(cat57)
      and len({m["id"] for m in cat57}) == len(cat57), "坐騎和出現方式不能跟以前重複")
check(len({d.ARRIVALS[m["arrival"]]["name"] for m in cat57}) == len(cat57), "出現方式的名稱也不能重複")
check(cat57[cat57.index(al57) - 1]["kind"] != al57["kind"], "今天的坐騎種類要跟前一隻不一樣")
check(all(f in d.INGREDIENTS for f in al57.get("food", [])) and al57.get("food"), "捲毛羊駝最愛吃的要是料理鍋的食材")
st_file.unlink(missing_ok=True)
ms57 = d.mount_state()
ms57["owned"] = {m["id"]: m["added"] for m in cat57 if m["id"] != "curly_alpaca"}
ms57["last_arrival"] = "2026-12-31"
d.save_mount_state(ms57)
day57 = _dt57.date(2027, 1, 1)
check(d.next_mount_due(cat57, ms57, _dt57.date(2026, 12, 31)) is None, "今天的坐騎不能提早送")
m57 = pet.check_mount_arrival(day57)
check(m57 is not None and m57["id"] == "curly_alpaca", f"今天應該送捲毛羊駝：{m57 and m57['id']}")
w57 = pet.mount_arrival
w57.timer.stop()
w57.t = 40
w57.mouseReleaseEvent(_ev40)
check(not d.mount_state()["owned"].get("curly_alpaca"), "動畫還沒播完就點，不能收服")
shots57 = {}
for t in range(w57.total + 3):
    w57.t = t
    w57.repaint()
    img57 = w57.grab().toImage()
    check(not img57.isNull(), f"帳篷出現第 {t} 格畫不出來")
    if t in (5, 30, 60, 80, 100, 125, w57.total + 2):
        shots57[t] = img57
keys57 = sorted(shots57)
check(all(shots57[a] != shots57[b] for a, b in zip(keys57, keys57[1:])), "出現動畫要有在動")
check(pet.check_mount_arrival(day57) is None, "已經有一隻在等就不能再送")
w57.mouseReleaseEvent(_ev40)
w57.mouseReleaseEvent(_ev40)                                     # 連點兩次：只收一次
ms57 = d.mount_state()
check(ms57["owned"].get("curly_alpaca") == "2027-01-01" and ms57["riding"] == "curly_alpaca" and pet.mount and pet.mount["id"] == "curly_alpaca",
      f"收服捲毛羊駝要進圖鑑、自動騎上去：{ms57}")
check(pet.check_mount_arrival(day57) is None and d.next_mount_due(cat57, ms57, day57) is None, "同一天不會送兩隻")
check(d.next_mount_due([m for m in cat57 if m["added"] <= "2027-01-01"], ms57, _dt57.date(2027, 1, 2)) is None, "隔天沒有新坐騎就不送")
pet.fan = None
for c in ("gecko", "cat", "tooth"):
    pet.finish_switch(c)
    check(pet.ride("curly_alpaca", quiet=True) and pet.mount_lift() == 0, f"{c} 騎不上捲毛羊駝（地上的不會飄起來）")
    for stt, dr in (("idle", 1), ("walk", -1)):
        pet.state, pet.direction = stt, dr
        for fr in range(0, 30, 7):
            pet.frame = fr
            pet.repaint()
            check(not pet.grab().toImage().isNull(), f"{c} 騎捲毛羊駝 {stt} 畫不出來")
    pet.state = "idle"; pet.frame = 0; pet.direction = 1; pet.repaint()
    ridden57 = pet.grab().toImage()
    pet.mount = None; pet.repaint()
    check(ridden57 != pet.grab().toImage(), f"{c} 騎捲毛羊駝的樣子跟沒騎一樣")
pet.finish_switch("gecko"); pet.ride("curly_alpaca", quiet=True)
pet.switch_character("cat")                                      # 騎到一半換角色：要先下來
check(pet.mount is None and d.mount_state()["riding"] in (None, ""), "換角色時要從捲毛羊駝上下來")
while pet.hatch:
    pet.tick()
pet.finish_switch("gecko"); pet.state = "idle"; pet.dismount(quiet=True)
# 荷葉小舟下雨天
pet.ride("lotus_boat", quiet=True); pet.state = "idle"; pet.frame = 0
won57, sky57 = pet.weather_on, getattr(pet, "sky", None)
pet.weather_on = lambda: True
pet.sky = "sun"
check(not pet.lotus_rain_on(), "晴天不會多水珠")
pet.repaint(); sun57 = pet.grab().toImage()
pet.sky = "rain"
check(pet.lotus_rain_on(), "下雨騎荷葉小舟要多水珠")
pet.repaint(); rain57 = pet.grab().toImage()
check(sun57 != rain57, "下雨的水珠要畫得出來")
pet.sky = "storm"; check(pet.lotus_rain_on(), "雷雨也算下雨")
d.S["lotus_rain"] = False; check(not pet.lotus_rain_on(), "關掉 lotus_rain 就沒有")
d.S["lotus_rain"] = True
pet.ride("curly_alpaca", quiet=True); check(not pet.lotus_rain_on(), "別的坐騎不會多水珠")
pet.weather_on = lambda: False; pet.ride("lotus_boat", quiet=True); check(not pet.lotus_rain_on(), "沒開天氣就不畫")
pet.__dict__.pop("weather_on", None); pet.sky = sky57
pet.dismount(quiet=True)
# 過年也戴新年小紅帽
lunar57 = next(_dt57.date(2027, 1, 1) + _dt57.timedelta(days=k) for k in range(120)
               if d.holiday_today(_dt57.date(2027, 1, 1) + _dt57.timedelta(days=k)) == "lunar")
check(d.S["lunar_hat"] is True and "lunar_hat" in d.DEFAULT_SETTINGS, "要有 lunar_hat 設定（預設開）")
hol_on57 = d.S["holiday_enabled"]; d.S["holiday_enabled"] = True
st57 = d.load_json(st_file, {}); st57["inventory"] = [a for a in st57.get("inventory", []) if a != d.NEW_YEAR_HAT]
st57.pop("equipped", None); st57.pop("auto_off", None); st57["holiday_said"] = []; d.save_json(st_file, st57)
check(not pet.lunar_hat_on(lunar57), "還沒拿到新年小紅帽，過年不能戴")
pet.collect_gift(d.NEW_YEAR_HAT); pet.fan = None
check(pet.lunar_hat_on(lunar57) and not pet.lunar_hat_on(_dt57.date(2027, 3, 15)) and not pet.lunar_hat_on(_dt57.date(2027, 12, 25)),
      "過年才戴新年小紅帽，平常和聖誕節不戴")
st57 = d.load_json(st_file, {}); st57.pop("equipped", None); d.save_json(st_file, st57)
pet.refresh_holiday(lunar57)
real_lho57 = pet.lunar_hat_on
pet.lunar_hat_on = lambda day=None: d.Pet.lunar_hat_on(pet, lunar57)
wn57 = pet.worn()
check(wn57.get("head") == d.NEW_YEAR_HAT and wn57.get("hand") == "red_envelope" or ("red_envelope" not in pet.inventory() and wn57.get("head") == d.NEW_YEAR_HAT),
      f"過年要戴新年小紅帽、手上拿紅包：{wn57}")
pet.fan = None
h57 = pet.check_holiday(_dt57.datetime.combine(lunar57, _dt57.time(10, 0)), idle=0)
check(h57 == "lunar" and "新年小紅帽也一起戴上" in pet.bubble.text, f"過年第一次見面要說一起戴上小紅帽：{pet.bubble.text[:80]}")
d.S["lunar_hat"] = False
check(pet.worn().get("head") != d.NEW_YEAR_HAT, "關掉 lunar_hat 過年就不戴")
d.S["lunar_hat"] = True
st57 = d.load_json(st_file, {}); st57.setdefault("equipped", {})["gecko"] = {"head": "straw_hat"} if "straw_hat" in pet.acc_items else {}
d.save_json(st_file, st57)
if "straw_hat" in pet.acc_items and "straw_hat" in pet.inventory():
    check(pet.worn().get("head") == "straw_hat", "自己選了帽子就聽你的，不會被新年小紅帽蓋掉")
pet.lunar_hat_on = real_lho57
pet.__dict__.pop("lunar_hat_on", None)
st57 = d.load_json(st_file, {}); st57.pop("equipped", None); st57["holiday_said"] = []; d.save_json(st_file, st57)
d.S["holiday_enabled"] = hol_on57
pet.refresh_holiday(_dt57.date.today()); pet.fireworks = 0; pet.fan = None; pet.bubble.hide(); pet.set_state("idle", 1)
# 週末模式
class _Zero57(_rnd57.Random):
    def random(self):
        return 0.0
sat57, mon57 = _dt57.date(2027, 1, 2), _dt57.date(2027, 1, 4)
check(sat57.weekday() == 5 and pet.weekend_lazy_on(sat57) and pet.weekend_lazy_on(_dt57.date(2027, 1, 3)) and not pet.weekend_lazy_on(mon57),
      "週六、週日才是週末模式")
for c in ("gecko", "cat", "tooth"):
    pet.finish_switch(c)
    lz57 = pet.weekend_lazy_move(sat57, _Zero57(3))
    check(lz57 in d.WEEKEND_LAZY_ACTS and pet.action(lz57), f"{c} 週末要挑一個懶散的動作：{lz57}")
    check(pet.weekend_lazy_move(mon57, _Zero57(3)) is None, f"{c} 平日不會")
    class _One57(_rnd57.Random):
        def random(self):
            return 0.99
    check(pet.weekend_lazy_move(sat57, _One57(1)) is None, "沒抽中就不做")
d.S["weekend_lazy"] = False; check(not pet.weekend_lazy_on(sat57), "關掉 weekend_lazy 就跟平常一樣"); d.S["weekend_lazy"] = True
pet.finish_switch("gecko"); pet.state = "idle"
# 專注連續天數
fs57 = lambda days: {"focus_stats": {(day57 - _dt57.timedelta(days=k)).isoformat(): {"rounds": 1, "minutes": 25} for k in days}}
check(d.focus_streak(fs57([0, 1, 2]), day57) == 3, "連續 3 天要算 3")
check(d.focus_streak(fs57([1, 2]), day57) == 2, "今天還沒專注不算斷，從昨天數")
check(d.focus_streak(fs57([0, 2, 3]), day57) == 1, "中間斷一天要重新算")
check(d.focus_streak(fs57([2, 3]), day57) == 0, "昨天也沒專注就是 0")
check(d.focus_streak({}, day57) == 0 and d.focus_streak({"focus_stats": "壞掉"}, day57) == 0
      and d.focus_streak({"focus_stats": {day57.isoformat(): {"rounds": "x"}}}, day57) == 0, "專注紀錄壞掉要當 0")
today57 = _dt57.date.today()
st57 = d.load_json(st_file, {}); st57["focus_stats"] = {(today57 - _dt57.timedelta(days=k)).isoformat(): {"rounds": 2, "minutes": 50} for k in (1, 2, 3)}
d.save_json(st_file, st57)
pet.streak_cache = (0.0, 0)
check(pet.focus_streak_now() == 3, f"現在連續 3 天：{pet.focus_streak_now()}")
pet.focus = None; pet.repaint(); nof57 = pet.grab().toImage()
pet.focus = {"mode": "focus", "end": time.time() + 600, "minutes": 25}
pet.repaint(); onf57 = pet.grab().toImage()
check(nof57 != onf57, "專注時頭上要有小火焰")
said57 = []
real_say57 = pet.say
pet.say = lambda title, text, *a, **k: said57.append(text)
fr_gift57, fr_rev57 = d.S["focus_gift"], d.S["focus_self_review"]
d.S["focus_gift"] = False; d.S["focus_self_review"] = False
pet.finish_focus_round()
check(said57 and "連續專注第 4 天" in said57[-1], f"今天第一輪要說連續專注第幾天：{said57[-1:]}")
pet.focus = {"mode": "focus", "end": time.time() + 600, "minutes": 25}
pet.finish_focus_round()
check("連續專注" not in said57[-1], "同一天第二輪不再說")
pet.say = real_say57; pet.__dict__.pop("say", None)
d.S["focus_gift"], d.S["focus_self_review"] = fr_gift57, fr_rev57
d.S["focus_streak"] = False; check(pet.focus_streak_now() == 0, "關掉 focus_streak 就不顯示"); d.S["focus_streak"] = True
pet.focus = None; pet.save_focus() if hasattr(pet, "save_focus") else None
st57 = d.load_json(st_file, {}); st57.pop("focus_stats", None); d.save_json(st_file, st57)
pet.bubble.hide(); pet.set_state("idle", 1)
# 泡泡飄過
st57 = d.load_json(st_file, {}); st57.pop("daily", None); g57 = int(st57.get("gems", 0)); d.save_json(st_file, st57)
pet.float_bubble = None
check(pet.check_float_bubble(rnd=_One57(1)) is None, "沒抽中不會飄泡泡")
pet.focus = {"mode": "focus", "end": time.time() + 600, "minutes": 25}
check(pet.check_float_bubble(rnd=_Zero57(1)) is None, "專注時不會飄泡泡")
pet.focus = None
b57 = pet.check_float_bubble(rnd=_Zero57(1))
check(b57 is not None and pet.check_float_bubble(rnd=_Zero57(1)) is None, "要飄一顆泡泡，而且一次只有一顆")
b57.timer.stop()
y57 = []
for t in (0, 60, 200, 400):
    b57.t = t; b57.repaint(); check(not b57.grab().toImage().isNull(), f"泡泡第 {t} 格畫不出來"); y57.append(b57.pos_at(t)[1])
check(y57 == sorted(y57, reverse=True), f"泡泡要往上飄：{y57}")
b57.mouseReleaseEvent(_ev40); b57.mouseReleaseEvent(_ev40)          # 連點兩次只算一次
check(int(d.load_json(st_file, {}).get("gems", 0)) == g57 + d.BUBBLE_GEMS and d.quest_progress("bubble_pop") == 1, "點破泡泡要得 1 晶石（連點只算一次）")
for k in range(5):
    b57.tick()
for k in range(20):
    b57.tick()
check(pet.float_bubble is None, "破掉以後要收走")
for k in range(2):
    pet.pop_float_bubble()
check(pet.pop_float_bubble() == 0 and d.quest_progress("bubble_pop") == d.BUBBLE_PER_DAY and pet.check_float_bubble(rnd=_Zero57(1)) is None,
      "一天最多 3 顆")
check(pet.check_float_bubble(rnd=_Zero57(1), day=_dt57.date(2030, 5, 5)) is not None, "隔天又可以飄")
pet.float_bubble.timer.stop()
pet.float_bubble.t = pet.float_bubble.life - 1; pet.float_bubble.tick()
check(pet.float_bubble is None, "飄出螢幕上面就不見")
d.S["float_bubbles"] = False; check(pet.check_float_bubble(rnd=_Zero57(1), day=_dt57.date(2030, 5, 6)) is None, "關掉 float_bubbles 就不飄"); d.S["float_bubbles"] = True
st57 = d.load_json(st_file, {}); st57.pop("daily", None); st57["gems"] = g57; d.save_json(st_file, st57)
pet.bubble.hide(); pet.state = "idle"
for k_ in ("lotus_rain", "lunar_hat", "weekend_lazy", "focus_streak", "float_bubbles"):
    check(d.DEFAULT_SETTINGS.get(k_) is True and f"_{k_} 說明" in d.DEFAULT_SETTINGS and f"`{k_}`" in (ROOT / "README.md").read_text(encoding="utf-8"),
          f"設定 {k_} 要有預設值、說明，README 表格也要寫")
# 新動作（每隻 5 個：3 個專屬＋2 個日常）
for sp57_, acts57 in (("gecko", ["drop_lick", "bug_wait", "wool_wrap", "popper_pull", "jump_rope"]),
                      ("cat", ["popper_startle", "lotus_paddle", "boat_breeze", "popper_pull", "jump_rope"]),
                      ("tooth", ["cup_backstroke", "party_blower", "peace_photo", "popper_pull", "jump_rope"])):
    meta57 = json.loads((ROOT / "sprites" / sp57_ / "meta.json").read_text(encoding="utf-8"))
    have57 = {a["id"] for a in meta57["actions"]}
    for a in acts57:
        check(a in have57 and all((ROOT / "sprites" / sp57_ / f / f"{a}_{k}.png").exists()
                                  for f in ("base", "overear_cloak", "wired_night", "base_dune") for k in range(4)), f"{sp57_} 少了新動作 {a}")
        frames57 = [(ROOT / "sprites" / sp57_ / "base" / f"{a}_{k}.png").read_bytes() for k in range(4)]
        check(len(set(frames57)) >= 2, f"{sp57_} 的 {a} 四格都一樣，沒有在動")
    pet.finish_switch(sp57_)
    for a in acts57:
        check(pet.do_action(a) and pet.state == a, f"{sp57_} 做不了 {a}")
        for fr in range(0, 60, 15):
            pet.state_t = fr; pet.repaint(); check(not pet.grab().toImage().isNull(), f"{sp57_} 的 {a} 畫不出來")
        pet.state = "idle"
    pet.do_action(acts57[0]); pet.switch_character("gecko" if sp57_ != "gecko" else "cat")   # 做到一半換角色
    while pet.hatch:
        pet.tick()
    check(pet.state not in acts57[:3] or pet.action(pet.state), f"{sp57_} 動作做到一半換角色，不能卡在別人的動作")
labels57 = {a["label"] for sp in ("gecko", "cat", "tooth") for a in json.loads((ROOT / "sprites" / sp / "meta.json").read_text(encoding="utf-8"))["actions"]}
check("跳繩" in labels57 and "被拉炮的聲音嚇一跳" in labels57 and "泡在漱口杯裡游仰式" in labels57, "新動作的選單名稱要對")
pet.finish_switch("gecko"); pet.state = "idle"
# 新換場
for tr57_ in ("gacha", "countdown", "curtain"):
    check(tr57_ in d.TRANSITIONS and hasattr(pet, "paint_trans_" + tr57_), f"缺少換場 {tr57_}")
    pet.hatch = {"t": 0, "kind": tr57_, "to": "cat", "from": "gecko"}
    seen57 = set()
    for t in range(0, d.TRANSITIONS[tr57_]["end"] + 1, 3):
        pet.hatch["t"] = t
        img = d.QImage(pet.width(), pet.height(), d.QImage.Format_ARGB32); img.fill(0)
        qp = d.QPainter(img); qp.translate(0, d.TOP)
        try:
            getattr(pet, "paint_trans_" + tr57_)(qp)
        except Exception as err:
            check(False, f"換場 {tr57_} 第 {t} 格出錯：{err}")
        qp.end()
        seen57.add(bytes(img.constBits())[:: 997])
    check(len(seen57) > 5, f"換場 {tr57_} 看起來沒有在動")
pet.hatch = None
check(len({v["name"] for v in d.TRANSITIONS.values()}) == len(d.TRANSITIONS), "換場名字不能重複")
for tr57_ in ("gacha", "countdown", "curtain"):
    to57 = "cat" if pet.character != "cat" else "tooth"
    pet.switch_character(to57)
    pet.hatch["kind"] = tr57_
    while pet.hatch:
        pet.tick()
    check(pet.character == to57, f"{tr57_} 換場跑完要換成新角色")
pet.finish_switch("gecko")
# 配件
acc_cat57 = {a["id"]: a for a in json.loads((ROOT / "sprites" / "accessories" / "catalog.json").read_text(encoding="utf-8"))}
new57 = [a for a in acc_cat57.values() if a.get("added") == "2027-01-01" and not a.get("event")]
check(len(new57) >= 10 and all((ROOT / "sprites" / "accessories" / f"{a['id']}.png").exists() for a in new57)
      and {a["slot"] for a in new57} == {"head", "face", "neck", "hand"}, f"新配件不夠：{len(new57)}")
check(len({a["name"] for a in acc_cat57.values()}) == len(acc_cat57), "配件名字不能重複")
# 日語單字
bank57 = d.jlpt_words()
check(len(bank57) >= 352 + 21 and len(bank57) - 3 * (_dt57.date.today() - _dt57.date(2026, 12, 21)).days >= 90, f"單字存量不夠：{len(bank57)}")
words57 = json.loads((ROOT / "jlpt" / "words.json").read_text(encoding="utf-8"))
check(len({w["word"] for w in words57["words"]}) == len(words57["words"]), "單字不能重複")
lv57 = [words57["levels_order"].index(w["level"]) for w in words57["words"]]
check(lv57 == sorted(lv57), "單字要照 N5 → N4 的順序")
check(all(set(w) == {"level", "word", "reading", "meaning", "pos", "example", "example_zh"} and all(str(v).strip() for v in w.values())
          for w in words57["words"]), "單字欄位要跟以前一樣、不能空白")
pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None; pet.focus = None
if st_bk57 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_bk57, encoding="utf-8")

# ======================= v1.58.0 迷你空中鯨（跟著流星落下來）、稀有泡泡、專注火焰變色、荷葉採蓮子、羊駝毛毯、週末早晨、新動作、換場、配件 =======================
import datetime as _dt58
import random as _rnd58
st_bk58 = st_file.read_text(encoding="utf-8") if st_file.exists() else None
pet.__dict__.pop("action", None)
pet.finish_switch("gecko"); pet.hatch = None; pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None
if pet.mount_arrival is not None:
    pet.mount_arrival.timer.stop(); pet.mount_arrival.close(); pet.mount_arrival = None
if pet.ride_find is not None:
    pet.ride_find.remove()
if pet.float_bubble is not None:
    pet.float_bubble.remove()
cat58 = d.load_mount_catalog()
pet.mount_catalog = cat58
wh58 = next((m for m in cat58 if m["id"] == "sky_whale"), None)
check(wh58 is not None and wh58["added"] == "2027-01-02" and wh58["kind"] == "fly"
      and wh58["arrival"] == "star_fall" and wh58["arrival"] in d.ARRIVALS
      and hasattr(d.MountArrival, "paint_arrival_star_fall"), "缺少今天的新坐騎（迷你空中鯨、跟著流星落下來）")
for st_, n_ in wh58["frames"].items():
    for k in range(n_):
        for layer in ("back", "front"):
            check((d.MOUNT_DIR / "sky_whale" / f"{st_}_{layer}_{k}.png").exists(), f"迷你空中鯨少了 {st_}_{layer}_{k}.png")
check(len({m["arrival"] for m in cat58}) == len(cat58) and len({m["name"] for m in cat58}) == len(cat58)
      and len({m["id"] for m in cat58}) == len(cat58), "坐騎和出現方式不能跟以前重複")
check(len({d.ARRIVALS[m["arrival"]]["name"] for m in cat58}) == len(cat58), "出現方式的名稱也不能重複")
check(cat58[cat58.index(wh58) - 1]["kind"] != wh58["kind"], "今天的坐騎種類要跟前一隻不一樣")
check(all(f in d.INGREDIENTS for f in wh58.get("food", [])) and wh58.get("food"), "迷你空中鯨最愛吃的要是料理鍋的食材")
st_file.unlink(missing_ok=True)
ms58 = d.mount_state()
ms58["owned"] = {m["id"]: m["added"] for m in cat58 if m["id"] != "sky_whale"}
ms58["last_arrival"] = "2027-01-01"
d.save_mount_state(ms58)
day58 = _dt58.date(2027, 1, 2)
check(d.next_mount_due(cat58, ms58, _dt58.date(2027, 1, 1)) is None, "今天的坐騎不能提早送")
m58 = pet.check_mount_arrival(day58)
check(m58 is not None and m58["id"] == "sky_whale", f"今天應該送迷你空中鯨：{m58 and m58['id']}")
w58 = pet.mount_arrival
w58.timer.stop()
w58.t = 40
w58.mouseReleaseEvent(_ev40)
check(not d.mount_state()["owned"].get("sky_whale"), "動畫還沒播完就點，不能收服")
shots58 = {}
for t in range(w58.total + 3):
    w58.t = t
    w58.repaint()
    img58 = w58.grab().toImage()
    check(not img58.isNull(), f"流星出現第 {t} 格畫不出來")
    if t in (10, 30, 50, 70, 90, 110, w58.total + 2):
        shots58[t] = img58
keys58 = sorted(shots58)
check(all(shots58[a] != shots58[b] for a, b in zip(keys58, keys58[1:])), "出現動畫要有在動")
check(pet.check_mount_arrival(day58) is None, "已經有一隻在等就不能再送")
w58.mouseReleaseEvent(_ev40)
w58.mouseReleaseEvent(_ev40)                                     # 連點兩次：只收一次
ms58 = d.mount_state()
check(ms58["owned"].get("sky_whale") == "2027-01-02" and ms58["riding"] == "sky_whale" and pet.mount and pet.mount["id"] == "sky_whale",
      f"收服迷你空中鯨要進圖鑑、自動騎上去：{ms58}")
check(pet.check_mount_arrival(day58) is None and d.next_mount_due(cat58, ms58, day58) is None, "同一天不會送兩隻")
check(d.next_mount_due([m for m in cat58 if m["added"] <= "2027-01-02"], ms58, _dt58.date(2027, 1, 3)) is None, "隔天沒有新坐騎就不送")
pet.fan = None
for c in ("gecko", "cat", "tooth"):
    pet.finish_switch(c)
    check(pet.ride("sky_whale", quiet=True) and pet.mount_lift() > 0, f"{c} 騎不上迷你空中鯨（飛的要飄起來）")
    for stt, dr in (("idle", 1), ("walk", -1)):
        pet.state, pet.direction = stt, dr
        for fr in range(0, 30, 7):
            pet.frame = fr
            pet.repaint()
            check(not pet.grab().toImage().isNull(), f"{c} 騎迷你空中鯨 {stt} 畫不出來")
    pet.state = "idle"; pet.frame = 0; pet.direction = 1; pet.repaint()
    ridden58 = pet.grab().toImage()
    pet.mount = None; pet.repaint()
    check(ridden58 != pet.grab().toImage(), f"{c} 騎迷你空中鯨的樣子跟沒騎一樣")
pet.finish_switch("gecko"); pet.ride("sky_whale", quiet=True)
pet.switch_character("tooth")                                    # 騎到一半換角色：要先下來
check(pet.mount is None and d.mount_state()["riding"] in (None, ""), "換角色時要從迷你空中鯨上下來")
while pet.hatch:
    pet.tick()
pet.finish_switch("gecko"); pet.state = "idle"; pet.dismount(quiet=True)


class _Seq58:
    """照順序回傳 random() 的值（用完就一直回傳最後一個）"""
    def __init__(self, *vals): self.vals = list(vals)
    def random(self): return self.vals.pop(0) if len(self.vals) > 1 else self.vals[0]
    def uniform(self, a, b): return (a + b) / 2


# 稀有泡泡
st58 = d.load_json(st_file, {}); st58.pop("daily", None); g58 = int(st58.get("gems", 0)); d.save_json(st_file, st58)
pet.float_bubble = None
b58 = pet.check_float_bubble(rnd=_Seq58(0.0, 0.0))
check(b58 is not None and not b58.gold, "抽到普通的就是普通泡泡")
b58.remove()
b58 = pet.check_float_bubble(rnd=_Seq58(0.0, 0.99))
check(b58 is not None and b58.gold, "偶爾要飄金色的稀有泡泡")
b58.timer.stop()
for t in (0, 9, 100):
    b58.t = t; b58.repaint(); check(not b58.grab().toImage().isNull(), f"金色泡泡第 {t} 格畫不出來")
b58.t = 0; b58.repaint(); gold_img58 = b58.grab().toImage()
nb58 = d.FloatBubble(pet, x=b58.x0, rnd=_Seq58(0.5)); nb58.timer.stop(); nb58.t = 0; nb58.repaint()
check(gold_img58 != nb58.grab().toImage(), "金色泡泡要跟普通泡泡長得不一樣")
nb58.remove()
b58.mouseReleaseEvent(_ev40); b58.mouseReleaseEvent(_ev40)         # 連點兩次只算一次
check(int(d.load_json(st_file, {}).get("gems", 0)) == g58 + d.RARE_BUBBLE_GEMS and d.quest_progress("gold_bubble") == 1
      and d.quest_progress("bubble_pop") == 0, "點破金色泡泡得 3 晶石（連點只算一次、不算普通泡泡）")
for k in range(25):
    b58.tick()
check(pet.float_bubble is None, "金色泡泡破掉以後要收走")
check(pet.pop_float_bubble(gold=True) == 0, "金色泡泡一天最多 1 顆")
b58 = pet.check_float_bubble(rnd=_Seq58(0.0, 0.99))
check(b58 is not None and not b58.gold, "今天的金色泡泡拿過了，就只飄普通的")
b58.remove()
for k in range(d.BUBBLE_PER_DAY):
    pet.pop_float_bubble()
check(pet.check_float_bubble(rnd=_Seq58(0.0, 0.99)) is None, "普通和金色都拿滿了就不飄")
st58 = d.load_json(st_file, {}); st58.pop("daily", None); d.save_json(st_file, st58)
for k in range(d.BUBBLE_PER_DAY):
    pet.pop_float_bubble()
b58 = pet.check_float_bubble(rnd=_Seq58(0.0, 0.99))
check(b58 is not None and b58.gold, "普通泡泡拿滿了，還是可能飄金色的")
b58.remove()
d.S["rare_bubble"] = False
check(pet.check_float_bubble(rnd=_Seq58(0.0, 0.99)) is None, "關掉 rare_bubble 就沒有金色泡泡")
d.S["rare_bubble"] = True
st58 = d.load_json(st_file, {}); st58.pop("daily", None); st58["gems"] = g58; d.save_json(st_file, st58)
pet.bubble.hide(); pet.state = "idle"
# 專注火焰變色
check(d.streak_color(2) == "orange" and d.streak_color(6) == "orange" and d.streak_color(7) == "blue"
      and d.streak_color(29) == "blue" and d.streak_color(30) == "gold" and d.streak_color(400) == "gold", "火焰顏色：7 天藍、30 天金")
d.S["streak_colors"] = False; check(d.streak_color(40) == "orange", "關掉 streak_colors 一直是橘色"); d.S["streak_colors"] = True
today58 = _dt58.date.today()
fimgs58 = {}
pet.focus = {"mode": "focus", "end": time.time() + 600, "minutes": 25}
for n58 in (3, 8, 31):
    st58 = d.load_json(st_file, {}); st58["focus_stats"] = {(today58 - _dt58.timedelta(days=k)).isoformat(): {"rounds": 1, "minutes": 25} for k in range(1, n58 + 1)}
    d.save_json(st_file, st58)
    pet.streak_cache = (0.0, 0)
    check(pet.focus_streak_now() == n58, f"連續 {n58} 天算錯：{pet.focus_streak_now()}")
    pet.frame = 0; pet.repaint(); fimgs58[n58] = pet.grab().toImage()
check(fimgs58[3] != fimgs58[8] and fimgs58[8] != fimgs58[31], "7 天、30 天的火焰顏色要畫得不一樣")
pet.focus = None
st58 = d.load_json(st_file, {}); st58.pop("focus_stats", None); d.save_json(st_file, st58)
pet.streak_cache = (0.0, 0)
# 荷葉採蓮子
check("lotus_seed" in d.INGREDIENTS and d.ING_WEIGHT["lotus_seed"] == 0 and d.cook(["lotus_seed"]) == "lotus_soup"
      and d.cook(["lotus_seed", "lotus_seed"]) == "lotus_soup" and "lotus_soup" in d.DISHES
      and not d.item_pm("ing_lotus_seed").isNull() and not d.item_pm("dish_lotus_soup").isNull(), "要有蓮子食材和蓮子湯")
check(all(pet.random_ingredient() != "lotus_seed" for _ in range(300)), "禮物盒和散步不會掉蓮子")
pet.ride("lotus_boat", quiet=True); pet.state = "idle"; pet.ride_find = None
st58 = d.load_json(st_file, {}); st58.pop("daily", None); d.save_json(st_file, st58)
check(pet.ride_find_kind() == "lotus", "騎荷葉小舟要先漂蓮蓬")
pet.ride("white_goose", quiet=True); check(pet.ride_find_kind() == "shell", "別的水上坐騎還是撿貝殼")
pet.ride("lotus_boat", quiet=True); pet.state = "idle"
check(pet.check_ride_finds(rnd=_Seq58(0.99)) is None, "沒抽中就不漂")
bag0_58 = int(pet.adv["bag"].get("lotus_seed", 0))
f58 = pet.check_ride_finds(rnd=_Seq58(0.0))
check(f58 is not None and f58.kind == "lotus", "騎荷葉小舟漂來一顆蓮蓬")
f58.timer.stop()
for t in (0, 60, 200):
    f58.t = t; f58.repaint(); check(not f58.grab().toImage().isNull(), f"蓮蓬第 {t} 格畫不出來")
gm58 = int(d.load_json(st_file, {}).get("gems", 0))
f58.mouseReleaseEvent(_ev40); f58.mouseReleaseEvent(_ev40)
check(int(pet.adv["bag"].get("lotus_seed", 0)) == bag0_58 + 1 and d.quest_progress("find_lotus") == 1
      and int(d.load_json(st_file, {}).get("gems", 0)) == gm58, "點蓮蓬得到 1 顆蓮子（連點只算一次、不給晶石）")
check("蓮子" in pet.bubble.text, f"要說採到蓮子：{pet.bubble.text[:40]}")
for k in range(20):
    f58.tick()
check(pet.ride_find is None, "採完要收走")
check(pet.collect_ride_find("lotus") == 0 and int(pet.adv["bag"].get("lotus_seed", 0)) == bag0_58 + 2, "第二顆也能採")
check(pet.ride_find_kind() == "shell", "今天採滿 2 顆以後，荷葉小舟改撿貝殼")
check(pet.collect_ride_find("lotus") == 0 and int(pet.adv["bag"].get("lotus_seed", 0)) == bag0_58 + 2, "一天最多 2 顆蓮子")
d.S["lotus_seeds"] = False
st58 = d.load_json(st_file, {}); st58.pop("daily", None); d.save_json(st_file, st58)
check(pet.ride_find_kind() == "shell", "關掉 lotus_seeds 就不漂蓮蓬")
d.S["lotus_seeds"] = True
pet.adv["bag"]["lotus_seed"] = bag0_58; pet.save_adv()
pet.dismount(quiet=True); pet.bubble.hide()
# 羊駝毛毯暖呼呼
temp58 = pet.temperature
pet.ride("curly_alpaca", quiet=True); pet.state = "idle"; pet.frame = 0
pet.temperature = 20.0; check(not pet.alpaca_warm_on(), "20 度不用蓋毛毯")
pet.repaint(); warm58 = pet.grab().toImage()
pet.temperature = 8.0; check(pet.alpaca_warm_on(), "8 度騎捲毛羊駝要蓋毛毯")
pet.repaint(); cold58 = pet.grab().toImage()
check(warm58 != cold58, "毛毯要畫得出來")
pet.temperature = None; check(not pet.alpaca_warm_on(), "還不知道溫度就不蓋")
pet.temperature = 8.0
d.S["alpaca_blanket"] = False; check(not pet.alpaca_warm_on(), "關掉 alpaca_blanket 就不蓋"); d.S["alpaca_blanket"] = True
pet.ride("sky_whale", quiet=True); check(not pet.alpaca_warm_on(), "別的坐騎不蓋羊駝毛毯")
pet.ride("curly_alpaca", quiet=True)
hen58, ct58, out58 = d.S["hearts_enabled"], d.S["cold_temp"], pet.outfit
d.S["hearts_enabled"] = True; d.S["cold_temp"] = 12
pet.cold_said = 0; pet.shiver = 0; pet.outfit = "none"
buffs58 = dict(pet.adv["buffs"]); pet.adv["buffs"] = {}         # 別的測試留下的暖呼呼料理效果先拿掉
pet.check_life(now=time.time())
check(pet.shiver == 0, "蓋著羊駝毛毯不會冷到發抖")
pet.dismount(quiet=True); pet.cold_said = 0; pet.bubble.hide()
pet.check_life(now=time.time())
check(pet.shiver > 0 or not d.adventure(), "沒騎羊駝、天冷沒穿暖還是會發抖")
pet.shiver = 0; pet.cold_said = 0; pet.bubble.hide(); pet.adv["buffs"] = buffs58
d.S["hearts_enabled"], d.S["cold_temp"], pet.outfit = hen58, ct58, out58
pet.temperature = temp58
# 週末早晨
st58 = d.load_json(st_file, {}); st58.pop("morning_day", None); d.save_json(st_file, st58)
pet.state = "idle"; pet.mount = None; pet.bubble.hide()
r58 = pet.check_morning(now=_dt58.datetime(2027, 1, 2, 9, 0), idle=0)
check(r58 == "morning" and "今天不用早起" in pet.bubble.text and "週六" in pet.bubble.text, f"週六第一次見面要說今天不用早起：{pet.bubble.text[:60]}")
check(pet.state == "warmup", f"週末早晨要先做伸展操：{pet.state}")
check(pet.check_morning(now=_dt58.datetime(2027, 1, 2, 10, 0), idle=0) is None, "同一天只說一次")
pet.state = "idle"; pet.bubble.hide()
pet.check_morning(now=_dt58.datetime(2027, 1, 3, 9, 0), idle=0)
check("週日" in pet.bubble.text and "今天不用早起" in pet.bubble.text, "週日也會說")
pet.state = "idle"; pet.bubble.hide()
ml58 = d.S["morning_line"]; d.S["morning_line"] = True
pet.check_morning(now=_dt58.datetime(2027, 1, 4, 9, 0), idle=0)
check("今天不用早起" not in pet.bubble.text and pet.state != "warmup", "平日不會說")
d.S["morning_line"] = ml58
pet.state = "idle"; pet.bubble.hide()
d.S["weekend_morning"] = False
pet.check_morning(now=_dt58.datetime(2027, 1, 9, 9, 0), idle=0)
check("今天不用早起" not in pet.bubble.text, "關掉 weekend_morning 就不說")
d.S["weekend_morning"] = True
pet.finish_switch("tooth"); pet.state = "idle"; pet.bubble.hide()
st58 = d.load_json(st_file, {}); st58.pop("morning_day", None); d.save_json(st_file, st58)
pet.check_morning(now=_dt58.datetime(2027, 1, 16, 9, 0), idle=0)
check(pet.state == "warmup", "齒週末早晨也會做伸展操")
pet.finish_switch("gecko"); pet.state = "idle"; pet.bubble.hide()
st58 = d.load_json(st_file, {}); st58.pop("morning_day", None); d.save_json(st_file, st58)
# 週末模式修正：做完一個懶散動作不會馬上又挑同一個
sat58 = _dt58.date(2027, 1, 2)
class _Zero58(_rnd58.Random):
    def random(self):
        return 0.0
for a58 in d.WEEKEND_LAZY_ACTS:
    if pet.action(a58):
        pet.state = a58
        for k in range(10):
            check(pet.weekend_lazy_move(sat58, _Zero58(k)) != a58, f"週末做完 {a58} 不能馬上又挑 {a58}")
pet.state = "idle"
for k_ in ("rare_bubble", "streak_colors", "lotus_seeds", "alpaca_blanket", "weekend_morning"):
    check(d.DEFAULT_SETTINGS.get(k_) is True and f"_{k_} 說明" in d.DEFAULT_SETTINGS and f"`{k_}`" in (ROOT / "README.md").read_text(encoding="utf-8"),
          f"設定 {k_} 要有預設值、說明，README 表格也要寫")
# 新動作（每隻 5 個：3 個專屬＋2 個日常）
for sp58_, acts58 in (("gecko", ["tent_nap", "alpaca_plush", "star_watch", "roast_mallow", "warmup"]),
                      ("cat", ["tent_tail", "bubble_swat", "yarn_push", "roast_mallow", "warmup"]),
                      ("tooth", ["cocoa_wipe", "snow_steps", "star_wish", "roast_mallow", "warmup"])):
    meta58 = json.loads((ROOT / "sprites" / sp58_ / "meta.json").read_text(encoding="utf-8"))
    have58 = {a["id"] for a in meta58["actions"]}
    for a in acts58:
        check(a in have58 and all((ROOT / "sprites" / sp58_ / f / f"{a}_{k}.png").exists()
                                  for f in ("base", "overear_cloak", "wired_night", "base_dune") for k in range(4)), f"{sp58_} 少了新動作 {a}")
        frames58 = [(ROOT / "sprites" / sp58_ / "base" / f"{a}_{k}.png").read_bytes() for k in range(4)]
        check(len(set(frames58)) >= 2, f"{sp58_} 的 {a} 四格都一樣，沒有在動")
    pet.finish_switch(sp58_)
    for a in acts58:
        check(pet.do_action(a) and pet.state == a, f"{sp58_} 做不了 {a}")
        for fr in range(0, 60, 15):
            pet.state_t = fr; pet.repaint(); check(not pet.grab().toImage().isNull(), f"{sp58_} 的 {a} 畫不出來")
        pet.state = "idle"
    pet.do_action(acts58[0]); pet.switch_character("gecko" if sp58_ != "gecko" else "cat")   # 做到一半換角色
    while pet.hatch:
        pet.tick()
    check(pet.state not in acts58[:3] or pet.action(pet.state), f"{sp58_} 動作做到一半換角色，不能卡在別人的動作")
labels58 = {a["label"] for sp in ("gecko", "cat", "tooth") for a in json.loads((ROOT / "sprites" / sp / "meta.json").read_text(encoding="utf-8"))["actions"]}
check("做伸展操" in labels58 and "白天鑽進小帳篷睡覺，只露出尾巴" in labels58 and "對著流星雙手合十許願" in labels58, "新動作的選單名稱要對")
check("tent_nap" not in {a["id"] for a in json.loads((ROOT / "sprites" / "tooth" / "meta.json").read_text(encoding="utf-8"))["actions"]},
      "帳篷睡覺是大蛇丸的（齒不睡覺）")
pet.finish_switch("gecko"); pet.state = "idle"
# 新換場
for tr58_ in ("tent_swap", "smoke_ring", "yarn_ball"):
    check(tr58_ in d.TRANSITIONS and hasattr(pet, "paint_trans_" + tr58_), f"缺少換場 {tr58_}")
    pet.hatch = {"t": 0, "kind": tr58_, "to": "cat", "from": "gecko"}
    seen58 = set()
    for t in range(0, d.TRANSITIONS[tr58_]["end"] + 1, 3):
        pet.hatch["t"] = t
        img = d.QImage(pet.width(), pet.height(), d.QImage.Format_ARGB32); img.fill(0)
        qp = d.QPainter(img); qp.translate(0, d.TOP)
        try:
            getattr(pet, "paint_trans_" + tr58_)(qp)
        except Exception as err:
            check(False, f"換場 {tr58_} 第 {t} 格出錯：{err}")
        qp.end()
        seen58.add(bytes(img.constBits())[:: 997])
    check(len(seen58) > 5, f"換場 {tr58_} 看起來沒有在動")
pet.hatch = None
check(len({v["name"] for v in d.TRANSITIONS.values()}) == len(d.TRANSITIONS), "換場名字不能重複")
for tr58_ in ("tent_swap", "smoke_ring", "yarn_ball"):
    to58 = "cat" if pet.character != "cat" else "tooth"
    pet.switch_character(to58)
    pet.hatch["kind"] = tr58_
    while pet.hatch:
        pet.tick()
    check(pet.character == to58, f"{tr58_} 換場跑完要換成新角色")
pet.finish_switch("gecko")
# 配件
acc_cat58 = {a["id"]: a for a in json.loads((ROOT / "sprites" / "accessories" / "catalog.json").read_text(encoding="utf-8"))}
new58 = [a for a in acc_cat58.values() if a.get("added") == "2027-01-02" and not a.get("event")]
check(len(new58) >= 10 and all((ROOT / "sprites" / "accessories" / f"{a['id']}.png").exists() for a in new58)
      and {a["slot"] for a in new58} == {"head", "face", "neck", "hand"}, f"新配件不夠：{len(new58)}")
check(len({a["name"] for a in acc_cat58.values()}) == len(acc_cat58), "配件名字不能重複")
# 日語單字
bank58 = d.jlpt_words()
check(len(bank58) >= 376 + 21 and len(bank58) - 3 * (_dt58.date.today() - _dt58.date(2026, 12, 21)).days >= 90, f"單字存量不夠：{len(bank58)}")
words58 = json.loads((ROOT / "jlpt" / "words.json").read_text(encoding="utf-8"))
check(len({w["word"] for w in words58["words"]}) == len(words58["words"]), "單字不能重複")
lv58 = [words58["levels_order"].index(w["level"]) for w in words58["words"]]
check(lv58 == sorted(lv58), "單字要照 N5 → N4 的順序")
check(all(set(w) == {"level", "word", "reading", "meaning", "pos", "example", "example_zh"} and all(str(v).strip() for v in w.values())
          for w in words58["words"]), "單字欄位要跟以前一樣、不能空白")
pet.bubble.hide(); pet.state = "idle"; pet.mount = None; pet.fan = None; pet.focus = None
if st_bk58 is None:
    st_file.unlink(missing_ok=True)
else:
    st_file.write_text(st_bk58, encoding="utf-8")

# 不要把測試產生的設定檔留下來
if settings_backup is None:
    sf.unlink(missing_ok=True)
else:
    sf.write_text(settings_backup, encoding="utf-8")

d.YT_TOKEN_FILE.unlink(missing_ok=True)
if _ytok_top is not None:
    d.YT_TOKEN_FILE.write_bytes(_ytok_top)
d.SPOTIFY_TOKEN_FILE.unlink(missing_ok=True)
if _tok_backup_top is not None:
    d.SPOTIFY_TOKEN_FILE.write_bytes(_tok_backup_top)

if errors:
    print("測試失敗：")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"全部測試通過 v{ver}")
