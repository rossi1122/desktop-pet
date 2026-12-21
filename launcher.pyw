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


def main():
    env = dict(os.environ, DESKTOPPET_LAUNCHER="1")
    python = sys.executable                # 用 pythonw 啟動時這裡就是 pythonw.exe
    rolled_back = False
    restarts = 0
    while True:
        start = time.time()
        code = subprocess.call([python, str(MAIN)], cwd=str(APP), env=env)
        if code == RESTART_CODE and restarts < 5:
            restarts += 1
            continue
        if code != 0 and time.time() - start < 20 and not rolled_back:
            rolled_back = True
            if restore_backup():
                continue
        break


if __name__ == "__main__":
    main()
