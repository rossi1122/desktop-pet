"""
大蛇丸桌面寵物 啟動器
開機時由「啟動」資料夾裡的捷徑執行（pythonw launcher.pyw，不會出現黑色視窗）。

工作內容：
  1. 執行 desktop_pet.py
  2. 程式更新完回傳代碼 3 → 自動重新啟動新版本
  3. 新版本一啟動就當掉 → 自動還原成上一版（backup 資料夾），並記錄跳過這個版本
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

APP = Path(__file__).resolve().parent
MAIN = APP / "desktop_pet.py"
BACKUP = APP / "backup"
STATE = APP / "local_state.json"
RESTART_CODE = 3


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def restore_backup():
    if not BACKUP.is_dir():
        return False
    bad = read_json(APP / "version.json").get("version")
    for item in BACKUP.iterdir():
        dst = APP / item.name
        if dst.is_dir():
            shutil.rmtree(dst, ignore_errors=True)
        elif dst.exists():
            dst.unlink()
        if item.is_dir():
            shutil.copytree(item, dst)
        else:
            shutil.copy2(item, dst)
    state = read_json(STATE)
    state["skip_version"] = bad           # 之後不要再自動裝這個壞掉的版本
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    return True


RAPID_SEC = 20          # 執行不到這麼久就又要求重開，才算「連續快速重開」
MAX_RAPID = 5           # 連續快速重開超過這個次數才放棄（避免無限迴圈）


def main():
    env = dict(os.environ, DESKTOPPET_LAUNCHER="1")
    python = sys.executable                # 用 pythonw 啟動時這裡就是 pythonw.exe
    rolled_back = False
    rapid = 0
    while True:
        start = time.time()
        code = subprocess.call([python, str(MAIN)], cwd=str(APP), env=env)
        ran = time.time() - start
        if code == RESTART_CODE:
            # 正常使用一段時間後的更新或手動重新啟動不會累積次數，
            # 只有一啟動就馬上又要求重開（可能出問題了）才會累積
            rapid = rapid + 1 if ran < RAPID_SEC else 0
            if rapid <= MAX_RAPID:
                continue
            break
        if code != 0 and ran < RAPID_SEC and not rolled_back:
            rolled_back = True
            if restore_backup():
                continue
        break


if __name__ == "__main__":
    main()
