"""
自動測試：每次推送新版本前一定要通過。
    QT_QPA_PLATFORM=offscreen python tests/smoke_test.py
"""
import os, sys, json, py_compile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["DESKTOPPET_NO_UPDATE"] = "1"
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
check({"base", "overear", "wired"} <= set(pet.variants), f"缺少造型資料夾：{set(pet.variants)}")
for var, sprites in pet.variants.items():
    for st in ("idle", "walk", "sleep", "drag", "fall", "happy"):
        check(st in sprites, f"{var} 缺少 {st} 動作圖片")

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
