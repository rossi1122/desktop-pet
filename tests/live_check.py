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


CHECKS = {"start": check_start, "mash": check_mash, "twice": check_twice, "offline": check_offline,
          "settings": check_settings, "state": check_state}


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
