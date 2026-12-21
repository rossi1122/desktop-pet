"""
叫桌面寵物說一句話（寫進桌面寵物資料夾的 say.txt，寵物 2 秒內就會說出來）。

在命令列：
    python tools/petsay.py "模擬跑完了！"
    python tools/petsay.py "模擬跑完了！" --action shine --seconds 10

在自己的 Python 程式裡：
    import sys
    sys.path.insert(0, r"C:/你的路徑/desktop-pet/tools")
    from petsay import petsay
    petsay("訓練完成，準確率 0.93", action="happy")

action 可以用：happy（開心跳一下），或角色自己的動作
（大蛇丸 tongue / tail_wiggle / shed / bask / hide / yawn / hunt、
  小咪 groom / stretch / knead / loaf / belly / box / scratch / puff、
  齒 brush / shine / shiver / floss / gargle / mirror / apple），
還有三隻都有的日常動作 chair / read / dance / wave / sneeze / think / exercise / look，
睡午覺是 nap（齒是 lounge）。
"""
import argparse
from pathlib import Path

PET_DIR = Path(__file__).resolve().parent.parent      # tools 的上一層就是桌面寵物的資料夾


def petsay(text, action=None, seconds=None, folder=None):
    """把話寫進 say.txt（如果寵物還沒讀上一句，就接在後面，不會蓋掉）"""
    folder = Path(folder) if folder else PET_DIR
    lines = []
    if action:
        lines.append(f"#action={action}")
    if seconds:
        lines.append(f"#seconds={float(seconds):g}")
    lines.append(" ".join(str(text).split()))
    path = folder / "say.txt"
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description="叫桌面寵物說一句話")
    ap.add_argument("text", nargs="+", help="要說的話")
    ap.add_argument("--action", help="順便做的動作，例如 happy、shine、stretch")
    ap.add_argument("--seconds", type=float, help="泡泡停幾秒（2～60）")
    ap.add_argument("--dir", help="桌面寵物的資料夾（預設是這個檔案的上一層）")
    a = ap.parse_args(argv)
    path = petsay(" ".join(a.text), a.action, a.seconds, a.dir)
    print(f"已寫進 {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
