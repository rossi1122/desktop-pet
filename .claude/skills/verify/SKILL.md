---
name: verify
description: 實際啟動桌面寵物、故意弄壞它，確認改動真的有用。改完 desktop_pet.py、launcher.pyw、圖片、設定或更新流程之後，以及 commit、推送新版本之前使用。
---

# 驗證桌面寵物

推送到 main 而且 version.json 變大，使用者的電腦最多 3 小時內就會自動裝上。所以推送前要親眼看到它能動，不能只看程式碼覺得對。

## 1. 準備

```bash
python -m pip install PySide6 pillow
```

雲端（Ubuntu）要看到真的視窗，再裝虛擬螢幕用的程式庫：`apt-get update && apt-get install -y libxcb-cursor0 libxkbcommon-x11-0 libxcb-icccm4 libxcb-keysyms1`。裝不起來就改用 `QT_QPA_PLATFORM=offscreen`，並在回報寫明「沒有用真的視窗」。

## 2. 自動測試

```bash
python tests/smoke_test.py > /tmp/test_out.txt 2>&1; tail -5 /tmp/test_out.txt
```

一定要看到「全部測試通過 v<現在的版本>」。

## 3. 真的啟動，再弄壞它

```bash
# Windows
python tests/live_check.py --shots shots
# 雲端 Linux
QT_QPA_PLATFORM=xcb xvfb-run -a -s "-screen 0 1280x800x24" python3 tests/live_check.py --shots /tmp/shots
```

| 項目 | 做什麼 |
|---|---|
| `start` | 從 main() 啟動，三個角色都切換一次、各做一個動作、截圖 |
| `mash` | 換場播到一半連續亂切、亂做動作、顯示隱藏 400 次 |
| `twice` | 同時開兩個：第二個要自己結束，第一個不受影響 |
| `offline` | 所有連線都連不上，照樣能用 |
| `settings` | 設定檔不見、有 BOM、多一個逗號、填錯種類 |
| `state` | 存檔存到一半斷掉 |
| `ride` | 坐騎：今天的新坐騎送上門、收服、整點報時、騎著撿貝殼、紙鶴信差、合照、拍照模式、一週足跡，再重開一次確認還騎著 |

只跑其中幾項：`python tests/live_check.py start settings`。它在暫存資料夾的副本裡執行，不會動到真的設定和存檔。

## 4. 自己看截圖

用 Read 打開截圖。「畫面不是空白」只代表有東西，不代表畫得對。確認角色完整、沒有破圖、項圈和配件的位置正確。

## 5. 測這次改的東西

上面是固定項目，不會剛好測到你這次改的功能。另外做這兩件事：

1. 照使用者的操作走一次新功能，並截圖。
2. 想一個會讓它出錯的情況再試一次，例如連點兩次、做到一半換角色、資料是空的、日期跨到隔天。

找到的問題要加進 `tests/smoke_test.py`；跟啟動流程有關的加進 `tests/live_check.py`。

## 6. 只有 Windows 看得到的

雲端測不到：開機自動啟動、系統匣、透明視窗與點不到模式、全螢幕時躲起來、多螢幕、耳機偵測、Spotify 視窗標題、媒體鍵、日文語音。改到這些就在 `docs/WINDOWS_CHECKLIST.md` 加一項，並在回報標「未驗證」。

## 7. 回報

- 跑了哪些指令、實際看到什麼結果（照貼最後幾行，不要只寫「通過」）
- 這次改的功能怎麼試的、截圖在哪裡
- 沒過的：錯誤訊息原文
- 沒跑到的：寫「未驗證」和原因，不可以算成通過

有任何一項沒過就不要推送。
