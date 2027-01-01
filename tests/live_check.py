"""
實機驗證：真的把寵物「從 main() 啟動」起來，再故意弄壞它。

    python tests/live_check.py                 全部跑一次
    python tests/live_check.py start twice     只跑指定的項目
    python tests/live_check.py --shots 資料夾   截圖存到哪裡（預設：暫存資料夾）

跟 smoke_test.py 的差別：smoke_test 在同一個程式裡直接呼叫函式；這裡是另外開一個程式，
走跟使用者一樣的啟動流程（單一執行鎖、系統匣、計時器、更新完的視窗）。

安全：整個程式會先複製到暫存資料夾再執行，用自己的暫存路徑和鎖，不會動到你真的設定檔、
存檔、登入憑證，也可以在平常那隻寵物開著的時候跑。不連網（斷網項目除外，那一項把連線導到
不存在的位置）。
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP = {".git", ".claude", "__pycache__", "backup", "house_fund", "docs", "user_settings.json", "local_state.json",
        "error.log", "say.txt", "spotify_token.json", "youtube_token.json", "phone_token.json", "phone_token.tmp"}

# 在寵物的程式裡面執行的部分：換掉 Pet，等真的 main() 跑起來以後照時間表操作
DRIVER = r'''
import json, os, sys
sys.path.insert(0, os.getcwd())
import desktop_pet as d
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

plan, out, shots = os.environ["LIVE_PLAN"], os.environ["LIVE_OUT"], os.environ["LIVE_SHOTS"]
log = {"plan": plan, "steps": [], "platform": None}


def done(code=0):
    with open(out, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False)
    QApplication.exit(code)


class LivePet(d.Pet):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        log["platform"] = QApplication.platformName()
        QTimer.singleShot(1500, lambda: getattr(self, "plan_" + plan)())

    def note(self, name, ok, info=""):
        log["steps"].append([name, bool(ok), str(info)])

    def shot(self, name):
        img = self.grab().toImage()
        img.save(os.path.join(shots, os.environ["LIVE_TAG"] + "_" + name + ".png"))
        seen = sum(1 for y in range(0, img.height(), 4) for x in range(0, img.width(), 4) if img.pixelColor(x, y).alpha() > 40)
        self.note("畫面不是空白：" + name, seen > 50, f"{seen} 個取樣點有畫面")

    def plan_quick(self):                       # 啟動後待一下就結束
        self.note("視窗有顯示", self.isVisible(), f"{self.width()}x{self.height()}")
        self.note("目前角色", self.character in d.CHARACTERS, self.character)
        QTimer.singleShot(1500, done)

    def plan_tour(self):                        # 三個角色都切換一次、各做一個動作，換場用真的時間播完
        self.note("視窗有顯示", self.isVisible(), f"{self.width()}x{self.height()}")
        self.queue = [c for c in d.CHARACTERS if c != self.character] + [self.character]
        self.shot("0_start_" + self.character)
        self.next_char()

    def next_char(self):
        if not self.queue:
            return done()
        want = self.queue.pop(0)
        self.switch_character(want)
        self.note("開始換場 → " + want, self.hatch is not None, (self.hatch or {}).get("kind"))
        self.wait_switch(want, 0)

    def wait_switch(self, want, waited):
        if self.hatch is not None and waited < 20000:
            return QTimer.singleShot(200, lambda: self.wait_switch(want, waited + 200))
        self.note("換成 " + want, self.character == want and self.hatch is None, f"花了約 {waited / 1000:.1f} 秒")
        act = self.meta["actions"][0]["id"]
        self.note(f"{want} 做動作 {act}", self.do_action(act), self.state)
        QTimer.singleShot(500, lambda: (self.shot(f"{want}_{act}"), QTimer.singleShot(400, self.next_char)))

    def plan_mash(self):                        # 換場播到一半一直切、一直叫牠做動作、一直顯示隱藏
        self.n = 0
        self.timer_mash = QTimer(self)
        self.timer_mash.timeout.connect(self.mash)
        self.timer_mash.start(20)

    def mash(self):
        self.n += 1
        self.switch_character(d.CHARACTERS[self.n % 3])
        self.do_action(self.meta["actions"][self.n % len(self.meta["actions"])]["id"])
        if self.n % 25 == 0:
            self.setVisible(not self.isVisible())
        if self.n >= 400:
            self.timer_mash.stop()
            self.setVisible(True)
            QTimer.singleShot(8000, self.after_mash)

    def after_mash(self):
        self.note("亂按 400 次後換場有結束", self.hatch is None, self.character)
        self.note("亂按後還看得到", self.isVisible())
        self.shot("after_mash")
        done()

    # ----- v1.53 坐騎：照使用者的操作走一次（大白鵝送上門 → 點一下收服 → 騎著散步 → 撿貝殼 → 紙鶴信差 → 合照 → 一週足跡）-----
    def plan_ride(self):
        import datetime
        cat = d.load_mount_catalog()
        self.mount_catalog = cat
        ms = d.mount_state()
        ms["owned"] = {m["id"]: "2026-12-20" for m in cat if m["id"] != NEWEST}
        ms["last_arrival"] = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        d.save_mount_state(ms)
        m = self.check_mount_arrival()
        self.note("今天的新坐騎（迷你空中鯨）送上門", m is not None and m["id"] == NEWEST, m and m["id"])
        self.note("同一時間不會送第二隻", self.check_mount_arrival() is None)
        QTimer.singleShot(1800, self.ride_mid)

    def ride_mid(self):
        w = self.mount_arrival
        if w is None:
            self.note("出現動畫還在", False)
            return done()
        img = w.grab().toImage()
        img.save(os.path.join(shots, os.environ["LIVE_TAG"] + "_arrival_mid.png"))
        self.note("出現動畫播到一半就點：不能收服", (w.mouseReleaseEvent(_Click()) or True) and not d.mount_state()["owned"].get(NEWEST))
        QTimer.singleShot(4500, self.ride_claim)

    def ride_claim(self):
        w = self.mount_arrival
        self.note("出現動畫播完了", w is not None and w.arrived, w and w.t)
        if w is None:
            return done()
        w.grab().toImage().save(os.path.join(shots, os.environ["LIVE_TAG"] + "_arrival_end.png"))
        w.mouseReleaseEvent(_Click())
        w.mouseReleaseEvent(_Click())
        ms = d.mount_state()
        self.note("點一下收服、自動騎上去", ms["owned"].get(NEWEST) and self.mount and self.mount["id"] == NEWEST, ms["riding"])
        self.set_state("walk", 2)
        QTimer.singleShot(1200, self.shot_whale)

    def shot_whale(self):                       # v1.58 騎著迷你空中鯨在空中游，再換捲毛羊駝（天冷蓋毛毯）
        self.shot("riding_whale")
        self.note("迷你空中鯨是飛行坐騎（會飄在空中）", self.mount and self.mount.get("kind") == "fly" and self.mount_lift() > 0, self.mount_lift())
        self.temp_bk = self.temperature
        self.temperature = 8.0                  # v1.58 羊駝毛毯暖呼呼：假裝 8 度
        self.ride("curly_alpaca", quiet=True)
        self.set_state("walk", 2)
        QTimer.singleShot(1200, self.shot_alpaca)

    def shot_alpaca(self):                      # v1.57 騎著捲毛羊駝散步，再換荷葉小舟淋雨
        self.shot("riding_alpaca")
        self.note("捲毛羊駝是地上坐騎（不會飄起來）", self.mount and self.mount.get("kind") == "ground" and self.mount_lift() == 0, self.mount_lift())
        self.note("8 度騎捲毛羊駝蓋上小毛毯", self.alpaca_warm_on())
        self.temperature = self.temp_bk
        self.ride("lotus_boat", quiet=True)
        self.weather_on = lambda: True          # v1.57 荷葉小舟下雨天：假裝在下雨
        self.sky = "rain"
        self.set_state("idle", 2)
        QTimer.singleShot(1200, self.shot_lotus)

    def shot_lotus(self):                       # v1.56 騎著荷葉小舟在桌面上划水
        self.shot("riding_lotus")
        self.note("荷葉小舟是水上坐騎（不會飄起來）", self.mount and self.mount.get("kind") == "water" and self.mount_lift() == 0, self.mount_lift())
        self.note("下雨騎荷葉小舟，葉子上多了小水珠", self.lotus_rain_on())
        del self.weather_on
        self.sky = ""
        class R:
            def random(self):
                return 0.0
            def uniform(self, a, b):
                return (a + b) / 2
        g0 = d.gems()
        b = self.check_float_bubble(rnd=R())    # v1.57 泡泡飄過：飄一顆、點破
        self.note("泡泡飄過：飄來一顆大泡泡", b is not None)
        if b is not None:
            for _ in range(20):
                d.QApplication.processEvents()
            b.grab().toImage().save(os.path.join(shots, os.environ["LIVE_TAG"] + "_float_bubble.png"))
            b.mouseReleaseEvent(_Click())
            b.mouseReleaseEvent(_Click())
            self.note("點破泡泡得 1 晶石（連點只算一次）", d.gems() == g0 + d.BUBBLE_GEMS, (g0, d.gems()))
        if self.ride_find is not None:
            self.ride_find.remove()
        n0 = int(self.adv["bag"].get("lotus_seed", 0))
        f = self.check_ride_finds(rnd=R())      # v1.58 荷葉採蓮子：漂來一顆蓮蓬、點一下
        self.note("騎荷葉小舟漂來蓮蓬", f is not None and f.kind == "lotus", f and f.kind)
        if f is not None:
            for _ in range(20):
                d.QApplication.processEvents()
            f.grab().toImage().save(os.path.join(shots, os.environ["LIVE_TAG"] + "_lotus_pod.png"))
            f.mouseReleaseEvent(_Click())
            f.mouseReleaseEvent(_Click())
            self.note("點蓮蓬得到 1 顆蓮子（連點只算一次）", int(self.adv["bag"].get("lotus_seed", 0)) == n0 + 1)
        self.ride("glow_jelly", quiet=True)
        self.is_dark = lambda now=None: True    # v1.56 水母夜燈：假裝天黑了
        self.set_state("idle", 2)
        QTimer.singleShot(1200, self.shot_jelly)

    def shot_jelly(self):                       # v1.55 騎著發光水母在空中飄
        self.shot("riding_jelly")
        self.note("天黑騎發光水母會亮起夜燈", self.jelly_glow_on())
        del self.is_dark
        self.note("騎發光水母會飄在空中", self.mount_lift() > 0, self.mount_lift())
        self.ride("steam_train", quiet=True)
        self.set_state("walk", 2)
        QTimer.singleShot(1200, self.shot_train)

    def shot_train(self):                       # v1.54 騎著小火車頭散步、整點報時冒蒸汽
        import datetime
        self.shot("riding_train")
        self.adv.pop("stamp_day", None)         # v1.55 車站章集點
        st0 = self.stamp_total()
        t0 = self.check_train_stamp()
        self.note("騎小火車頭蓋一個車站章", bool(t0) and self.stamp_total() == st0 + 1, t0)
        self.note("同一天不會蓋第二個章", self.check_train_stamp() is None)
        cd = d.MountCodexDialog(self)            # v1.56 車站章冊
        cd.show()
        d.QApplication.processEvents()
        cd.grab().toImage().save(os.path.join(shots, os.environ["LIVE_TAG"] + "_stamp_book.png"))
        self.note("坐騎圖鑑有車站章冊", len(cd.stamp_labels) == d.STAMP_GOAL and any(g for _, g in cd.stamp_labels), cd.stamp_labels[:2])
        cd.close()
        self.chime_hour = ""
        t = self.check_train_chime(datetime.datetime.combine(datetime.date.today(), datetime.time(10, 1)))
        self.note("騎小火車頭整點報時", bool(t) and self.steam_on(), t)
        self.shot("train_chime")
        self.note("同一個整點不會報兩次", self.check_train_chime(datetime.datetime.combine(datetime.date.today(), datetime.time(10, 3))) is None)
        self.ride("white_goose", quiet=True)
        self.set_state("walk", 2)
        QTimer.singleShot(1500, self.ride_finds)

    def ride_finds(self):
        self.shot("riding_goose")
        self.fan = None
        class R:
            def random(self):
                return 0.0
        g0 = d.gems()
        f = self.check_ride_finds(rnd=R())
        self.note("騎大白鵝：漂來小貝殼", f is not None and f.kind == "shell")
        if f is None:
            return done()
        def click_shell():
            f.grab().toImage().save(os.path.join(shots, os.environ["LIVE_TAG"] + "_shell.png"))
            f.mouseReleaseEvent(_Click()); f.mouseReleaseEvent(_Click())
            self.note("點小貝殼得 2 晶石（連點兩次只算一次）", d.gems() == g0 + 2, d.gems() - g0)
            QTimer.singleShot(1200, self.ride_letter)
        QTimer.singleShot(2500, click_shell)

    def ride_letter(self):
        class R:
            def random(self):
                return 0.0
        self.note("小貝殼撿完就消失", self.ride_find is None)
        self.ride("paper_crane", quiet=True)
        f = self.check_ride_finds(rnd=R())
        self.note("騎大紙鶴：飄來小紙條", f is not None and f.kind == "letter")
        if f is None:
            return done()
        def open_letter():
            f.mouseReleaseEvent(_Click())
            self.note("小紙條打開有字", "小紙條上寫著" in self.bubble.text, self.bubble.text[:30])
            menu = d.build_menu(self)                # v1.55 紙條回信：右鍵 → 坐騎 → 回一封信
            mm = next((a.menu() for a in menu.actions() if a.menu() and a.text().startswith("坐騎")), None)
            rp = [a for a in (mm.actions() if mm else []) if a.text().startswith("回一封信")]
            self.note("右鍵坐騎選單有「回一封信」", bool(rp) and rp[0].isEnabled())
            if rp:
                rp[0].trigger()
                self.note("回信後小紙鶴飛走", self.reply_crane_on())
                QTimer.singleShot(600, lambda: self.shot("reply_crane"))
            menu.deleteLater()
            QTimer.singleShot(1200, self.ride_photo)
        QTimer.singleShot(2000, open_letter)

    def ride_photo(self):
        import tempfile
        d.PHOTO_DIR_OVERRIDE = tempfile.mkdtemp(prefix="pet-photo-")
        dlg = d.MountCodexDialog(self)
        dlg.show()
        btn = dlg.photo_btns.get("white_goose")
        self.note("圖鑑有大白鵝的合照按鈕", btn is not None)
        if btn is not None:
            btn.click()
            files = os.listdir(d.PHOTO_DIR_OVERRIDE)
            self.note("按合照存成一張 PNG", len(files) == 1 and files[0].endswith(".png"), files)
            if files:
                import shutil
                shutil.copy(os.path.join(d.PHOTO_DIR_OVERRIDE, files[0]), os.path.join(shots, os.environ["LIVE_TAG"] + "_photo.png"))
        self.note("拍完合照還騎著大紙鶴", self.mount and self.mount["id"] == "paper_crane")
        dlg.close()
        self.dismount(quiet=True)                 # v1.54 拍照模式：右鍵 → 拍一張照片 → 背景：星空
        menu = d.build_menu(self)
        ph = [a for a in menu.actions() if a.menu() and a.text().startswith("拍一張照片")]
        self.note("右鍵有「拍一張照片」", bool(ph))
        if ph:
            before = set(os.listdir(d.PHOTO_DIR_OVERRIDE))
            [a for a in ph[0].menu().actions() if "星空" in a.text()][0].trigger()
            new = [f for f in os.listdir(d.PHOTO_DIR_OVERRIDE) if f not in before]
            self.note("拍照模式存成一張 PNG", len(new) == 1 and new[0].startswith("photo_"), new)
            if new:
                import shutil
                shutil.copy(os.path.join(d.PHOTO_DIR_OVERRIDE, new[0]), os.path.join(shots, os.environ["LIVE_TAG"] + "_pet_photo.png"))
        menu.deleteLater()
        mp = d.MapDialog(self)
        mp.show()
        self.note("桌面地圖切到一週的足跡", mp.toggle_week() == "week", mp.day_note.text()[:30])
        mp.grab().toImage().save(os.path.join(shots, os.environ["LIVE_TAG"] + "_map_week.png"))
        mp.close()
        self.ride("white_goose", quiet=True)
        QTimer.singleShot(800, done)

    def plan_ride_again(self):                  # 重新開機：還騎著大白鵝、不會再送一次
        self.note("重開以後還騎著大白鵝", self.mount and self.mount["id"] == "white_goose", (self.mount or {}).get("id"))
        self.note("重開以後不會再送一次", self.check_mount_arrival() is None)
        self.shot("ride_again")
        QTimer.singleShot(800, done)


NEWEST = "sky_whale"                            # 今天的新坐騎


class _Click:
    """假的滑鼠左鍵放開"""
    def button(self):
        from PySide6.QtCore import Qt
        return Qt.LeftButton


d.Pet = LivePet
code = d.main()
if not os.path.exists(out):
    done()
sys.exit(code)
'''


class Sandbox:
    """一份暫存的程式副本；設定檔和存檔都從零開始"""

    def __init__(self, shots, tag):
        self.tag = tag
        self.base = Path(tempfile.mkdtemp(prefix="pet-live-"))
        self.app, self.tmp, self.shots = self.base / "app", self.base / "tmp", shots
        self.tmp.mkdir()
        shutil.copytree(ROOT, self.app, ignore=lambda folder, names: [n for n in names if n in SKIP])
        (self.app / "_live_driver.py").write_text(DRIVER, encoding="utf-8")
        self.settings, self.state = self.app / "user_settings.json", self.app / "local_state.json"
        self.count = 0

    def start(self, plan, network=False, **extra):
        self.count += 1
        out = self.base / f"out{self.count}.json"
        env = dict(os.environ, LIVE_PLAN=plan, LIVE_OUT=str(out), LIVE_SHOTS=str(self.shots), LIVE_TAG=self.tag,
                   PYTHONIOENCODING="utf-8", PYTHONUTF8="1", DESKTOPPET_NO_UPDATE="1", TMPDIR=str(self.tmp), TEMP=str(self.tmp), TMP=str(self.tmp))
        env.pop("DESKTOPPET_LAUNCHER", None)
        if not network:
            env["DESKTOPPET_NO_NETWORK"] = "1"
        env.update(extra)
        log = open(self.base / f"log{self.count}.txt", "w+", encoding="utf-8", errors="replace")
        p = subprocess.Popen([sys.executable, "_live_driver.py"], cwd=self.app, env=env, stdout=log, stderr=subprocess.STDOUT)
        p.live = (out, log)
        return p

    def finish(self, p, timeout=90):
        out, log = p.live
        try:
            p.wait(timeout)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        log.seek(0)
        text = log.read()
        log.close()
        data = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
        return p.returncode, data, text

    def run(self, plan, timeout=90, **kw):
        return self.finish(self.start(plan, **kw), timeout)

    def close(self):
        shutil.rmtree(self.base, ignore_errors=True)


results = []


def report(item, ok, info=""):
    results.append((item, bool(ok), info))
    print(("  通過  " if ok else "  沒過  ") + item + (f"（{info}）" if info else ""), flush=True)


def common(item, box, code, data, text):
    """每一項都要符合：正常結束、沒有錯誤訊息、該做的步驟都有做"""
    for name, ok, info in data.get("steps", []):
        report(f"{item}：{name}", ok, info)
    report(f"{item}：程式正常結束", code == 0 and bool(data.get("steps")), f"代碼 {code}，畫面 {data.get('platform')}")
    err = box.app / "error.log"
    bad = "Traceback" in text or err.exists()
    report(f"{item}：沒有錯誤訊息", not bad)
    if bad:
        print((err.read_text(encoding="utf-8") if err.exists() else text)[-1500:])


def check_start(box):
    common("啟動", box, *box.run("tour", timeout=120))


def check_mash(box):
    common("亂按", box, *box.run("mash", timeout=120))


def check_twice(box):
    first = box.start("mash")
    time.sleep(3)
    code, data, text = box.run("quick", timeout=30)
    report("同時開兩個：第二隻自己結束", code == 0 and "已經在執行中" in text, text.strip()[-60:])
    code, data, _ = box.finish(first, 120)
    report("同時開兩個：第一隻不受影響", code == 0 and all(s[1] for s in data.get("steps", [])) and data.get("steps"))


def check_offline(box):
    dead = "http://127.0.0.1:9"                       # 沒有東西在聽的位置 = 跟斷網一樣連不上
    common("斷網", box, *box.run("tour", timeout=120, network=True, http_proxy=dead, https_proxy=dead,
                                 HTTP_PROXY=dead, HTTPS_PROXY=dead, no_proxy="", NO_PROXY=""))


def check_settings(box):
    """設定檔是使用者會用記事本改的，所以一定會有改壞的一天"""
    box.run("quick")
    good = json.loads(box.settings.read_text(encoding="utf-8"))
    good.update(collar_text="驗證用名字", temp_threshold=23)
    text = json.dumps(good, ensure_ascii=False, indent=2)

    box.settings.unlink()
    common("設定檔不見", box, *box.run("quick"))

    box.settings.write_text(text, encoding="utf-8-sig")
    common("設定檔有 BOM", box, *box.run("quick"))
    now = json.loads(box.settings.read_text(encoding="utf-8-sig"))
    report("設定檔有 BOM：自己改的設定還在", now.get("collar_text") == "驗證用名字", f"collar_text = {now.get('collar_text')}")

    broken = text.rstrip().rstrip("}").rstrip() + ",\n}"              # 最後多一個逗號：手動改設定檔最常見的錯
    box.settings.write_text(broken, encoding="utf-8")
    common("設定檔多一個逗號", box, *box.run("quick"))
    kept = [p.name for p in box.app.iterdir() if p.is_file() and p.suffix != ".py"
            and "驗證用名字" in p.read_text(encoding="utf-8", errors="ignore")]
    report("設定檔多一個逗號：自己改的內容還找得回來", kept, "、".join(kept) or "內容已經被預設值蓋掉")

    box.settings.write_text(json.dumps(dict(good, size="大"), ensure_ascii=False, indent=2), encoding="utf-8")
    common("設定值填錯（size 寫成文字）", box, *box.run("quick"))


def check_state(box):
    box.run("quick")
    st = json.loads(box.state.read_text(encoding="utf-8")) if box.state.exists() else {}
    st["驗證用標記"] = "進度" * 20
    text = json.dumps(st, ensure_ascii=False, indent=2)
    box.state.write_text(text[: len(text) - 10], encoding="utf-8")      # 存檔存到一半斷電
    common("存檔壞掉", box, *box.run("quick"))
    kept = [p.name for p in box.app.iterdir() if p.is_file() and p.suffix != ".py"
            and "進度進度" in p.read_text(encoding="utf-8", errors="ignore")]
    report("存檔壞掉：原本的內容還找得回來", kept, "、".join(kept) or "內容已經被蓋掉")


def check_ride(box):
    """v1.53 坐騎：大白鵝送上門、收服、撿貝殼、紙鶴信差、合照、一週足跡；再重開一次確認還騎著"""
    common("坐騎", box, *box.run("ride", timeout=120))
    common("坐騎重開", box, *box.run("ride_again", timeout=60))


CHECKS = {"start": check_start, "mash": check_mash, "twice": check_twice, "offline": check_offline,
          "settings": check_settings, "state": check_state, "ride": check_ride}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")            # Windows 命令提示字元印不出來的字不要當掉
    args = sys.argv[1:]
    shots = None
    if "--shots" in args:
        i = args.index("--shots")
        shots = Path(args[i + 1]).resolve()
        del args[i:i + 2]
    unknown = [a for a in args if a not in CHECKS]
    if unknown:
        print("沒有這個項目：", "、".join(unknown), "；可以用：", "、".join(CHECKS))
        return 2
    shots = shots or Path(tempfile.mkdtemp(prefix="pet-shots-"))
    shots.mkdir(parents=True, exist_ok=True)
    for name in args or CHECKS:
        print(f"[{name}]", flush=True)
        box = Sandbox(shots, name)
        try:
            CHECKS[name](box)
        finally:
            box.close()
    bad = [r for r in results if not r[1]]
    print(f"\n一共 {len(results)} 項，通過 {len(results) - len(bad)}，沒過 {len(bad)}")
    for item, _, info in bad:
        print("  沒過：" + item + (f"（{info}）" if info else ""))
    print("截圖：", shots)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
