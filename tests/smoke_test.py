"""
自動測試：每次推送新版本前一定要通過。
    QT_QPA_PLATFORM=offscreen python tests/smoke_test.py
"""
import os, sys, json, py_compile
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

for f in ("desktop_pet.py", "launcher.pyw"):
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
app = QApplication.instance() or QApplication(sys.argv)

pet = d.Pet()
pet.show()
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
        return ("head", "eyes", "neck", "hand")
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
for _ in range(60):
    pet.tick()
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

# 不要把測試產生的設定檔留下來
if settings_backup is None:
    sf.unlink(missing_ok=True)
else:
    sf.write_text(settings_backup, encoding="utf-8")

if errors:
    print("測試失敗：")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"全部測試通過 v{ver}")
