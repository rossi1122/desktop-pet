# 大蛇丸桌面寵物

Windows 桌面寵物，Python + PySide6。全程用繁體中文，更新內容寫給使用者看，要白話。

先讀這三份原則，做決定時以它們為準：

- @docs/PRODUCT.md
- @docs/DESIGN.md
- @docs/SECURITY.md

## 推送等於上線

推送到 `main` 而且 `version.json` 版本號變大，使用者的電腦最多 3 小時內會自動安裝。

- 推送前執行 `/verify`（`.claude/skills/verify/SKILL.md`），有一項沒過就不要推送。
- 發布步驟在 `README.md` 最後的「發布新版本的流程」。
- 不可以強制推送。

## 常用指令

```bash
python tests/smoke_test.py                              # 自動測試
python tests/live_check.py                              # 真的啟動，再故意弄壞
python tools/make_sprites.py sprites                    # 重新產生圖片
```

重新產生圖片後，像素沒變、只有 PNG 編碼不同的檔案要還原，不要 commit。

## 檔案在哪裡

- `desktop_pet.py`：主程式。`launcher.pyw`：重新啟動、啟動失敗時還原上一版
- `house_fund.py`、`house_us.py`：買房基金。改之前先讀 `docs/HOUSE_FUND_RESEARCH.md`，試過沒用的不要重試
- `ROADMAP.md`：要做的、做完的、不打算做的
- `docs/WINDOWS_CHECKLIST.md`：只有 Windows 實機看得到的項目
