"""
大蛇丸桌面寵物 Desktop Pet  (Windows + Python + PySide6)
GitHub: https://github.com/rossi1122/desktop-pet

一般使用不需要直接執行這個檔案：安裝後開機會透過 launcher.pyw 自動啟動，
並且會自動從 GitHub 下載新版本，更新完跳出視窗告訴你更新了什麼。

手動執行（除錯用，會看到訊息）：
    python desktop_pet.py

個人設定請改 user_settings.json（第一次執行時自動建立，更新時不會被覆蓋）。
"""
import sys
import os
import json
import math
import random
import shutil
import tempfile
import threading
import time
import traceback
import urllib.request
import urllib.parse
import urllib.error
import zipfile
import wave
import array
import py_compile
import subprocess
import ssl
import datetime
from collections.abc import Mapping
import re
import html
from pathlib import Path

import house_fund                                  # 寵物買房基金（模擬股票交易遊戲）的計算：台股支線
import house_us                                    # 買房基金的美股支線（跟台股分開的另一份錢）
import phone_push                                  # 手機通知：買賣時用 Bark 傳到 iPhone（內容加密）
from PySide6.QtCore import (Qt, QTimer, QRectF, QPointF, QObject, Signal, QLockFile, QDir, QSize, QEvent, QUrl, QDate, QTime, QLocale,
                            QStandardPaths)
from PySide6.QtGui import (QPainter, QColor, QPixmap, QIcon, QAction, QActionGroup,
                           QPainterPath, QPen, QFont, QFontMetrics, QTransform, QCursor, QImage,
                           QRadialGradient, QPolygonF, QLinearGradient, QBrush)
from PySide6.QtWidgets import (QApplication, QWidget, QMenu, QSystemTrayIcon, QDialog,
                               QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QLineEdit,
                               QScrollArea, QFrame, QFileDialog, QGridLayout, QDateEdit,
                               QComboBox, QTimeEdit, QToolTip, QCheckBox, QProgressBar)

try:
    from PySide6.QtMultimedia import QMediaDevices
except ImportError:
    QMediaDevices = None
try:
    from PySide6.QtMultimedia import QSoundEffect
except ImportError:
    QSoundEffect = None

# ======================= 路徑與 GitHub =======================
if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).parent
else:
    APP_DIR = Path(__file__).resolve().parent
SPRITE_DIR = APP_DIR / "sprites"
VERSION_FILE = APP_DIR / "version.json"
SETTINGS_FILE = APP_DIR / "user_settings.json"
STATE_FILE = APP_DIR / "local_state.json"
BACKUP_DIR = APP_DIR / "backup"
ERROR_LOG = APP_DIR / "error.log"
SAY_FILE = APP_DIR / "say.txt"                   # 其他程式（MATLAB、Python 腳本）把文字寫進來，寵物就會說出來

REPO = "rossi1122/desktop-pet"
BRANCH = "main"
RAW_VERSION_URL = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/version.json"
ZIP_URL = f"https://codeload.github.com/{REPO}/zip/refs/heads/{BRANCH}"
API_URL = f"https://api.github.com/repos/{REPO}"
ZIP_BY_SHA = "https://codeload.github.com/{repo}/zip/{sha}"   # 用 commit 編號下載，不會拿到快取的舊版
RESTART_CODE = 3                                   # launcher.pyw 看到這個代碼就重新啟動
PROTECTED = {"user_settings.json", "local_state.json", "user_settings.broken.json", "local_state.broken.json", "backup", "error.log", "__pycache__", ".git", "say.txt", "spotify_token.json", "youtube_token.json",
             "phone_token.json", "house_fund"}

# ======================= 使用者設定（user_settings.json）=======================
DEFAULT_SETTINGS = {
    "_說明": "這個檔案是你的個人設定，自動更新不會覆蓋它。改完存檔後，對寵物按右鍵 → 重新啟動。",
    "character": "gecko",
    "_character 可用值": "gecko(大蛇丸) / cat(小咪) / tooth(齒)，也可以從右鍵 → 切換角色",
    "collar_text": "大蛇丸",
    "cat_name": "小咪",
    "tooth_name": "齒",
    "gift_enabled": True,
    "gift_interval_minutes": 30,
    "jlpt_enabled": True,
    "jlpt_daily_popup": True,
    "jp_voice": True,
    "_jp_voice 說明": "日語單字旁邊的「念給我聽」按鈕：用 Windows 內建的日文語音念讀音和例句（不連網；沒有日文語音的話到 Windows 設定 → 時間與語言 → 語音 新增「日本語」）",
    "word_note": True,
    "_word_note 說明": "單字小抽考：每天下午（14～19 點）寵物舉一張便條考你一個學過的單字，錯題本裡的優先；點便條看答案",
    "_jlpt_daily_popup 說明": "每天早上掉下「單字扭蛋」，點開看今天的 3 個單字",
    "jlpt_drop_time": "09:00",
    "focus_minutes": 25,
    "focus_long_minutes": 50,
    "break_minutes": 5,
    "focus_gift": True,
    "petting_enabled": True,
    "_petting 說明": "滑鼠在寵物頭上來回摸，牠會開心冒愛心並增加親密度",
    "focus_idle_minutes": 5,
    "_focus_idle_minutes 說明": "專注時超過這麼久沒動滑鼠或鍵盤，就算「離開座位」，倒數會暫停（0 = 關閉）",
    "focus_self_review": True,
    "focus_watch_apps": False,
    "_focus_watch_apps 說明": "true = 專注時切到下面這些網站／程式會提醒你（只看目前視窗標題，不記錄、不上傳）",
    "focus_distract_words": ["youtube", "facebook", "instagram", "threads", "netflix", "twitch",
                             "dcard", "ptt", "巴哈姆特", "steam", "discord"],
    "_focus 說明": "番茄鐘：右鍵 → 專注模式。專注完一輪會掉一個禮物（focus_gift），接著休息 break_minutes 分鐘",
    "stock_drop_time": "13:40",
    "_stock_drop_time 說明": "台股收盤（13:30）後幾點掉下寶箱，預設收盤後 10 分鐘",
    "jlpt_quiz_weekday": 6,
    "_jlpt_quiz_weekday 說明": "每週哪一天出複習和考卷：0=週一 … 6=週日",
    "jlpt_quiz_questions": 10,
    "transition_mode": "random",
    "ui_theme": "adventure",
    "_ui_theme 可用值": "adventure(冒險風：溫暖白羊皮紙＋古銅邊框＋深青綠按鈕、深色對話框) / classic(原本的奶油橘)",
    "glider_enabled": True,
    "mounts_enabled": True,
    "snore_chorus": True,
    "_snore_chorus 說明": "坐騎打呼合唱：騎著會打呼的大烏龜停下來時，寵物偶爾也跟著打一個小哈欠（90 秒最多一次）；false = 關掉",
    "beach_finds": True,
    "_beach_finds 說明": "海邊尋寶：騎著水上的坐騎（小帆船、大白鵝）時，螢幕底下偶爾漂來一個原創的小貝殼，點一下得 2 晶石（一天最多 3 個）；false = 關掉",
    "crane_letters": True,
    "_crane_letters 說明": "紙鶴信差：騎著大紙鶴時，偶爾有一張小紙條飄下來，點開是今天的單字或一句小提醒，得 1 晶石（一天最多 2 張）；false = 關掉",
    "train_chime": True,
    "_train_chime 說明": "小火車整點報時：騎著蒸汽小火車頭時，每個整點煙囪冒一大團蒸汽、說現在幾點（晚上 11 點到早上 8 點不報）；false = 關掉",
    "new_year_hat": True,
    "_new_year_hat 說明": "新年第一天：1 月 1 日第一次見面送一頂原創的新年小紅帽，那天一整天自動戴著（自己脫掉就不會再戴）；false = 關掉",
    "jelly_nightlight": True,
    "_jelly_nightlight 說明": "水母夜燈：天黑以後騎發光水母時，牠的光變亮一點，旁邊飄幾顆小光點；false = 關掉",
    "lotus_rain": True,
    "_lotus_rain 說明": "荷葉小舟下雨天：下雨時騎荷葉小舟，葉子上的小水珠變多、滾來滾去（只是畫面）；false = 關掉",
    "lunar_hat": True,
    "_lunar_hat 說明": "過年也戴新年小紅帽：農曆除夕到初五，有新年小紅帽的話頭上一起戴著，手上拿紅包；false = 過年只拿紅包",
    "weekend_lazy": True,
    "_weekend_lazy 說明": "週末模式：週六、週日比較懶散，常常躺下來、坐著發呆，比較少走來走去；false = 跟平常一樣",
    "focus_streak": True,
    "_focus_streak 說明": "專注連續天數：連續 2 天以上有完成專注，專注時頭上出現小火焰和天數；false = 關掉",
    "float_bubbles": True,
    "_float_bubbles 說明": "泡泡飄過：偶爾有一顆大肥皂泡從螢幕下面飄上來，點破得 1 晶石（一天最多 3 顆）；false = 關掉",
    "rare_bubble": True,
    "_rare_bubble 說明": "稀有泡泡：泡泡飄過偶爾是金色的，點破得 3 晶石（一天最多 1 顆）；false = 只有普通泡泡",
    "streak_colors": True,
    "_streak_colors 說明": "專注火焰變色：連續專注 7 天火焰變藍色、30 天變金色（只是畫面）；false = 一直是橘色",
    "lotus_seeds": True,
    "_lotus_seeds 說明": "荷葉採蓮子：騎荷葉小舟時偶爾漂來一顆蓮蓬，點一下得到食材「蓮子」（一天最多 2 顆）；false = 關掉",
    "alpaca_blanket": True,
    "_alpaca_blanket 說明": "羊駝毛毯暖呼呼：15 度以下騎捲毛羊駝，身上多一條小毛毯、不會冷到發抖；false = 關掉",
    "weekend_morning": True,
    "_weekend_morning 說明": "週末早晨：週六、週日第一次見面，寵物做伸展操說「今天不用早起～」；false = 關掉",
    "train_stamps": True,
    "_train_stamps 說明": "車站章集點：每天第一次騎蒸汽小火車頭時蓋一個原創車站章，集滿 7 個送晶石；false = 關掉",
    "countdown_cheer": True,
    "_countdown_cheer 說明": "倒數日加油：倒數日當天早上寵物身邊撒彩帶、頭上放煙火；剩下最後 10% 的時候提醒「最後衝刺」；false = 關掉",
    "offwork_hour": 18,
    "_offwork_hour 說明": "下班時間感知：每天這個時間（24 小時制）以後第一次看到你，寵物伸懶腰說「今天辛苦了」、報告今天專注幾輪、喝幾杯水；週五會多說「週末愉快」、放一小段煙火；0 = 關掉",
    "postcards_enabled": True,
    "_postcards_enabled 說明": "每天傍晚 5 點以後寵物寄一張原創風景明信片，收進明信片冊（右鍵 → 冒險 → 明信片冊）",
    "three_things_enabled": True,
    "_three_things_enabled 說明": "每日三件事：早上提醒寫下今天最重要的 3 件事，傍晚 6 點後問你完成了沒（右鍵 → 生活提醒）",
    "_mounts_enabled 說明": "坐騎：每天最多會有 1 隻坐騎送上門，點一下收服就能騎著散步（右鍵 → 坐騎）；false = 不送、也不騎",
    "_glider 說明": "把寵物從高處放開時，會撐開原創的條紋滑翔翼慢慢飄下來",
    "quests_enabled": True,
    "_quests 說明": "冒險日誌：每天 3 個小任務（喝水、專注、摸頭、單字、禮物），完成拿晶石，可以在晶石商店換配件",
    "hearts_enabled": True,
    "_hearts 說明": "愛心與體力：從很高的地方摔下來會少半顆心、愛心用完會累倒休息；滑翔會用掉體力；吃料理可以補",
    "heart_regen_minutes": 5,
    "_heart_regen_minutes 說明": "每幾分鐘自己恢復半顆心",
    "cold_temp": 15,
    "_cold_temp 說明": "低於這個溫度算「天冷」：冒險風的自動穿衣會換上雪原毛裘，沒穿保暖衣服又沒吃暖呼呼的料理會發抖",
    "forage_enabled": True,
    "forage_minutes": 25,
    "_forage 說明": "散步時大約每 25 分鐘撿到一個食材（蘑菇、紅莓、香草、河魚、蜂蜜、地瓜、蟋蟀），可以放進料理鍋",
    "seeds_enabled": True,
    "seed_minutes": 40,
    "_seeds 說明": "桌面邊邊偶爾冒出會發光的小芽（迷路的光芽），點一下收集；專注模式、全螢幕、離開電腦時不會出現",
    "campfire_enabled": True,
    "_campfire 說明": "晚上 9 點到早上 5 點寵物睡覺時，旁邊會升起營火（點營火可以煮東西）",
    "weather_react": True,
    "_weather_react 說明": "冒險風的天氣反應：下雨自動撐芋頭葉雨傘＋雨滴、打雷時縮起來發抖、大太陽戴探險帽（自己選了帽子就不會換；用 Open-Meteo 的天氣代碼，只看你設定的城市）",
    "map_enabled": True,
    "_map 說明": "桌面地圖：螢幕分成 15 區，寵物走過、被你拖過去或滑翔經過的地方會點亮；每天早上重新起霧，全部點亮有獎勵",
    "fishing_enabled": True,
    "fish_per_day": 10,
    "_fishing 說明": "釣魚：晚上營火旁邊會多一個小水池，白天也可以從 右鍵 → 冒險 → 去釣魚 叫出來；點一下甩竿，浮標沉下去時再點一下。每天最多釣 fish_per_day 條",
    "horn_tunes": True,
    "horn_volume": 0.4,
    "_horn_tunes 說明": "戴著旅人角笛（或鈴鐺角笛）時，早上第一次見面、開始專注、休息時會吹一段原創小曲（3～5 個音）；horn_volume 是音量 0～1",
    "weekly_chest": True,
    "glider_steer": True,
    "_glider_steer 說明": "滑翔時滑鼠在寵物左邊就往左飄、右邊就往右飄；落地時會翻一個滾",
    "fortune_enabled": True,
    "_fortune 說明": "算命石：每天早上桌面邊邊會出現一顆長青苔的圓石頭，點一下說今天的小提示、幸運色和幸運食材",
    "minigames_enabled": True,
    "eye_follow": True,
    "_eye_follow 說明": "視線跟著滑鼠：待機、走路時眼睛看向游標那一邊，游標在旁邊時會轉過來看你（只看游標位置，不記錄）",
    "welcome_back": 10,
    "_welcome_back 說明": "離開電腦幾分鐘（沒動滑鼠鍵盤）寵物就睡著；回來動一下滑鼠，寵物醒來說「歡迎回來」和離開了多久（0 = 關閉；專注時不算）",
    "cat_climb": True,
    "_cat_climb 說明": "小咪爬窗簾：小咪走到螢幕左右邊緣時，偶爾沿著邊緣往上爬一段，再跳下來（大蛇丸和齒不會爬）",
    "feed_enabled": True,
    "_feed 說明": "餵點心：右鍵 → 餵點心，大蛇丸吃蟋蟀、小咪吃罐罐、齒喝牛奶，一天最多 3 次",
    "mood_enabled": True,
    "_mood 說明": "心情與飽足度：摸頭、餵點心、玩小遊戲會變開心；時間久了會慢慢變無聊、肚子餓，寵物偶爾說一聲（關機的時間最多只算 3 小時）",
    "_minigames 說明": "小遊戲：齒打蛀牙蟲、大蛇丸抓蟋蟀、小咪追紅點（右鍵 → 冒險 → 小遊戲），一天最多從小遊戲拿 10 晶石",
    "achievements_enabled": True,
    "_achievements 說明": "成就徽章：料理、釣魚、光芽、羈絆、小遊戲…達成目標就拿到銅、銀、金徽章和晶石",
    "bubble_frame": "ink",
    "_bubble_frame 可用值": "冒險風對話框外框：ink(深色墨水) / parchment(羊皮紙) / night(星夜) / leaf(林間葉子) / ember(營火餘燼)，後面四種要在晶石商店買",
    "_weekly_chest 說明": "鑰匙與每週大寶箱：每天任務全部完成拿 1 把小鑰匙、桌面地圖全部點亮再拿 1 把，集滿 5 把在週日掉下大寶箱",
    "_transition_mode 可用值": "random(每次隨機) / egg(孵蛋) / smoke(煙霧變身) / portal(傳送門) / beam(光束傳送) / ruins(遺跡光陣) / box(紙箱驚喜) / bubble(肥皂泡泡) / flip(翻牌)，也可以從右鍵 → 切換角色 → 換場動畫 選",
    "size": 192,
    "pixel_art": True,
    "walk_speed": 2,
    "sleep_after_sec": 30,
    "accessory_mode": "auto",
    "_accessory_mode 可用值": "auto(自動偵測) / overear(耳罩式) / wired(有線) / base(不戴)",
    "device_rules": [],
    "_device_rules 範例": [["WH-1000XM5", "overear"], ["Realtek", "wired"]],
    "auto_update": True,
    "update_check_hours": 3,
    "weather_outfit": True,
    "outfit_mode": "auto",
    "_outfit_mode 可用值": "auto(依溫度) / short(短袖) / long(長袖) / none(不穿)",
    "weather_city": "台南",
    "latitude": 22.9969,
    "longitude": 120.2196,
    "temp_threshold": 20,
    "_temp_threshold 說明": "溫度大於等於這個值穿短袖，低於這個值穿長袖（攝氏）",
    "weather_check_minutes": 30,
    "stock_chest": True,
    "stocks": [["0050", "元大台灣50"], ["2330", "台積電"]],
    "us_stock_chest": True,
    "us_stocks": [["TSM", "台積電 ADR"], ["^SOX", "費城半導體指數"]],
    "_us_stocks 說明": "美股收盤寶箱要看的代號（Yahoo Finance 的代號，指數前面有 ^），格式 [代號, 名稱]",
    "us_stock_drop_time": "07:30",
    "_us_stock_drop_time 說明": "美股收盤（台灣時間清晨 4～5 點）後，早上幾點掉下美股寶箱",
    "us_adr_premium": True,
    "_us_adr_premium 說明": "台積電 ADR 換算成台股每股價格，順便算 ADR 溢價（1 股 ADR = 5 股台積電）",
    "us_big_move_pct": 3,
    "_us_big_move_pct 說明": "美股寶箱裡任何一個漲跌超過幾 %，寵物就特別反應（大漲開心跳、大跌安慰你；0 = 關閉）",
    "us_open_hint": True,
    "_us_open_hint 說明": "美股寶箱掉下來時，用台積電 ADR 換算說一句「台積電今天可能開高／開低」（只是換算，不是投資建議）",
    "house_enabled": True,
    "_house 說明": "寵物買房基金（模擬股票交易遊戲）：本金 1,000 元遊戲幣，最多同時抱 2 支上市股票，有空位的交易日 11:00 挑新的買零股，之後每個交易日 10:00 照策略決定續抱還是賣，目標存到 10 萬元蓋房子。用證交所的公開資料（打開美股保險才另外查 Yahoo Finance），不連券商、不會真的下單，不是投資建議",
    "house_fee_discount": 0.6,
    "_house_fee_discount 說明": "券商手續費折扣：0.6 = 6 折（元大電子下單：買 4,750 元收 4 元 ≈ 6 折）、1 = 不打折",
    "house_fee_min": 1,
    "_house_fee_min 說明": "零股手續費最低收幾元",
    "house_slippage_pct": 0.1,
    "_house_slippage_pct 說明": "零股價差（%）：零股常常買得比較貴、賣得比較便宜，買的時候多付、賣的時候少拿這麼多",
    "house_rest_margin": 1.0,
    "_house_rest_margin 說明": "現在的賣法過去十年平均每筆賺不到「買賣成本 × 這個數字」就休息一天（平均賺得比成本多很多，所以平常不會因為這個休息）",
    "house_strategy": "auto",
    "_house_strategy 說明": "什麼時候賣：auto = 寵物比較 7 種賣法自己選最好的；也可以指定 rank30（前 3 成就續抱）、rank15（前 15% 才續抱）、check20（每 20 天檢查）、hold20／hold40／hold60（抱 20／40／60 天）、stop15（前 3 成＋跌 15% 停損）",
    "house_slots": 2,
    "_house_slots 說明": "最多同時抱幾支股票：2（預設）= 錢分成兩份，比較不會大賠；1 = 一次只抱 1 支。改了以後手上的不會馬上賣掉。右鍵 → 寵物買房基金 → 台股支線 → 同時抱幾支",
    "house_us_insurance": False,
    "_house_us_insurance 說明": "美股保險：true = S&P 500 低於最近 200 天的平均時，先不買新的股票（手上的照原本的賣法）；預設關閉。右鍵 → 寵物買房基金 → 台股支線 → 美股保險 可以打開，也看得到用以前的股價模擬的好處和壞處",
    "us_house_enabled": True,
    "_us_house_enabled 說明": "買房基金的美股支線：跟台股分開的另一份錢（1,000 美元開始），只買 S&P 500 裡的個別公司，不買 ETF；每個美股交易日美東 10:30（台灣時間夏天 22:30、冬天 23:30）看一次",
    "us_house_slots": 2,
    "_us_house_slots 說明": "美股支線最多同時抱幾支股票：1、2（預設）、3，錢平分。改了以後手上的不會馬上賣掉",
    "us_house_guard": True,
    "_us_house_guard 說明": "美股支線的大盤保險：true（預設）= S&P 500 低於最近 200 天的平均時，先不買新的股票（手上的照原本的賣法）；false = 照常買",
    "us_house_fee_pct": 0.1,
    "_us_house_fee_pct 說明": "美股手續費（%）：元大複委託大多是 0.1%",
    "us_house_fee_usd": 3,
    "_us_house_fee_usd 說明": "美股每一筆另外收幾美元：查到的說法不一樣，先用比較貴的 3 美元；你的帳戶沒有收的話改成 0",
    "phone_notify": False,
    "phone_weekly": True,
    "_phone_notify 說明": "買房基金買進、賣出時傳通知到 iPhone（右鍵 → 寵物買房基金 → 手機通知，照步驟設定）。內容先加密，經過 Bark 的伺服器（api.day.app）送到手機；phone_weekly = 每週六多傳一則小報告",
    "chatter_enabled": True,
    "chatter_minutes": 20,
    "_chatter 說明": "寵物偶爾在頭上冒對話泡泡，說符合自己個性的話（專注模式中不會吵你）",
    "water_enabled": True,
    "water_minutes": 60,
    "water_goal": 8,
    "_water 說明": "每 water_minutes 分鐘提醒喝水，喝完點一下泡泡記一杯；達到 water_goal 杯有禮物",
    "eye_minutes": 20,
    "_eye 說明": "護眼 20-20-20：連續用電腦 eye_minutes 分鐘，提醒看 6 公尺外的地方 20 秒（點泡泡開始倒數）；離開 2 分鐘就重新計時，專注中、全螢幕不打擾；0 = 關閉",
    "sit_minutes": 60,
    "_sit 說明": "久坐提醒：連續用電腦 sit_minutes 分鐘（中間沒有離開超過 3 分鐘）就提醒起來走走，沒起來 20 分鐘後再說一次；0 = 關閉",
    "countdowns": [],
    "_countdowns 說明": "倒數日：例如 [{\"name\": \"口試\", \"date\": \"2027-01-15\", \"start\": \"2026-12-24\"}]（start 是開始準備的日子，用來畫進度條，可以不寫），每天第一次見面告訴你還剩幾天；右鍵 → 生活提醒 → 新增／管理倒數日 也可以加",
    "morning_line": True,
    "_morning_line 說明": "每天第一次見面時說一句鼓勵的話（每天一句，都是原創的）",
    "diary_enabled": True,
    "diary_weekday": 6,
    "_diary 說明": "寵物日記：每天記下喝水、專注、摸頭、護眼…的次數（不記內容），每週 diary_weekday（0=週一 … 6=週日）傍晚告訴你這週的總結；右鍵 → 寵物日記 看長條圖",
    "notes_enabled": True,
    "_notes 說明": "便條：右鍵 → 寫一張便條，到時間寵物拿給你（人不在電腦前就等你回來）；便條只存在自己電腦的 local_state.json",
    "sun_react": True,
    "rain_warn": 60,
    "_rain 說明": "帶傘提醒：Open-Meteo 今天的降雨機率（同一個天氣網址）到 rain_warn% 以上，早上第一次見面後提醒帶傘，寵物撐芋頭葉示範 10 分鐘；0 = 關閉",
    "click_through": False,
    "_click_through 說明": "點不到模式：滑鼠會穿過寵物，可以點到後面的東西（寵物還是會走來走去）；要關掉請在右下角系統匣的寵物圖示按右鍵",
    "holiday_enabled": True,
    "_holiday 說明": "節日：聖誕週（12/20～12/26）戴聖誕帽、旁邊下小雪，聖誕節送 20 晶石；跨年最後一小時倒數、午夜放煙火；農曆新年除夕到初五每天一個紅包（晶石）",
    "battery_warn": 20,
    "_battery 說明": "筆電沒插電、電量低於 battery_warn%（再低到 10% 會再說一次）時提醒插電；只讀 Windows 的電量，桌機不會有反應；0 = 關閉",
    "net_react": True,
    "_net 說明": "網路斷線感應：Windows 說沒有網路時，寵物頭上冒「？」，恢復時開心一下（只問 Windows，不會連任何網站）",
    "_sun_react 說明": "日出日落：天氣一起讀 Open-Meteo 的日出日落時間（同一個網站），天黑後大蛇丸（夜行性）比較活潑、白天比較愛睡；太陽下山時說一聲",
    "cpu_sense": True,
    "cpu_busy_percent": 85,
    "_cpu_sense 說明": "電腦 CPU 很忙時寵物會冒汗、走比較快（只讀 CPU 使用率，不看你在做什麼）",
    "shortcuts": [["Google 日曆", "https://calendar.google.com"],
                  ["成大 Moodle", "https://moodle.ncku.edu.tw"],
                  ["記事本", "notepad.exe"]],
    "_shortcuts 說明": "右鍵 → 快速開啟。格式 [名稱, 網址或程式路徑]；路徑用 / 就好，例如 C:/Program Files/MATLAB/R2024b/bin/matlab.exe",
    "say_inbox": True,
    "spotify_enabled": True,
    "_spotify 說明": "連結 Spotify 電腦版（不用登入）：偵測正在播的歌、跟著音樂搖擺飄音符、右鍵控制播放。只看 Spotify 自己的視窗標題，不存檔",
    "spotify_announce": True,
    "_spotify_announce 說明": "換歌時在頭上說出歌名（專注模式中不說）",
    "music_dance": True,
    "ear_minutes": 60,
    "_ear 說明": "耳朵休息提醒：連續聽音樂（Spotify）ear_minutes 分鐘就提醒休息一下、音量轉小（暫停超過 3 分鐘重新計時；專注中不打擾）；0 = 關閉",
    "spotify_focus_playlist": "",
    "_spotify_focus_playlist 說明": "專注時要聽的歌單：在 Spotify 對歌單按「分享 → 複製連結」，貼在這裡（https://open.spotify.com/playlist/...）",
    "spotify_focus_open": True,
    "_spotify_focus_open 說明": "開始專注時，如果音樂沒在播，就幫你打開上面的專注歌單",
    "spotify_pause_on_break": False,
    "spotify_client_id": "",
    "_spotify_client_id 說明": "連結 Spotify 帳號（Premium）用的 Client ID，右鍵 → 音樂 → 連結 Spotify 帳號 會一步步教你",
    "spotify_redirect_port": 8888,
    "spotify_api_nowplaying": True,
    "_spotify_api_nowplaying 說明": "連結帳號後，用手機或其他裝置放 Spotify 時寵物也知道在播什麼",
    "spotify_weekly_report": True,
    "youtube_enabled": True,
    "youtube_channels": [],
    "_youtube_channels 說明": "要追蹤新影片的 YouTube 頻道，右鍵 → YouTube → 追蹤的頻道 可以貼網址加入或從 Google Takeout 匯入",
    "youtube_check_minutes": 30,
    "youtube_focus_url": "",
    "_youtube_focus_url 說明": "專注時要聽的 YouTube／YouTube Music 歌單網址（沒設定 Spotify 專注歌單時才會用）",
    "focus_music_source": "auto",
    "_focus_music_source 可用值": "auto(有 Spotify 歌單用 Spotify，否則用 YouTube) / spotify / youtube / none",
    "hide_on_fullscreen": True,
    "youtube_client_id": "",
    "youtube_client_secret": "",
    "_youtube_client 說明": "連結 YouTube 帳號用的用戶端 ID 和密碼，右鍵 → YouTube → 連結 YouTube 帳號 會一步步教你",
    "youtube_use_subscriptions": True,
    "_youtube_use_subscriptions 說明": "連結帳號後，用你全部的訂閱頻道來通知新影片（頻道很多時會輪流檢查）",
    "youtube_save_playlist": "",
    "youtube_notify_only": [],
    "_youtube_notify_only 說明": "新影片只通知這些頻道（頻道 ID 清單；空的 = 全部都通知），右鍵 → YouTube → 新影片通知設定 可以勾選",
    "youtube_quiet": "",
    "_youtube_quiet 說明": "安靜時段不通知新影片，例如 \"23:00-08:00\"（空的 = 不設定）；時段結束後再一部一部說",
    "youtube_weekly": True,
    "_youtube_weekly 說明": "每週（跟單字複習同一天）傍晚 6 點後，整理這週追蹤頻道的新影片給你看（只顯示，不存檔）",
    "time_moves": True,
    "_time_moves 說明": "時間感知：早上比較常打招呼、做體操；晚上小咪伸懶腰打瞌睡、齒睡前刷牙；大蛇丸是夜行性，早上打哈欠、晚上精神好去喝水抓蟲",
    "_youtube_save_playlist 說明": "新影片「存起來」時放進哪個播放清單（第一次會自動建立一個私人清單「桌面寵物幫我存的」）",
    "_hide_on_fullscreen 說明": "全螢幕看影片、玩遊戲、簡報時寵物自動躲起來，退出全螢幕就回來（只判斷視窗大小，不看內容）",
    "_spotify_weekly_report 說明": "連結帳號後，每週日晚上 8 點後提醒你看「最近常聽的音樂」報告",
    "_spotify_pause_on_break 說明": "true = 專注完一輪要休息時，自動把音樂暫停",
    "_say_inbox 說明": "其他程式把文字寫進 say.txt，寵物就會說出來（例如 MATLAB 跑完模擬通知你），說明見 README",
}


BROKEN_FILES = []        # 這次啟動發現壞掉的檔案（main 會說一聲）


def broken_copy(path):
    path = Path(path)
    return path.with_name(path.stem + ".broken" + path.suffix)


def load_json(path, default):
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8-sig")          # -sig：記事本存成「UTF-8 含 BOM」也看得懂
    except (OSError, ValueError):
        return default
    try:
        return json.loads(text)
    except ValueError:
        if path in (SETTINGS_FILE, STATE_FILE) and text.strip():      # 等一下會被預設值蓋掉，先把原本的內容留一份
            try:
                shutil.copy2(path, broken_copy(path))
            except OSError as err:
                print("備份壞掉的檔案失敗：", path, err)
            if path.name not in BROKEN_FILES:
                BROKEN_FILES.append(path.name)
        return default


def save_json(path, data):
    """先寫到旁邊的暫存檔再換過去：寫到一半當機或斷電，原本的檔案還是好的"""
    path = Path(path)
    text = json.dumps(data, ensure_ascii=False, indent=2)
    tmp = path.with_name(f"{path.name}.{threading.get_ident()}.tmp")
    try:
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    except OSError:                                          # 檔案剛好被別的程式開著，換不過去：直接寫
        tmp.unlink(missing_ok=True)
        try:
            path.write_text(text, encoding="utf-8")
        except OSError as err:
            print("寫入失敗：", path, err)


BAD_SETTINGS = []        # 填錯、先用預設值的設定（main 會說一聲）


def usable(value, default):
    """設定值的種類對不對：要數字的地方填文字、要清單的地方填別的，程式會打不開"""
    if isinstance(default, bool):
        return isinstance(value, (bool, int))
    if isinstance(default, (int, float)):
        try:
            return float(value) == float(value)              # "23" 這種寫成文字的數字也可以；NaN 不行
        except (TypeError, ValueError):
            return False
    if isinstance(default, (list, dict)):
        return isinstance(value, type(default))
    return True


def load_settings():
    user = load_json(SETTINGS_FILE, {})
    if not isinstance(user, dict):
        user = {}
    merged = dict(DEFAULT_SETTINGS)
    merged.update(user)
    if merged != user:                     # 新版本加了新設定 → 補進檔案（保留使用者原本的值）
        save_json(SETTINGS_FILE, merged)
    for key, default in DEFAULT_SETTINGS.items():            # 填錯的只在這次用預設值，檔案裡不改，方便使用者找到
        if not usable(merged[key], default):
            BAD_SETTINGS.append(key)
            merged[key] = default
    return merged


S = load_settings()
SIZE = int(S["size"])
PIXEL_ART = bool(S["pixel_art"])
WALK_SPEED = S["walk_speed"]
SLEEP_AFTER = S["sleep_after_sec"]
COLLAR_TEXT = S["collar_text"]
TOP = round(SIZE * 24 / 64)        # 頭頂上方預留的透明空間，帽子、氣球才不會被切掉
CHARACTERS = ["gecko", "cat", "tooth"]


def char_name(char):
    return {"cat": S["cat_name"], "tooth": S["tooth_name"]}.get(char, S["collar_text"])


def save_setting(key, value):
    # 執行中檔案被改壞了：用記憶體裡的設定接著存，不要只剩這一項
    data = load_json(SETTINGS_FILE, dict(S) if SETTINGS_FILE.exists() else {})
    data[key] = value
    save_json(SETTINGS_FILE, data)
    S[key] = value                         # 馬上生效，不用重新啟動
    S[key] = value
DEVICE_RULES = [tuple(r) for r in S["device_rules"] if len(r) == 2]
FPS = 30
GRAVITY = 1.5
COLLAR_TEXT_COLOR = QColor(255, 236, 205)
BODY_COLOR = QColor(255, 196, 120)


# ======================= 版本 =======================
def parse_ver(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return (0,)


def local_version_info():
    return load_json(VERSION_FILE, {"version": "0.0.0", "changes": {}})


LOCAL = local_version_info()
VERSION = LOCAL.get("version", "0.0.0")

# ======================= 耳機判斷 =======================
SPEAKER_WORDS = ["喇叭", "揚聲器", "speaker", "hdmi", "displayport", "顯示器", "monitor",
                 "digital audio", "s/pdif", "數位音訊"]
EAR_WORDS = ["耳機", "headphone", "headset", "earphone", "耳麥", "airpods", "buds", "hands-free", "免持"]
WIRED_WORDS = ["realtek", "usb-c", "type-c", "jack", "adapter", "3.5", "line out", "有線"]
ACCESSORY_NAMES = {"auto": "自動偵測", "overear": "耳罩式耳機", "wired": "有線耳機", "base": "不戴"}


def classify_device(name: str) -> str:
    n = name.lower()
    for keyword, acc in DEVICE_RULES:
        if keyword.lower() in n:
            return acc
    if any(w in n for w in SPEAKER_WORDS):
        return "base"
    if any(w in n for w in EAR_WORDS):
        return "wired" if any(w in n for w in WIRED_WORDS) else "overear"
    return "base"


def current_audio_device() -> str:
    if QMediaDevices is None:
        return ""
    return QMediaDevices.defaultAudioOutput().description()


# ======================= 開機自動啟動 =======================
def startup_shortcut():
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "DesktopPet.lnk"


def autostart_enabled():
    lnk = startup_shortcut()
    return bool(lnk and lnk.exists())


def set_autostart(enable: bool):
    lnk = startup_shortcut()
    if lnk is None or sys.platform != "win32":
        return False
    if not enable:
        try:
            lnk.unlink()
        except OSError:
            pass
        return True
    pyw = Path(sys.executable).with_name("pythonw.exe")
    launcher = APP_DIR / "launcher.pyw"
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{lnk}');"
          "$s.TargetPath='{pyw}';$s.Arguments=[char]34+'{launcher}'+[char]34;"
          "$s.WorkingDirectory='{wd}';$s.Save()").format(lnk=lnk, pyw=pyw, launcher=launcher, wd=APP_DIR)
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return True
    except (OSError, subprocess.CalledProcessError) as err:
        print("設定開機啟動失敗：", err)
        return False


# ======================= 自動更新 =======================
def gh_get(url, accept, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "desktop-pet", "Accept": accept,
                                               "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch_remote_version():
    """先問 GitHub API 最新的 commit，再讀那個 commit 的 version.json（不會被 CDN 快取卡住）；
    API 失敗（例如超過每小時次數）才改用 raw 檔案。回傳的 dict 會帶 _sha。"""
    try:
        sha = gh_get(f"{API_URL}/commits/{BRANCH}", "application/vnd.github.sha").decode().strip()
        if len(sha) >= 7:
            raw = gh_get(f"{API_URL}/contents/version.json?ref={sha}", "application/vnd.github.raw")
            info = json.loads(raw.decode("utf-8"))
            info["_sha"] = sha
            return info
    except Exception as err:
        print("[更新] GitHub API 失敗，改用 raw 檔案：", err)
    req = urllib.request.Request(f"{RAW_VERSION_URL}?t={int(time.time())}",
                                 headers={"Cache-Control": "no-cache", "User-Agent": "desktop-pet"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def download_and_apply(remote_version, sha=None):
    """下載新版 → 檢查 → 備份目前版本 → 覆蓋。成功回傳 True。"""
    tmp = Path(tempfile.mkdtemp(prefix="desktop-pet-"))
    try:
        zpath = tmp / "update.zip"
        url = ZIP_BY_SHA.format(repo=REPO, sha=sha) if sha else ZIP_URL
        req = urllib.request.Request(url, headers={"User-Agent": "desktop-pet"})
        with urllib.request.urlopen(req, timeout=60) as r, open(zpath, "wb") as f:
            shutil.copyfileobj(r, f)
        with zipfile.ZipFile(zpath) as z:
            z.extractall(tmp / "x")
        roots = [p for p in (tmp / "x").iterdir() if p.is_dir()]
        if not roots:
            raise RuntimeError("壓縮檔內容不正確")
        new = roots[0]
        # 基本檢查：必要檔案存在、版本正確、程式能編譯
        info = load_json(new / "version.json", {})
        if info.get("version") != remote_version:
            raise RuntimeError("下載到的版本號不符")
        for must in ("desktop_pet.py", "launcher.pyw", "sprites"):
            if not (new / must).exists():
                raise RuntimeError(f"缺少 {must}")
        for py in new.glob("*.py"):                       # 主程式和 house_fund.py 等都要能編譯
            py_compile.compile(str(py), doraise=True)

        # 備份目前版本（失敗時 launcher 會自動還原）
        if BACKUP_DIR.exists():
            shutil.rmtree(BACKUP_DIR, ignore_errors=True)
        BACKUP_DIR.mkdir()
        for item in APP_DIR.iterdir():
            if item.name in PROTECTED or item.name.startswith("sprites_"):
                continue
            dst = BACKUP_DIR / item.name
            if item.is_dir():
                shutil.copytree(item, dst)
            else:
                shutil.copy2(item, dst)

        # 覆蓋新檔案（使用者設定不動）
        for item in new.iterdir():
            if item.name in PROTECTED:
                continue
            dst = APP_DIR / item.name
            if item.is_dir():
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.copytree(item, dst)
            else:
                shutil.copy2(item, dst)
        return True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class Updater(QObject):
    updated = Signal(str)           # 新版本號
    status = Signal(str)            # 給「檢查更新」按鈕用的訊息

    def __init__(self, parent=None):
        super().__init__(parent)
        self.busy = False

    def check(self, manual=False):
        if self.busy:
            return
        self.busy = True
        threading.Thread(target=self._run, args=(manual,), daemon=True).start()

    def _run(self, manual):
        try:
            remote = fetch_remote_version()
            rv = remote.get("version", "0.0.0")
            state = load_json(STATE_FILE, {})
            if parse_ver(rv) <= parse_ver(VERSION):
                if manual:
                    self.status.emit(f"已經是最新版本 v{VERSION}")
                return
            if rv == state.get("skip_version") and not manual:
                return
            print(f"[更新] 發現新版本 v{rv}，下載中…")
            if manual:
                self.status.emit(f"發現新版本 v{rv}，下載中…")
            if download_and_apply(rv, remote.get("_sha")):
                self.updated.emit(rv)
        except Exception as err:          # 網路不通等狀況：安靜地等下次再試
            print("[更新] 失敗：", err)
            if manual:
                self.status.emit(f"檢查更新失敗：{err}")
        finally:
            self.busy = False


def restart_command():
    """重新啟動要執行的指令：優先開一個「全新的」launcher（用硬碟上最新版的 launcher.pyw），
    這樣舊的 launcher 就算有 bug 也會跟著結束，不會一直留在背景。"""
    launcher = APP_DIR / "launcher.pyw"
    pyw = Path(sys.executable).with_name("pythonw.exe")
    exe = str(pyw) if pyw.exists() else sys.executable
    if launcher.exists():
        return [exe, str(launcher)]
    return [sys.executable, str(APP_DIR / "desktop_pet.py")]


def restart_app():
    """更新完或手動重新啟動：開一個新的 launcher → 自己用代碼 0 結束（舊 launcher 看到 0 也會結束）。
    新的寵物會等舊的完全關掉（DESKTOPPET_RESTARTED 讓它多等幾秒拿單一執行的鎖）。"""
    env = dict(os.environ, DESKTOPPET_RESTARTED="1")
    env.pop("DESKTOPPET_LAUNCHER", None)
    flags = 0
    if sys.platform == "win32":
        flags = getattr(subprocess, "DETACHED_PROCESS", 0x8) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)
    try:
        subprocess.Popen(restart_command(), cwd=str(APP_DIR), env=env, creationflags=flags)
    except OSError as err:                                   # 開不了新的就退回舊方法
        print("[重新啟動] 開新的 launcher 失敗：", err)
        if os.environ.get("DESKTOPPET_LAUNCHER") == "1":
            QApplication.exit(RESTART_CODE)
            return
    QApplication.exit(0)


# ======================= 更新內容視窗 =======================
class ChangelogDialog(QDialog):
    def __init__(self, title, versions, icon_pm=None):
        super().__init__(None)
        self.setWindowTitle("大蛇丸更新通知")
        lay = card_widget(self, 420)
        head = QHBoxLayout()
        if icon_pm is not None:
            ic = QLabel()
            ic.setPixmap(icon_pm.scaled(72, 72, Qt.KeepAspectRatio, Qt.FastTransformation))
            head.addWidget(ic)
        t = QLabel(title)
        t.setStyleSheet("font-size: 19px; font-weight: bold;")
        t.setWordWrap(True)
        head.addWidget(t, 1)
        lay.addLayout(head)

        html = ""
        for ver, items in versions:
            html += f"<p style='margin:6px 0 2px 0; font-weight:bold; color:#C0601A;'>v{ver}</p><ul style='margin:0;'>"
            html += "".join(f"<li style='margin:3px 0;'>{x}</li>" for x in items)
            html += "</ul>"
        body = QLabel(html)
        body.setTextFormat(Qt.RichText)
        body.setWordWrap(True)
        body.setStyleSheet("font-size: 14px;")
        self.scroll = FitScroll(body)                 # 內容太長就捲動，「確認」按鈕永遠在下面看得到
        lay.addWidget(self.scroll, 1)

        btn = QPushButton("確認")
        btn.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(btn)
        row.addStretch()
        lay.addLayout(row)

    def showEvent(self, e):
        super().showEvent(e)
        place_center(self)

    # 無邊框視窗也可以拖著移動
    def mousePressEvent(self, e):
        self._drag = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if getattr(self, "_drag", None) is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag)


def pending_changes():
    """回傳 (標題, [(版本, [更新項目])]) ；沒有要顯示的就回傳 None"""
    state = load_json(STATE_FILE, {})
    seen = state.get("last_seen_version")
    changes = LOCAL.get("changes", {})
    if seen is None:
        title = f"大蛇丸安裝完成！目前版本 v{VERSION}"
        vers = [(VERSION, changes.get(VERSION, ["歡迎使用大蛇丸桌面寵物！"]))]
    elif parse_ver(VERSION) > parse_ver(seen):
        title = f"大蛇丸更新了！ v{seen} → v{VERSION}"
        vers = sorted(((v, c) for v, c in changes.items()
                       if parse_ver(seen) < parse_ver(v) <= parse_ver(VERSION)),
                      key=lambda x: parse_ver(x[0]), reverse=True)
        if not vers:
            vers = [(VERSION, ["程式已更新到最新版本"])]
    else:
        return None
    return title, vers


def mark_seen():
    state = load_json(STATE_FILE, {})
    state["last_seen_version"] = VERSION
    save_json(STATE_FILE, state)


# ======================= 天氣 → 衣服 =======================
OUTFIT_NAMES = {"auto": "依溫度自動", "short": "短袖", "long": "長袖", "none": "不穿",
                "cloak": "旅人斗篷", "ranger": "遊俠皮甲", "snow": "雪原毛裘",
                "dune": "沙丘頭巾裝", "night": "夜行斗篷"}
ADVENTURE_OUTFITS = {             # 冒險裝備的套裝效果
    "cloak": "滑翔時體力少用 40%、飄得更慢",
    "ranger": "更常撿到食材、發現光芽；每個任務多 3 晶石",
    "snow": "天冷不會發抖、冷天愛心恢復快一倍",
    "dune": "大太陽或 28 度以上時愛心恢復快一倍",
    "night": "天黑後更常撿到食材、發現光芽",
}
HOT_TEMP = 28                     # 幾度以上算大熱天（沙丘頭巾裝的套裝效果）
WEATHER_URL = ("https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
               "&current=temperature_2m,weather_code,is_day&daily=sunrise,sunset,precipitation_probability_max"
               "&forecast_days=1&timezone=Asia%2FTaipei")
SUN_CACHE = {}                         # 最近一次讀到的日出日落（同一個天氣網址一起讀）
SKY_NAMES = {"rain": "下雨", "storm": "打雷", "sun": "大太陽"}


def sky_for_code(code, is_day=1, temp=None):
    """Open-Meteo 的天氣代碼（WMO）→ rain（毛毛雨、雨、陣雨、雪）/ storm（雷雨）/ sun（白天晴朗又熱）/ 空字串"""
    if code is None:
        return ""
    code = int(code)
    if code >= 95:
        return "storm"
    if 51 <= code <= 67 or 71 <= code <= 77 or 80 <= code <= 86:
        return "rain"
    if code <= 1 and is_day and (temp is None or temp >= 25):
        return "sun"
    return ""


def outfit_for_temp(temp, threshold=None, cold=None):
    if temp is None:
        return "none"
    threshold = S["temp_threshold"] if threshold is None else threshold
    cold = float(S["cold_temp"]) if cold is None else cold
    if temp >= threshold:
        return "short"
    if adventure() and temp < cold:              # 冒險風：天冷換上雪原毛裘（像遊戲裡的禦寒衣物）
        return "snow"
    return "long"


def parse_weather(data):
    cur = data["current"]
    code = cur.get("weather_code")
    return float(cur["temperature_2m"]), (None if code is None else int(code)), int(cur.get("is_day", 1))


def parse_sun(data):
    """Open-Meteo daily 的日出日落 → {"date", "rise": "06:35", "set": "17:12"}；沒有就回傳 None"""
    day = (data or {}).get("daily") or {}
    rise, sset = (day.get("sunrise") or [None])[0], (day.get("sunset") or [None])[0]
    if not rise or not sset or len(rise) < 16 or len(sset) < 16:
        return None
    out = {"date": rise[:10], "rise": rise[11:16], "set": sset[11:16]}
    rain = (day.get("precipitation_probability_max") or [None])[0]
    if isinstance(rain, (int, float)) and not isinstance(rain, bool):
        out["rain"] = max(0, min(100, int(rain)))                  # 今天的最高降雨機率（帶傘提醒用）
    return out


def fetch_weather():
    """回傳 (氣溫, 天氣代碼, 是不是白天)；日出日落順便存進 SUN_CACHE"""
    url = WEATHER_URL.format(lat=S["latitude"], lon=S["longitude"])
    req = urllib.request.Request(url, headers={"User-Agent": "desktop-pet"})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8"))
    sun = parse_sun(data)
    if sun:
        SUN_CACHE.clear()
        SUN_CACHE.update(sun)
    return parse_weather(data)


def fetch_temperature():
    return fetch_weather()[0]


# ======================= 台股收盤 =======================
TW_TZ = datetime.timezone(datetime.timedelta(hours=8))
STOCK_DAY_URL = "https://www.twse.com.tw/exchangeReport/STOCK_DAY?response=json&date={ym}01&stockNo={code}"


def twse_context():
    """證交所憑證在 Python 3.13+ 的嚴格檢查下會失敗，只關掉 strict 旗標（仍然驗證憑證）"""
    ctx = ssl.create_default_context()
    if hasattr(ssl, "VERIFY_X509_STRICT"):
        ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return ctx


def to_num(text):
    t = str(text).replace(",", "").replace("X", "").replace("+", "").strip()
    try:
        return float(t)
    except ValueError:
        return 0.0


def parse_stock_day(js, code, default_name):
    """解析證交所 STOCK_DAY 回傳的 JSON，回傳最後一個交易日的資料，沒有資料回傳 None"""
    if js.get("stat") != "OK" or not js.get("data"):
        return None
    row = js["data"][-1]
    y, m, d = (int(x) for x in row[0].split("/"))
    close = to_num(row[6])
    change = to_num(row[7])
    if str(row[7]).strip().startswith("-"):
        change = -abs(change)
    prev = close - change
    name = default_name
    parts = str(js.get("title", "")).split()
    if code in parts and parts.index(code) + 1 < len(parts):
        name = parts[parts.index(code) + 1]
    return {"code": code, "name": name, "date": f"{y + 1911:04d}{m:02d}{d:02d}",
            "close": close, "change": change, "pct": (change / prev * 100) if prev else 0.0}


def fetch_stock(code, name):
    now = datetime.datetime.now(TW_TZ)
    months = [now.strftime("%Y%m")]
    first = now.replace(day=1) - datetime.timedelta(days=1)
    months.append(first.strftime("%Y%m"))           # 月初還沒有資料時改看上個月
    ctx = twse_context()
    for ym in months:
        req = urllib.request.Request(STOCK_DAY_URL.format(ym=ym, code=code),
                                     headers={"User-Agent": "Mozilla/5.0 desktop-pet"})
        with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
            js = json.loads(r.read().decode("utf-8"))
        info = parse_stock_day(js, code, name)
        if info:
            return info
        time.sleep(1.5)
    return None


MIS_URL = "https://mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch={ch}&json=1&delay=0"


def parse_mis(js, names):
    """解析證交所即時行情（收盤後就是當天收盤價）。z=成交價、y=昨收、d=日期"""
    items, date = [], None
    for m in js.get("msgArray", []):
        code = m.get("c")
        try:
            close = float(m.get("z"))
            prev = float(m.get("y"))
        except (TypeError, ValueError):
            return None                              # 有一檔沒有成交價 → 改用盤後資料
        change = close - prev
        items.append({"code": code, "name": names.get(code) or m.get("n", code), "date": m.get("d"),
                      "close": close, "change": change, "pct": change / prev * 100 if prev else 0.0})
        date = m.get("d")
    if not items or len(items) != len(names):
        return None
    return {"date": date, "items": items}


def fetch_mis():
    names = {c: n for c, n in S["stocks"]}
    ch = "%7C".join(f"tse_{c}.tw" for c in names)
    req = urllib.request.Request(MIS_URL.format(ch=ch), headers={
        "User-Agent": "Mozilla/5.0 desktop-pet", "Referer": "https://mis.twse.com.tw/stock/index.jsp"})
    with urllib.request.urlopen(req, timeout=15, context=twse_context()) as r:
        return parse_mis(json.loads(r.read().decode("utf-8")), names)


def fetch_stocks():
    try:
        data = fetch_mis()
        if data and data["date"] == datetime.datetime.now(TW_TZ).strftime("%Y%m%d"):
            return data
    except Exception as err:
        print("[台股] 即時行情失敗，改用盤後資料：", err)
    result = []
    for code, name in S["stocks"]:
        info = fetch_stock(code, name)
        if info:
            result.append(info)
        time.sleep(1.5)                             # 證交所有頻率限制，慢慢查
    if not result:
        return None
    return {"date": max(x["date"] for x in result), "items": result}


def hhmm(text, default):
    try:
        h, m = (int(x) for x in str(text).split(":"))
        return h * 60 + m
    except ValueError:
        return default


def stock_check_due(cached_date, now=None):
    """交易日（週一～五）過了掉寶箱時間（預設 13:40），而且還沒拿到今天的收盤價"""
    now = now or datetime.datetime.now(TW_TZ)
    if now.weekday() >= 5 or cached_date == now.strftime("%Y%m%d"):
        return False
    return now.hour * 60 + now.minute >= hhmm(S["stock_drop_time"], 13 * 60 + 40)


# ======================= 美股收盤（台積電 ADR、費城半導體指數）=======================
YAHOO_CHART = "https://{host}/v8/finance/chart/{sym}?range=10d&interval=1d"
FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start}"
FRED_IDS = {"^SOX": "NASDAQSOX"}             # 費半指數的官方備援資料（美國聖路易聯邦準備銀行 FRED）
ADR_RATIO = {"TSM": ("2330", 5)}            # 1 股台積電 ADR = 5 股台積電普通股


def fetch_text(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) desktop-pet",
                                               "Accept": "application/json,text/csv,*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def nth_sunday(year, month, n):
    d = datetime.date(year, month, 1)
    d += datetime.timedelta(days=(6 - d.weekday()) % 7)
    return d + datetime.timedelta(weeks=n - 1)


def ny_offset(utc_dt):
    """美東時間和 UTC 差幾小時：夏令時間（3 月第 2 個週日～11 月第 1 個週日）-4，其他 -5"""
    y = utc_dt.year
    start = datetime.datetime.combine(nth_sunday(y, 3, 2), datetime.time(7, 0), datetime.timezone.utc)   # 美東 02:00 = UTC 07:00
    end = datetime.datetime.combine(nth_sunday(y, 11, 1), datetime.time(6, 0), datetime.timezone.utc)    # 美東 02:00 = UTC 06:00
    return -4 if start <= utc_dt < end else -5


def ny_now(utc_dt=None):
    utc_dt = utc_dt or datetime.datetime.now(datetime.timezone.utc)
    return (utc_dt + datetime.timedelta(hours=ny_offset(utc_dt))).replace(tzinfo=None)


def us_expected_session(utc_dt=None):
    """已經收盤的最新一個美股交易日（美東日期 YYYYMMDD；國定假日不知道，拿不到新資料就沿用舊的）"""
    n = ny_now(utc_dt)
    d = n.date()
    if n.hour * 60 + n.minute < 16 * 60 + 10:          # 美東 16:10 前今天還沒收盤
        d -= datetime.timedelta(days=1)
    while d.weekday() >= 5:
        d -= datetime.timedelta(days=1)
    return d.strftime("%Y%m%d")


def us_check_due(cached_date, now=None):
    """台灣時間過了掉寶箱時間（預設 07:30），而且還沒拿到最新一個美股交易日的收盤價"""
    now = now or datetime.datetime.now(TW_TZ)
    if cached_date == us_expected_session(now.astimezone(datetime.timezone.utc)):
        return False
    return now.hour * 60 + now.minute >= hhmm(S["us_stock_drop_time"], 7 * 60 + 30)


def _item(code, name, date, close, prev, currency=""):
    change = close - prev
    return {"code": code, "name": name, "date": date, "close": close, "change": change,
            "pct": change / prev * 100 if prev else 0.0, "currency": currency}


def parse_yahoo_chart(js, code, name, utc_now=None):
    """Yahoo Finance 日線 → 最新一個「已收盤」交易日的收盤價和漲跌（盤中那一根不算）"""
    res = (js.get("chart") or {}).get("result") or []
    if not res:
        return None
    res = res[0]
    meta = res.get("meta", {})
    off = int(meta.get("gmtoffset", -5 * 3600))
    closes = ((res.get("indicators") or {}).get("quote") or [{}])[0].get("close") or []
    bars = [(t, c) for t, c in zip(res.get("timestamp") or [], closes) if c is not None]
    utc_now = utc_now or datetime.datetime.now(datetime.timezone.utc)
    local_now = utc_now.replace(tzinfo=None) + datetime.timedelta(seconds=off)
    day = lambda t: (datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=t + off)).date()
    if bars and day(bars[-1][0]) == local_now.date() and local_now.hour * 60 + local_now.minute < 16 * 60 + 10:
        bars = bars[:-1]                                # 今天還沒收盤
    if len(bars) < 2:
        return None
    cur = meta.get("currency", "")
    return _item(code, name, day(bars[-1][0]).strftime("%Y%m%d"), float(bars[-1][1]), float(bars[-2][1]),
                 "" if code.startswith("^") else cur)


def parse_fred_csv(text, code, name):
    """FRED 的 CSV（日期,數值；沒資料的日子是 .）→ 最新兩天"""
    rows = []
    for line in text.strip().splitlines()[1:]:
        parts = line.split(",")
        if len(parts) >= 2:
            try:
                rows.append((parts[0].strip(), float(parts[1])))
            except ValueError:
                continue
    if len(rows) < 2:
        return None
    return _item(code, name, rows[-1][0].replace("-", ""), rows[-1][1], rows[-2][1])


def fetch_us_quote(code, name):
    sym = urllib.parse.quote(code)
    for host in ("query1.finance.yahoo.com", "query2.finance.yahoo.com"):
        try:
            info = parse_yahoo_chart(json.loads(fetch_text(YAHOO_CHART.format(host=host, sym=sym))), code, name)
            if info:
                return info
        except Exception as err:
            print(f"[美股] {code} 從 {host} 讀取失敗：", err)
    if code in FRED_IDS:                                 # 指數的備援：FRED 官方資料（會晚一點更新）
        try:
            start = (datetime.date.today() - datetime.timedelta(days=20)).isoformat()
            return parse_fred_csv(fetch_text(FRED_CSV.format(sid=FRED_IDS[code], start=start)), code, name)
        except Exception as err:
            print(f"[美股] {code} 從 FRED 讀取失敗：", err)
    return None


def adr_premium(item, rate, tw_data):
    """台積電 ADR 換算台股每股價格與溢價：ADR × 匯率 ÷ 5，對比台股收盤"""
    if item["code"] not in ADR_RATIO or not rate or not tw_data:
        return None
    tw_code, ratio = ADR_RATIO[item["code"]]
    tw = next((x for x in tw_data.get("items", []) if x.get("code") == tw_code), None)
    if not tw or not tw.get("close"):
        return None
    per_share = item["close"] * rate / ratio
    return {"per_share": per_share, "premium": (per_share / tw["close"] - 1) * 100, "rate": rate,
            "tw_close": tw["close"], "tw_date": tw.get("date") or tw_data.get("date", "")}


def fetch_us_stocks():
    items = [x for x in (fetch_us_quote(c, n) for c, n in S["us_stocks"]) if x]
    if not items:
        return None
    if S["us_adr_premium"] and any(x["code"] in ADR_RATIO for x in items):
        fx = fetch_us_quote("TWD=X", "美元兌台幣")
        tw_data = load_json(STATE_FILE, {}).get("stock_data")
        for x in items:
            prem = adr_premium(x, fx["close"] if fx else None, tw_data)
            if prem:
                x["adr"] = prem
    return {"date": max(x["date"] for x in items), "items": items, "market": "us"}


class InfoFetcher(QObject):
    """在背景執行緒抓天氣和股價，抓到後用 signal 通知主畫面"""
    weather = Signal(float)
    sky = Signal(str)
    sun = Signal(dict)
    stocks = Signal(dict)
    us_stocks = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.busy = set()

    def _bg(self, key, func):
        if key in self.busy:
            return
        self.busy.add(key)

        def run():
            try:
                func()
            except Exception as err:
                print(f"[{key}] 失敗：", err)
            finally:
                self.busy.discard(key)
        threading.Thread(target=run, daemon=True).start()

    def check_weather(self):
        def job():
            t, code, day = fetch_weather()
            sky = sky_for_code(code, day, t)
            print(f"[天氣] {S['weather_city']} {t:.1f}°C 代碼 {code} {SKY_NAMES.get(sky, '')}")
            self.weather.emit(t)
            self.sky.emit(sky)
            if SUN_CACHE:
                self.sun.emit(dict(SUN_CACHE))
        self._bg("weather", job)

    def check_stocks(self, force=False):
        cached = load_json(STATE_FILE, {}).get("stock_data")
        if not force and not stock_check_due(cached and cached.get("date")):
            return
        if not force and time.time() - getattr(self, "last_stock_try", 0) < 5 * 60:
            return                                   # 還沒拿到今天的資料時，每 5 分鐘再試一次
        self.last_stock_try = time.time()

        def job():
            data = fetch_stocks()
            if data:
                print(f"[台股] {data['date']} " + "、".join(f"{x['code']} {x['close']}" for x in data["items"]))
                st = load_json(STATE_FILE, {})
                st["stock_data"] = data
                save_json(STATE_FILE, st)
                self.stocks.emit(data)
        self._bg("stocks", job)

    def check_us_stocks(self, force=False):
        cached = load_json(STATE_FILE, {}).get("us_stock_data")
        if not force and not us_check_due(cached and cached.get("date")):
            return
        if not force and time.time() - getattr(self, "last_us_try", 0) < 30 * 60:
            return                                   # 拿不到新資料（例如美國放假）時，30 分鐘後再試
        self.last_us_try = time.time()

        def job():
            data = fetch_us_stocks()
            if data:
                print(f"[美股] {data['date']} " + "、".join(f"{x['code']} {x['close']}" for x in data["items"]))
                st = load_json(STATE_FILE, {})
                st["us_stock_data"] = data
                save_json(STATE_FILE, st)
                self.us_stocks.emit(data)
        self._bg("us_stocks", job)


# ======================= 台股寶箱 =======================
CHEST_DIR = SPRITE_DIR / "items"


class DropBox(QWidget):
    """從天上掉下來的盒子（寶箱、禮物）：落地 → 偶爾抖一下 → 點一下打開"""
    def __init__(self, pet, kind, tooltip, side=1, x=None):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.pet = pet
        scale = max(2, min(3, round(SIZE / 64) + 1))
        self.cs = 32 * scale
        self.setFixedSize(self.cs, self.cs)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(tooltip)
        self.pm = {}
        for k in ("closed", "open"):
            pm = QPixmap(str(CHEST_DIR / f"{kind}_{k}.png"))
            if not pm.isNull():
                self.pm[k] = pm.scaled(self.cs, self.cs, Qt.KeepAspectRatio, Qt.FastTransformation)
        self.opened = False
        self.vy = 0.0
        self.bounced = False
        self.landed = False
        self.frame = 0
        geo = pet.screen_geo()
        if side > 0 and pet.x() + SIZE + self.cs + 20 >= geo.right():
            side = -1
        if side < 0 and pet.x() - self.cs - 20 <= geo.left():
            side = 1
        if x is None:
            x = pet.x() + SIZE + 10 if side > 0 else pet.x() - self.cs - 10
        self.move(int(x), geo.top() - self.cs)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)

    def ground(self):
        return self.pet.screen_geo().bottom() - self.cs + 1

    def tick(self):
        self.frame += 1
        if not self.landed:
            self.vy += GRAVITY
            y = self.y() + self.vy
            if y >= self.ground():
                y = self.ground()
                if not self.bounced and self.vy > 6:
                    self.vy = -self.vy * 0.35
                    self.bounced = True
                else:
                    self.vy, self.landed = 0, True
                    if abs(self.x() - self.pet.x()) < SIZE * 3:
                        self.pet.set_state("happy", 1.5)
            self.move(self.x(), int(y))
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        pm = self.pm.get("open" if self.opened else "closed")
        if pm is None:
            p.setBrush(QColor(156, 96, 52))
            p.setPen(QPen(QColor(70, 40, 26), 3))
            p.drawRect(4, self.cs // 3, self.cs - 8, self.cs * 2 // 3 - 4)
        else:
            dx = 0
            phase = (self.frame // 3) % 30
            if self.landed and not self.opened and phase in (0, 2):
                dx = 2
            elif self.landed and not self.opened and phase == 1:
                dx = -2
            p.drawPixmap(dx, 0, pm)
        p.end()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or not self.landed or self.opened:
            return
        self.opened = True
        self.update()
        self.pet.set_state("happy", 2)
        QTimer.singleShot(350, self.on_open)

    def on_open(self):
        pass

    def remove(self):
        self.close()
        self.deleteLater()


class Chest(DropBox):
    """收盤寶箱：台股掉在寵物右邊，美股掉在左邊"""
    def __init__(self, pet, data):
        self.us = data.get("market") == "us"
        super().__init__(pet, "chest", ("美股" if self.us else "台股") + "收盤寶箱，點我打開！",
                         side=-1 if self.us else 1)
        self.data = data

    def on_open(self):
        dlg = StockDialog(self.data, pet_icon_pixmap(self.pet))
        dlg.finished.connect(lambda _: self.finish())
        self._dlg = keep_open(dlg)

    def finish(self):
        st = load_json(STATE_FILE, {})
        st["us_chest_opened_date" if self.us else "chest_opened_date"] = self.data["date"]
        save_json(STATE_FILE, st)
        bump_daily("chest")
        self.pet.check_quests()
        self.remove()
        if self.us:
            self.pet.us_chest = None
        else:
            self.pet.chest = None


class WordCapsule(DropBox):
    """每天早上掉在桌面隨機位置的單字扭蛋，點開看今天的 3 個日語單字"""
    def __init__(self, pet):
        geo = pet.screen_geo()
        size = 32 * max(2, min(3, round(SIZE / 64) + 1))
        for _ in range(20):                          # 隨機位置，但不要壓在寵物身上
            x = random.randint(geo.left() + 10, max(geo.left() + 11, geo.right() - size - 10))
            if abs(x - pet.x()) > SIZE + size:
                break
        super().__init__(pet, "capsule", "今天的日語單字扭蛋，點我打開！", x=x)

    def on_open(self):
        today = datetime.date.today()
        st = load_json(STATE_FILE, {})
        st["jlpt_shown"] = today.isoformat()
        save_json(STATE_FILE, st)
        self.pet.check_quests()
        dlg = DailyWordsDialog(self.pet, words_for_day(today))
        if today.weekday() == int(S["jlpt_quiz_weekday"]):
            dlg.finished.connect(lambda _: self.pet.show_week_review(mark=True))
        dlg.finished.connect(lambda _: self.finish())
        self._dlg = keep_open(dlg)

    def finish(self):
        self.remove()
        self.pet.capsule = None


class GiftBox(DropBox):
    """每 30 分鐘掉下來的禮物盒，裡面是一個新配件"""
    def __init__(self, pet, item_id):
        super().__init__(pet, "gift", "有禮物！點我打開", side=-1)
        self.item_id = item_id

    def on_open(self):
        it = self.pet.acc_items.get(self.item_id)
        if it:
            self.pet.fanfare(it["pm"], f"獲得了「{it['name']}」！")
        bump_daily("gift")
        dlg = GiftDialog(self.pet, self.item_id)
        dlg.finished.connect(lambda _: self.finish())
        self._dlg = keep_open(dlg)

    def finish(self):
        self.pet.collect_gift(self.item_id)
        self.remove()
        self.pet.gift = None
        self.pet.check_quests()


class FitScroll(QScrollArea):
    """內容太長時才出現捲軸；最高只佔螢幕的一部分，所以下面的按鈕永遠看得到"""
    def __init__(self, content, max_ratio=0.62):
        super().__init__()
        self.max_ratio = max_ratio
        self.setWidget(content)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.viewport().setAutoFillBackground(False)
        content.setAutoFillBackground(False)
        self.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollBar:vertical { width: 10px; background: transparent; margin: 2px 0; }"
            "QScrollBar::handle:vertical { background: #E2C9B8; border-radius: 5px; min-height: 30px; }"
            "QScrollBar::handle:vertical:hover { background: #D4A98E; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }")

    def max_height(self):
        scr = (self.screen() or QApplication.primaryScreen()).availableGeometry()
        return max(160, int(scr.height() * self.max_ratio))

    def sizeHint(self):
        hint = self.widget().sizeHint()
        h, maxh = hint.height(), self.max_height()
        bar = self.verticalScrollBar().sizeHint().width() + 4 if h > maxh else 0
        return QSize(hint.width() + bar, min(h, maxh) + 2)

    def minimumSizeHint(self):
        return QSize(super().minimumSizeHint().width(), min(self.sizeHint().height(), 120))


class _CornerKeeper(QObject):
    """讓右上角的 ✕ 一直貼在卡片的右上角"""
    def __init__(self, btn, card):
        super().__init__(card)
        self.btn = btn
        card.installEventFilter(self)

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Resize:
            self.btn.move(obj.width() - self.btn.width() - 9, 9)
            self.btn.raise_()
        return False


def add_close_button(dialog, card):
    """每個卡片視窗右上角都有 ✕（也可以按 Esc 關掉）"""
    btn = QPushButton("✕", card)
    btn.setObjectName("closeX")
    btn.setFixedSize(28, 28)
    btn.setCursor(Qt.PointingHandCursor)
    btn.setToolTip("關閉（Esc）")
    btn.setStyleSheet("QPushButton#closeX { background: transparent; color: #8A6A5E; border: none; border-radius: 14px;"
                      " padding: 0; font-size: 15px; font-weight: bold; }"
                      "QPushButton#closeX:hover { background: #F3E2D6; color: #5A3A2E; }")
    btn.clicked.connect(dialog.reject)
    _CornerKeeper(btn, card)
    dialog.close_button = btn
    return btn


def place_center(dlg):
    """放在螢幕正中間；比螢幕還高時縮到螢幕高度，上面的標題和 ✕ 一定看得到"""
    scr = (dlg.screen() or QApplication.primaryScreen()).availableGeometry()
    dlg.adjustSize()
    lay = dlg.layout()
    if lay is not None and lay.hasHeightForWidth() and not dlg.findChildren(QScrollArea):
        need = lay.totalHeightForWidth(dlg.width())             # adjustSize 最高只到螢幕的 2/3：字比較多的卡片會被切掉
        if need > dlg.height():
            dlg.resize(dlg.width(), need)
    if dlg.height() > scr.height():
        dlg.resize(dlg.width(), scr.height())
    x = scr.center().x() - dlg.width() // 2
    y = max(scr.top(), scr.center().y() - dlg.height() // 2)
    dlg.move(x, y)


# ---------- 介面風格 ----------
# 冒險風：參考冒險遊戲常見的「溫暖白」介面（帶一點黃的米白）、古銅外框、角落小菱形裝飾、深青綠按鈕；
# 對話框用半透明深色底＋溫暖白字。全部是自己配的顏色和畫法，沒有使用任何遊戲的圖案、字型或標誌。
THEMES = {
    "classic": {"bg": "#FFF8F2", "border": "#5A3A2E", "inner": None, "radius": 16, "text": "#4A2E26",
                "btn": "#F08024", "btn_hover": "#FF9640", "btn_text": "#FFFFFF",
                "sec": "#EADFD6", "sec_hover": "#F3E9E1", "sec_text": "#5A3A2E", "ornament": None},
    "adventure": {"bg": "#F4EEDC", "border": "#4E4632", "inner": "#B8923A", "radius": 10, "text": "#33291D",
                  "btn": "#2F6B5C", "btn_hover": "#3C8572", "btn_text": "#F7F2E2",
                  "sec": "#E3D9BD", "sec_hover": "#ECE3CA", "sec_text": "#3D3324", "ornament": "#B8923A"},
}


def theme():
    return THEMES.get(S.get("ui_theme", "adventure"), THEMES["adventure"])


def adventure():
    return S.get("ui_theme", "adventure") == "adventure"


class CardFrame(QWidget):
    """卡片視窗的底：經典風是奶油色圓角；冒險風是羊皮紙＋古銅外框＋金色內框＋四角小菱形"""
    def paintEvent(self, e):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(1.5, 1.5, self.width() - 3, self.height() - 3)
        if t["inner"]:
            grad = QLinearGradientCompat(r)
            p.setBrush(grad)
        else:
            p.setBrush(QColor(t["bg"]))
        p.setPen(QPen(QColor(t["border"]), 3 if not t["inner"] else 2.5))
        p.drawRoundedRect(r, t["radius"], t["radius"])
        if t["inner"]:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(t["inner"]), 1))
            p.drawRoundedRect(r.adjusted(5, 5, -5, -5), max(2, t["radius"] - 5), max(2, t["radius"] - 5))
        if t["ornament"]:
            p.setPen(QPen(QColor(t["border"]), 1))
            p.setBrush(QColor(t["ornament"]))
            for cx, cy in ((r.left() + 6, r.top() + 6), (r.right() - 6, r.top() + 6),
                           (r.left() + 6, r.bottom() - 6), (r.right() - 6, r.bottom() - 6)):
                diamond = QPainterPath()
                diamond.moveTo(cx, cy - 5)
                diamond.lineTo(cx + 5, cy)
                diamond.lineTo(cx, cy + 5)
                diamond.lineTo(cx - 5, cy)
                diamond.closeSubpath()
                p.drawPath(diamond)
        p.end()


def QLinearGradientCompat(r):
    """羊皮紙：上面亮一點、下面暖一點"""
    from PySide6.QtGui import QLinearGradient
    g = QLinearGradient(r.topLeft(), r.bottomLeft())
    g.setColorAt(0, QColor("#F7F2E3"))
    g.setColorAt(1, QColor("#EFE5CB"))
    return g


def gem_pixmap(size=32):
    """晶石（原創的像素寶石：菱形切面、青綠色）"""
    grid = 16
    img = QImage(grid, grid, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    q = QPainter(img)
    q.setPen(Qt.NoPen)
    q.setBrush(QColor("#1F4F45"))
    q.drawPolygon([QPointF(8, 0), QPointF(15, 6), QPointF(8, 16), QPointF(1, 6)])
    q.setBrush(QColor("#3FC6A8"))
    q.drawPolygon([QPointF(8, 1.5), QPointF(13.5, 6), QPointF(8, 14), QPointF(2.5, 6)])
    q.setBrush(QColor("#8FE8D2"))
    q.drawPolygon([QPointF(8, 1.5), QPointF(13.5, 6), QPointF(2.5, 6)])
    q.setBrush(QColor("#2FA088"))
    q.drawPolygon([QPointF(8, 6), QPointF(13.5, 6), QPointF(8, 14)])
    q.setBrush(QColor("#F2FFFA"))
    q.drawRect(QRectF(5, 3, 2, 1))
    q.end()
    return QPixmap.fromImage(img).scaled(size, size, Qt.KeepAspectRatio, Qt.FastTransformation)


def card_widget(dialog, min_width=380):
    dialog.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
    dialog.setAttribute(Qt.WA_TranslucentBackground)
    dialog.setMinimumWidth(min_width)
    t = theme()
    card = CardFrame(dialog)
    card.setObjectName("card")
    card.setStyleSheet(f"""
        QLabel {{ color: {t['text']}; }}
        QPushButton {{ background: {t['btn']}; color: {t['btn_text']}; border: none; border-radius: {8 if t['inner'] else 10}px;
                      padding: 8px 28px; font-size: 15px; font-weight: bold; }}
        QPushButton:hover {{ background: {t['btn_hover']}; }}
        QPushButton:disabled {{ background: #BDB6A4; color: #F4F0E4; }}
        QLineEdit {{ background: #FFFDF6; border: 1px solid {t['border']}; border-radius: 6px; padding: 4px 6px; color: {t['text']}; }}
    """)
    outer = QVBoxLayout(dialog)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.addWidget(card)
    lay = QVBoxLayout(card)
    lay.setContentsMargins(22, 18, 34, 18)                  # 右邊多留一點給 ✕
    lay.setSpacing(10)
    add_close_button(dialog, card)
    return lay


class StockDialog(QDialog):
    def __init__(self, data, icon_pm=None):
        super().__init__(None)
        us = data.get("market") == "us"
        self.setWindowTitle("美股收盤寶箱" if us else "台股收盤寶箱")
        lay = card_widget(self, 380 if us else 360)
        head = QHBoxLayout()
        chest_pm = QPixmap(str(CHEST_DIR / "chest_open.png"))
        if not chest_pm.isNull():
            ic = QLabel()
            ic.setPixmap(chest_pm.scaled(64, 64, Qt.KeepAspectRatio, Qt.FastTransformation))
            head.addWidget(ic)
        dt = datetime.datetime.strptime(data["date"], "%Y%m%d")
        wd = "一二三四五六日"[dt.weekday()]
        t = QLabel(f"{'美股' if us else '台股'}收盤寶箱<br><span style='font-size:14px; font-weight:normal;'>"
                   f"{dt.year}/{dt.month:02d}/{dt.day:02d}（{wd}）{'美東時間' if us else ''}收盤</span>")
        t.setTextFormat(Qt.RichText)
        t.setStyleSheet("font-size: 19px; font-weight: bold;")
        head.addWidget(t, 1)
        lay.addLayout(head)

        rows = ""
        for x in data["items"]:
            ch, pct = x["change"], x["pct"]
            if ch > 0:
                color, sign = "#D6303A", f"▲ {ch:,.2f}（+{pct:.2f}%）"     # 台股：紅漲
            elif ch < 0:
                color, sign = "#1E9A4A", f"▼ {abs(ch):,.2f}（{pct:.2f}%）"  # 綠跌
            else:
                color, sign = "#777777", "— 0.00（0.00%）"
            unit = {"USD": "US$ "}.get(x.get("currency", ""), "")
            rows += (f"<tr><td style='padding:6px 10px 6px 0;'><b>{x['name']}</b><br>"
                     f"<span style='color:#8A6A5E;'>{x['code'].lstrip('^')}</span></td>"
                     f"<td align='right' style='padding:6px 0;'><span style='font-size:20px; font-weight:bold;'>"
                     f"{unit}{x['close']:,.2f}</span><br><span style='color:{color}; font-weight:bold;'>{sign}</span></td></tr>")
            adr = x.get("adr")
            if adr:                                                   # 台積電 ADR 溢價
                pc = "#D6303A" if adr["premium"] >= 0 else "#1E9A4A"
                td = str(adr.get("tw_date", ""))
                td = f"{td[4:6]}/{td[6:8]}" if len(td) == 8 else td
                rows += (f"<tr><td colspan='2' style='padding:0 0 8px 0; font-size:12px; color:#6A4E44;'>"
                         f"換算台股每股 NT${adr['per_share']:,.1f}（匯率 {adr['rate']:.3f}），"
                         f"比台股收盤 {adr['tw_close']:,.0f}（{td}）"
                         f"<span style='color:{pc}; font-weight:bold;'> 溢價 {adr['premium']:+.2f}%</span></td></tr>")
        body = QLabel(f"<table width='100%'>{rows}</table>")
        body.setTextFormat(Qt.RichText)
        body.setStyleSheet("font-size: 14px;")
        lay.addWidget(body)
        note = QLabel("資料來源：Yahoo Finance（費半指數備援：FRED）。紅漲綠跌，跟台股一樣" if us
                      else "資料來源：臺灣證券交易所")
        note.setWordWrap(True)
        note.setStyleSheet("font-size: 11px; color: #A08878;")
        lay.addWidget(note)

        btn = QPushButton("確認")
        btn.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch(); row.addWidget(btn); row.addStretch()
        lay.addLayout(row)

    def showEvent(self, e):
        super().showEvent(e)
        scr = QApplication.primaryScreen().availableGeometry()
        self.adjustSize()
        self.move(scr.center().x() - self.width() // 2, scr.center().y() - self.height() // 2)

    def mousePressEvent(self, e):
        self._drag = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if getattr(self, "_drag", None) is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag)


# ======================= 視窗保存 =======================
_OPEN_WINDOWS = []


def keep_open(dlg):
    """沒有 parent 的視窗如果沒有人保存，Python 會馬上把它回收掉（視窗閃一下就不見）。
    放進這個清單，等使用者關掉視窗才移除。"""
    _OPEN_WINDOWS.append(dlg)

    def release(*_):
        if dlg in _OPEN_WINDOWS:
            _OPEN_WINDOWS.remove(dlg)
    dlg.finished.connect(release)
    dlg.show()
    dlg.raise_()
    dlg.activateWindow()
    return dlg


# ======================= 番茄鐘專注模式 =======================
class FocusBadge(QWidget):
    """飄在寵物頭上的小牌子：顯示專注／休息倒數；休息結束後可以點一下再來一輪"""
    def __init__(self, pet):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.pet = pet
        self.text = ""
        self.color = QColor(240, 128, 36)
        self.clickable = False
        self.font_ = QFont()
        self.font_.setFamilies(["Microsoft JhengHei", "Noto Sans CJK TC", "PingFang TC"])
        self.font_.setBold(True)
        self.font_.setPixelSize(13)

    def set(self, text, color, clickable=False):
        if text == self.text and color == self.color:
            return
        self.text, self.color, self.clickable = text, color, clickable
        fm = QFontMetrics(self.font_)
        ring = fm.height() + 6 if adventure() else 0
        self.setFixedSize(fm.horizontalAdvance(text) + 20 + ring, fm.height() + 10)
        self.setCursor(Qt.PointingHandCursor if clickable else Qt.ArrowCursor)
        self.update()

    def progress(self):
        f = self.pet.focus or {}
        total = float(f.get("minutes", 0)) * 60 if f.get("mode") == "focus" else float(S["break_minutes"]) * 60
        if not f.get("end") or total <= 0:
            return None
        return max(0.0, min(1.0, (f["end"] - time.time()) / total))

    def follow(self):
        self.move(int(self.pet.x() + SIZE / 2 - self.width() / 2), int(self.pet.y() + TOP - self.height() - 2))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if adventure():                                     # 冒險風：深色牌子＋左邊一圈剩餘時間的圓環
            p.setPen(QPen(QColor(232, 223, 195, 160), 1.5))
            p.setBrush(QColor(21, 24, 26, 225))
            p.drawRoundedRect(QRectF(1, 1, self.width() - 2, self.height() - 2), 9, 9)
            d_ = self.height() - 10
            ring = QRectF(6, 5, d_, d_)
            p.setPen(QPen(QColor(255, 255, 255, 50), 3))
            p.drawEllipse(ring)
            frac = self.progress()
            if frac is not None:
                p.setPen(QPen(self.color.lighter(120), 3, Qt.SolidLine, Qt.RoundCap))
                p.drawArc(ring, 90 * 16, int(360 * 16 * frac))
            p.setPen(QColor("#F3EED9"))
            p.setFont(self.font_)
            p.drawText(QRectF(d_ + 10, 0, self.width() - d_ - 14, self.height()), Qt.AlignCenter, self.text)
        else:
            p.setPen(QPen(self.color.darker(140), 2))
            p.setBrush(self.color)
            p.drawRoundedRect(QRectF(1, 1, self.width() - 2, self.height() - 2), 9, 9)
            p.setPen(QColor(255, 255, 255))
            p.setFont(self.font_)
            p.drawText(self.rect(), Qt.AlignCenter, self.text)
        p.end()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.clickable:
            self.pet.start_focus(self.pet.focus_last_minutes)


def idle_seconds():
    """多久沒有動滑鼠或鍵盤（秒）。只知道「多久」，不知道內容。非 Windows 回傳 0。"""
    if sys.platform != "win32":
        return 0.0
    try:
        import ctypes

        class LASTINPUTINFO(ctypes.Structure):
            _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
        info = LASTINPUTINFO()
        info.cbSize = ctypes.sizeof(LASTINPUTINFO)
        if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
            return 0.0
        return ((ctypes.windll.kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000.0
    except Exception:
        return 0.0


def foreground_title():
    """目前最前面視窗的標題（只在記憶體裡比對，不存檔）。非 Windows 回傳空字串。"""
    if sys.platform != "win32":
        return ""
    try:
        import ctypes
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        n = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        return buf.value
    except Exception:
        return ""


def is_distracting(title):
    t = (title or "").lower()
    return any(w.lower() in t for w in S["focus_distract_words"] if w)


def focus_stats(day=None):
    """今天的專注紀錄；存檔裡缺欄位或填錯種類（例如只有 rounds 沒有 minutes）就補 0，不會讓右鍵選單當掉（v1.56）"""
    day = (day or datetime.date.today()).isoformat()
    return focus_rec(load_json(STATE_FILE, {}), day)


def focus_rec(st, iso):
    """v1.56 從存檔裡拿某一天的專注紀錄：一定回傳有 rounds、minutes（整數）的 dict，壞掉的當 0"""
    allst = st.get("focus_stats") if isinstance(st, dict) else None
    rec = allst.get(iso) if isinstance(allst, dict) else None
    rec = dict(rec) if isinstance(rec, dict) else {}
    for k in ("rounds", "minutes"):
        try:
            rec[k] = max(0, int(rec.get(k, 0) or 0))
        except (TypeError, ValueError):
            rec[k] = 0
    return rec


def focus_streak(st, day=None):
    """v1.57 專注連續天數：從今天往回數，每天至少完成 1 輪就算一天。今天還沒專注就從昨天開始數（還沒斷）"""
    day = day or datetime.date.today()
    d = day
    if focus_rec(st, d.isoformat())["rounds"] <= 0:
        d -= datetime.timedelta(days=1)
    n = 0
    while n < 400 and focus_rec(st, d.isoformat())["rounds"] > 0:
        n += 1
        d -= datetime.timedelta(days=1)
    return n


# v1.58 專注火焰變色：橘色（一開始）、藍色（7 天）、金色（30 天），由亮到暗 6 個顏色
FLAME_PALETTES = {"orange": [(250, 220, 90), (250, 200, 70), (244, 150, 60), (240, 120, 50), (230, 90, 50), (200, 70, 40)],
                  "blue": [(220, 240, 255), (170, 220, 255), (120, 190, 250), (90, 150, 240), (70, 110, 220), (50, 80, 180)],
                  "gold": [(255, 252, 220), (255, 240, 150), (250, 220, 90), (240, 196, 60), (220, 170, 40), (180, 130, 30)]}


def streak_color(n):
    """連續專注 n 天的火焰是什麼顏色（設定 streak_colors 關掉就一直是橘色）"""
    if S["streak_colors"]:
        for need, col in STREAK_COLORS:
            if n >= need:
                return col
    return "orange"


def mmss(sec):
    sec = max(0, int(sec + 0.999))
    return f"{sec // 60:02d}:{sec % 60:02d}"


# ======================= 對話泡泡、喝水提醒、電腦忙碌感應、快速開啟 =======================
BUBBLE_COLORS = {"gecko": QColor(196, 46, 54), "cat": QColor(220, 64, 92), "tooth": QColor(64, 170, 160)}

# 依照每個角色的設定說話（大蛇丸＝肥尾守宮的真實習性、小咪＝貓、齒＝牙齒保健）
CHATTER = {
    "gecko": ["肚子有點餓…今天有蟋蟀嗎？",
              "我的尾巴今天也很肥喔，裡面存滿了能量！",
              "守宮腳上沒有吸盤，所以我不會爬牆，乖乖在下面陪你",
              "偷偷告訴你：我脫下來的舊皮會自己吃掉",
              "我有眼皮喔，所以會眨眼睛～",
              "（舔舔嘴巴）",
              "想躲進小屋裡涼一下…",
              "嘰。",
              "我天生就長這張笑臉，不是在笑你啦"],
    "cat": ["喵～",
            "（慢慢眨眼）這是貓咪說喜歡你的方式喔",
            "這個位置是我的了",
            "要摸頭嗎？在我頭上來回摸一摸",
            "好想找個紙箱鑽進去…",
            "我才沒有在等你呢，哼",
            "伸個懶腰再繼續吧",
            "呼嚕呼嚕…"],
    "tooth": ["今天刷牙了嗎？",
              "記得用牙線喔，牙縫也要照顧！",
              "我最怕糖果了…",
              "多喝水，對牙齒也很好喔",
              "笑一個～露出白白的牙齒！",
              "定期給牙醫檢查，牙齒才會一直亮晶晶",
              "咬太硬的東西要小心，我會痛痛"],
}
CHATTER_MORNING = {"gecko": "早安…守宮白天都很想睡，晚上才是我的時間",
                   "cat": "早安喵～肚子餓了，罐罐呢？",
                   "tooth": "早安！起床先刷牙喔"}
CHATTER_NIGHT = {"gecko": "晚上了！守宮的精神最好的時候～不過你該睡了",
                 "cat": "半夜是貓咪跑酷時間！你先去睡吧",
                 "tooth": "很晚了，睡前記得刷牙再睡！"}
WATER_LINES = {"gecko": "我剛剛去水盆喝水了，你也喝一口吧！",
               "cat": "小咪喝水了，你也來一杯？",
               "tooth": "喝水可以沖掉牙齒上的糖，喝一口吧！"}
BUSY_LINES = {"gecko": "電腦好燙…跟我的保溫燈一樣熱！",
              "cat": "風扇好吵，小咪的毛都豎起來了",
              "tooth": "電腦在忙，我也跟著冒汗了…"}


def chatter_line(char, now=None):
    now = now or datetime.datetime.now()
    lines = list(CHATTER.get(char, CHATTER["gecko"]))
    if 5 <= now.hour < 10:
        lines += [CHATTER_MORNING.get(char, "早安！")] * 3
    elif now.hour >= 23 or now.hour < 4:
        lines += [CHATTER_NIGHT.get(char, "很晚了，早點睡吧")] * 4
    fs = focus_stats()
    if fs.get("rounds"):
        lines.append(f"今天已經專注 {fs['rounds']} 輪、{fs['minutes']} 分鐘了，好厲害！")
    return random.choice(lines)


# ======================= 生活陪伴：護眼 20-20-20、久坐提醒、倒數日、日出日落、每日一句 =======================
EYE_BREAK_IDLE, SIT_BREAK_IDLE = 120, 180     # 離開電腦多久算「休息過了」（秒）：只看多久沒動滑鼠鍵盤，不看內容
EYE_REST_SECONDS = 20
SIT_AGAIN_MINUTES = 20                        # 提醒起來走走後還是沒起來：20 分鐘後再說一次
SIT_LINES = {"gecko": "大蛇丸也要起來爬一爬，你也站起來動一動吧！",
             "cat": "小咪伸個大懶腰～你也一起伸一伸！",
             "tooth": "齒陪你原地轉一圈！站起來走走、喝口水吧"}
SUN_LINES = {"set": {"gecko": "夜行性的大蛇丸精神來了！", "cat": "天黑了，小咪的眼睛變得圓滾滾",
                     "tooth": "晚上吃完東西記得刷牙喔"},
             "rise": {"gecko": "守宮要準備睡覺了…呼啊", "cat": "小咪要去曬太陽了～", "tooth": "起床先刷牙！"}}
MORNING_LINES = [
    "今天也慢慢來就好，一步一步前進！", "先喝一杯水，再開始今天的冒險吧", "不用一次做完，先完成一小件事就很棒了",
    "昨天的你已經很努力了，今天也一起加油", "卡住的時候，起來走走再回來，常常就想通了", "今天的目標：比昨天多笑一次",
    "累了就休息，休息也是前進的一部分", "先把最難的那件事做一點點，剩下的就輕鬆了", "你寫的每一行程式、每一頁筆記都算數",
    "遇到問題很正常，解決它的你很厲害", "今天也要記得吃早餐喔", "小小的進步，累積起來就是大大的改變",
    "不要跟別人比，跟昨天的自己比就好", "深呼吸三次，今天會是好的一天", "做不完沒關係，做了就有收穫",
    "記得抬頭看看窗外，眼睛會謝謝你", "今天也有我陪你，一起努力吧！", "先列三件今天想完成的事，完成一件就打個勾",
    "失敗只是還沒成功，再試一次看看", "好好睡覺、好好吃飯，就已經贏一半了", "今天的你，比你想的還要厲害",
    "給自己一個小獎勵：完成一件事就去散散步", "慢慢讀、慢慢寫，品質比速度重要", "有問題就問，問問題是很勇敢的事",
    "今天也要對自己溫柔一點", "把手機放遠一點，專注一下下就好", "每一個大計畫，都是從一小步開始的",
    "坐太久了要起來動一動喔", "天氣怎麼樣都沒關係，心情晴朗就好", "你已經走了好遠的路，給自己拍拍手！",
]


def morning_line(day=None):
    """每天固定一句鼓勵的話（同一天不管重開幾次都一樣）"""
    day = day or datetime.date.today()
    return random.Random(day.toordinal() * 13 + 5).choice(MORNING_LINES)


def greeting_word(hour):
    return "早安" if 4 <= hour < 11 else ("午安" if hour < 18 else "晚上好")


def countdown_items(today=None, items=None):
    """設定檔的倒數日 → [(名稱, 還剩幾天, 日期)]，還沒到的排前面、近的排前面"""
    today = today or datetime.date.today()
    out = []
    for c in (S.get("countdowns") if items is None else items) or []:
        try:
            day = datetime.date.fromisoformat(str(c.get("date", ""))[:10])
        except (ValueError, AttributeError):
            continue
        name = str(c.get("name", "")).strip()[:20] or "重要的日子"
        out.append((name, (day - today).days, day.isoformat()))
    return sorted(out, key=lambda x: (x[1] < 0, abs(x[1])))


def countdown_progress(name, date, today=None, items=None):
    """v1.47 倒數日進度條：從「開始日」到那一天，已經過了幾成（0～1）；沒有設定開始日 → None"""
    today = today or datetime.date.today()
    for c in (S.get("countdowns") if items is None else items) or []:
        if str(c.get("name", "")).strip()[:20] != name or str(c.get("date", ""))[:10] != date:
            continue
        try:
            start = datetime.date.fromisoformat(str(c.get("start", ""))[:10])
            end = datetime.date.fromisoformat(date)
        except (ValueError, AttributeError):
            return None
        total = (end - start).days
        if total <= 0:
            return 1.0
        return max(0.0, min(1.0, (today - start).days / total))
    return None


def countdown_text(name, days):
    if days > 0:
        return f"「{name}」還有 {days} 天"
    if days == 0:
        return f"「{name}」就是今天！加油！"
    return f"「{name}」已經過了 {-days} 天"


def hhmm_min(text):
    """'06:35' → 395（一天的第幾分鐘）"""
    try:
        h, m = str(text)[:5].split(":")
        return int(h) * 60 + int(m)
    except (ValueError, AttributeError):
        return None


class SpeechBubble(QWidget):
    """寵物頭上的對話泡泡；有 on_click 的泡泡可以點（例如喝完水點一下記錄）"""
    MAX_W = 230

    def __init__(self, pet):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.pet = pet
        self.text = ""
        self.on_click = None
        self.hat = False
        self.font_ = QFont()
        self.font_.setFamilies(["Microsoft JhengHei", "Noto Sans CJK TC", "PingFang TC"])
        self.font_.setPixelSize(13)
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.hide)

    def show_text(self, text, seconds=7, on_click=None):
        self.text, self.on_click = text, on_click
        fm = QFontMetrics(self.font_)
        r = fm.boundingRect(0, 0, self.MAX_W, 2000, Qt.TextWordWrap, text)
        self.setFixedSize(r.width() + 26, r.height() + 18 + 8)          # +8 是下面的小尾巴
        self.setCursor(Qt.PointingHandCursor if on_click else Qt.ArrowCursor)
        self.hat = bool(self.pet.worn().get("head"))
        self.follow()
        self.show()
        self.raise_()
        self.hide_timer.start(int(seconds * 1000))
        self.update()

    def follow(self):
        pet = self.pet
        geo = pet.screen_geo()
        bottom = pet.y() + (2 if self.hat else TOP + int(SIZE * 0.04))   # 貼在頭頂上（戴帽子就放在帽子上面）
        if pet.badge.isVisible():
            bottom = min(bottom, pet.badge.y() - 2)
        x = int(pet.x() + SIZE / 2 - self.width() / 2)
        x = max(geo.left(), min(x, geo.right() - self.width()))
        self.move(x, max(geo.top(), bottom - self.height()))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        color = BUBBLE_COLORS.get(self.pet.character, QColor(120, 120, 140))
        w, h = self.width(), self.height() - 8
        path = QPainterPath()
        path.addRoundedRect(QRectF(1, 1, w - 2, h - 2), 10, 10)
        tail_x = min(w - 16, max(16, self.pet.x() + SIZE / 2 - self.x()))
        tail = QPainterPath()
        tail.moveTo(tail_x - 6, h - 2)
        tail.lineTo(tail_x, h + 7)
        tail.lineTo(tail_x + 6, h - 2)
        tail.closeSubpath()
        path = path.united(tail)
        if adventure():                                     # 冒險風：對話框外框（預設是半透明深色＋溫暖白字）
            fr = BUBBLE_FRAMES.get(S.get("bubble_frame", "ink"), BUBBLE_FRAMES["ink"])
            p.setPen(QPen(QColor(*fr[3]), 1.5 if fr[5] is None else 2.0))
            p.setBrush(QColor(*fr[2]))
            p.drawPath(path)
            self.paint_decor(p, fr[5], QColor(*fr[3]), w, h)
            p.setPen(QColor(fr[4]))
        else:
            p.setPen(QPen(color, 2))
            p.setBrush(QColor(255, 255, 255, 245))
            p.drawPath(path)
            p.setPen(QColor(50, 50, 62))
        p.setFont(self.font_)
        p.drawText(QRectF(13, 9, w - 26, h - 18), Qt.TextWordWrap | Qt.AlignCenter, self.text)
        if self.on_click and adventure():                  # 可以點的對話框右下角有小三角形
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#E8C46A"))
            tri = QPainterPath()
            tri.moveTo(w - 15, h - 9)
            tri.lineTo(w - 9, h - 9)
            tri.lineTo(w - 12, h - 5)
            tri.closeSubpath()
            p.drawPath(tri)
        p.end()

    @staticmethod
    def paint_decor(p, kind, col, w, h):
        """外框的小裝飾：古銅菱形、星星、葉子、火星（全部原創的小圖形）"""
        if not kind:
            return
        p.save()
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        if kind == "diamond":
            for x, y in ((6, 6), (w - 6, 6), (6, h - 6), (w - 6, h - 6)):
                d_ = QPainterPath()
                d_.moveTo(x, y - 3)
                d_.lineTo(x + 3, y)
                d_.lineTo(x, y + 3)
                d_.lineTo(x - 3, y)
                d_.closeSubpath()
                p.drawPath(d_)
        elif kind == "stars":
            for x, y, r in ((8, 7, 1.6), (w - 10, 9, 1.2), (w * 0.35, 5, 1.0), (w - 7, h - 8, 1.5), (11, h - 7, 1.0)):
                p.drawEllipse(QPointF(x, y), r, r)
        elif kind == "leaf":
            for x, y, ang in ((9, 8, -35), (w - 9, h - 8, 145)):
                p.save()
                p.translate(x, y)
                p.rotate(ang)
                p.drawEllipse(QPointF(0, 0), 5, 2.2)
                p.restore()
        elif kind == "sparks":
            for x, y in ((7, h - 7), (12, h - 11), (w - 8, 7), (w - 13, 10)):
                p.drawRect(QRectF(x - 1, y - 1, 2, 2))
        p.restore()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        cb = self.on_click
        self.on_click = None
        self.hide()
        if cb:
            cb()


def _cpu_times():
    """(閒置時間, 總時間)；只讀整台電腦的 CPU 使用率，不看任何程式內容"""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes
            idle, kern, user = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
            if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user)):
                return None
            val = lambda ft: (ft.dwHighDateTime << 32) | ft.dwLowDateTime
            return val(idle), val(kern) + val(user)            # kernel 時間已經包含 idle
        except Exception:
            return None
    try:
        with open("/proc/stat", encoding="ascii") as fh:
            nums = [float(x) for x in fh.readline().split()[1:]]
        return nums[3] + (nums[4] if len(nums) > 4 else 0.0), sum(nums)
    except (OSError, ValueError, IndexError):
        return None


class CpuMeter:
    def __init__(self, reader=_cpu_times):
        self.reader = reader
        self.prev = None

    def sample(self):
        """回傳兩次取樣之間的 CPU 使用率（0~100），第一次或讀不到時回傳 None"""
        now = self.reader()
        if now is None:
            return None
        prev, self.prev = self.prev, now
        if prev is None:
            return None
        d_idle, d_total = now[0] - prev[0], now[1] - prev[1]
        if d_total <= 0:
            return None
        return max(0.0, min(100.0, 100.0 * (1 - d_idle / d_total)))


def open_target(target):
    """打開網址或程式（快速開啟用）"""
    t = os.path.expandvars(str(target or "")).strip()
    if not t:
        return False
    try:
        if t.lower().startswith(("http://", "https://")) or not hasattr(os, "startfile"):
            import webbrowser
            return bool(webbrowser.open(t))
        os.startfile(t.replace("/", "\\"))
        return True
    except OSError as err:
        print("打不開：", t, err)
        return False


def read_say_file():
    """讀 say.txt（UTF-8，或 Windows 預設的 Big5）讀完就刪掉"""
    try:
        raw = SAY_FILE.read_bytes()
    except OSError:
        return ""
    try:
        SAY_FILE.unlink()
    except OSError:
        pass
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp950", errors="replace")
    return text.strip()[:400]


# ======================= Spotify（不用登入：讀 Spotify 視窗標題＋多媒體鍵）=======================
# Spotify 電腦版播放時，視窗標題會是「歌手 - 歌名」，暫停時是「Spotify」「Spotify Premium」之類。
# 只在記憶體裡看 Spotify 自己的視窗標題，不看其他程式、不存檔、不上傳。
SPOTIFY_IDLE_TITLES = ("spotify", "advertisement", "spotify free", "spotify premium")
MEDIA_KEYS = {"playpause": 0xB3, "next": 0xB0, "prev": 0xB1}
MUSIC_MOVES = {"gecko": "tail_wiggle", "cat": "knead", "tooth": "brush"}   # 聽歌時的專屬動作
NAP_CHANCE = 0.3                 # 想睡覺的時候，有多少機會躺下來蓋被子睡（v1.28 日常動作）
MUSIC_MOVE_NAMES = {"gecko": "跟著節拍甩尾巴", "cat": "前腳踩踩打拍子", "tooth": "拿牙刷當麥克風唱歌"}
SLEEP_TIMER_CHOICES = (15, 30, 45, 60, 90)
EAR_PAUSE_RESET = 180                       # 音樂停超過 3 分鐘，耳朵休息提醒就重新計時
GOODNIGHT_LINES = {"gecko": "晚安～守宮也要鑽進躲避屋睡覺了",
                   "cat": "晚安喵～我先窩在鍵盤旁邊睡囉",
                   "tooth": "晚安！睡前有刷牙嗎？"}
MUSIC_LINES = {"gecko": "這首讓我的尾巴也想跟著擺～",
               "cat": "喵～這首好聽，再放一次？",
               "tooth": "聽音樂好開心，露出白白的牙齒！"}


def parse_spotify_titles(titles):
    """從 Spotify 的視窗標題判斷：None＝沒開；playing False＝暫停；True＝播放中（附歌手、歌名）"""
    titles = [t.strip() for t in titles if t and t.strip()]
    if not titles:
        return None
    for t in titles:
        if " - " in t and t.lower() not in SPOTIFY_IDLE_TITLES and not t.lower().startswith("spotify"):
            artist, title = t.split(" - ", 1)
            return {"playing": True, "artist": artist.strip(), "title": title.strip()}
    if any(t.lower().startswith(("spotify", "advertisement")) for t in titles):
        return {"playing": False, "artist": "", "title": ""}
    return None


def spotify_window_titles():
    """Spotify.exe 的視窗標題（只有 Windows）"""
    if sys.platform != "win32":
        return []
    try:
        import ctypes
        from ctypes import wintypes
        user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
        names, titles = {}, []

        def proc_name(pid):
            if pid not in names:
                name = ""
                h = kernel32.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
                if h:
                    buf = ctypes.create_unicode_buffer(520)
                    size = wintypes.DWORD(520)
                    if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
                        name = os.path.basename(buf.value).lower()
                    kernel32.CloseHandle(h)
                names[pid] = name
            return names[pid]

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def each(hwnd, _):
            n = user32.GetWindowTextLengthW(hwnd)
            if n:
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if proc_name(pid.value) == "spotify.exe":
                    buf = ctypes.create_unicode_buffer(n + 1)
                    user32.GetWindowTextW(hwnd, buf, n + 1)
                    titles.append(buf.value)
            return True
        user32.EnumWindows(each, 0)
        return titles
    except Exception:
        return []


def spotify_now_playing():
    return parse_spotify_titles(spotify_window_titles())


def media_key(name):
    """按一下鍵盤上的多媒體鍵（播放／暫停、下一首、上一首）。只在 Windows 有效。"""
    vk = MEDIA_KEYS.get(name)
    if vk is None or sys.platform != "win32":
        return False
    try:
        import ctypes
        user32 = ctypes.windll.user32
        user32.keybd_event(vk, 0, 1, 0)                   # KEYEVENTF_EXTENDEDKEY
        user32.keybd_event(vk, 0, 1 | 2, 0)               # + KEYEVENTF_KEYUP
        return True
    except Exception:
        return False


def spotify_uri(link):
    """把歌單的分享連結 https://open.spotify.com/playlist/xxx 換成 spotify:playlist:xxx（直接在 App 裡打開）"""
    import re
    link = str(link or "").strip()
    if link.startswith("spotify:"):
        return link
    m = re.match(r"https?://open\.spotify\.com/(?:intl-[\w-]+/)?(playlist|album|track|artist|show|episode)/([A-Za-z0-9]+)",
                 link)
    return f"spotify:{m.group(1)}:{m.group(2)}" if m else ""


# ======================= YouTube（不用登入）=======================
# 新影片通知用 YouTube 官方的頻道 RSS（公開資料，不用帳號）；播放控制用鍵盤多媒體鍵（瀏覽器裡的 YouTube 也聽得到）。
YT_FEED = "https://www.youtube.com/feeds/videos.xml?channel_id={}"
YT_WATCH = "https://www.youtube.com/watch?v={}"
YT_MAX_CHANNELS = 40                      # RSS 一次最多追蹤幾個頻道（太多會被 YouTube 擋）


def yt_channel_id(text):
    """從網址或文字裡找出頻道 ID（UC 開頭、24 個字元）"""
    import re
    m = re.search(r"(UC[\w-]{22})(?![\w-])", str(text or ""))
    return m.group(1) if m else ""


def parse_yt_feed(raw):
    """解析頻道 RSS → {"channel": 頻道名, "videos": [{"id", "title", "author", "published"}]}"""
    import xml.etree.ElementTree as ET
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    root = ET.fromstring(raw)
    channel = (root.findtext("a:title", "", ns) or "").strip()
    videos = []
    for e in root.findall("a:entry", ns):
        vid = e.findtext("yt:videoId", "", ns)
        if vid:
            videos.append({"id": vid, "title": (e.findtext("a:title", "", ns) or "").strip(),
                           "author": (e.findtext("a:author/a:name", "", ns) or channel).strip(),
                           "published": e.findtext("a:published", "", ns)})
    return {"channel": channel, "videos": videos}


def parse_takeout_subscriptions(text):
    """Google Takeout 的 subscriptions.csv（訂閱內容）→ [(頻道 ID, 頻道名稱)]"""
    import csv
    import io
    out, seen = [], set()
    for row in csv.reader(io.StringIO(text)):
        cid = next((yt_channel_id(c) for c in row if yt_channel_id(c)), "")
        if cid and cid not in seen:
            seen.add(cid)
            title = row[-1].strip() if len(row) >= 3 else (row[1].strip() if len(row) > 1 else cid)
            out.append((cid, title or cid))
    return out


def fullscreen_app_active(pet_hwnd=None):
    """目前最前面的視窗是不是全螢幕（看影片、遊戲、簡報）。只看視窗大小，不看內容。非 Windows 回傳 False。"""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return False
        cls = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, cls, 256)
        if cls.value in ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
            return False                                    # 桌面、工作列不算

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                        ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]
        mon = user32.MonitorFromWindow(hwnd, 2)             # MONITOR_DEFAULTTONEAREST
        if pet_hwnd and user32.MonitorFromWindow(int(pet_hwnd), 2) != mon:
            return False                                    # 全螢幕在別的螢幕上，不用躲
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        rect = wintypes.RECT()
        if not user32.GetMonitorInfoW(mon, ctypes.byref(mi)) or not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return False
        m = mi.rcMonitor
        return rect.left <= m.left and rect.top <= m.top and rect.right >= m.right and rect.bottom >= m.bottom
    except Exception:
        return False


class YouTubeWatcher(QObject):
    """在背景抓頻道 RSS、查頻道 ID，結果用 signal 送回主畫面"""
    feeds = Signal(dict)                  # {頻道 ID: parse_yt_feed 的結果}
    resolved = Signal(str, str, str)      # (頻道 ID, 頻道名稱, 錯誤訊息)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.sync = False
        self.busy = False

    def _get(self, url):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 DesktopPet",
                                                   "Accept-Language": "zh-TW,zh;q=0.9"})
        with urllib.request.urlopen(req, timeout=12) as r:
            return r.read()

    def _run(self, func):
        if self.sync:
            func()
        else:
            threading.Thread(target=func, daemon=True).start()

    def check(self, channel_ids):
        if self.busy or not channel_ids:
            return
        self.busy = True

        def job():
            out = {}
            try:
                for i, cid in enumerate(channel_ids[:YT_MAX_CHANNELS]):
                    try:
                        out[cid] = parse_yt_feed(self._get(YT_FEED.format(cid)))
                    except Exception as err:                 # RSS 偶爾會 404，下次再試
                        print(f"[YouTube] {cid} 讀取失敗：", err)
                    if not self.sync and i + 1 < len(channel_ids):
                        time.sleep(0.8)                       # 慢慢抓，不要一次打太多
            finally:
                self.busy = False
            self.feeds.emit(out)
        self._run(job)

    def resolve(self, text):
        """把頻道網址（https://www.youtube.com/@xxx 或 /channel/UC...）換成頻道 ID 和名稱"""
        def job():
            import re
            text_ = str(text).strip()
            cid = yt_channel_id(text_)
            try:
                if not cid:
                    url = text_ if text_.startswith("http") else "https://www.youtube.com/" + text_.lstrip("/")
                    if not re.match(r"https?://(www\.|m\.)?youtube\.com/", url):
                        self.resolved.emit("", "", "這不是 YouTube 頻道的網址")
                        return
                    html = self._get(url).decode("utf-8", "replace")
                    m = (re.search(r'"externalId":"(UC[\w-]{22})"', html) or
                         re.search(r'itemprop="identifier" content="(UC[\w-]{22})"', html) or
                         re.search(r'channel_id=(UC[\w-]{22})', html) or
                         re.search(r'/channel/(UC[\w-]{22})', html))
                    cid = m.group(1) if m else ""
                if not cid:
                    self.resolved.emit("", "", "找不到這個頻道，換成頻道首頁的網址再試試")
                    return
                feed = parse_yt_feed(self._get(YT_FEED.format(cid)))
                self.resolved.emit(cid, feed["channel"] or cid, "")
            except Exception as err:
                self.resolved.emit(cid, cid, "" if cid else f"連不到 YouTube（{err}）")
        self._run(job)


# ---------- YouTube 帳號連結（Google 官方登入，個人模式）----------
# 登入用 Google 的「電腦版應用程式」流程＋PKCE，只在你電腦的 127.0.0.1 接收登入結果；
# 登入憑證存在 youtube_token.json（只在你的電腦，不會上傳、不會被更新覆蓋），右鍵可以隨時取消連結。
YT_TOKEN_FILE = APP_DIR / "youtube_token.json"
GOOGLE_AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"
YT_API = "https://www.googleapis.com/youtube/v3"
YT_SCOPE = "https://www.googleapis.com/auth/youtube"
GOOGLE_CONSOLE = "https://console.cloud.google.com/"
YT_API_LIBRARY = "https://console.cloud.google.com/apis/library/youtube.googleapis.com"
GOOGLE_AUTH_PLATFORM = "https://console.cloud.google.com/auth/overview"
YT_SAVE_TITLE = "桌面寵物幫我存的"


class YouTubeAPI(QObject):
    """YouTube Data API（用你的帳號）。網路請求都在背景執行緒，結果用 signal 送回主畫面。"""
    result = Signal(str, object)
    linked = Signal(bool, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.token = load_json(YT_TOKEN_FILE, {})
        self.lock = threading.Lock()
        self.sync = False
        self.last_error = ""
        self.open_url = lambda url: __import__("webbrowser").open(url)

    def is_linked(self):
        return bool(self.token.get("refresh_token") and self.token.get("client_id"))

    def unlink(self):
        self.token = {}
        try:
            YT_TOKEN_FILE.unlink()
        except OSError:
            pass

    def _run(self, tag, func):
        def job():
            try:
                out = func()
            except Exception as err:
                print(f"[YouTube {tag}] 失敗：", err)
                out = None
            self.result.emit(tag, out)
        if self.sync:
            job()
        else:
            threading.Thread(target=job, daemon=True).start()

    def _http(self, method, url, data=None, headers=None):
        req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=12) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as err:
            return err.code, err.read()

    def _post_token(self, fields):
        fields = {k: v for k, v in fields.items() if v}           # 沒有密碼就不送
        status, raw = self._http("POST", GOOGLE_TOKEN, urllib.parse.urlencode(fields).encode(),
                                 {"Content-Type": "application/x-www-form-urlencoded"})
        if status != 200:
            print("[YouTube] 取得登入憑證失敗：", status, raw[:200])
            try:
                self.last_error = json.loads(raw.decode("utf-8")).get("error", "")
            except (ValueError, AttributeError):
                self.last_error = ""
            return None
        return json.loads(raw.decode("utf-8"))

    def _save_token(self, data, client_id, client_secret):
        tok = dict(self.token)
        tok.update({"client_id": client_id, "client_secret": client_secret, "access_token": data["access_token"],
                    "expires_at": time.time() + float(data.get("expires_in", 3600))})
        if data.get("refresh_token"):
            tok["refresh_token"] = data["refresh_token"]
        self.token = tok
        save_json(YT_TOKEN_FILE, tok)

    def _access_token(self, force=False):
        with self.lock:
            if not self.is_linked():
                return None
            if force or time.time() > self.token.get("expires_at", 0) - 60:
                self.last_error = ""
                data = self._post_token({"grant_type": "refresh_token", "client_id": self.token["client_id"],
                                         "client_secret": self.token.get("client_secret", ""),
                                         "refresh_token": self.token["refresh_token"]})
                if not data:
                    if self.last_error == "invalid_grant":            # 測試模式 7 天到期、或在 Google 帳號取消了授權
                        self.token.pop("refresh_token", None)
                        save_json(YT_TOKEN_FILE, self.token)
                        self.linked.emit(False, "YouTube 連結過期了（Google「測試」模式每 7 天會過期）。"
                                                "右鍵 → YouTube → 連結 YouTube 帳號，直接按「連結」就好")
                    return None
                self._save_token(data, self.token["client_id"], self.token.get("client_secret", ""))
            return self.token.get("access_token")

    def request(self, method, path, params=None, body=None):
        url = YT_API + path + ("?" + urllib.parse.urlencode(params) if params else "")
        for attempt in range(2):
            tok = self._access_token(force=attempt == 1)
            if not tok:
                return 401, None
            headers = {"Authorization": f"Bearer {tok}"}
            data = None
            if body is not None:
                data = json.dumps(body).encode("utf-8")
                headers["Content-Type"] = "application/json"
            elif method in ("PUT", "POST"):
                data = b""
            status, raw = self._http(method, url, data, headers)
            if status == 401 and attempt == 0:
                continue
            try:
                return status, (json.loads(raw.decode("utf-8")) if raw else None)
            except ValueError:
                return status, None
        return 401, None

    def start_login(self, client_id, client_secret=""):
        """開一個只聽 127.0.0.1 的小伺服器接 Google 的登入結果，再用瀏覽器打開 Google 登入頁"""
        import http.server
        import secrets
        client_id, client_secret = client_id.strip(), client_secret.strip()
        verifier, challenge = pkce_pair()
        state = secrets.token_urlsafe(16)
        box = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                u = urllib.parse.urlparse(self.path)
                q = urllib.parse.parse_qs(u.query)
                if u.path not in ("/", "/callback"):
                    self.send_response(404)
                    self.end_headers()
                    return
                ok = q.get("state", [""])[0] == state and "code" in q
                if ok:
                    box["code"] = q["code"][0]
                else:
                    box["error"] = q.get("error", ["state 不符"])[0]
                msg = "連結成功！可以關掉這個分頁，回到桌面寵物了。" if ok else "連結沒有完成，請回到桌面寵物再試一次。"
                page = (f"<html><head><meta charset='utf-8'><title>桌面寵物</title></head>"
                        f"<body style='font-family:sans-serif;text-align:center;margin-top:80px'>"
                        f"<h2>{msg}</h2></body></html>").encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(page)

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)   # Google 電腦版應用程式可以用任何 port
        redirect = f"http://127.0.0.1:{server.server_address[1]}"
        server.timeout = 0.5

        def wait():
            deadline = time.time() + 300
            try:
                while time.time() < deadline and not box:
                    server.handle_request()
            finally:
                server.server_close()
            if "code" not in box:
                self.linked.emit(False, "連結沒有完成（" + box.get("error", "超過 5 分鐘") + "），可以再試一次")
                return
            data = self._post_token({"grant_type": "authorization_code", "code": box["code"], "redirect_uri": redirect,
                                     "client_id": client_id, "client_secret": client_secret, "code_verifier": verifier})
            if not data or not data.get("refresh_token"):
                self.linked.emit(False, "Google 沒有給登入憑證，請確認用戶端 ID／密碼正確，而且已經啟用 YouTube Data API v3")
                return
            self._save_token(data, client_id, client_secret)
            self.linked.emit(True, "YouTube 帳號連結成功！")
        threading.Thread(target=wait, daemon=True).start()
        url = GOOGLE_AUTH + "?" + urllib.parse.urlencode({
            "client_id": client_id, "redirect_uri": redirect, "response_type": "code", "scope": YT_SCOPE,
            "code_challenge": challenge, "code_challenge_method": "S256", "state": state,
            "access_type": "offline", "prompt": "consent"})
        self.open_url(url)
        return url

    # ----- 功能 -----
    def subscriptions(self):
        """你全部的訂閱頻道（只放在記憶體，不存檔）"""
        def job():
            out, token = [], None
            for _ in range(40):                                   # 最多 2000 個
                params = {"part": "snippet", "mine": "true", "maxResults": 50, "order": "alphabetical"}
                if token:
                    params["pageToken"] = token
                status, data = self.request("GET", "/subscriptions", params=params)
                if status != 200 or not data:
                    return out if out else None
                for it in data.get("items", []):
                    sn = it.get("snippet", {})
                    cid = sn.get("resourceId", {}).get("channelId")
                    if cid:
                        out.append([cid, sn.get("title", cid)])
                token = data.get("nextPageToken")
                if not token:
                    break
            return out
        self._run("subs", job)

    def playlists(self):
        def job():
            status, data = self.request("GET", "/playlists", params={"part": "snippet,contentDetails", "mine": "true",
                                                                     "maxResults": 50})
            if status != 200 or not data:
                return None
            return [{"id": it["id"], "title": it.get("snippet", {}).get("title", ""),
                     "count": it.get("contentDetails", {}).get("itemCount", 0)} for it in data.get("items", [])]
        self._run("playlists", job)

    def like(self, video_id):
        def job():
            status, _ = self.request("POST", "/videos/rate", params={"id": video_id, "rating": "like"})
            return {"id": video_id, "ok": status in (200, 204), "status": status}
        self._run("like", job)

    def save(self, video_id, playlist_id=""):
        """存進播放清單；還沒有清單就建立一個私人清單「桌面寵物幫我存的」"""
        def job():
            pid, created = playlist_id, ""
            if not pid:
                st, pl = self.request("POST", "/playlists", params={"part": "snippet,status"},
                                      body={"snippet": {"title": YT_SAVE_TITLE, "description": "桌面寵物幫你存的影片"},
                                            "status": {"privacyStatus": "private"}})
                if st not in (200, 201) or not pl:
                    return {"id": video_id, "ok": False, "status": st}
                pid = created = pl["id"]
            st, _ = self.request("POST", "/playlistItems", params={"part": "snippet"},
                                 body={"snippet": {"playlistId": pid,
                                                   "resourceId": {"kind": "youtube#video", "videoId": video_id}}})
            if st == 404 and not created:                         # 清單被刪掉了 → 重新建一個
                return dict(self._save_again(video_id), recreated=True)
            return {"id": video_id, "ok": st in (200, 201), "status": st, "playlist": pid}
        self._run("save", job)

    def _save_again(self, video_id):
        st, pl = self.request("POST", "/playlists", params={"part": "snippet,status"},
                              body={"snippet": {"title": YT_SAVE_TITLE}, "status": {"privacyStatus": "private"}})
        if st not in (200, 201) or not pl:
            return {"id": video_id, "ok": False, "status": st}
        st2, _ = self.request("POST", "/playlistItems", params={"part": "snippet"},
                              body={"snippet": {"playlistId": pl["id"],
                                                "resourceId": {"kind": "youtube#video", "videoId": video_id}}})
        return {"id": video_id, "ok": st2 in (200, 201), "status": st2, "playlist": pl["id"]}

    def channel_stats(self):
        def job():
            status, data = self.request("GET", "/channels", params={"part": "snippet,statistics", "mine": "true"})
            if status != 200 or not data:
                return None
            items = data.get("items", [])
            if not items:
                return {"has_channel": False}
            it = items[0]
            stt = it.get("statistics", {})
            return {"has_channel": True, "title": it.get("snippet", {}).get("title", ""),
                    "subs": None if stt.get("hiddenSubscriberCount") else int(stt.get("subscriberCount", 0)),
                    "views": int(stt.get("viewCount", 0)), "videos": int(stt.get("videoCount", 0))}
        self._run("stats", job)


# ---------- Spotify 帳號連結（Premium，官方 Web API）----------
# 登入用 PKCE（不需要密碼或 Client Secret），只在你電腦的 127.0.0.1 接收登入結果；
# 登入憑證存在 spotify_token.json（只在你的電腦，不會上傳、不會被更新覆蓋），右鍵可以隨時取消連結。
SPOTIFY_TOKEN_FILE = APP_DIR / "spotify_token.json"
SPOTIFY_ACCOUNTS = "https://accounts.spotify.com"
SPOTIFY_API = "https://api.spotify.com/v1"
SPOTIFY_DASHBOARD = "https://developer.spotify.com/dashboard"
SPOTIFY_SCOPES = ("user-read-currently-playing user-read-playback-state user-modify-playback-state "
                  "user-library-modify playlist-modify-private playlist-modify-public "
                  "user-top-read user-read-recently-played")


def _b64url(raw):
    import base64
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def pkce_challenge(verifier):
    import hashlib
    return _b64url(hashlib.sha256(verifier.encode("ascii")).digest())


def pkce_pair():
    verifier = _b64url(os.urandom(64))                       # 86 個字元（規定 43～128）
    return verifier, pkce_challenge(verifier)


def spotify_track_info(item):
    """API 回傳的歌曲 → {"title", "artist", "uri"}"""
    if not item:
        return None
    artists = ", ".join(a.get("name", "") for a in item.get("artists", []) if a.get("name"))
    return {"title": item.get("name", ""), "artist": artists, "uri": item.get("uri", "")}


class SpotifyAPI(QObject):
    """Spotify 官方 Web API。網路請求都在背景執行緒，結果用 signal 送回主畫面。"""
    result = Signal(str, object)          # (工作名稱, 結果)
    linked = Signal(bool, str)            # 連結成功與否、訊息

    def __init__(self, parent=None):
        super().__init__(parent)
        self.token = load_json(SPOTIFY_TOKEN_FILE, {})
        self.lock = threading.Lock()
        self.sync = False                 # 測試用：True = 不開執行緒，直接執行
        self.open_url = lambda url: __import__("webbrowser").open(url)
        self.login = None

    # ----- 基本 -----
    def is_linked(self):
        return bool(self.token.get("refresh_token") and self.token.get("client_id"))

    def unlink(self):
        self.token = {}
        try:
            SPOTIFY_TOKEN_FILE.unlink()
        except OSError:
            pass

    def _run(self, tag, func):
        def job():
            try:
                out = func()
            except Exception as err:                        # 網路斷線等等：安靜失敗
                print(f"[Spotify {tag}] 失敗：", err)
                out = None
            self.result.emit(tag, out)
        if self.sync:
            job()
        else:
            threading.Thread(target=job, daemon=True).start()

    def _http(self, method, url, data=None, headers=None):
        """回傳 (狀態碼, 內容 bytes)。測試時會換成假的。"""
        req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as err:
            return err.code, err.read()

    def _post_token(self, fields):
        body = urllib.parse.urlencode(fields).encode()
        status, raw = self._http("POST", SPOTIFY_ACCOUNTS + "/api/token", body,
                                 {"Content-Type": "application/x-www-form-urlencoded"})
        if status != 200:
            print("[Spotify] 取得登入憑證失敗：", status, raw[:200])
            return None
        return json.loads(raw.decode("utf-8"))

    def _save_token(self, data, client_id):
        tok = dict(self.token)
        tok.update({"client_id": client_id, "access_token": data["access_token"],
                    "expires_at": time.time() + float(data.get("expires_in", 3600))})
        if data.get("refresh_token"):                        # 有新的就換掉，沒有就沿用舊的
            tok["refresh_token"] = data["refresh_token"]
        self.token = tok
        save_json(SPOTIFY_TOKEN_FILE, tok)

    def _access_token(self, force=False):
        with self.lock:
            if not self.is_linked():
                return None
            if force or time.time() > self.token.get("expires_at", 0) - 60:
                data = self._post_token({"grant_type": "refresh_token", "client_id": self.token["client_id"],
                                         "refresh_token": self.token["refresh_token"]})
                if not data:
                    return None
                self._save_token(data, self.token["client_id"])
            return self.token.get("access_token")

    def request(self, method, path, params=None, body=None):
        """回傳 (狀態碼, JSON 或 None)；憑證過期會自動更新再試一次"""
        url = SPOTIFY_API + path + ("?" + urllib.parse.urlencode(params) if params else "")
        for attempt in range(2):
            tok = self._access_token(force=attempt == 1)
            if not tok:
                return 401, None
            headers = {"Authorization": f"Bearer {tok}"}
            data = None
            if body is not None:
                data = json.dumps(body).encode("utf-8")
                headers["Content-Type"] = "application/json"
            elif method in ("PUT", "POST"):
                data = b""
            status, raw = self._http(method, url, data, headers)
            if status == 401 and attempt == 0:
                continue
            try:
                return status, (json.loads(raw.decode("utf-8")) if raw else None)
            except ValueError:
                return status, None
        return 401, None

    # ----- 登入（PKCE）-----
    def start_login(self, client_id):
        """開一個只聽 127.0.0.1 的小伺服器接登入結果，再用瀏覽器打開 Spotify 的授權頁"""
        import http.server
        import secrets
        client_id = client_id.strip()
        verifier, challenge = pkce_pair()
        state = secrets.token_urlsafe(16)
        api = self
        box = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                u = urllib.parse.urlparse(self.path)
                q = urllib.parse.parse_qs(u.query)
                if u.path != "/callback":
                    self.send_response(404)
                    self.end_headers()
                    return
                ok = q.get("state", [""])[0] == state and "code" in q
                if ok:
                    box["code"] = q["code"][0]
                else:
                    box["error"] = q.get("error", ["state 不符"])[0]
                msg = ("連結成功！可以關掉這個分頁，回到桌面寵物了。" if ok
                       else "連結沒有完成，請回到桌面寵物再試一次。")
                page = (f"<html><head><meta charset='utf-8'><title>桌面寵物</title></head>"
                        f"<body style='font-family:sans-serif;text-align:center;margin-top:80px'>"
                        f"<h2>{msg}</h2></body></html>").encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(page)

            def log_message(self, *args):
                pass

        port = int(S["spotify_redirect_port"])
        try:
            server = http.server.HTTPServer(("127.0.0.1", port), Handler)
        except OSError:                                      # 這個 port 被佔用：PKCE 允許換其他 port
            server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        port = server.server_address[1]
        redirect = f"http://127.0.0.1:{port}/callback"
        server.timeout = 0.5
        self.login = {"server": server, "port": port, "redirect": redirect}

        def wait():
            deadline = time.time() + 300                     # 5 分鐘內要完成
            try:
                while time.time() < deadline and not box:
                    server.handle_request()
            finally:
                server.server_close()
            if "code" not in box:
                self.linked.emit(False, "連結沒有完成（" + box.get("error", "超過 5 分鐘") + "），可以再試一次")
                return
            data = self._post_token({"grant_type": "authorization_code", "code": box["code"],
                                     "redirect_uri": redirect, "client_id": client_id, "code_verifier": verifier})
            if not data or not data.get("refresh_token"):
                self.linked.emit(False, "Spotify 沒有給登入憑證，請確認 Client ID 和 Redirect URI 設定正確")
                return
            self._save_token(data, client_id)
            self.linked.emit(True, "Spotify 帳號連結成功！")
        threading.Thread(target=wait, daemon=True).start()
        url = SPOTIFY_ACCOUNTS + "/authorize?" + urllib.parse.urlencode({
            "client_id": client_id, "response_type": "code", "redirect_uri": redirect,
            "code_challenge_method": "S256", "code_challenge": challenge, "state": state, "scope": SPOTIFY_SCOPES})
        self.open_url(url)
        return url

    # ----- 功能 -----
    def now_playing(self):
        def job():
            status, data = self.request("GET", "/me/player/currently-playing")
            if status != 200 or not data or not data.get("item"):
                return {"playing": False, "artist": "", "title": ""} if status in (200, 204) else None
            info = spotify_track_info(data["item"])
            info["playing"] = bool(data.get("is_playing"))
            return info
        self._run("now", job)

    def _current_uri(self):
        status, data = self.request("GET", "/me/player/currently-playing")
        if status == 200 and data and data.get("item"):
            return spotify_track_info(data["item"])
        return None

    def like_current(self):
        """收藏正在播的歌"""
        def job():
            info = self._current_uri()
            if not info or not info["uri"]:
                return {"ok": False, "why": "現在沒有在播歌"}
            status, _ = self.request("PUT", "/me/library", params={"uris": info["uri"]})
            return dict(info, ok=status in (200, 201, 204), why=f"Spotify 回應 {status}")
        self._run("like", job)

    def add_current_to(self, playlist_uri):
        """把正在播的歌加進歌單（要是你自己建立的歌單）"""
        def job():
            pid = playlist_uri.split(":")[-1]
            info = self._current_uri()
            if not info or not info["uri"]:
                return {"ok": False, "why": "現在沒有在播歌"}
            status, _ = self.request("POST", f"/playlists/{pid}/items", body={"uris": [info["uri"]]})
            why = "這個歌單不是你建立的，沒辦法加歌" if status == 403 else f"Spotify 回應 {status}"
            return dict(info, ok=status in (200, 201), why=why)
        self._run("add", job)

    def play_context(self, uri):
        """直接開始播放歌單／專輯（沒有正在使用的裝置時，挑一台你的裝置來播）"""
        def job():
            body = {"context_uri": uri} if ":track:" not in uri else {"uris": [uri]}
            status, _ = self.request("PUT", "/me/player/play", body=body)
            if status == 404:                                  # 沒有正在使用的裝置
                st2, devs = self.request("GET", "/me/player/devices")
                devices = (devs or {}).get("devices", []) if st2 == 200 else []
                devices.sort(key=lambda d_: (not d_.get("is_active"), d_.get("type") != "Computer"))
                if devices:
                    status, _ = self.request("PUT", "/me/player/play", params={"device_id": devices[0]["id"]}, body=body)
            return {"ok": status in (200, 202, 204), "status": status}
        self._run("play", job)

    def control(self, key, playing):
        def job():
            if key == "playpause":
                status, _ = self.request("PUT", "/me/player/pause" if playing else "/me/player/play")
            else:
                status, _ = self.request("POST", "/me/player/next" if key == "next" else "/me/player/previous")
            return {"key": key, "ok": status in (200, 202, 204), "status": status}
        self._run("control", job)

    def report(self):
        """音樂報告：最近 4 週最常聽的歌手、歌曲，和最近播放（只顯示，不存檔）"""
        def job():
            out = {"artists": [], "tracks": [], "recent": []}
            st1, a = self.request("GET", "/me/top/artists", params={"time_range": "short_term", "limit": 5})
            st2, t = self.request("GET", "/me/top/tracks", params={"time_range": "short_term", "limit": 5})
            st3, r = self.request("GET", "/me/player/recently-played", params={"limit": 10})
            if st1 == 200 and a:
                out["artists"] = [x.get("name", "") for x in a.get("items", [])]
            if st2 == 200 and t:
                out["tracks"] = [spotify_track_info(x) for x in t.get("items", [])]
            if st3 == 200 and r:
                out["recent"] = [spotify_track_info(x.get("track")) for x in r.get("items", []) if x.get("track")]
            out["ok"] = 200 in (st1, st2, st3)
            return out
        self._run("report", job)


# ======================= 配件與背包 =======================
ACC_DIR = SPRITE_DIR / "accessories"
SLOT_NAMES = {"head": "頭上", "face": "臉上", "neck": "脖子", "hand": "手上"}
SLOT_ANCHOR = {"head": "head", "face": "eyes", "neck": "neck", "hand": "hand"}
SLOT_ORDER = ["neck", "face", "head", "hand"]           # 畫的順序：手上的東西最後畫


def opaque_columns(pm):
    """圖片裡真的有畫東西的最左、最右一欄（手上拿的東西用來算會不會超出視窗）"""
    img = pm.toImage().convertToFormat(QImage.Format_Alpha8)
    w, h, bpl = img.width(), img.height(), img.bytesPerLine()
    buf = bytes(img.constBits())[:bpl * h]
    cols = [x for x in range(w) if any(buf[y * bpl + x] for y in range(h))]
    return (cols[0], cols[-1]) if cols else (0, max(0, w - 1))


def load_accessories():
    """回傳 {id: {"name", "slot", "pivot", "pm"}}，依照 catalog.json 的順序"""
    items = {}
    catalog = load_json(ACC_DIR / "catalog.json", [])
    mode = Qt.FastTransformation if PIXEL_ART else Qt.SmoothTransformation
    scale = SIZE / 64
    for it in catalog:
        pm = QPixmap(str(ACC_DIR / f"{it['id']}.png"))
        if pm.isNull() or it.get("slot") not in SLOT_NAMES:
            continue
        pm = pm.scaled(round(pm.width() * scale), round(pm.height() * scale), Qt.KeepAspectRatio, mode)
        items[it["id"]] = {"name": it["name"], "slot": it["slot"], "pivot": it.get("pivot", [16, 16]), "pm": pm,
                           "craft": bool(it.get("craft")), "shop": bool(it.get("shop")), "event": bool(it.get("event")),
                           "cols": opaque_columns(pm)}
    return items


def dialog_frame(dialog, title, icon_pm=None, min_width=380):
    lay = card_widget(dialog, min_width)
    head = QHBoxLayout()
    if icon_pm is not None:
        ic = QLabel()
        ic.setPixmap(icon_pm.scaled(64, 64, Qt.KeepAspectRatio, Qt.FastTransformation))
        head.addWidget(ic)
    t = QLabel(title)
    t.setTextFormat(Qt.RichText)
    t.setWordWrap(True)
    t.setStyleSheet("font-size: 19px; font-weight: bold;")
    head.addWidget(t, 1)
    lay.addLayout(head)
    return lay


class MovableCard(QDialog):
    """置中、可以拖曳的卡片視窗"""
    def showEvent(self, e):
        super().showEvent(e)
        place_center(self)

    def mousePressEvent(self, e):
        self._drag = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if getattr(self, "_drag", None) is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag)


def button_row(lay, *buttons):
    row = QHBoxLayout()
    row.addStretch()
    for b in buttons:
        row.addWidget(b)
    row.addStretch()
    lay.addLayout(row)


def secondary(btn):
    t = theme()
    btn.setStyleSheet(f"QPushButton {{ background: {t['sec']}; color: {t['sec_text']}; }}"
                      f"QPushButton:hover {{ background: {t['sec_hover']}; }}")
    return btn


class GiftDialog(MovableCard):
    def __init__(self, pet, item_id):
        super().__init__(None)
        self.pet, self.item_id = pet, item_id
        it = pet.acc_items.get(item_id)
        name = it["name"] if it else item_id
        lay = dialog_frame(self, f"{char_name(pet.character)}撿到禮物了！", QPixmap(str(CHEST_DIR / "gift_open.png")))
        if it:
            pic = QLabel()
            pic.setPixmap(it["pm"].scaled(96, 96, Qt.KeepAspectRatio, Qt.FastTransformation))
            pic.setAlignment(Qt.AlignCenter)
            lay.addWidget(pic)
        msg = QLabel(f"新配件：<b>{name}</b>（{SLOT_NAMES.get(it['slot'], '') if it else ''}）<br>"
                     f"<span style='color:#8A6A5E;'>已經放進背包，隨時可以從右鍵 → 背包 換上</span>")
        msg.setTextFormat(Qt.RichText)
        msg.setAlignment(Qt.AlignCenter)
        msg.setStyleSheet("font-size: 14px;")
        lay.addWidget(msg)
        wear = QPushButton("馬上戴上")
        wear.clicked.connect(self.wear)
        keep = secondary(QPushButton("收進背包"))
        keep.clicked.connect(self.accept)
        button_row(lay, wear, keep)

    def wear(self):
        self.pet.collect_gift(self.item_id)
        self.pet.equip(self.item_id)
        self.accept()


class BackpackDialog(MovableCard):
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        inv = pet.inventory()
        total = len(pet.acc_items)
        lay = dialog_frame(self, f"{char_name(pet.character)}的背包"
                           f"<br><span style='font-size:13px; font-weight:normal;'>已收集 {len(inv)} / {total} 個配件"
                           f"{'，' + pet.next_gift_text() if pet.next_gift_text() else ''}</span>",
                           pet_icon_pixmap(pet), 420)
        self.buttons = {}
        outer_lay = lay
        box = QWidget()                                  # 配件越收越多 → 放進可以捲動的區域
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 0, 6, 0)
        lay.setSpacing(8)
        if not inv:
            empty = QLabel("背包還是空的～每 30 分鐘會掉下一個禮物盒，點開就能拿到新配件！")
            empty.setWordWrap(True)
            lay.addWidget(empty)
        for slot in ("head", "face", "neck", "hand"):
            ids = [i for i in inv if pet.acc_items[i]["slot"] == slot]
            if not ids:
                continue
            lab = QLabel(f"<b>{SLOT_NAMES[slot]}</b>")
            lab.setTextFormat(Qt.RichText)
            lay.addWidget(lab)
            grid = QHBoxLayout()
            grid.setSpacing(6)
            for k, aid in enumerate(ids):
                it = pet.acc_items[aid]
                b = QPushButton(it["name"])
                b.setCheckable(True)
                b.setIcon(QIcon(it["pm"]))
                b.setIconSize(it["pm"].size().scaled(40, 40, Qt.KeepAspectRatio))
                b.setStyleSheet("QPushButton { background: #F6EDE6; color: #4A2E26; border: 2px solid #E2D2C6;"
                                " border-radius: 10px; padding: 4px 8px; font-size: 12px; font-weight: normal; }"
                                "QPushButton:checked { background: #FFE2C6; border: 2px solid #F08024; }")
                b.clicked.connect(lambda _=False, a=aid: self.toggle(a))
                self.buttons[aid] = b
                grid.addWidget(b)
                if k % 4 == 3 and k + 1 < len(ids):
                    grid.addStretch()
                    lay.addLayout(grid)
                    grid = QHBoxLayout()
                    grid.setSpacing(6)
            grid.addStretch()
            lay.addLayout(grid)
        outer_lay.addWidget(FitScroll(box, 0.55), 1)
        lay = outer_lay
        self.refresh()
        off = secondary(QPushButton("全部卸下"))
        off.clicked.connect(self.clear)
        close = QPushButton("關閉")
        close.clicked.connect(self.accept)
        button_row(lay, off, close)

    def refresh(self):
        worn = set(self.pet.worn().values())             # 真的戴在身上的（天氣、節日自動戴的也算），看到什麼就亮什麼
        for aid, b in self.buttons.items():
            b.setChecked(aid in worn)

    def toggle(self, aid):
        if aid in self.pet.worn().values():
            self.pet.unequip(self.pet.acc_items[aid]["slot"])
        else:
            self.pet.equip(aid)
        self.refresh()

    def clear(self):
        for slot in list(self.pet.worn()):
            self.pet.unequip(slot)
        self.refresh()


class FocusReviewDialog(MovableCard):
    """每輪結束的自評：這輪專心嗎？"""
    RATINGS = [("great", "很專心"), ("ok", "普通"), ("meh", "有點分心")]

    def __init__(self, pet, minutes, away, distract):
        super().__init__(None)
        self.pet = pet
        lay = dialog_frame(self, f"專注完成！這輪專心嗎？<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"這輪專注 {round(minutes)} 分鐘・離開座位 {away} 次・分心 {distract} 次</span>",
                           pet_icon_pixmap(pet), 380)
        btns = []
        for key, label in self.RATINGS:
            b = QPushButton(label) if key == "great" else secondary(QPushButton(label))
            b.clicked.connect(lambda _=False, k=key: self.rate(k))
            btns.append(b)
        button_row(lay, *btns)

    def rate(self, key):
        st = load_json(STATE_FILE, {})
        day = datetime.date.today().isoformat()
        stats = st.setdefault("focus_stats", {}).setdefault(day, {"rounds": 0, "minutes": 0})
        stats.setdefault("self", {}).setdefault(key, 0)
        stats["self"][key] += 1
        save_json(STATE_FILE, st)
        if key == "great":
            self.pet.set_state("happy", 2)
        self.accept()


# ======================= JLPT 日語單字 =======================
JLPT_FILE = APP_DIR / "jlpt" / "words.json"
JP_FONTS = ["Yu Gothic UI", "Yu Gothic", "Meiryo", "MS Gothic", "Noto Sans CJK JP", "Noto Sans CJK TC"]


def jlpt_words():
    return load_json(JLPT_FILE, {}).get("words", [])


def jlpt_start_date():
    st = load_json(STATE_FILE, {})
    if "jlpt_start" not in st:
        st["jlpt_start"] = datetime.date.today().isoformat()
        save_json(STATE_FILE, st)
    return datetime.date.fromisoformat(st["jlpt_start"])


def jlpt_day_index(day=None):
    day = day or datetime.date.today()
    return (day - jlpt_start_date()).days


def words_for_day(day=None, bank=None):
    bank = jlpt_words() if bank is None else bank
    i = jlpt_day_index(day)
    if i < 0:
        return []
    return bank[i * 3: i * 3 + 3]


def week_range(day=None):
    """回傳這一週（週一～週日）中，從開始學習那天起、到 day 為止的日期"""
    day = day or datetime.date.today()
    monday = day - datetime.timedelta(days=day.weekday())
    start = max(monday, jlpt_start_date())
    return [start + datetime.timedelta(days=k) for k in range((day - start).days + 1)]


def words_for_week(day=None):
    bank = jlpt_words()
    out = []
    for d in week_range(day):
        out += words_for_day(d, bank)
    return out


def jp_html(text, size):
    fam = ", ".join(f"'{f}'" for f in JP_FONTS)
    return f"<span style=\"font-family:{fam}; font-size:{size}px;\">{text}</span>"


def word_block(w, big=26):
    ruby = "" if w["reading"] == w["word"] else f"<span style='color:#8A6A5E;'>{jp_html(w['reading'], 15)}</span><br>"
    return (f"<div style='margin:6px 0;'>{ruby}<b>{jp_html(w['word'], big)}</b>"
            f"　<span style='font-size:15px;'><b>{w['meaning']}</b></span>"
            f"　<span style='color:#A08878; font-size:12px;'>{w.get('level', '')} {w.get('pos', '')}</span><br>"
            f"<span style='color:#6A4E44;'>{jp_html(w.get('example', ''), 14)}</span><br>"
            f"<span style='color:#A08878; font-size:12px;'>{w.get('example_zh', '')}</span></div>")


class SpotifyLinkDialog(MovableCard):
    """一步步教你連結 Spotify 帳號（Premium）"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        port = int(S["spotify_redirect_port"])
        self.redirect = f"http://127.0.0.1:{port}/callback"
        lay = dialog_frame(self, "連結 Spotify 帳號<br><span style='font-size:13px; font-weight:normal;'>"
                                 "需要 Premium，只要做一次</span>", pet_icon_pixmap(pet), 460)
        steps = QLabel(
            "<ol style='margin-left:-20px;'>"
            "<li>按「打開開發者後台」，用你的 Spotify 帳號登入，按 <b>Create app</b>。</li>"
            "<li>App name 和 description 隨便填（例如「我的桌面寵物」）。<br>"
            f"Redirect URI 填 <b>{self.redirect}</b> 再按 Add（可以按下面的按鈕複製）。<br>"
            "勾選 <b>Web API</b>，同意條款後按 <b>Save</b>。</li>"
            "<li>打開剛建好的 App → <b>Settings</b>，複製 <b>Client ID</b>，貼到下面。</li>"
            "<li>按「連結」，瀏覽器會打開 Spotify 的授權頁，按<b>同意</b>就完成了。</li></ol>"
            "<span style='font-size:12px; color:#8A6A5E;'>登入憑證只存在你的電腦（spotify_token.json），"
            "不會上傳；隨時可以在右鍵選單取消連結。</span>")
        steps.setTextFormat(Qt.RichText)
        steps.setWordWrap(True)
        lay.addWidget(steps)
        dash = QPushButton("打開開發者後台")
        dash.clicked.connect(lambda: open_target(SPOTIFY_DASHBOARD))
        copy = QPushButton("複製 Redirect URI")
        copy.clicked.connect(self.copy_redirect)
        button_row(lay, dash, copy)
        self.cid = QLineEdit(str(S.get("spotify_client_id", "")))
        self.cid.setPlaceholderText("貼上 Client ID（32 個英文字母和數字）")
        lay.addWidget(self.cid)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setStyleSheet("font-size: 13px; color:#5A3A2E;")
        lay.addWidget(self.status)
        go = QPushButton("連結")
        go.clicked.connect(self.start)
        close = QPushButton("關閉")
        close.clicked.connect(self.reject)
        button_row(lay, go, close)
        pet.spotify.linked.connect(self.on_linked)

    def copy_redirect(self):
        QApplication.clipboard().setText(self.redirect)
        self.status.setText("已複製：" + self.redirect)

    def start(self):
        import re
        cid = self.cid.text().strip()
        if not re.fullmatch(r"[0-9a-fA-F]{32}", cid):
            self.status.setText("Client ID 應該是 32 個英文字母和數字，再複製一次看看")
            return False
        save_setting("spotify_client_id", cid)
        self.pet.spotify.start_login(cid)
        self.status.setText("瀏覽器打開了，請在 Spotify 的頁面按「同意」…")
        return True

    def on_linked(self, ok, msg):
        try:
            self.status.setText(msg)
        except RuntimeError:                          # 視窗已經關掉了
            pass


class YouTubeChannelsDialog(MovableCard):
    """管理要追蹤新影片的 YouTube 頻道"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        lay = dialog_frame(self, "追蹤的 YouTube 頻道<br><span style='font-size:13px; font-weight:normal;'>"
                                 "有新影片時寵物會跑來告訴你</span>", pet_icon_pixmap(pet), 440)
        self.box = QWidget()
        self.list_lay = QVBoxLayout(self.box)
        self.list_lay.setContentsMargins(0, 0, 6, 0)
        self.list_lay.setSpacing(4)
        lay.addWidget(FitScroll(self.box, 0.4), 1)
        tip = QLabel("貼上頻道首頁的網址（例如 https://www.youtube.com/@頻道名稱），按「加入」：")
        tip.setWordWrap(True)
        tip.setStyleSheet("font-size: 13px;")
        lay.addWidget(tip)
        self.url = QLineEdit()
        self.url.setPlaceholderText("https://www.youtube.com/@...")
        lay.addWidget(self.url)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setStyleSheet("font-size: 13px; color:#5A3A2E;")
        lay.addWidget(self.status)
        add = QPushButton("加入")
        add.clicked.connect(self.add)
        imp = secondary(QPushButton("從 Google Takeout 匯入訂閱"))
        imp.clicked.connect(self.pick_csv)
        button_row(lay, add, imp)
        note = QLabel("匯入方法：到 takeout.google.com 只勾「YouTube 和 YouTube Music」→ 下載後找到 "
                      "<b>subscriptions.csv</b>（訂閱內容）。最多追蹤 " + str(YT_MAX_CHANNELS) + " 個頻道。")
        note.setTextFormat(Qt.RichText)
        note.setWordWrap(True)
        note.setStyleSheet("font-size: 12px; color:#8A6A5E;")
        lay.addWidget(note)
        if pet.ytapi.is_linked() and S["youtube_use_subscriptions"]:
            linked_note = QLabel(f"已連結 YouTube 帳號：你全部 {len(pet.yt_subs)} 個訂閱頻道也會通知（不用加在這裡）。")
            linked_note.setWordWrap(True)
            linked_note.setStyleSheet("font-size: 12px; color:#2E7D5B;")
            lay.insertWidget(1, linked_note)
        pet.yt.resolved.connect(self.on_resolved)
        self.refresh()

    def channels(self):
        return [c for c in S.get("youtube_channels") or [] if isinstance(c, (list, tuple)) and c]

    def refresh(self):
        while self.list_lay.count():
            item = self.list_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        chans = self.channels()
        if not chans:
            empty = QLabel("還沒有追蹤任何頻道")
            empty.setStyleSheet("color:#8A6A5E;")
            self.list_lay.addWidget(empty)
        for cid, *rest in chans:
            row = QWidget()
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 0, 0, 0)
            name = QLabel(rest[0] if rest else cid)
            name.setWordWrap(True)
            h.addWidget(name, 1)
            rm = secondary(QPushButton("移除"))
            rm.setStyleSheet(rm.styleSheet() + "QPushButton { padding: 3px 10px; font-size: 12px; }")
            rm.clicked.connect(lambda _=False, c=cid: self.remove(c))
            h.addWidget(rm)
            self.list_lay.addWidget(row)

    def save(self, chans):
        save_setting("youtube_channels", [list(c) for c in chans][:YT_MAX_CHANNELS])
        self.refresh()

    def add(self):
        text = self.url.text().strip()
        if not text:
            self.status.setText("先貼上頻道的網址")
            return False
        self.status.setText("查詢中…")
        self.pet.yt.resolve(text)
        return True

    def on_resolved(self, cid, title, err):
        try:
            if err or not cid:
                self.status.setText(err or "找不到這個頻道")
                return
            chans = self.channels()
            if any(c[0] == cid for c in chans):
                self.status.setText(f"「{title}」已經在追蹤了")
                return
            if len(chans) >= YT_MAX_CHANNELS:
                self.status.setText(f"最多追蹤 {YT_MAX_CHANNELS} 個頻道，先移除幾個吧")
                return
            self.save(chans + [[cid, title]])
            self.url.clear()
            self.status.setText(f"加入了「{title}」！")
        except RuntimeError:                              # 視窗已經關掉了
            pass

    def remove(self, cid):
        self.save([c for c in self.channels() if c[0] != cid])

    def pick_csv(self):
        path, _ = QFileDialog.getOpenFileName(self, "選擇 subscriptions.csv", "", "CSV (*.csv)")
        if path:
            self.import_csv(path)

    def import_csv(self, path):
        try:
            raw = Path(path).read_bytes()
            text = raw.decode("utf-8-sig", "replace")
        except OSError as err:
            self.status.setText(f"讀不到檔案（{err}）")
            return 0
        found = parse_takeout_subscriptions(text)
        chans = self.channels()
        have = {c[0] for c in chans}
        new = [[cid, title] for cid, title in found if cid not in have]
        room = max(0, YT_MAX_CHANNELS - len(chans))
        self.save(chans + new[:room])
        msg = f"匯入了 {min(len(new), room)} 個頻道"
        if len(new) > room:
            msg += f"（超過 {YT_MAX_CHANNELS} 個的部分沒有加入，可以先移除不常看的）"
        self.status.setText(msg)
        return min(len(new), room)


class YouTubeLinkDialog(MovableCard):
    """一步步教你連結 YouTube 帳號（Google 個人模式）"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        lay = dialog_frame(self, "連結 YouTube 帳號<br><span style='font-size:13px; font-weight:normal;'>"
                                 "用 Google 官方登入，只要做一次（約 10 分鐘）</span>", pet_icon_pixmap(pet), 480)
        steps = QLabel(
            "<ol style='margin-left:-20px;'>"
            "<li>按「① 建立專案」，登入你看 YouTube 的 Google 帳號，左上角專案選單 → <b>新增專案</b>"
            "（名稱隨便，例如 desktop-pet）→ 建立，並切換到這個專案。</li>"
            "<li>按「② 啟用 API」→ 確認是 <b>YouTube Data API v3</b> → 按 <b>啟用</b>（Enable）。</li>"
            "<li>按「③ 登入畫面」→ <b>開始</b>（Get started）：應用程式名稱隨便填、支援電子郵件選自己；"
            "<b>目標對象</b>有「個人」就選個人；只有「內部／外部」的話選<b>外部</b>，"
            "建立後到左邊「目標對象」→ 測試使用者 → <b>新增使用者</b>，加入你看 YouTube 的 Gmail。<br>"
            "<span style='color:#8A6A5E;'>選外部時每 7 天要重新連結一次（寵物會提醒你，按一下就好）。</span></li>"
            "<li>左邊選 <b>用戶端</b>（Clients）→ <b>建立用戶端</b> → 應用程式類型選 <b>電腦版應用程式</b>"
            "（Desktop app）→ 建立，把<b>用戶端 ID</b> 和<b>用戶端密碼</b>貼到下面。</li>"
            "<li>按「連結」，瀏覽器會打開 Google 登入頁，選你的帳號 → 繼續 → <b>允許</b>。</li></ol>"
            "<span style='font-size:12px; color:#8A6A5E;'>登入憑證只存在你的電腦（youtube_token.json），"
            "不會上傳；隨時可以在右鍵選單取消連結。觀看紀錄和稍後觀看 YouTube 官方不開放，所以讀不到。</span>")
        steps.setTextFormat(Qt.RichText)
        steps.setWordWrap(True)
        lay.addWidget(FitScroll(steps, 0.45), 1)
        b1 = secondary(QPushButton("① 建立專案"))
        b1.clicked.connect(lambda: open_target(GOOGLE_CONSOLE))
        b2 = secondary(QPushButton("② 啟用 API"))
        b2.clicked.connect(lambda: open_target(YT_API_LIBRARY))
        b3 = secondary(QPushButton("③ 登入畫面"))
        b3.clicked.connect(lambda: open_target(GOOGLE_AUTH_PLATFORM))
        button_row(lay, b1, b2, b3)
        self.cid = QLineEdit(str(S.get("youtube_client_id", "")))
        self.cid.setPlaceholderText("用戶端 ID（….apps.googleusercontent.com）")
        self.secret = QLineEdit(str(S.get("youtube_client_secret", "")))
        self.secret.setPlaceholderText("用戶端密碼（GOCSPX-…）")
        self.secret.setEchoMode(QLineEdit.Password)
        lay.addWidget(self.cid)
        lay.addWidget(self.secret)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setStyleSheet("font-size: 13px; color:#5A3A2E;")
        lay.addWidget(self.status)
        go = QPushButton("連結")
        go.clicked.connect(self.start)
        close = QPushButton("關閉")
        close.clicked.connect(self.reject)
        button_row(lay, go, close)
        pet.ytapi.linked.connect(self.on_linked)

    def start(self):
        cid, secret = self.cid.text().strip(), self.secret.text().strip()
        if not cid.endswith(".apps.googleusercontent.com"):
            self.status.setText("用戶端 ID 應該是 ….apps.googleusercontent.com 結尾，再複製一次看看")
            return False
        save_setting("youtube_client_id", cid)
        save_setting("youtube_client_secret", secret)
        self.pet.ytapi.start_login(cid, secret)
        self.status.setText("瀏覽器打開了，請選你的帳號並按「允許」…（如果看到「Google 尚未驗證」，按「繼續」）")
        return True

    def on_linked(self, ok, msg):
        try:
            self.status.setText(msg)
        except RuntimeError:
            pass


class YouTubePlaylistDialog(MovableCard):
    """從你自己的播放清單選一個當讀書歌單"""
    def __init__(self, pet, lists):
        super().__init__(None)
        self.pet = pet
        lay = dialog_frame(self, "選一個讀書歌單<br><span style='font-size:13px; font-weight:normal;'>"
                                 "開始專注時會幫你打開</span>", pet_icon_pixmap(pet), 400)
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 6, 0)
        v.setSpacing(6)
        if not lists:
            v.addWidget(QLabel("你的帳號裡還沒有播放清單"))
        self.buttons = []
        for pl in lists:
            b = secondary(QPushButton(f"{pl['title']}（{pl['count']} 部）"))
            b.clicked.connect(lambda _=False, x=pl: self.pick(x))
            v.addWidget(b)
            self.buttons.append(b)
        lay.addWidget(FitScroll(box, 0.5), 1)
        close = QPushButton("關閉")
        close.clicked.connect(self.reject)
        button_row(lay, close)

    def pick(self, pl):
        save_setting("youtube_focus_url", f"https://www.youtube.com/playlist?list={pl['id']}")
        self.pet.speak(f"讀書歌單設定好了：「{pl['title']}」 ♪", seconds=5)
        self.accept()


class YouTubeSearchDialog(MovableCard):
    """輸入關鍵字，直接打開 YouTube 搜尋結果"""
    def __init__(self, pet, music=False):
        super().__init__(None)
        self.music = music
        lay = dialog_frame(self, "搜尋 YouTube Music" if music else "搜尋 YouTube", pet_icon_pixmap(pet), 360)
        self.q = QLineEdit()
        self.q.setPlaceholderText("想看什麼？例如：lofi 讀書音樂")
        self.q.returnPressed.connect(self.go)
        lay.addWidget(self.q)
        go = QPushButton("搜尋")
        go.clicked.connect(self.go)
        button_row(lay, go)

    def go(self):
        text = self.q.text().strip()
        if not text:
            return False
        q = urllib.parse.quote(text)
        url = (f"https://music.youtube.com/search?q={q}" if self.music
               else f"https://www.youtube.com/results?search_query={q}")
        open_target(url)
        self.accept()
        return url


class MusicReportDialog(MovableCard):
    """最近常聽的音樂（只顯示，不存檔）"""
    def __init__(self, pet, data):
        super().__init__(None)
        lay = dialog_frame(self, "最近常聽的音樂 ♪<br><span style='font-size:13px; font-weight:normal;'>"
                                 "最近 4 週＋最近播放</span>", pet_icon_pixmap(pet), 420)
        esc = lambda t: (t or "").replace("&", "&amp;").replace("<", "&lt;")
        parts = []
        if data.get("artists"):
            parts.append("<b>最常聽的歌手</b><br>" + "<br>".join(f"{i + 1}. {esc(a)}" for i, a in enumerate(data["artists"])))
        if data.get("tracks"):
            parts.append("<b>最常聽的歌</b><br>" + "<br>".join(
                f"{i + 1}. {esc(t['title'])} <span style='color:#8A6A5E;'>— {esc(t['artist'])}</span>"
                for i, t in enumerate(data["tracks"]) if t))
        if data.get("recent"):
            parts.append("<b>最近播放</b><br>" + "<br>".join(
                f"・{esc(t['title'])} <span style='color:#8A6A5E;'>— {esc(t['artist'])}</span>"
                for t in data["recent"] if t))
        if not parts:
            parts.append("最近還沒有足夠的聽歌資料，多聽一點再來看吧！")
        fav = data.get("artists", [""])[0] if data.get("artists") else ""
        comment = {"gecko": f"大蛇丸：你最近很常聽 {esc(fav)} 耶，我的尾巴也跟著擺～",
                   "cat": f"小咪：{esc(fav)} 的歌讓小咪想踩踩～",
                   "tooth": f"齒：聽 {esc(fav)} 的時候也要記得喝水喔！"}.get(pet.character, "")
        if fav:
            parts.append(f"<span style='color:#5A3A2E;'>{comment}</span>")
        body = QLabel("<br><br>".join(parts))
        body.setTextFormat(Qt.RichText)
        body.setWordWrap(True)
        body.setStyleSheet("font-size: 14px;")
        lay.addWidget(FitScroll(body), 1)
        ok = QPushButton("好聽！")
        ok.clicked.connect(self.accept)
        button_row(lay, ok)


class QuestDialog(MovableCard):
    """冒險日誌：今天的 3 個任務、進度、晶石"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        pet.check_quests(announce=False)
        st = load_json(STATE_FILE, {})
        q = st.get("quests", {"ids": daily_quest_ids(), "done": []})
        today = datetime.date.today()
        lay = dialog_frame(self, f"冒險日誌<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"{today.month}/{today.day} 的任務・每完成一個得 {QUEST_REWARD} 晶石</span>",
                           pet_icon_pixmap(pet), 420)
        self.rows = []
        for qid in q["ids"]:
            title, desc, n = QUESTS[qid]
            cur = min(n, quest_progress(qid, st, today))
            done = qid in q["done"]
            bar = "".join("■" if i < cur else "□" for i in range(n))
            mark = "<span style='color:#2F6B5C;'>✔ 完成</span>" if done else f"{cur} / {n}"
            lab = QLabel(f"<b>◆ {title}</b>　<span style='color:#6A5A40;'>{desc.format(n=n)}</span><br>"
                         f"<span style='color:#B8923A; letter-spacing:1px;'>{bar}</span>　{mark}")
            lab.setTextFormat(Qt.RichText)
            lab.setStyleSheet("font-size: 14px;")
            lay.addWidget(lab)
            self.rows.append((qid, done))
        bonus = "bonus" in q["done"]
        b = QLabel(("✔ " if bonus else "☆ ") + f"三個都完成再加 {QUEST_BONUS} 晶石")
        b.setStyleSheet("font-size: 13px; color:#6A5A40;")
        lay.addWidget(b)
        row = QHBoxLayout()
        ic = QLabel()
        ic.setPixmap(gem_pixmap(28))
        row.addWidget(ic)
        self.gem_label = QLabel(f"<b>晶石 {gems()}</b>")
        self.gem_label.setTextFormat(Qt.RichText)
        self.gem_label.setStyleSheet("font-size: 16px;")
        row.addWidget(self.gem_label)
        row.addStretch()
        lay.addLayout(row)
        a = pet.adv
        lv, full, _ = bond_info(pet.affection())
        pics = QGridLayout()                             # 愛心和羈絆畫成像素愛心
        pics.setHorizontalSpacing(8)
        if S["hearts_enabled"]:
            pics.addWidget(QLabel("愛心"), 0, 0)
            self.life_pic = QLabel()
            self.life_pic.setPixmap(life_pixmap(a, 3))
            pics.addWidget(self.life_pic, 0, 1, Qt.AlignLeft)
        pics.addWidget(QLabel(f"羈絆 Lv.{lv}"), 1, 0)
        self.bond_pic = QLabel()
        self.bond_pic.setPixmap(bond_pixmap(pet.affection(), 2))
        self.bond_pic.setToolTip(f"親密度 {pet.affection()}：摸 {BOND_PER_HEART} 次一顆心，一排滿了升一級")
        pics.addWidget(self.bond_pic, 1, 1, Qt.AlignLeft)
        lay.addLayout(pics)
        title = seed_title(int(a["seeds"]))
        self.adv_label = QLabel(
            (f"愛心 <span style='color:#C8414B;'>{hearts_text(a)}</span>　體力 {a['stamina']} 段<br>" if S["hearts_enabled"] else "")
            + f"試煉徽章 {a['badges']} / {BADGES_PER_UPGRADE}　光芽 {a['seeds']} 顆" + (f"（{title}）" if title else "")
            + f"<br>料理圖鑑 {len([k for k in a['recipes'] if k in DISHES])} / {len(DISHES)} 道"
            + (f"　小鑰匙 {a.get('keys', 0)} / {KEYS_FOR_CHEST}" if S["weekly_chest"] else "")
            + (f"<br>今天的地圖 {len(pet.today_zones())} / {MAP_COLS * MAP_ROWS}" if S["map_enabled"] else ""))
        self.adv_label.setTextFormat(Qt.RichText)
        self.adv_label.setStyleSheet("font-size: 13px; color:#4E4632;")
        lay.addWidget(self.adv_label)
        shop = QPushButton("晶石商店")
        shop.clicked.connect(lambda: (self.accept(), show_dialog(ShopDialog(pet))))
        pot = QPushButton("料理鍋")
        pot.clicked.connect(lambda: (self.accept(), show_dialog(CookDialog(pet))))
        book = QPushButton("冒險圖鑑")
        book.clicked.connect(lambda: (self.accept(), show_dialog(CodexDialog(pet))))
        craft = QPushButton("合成台")
        craft.clicked.connect(lambda: (self.accept(), show_dialog(CraftDialog(pet))))
        mapb = QPushButton("桌面地圖")
        mapb.clicked.connect(lambda: (self.accept(), show_dialog(MapDialog(pet))))
        button_row(lay, book, craft, mapb)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        if S["achievements_enabled"]:
            ach = QPushButton("成就徽章")
            ach.clicked.connect(lambda: (self.accept(), show_dialog(AchvDialog(pet))))
            button_row(lay, shop, pot, ach, close)
        else:
            button_row(lay, shop, pot, close)


class ShopDialog(MovableCard):
    """晶石商店：用晶石換還沒拿到的配件、商店限定配件、對話框外框"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        lay = dialog_frame(self, f"晶石商店<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"配件 {SHOP_PRICE} 晶石・★ 商店限定 {SHOP_SPECIAL_PRICE} 晶石・對話框外框 {FRAME_PRICE} 晶石</span>",
                           gem_pixmap(64), 440)
        self.gem_label = QLabel()
        self.gem_label.setStyleSheet("font-size: 15px; font-weight: bold;")
        lay.addWidget(self.gem_label)
        self.box = QWidget()
        self.grid = QVBoxLayout(self.box)
        self.grid.setContentsMargins(0, 0, 6, 0)
        self.grid.setSpacing(6)
        lay.addWidget(FitScroll(self.box, 0.5), 1)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, close)
        self.buttons = {}
        self.refresh()

    def refresh(self):
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        have = gems()
        self.gem_label.setText(f"你有 {have} 晶石")
        self.buttons = {}
        items = self.pet.shop_items()
        if not items:
            self.grid.addWidget(QLabel("全部的配件都收集到了，好厲害！"))
        for aid in items:
            it = self.pet.acc_items[aid]
            price = self.pet.item_price(aid)
            row = QWidget()
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 0, 0, 0)
            ic = QLabel()
            ic.setPixmap(it["pm"].scaled(36, 36, Qt.KeepAspectRatio, Qt.FastTransformation))
            h.addWidget(ic)
            h.addWidget(QLabel(("★ " if it.get("shop") else "") + f"{it['name']}（{SLOT_NAMES.get(it['slot'], '')}）"), 1)
            b = QPushButton(f"{price} 晶石")
            b.setEnabled(have >= price)
            b.setStyleSheet("QPushButton { padding: 4px 12px; font-size: 13px; }")
            b.clicked.connect(lambda _=False, a=aid: self.buy(a))
            h.addWidget(b)
            self.grid.addWidget(row)
            self.buttons[aid] = b
        if adventure():
            head = QLabel("<b>對話框外框</b>（買了就換上，右鍵 → 設定 → 對話框外框 可以換回來）")
            head.setTextFormat(Qt.RichText)
            head.setWordWrap(True)
            self.grid.addWidget(head)
            owned = self.pet.frames()
            for fid, (name, price, bg, border, fg, _deco) in BUBBLE_FRAMES.items():
                if not price:
                    continue
                row = QWidget()
                h = QHBoxLayout(row)
                h.setContentsMargins(0, 0, 0, 0)
                sw = QLabel(" 你好！ ")
                sw.setStyleSheet(f"background: rgba{bg}; color: {fg}; border: 2px solid rgba{border};"
                                 " border-radius: 8px; padding: 3px 8px; font-size: 13px;")
                h.addWidget(sw)
                h.addWidget(QLabel(name), 1)
                if fid in owned:
                    b = QPushButton("使用中" if S.get("bubble_frame") == fid else "換上")
                    b.setEnabled(S.get("bubble_frame") != fid)
                    b.clicked.connect(lambda _=False, f=fid: (self.pet.set_frame(f), self.refresh()))
                else:
                    b = QPushButton(f"{price} 晶石")
                    b.setEnabled(have >= price)
                    b.clicked.connect(lambda _=False, f=fid: self.buy_frame(f))
                b.setStyleSheet("QPushButton { padding: 4px 12px; font-size: 13px; }")
                h.addWidget(b)
                self.grid.addWidget(row)
                self.buttons[f"frame:{fid}"] = b

    def buy(self, aid):
        ok = self.pet.buy_item(aid)
        self.refresh()
        return ok

    def buy_frame(self, fid):
        ok = self.pet.buy_frame(fid)
        self.refresh()
        return ok


class DailyWordsDialog(MovableCard):
    def __init__(self, pet, words, day=None):
        super().__init__(None)
        day = day or datetime.date.today()
        n = jlpt_day_index(day) + 1
        lay = dialog_frame(self, f"今天的日語單字<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"{day.month}/{day.day}　第 {n} 天</span>", pet_icon_pixmap(pet), 420)
        if words:
            for w in words:
                lay.addWidget(word_row(pet, w))
        else:
            body = QLabel("新的單字還在準備中，明天再來看看吧！")
            body.setWordWrap(True)
            lay.addWidget(body)
        ok = QPushButton("記住了！")
        ok.clicked.connect(self.accept)
        button_row(lay, ok)


class WeeklyReviewDialog(MovableCard):
    def __init__(self, pet, words, title="本週單字複習"):
        super().__init__(None)
        self.pet, self.words = pet, words
        lay = dialog_frame(self, f"{title}<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"這週學了 {len(words)} 個單字，複習完來做考卷吧！</span>", pet_icon_pixmap(pet), 460)
        rows = "".join(f"<tr><td style='padding:3px 12px 3px 0;'><b>{jp_html(w['word'], 17)}</b></td>"
                       f"<td style='padding:3px 12px 3px 0; color:#8A6A5E;'>{jp_html(w['reading'], 14)}</td>"
                       f"<td style='padding:3px 0;'>{w['meaning']}</td></tr>" for w in words)
        body = QLabel(f"<table>{rows}</table>" if words else "這週還沒有學到單字喔！")
        body.setTextFormat(Qt.RichText)
        lay.addWidget(FitScroll(body), 1)
        later = secondary(QPushButton("晚點再考"))
        later.clicked.connect(self.reject)
        go = QPushButton("開始考試")
        go.setEnabled(len(words) > 0)
        go.clicked.connect(self.start_quiz)
        button_row(lay, later, go)

    def start_quiz(self):
        self.accept()
        keep_open(QuizDialog(self.pet, self.words))


def make_quiz(words, bank, n):
    """從這週的單字出 n 題四選一：看單字選意思、看意思選單字、看單字選讀音"""
    qs = []
    pool = list(words)
    random.shuffle(pool)
    while len(qs) < n and pool:
        w = pool[len(qs) % len(pool)]
        kinds = ["meaning", "word"] + (["reading"] if w["reading"] != w["word"] else [])
        kind = kinds[len(qs) % len(kinds)] if len(qs) >= len(pool) else random.choice(kinds)
        field = {"meaning": "meaning", "word": "word", "reading": "reading"}[kind]
        others = [x[field] for x in bank if x[field] != w[field]]
        random.shuffle(others)
        opts = list(dict.fromkeys(others))[:3] + [w[field]]
        random.shuffle(opts)
        if kind == "meaning":
            q = f"「{jp_html(w['word'], 22)}」是什麼意思？"
        elif kind == "word":
            q = f"「{w['meaning']}」的日文是？"
        else:
            q = f"「{jp_html(w['word'], 22)}」怎麼念？"
        qs.append({"q": q, "opts": opts, "answer": w[field], "word": w, "jp": kind != "meaning"})
        if len(qs) >= len(pool) * len(kinds):
            break
    return qs[:n]


class QuizDialog(MovableCard):
    def __init__(self, pet, words, n=None, title="本週日語考卷", icon=None, record=True):
        super().__init__(None)
        self.pet, self.record = pet, record
        bank = jlpt_words() or words
        self.qs = make_quiz(words, bank, int(n or S["jlpt_quiz_questions"]))
        self.i, self.score, self.wrong = 0, 0, []
        self.lay = dialog_frame(self, title, icon or pet_icon_pixmap(pet), 440)
        self.progress = QLabel()
        self.progress.setStyleSheet("color:#8A6A5E;")
        self.lay.addWidget(self.progress)
        self.question = QLabel()
        self.question.setTextFormat(Qt.RichText)
        self.question.setWordWrap(True)
        self.question.setStyleSheet("font-size: 17px;")
        self.lay.addWidget(self.question)
        self.opt_btns = []
        for k in range(4):
            b = QPushButton()
            b.clicked.connect(lambda _=False, kk=k: self.choose(kk))
            self.opt_btns.append(b)
            self.lay.addWidget(b)
        self.feedback = QLabel()
        self.feedback.setTextFormat(Qt.RichText)
        self.feedback.setWordWrap(True)
        self.lay.addWidget(self.feedback)
        self.next_btn = QPushButton("下一題")
        self.next_btn.clicked.connect(self.next_q)
        button_row(self.lay, self.next_btn)
        self.show_q()

    def style_opt(self, b, state):
        base = "border-radius: 10px; padding: 8px 14px; font-size: 16px; font-weight: normal; text-align: left;"
        color = {"normal": "background:#F6EDE6; color:#4A2E26; border:2px solid #E2D2C6;",
                 "right": "background:#D9F2DF; color:#1E6A34; border:2px solid #3BAA5C;",
                 "wrong": "background:#FADADD; color:#9A2530; border:2px solid #D6303A;"}[state]
        fam = ",".join(f"'{f}'" for f in JP_FONTS)
        b.setStyleSheet(f"QPushButton {{ {base} {color} font-family: {fam}; }}")

    def show_q(self):
        q = self.qs[self.i]
        self.progress.setText(f"第 {self.i + 1} / {len(self.qs)} 題")
        self.question.setText(q["q"])
        for b, o in zip(self.opt_btns, q["opts"]):
            b.setText(o)
            b.setEnabled(True)
            b.setVisible(True)
            self.style_opt(b, "normal")
        for b in self.opt_btns[len(q["opts"]):]:
            b.setVisible(False)
        self.feedback.setText("")
        self.next_btn.setEnabled(False)
        self.next_btn.setText("下一題" if self.i + 1 < len(self.qs) else "看成績")

    def choose(self, k):
        q = self.qs[self.i]
        picked = q["opts"][k]
        for b, o in zip(self.opt_btns, q["opts"]):
            b.setEnabled(False)
            if o == q["answer"]:
                self.style_opt(b, "right")
        w = q["word"]
        mark_word(w, picked == q["answer"])                 # 錯題本：答錯加進去、答對慢慢拿掉
        if picked == q["answer"]:
            self.score += 1
            self.feedback.setText("<span style='color:#1E9A4A;'><b>答對了！</b></span>")
        else:
            self.style_opt(self.opt_btns[k], "wrong")
            self.wrong.append(w)
            self.feedback.setText(f"<span style='color:#D6303A;'><b>差一點！</b></span>　"
                                  f"{jp_html(w['word'], 15)}（{jp_html(w['reading'], 14)}）＝ {w['meaning']}")
        self.next_btn.setEnabled(True)

    def next_q(self):
        if self.i + 1 < len(self.qs):
            self.i += 1
            self.show_q()
        else:
            self.finish()

    def finish(self):
        if self.record:                                       # 錯題複習不算進考卷成績
            st = load_json(STATE_FILE, {})
            hist = st.get("quiz_history", [])
            hist.append({"date": datetime.date.today().isoformat(), "score": self.score, "total": len(self.qs)})
            st["quiz_history"] = hist[-52:]
            save_json(STATE_FILE, st)
        keep_open(QuizResultDialog(self.pet, self.score, len(self.qs), self.wrong))
        self.pet.set_state("happy", 2)
        self.accept()


class QuizResultDialog(MovableCard):
    def __init__(self, pet, score, total, wrong):
        super().__init__(None)
        pct = score / total if total else 0
        msg = "太厲害了，全部答對！" if score == total else ("很棒！再複習一下錯的就完美了" if pct >= 0.7 else "沒關係，多複習幾次一定記得住！")
        lay = dialog_frame(self, f"考卷成績：{score} / {total}<br><span style='font-size:14px; font-weight:normal;'>{msg}</span>",
                           pet_icon_pixmap(pet), 400)
        if wrong:
            seen, uniq = set(), []
            for w in wrong:
                if w["word"] not in seen:
                    seen.add(w["word"])
                    uniq.append(w)
            body = QLabel("<b>要再複習的單字：</b>" + "".join(word_block(w, 20) for w in uniq))
            body.setTextFormat(Qt.RichText)
            body.setWordWrap(True)
            lay.addWidget(FitScroll(body), 1)
        ok = QPushButton("完成")
        ok.clicked.connect(self.accept)
        button_row(lay, ok)


# ======================= 日語學習加強：念給我聽、錯題本、考卷成績、單字小抽考 =======================
WRONG_KEEP = 60                 # 錯題本最多記 60 個單字
SCORE_SHOW = 12                 # 成績圖表顯示最近 12 次
WORD_NOTE_HOURS = (14, 19)      # 單字小抽考便條：下午 2 點到 7 點之間
VOICE_HELP = ("電腦還沒有日文語音…\n到 Windows 設定 → 時間與語言 → 語音 → 新增語音，"
              "加「日本語」就可以念給你聽了")
SCORE_COLOR = "#7A5AC8"
_TTS = None


def jp_voice():
    """Windows 內建的日文語音（不連網）；電腦沒有日文語音就回傳 None"""
    global _TTS
    if _TTS is not None:
        return _TTS
    try:
        from PySide6.QtTextToSpeech import QTextToSpeech
    except ImportError:
        return None
    for eng in QTextToSpeech.availableEngines():
        if eng == "mock":
            continue
        try:
            t = QTextToSpeech(eng)
            locs = [loc for loc in t.availableLocales() if loc.language() == QLocale.Japanese]
        except Exception:
            continue
        if locs:
            t.setLocale(locs[0])
            _TTS = t
            return t
    return None


def speak_japanese(w):
    """念單字的讀音，再念例句"""
    tts = jp_voice()
    if tts is None:
        return False
    text = w.get("reading") or w.get("word", "")
    if w.get("example"):
        text += "。" + w["example"]
    tts.say(text)
    return True


def read_aloud(pet, w):
    if not speak_japanese(w):
        pet.speak(VOICE_HELP, 8)
        return False
    return True


def word_row(pet, w, note=""):
    """一個單字＋「念給我聽」按鈕"""
    box = QWidget()
    h = QHBoxLayout(box)
    h.setContentsMargins(0, 0, 0, 0)
    lb = QLabel(word_block(w) + (f"<span style='color:#A0524A; font-size:12px;'>{note}</span>" if note else ""))
    lb.setTextFormat(Qt.RichText)
    lb.setWordWrap(True)
    h.addWidget(lb, 1)
    if S["jp_voice"]:
        b = secondary(QPushButton("念給我聽"))
        b.setObjectName("voice")
        b.clicked.connect(lambda: read_aloud(pet, w))
        h.addWidget(b, 0, Qt.AlignTop)
    return box


def word_by_text(word, bank=None):
    bank = jlpt_words() if bank is None else bank
    return next((w for w in bank if w.get("word") == word), None)


def mark_word(w, right, day=None):
    """錯題本：答錯 +1、答對 -1（減到 0 就拿掉）；回傳現在錯了幾次"""
    st = load_json(STATE_FILE, {})
    book = st.setdefault("quiz_wrong", {})
    key = w.get("word", "")
    if right:
        if key not in book:
            return 0
        book[key]["n"] = int(book[key].get("n", 1)) - 1
        if book[key]["n"] <= 0:
            book.pop(key)
    else:
        e = book.setdefault(key, {"n": 0})
        e["n"] = int(e.get("n", 0)) + 1
        e["last"] = (day or datetime.date.today()).isoformat()
    if len(book) > WRONG_KEEP:                          # 太多就先拿掉錯最少、最久以前的
        for k in sorted(book, key=lambda k: (int(book[k].get("n", 0)), book[k].get("last", "")))[:len(book) - WRONG_KEEP]:
            book.pop(k)
    save_json(STATE_FILE, st)
    return int(book.get(key, {}).get("n", 0))


def wrong_words(limit=None):
    """錯題本的單字：錯越多次越前面，一樣多就最近錯的在前面"""
    book = load_json(STATE_FILE, {}).get("quiz_wrong", {})
    bank = jlpt_words()
    keys = sorted(book, key=lambda k: book[k].get("last", ""), reverse=True)
    keys.sort(key=lambda k: -int(book[k].get("n", 0)))
    out = [(w, int(book[k]["n"])) for k in keys for w in [word_by_text(k, bank)] if w]
    return out[:limit] if limit else out


def quiz_scores(limit=SCORE_SHOW):
    hist = [h for h in load_json(STATE_FILE, {}).get("quiz_history", []) if int(h.get("total", 0)) > 0]
    return hist[-limit:]


def score_summary(hist):
    if not hist:
        return "還沒有考卷成績：每週日的單字考卷做完就會記在這裡"
    pcts = [h["score"] / h["total"] for h in hist]
    last, best = hist[-1], max(hist, key=lambda h: h["score"] / h["total"])
    return (f"最近一次 {last['score']} / {last['total']} 題・最高 {best['score']} / {best['total']} 題・"
            f"平均答對 {round(100 * sum(pcts) / len(pcts))}%")


class ScoreChart(QWidget):
    """考卷答對率的長條圖（最近 12 次）：細長條、圓頭、滑鼠移上去看分數"""
    def __init__(self, hist):
        super().__init__()
        self.hist = list(hist)
        self.color = QColor(SCORE_COLOR)
        self.setMinimumSize(340, 150)
        self.setMouseTracking(True)

    def pcts(self):
        return [h["score"] / h["total"] for h in self.hist]

    def plot_rect(self):
        top = 26 + 14
        return QRectF(8, top, self.width() - 16, self.height() - top - 22)

    def bar_rects(self):
        pr = self.plot_rect()
        n = max(1, len(self.hist))
        col = pr.width() / max(n, 7)
        w = min(22.0, col * 0.5)
        return [QRectF(pr.x() + col * i + (col - w) / 2, pr.bottom() - pr.height() * v, w, pr.height() * v)
                for i, v in enumerate(self.pcts())]

    def column_at(self, x):
        for i, r in enumerate(self.bar_rects()):
            if r.left() - 8 <= x <= r.right() + 8:
                return i
        return None

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        ink, soft = QColor(theme()["text"]), QColor(theme()["text"])
        soft.setAlpha(150)
        f = p.font()
        f.setPixelSize(13)
        f.setBold(True)
        p.setFont(f)
        p.setPen(ink)
        p.drawText(QRectF(8, 0, self.width() - 16, 22), Qt.AlignLeft | Qt.AlignVCenter, "答對率（%）")
        pcts = self.pcts()
        if pcts:
            f.setBold(False)
            p.setFont(f)
            p.drawText(QRectF(8, 0, self.width() - 16, 22), Qt.AlignRight | Qt.AlignVCenter,
                       f"平均 {round(100 * sum(pcts) / len(pcts))}%")
        pr = self.plot_rect()
        grid = QColor(185, 174, 144)
        p.setPen(QPen(grid, 1, Qt.DotLine))                         # 100% 的淡淡虛線
        p.drawLine(QPointF(pr.left(), pr.top() + 0.5), QPointF(pr.right(), pr.top() + 0.5))
        p.setPen(QPen(grid, 1))
        p.drawLine(QPointF(pr.left(), pr.bottom() + 0.5), QPointF(pr.right(), pr.bottom() + 0.5))
        f.setPixelSize(11)
        p.setFont(f)
        rects = self.bar_rects()
        best = max(range(len(pcts)), key=lambda i: pcts[i]) if pcts else None
        for i, r in enumerate(rects):
            if r.height() > 0:
                rad = min(4.0, r.width() / 2, r.height())
                path = QPainterPath()
                path.moveTo(r.left(), r.bottom())
                path.lineTo(r.left(), r.top() + rad)
                path.quadTo(r.left(), r.top(), r.left() + rad, r.top())
                path.lineTo(r.right() - rad, r.top())
                path.quadTo(r.right(), r.top(), r.right(), r.top() + rad)
                path.lineTo(r.right(), r.bottom())
                path.closeSubpath()
                p.fillPath(path, self.color)
            last = i == len(rects) - 1
            if i == best or last:                                   # 只標最高和最近一次
                h = self.hist[i]
                p.setPen(ink)
                p.drawText(QRectF(r.center().x() - 30, r.top() - 15, 60, 14), Qt.AlignCenter, f"{h['score']}/{h['total']}")
            dd = datetime.date.fromisoformat(self.hist[i]["date"])
            fb = p.font()
            fb.setBold(last)
            p.setFont(fb)
            p.setPen(ink if last else soft)
            p.drawText(QRectF(r.center().x() - 22, pr.bottom() + 3, 44, 16), Qt.AlignCenter, f"{dd.month}/{dd.day}")
            fb.setBold(False)
            p.setFont(fb)
        p.end()

    def tip_text(self, i):
        h = self.hist[i]
        dd = datetime.date.fromisoformat(h["date"])
        return f"{dd.month}/{dd.day}（週{WEEKDAY_NAMES[dd.weekday()]}）考卷：{h['score']} / {h['total']} 題（{round(100 * h['score'] / h['total'])}%）"

    def mouseMoveEvent(self, e):
        i = self.column_at(e.position().x())
        if i is None:
            QToolTip.hideText()
            return
        QToolTip.showText(e.globalPosition().toPoint(), self.tip_text(i), self)


class ScoreDialog(MovableCard):
    """右鍵 → 日語單字 → 考卷成績：最近 12 次每週考卷的答對率"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        hist = quiz_scores()
        lay = dialog_frame(self, f"日語考卷成績<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"最近 {len(hist)} 次每週考卷</span>", pet_icon_pixmap(pet), 440)
        summary = QLabel(score_summary(hist))
        summary.setWordWrap(True)
        summary.setStyleSheet("font-size: 13px;")
        lay.addWidget(summary)
        self.chart = ScoreChart(hist) if hist else None
        if self.chart:
            lay.addWidget(self.chart)
        n = len(wrong_words())
        self.book_btn = secondary(QPushButton(f"錯題本（{n} 個單字）"))
        self.book_btn.setEnabled(n > 0)
        self.book_btn.clicked.connect(lambda: (self.accept(), show_dialog(WrongBookDialog(pet))))
        close = QPushButton("關閉")
        close.clicked.connect(self.reject)
        button_row(lay, self.book_btn, close)


class WrongBookDialog(MovableCard):
    """錯題本：考卷、試煉、小抽考答錯的單字；之後答對就慢慢消失"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        self.items = wrong_words(20)
        lay = dialog_frame(self, f"錯題本<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"答錯的單字會記在這裡，之後答對就會慢慢消失</span>", item_pm("note", 64), 460)
        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(0, 0, 6, 0)
        if self.items:
            for w, n in self.items:
                v.addWidget(word_row(pet, w, f"錯了 {n} 次"))
        else:
            empty = QLabel("錯題本是空的，全部都記住了！")
            empty.setWordWrap(True)
            v.addWidget(empty)
        lay.addWidget(FitScroll(body, 0.6), 1)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        self.quiz_btn = QPushButton(f"考錯題（{min(10, len(self.items))} 題）")
        self.quiz_btn.setEnabled(bool(self.items))
        self.quiz_btn.clicked.connect(self.start_quiz)
        button_row(lay, close, self.quiz_btn)

    def start_quiz(self):
        self.accept()
        words = [w for w, _ in self.items]
        return keep_open(QuizDialog(self.pet, words, n=min(10, len(words)), title="錯題複習", record=False))


class FlashCardDialog(MovableCard):
    """單字小抽考：先看單字想一想，再翻答案；忘了就加進錯題本"""
    def __init__(self, pet, w):
        super().__init__(None)
        self.pet, self.w = pet, w
        lay = dialog_frame(self, "單字小抽考<br><span style='font-size:13px; font-weight:normal;'>"
                                 "先想一想，再看答案</span>", item_pm("note", 64), 400)
        self.q = QLabel(f"<div style='text-align:center;'><b>{jp_html(w['word'], 34)}</b></div>")
        self.q.setTextFormat(Qt.RichText)
        lay.addWidget(self.q)
        self.ans = QLabel(word_block(w))
        self.ans.setTextFormat(Qt.RichText)
        self.ans.setWordWrap(True)
        self.ans.hide()
        lay.addWidget(self.ans)
        self.voice = secondary(QPushButton("念給我聽"))
        self.voice.clicked.connect(lambda: read_aloud(pet, w))
        self.voice.setVisible(bool(S["jp_voice"]))
        self.show_btn = QPushButton("看答案")
        self.show_btn.clicked.connect(self.reveal)
        self.forgot = secondary(QPushButton("忘了"))
        self.forgot.clicked.connect(lambda: self.answer(False))
        self.got = QPushButton("記得！")
        self.got.clicked.connect(lambda: self.answer(True))
        self.forgot.hide()
        self.got.hide()
        button_row(lay, self.voice, self.forgot, self.show_btn, self.got)

    def reveal(self):
        self.ans.show()
        self.show_btn.hide()
        self.forgot.show()
        self.got.show()

    def answer(self, right):
        mark_word(self.w, right)
        if right:
            if self.pet.state not in ("drag", "fall", "climb"):
                self.pet.set_state("happy", 1.5)
            self.pet.speak("記得！好厲害～", 3)
        else:
            self.pet.speak("沒關係，加進錯題本了，下次再考你", 4)
        self.accept()


# ======================= 冒險日誌（每日任務）＋晶石 =======================
QUESTS = {                        # id: (任務名稱, 說明, 目標)
    "water": ("補充水分", "喝 {n} 杯水", 4),
    "focus": ("專注修行", "完成 {n} 輪番茄鐘", 2),
    "pet":   ("夥伴的羈絆", "在頭上摸摸 {n} 次", 5),
    "words": ("學習旅人的語言", "打開今天的單字扭蛋", 1),
    "gift":  ("寶物獵人", "打開 {n} 個禮物盒", 1),
    "fish":  ("釣魚高手", "釣到 {n} 條河魚", 2),
    "cook":  ("營火廚師", "煮 {n} 道料理", 1),
    "map":   ("地圖繪製師", "在桌面地圖點亮 {n} 個地點", 6),
    "seed":  ("光芽搜索隊", "找到 {n} 顆迷路的光芽", 1),
    "music": ("旅途的歌", "聽 {n} 首歌（Spotify 換歌就算）", 3),
    "dress": ("換裝時間", "換 {n} 次衣服或配件", 1),
    "chest": ("開箱日", "打開 {n} 個收盤寶箱", 1),
    "game":  ("小遊戲時間", "玩 {n} 次小遊戲", 1),
    "eyes":  ("護眼時間", "看遠方讓眼睛休息 {n} 次", 2),
    "stand": ("起來走走", "坐一陣子後離開座位休息 {n} 次", 1),
    "feed":  ("點心時間", "餵 {n} 次點心", 1),
}
QUEST_NEEDS = {"fish": "fishing_enabled", "cook": "forage_enabled", "map": "map_enabled", "seed": "seeds_enabled",
               "music": "spotify_enabled", "chest": "stock_chest", "gift": "gift_enabled", "words": "jlpt_enabled",
               "water": "water_enabled", "game": "minigames_enabled",
               "eyes": "eye_minutes", "stand": "sit_minutes", "feed": "feed_enabled"}
QUEST_REWARD, QUEST_BONUS, SHOP_PRICE = 10, 10, 30
# v1.50 冒險者等級：做這些事會拿到經驗值，升級時頭上放一段原創的小煙火
ADV_XP = {"quest": 15, "cook": 8, "fish": 6, "mount": 20, "seed": 5}
ADV_XP_NAMES = {"quest": "完成任務", "cook": "煮料理", "fish": "釣到魚", "mount": "收服坐騎", "seed": "找到光芽"}
ADV_LEVEL_STEP = 30                # Lv.1 → 2 要 30 經驗，之後每一級多 30（Lv.2 → 3 要 60…）
ADV_TITLES = [(1, "見習旅人"), (3, "森林散步家"), (5, "營火老手"), (8, "地圖收藏家"), (12, "傳說的冒險者")]
# v1.50 料理星等：同一道料理煮 3 次升一星（最多 3 星），每一星料理效果多 25% 的時間
DISH_STAR_EVERY, DISH_STAR_MAX, DISH_STAR_BONUS = 3, 3, 0.25
# v1.50 猜拳連勝：連贏 3 次送一枚猜拳小徽章（算一枚試煉徽章）
RPS_STREAK_BADGE = 3
# v1.51 冒險者等級獎勵：每升 5 級送一個原創的限定配件（商店買不到）
ADV_LEVEL_REWARDS = {5: "traveler_star", 10: "laurel_wreath", 15: "golden_compass"}
# v1.51 坐騎散步足跡：騎著坐騎走路時每隔幾秒在桌面地圖上留一個腳印，一天最多留幾個
PRINT_EVERY_SECS, PRINT_MAX = 3, 120
# v1.52 金框料理多恢復幾格（半顆心一格）；冒險者等級 Lv.20 以後每升 5 級送晶石＋大煙火
GOLD_DISH_HEAL = 2
ADV_BIG_LEVEL, ADV_BIG_EVERY, ADV_BIG_GEMS = 20, 5, 30
# v1.52 坐騎打呼合唱：騎著會打呼的坐騎停下來時，寵物偶爾也跟著打個小哈欠（幾秒內最多一次、機率多少）
SNORE_MOUNTS = {"snore_turtle"}
CHORUS_COOLDOWN, CHORUS_CHANCE, CHORUS_SECS = 90, 0.35, 2.5
# v1.53 騎乘時撿到的東西：海邊尋寶（水上坐騎 → 小貝殼）、紙鶴信差（大紙鶴 → 小紙條）
#   setting：設定檔開關、per_day：一天最多幾個、gems：點一下得幾顆晶石、chance：每分鐘出現的機率
RIDE_FINDS = {"shell": {"setting": "beach_finds", "per_day": 3, "gems": 2, "chance": 0.22, "name": "小貝殼"},
              "letter": {"setting": "crane_letters", "per_day": 2, "gems": 1, "chance": 0.25, "name": "小紙條"},
              "lotus": {"setting": "lotus_seeds", "per_day": 2, "gems": 0, "chance": 0.25, "name": "蓮蓬"}}   # v1.58 得到食材「蓮子」
LETTER_MOUNTS = {"paper_crane"}
RIDE_FIND_LIFE = 90                 # 撿到的東西在桌面上停幾秒，沒點就漂走／飛走
LETTER_TIPS = ["記得站起來伸伸懶腰喔！", "喝一口水吧～", "看看遠方，讓眼睛休息 20 秒", "今天也辛苦了，慢慢來就好",
               "論文寫一段也是進步！", "深呼吸三次，肩膀放鬆～", "記得吃飯，不要餓著肚子做事", "把桌面整理一下，心情也會清爽"]
# v1.53 足跡一週回顧：最多留幾天的足跡
PRINT_DAYS = 7
GOOSE_WATER_CUT = 9 / 64            # 大白鵝的圖最下面 9 格是水，跳出水面時不畫
PHOTO_DIR_OVERRIDE = ""             # v1.53 坐騎合照存在哪裡（空的 → 圖片資料夾／大蛇丸合照；測試會改成暫存資料夾）
# v1.54 合照相簿的背景、拍照模式
PHOTO_BGS = {"paper": "奶油相紙", "meadow": "草原", "beach": "海邊", "stars": "星空"}
# v1.54 貝殼收藏冊：海邊尋寶撿到的小貝殼有幾種原創花色（weight：漂來的機率比重）
SHELL_KINDS = {"pink": {"name": "粉紅扇貝", "fill": (250, 196, 206), "line": (200, 110, 130), "weight": 5},
               "cream": {"name": "奶油螺紋貝", "fill": (250, 232, 190), "line": (190, 150, 90), "weight": 4},
               "mint": {"name": "薄荷小扇貝", "fill": (190, 236, 214), "line": (90, 160, 130), "weight": 3},
               "pearl": {"name": "珍珠白扇貝", "fill": (246, 246, 255), "line": (150, 150, 190), "weight": 1}}
# v1.54 小火車整點報時：騎著蒸汽小火車頭時，每個整點冒一團蒸汽報時（晚上 23 點到早上 7 點不吵你）
CHIME_MOUNTS = {"steam_train"}
CHIME_QUIET = (23, 8)               # 這段時間（含頭不含尾）不報時
CHIME_WINDOW = 10                   # 整點過後幾分鐘內還沒報就補報（每分鐘檢查一次，避免剛好錯過）
STEAM_SECS = 3.0
# v1.55 車站章集點：每天第一次騎小火車頭蓋一個章，集滿幾個送多少晶石
STAMP_MOUNTS = {"steam_train"}
NIGHTLIGHT_MOUNTS = {"glow_jelly"}   # v1.56 水母夜燈：天黑後會變亮的坐騎
LOTUS_RAIN_MOUNTS = {"lotus_boat"}   # v1.57 荷葉小舟下雨天：下雨時葉子上的小水珠變多
# v1.57 週末模式：週六日比較常做的懶散動作、做的機率、走路的機率打幾折
WEEKEND_LAZY_ACTS = ("nap", "lounge", "doze", "zone", "chair", "read", "tea")
WEEKEND_LAZY_CHANCE, WEEKEND_WALK = 0.2, 0.6
FOCUS_STREAK_MIN = 2                 # v1.57 專注連續幾天以上才在頭上顯示小火焰
# v1.57 泡泡飄過：一天最多幾顆、點破得幾顆晶石、每分鐘出現的機率、從下面飄到上面要幾秒
BUBBLE_PER_DAY, BUBBLE_GEMS, BUBBLE_CHANCE, BUBBLE_RISE_SECS = 3, 1, 0.06, 14
# v1.58 稀有泡泡：飄出來的泡泡有幾成機率是金色的、點破得幾顆晶石、一天最多幾顆
RARE_BUBBLE_CHANCE, RARE_BUBBLE_GEMS, RARE_BUBBLE_PER_DAY = 0.12, 3, 1
# v1.58 專注火焰變色：連續幾天以上變什麼顏色（由大到小）
STREAK_COLORS = [(30, "gold"), (7, "blue")]
LOTUS_SEED_MOUNTS = {"lotus_boat"}   # v1.58 荷葉採蓮子：會漂來蓮蓬的坐騎
ALPACA_WARM_MOUNTS, ALPACA_WARM_TEMP = {"curly_alpaca"}, 15.0   # v1.58 羊駝毛毯暖呼呼：幾度以下蓋毛毯
STAMP_GOAL, STAMP_GEMS = 7, 10
STATION_NAMES = ["晨霧站", "麥田站", "風車站", "小溪站", "楓葉站", "星砂站", "終點山丘站"]
# v1.55 常客徽章：連續幾天去過桌面地圖上同一個地點，送一枚徽章和晶石
REGULAR_DAYS, REGULAR_GEMS = 7, 5
# v1.55 貝殼收藏冊集齊 4 種花色送的配件
SHELL_PRIZE = "four_shell_necklace"
# v1.56 紙鶴回信收藏、常客徽章進階：集滿幾個送什麼配件
LETTER_GOAL, LETTER_PRIZE = 10, "letter_paper"
SPOT_GOAL, SPOT_PRIZE = 5, "old_spot_pin"
# v1.55 紙條回信：摺一隻小紙鶴飛走的動畫要播幾秒
REPLY_SECS = 3.2
# v1.53 倒數日加油：當天撒幾秒彩帶；剩下幾成的時候提醒最後衝刺
CONFETTI_SECS, SPRINT_LEFT = 10, 0.1


def adv_level(xp):
    """經驗值 → (等級, 這一級已經有幾點, 升下一級要幾點)"""
    xp, lv = max(0, int(xp)), 1
    while xp >= ADV_LEVEL_STEP * lv:
        xp -= ADV_LEVEL_STEP * lv
        lv += 1
    return lv, xp, ADV_LEVEL_STEP * lv


def adv_title(lv):
    title = ADV_TITLES[0][1]
    for need, name in ADV_TITLES:
        if lv >= need:
            title = name
    return title


def dish_stars(count):
    return max(0, min(DISH_STAR_MAX, int(count) // DISH_STAR_EVERY))
SHOP_SPECIAL_PRICE, FRAME_PRICE = 50, 40


def quest_available(qid, day):
    """關掉的功能不出那個任務；台股寶箱只有平日才有"""
    need = QUEST_NEEDS.get(qid)
    if need and not S.get(need, True):
        return False
    if qid == "chest" and day.weekday() >= 5:
        return False
    return qid in QUESTS


def daily_quest_ids(day=None):
    """每天固定抽 3 個任務（同一天不管重開幾次都一樣）"""
    day = day or datetime.date.today()
    pool = [q for q in sorted(QUESTS) if quest_available(q, day)]
    return random.Random(day.toordinal()).sample(pool, min(3, len(pool)))


def bump_daily(key, n=1):
    """今天的小計數（摸頭、開禮物），過了一天自動歸零"""
    st = load_json(STATE_FILE, {})
    today = datetime.date.today().isoformat()
    dd = st.get("daily", {})
    if dd.get("date") != today:
        archive_old_day(st)                             # 昨天的數字先收進寵物日記
        dd = {"date": today}
    dd[key] = dd.get(key, 0) + n
    st["daily"] = dd
    save_json(STATE_FILE, st)


def quest_progress(qid, st=None, day=None):
    st = st if st is not None else load_json(STATE_FILE, {})
    today = (day or datetime.date.today()).isoformat()
    dd = st.get("daily", {}) if st.get("daily", {}).get("date") == today else {}
    if qid == "water":
        w = st.get("water", {})
        return w.get("cups", 0) if w.get("date") == today else 0
    if qid == "focus":
        return focus_rec(st, today)["rounds"]
    if qid == "words":
        return 1 if st.get("jlpt_shown") == today else 0
    return dd.get(qid, 0)


def gems():
    return int(load_json(STATE_FILE, {}).get("gems", 0))


# ======================= 冒險第二彈：愛心、體力、料理、試煉、光芽、營火 =======================
# 機制參考三款遊戲的「玩法類型」（愛心容器、體力圈、摔落傷害、料理組合、每日試煉、收集品、營火、倒轉時間），
# 名稱、圖案、配色全部原創；不用任何角色、道具名稱、紋章或音效。
ADV_DEFAULT = {"hp": 6, "hearts": 3, "stamina": 0, "extra": 0, "badges": 0, "trial_date": "",
               "seeds": 0, "bag": {}, "dishes": {}, "recipes": [], "buffs": {},
               # 冒險第三彈：圖鑑（第一次拿到的日期）、鑰匙與大寶箱、釣魚、地圖、角笛
               "codex": {}, "keys": 0, "keys_total": 0, "key_days": {}, "chest_week": "", "chests": 0,
               "fish": 0, "badges_total": 0, "map": {}, "tune_day": "", "fortune_day": "",
               # 冒險第五彈：成就徽章、小遊戲
               "achv": {}, "games": {}, "games_played": 0, "game_gems": {}, "maps_done": 0, "fortunes": 0,
               # v1.50 冒險者等級、料理星等
               "xp": 0, "dish_made": {}}
MAX_HEARTS, MAX_STAMINA, BADGES_PER_UPGRADE = 10, 5, 4
GLIDE_SECONDS = 7.0                       # 體力 0 段時可以滑翔幾秒，每升一段 +30%
POT_MAX = 5                               # 一次最多放 5 個食材
INGREDIENTS = {"mushroom": "林間蘑菇", "berry": "紅莓", "herb": "香草", "fish": "河魚",
               "honey": "蜂蜜", "potato": "地瓜", "cricket": "蟋蟀",
               "mango": "芒果", "pineapple": "鳳梨", "pearl": "珍珠", "lotus_seed": "蓮子"}
ING_WEIGHT = {"mushroom": 3, "berry": 3, "herb": 3, "fish": 2, "honey": 2, "potato": 3, "cricket": 2,
              "mango": 2, "pineapple": 2, "pearl": 2,
              "lotus_seed": 0}                   # v1.58 蓮子只有騎荷葉小舟採得到（禮物盒、散步不會掉）
ING_SEASON = {"mango": (5, 6, 7, 8, 9)}          # 芒果是夏天的水果：夏天很常撿到，其他季節很少
BUFFS = {"speed": "腳步輕快", "warm": "暖呼呼", "glow": "閃閃發光", "stamina": "精力充沛"}
BUFF_DESC = {"speed": "走路變快", "warm": "不怕冷", "glow": "全身亮晶晶", "stamina": "滑翔體力少用一半"}
DISHES = {        # id: (名稱, 每個食材補幾個半顆心, 效果, 每個食材幾分鐘)
    "skewer":        ("蘑菇串燒", 2, None, 0),
    "roast_fish":    ("烤河魚", 2, None, 0),
    "roast_potato":  ("烤地瓜", 2, None, 0),
    "roast_berry":   ("烤紅莓", 1, None, 0),
    "honey_candy":   ("蜂蜜糖", 2, None, 0),
    "herb_tea":      ("香草茶", 1, "warm", 3),
    "herb_fish":     ("香草烤魚", 2, "speed", 5),
    "soup":          ("香草蘑菇湯", 2, "warm", 5),
    "honey_potato":  ("蜜地瓜", 2, "stamina", 5),
    "berry_honey":   ("蜂蜜燉莓果", 1, "glow", 5),
    "roast_cricket": ("烤蟋蟀", 1, None, 0),
    "big_pot":       ("冒險家大鍋菜", 0, "hearty", 0),
    "mango_slice":   ("芒果切片", 2, None, 0),
    "roast_pineapple": ("烤鳳梨", 2, None, 0),
    "brown_pearl":   ("黑糖珍珠", 1, None, 0),
    "pineapple_cake": ("鳳梨酥", 2, "stamina", 5),
    "mango_ice":     ("芒果冰", 2, "speed", 5),
    "pearl_tea":     ("珍珠香草茶", 1, "warm", 4),
    "fruit_plate":   ("熱帶水果盤", 2, "glow", 5),
    "mixed":         ("什錦料理", 2, None, 0),
    "dubious":       ("黑漆漆的料理", 0, None, 0),
    "dubious_green": ("綠油油的料理", 0, None, 0),
    "dubious_purple": ("紫嘟嘟的料理", 0, None, 0),
    "dubious_gold":  ("黃澄澄的料理", 0, None, 0),
    "lotus_soup":    ("蓮子湯", 2, "warm", 4),            # v1.58 荷葉採蓮子
}
FAILED_DISHES = {"dubious", "dubious_green", "dubious_purple", "dubious_gold"}
FAVORITE_DISH = {"gecko": {"roast_cricket"}, "cat": {"roast_fish", "herb_fish"}, "tooth": {"herb_tea"}}
SWEET_DISH = {"honey_candy", "berry_honey", "honey_potato", "brown_pearl", "pineapple_cake", "mango_ice", "pearl_tea"}
SEED_TITLES = [(1, "光芽見習生"), (10, "尋寶新手"), (30, "光芽收集家"), (60, "森林的好朋友"), (100, "傳說的尋寶者")]
_ITEM_PM = {}


def item_pm(name, size=None):
    """sprites/items 裡的小圖（食材、料理、營火…），放大時保持像素感"""
    key = (name, size)
    if key not in _ITEM_PM:
        pm = QPixmap(str(CHEST_DIR / f"{name}.png"))
        if size and not pm.isNull():
            pm = pm.scaled(size, size, Qt.KeepAspectRatio, Qt.FastTransformation)
        _ITEM_PM[key] = pm
    return _ITEM_PM[key]


def adv_state(st=None):
    st = st if st is not None else load_json(STATE_FILE, {})
    a = json.loads(json.dumps(ADV_DEFAULT))
    a.update(st.get("adv", {}))
    return a


def cook(ings):
    """把食材下鍋 → 料理 id。順序不重要；蟲子和一般食物混在一起會失敗，顏色看混了什麼"""
    ings = [i for i in ings if i in INGREDIENTS]
    if not ings:
        return None
    kinds = set(ings)
    if "cricket" in kinds:
        if kinds == {"cricket"}:
            return "roast_cricket"
        if "herb" in kinds:
            return "dubious_green"                    # 混到香草：綠油油
        if kinds & {"mango", "pineapple", "honey"}:
            return "dubious_gold"                     # 混到水果或蜂蜜：黃澄澄
        if "berry" in kinds:
            return "dubious_purple"                   # 混到紅莓：紫嘟嘟
        return "dubious"
    if len(kinds) >= 4:
        return "big_pot"
    for need, dish in (({"fish", "herb"}, "herb_fish"), ({"mushroom", "herb"}, "soup"),
                       ({"potato", "honey"}, "honey_potato"), ({"berry", "honey"}, "berry_honey"),
                       ({"pineapple", "honey"}, "pineapple_cake"), ({"mango", "honey"}, "mango_ice"),
                       ({"pearl", "herb"}, "pearl_tea"), ({"mango", "pineapple"}, "fruit_plate")):
        if need <= kinds:
            return dish
    if len(kinds) == 1:
        return {"mushroom": "skewer", "fish": "roast_fish", "potato": "roast_potato", "berry": "roast_berry",
                "honey": "honey_candy", "herb": "herb_tea", "mango": "mango_slice",
                "pineapple": "roast_pineapple", "pearl": "brown_pearl", "lotus_seed": "lotus_soup"}[ings[0]]
    return "mixed"


def hearts_text(a):
    full, half = divmod(int(a["hp"]), 2)
    empty = int(a["hearts"]) - full - half
    return "♥" * full + ("♡" if half else "") + "·" * max(0, empty) + (" ＋" + "♥" * (int(a["extra"]) // 2) if a["extra"] else "")


def heart_pixmap(size=32):
    """像素愛心圖示（升級時舉起來）"""
    rows = ["0110110", "1111111", "1111111", "0111110", "0011100", "0001000"]
    img = QImage(9, 8, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == "1":
                img.setPixelColor(c + 1, r + 1, QColor(222, 58, 70))
    for x, y in ((2, 2), (3, 2)):
        img.setPixelColor(x, y, QColor(255, 220, 220))
    return QPixmap.fromImage(img).scaled(size, size, Qt.KeepAspectRatio, Qt.FastTransformation)


def stamina_pixmap(size=32):
    """體力圈圖示"""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    w = size * 0.16
    p.setPen(QPen(QColor(40, 34, 28, 200), w))
    p.drawEllipse(QRectF(w, w, size - 2 * w, size - 2 * w))
    p.setPen(QPen(QColor(240, 204, 92), w * 0.7, Qt.SolidLine, Qt.FlatCap))
    p.drawArc(QRectF(w, w, size - 2 * w, size - 2 * w), 90 * 16, -300 * 16)
    p.end()
    return pm


def seed_title(n):
    t = ""
    for k, name in SEED_TITLES:
        if n >= k:
            t = name
    return t


class GlowSeed(QWidget):
    """迷路的光芽：在桌面邊邊一閃一閃，點一下收集；4 分鐘沒點就消失"""
    LIFE = 4 * 60 * FPS

    def __init__(self, pet, pos=None):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.pet = pet
        self.sz = 16 * max(2, round(SIZE / 40))
        self.setFixedSize(self.sz, self.sz)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("咦？這裡有東西在發光…")
        self.t, self.popped = 0, 0
        geo = pet.screen_geo()
        if pos is None:
            spots = [(random.randint(geo.left(), geo.right() - self.sz), geo.bottom() - self.sz + 1),   # 地上
                     (geo.left() + 4, random.randint(geo.top() + 40, geo.bottom() - self.sz)),          # 左邊
                     (geo.right() - self.sz - 4, random.randint(geo.top() + 40, geo.bottom() - self.sz)),  # 右邊
                     (random.choice([geo.left() + 4, geo.right() - self.sz - 4]), geo.top() + 4)]        # 角落
            far = [s for s in spots if abs(s[0] - pet.x()) > SIZE * 2] or spots
            pos = random.choice(far)
        self.move(int(pos[0]), int(pos[1]))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)

    def tick(self):
        self.t += 1
        if self.popped:
            self.popped += 1
            if self.popped > 18:
                self.remove()
                return
        elif self.t > self.LIFE:
            self.remove()
            return
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        k = 1.0 - (self.popped / 18 if self.popped else 0)
        fade = min(1.0, (self.LIFE - self.t) / (FPS * 3)) if not self.popped else 1.0
        p.setOpacity(max(0.0, min(1.0, k * fade)))
        if not self.popped:
            pm = item_pm(f"sprout_{(self.t // 12) % 2}", self.sz)
            if not pm.isNull():
                p.drawPixmap(0, int(-math.sin(self.t * 0.08) * self.sz * 0.04), pm)
        p.setPen(QPen(QColor(255, 236, 140), max(1, self.sz // 16)))
        for i in range(3):                                           # 小星光
            ph = (self.t * 0.05 + i * 2.1)
            r = self.sz * (0.2 + 0.25 * self.popped / 18 if self.popped else 0.32)
            x = self.sz / 2 + math.cos(ph) * r
            y = self.sz * 0.35 + math.sin(ph) * r * 0.6
            s = self.sz * 0.05 * (1 + (self.t // 6 + i) % 2)
            p.drawLine(QPointF(x - s, y), QPointF(x + s, y))
            p.drawLine(QPointF(x, y - s), QPointF(x, y + s))
        p.end()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or self.popped:
            return
        self.popped = 1
        self.pet.collect_seed()

    def remove(self):
        self.timer.stop()
        if self.pet.seed is self:
            self.pet.seed = None
        self.close()
        self.deleteLater()


class Campfire(QWidget):
    """晚上睡覺時旁邊的營火：火焰跳動＋暖暖的光，點一下可以煮東西"""
    def __init__(self, pet):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.pet = pet
        self.cs = 32 * max(2, min(3, round(SIZE / 64) + 1))
        self.setFixedSize(self.cs, self.cs)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("營火（點一下在火邊煮東西）")
        self.t = 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)
        self.place()

    def place(self):
        geo = self.pet.screen_geo()
        right = self.pet.x() + SIZE + self.cs < geo.right()
        x = self.pet.x() + SIZE - self.cs // 6 if right else self.pet.x() - self.cs + self.cs // 6
        self.move(int(x), geo.bottom() - self.cs + 1)

    def tick(self):
        self.t += 1
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        glow = QRadialGradient(QPointF(self.cs / 2, self.cs * 0.7), self.cs * 0.5)
        a = 70 + int(20 * math.sin(self.t * 0.15))
        glow.setColorAt(0, QColor(255, 180, 80, a))
        glow.setColorAt(1, QColor(255, 140, 40, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(self.cs / 2, self.cs * 0.7), self.cs * 0.5, self.cs * 0.42)
        pm = item_pm(f"campfire_{(self.t // 5) % 4}", self.cs)
        if not pm.isNull():
            p.drawPixmap(0, 0, pm)
        p.setBrush(QColor(255, 200, 90, 200))
        for i in range(3):                                          # 往上飄的火星
            ph = (self.t + i * 23) % 70
            p.drawEllipse(QPointF(self.cs * (0.4 + 0.1 * i) + math.sin(ph * 0.2) * 3, self.cs * 0.35 - ph * self.cs / 120),
                          self.cs / 40 + 0.5, self.cs / 40 + 0.5)
        p.end()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            show_dialog(CookDialog(self.pet))

    def remove(self):
        self.timer.stop()
        self.close()
        self.deleteLater()


def gold_frame_pm(pm, size):
    """v1.51 料理滿 3 星：圖示外面多一圈金色的框（四個角有小亮點）"""
    out = QPixmap(size, size)
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(214, 160, 40), max(2.0, size / 14)))
    p.setBrush(QColor(255, 240, 180, 120))
    m = size * 0.06
    p.drawRoundedRect(QRectF(m, m, size - 2 * m, size - 2 * m), size * 0.18, size * 0.18)
    inner = pm.scaled(int(size * 0.78), int(size * 0.78), Qt.KeepAspectRatio, Qt.FastTransformation)
    p.drawPixmap((size - inner.width()) // 2, (size - inner.height()) // 2, inner)
    p.setPen(QColor(255, 250, 220))
    for x, y in ((m * 2, m * 2), (size - m * 2, m * 2), (m * 2, size - m * 2), (size - m * 2, size - m * 2)):
        p.drawPoint(QPointF(x, y))
    p.end()
    return out


class CookDialog(MovableCard):
    """料理鍋：從食材袋挑最多 5 個下鍋 → 煮出料理 → 馬上吃或收進料理袋；還有料理圖鑑"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        self.pot = []
        self.result = None
        lay = dialog_frame(self, "料理鍋<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"挑 1～{POT_MAX} 個食材下鍋，試試看會煮出什麼</span>", item_pm("cookpot_0", 64), 440)
        self.scroll = FitScroll(QWidget(), 0.62)
        lay.addWidget(self.scroll, 1)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, close)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._anim)
        self.anim_t = 0
        self.refresh()

    def _icon_btn(self, pm, text, slot, enabled=True):
        b = QPushButton(text)
        b.setIcon(QIcon(pm))
        b.setIconSize(QSize(28, 28))
        b.setEnabled(enabled)
        b.setStyleSheet("QPushButton { padding: 4px 10px; font-size: 13px; }")
        b.clicked.connect(slot)
        return b

    def refresh(self):
        """每次都換一張新的內容（舊的整張丟掉），版面才不會被擠壞"""
        pos = self.scroll.verticalScrollBar().value()
        self.box = QWidget()
        self.box.setObjectName("cookbox")
        self.box.setStyleSheet("QWidget#cookbox { background: transparent; }")
        self.v = QVBoxLayout(self.box)
        self.v.setContentsMargins(0, 0, 6, 0)
        self.v.setSpacing(6)
        a = self.pet.adv
        bag = a["bag"]
        self.ing_btns = {}
        self.v.addWidget(QLabel("<b>食材袋</b>"))
        grid = QGridLayout()
        left = {k: bag.get(k, 0) - self.pot.count(k) for k in INGREDIENTS}
        for n, (k, name) in enumerate(INGREDIENTS.items()):
            b = self._icon_btn(item_pm(f"ing_{k}", 28), f"{name} ×{left[k]}", lambda _=False, kk=k: self.add(kk),
                               left[k] > 0 and len(self.pot) < POT_MAX and self.result is None)
            self.ing_btns[k] = b
            grid.addWidget(b, n // 2, n % 2)
        self.v.addLayout(grid)
        if not any(bag.values()):
            tip = QLabel("食材袋是空的。散步時會撿到食材，收集光芽也有機會拿到喔！")
            tip.setWordWrap(True)
            tip.setStyleSheet("color:#6A5A40; font-size: 13px;")
            self.v.addWidget(tip)
        row = QHBoxLayout()
        self.pot_label = QLabel()
        self.pot_label.setPixmap(item_pm(f"cookpot_{(self.anim_t // 4) % 2}", 56))
        row.addWidget(self.pot_label)
        names = "、".join(INGREDIENTS[k] for k in self.pot) or "（還沒放東西）"
        lab = QLabel(f"鍋子裡：{names}")
        lab.setWordWrap(True)
        row.addWidget(lab, 1)
        self.v.addLayout(row)
        if self.result:
            dish = self.result
            name, heal, eff, mins = DISHES[dish]
            r = QHBoxLayout()
            ic = QLabel()
            ic.setPixmap(self.dish_pm(dish, 48))
            r.addWidget(ic)
            r.addWidget(QLabel(f"<b>煮好了：「{name}」</b><br><span style='color:#6A5A40;'>{self.pet.dish_effect_text(dish)}</span>"), 1)
            self.v.addLayout(r)
            eat = QPushButton(f"給{char_name(self.pet.character)}吃")
            eat.clicked.connect(lambda: self.eat(dish))
            keep = secondary(QPushButton("先收進料理袋"))
            keep.clicked.connect(self.keep)
            button_row(self.v, eat, keep)
        else:
            self.cook_btn = QPushButton("開始料理！")
            self.cook_btn.setEnabled(bool(self.pot) and not self.timer.isActive())
            self.cook_btn.clicked.connect(self.start_cook)
            empty = secondary(QPushButton("把食材拿出來"))
            empty.setEnabled(bool(self.pot) and not self.timer.isActive())
            empty.clicked.connect(self.clear_pot)
            button_row(self.v, self.cook_btn, empty)
        dishes = {k: v for k, v in a["dishes"].items() if v and k in DISHES}
        if dishes:
            self.v.addWidget(QLabel("<b>料理袋</b>"))
            for k, n in dishes.items():
                self.v.addWidget(self._icon_btn(self.dish_pm(k, 28), f"吃「{DISHES[k][0]}」（還有 {len(n)} 份）",
                                                lambda _=False, kk=k: self.eat(kk, from_bag=True)))
        found = [k for k in DISHES if k in a["recipes"]]
        book = QLabel(f"<b>料理圖鑑</b>　已發現 {len(found)} / {len(DISHES)} 道<br>"
                      + "<span style='color:#6A5A40; font-size:13px;'>"
                      + "、\u200b".join(DISHES[k][0] if k in found else "？？？" for k in DISHES) + "</span>")   # 讓長長一串可以換行
        book.setWordWrap(True)
        self.v.addWidget(book)
        self.scroll.setWidget(self.box)                # 舊的內容由 QScrollArea 自己刪掉
        self.scroll.viewport().setAutoFillBackground(False)
        self.scroll.updateGeometry()
        self.scroll.verticalScrollBar().setValue(pos)

    def dish_pm(self, dish, size):
        """料理圖示；滿 3 星的料理加金色外框（self.gold 記下來，測試看得到）"""
        pm = item_pm(f"dish_{dish}", size)
        if not hasattr(self, "gold"):
            self.gold = set()
        if self.pet.dish_star(dish) >= DISH_STAR_MAX:
            self.gold.add(dish)
            return gold_frame_pm(pm, size)
        return pm

    def add(self, ing):
        if self.result or len(self.pot) >= POT_MAX or self.pet.adv["bag"].get(ing, 0) <= self.pot.count(ing):
            return False
        self.pot.append(ing)
        self.refresh()
        return True

    def clear_pot(self):
        self.pot = []
        self.refresh()

    def start_cook(self, instant=False):
        if not self.pot or self.result:
            return None
        if instant:
            return self.finish_cook()
        self.anim_t = 0
        self.timer.start(70)
        self.refresh()
        return None

    def _anim(self):
        if not self.timer.isActive():
            return
        self.anim_t += 1
        self.pot_label.setPixmap(item_pm(f"cookpot_{(self.anim_t // 2) % 2}", 56))
        self.pot_label.setContentsMargins(int(3 * math.sin(self.anim_t * 1.3)), 0, 0, 0)   # 鍋子咕嘟咕嘟抖
        if self.anim_t >= 18:
            self.timer.stop()
            self.finish_cook()

    def finish_cook(self):
        self.result = self.pet.cook_now(self.pot)
        self.pot = []
        self.refresh()
        return self.result

    def keep(self):
        self.result = None
        self.refresh()

    def eat(self, dish, from_bag=False):
        ok = self.pet.eat(dish)
        if ok and not from_bag:
            self.result = None
        self.refresh()
        return ok


class TrialDialog(QuizDialog):
    """今日試煉：古老石室裡的 3 道日語題，答對 2 題以上拿到一個試煉徽章（一天一次）"""
    def __init__(self, pet):
        today = datetime.date.today()
        words = words_for_week(today) or (jlpt_words() or [])[:21]
        super().__init__(pet, words, 3, "今日試煉<br><span style='font-size:13px; font-weight:normal;'>"
                                        "答對 2 題以上，就能拿到試煉徽章</span>", item_pm("badge", 64))

    def finish(self):
        self.pet.finish_trial(self.score, len(self.qs))
        self.accept()


class UpgradeDialog(MovableCard):
    """集滿 4 個試煉徽章 → 換「愛心上限 +1」或「體力 +1 段」"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        a = pet.adv
        lay = dialog_frame(self, f"試煉徽章 {a['badges']} 個<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"每 {BADGES_PER_UPGRADE} 個可以換一次能力</span>", item_pm("badge", 64), 400)
        self.heart_btn = QPushButton(f"愛心上限 +1（現在 {a['hearts']} 顆）")
        self.heart_btn.setEnabled(a["badges"] >= BADGES_PER_UPGRADE and a["hearts"] < MAX_HEARTS)
        self.heart_btn.clicked.connect(lambda: self.pick("heart"))
        self.stam_btn = QPushButton(f"體力 +1 段（現在 {a['stamina']} 段）")
        self.stam_btn.setEnabled(a["badges"] >= BADGES_PER_UPGRADE and a["stamina"] < MAX_STAMINA)
        self.stam_btn.clicked.connect(lambda: self.pick("stamina"))
        lay.addWidget(self.heart_btn)
        lay.addWidget(self.stam_btn)
        close = secondary(QPushButton("之後再換"))
        close.clicked.connect(self.reject)
        button_row(lay, close)

    def pick(self, kind):
        ok = self.pet.upgrade(kind)
        self.accept()
        return ok


# ======================= 冒險第三彈：天氣反應、合成台、冒險圖鑑、桌面地圖、釣魚、角笛小曲、鑰匙與大寶箱 =======================
# 一樣只借「玩法類型」（合成、圖鑑、地圖迷霧、釣魚、樂器、鑰匙寶箱），名稱、圖案、旋律全部原創。
CRAFT_RECIPES = {        # 做出來的配件: (材料 1, 材料 2)
    "rain_torch": ("torch", "taro_leaf"),
    "lamp_goggles": ("lantern", "goggles"),
    "sunflower_hat": ("explorer_hat", "sunflower"),
    "bell_horn": ("horn", "bell"),
    "fish_balloon": ("fish_plush", "balloon"),
    "flower_straw_hat": ("straw_hat", "flower_crown"),
}
CRAFT_PRICE = 20
HORNS = ("horn", "bell_horn")
MAP_COLS, MAP_ROWS = 5, 3
MAP_NAMES = ["雲海瞭望台", "風車丘頂", "星落山巔", "老鷹的巢", "晨曦斷崖",
             "迷霧森林", "蘑菇山谷", "長苔古橋", "瀑布後面", "螢火蟲沼澤",
             "小溪村", "紅莓草原", "營火廣場", "地瓜田", "港口燈塔"]
MAP_REWARD = 10
KEYS_FOR_CHEST, BIG_CHEST_GEMS = 5, 50
# 原創角笛小曲：(名稱, [(音, 拍長秒數), ...])，只有 3～5 個音，不是任何遊戲的旋律
TUNES = {
    "morning": ("晨光小曲", [("G4", 0.22), ("B4", 0.22), ("D5", 0.22), ("G5", 0.55)]),
    "focus":   ("出發小曲", [("E5", 0.18), ("G5", 0.18), ("A5", 0.5)]),
    "break":   ("休息小曲", [("A5", 0.22), ("F5", 0.22), ("D5", 0.22), ("E5", 0.22), ("C5", 0.6)]),
}
_NOTE_STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def note_freq(name):
    """"A4" → 440 Hz"""
    midi = 12 * (int(name[-1]) + 1) + _NOTE_STEP[name[0]] + (1 if "#" in name else 0)
    return 440.0 * 2 ** ((midi - 69) / 12)


def tune_wav(notes, rate=22050):
    """用正弦波疊幾個泛音合成溫暖的角笛聲（有起音、餘音、一點點抖音），回傳 WAV 檔的內容"""
    import io
    samples = array.array("h")
    for name, dur in notes:
        f = note_freq(name)
        n = int(rate * dur)
        tail = int(rate * 0.06)
        for i in range(n + tail):
            t = i / rate
            env = min(1.0, t / 0.03) * (1.0 if i < n else max(0.0, 1 - (i - n) / tail)) * (1 - 0.25 * i / (n + tail))
            vib = 1 + 0.004 * math.sin(2 * math.pi * 5.5 * t)
            v = sum(a * math.sin(2 * math.pi * f * k * vib * t) for k, a in ((1, 1.0), (2, 0.45), (3, 0.2), (4, 0.08)))
            samples.append(int(max(-1.0, min(1.0, v * env * 0.45)) * 32000))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(samples.tobytes())
    return buf.getvalue()


def tune_file(kind):
    """第一次吹的時候才把小曲合成成 WAV，放在暫存資料夾（不是放在程式資料夾，不會被 commit）"""
    folder = Path(tempfile.gettempdir()) / "desktop_pet_tunes"
    path = folder / f"{kind}.wav"
    if not path.exists():
        folder.mkdir(parents=True, exist_ok=True)
        path.write_bytes(tune_wav(TUNES[kind][1]))
    return path


_SOUNDS = []


def play_wav(path, volume=0.4):
    if QSoundEffect is None:
        return False
    eff = QSoundEffect()
    eff.setSource(QUrl.fromLocalFile(str(path)))
    eff.setVolume(max(0.0, min(1.0, float(volume))))
    eff.play()
    _SOUNDS.append(eff)                     # 留著參考，不然還沒播完就被回收
    del _SOUNDS[:-4]
    return True


PLAY_SOUND = play_wav                       # 測試時會換成假的，不會真的發出聲音


def map_zone(cx, cy, geo):
    """螢幕上的一個點 → 地圖第幾區（左上 0，右下 14）"""
    col = min(MAP_COLS - 1, max(0, int((cx - geo.left()) * MAP_COLS / max(1, geo.width()))))
    row = min(MAP_ROWS - 1, max(0, int((cy - geo.top()) * MAP_ROWS / max(1, geo.height()))))
    return row * MAP_COLS + col


def week_id(day=None):
    return (day or datetime.date.today()).strftime("%G-W%V")


def silhouette(pm, color=QColor(120, 108, 92, 150)):
    """還沒拿到的東西：只顯示灰灰的影子"""
    out = QPixmap(pm.size())
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.drawPixmap(0, 0, pm)
    p.setCompositionMode(QPainter.CompositionMode_SourceIn)
    p.fillRect(out.rect(), color)
    p.end()
    return out


def acc_icon(pet, aid, size=28):
    return pet.acc_items[aid]["pm"].scaled(size, size, Qt.KeepAspectRatio, Qt.FastTransformation)


class CraftDialog(MovableCard):
    """合成台：兩個配件黏在一起變成新配件（原本的兩個還會留著），每次 20 晶石"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        lay = dialog_frame(self, "合成台<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"把兩個配件黏在一起，做出新配件（原本的會留著）・每次 {CRAFT_PRICE} 晶石</span>",
                           item_pm("craft", 64), 460)
        self.gem_label = QLabel()
        self.gem_label.setStyleSheet("font-size: 15px; font-weight: bold;")
        lay.addWidget(self.gem_label)
        self.box = QWidget()
        self.grid = QVBoxLayout(self.box)
        self.grid.setContentsMargins(0, 0, 6, 0)
        self.grid.setSpacing(8)
        lay.addWidget(FitScroll(self.box, 0.55), 1)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, close)
        self.buttons = {}
        self.refresh()

    def refresh(self):
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.gem_label.setText(f"你有 {gems()} 晶石")
        inv = set(self.pet.inventory())
        self.buttons = {}
        for rid, (a, b) in CRAFT_RECIPES.items():
            if not all(k in self.pet.acc_items for k in (rid, a, b)):
                continue
            row = QWidget()
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 0, 0, 0)
            h.setSpacing(4)
            for k in (a, b):
                ic = QLabel()
                pm = acc_icon(self.pet, k)
                ic.setPixmap(pm if k in inv else silhouette(pm))
                ic.setToolTip(self.pet.acc_items[k]["name"] + ("" if k in inv else "（還沒有）"))
                h.addWidget(ic)
                if k == a:
                    h.addWidget(QLabel("＋"))
            h.addWidget(QLabel("→"))
            ic = QLabel()
            ic.setPixmap(acc_icon(self.pet, rid, 36))
            h.addWidget(ic)
            have = rid in inv
            need = "、".join(self.pet.acc_items[k]["name"] for k in (a, b) if k not in inv)
            sub = "已經做好了" if have else (f"還缺：{need}" if need else "材料都齊了！")
            lab = QLabel(f"<b>{self.pet.acc_items[rid]['name']}</b><br><span style='color:#6A5A40; font-size:12px;'>{sub}</span>")
            lab.setTextFormat(Qt.RichText)
            h.addWidget(lab, 1)
            btn = QPushButton("✔" if have else "合成")
            btn.setEnabled(self.pet.can_craft(rid) and gems() >= CRAFT_PRICE)
            btn.setStyleSheet("QPushButton { padding: 4px 12px; font-size: 13px; }")
            btn.clicked.connect(lambda _=False, r=rid: self.craft(r))
            h.addWidget(btn)
            self.grid.addWidget(row)
            self.buttons[rid] = btn

    def craft(self, rid):
        ok = self.pet.craft(rid)
        self.refresh()
        return ok


class CodexDialog(MovableCard):
    """冒險圖鑑：食材、料理、配件、收藏品，看得到第一次拿到的日期"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        cx = pet.adv.get("codex", {})
        lay = dialog_frame(self, "冒險圖鑑<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"已收集 {pet.codex_count()} 種・灰色的還沒找到</span>", item_pm("codex", 64), 480)
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 6, 0)
        v.setSpacing(6)
        a = pet.adv
        inv = set(pet.inventory())
        self.sections = {}
        sections = [
            ("食材", [(f"ing:{k}", name, item_pm(f"ing_{k}", 28), f"ing:{k}" in cx or a["bag"].get(k))
                     for k, name in INGREDIENTS.items()]),
            ("料理", [(f"dish:{k}", v_[0], item_pm(f"dish_{k}", 28), k in a["recipes"]) for k, v_ in DISHES.items()]),
            ("配件", [(f"acc:{k}", it["name"] + ("（合成）" if it.get("craft") else ""), acc_icon(pet, k), k in inv)
                     for k, it in pet.acc_items.items()]),
            ("稱號", [(f"title:{t}", f"{t}（光芽 {n} 顆）", item_pm("sprout_1", 28), int(a["seeds"]) >= n)
                     for n, t in SEED_TITLES]),
            ("貝殼收藏冊", [(f"shell:{k}", f"{v['name']}（撿到 {pet.shell_count(k)} 個）", shell_pm(k), f"shell:{k}" in cx)   # v1.54
                       for k, v in SHELL_KINDS.items()]),
            ("常客徽章", [(f"regular:{z}", f"{MAP_NAMES[z]}常客", item_pm("badge", 28), f"regular:{z}" in cx)   # v1.55
                       for z in range(MAP_COLS * MAP_ROWS)]),
        ]
        for title, rows in sections:
            got = sum(1 for r in rows if r[3])
            head = QLabel(f"<b>{title}</b>　{got} / {len(rows)}")
            head.setTextFormat(Qt.RichText)
            v.addWidget(head)
            grid = QGridLayout()
            grid.setHorizontalSpacing(10)
            for n, (key, name, pm, owned) in enumerate(rows):
                cell = QHBoxLayout()
                ic = QLabel()
                ic.setPixmap(pm if owned else silhouette(pm))
                cell.addWidget(ic)
                if owned:
                    when = cx.get(key)
                    txt = f"{name}<br><span style='color:#8A7A5A; font-size:11px;'>{self.date_text(when)}</span>"
                else:
                    txt = "<span style='color:#9A8F7A;'>？？？</span>"
                lab = QLabel(txt)
                lab.setTextFormat(Qt.RichText)
                lab.setStyleSheet("font-size: 13px;")
                cell.addWidget(lab, 1)
                grid.addLayout(cell, n // 2, n % 2)
            v.addLayout(grid)
            self.sections[title] = (got, len(rows))
        zones = len([k for k in cx if k.startswith("zone:")])
        extra = [("試煉徽章", int(a.get("badges_total", 0)), "badge", "badge"),
                 ("迷路的光芽", int(a["seeds"]), "seed", "sprout_1"),
                 ("釣到的河魚", int(a.get("fish", 0)), "fishing", "ing_fish"),
                 ("小鑰匙", int(a.get("keys_total", 0)), "key", "key"),
                 ("打開的大寶箱", int(a.get("chests", 0)), "bigchest", "bigchest_open"),
                 (f"發現的地點（共 {MAP_COLS * MAP_ROWS} 個）", zones, "zone:", "map"),
                 (f"車站章（集滿 {STAMP_GOAL} 個送晶石）", pet.stamp_total(), "stamp:", "note"),      # v1.55
                 (f"回給紙鶴的信（滿 {LETTER_GOAL} 封送信紙）", pet.letters_replied(), "reply:", "note")]   # v1.56
        head = QLabel("<b>收藏品</b>")
        head.setTextFormat(Qt.RichText)
        v.addWidget(head)
        for name, n, key, icon in extra:
            row = QHBoxLayout()
            ic = QLabel()
            pm = item_pm(icon, 28)
            ic.setPixmap(pm if n else silhouette(pm))
            row.addWidget(ic)
            first = cx.get(key) if not key.endswith(":") else min([d_ for k, d_ in cx.items() if k.startswith(key)] or [""])
            lab = QLabel(f"{name}：{n}" + (f"<span style='color:#8A7A5A; font-size:11px;'>　第一次：{self.date_text(first)}</span>" if n else ""))
            lab.setTextFormat(Qt.RichText)
            row.addWidget(lab, 1)
            v.addLayout(row)
        lay.addWidget(FitScroll(box, 0.62), 1)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, close)

    @staticmethod
    def date_text(when):
        if not when:
            return "很久以前就拿到了"
        try:
            dd = datetime.date.fromisoformat(when)
            return f"{dd.year}/{dd.month}/{dd.day} 第一次拿到"
        except ValueError:
            return when


class MapView(QWidget):
    """羊皮紙桌面地圖：點亮的地方有顏色和名字，還沒去過的地方是霧"""
    def __init__(self, pet):
        super().__init__()
        self.pet = pet
        self.day = "today"                                    # v1.52 "today" / "yesterday"（v1.53 多一個 "week"）：足跡看哪一天的
        geo = pet.screen_geo()
        w = 400
        self.setFixedSize(w, max(150, min(230, int(w * geo.height() / max(1, geo.width())))))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        W, H = self.width(), self.height()
        p.setPen(QPen(QColor(150, 110, 60), 3))
        p.setBrush(QColor(238, 222, 180))
        p.drawRoundedRect(QRectF(2, 2, W - 4, H - 4), 8, 8)
        lit = set(self.pet.today_zones())
        ever = {int(k.split(":")[1]) for k in self.pet.adv.get("codex", {}) if k.startswith("zone:")}
        cw, ch = (W - 12) / MAP_COLS, (H - 12) / MAP_ROWS
        font = QFont()
        font.setFamilies(["Microsoft JhengHei", "Noto Sans CJK TC", "PingFang TC"])
        font.setPixelSize(max(10, int(min(cw / 6, ch / 4))))
        p.setFont(font)
        land = [QColor(196, 220, 236), QColor(176, 206, 150), QColor(214, 196, 140)]   # 天空、山林、平原
        for z in range(MAP_COLS * MAP_ROWS):
            r, c = divmod(z, MAP_COLS)
            rect = QRectF(6 + c * cw + 2, 6 + r * ch + 2, cw - 4, ch - 4)
            p.setPen(Qt.NoPen)
            if z in lit:
                p.setBrush(land[r])
                p.drawRoundedRect(rect, 6, 6)
                p.setPen(QColor(70, 50, 30))
                p.drawText(rect, Qt.AlignCenter | Qt.TextWordWrap, MAP_NAMES[z])
            else:
                p.setBrush(QColor(214, 210, 204))
                p.drawRoundedRect(rect, 6, 6)
                p.setBrush(QColor(240, 238, 234, 220))                  # 一團一團的霧
                for k in range(3):
                    p.drawEllipse(QPointF(rect.left() + rect.width() * (0.25 + 0.25 * k), rect.center().y() + (k % 2) * 6),
                                  rect.width() * 0.2, rect.height() * 0.22)
                p.setPen(QColor(150, 140, 126))
                p.drawText(rect, Qt.AlignCenter | Qt.TextWordWrap, MAP_NAMES[z] if z in ever else "？？？")
        self.prints_drawn = 0
        if self.day == "week":                                         # v1.53 足跡一週回顧：越早的越淡
            prints = sorted(self.pet.week_prints(), key=lambda pr: -pr[4])
        else:
            prints = [(*pr[:4], 0) for pr in (self.pet.yesterday_prints() if self.day == "yesterday" else self.pet.today_prints())]
        for fx_, fy_, kind, dr, age in prints:                         # v1.51 坐騎散步足跡（v1.52 看昨天的）
            p.setOpacity(max(0.25, 1 - age * 0.12))
            self.paint_print(p, 6 + fx_ * (W - 12), 6 + fy_ * (H - 12), kind, dr)
            self.prints_drawn += 1
        p.setOpacity(1.0)
        geo = self.pet.screen_geo()
        px = 6 + (self.pet.x() + SIZE / 2 - geo.left()) / max(1, geo.width()) * (W - 12)
        py = 6 + (self.pet.y() + TOP + SIZE / 2 - geo.top()) / max(1, geo.height()) * (H - 12)
        p.setPen(QPen(QColor(255, 255, 255), 2))
        p.setBrush(QColor(214, 70, 60))
        p.drawEllipse(QPointF(max(8, min(W - 8, px)), max(8, min(H - 8, py))), 6, 6)
        p.end()


    @staticmethod
    def paint_print(p, x, y, kind, dr=1):
        """一個坐騎足跡：地上的＝兩個小腳印、飛的＝一朵小雲、水上的＝一道小浪"""
        p.save()
        p.translate(x, max(8, y - 4))
        if kind == "fly":
            p.setPen(QPen(QColor(150, 170, 210, 200), 1))
            p.setBrush(QColor(255, 255, 255, 220))
            for dx, r in ((-3, 2.6), (0, 3.4), (3, 2.6)):
                p.drawEllipse(QPointF(dx, 0), r, r * 0.8)
        elif kind == "water":
            p.setPen(QPen(QColor(80, 150, 210, 220), 1.5))
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(-6, -2, 6, 4), 0, 180 * 16)
            p.drawArc(QRectF(0, -2, 6, 4), 180 * 16, 180 * 16)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(120, 84, 50, 190))
            for dx, dy in ((-2.5 * dr, -1.5), (2.5 * dr, 1.5)):
                p.drawEllipse(QPointF(dx, dy), 1.6, 1.2)
                p.drawEllipse(QPointF(dx + 1.6 * dr, dy - 1.2), 0.6, 0.6)
        p.restore()


class MapDialog(MovableCard):
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        n = len(pet.today_zones())
        lay = dialog_frame(self, "桌面地圖<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"今天點亮 {n} / {MAP_COLS * MAP_ROWS} 個地方・紅點是{char_name(pet.character)}</span>",
                           item_pm("map", 64), 440)
        self.view = MapView(pet)
        lay.addWidget(self.view, 0, Qt.AlignCenter)
        tip = QLabel(f"把{char_name(pet.character)}拖到螢幕的上面、中間，或撐滑翔翼飄過去，就能揭開霧。"
                     "騎著坐騎散步會留下足跡（地上的是腳印、飛的是小雲、水上的是小浪）。"
                     f"全部點亮可以拿到 {MAP_REWARD} 晶石" + ("和 1 把小鑰匙" if S["weekly_chest"] else "") + "（每天早上重新起霧）。"
                     + f"連續 {REGULAR_DAYS} 天去同一個地方，送那個地方的常客徽章" + pet.streak_text())
        tip.setWordWrap(True)
        tip.setStyleSheet("font-size: 13px; color:#6A5A40;")
        lay.addWidget(tip)
        self.day_note = QLabel("")                            # v1.52 足跡回顧：切換看昨天的足跡
        self.day_note.setWordWrap(True)
        self.day_note.setStyleSheet("font-size: 13px; color:#8A6A3A;")
        lay.addWidget(self.day_note)
        self.day_btn = QPushButton("看昨天的足跡")
        self.day_btn.clicked.connect(self.toggle_day)
        self.week_btn = QPushButton("看這一週的足跡")          # v1.53 足跡一週回顧
        self.week_btn.clicked.connect(self.toggle_week)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, self.day_btn, self.week_btn, close)

    def toggle_day(self):
        """今天 ↔ 昨天：霧和紅點還是今天的，足跡換成昨天騎坐騎走過的地方"""
        self.view.day = "today" if self.view.day == "yesterday" else "yesterday"
        if self.view.day == "yesterday":
            n = len(self.pet.yesterday_prints())
            self.day_note.setText(f"現在看的是昨天的足跡：{n} 個" if n else "昨天沒有騎坐騎散步，所以沒有足跡")
            self.day_btn.setText("看今天的足跡")
        else:
            self.day_note.setText("")
            self.day_btn.setText("看昨天的足跡")
        self.week_btn.setText("看這一週的足跡")
        self.view.update()
        return self.view.day

    def toggle_week(self):
        """v1.53 今天 ↔ 這一週：最近 7 天騎坐騎走過的足跡疊在一起，越早的畫得越淡"""
        self.view.day = "today" if self.view.day == "week" else "week"
        self.day_btn.setText("看昨天的足跡")
        if self.view.day == "week":
            wk = self.pet.week_prints()
            days = len({pr[4] for pr in wk})
            self.day_note.setText(f"最近 7 天的足跡：{len(wk)} 個（{days} 天有騎）・越淡的越早"
                                  if wk else "這一週都還沒有騎坐騎散步，所以沒有足跡")
            self.week_btn.setText("看今天的足跡")
        else:
            self.day_note.setText("")
            self.week_btn.setText("看這一週的足跡")
        self.view.update()
        return self.view.day


class CompassView(QWidget):
    """今日小地圖：羊皮紙上畫出今天去過的「地點」（照任務進度），用虛線連起來，角落一個原創指南針"""
    def __init__(self, pet):
        super().__init__()
        self.pet = pet
        self.places = compass_visits()
        self.setFixedSize(420, 270)

    def visited(self):
        return [x for x in self.places if x[4] > 0]

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        W, H = self.width(), self.height()
        p.setPen(QPen(QColor(150, 110, 60), 3))
        p.setBrush(QColor(238, 222, 180))
        p.drawRoundedRect(QRectF(2, 2, W - 4, H - 4), 10, 10)
        p.setPen(Qt.NoPen)                                   # 羊皮紙上淡淡的地形：小山和河流
        p.setBrush(QColor(222, 204, 160))
        for x, y in ((0.2, 0.12), (0.5, 0.9), (0.9, 0.15)):
            p.drawEllipse(QPointF(W * x, H * y), 34, 12)
        p.setPen(QPen(QColor(160, 196, 220), 5))
        river = QPainterPath(QPointF(W * 0.55, H - 6))
        river.cubicTo(QPointF(W * 0.6, H * 0.7), QPointF(W * 0.8, H * 0.72), QPointF(W - 6, H * 0.5))
        p.setBrush(Qt.NoBrush)
        p.drawPath(river)
        pts = {q: QPointF(16 + (W - 32) * pos[0], 14 + (H - 28) * pos[1]) for q, _n, pos, _c, _v in self.places}
        vis = self.visited()
        if len(vis) >= 2:                                    # 今天走過的路線（照地圖順序連起來）
            pen = QPen(QColor(170, 60, 50), 2, Qt.DashLine)
            p.setPen(pen)
            path = QPainterPath(pts[vis[0][0]])
            for x in vis[1:]:
                path.lineTo(pts[x[0]])
            p.drawPath(path)
        font = QFont()
        font.setFamilies(["Microsoft JhengHei", "Noto Sans CJK TC", "PingFang TC"])
        font.setPixelSize(12)
        p.setFont(font)
        for qid, name, pos, col, n in self.places:
            c = pts[qid]
            if n > 0:
                p.setPen(QPen(QColor(90, 60, 30), 2))
                p.setBrush(QColor(col))
                p.drawEllipse(c, 9, 9)
                p.setPen(QPen(QColor(255, 255, 255), 2))     # 打勾
                p.drawLine(QPointF(c.x() - 4, c.y()), QPointF(c.x() - 1, c.y() + 3))
                p.drawLine(QPointF(c.x() - 1, c.y() + 3), QPointF(c.x() + 4, c.y() - 3))
                p.setPen(QColor(70, 50, 30))
            else:
                p.setPen(QPen(QColor(170, 150, 120), 1, Qt.DotLine))
                p.setBrush(QColor(230, 218, 190))
                p.drawEllipse(c, 7, 7)
                p.setPen(QColor(160, 140, 110))
            p.drawText(QRectF(c.x() - 40, c.y() + 10, 80, 16), Qt.AlignCenter, name + (f" ×{n}" if n > 1 else ""))
        # 原創指南針：圓盤＋四角星指針，北邊紅色
        cx, cy, r = W - 44, H - 46, 26
        p.setPen(QPen(QColor(120, 84, 50), 2))
        p.setBrush(QColor(246, 236, 210))
        p.drawEllipse(QPointF(cx, cy), r, r)
        for k in range(4):
            a = k * math.pi / 2
            tip = QPointF(cx + math.sin(a) * (r - 4), cy - math.cos(a) * (r - 4))
            l = QPointF(cx + math.sin(a + 1.2) * 5, cy - math.cos(a + 1.2) * 5)
            rr = QPointF(cx + math.sin(a - 1.2) * 5, cy - math.cos(a - 1.2) * 5)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(200, 60, 50) if k == 0 else QColor(110, 100, 90))
            p.drawPolygon(QPolygonF([tip, l, QPointF(cx, cy), rr]))
        p.setPen(QColor(150, 40, 30))
        p.drawText(QRectF(cx - 8, cy - r - 16, 16, 14), Qt.AlignCenter, "北")
        p.end()


class CompassDialog(MovableCard):
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        self.view = CompassView(pet)
        n, total = len(self.view.visited()), len(self.view.places)
        lay = dialog_frame(self, "今日小地圖<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"今天去過 {n} / {total} 個地方</span>", item_pm("map", 64), 460)
        lay.addWidget(self.view, 0, Qt.AlignCenter)
        left = [x[1] for x in self.view.places if x[4] <= 0]
        tip = QLabel(("還沒去過：" + "、".join(left[:6]) + ("…" if len(left) > 6 else "")) if left
                     else "今天每個地方都去過了，真是厲害的冒險家！")
        tip.setWordWrap(True)
        tip.setStyleSheet("font-size: 13px; color:#6A5A40;")
        lay.addWidget(tip)
        self.day_note = QLabel("")                            # v1.52 足跡回顧：切換看昨天的足跡
        self.day_note.setWordWrap(True)
        self.day_note.setStyleSheet("font-size: 13px; color:#8A6A3A;")
        lay.addWidget(self.day_note)
        self.day_btn = QPushButton("看昨天的足跡")
        self.day_btn.clicked.connect(self.toggle_day)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, self.day_btn, close)

    def toggle_day(self):
        """今天 ↔ 昨天：霧和紅點還是今天的，足跡換成昨天騎坐騎走過的地方"""
        self.view.day = "today" if self.view.day == "yesterday" else "yesterday"
        if self.view.day == "yesterday":
            n = len(self.pet.yesterday_prints())
            self.day_note.setText(f"現在看的是昨天的足跡：{n} 個" if n else "昨天沒有騎坐騎散步，所以沒有足跡")
            self.day_btn.setText("看今天的足跡")
        else:
            self.day_note.setText("")
            self.day_btn.setText("看昨天的足跡")
        self.view.update()
        return self.view.day


class YouTubeNotifyDialog(MovableCard):
    """新影片通知設定：只通知勾選的頻道、安靜時段"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        lay = dialog_frame(self, "新影片通知設定<br><span style='font-size:13px; font-weight:normal;'>"
                                 "全部不勾 = 每個頻道都通知</span>", pet_icon_pixmap(pet), 400)
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 6, 0)
        only = set(S.get("youtube_notify_only") or [])
        self.checks = []
        chans = pet.yt_all_channels()
        if not chans:
            v.addWidget(QLabel("還沒有追蹤任何頻道"))
        for c in chans:
            cb = QCheckBox(c[1] if len(c) > 1 and c[1] else c[0])
            cb.setChecked(c[0] in only)
            v.addWidget(cb)
            self.checks.append((c[0], cb))
        lay.addWidget(FitScroll(box, 0.4), 1)
        self.quiet = QCheckBox("安靜時段不通知（時段結束後再說）")
        a, b = (str(S.get("youtube_quiet") or "23:00-08:00").split("-") + ["08:00"])[:2]
        self.quiet.setChecked(bool(S.get("youtube_quiet")))
        lay.addWidget(self.quiet)
        row = QHBoxLayout()
        self.t0, self.t1 = QTimeEdit(), QTimeEdit()
        for te, txt in ((self.t0, a), (self.t1, b)):
            te.setDisplayFormat("HH:mm")
            m = hhmm_min(txt.strip())
            te.setTime(QTime((m or 0) // 60, (m or 0) % 60))
        row.addWidget(QLabel("從"))
        row.addWidget(self.t0)
        row.addWidget(QLabel("到"))
        row.addWidget(self.t1)
        lay.addLayout(row)
        ok, close = QPushButton("儲存"), secondary(QPushButton("取消"))
        ok.clicked.connect(self.save)
        close.clicked.connect(self.reject)
        button_row(lay, ok, close)

    def save(self):
        save_setting("youtube_notify_only", [cid for cid, cb in self.checks if cb.isChecked()])
        quiet = f"{self.t0.time().toString('HH:mm')}-{self.t1.time().toString('HH:mm')}" if self.quiet.isChecked() else ""
        save_setting("youtube_quiet", quiet)
        n = len(S["youtube_notify_only"])
        self.pet.speak(("新影片只通知勾選的 " + str(n) + " 個頻道" if n else "每個頻道的新影片都會通知")
                       + (f"，{quiet.replace('-', '～')} 安靜不吵你" if quiet else "") + " 📺", 6)
        self.accept()


class YouTubeWeekDialog(MovableCard):
    """這週的新影片整理（只在記憶體裡，不存檔）"""
    def __init__(self, pet, videos=None):
        super().__init__(None)
        vids = week_videos(pet.yt_week) if videos is None else videos
        self.videos = vids
        lay = dialog_frame(self, "這週的新影片<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"追蹤的頻道最近 7 天有 {len(vids)} 部（點一下打開）</span>", pet_icon_pixmap(pet), 420)
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 6, 0)
        v.setSpacing(4)
        if not vids:
            note = QLabel("這週還沒看到新影片。\n（寵物開著的時候才會檢查；只記在記憶體裡，關掉就忘記）")
            note.setWordWrap(True)
            v.addWidget(note)
        by_author = {}
        for x in vids:
            by_author.setdefault(x.get("author") or "？", []).append(x)
        self.buttons = []
        for author, xs in sorted(by_author.items(), key=lambda kv: -len(kv[1])):
            h = QLabel(f"<b>{html.escape(author)}</b>（{len(xs)} 部）")
            v.addWidget(h)
            for x in xs:
                title = x["title"] if len(x["title"]) <= 30 else x["title"][:29] + "…"
                b = secondary(QPushButton(f"{x.get('published', '')[5:10].replace('-', '/')}  {title}"))
                b.setStyleSheet(b.styleSheet() + "QPushButton { text-align: left; }")
                b.clicked.connect(lambda _=False, vid=x["id"]: open_target(YT_WATCH.format(vid)))
                v.addWidget(b)
                self.buttons.append(b)
        lay.addWidget(FitScroll(box, 0.55), 1)
        close = QPushButton("關閉")
        close.clicked.connect(self.reject)
        button_row(lay, close)


class FishingPond(QWidget):
    """釣魚小水池：點一下甩竿 → 等浮標沉下去 → 再點一下就釣到河魚（太早或太晚點，魚會跑掉）"""
    IDLE_LIFE = 3 * 60 * FPS                 # 3 分鐘沒人釣就收起來

    def __init__(self, pet):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.pet = pet
        self.k = max(2, min(3, round(SIZE / 64) + 1))
        self.setFixedSize(48 * self.k, 34 * self.k)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("小水池（點一下甩竿，浮標沉下去時再點一下）")
        self.t, self.quiet = 0, 0
        self.mode, self.mode_t, self.bite_at, self.bite_end = "ready", 0, 0, 0
        self.side = 1
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)
        self.place()

    def place(self):
        geo = self.pet.screen_geo()
        camp = self.pet.campfire
        w = self.width()
        left_ok = self.pet.x() - w >= geo.left()
        right_ok = self.pet.x() + SIZE + w <= geo.right()
        want_left = not (camp is not None and camp.x() < self.pet.x())     # 營火在右邊 → 池塘放左邊
        if (want_left and left_ok) or not right_ok:
            x, self.side = self.pet.x() - w + SIZE * 0.08, -1
        else:
            x, self.side = self.pet.x() + SIZE - SIZE * 0.08, 1
        self.move(int(x), geo.bottom() - self.height() + 1)

    def set_mode(self, mode):
        self.mode, self.mode_t = mode, 0

    def tick(self):
        self.t += 1
        self.mode_t += 1
        self.quiet += 1
        if self.mode == "wait" and self.mode_t >= self.bite_at:
            self.set_mode("bite")
            self.bite_end = int(FPS * (1.6 if self.pet.outfit == "ranger" else 1.2))
        elif self.mode == "bite" and self.mode_t > self.bite_end:
            self.set_mode("miss")
            self.pet.speak("啊…魚跑掉了！浮標沉下去要馬上點喔", 3)
        elif self.mode in ("caught", "miss") and self.mode_t > FPS:
            self.set_mode("ready")
        if self.mode == "ready" and self.quiet > self.IDLE_LIFE and self.pet.campfire is None:
            self.remove()
            return
        self.update()

    def click(self):
        """回傳這次點擊做了什麼：cast / early / caught / None"""
        self.quiet = 0
        if self.mode == "ready":
            if not self.pet.can_fish():
                self.pet.speak("今天的魚好像都游走了，明天再來釣吧～", 3)
                return None
            self.set_mode("wait")
            self.bite_at = int(FPS * random.uniform(2, 7))
            self.pet.direction = -self.side
            return "cast"
        if self.mode == "wait":
            self.set_mode("miss")
            self.pet.speak("太早拉起來了，魚被嚇跑了～", 3)
            return "early"
        if self.mode == "bite":
            self.set_mode("caught")
            self.pet.catch_fish()
            return "caught"
        return None

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.click()

    def paintEvent(self, e):
        p = QPainter(self)
        k = self.k
        W, H = self.width(), self.height()
        pm = item_pm(f"pond_{(self.t // 20) % 2}")
        if not pm.isNull():
            p.drawPixmap(0, H - 20 * k, pm.scaled(48 * k, 20 * k, Qt.IgnoreAspectRatio, Qt.FastTransformation))
        bx, by = W * 0.45, H - 13 * k
        if self.mode in ("wait", "bite"):
            dip = 0
            if self.mode == "wait":
                dip = k * 0.6 * math.sin(self.t * 0.15)
            else:
                dip = k * 2.5 + k * math.sin(self.mode_t * 0.9)
            rod_x = W if self.side < 0 else 0
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor(230, 230, 230, 200), 1))
            p.drawLine(QPointF(rod_x, 0), QPointF(bx, by + dip - k * 2))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(230, 60, 60))
            p.drawRect(QRectF(bx - k, by + dip - k * 2, k * 2, k * 1.5))
            p.setBrush(QColor(250, 250, 250))
            p.drawRect(QRectF(bx - k, by + dip - k * 0.5, k * 2, k))
            if self.mode == "bite":
                p.setPen(QPen(QColor(220, 240, 255, 220), 1))
                p.setBrush(Qt.NoBrush)
                r = k * (2 + self.mode_t % 10)
                p.drawEllipse(QPointF(bx, by + k), r, r * 0.35)
                font = QFont("Arial", 1, QFont.Bold)
                font.setPixelSize(10 * k)
                p.setFont(font)
                p.setPen(QColor(220, 50, 50))
                p.drawText(QRectF(bx - 6 * k, 0, 12 * k, 11 * k), Qt.AlignCenter, "！")
        elif self.mode == "caught":
            f = item_pm("ing_fish", 12 * k)
            ph = min(1.0, self.mode_t / (FPS * 0.6))
            p.drawPixmap(QPointF(bx - 6 * k, by - math.sin(ph * math.pi) * 16 * k - 4 * k), f)
        p.end()

    def remove(self):
        self.timer.stop()
        if self.pet.pond is self:
            self.pet.pond = None
        self.close()
        self.deleteLater()


class BigChest(DropBox):
    """每週大寶箱：集滿 5 把小鑰匙，週日掉下來"""
    def __init__(self, pet):
        super().__init__(pet, "bigchest", f"每週大寶箱（用 {KEYS_FOR_CHEST} 把小鑰匙打開）", side=1)

    def on_open(self):
        self.pet.open_big_chest()
        QTimer.singleShot(1500, self.finish)

    def finish(self):
        self.remove()
        if self.pet.big_chest is self:
            self.pet.big_chest = None


# ======================= 冒險第四彈：遊戲手感（滑翔方向、翻滾、對話框外框、算命石、羈絆愛心）=======================
# 對話框外框：(名稱, 價錢, 底色, 邊框, 文字, 裝飾)；ink 是原本的深色對話框，不用買
BUBBLE_FRAMES = {
    "ink":       ("深色墨水", 0, (21, 24, 26, 232), (232, 223, 195, 170), "#F3EED9", None),
    "parchment": ("羊皮紙", FRAME_PRICE, (243, 233, 206, 246), (150, 110, 60, 255), "#3C2C1E", "diamond"),
    "night":     ("星夜", FRAME_PRICE, (26, 34, 70, 238), (176, 196, 244, 210), "#EEF2FF", "stars"),
    "leaf":      ("林間葉子", FRAME_PRICE, (34, 58, 44, 238), (150, 200, 120, 220), "#ECF6E2", "leaf"),
    "ember":     ("營火餘燼", FRAME_PRICE, (50, 28, 22, 238), (240, 150, 80, 220), "#FFEEDB", "sparks"),
}
FORTUNE_TIPS = [
    "今天適合把一件拖了很久的小事做完，做完就去喝杯水。", "讀書讀累了，起來伸個懶腰，像小咪那樣。",
    "先做最難的那件事，剩下的都會變簡單。", "記得吃早餐，冒險家要有體力。",
    "今天適合整理桌面，說不定會找到光芽。", "傳個訊息給好久沒聯絡的朋友吧。",
    "專注 25 分鐘、休息 5 分鐘，節奏比衝刺重要。", "今天的你比昨天多會一點點，這樣就很棒。",
    "出門看看天空，雲的形狀會給你靈感。", "遇到卡住的地方先寫下來，明天再看會清楚很多。",
    "今天適合聽一首沒聽過的歌。", "喝水、站起來、看遠方，三件事做一做。",
    "把明天要做的事寫成三行清單，睡前就安心了。", "今天有小小的好運藏在角落，留意桌面邊邊。",
    "慢慢來也沒關係，守宮也是慢慢走的。", "笑一下！大蛇丸天生就是笑臉。",
    "把電腦的通知關掉一小時試試看。", "做完一件事就給自己一個小獎勵。",
    "今天適合早點睡，明天的冒險更有精神。", "把手機放遠一點，專注力會回來。",
    "學一個新單字，再用它造一個句子。", "記得刷牙，齒在看著你。",
    "覺得累了就休息，休息也是冒險的一部分。", "打開窗戶讓房間透透氣吧。",
    "寫紀錄的時候，多寫一行「為什麼」。", "程式先用小資料跑一次，再跑大的。",
    "遇到難題就換個角度，像滑翔翼一樣乘著風。", "今天適合把一個想法畫成圖。",
    "跟自己說一句「辛苦了」。", "今天走路的時候抬頭看看樹。",
]
LUCKY_COLORS = ["紅色", "橘色", "黃色", "青綠色", "藍色", "紫色", "米白色", "粉紅色", "深綠色", "古銅色"]
BOND_PER_HEART, BOND_HEARTS = 10, 10                # 摸 10 次一顆心，一排 10 顆心＝一級
BOND_COLORS = [(222, 58, 70), (240, 110, 150), (240, 150, 60), (236, 196, 64), (70, 180, 170), (150, 110, 220), (90, 150, 230)]
ROLL_FRAMES = 14
_HEART_ROWS = ["0110110", "1111111", "1111111", "0111110", "0011100", "0001000"]


def today_fortune(day=None):
    day = day or datetime.date.today()
    rnd = random.Random(day.toordinal() * 7 + 3)
    return rnd.choice(FORTUNE_TIPS), rnd.choice(LUCKY_COLORS), rnd.choice(list(INGREDIENTS))


def fortune_text(day=None):
    tip, color, ing = today_fortune(day)
    return f"算命石說：\n{tip}\n幸運色：{color}　幸運食材：{INGREDIENTS[ing]}"


def bond_info(n):
    """親密度 → (羈絆等級, 這一排滿了幾顆心, 下一顆心的進度 0～1)"""
    n = max(0, int(n))
    within = n % (BOND_PER_HEART * BOND_HEARTS)
    return n // (BOND_PER_HEART * BOND_HEARTS) + 1, within // BOND_PER_HEART, (within % BOND_PER_HEART) / BOND_PER_HEART


def bond_color(lv):
    return QColor(*BOND_COLORS[(lv - 1) % len(BOND_COLORS)])


def heart_row_pixmap(cells, px=3):
    """一排像素愛心；cells 是 [(滿幾半 0/1/2, 顏色), ...]"""
    w = max(1, len(cells)) * 8 * px
    pm = QPixmap(w, 6 * px)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    for i, (fill, col) in enumerate(cells):
        for r, row in enumerate(_HEART_ROWS):
            for c, ch in enumerate(row):
                if ch == "1":
                    on = fill == 2 or (fill == 1 and c < 4)
                    p.fillRect(QRectF(i * 8 * px + c * px, r * px, px, px), col if on else QColor(70, 58, 50, 120))
        if fill:
            p.fillRect(QRectF(i * 8 * px + px, px, px, px), QColor(255, 236, 236))
    p.end()
    return pm


def bond_pixmap(n, px=3):
    lv, full, _ = bond_info(n)
    col = bond_color(lv)
    return heart_row_pixmap([(2 if i < full else 0, col) for i in range(BOND_HEARTS)], px)


def life_pixmap(a, px=3):
    """冒險日誌裡的愛心（照真正的血量畫）＋金色愛心"""
    hearts, extra, hp = int(a["hearts"]), int(a["extra"]), int(a["hp"])
    cells = [(max(0, min(2, hp - 2 * i)), QColor(222, 58, 70)) for i in range(hearts)]
    cells += [(min(2, extra - 2 * k), QColor(244, 196, 64)) for k in range((extra + 1) // 2)]
    return heart_row_pixmap(cells, px)


class FortuneStone(QWidget):
    """算命石：每天早上出現在桌面邊邊，點一下說今天的小提示；10 分鐘沒點就沉回地底"""
    LIFE = 10 * 60 * FPS

    def __init__(self, pet):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.pet = pet
        self.sz = 24 * max(2, min(3, round(SIZE / 64) + 1))
        self.setFixedSize(self.sz, self.sz)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("算命石（點一下聽今天的小提示）")
        self.t, self.gone = 0, 0
        geo = pet.screen_geo()
        left = pet.x() + SIZE / 2 > geo.center().x()            # 放在離寵物比較遠的那一邊
        x = geo.left() + 12 if left else geo.right() - self.sz - 12
        self.move(int(x), geo.bottom() - self.sz + 1)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)

    def tick(self):
        self.t += 1
        if self.gone:
            self.gone += 1
            if self.gone > 20:
                self.remove()
                return
        elif self.t > self.LIFE:
            self.remove()
            return
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        k = 1 - self.gone / 20 if self.gone else min(1.0, self.t / 15)
        p.setOpacity(max(0.0, k))
        pm = item_pm(f"fortune_{(self.t // 20) % 2}", self.sz)
        if not pm.isNull():
            p.drawPixmap(0, int(self.sz * 0.1 * (1 - k)), pm)
        p.end()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and not self.gone:
            self.gone = 1
            self.pet.read_fortune()

    def remove(self):
        self.timer.stop()
        if self.pet.fortune is self:
            self.pet.fortune = None
        self.close()
        self.deleteLater()


# ======================= 冒險第五彈：小遊戲、成就徽章（遺跡光陣換場在 Pet 裡）=======================
# 全部原創：蛀牙蟲、草叢蟋蟀、紅點、獎牌都是自己畫的；只借用「打地鼠」「逗貓」「成就」這種常見玩法。
GAME_SECONDS = 20
GAME_GEMS_PER_DAY = 10
MINIGAMES = {      # 角色 → (遊戲 id, 名稱, 怎麼玩, 分數單位)
    "tooth": ("bugs", "打蛀牙蟲", "蛀牙蟲從牙齒的小洞鑽出來，快點牠！金色的蟲 3 分", "隻"),
    "gecko": ("cricket", "抓蟋蟀", "蟋蟀從草叢的洞裡跳出來，點一下抓住！金色的 3 分", "隻"),
    "cat":   ("laser", "追紅點", "移動滑鼠，紅點會跟著跑，看小咪能撲到幾次", "次"),
}
GAME_NAMES = {v[0]: v[1] for v in MINIGAMES.values()}


def game_gems(score):
    """小遊戲分數 → 晶石（每 3 分 1 顆，一場最多 5 顆）"""
    return max(0, min(5, int(score) // 3))


class WhackGame(QWidget):
    """打蛀牙蟲／抓蟋蟀：6 個洞輪流冒出蟲子，20 秒內點越多越好；右鍵提早結束"""
    COLS, ROWS, CELL = 3, 2, 24

    def __init__(self, pet, kind="bugs"):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.pet, self.kind = pet, kind
        self.k = max(2, min(3, round(SIZE / 64) + 1))
        self.setFixedSize(self.COLS * self.CELL * self.k + 8 * self.k, (self.ROWS * self.CELL + 14) * self.k)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(f"{GAME_NAMES.get(kind, '小遊戲')}（右鍵提早結束）")
        self.t, self.score, self.hits, self.missed = 0, 0, 0, 0
        self.holes = [None] * (self.COLS * self.ROWS)
        self.next_spawn = int(FPS * 0.8)
        self.done = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)
        self.place()

    def place(self):
        geo = self.pet.screen_geo()
        x = self.pet.x() + SIZE / 2 - self.width() / 2
        y = self.pet.y() + TOP - self.height() - SIZE * 0.1
        self.move(int(max(geo.left(), min(x, geo.right() - self.width()))), int(max(geo.top(), y)))

    def left_frames(self):
        return max(0, GAME_SECONDS * FPS - self.t)

    def hole_rect(self, i):
        k = self.k
        c, r = i % self.COLS, i // self.COLS
        return QRectF((4 + c * self.CELL) * k, (12 + r * self.CELL) * k, self.CELL * k, self.CELL * k)

    def spawn(self):
        empty = [i for i, h in enumerate(self.holes) if h is None]
        if not empty:
            return None
        prog = self.t / (GAME_SECONDS * FPS)
        i = random.choice(empty)
        self.holes[i] = {"t": 0, "life": int(FPS * random.uniform(0.75, 1.25) * (1 - 0.35 * prog)),
                         "gold": random.random() < 0.12, "hit": 0}
        return i

    def tick(self):
        if self.done:
            return
        self.t += 1
        for i, h in enumerate(self.holes):
            if h is None:
                continue
            h["t"] += 1
            if h["hit"]:
                h["hit"] += 1
                if h["hit"] > 8:
                    self.holes[i] = None
            elif h["t"] > h["life"]:
                self.holes[i] = None
                self.missed += 1
        if self.t >= self.next_spawn and self.left_frames() > FPS // 2:
            self.spawn()
            prog = self.t / (GAME_SECONDS * FPS)
            self.next_spawn = self.t + int(FPS * random.uniform(0.3, 0.7) * (1 - 0.3 * prog))
        if self.left_frames() <= 0:
            self.finish()
            return
        self.update()

    def gold_cricket(self):
        """金色的蟋蟀（把一般蟋蟀染成金色）"""
        if not hasattr(self, "_gold"):
            img = item_pm("ing_cricket", int(16 * self.k)).toImage().convertToFormat(QImage.Format_ARGB32_Premultiplied)
            q = QPainter(img)
            q.setCompositionMode(QPainter.CompositionMode_SourceAtop)
            q.fillRect(img.rect(), QColor(250, 196, 50, 170))
            q.end()
            self._gold = QPixmap.fromImage(img)
        return self._gold

    def hit(self, i):
        """點到第 i 個洞：有蟲就得分（金色 3 分），回傳得幾分"""
        h = self.holes[i] if 0 <= i < len(self.holes) else None
        if self.done or h is None or h["hit"]:
            return 0
        h["hit"] = 1
        pts = 3 if h["gold"] else 1
        self.score += pts
        self.hits += 1
        if h["gold"] and self.pet.state not in ("drag", "fall"):
            self.pet.set_state("happy", 0.8)
        self.update()
        return pts

    def finish(self):
        if self.done:
            return
        self.done = True
        self.timer.stop()
        self.close()
        self.deleteLater()
        self.pet.finish_game(self.kind, self.score)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.RightButton:
            self.finish()
            return
        if e.button() != Qt.LeftButton:
            return
        pos = e.position()
        for i in range(len(self.holes)):
            if self.hole_rect(i).contains(pos):
                self.hit(i)
                return

    def paintEvent(self, e):
        p = QPainter(self)
        k = self.k
        W, H = self.width(), self.height()
        p.setPen(Qt.NoPen)
        # 外框：深色木頭框＋裡面的地面（牙齒表面或草地）
        p.setBrush(QColor(60, 44, 36, 235))
        p.drawRoundedRect(QRectF(0, 0, W, H), 3 * k, 3 * k)
        ground = QColor(246, 240, 226) if self.kind == "bugs" else QColor(118, 168, 92)
        p.setBrush(ground)
        p.drawRoundedRect(QRectF(2 * k, 10 * k, W - 4 * k, H - 12 * k), 2 * k, 2 * k)
        if self.kind == "bugs":                                  # 牙齒表面的亮光
            p.setBrush(QColor(255, 255, 255, 170))
            p.drawRect(QRectF(5 * k, 12 * k, 10 * k, 2 * k))
        else:                                                   # 草叢一小撮一小撮
            p.setBrush(QColor(90, 140, 70))
            for gx in range(6, int(W / k) - 4, 9):
                p.drawRect(QRectF(gx * k, (H / k - 5) * k, k, 3 * k))
                p.drawRect(QRectF((gx + 2) * k, (H / k - 6) * k, k, 4 * k))
        # 上面一條：剩下的時間＋分數
        frac = self.left_frames() / (GAME_SECONDS * FPS)
        p.setBrush(QColor(40, 30, 24))
        p.drawRect(QRectF(3 * k, 3 * k, W * 0.55, 4 * k))
        p.setBrush(QColor(240, 196, 80) if frac > 0.25 else QColor(226, 80, 70))
        p.drawRect(QRectF(3 * k, 3 * k, W * 0.55 * frac, 4 * k))
        f = p.font()
        f.setPixelSize(int(7 * k))
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(246, 238, 214))
        p.drawText(QRectF(W * 0.58, 0, W * 0.42 - 3 * k, 10 * k), Qt.AlignRight | Qt.AlignVCenter, f"{self.score} 分")
        p.setPen(Qt.NoPen)
        for i, h in enumerate(self.holes):
            r = self.hole_rect(i)
            hole = QRectF(r.x() + 4 * k, r.bottom() - 9 * k, r.width() - 8 * k, 6 * k)
            p.setBrush(QColor(110, 74, 54) if self.kind == "bugs" else QColor(92, 66, 44))
            p.drawEllipse(hole)
            p.setBrush(QColor(60, 40, 30))
            p.drawEllipse(hole.adjusted(k, k, -k, 0))
            if h is None:
                continue
            rise = min(1.0, h["t"] / 4) if not h["hit"] else max(0.0, 1 - h["hit"] / 8)
            if self.kind == "bugs":
                pm = item_pm(f"{'bug_gold' if h['gold'] else 'bug'}_{(h['t'] // 6) % 2}", int(16 * k))
            else:
                pm = self.gold_cricket() if h["gold"] else item_pm("ing_cricket", int(16 * k))
            if pm.isNull():
                continue
            p.save()
            p.setClipRect(QRectF(r.x(), r.y() - 4 * k, r.width(), hole.center().y() - r.y() + 4 * k))
            if h["hit"]:
                p.setOpacity(rise)
            top = hole.center().y() - pm.height() * (0.25 + 0.75 * rise)
            p.drawPixmap(int(r.center().x() - pm.width() / 2), int(top), pm)
            if h["gold"] and self.kind == "cricket" and (h["t"] // 5) % 3 == 0:     # 金色蟋蟀會一閃一閃
                p.setBrush(QColor(255, 255, 230))
                p.drawRect(QRectF(r.center().x() + 3 * k, top + 2 * k, k, k))
            p.restore()
            if h["hit"]:                                       # 點到了：小星星
                p.setBrush(QColor(255, 236, 150))
                cx, cy = r.center().x(), hole.y() - 6 * k
                for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0), (0, 0)):
                    p.drawRect(QRectF(cx + dx * k * (1 + h["hit"] / 3) - k / 2, cy + dy * k * (1 + h["hit"] / 3) - k / 2, k, k))
        p.end()


class LaserDot(QWidget):
    """追紅點用的小紅點：跟著滑鼠走，滑鼠點擊會直接穿過去（不會擋到其他東西）"""
    def __init__(self, pet):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.pet = pet
        self.sz = max(12, int(SIZE * 0.22))
        self.setFixedSize(self.sz, self.sz)
        self.t, self.dim = 0, 0

    def follow(self, pos):
        self.t += 1
        self.move(int(pos[0] - self.sz / 2), int(pos[1] - self.sz / 2))
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        a = 0.35 if self.dim else 1.0
        s = self.sz
        p.setOpacity(a * (0.35 + 0.1 * math.sin(self.t * 0.4)))
        p.setBrush(QColor(255, 60, 60))
        p.drawEllipse(QRectF(0, 0, s, s))
        p.setOpacity(a)
        p.setBrush(QColor(240, 30, 40))
        p.drawEllipse(QRectF(s * 0.3, s * 0.3, s * 0.4, s * 0.4))
        p.setBrush(QColor(255, 220, 220))
        p.drawEllipse(QRectF(s * 0.42, s * 0.42, s * 0.16, s * 0.16))
        p.end()


# 成就徽章：(id, 名稱, 說明, 等級 0 銅／1 銀／2 金, 目標, 怎麼算)
MEDALS = ("bronze", "silver", "gold")
MEDAL_NAMES = ("銅", "銀", "金")
ACHV_GEMS = (5, 10, 20)
ACHIEVEMENTS = [
    ("cook1", "初次下廚", "煮出第 1 道料理", 0, 1, lambda pet: len([k for k in pet.adv["recipes"] if k in DISHES])),
    ("cook10", "料理研究家", "發現 {n} 道料理", 1, 10, lambda pet: len([k for k in pet.adv["recipes"] if k in DISHES])),
    ("cookall", "料理圖鑑大師", "發現全部 {n} 道料理（失敗的也算）", 2, len(DISHES),
     lambda pet: len([k for k in pet.adv["recipes"] if k in DISHES])),
    ("fish1", "第一條魚", "釣到第 1 條河魚", 0, 1, lambda pet: int(pet.adv.get("fish", 0))),
    ("fish30", "釣魚名人", "總共釣到 {n} 條河魚", 1, 30, lambda pet: int(pet.adv.get("fish", 0))),
    ("seed10", "光芽小幫手", "找到 {n} 顆迷路的光芽", 0, 10, lambda pet: int(pet.adv.get("seeds", 0))),
    ("seed60", "光芽守護者", "找到 {n} 顆迷路的光芽", 2, 60, lambda pet: int(pet.adv.get("seeds", 0))),
    ("trial4", "試煉挑戰者", "總共拿到 {n} 個試煉徽章", 0, 4, lambda pet: int(pet.adv.get("badges_total", 0))),
    ("trial20", "試煉達人", "總共拿到 {n} 個試煉徽章", 2, 20, lambda pet: int(pet.adv.get("badges_total", 0))),
    ("key5", "鑰匙收集者", "總共拿到 {n} 把小鑰匙", 1, 5, lambda pet: int(pet.adv.get("keys_total", 0))),
    ("chest1", "大寶箱開箱", "打開 {n} 個每週大寶箱", 2, 1, lambda pet: int(pet.adv.get("chests", 0))),
    ("map3", "地圖繪製家", "把桌面地圖全部點亮 {n} 次", 1, 3, lambda pet: int(pet.adv.get("maps_done", 0))),
    ("bond3", "好朋友", "任何一隻角色羈絆 Lv.{n}", 1, 3,
     lambda pet: max(bond_info(pet.affection(c))[0] for c in CHARACTERS)),
    ("bond6", "最好的夥伴", "任何一隻角色羈絆 Lv.{n}", 2, 6,
     lambda pet: max(bond_info(pet.affection(c))[0] for c in CHARACTERS)),
    ("craft1", "小工匠", "用合成台做出第 1 個配件", 0, 1,
     lambda pet: len([r for r in CRAFT_RECIPES if f"acc:{r}" in pet.adv.get("codex", {})])),
    ("craftall", "合成大師", "做出全部 {n} 種合成配件", 2, len(CRAFT_RECIPES),
     lambda pet: len([r for r in CRAFT_RECIPES if f"acc:{r}" in pet.adv.get("codex", {})])),
    ("wardrobe", "配件收藏家", "收集 {n} 個配件", 1, 20, lambda pet: len(pet.inventory())),
    ("game1", "小遊戲玩家", "玩 {n} 次小遊戲", 0, 1, lambda pet: int(pet.adv.get("games_played", 0))),
    ("game15", "小遊戲高手", "任何一個小遊戲拿到 {n} 分", 1, 15,
     lambda pet: max([int(v) for v in pet.adv.get("games", {}).values()] or [0])),
    ("fortune7", "聽石頭說話", "聽算命石說 {n} 次", 0, 7, lambda pet: int(pet.adv.get("fortunes", 0))),
    ("heart5", "愛心滿滿", "愛心上限變成 {n} 顆", 1, 5, lambda pet: int(pet.adv.get("hearts", 3))),
    ("codex60", "冒險圖鑑", "圖鑑收集 {n} 種東西", 2, 60, lambda pet: pet.codex_count()),
]
ACHV_BY_ID = {a[0]: a for a in ACHIEVEMENTS}


def achv_desc(a):
    return a[2].format(n=a[4])


class AchvDialog(MovableCard):
    """成就徽章：已經拿到的閃閃發亮，還沒拿到的顯示進度"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        got = pet.adv.get("achv", {})
        n = len([a for a in ACHIEVEMENTS if a[0] in got])
        lay = dialog_frame(self, f"成就徽章<br><span style='font-size:13px; font-weight:normal;'>已經拿到 {n} / {len(ACHIEVEMENTS)} 個・"
                                 f"銅 {ACHV_GEMS[0]}／銀 {ACHV_GEMS[1]}／金 {ACHV_GEMS[2]} 晶石</span>",
                           item_pm("medal_gold", 64), 440)
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 6, 0)
        v.setSpacing(4)
        self.rows = {}
        for a in ACHIEVEMENTS:
            aid, name, _d, tier, need, fn = a
            row = QHBoxLayout()
            ic = QLabel()
            ic.setPixmap(item_pm(f"medal_{MEDALS[tier] if aid in got else 'locked'}", 32))
            row.addWidget(ic)
            try:
                cur = int(fn(pet))
            except Exception:
                cur = 0
            if aid in got:
                tail = f"<span style='color:#3D7A55;'>{got[aid]} 拿到（{MEDAL_NAMES[tier]}）</span>"
            else:
                tail = f"<span style='color:#8A7A60;'>{min(cur, need)} / {need}</span>"
            lab = QLabel(f"<b>{name}</b>　<span style='color:#6A5A40; font-size:13px;'>{achv_desc(a)}</span><br>{tail}")
            lab.setTextFormat(Qt.RichText)
            row.addWidget(lab, 1)
            v.addLayout(row)
            self.rows[aid] = lab
        lay.addWidget(FitScroll(box, 0.6), 1)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, close)


class CountdownDialog(MovableCard):
    """倒數日：口試、考試、截止日…寵物每天早上告訴你還剩幾天（只存在自己電腦的設定檔）"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        lay = dialog_frame(self, "倒數日<br><span style='font-size:13px; font-weight:normal;'>"
                                 "每天第一次見面時，寵物會告訴你還剩幾天</span>", item_pm("calendar", 64), 400)
        self.box = QWidget()
        self.v = QVBoxLayout(self.box)
        self.v.setContentsMargins(0, 0, 6, 0)
        self.v.setSpacing(4)
        lay.addWidget(FitScroll(self.box, 0.4), 1)
        row = QHBoxLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("例如：口試、期末報告")
        self.name_edit.setMaxLength(20)
        row.addWidget(self.name_edit, 1)
        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_edit.setDate(QDate.currentDate().addDays(7))
        row.addWidget(self.date_edit)
        lay.addLayout(row)
        row2 = QHBoxLayout()                                 # v1.47：開始日（算進度條用，預設今天）
        row2.addWidget(QLabel("從哪一天開始準備："))
        self.start_edit = QDateEdit()
        self.start_edit.setCalendarPopup(True)
        self.start_edit.setDisplayFormat("yyyy-MM-dd")
        self.start_edit.setDate(QDate.currentDate())
        row2.addWidget(self.start_edit, 1)
        lay.addLayout(row2)
        add = QPushButton("新增")
        add.clicked.connect(lambda: self.add(self.name_edit.text(), self.date_edit.date().toString("yyyy-MM-dd"),
                                             self.start_edit.date().toString("yyyy-MM-dd")))
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, add, close)
        self.refresh()

    def refresh(self):
        self.bars = {}
        while self.v.count():
            it = self.v.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()
        items = countdown_items()
        if not items:
            tip = QLabel("還沒有倒數日。在下面輸入名稱和日期，按「新增」。")
            tip.setWordWrap(True)
            tip.setStyleSheet("color:#6A5A40; font-size: 13px;")
            self.v.addWidget(tip)
        for name, days, date in items:
            line = QWidget()
            h = QHBoxLayout(line)
            h.setContentsMargins(0, 0, 0, 0)
            lab = QLabel(f"<b>{countdown_text(name, days)}</b><br><span style='color:#6A5A40; font-size:12px;'>{date}</span>")
            lab.setTextFormat(Qt.RichText)
            col = QVBoxLayout()
            col.addWidget(lab)
            prog = countdown_progress(name, date)
            if prog is not None:                             # 進度條：準備了幾成
                bar = QProgressBar()
                bar.setRange(0, 100)
                bar.setValue(int(round(prog * 100)))
                bar.setFormat("已經過了 %p%")
                bar.setFixedHeight(16)
                bar.setStyleSheet("QProgressBar { border: 1px solid #B89A70; border-radius: 6px; background: #FFF7E6;"
                                  " text-align: center; font-size: 11px; color: #5A4632; }"
                                  " QProgressBar::chunk { background: #F2B65C; border-radius: 5px; }")
                col.addWidget(bar)
                self.bars[(name, date)] = bar.value()
            h.addLayout(col, 1)
            rm = secondary(QPushButton("刪除"))
            rm.clicked.connect(lambda _=False, n=name, dd=date: self.remove(n, dd))
            h.addWidget(rm)
            self.v.addWidget(line)
        self.v.addStretch()

    def add(self, name, date, start=None):
        name = str(name).strip()[:20]
        try:
            datetime.date.fromisoformat(date)
        except ValueError:
            return False
        try:
            start = datetime.date.fromisoformat(str(start)[:10]).isoformat() if start else datetime.date.today().isoformat()
        except ValueError:
            start = datetime.date.today().isoformat()
        start = min(start, date)
        if not name:
            self.pet.speak("倒數日要取個名字喔！", 3)
            return False
        items = list(S.get("countdowns") or []) + [{"name": name, "date": date, "start": start}]
        save_setting("countdowns", items)
        self.name_edit.clear()
        self.refresh()
        days = (datetime.date.fromisoformat(date) - datetime.date.today()).days
        self.pet.speak(f"記下來了：{countdown_text(name, days)}", 4)
        return True

    def remove(self, name, date):
        items = [c for c in (S.get("countdowns") or [])
                 if not (str(c.get("name", "")).strip()[:20] == name and str(c.get("date", ""))[:10] == date)]
        save_setting("countdowns", items)
        self.refresh()
        return True


def add_life_menu(menu, pet):
    """右鍵 → 生活提醒：護眼、久坐、日出日落、每日一句、倒數日"""
    lm = menu.addMenu("生活提醒（護眼・久坐・倒數日）")
    info = QAction(f"今天護眼 {quest_progress('eyes')} 次・起來走走 {quest_progress('stand')} 次", lm)
    info.setEnabled(False)
    lm.addAction(info)
    sit = QAction(f"已經連續用電腦 {max(0, int((time.time() - pet.sit_since) // 60))} 分鐘", lm)
    sit.setEnabled(False)
    lm.addAction(sit)
    if S["sun_react"] and pet.sun_times:
        sun = QAction(f"今天日出 {pet.sun_times.get('rise')}・日落 {pet.sun_times.get('set')}", lm)
        sun.setEnabled(False)
        lm.addAction(sun)
    hol = holiday_today()
    info2 = [f"今天是{HOLIDAY_NAMES[hol]}！" if hol and S["holiday_enabled"] else "",
             f"今天降雨機率 {pet.rain_chance()}%" if pet.rain_chance() is not None else "",
             f"筆電電量 {pet.battery[0]}%{'（充電中）' if pet.battery[1] else ''}" if pet.battery else "",
             "網路：斷線中" if pet.offline else ""]
    for t in [t for t in info2 if t]:
        a = QAction(t, lm)
        a.setEnabled(False)
        lm.addAction(a)
    eye = QAction(f"現在看遠方 {EYE_REST_SECONDS} 秒", lm)
    eye.setEnabled(not pet.eye_rest and not pet.hatch)
    eye.triggered.connect(pet.start_eye_rest)
    lm.addAction(eye)
    lm.addSeparator()
    for key, on_val, label in (("eye_minutes", 20, "護眼 20-20-20（每 20 分鐘提醒看遠方）"),
                               ("sit_minutes", 60, "久坐提醒（連續 60 分鐘提醒起來走走）"),
                               ("welcome_back", 10, "離開 10 分鐘就睡覺，回來說歡迎回來")):
        cur = float(S[key])
        a = QAction(label if cur in (0, on_val) else label.replace(str(on_val), f"{cur:g}"), lm, checkable=True)
        a.setChecked(cur > 0)
        a.triggered.connect(lambda on, k=key, v=on_val: save_setting(k, v if on else 0))
        lm.addAction(a)
    bw = float(S["battery_warn"])
    bat = QAction(f"筆電低電量提醒（{bw:g}% 以下）" if bw > 0 else "筆電低電量提醒（20% 以下）", lm, checkable=True)
    bat.setChecked(bw > 0)
    bat.triggered.connect(lambda on: save_setting("battery_warn", 20 if on else 0))
    lm.addAction(bat)
    for key, label in (("sun_react", "日出日落（大蛇丸天黑後比較有精神）"), ("morning_line", "每天第一次見面說一句鼓勵的話"),
                       ("holiday_enabled", "節日（聖誕帽、跨年煙火、新年紅包）"), ("net_react", "網路斷線時頭上冒「？」")):
        a = QAction(label, lm, checkable=True)
        a.setChecked(bool(S[key]))
        a.triggered.connect(lambda on, k=key: save_setting(k, bool(on)))
        lm.addAction(a)
    lm.addSeparator()
    for name, days, date in countdown_items()[:5]:
        prog = countdown_progress(name, date)
        a = QAction(countdown_text(name, days) + (f"（已經過了 {int(round(prog * 100))}%）" if prog is not None else ""), lm)
        a.setEnabled(False)
        lm.addAction(a)
    cd = QAction("新增／管理倒數日…", lm)
    cd.triggered.connect(lambda: show_dialog(CountdownDialog(pet)))
    lm.addAction(cd)
    lm.addSeparator()
    t3 = three_today()
    tt = QAction(f"每日三件事（{sum(t3['done'])} / {len(t3['items'])} 完成）" if t3["items"] else "每日三件事（寫下今天最重要的 3 件事）", lm)
    tt.triggered.connect(lambda: show_dialog(ThreeThingsDialog(pet)))
    lm.addAction(tt)
    if pet.nap_end:
        left = max(1, int((pet.nap_end - time.time()) // 60) + 1)
        nap = QAction(f"取消午睡鬧鐘（還有 {left} 分鐘）", lm)
        nap.triggered.connect(pet.stop_nap_alarm)
    else:
        nap = QAction(f"午睡 {NAP_MINUTES} 分鐘（時間到寵物叫你起床）", lm)
        nap.triggered.connect(lambda: pet.start_nap_alarm())
    lm.addAction(nap)
    return lm


# ======================= 寵物日記（每天的數字＋每週長條圖）、便條、say.txt 進階 =======================
# 日記只記「次數」（喝幾杯水、專注幾分鐘、摸幾次頭…），不記任何內容；只存在自己電腦的 local_state.json。
DIARY_KEYS = [("focus", "專注", "分鐘"), ("water", "喝水", "杯"), ("pet", "摸頭", "次"), ("feed", "餵點心", "次"), ("eyes", "護眼", "次"),
              ("stand", "起來走走", "次"), ("game", "小遊戲", "次"), ("fish", "釣魚", "條"), ("cook", "料理", "道"),
              ("gift", "禮物", "個")]
DIARY_UNITS = {k: (n, u) for k, n, u in DIARY_KEYS}
# 三張長條圖各自的顏色（在羊皮紙和奶油色底上都檢查過對比與色盲辨識）
DIARY_CHARTS = [("focus", "#2A8A68"), ("water", "#3D6FC9"), ("pet", "#C9486A")]
DIARY_DAYS = 60
WEEKDAY_NAMES = "一二三四五六日"
NOTE_PRESETS = [("10 分鐘後", 10), ("30 分鐘後", 30), ("1 小時後", 60), ("2 小時後", 120), ("指定時間", None)]
NOTE_MAX = 60
SAY_OPTION = re.compile(r"#(action|seconds)=(\S+)")


def archive_old_day(st):
    """換日的時候，把昨天的小計數和喝水收進日記（不然隔天就歸零了）"""
    today = datetime.date.today().isoformat()
    di = st.setdefault("diary", {})
    dd = st.get("daily", {})
    if dd.get("date") and dd["date"] != today:
        di.setdefault(dd["date"], {}).update({k: v for k, v in dd.items() if k != "date" and isinstance(v, (int, float))})
    w = st.get("water", {})
    if w.get("date") and w["date"] != today:
        di.setdefault(w["date"], {})["water"] = int(w.get("cups", 0))


def diary_snapshot(st, day):
    """某一天的數字：日記裡存的＋今天還在累加的"""
    iso = day.isoformat()
    out = dict(st.get("diary", {}).get(iso, {}))
    dd = st.get("daily", {})
    if dd.get("date") == iso:
        out.update({k: int(v) for k, v in dd.items() if k != "date" and isinstance(v, (int, float))})
    w = st.get("water", {})
    if w.get("date") == iso:
        out["water"] = int(w.get("cups", 0))
    fs = focus_rec(st, iso)
    if fs["rounds"] or fs["minutes"]:
        out["focus"], out["rounds"] = fs["minutes"], fs["rounds"]
    return out


def update_diary(day=None):
    """每分鐘：把今天的數字寫進日記，只留最近 60 天"""
    st = load_json(STATE_FILE, {})
    archive_old_day(st)
    day = day or datetime.date.today()
    di = st.setdefault("diary", {})
    snap = diary_snapshot(st, day)
    if snap:
        di[day.isoformat()] = snap
    cutoff = (day - datetime.timedelta(days=DIARY_DAYS)).isoformat()
    for old in [k for k in di if k < cutoff]:
        di.pop(old, None)
    save_json(STATE_FILE, st)
    return snap


def week_days(day=None):
    day = day or datetime.date.today()
    monday = day - datetime.timedelta(days=day.weekday())
    return [monday + datetime.timedelta(days=k) for k in range(7)]


def diary_week(day=None):
    """這一週（週一到週日）每天的數字"""
    st = load_json(STATE_FILE, {})
    return [(dd, diary_snapshot(st, dd)) for dd in week_days(day)]


def diary_totals(rows):
    tot = {}
    for _, snap in rows:
        for k, v in snap.items():
            tot[k] = tot.get(k, 0) + int(v)
    return tot


def diary_summary_text(rows):
    tot = diary_totals(rows)
    parts = []
    for k, name, unit in DIARY_KEYS:
        if not tot.get(k):
            continue
        if k == "focus" and tot.get("rounds"):
            parts.append(f"專注 {tot['rounds']} 輪・{tot[k]} 分鐘")
        else:
            parts.append(f"{name} {tot[k]} {unit}")
    return "、".join(parts) or "這週還沒有紀錄"


def parse_say(text):
    """say.txt 進階：#action=shine 做動作、#seconds=10 泡泡停幾秒，其他的字照常說出來"""
    opts = {k: v for k, v in SAY_OPTION.findall(text or "")}
    msg = " ".join(SAY_OPTION.sub(" ", text or "").split())[:200]
    if "seconds" in opts:
        try:
            opts["seconds"] = max(2.0, min(60.0, float(opts["seconds"])))
        except ValueError:
            opts.pop("seconds")
    return msg, opts


def note_due(choice_minutes, at_time=None, now=None):
    """便條什麼時候拿給你：幾分鐘後，或指定時間（比現在早就是明天那個時間）"""
    now = now or datetime.datetime.now()
    if choice_minutes:
        return now + datetime.timedelta(minutes=int(choice_minutes))
    h, m = at_time
    due = now.replace(hour=int(h), minute=int(m), second=0, microsecond=0)
    if due <= now:
        due += datetime.timedelta(days=1)
    return due


def pending_notes():
    return sorted(load_json(STATE_FILE, {}).get("notes", []), key=lambda n: n.get("at", 0))


class BarChart(QWidget):
    """一週七天的長條圖（一張圖只放一種數字）：細長條、圓頭、滑鼠移上去看數字"""
    def __init__(self, key, color, rows, today=None):
        super().__init__()
        self.key, self.color = key, QColor(color)
        self.name, self.unit = DIARY_UNITS[key]
        self.days = [dd for dd, _ in rows]
        self.values = [int(snap.get(key, 0)) for _, snap in rows]
        self.today = today or datetime.date.today()
        self.setMinimumSize(300, 128)
        self.setMouseTracking(True)

    def plot_rect(self):
        top = 26 + 14                                           # 標題下面再留一行給最高那根的數字
        return QRectF(8, top, self.width() - 16, self.height() - top - 22)

    def bar_rects(self):
        pr = self.plot_rect()
        top = max(self.values + [1])
        col = pr.width() / 7
        w = min(22.0, col * 0.5)
        out = []
        for i, v in enumerate(self.values):
            h = pr.height() * v / top
            out.append(QRectF(pr.x() + col * i + (col - w) / 2, pr.bottom() - h, w, h))
        return out

    def column_at(self, x):
        pr = self.plot_rect()
        i = int((x - pr.x()) // (pr.width() / 7))
        return i if 0 <= i < 7 else None

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        t = theme()
        ink, soft = QColor(t["text"]), QColor(t["text"])
        soft.setAlpha(150)
        f = p.font()
        f.setPixelSize(13)
        f.setBold(True)
        p.setFont(f)
        p.setPen(ink)
        p.drawText(QRectF(8, 0, self.width() - 16, 22), Qt.AlignLeft | Qt.AlignVCenter, f"{self.name}（{self.unit}）")
        f.setBold(False)
        p.setFont(f)
        p.drawText(QRectF(8, 0, self.width() - 16, 22), Qt.AlignRight | Qt.AlignVCenter, f"合計 {sum(self.values)} {self.unit}")
        pr = self.plot_rect()
        p.setPen(QPen(QColor(185, 174, 144), 1))
        p.drawLine(QPointF(pr.left(), pr.bottom() + 0.5), QPointF(pr.right(), pr.bottom() + 0.5))
        rects = self.bar_rects()
        best = max(range(7), key=lambda i: self.values[i]) if any(self.values) else None
        f.setPixelSize(11)
        p.setFont(f)
        for i, r in enumerate(rects):
            if self.values[i] > 0:
                rad = min(4.0, r.width() / 2, r.height())
                path = QPainterPath()                               # 上面圓頭、下面平的貼在底線
                path.moveTo(r.left(), r.bottom())
                path.lineTo(r.left(), r.top() + rad)
                path.quadTo(r.left(), r.top(), r.left() + rad, r.top())
                path.lineTo(r.right() - rad, r.top())
                path.quadTo(r.right(), r.top(), r.right(), r.top() + rad)
                path.lineTo(r.right(), r.bottom())
                path.closeSubpath()
                p.fillPath(path, self.color)
            is_today = self.days[i] == self.today
            if self.values[i] and (i == best or is_today):          # 只標最多的那天和今天
                p.setPen(ink)
                p.drawText(QRectF(r.center().x() - 30, r.top() - 15, 60, 14), Qt.AlignCenter, str(self.values[i]))
            fb = p.font()
            fb.setBold(is_today)
            p.setFont(fb)
            p.setPen(ink if is_today else soft)
            p.drawText(QRectF(r.center().x() - 20, pr.bottom() + 3, 40, 16), Qt.AlignCenter,
                       "今天" if is_today else WEEKDAY_NAMES[self.days[i].weekday()])
            fb.setBold(False)
            p.setFont(fb)
        p.end()

    def tip_text(self, i):
        dd = self.days[i]
        return f"週{WEEKDAY_NAMES[dd.weekday()]} {dd.month}/{dd.day}：{self.name} {self.values[i]} {self.unit}"

    def mouseMoveEvent(self, e):
        i = self.column_at(e.position().x())
        if i is None:
            QToolTip.hideText()
            return
        QToolTip.showText(e.globalPosition().toPoint(), self.tip_text(i), self)


class DiaryDialog(MovableCard):
    """寵物日記：這週每天喝水、專注、摸頭…的長條圖，可以看上一週"""
    def __init__(self, pet, day=None):
        super().__init__(None)
        self.pet = pet
        self.day = day or datetime.date.today()
        self.lay = dialog_frame(self, "寵物日記", item_pm("diary", 64), 440)
        self.title = next(lb for lb in self.findChildren(QLabel) if lb.text() == "寵物日記")
        self.body = QWidget()
        self.v = QVBoxLayout(self.body)
        self.v.setContentsMargins(0, 0, 6, 0)
        self.v.setSpacing(6)
        self.lay.addWidget(FitScroll(self.body, 0.62), 1)
        self.prev_btn = secondary(QPushButton("上一週"))
        self.prev_btn.clicked.connect(lambda: self.show_week(self.day - datetime.timedelta(days=7)))
        self.next_btn = secondary(QPushButton("下一週"))
        self.next_btn.clicked.connect(lambda: self.show_week(self.day + datetime.timedelta(days=7)))
        close = QPushButton("關閉")
        close.clicked.connect(self.reject)
        button_row(self.lay, self.prev_btn, self.next_btn, close)
        self.show_week(self.day)

    def show_week(self, day):
        self.day = day
        update_diary()
        rows = diary_week(day)
        days = [dd for dd, _ in rows]
        this_week = datetime.date.today() in days
        self.title.setText(f"寵物日記<br><span style='font-size:13px; font-weight:normal;'>"
                           f"{'這週' if this_week else '那一週'}（{days[0].month}/{days[0].day}～{days[-1].month}/{days[-1].day}）"
                           "・只記次數，不記內容</span>")
        self.next_btn.setEnabled(not this_week)
        while self.v.count():
            it = self.v.takeAt(0)
            if it.widget() is not None:
                it.widget().hide()                      # 先藏起來，不然刪掉前會跟新的疊在一起
                it.widget().deleteLater()
        summary = QLabel(diary_summary_text(rows))
        summary.setWordWrap(True)
        summary.setStyleSheet("font-size: 13px;")
        self.v.addWidget(summary)
        self.charts = {}
        for key, color in DIARY_CHARTS:
            ch = BarChart(key, color, rows)
            self.charts[key] = ch
            self.v.addWidget(ch)
        tot = diary_totals(rows)
        best = max(rows, key=lambda r: r[1].get("focus", 0))
        if best[1].get("focus"):
            tip = QLabel(f"這週最專心的一天：週{WEEKDAY_NAMES[best[0].weekday()]}（{best[1]['focus']} 分鐘）")
            tip.setStyleSheet("color:#6A5A40; font-size: 13px;")
            self.v.addWidget(tip)
        self.rows = rows
        self.totals = tot
        return rows


class NoteDialog(MovableCard):
    """便條：寫一句話，到時間寵物拿給你（只存在自己電腦）"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        lay = dialog_frame(self, "寫一張便條<br><span style='font-size:13px; font-weight:normal;'>"
                                 "到時間寵物會把便條拿給你</span>", item_pm("note", 64), 400)
        self.text_edit = QLineEdit()
        self.text_edit.setPlaceholderText("例如：記得把報告寄給老師")
        self.text_edit.setMaxLength(NOTE_MAX)
        lay.addWidget(self.text_edit)
        row = QHBoxLayout()
        self.when = QComboBox()
        for label, _m in NOTE_PRESETS:
            self.when.addItem(label)
        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm")
        self.time_edit.setTime(QTime.currentTime().addSecs(3600))
        self.time_edit.setEnabled(False)
        self.when.currentIndexChanged.connect(lambda i: self.time_edit.setEnabled(NOTE_PRESETS[i][1] is None))
        row.addWidget(self.when, 1)
        row.addWidget(self.time_edit)
        lay.addLayout(row)
        self.box = QWidget()
        self.v = QVBoxLayout(self.box)
        self.v.setContentsMargins(0, 0, 6, 0)
        self.v.setSpacing(4)
        lay.addWidget(FitScroll(self.box, 0.35), 1)
        add = QPushButton("貼上便條")
        add.clicked.connect(lambda: self.add(self.text_edit.text(), NOTE_PRESETS[self.when.currentIndex()][1],
                                             (self.time_edit.time().hour(), self.time_edit.time().minute())))
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, add, close)
        self.refresh()

    def refresh(self):
        while self.v.count():
            it = self.v.takeAt(0)
            if it.widget() is not None:
                it.widget().hide()                      # 先藏起來，不然刪掉前會跟新的疊在一起
                it.widget().deleteLater()
        notes = pending_notes()
        if not notes:
            tip = QLabel("還沒有便條。")
            tip.setStyleSheet("color:#6A5A40; font-size: 13px;")
            self.v.addWidget(tip)
        for n in notes:
            line = QWidget()
            h = QHBoxLayout(line)
            h.setContentsMargins(0, 0, 0, 0)
            at = datetime.datetime.fromtimestamp(n["at"])
            day = "今天" if at.date() == datetime.date.today() else f"{at.month}/{at.day}"
            lab = QLabel(f"<b>{day} {at:%H:%M}</b>　{html.escape(n['text'])}")
            lab.setTextFormat(Qt.RichText)
            lab.setWordWrap(True)
            h.addWidget(lab, 1)
            rm = secondary(QPushButton("撕掉"))
            rm.clicked.connect(lambda _=False, nid=n["id"]: self.remove(nid))
            h.addWidget(rm)
            self.v.addWidget(line)
        self.v.addStretch()

    def add(self, text, minutes, at_time=None, now=None):
        text = " ".join(str(text).split())[:NOTE_MAX]
        if not text:
            self.pet.speak("便條要寫點什麼喔！", 3)
            return None
        due = note_due(minutes, at_time, now)
        st = load_json(STATE_FILE, {})
        notes = st.get("notes", [])
        nid = max([int(n.get("id", 0)) for n in notes] + [0]) + 1
        notes.append({"id": nid, "text": text, "at": due.timestamp(), "made": time.time()})
        st["notes"] = notes
        save_json(STATE_FILE, st)
        self.text_edit.clear()
        self.refresh()
        self.pet.speak(f"收到！{due:%H:%M} 拿給你", 3)
        return nid

    def remove(self, nid):
        st = load_json(STATE_FILE, {})
        st["notes"] = [n for n in st.get("notes", []) if n.get("id") != nid]
        save_json(STATE_FILE, st)
        self.refresh()
        return True


# ======================= 視線跟著滑鼠、歡迎回來、小咪爬窗簾 =======================
EYE_BOXES = {"gecko": ((19, 27), (37, 45), 16, 22),     # (左眼 x 範圍, 右眼 x 範圍, 上, 下)，原圖 64×64 的座標
             "cat": ((20, 26), (38, 44), 16, 22),       # 小咪：只移動綠色眼睛裡的瞳孔
             "tooth": ((22, 30), (34, 42), 16, 24)}
GAZE_STATES = ("idle", "walk")
GAZE_NEAR, GAZE_FAR = 0.3, 700                          # 游標在正前方（SIZE 的 0.3 倍內）看你；太遠就不看
FACE_RANGE = 300                                        # 待機時游標在這麼近，就轉過來看
BACK_LINES = {"gecko": "歡迎回來！我剛剛睡了一覺", "cat": "喵～歡迎回來！（伸懶腰）",
              "tooth": "歡迎回來！我把自己擦得亮晶晶等你"}
CLIMB_CHANCE, CLIMB_COOLDOWN = 0.35, 5 * 60
CLIMB_RISE = (0.25, 0.45)                               # 爬螢幕高度的 25%～45%（不會高到摔傷）
CLIMB_HOLD = int(1.8 * FPS)
CLIMB_LINES = ["從這裡看好高喔～喵", "窗簾爬起來最好玩了！", "喵！我爬上來了～"]


def away_text(secs):
    """離開了多久：「25 分鐘」「1 小時 5 分鐘」"""
    m = max(1, int(secs // 60))
    return f"{m} 分鐘" if m < 60 else f"{m // 60} 小時" + (f" {m % 60} 分鐘" if m % 60 else "")


def shift_eyes(img, ref, boxes, dx, dy=0):
    """把眼睛（瞳孔）往左或右移 1 格；眼睛閉著或被擋住（跟待機圖不一樣）就回傳 None"""
    (lx0, lx1), (rx0, rx1), y0, y1 = boxes
    for x0, x1 in ((lx0, lx1), (rx0, rx1)):
        for y in range(y0, y1 + 1):
            if not (0 <= y + dy < img.height()):
                return None
            for x in range(x0, x1 + 1):
                if img.pixel(x, y + dy) != ref.pixel(x, y):
                    return None
    out = img.copy()
    for x0, x1 in ((lx0, lx1), (rx0, rx1)):
        for y in range(y0 + dy, y1 + dy + 1):
            xs = range(x0 + 1, x1 + 1) if dx > 0 else range(x0, x1)
            for x in xs:
                out.setPixel(x, y, img.pixel(x - dx, y))     # 最邊邊那一格保持原樣（眼白、綠色眼睛）
    return out


# ======================= 餵點心、心情與飽足度 =======================
FEED_SNACKS = {"gecko": ("ing_cricket", "蟋蟀", False), "cat": ("snack_can", "罐罐", False),
               "tooth": ("snack_milk", "牛奶", True)}           # (圖, 名字, 是不是用喝的)
FEED_PER_DAY = 3
FEED_LINES = {"gecko": "喀滋喀滋…蟋蟀最好吃了！", "cat": "呼嚕呼嚕…罐罐好香喵～", "tooth": "咕嚕咕嚕…喝牛奶，牙齒更堅固！"}
MUNCH_FRAMES = int(2.2 * FPS)
BITE_AT = (16, 32, 48)                      # 第幾格咬一口（咬三口吃完）
MOOD_START, MOOD_DECAY, FULL_DECAY = 70.0, 4.0, 6.0    # 一開始 70；每小時心情 -4、飽足度 -6
MOOD_GAP_HOURS = 3                          # 關機的時間最多只算 3 小時（不會一早起來就又餓又無聊）
HUNGRY_AT, BORED_AT = 25, 35
HUNGRY_AGAIN, BORED_AGAIN = 3 * 3600, 2 * 3600


def mood_label(mood):
    return "開心" if mood >= 70 else "普通" if mood >= 40 else "無聊"


def mood_now(entry, now=None):
    """心情、飽足度（0～100，隨時間慢慢下降；離上次紀錄最多只算 3 小時）"""
    now = time.time() if now is None else now
    entry = entry or {}
    hours = min(MOOD_GAP_HOURS, max(0.0, now - float(entry.get("t", now))) / 3600)
    clamp = lambda v: max(0.0, min(100.0, v))
    return {"mood": clamp(float(entry.get("mood", MOOD_START)) - hours * MOOD_DECAY),
            "full": clamp(float(entry.get("full", MOOD_START)) - hours * FULL_DECAY)}


# ======================= 節日（聖誕週、跨年、農曆新年）、筆電電量、網路斷線 =======================
# 農曆新年（初一）的國曆日期；表格用完之後就不會有農曆新年活動，記得往後補
LUNAR_NEW_YEAR = {2027: (2, 6), 2028: (1, 26), 2029: (2, 13), 2030: (2, 3), 2031: (1, 23), 2032: (2, 11),
                  2033: (1, 31), 2034: (2, 19), 2035: (2, 8), 2036: (1, 28)}
LUNAR_DAY_NAMES = {-1: "除夕", 0: "初一", 1: "初二", 2: "初三", 3: "初四", 4: "初五"}
RED_ENVELOPE_GEMS = {-1: 6, 0: 8, 1: 3, 2: 3, 3: 3, 4: 3}
HOLIDAY_NAMES = {"xmas": "聖誕週", "newyear": "跨年", "lunar": "農曆新年"}
HOLIDAY_ITEMS = {"xmas": "santa_hat", "lunar": "red_envelope"}
NEW_YEAR_HAT = "new_year_hat"                # v1.56 1 月 1 日戴一整天的原創新年小紅帽
XMAS_GEMS = 20
FIREWORK_FRAMES = 6 * FPS
XMAS_LINES = {"gecko": "聖誕快樂！守宮戴上聖誕帽，尾巴也想綁個蝴蝶結～",
              "cat": "聖誕快樂喵～聖誕帽好溫暖，禮物盒的紙箱可以給我嗎？",
              "tooth": "聖誕快樂！聖誕大餐吃完記得刷牙喔～"}
LUNAR_LINES = {"gecko": "新年快樂！守宮祝你今年順順利利，像我的尾巴一樣胖嘟嘟～",
               "cat": "新年快樂喵～恭喜發財，年夜飯的魚可以分我一口嗎？",
               "tooth": "新年快樂！年糕和糖果吃完一定要刷牙喔～"}
BATTERY_LOW_LINES = {"gecko": "電量剩 {pct}%…守宮要冬眠了，快幫電腦插電！",
                     "cat": "喵！電量只剩 {pct}%，快去拿充電線～",
                     "tooth": "電量剩 {pct}%！跟刷牙一樣，充電不能忘記喔"}
NET_CHECK_TIMES = 2                         # 連續兩次（20 秒）都沒網路才算斷線，不會閃一下就叫


def lunar_offset(day=None):
    """今天是農曆新年的第幾天（-1 除夕、0 初一 … 4 初五），不是就回傳 None"""
    day = day or datetime.date.today()
    ny = LUNAR_NEW_YEAR.get(day.year)
    if not ny:
        return None
    k = (day - datetime.date(day.year, *ny)).days
    return k if -1 <= k <= 4 else None


def holiday_today(day=None):
    """今天是什麼節日（每年自動算）：聖誕週 12/20～12/26、跨年 12/31～1/1、農曆新年 除夕～初五"""
    day = day or datetime.date.today()
    if day.month == 12 and 20 <= day.day <= 26:
        return "xmas"
    if (day.month, day.day) in ((12, 31), (1, 1)):
        return "newyear"
    if lunar_offset(day) is not None:
        return "lunar"
    return None


def battery_status():
    """筆電電量（Windows 的 GetSystemPowerStatus）：(百分比, 有沒有插電)；桌機、讀不到就是 None"""
    if sys.platform != "win32":
        return None
    try:
        import ctypes

        class SYSTEM_POWER_STATUS(ctypes.Structure):
            _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                        ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                        ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]
        s = SYSTEM_POWER_STATUS()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s)):
            return None
        if s.BatteryFlag & 128 or s.BatteryLifePercent > 100:      # 128 = 沒有電池（桌機）
            return None
        return int(s.BatteryLifePercent), s.ACLineStatus == 1
    except Exception:
        return None


def net_online():
    """Windows 自己知道的連線狀態（InternetGetConnectedState，不會連任何網站）；讀不到就是 None"""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        flags = ctypes.c_ulong(0)
        return bool(ctypes.windll.wininet.InternetGetConnectedState(ctypes.byref(flags), 0))
    except Exception:
        return None


# ======================= 圖片載入 =======================
STATES = ["idle", "walk", "sleep", "drag", "fall", "happy", "chase"]
FALLBACK = {"chase": "walk", "climb": "drag"}           # 爬窗簾：用兩手舉高抓住的樣子
FRAME_SRC = {}                                          # 縮放後的圖 → 原本的 png（移動眼睛時用原尺寸畫）


def frame_no(path):
    tail = path.stem.split("_")[-1]
    return int(tail) if tail.isdigit() else 0


class LazyFrames(Mapping):
    """一個造型資料夾的動作圖片：用到哪個動作才讀進來（v1.28 每隻角色 16 個動作 × 18 種造型，
    全部一開始就讀會多吃好幾百 MB 記憶體）。用起來跟 {動作: [圖, 圖…]} 一樣。"""

    def __init__(self, groups):
        self.groups = {st: sorted(files, key=frame_no) for st, files in groups.items()}
        self.cache = {}

    def __getitem__(self, state):
        if state not in self.cache:
            if state not in self.groups:
                raise KeyError(state)
            mode = Qt.FastTransformation if PIXEL_ART else Qt.SmoothTransformation
            frames = []
            for f in self.groups[state]:
                pm = QPixmap(str(f))
                if not pm.isNull():
                    frames.append(pm.scaled(SIZE, SIZE, Qt.KeepAspectRatio, mode))
                    FRAME_SRC[frames[-1].cacheKey()] = str(f)
            self.cache[state] = frames
        return self.cache[state]

    def __contains__(self, state):
        return state in self.groups

    def __iter__(self):
        return iter(self.groups)

    def __len__(self):
        return len(self.groups)


def load_folder(folder: Path):
    """讀取 <動作>_<編號>.png；新動作（例如 tail_wiggle_0.png）放進資料夾就會自動讀到（用到才真的讀圖）"""
    groups = {}
    for f in folder.glob("*.png"):
        state, _, num = f.stem.rpartition("_")
        if state and num.isdigit():
            groups.setdefault(state, []).append(f)
    return LazyFrames(groups)


def load_variants(char=None):
    """讀取一個角色的所有造型：sprites/<角色>/<造型>/；舊版的 sprites/<造型>/ 也支援"""
    variants, meta = {}, {}
    root = SPRITE_DIR / char if char and (SPRITE_DIR / char).is_dir() else SPRITE_DIR
    if not root.is_dir():
        return variants, meta
    flat = load_folder(root)
    if flat:
        variants["base"] = flat
    for sub in sorted(p for p in root.iterdir() if p.is_dir()):
        if sub.name in CHARACTERS or sub.name == "items":
            continue
        s = load_folder(sub)
        if s:
            variants[sub.name] = s
    meta = load_json(root / "meta.json", {})
    return variants, meta


EGG_FRAMES = ["egg_0", "egg_1", "egg_2", "egg_crack_0", "egg_crack_1", "egg_bottom", "egg_top"]
def in_quiet(spec, now=None):
    """安靜時段（例如 "23:00-08:00"，可以跨過半夜）：現在在裡面嗎？格式不對就當作沒設定"""
    try:
        a, b = [hhmm_min(x.strip()) for x in str(spec or "").split("-")]
    except ValueError:
        return False
    if a is None or b is None or a == b:
        return False
    now = now or datetime.datetime.now()
    m = now.hour * 60 + now.minute
    return a <= m < b if a < b else (m >= a or m < b)


def week_videos(cache, now=None, days=7):
    """記憶體裡看過的新影片 → 最近 days 天發布的（新的在前面）；只在記憶體裡算，不存檔"""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=datetime.timezone.utc)
    out = []
    for v in cache.values():
        try:
            pub = datetime.datetime.fromisoformat(str(v.get("published", "")).replace("Z", "+00:00"))
        except ValueError:
            continue
        if pub.tzinfo is None:
            pub = pub.replace(tzinfo=datetime.timezone.utc)
        if datetime.timedelta(0) <= now - pub <= datetime.timedelta(days=days):
            out.append(v)
    return sorted(out, key=lambda v: v.get("published", ""), reverse=True)


def us_big_moves(data, pct=None):
    """美股寶箱裡漲跌超過 pct % 的項目"""
    pct = float(S["us_big_move_pct"] if pct is None else pct)
    if pct <= 0:
        return []
    return [x for x in (data or {}).get("items", []) if abs(float(x.get("pct", 0))) >= pct]


def tsmc_open_hint(data):
    """用台積電 ADR 的換算價格和台股收盤比，說今天台積電「可能」開高還是開低（只是換算，不是投資建議）"""
    tsm = next((x for x in (data or {}).get("items", []) if x.get("code") == "TSM"), None)
    if not tsm:
        return ""
    adr = tsm.get("adr")
    if adr:
        prem = adr["premium"]
        guess = "可能開高" if prem > 0.5 else "可能開低" if prem < -0.5 else "可能在平盤附近"
        return (f"台積電 ADR 昨晚 {tsm['pct']:+.1f}%，換算台股約 {adr['per_share']:,.0f} 元"
                f"（比台股收盤{'高' if prem >= 0 else '低'} {abs(prem):.1f}%）→ 今天台積電{guess}"
                "\n（只是換算，不是投資建議）")
    guess = "可能開高" if tsm["pct"] > 0.5 else "可能開低" if tsm["pct"] < -0.5 else "可能在平盤附近"
    return f"台積電 ADR 昨晚 {tsm['pct']:+.1f}% → 今天台積電{guess}\n（只是換算，不是投資建議）"


# 時間感知：早上、晚上比較常做的動作（大蛇丸夜行性，跟另外兩隻相反）
TIME_MOVES = {
    "gecko": {"morning": ["yawn", "nap", "bask"], "night": ["hunt", "drink", "tongue", "exercise"]},
    "cat":   {"morning": ["wave", "stretch", "exercise"], "night": ["stretch", "doze", "loaf"]},
    "tooth": {"morning": ["wave", "exercise", "shine"], "night": ["brush", "floss", "zone"]},
}


def time_period(now=None):
    """早上 6～10 點 morning、晚上 21 點～凌晨 2 點 night，其他時間空字串"""
    h = (now or datetime.datetime.now()).hour
    return "morning" if 6 <= h < 10 else "night" if h >= 21 or h < 2 else ""


# 今日小地圖：每個任務是一個原創的「地點」（名字、在地圖上的位置、顏色）
COMPASS_PLACES = [
    ("water", "清泉", (0.14, 0.30), "#4A90D9"), ("focus", "專注之塔", (0.34, 0.18), "#8A5AB8"),
    ("words", "語言書庫", (0.56, 0.22), "#3F7F5F"), ("pet", "羈絆草原", (0.80, 0.30), "#D0607A"),
    ("eyes", "遠望台", (0.88, 0.60), "#4AA0A0"), ("fish", "河邊釣點", (0.66, 0.76), "#3070B0"),
    ("cook", "營火廚房", (0.44, 0.62), "#D0703A"), ("seed", "光芽森林", (0.22, 0.74), "#5A9A3A"),
    ("gift", "寶物洞窟", (0.10, 0.56), "#A07A30"), ("feed", "點心小屋", (0.32, 0.44), "#C08050"),
    ("game", "遊戲廣場", (0.62, 0.46), "#B05A9A"), ("stand", "散步小徑", (0.80, 0.82), "#7A8A40"),
]


def compass_visits(st=None, day=None):
    """今天去過哪些地點（照任務進度）→ [(id, 名字, 位置, 顏色, 次數)]；設定關掉的功能不畫"""
    st = st if st is not None else load_json(STATE_FILE, {})
    out = []
    for qid, name, pos, col in COMPASS_PLACES:
        need = QUEST_NEEDS.get(qid)
        if need and not S.get(need):
            continue
        out.append((qid, name, pos, col, quest_progress(qid, st, day)))
    return out


HATCH_SWITCH = 120          # 第幾格換成新角色（30 FPS → 4 秒）
HATCH_END = 185

# 切換角色的換場動畫（每次隨機挑一個，不會連續兩次一樣）；switch＝第幾格換成新角色，end＝第幾格結束
TRANSITIONS = {
    "egg":    {"name": "孵蛋", "switch": HATCH_SWITCH, "end": HATCH_END},
    "smoke":  {"name": "煙霧變身", "switch": 42, "end": 96},
    "portal": {"name": "傳送門", "switch": 70, "end": 132},
    "beam":   {"name": "光束傳送", "switch": 56, "end": 112},
    "ruins":  {"name": "遺跡光陣", "switch": 66, "end": 130},
    "box":    {"name": "紙箱驚喜", "switch": 70, "end": 130},       # v1.30
    "bubble": {"name": "肥皂泡泡", "switch": 66, "end": 120},
    "flip":   {"name": "翻牌", "switch": 40, "end": 92},
    "campfire":  {"name": "營火燒旺", "switch": 64, "end": 128},     # v1.40
    "scroll":    {"name": "地圖卷軸", "switch": 56, "end": 116},
    "parachute": {"name": "降落傘", "switch": 34, "end": 150},
    "magic_hat": {"name": "魔術帽", "switch": 62, "end": 124},      # v1.47
    "stage":     {"name": "舞台布幕", "switch": 52, "end": 112},
    "star_iris": {"name": "星星遮罩", "switch": 44, "end": 98},
    "mosaic":    {"name": "像素馬賽克", "switch": 40, "end": 84},     # v1.50
    "thunder":   {"name": "打雷閃光", "switch": 46, "end": 96},
    "ink":       {"name": "墨水滴", "switch": 50, "end": 110},
    "umbrella":  {"name": "雨傘轉一圈", "switch": 48, "end": 100},     # v1.51
    "hourglass": {"name": "沙漏", "switch": 56, "end": 108},
    "firework":  {"name": "煙火", "switch": 54, "end": 112},
    "tv_static": {"name": "電視雜訊", "switch": 44, "end": 96},       # v1.52
    "blinds":    {"name": "百葉窗", "switch": 40, "end": 88},
    "dice":      {"name": "骰子", "switch": 58, "end": 112},
    "leaf_whirl": {"name": "落葉旋風", "switch": 50, "end": 104},    # v1.53
    "fall_hole": {"name": "掉進洞", "switch": 52, "end": 100},
    "sprout_bloom": {"name": "種子發芽", "switch": 56, "end": 108},
    "walk_out_in": {"name": "走出走進", "switch": 40, "end": 84},     # v1.54
    "mirror_flip": {"name": "鏡子翻轉", "switch": 50, "end": 104},
    "balloon_fly": {"name": "氣球飛走", "switch": 48, "end": 110},
    "photo_flash": {"name": "拍照閃光", "switch": 44, "end": 106},   # v1.55
    "stamp_press": {"name": "蓋印章", "switch": 46, "end": 100},
    "page_turn": {"name": "翻書頁", "switch": 52, "end": 108},
    "puzzle": {"name": "拼圖", "switch": 46, "end": 104},            # v1.56
    "washer": {"name": "洗衣機", "switch": 50, "end": 108},
    "fortune_sticks": {"name": "抽籤筒", "switch": 52, "end": 110},
    "gacha": {"name": "扭蛋機", "switch": 54, "end": 108},             # v1.57
    "countdown": {"name": "跨年倒數", "switch": 50, "end": 100},
    "curtain": {"name": "窗簾拉開", "switch": 46, "end": 98},
    "tent_swap": {"name": "帳篷換人", "switch": 44, "end": 96},       # v1.58
    "smoke_ring": {"name": "營火煙圈", "switch": 48, "end": 100},
    "yarn_ball": {"name": "毛線球", "switch": 50, "end": 104},
}


def load_egg():
    mode = Qt.FastTransformation if PIXEL_ART else Qt.SmoothTransformation
    eggs = {}
    for name in EGG_FRAMES:
        pm = QPixmap(str(SPRITE_DIR / "items" / f"{name}.png"))
        if not pm.isNull():
            eggs[name] = pm.scaled(SIZE, SIZE, Qt.KeepAspectRatio, mode)
    return eggs


def draw_fallback(p: QPainter, frame: int):
    """找不到 sprites 時畫一個簡單的圓形，避免程式空白"""
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(BODY_COLOR.darker(150), 3))
    p.setBrush(BODY_COLOR)
    bob = 3 * math.sin(frame * 0.12)
    p.drawEllipse(QRectF(SIZE * 0.2, SIZE * 0.35 + bob, SIZE * 0.6, SIZE * 0.6))


# ======================= 寵物視窗 =======================
# ======================= 寵物買房基金（模擬股票交易遊戲）=======================
# 計算（抓證交所資料、挑股票、算手續費、每週復盤和學習）在 house_fund.py；這裡是畫面。
HOUSE_DIR = APP_DIR / "house_fund"                 # 遊戲存檔（只放本機，不會 commit、更新也不會蓋掉）
PHONE_FILE = APP_DIR / "phone_token.json"           # 手機通知的代碼和密碼（只放本機，不會 commit、更新也不會蓋掉）
HOUSE_UP, HOUSE_DOWN, HOUSE_FLAT = "#D6303A", "#1E9A4A", "#777777"     # 跟台股一樣：紅漲綠跌
HOUSE_STOCK, HOUSE_CASH = "#2F6FA8", "#B9791A"      # 資產總覽：股票藍、現金金黃（紅綠只用在漲跌）
QUOTE_SEC, RETRY_QUOTE_MS = 30, 4000                # 資產總覽開著、股市開盤時，幾秒問一次股價；剛打開就連不到，幾毫秒後再試
HOUSE_NOTE = "模擬交易遊戲（遊戲幣），不會真的下單，也不是投資建議｜資料來源：臺灣證券交易所"
HOUSE_LOAD = "第一次大約 12 分鐘；證交所忙的話會自己放慢，可能要半小時"
HOUSE_WHY = {"nodata": "證交所的資料還在下載，今天先休息",
             "money": "錢不夠買任何候選股票的 1 股，今天先休息",
             "noquote": "看好的股票都買不到（漲停或沒有報價），今天先休息",
             "low": "最看好的股票，平均也賺不過買賣成本，今天先休息",
             "us": f"美股保險：S&P 500 低於最近 {house_fund.US_AVG} 天的平均，今天先不買新的"}
HOUSE_NO_MODEL = "找不到模型檔 house_model.json：請按右鍵 → 設定 → 立即檢查更新，或重新下載程式。模型檔回來以前，買房基金先暫停"


def house_cfg():
    return {"discount": float(S["house_fee_discount"]), "fee_min": int(S["house_fee_min"]),
            "slip": float(S["house_slippage_pct"]) / 100, "margin": float(S["house_rest_margin"]),
            "strategy": str(S.get("house_strategy") or "auto"), "us": bool(S.get("house_us_insurance")),
            "slots": 1 if str(S.get("house_slots")) == "1" else 2}


US_NOTE = "模擬交易遊戲（遊戲幣），不會真的下單，也不是投資建議｜資料來源：Yahoo Finance"


def us_cfg():
    slots = str(S.get("us_house_slots"))
    return {"slots": int(slots) if slots in ("1", "2", "3") else house_us.SLOTS, "guard": bool(S["us_house_guard"]),
            "fee_pct": float(S["us_house_fee_pct"]) / 100, "fee_usd": float(S["us_house_fee_usd"])}


def us_view(pet):
    """美股支線的畫面資料；還沒有存檔的時候用空白的"""
    return pet.house_us.view or house_us.blank_view(house_fund.now_tw())


def us_total(pet):
    return pet.house_us.overview()["total"]


def usd_color(v):
    return HOUSE_UP if v >= 0.005 else HOUSE_DOWN if v <= -0.005 else HOUSE_FLAT


def usd_html(v, pct=None, size=0):
    """「+US$3.25（+0.33%）」：紅漲綠跌，一定有正負號"""
    text = house_us.usd(v, True) + ("" if pct is None else f"（{pct_text(pct)}）")
    return f"<span style='color:{usd_color(v)}; font-weight:bold;{f' font-size:{size}px;' if size else ''}'>{text}</span>"


def tw_when(at):
    """「20261224 23:30」→「12/24（四）23:30」"""
    return f"{house_fund.day_label(at[:8])}{at[9:]}"


def house_note():
    """卡片最下面的小字；打開美股保險才會用到 Yahoo Finance"""
    return HOUSE_NOTE + ("、Yahoo Finance（S&P 500）" if S["house_us_insurance"] else "")


def strat_name(key):
    return (house_fund.STRAT.get(key) or house_fund.STRAT[house_fund.DEFAULT_STRATEGY])["name"]


def money_color(v):
    return HOUSE_UP if v > 0.5 else HOUSE_DOWN if v < -0.5 else HOUSE_FLAT


def discount_text(d):
    d = float(d)
    return "不打折" if d >= 1 else f"{d * 10:g} 折"


def house_total(pet):
    """現在一共有多少錢：現金＋股票現值（跟資產總覽一樣）"""
    return pet.house.overview()["total"]


def house_view(pet):
    """買房基金的畫面資料；還沒有存檔的時候用空白的。下載進度是即時的（第一次下載要好幾分鐘，中間不會存檔）"""
    now = house_fund.now_tw()
    return dict(pet.house.view or house_fund.blank_view(now), _fetched=pet.house.fetched(now), _us=pet.house.us_now(now))


def _grid_pm(w, h, draw, scale):
    img = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    q = QPainter(img)
    q.setRenderHint(QPainter.Antialiasing, False)
    draw(q)
    q.end()
    return QPixmap.fromImage(img).scaled(w * scale, h * scale, Qt.KeepAspectRatio, Qt.FastTransformation)


def _poly(q, color, pts, outline=None):
    q.setPen(QPen(QColor(outline), 1) if outline else Qt.NoPen)
    q.setBrush(QColor(color))
    q.drawPolygon(QPolygonF([QPointF(x, y) for x, y in pts]))


def plane_pixmap(scale=3):
    """原創像素紙飛機（24×16 格，機頭朝右）"""
    def draw(q):
        _poly(q, "#E4DCCB", [(9, 8), (22, 8), (4, 13)])                  # 下面的機翼（陰影）
        _poly(q, "#CFC5B1", [(9, 8), (22, 8), (11, 10)])                 # 中間的摺線
        _poly(q, "#FFFDF6", [(1, 3), (22, 8), (9, 8)])                   # 上面的機翼
        _poly(q, "#E85A4F", [(5, 4), (15, 6), (15, 7), (5, 5)])          # 紅色條紋
        q.setPen(QPen(QColor("#6B5B4E"), 1))
        q.setBrush(Qt.NoBrush)
        q.drawPolyline(QPolygonF([QPointF(1, 3), QPointF(22, 8), QPointF(4, 13), QPointF(9, 8), QPointF(1, 3)]))
    return _grid_pm(24, 16, draw, scale)


def house_pixmap(stage, scale=4):
    """蓋房子的 7 個階段（原創像素圖，48×36 格）：空地 → 打地基 → 蓋牆壁 → 蓋屋頂 → 裝門窗 → 小花園 → 搬進新家"""
    def draw(q):
        f = q.fillRect
        f(0, 30, 48, 6, QColor("#5E9A44"))
        f(0, 30, 48, 1, QColor("#7DBA5A"))
        for x in range(1, 48, 5):
            f(x, 29, 1, 1, QColor("#7DBA5A"))                              # 小草
        if stage == 0:
            f(14, 31, 20, 2, QColor("#9C7A55"))                            # 翻過的土
            f(9, 21, 1, 9, QColor("#8B5A2B"))                              # 木樁＋木牌
            f(5, 20, 9, 5, QColor("#8B5A2B"))
            f(6, 21, 7, 3, QColor("#D9B26F"))
            f(8, 22, 3, 1, QColor("#8B5A2B"))
            for x, y in ((18, 30), (25, 31), (31, 30)):
                f(x, y, 2, 1, QColor("#A9A39A"))
        if stage >= 1:
            f(11, 27, 27, 3, QColor("#A9A39A"))                            # 地基
            f(11, 27, 27, 1, QColor("#C9C3B8"))
            for x in range(13, 37, 6):
                f(x, 28, 1, 2, QColor("#8E887F"))
        if stage >= 2:
            f(13, 15, 23, 12, QColor("#E8C9A0"))                           # 牆壁
            for y in range(17, 27, 3):
                f(13, y, 23, 1, QColor("#D8B486"))
            f(13, 15, 1, 12, QColor("#8A6A4A"))
            f(35, 15, 1, 12, QColor("#8A6A4A"))
            if stage == 2:
                for x in (11, 37):                                         # 鷹架
                    f(x, 12, 1, 15, QColor("#C08A4A"))
                f(10, 14, 4, 1, QColor("#C08A4A"))
                f(35, 14, 4, 1, QColor("#C08A4A"))
        if stage >= 3:
            if stage >= 6:
                f(30, 6, 3, 6, QColor("#9B5A45"))                          # 煙囪
                for i, (x, y) in enumerate(((31, 3), (33, 1), (30, 0))):
                    f(x, y, 2 - (i == 2), 2 - (i == 2), QColor("#E6E6E6"))
            _poly(q, "#C8553D", [(10, 16), (24, 5), (39, 16)])             # 屋頂
            f(10, 16, 30, 1, QColor("#8E3426"))
            for x in range(15, 35, 5):
                f(x, 13, 1, 3, QColor("#A8432F"))
        if stage >= 4:
            f(22, 20, 5, 7, QColor("#7A4A2A"))                             # 門
            f(25, 23, 1, 1, QColor("#F2C14E"))
            light = QColor("#FFE08A") if stage >= 6 else QColor("#9FD3F0")
            for x in (15, 29):                                             # 窗戶
                f(x, 18, 5, 4, QColor("#FFFFFF"))
                f(x + 1, 19, 3, 2, light)
        if stage >= 5:
            for x in range(1, 47, 3):                                      # 籬笆
                if not 10 <= x <= 38:
                    f(x, 26, 1, 4, QColor("#F4E9D8"))
            f(0, 27, 10, 1, QColor("#F4E9D8"))
            f(39, 27, 9, 1, QColor("#F4E9D8"))
            for x, c in ((3, "#F06292"), (6, "#FFD54F"), (41, "#F06292"), (45, "#FFD54F")):
                f(x, 29, 1, 1, QColor(c))                                  # 小花
            f(43, 19, 2, 8, QColor("#8B5A2B"))                             # 小樹
            f(40, 13, 8, 7, QColor("#4E9A3E"))
            f(41, 12, 6, 1, QColor("#4E9A3E"))
            f(42, 14, 2, 2, QColor("#6CB85A"))
        if stage >= 6:
            for dy, row in enumerate((".X.X.", "XXXXX", ".XXX.", "..X..")):     # 屋頂上的愛心
                for dx, ch in enumerate(row):
                    if ch == "X":
                        f(22 + dx, dy, 1, 1, QColor("#E8505B"))
    return _grid_pm(48, 36, draw, scale)


class HouseBar(QWidget):
    """買房基金進度條：照「翻倍」分段（1 千、2 千、5 千、1 萬、2 萬、5 萬、10 萬）"""
    def __init__(self, value, parent=None):
        super().__init__(parent)
        self.value = value
        self.setMinimumSize(320, 46)

    def set_value(self, value):
        self.value = value
        self.update()

    def sizeHint(self):
        return QSize(380, 46)

    def paintEvent(self, e):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        left, right, top, h = 10, self.width() - 10, 8, 12
        w = right - left
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#E3D9BD"))
        p.drawRoundedRect(QRectF(left, top, w, h), 6, 6)
        k = house_fund.progress(self.value)
        if k > 0:
            p.setBrush(QColor(t["btn"]))
            p.drawRoundedRect(QRectF(left, top, max(h, w * k), h), 6, 6)
        f = QFont(self.font())
        f.setPixelSize(11)
        p.setFont(f)
        reached = house_fund.stage_of(self.value)
        for i, (v, _) in enumerate(house_fund.STAGES):
            x = left + w * house_fund.progress(v) if v > house_fund.START_CASH else left
            p.setPen(QPen(QColor(t["border"]), 1))
            p.setBrush(QColor("#E0A82E") if i <= reached and self.value >= v else QColor("#FFFDF6"))
            p.drawEllipse(QPointF(x, top + h / 2), 5, 5)
            p.setPen(QColor(t["text"]))
            label = house_fund.STAGE_SHORT[i]
            tw = QFontMetrics(f).horizontalAdvance(label)
            p.drawText(QPointF(min(max(x - tw / 2, 0), self.width() - tw), top + h + 18), label)
        p.end()


class PaperPlane(QWidget):
    """11:00 選股：一架紙飛機從螢幕另一邊飛過來，飛到寵物身邊攤開，變成「今日選股卡」（不是寶箱）"""
    FLY, UNFOLD = 66, 16

    def __init__(self, pet, on_done):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.pet, self.on_done = pet, on_done
        self.pm = plane_pixmap(max(2, min(4, round(SIZE / 28))))
        self.setFixedSize(self.pm.width() + 12, self.pm.height() + 12)
        geo = pet.screen_geo()
        tx, ty = pet.x() + SIZE / 2, pet.y() + TOP
        from_left = tx > geo.center().x()
        if not from_left:
            self.pm = self.pm.transformed(QTransform().scale(-1, 1))
        self.p0 = QPointF(geo.left() - self.width() if from_left else geo.right() + 1, max(geo.top(), ty - SIZE * 2.5))
        self.p2 = QPointF(tx - self.width() / 2, max(geo.top(), ty - self.height() * 0.8))
        self.p1 = QPointF((self.p0.x() + self.p2.x()) / 2, max(geo.top(), min(self.p0.y(), self.p2.y()) - SIZE))
        self.t = 0
        self.done = False
        self.move(self.p0.toPoint())
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)

    def tick(self):
        self.t += 1
        if self.t <= self.FLY:
            u = self.t / self.FLY
            e = 1 - (1 - u) ** 2
            x = (1 - e) ** 2 * self.p0.x() + 2 * (1 - e) * e * self.p1.x() + e ** 2 * self.p2.x()
            y = (1 - e) ** 2 * self.p0.y() + 2 * (1 - e) * e * self.p1.y() + e ** 2 * self.p2.y()
            self.move(int(x), int(y + math.sin(self.t * 0.35) * 4 * (1 - u)))
        elif self.t == self.FLY + 1:
            self.pet.set_state("happy", 1.6)
        if self.t >= self.FLY + self.UNFOLD:
            self.finish()
            return
        self.update()

    def finish(self):
        if self.done:
            return
        self.done = True
        self.timer.stop()
        self.close()
        self.deleteLater()
        self.on_done()

    def paintEvent(self, e):
        p = QPainter(self)
        if self.t <= self.FLY:
            p.drawPixmap(6, 6, self.pm)
        else:                                                    # 攤開：紙張變大、摺線慢慢消失
            k = (self.t - self.FLY) / self.UNFOLD
            w, h = self.width() * (0.45 + 0.55 * k), self.height() * (0.35 + 0.65 * k)
            r = QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)
            p.setOpacity(1 - 0.5 * k)
            p.setPen(QPen(QColor("#6B5B4E"), 2))
            p.setBrush(QColor("#FFFDF6"))
            p.drawRect(r)
            p.setPen(QPen(QColor(207, 197, 177, int(255 * (1 - k))), 1))
            p.drawLine(r.topLeft(), r.bottomRight())
            p.drawLine(r.topRight(), r.bottomLeft())
        p.end()


class SettleFx(QWidget):
    """10:00 賣出：寵物頭上撥算盤「叮！」→ 賺錢的話金幣掉進小房子，賠錢的話小房子下小雨"""
    ABACUS, RESULT = 30, 48

    def __init__(self, pet, pnl, stage, on_done):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.pet, self.pnl, self.on_done = pet, pnl, on_done
        self.s = max(2, min(4, round(SIZE / 32)))
        self.house = house_pixmap(stage, self.s)
        self.setFixedSize(max(self.house.width() + 20, 30 * self.s), self.house.height() + 18 * self.s)
        geo = pet.screen_geo()
        x = int(pet.x() + SIZE / 2 - self.width() / 2)
        y = max(geo.top(), pet.y() + TOP - self.height())
        self.move(min(max(geo.left(), x), geo.right() - self.width()), y)
        self.t = 0
        self.done = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)

    def tick(self):
        self.t += 1
        if self.t == self.ABACUS:
            self.pet.set_state("happy" if self.pnl >= 0 else "idle", 1.5)
        if self.t >= self.ABACUS + self.RESULT:
            self.finish()
            return
        self.update()

    def finish(self):
        if self.done:
            return
        self.done = True
        self.timer.stop()
        self.close()
        self.deleteLater()
        self.on_done()

    def paintEvent(self, e):
        p = QPainter(self)
        s = self.s
        W, H = self.width(), self.height()
        if self.t < self.ABACUS:                                  # 算盤：外框、3 根桿子、珠子滑來滑去
            ax, ay, aw, ah = W / 2 - 13 * s, H - 16 * s, 26 * s, 14 * s
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#8B5A2B"))
            p.drawRect(QRectF(ax, ay, aw, ah))
            p.setBrush(QColor("#F4E9D8"))
            p.drawRect(QRectF(ax + s, ay + s, aw - 2 * s, ah - 2 * s))
            p.setBrush(QColor("#8B5A2B"))
            p.drawRect(QRectF(ax + s, ay + 5 * s, aw - 2 * s, s))
            for r in range(3):
                cy = ay + (2.5 + r * 4) * s if r == 0 else ay + (6.5 + (r - 1) * 3.5) * s
                p.setBrush(QColor("#B08A5A"))
                p.drawRect(QRectF(ax + s, cy, aw - 2 * s, max(1, s // 2)))
                for b in range(4):
                    shift = ((self.t // 4 + r + b) % 3 == 0) * 3 * s
                    bx = ax + (3 + b * 5) * s + shift
                    p.setBrush(QColor("#D6303A") if r == 0 else QColor("#3D2A1E"))
                    p.drawRect(QRectF(bx, cy - s, 2 * s, 2 * s))
            if self.t > self.ABACUS - 10:
                self._ding(p)
        else:
            k = self.t - self.ABACUS
            hx, hy = (W - self.house.width()) / 2, H - self.house.height()
            p.drawPixmap(int(hx), int(hy), self.house)
            if k < 12:
                self._ding(p)
            if self.pnl > 0.5:                                    # 金幣掉進房子
                for i in range(5):
                    tt = k - i * 6
                    if 0 <= tt < 20:
                        cx = W / 2 + (i - 2) * 4 * s
                        cy = tt / 20 * (hy + self.house.height() * 0.4)
                        p.setPen(QPen(QColor("#A8741A"), max(1, s // 2)))
                        p.setBrush(QColor("#F2C14E"))
                        p.drawEllipse(QPointF(cx, cy), 2.2 * s, 2.2 * s)
            elif self.pnl < -0.5:                                 # 小雨雲
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#9AA3AD"))
                for dx, r in ((-5, 4), (0, 5), (5, 4)):
                    p.drawEllipse(QPointF(W / 2 + dx * s, 5 * s), r * s, r * s * 0.8)
                p.setBrush(QColor("#5AA0E0"))
                for i in range(6):
                    dy = ((k * 2 + i * 7) % 24) * s * 0.6
                    p.drawRect(QRectF(W / 2 + (i - 2.5) * 3 * s, 9 * s + dy, max(1, s // 2), 2 * s))
        p.end()

    def _ding(self, p):
        f = QFont(self.font())
        f.setPixelSize(5 * self.s)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor("#B8862E"))
        p.drawText(QRectF(0, 0, self.width(), 7 * self.s), Qt.AlignCenter, "叮！")


def house_label(text, size=14, color=None):
    lbl = QLabel(text)
    lbl.setTextFormat(Qt.RichText)
    lbl.setWordWrap(True)
    lbl.setStyleSheet(f"font-size: {size}px;" + (f" color: {color};" if color else ""))
    return lbl


def stock_title(code, name):
    return (f"<span style='font-size:30px; font-weight:bold;'>{html.escape(str(code))}</span>&nbsp;&nbsp;"
            f"<span style='font-size:21px; font-weight:bold;'>{html.escape(str(name))}</span>")


def bullet_html(items):
    return "<br>".join(f"・{html.escape(str(x))}" for x in items)


def house_buttons(dlg, lay, pet, line="tw"):
    more = secondary(QPushButton("看買房基金"))
    more.clicked.connect(lambda: (dlg.accept(), open_house(pet, line)))
    ok = QPushButton("知道了")
    ok.clicked.connect(dlg.accept)
    note = house_label(US_NOTE if line == "us" else house_note(), 11, "#A08878")
    lay.addWidget(note)
    button_row(lay, more, ok)


def old_years():
    """模型沒學過的那次考試是哪幾年；換了新模型、還沒重考就是空的"""
    o = house_fund.old_exam()
    return f"{o['first']}～{o['last']} 年" if o else ""


def gain_text(x):
    """選股卡：過去十年，模型的第 1 個選擇抱 20 天平均漲多少（不是這一支的預測）；模型沒學過的年份也寫出來，比較不會太期待"""
    if x.get("gain") is None:
        return ""
    text = (f"過去十年，模型每天的第 1 個選擇抱 {house_fund.PRED_H} 天：平均 <b>{x['gain'] * 100:+.1f}%</b>、"
            f"{x['win'] * 100:.0f}% 的時候賺錢")
    if x.get("gain0") is not None and old_years():
        text += f"；模型沒學過的 {old_years()}{'只有' if x['gain0'] < x['gain'] else '是'} {x['gain0'] * 100:+.1f}%、{x['win0'] * 100:.0f}%"
    return text


def why_html(x):
    """為什麼看好它：名次、加分最多的線索、扣分的地方"""
    lines = []
    if x.get("rank"):
        lines.append(f"模型排第 {x['rank']} 名（今天一共比了 {x.get('n', 0)} 支）")
    lines += list(x.get("reasons") or [])
    out = bullet_html(lines)
    if x.get("minus"):
        out += f"<br><span style='color:#8A6A5E;'>・扣分的地方：{html.escape(x['minus'])}</span>"
    return out


class PickCard(MovableCard):
    """今日選股卡（或今日休息卡）：股票代號＋名稱、買幾股、手續費、為什麼選它"""
    def __init__(self, pet, ev):
        super().__init__(None)
        self.setWindowTitle("今日選股")
        self.ev = ev
        rest = ev.get("type") == "rest"
        when = f"{house_fund.day_label(ev['date'])} {ev.get('time', '11:00')}" + ("（估算）" if not ev.get("live") else "")
        title = ("今日休息" if rest else "今日選股") + f"<br><span style='font-size:13px; font-weight:normal;'>{when}</span>"
        lay = dialog_frame(self, title, plane_pixmap(3), 420)
        fav = ev.get("fav")
        cost = ev.get("cost") or 0
        cfg = house_cfg()
        if rest and ev.get("have"):
            lay.addWidget(house_label("手上的股票照常抱著，是另一份錢今天先不買", 13, "#8A6A5E"))
        if rest and fav:
            lay.addWidget(house_label("今天休息，但最看好的是", 13, "#8A6A5E"))
            lay.addWidget(house_label(stock_title(fav["code"], fav["name"])))
            text = f"11:00 價格 {fav['price']:,.2f} 元"
            if ev.get("why") == "us":
                text += f"<br><b>為什麼不買</b>：你打開了美股保險。{html.escape(house_fund.us_text(ev.get('us')))}"
            elif ev.get("exp") is not None:
                need = "" if cfg["margin"] == 1 else f"（你設定平均要賺到成本的 {cfg['margin']:g} 倍才買）"
                text += (f"；過去十年用「{strat_name(ev.get('strategy'))}」這個賣法，平均每筆賺 {ev['exp'] * 100:.1f}%，"
                         f"今天的買賣成本要 {cost * 100:.1f}%{need} → 今天不買比較划算")
            lay.addWidget(house_label(text))
            lay.addWidget(house_label("<b>看好它的原因</b><br>" + why_html(fav)))
        elif rest:
            lay.addWidget(house_label(HOUSE_WHY.get(ev.get("why"), "今天沒有合適的股票，先休息"), 15))
        else:
            pos = ev["pos"]
            lay.addWidget(house_label(stock_title(pos["code"], pos["name"])))
            slip = pos["shares"] * (pos["px"] - pos["price"])
            rows = [("買進價", f"{pos['price']:,.2f} 元 × {pos['shares']} 股"),
                    ("手續費", f"{pos['fee']} 元（{discount_text(cfg['discount'])}）"),
                    ("零股價差", f"約 {slip:,.1f} 元"),
                    ("一共花", f"<b>{pos['cost']:,.0f} 元</b>，現金剩 {ev.get('cash', 0):,.0f} 元")]
            if ev.get("slots") == 2:
                rows.append(("第幾支", f"第 {ev['have'] + 1} 支（錢分成兩份，最多同時抱 2 支）"))
            lay.addWidget(house_label("<table>" + "".join(
                f"<tr><td style='padding:2px 14px 2px 0; color:#8A6A5E;'>{a}</td><td>{b}</td></tr>" for a, b in rows)
                + "</table>"))
            lay.addWidget(house_label("<b>為什麼選它</b><br>" + why_html(dict(fav or {}, reasons=pos.get("reasons")))))
            plan = pos.get("plan") or house_fund.plan_text(ev.get("strategy"), pos["date"])
            gain = gain_text(fav or {})
            lay.addWidget(house_label((f"{gain}（買賣成本約 {cost * 100:.1f}%）。每一次都可能賠<br>" if gain else "")
                                      + f"{html.escape(plan)}。賣的時候會跳出結算", 13))
            if ev.get("us") is not None:
                lay.addWidget(house_label("美股保險：" + html.escape(house_fund.us_text(ev["us"])), 12, "#8A6A5E"))
            if pos.get("est"):
                lay.addWidget(house_label("電腦沒開：用證交所當天的均價估算 11:00 的價格", 12, "#8A6A5E"))
        others = [x for x in (ev.get("top") or [])[1:3] if fav]
        if others:
            lay.addWidget(house_label("<b>其他候選</b>　" + "、".join(
                f"{x['code']} {html.escape(x['name'])}" + (f"（第 {x['rank']} 名）" if x.get("rank") else "") for x in others), 13))
        house_buttons(self, lay, pet)


class SellCard(MovableCard):
    """賣出結算：買賣價格、手續費、證交稅、這筆賺賠、買房基金進度"""
    def __init__(self, pet, ev):
        super().__init__(None)
        self.setWindowTitle("賣出結算")
        t = ev["trade"]
        when = f"{house_fund.day_label(t['sell_date'])} {t.get('sell_time', '10:00')}" + ("（估算）" if t.get("sell_est") else "")
        after = ev["after"]
        lay = dialog_frame(self, f"賣出結算<br><span style='font-size:13px; font-weight:normal;'>{when}</span>",
                           house_pixmap(house_fund.stage_of(after), 2), 420)
        lay.addWidget(house_label(stock_title(t["code"], t["name"])))
        rows = [("買進", f"{house_fund.day_label(t['date'])} {t['shares']} 股 @ {t['price']:,.2f} 元"),
                ("賣出", f"@ {t['sell_price']:,.2f} 元（抱了 {t.get('held', 1)} 天）"),
                ("為什麼賣", html.escape(t.get("why_text") or "抱滿 1 天")),
                ("成本", f"手續費 {t['fee']}＋{t['sell_fee']} 元、證交稅 {t['tax']} 元、零股價差約 {t.get('slip', 0):,.1f} 元")]
        if t.get("dividend"):
            rows.append(("領到股息", f"{t['dividend']:,.1f} 元（抱著的時候除權息）"))
        if abs(t.get("adj", 1.0) - 1) > 0.01:
            rows.append(("股數換算", f"減資或分割：{t['shares']} 股變成 {t['shares'] * t['adj']:,.2f} 股"))
        lay.addWidget(house_label("<table>" + "".join(
            f"<tr><td style='padding:2px 14px 2px 0; color:#8A6A5E;'>{a}</td><td>{b}</td></tr>" for a, b in rows) + "</table>"))
        c = money_color(t["pnl"])
        lay.addWidget(house_label(f"這筆：<span style='color:{c}; font-size:24px; font-weight:bold;'>{t['pnl']:+,.0f} 元</span>"
                                  f"<span style='color:{c};'>（{t['pnl_pct'] * 100:+.2f}%）</span>", 15))
        lay.addWidget(house_label(f"買房基金：{ev['before']:,.0f} → <b>{after:,.0f}</b> / {house_fund.GOAL:,} 元"))
        if ev.get("rest"):
            lay.addWidget(house_label(f"還抱著 {html.escape('、'.join(ev['rest']))}，先照買進的錢算", 12, "#8A6A5E"))
        lay.addWidget(HouseBar(after))
        if ev.get("goal"):
            lay.addWidget(house_label("🎉 存到 10 萬了！寵物搬進新家！", 16, HOUSE_UP))
        elif ev.get("stage_up"):
            lay.addWidget(house_label(f"🏠 房子蓋到「{ev['stage_up']}」了！", 15, HOUSE_UP))
        if ev.get("broke"):
            lay.addWidget(house_label(f"剩不到 {house_fund.BROKE_BELOW} 元，算賠光了…第 {ev['broke']} 輪開始，"
                                      f"重新拿到 {house_fund.START_CASH:,} 元（模型學到的東西都留著）", 14, HOUSE_DOWN))
        if t.get("sell_est"):
            lay.addWidget(house_label("電腦沒開：用證交所當天的開盤價和均價估算 10:00 的價格", 12, "#8A6A5E"))
        house_buttons(self, lay, pet)


class CatchupCard(MovableCard):
    """電腦沒開的那幾天，寵物用估算價格補做的交易"""
    def __init__(self, pet, events):
        super().__init__(None)
        self.setWindowTitle("補做的交易")
        lay = dialog_frame(self, f"電腦沒開的時候，{char_name(pet.character)}幫你做了這些交易", plane_pixmap(3), 440)
        lines = []
        for e in self.merge_holds(events):
            if e["type"] == "sell":
                t = e["trade"]
                lines.append(f"{house_fund.day_label(t['sell_date'])} 10:00 賣 {t['code']} {html.escape(t['name'])} "
                             f"@ {t['sell_price']:,.2f}：<span style='color:{money_color(t['pnl'])}; font-weight:bold;'>"
                             f"{t['pnl']:+,.0f} 元</span>" + (f"（賠光，第 {e['broke']} 輪開始）" if e.get("broke") else ""))
            elif e["type"] == "buy":
                p = e["pos"]
                lines.append(f"{house_fund.day_label(e['date'])} 11:00 買 <b>{p['code']} {html.escape(p['name'])}</b> "
                             f"{p['shares']} 股 @ {p['price']:,.2f}")
            elif e["type"] == "rest":
                fav = e.get("fav")
                lines.append(f"{house_fund.day_label(e['date'])} 休息" + ("（美股保險）" if e.get("why") == "us" else "") +
                             (f"，最看好 {fav['code']} {html.escape(fav['name'])}" if fav else ""))
            elif e["type"] == "hold":
                p, first = e["pos"], e["first_day"]
                day = house_fund.day_label(e["date"])
                days = f"第 {e['held']} 天"
                if first["date"] != e["date"]:
                    day, days = f"{house_fund.day_label(first['date'])}～{day}", f"第 {first['held']}～{e['held']} 天"
                lines.append(f"{day} 續抱 {p['code']} {html.escape(p['name'])}（{days}，"
                             f"<span style='color:{money_color(e['chg'] * 1000)};'>{e['chg'] * 100:+.1f}%</span>）")
        body = QWidget()
        bl = QVBoxLayout(body)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.addWidget(house_label("<br>".join(lines), 14))
        lay.addWidget(FitScroll(body, 0.5))
        v = pet.house.view
        if v:
            val = house_total(pet)
            lay.addWidget(house_label(f"買房基金現在：<b>{val:,.0f}</b> / {house_fund.GOAL:,} 元"))
            lay.addWidget(HouseBar(val))
        lay.addWidget(house_label("電腦沒開時，用證交所公布的開盤價和當天均價估算 10:00、11:00 的價格", 12, "#8A6A5E"))
        house_buttons(self, lay, pet)

    @staticmethod
    def merge_holds(events):
        """同一支股票連續好幾天續抱 → 合成一行（新的賣法會抱很多天，一天一行太長）；中間有買賣就分開寫"""
        out, run = [], {}                                        # run = 這一段裡每支股票寫在第幾行
        for e in events:
            code = e["pos"]["code"] if e["type"] == "hold" else ""
            if code in run:
                out[run[code]] = dict(e, first_day=out[run[code]]["first_day"])
                continue
            if code:
                run[code] = len(out)
            elif e["type"] != "rest":
                run = {}
            out.append(dict(e, first_day=e) if code else e)
        return out


def yuan_text(v):
    """賺賠幾元：四捨五入以後是 0 的不要寫成 -0"""
    return f"{round(v):+,}"


class MoneyChart(QWidget):
    """這一輪的金額走勢小圖：每個交易日記一點。橫線是本金 1,000 元，線在上面是紅色（賺）、在下面是綠色（賠）"""
    STEPS = (10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000)

    def __init__(self, series, height=130):
        super().__init__()
        self.hover = None
        self.set_series(series)
        self.setMinimumWidth(210)
        self.setFixedHeight(height)
        self.setMouseTracking(True)

    def set_series(self, series):
        self.series = series
        self.days = [house_fund.to_date(x["date"]).toordinal() for x in series]
        self.vals = [x["value"] for x in series]
        base = house_fund.START_CASH
        lo, hi = min(self.vals), max(self.vals)                 # 第一點就是本金，所以一定看得到本金那條線
        self.step = next((s for s in self.STEPS if (hi - lo) / s <= 4), self.STEPS[-1])
        self.lo, self.hi = math.floor(lo / self.step) * self.step, math.ceil(hi / self.step) * self.step
        if self.hi - self.lo < 2 * self.step:                   # 幾乎沒有變：上下各留一格，不要把小變動畫得很大
            self.lo, self.hi = min(self.lo, base - self.step), max(self.hi, base + self.step)
        if self.hover is not None and self.hover >= len(series):
            self.hover = None
        self.update()

    def font_px(self, px=10):
        f = QFont(self.font())
        f.setPixelSize(px)
        return f

    def plot_rect(self):
        left = max(QFontMetrics(self.font_px()).horizontalAdvance(f"{v:,}") for v in (self.lo, self.hi)) + 7
        return QRectF(left, 7, self.width() - left - 7, self.height() - 7 - 21)

    def x_of(self, i):
        pr, span = self.plot_rect(), self.days[-1] - self.days[0]
        return pr.left() + pr.width() * ((self.days[i] - self.days[0]) / span if span else 0.5)

    def y_of(self, v):
        pr = self.plot_rect()
        return pr.bottom() - pr.height() * (v - self.lo) / (self.hi - self.lo)

    def point_at(self, x):
        pr = self.plot_rect()
        if not pr.left() - 6 <= x <= pr.right() + 6:
            return None
        return min(range(len(self.vals)), key=lambda i: abs(self.x_of(i) - x))

    def y_ticks(self):
        """左邊的數字：最上面、最下面、本金（太擠就不寫）"""
        out = [house_fund.START_CASH]
        return out + [v for v in (self.hi, self.lo) if abs(self.y_of(v) - self.y_of(out[0])) >= 12]

    def date_ticks(self):
        ends, months = [0, len(self.days) - 1], []
        for i in range(1, len(self.days)):
            a, b = self.series[i - 1]["date"], self.series[i]["date"]
            if a[:6] != b[:6]:
                months.append(i)
        out = []
        for i in ends + months:
            if all(abs(self.x_of(i) - self.x_of(k)) >= 42 for k in out):
                out.append(i)
        return sorted(out)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        t = theme()
        soft = QColor(t["text"])
        soft.setAlpha(150)
        pr, y0 = self.plot_rect(), self.y_of(house_fund.START_CASH)
        p.setFont(self.font_px())
        p.setPen(soft)
        for v in self.y_ticks():
            p.drawText(QRectF(0, self.y_of(v) - 7, pr.left() - 5, 14), Qt.AlignRight | Qt.AlignVCenter, f"{v:,}")
        for i in self.date_ticks():
            x = min(max(self.x_of(i) - 20, 0), self.width() - 40)
            p.drawText(QRectF(x, self.height() - 14, 40, 14), Qt.AlignCenter, house_fund.mmdd(self.series[i]["date"]))
        p.setPen(QPen(QColor(185, 174, 144), 1))
        p.drawLine(QPointF(pr.left(), y0), QPointF(pr.right(), y0))
        pts = [QPointF(self.x_of(i), self.y_of(v)) for i, v in enumerate(self.vals)]
        line = QPainterPath(pts[0])
        for q in pts[1:]:
            line.lineTo(q)
        area = QPainterPath(line)
        area.lineTo(pts[-1].x(), y0)
        area.lineTo(pts[0].x(), y0)
        area.closeSubpath()
        dots = pr.width() / max(len(pts) - 1, 1) >= 9            # 點太多的時候只畫線
        for color, clip in ((HOUSE_UP, QRectF(0, 0, self.width(), y0)), (HOUSE_DOWN, QRectF(0, y0, self.width(), self.height() - y0))):
            p.save()
            p.setClipRect(clip)
            fill = QColor(color)
            fill.setAlpha(36)
            p.fillPath(area, fill)
            p.setPen(QPen(QColor(color), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(line)
            p.restore()
        for i, q in enumerate(pts):
            last = i == len(pts) - 1
            if not (last or i == self.hover or (dots and self.series[i]["trade"])):
                continue
            v = self.vals[i] - house_fund.START_CASH
            p.setBrush(QColor(money_color(v)))
            p.setPen(QPen(QColor(t["bg"]), 1.5))                 # 外面一圈底色，壓在線上才看得清楚
            r = 4.5 if last or i == self.hover else 3
            p.drawEllipse(q, r, r)
        if self.hover is not None:
            p.setPen(QPen(soft, 1, Qt.DotLine))
            p.drawLine(QPointF(pts[self.hover].x(), pr.top()), QPointF(pts[self.hover].x(), pr.bottom()))
        p.end()

    def tip_text(self, i):
        x, t = self.series[i], self.series[i]["trade"]
        day, diff = house_fund.day_label(x["date"]), x["value"] - house_fund.START_CASH
        if i == 0:
            return f"從本金 {house_fund.START_CASH:,} 元開始"
        now = f"基金 {x['value']:,.0f} 元（比本金 {yuan_text(diff)} 元）"
        sold = "\n".join(f"賣掉 {q['code']} {q['name']}：{yuan_text(q['pnl'])} 元（{q['pnl_pct'] * 100:+.1f}%）" for q in x.get("also", []) + [t] if q)
        return f"{day}　{sold}\n{now}" if t else f"{day}　{now}"

    def mouseMoveEvent(self, e):
        if e.buttons():                                         # 按著拖曳：讓卡片自己移動
            e.ignore()
            return
        i = self.point_at(e.position().x())
        if i != self.hover:
            self.hover = i
            self.update()
        if i is None:
            QToolTip.hideText()
        else:
            QToolTip.showText(e.globalPosition().toPoint(), self.tip_text(i), self)

    def leaveEvent(self, e):
        self.hover = None
        self.update()
        super().leaveEvent(e)


def pct_text(x):
    """「+2.60%」；四捨五入以後是 0 就寫 0.00%"""
    return f"{x * 100:+,.2f}%" if abs(x) >= 0.00005 else "0.00%"


def delta_html(v, pct=None, size=0):
    """「+23 元（+2.60%）」：紅漲綠跌，一定有正負號（不能只靠顏色）"""
    text = f"{yuan_text(v) if round(v) else 0} 元" + ("" if pct is None else f"（{pct_text(pct)}）")
    return f"<span style='color:{money_color(v)}; font-weight:bold;{f' font-size:{size}px;' if size else ''}'>{text}</span>"


def price_note(x, now=None, failed=False):
    """這個股價是什麼時候的（白話）"""
    now = now or house_fund.now_tw()
    today = x["date"] == house_fund.ymd(now.date())
    day = "今天" if today else house_fund.mmdd(x["date"])
    text = {"buy": f"{day} 買進的價格", "look": f"{day} {x['time'][:5]} 的股價"}.get(x["src"]) or (
        f"{day}收盤價" if today and x["time"] >= "13:30" else f"{day} 收盤價" if not today else f"即時股價 {x['time']}")
    return text + ("｜現在連不到證交所" if failed else "")


class SplitBar(QWidget):
    """資產組成：股票和現金各佔多少（細細一條，兩頭圓的，中間留一點空隙）"""
    def __init__(self):
        super().__init__()
        self.parts = []
        self.setFixedHeight(10)

    def set_parts(self, *parts):
        self.parts = [(v, c) for v, c in parts if v > 0]
        self.update()

    def rects(self):
        gap, w, all_ = 2, self.width(), sum(v for v, _ in self.parts)
        room, x, out = w - gap * (len(self.parts) - 1), 0.0, []
        for v, c in self.parts:
            out.append((QRectF(x, 1, room * v / all_, 8), c))
            x += room * v / all_ + gap
        return out

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        ends = QPainterPath()
        ends.addRoundedRect(QRectF(0, 1, self.width(), 8), 4, 4)
        p.setClipPath(ends)
        for r, c in self.rects():
            p.fillRect(r, QColor(c))
        p.end()


class AssetPanel(QWidget):
    """資產總覽（欄位參考一般證券 App，版面自己畫）：總資產、買房進度條、股票和現金的比例、未實現／今日／已實現損益、手上的股票"""
    SOFT, GAP = "color:#8A6A5E; font-size:12px;", " "

    def __init__(self, pet, scale=3, tight=False):
        super().__init__()
        self.pet, self.scale, self.tight, self.failed, self.stage = pet, scale, tight, False, None      # tight = 螢幕很矮：兩支股票的時候每支只寫兩行
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(5 if tight else 8)
        head, side = QHBoxLayout(), QVBoxLayout()                # 左邊房子、右邊總資產和股票現金的比例
        head.setSpacing(18)
        side.setSpacing(5)
        self.pic, self.total, self.split, self.legend = QLabel(), house_label(""), SplitBar(), house_label("", 12)
        for x in (self.total, self.split, self.legend):
            side.addWidget(x)
        side.addStretch(1)
        head.addWidget(self.pic, 0, Qt.AlignBottom)
        head.addLayout(side, 1)
        lay.addLayout(head)
        self.goal, self.bar = house_label("", 13), HouseBar(house_fund.START_CASH)
        lay.addWidget(self.goal)
        lay.addWidget(self.bar)
        tiles = QHBoxLayout()
        tiles.setSpacing(8)
        self.tiles = [house_label("", 13) for _ in range(3)]
        self.hold = house_label("", 13)
        for x in self.tiles + [self.hold]:
            x.setObjectName("tile")
            x.setStyleSheet("QLabel#tile { background: #FFFDF6; border: 1px solid #E3D9BD; border-radius: 8px; padding: 6px 10px; font-size: 13px; }")
        for x in self.tiles:
            tiles.addWidget(x, 1)
        lay.addLayout(tiles)
        lay.addWidget(self.hold)
        self.show_assets()

    # ---- 下面這幾個，美股支線會換成自己的（美元、美東時間）----
    def overview(self):
        return self.pet.house.overview()

    def round(self):
        return (self.pet.house.view or {}).get("round", 1)

    def money(self, v):
        return f"<b>{v:,.0f}</b> 元"

    def big(self, v):
        return f"<span style='font-size:34px; font-weight:bold;'>{v:,.0f}</span><span style='font-size:16px;'> 元</span>"

    def delta(self, v, pct=None, size=0):
        return delta_html(v, pct, size)

    def progress_text(self, v):
        return f"<b>{v:,.0f}</b> / {house_fund.GOAL:,} 元"

    def is_today(self, day):
        return day == house_fund.ymd(house_fund.now_tw().date())

    def sold_text(self, o):
        return f"{o['sold']} 筆"

    def show_assets(self):
        o, soft = self.overview(), self.SOFT
        self.o = o
        stage = house_fund.stage_of(o["total"])
        if stage != self.stage:                                  # 房子照總資產蓋
            self.stage = stage
            self.pic.setPixmap(house_pixmap(stage, self.scale))
        self.total.setText(f"<span style='{soft}'>總資產（現金＋股票）</span><br>{self.big(o['total'])}<br>"
                           f"比本金 {self.delta(o['gain'], o['gain'] / house_fund.START_CASH, 14)}")
        self.goal.setText(f"買房進度　{self.progress_text(o['total'])}（{o['total'] / house_fund.GOAL * 100:.2f}%）　第 {self.round()} 輪｜房子：{house_fund.STAGES[stage][1]}")
        self.bar.set_value(o["total"])
        share = o["stock"] / o["total"] * 100
        self.split.set_parts((o["stock"], HOUSE_STOCK), (o["cash"], HOUSE_CASH))
        self.legend.setText("&nbsp;&nbsp;&nbsp;&nbsp;".join(f"<span style='color:{c};'>■</span> {n} {self.money(v)}（{k:.0f}%）" for n, v, k, c in
                                        (("股票", o["stock"], share, HOUSE_STOCK), ("現金", o["cash"], 100 - share, HOUSE_CASH))))
        today = "今日損益" if self.is_today(o["day"]) else f"{house_fund.mmdd(o['day'])} 損益"
        for w, name, v, sub in zip(self.tiles, ("未實現損益", today, "已實現損益"), (o["unreal"], o["today"], o["real"]),
                                   (pct_text(o["unreal_pct"]) if o["list"] else "手上沒有股票", pct_text(o["today_pct"]), self.sold_text(o))):
            w.setText(f"<span style='{soft}'>{name}</span><br>{self.delta(v, None, 17)}{self.GAP}<span style='{soft}'>{sub}</span>")
        self.show_holding(o, soft)

    def show_holding(self, o, soft):
        wait = (self.pet.house.us_now() or {}).get("below")
        plan = "美股保險先擋著，S&P 500 回到平均以上才買新的" if wait else "下一個交易日 11:00 挑新的"
        short = self.tight and len(o["list"]) > 1
        self.hold.setText("<hr style='background:#E3D9BD; height:1px; border:none;'>".join(self.hold_html(x, soft, short) for x in o["list"])
                          + (f"<span style='{soft}'>{price_note(max(o['list'], key=lambda x: (x['date'], x['time'])), failed=self.failed)}</span>" if short else "")
                          + (f"<br><span style='{soft}'>還空著一份錢：{plan}</span>" if o["list"] and self.pet.house.vacant() else "")
                          if o["list"] else "手上沒有股票：" + plan)

    def hold_html(self, x, soft, short=False):
        """手上的一支股票：代號、股價、漲跌、股數、均價、損益（short = 少寫市值那一行）"""
        arrow = "" if x["chg"] is None else "▲" if x["chg"] > 0.004 else "▼" if x["chg"] < -0.004 else "－"
        move = "" if x["chg"] is None else (f"<span style='color:{money_color(x['chg'] * 1000)}; font-weight:bold;'>{arrow} {abs(x['chg']):,.2f}（{pct_text(x['chg_pct'])}）</span>")
        div = f"、還沒領的股息 {x['div']:,.0f} 元" if x["div"] >= 0.5 else ""
        rows = [(f"<span style='font-size:17px; font-weight:bold;'>{x['code']} {html.escape(x['name'])}</span>",
                 f"<span style='font-size:17px; font-weight:bold;'>{x['price']:,.2f}</span>&nbsp; {move}"),
                (f"{x['shares']:g} 股｜成本均價 {x['avg']:,.2f}｜{house_fund.mmdd(x['bought'])} 買，抱了 {x['held']} 天",
                 f"損益 {delta_html(x['unreal'], x['unreal_pct'])}"),
                (f"<span style='{soft}'>市值 {x['value']:,.0f} 元{div}，現在賣掉拿得回 {x['net']:,.0f} 元</span>",
                 f"<span style='{soft}'>{price_note(x, failed=self.failed)}</span>")][:2 if short else 3]
        return "".join(f"<table width='100%' cellspacing='0' cellpadding='1'><tr><td>{a}</td><td align='right'>{b}</td></tr></table>" for a, b in rows)      # 一行一張表：左右的寬度各自排，比較不會折行


class LineTabs(QWidget):
    """買房基金視窗最上面的兩個分頁：台股支線、美股支線（兩邊各有多少錢都看得到，點一下就換過去）"""
    def __init__(self, dlg, pet, line):
        super().__init__()
        self.dlg, self.pet, self.line, self.tabs = dlg, pet, line, {}
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        t = theme()
        for key in ("tw", "us"):
            b = self.tabs[key] = QPushButton()
            on = key == line
            b.setStyleSheet("QPushButton { padding: 4px 10px; font-size: 13px; border-radius: 8px; font-weight: bold; "
                            + (f"background: {t['btn']}; color: {t['btn_text']}; }}" if on else f"background: {t['sec']}; color: {t['sec_text']}; }}"
                               f"QPushButton:hover {{ background: {t['sec_hover']}; }}"))
            b.setCursor(Qt.ArrowCursor if on else Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self.go(k))
            row.addWidget(b)
        self.refresh()

    def refresh(self):
        self.tabs["tw"].setText(f"台股支線　{house_total(self.pet):,.0f} 元")
        self.tabs["us"].setText(f"美股支線　{house_us.usd(us_total(self.pet), cents=False)}")

    def go(self, key):
        if key != self.line:
            old = self.dlg.geometry()
            new = open_house(self.pet, key)
            self.dlg.accept()
            scr = (new.screen() or QApplication.primaryScreen()).availableGeometry()      # 換過去以後留在原來的位置，不要跳到螢幕中間
            new.move(min(max(old.center().x() - new.width() // 2, scr.left()), max(scr.left(), scr.right() - new.width() + 1)),
                     min(max(old.top(), scr.top()), max(scr.top(), scr.bottom() - new.height() + 1)))


def open_house(pet, line="tw"):
    """打開買房基金：line = tw 台股支線、us 美股支線"""
    dlg = (UsHouseDialog if line == "us" else HouseDialog)(pet)
    show_dialog(dlg)
    return dlg


class AssetDialog(MovableCard):
    """兩條支線的資產總覽共用的部分：打開就在背景問一次股價，開盤的時候每 30 秒再問，內容變多就重新算高度"""
    def __init__(self, pet, title):
        super().__init__(None)
        self.setWindowTitle(title)
        self.pet, self.chart, self.tries = pet, None, 0

    def head(self, line):
        """標題和兩條支線的分頁放在同一行（視窗才不會變高）"""
        lay = dialog_frame(self, f"{char_name(self.pet.character)}的買房基金", None, 560)
        self.tabs = LineTabs(self, self.pet, line)
        lay.itemAt(0).layout().addWidget(self.tabs)
        return lay

    def watch(self, worker):
        self.worker = worker
        worker.done.connect(self.on_quote)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(QUOTE_SEC * 1000)
        self.finished.connect(self.timer.stop)
        self.tick()

    def market_open(self):
        return False

    def tick(self):
        """開盤時每 30 秒問一次；其他時間只要問到收盤價就好（連不到最多試 3 次）"""
        if (self.market_open() or self.tries < 3) and self.worker.ask():
            self.tries += 1
        self.refresh()                                           # 開著的時候剛好買進、賣出也會更新

    def on_quote(self, ok):
        try:
            if self.isHidden() and not self.timer.isActive():
                return
            self.assets.failed = not ok
            if ok:
                self.tries = 3
            elif self.tries < 3:
                QTimer.singleShot(RETRY_QUOTE_MS, self, self.again)      # 剛好連不上：過幾秒馬上再試，不用等 30 秒
            self.refresh()
        except RuntimeError:                                     # 視窗已經關掉了
            pass

    def again(self):
        if self.timer.isActive():
            self.tick()

    def refresh(self):
        n = len(self.assets.o["list"])
        self.assets.show_assets()
        self.tabs.refresh()
        if self.chart:
            self.chart.set_series(self.series())
        if self.isVisible() and len(self.assets.o["list"]) != n:      # 開著的時候剛好多一支或少一支：重新算視窗高度，不要切到字
            refit(self, self.assets)


class HouseDialog(AssetDialog):
    """買房基金・台股支線：資產總覽（總資產、進度條、損益、手上的股票）、賣法和學法、交易紀錄、金額走勢小圖"""
    def __init__(self, pet):
        super().__init__(pet, "寵物買房基金・台股支線")
        v = house_view(pet)
        room = (self.screen() or QApplication.primaryScreen()).availableGeometry().height()
        small = room < (820 if len(house_fund.bag(v)) > 1 else 770)      # 螢幕比較矮（筆電放大 150%）：房子和走勢圖畫小一點，按鈕才放得下；手上兩支的時候比較高
        tight = room < 760 and len(house_fund.bag(v)) > 1        # 更矮又有兩支：每支少一行、走勢圖再小一點
        self.assets = AssetPanel(pet, 4 if room >= 900 else 2 if small else 3, room < 760)
        lay = self.head("tw")
        lay.addWidget(self.assets)
        info, active = [], house_fund.STRAT[v["_active"]]
        if v["_us"] is not None:
            info.append("美股保險開著：" + html.escape(house_fund.us_text(v["_us"])))
        info.append(f"賣法：「{active['name']}」{'（你指定的）' if v['_locked'] else ''}｜學法：「{model_name(v['_champ'])}」｜最多同時抱 {house_cfg()['slots']} 支")
        rs = v.get("restart")
        if rs and not tight:
            info.append(f"{house_fund.mmdd(rs['date'])} 歸零重新開始（上一局 {rs.get('from', 0):,.0f} 元）")
        trades = v.get("trades") or []
        if trades:
            wins = sum(1 for t in trades if t["pnl"] > 0)
            info.append(f"交易 {len(trades)} 筆：賺 {wins}、賠 {len(trades) - wins}（勝率 {wins / len(trades) * 100:.0f}%）｜"
                        f"手續費和稅 {sum(t['fee'] + t['sell_fee'] + t['tax'] for t in trades):,} 元｜"
                        f"最高到過 {max(v.get('peak', 0), self.assets.o['total']):,.0f} 元")
        if not v["_ready"]:
            info.append(HOUSE_NO_MODEL)
        elif not v["_ranked"]:                                  # 全部下載完、排過一次名次才算準備好
            rest = pet.house.market.d["pace"]["until"]
            info.append("正在下載證交所的資料：最近的股價 {} / {} 天、以前的月底 {} / {} 個、公司成績 {} / {} 份".format(*v["_fetched"]) + f"（{HOUSE_LOAD}）…"
                        + (f"<br>證交所說查太快了，先休息到 {datetime.datetime.fromtimestamp(rest, TW_TZ):%H:%M} 再繼續" if rest > time.time() else ""))
        if not S["house_enabled"]:
            info.append("買房基金遊戲目前關著：右鍵 → 寵物買房基金 → 打開遊戲")
        lay.addWidget(house_label("<br>".join(info), 13))
        series = self.series()
        if trades or len(series) > 2:                           # 第一天只有一點，還看不出走勢
            row = QHBoxLayout()                                 # 左邊最近的交易、右邊金額走勢：視窗不會變高
            row.setSpacing(16)
            if trades:
                rows = "".join(
                    f"<tr><td style='padding:1px 10px 1px 0;'>{house_fund.mmdd(t['sell_date'])}</td>"
                    f"<td style='padding:1px 10px 1px 0;'>{t['code']} {html.escape(t['name'])}</td>"
                    f"<td align='right' style='color:{money_color(t['pnl'])}; font-weight:bold;'>{yuan_text(t['pnl'])} 元</td></tr>"
                    for t in reversed(trades[-(4 if tight else 6):]))
                row.addWidget(house_label("<b>最近的交易</b><table>" + rows + "</table>", 13), 0, Qt.AlignTop)
            if len(series) > 1:
                col = QVBoxLayout()
                col.setSpacing(2)
                col.addWidget(house_label("<b>金額走勢</b>（每個交易日記一點）", 13))
                self.chart = MoneyChart(series, 80 if tight else 96 if small else 130)
                col.addWidget(self.chart)
                col.addStretch(1)
                row.addLayout(col, 1)
            else:                                               # 剛賠光、進入下一輪
                row.addStretch(1)
            lay.addLayout(row)
        rep = secondary(QPushButton("復盤報告"))
        rep.clicked.connect(lambda: show_dialog(ReportDialog(pet)))
        clue = secondary(QPushButton("線索"))
        clue.clicked.connect(lambda: show_dialog(ClueDialog(pet)))
        stg = secondary(QPushButton("賣法比較"))
        stg.clicked.connect(lambda: show_dialog(StrategyDialog(pet)))
        ok = QPushButton("關閉")
        ok.clicked.connect(self.accept)
        lay.addWidget(house_label(("" if small else "現值和損益都已經扣掉現在賣出的手續費和證交稅，所以真的賣掉時金額接得起來。") + house_note(), 11, "#A08878"))
        button_row(lay, rep, stg, clue, ok)
        self.watch(pet.quote_worker)

    def series(self):
        o = self.assets.o
        return house_fund.value_series(house_view(self.pet), o["total"], o["day"])

    def market_open(self):
        """平日 9:00～13:35"""
        now = house_fund.now_tw()
        return now.weekday() < 5 and 9 * 60 <= now.hour * 60 + now.minute <= 13 * 60 + 35


def refit(dlg, changed):
    """卡片上有東西變高或變矮：重新算卡片高度，位置不動（adjustSize 最高只給螢幕的 2/3，小螢幕會切到字）"""
    for w in (changed, changed.parentWidget(), dlg):
        if w.layout():
            w.layout().activate()
        w.updateGeometry()
    scr = (dlg.screen() or QApplication.primaryScreen()).availableGeometry()
    dlg.resize(dlg.width(), min(dlg.layout().totalHeightForWidth(dlg.width()), scr.height()))
    if dlg.geometry().bottom() > scr.bottom():                   # 變高以後超出螢幕下面：往上移，按鈕才按得到
        dlg.move(dlg.x(), max(scr.top(), scr.bottom() - dlg.height() + 1))


def report_html(rep):
    out = [f"<b style='font-size:16px;'>{html.escape(rep['title'])}</b>"]
    for title, lines in rep["sections"]:
        out.append(f"<p style='margin:10px 0 2px 0;'><b>{html.escape(title)}</b></p>")
        out.append("<br>".join(f"&nbsp;&nbsp;&nbsp;<span style='color:#6A4E44;'>{html.escape(str(x).strip())}</span>"
                                if str(x).startswith("　") else f"・{html.escape(str(x))}" for x in lines))
    return "".join(out)


class ReportDialog(MovableCard):
    """每週復盤報告：為什麼做這些交易、後見之明、線索檢討、下週調整、可以做得更好；美股支線是每週小報告"""
    def __init__(self, pet, week=None, line="tw"):
        super().__init__(None)
        self.setWindowTitle("復盤報告")
        us = line == "us"
        reps = ((pet.house_us if us else pet.house).view or {}).get("reports") or {}
        self.reps = reps
        weeks = sorted(reps, reverse=True)
        lay = dialog_frame(self, "美股支線・每週小報告" if us else "買房基金・每週復盤", house_pixmap(3, 2), 560)
        self.body = house_label("", 13)
        self.body.setTextInteractionFlags(Qt.TextSelectableByMouse)
        if weeks:
            pick = QComboBox()
            for wk in weeks:
                pick.addItem(reps[wk]["title"].split("｜")[-1], wk)
            pick.currentIndexChanged.connect(lambda i: self.show_week(pick.itemData(i)))
            lay.addWidget(pick)
            if week in weeks:
                pick.setCurrentIndex(weeks.index(week))
            self.show_week(week if week in weeks else weeks[0])
        else:
            self.body.setText(f"第一份{'小' if us else '復盤'}報告會在第一個交易週結束後的星期六出來（電腦沒開的話，下次打開時補上）。")
        box = QWidget()
        bl = QVBoxLayout(box)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.addWidget(self.body)
        lay.addWidget(FitScroll(box, 0.6))
        lay.addWidget(house_label(f"報告也存在電腦裡：{(HOUSE_DIR / 'us' if us else HOUSE_DIR) / 'reports'}｜" + (US_NOTE if us else house_note()), 11, "#A08878"))
        ok = QPushButton("關閉")
        ok.clicked.connect(self.accept)
        button_row(lay, ok)

    def show_week(self, wk):
        if wk in self.reps:
            self.body.setText(report_html(self.reps[wk]))
            self.adjustSize()


class ClueDialog(MovableCard):
    """模型看什麼挑股票：35 個股價線索＋8 個公司成績，每一類佔多少、越大越加分還是越小越加分"""
    HOW = {"越大越加分": "↑ ", "越小越加分": "↓ "}

    def __init__(self, pet):
        super().__init__(None)
        self.setWindowTitle("線索")
        lay = dialog_frame(self, "模型看什麼挑股票", plane_pixmap(3), 580)
        fams = house_fund.clue_info()
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(2)
        grid.setColumnStretch(0, 1)
        row = 0
        for f in fams if house_fund.model_data() else []:
            grid.addWidget(house_label(f"<b>{f['title']}</b>", 15), row, 0)
            grid.addWidget(house_label(f"<b>佔 {f['imp'] * 100:.0f}%</b>", 15), row, 1, Qt.AlignRight)
            row += 1
            for c in f["rows"]:
                grid.addWidget(house_label(f"・<b>{c['name']}</b>：{html.escape(c['desc'])}", 12, "#6A4E44"), row, 0)
                grid.addWidget(house_label(f"{c['imp'] * 100:.1f}%", 12, "#6A4E44"), row, 1, Qt.AlignRight | Qt.AlignTop)
                how = house_label(self.HOW.get(c["how"], "・") + c["how"], 12, "#6A4E44")
                how.setMinimumWidth(86)
                grid.addWidget(how, row, 2, Qt.AlignTop)
                row += 1
            grid.setRowMinimumHeight(row, 6)
            row += 1
        box = QWidget()
        box.setLayout(grid)
        lay.addWidget(FitScroll(box, 0.55))
        md = house_fund.model_data()
        lay.addWidget(house_label((
            f"這是「{model_name(house_fund.DEFAULT_MODEL)}」學到的：{md['rows']:,} 筆真實股價（{md['first'][:4]}～{md['upto'][:4]} 年、{md['stocks']:,} 支上市股票，包含後來下市的），"
            f"{len(md['trees'])} 棵小決策樹（老師傅）和 {len(md['nets'])} 個小型神經網路各打一半分數，再加上公司成績（營收、便不便宜，直接照名次加分）。"
            "佔幾 % = 打分數的時候這個線索影響多少。<br>"
            "每個線索先換成「當天在所有股票裡排第幾」，模型會把好幾個線索合起來看，所以「越大越加分」只是大方向。<br>"
            "全部只用證交所的資料算（股價、除權息、減資、每月營收、本益比），而且只用當時已經公布的：營收每月 18 日以後才用上個月的。" if md else HOUSE_NO_MODEL), 12))
        lay.addWidget(house_label(house_note(), 11, "#A08878"))
        mdl = secondary(QPushButton("模型比較"))
        mdl.clicked.connect(lambda: show_dialog(ModelDialog(pet)))
        ok = QPushButton("關閉")
        ok.clicked.connect(self.accept)
        button_row(lay, mdl, ok)


class HoldCard(MovableCard):
    """10:00 決定續抱：買進價、現在價格、現在賣的話賺賠、抱了幾天、為什麼續抱"""
    def __init__(self, pet, ev):
        super().__init__(None)
        self.setWindowTitle("續抱")
        p = ev["pos"]
        when = f"{house_fund.day_label(ev['date'])} {ev.get('time', '10:00')}" + ("（估算）" if not ev.get("live") else "")
        lay = dialog_frame(self, f"今天續抱<br><span style='font-size:13px; font-weight:normal;'>{when}</span>",
                           plane_pixmap(3), 420)
        lay.addWidget(house_label(stock_title(p["code"], p["name"])))
        chg, pnl = ev.get("chg", 0.0), ev.get("pnl", 0.0)
        rows = [("買進", f"{house_fund.day_label(p['date'])} {p['shares']} 股 @ {p['price']:,.2f} 元"),
                ("現在", f"{ev['price']:,.2f} 元（<span style='color:{money_color(chg * 1000)};'>{chg * 100:+.2f}%</span>）"),
                ("現在賣的話", f"<span style='color:{money_color(pnl)}; font-weight:bold;'>{pnl:+,.0f} 元</span>（已經扣掉手續費和稅）"),
                ("已經抱", f"{ev['held']} 天")]
        if ev.get("info"):
            rows.append(("今天的名次", house_fund.rank_text(ev["info"])))
        lay.addWidget(house_label("<table>" + "".join(
            f"<tr><td style='padding:2px 14px 2px 0; color:#8A6A5E;'>{a}</td><td>{b}</td></tr>" for a, b in rows) + "</table>"))
        lay.addWidget(house_label("<b>為什麼續抱</b><br>" + html.escape(ev.get("why_text") or ""), 14))
        st, left = house_fund.STRAT.get(ev.get("strategy")), ev.get("left", 0)
        if st and left:
            more = f"再抱 {left} 天就賣" if st["exit"] == "time" else f"最多再抱 {left} 天"
            lay.addWidget(house_label(f"賣法「{st['name']}」：{more}", 13, "#8A6A5E"))
        first = ev.get("first")
        if first and first["code"] != p["code"]:
            lay.addWidget(house_label(f"今天的第 1 名是 {first['code']} {html.escape(first['name'])}"
                                      "（換股要多付一次手續費和稅，所以不會天天換）", 12, "#8A6A5E"))
        if not ev.get("live"):
            lay.addWidget(house_label("電腦沒開：用證交所當天的開盤價和均價估算 10:00 的價格", 12, "#8A6A5E"))
        house_buttons(self, lay, pet)


def month_text(x):
    """「每個月 +1.6%」（紅漲綠跌）"""
    return "還沒有成績" if x is None else f"每個月 <b style='color:{money_color(x * 10000)};'>{x * 100:+.1f}%</b>"


class StrategyCard(MovableCard):
    """寵物換賣法了：為什麼、每種賣法的成績"""
    def __init__(self, pet, ev):
        super().__init__(None)
        self.setWindowTitle("買房基金賣法")
        lay = dialog_frame(self, "寵物換賣法了", house_pixmap(2, 2), 460)
        lay.addWidget(house_label(f"「{strat_name(ev['from'])}」 → <b>「{strat_name(ev['to'])}」</b>", 18))
        lay.addWidget(house_label(f"十年歷史＋上線後 {ev.get('n', 0)} 個交易日的成績合起來，"
                                  f"每個月多 {ev.get('gain', 0) * 100:.2f} 個百分點", 13))
        lay.addWidget(house_label(html.escape(house_fund.STRAT[ev["to"]]["desc"]), 13))
        t = house_view(pet)["_strats"]
        lines = []
        for x in sorted(house_fund.STRATEGIES, key=lambda x: -(t[x["key"]]["all"] or -9)):
            mark = "　← 現在用" if x["key"] == ev["to"] else "　（原本的）" if x["key"] == ev["from"] else ""
            lines.append(f"・{x['name']}：{month_text(t[x['key']]['all'])}{mark}")
        lay.addWidget(house_label("<b>每種賣法的成績（合起來）</b><br>" + "<br>".join(lines), 13))
        more = secondary(QPushButton("賣法比較"))
        more.clicked.connect(lambda: (self.accept(), show_dialog(StrategyDialog(pet))))
        ok = QPushButton("知道了")
        ok.clicked.connect(self.accept)
        lay.addWidget(house_label(house_note(), 11, "#A08878"))
        button_row(lay, more, ok)


class StrategyDialog(MovableCard):
    """7 種賣法：規則、十年成績、上線後成績、現在用哪一個、換過哪些"""
    def __init__(self, pet):
        super().__init__(None)
        self.setWindowTitle("賣法比較")
        v = house_view(pet)
        t, ev, n, old = v["_strats"], house_fund.evidence(), v["_live"], house_fund.old_exam()
        lay = dialog_frame(self, f"寵物的 {len(house_fund.STRATEGIES)} 種賣法", plane_pixmap(3), 540)
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(2)
        for i, x in enumerate(house_fund.STRATEGIES):
            r = t[x["key"]]
            grid.addWidget(house_label(f"<b>{x['name']}</b>" + ("　★現在用" if x["key"] == v["_active"] else ""), 14), i * 2, 0)
            grid.addWidget(house_label(month_text(r.get("month")), 13), i * 2, 1, Qt.AlignRight)
            detail = html.escape(x["desc"])
            if r.get("month") is not None:
                detail += (f"<br>十年歷史：平均每筆 {r['er'] * 100:+.1f}%、抱 {r['days']:.0f} 天、{r['win'] * 100:.0f}% 賺錢、"
                           f"每 20 筆大約有 1 筆賠超過 {-r['bad'] * 100:.0f}%")
            if x["key"] in (old.get("strategies") or {}):
                detail += f"<br>模型沒學過的 {old_years()}：{month_text(old['strategies'][x['key']])}"
            if r["live"] is not None:
                detail += f"<br>上線後：{month_text(r['live'])}（賣掉 {r['trades']} 筆" + ("，還太少，先參考）" if n < house_fund.LIVE_MIN else "）")
            grid.addWidget(house_label(detail, 12, "#6A4E44"), i * 2 + 1, 0, 1, 2)
        box = QWidget()
        box.setLayout(grid)
        lay.addWidget(FitScroll(box, 0.5))
        info = []
        if ev:
            info.append(f"十年歷史：{ev['first']}～{ev['last']} 年每個交易日假裝買模型最看好的前 {house_fund.EVAL_TOP} 支、扣掉手續費和稅。"
                        f"同一段時間大盤每個月 {ev['index'] * 100:+.1f}%（不算股息）、隨便選 {ev['random'] * 100:+.1f}%")
            info.append("這是用過去的股價模擬的，以後不一定一樣；7 種差很少，主要是「抱久一點」比「一直換」好")
        if old:
            m0, m1 = old["strategies"][v["_active"]], t[v["_active"]]["month"]
            info.append(f"十年歷史偏樂觀：同一個模型考它沒學過的 {old_years()}，現在的賣法每個月只有 {m0 * 100:+.1f}%（十年歷史 {m1 * 100:+.1f}%），"
                        f"大盤 {old['index'] * 100:+.1f}%、隨便選 {old['random'] * 100:+.1f}%；2008 年金融海嘯還從最高點跌掉大約 {old['drop'] * 100:.0f}%")
        if v["_locked"]:
            info.append("你在設定裡指定了賣法（house_strategy），寵物只比較、不會自己換")
        else:
            info.append(f"寵物自己選：每週六比一次，十年歷史＋上線後合起來，別的賣法每個月多賺 {house_fund.SWITCH_MARGIN * 100:.1f} 個百分點以上、"
                        f"而且上線滿 {house_fund.LIVE_MIN} 個交易日才會換（現在 {n} 天）")
        hist = [x for x in v["_hist"] if x["kind"] == "strategy"][-5:]
        if hist:
            info.append("換過：" + "、".join(f"{house_fund.mmdd(x['date'])} {strat_name(x['from'])}→{strat_name(x['to'])}" for x in hist))
        lay.addWidget(house_label(bullet_html(info), 12))
        lay.addWidget(house_label(house_note(), 11, "#A08878"))
        ok = QPushButton("關閉")
        ok.clicked.connect(self.accept)
        button_row(lay, ok)


def model_name(key):
    m = house_fund.MODEL.get(key)
    return m["name"] if m else house_fund.OLD_MODELS.get(key) or house_fund.MODEL[house_fund.DEFAULT_MODEL]["name"]


def model_rule_text():
    return (f"每週六比一次：十年歷史＋上線後的成績合起來，別的學法準度要多 {house_fund.TOUR_GAIN * 100:.1f} 分以上、"
            f"而且上線滿 {house_fund.LIVE_MIN} 個交易日才會換。用十年歷史試過，只看最近幾個月誰準就換誰，準度反而會少 1～2 分")


IC_NOTE = ("預測準度 = 每天全部股票「預測的排名」跟「真正漲跌的排名」有多像（抱 5、10、20 天的平均），0 分跟亂猜一樣；"
           "好的選股模型大約 3～10 分。每一天都只用前一個交易日以前的資料預測，不偷看")


def ic_text(v):
    """預測準度寫成「分」；四捨五入以後是 0 的不要寫成 -0.0"""
    return "－" if v is None else f"{round(v * 100, 1) + 0.0:+.1f}"


class AccuracyStrip(QWidget):
    """一種學法每天的預測準度小圖：中間的線是 0 分（亂猜），那天比亂猜準往上、比亂猜差往下，粗線是最近 10 天平均。
    6 張用同一個刻度、同一排日子、上下對齊；滑鼠移到一張上面，6 張一起標出同一天"""
    MIN_SLOTS = 20                                              # 天數很少的時候，小棒也不要變得很粗
    H, AXIS_H = 54, 15

    def __init__(self, key, series, scale, peers, axis=False):
        super().__init__()
        self.key, self.series, self.scale, self.peers = key, series, scale, peers
        self.vals, self.avg = series["v"][key], series["avg"][key]
        self.axis = axis                                        # 最下面那一張多一排日期
        self.hover = None
        peers.append(self)
        self.setMinimumWidth(300)
        self.setFixedHeight(self.H + (self.AXIS_H if axis else 0))
        self.setMouseTracking(True)

    def plot_rect(self):
        return QRectF(30, 3, self.width() - 34, self.H - 6)

    def slot(self):
        return self.plot_rect().width() / max(len(self.vals), self.MIN_SLOTS)

    def x_of(self, i):
        return self.plot_rect().left() + self.slot() * (i + 0.5)

    def y_of(self, v):
        pr = self.plot_rect()
        return pr.center().y() - v * 100 / self.scale * pr.height() / 2

    def bar_rects(self):
        w = min(9.0, self.slot() - 2.5)
        y0 = self.y_of(0)
        return [None if v is None else QRectF(self.x_of(i) - w / 2, min(y0, self.y_of(v)), w, abs(self.y_of(v) - y0))
                for i, v in enumerate(self.vals)]

    def day_at(self, x):
        i = int((x - self.plot_rect().left()) // self.slot())
        return i if 0 <= i < len(self.vals) else None

    def date_ticks(self):
        """下面要標日期的日子：第一天、最後一天、每個月的第一個交易日（太擠就不標）"""
        days = self.series["days"]
        out = []
        for i in [0, len(days) - 1] + [i for i in range(1, len(days)) if days[i][:6] != days[i - 1][:6]]:
            if all(abs(self.x_of(i) - self.x_of(k)) >= 40 for k in out):
                out.append(i)
        return sorted(out)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        t = theme()
        ink, soft = QColor(t["text"]), QColor(t["text"])
        soft.setAlpha(150)
        pr, y0 = self.plot_rect(), self.y_of(0)
        f = p.font()
        f.setPixelSize(10)
        p.setFont(f)
        p.setPen(soft)
        for v, text in ((self.scale, f"+{self.scale}"), (0, "0"), (-self.scale, f"-{self.scale}")):
            y = min(max(self.y_of(v / 100) - 7, 0), self.H - 14)
            p.drawText(QRectF(0, y, 25, 14), Qt.AlignRight | Qt.AlignVCenter, text)
        if self.axis:
            for i in self.date_ticks():
                x = min(max(self.x_of(i) - 20, 0), self.width() - 40)
                p.drawText(QRectF(x, self.H, 40, self.AXIS_H), Qt.AlignCenter, house_fund.mmdd(self.series["days"][i]))
        if self.hover is not None:
            band = QColor(t["text"])
            band.setAlpha(34)
            p.fillRect(QRectF(self.x_of(self.hover) - self.slot() / 2, 0, self.slot(), self.H), band)
        p.setPen(QPen(QColor(185, 174, 144), 1))
        p.drawLine(QPointF(pr.left(), y0), QPointF(pr.right(), y0))
        for i, r in enumerate(self.bar_rects()):
            if r is None or r.height() <= 0:
                continue
            up = self.vals[i] > 0
            color = QColor(HOUSE_UP if up else HOUSE_DOWN)
            if not self.series["final"][i]:                     # 答案還沒全部出來 → 淡色
                color.setAlpha(110)
            tip, rad = (r.top() if up else r.bottom()), min(3.0, r.width() / 2, r.height())
            path = QPainterPath()                               # 遠離 0 的那一頭是圓的、貼著 0 的那一頭是平的
            path.moveTo(r.left(), y0)
            path.lineTo(r.left(), tip + (rad if up else -rad))
            path.quadTo(r.left(), tip, r.left() + rad, tip)
            path.lineTo(r.right() - rad, tip)
            path.quadTo(r.right(), tip, r.right(), tip + (rad if up else -rad))
            path.lineTo(r.right(), y0)
            path.closeSubpath()
            p.fillPath(path, color)
        pts = [QPointF(self.x_of(i), self.y_of(a)) for i, a in enumerate(self.avg) if a is not None]
        if len(pts) > 1:
            for color, w in ((QColor(t["bg"]), 3.6), (ink, 1.8)):   # 先畫一圈底色，粗線壓在小棒上才看得清楚
                p.setPen(QPen(color, w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPolyline(QPolygonF(pts))
        p.end()

    def tip_text(self, i):
        s = self.series
        lines = [f"{house_fund.day_label(s['days'][i])}　{model_name(self.key)}：{ic_text(self.vals[i])} 分"]
        if self.avg[i] is not None:
            lines.append(f"最近 {house_fund.IC_AVG} 天平均：{ic_text(self.avg[i])} 分")
        lines.append("其他：" + "、".join(f"{m['name']} {ic_text(s['v'][m['key']][i])}" for m in house_fund.MODELS
                                          if m["key"] != self.key))
        if not s["final"][i]:
            lines.append("（答案還沒全部出來，之後會再變）")
        return "\n".join(lines)

    def set_hover(self, i):
        for s in self.peers:
            if s.hover != i:
                s.hover = i
                s.update()

    def mouseMoveEvent(self, e):
        if e.buttons():                                         # 按著拖曳：讓卡片自己移動
            e.ignore()
            return
        i = self.day_at(e.position().x())
        self.set_hover(i)
        if i is None:
            QToolTip.hideText()
        else:
            QToolTip.showText(e.globalPosition().toPoint(), self.tip_text(i), self)

    def leaveEvent(self, e):
        self.set_hover(None)
        super().leaveEvent(e)


def accuracy_legend(series):
    days = series["days"]
    gap = "&nbsp;" * 5
    return (f"<b>每天的預測準度</b>（{house_fund.mmdd(days[0])}～{house_fund.mmdd(days[-1])}，一根小棒 = 一個交易日，"
            f"{len(house_fund.MODELS)} 張用同一個刻度）<br>"
            f"<span style='color:{HOUSE_UP};'>■</span> 往上：那天比亂猜準{gap}"
            f"<span style='color:{HOUSE_DOWN};'>■</span> 往下：比亂猜差{gap}<b>━</b> 最近 {house_fund.IC_AVG} 天平均<br>"
            "淡色：答案還沒全部出來，之後會再變。單獨一天會跳來跳去，看粗線比較準；滑鼠移上去看分數")


class AccuracyTableDialog(MovableCard):
    """每天準度小圖的數字版：每個交易日、每種學法的預測準度"""
    def __init__(self, pet):
        super().__init__(None)
        self.setWindowTitle("每天的預測準度")
        v = house_view(pet)
        ch, s, res = v["_champ"], v["_ic"], v["_models"]
        lay = dialog_frame(self, "每天的預測準度（分）", plane_pixmap(3), 560)

        def row(first, vals, tag="td"):
            pad = "padding:2px 10px;"
            return (f"<tr><{tag} align='left' style='padding:2px 10px 2px 0;'>{first}</{tag}>" + "".join(
                f"<{tag} align='right' style='{pad} color:{money_color((x or 0) * 10000)};'>{ic_text(x)}</{tag}>" for x in vals) + "</tr>")
        keys = [m["key"] for m in house_fund.MODELS]
        rows = ["<tr><th align='left' style='padding:2px 10px 2px 0;'>日期</th>" + "".join(
                    f"<th align='right' style='padding:2px 10px;'>{model_name(k)}{'★' if k == ch else ''}</th>" for k in keys) + "</tr>",
                row("十年歷史", [res[k]["hist"] for k in keys], "th"),
                row("上線後平均", [res[k]["live"] for k in keys], "th")]
        for i in reversed(range(len(s["days"]))):
            rows.append(row(house_fund.day_label(s["days"][i]) + ("" if s["final"][i] else "＊"), [s["v"][k][i] for k in keys]))
        box = QWidget()
        bl = QVBoxLayout(box)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.addWidget(house_label("<table width='100%'>" + "".join(rows) + "</table>", 12))
        lay.addWidget(FitScroll(box, 0.6))
        lay.addWidget(house_label("★ 現在用的學法｜＊ 那天的答案還沒全部出來，之後會再變<br>" + IC_NOTE, 12))
        lay.addWidget(house_label(house_note(), 11, "#A08878"))
        ok = QPushButton("關閉")
        ok.clicked.connect(self.accept)
        button_row(lay, ok)


class ModelDialog(MovableCard):
    """7 種學法：預測準度、每天的準度小圖、現在用哪一個、換過哪些、每種怎麼學"""
    def __init__(self, pet):
        super().__init__(None)
        self.setWindowTitle("模型比較")
        v = house_view(pet)
        res, ch, series, self.strips = v["_models"], v["_champ"], v["_ic"], []
        lay = dialog_frame(self, f"寵物的 {len(house_fund.MODELS)} 種學法", plane_pixmap(3), 600)
        box = QWidget()                                         # 全部放在同一個可以捲的地方：螢幕小的時候按鈕還是看得到
        col = QVBoxLayout(box)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(10)
        scale, legend = house_fund.ic_scale(series), None
        if series["days"]:
            legend = house_label(accuracy_legend(series), 12)
            col.addWidget(legend)
        else:
            col.addWidget(house_label(HOUSE_NO_MODEL if not v["_ready"] else
                                      "每天的準度小圖：模型上線滿 5 個交易日、知道第一批答案以後，會畫在每種學法的右邊", 13))
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(4)
        grid.setColumnStretch(1, 1)
        for i, m in enumerate(house_fund.MODELS):
            r = res[m["key"]]
            name = f"<span style='font-size:14px;'><b>{m['name']}</b>{' ★現在用' if m['key'] == ch else ''}</span><br>"
            name += f"十年歷史 <b style='color:{money_color((r['hist'] or 0) * 10000)};'>{ic_text(r['hist'])}</b> 分<br>"
            name += f"上線後 {ic_text(r['live'])} 分（{r['n']} 天）" if r["live"] is not None else "上線後：還沒有成績"
            lbl = house_label(name, 12)
            lbl.setFixedWidth(174)                              # 「合議＋公司成績 ★現在用」要放得進一行
            grid.addWidget(lbl, i, 0, Qt.AlignTop)
            if series["days"]:
                grid.addWidget(AccuracyStrip(m["key"], series, scale, self.strips, axis=m is house_fund.MODELS[-1]),
                               i, 1, Qt.AlignTop)
            elif r["hist"] is not None:
                grid.addWidget(house_label(f"{r['hit0'] * 100:.0f}% 的日子比亂猜準；照它選股，每個月 {r['month'] * 100:+.1f}%（扣掉成本）", 12), i, 1)
        col.addLayout(grid)
        info = []
        c = (v["_check"] or {}).get("model") or {}
        if c.get("best") in house_fund.MODEL and c["best"] != ch and not c.get("switched"):
            info.append(f"「{model_name(c['best'])}」合起來多 {c['gain'] * 100:.1f} 分，還沒超過門檻，先不換")
        hist = [x for x in v["_hist"] if x["kind"] == "model"][-5:]
        if hist:
            info.append("換過：" + "、".join(f"{house_fund.mmdd(x['date'])} {model_name(x['from'])}→{model_name(x['to'])}" for x in hist))
        if info:
            col.addWidget(house_label("<b>現在的狀況</b><br>" + bullet_html(info), 12))
        how, old = [], house_fund.old_exam()
        for m in house_fund.MODELS:
            r = res[m["key"]]
            how.append(f"{m['name']}{'（★現在用）' if m['key'] == ch else ''}：{m['desc']}" + (
                f"。十年歷史：{r['hit0'] * 100:.0f}% 的日子比亂猜準，照它選股每個月 {r['month'] * 100:+.1f}%" if r["hist"] is not None else "")
                + (f"。它沒學過的 {old_years()}：準度 {old['ic'] * 100:.1f} 分、{old['hit'] * 100:.0f}% 的日子比亂猜準"
                   if old and m["key"] == house_fund.DEFAULT_MODEL else ""))
        col.addWidget(house_label("<b>每種學法怎麼學</b><br>" + bullet_html(how), 12))
        col.addWidget(house_label("<b>什麼時候會換、分數怎麼算</b><br>" + bullet_html([model_rule_text(), IC_NOTE]), 12))
        col.addStretch(1)
        scroll = FitScroll(box, 0.7)
        if legend:                                              # 螢幕放得下的話，每種學法的小圖不用捲就一次看得完
            legend.ensurePolished()
            charts = legend.heightForWidth(540) + col.spacing() + grid.sizeHint().height()
            scroll.setMinimumHeight(min(charts, scroll.max_height()))
        lay.addWidget(scroll)
        lay.addWidget(house_label(house_note(), 11, "#A08878"))
        nums = secondary(QPushButton("看每天的數字"))
        nums.setEnabled(bool(series["days"]))
        nums.clicked.connect(lambda: show_dialog(AccuracyTableDialog(pet)))
        ok = QPushButton("關閉")
        ok.clicked.connect(self.accept)
        button_row(lay, nums, ok)


class ModelCard(MovableCard):
    """寵物換學法了：換成哪個、為什麼、每種學法的預測準度"""
    def __init__(self, pet, ev):
        super().__init__(None)
        self.setWindowTitle("買房基金換學法")
        lay = dialog_frame(self, "寵物換學法了", house_pixmap(2, 2), 460)
        lay.addWidget(house_label(f"「{model_name(ev['from'])}」 → <b>「{model_name(ev['to'])}」</b>", 18))
        lay.addWidget(house_label(f"十年歷史＋上線後 {ev.get('n', 0)} 個交易日的成績合起來，預測準度多 {ev.get('gain', 0) * 100:.1f} 分", 13))
        lay.addWidget(house_label(html.escape(house_fund.MODEL[ev["to"]]["desc"]), 13))
        t = house_view(pet)["_models"]
        lines = []
        for m in sorted(house_fund.MODELS, key=lambda x: -(t[x["key"]]["all"] or -9)):
            ic = t[m["key"]]["all"]
            mark = "　← 現在用" if m["key"] == ev["to"] else "　（原本的）" if m["key"] == ev["from"] else ""
            lines.append(f"・{m['name']}：預測準度 <span style='color:{money_color((ic or 0) * 10000)};'>{ic_text(ic)}</span> 分{mark}")
        lay.addWidget(house_label("<b>每種學法的預測準度（合起來）</b><br>" + "<br>".join(lines), 13))
        lay.addWidget(house_label(IC_NOTE, 11, "#8A6A5E"))
        more = secondary(QPushButton("模型比較"))
        more.clicked.connect(lambda: (self.accept(), show_dialog(ModelDialog(pet))))
        ok = QPushButton("知道了")
        ok.clicked.connect(self.accept)
        lay.addWidget(house_label(house_note(), 11, "#A08878"))
        button_row(lay, more, ok)


class RestartDialog(MovableCard):
    """確認要不要歸零重新開始（一次只歸零一條支線，另一條不會動）"""
    def __init__(self, pet, line="tw"):
        super().__init__(None)
        self.setWindowTitle("重新開始")
        self.pet, self.line = pet, line
        us = line == "us"
        lay = dialog_frame(self, f"{'美股' if us else '台股'}支線要歸零重新開始嗎？", house_pixmap(0, 2), 420)
        now, start = (house_us.usd(us_total(pet)), house_us.usd(house_us.START_CASH, cents=False)) if us else (f"{house_total(pet):,.0f} 元", f"{house_fund.START_CASH:,} 元")
        lay.addWidget(house_label(f"現在 {now} 會變回 {start}、房子回到空地，手上的股票、交易紀錄和{'小' if us else '復盤'}報告都重來。{'台股' if us else '美股'}支線不會動。<br>"
                                  f"舊的紀錄會搬到 house_fund/{'us/' if us else ''}archive 資料夾（不會刪掉）"
                                  + ("。" if us else "；模型學到的東西（準度、每天更新的比重、7 種賣法的假帳戶）都會留著。"), 13))
        go = QPushButton("歸零重新開始")
        go.clicked.connect(self.do_restart)
        no = secondary(QPushButton("取消"))
        no.clicked.connect(self.reject)
        button_row(lay, no, go)

    def do_restart(self):
        us = self.line == "us"
        ok = (self.pet.house_us if us else self.pet.house).restart()
        self.accept()
        if ok:
            self.pet.speak("美股支線歸零了，從 1,000 美元重新開始蓋房子！" if us else "買房基金歸零了，從 1,000 元重新開始蓋房子！", 8)
        else:
            self.pet.speak(f"寵物正在下載{'美股' if us else '證交所'}的資料，等一下再按一次重新開始～", 8)


class InsureDialog(MovableCard):
    """美股保險：規則、開關、現在的 S&P 500、用以前的股價模擬的好處和壞處"""
    def __init__(self, pet):
        super().__init__(None)
        self.setWindowTitle("美股保險")
        self.pet = pet
        lay = dialog_frame(self, "美股保險<br><span style='font-size:13px; font-weight:normal;'>美股轉弱的時候，先不買新的股票</span>", house_pixmap(3, 2), 500)
        n = house_fund.US_AVG
        lay.addWidget(house_label(f"<b>規則</b>：S&P 500（美國 500 家大公司的指數）收盤低於最近 {n} 天的平均，就先不買新的；回到平均以上再買。"
                                  "手上的股票照原本的賣法，不會因為這個賣掉。"))
        self.on = QCheckBox("打開美股保險")
        self.on.setStyleSheet("QCheckBox { font-size: 15px; font-weight: bold; }")
        self.on.setChecked(bool(S["house_us_insurance"]))
        self.on.clicked.connect(self.turn)
        lay.addWidget(self.on)
        self.status = house_label("", 13, "#5A3A2E")
        lay.addWidget(self.status)
        ex = house_fund.us_exam()
        if ex:
            cell = lambda x: f"<b>{x['x']:.2f} 倍</b>，{'不到 1' if 0 < x['lose'] < 0.005 else round(x['lose'] * 100)}% 會賠錢"
            rows = "".join(f"<tr><td style='padding:2px 14px 2px 0;'>{r['first']}～{r['last']} 年</td><td style='padding:2px 14px 2px 0;'>{cell(r['off'])}</td><td>{cell(r['on'])}</td></tr>" for r in ex["rows"])
            lay.addWidget(house_label(f"<b>用以前的股價模擬</b>：1,000 元玩 {ex['years']} 年（同時抱 {ex.get('slots', 1)} 支），中間的成績和賠錢的機率<table><tr style='color:#8A6A5E;'><td></td><td>不開</td><td>打開</td></tr>{rows}</table>", 13))
            a, b = ex["good"], ex["bad"]
            lay.addWidget(house_label(f"・好處幾乎都來自 {a['year']} 年那次大跌：那一年從 {a['off'] * 100:+.0f}% 變成 {a['on'] * 100:+.0f}%<br>"
                                      f"・壞處是會錯過反彈：{b['year']} 年從 {b['off'] * 100:+.0f}% 變成 {b['on'] * 100:+.0f}%<br>"
                                      "・這麼大的空頭只有一次，看不出是不是剛好；它沒有通過事先寫好的標準，所以預設不開", 13))
        lay.addWidget(house_label("打開才會查 Yahoo Finance：每個平日早上查一次 S&P 500 的收盤價，不會傳你的資料。查不到的時候照平常買，卡片上會寫。", 12, "#8A6A5E"))
        lay.addWidget(house_label(house_note(), 11, "#A08878"))
        ok = QPushButton("關閉")
        ok.clicked.connect(self.accept)
        button_row(lay, ok)
        self.timer = QTimer(self)                                # 打開以後在背景查，查到了這裡自己更新
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1000)
        self.refresh()

    def status_text(self):
        us = self.pet.house.us_now()
        if us is None:
            return "現在：關著"
        if not S["house_enabled"]:
            return "已經打開，但是買房基金遊戲關著（右鍵 → 寵物買房基金 → 打開遊戲）"
        if us:
            return "現在：" + html.escape(house_fund.us_text(us))
        return "現在：正在查 S&P 500…" if "us" not in self.pet.house.market.d["tries"] else "現在：連不到 Yahoo Finance，15 分鐘後會再試。查不到的時候照平常買"

    def refresh(self):
        text = self.status_text()
        if text != self.status.text():
            card_say(self, self.status, text)

    def turn(self, on):
        self.pet.set_house_insurance(bool(on))
        self.refresh()


class HouseWorker(QObject):
    """每分鐘看一次要不要做事（抓資料、買賣、週末報告），要的話在背景執行緒做，做完通知畫面。台股、美股各一個；switch = 多看哪個開關"""
    events = Signal(list)

    def __init__(self, house, parent=None, switch="house_enabled"):
        super().__init__(parent)
        self.house, self.switch = house, switch
        self.busy = False

    def check(self, force=False):
        if self.busy or (not force and not (S["house_enabled"] and S[self.switch])):
            return False
        try:
            if not force and not self.house.due():
                return False
        except Exception as err:
            print("[買房基金] 檢查失敗：", err)
            return False
        self.busy = True

        def run():
            ev = []
            try:
                ev = self.house.run()
            except Exception:
                traceback.print_exc()
            finally:
                self.busy = False
            if ev:
                self.events.emit(ev)
        threading.Thread(target=run, daemon=True).start()
        return True


class QuoteWorker(QObject):
    """資產總覽要的即時股價：在背景問手上那幾支（台股問證交所、美股問 Yahoo），問完通知畫面（同時只問一次；手上沒有股票就不用問）"""
    done = Signal(bool)

    def __init__(self, house, parent=None):
        super().__init__(parent)
        self.house = house
        self.busy, self.off = False, os.environ.get("DESKTOPPET_NO_NETWORK") == "1"

    def ask(self):
        v = self.house.view or {}
        if self.busy or self.off or not (v.get("pos") or v.get("lots")):
            return False
        self.busy = True

        def run():
            ok = False
            try:
                ok = self.house.look()
            except Exception:
                traceback.print_exc()
            finally:
                self.busy = False
            self.done.emit(ok)
        threading.Thread(target=run, daemon=True).start()
        return True


class PhoneWorker(QObject):
    """手機通知：每 30 秒看一次有沒有還沒傳的買賣，有就在背景加密、傳給 Bark；傳不出去晚一點再試"""
    done = Signal(dict)

    def __init__(self, phone, view, parent=None, us=lambda: None):
        super().__init__(parent)
        self.phone, self.view, self.us = phone, view, us          # view、us = 台股、美股支線現在的存檔
        self.busy = self.broken = False

    def tick(self):
        if self.busy or self.broken or not S["phone_notify"]:
            return False
        try:
            msg = self.phone.next_message(self.view(), None, bool(S["phone_weekly"]), self.us())
        except Exception:                                       # 存檔看不懂：印一次就好，不要每 30 秒印一次
            traceback.print_exc()
            self.broken = True
            return False
        return self.start(msg) if msg else False

    def start(self, msg):
        if self.busy:
            return False
        self.busy = True

        def run():
            ok, why = False, "net"
            try:
                ok, why = self.phone.send(msg)
            except Exception:
                traceback.print_exc()
            finally:
                self.busy = False
            self.done.emit({"ok": ok, "why": why, "test": bool(msg.get("test"))})
        threading.Thread(target=run, daemon=True).start()
        return True


def card_say(dlg, label, text):
    """換掉卡片上的一段字，再重新算卡片高度"""
    label.setText(text)
    refit(dlg, label)


class PhoneDialog(MovableCard):
    """一步步把買房基金的買賣通知連到 iPhone（Bark）"""
    KEY_HELP = {"format": "看不出代碼在哪裡：請在 Bark 首頁選「复制Key」再貼一次",
                "empty": "Bark 還沒準備好（複製到的是 YOUR_KEY）：先在 Bark 首頁把通知打開，再複製一次",
                "server": "寵物只會連 Bark 官方的伺服器（api.day.app），這串是別的網址"}

    def __init__(self, pet):
        super().__init__(None)
        self.setWindowTitle("手機通知")
        self.pet, self.phone = pet, pet.phone
        self.show_pw = not self.phone.d["ok"]                    # 設定好以後就遮起來，別人看不到
        lay = dialog_frame(self, "買賣時通知我的 iPhone<br><span style='font-size:13px; font-weight:normal;'>"
                                 "用免費的 Bark App，只要設定一次</span>", pet_icon_pixmap(pet), 500)
        small = (self.screen() or QApplication.primaryScreen()).availableGeometry().height() < 620    # 筆電放大 150%：排緊一點才放得下
        lay.setSpacing(4 if small else 10)
        lay.addWidget(house_label("<b>1.</b> iPhone 到 App Store 裝 <b>Bark</b>，打開後允許通知。"))
        lay.addWidget(house_label("<b>2.</b> 在 Bark 首頁按「复制」右邊的小箭頭，選「<b>复制Key</b>（Copy Key）」，傳到這台電腦貼在這裡："))
        self.key = QLineEdit()
        lay.addWidget(self.key)
        lay.addWidget(house_label("<b>3.</b> 在 Bark 首頁按「<b>加密设置</b>（Encryption Settings）」，在 <b>Key</b> 打下面這 16 個字"
                                  "（中間沒有空格），其他不用改，再按「<b>完成</b>（Done）」："))
        self.pw = house_label("", 22)
        self.pw.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.eye, self.renew = secondary(QPushButton("顯示")), secondary(QPushButton("換一組"))
        for b in (self.eye, self.renew):
            b.setStyleSheet(b.styleSheet() + "QPushButton { padding: 4px 12px; font-size: 13px; }")
        self.eye.clicked.connect(self.toggle_pw)
        self.renew.clicked.connect(self.new_pw)
        row = QHBoxLayout()
        row.setContentsMargins(18, 0, 0, 0)
        row.addWidget(self.pw, 1)
        row.addWidget(self.eye)
        row.addWidget(self.renew)
        lay.addLayout(row)
        lay.addWidget(house_label("<b>4.</b> 按「傳測試通知」，手機跳出「寵物連上你的手機了」就完成。"))
        self.on = QCheckBox("買進、賣出時通知我")
        self.weekly = QCheckBox("每週六早上傳一則小報告（沒收到就知道寵物停了）")
        for cb, k in ((self.on, "phone_notify"), (self.weekly, "phone_weekly")):
            cb.setChecked(bool(S[k]) and (k != "phone_notify" or self.phone.started()))
            cb.setStyleSheet("QCheckBox { font-size: 14px; }")
            lay.addWidget(cb)
        self.on.clicked.connect(self.turn)
        self.weekly.clicked.connect(self.turn_weekly)
        self.status = house_label("", 13, "#5A3A2E")
        lay.addWidget(self.status)
        note = house_label("電腦要開著、寵物有在跑才會馬上通知（螢幕關掉、鎖定都沒關係，睡眠不行）。只傳時間、股票、價格、股數、賺賠和基金金額，"
                           "先加密才送到 Bark（api.day.app）。代碼和密碼只存在這台電腦的 phone_token.json。", 11, "#A08878")
        if small:
            note.deleteLater()
        else:
            lay.addWidget(note)
        self.go, self.off, close = QPushButton("傳測試通知"), secondary(QPushButton("取消連結")), secondary(QPushButton("關閉"))
        self.go.clicked.connect(self.test)
        self.off.clicked.connect(self.unlink)
        close.clicked.connect(self.reject)
        button_row(lay, self.go, self.off, close)
        pet.phone_worker.done.connect(self.on_done)
        self.refresh()

    def say(self, text):
        card_say(self, self.status, text)

    def refresh(self):
        key, pw = self.phone.d["key"], self.phone.password()
        self.key.setPlaceholderText(f"已經存好了（{key[:4]}…{key[-3:]}），換手機才要再貼" if key else "貼上代碼（貼整串網址也可以）")
        self.pw.setText("<span style=\"font-family:Consolas,'DejaVu Sans Mono',monospace;\">" + "".join(     # 4 個字換一次顏色：好對照，又不會多打空格
            f"<span style='color:{'#C0601A' if i % 8 else '#3F6FA8'};'>{pw[i:i + 4] if self.show_pw else '••••'}</span>"
            for i in range(0, 16, 4)) + "</span>")
        self.eye.setVisible(not self.show_pw)
        self.off.setVisible(bool(key))
        self.say("現在：" + html.escape(self.phone.status(bool(S["phone_notify"]))))

    def toggle_pw(self):
        self.show_pw = True
        self.refresh()

    def new_pw(self):
        self.phone.password(new=True)
        self.show_pw = True
        self.refresh()
        self.say("換好了：手機上 Bark 的「加密设置」也要改成這一組，改好再傳一次測試通知")

    def test(self):
        text = self.key.text().strip()
        why = self.phone.set_key(text) if text else "" if self.phone.d["key"] else "none"
        if why:
            self.say(self.KEY_HELP.get(why, "先把 Bark 的代碼貼到第 2 步的格子裡"))
            return False
        if not self.pet.phone_worker.start(phone_push.test_message(self.pet.house.view, self.pet.house_us.view)):
            self.say("還在傳上一則，等幾秒再按一次")
            return False
        self.key.clear()
        self.refresh()
        self.go.setEnabled(False)
        self.say("傳送中…")
        return True

    def on_done(self, r):
        try:
            if not r["test"]:
                return self.refresh()
            self.go.setEnabled(True)
            if not r["ok"]:
                return self.say("傳不出去：" + phone_push.WHY[r["why"]])
            if not self.on.isChecked():                          # 第一次測試成功：直接打開
                self.on.setChecked(True)
                self.turn(True)
            self.say("已經送出去了！手機跳出「寵物連上你的手機了」就完成，之後買進、賣出會自動通知。<br>"
                     "手機寫的是 <b>Decryption Failed</b> 的話，是第 3 步的 16 個字沒打對，改好再傳一次。")
        except RuntimeError:                                     # 視窗已經關掉了
            pass

    def turn(self, on):
        if on and not self.phone.ready():
            self.on.setChecked(False)
            return self.say("先照上面的步驟設定，按「傳測試通知」成功以後會自動打開")
        if on:
            self.phone.begin(self.pet.house.view, self.pet.house_us.view)      # 以前的買賣不用再傳，從現在開始
        save_setting("phone_notify", bool(on))
        self.refresh()

    def turn_weekly(self, on):
        save_setting("phone_weekly", bool(on))
        if on:
            self.phone.skip_weeks(self.pet.house.view)

    def unlink(self):
        self.phone.forget()
        save_setting("phone_notify", False)
        self.accept()
        self.pet.speak("手機通知取消了，代碼和密碼都從這台電腦刪掉了", 6)


# ---------------- 買房基金・美股支線的畫面（計算在 house_us.py，跟台股支線分開的另一份錢）----------------
def us_price_note(x, failed=False):
    """這個價格是什麼時候的（白話，寫台灣時間）"""
    text = f"{tw_when(x['at'])} 的即時股價" if x["src"] == "live" else f"{house_fund.mmdd(x['date'])} 美股收盤價" if x["src"] == "close" else "買進的價格"
    return text + ("｜現在連不到 Yahoo Finance" if failed else "")


def us_next(pet):
    """下一次看是什麼時候（台灣時間）；關著就是空的"""
    return f"{house_us.when_text(pet.house_us.next_time())}" if S["house_enabled"] and S["us_house_enabled"] else ""


def us_guard_line(pet, short=False):
    """大盤保險現在的狀態（一行白話；short = 矮螢幕，不寫是哪一天、多少點）"""
    fund = pet.house_us
    g = fund.guard()
    if not g:
        return ""
    head = "大盤保險關著：" if not fund.cfg()["guard"] else "大盤保險擋著，先不買新的：" if g["below"] else "大盤保險：可以買，"
    return head + house_us.guard_text(g, short)


def card_room(dlg):
    """螢幕可以用的高度"""
    return (dlg.screen() or QApplication.primaryScreen()).availableGeometry().height()


class UsAssetPanel(AssetPanel):
    """美股支線的資產總覽：跟台股一樣的版面，錢是美元"""
    GAP = "<br>"                                                 # 「+US$1,234.56」比較長：百分比固定寫在下一行，三格才會一樣高

    def overview(self):
        return self.pet.house_us.overview()

    def round(self):
        return (self.pet.house_us.view or {}).get("round", 1)

    def money(self, v):
        return f"US$<b>{v:,.0f}</b>"

    def big(self, v):
        return f"<span style='font-size:18px;'>US$</span><span style='font-size:34px; font-weight:bold;'>{v:,.2f}</span>"

    def delta(self, v, pct=None, size=0):
        return usd_html(v, pct, size)

    def progress_text(self, v):
        return f"US$<b>{v:,.0f}</b> / {house_us.usd(house_us.GOAL, cents=False)}"

    def is_today(self, day):
        """美股還沒收盤才叫今天（收盤的時候台灣已經是隔天清晨了，直接寫日期比較清楚）"""
        et = house_us.et_time(house_fund.now_tw())
        return day == house_fund.ymd(et.date()) and et.hour * 60 + et.minute < house_us.close_at(day)

    def sold_text(self, o):
        return "含股息" if o["divs"] else f"{o['sold']} 筆"

    def show_holding(self, o, soft):
        fund, when = self.pet.house_us, us_next(self.pet)
        room = max(fund.cfg()["slots"] - len(o["list"]), 0) if when else 0
        wait = "先不買新的，S&P 500 回到平均以上才買" if fund.blocked() else f"{when} 挑新的"
        note = f"<span style='{soft}'>{us_price_note(max(o['list'], key=lambda x: (x['date'], x['at'])), self.failed)}" + (f"｜還可以再買 {room} 支：{wait}" if room else "") + "</span>" if o["list"] else ""
        self.hold.setText("<hr style='background:#E3D9BD; height:1px; border:none;'>".join(self.hold_html(x, soft) for x in o["list"]) + note
                          if o["list"] else "手上沒有股票" + (f"：{wait}" if when else ""))

    def hold_html(self, x, soft, short=False):
        arrow = "" if x["chg"] is None else "▲" if x["chg"] > 0.004 else "▼" if x["chg"] < -0.004 else "－"
        move = "" if x["chg"] is None else (f"<span style='color:{usd_color(x['chg'])}; font-weight:bold;'>{arrow} {abs(x['chg']):,.2f}（{pct_text(x['chg_pct'])}）</span>")
        what = f"<span style='{soft}'>&nbsp;{html.escape(x['what'])}</span>" if x["what"] else ""
        rank = f"｜第 {x['rank']} 名" if x["rank"] else "｜不在名單裡"
        rows = [(f"<span style='font-size:16px; font-weight:bold;'>{x['code']} {html.escape(x['name'])}</span>{what}",
                 f"<span style='font-size:16px; font-weight:bold;'>US${x['price']:,.2f}</span>&nbsp; {move}"),
                (f"{x['shares']:g} 股｜均價 {x['avg']:,.2f}｜{house_fund.mmdd(x['bought'])} 買，抱 {x['held']} 天{rank}", f"損益 {usd_html(x['unreal'], x['unreal_pct'])}")]
        return "".join(f"<table width='100%' cellspacing='0' cellpadding='1'><tr><td>{a}</td><td align='right'>{b}</td></tr></table>" for a, b in rows)


class UsMoneyChart(MoneyChart):
    """美股支線的金額走勢：單位是美元"""
    def tip_text(self, i):
        x = self.series[i]
        if i == 0:
            return f"從本金 {house_us.usd(house_us.START_CASH, cents=False)} 開始"
        sold = "".join(f"賣掉 {t['code']} {t['name']}：{house_us.usd(t['pnl'], True)}（{t['pnl_pct'] * 100:+.1f}%）\n" for t in x.get("also", []) + [x["trade"]] if t)
        return f"{house_fund.day_label(x['date'])}　{sold}基金 {house_us.usd(x['value'])}（比本金 {house_us.usd(x['value'] - house_us.START_CASH, True)}）"


class UsHouseDialog(AssetDialog):
    """買房基金・美股支線：資產總覽、怎麼挑股票、大盤保險、買賣紀錄、金額走勢小圖"""
    def __init__(self, pet):
        super().__init__(pet, "寵物買房基金・美股支線")
        v = us_view(pet)
        room, own = card_room(self), len(house_us.bag(v))
        small, tight = room < 780 + 40 * own, room < 760         # 螢幕比較矮：房子和走勢圖畫小一點；更矮的話少寫幾行（排名那個視窗都有）
        self.tight = tight
        self.assets = UsAssetPanel(pet, 4 if room >= 900 else 2 if small else 3, tight)
        lay = self.head("us")
        lay.addWidget(self.assets)
        self.info = house_label(self.info_text(), 13)
        lay.addWidget(self.info)
        trades, series = v["trades"], self.series()
        if (trades or len(series) > 2) and not (tight and own > 2):      # 很矮的螢幕又抱 3 支：放不下走勢圖
            row = QHBoxLayout()
            row.setSpacing(16)
            if trades:
                rows = "".join(f"<tr><td style='padding:1px 8px 1px 0;'>{house_fund.mmdd(t['sell_date'])}</td><td style='padding:1px 8px 1px 0;'>{t['code']} {html.escape(t['name'])}</td>"
                               f"<td align='right'>{usd_html(t['pnl'])}</td></tr>" for t in reversed(trades[-(4 if tight else 6):]))
                row.addWidget(house_label("<b>最近賣掉的</b><table>" + rows + "</table>", 13), 0, Qt.AlignTop)
            col = QVBoxLayout()
            col.setSpacing(2)
            col.addWidget(house_label("<b>金額走勢</b>（每個交易日記一點）", 13))
            self.chart = UsMoneyChart(series, 64 if tight else 96 if small else 130)
            col.addWidget(self.chart)
            row.addLayout(col, 1)
            lay.addLayout(row)
        rep, rank, ok = secondary(QPushButton("每週小報告")), secondary(QPushButton("排名和怎麼挑")), QPushButton("關閉")
        rep.clicked.connect(lambda: show_dialog(ReportDialog(pet, None, "us")))
        rank.clicked.connect(lambda: show_dialog(UsRankDialog(pet)))
        ok.clicked.connect(self.accept)
        lay.addWidget(house_label(("" if small else "現值和損益都已經扣掉現在賣出的手續費，所以真的賣掉時金額接得起來。") + US_NOTE, 11, "#A08878"))
        button_row(lay, rep, rank, ok)
        self.watch(pet.us_quotes)

    def info_text(self):
        fund, when = self.pet.house_us, us_next(self.pet)
        out = [f"只買個股：過去半年漲最多的 {fund.cfg()['slots']} 家大公司" + (f"｜下次看 {when}" if when else "")]
        line, R = us_guard_line(self.pet, self.tight), fund.ranking()
        if line:
            out.append(line)
        if R and not self.tight:
            out.append("現在前 3 名：" + "、".join(f"{c} {html.escape(house_us.name_of(c))} {h * 100:+.0f}%" for h, c, _ in R[:3]))
        if not house_us.stock_list():
            out.append("找不到公司名單 us_stocks.json：請按右鍵 → 設定 → 立即檢查更新。名單回來以前，美股支線先暫停")
        elif not R and fund.mk["tries"].get("daily"):
            out.append("連不到 Yahoo Finance，過幾分鐘會自己再試（之後會用當時的股價補做）")
        elif not R and when:
            out.append(f"正在連 Yahoo Finance 抓 {len(house_us.stock_list())} 家公司的股價（第一次大約 1 分鐘）…")
        if not when:
            out.append("美股支線目前關著：右鍵 → 寵物買房基金 → " + ("美股支線 → 打開美股支線" if S["house_enabled"] else "打開遊戲"))
        gain = fund.index_gain() if fund.view and fund.view["value_hist"] else None
        if gain is not None and not self.tight:
            out.append(f"從開始到現在，S&P 500 指數 {gain * 100:+.1f}%（只是拿來比）")
        return "<br>".join(out)

    def series(self):
        o = self.assets.o
        return self.pet.house_us.series(us_view(self.pet), o["total"], o["day"])

    def market_open(self):
        et = house_us.et_time(house_fund.now_tw())
        D = house_fund.ymd(et.date())
        return house_us.is_open(D) and 9 * 60 + 30 <= et.hour * 60 + et.minute <= house_us.close_at(D) + 5

    def refresh(self):
        super().refresh()
        text = self.info_text()
        if text != self.info.text():
            card_say(self, self.info, text) if self.isVisible() else self.info.setText(text)


class UsTradeCard(MovableCard):
    """美股支線的買賣：賣掉哪幾支、買了哪幾支、為什麼"""
    def __init__(self, pet, ev):
        super().__init__(None)
        self.setWindowTitle("美股支線")
        sold, bought, soft = ev["sold"], ev["bought"], "#8A6A5E"
        when = tw_when(ev["at"]) + ("" if ev["live"] else "（補做）")
        lay = dialog_frame(self, f"美股支線・{'、'.join(n for n, x in (('賣出', sold), ('買進', bought)) if x)}<br><span style='font-size:13px; font-weight:normal;'>{when}</span>",
                           house_pixmap(house_fund.stage_of(ev["after"]), 2) if sold else plane_pixmap(3), 440)
        n, low = len(sold) + len(bought), card_room(self) < 760
        tight, mini = n > (1 if low else 2), n > (2 if low else 3)       # 一次好幾支：每支少寫一點（更多支就各寫兩行），螢幕才放得下

        def table(rows):
            return house_label("<table>" + "".join(f"<tr><td style='padding:1px 14px 1px 0; color:{soft};'>{a}</td><td>{b}</td></tr>" for a, b in rows) + "</table>")
        for t in sold:
            name = f"賣掉 <b>{t['code']} {html.escape(t['name'])}</b>"
            if mini:
                lay.addWidget(house_label(f"<span style='font-size:16px;'>{name}　{usd_html(t['pnl'], t['pnl_pct'])}</span><br>{t['sell_price']:,.2f} 美元 × {t['shares']:g} 股，抱了 {t['held']} 天", 13))
                continue
            lay.addWidget(house_label(name, 17))
            lay.addWidget(table([("賣出價", f"{t['sell_price']:,.2f} 美元 × {t['shares']:g} 股（{house_fund.mmdd(t['date'])} 買 @ {t['price']:,.2f}，抱了 {t['held']} 天）"),
                                 ("這一筆", usd_html(t["pnl"], t["pnl_pct"], 18))]))
            lay.addWidget(house_label("為什麼賣：" + html.escape(t["why_sold"]), 13))
        for x in bought:
            why, name = [html.escape(q) for q in house_us.why_lines(x["why"])], f"買進 <b>{x['code']} {html.escape(x['name'])}</b>"
            if mini:
                lay.addWidget(house_label(f"<span style='font-size:16px;'>{name}</span>　{html.escape(x.get('what') or '')}<br>{x['price']:,.2f} 美元 × {x['shares']:g} 股，一共花 {house_us.usd(x['cost'])}<br>{why[0]}", 13))
                continue
            lay.addWidget(house_label(name if tight else f"買進<br>{stock_title(x['code'], x['name'])}", 17))
            lay.addWidget(table(([("做什麼", html.escape(x["what"]))] if x.get("what") else [])
                                + [("買進價", f"{x['price']:,.2f} 美元 × {x['shares']:g} 股"), ("一共花", f"<b>{house_us.usd(x['cost'])}</b>（含手續費 {house_us.usd(x['fee'])}）")]))
            lay.addWidget(house_label("為什麼買：" + "；".join(why[:1] if tight else why), 13))
        if bought:
            lay.addWidget(house_label(f"之後怎麼賣：先抱滿 {house_us.MIN_HOLD} 個交易日（大約 3 個月），名次掉到後面一半才賣。每一次都可能賠", 13))
        elif ev.get("guard"):
            lay.addWidget(house_label("先不買新的：大盤保險擋著，" + html.escape(house_us.guard_text(ev["guard"])), 13))
        lay.addWidget(house_label(f"基金 <b>{house_us.usd(ev['after'], cents=False)}</b> / {house_us.usd(house_us.GOAL, cents=False)}｜現金 {house_us.usd(ev['cash'])}"))
        lay.addWidget(HouseBar(ev["after"]))
        if not ev["live"]:
            lay.addWidget(house_label("電腦沒開或連不到網路：用那天美東 10:30 的真實股價補做", 12, soft))
        house_buttons(self, lay, pet, "us")


class UsRankDialog(MovableCard):
    """美股支線現在的排名、怎麼挑怎麼賣、以前的成績"""
    def __init__(self, pet):
        super().__init__(None)
        self.setWindowTitle("美股支線的排名")
        fund = pet.house_us
        cfg, R, e, top = fund.cfg(), fund.ranking(), house_us.EVIDENCE, 10 if card_room(self) >= 760 else 6      # 螢幕矮就少列幾家
        own = {x["code"] for x in house_us.bag(fund.view)}
        lay = dialog_frame(self, "美股支線：排名和怎麼挑<br><span style='font-size:13px; font-weight:normal;'>只買個別公司，不買 ETF</span>", house_pixmap(4, 2), 540)
        lay.addWidget(house_label(f"・從 S&P 500 的 {len(house_us.stock_list())} 家大公司裡，挑<b>過去半年漲最多</b>的 {cfg['slots']} 支，錢平分、只買整數股<br>"
                                  f"・買了先抱滿 {house_us.MIN_HOLD} 個交易日，之後名次掉到後面一半才賣<br>"
                                  f"・大盤保險：S&P 500 低於最近 {house_us.GUARD_AVG} 天的平均，就先不買新的（{'開著' if cfg['guard'] else '關著'}）", 13))
        cell = "<td style='padding:1px 16px 1px 0;'>"
        rows = "".join(f"<tr>{cell}{i + 1}</td>{cell}<b>{c}</b> {html.escape(house_us.name_of(c))}{'（手上有）' if c in own else ''}</td>{cell}{html.escape(house_us.stock_list()[c][1])}</td>"
                       f"<td align='right' style='padding:1px 16px 1px 0;'>{h * 100:+.0f}%</td><td align='right'>{p:,.2f}</td></tr>" for i, (h, c, p) in enumerate(R[:top]))
        lay.addWidget(house_label((f"<b>現在的前 {top} 名</b>（{house_fund.mmdd(fund.mk['days'][-1])} 收盤，一共排了 {len(R)} 家）<table><tr style='color:#8A6A5E;'><td></td><td>公司</td><td>做什麼</td>"
                                   f"<td align='right' style='padding-right:16px;'>過去半年</td><td align='right'>股價（美元）</td></tr>{rows}</table>") if R else "股價還沒到齊：打開寵物、連上網路，大約 1 分鐘就會有", 13))
        line = us_guard_line(pet)
        if line:
            lay.addWidget(house_label(line, 13, "#5A3A2E"))
        head = "".join(f"{cell}{x}</td>" for x in ("", "這個方法", "隨便挑 2 家", "S&P 500 指數"))
        val = [("平均每個月", *(f"{e[k]['month'] * 100:+.2f}%" for k in ("me", "rnd", "idx"))), ("玩 5 年，中間的成績", *(f"{e[k]['five']:.2f} 倍" for k in ("me", "rnd", "idx"))),
               ("玩 5 年還在賠錢的機會", *(f"{e[k]['lose'] * 100:.0f}%" for k in ("me", "rnd", "idx"))), ("最深跌過", *(f"{e[k]['dd'] * 100:.0f}%" for k in ("me", "rnd", "idx")))]
        lay.addWidget(house_label(f"<b>用以前的真實股價照遊戲規則模擬</b>（{e['first']}～{e['last']} 年，1,000 美元開始）<table><tr style='color:#8A6A5E;'>{head}</tr>"
                                  + "".join(f"<tr>{cell}{r[0]}</td>{cell}<b>{r[1]}</b></td>{cell}{r[2]}</td>{cell}{r[3]}</td></tr>" for r in val) + "</table>", 13))
        w = e["world"]
        lay.addWidget(house_label(f"・這是考過很多種以後挑出來的，成績一定偏好。上線以後再拿 {w['n']} 個沒看過的市場考：平均每個月 {w['me'] * 100:+.2f}%，隨便挑 {w['rnd'] * 100:+.2f}%，{w['win']} 個比較好，日本和加拿大沒有用<br>"
                                  f"・比較老實的估計是每個月 {e['honest'] * 100:+.1f}% 左右，照這樣存到 10 萬美元大約 {e['years']} 年<br>"
                                  "・換成中小型公司就不行（一半的公司賺、另一半賠）；早年倒掉的公司查不到股價，也會讓成績偏好<br>"
                                  "・只抱 2 家公司，漲跌會很大，腰斬是有可能的。都是以前的成績，不是保證", 13))
        lay.addWidget(house_label(US_NOTE, 11, "#A08878"))
        ok = QPushButton("關閉")
        ok.clicked.connect(self.accept)
        button_row(lay, ok)


def add_us_menu(hm, pet):
    """右鍵選單：美股支線"""
    v = pet.house_us.view or {}
    um = hm.addMenu("美股支線" + (f"（{house_us.usd(v['_total'], cents=False)}）" if v.get("_total") else ""))
    a = QAction("打開美股支線（資產總覽、蓋房子進度）", um)
    a.triggered.connect(lambda: open_house(pet, "us"))
    um.addAction(a)
    last = v.get("last_trade")
    if last:
        b = QAction(f"再看一次最近的買賣（{house_fund.day_label(last['date'])} {'、'.join(x['code'] for x in last['sold'] + last['bought'])}）", um)
        b.triggered.connect(lambda: show_dialog(UsTradeCard(pet, last)))
        um.addAction(b)
    r = QAction("每週小報告", um)
    r.triggered.connect(lambda: show_dialog(ReportDialog(pet, None, "us")))
    um.addAction(r)
    rk = QAction("排名和怎麼挑（現在的前 10 名、以前的成績）", um)
    rk.triggered.connect(lambda: show_dialog(UsRankDialog(pet)))
    um.addAction(rk)
    gd = QAction("大盤保險" + ("（現在擋著，先不買新的）" if pet.house_us.blocked() else ""), um, checkable=True)
    gd.setChecked(bool(S["us_house_guard"]))
    gd.triggered.connect(lambda checked: pet.set_us_guard(bool(checked)))
    um.addAction(gd)
    nm = um.addMenu(f"同時抱幾支：{us_cfg()['slots']} 支")
    grp = QActionGroup(nm)
    for n, label in ((1, "1 支"), (2, "2 支（以前的成績最好）"), (3, "3 支（比較分散）")):
        act = QAction(label, nm, checkable=True)
        act.setChecked(us_cfg()["slots"] == n)
        act.triggered.connect(lambda _=False, k=n: pet.set_us_slots(k))
        grp.addAction(act)
        nm.addAction(act)
    um.addSeparator()
    rs = QAction("重新開始（歸零，從 1,000 美元開始）", um)
    rs.triggered.connect(lambda: show_dialog(RestartDialog(pet, "us")))
    um.addAction(rs)
    on = QAction("打開美股支線（每個美股交易日看一次）", um, checkable=True)
    on.setChecked(bool(S["us_house_enabled"]))
    on.triggered.connect(lambda checked: (save_setting("us_house_enabled", bool(checked)), pet.us_worker.check() if checked else None))
    um.addAction(on)
    return um


def add_house_menu(menu, pet):
    """右鍵選單：寵物買房基金 → 台股支線、美股支線各一個子選單"""
    top = menu.addMenu("寵物買房基金（模擬股票）")
    a = QAction("打開買房基金（台股、美股兩條支線）", top)
    a.triggered.connect(lambda: open_house(pet))
    top.addAction(a)
    v = pet.house.view or {}
    hm = top.addMenu("台股支線" + (f"（{v['_total']:,.0f} 元）" if v.get("_total") else ""))
    tw = QAction("打開台股支線（資產總覽、蓋房子進度）", hm)
    tw.triggered.connect(lambda: open_house(pet))
    hm.addAction(tw)
    for name, card, evs in (("選股卡", PickCard, [v.get("last_pick")]), ("續抱", HoldCard, [house_fund.last_hold(v, p) for p in house_fund.bag(v)]),
                            ("賣出結算", SellCard, [v.get("last_sell")])):
        evs = [e for x in evs if x for e in (x.get("prev"), x) if e]                # prev = 同一天的另一支
        for e in evs:
            p = e.get("trade") or e.get("pos") or {}
            who = f" {p['code']} {p['name']}" if len(evs) > 1 and p else ""
            b = QAction(f"再看一次{name}（{house_fund.day_label(e.get('date') or e['trade']['sell_date'])}{who}）", hm)
            b.triggered.connect(lambda _=False, c=card, x=e: show_dialog(c(pet, x)))
            hm.addAction(b)
    r = QAction("每週復盤報告", hm)
    r.triggered.connect(lambda: show_dialog(ReportDialog(pet)))
    hm.addAction(r)
    sg = QAction(f"賣法比較（{len(house_fund.STRATEGIES)} 種賣法的成績）", hm)
    sg.triggered.connect(lambda: show_dialog(StrategyDialog(pet)))
    hm.addAction(sg)
    mc = QAction(f"模型比較（{len(house_fund.MODELS)} 種學法誰預測最準）", hm)
    mc.triggered.connect(lambda: show_dialog(ModelDialog(pet)))
    hm.addAction(mc)
    k = QAction("線索（模型看什麼挑股票）", hm)
    k.triggered.connect(lambda: show_dialog(ClueDialog(pet)))
    hm.addAction(k)
    us = pet.house.us_now()
    ins = QAction("美股保險：" + ("關著" if us is None else "開著" + ("（現在先不買新的）" if us.get("below") else "")), hm)
    ins.triggered.connect(lambda: show_dialog(InsureDialog(pet)))
    hm.addAction(ins)
    nm = hm.addMenu(f"同時抱幾支：{house_cfg()['slots']} 支")
    two = QActionGroup(nm)
    for n, label in ((2, "2 支（錢分成兩份，比較不會大賠）"), (1, "1 支（一次只買一支）")):
        act = QAction(label, nm, checkable=True)
        act.setChecked(house_cfg()["slots"] == n)
        act.triggered.connect(lambda _=False, k=n: pet.set_house_slots(k))
        two.addAction(act)
        nm.addAction(act)
    sm = hm.addMenu("使用的賣法")
    grp = QActionGroup(sm)
    cur = str(S.get("house_strategy") or "auto")
    cur = cur if cur in house_fund.STRAT else "auto"            # v1.36 以前的賣法名稱：當成自動
    for key, label in [("auto", "自動（寵物比較之後自己選）")] + [(x["key"], x["name"]) for x in house_fund.STRATEGIES]:
        act = QAction(label, sm, checkable=True)
        act.setChecked(cur == key)
        act.triggered.connect(lambda _=False, kk=key: pet.set_house_strategy(kk))
        grp.addAction(act)
        sm.addAction(act)
    hm.addSeparator()
    rs = QAction("重新開始（歸零，從 1,000 元開始）", hm)
    rs.triggered.connect(lambda: show_dialog(RestartDialog(pet)))
    hm.addAction(rs)
    add_us_menu(top, pet)
    top.addSeparator()
    on = bool(S["phone_notify"]) and pet.phone.started()
    ph = QAction(f"手機通知（iPhone）：{'傳不出去' if on and pet.phone.d['fail'] else '開著' if on else '關著'}", top)
    ph.triggered.connect(lambda: show_dialog(PhoneDialog(pet)))
    top.addAction(ph)
    game = QAction("打開遊戲（關掉的話，兩條支線都會停）", top, checkable=True)
    game.setChecked(bool(S["house_enabled"]))
    game.triggered.connect(lambda checked: (save_setting("house_enabled", bool(checked)),
                                            (pet.house_worker.check(), pet.us_worker.check()) if checked else None))
    top.addAction(game)
    return top


# ======================= v1.40 新功能：旅行明信片、營火說故事、每日三件事、猜拳、午睡鬧鐘 =======================
# 都只存在自己電腦的 local_state.json，不連任何網站。
POSTCARD_KINDS = {"mountain": "雲霧山脈", "sea": "黃昏海邊", "snow": "雪原小屋", "dune": "沙丘綠洲", "forest": "螢火蟲森林"}
POSTCARD_HOUR = 17                  # 傍晚 5 點以後寄來
POSTCARD_KEEP = 120
POSTCARD_PRIZE = "photo_frame"      # v1.47 集滿 5 種風景送的配件
POSTCARD_LINES = {"mountain": "今天爬到好高的山上，雲在腳底下飄～", "sea": "海邊的夕陽好漂亮，浪花一直跑來跟我玩",
                  "snow": "雪原上有一間冒煙的小屋，裡面好暖和", "dune": "走了好久的沙丘，終於找到一個小綠洲！",
                  "forest": "森林裡的螢火蟲一閃一閃，像會飛的小星星"}


def postcard_kind(day):
    keys = list(POSTCARD_KINDS)
    return keys[random.Random(day.toordinal() * 7 + 3).randrange(len(keys))]


def postcard_pixmap(kind, seed=0, scale=4):
    """原創的像素風景明信片（48×32）：每一種風景用幾個簡單的形狀畫，seed 讓同一種風景每天有一點不一樣"""
    rnd = random.Random(seed)
    img = QImage(48, 32, QImage.Format_ARGB32)
    q = QPainter(img)
    sky = {"mountain": (150, 200, 240), "sea": (250, 170, 120), "snow": (200, 216, 240), "dune": (250, 214, 150),
           "forest": (40, 52, 96)}[kind]
    q.fillRect(0, 0, 48, 32, QColor(*sky))
    q.setPen(Qt.NoPen)
    if kind == "mountain":
        for x0, h, c in ((-6, 18, (120, 150, 190)), (14, 22, (96, 130, 170)), (30, 16, (120, 150, 190))):
            q.setBrush(QColor(*c))
            q.drawPolygon([QPointF(x0, 32), QPointF(x0 + 14, 32 - h), QPointF(x0 + 28, 32)])
            q.setBrush(QColor(250, 250, 255))
            q.drawPolygon([QPointF(x0 + 11, 35 - h), QPointF(x0 + 14, 32 - h), QPointF(x0 + 17, 35 - h)])
        q.setBrush(QColor(255, 255, 255, 220))
        for _ in range(3):
            x, y = rnd.randint(0, 40), rnd.randint(14, 22)
            q.drawEllipse(QRectF(x, y, 10, 3))
    elif kind == "sea":
        q.setBrush(QColor(255, 220, 120))
        q.drawEllipse(QRectF(18 + rnd.randint(-6, 6), 10, 12, 12))
        q.fillRect(0, 18, 48, 14, QColor(70, 130, 190))
        q.setPen(QColor(240, 250, 255))
        for y in (21, 25, 29):
            x = rnd.randint(0, 10)
            while x < 48:
                q.drawLine(x, y, x + 3, y)
                x += rnd.randint(8, 12)
        q.setPen(Qt.NoPen)
        q.fillRect(0, 29, 48, 3, QColor(236, 212, 160))
    elif kind == "snow":
        q.fillRect(0, 22, 48, 10, QColor(250, 252, 255))
        q.fillRect(28, 15, 12, 8, QColor(150, 96, 60))
        q.setBrush(QColor(176, 64, 56))
        q.drawPolygon([QPointF(26, 16), QPointF(34, 9), QPointF(42, 16)])
        q.fillRect(32, 18, 3, 3, QColor(255, 214, 110))
        q.setBrush(QColor(220, 220, 230, 200))
        q.drawEllipse(QRectF(37, 4, 4, 3))
        q.setBrush(QColor(40, 110, 80))
        for x in (6, 15):
            q.drawPolygon([QPointF(x - 4, 24), QPointF(x, 12), QPointF(x + 4, 24)])
        q.setPen(QColor(255, 255, 255))
        for _ in range(10):
            q.drawPoint(rnd.randint(0, 47), rnd.randint(0, 20))
    elif kind == "dune":
        q.setBrush(QColor(255, 240, 170))
        q.drawEllipse(QRectF(36, 3, 8, 8))
        for x0, c in ((-10, (230, 180, 110)), (16, (214, 160, 96))):
            q.setBrush(QColor(*c))
            q.drawEllipse(QRectF(x0, 18, 44, 24))
        q.setBrush(QColor(90, 170, 200))
        q.drawEllipse(QRectF(20, 26, 12, 4))
        q.fillRect(29, 16, 2, 10, QColor(130, 90, 50))
        q.setBrush(QColor(80, 160, 80))
        for a in (-1, 1):
            q.drawEllipse(QRectF(30 + a * 4 - 3, 14, 7, 3))
    else:                                                  # forest：晚上的森林＋螢火蟲
        q.setBrush(QColor(30, 70, 60))
        for x in range(-2, 50, 9):
            h = rnd.randint(14, 22)
            q.drawPolygon([QPointF(x - 6, 32), QPointF(x, 32 - h), QPointF(x + 6, 32)])
        q.setBrush(QColor(250, 250, 220))
        q.drawEllipse(QRectF(38, 3, 6, 6))
        for _ in range(7):
            q.fillRect(rnd.randint(2, 45), rnd.randint(8, 28), 1, 1, QColor(230, 250, 120))
    q.setPen(QColor(120, 84, 50))                          # 明信片的白邊
    q.setBrush(Qt.NoBrush)
    q.drawRect(0, 0, 47, 31)
    q.end()
    return QPixmap.fromImage(img.scaled(48 * scale, 32 * scale, Qt.IgnoreAspectRatio, Qt.FastTransformation))


class PostcardDialog(MovableCard):
    """明信片冊：每天傍晚寵物寄來的原創風景明信片"""
    def __init__(self, pet):
        super().__init__(None)
        cards = load_json(STATE_FILE, {}).get("postcards", [])
        kinds = len({c.get("kind") for c in cards if isinstance(c, dict)} & set(POSTCARD_KINDS))
        self.kinds = kinds
        prize = "（已經拿到冒險相框）" if kinds >= len(POSTCARD_KINDS) else "，集滿送冒險相框"
        lay = dialog_frame(self, f"明信片冊<br><span style='font-size:13px; font-weight:normal;'>收到 {len(cards)} 張・"
                                 f"風景 {kinds} / {len(POSTCARD_KINDS)} 種{prize}・"
                                 f"每天傍晚 {POSTCARD_HOUR} 點後寄來一張</span>", None, 440)
        box = QWidget()
        grid = QGridLayout(box)
        grid.setContentsMargins(0, 0, 6, 0)
        self.count = len(cards)
        for n, c in enumerate(reversed(cards[-POSTCARD_KEEP:])):
            cell = QVBoxLayout()
            ic = QLabel()
            ic.setPixmap(postcard_pixmap(c.get("kind", "mountain"), c.get("seed", 0), 3))
            cell.addWidget(ic)
            lab = QLabel(f"<b>{POSTCARD_KINDS.get(c.get('kind'), '')}</b>　<span style='font-size:11px;'>{c.get('date', '')}</span>"
                         f"<br><span style='font-size:12px;'>{POSTCARD_LINES.get(c.get('kind'), '')}</span>")
            lab.setTextFormat(Qt.RichText)
            lab.setWordWrap(True)
            cell.addWidget(lab)
            grid.addLayout(cell, n // 2, n % 2)
        if not cards:
            grid.addWidget(QLabel(f"還沒有明信片…今天傍晚 {POSTCARD_HOUR} 點以後再來看看！"), 0, 0)
        lay.addWidget(FitScroll(box, 0.62), 1)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, close)


# 營火說故事：每天一段自己組出來的小冒險（同一天、同一隻角色說的一樣，原創文字）
STORY_HEROES = {"gecko": "守宮大蛇丸", "cat": "小咪", "tooth": "齒"}
STORY_PLACES = ["會唱歌的竹林", "雲海上的小島", "藏在瀑布後面的洞窟", "長滿蘑菇的山谷", "星星掉下來的湖邊", "風很大的草原",
                "沙丘中間的綠洲", "下雪的小木屋", "燈籠街的夜市", "很高很高的燈塔"]
STORY_MEETS = ["一隻迷路的小螢火蟲", "一隻打呼的大烏龜", "一顆會發光的小石頭", "一位賣地圖的老爺爺", "一群排隊過橋的小鴨",
               "一隻戴眼鏡的貓頭鷹", "一個空空的寶箱", "一朵只在晚上開的花", "一陣會說悄悄話的風", "一隻圓滾滾的大兔子"]
STORY_DEEDS = ["一起數了整晚的星星", "幫牠找到回家的路", "分了一半的點心給牠", "一起用樹葉做了一艘小船", "比賽誰先跑到山頂",
               "一起在營火旁邊煮了一鍋湯", "幫牠把掉下來的星星放回天上", "教牠唱了一首小曲", "一起把地圖畫完", "一起在雨裡撐葉子"]
STORY_ENDS = ["最後大家都睡得很香。", "回家的路上，口袋裡多了一顆晶石。", "牠說明天還要再來玩。", "天亮的時候，草地上都是露珠。",
              "原來最好的寶物是新朋友。", "那天晚上的營火特別暖。"]


def story_text(day, char):
    rnd = random.Random(day.toordinal() * 31 + CHARACTERS.index(char) if char in CHARACTERS else day.toordinal())
    hero = STORY_HEROES.get(char, "寵物")
    return (f"從前從前，{hero}走到了{rnd.choice(STORY_PLACES)}，遇到了{rnd.choice(STORY_MEETS)}。"
            f"他們{rnd.choice(STORY_DEEDS)}，{rnd.choice(STORY_ENDS)}")


# v1.47 營火故事書：聽過的故事都收起來，可以重看（同一天同一隻只收一次）
STORY_KEEP = 365


def stories():
    st = load_json(STATE_FILE, {})
    out = st.get("stories", [])
    return [x for x in out if isinstance(x, dict) and x.get("text")] if isinstance(out, list) else []


def save_story(day, char, text):
    """收進故事書；已經收過（同一天、同一隻）→ False"""
    st = load_json(STATE_FILE, {})
    book = st.get("stories") if isinstance(st.get("stories"), list) else []
    d = day.isoformat()
    if any(x.get("date") == d and x.get("char") == char for x in book if isinstance(x, dict)):
        return False
    st["stories"] = (book + [{"date": d, "char": char, "text": text}])[-STORY_KEEP:]
    save_json(STATE_FILE, st)
    return True


class StoryBookDialog(MovableCard):
    """營火故事書：聽過的故事，最新的在最上面"""
    def __init__(self, pet):
        super().__init__(None)
        book = stories()
        icon = pet.acc_items["story_book"]["pm"] if "story_book" in getattr(pet, "acc_items", {}) else None
        lay = dialog_frame(self, f"營火故事書<br><span style='font-size:13px; font-weight:normal;'>收了 {len(book)} 篇・"
                                 "晚上在營火旁聽故事就會自動收進來</span>", icon, 460)
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 6, 0)
        self.count = len(book)
        for x in reversed(book):
            who = char_name(x.get("char", "")) if x.get("char") in CHARACTERS else ""
            lab = QLabel(f"<span style='color:#8A7A5A; font-size:11px;'>{html.escape(str(x.get('date', '')))}・{who}說的</span><br>"
                         f"<span style='font-size:13px;'>{html.escape(str(x['text']))}</span>")
            lab.setTextFormat(Qt.RichText)
            lab.setWordWrap(True)
            lab.setStyleSheet("background:#FFF7E6; border:1px solid #E2CFA8; border-radius:8px; padding:6px;")
            v.addWidget(lab)
        if not book:
            v.addWidget(QLabel("還沒有故事…晚上 6 點以後，右鍵 → 冒險 → 營火說故事"))
        v.addStretch()
        lay.addWidget(FitScroll(box, 0.62), 1)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, close)


# 每日三件事
THREE_ASK_HOUR = 18                  # 傍晚 6 點以後問你完成了沒


def three_today(day=None, st=None):
    st = load_json(STATE_FILE, {}) if st is None else st
    t = st.get("three") or {}
    day = (day or datetime.date.today()).isoformat()
    if t.get("date") != day:
        return {"date": day, "items": [], "done": [], "asked": False, "nudged": False}
    t.setdefault("done", [False] * len(t.get("items", [])))
    return t


def save_three(t):
    st = load_json(STATE_FILE, {})
    st["three"] = t
    save_json(STATE_FILE, st)


class ThreeThingsDialog(MovableCard):
    """每日三件事：早上寫下今天最重要的 3 件事；之後打開可以打勾"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        self.t = three_today()
        lay = dialog_frame(self, "今天最重要的 3 件事<br><span style='font-size:13px; font-weight:normal;'>"
                                 "寫好以後，傍晚寵物會問你完成了沒（只存在你的電腦）</span>", None, 400)
        self.edits, self.checks = [], []
        items = self.t["items"] + [""] * (3 - len(self.t["items"]))
        done = self.t["done"] + [False] * (3 - len(self.t["done"]))
        for k in range(3):
            row = QHBoxLayout()
            cb = QCheckBox()
            cb.setChecked(bool(done[k]))
            ed = QLineEdit(items[k])
            ed.setPlaceholderText(f"第 {k + 1} 件事")
            ed.setMaxLength(40)
            row.addWidget(cb)
            row.addWidget(ed, 1)
            lay.addLayout(row)
            self.checks.append(cb)
            self.edits.append(ed)
        ok = QPushButton("存起來")
        ok.clicked.connect(self.save)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, close, ok)

    def save(self):
        items = [e.text().strip() for e in self.edits]
        keep = [k for k in range(3) if items[k]]
        self.t["items"] = [items[k] for k in keep]
        self.t["done"] = [self.checks[k].isChecked() for k in keep]
        save_three(self.t)
        n, total = sum(self.t["done"]), len(self.t["items"])
        if total and n == total:
            self.pet.set_state("happy", 2)
            self.pet.speak(f"今天的 {total} 件事全部完成了！好厲害～", 5)
        elif total:
            self.pet.speak(f"記下來了！今天的 {total} 件事，一件一件來～", 4)
        self.accept()


# 猜拳小遊戲
RPS = {"rock": "石頭", "paper": "布", "scissors": "剪刀"}
RPS_BEATS = {"rock": "scissors", "paper": "rock", "scissors": "paper"}
RPS_GEMS_PER_DAY = 3


def rps_result(me, pet_hand):
    if me == pet_hand:
        return "draw"
    return "win" if RPS_BEATS[me] == pet_hand else "lose"


class RpsDialog(MovableCard):
    """猜拳：剪刀石頭布，贏了得 1 顆晶石（一天最多 3 顆）"""
    def __init__(self, pet, rnd=None):
        super().__init__(None)
        self.pet, self.rnd = pet, rnd or random
        lay = dialog_frame(self, "猜拳！<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"贏了得 1 顆晶石（一天最多 {RPS_GEMS_PER_DAY} 顆）"
                                 + ("<br>騎著坐騎猜拳：贏了坐騎親密度 +1（一天一次）" if pet.mount else "")
                                 + "</span>", gem_pixmap(48), 360)
        self.msg = QLabel(f"{char_name(pet.character)}：剪刀、石頭…")
        self.msg.setWordWrap(True)
        lay.addWidget(self.msg)
        self.streak_lab = QLabel(self.streak_text())
        self.streak_lab.setStyleSheet("color:#8A7A5A; font-size:12px;")
        self.streak_lab.setWordWrap(True)
        lay.addWidget(self.streak_lab)
        row = QHBoxLayout()
        self.buttons = {}
        for key, name in (("scissors", "✌ 剪刀"), ("rock", "✊ 石頭"), ("paper", "✋ 布")):
            b = QPushButton(name)
            b.clicked.connect(lambda _=False, k=key: self.play(k))
            row.addWidget(b)
            self.buttons[key] = b
        lay.addLayout(row)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, close)

    def play(self, me):
        pet_hand = self.rnd.choice(list(RPS))
        res = rps_result(me, pet_hand)
        st = load_json(STATE_FILE, {})
        today = datetime.date.today().isoformat()
        rec = st.get("rps") if (st.get("rps") or {}).get("date") == today else {"date": today, "wins": 0}
        text = f"你出{RPS[me]}，{char_name(self.pet.character)}出{RPS[pet_hand]}…"
        streak = int(st.get("rps_streak", 0))                  # v1.50 連勝紀錄（平手不算斷）
        badge = False
        if res == "win":
            streak += 1
            st["rps_best"] = max(int(st.get("rps_best", 0)), streak)
            badge = streak % RPS_STREAK_BADGE == 0
        elif res == "lose":
            streak = 0
        st["rps_streak"] = streak
        if res == "win":
            if rec["wins"] < RPS_GEMS_PER_DAY:
                rec["wins"] += 1
                st["gems"] = int(st.get("gems", 0)) + 1
                text += "你贏了！得到 1 顆晶石"
            else:
                text += f"你贏了！（今天的 {RPS_GEMS_PER_DAY} 顆晶石已經拿完）"
            self.pet.set_state("happy", 1.2)
        elif res == "lose":
            text += "我贏了～再來一次？"
            self.pet.set_state("cheer", 1.2)
        else:
            text += "平手！再一次！"
        if res == "win" and streak > 1:
            text += f"\n{streak} 連勝！"
        st["rps"] = rec
        mount_love_up = False
        if res == "win" and self.pet.mount and st.get("rps_mount_day") != today:     # v1.51 坐騎版：騎著贏了，坐騎親密度 +1（一天一次）
            st["rps_mount_day"] = today
            mount_love_up = True
        save_json(STATE_FILE, st)
        if mount_love_up:
            mid = self.pet.mount["id"]
            ms = mount_state()
            love = min(MOUNT_LOVE_MAX, mount_love(mid, ms) + 1)
            ms["love"][mid] = love
            save_mount_state(ms)
            text += f"\n「{self.pet.mount['name']}」也替你開心，親密度 {love_hearts(love)}"
        if badge:                                               # 連贏 3 次：猜拳小徽章（算一枚試煉徽章）
            self.pet.adv["badges"] = int(self.pet.adv.get("badges", 0)) + 1
            self.pet.adv["badges_total"] = int(self.pet.adv.get("badges_total", 0)) + 1
            self.pet.save_adv()
            text += f"送你一枚「猜拳小徽章」（試煉徽章 +1）"
        self.msg.setText(text)
        self.streak_lab.setText(self.streak_text())
        self.last = (me, pet_hand, res)
        return res

    @staticmethod
    def streak_text():
        st = load_json(STATE_FILE, {})
        return (f"目前 {int(st.get('rps_streak', 0))} 連勝・最高紀錄 {int(st.get('rps_best', 0))} 連勝"
                f"（連贏 {RPS_STREAK_BADGE} 次送一枚猜拳小徽章）")


class AdvLevelDialog(MovableCard):
    """冒險者等級：現在幾級、稱號、怎麼拿經驗值"""
    def __init__(self, pet):
        super().__init__(None)
        lv, cur, need = adv_level(pet.adv.get("xp", 0))
        self.level = lv
        lay = dialog_frame(self, f"冒險者等級 Lv.{lv}<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"稱號：{adv_title(lv)}・經驗 {cur} / {need}</span>", heart_pixmap(48), 380)
        bar = QProgressBar()
        bar.setRange(0, need)
        bar.setValue(cur)
        bar.setTextVisible(False)
        bar.setFixedHeight(10)
        lay.addWidget(bar)
        rows = "<br>".join(f"・{ADV_XP_NAMES[k]}：+{v}" for k, v in ADV_XP.items())
        nxt = next((f"Lv.{n}「{t}」" for n, t in ADV_TITLES if n > lv), "已經是最高的稱號了！")
        rew = "、".join(f"Lv.{n}「{pet.acc_items[a]['name'] if a in pet.acc_items else a}」" + ("✔" if lv >= n else "")
                       for n, a in sorted(ADV_LEVEL_REWARDS.items()))
        self.rewards_text = rew
        self.big_text = f"Lv.{ADV_BIG_LEVEL} 以後每升 {ADV_BIG_EVERY} 級：{ADV_BIG_GEMS} 晶石＋一段更大的煙火"     # v1.52
        lab = QLabel(f"<b>怎麼拿經驗值</b><br>{rows}<br><br>下一個稱號：{nxt}<br>等級獎勵（限定配件）：{rew}<br>{self.big_text}<br>"
                     "<span style='color:#8A7A5A; font-size:12px;'>升級的時候頭上會放一段小煙火</span>")
        lab.setTextFormat(Qt.RichText)
        lab.setWordWrap(True)
        lay.addWidget(lab)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, close)


class DishStarDialog(MovableCard):
    """料理星等：每道煮過的料理煮了幾次、幾顆星（星星越多效果越久）"""
    def __init__(self, pet):
        super().__init__(None)
        made = {k: v for k, v in pet.adv.get("dish_made", {}).items() if k in DISHES and k not in FAILED_DISHES}
        lay = dialog_frame(self, "料理星等<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"同一道料理煮 {DISH_STAR_EVERY} 次升一星（最多 {DISH_STAR_MAX} 星），"
                                 f"每一星效果多 {int(DISH_STAR_BONUS * 100)}% 的時間</span>", item_pm("cookpot_0", 48), 400)
        self.rows = {}
        if not made:
            lay.addWidget(QLabel("還沒煮過料理喔～右鍵 → 冒險 → 料理鍋"))
        for dish, n in sorted(made.items(), key=lambda kv: (-kv[1], kv[0])):
            stars = dish_stars(n)
            self.rows[dish] = stars
            nxt = "（滿星！）" if stars >= DISH_STAR_MAX else f"（再煮 {DISH_STAR_EVERY * (stars + 1) - n} 次升星）"
            row = QHBoxLayout()
            ic = QLabel()
            ic.setPixmap(item_pm(f"dish_{dish}", 28))
            row.addWidget(ic)
            lab = QLabel(f"<b>{DISHES[dish][0]}</b>　<span style='color:#D09A20;'>{'★' * stars}{'☆' * (DISH_STAR_MAX - stars)}</span>"
                         f"<br><span style='font-size:12px;'>煮了 {n} 次{nxt}</span>")
            lab.setTextFormat(Qt.RichText)
            row.addWidget(lab, 1)
            lay.addLayout(row)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, close)


NAP_MINUTES = 20
NAP_WAKE = {"gecko": "起床囉～守宮已經幫你看好時間了，20 分鐘到！", "cat": "喵喵喵！20 分鐘到了，起來伸個懶腰～",
            "tooth": "叮咚！午睡時間到，起來刷個牙醒醒腦！"}


# ======================= 坐騎（v1.40 開始，每天會多 1 隻）=======================
# 圖在 sprites/mounts/<id>/（tools/make_sprites.py 畫的），catalog.json 寫每隻坐騎的資料。
# 坐騎會「送上門」：每天最多送 1 隻，依加入順序；電腦沒開的日子累積的，之後每天補送一隻。
MOUNT_DIR = SPRITE_DIR / "mounts"
MOUNT_KINDS = {"ground": "地上跑", "fly": "天上飛", "water": "水上划"}
FLY_LIFT = 0.45                     # 飛行坐騎離地多高（寵物大小的幾倍）
# 每隻坐騎自己的出現方式：frames＝出現動畫幾格（30 FPS），畫法是 MountArrival.paint_arrival_<方式>
ARRIVALS = {
    "run_in": {"name": "從遠方蹦蹦跳跳跑過來", "frames": 84},
    "cloud_drift": {"name": "雲朵飄過來散開", "frames": 100},          # v1.47 雲朵綿羊
    "bottle_ship": {"name": "漂流瓶漂過來，小船從瓶子裡變出來", "frames": 120},   # v1.50 藍白小帆船
    "egg_hatch": {"name": "從一顆大蛋孵出來", "frames": 116},          # v1.51 會打呼的大烏龜
    "pop_book": {"name": "從一本攤開的大書裡跳出來", "frames": 124},   # v1.52 大紙鶴
    "ripple_leap": {"name": "從水面一圈一圈的藍色波紋裡躍出來", "frames": 118},   # v1.53 大白鵝
    "rail_track": {"name": "鐵軌一節一節鋪過來，小火車頭沿著軌道開進來", "frames": 126},   # v1.54 蒸汽小火車頭
    "soap_bubble": {"name": "裝在一顆大肥皂泡裡飄下來，落地「啵」一聲破掉", "frames": 124},   # v1.55 發光水母
    "bud_bloom": {"name": "從一朵大花苞裡一片一片開出來", "frames": 128},   # v1.56 荷葉小舟
    "tent_pop": {"name": "從一頂小帳篷裡鑽出來", "frames": 130},   # v1.57 捲毛羊駝
    "star_fall": {"name": "跟著一串流星落下來，最後一顆變成坐騎", "frames": 116},   # v1.58 迷你空中鯨
}
# v1.47 坐騎餵食、騎乘小旅行
MOUNT_LOVE_MAX = 10                 # 親密度最多 10 顆愛心
MOUNT_FEED_PER_DAY = 3              # 每隻坐騎一天最多餵 3 次
MOUNT_SPEED_PER_LOVE = 0.04         # 每 1 顆愛心走快 4%（滿了快 40%）
RIDE_TRIP_SECS = 600                # 騎著坐騎滿 10 分鐘 → 小旅行回來帶一個食材（一天一次）
# v1.50 坐騎親密度滿 10 顆愛心的小技能（依坐騎種類）
MOUNT_SKILLS = {"ground": ("跳高高", "用力一蹬，跳得比平常高好多"),
                "fly": ("飛高高", "一下子往上飛高，再慢慢飄下來"),
                "water": ("濺水花", "船身一晃，濺起一大圈水花")}
MOUNT_SKILL_SECS = 2.4
MOUNT_SKILL_FANCY = 10              # v1.51 小技能第二段：同一隻坐騎用滿 10 次，技能多一圈光
MOUNT_LINES = {"gecko": "哇！可以騎著散步了，守宮的小短腿終於可以休息～",
               "cat": "喵！牠好軟喔，可以讓我坐上去嗎？",
               "tooth": "好高喔！齒坐上去了，牙齒也要繫好安全帶！"}


def load_mount_catalog():
    """坐騎圖鑑的資料（依加入日期排好；圖片不見的坐騎不算）"""
    cat = load_json(MOUNT_DIR / "catalog.json", [])
    ok = [m for m in cat if isinstance(m, dict) and m.get("id") and (MOUNT_DIR / m["id"] / "idle_back_0.png").exists()]
    return sorted(ok, key=lambda m: m.get("added", ""))      # sorted 是穩定的：同一天加的照原本的順序


def load_mount_pixmaps(m, size=None):
    """{"idle": [(後面, 前面), ...], "move": [...]}，縮放成寵物的大小"""
    size = size or SIZE
    mode = Qt.FastTransformation if PIXEL_ART else Qt.SmoothTransformation
    out = {}
    for st, n in m.get("frames", {"idle": 2, "move": 4}).items():
        out[st] = []
        for k in range(int(n)):
            pair = []
            for layer in ("back", "front"):
                pm = QPixmap(str(MOUNT_DIR / m["id"] / f"{st}_{layer}_{k}.png"))
                pair.append(pm.scaled(size, size, Qt.KeepAspectRatio, mode) if not pm.isNull() else pm)
            out[st].append(tuple(pair))
    return out


def mount_state(st=None):
    """local_state.json 裡的坐騎資料：owned＝{id: 第一次拿到的日期}、riding＝正在騎哪一隻、last_arrival＝哪一天送過"""
    st = load_json(STATE_FILE, {}) if st is None else st
    ms = st.get("mounts") if isinstance(st.get("mounts"), dict) else {}
    ms.setdefault("owned", {})
    ms.setdefault("riding", "")
    ms.setdefault("last_arrival", "")
    ms.setdefault("love", {})                                  # v1.47 親密度：{id: 幾顆愛心}
    ms.setdefault("fed", {})                                   # {"date": 今天, id: 今天餵了幾次}
    ms.setdefault("trip", {})                                  # {"date": 今天, "secs": 今天騎了幾秒, "done": 小旅行拿過了沒}
    return ms


def mount_love(mid, ms=None):
    ms = mount_state() if ms is None else ms
    try:
        return max(0, min(MOUNT_LOVE_MAX, int(ms.get("love", {}).get(mid, 0))))
    except (TypeError, ValueError):
        return 0


def love_hearts(n):
    return "♥" * n + "♡" * (MOUNT_LOVE_MAX - n)


def save_mount_state(ms):
    st = load_json(STATE_FILE, {})
    st["mounts"] = ms
    save_json(STATE_FILE, st)


def next_mount_due(catalog, ms, day=None):
    """今天該送哪一隻坐騎？一天最多一隻；照加入順序，還沒加入（added 在未來）的不送"""
    day = (day or datetime.date.today()).isoformat()
    if ms.get("last_arrival") == day:
        return None
    for m in catalog:
        if m["id"] not in ms.get("owned", {}) and m.get("added", "") <= day:
            return m
    return None


def mount_composite(pair):
    """坐騎的後面＋前面合成一張（出現動畫、圖鑑用）"""
    back, front = pair
    out = QPixmap(back.size())
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.drawPixmap(0, 0, back)
    p.drawPixmap(0, 0, front)
    p.end()
    return out


class MountArrival(QWidget):
    """坐騎送上門：先播牠自己的出現動畫 → 停在桌面上等你 → 點一下收服"""
    def __init__(self, pet, mount, x=None):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.pet, self.m = pet, mount
        self.kind = mount.get("arrival") if mount.get("arrival") in ARRIVALS else "run_in"
        self.ms = SIZE
        self.pms = load_mount_pixmaps(mount, self.ms)
        self.w_, self.h_ = int(self.ms * 2.6), int(self.ms * 1.7)
        self.setFixedSize(self.w_, self.h_)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(f"有一隻「{mount['name']}」來找你了！點我收服")
        self.t = 0
        self.total = ARRIVALS[self.kind]["frames"]
        self.claimed = False
        geo = pet.screen_geo()
        if x is None:                                       # 放在寵物旁邊比較空的那一邊
            right = pet.x() + SIZE + self.w_ < geo.right()
            x = pet.x() + SIZE if right else pet.x() - self.w_
        x = max(geo.left(), min(int(x), geo.right() - self.w_))
        self.move(x, geo.bottom() - self.h_ + 1)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)

    @property
    def arrived(self):
        return self.t >= self.total

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.arrived and not self.claimed:
            self.pet.claim_mount(self.m["id"], getattr(self, "day", None))

    def tick(self):
        self.t += 1
        if self.t == self.total and abs(self.x() - self.pet.x()) < SIZE * 4:
            self.pet.set_state("happy", 1.2)
        self.update()

    def frame_pm(self, state="idle", step=None):
        frames = self.pms.get(state) or self.pms.get("idle") or []
        if not frames:
            return QPixmap()
        step = (self.t // 6) if step is None else step
        return mount_composite(frames[step % len(frames)])

    def draw_mount(self, p, cx, bottom, scale=1.0, state="idle", step=None, flip=False, opacity=1.0, cut=0.0):
        """cut：底下切掉幾成不畫（v1.53 大白鵝跳出水面時，不要連圖裡的那一條水一起飛起來）"""
        pm = self.frame_pm(state, step)
        if pm.isNull():
            return
        w, h = pm.width() * scale, pm.height() * scale
        keep = max(0.05, 1.0 - cut)
        p.save()
        p.setOpacity(opacity)
        p.translate(cx, bottom)
        if flip:
            p.scale(-1, 1)
        p.drawPixmap(QRectF(-w / 2, -h, w, h * keep), pm, QRectF(0, 0, pm.width(), pm.height() * keep))
        p.restore()

    def paintEvent(self, e):
        p = QPainter(self)
        if self.arrived:
            self.paint_waiting(p)
        else:
            getattr(self, "paint_arrival_" + self.kind)(p, self.t)
        p.end()

    def paint_waiting(self, p):
        """到了：在原地待機，頭上一閃一閃的「！」"""
        cx, bottom = self.w_ / 2, self.h_
        self.draw_mount(p, cx, bottom, state="idle", step=self.t // 14)
        k = 1 + 0.12 * math.sin(self.t * 0.25)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(120, 70, 30), max(1.0, SIZE / 64)))
        p.setBrush(QColor(255, 226, 120))
        r = SIZE * 0.11 * k
        cy = bottom - self.ms * 1.02
        p.drawEllipse(QPointF(cx + self.ms * 0.18, cy), r, r)
        font = QFont("Arial", 1, QFont.Bold)
        font.setPixelSize(max(8, int(r * 1.5)))
        p.setFont(font)
        p.setPen(QColor(120, 60, 20))
        p.drawText(QRectF(cx + self.ms * 0.18 - r, cy - r, 2 * r, 2 * r), Qt.AlignCenter, "！")

    def paint_dust(self, p, x, y, age, size):
        """揚起的小塵土（age 0～1，越大越淡越大）"""
        if not 0 <= age <= 1:
            return
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(214, 196, 168, int(200 * (1 - age))))
        r = size * (0.5 + age)
        p.drawEllipse(QPointF(x, y - r * 0.4), r, r * 0.7)
        p.restore()

    def paint_arrival_run_in(self, p, t):
        """從遠方蹦蹦跳跳跑過來：一開始小小的在遠處（畫面上方偏後面），一蹦一蹦越跑越近、越來越大，
        每蹦一下揚起小塵土，最後煞車停在你面前"""
        k = min(1.0, t / (self.total - 10))                  # 0 → 1：從遠到近
        ease = 1 - (1 - k) ** 2
        scale = 0.22 + 0.78 * ease
        far_x, near_x = self.w_ * 0.12, self.w_ / 2
        horizon, ground = self.h_ * 0.42, self.h_
        cx = far_x + (near_x - far_x) * ease
        bottom = horizon + (ground - horizon) * ease
        hop = abs(math.sin(t * 0.32)) * self.ms * 0.16 * scale if k < 1 else 0.0
        # 一路留下的塵土（越早揚起的越淡）
        for back in range(1, 6):
            t0 = t - back * 7
            if t0 < 0:
                continue
            k0 = min(1.0, t0 / (self.total - 10))
            e0 = 1 - (1 - k0) ** 2
            s0 = 0.22 + 0.78 * e0
            self.paint_dust(p, far_x + (near_x - far_x) * e0 - self.ms * 0.3 * s0,
                            horizon + (ground - horizon) * e0, back / 6, SIZE * 0.07 * s0)
        if k >= 1:                                            # 煞車：前面噴一小團
            self.paint_dust(p, cx + self.ms * 0.35, ground, (t - self.total + 10) / 10, SIZE * 0.08)
        self.draw_mount(p, cx, bottom - hop, scale=scale, state="move" if k < 1 else "idle",
                        step=t // 4, opacity=min(1.0, 0.35 + t / 12))


    def paint_cloud(self, p, cx, cy, r, alpha=1.0):
        """一朵原創的像素風小雲（三顆圓＋淡藍邊）"""
        if r <= 0 or alpha <= 0:
            return
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(max(0.0, min(1.0, alpha)))
        for dx, dy, k in ((-0.7, 0.15, 0.62), (0.0, -0.2, 0.85), (0.72, 0.12, 0.6)):
            p.setPen(QPen(QColor(150, 170, 210), max(1.0, SIZE / 64)))
            p.setBrush(QColor(248, 250, 255))
            p.drawEllipse(QPointF(cx + dx * r, cy + dy * r), r * k, r * k * 0.86)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255))
        p.drawEllipse(QPointF(cx - 0.1 * r, cy - 0.35 * r), r * 0.4, r * 0.25)
        p.restore()

    def paint_arrival_cloud_drift(self, p, t):
        """雲朵飄過來散開：幾朵小雲從左右兩邊慢慢飄過來，在中間擠成一大團、晃一晃，
        然後「噗」一聲往四面八方散開，雲朵綿羊就站在裡面輕輕浮著"""
        cx, base = self.w_ / 2, self.h_ - self.ms * 0.5           # 雲擠在一起的地方＝綿羊出現的地方
        meet, burst = 46, 62                                 # 第幾格擠在一起、第幾格散開
        starts = [(-0.15, 0.35), (1.15, 0.3), (-0.1, 0.8), (1.1, 0.78), (0.5, -0.15)]
        ends = [(-0.16, -0.05), (0.16, -0.08), (-0.2, 0.12), (0.2, 0.1), (0.0, -0.2)]
        r0 = self.ms * 0.2
        if t < burst:
            k = min(1.0, t / meet)
            ease = 1 - (1 - k) ** 3
            wob = math.sin(t * 0.5) * self.ms * 0.02 if t >= meet else 0.0
            for n, ((sx, sy), (ex, ey)) in enumerate(zip(starts, ends)):
                x0, y0 = sx * self.w_, sy * self.h_
                x1, y1 = cx + ex * self.ms, base + ey * self.ms
                x = x0 + (x1 - x0) * ease + math.sin(t * 0.12 + n) * self.ms * 0.03 * (1 - k)
                y = y0 + (y1 - y0) * ease + wob * (1 if n % 2 else -1)
                self.paint_cloud(p, x, y, r0 * (0.7 + 0.5 * ease), min(1.0, 0.3 + t / 14))
            if t >= meet:                                     # 中間越來越鼓
                puff = (t - meet) / (burst - meet)
                self.paint_cloud(p, cx, base, self.ms * (0.3 + 0.12 * puff), 1.0)
            return
        u = min(1.0, (t - burst) / (self.total - burst - 8))  # 0 → 1：散開
        bob = math.sin(t * 0.12) * self.ms * 0.03
        self.draw_mount(p, cx, self.h_ - self.ms * 0.06 + bob, scale=0.75 + 0.25 * min(1.0, u * 1.6),
                        state="idle", step=t // 14, opacity=min(1.0, 0.2 + u * 1.5))
        for n in range(8):                                    # 往外飄、越來越淡的雲朵
            a = n * math.pi / 4 + 0.3
            dist = self.ms * (0.25 + 0.75 * u)
            self.paint_cloud(p, cx + math.cos(a) * dist * 1.3, base + math.sin(a) * dist * 0.6,
                             r0 * (0.9 + 0.4 * u), 1 - u)
        if u < 0.6:                                           # 散開時一閃一閃的小星星
            p.save()
            p.setPen(QPen(QColor(255, 220, 120), max(1.0, SIZE / 40)))
            for n in range(5):
                a = n * 1.26 + t * 0.05
                x, y = cx + math.cos(a) * self.ms * 0.55 * (0.5 + u), base + math.sin(a) * self.ms * 0.35 * (0.5 + u)
                s_ = self.ms * 0.04 * (1 - u)
                p.drawLine(QPointF(x - s_, y), QPointF(x + s_, y))
                p.drawLine(QPointF(x, y - s_), QPointF(x, y + s_))
            p.restore()


    def paint_sea(self, p, t, alpha=1.0):
        """出現動畫底下的一條小海：藍色的水＋往右跑的淺色浪"""
        if alpha <= 0:
            return
        p.save()
        p.setOpacity(max(0.0, min(1.0, alpha)))
        s64 = self.ms / 64
        top = self.h_ - self.ms * 0.12
        p.fillRect(QRectF(0, top, self.w_, self.h_ - top), QColor(92, 170, 228))
        p.setPen(QPen(QColor(150, 206, 244), max(1.0, s64)))
        step = self.ms * 0.16
        off = (t * 0.6 * s64) % step
        x = -step + off
        while x < self.w_:
            p.drawArc(QRectF(x, top - 2 * s64, step, 4 * s64), 200 * 16, 140 * 16)
            x += step
        p.restore()

    def paint_bottle(self, p, cx, bottom, scale, tilt, cork=True, glow=0.0):
        """原創的漂流瓶：淡青色的玻璃瓶躺著漂，瓶口在右邊，裡面有一艘迷你小船的影子"""
        s = self.ms / 64 * scale
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(cx, bottom)
        p.rotate(tilt)
        body = QRectF(-20 * s, -14 * s, 32 * s, 14 * s)
        p.setPen(QPen(QColor(70, 120, 130), max(1.0, 1.2 * s)))
        p.setBrush(QColor(190, 236, 236, 200))
        p.drawRoundedRect(body, 6 * s, 6 * s)
        p.drawRect(QRectF(12 * s, -10 * s, 8 * s, 6 * s))                  # 瓶頸
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 170))                               # 玻璃的反光
        p.drawRoundedRect(QRectF(-16 * s, -12 * s, 20 * s, 3 * s), 1.5 * s, 1.5 * s)
        p.setBrush(QColor(196, 128, 74, 200))                                # 瓶子裡的小船影子
        p.drawPolygon(QPolygonF([QPointF(-12 * s, -5 * s), QPointF(4 * s, -6 * s), QPointF(1 * s, -2 * s), QPointF(-9 * s, -2 * s)]))
        p.setBrush(QColor(88, 150, 220, 200))
        p.drawPolygon(QPolygonF([QPointF(-4 * s, -12 * s), QPointF(-4 * s, -6 * s), QPointF(2 * s, -6 * s)]))
        if cork:
            p.setPen(QPen(QColor(110, 70, 40), max(1.0, s)))
            p.setBrush(QColor(196, 150, 96))
            p.drawRect(QRectF(20 * s, -10 * s, 4 * s, 6 * s))
        if glow > 0:                                                         # 瓶口發光（小船要出來了）
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 236, 150, int(180 * glow)))
            p.drawEllipse(QPointF(21 * s, -7 * s), 7 * s * glow, 7 * s * glow)
        p.restore()

    def paint_arrival_bottle_ship(self, p, t):
        """漂流瓶漂過來：一個原創的玻璃漂流瓶從左邊隨著小浪漂過來 → 停在中間晃一晃、瓶口發光 →
        軟木塞「啵」地彈飛 → 一艘迷你小船從瓶口滑出來越變越大，落在水面上，瓶子慢慢沉下去不見"""
        drift, pop, grow = 52, 70, 104                        # 第幾格漂到、第幾格塞子彈開、第幾格小船變好
        cx = self.w_ / 2
        sea = 1.0 if t < grow else max(0.0, 1 - (t - grow) / (self.total - grow))
        self.paint_sea(p, t, sea)
        water = self.h_ - self.ms * 0.1
        bob = math.sin(t * 0.25) * self.ms * 0.03
        if t < pop:
            k = min(1.0, t / drift)
            ease = 1 - (1 - k) ** 2
            x = -self.ms * 0.4 + (cx - self.ms * 0.1 + self.ms * 0.4) * ease
            tilt = math.sin(t * 0.3) * (8 if t < drift else 4)
            glow = max(0.0, (t - drift) / (pop - drift))
            self.paint_bottle(p, x, water + bob, 1.6, tilt, cork=True, glow=glow)
            return
        bx = cx - self.ms * 0.1
        sink = min(1.0, (t - pop) / (self.total - pop))
        self.paint_bottle(p, bx, water + bob + self.ms * 0.25 * sink, 1.6, -10 * sink, cork=False,
                          glow=max(0.0, 1 - (t - pop) / 14))
        u = min(1.0, (t - pop) / (grow - pop))               # 小船從瓶口滑出來、變大
        mouth_x = bx + 22 * self.ms / 64 * 1.6
        ease = 1 - (1 - u) ** 3
        sx = mouth_x + (cx + self.ms * 0.25 - mouth_x) * ease
        hop = math.sin(u * math.pi) * self.ms * 0.35
        self.draw_mount(p, sx, water + self.ms * 0.1 - hop, scale=0.15 + 0.85 * ease, state="idle",
                        step=t // 14, opacity=min(1.0, 0.3 + u * 2))
        v = (t - pop) / 26                                    # 軟木塞往上彈飛、轉著掉下去
        if v < 1:
            p.save()
            p.setRenderHint(QPainter.Antialiasing)
            ccx = mouth_x + self.ms * 0.4 * v
            ccy = water - self.ms * 0.3 - self.ms * 0.9 * v + self.ms * 1.2 * v * v
            p.translate(ccx, ccy)
            p.rotate(v * 540)
            s = self.ms / 64 * 1.6
            p.setPen(QPen(QColor(110, 70, 40), max(1.0, s)))
            p.setBrush(QColor(196, 150, 96))
            p.drawRect(QRectF(-2 * s, -3 * s, 4 * s, 6 * s))
            p.restore()
            p.save()                                          # 彈開那一下的小星星
            p.setPen(QPen(QColor(255, 220, 120), max(1.0, SIZE / 40)))
            for n in range(6):
                a = n * math.pi / 3 + 0.2
                r = self.ms * (0.1 + 0.4 * v)
                x, y = mouth_x + math.cos(a) * r, water - self.ms * 0.2 + math.sin(a) * r * 0.7
                s_ = self.ms * 0.04 * (1 - v)
                p.drawLine(QPointF(x - s_, y), QPointF(x + s_, y))
                p.drawLine(QPointF(x, y - s_), QPointF(x, y + s_))
            p.restore()
        if t >= grow:                                         # 落水的水花
            w = (t - grow) / 10
            if w < 1:
                p.save()
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, int(220 * (1 - w))))
                for n in range(5):
                    a = math.pi + n * math.pi / 4
                    r = self.ms * (0.3 + 0.3 * w)
                    p.drawEllipse(QPointF(cx + self.ms * 0.25 + math.cos(a) * r, water + math.sin(a) * r * 0.5),
                                  self.ms * 0.04, self.ms * 0.04)
                p.restore()

    def egg_path(self, cx, bottom, w, h):
        """原創的大蛋：下面胖、上面尖一點的蛋形"""
        path = QPainterPath(QPointF(cx, bottom - h))
        path.cubicTo(QPointF(cx + w * 0.62, bottom - h), QPointF(cx + w * 0.56, bottom), QPointF(cx, bottom))
        path.cubicTo(QPointF(cx - w * 0.56, bottom), QPointF(cx - w * 0.62, bottom - h), QPointF(cx, bottom - h))
        return path

    def paint_big_egg(self, p, cx, bottom, tilt, crack=0.0, top_off=None, alpha=1.0):
        """奶油色的大蛋＋抹茶綠的圓點；crack 0～1 是裂痕長到哪裡；top_off=(dx, dy, 轉幾度) 時上半部的蛋殼飛走"""
        s = self.ms / 64
        w, h = 44 * s, 54 * s
        cut = bottom - h * 0.55                                  # 蛋殼從這裡裂開
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(max(0.0, min(1.0, alpha)))
        p.translate(cx, bottom)
        p.rotate(tilt)
        p.translate(-cx, -bottom)
        egg = self.egg_path(cx, bottom, w, h)
        zig = QPolygonF()                                        # 鋸齒狀的裂縫
        n = 8
        for k in range(n + 1):
            zig.append(QPointF(cx - w * 0.6 + k * w * 1.2 / n, cut + (3 * s if k % 2 else -3 * s)))
        lower_clip = QPainterPath()
        lower_poly = QPolygonF(zig)
        lower_poly.append(QPointF(cx + w, bottom + 2))
        lower_poly.append(QPointF(cx - w, bottom + 2))
        lower_clip.addPolygon(lower_poly)
        upper_clip = QPainterPath()
        upper_poly = QPolygonF(zig)
        upper_poly.append(QPointF(cx + w, bottom - h - 4))
        upper_poly.append(QPointF(cx - w, bottom - h - 4))
        upper_clip.addPolygon(upper_poly)

        def shell(clip):
            p.save()
            p.setClipPath(clip)
            p.setPen(QPen(QColor(120, 96, 70), max(1.0, 1.3 * s)))
            p.setBrush(QColor(250, 242, 220))
            p.drawPath(egg)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(140, 196, 120))
            for dx, dy, r in ((-0.22, 0.25, 4), (0.2, 0.42, 5), (-0.1, 0.65, 3.5), (0.25, 0.75, 3), (-0.28, 0.8, 4)):
                p.drawEllipse(QPointF(cx + dx * w, bottom - h * (1 - dy)), r * s, r * s)
            p.setBrush(QColor(255, 255, 255, 170))                # 反光
            p.drawEllipse(QPointF(cx - w * 0.2, bottom - h * 0.78), 3 * s, 5 * s)
            p.restore()

        shell(lower_clip)
        if top_off is None:
            shell(upper_clip)
            if crack > 0:
                p.save()
                p.setClipPath(egg)
                p.setPen(QPen(QColor(110, 80, 50), max(1.0, 1.2 * s)))
                k = max(1, int(round(n * min(1.0, crack))))
                start = n // 2 - k // 2
                for j in range(start, min(n, start + k)):
                    p.drawLine(zig[j], zig[j + 1])
                p.restore()
        else:
            dx, dy, rot = top_off
            p.save()
            p.translate(cx + dx, cut + dy)
            p.rotate(rot)
            p.translate(-cx, -cut)
            shell(upper_clip)
            p.restore()
        p.restore()

    def paint_arrival_egg_hatch(self, p, t):
        """從大蛋孵出來：一顆原創的奶油色圓點大蛋從上面輕輕掉下來、彈兩下 → 左右搖、越搖越用力，裂縫一點一點長出來 →
        「啵」上半部的蛋殼往上彈飛 → 坐騎從下半部的蛋殼裡長出來越變越大，旁邊冒小星星，蛋殼淡掉"""
        land, shake_end, pop = 18, 64, 76
        cx, ground = self.w_ / 2, self.h_ - 2
        s = self.ms / 64
        if t < land:                                             # 掉下來（最後彈一下）
            k = t / land
            bottom = ground - self.h_ * 0.7 * (1 - k) ** 2
            self.paint_big_egg(p, cx, bottom, 0)
            return
        if t < pop:
            u = (t - land) / (shake_end - land)
            hop = abs(math.sin((t - land) * 0.5)) * 4 * s if t - land < 8 else 0
            tilt = math.sin((t - land) * (0.35 + 0.35 * min(1, u))) * (4 + 14 * min(1.0, u))
            if t >= shake_end:
                tilt = math.sin(t * 1.6) * 3
            self.paint_big_egg(p, cx, ground - hop, tilt, crack=min(1.0, u * 1.15))
            if t >= shake_end:                                   # 快破了：蛋上面冒光
                p.save()
                p.setRenderHint(QPainter.Antialiasing)
                p.setPen(Qt.NoPen)
                g = (t - shake_end) / (pop - shake_end)
                p.setBrush(QColor(255, 236, 150, int(120 * g)))
                p.drawEllipse(QPointF(cx, ground - 24 * s), 26 * s * (0.6 + g), 26 * s * (0.6 + g))
                p.restore()
            return
        v = (t - pop) / (self.total - pop)                       # 0 → 1：破殼以後
        fly = min(1.0, (t - pop) / 20)
        self.paint_big_egg(p, cx, ground, 0, top_off=(self.ms * 0.5 * fly, -self.ms * 0.7 * fly + self.ms * 1.3 * fly * fly,
                                                       200 * fly), alpha=1.0 - max(0.0, v - 0.5) * 2)
        grow = 1 - (1 - min(1.0, v * 1.6)) ** 3
        self.draw_mount(p, cx, ground - (1 - grow) * 10 * s, scale=0.2 + 0.8 * grow, state="idle",
                        step=t // 14, opacity=min(1.0, 0.2 + v * 3))
        if v < 0.7:                                              # 一圈小星星
            p.save()
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor(255, 214, 90), max(1.0, 1.5 * s)))
            for n in range(6):
                a = n * math.pi / 3 + v * 2
                r = self.ms * (0.2 + 0.5 * v)
                x, y = cx + math.cos(a) * r, ground - self.ms * 0.35 + math.sin(a) * r * 0.6
                s_ = self.ms * 0.045 * (1 - v)
                p.drawLine(QPointF(x - s_, y), QPointF(x + s_, y))
                p.drawLine(QPointF(x, y - s_), QPointF(x, y + s_))
            p.restore()

    def paint_big_book(self, p, cx, bottom, open_, alpha=1.0, flip=-1.0):
        """原創的大書：深綠色布面封面＋金色細框；open_ 0（闔起來）～1（整本攤平）；
        flip 0～1 時有一頁正在從右邊翻到左邊"""
        s = self.ms / 64
        w, h, th = 30 * s, 9 * s, 5 * s                           # 一邊書頁的寬、書頁往上翹的高度、書的厚度
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(max(0.0, min(1.0, alpha)))
        cover, coverd, gold = QColor(60, 120, 96), QColor(36, 80, 64), QColor(236, 196, 100)
        page, paged = QColor(252, 246, 230), QColor(214, 200, 170)
        if open_ <= 0.02:                                        # 闔起來：一塊厚厚的書（從側面看）
            p.setPen(QPen(coverd, max(1.0, s)))
            p.setBrush(cover)
            p.drawRoundedRect(QRectF(cx - w, bottom - th * 2.4, w * 2, th * 2.4), 3 * s, 3 * s)
            p.setPen(Qt.NoPen)
            p.setBrush(page)
            p.drawRect(QRectF(cx - w + 3 * s, bottom - th * 1.7, w * 2 - 6 * s, th * 1.0))
            p.setPen(QPen(gold, max(1.0, s)))
            p.drawLine(QPointF(cx - w + 5 * s, bottom - th * 2.1), QPointF(cx + w - 5 * s, bottom - th * 2.1))
            p.restore()
            return
        p.setPen(QPen(coverd, max(1.0, s)))                       # 攤開：先畫封面（比書頁大一圈）
        p.setBrush(cover)
        p.drawRoundedRect(QRectF(cx - w * open_ - 3 * s, bottom - th, (w * open_ + 3 * s) * 2, th), 2 * s, 2 * s)
        for side in (-1, 1):                                     # 左右兩邊的書頁：靠中間的地方往下凹
            path = QPainterPath(QPointF(cx, bottom - th))
            path.cubicTo(QPointF(cx + side * w * open_ * 0.3, bottom - th - h * open_ * 1.2),
                         QPointF(cx + side * w * open_ * 0.8, bottom - th - h * open_),
                         QPointF(cx + side * w * open_, bottom - th - h * open_ * 0.8))
            path.lineTo(QPointF(cx + side * w * open_, bottom - th))
            path.closeSubpath()
            p.setPen(QPen(paged, max(1.0, s)))
            p.setBrush(page)
            p.drawPath(path)
            p.setPen(QPen(paged, max(1.0, 0.8 * s)))                # 書上的字（幾條小橫線）
            for k in range(3):
                y = bottom - th - h * open_ * (0.25 + 0.16 * k)
                p.drawLine(QPointF(cx + side * w * open_ * 0.25, y), QPointF(cx + side * w * open_ * 0.8, y))
        p.setPen(QPen(gold, max(1.0, s)))
        p.drawLine(QPointF(cx - w * open_ - 2 * s, bottom - 1.5 * s), QPointF(cx + w * open_ + 2 * s, bottom - 1.5 * s))
        if 0 <= flip <= 1:                                       # 正在翻的那一頁：從右邊立起來、翻到左邊
            ang = math.pi * flip
            tipx = cx + math.cos(ang) * w * open_
            tipy = bottom - th - h * 0.8 - math.sin(ang) * w * 0.7
            path = QPainterPath(QPointF(cx, bottom - th))
            path.quadTo(QPointF((cx + tipx) / 2, tipy - 4 * s), QPointF(tipx, tipy))
            path.lineTo(QPointF(tipx, tipy + 6 * s))
            path.quadTo(QPointF((cx + tipx) / 2, tipy + 2 * s), QPointF(cx, bottom - th))
            p.setPen(QPen(paged, max(1.0, s)))
            p.setBrush(QColor(255, 252, 240))
            p.drawPath(path)
        p.restore()

    def paint_arrival_pop_book(self, p, t):
        """從一本攤開的大書裡跳出來：一本闔起來的深綠色大書從上面輕輕落下 → 封面慢慢翻開、書頁啪啦啪啦翻了三頁 →
        書中間冒出金色的光，幾張小方紙片轉著飛起來，在空中摺成紙鶴、越變越大 → 紙鶴輕輕降落，書闔起來淡掉"""
        land, opened, flips_end, pop = 16, 32, 64, 76
        cx, ground = self.w_ / 2, self.h_ - 2
        s = self.ms / 64
        if t < land:                                             # 落下來
            k = t / land
            self.paint_big_book(p, cx, ground - self.h_ * 0.6 * (1 - k) ** 2, 0)
            return
        if t < opened:                                           # 封面翻開
            self.paint_big_book(p, cx, ground, (t - land) / (opened - land))
            return
        if t < pop:
            flip = ((t - opened) % 11) / 11 if t < flips_end else -1
            self.paint_big_book(p, cx, ground, 1.0, flip=flip)
            if t >= flips_end - 8:                               # 中間冒出光
                g = min(1.0, (t - flips_end + 8) / (pop - flips_end + 8))
                p.save()
                p.setRenderHint(QPainter.Antialiasing)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 236, 150, int(150 * g)))
                p.drawEllipse(QPointF(cx, ground - 12 * s), 22 * s * (0.4 + g), 12 * s * (0.4 + g))
                p.restore()
            return
        v = (t - pop) / (self.total - pop)                       # 0 → 1：紙片飛出來、摺成紙鶴
        book_alpha = 1.0 - max(0.0, v - 0.6) / 0.4
        self.paint_big_book(p, cx, ground, max(0.0, 1 - max(0.0, v - 0.55) * 2.5), alpha=book_alpha)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        if v < 0.55:                                             # 轉著往上飛的小方紙片，最後往中間聚起來
            gather = max(0.0, (v - 0.3) / 0.25)
            for n in range(7):
                a = n * 0.9 + v * 6
                r = self.ms * (0.15 + 0.5 * min(1.0, v * 3)) * (1 - gather)
                x = cx + math.cos(a) * r
                y = ground - self.ms * (0.2 + 0.6 * min(1.0, v * 2.2)) + math.sin(a) * r * 0.4
                p.save()
                p.translate(x, y)
                p.rotate(v * 720 + n * 50)
                sz = 6 * s
                p.setPen(QPen(QColor(200, 176, 166), max(1.0, 0.8 * s)))
                p.setBrush(QColor(250, 240, 228) if n % 2 else QColor(230, 210, 200))
                p.drawRect(QRectF(-sz / 2, -sz / 2, sz, sz))
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(120, 180, 230))
                p.drawEllipse(QPointF(0, 0), sz * 0.14, sz * 0.14)
                p.restore()
        p.restore()
        if v >= 0.3:                                             # 紙鶴出現、越變越大、慢慢降落
            g = min(1.0, (v - 0.3) / 0.5)
            grow = 1 - (1 - g) ** 3
            lift = self.ms * 0.55 * (1 - min(1.0, max(0.0, (v - 0.5) / 0.5)))
            self.draw_mount(p, cx, ground - lift, scale=0.25 + 0.75 * grow, state="move" if v < 0.9 else "idle",
                            step=t // 4, opacity=min(1.0, (v - 0.3) * 5))
        if 0.3 <= v < 0.75:                                      # 一圈小星星
            p.save()
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor(255, 214, 90), max(1.0, 1.5 * s)))
            for n in range(5):
                a = n * math.pi * 2 / 5 + v * 3
                r = self.ms * (0.3 + 0.3 * v)
                x, y = cx + math.cos(a) * r, ground - self.ms * 0.6 + math.sin(a) * r * 0.5
                s_ = self.ms * 0.04
                p.drawLine(QPointF(x - s_, y), QPointF(x + s_, y))
                p.drawLine(QPointF(x, y - s_), QPointF(x, y + s_))
            p.restore()

    def paint_pool(self, p, cx, ground, rx, alpha=1.0, rings=0.0):
        """地上一攤藍色的小水池（rx：水池半徑），rings 0～1 時一圈一圈的白色波紋往外散"""
        if rx <= 1 or alpha <= 0:
            return
        s = self.ms / 64
        ry = rx * 0.28
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(max(0.0, min(1.0, alpha)))
        p.setPen(QPen(QColor(60, 130, 190), max(1.0, 1.2 * s)))
        p.setBrush(QColor(92, 170, 228))
        p.drawEllipse(QPointF(cx, ground - ry), rx, ry)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(150, 206, 244))
        p.drawEllipse(QPointF(cx - rx * 0.25, ground - ry * 1.25), rx * 0.45, ry * 0.4)
        if rings > 0:                                           # 三圈波紋輪流從中間散開
            for n in range(3):
                u = (rings * 2.2 + n / 3) % 1.0
                p.setPen(QPen(QColor(255, 255, 255, int(220 * (1 - u))), max(1.0, 1.4 * s)))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QPointF(cx, ground - ry), rx * (0.15 + 0.8 * u), ry * (0.15 + 0.8 * u))
        p.restore()

    def paint_drops(self, p, cx, ground, u, spread):
        """濺起來的小水珠：u 0～1，往上噴再落下"""
        if not 0 <= u <= 1:
            return
        s = self.ms / 64
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(60, 130, 190), max(1.0, 0.8 * s)))
        p.setBrush(QColor(170, 220, 250))
        for n in range(8):
            a = math.pi * (0.1 + 0.8 * n / 7)
            x = cx - math.cos(a) * spread * u
            y = ground - math.sin(a) * spread * 0.9 * (4 * u * (1 - u)) - 2 * s
            r = 2.2 * s * (1 - 0.4 * u)
            p.drawEllipse(QPointF(x, y), r, r * 1.2)
        p.restore()

    def paint_arrival_ripple_leap(self, p, t):
        """從水面一圈一圈的藍色波紋裡躍出來：地上冒出一攤小水池、白色波紋一圈圈往外散、冒小泡泡 →
        大白鵝「嘩」一聲從水池中間跳出來（濺起一圈水珠），在空中划一道弧線 → 落回水池裡，水池慢慢變小不見"""
        grow, leap, land = 26, 54, 82
        cx, ground = self.w_ / 2, self.h_ - 2
        s = self.ms / 64
        full_r = self.ms * 0.62
        if t < grow:                                            # 水池慢慢變大
            k = t / grow
            self.paint_pool(p, cx, ground, full_r * (1 - (1 - k) ** 2), alpha=min(1.0, t / 6), rings=t / 40)
            return
        if t < land + 12:
            self.paint_pool(p, cx, ground, full_r, rings=t / 40)
        if grow <= t < leap:                                    # 冒泡泡，越來越多
            p.save()
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor(255, 255, 255), max(1.0, s)))
            p.setBrush(QColor(200, 236, 255, 160))
            for n in range(3 + (t - grow) // 7):
                ph = (t * 0.07 + n * 0.37) % 1.0
                bx = cx + math.sin(n * 2.3) * full_r * 0.6
                by = ground - full_r * 0.28 - ph * self.ms * 0.35
                p.drawEllipse(QPointF(bx, by), 2.2 * s * (1 + ph), 2.2 * s * (1 + ph))
            p.restore()
            return
        if leap <= t < land:                                    # 跳出來：一道弧線（往上、往右一點點，再落回中間）
            u = (t - leap) / (land - leap)
            hgt = 4 * u * (1 - u) * self.ms * 0.75
            x = cx + math.sin(u * math.pi) * self.ms * 0.12
            self.paint_drops(p, cx, ground - full_r * 0.2, u * 1.4, self.ms * 0.5)
            p.save()
            p.translate(x, ground - hgt)
            p.rotate(-25 + 50 * u)                              # 身體跟著弧線轉：先抬頭、再低頭落水
            p.translate(-x, -(ground - hgt))
            self.draw_mount(p, x, ground - hgt, scale=0.55 + 0.45 * min(1.0, u * 2), state="move", step=t // 3,
                            cut=GOOSE_WATER_CUT)
            p.restore()
            return
        v = (t - land) / max(1, self.total - land)              # 落水：水珠再濺一次，水池慢慢縮小
        self.paint_drops(p, cx, ground - full_r * 0.2, v * 2.5, self.ms * 0.45)
        if t >= land + 12:
            self.paint_pool(p, cx, ground, full_r * max(0.0, 1 - (t - land - 12) / 22),
                            alpha=max(0.0, 1 - (t - land - 12) / 26), rings=t / 40)
        self.draw_mount(p, cx, ground, state="idle" if v > 0.3 else "move", step=t // 6)

    RAIL_SEGS = 8                                               # v1.54 鐵軌分幾節鋪

    def paint_rails(self, p, ground, laid, alpha=1.0):
        """鐵軌：一節一節從天上落下來鋪好（laid＝鋪到第幾節，可以有小數：最後那節還在往下掉）"""
        if laid <= 0 or alpha <= 0:
            return
        s = self.ms / 64
        seg = self.w_ / self.RAIL_SEGS
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(max(0.0, min(1.0, alpha)))
        for n in range(self.RAIL_SEGS):
            u = laid - n                                        # 這一節落到哪裡（1 以上＝鋪好了）
            if u <= 0:
                break
            drop = 0.0 if u >= 1 else (1 - u) ** 2 * self.h_ * 0.5
            x0, y = n * seg, ground - 3 * s - drop
            p.setPen(QPen(QColor(96, 64, 40), max(1.0, s)))     # 兩根枕木
            p.setBrush(QColor(150, 104, 64))
            for k in (0.22, 0.72):
                p.drawRect(QRectF(x0 + seg * k - 2.5 * s, y - 1 * s, 5 * s, 4 * s))
            p.setPen(QPen(QColor(110, 112, 124), max(1.2, 1.5 * s)))   # 鋼軌：一長條灰色＋亮面
            p.drawLine(QPointF(x0, y - 1.5 * s), QPointF(x0 + seg, y - 1.5 * s))
            p.setPen(QPen(QColor(196, 200, 214), max(1.0, 0.7 * s)))
            p.drawLine(QPointF(x0, y - 2.2 * s), QPointF(x0 + seg, y - 2.2 * s))
            if 0.8 < u < 1.3:                                   # 剛落地：兩邊噴一點小塵土
                self.paint_dust(p, x0 + seg / 2, ground, (u - 0.8) / 0.5, SIZE * 0.05)
        p.restore()

    def paint_steam(self, p, x, y, u, big=1.0):
        """汽笛冒出來的一大團白色蒸汽（u 0～1：從小團長大、往上飄、變淡）"""
        if not 0 <= u <= 1:
            return
        s = self.ms / 64
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(max(0.0, 1 - u))
        p.setPen(QPen(QColor(196, 200, 214), max(1.0, s)))
        p.setBrush(QColor(250, 250, 255))
        for n, (dx, dy, k) in enumerate(((0, 0, 1.0), (-5, -4, 0.8), (5, -5, 0.85), (0, -9, 0.7))):
            r = (3 + 6 * u) * k * s * big
            p.drawEllipse(QPointF(x + dx * s * (1 + u), y + dy * s * (1 + u) - u * 14 * s), r, r)
        p.restore()

    def paint_arrival_rail_track(self, p, t):
        """鐵軌一節一節鋪過來，小火車頭沿著軌道開進來：木頭枕木＋灰色鋼軌從左到右一節一節從天上落下來鋪好 →
        蒸汽小火車頭「噗噗噗」從左邊開進來、越開越慢，停在中間 → 汽笛冒一大團白色蒸汽、灑小星光 → 鐵軌慢慢淡掉"""
        lay_end, enter, stop, toot = 40, 44, 98, 104
        cx, ground = self.w_ / 2, self.h_ - 2
        laid = min(float(self.RAIL_SEGS), t / lay_end * self.RAIL_SEGS) if t < lay_end else float(self.RAIL_SEGS)
        fade = 1.0 if t < toot + 8 else max(0.0, 1 - (t - toot - 8) / 14)
        self.paint_rails(p, ground, laid, fade)
        if t < enter:
            return
        if t < stop:                                            # 開進來：一開始快、最後慢慢煞車
            u = (t - enter) / (stop - enter)
            e = 1 - (1 - u) ** 2
            x = -self.ms * 0.5 + (cx + self.ms * 0.5) * e
            self.draw_mount(p, x, ground - 2 * self.ms / 64, state="move", step=t // (3 if u < 0.7 else 5))
            for back in range(1, 4):                            # 後面留下一路淡淡的小塵土
                self.paint_dust(p, x - self.ms * (0.45 + 0.12 * back), ground, back / 4, SIZE * 0.05)
            return
        self.draw_mount(p, cx, ground - 2 * self.ms / 64 * fade, state="idle", step=t // 8)
        chim_x, chim_y = cx + self.ms * (52 - 32) / 64, ground - self.ms * 50 / 64
        if t >= toot - 4:                                       # 汽笛：「噗～」一大團蒸汽往上冒
            self.paint_steam(p, chim_x, chim_y, (t - toot + 4) / 20, 1.3)
        if toot <= t < toot + 16:                               # 小星光
            p.save()
            p.setRenderHint(QPainter.Antialiasing)
            s = self.ms / 64
            k = (t - toot) / 16
            p.setPen(QPen(QColor(255, 220, 120, int(255 * (1 - k))), max(1.0, 1.2 * s)))
            for dx, dy in ((-18, -30), (14, -36), (24, -14)):
                x, y = cx + dx * s * (1 + k * 0.4), chim_y + dy * s * 0.5 - k * 6 * s
                p.drawLine(QPointF(x - 3 * s, y), QPointF(x + 3 * s, y))
                p.drawLine(QPointF(x, y - 3 * s), QPointF(x, y + 3 * s))
            p.restore()

    def paint_soap_bubble(self, p, cx, cy, r, t, alpha=1.0):
        """一顆原創的大肥皂泡：很淡的水藍色、邊緣有一圈彩虹色的光（粉紅、黃、水藍輪流轉）、左上一道亮亮的反光"""
        if r <= 0 or alpha <= 0:
            return
        s = self.ms / 64
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(max(0.0, min(1.0, alpha)))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(220, 240, 255, 60))
        p.drawEllipse(QPointF(cx, cy), r, r)
        cols = [QColor(250, 170, 210), QColor(255, 230, 140), QColor(150, 220, 250), QColor(200, 180, 250)]
        for k, col in enumerate(cols):                         # 一圈慢慢轉的彩虹邊
            p.setPen(QPen(col, max(1.5, 1.8 * s)))
            p.setBrush(Qt.NoBrush)
            start = int((t * 6 + k * 90) % 360) * 16
            p.drawArc(QRectF(cx - r, cy - r, 2 * r, 2 * r), start, 90 * 16)
        p.setPen(QPen(QColor(255, 255, 255, 220), max(1.5, 2 * s)))
        p.drawArc(QRectF(cx - r * 0.72, cy - r * 0.72, r * 1.44, r * 1.44), 110 * 16, 50 * 16)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 200))
        p.drawEllipse(QPointF(cx + r * 0.45, cy - r * 0.5), r * 0.07, r * 0.07)
        p.restore()

    def paint_arrival_soap_bubble(self, p, t):
        """裝在一顆大肥皂泡裡飄下來，落地「啵」一聲破掉：一顆大泡泡從畫面上方左右晃著慢慢飄下來，
        發光水母縮在裡面一閃一閃 → 泡泡碰到地面彈兩下 → 「啵」破掉，噴出一圈小水珠和星光 → 水母浮在原地"""
        land, pop = 76, 92
        cx0, ground = self.w_ / 2, self.h_
        r = self.ms * 0.62
        if t < land:                                            # 飄下來：越來越慢，左右晃
            u = t / land
            e = 1 - (1 - u) ** 2
            cy = -r + (ground - r - self.ms * 0.02 + r) * e
            cx = cx0 + math.sin(t * 0.11) * self.ms * 0.25 * (1 - u)
        elif t < pop:                                           # 碰到地面彈兩下（越彈越低）
            k = (t - land) / (pop - land)
            cx = cx0
            cy = ground - r - abs(math.sin(k * math.pi * 2)) * self.ms * 0.08 * (1 - k)
        else:
            cx, cy = cx0, ground - r
        bob = math.sin(t * 0.14) * self.ms * 0.03
        if t < pop:
            squash = 1.0 if t < land else 1 - 0.06 * math.sin((t - land) / (pop - land) * math.pi * 2) ** 2
            self.draw_mount(p, cx, cy + r * 0.62, scale=0.72, state="idle", step=t // 10)
            p.save()
            p.translate(cx, cy)
            p.scale(1 / squash, squash)
            self.paint_soap_bubble(p, 0, 0, r, t)
            p.restore()
            return
        u = min(1.0, (t - pop) / 14)
        self.draw_mount(p, cx, ground - self.ms * 0.04 + bob, scale=0.72 + 0.28 * min(1.0, u * 2),
                        state="idle", step=t // 12)
        if u < 1:                                               # 「啵」：一圈小水珠往外噴、泡泡邊碎成一點一點
            s = self.ms / 64
            p.save()
            p.setRenderHint(QPainter.Antialiasing)
            p.setOpacity(1 - u)
            for n in range(12):
                a = n * math.pi / 6 + 0.2
                dist = r * (0.9 + 0.7 * u)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(170, 220, 250) if n % 2 else QColor(250, 190, 220))
                p.drawEllipse(QPointF(cx + math.cos(a) * dist, cy + math.sin(a) * dist), 2.2 * s, 2.2 * s)
            p.setPen(QPen(QColor(255, 255, 255), max(1.5, 2 * s)))
            for n in range(8):
                a = n * math.pi / 4
                d0, d1 = r * (0.3 + 0.5 * u), r * (0.55 + 0.6 * u)
                p.drawLine(QPointF(cx + math.cos(a) * d0, cy + math.sin(a) * d0), QPointF(cx + math.cos(a) * d1, cy + math.sin(a) * d1))
            p.restore()
        if t - pop < 22:                                        # 小星光
            k = (t - pop) / 22
            s = self.ms / 64
            p.save()
            p.setPen(QPen(QColor(255, 220, 120, int(255 * (1 - k))), max(1.0, 1.2 * s)))
            for dx, dy in ((-26, -30), (22, -36), (30, -8), (-30, -4)):
                x, y = cx + dx * s * (1 + k * 0.3), cy + dy * s - k * 6 * s
                p.drawLine(QPointF(x - 3 * s, y), QPointF(x + 3 * s, y))
                p.drawLine(QPointF(x, y - 3 * s), QPointF(x, y + 3 * s))
            p.restore()

    def paint_arrival_bud_bloom(self, p, t):
        """從一朵大花苞裡一片一片開出來：地上冒出一根綠色花莖 → 頂端長出一顆粉紅色的大花苞、越長越大、輕輕晃 →
        花瓣一片一片往外打開（中間透出金色的光）→ 荷葉小舟從花心慢慢升起來落到地上 → 花瓣散成幾片小花瓣飄走"""
        grow, swell, bloom, rise = 22, 54, 86, 108
        s = self.ms / 64
        cx, ground = self.w_ / 2, self.h_
        stem_h = self.ms * 0.55 * min(1.0, t / grow)
        bud_y = ground - stem_h
        bud_r = self.ms * (0.05 + 0.27 * min(1.0, max(0.0, (t - grow * 0.6) / (swell - grow * 0.6))))
        wob = math.sin(t * 0.3) * 0.08 if t < bloom else 0.0
        openk = min(1.0, max(0.0, (t - swell) / (bloom - swell)))
        fade = 1.0 - min(1.0, max(0.0, (t - rise) / (self.total - rise)))
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        if fade > 0:                                            # 花莖＋兩片小葉子
            p.setOpacity(fade)
            p.setPen(QPen(QColor(70, 130, 64), max(2.0, 3 * s)))
            p.drawLine(QPointF(cx, ground), QPointF(cx, bud_y))
            p.setPen(QPen(QColor(52, 110, 56), max(1.0, s)))
            p.setBrush(QColor(110, 186, 100))
            if t > grow * 0.5:
                for side in (-1, 1):
                    lp = QPainterPath()
                    ly = ground - stem_h * 0.35
                    lp.moveTo(cx, ly)
                    lp.quadTo(cx + side * 14 * s, ly - 10 * s, cx + side * 22 * s, ly - 2 * s)
                    lp.quadTo(cx + side * 12 * s, ly + 4 * s, cx, ly)
                    p.drawPath(lp)
        if openk > 0 and fade > 0:                              # 花心透出來的金色光
            p.setOpacity(fade * openk)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 230, 140, 120))
            p.drawEllipse(QPointF(cx, bud_y - bud_r * 0.4), bud_r * 1.5, bud_r * 1.2)
            p.setPen(QPen(QColor(255, 240, 170, 200), max(1.0, 1.5 * s)))
            for n in range(8):
                a = -math.pi / 2 + (n - 3.5) * 0.32
                r0, r1 = bud_r * 1.2, bud_r * (1.6 + 0.4 * math.sin(t * 0.4 + n))
                p.drawLine(QPointF(cx + math.cos(a) * r0, bud_y - bud_r * 0.4 + math.sin(a) * r0),
                           QPointF(cx + math.cos(a) * r1, bud_y - bud_r * 0.4 + math.sin(a) * r1))
        if fade > 0:                                            # 花瓣：五片，從合起來的花苞往外一片一片打開
            p.setOpacity(fade)
            p.setPen(QPen(QColor(200, 100, 140), max(1.0, s)))
            for n, base in enumerate((-60, -30, 0, 30, 60)):
                kk = min(1.0, max(0.0, openk * 5 - abs(n - 2) * 0.9)) if openk > 0 else 0.0
                ang = base * (0.18 + 1.6 * kk) + wob * 57
                if t >= rise:                                   # 開完以後花瓣往外飄散
                    ang += (n - 2) * 20 * (1 - fade)
                p.save()
                drift = (1 - fade) * self.ms * 0.4
                p.translate(cx + (n - 2) * drift * 0.5, bud_y + drift * 0.3)
                p.rotate(ang)
                p.setBrush(QColor(255, 214, 230) if n % 2 else QColor(248, 168, 200))
                pp = QPainterPath()
                pp.moveTo(0, 0)
                pp.quadTo(-bud_r * 0.55, -bud_r * 0.9, 0, -bud_r * 1.8)
                pp.quadTo(bud_r * 0.55, -bud_r * 0.9, 0, 0)
                p.drawPath(pp)
                p.restore()
        if t >= swell:                                          # 坐騎從花心升起來，再慢慢落到地上
            if t < rise:
                u = (t - swell) / (rise - swell)
                bottom = bud_y - bud_r * 0.2 - math.sin(u * math.pi) * self.ms * 0.18 + (ground - bud_y) * max(0.0, u - 0.5) * 2
                sc = 0.35 + 0.65 * u
            else:
                bottom, sc = ground, 1.0
            p.setOpacity(1.0)
            self.draw_mount(p, cx, min(ground, bottom), scale=sc, state="idle", step=t // 12)
        p.restore()

    def paint_tent(self, p, cx, ground, w, h, open_=0.0, flag=0.0, tilt=0.0):
        """一頂原創的小帳篷：橘色三角布、中間一片奶油色、深咖啡色的門，門簾兩片往兩邊收；
        頂上一根小木桿插一面青綠小旗，兩邊拉著營繩釘在地上"""
        if h <= 1 or w <= 1:
            return
        s = self.ms / 64
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(cx, ground)
        p.rotate(tilt)
        line = QPen(QColor(150, 90, 40), max(1.0, s))
        p.setPen(QPen(QColor(120, 100, 80), max(1.0, 0.8 * s)))          # 營繩＋小木釘
        for side in (-1, 1):
            p.drawLine(QPointF(side * w * 0.3, -h * 0.55), QPointF(side * w * 0.6, 0))
            p.fillRect(QRectF(side * w * 0.6 - s, -3 * s, 2 * s, 3 * s), QColor(150, 100, 60))
        p.setPen(line)
        p.setBrush(QColor(244, 170, 70))
        p.drawPolygon(QPolygonF([QPointF(-w / 2, 0), QPointF(0, -h), QPointF(w / 2, 0)]))
        p.setBrush(QColor(250, 240, 220))
        p.drawPolygon(QPolygonF([QPointF(-w * 0.24, 0), QPointF(0, -h), QPointF(w * 0.24, 0)]))
        p.setBrush(QColor(80, 56, 44))                                     # 門裡面黑黑的
        p.drawPolygon(QPolygonF([QPointF(-w * 0.15, 0), QPointF(0, -h * 0.55), QPointF(w * 0.15, 0)]))
        p.setBrush(QColor(236, 214, 180))                                  # 兩片門簾：打開時往兩邊收
        for side in (-1, 1):
            inner = side * w * 0.15 * open_ * 0.9
            outer = side * w * (0.15 + 0.04 * open_)
            p.drawPolygon(QPolygonF([QPointF(inner, 0), QPointF(0, -h * 0.55), QPointF(outer, 0)]))
            if open_ > 0.6:                                                # 綁起來的小繩結
                p.setBrush(QColor(214, 84, 70))
                p.drawEllipse(QPointF(side * w * 0.16, -h * 0.2), 1.4 * s, 1.4 * s)
                p.setBrush(QColor(236, 214, 180))
        p.setPen(QPen(QColor(110, 80, 60), max(1.0, 1.2 * s)))             # 小木桿＋旗子
        p.drawLine(QPointF(0, -h), QPointF(0, -h - 9 * s))
        p.setPen(line)
        p.setBrush(QColor(60, 150, 150))
        wave = 2 * s * math.sin(flag)
        p.drawPolygon(QPolygonF([QPointF(0, -h - 9 * s), QPointF(8 * s, -h - 7.5 * s + wave), QPointF(0, -h - 5.5 * s)]))
        p.restore()

    def paint_meteor(self, p, hx, hy, dx, dy, r, length, alpha=1.0):
        """一顆原創的小流星：白黃色的圓頭，後面拖一條漸漸變淡的光尾巴（dx, dy：往哪個方向飛）"""
        n = math.hypot(dx, dy) or 1.0
        ux, uy = dx / n, dy / n
        tail = QPointF(hx - ux * length, hy - uy * length)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(max(0.0, min(1.0, alpha)))
        grad = QLinearGradient(QPointF(hx, hy), tail)
        grad.setColorAt(0.0, QColor(255, 236, 150, 230))
        grad.setColorAt(0.5, QColor(250, 170, 200, 120))
        grad.setColorAt(1.0, QColor(150, 180, 250, 0))
        p.setPen(QPen(QBrush(grad), max(1.5, r * 1.3), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(hx, hy), tail)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 250, 220))
        p.drawEllipse(QPointF(hx, hy), r, r)
        p.setBrush(QColor(255, 255, 255))
        p.drawEllipse(QPointF(hx - r * 0.25, hy - r * 0.25), r * 0.45, r * 0.45)
        p.restore()

    def paint_star_burst(self, p, cx, cy, age, size, col=None):
        """落地的小星光：一顆五角星變大再變淡，旁邊四個小光點往外飛（age 0～1）"""
        if not 0 <= age <= 1:
            return
        col = col or QColor(255, 226, 110)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(1 - age)
        r = size * (0.5 + age)
        pts = []
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5
            rr = r if k % 2 == 0 else r * 0.45
            pts.append(QPointF(cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        p.setPen(QPen(QColor(200, 140, 40), max(1.0, SIZE / 64)))
        p.setBrush(col)
        p.drawPolygon(QPolygonF(pts))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 240))
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            d_ = size * (0.6 + 1.4 * age)
            p.drawEllipse(QPointF(cx + math.cos(a) * d_, cy + math.sin(a) * d_), size * 0.12, size * 0.12)
        p.restore()

    def paint_arrival_star_fall(self, p, t):
        """跟著一串流星落下來：右上方一顆一顆劃下來四顆小流星（拖著光尾巴），落地各冒一朵小星光 →
        最後一顆最大的流星落在正中間、「叮」地炸開一大朵星星光 → 迷你空中鯨從光裡慢慢變大游出來，停在你面前"""
        s = self.ms / 64
        ground = self.h_
        dur = 18
        for t0, fxr in ((6, 0.2), (18, 0.8), (30, 0.36), (42, 0.64)):       # 四顆小流星：落在兩邊
            u = (t - t0) / dur
            lx, ly = self.w_ * fxr, ground - 5 * s
            sx, sy = lx + self.w_ * 0.3, -6 * s
            if 0 <= u < 1:
                e = u * u
                self.paint_meteor(p, sx + (lx - sx) * e, sy + (ly - sy) * e, lx - sx, ly - sy, 3.0 * s, 30 * s)
            elif u >= 1:
                self.paint_star_burst(p, lx, ly, (t - t0 - dur) / 14, 8 * s)
        big0, big_dur = 56, 24                                             # 最後一顆大流星
        cx, cy = self.w_ / 2, ground - self.ms * 0.45
        u = (t - big0) / big_dur
        if 0 <= u < 1:
            e = u * u
            sx, sy = self.w_ * 0.95, -10 * s
            self.paint_meteor(p, sx + (cx - sx) * e, sy + (cy - sy) * e, cx - sx, cy - sy, 4.0 * s, 36 * s)
        hit = big0 + big_dur
        if t >= hit:
            self.paint_star_burst(p, cx, cy, (t - hit) / 26, 14 * s, QColor(255, 236, 150))
        if t >= hit + 4:                                                    # 鯨魚從星光裡變大游出來
            k = min(1.0, (t - hit - 4) / 26)
            e = 1 - (1 - k) ** 2
            sc = 0.2 + 0.8 * e
            lift = (1 - e) * self.ms * 0.3 + 2 * s * math.sin(t * 0.15) * (1 - k * 0.5)
            self.draw_mount(p, self.w_ / 2, ground - lift, scale=sc, state="move" if k < 1 else "idle",
                            step=t // 5, opacity=min(1.0, 0.25 + k))

    def paint_arrival_tent_pop(self, p, t):
        """從一頂小帳篷裡鑽出來：地上「啪」地撐開一頂原創的橘色小帳篷 → 帳篷左右晃、裡面有東西在動（冒出小塵土）→
        門簾往兩邊收起來 → 捲毛羊駝從帳篷裡一步一步走出來、越走越近 → 帳篷收起來折成一小包不見"""
        pitch, shake, open_t, walk, fold = 18, 48, 66, 108, 122
        s = self.ms / 64
        ground = self.h_
        tx = self.w_ * 0.3
        tw, th = self.ms * 1.15, self.ms * 0.95
        if t < pitch:                                          # 撐開：從扁扁的往上彈起來
            u = t / pitch
            hk = min(1.15, u * 1.3) if u < 0.8 else 1.15 - 0.15 * (u - 0.8) / 0.2
        elif t < fold:
            hk = 1.0
        else:
            hk = max(0.0, 1 - (t - fold) / (self.total - fold))
        tilt = math.sin(t * 0.7) * 4 if pitch <= t < shake else 0.0
        openk = min(1.0, max(0.0, (t - shake) / (open_t - shake)))
        if t < pitch:                                          # 撐開的時候一圈小塵土
            self.paint_dust(p, tx - tw * 0.45, ground, t / pitch, SIZE * 0.06)
            self.paint_dust(p, tx + tw * 0.45, ground, t / pitch, SIZE * 0.06)
        if pitch <= t < shake and (t // 8) % 2 == 0:           # 裡面有東西在動
            self.paint_dust(p, tx + (tw * 0.3 if (t // 16) % 2 else -tw * 0.3), ground, ((t - pitch) % 8) / 8, SIZE * 0.05)
        p.save()
        if t >= fold:
            p.setOpacity(max(0.0, hk))
        self.paint_tent(p, tx, ground, tw * (1.0 if t < fold else 0.4 + 0.6 * hk), th * hk, open_=openk, flag=t * 0.3, tilt=tilt)
        p.restore()
        if pitch <= t < shake:                                 # 帳篷頂上冒一個「？」
            p.save()
            p.setRenderHint(QPainter.Antialiasing)
            font = QFont("Arial", 1, QFont.Bold)
            font.setPixelSize(max(9, int(self.ms * 0.2)))
            p.setFont(font)
            p.setPen(QColor(120, 70, 30))
            p.drawText(QRectF(tx + tw * 0.2, ground - th - self.ms * 0.3 - 2 * s * math.sin(t * 0.4), self.ms * 0.3, self.ms * 0.3),
                       Qt.AlignCenter, "？")
            p.restore()
        if t >= open_t:                                        # 羊駝從門口走出來：越走越近、越來越大，走到中間停下來
            u = min(1.0, (t - open_t) / (walk - open_t))
            e = 1 - (1 - u) ** 2
            cx = tx + (self.w_ / 2 - tx) * e
            sc = 0.45 + 0.55 * e
            self.draw_mount(p, cx, ground, scale=sc, state="move" if u < 1 else "idle", step=t // 5,
                            opacity=min(1.0, 0.3 + (t - open_t) / 8))
            if u >= 1 and t < walk + 10:                       # 停下來：前面一小團塵土
                self.paint_dust(p, cx + self.ms * 0.4, ground, (t - walk) / 10, SIZE * 0.07)


def pick_shell(rnd=None):
    """v1.54 海邊尋寶漂來哪一種貝殼（照比重抽，珍珠白扇貝最少見）"""
    r = (rnd or random).random() * sum(v["weight"] for v in SHELL_KINDS.values())
    for k, v in SHELL_KINDS.items():
        r -= v["weight"]
        if r < 0:
            return k
    return "pink"


def shell_pm(kind, size=28):
    """v1.54 貝殼收藏冊的小圖（用程式畫的原創貝殼）"""
    sk = SHELL_KINDS.get(kind, SHELL_KINDS["pink"])
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    s = size / 28
    p.translate(size / 2, size * 0.62)
    path = QPainterPath(QPointF(0, 6 * s))
    path.lineTo(QPointF(-11 * s, -2 * s))
    path.quadTo(QPointF(-9 * s, -13 * s), QPointF(0, -13 * s))
    path.quadTo(QPointF(9 * s, -13 * s), QPointF(11 * s, -2 * s))
    path.closeSubpath()
    line = QColor(*sk["line"])
    p.setPen(QPen(line, max(1.0, s)))
    p.setBrush(QColor(*sk["fill"]))
    p.drawPath(path)
    p.setPen(QPen(line.lighter(125), max(1.0, 0.8 * s)))
    if kind == "cream":
        p.setBrush(Qt.NoBrush)
        for r in (3, 6, 9):
            p.drawArc(QRectF(-r * s, -4 * s - r * s, 2 * r * s, 2 * r * s), 0, 180 * 16)
    else:
        for k in (-7, -3.5, 0, 3.5, 7):
            p.drawLine(QPointF(0, 5 * s), QPointF(k * s, -11 * s + abs(k) * 0.3 * s))
    if kind == "pearl":
        p.setBrush(QColor(255, 255, 255))
        p.drawEllipse(QPointF(0, -4 * s), 2.6 * s, 2.6 * s)
    p.end()
    return pm


def station_stamp_pm(n, size=28):
    """v1.55 原創的車站章：紅色圓圈，裡面一個小火車頭的剪影和第幾站的數字"""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    s = size / 28
    col = QColor(206, 60, 60)
    p.setPen(QPen(col, max(1.0, 1.6 * s)))
    p.setBrush(QColor(252, 244, 228))
    p.drawEllipse(QPointF(size / 2, size / 2), 12 * s, 12 * s)
    p.setPen(QPen(col, max(1.0, 0.8 * s)))
    p.drawEllipse(QPointF(size / 2, size / 2), 9.5 * s, 9.5 * s)
    p.setPen(Qt.NoPen)
    p.setBrush(col)
    p.drawRect(QRectF(8 * s, 11 * s, 4 * s, 6 * s))
    p.drawRoundedRect(QRectF(11 * s, 12 * s, 9 * s, 5 * s), 2 * s, 2 * s)
    p.drawRect(QRectF(16 * s, 9 * s, 2 * s, 3 * s))
    for x in (10, 14, 18):
        p.drawEllipse(QPointF(x * s, 18 * s), 1.5 * s, 1.5 * s)
    font = QFont("Arial", 1, QFont.Bold)
    font.setPixelSize(max(6, int(5 * s)))
    p.setFont(font)
    p.setPen(col)
    p.drawText(QRectF(0, 19.5 * s, size, 5 * s), Qt.AlignCenter, str((n - 1) % STAMP_GOAL + 1))
    p.end()
    return pm

def stamp_book_count(total):
    """v1.56 車站章冊這一輪蓋了幾個：0 個 → 0；剛好集滿那天顯示 7 個，下一個章才從 1 重新開始"""
    try:
        total = int(total)
    except (TypeError, ValueError):
        return 0
    return 0 if total <= 0 else (total - 1) % STAMP_GOAL + 1


class RideFind(QWidget):
    """v1.53 騎乘時撿到的東西：
    shell＝海邊尋寶（螢幕底下漂來一個原創的粉紅小貝殼，浮在小浪上）；letter＝紙鶴信差（一張小紙條從上面左右飄下來）。
    點一下收下；90 秒沒點就漂走"""
    def __init__(self, pet, kind, x=None, pattern=None, rnd=None):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.pet, self.kind = pet, kind
        self.pattern = pattern if pattern in SHELL_KINDS else pick_shell(rnd)   # v1.54 貝殼收藏冊：這顆是哪一種花色
        self.sz = int(max(32, SIZE * 0.42))
        self.setFixedSize(self.sz, self.sz)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip({"shell": "咦？漂來一個小貝殼…點一下撿起來", "lotus": "漂來一顆蓮蓬！點一下採下來"}.get(
            kind, "大紙鶴送來一張小紙條！點一下打開"))
        self.t, self.popped, self.taken = 0, 0, False
        geo = pet.screen_geo()
        self.life = RIDE_FIND_LIFE * FPS
        if kind in ("shell", "lotus"):                        # 從離寵物比較遠的那一邊漂過來
            start_left = pet.x() + SIZE / 2 > geo.center().x()
            self.x0 = geo.left() if start_left else geo.right() - self.sz
            tx = pet.x() - self.sz - 8 if start_left else pet.x() + SIZE + 8
            self.x1 = max(geo.left(), min(int(tx if x is None else x), geo.right() - self.sz))
            self.y0 = self.y1 = geo.bottom() - self.sz + 1
        else:                                                 # 從寵物頭上飄下來，停在寵物旁邊
            side = 1 if pet.x() + SIZE + self.sz < geo.right() else -1
            tx = pet.x() + (SIZE + 4 if side > 0 else -self.sz - 4)
            self.x1 = max(geo.left(), min(int(tx if x is None else x), geo.right() - self.sz))
            self.x0 = self.x1
            self.y1 = max(geo.top(), min(pet.y() + TOP + SIZE // 3, geo.bottom() - self.sz))
            self.y0 = max(geo.top(), self.y1 - SIZE * 2)
        self.move(int(self.x0), int(self.y0))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)

    IN_FRAMES = 4 * FPS                                       # 漂過來／飄下來要幾格

    def pos_at(self, t):
        u = min(1.0, t / self.IN_FRAMES)
        e = 1 - (1 - u) ** 2
        x = self.x0 + (self.x1 - self.x0) * e
        y = self.y0 + (self.y1 - self.y0) * e
        if self.kind == "letter" and u < 1:                   # 紙條左右擺著飄下來
            x += math.sin(t * 0.18) * self.sz * 0.6 * (1 - u)
        return int(x), int(y)

    def tick(self):
        self.t += 1
        if self.popped:
            self.popped += 1
            if self.popped > 16:
                self.remove()
            else:
                self.update()
            return
        if self.t > self.life:
            self.remove()
            return
        self.move(*self.pos_at(self.t))
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        fade = min(1.0, (self.life - self.t) / (FPS * 3)) if not self.popped else max(0.0, 1 - self.popped / 16)
        p.setOpacity(max(0.0, min(1.0, fade)))
        s = self.sz / 32
        if self.kind == "shell":
            self.paint_shell(p, s)
        elif self.kind == "lotus":
            self.paint_lotus_pod(p, s)
        else:
            self.paint_letter(p, s)
        if not self.popped and (self.t // 10) % 3 == 0:       # 一閃一閃的小星光
            p.setPen(QPen(QColor(255, 236, 140), max(1.0, s)))
            x, y = self.sz * 0.8, self.sz * 0.22
            p.drawLine(QPointF(x - 3 * s, y), QPointF(x + 3 * s, y))
            p.drawLine(QPointF(x, y - 3 * s), QPointF(x, y + 3 * s))
        p.end()

    def paint_shell(self, p, s):
        """原創的粉紅扇形小貝殼，下面一道小浪；漂著的時候輕輕上下晃"""
        bob = math.sin(self.t * 0.15) * 1.5 * s
        p.save()
        p.translate(self.sz / 2, self.sz * 0.62 + bob)
        path = QPainterPath(QPointF(0, 6 * s))
        path.lineTo(QPointF(-11 * s, -2 * s))
        path.quadTo(QPointF(-9 * s, -13 * s), QPointF(0, -13 * s))
        path.quadTo(QPointF(9 * s, -13 * s), QPointF(11 * s, -2 * s))
        path.closeSubpath()
        sk = SHELL_KINDS.get(self.pattern, SHELL_KINDS["pink"])
        fill, line = QColor(*sk["fill"]), QColor(*sk["line"])
        p.setPen(QPen(line, max(1.0, s)))
        p.setBrush(fill)
        p.drawPath(path)
        p.setPen(QPen(line.lighter(125), max(1.0, 0.8 * s)))
        if self.pattern == "cream":                           # 奶油螺紋貝：一圈一圈的螺紋
            p.setBrush(Qt.NoBrush)
            for r in (3, 6, 9):
                p.drawArc(QRectF(-r * s, -4 * s - r * s, 2 * r * s, 2 * r * s), 0, 180 * 16)
        else:
            for k in (-7, -3.5, 0, 3.5, 7):                   # 扇形的條紋
                p.drawLine(QPointF(0, 5 * s), QPointF(k * s, -11 * s + abs(k) * 0.3 * s))
        if self.pattern == "pearl":                           # 珍珠白扇貝：中間一顆亮亮的小珍珠
            p.setPen(QPen(QColor(190, 190, 220), max(1.0, 0.6 * s)))
            p.setBrush(QColor(255, 255, 255))
            p.drawEllipse(QPointF(0, -4 * s), 2.6 * s, 2.6 * s)
        p.setPen(QPen(line, max(1.0, s)))
        p.setBrush(fill.lighter(106))
        p.drawRect(QRectF(-3 * s, 4 * s, 6 * s, 3 * s))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 200))
        p.drawEllipse(QPointF(-4 * s, -8 * s), 1.6 * s, 1.0 * s)
        p.restore()
        p.setPen(QPen(QColor(92, 170, 228), max(1.5, 1.6 * s)))   # 小浪
        p.setBrush(Qt.NoBrush)
        sh = (self.t // 4) % 8 * s
        for k in range(-1, 4):
            x = k * 8 * s + sh
            p.drawArc(QRectF(x, self.sz * 0.82, 8 * s, 5 * s), 0, 180 * 16)

    def paint_lotus_pod(self, p, s):
        """v1.58 原創的小蓮蓬：翠綠色的倒圓錐，上面一個一個小洞，帶一小截莖，浮在小浪上輕輕晃"""
        bob = math.sin(self.t * 0.15) * 1.5 * s
        p.save()
        p.translate(self.sz / 2, self.sz * 0.6 + bob)
        p.rotate(math.sin(self.t * 0.08) * 6)
        p.setPen(QPen(QColor(80, 140, 70), max(1.5, 2 * s)))
        p.drawLine(QPointF(0, 2 * s), QPointF(-2 * s, 9 * s))
        p.setPen(QPen(QColor(60, 110, 60), max(1.0, s)))
        p.setBrush(QColor(120, 180, 100))
        path = QPainterPath(QPointF(-11 * s, -9 * s))
        path.lineTo(QPointF(11 * s, -9 * s))
        path.quadTo(QPointF(8 * s, 3 * s), QPointF(0, 4 * s))
        path.quadTo(QPointF(-8 * s, 3 * s), QPointF(-11 * s, -9 * s))
        p.drawPath(path)
        p.setBrush(QColor(150, 206, 120))
        p.drawEllipse(QRectF(-11 * s, -12 * s, 22 * s, 6 * s))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(60, 96, 56))
        for x, y in ((-6, -9), (0, -10), (6, -9), (-3, -8), (3, -8)):
            p.drawEllipse(QPointF(x * s, y * s), 1.2 * s, 1.0 * s)
        p.restore()
        p.setPen(QPen(QColor(92, 170, 228), max(1.5, 1.6 * s)))   # 小浪
        p.setBrush(Qt.NoBrush)
        sh = (self.t // 4) % 8 * s
        for k in range(-1, 4):
            x = k * 8 * s + sh
            p.drawArc(QRectF(x, self.sz * 0.82, 8 * s, 5 * s), 0, 180 * 16)

    def paint_letter(self, p, s):
        """原創的小紙條：奶油色的紙對折成小信封的樣子，封口一顆水藍色小圓點（跟大紙鶴同一種花色）"""
        tilt = math.sin(self.t * 0.18) * 14 if self.t < self.IN_FRAMES else math.sin(self.t * 0.05) * 3
        p.save()
        p.translate(self.sz / 2, self.sz / 2)
        p.rotate(tilt)
        w, h = 22 * s, 15 * s
        p.setPen(QPen(QColor(150, 112, 108), max(1.0, s)))
        p.setBrush(QColor(250, 240, 228))
        p.drawRect(QRectF(-w / 2, -h / 2, w, h))
        p.drawLine(QPointF(-w / 2, -h / 2), QPointF(0, 1 * s))
        p.drawLine(QPointF(w / 2, -h / 2), QPointF(0, 1 * s))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(120, 180, 230))
        p.drawEllipse(QPointF(0, 1 * s), 2 * s, 2 * s)
        p.restore()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or self.popped or self.taken:
            return
        self.taken = True
        self.popped = 1
        self.pet.collect_ride_find(self.kind, pattern=self.pattern)

    def remove(self):
        self.timer.stop()
        if getattr(self.pet, "ride_find", None) is self:
            self.pet.ride_find = None
        self.close()
        self.deleteLater()


class FloatBubble(QWidget):
    """v1.57 泡泡飄過：一顆原創的大肥皂泡（彩虹色的邊、一個白色反光）從螢幕下面左右晃著慢慢飄上去。
    點一下「啵」破掉得晶石；飄出螢幕上面就不見"""
    def __init__(self, pet, x=None, rnd=None, gold=False):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.pet = pet
        self.gold = bool(gold)                                # v1.58 稀有泡泡：金色的
        self.sz = int(max(36, SIZE * 0.5))
        self.setFixedSize(self.sz, self.sz)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("金色的稀有泡泡！快點一下戳破它" if self.gold else "一顆大泡泡飄過來了！點一下戳破它")
        self.t, self.popped, self.taken = 0, 0, False
        geo = pet.screen_geo()
        r = rnd or random
        self.x0 = int(x) if x is not None else int(r.uniform(geo.left() + self.sz, max(geo.left() + self.sz + 1, geo.right() - 2 * self.sz)))
        self.y0, self.y1 = geo.bottom() - self.sz + 1, geo.top() - self.sz
        self.life = BUBBLE_RISE_SECS * FPS
        self.phase = r.uniform(0, math.tau)
        self.move(*self.pos_at(0))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)

    def pos_at(self, t):
        u = min(1.0, t / self.life)
        x = self.x0 + math.sin(t * 0.05 + self.phase) * self.sz * 0.6
        y = self.y0 + (self.y1 - self.y0) * u
        return int(x), int(y)

    def tick(self):
        self.t += 1
        if self.popped:
            self.popped += 1
            if self.popped > 12:
                self.remove()
            else:
                self.update()
            return
        if self.t >= self.life:
            self.remove()
            return
        self.move(*self.pos_at(self.t))
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c, r = self.sz / 2, self.sz * 0.42
        if self.popped:                                       # 啵！幾滴小水花往外噴
            k = self.popped / 12
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(250, 214, 110, int(230 * (1 - k))) if self.gold else QColor(190, 230, 250, int(230 * (1 - k))))
            for n in range(8):
                a = n * math.pi / 4
                p.drawEllipse(QPointF(c + math.cos(a) * r * (0.6 + k), c + math.sin(a) * r * (0.6 + k)), 2.0, 2.0)
            p.end()
            return
        wob = 1 + 0.04 * math.sin(self.t * 0.2)
        grad = QRadialGradient(QPointF(c, c), r)
        if self.gold:                                         # v1.58 金色的稀有泡泡：金黃色的泡泡＋亮晶晶
            grad.setColorAt(0.0, QColor(255, 250, 220, 40))
            grad.setColorAt(0.8, QColor(255, 220, 110, 110))
            grad.setColorAt(1.0, QColor(240, 180, 60, 190))
            p.setBrush(grad)
            p.setPen(QPen(QColor(220, 160, 40, 230), max(1.5, self.sz / 24)))
        else:
            grad.setColorAt(0.0, QColor(255, 255, 255, 10))
            grad.setColorAt(0.8, QColor(200, 230, 255, 50))
            grad.setColorAt(1.0, QColor(255, 210, 240, 120))
            p.setBrush(grad)
            hue = (self.t * 3) % 360
            p.setPen(QPen(QColor.fromHsv(hue, 120, 255, 200), max(1.5, self.sz / 28)))
        p.drawEllipse(QPointF(c, c), r * wob, r / wob)
        if self.gold and (self.t // 8) % 2 == 0:              # 一閃一閃的小星光
            p.setPen(QPen(QColor(255, 250, 200), max(1.0, self.sz / 30)))
            x, y, k = c + r * 0.45, c - r * 0.5, r * 0.18
            p.drawLine(QPointF(x - k, y), QPointF(x + k, y))
            p.drawLine(QPointF(x, y - k), QPointF(x, y + k))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 220))
        p.drawEllipse(QPointF(c - r * 0.4, c - r * 0.4), r * 0.18, r * 0.11)
        p.drawEllipse(QPointF(c - r * 0.15, c - r * 0.58), r * 0.06, r * 0.06)
        p.end()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or self.popped or self.taken:
            return
        self.taken = True
        self.popped = 1
        self.pet.pop_float_bubble(getattr(self, "day", None), gold=self.gold)

    def remove(self):
        self.timer.stop()
        if getattr(self.pet, "float_bubble", None) is self:
            self.pet.float_bubble = None
        self.close()
        self.deleteLater()


class MountCodexDialog(MovableCard):
    """坐騎圖鑑：拿到的看得到樣子和日期；還沒拿到的只有影子和？？？"""
    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        cat = pet.mount_catalog
        ms = mount_state()
        owned = ms["owned"]
        icon = mount_composite(load_mount_pixmaps(cat[0], 64)["idle"][0]) if cat else item_pm("codex", 64)
        lay = dialog_frame(self, "坐騎圖鑑<br><span style='font-size:13px; font-weight:normal;'>"
                                 f"已收服 {len([m for m in cat if m['id'] in owned])} / {len(cat)} 隻・"
                                 "每天最多會有 1 隻送上門</span>", icon, 460)
        box = QWidget()
        grid = QGridLayout(box)
        grid.setContentsMargins(0, 0, 6, 0)
        grid.setHorizontalSpacing(12)
        self.cells = []
        self.photo_btns = {}                                    # v1.53 坐騎合照：每隻收服過的坐騎一個「合照」按鈕
        for n, m in enumerate(cat):
            got = m["id"] in owned
            pm = mount_composite(load_mount_pixmaps(m, 56)["idle"][0])
            cell = QHBoxLayout()
            ic = QLabel()
            ic.setPixmap(pm if got else silhouette(pm))
            cell.addWidget(ic)
            if got:
                txt = (f"<b>{m['name']}</b>　<span style='font-size:11px;'>{MOUNT_KINDS.get(m.get('kind'), '')}</span><br>"
                       f"<span style='font-size:12px;'>{m.get('desc', '')}</span><br>"
                       f"<span style='color:#D0607A; font-size:12px;'>親密度 {love_hearts(mount_love(m['id'], ms))}</span>"
                       + (f"<span style='font-size:11px;'>　最愛吃：{'、'.join(INGREDIENTS.get(k, k) for k in m.get('food', []))}</span>"
                          if m.get("food") else "") + "<br>"
                       f"<span style='color:#8A7A5A; font-size:11px;'>{CodexDialog.date_text(owned[m['id']])}"
                       f"・出現方式：{m.get('arrival_name', '')}</span>")
            else:
                txt = "<span style='color:#9A8F7A;'>？？？</span>"
            lab = QLabel(txt)
            lab.setTextFormat(Qt.RichText)
            lab.setWordWrap(True)
            cell.addWidget(lab, 1)
            if got:
                pb = secondary(QPushButton("合照"))
                pb.setToolTip(f"把{char_name(pet.character)}騎著「{m['name']}」的樣子存成一張 PNG（只畫寵物自己，不截螢幕）")
                pb.clicked.connect(lambda _=False, mid=m["id"]: self.take_photo(mid))
                cell.addWidget(pb, 0, Qt.AlignTop)
                self.photo_btns[m["id"]] = pb
            grid.addLayout(cell, n, 0)
            self.cells.append((m["id"], got))
        if not cat:
            grid.addWidget(QLabel("還沒有坐騎的圖片…請按右鍵 → 設定 → 立即檢查更新"), 0, 0)
        lay.addWidget(FitScroll(box, 0.62), 1)
        self.stamp_labels = []
        if "steam_train" in owned or pet.stamp_total():         # v1.56 車站章冊：7 個車站章排成一排
            got_n = stamp_book_count(pet.stamp_total())
            srow = QHBoxLayout()
            head = QLabel(f"<b>車站章冊</b><br><span style='font-size:11px;'>{got_n} / {STAMP_GOAL}</span>")
            head.setTextFormat(Qt.RichText)
            srow.addWidget(head)
            for k in range(STAMP_GOAL):
                sl = QLabel()
                spm = station_stamp_pm(k + 1, 30)
                sl.setPixmap(spm if k < got_n else silhouette(spm))
                sl.setToolTip(STATION_NAMES[k] + ("（蓋過了）" if k < got_n else "（騎蒸汽小火車頭出發，每天蓋一個）"))
                srow.addWidget(sl)
                self.stamp_labels.append((STATION_NAMES[k], k < got_n))
            srow.addStretch(1)
            lay.addLayout(srow)
        bg_row = QHBoxLayout()                                  # v1.54 合照相簿：選背景
        bg_row.addWidget(QLabel("合照背景："))
        self.bg_box = QComboBox()
        for k, name in PHOTO_BGS.items():
            self.bg_box.addItem(name, k)
        self.bg_box.setToolTip("合照的時候畫在後面的原創小風景")
        bg_row.addWidget(self.bg_box, 1)
        lay.addLayout(bg_row)
        self.photo_note = QLabel("")
        self.photo_note.setWordWrap(True)
        self.photo_note.setStyleSheet("font-size: 12px; color:#8A6A3A;")
        lay.addWidget(self.photo_note)
        close = secondary(QPushButton("關閉"))
        close.clicked.connect(self.reject)
        button_row(lay, close)

    def take_photo(self, mid, bg=None):
        path = self.pet.mount_photo(mid, bg=bg or self.bg_box.currentData() or "paper")
        self.photo_note.setText(f"合照存好了：{path}" if path else "這張合照沒存成功（可能是圖片資料夾不能寫入）")
        return path


def add_mount_menu(menu, pet):
    """右鍵 → 坐騎：騎上／下來、坐騎圖鑑"""
    mm = menu.addMenu("坐騎" + (f"（騎著{pet.mount['name']}）" if pet.mount else ""))
    owned = mount_state()["owned"]
    mine = [m for m in pet.mount_catalog if m["id"] in owned]
    if not mine:
        a = QAction("還沒有坐騎（每天最多會有 1 隻送上門）", mm)
        a.setEnabled(False)
        mm.addAction(a)
    for m in mine:
        a = QAction(f"騎上「{m['name']}」（{MOUNT_KINDS.get(m.get('kind'), '')}）", mm, checkable=True)
        a.setChecked(bool(pet.mount and pet.mount["id"] == m["id"]))
        a.setEnabled(pet.hatch is None)
        a.triggered.connect(lambda _=False, mid=m["id"]: pet.ride(mid))
        mm.addAction(a)
    if pet.mount:                                               # v1.47 餵食：親密度越高跑越快
        mid = pet.mount["id"]
        left = pet.feed_left(mid)
        fd = QAction(f"餵「{pet.mount['name']}」吃東西（親密度 {love_hearts(mount_love(mid))}・今天還能餵 {left} 次）", mm)
        fd.setEnabled(left > 0 and not pet.hatch)
        fd.triggered.connect(lambda: pet.feed_mount())
        mm.addAction(fd)
        sk_name, sk_desc = pet.mount_skill()                    # v1.50 親密度滿 10 顆愛心的小技能
        n_sk = pet.mount_skill_uses()
        sk_more = "・華麗版" if n_sk >= MOUNT_SKILL_FANCY else f"・用 {n_sk}/{MOUNT_SKILL_FANCY} 次變華麗"
        sk = QAction(f"使出小技能：{sk_name}（{sk_desc}{sk_more}）" if pet.mount_skill_ready()
                     else f"小技能：{sk_name}（親密度滿 {MOUNT_LOVE_MAX} 顆愛心解鎖）", mm)
        sk.setEnabled(pet.mount_skill_ready())
        sk.triggered.connect(lambda: pet.use_mount_skill())
        mm.addAction(sk)
    if mine:
        secs, done = pet.ride_trip_info()
        tp = QAction("騎乘小旅行：今天的已經完成，明天再出發！" if done else
                     f"騎乘小旅行：今天騎了 {secs // 60} / {RIDE_TRIP_SECS // 60} 分鐘（滿了帶一個食材回來）", mm)
        tp.setEnabled(False)
        mm.addAction(tp)
    n_rep = pet.letters_to_reply()                              # v1.55 紙條回信
    if n_rep or quest_progress("letter_reply"):
        rp = QAction(f"回一封信給紙鶴（今天還有 {n_rep} 張紙條沒回）" if n_rep else "今天的紙條都回信了", mm)
        rp.setEnabled(n_rep > 0 and not pet.hatch)
        rp.triggered.connect(lambda: pet.reply_letter())
        mm.addAction(rp)
    if S["train_stamps"] and "steam_train" in owned:            # v1.55 車站章集點
        n_st = pet.stamp_total()
        sa = QAction(f"車站章：{(n_st - 1) % STAMP_GOAL + 1 if n_st else 0} / {STAMP_GOAL}"
                     + ("（今天蓋過了）" if pet.adv.get("stamp_day") == datetime.date.today().isoformat() else "（騎小火車頭出發就蓋一個）"), mm)
        sa.setEnabled(False)
        mm.addAction(sa)
    off = QAction("下來走路", mm)
    off.setEnabled(pet.mount is not None)
    off.triggered.connect(lambda: pet.dismount())
    mm.addAction(off)
    mm.addSeparator()
    cx = QAction(f"坐騎圖鑑（{len(mine)} / {len(pet.mount_catalog)}）", mm)
    cx.triggered.connect(lambda: show_dialog(MountCodexDialog(pet)))
    mm.addAction(cx)
    if pet.mount_arrival is not None:
        hint = QAction(f"有一隻「{pet.mount_arrival.m['name']}」在桌面上等你收服！", mm)
        hint.setEnabled(False)
        mm.addAction(hint)
    return mm


class Pet(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(SIZE, SIZE + TOP)

        self.chars = {}
        for c in CHARACTERS:
            v, m = load_variants(c)
            if v and (SPRITE_DIR / c).is_dir():
                self.chars[c] = (v, m)
        if not self.chars:                                 # 舊版圖片結構
            self.chars["gecko"] = load_variants()
        want = S.get("character", "gecko")
        self.character = want if want in self.chars else next(iter(self.chars))
        self.variants, self.meta = self.chars[self.character]
        self.eggs = load_egg()
        self.acc_items = load_accessories()
        # 坐騎：圖鑑資料、正在騎的那隻、桌面上等你收服的那隻
        self.mount_catalog = load_mount_catalog()
        self.mount, self.mount_pms, self.mount_arrival = None, {}, None
        _nap = load_json(STATE_FILE, {}).get("nap_alarm")
        self.nap_end = _nap if isinstance(_nap, (int, float)) and _nap > time.time() else None
        if S["mounts_enabled"]:
            _riding = mount_state()["riding"]
            if _riding:
                self.ride(_riding, quiet=True)
        self.gift = None
        self.capsule = None
        # 摸頭互動
        self.setMouseTracking(True)
        self.rub = {"last_x": None, "dir": 0, "flips": [], "cool": 0.0}
        self.hearts = []
        self.fan = None                                    # 獲得寶物的演出
        self.gliding, self.glide_ok, self.dust = False, False, 0   # 滑翔翼
        # 冒險第二彈：愛心、體力、暈眩、發抖、倒轉時間、光芽、營火
        self.adv = adv_state()
        self.stamina, self.stam_show = 1.0, 0
        self.fall_from = 0
        self.dizzy, self.hud_t, self.shiver = 0, 0, 0
        self.last_hurt = None
        self.regen_acc, self.cold_said = 0.0, 0.0
        self.trail, self.rewind, self.rewind_t = [], None, 0
        self.seed, self.campfire = None, None
        # 冒險第三彈：天氣反應、釣魚池塘、每週大寶箱
        self.sky = load_json(STATE_FILE, {}).get("last_sky", "")
        self.cower, self.flash, self.thunder_said, self.next_thunder = 0, 0, 0.0, 0.0
        self.pond, self.big_chest = None, None
        # 冒險第四彈：算命石、羈絆愛心、落地翻滾
        self.fortune, self.bond_t, self.roll = None, 0, 0
        self.game = None                                   # 冒險第五彈：小遊戲進行中時是 dict
        # 生活陪伴：護眼、久坐、日出日落
        self.eye_since = self.sit_since = time.time()
        self.sit_nag, self.eye_rest = 0, 0
        self.sun_times = load_json(STATE_FILE, {}).get("last_sun") or None
        # 節日、筆電電量、網路斷線
        self.holiday_item, self.fireworks = None, 0
        self.big_fireworks = False                      # v1.52 冒險者大升級的大煙火
        self.ride_find = None                           # v1.53 海邊尋寶的小貝殼、紙鶴信差的小紙條
        self.float_bubble = None                        # v1.57 泡泡飄過
        self.streak_cache = (0.0, 0)                    # v1.57 專注連續天數（每 30 秒重算一次，不要每格都讀存檔）
        self.confetti_until = 0.0                       # v1.53 倒數日當天的彩帶
        self.skill_t0 = 0.0                                       # v1.50 坐騎小技能開始的時間
        self.battery, self.batt_warned = None, 0
        self.offline, self.net_bad = False, 0
        self.refresh_holiday()
        self.umbrella_until = 0.0
        self.hand_mine = ""                                # 下雨時自己換過手上東西的角色（雨停了就清掉）
        self.munch = None                                   # 正在吃點心或料理（吃東西動畫）
        self.gaze_cache = {}                                # 眼睛往左／右看的圖（用到才做）
        self.away_since = None                              # 人離開電腦的時間（只放記憶體）
        self.climb = None                                   # 小咪正在爬窗簾
        self.climb_next = 0.0
        _now = time.time()
        self.next_forage = _now + float(S["forage_minutes"]) * 60 * random.uniform(0.5, 1.0)
        self.next_seed = _now + float(S["seed_minutes"]) * 60 * random.uniform(0.4, 1.0)
        self.hatch = None                                  # 孵蛋換場動畫進行中時是 dict
        self.state = "idle"
        self.state_left = FPS * 2
        self.state_t = 0                                   # 目前動作播了幾格（專屬動作用）
        self.direction = 1
        self.frame = 0
        self.vy = 0.0
        self.idle_time = 0
        self.press_pos = None
        self.drag_offset = None

        self.acc_mode = S["accessory_mode"] if S["accessory_mode"] in ACCESSORY_NAMES else "auto"
        self.device_name = ""
        self.accessory = "base" if self.acc_mode == "auto" else self.acc_mode
        self.on_status_changed = None

        # 衣服（依溫度）與寶箱
        self.outfit_mode = S["outfit_mode"] if S["outfit_mode"] in OUTFIT_NAMES else "auto"
        self.temperature = load_json(STATE_FILE, {}).get("last_temperature")
        self.outfit = "none"
        self.refresh_outfit(react=False)
        self.chest = None
        self.us_chest = None
        self.house = house_fund.HouseFund(HOUSE_DIR, house_cfg)   # 寵物買房基金（模擬股票交易遊戲）
        self.house_worker = HouseWorker(self.house, self)
        self.house_worker.events.connect(self.on_house_events)
        self.quote_worker = QuoteWorker(self.house, self)          # 資產總覽的即時股價
        self.house_us = house_us.UsFund(HOUSE_DIR / "us", us_cfg)  # 美股支線：另一份錢、另一個存檔
        self.us_worker = HouseWorker(self.house_us, self, "us_house_enabled")
        self.us_worker.events.connect(self.on_us_events)
        self.us_quotes = QuoteWorker(self.house_us, self)
        self.phone = phone_push.Phone(PHONE_FILE)                 # 手機通知（買賣時用 Bark 傳到 iPhone）
        self.phone_worker = PhoneWorker(self.phone, lambda: self.house.view, self,
                                        lambda: self.house_us.view if S["us_house_enabled"] else None)
        self.phone_worker.done.connect(self.on_phone_done)
        self.house_q, self.house_ui, self.house_fx = [], False, None

        geo = self.screen_geo()
        self.move(geo.center().x() - SIZE // 2, self.ground_y())

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)

        if QMediaDevices is not None:
            self.media = QMediaDevices(self)
            self.media.audioOutputsChanged.connect(self.check_audio)
            self.audio_timer = QTimer(self)
            self.audio_timer.timeout.connect(self.check_audio)
            self.audio_timer.start(2000)
        self.check_audio(first=True)

        # 番茄鐘（重新啟動或自動更新後會接著倒數）
        self.focus = None
        self.focus_last_minutes = S["focus_minutes"]
        self.badge = FocusBadge(self)
        self.bubble = SpeechBubble(self)           # 頭上的對話泡泡
        self.notify = None                         # 系統匣通知，main() 會設定
        now = time.time()
        self.next_chat = now + 5 * 60
        self.next_water = now + float(S["water_minutes"]) * 60
        self.cpu_meter = CpuMeter()
        self.cpu = None
        self.cpu_hist = []
        self.busy = False
        self.busy_said = 0.0
        self.music = None                          # Spotify：None 沒開／{"playing", "artist", "title"}
        self.last_song = None
        # 音樂第二彈：睡前音樂計時、耳朵休息、這輪專注聽過的歌（只放記憶體，不存檔）
        end = load_json(STATE_FILE, {}).get("sleep_timer")
        self.sleep_end = end if isinstance(end, (int, float)) and end > time.time() else None
        self.sleep_warned = False
        self.music_since = self.music_gap_at = None
        self.focus_songs = []
        self.spotify = SpotifyAPI(self)            # Spotify 帳號連結（Premium）
        self.spotify.result.connect(self.on_spotify_result)
        self.spotify.linked.connect(self.on_spotify_linked)
        self.api_music, self.api_music_at, self.api_poll_at = None, 0.0, 0.0
        self.pending_play = ""
        self.yt = YouTubeWatcher(self)              # YouTube 新影片通知
        self.yt.feeds.connect(self.on_yt_feeds)
        self.yt_queue, self.yt_recent = [], []
        self.yt_week = {}                    # 這週看到的新影片（只在記憶體裡，關掉程式就忘記）
        self.fs_hidden = False                     # 全螢幕時自動躲起來
        self.ytapi = YouTubeAPI(self)              # YouTube 帳號連結
        self.ytapi.result.connect(self.on_ytapi_result)
        self.ytapi.linked.connect(self.on_ytapi_linked)
        self.yt_subs, self.yt_subs_synced, self.yt_rotate = [], False, 0
        self.notes = []                            # 跟著音樂飄的音符
        saved = load_json(STATE_FILE, {}).get("focus")
        if saved and saved.get("end", 0) > time.time() and saved.get("mode") in ("focus", "break"):
            self.focus = saved
            self.focus_last_minutes = saved.get("minutes", S["focus_minutes"])

    # ---------- 配件 ----------
    def check_audio(self, first=False):
        name = current_audio_device()
        if name != self.device_name:
            self.device_name = name
            print(f"[音訊裝置] {name or '(偵測不到)'}  →  {ACCESSORY_NAMES[classify_device(name)]}")
            if self.on_status_changed:
                self.on_status_changed()
        if self.acc_mode == "auto":
            self.set_accessory(classify_device(name), react=not first)

    def set_accessory(self, acc, react=True):
        if acc == self.accessory:
            return
        self.accessory = acc
        if react and self.state not in ("drag", "fall"):
            self.set_state("happy", 1.2)
        if self.on_status_changed:
            self.on_status_changed()
        self.update()

    def set_acc_mode(self, mode):
        self.acc_mode = mode
        self.set_accessory(classify_device(self.device_name) if mode == "auto" else mode)
        if self.on_status_changed:
            self.on_status_changed()

    def status_text(self):
        temp = f"{self.temperature:.1f}°C" if self.temperature is not None else "(還沒取得)"
        return (f"{char_name(self.character)}（桌面寵物 v{VERSION}）\n音訊裝置：{self.device_name or '(偵測不到)'}\n"
                f"配件：{ACCESSORY_NAMES[self.accessory]}（{ACCESSORY_NAMES[self.acc_mode]}）\n"
                f"{S['weather_city']}氣溫：{temp}{'（' + SKY_NAMES[self.sky] + '）' if self.sky in SKY_NAMES else ''} → {OUTFIT_NAMES[self.outfit]}\n"
                f"羈絆 Lv.{bond_info(self.affection())[0]}（親密度 ♥ {self.affection()}）"
                + (f"\n愛心 {hearts_text(self.adv)}" if S["hearts_enabled"] and adventure() else "")
                + (f"\n日出 {self.sun_times['rise']}・日落 {self.sun_times['set']}" if S["sun_react"] and self.sun_times else "")
                + (f"\n今天降雨機率 {self.rain_chance()}%" if self.rain_chance() is not None else "")
                + (f"\n心情 {mood_label(self.mood()['mood'])}（{int(self.mood()['mood'])}）・飽足度 {int(self.mood()['full'])}%"
                   if S["mood_enabled"] else "")
                + (f"\n筆電電量 {self.battery[0]}%{'（充電中）' if self.battery[1] else ''}" if self.battery else "")
                + ("\n網路：斷線中" if self.offline else "")
                + (f"\n♪ {self.music['title']} — {self.music['artist']}" if self.music_playing() else ""))

    # ---------- 切換角色（孵蛋動畫）----------
    def switch_character(self, char):
        if char == self.character or char not in self.chars or self.hatch:
            return
        if self.game is not None:                       # 正在玩小遊戲：先結算再換角色
            self.stop_game()
        self.munch = None
        self.climb = None
        self.dismount()                                         # 換角色：先從坐騎上下來
        self.gaze_cache.clear()
        kind = self.pick_transition()
        self.last_transition = kind
        rnd = random.Random()
        self.hatch = {"t": 0, "to": char, "kind": kind, "from": self.character,
                      "noise": [[rnd.random() for _ in range(16)] for _ in range(22)]}
        self.state = "idle"
        self.drag_offset = None
        self.bubble.hide()

    def pick_transition(self):
        """設定指定的換場動畫；random 就隨機挑一個，而且不會跟上一次一樣"""
        kinds = [k for k in TRANSITIONS if k != "egg" or self.eggs]
        mode = S.get("transition_mode", "random")
        if mode in kinds:
            return mode
        choices = [k for k in kinds if k != getattr(self, "last_transition", None)] or kinds
        return random.choice(choices)

    def finish_switch(self, char):
        self.character = char
        self.variants, self.meta = self.chars[char]
        save_setting("character", char)
        if self.on_status_changed:
            self.on_status_changed()

    # ---------- 番茄鐘專注模式 ----------
    def save_focus(self):
        st = load_json(STATE_FILE, {})
        if self.focus and self.focus.get("mode") in ("focus", "break"):
            st["focus"] = self.focus
        else:
            st.pop("focus", None)
        save_json(STATE_FILE, st)

    def start_focus(self, minutes=None):
        minutes = float(minutes or S["focus_minutes"])
        self.focus_last_minutes = minutes
        self.focus = {"mode": "focus", "minutes": minutes, "end": time.time() + minutes * 60}
        self.focus_songs = []
        self.save_focus()
        self.set_state("happy", 1.2)
        self.update_focus()
        self.open_focus_playlist(auto=True)
        self.play_tune("focus", quiet=True)            # 戴著角笛：吹一段出發小曲

    def stop_focus(self):
        self.focus = None
        self.save_focus()
        self.badge.hide()

    def say(self, title, msg):
        if self.notify:
            self.notify(title, msg)

    def update_focus(self):
        f = self.focus
        if not f:
            if self.badge.isVisible():
                self.badge.hide()
            return
        now = time.time()
        left = f["end"] - now
        if f["mode"] == "focus":
            # ---- 監督 1：離開座位（太久沒動滑鼠鍵盤 → 暫停倒數）----
            limit = float(S["focus_idle_minutes"]) * 60
            idle = idle_seconds() if limit > 0 else 0.0
            if f.get("away_since"):
                if idle < 5:                                   # 回來了
                    f["end"] += now - f.pop("away_since")
                    self.save_focus()
                    self.set_state("happy", 1.2)
                    left = f["end"] - now
                else:
                    self.badge.set(f"暫停中：你還在嗎？ {mmss(left)}", QColor(150, 150, 165))
                    self.place_badge()
                    return
            elif limit > 0 and idle >= limit:
                f["away_since"] = now - idle                    # 從最後一次操作開始暫停
                f["away"] = f.get("away", 0) + 1
                self.save_focus()
                self.say(f"{char_name(self.character)}：你還在嗎？",
                         "專注時好一陣子沒看到你動了，倒數先暫停，回來動一下滑鼠就會繼續。")
                self.update_focus()
                return
            if left <= 0:
                self.finish_focus_round()
                return
            # ---- 監督 2：分心網站／程式（預設關閉）----
            if S["focus_watch_apps"] and is_distracting(foreground_title()):
                if not f.get("distracted"):
                    f["distracted"] = True
                    f["distract"] = f.get("distract", 0) + 1
                    self.save_focus()
                    self.say(f"{char_name(self.character)}：抓到了！", "專注中喔～先把這個視窗關掉，回來工作吧！")
                self.badge.set(f"分心了！回來專注 {mmss(left)}", QColor(214, 70, 80))
            else:
                f["distracted"] = False
                self.badge.set(f"專注中 {mmss(left)}", QColor(240, 128, 36))
        elif f["mode"] == "break":
            if left <= 0:
                self.focus = {"mode": "done", "end": time.time() + 10 * 60}
                self.save_focus()
                self.set_state("happy", 1.5)
                self.say(f"{char_name(self.character)}：休息結束", "點我頭上的牌子，再專注一輪吧！")
                self.update_focus()
                return
            self.badge.set(f"休息一下 {mmss(left)}", QColor(64, 170, 140))
        else:                                                    # done：等使用者點牌子
            if left <= 0:
                self.stop_focus()
                return
            self.badge.set("再來一輪？點我", QColor(110, 130, 220), clickable=True)
        self.place_badge()

    def place_badge(self):
        if not self.hatch and not self.fs_hidden:
            self.badge.follow()
            if not self.badge.isVisible():
                self.badge.show()
        else:
            self.badge.hide()

    def finish_focus_round(self):
        if S["spotify_enabled"] and S["spotify_pause_on_break"] and self.music_playing():
            media_key("playpause")                               # 休息時間把音樂暫停
            self.music = dict(self.music, playing=False)
        minutes = self.focus.get("minutes", S["focus_minutes"])
        away, distract = self.focus.get("away", 0), self.focus.get("distract", 0)
        st = load_json(STATE_FILE, {})
        day = datetime.date.today().isoformat()
        stats = st.setdefault("focus_stats", {}).setdefault(day, {"rounds": 0, "minutes": 0})
        stats["rounds"] += 1
        stats["minutes"] += round(minutes)
        stats["away"] = stats.get("away", 0) + away
        stats["distract"] = stats.get("distract", 0) + distract
        for old in sorted(st["focus_stats"])[:-60]:              # 只留最近 60 天
            st["focus_stats"].pop(old, None)
        save_json(STATE_FILE, st)
        brk = float(S["break_minutes"])
        self.focus = {"mode": "break", "minutes": minutes, "end": time.time() + brk * 60}
        self.save_focus()
        self.set_state("happy", 2.5)
        self.play_tune("break", quiet=True)            # 戴著角笛：吹一段休息小曲
        streak_txt = ""
        self.streak_cache = (0.0, 0)
        if S["focus_streak"] and stats["rounds"] == 1:                # v1.57 今天第一輪：說連續專注第幾天
            n = focus_streak(st)
            if n >= FOCUS_STREAK_MIN:
                streak_txt = f"\n連續專注第 {n} 天了！頭上的小火焰又多一天～"
        self.say(f"{char_name(self.character)}：專注完成！",
                 f"今天第 {stats['rounds']} 輪，共 {stats['minutes']} 分鐘。起來動一動，休息 {round(brk)} 分鐘吧！{streak_txt}")
        if S["focus_gift"] and S["gift_enabled"] and self.locked_items():
            self.check_gift(force=True)                          # 專注獎勵：掉一個禮物
        if S["focus_self_review"]:
            keep_open(FocusReviewDialog(self, minutes, away, distract))
        if self.focus_songs:                                     # 這輪陪你的歌（只說出來，不存檔）
            songs = list(dict.fromkeys(self.focus_songs))
            more = f" 等 {len(songs)} 首" if len(songs) > 3 else ""
            self.speak(f"這輪陪你專注的歌：{'、'.join(f'「{t}」' for t in songs[:3])}{more} ♪", 8)
            self.focus_songs = []
        self.update_focus()
        self.check_quests()

    # ---------- 摸頭互動 ----------
    AFFECTION_MILESTONES = (10, 30, 60, 100, 200, 300, 500, 1000)

    def affection(self, char=None):
        return load_json(STATE_FILE, {}).get("affection", {}).get(char or self.character, 0)

    def handle_rub(self, x, y, now=None):
        """滑鼠在頭上左右來回移動（不用按鍵）＝ 摸頭"""
        if not S["petting_enabled"] or self.hatch or self.state in ("drag", "fall"):
            return
        now = time.monotonic() if now is None else now
        y -= TOP                                   # 換成角色本身的座標
        on_head = 0 <= y < SIZE * 0.5
        self.setCursor(Qt.OpenHandCursor if on_head else Qt.ArrowCursor)
        r = self.rub
        if not on_head:
            r["last_x"], r["dir"] = None, 0
            return
        if r["last_x"] is None:
            r["last_x"] = x
            return
        dx = x - r["last_x"]
        if abs(dx) < 3:
            return
        r["last_x"] = x
        d_ = 1 if dx > 0 else -1
        if r["dir"] and d_ != r["dir"]:
            r["flips"].append(now)
        r["dir"] = d_
        r["flips"] = [t for t in r["flips"] if now - t < 1.6]
        if len(r["flips"]) >= 4 and now >= r["cool"]:
            r["flips"].clear()
            r["cool"] = now + 1.0
            self.petted()

    def petted(self):
        self.idle_time = 0
        if self.state == "faint":                                # 摸摸頭就醒過來了
            self.revive()
        elif self.state != "sleep" or not self.meta.get("sleep_is_spin"):
            self.set_state("happy", 1.4)
        for k in range(3):
            side = -1 if k % 2 == 0 else 1                       # 從頭的兩側冒出來
            self.hearts.append({"x": side * random.uniform(0.22, 0.32), "y": 0.0, "age": -k * 7,
                                "drift": side * random.uniform(0.0, 0.002)})
        st = load_json(STATE_FILE, {})
        aff = st.setdefault("affection", {})
        aff[self.character] = aff.get(self.character, 0) + 1
        n = aff[self.character]
        save_json(STATE_FILE, st)
        bump_daily("pet")
        self.change_mood(2)
        self.bond_t = int(2.5 * FPS)                          # 頭上出現一排羈絆愛心
        if n % (BOND_PER_HEART * BOND_HEARTS) == 0:
            lv = bond_info(n)[0]
            self.fanfare(heart_row_pixmap([(2, bond_color(lv))], 8), f"羈絆升到 Lv.{lv}！\n愛心換成新的顏色了")
        self.check_quests()
        if n in self.AFFECTION_MILESTONES:
            self.say(f"{char_name(self.character)}更喜歡你了！", f"親密度達到 {n}，送你一個禮物～")
            if S["gift_enabled"] and self.locked_items():
                self.check_gift(force=True)
        if self.on_status_changed:
            self.on_status_changed()

    def leaveEvent(self, e):
        self.rub["last_x"], self.rub["dir"] = None, 0
        self.setCursor(Qt.ArrowCursor)
        super().leaveEvent(e)

    def paint_hearts(self, p):
        if not self.hearts:
            return
        px = max(1.0, SIZE / 64 * 1.5)                 # 一格像素的大小
        pattern = ["01100110", "11111111", "11111111", "01111110", "00111100", "00011000"]
        anchors = self.meta.get("anchors", {})
        head = next(iter(anchors.values()), {}).get("head", [32, 9]) if anchors else [32, 9]
        hx, hy = SIZE * head[0] / 64, SIZE * head[1] / 64
        p.save()
        p.setPen(Qt.NoPen)
        for h in self.hearts:
            if h["age"] < 0:
                continue
            a = max(0.0, 1 - h["age"] / 45)
            p.setOpacity(a)
            cx = min(SIZE - 8 * px, max(0.0, hx + h["x"] * SIZE - 4 * px))
            cy = max(0.0, hy + 0.14 * SIZE - h["y"] * SIZE - 6 * px)
            for r_, row in enumerate(pattern):
                for c_, ch in enumerate(row):
                    if ch == "1":
                        hl = (r_ == 1 and c_ in (1, 2))
                        p.setBrush(QColor(255, 210, 225) if hl else QColor(240, 90, 130))
                        p.drawRect(QRectF(cx + c_ * px, cy + r_ * px, px, px))
        p.restore()

    def update_hearts(self):
        for h in self.hearts:
            h["age"] += 1
            if h["age"] > 0:
                h["y"] += 0.004
                h["x"] += h["drift"]
        self.hearts = [h for h in self.hearts if h["age"] < 45]

    # ---------- 背包與配件 ----------
    def inventory(self):
        inv = load_json(STATE_FILE, {}).get("inventory", [])
        return [i for i in inv if i in self.acc_items]

    def equipped(self, char=None, st=None):
        """背包裡自己選的（實際戴在身上的看 worn）"""
        eq = (load_json(STATE_FILE, {}) if st is None else st).get("equipped", {}).get(char or self.character, {})
        return {slot: aid for slot, aid in eq.items() if aid in self.acc_items}

    def equip(self, aid):
        if aid not in self.acc_items:
            return
        st = load_json(STATE_FILE, {})
        eq = st.setdefault("equipped", {}).setdefault(self.character, {})
        eq[self.acc_items[aid]["slot"]] = aid
        off = st.get("auto_off", {}).get(self.character, [])
        if aid in off:                                    # 以前脫掉的，現在自己戴回來 → 以後可以再自動戴
            off.remove(aid)
        save_json(STATE_FILE, st)
        self.hand_changed(self.acc_items[aid]["slot"])
        self.set_state("happy", 1.2)
        self.update()
        bump_daily("dress")
        self.check_quests()

    def unequip(self, slot):
        """脫下來。這個位置本來會自動戴的（大太陽的探險帽、聖誕帽、紅包）也一起收起來，不然脫掉馬上又自己戴回去"""
        st = load_json(STATE_FILE, {})
        st.setdefault("equipped", {}).setdefault(self.character, {}).pop(slot, None)
        save_json(STATE_FILE, st)
        self.hand_changed(slot)
        off = st.setdefault("auto_off", {}).setdefault(self.character, [])
        away = []
        for _ in range(3):                                # 聖誕週又是大太陽：聖誕帽脫掉還有探險帽
            aid = self.worn().get(slot)
            if not aid:
                break
            off.append(aid)
            away.append(aid)
            save_json(STATE_FILE, st)
        if away:
            mine = set(self.inventory())
            self.speak("好，以後不會自己戴上" + "、".join(f"「{self.acc_items[a]['name']}」" for a in away)
                       + ("\n（想戴的話，在背包按一下就好）" if mine.issuperset(away) else ""), 6)
        self.update()

    def hand_changed(self, slot):
        """下雨的時候自己換了手上的東西 → 這場雨就不要再換成芋頭葉雨傘"""
        if slot == "hand":
            self.umbrella_until = 0.0
            if self.sky in ("rain", "storm"):
                self.hand_mine = self.character

    def locked_items(self):
        """還沒拿到、可以從禮物盒或商店拿到的配件（合成台做的配件不算）"""
        inv = set(self.inventory())
        return [a for a in self.acc_items if a not in inv and not self.acc_items[a].get("craft")
                and not self.acc_items[a].get("shop") and not self.acc_items[a].get("event")]

    def next_gift_text(self):
        if not S["gift_enabled"] or not self.locked_items():
            return ""
        if self.gift is not None:
            return "有一個禮物還沒打開喔！"
        left = load_json(STATE_FILE, {}).get("next_gift_at", 0) - time.time()
        return f"下一個禮物大約 {max(1, int(left // 60) + 1)} 分鐘後掉下來"

    def check_gift(self, force=False):
        if not S["gift_enabled"] or self.gift is not None or self.hatch:
            return
        st = load_json(STATE_FILE, {})
        now = time.time()
        pending = st.get("pending_gift")
        if pending in self.acc_items and pending not in self.inventory():
            item = pending
        else:
            locked = self.locked_items()
            if not locked:
                return
            if "next_gift_at" not in st:
                first = not st.get("inventory")
                st["next_gift_at"] = now + (60 if first else float(S["gift_interval_minutes"]) * 60)
                save_json(STATE_FILE, st)
            if now < st["next_gift_at"] and not force:
                return
            item = locked[0] if not st.get("inventory") else random.choice(locked)
            st["pending_gift"] = item
            save_json(STATE_FILE, st)
        self.gift = GiftBox(self, item)
        self.gift.show()

    def collect_gift(self, aid):
        st = load_json(STATE_FILE, {})
        inv = st.setdefault("inventory", [])
        if aid not in inv:
            inv.append(aid)
        if st.get("pending_gift") == aid:
            st.pop("pending_gift", None)
            st["next_gift_at"] = time.time() + float(S["gift_interval_minutes"]) * 60
        save_json(STATE_FILE, st)
        self.codex_add(f"acc:{aid}")

    # ---------- 日語單字 ----------
    def check_jlpt(self, force=False):
        if not S["jlpt_enabled"]:
            return
        today = datetime.date.today()
        st = load_json(STATE_FILE, {})
        app = QApplication.instance()
        # 上週的考卷還沒出過（例如週日沒開電腦）→ 先補上週的
        last_week_day = today - datetime.timedelta(days=today.weekday() + 7 - int(S["jlpt_quiz_weekday"]))
        lw_id = last_week_day.strftime("%G-W%V")
        if (last_week_day >= jlpt_start_date() and st.get("jlpt_quiz_week") != lw_id
                and today.weekday() != int(S["jlpt_quiz_weekday"]) and words_for_week(last_week_day)):
            st["jlpt_quiz_week"] = lw_id
            save_json(STATE_FILE, st)
            keep_open(WeeklyReviewDialog(self, words_for_week(last_week_day), "上週單字複習（補考）"))
            return
        now = datetime.datetime.now()
        due = now.hour * 60 + now.minute >= hhmm(S["jlpt_drop_time"], 9 * 60)
        if ((force or (S["jlpt_daily_popup"] and due)) and st.get("jlpt_shown") != today.isoformat()
                and self.capsule is None and not self.hatch):
            self.capsule = WordCapsule(self)              # 一天一顆；還沒打開就重開電腦會再掉一次
            self.capsule.show()

    def show_week_review(self, mark=False):
        today = datetime.date.today()
        if mark:
            st = load_json(STATE_FILE, {})
            st["jlpt_quiz_week"] = today.strftime("%G-W%V")
            save_json(STATE_FILE, st)
        keep_open(WeeklyReviewDialog(self, words_for_week(today)))

    # ---------- 衣服 ----------
    def refresh_outfit(self, react=True):
        if self.outfit_mode == "auto":
            new = outfit_for_temp(self.temperature) if S["weather_outfit"] else "none"
        else:
            new = self.outfit_mode
        if new != self.outfit:
            self.outfit = new
            if react and self.state not in ("drag", "fall"):
                self.set_state("happy", 1.2)
            if self.on_status_changed:
                self.on_status_changed()
            self.update()

    def on_weather(self, temp):
        self.temperature = temp
        st = load_json(STATE_FILE, {})
        st["last_temperature"] = temp
        save_json(STATE_FILE, st)
        self.refresh_outfit()
        if self.on_status_changed:
            self.on_status_changed()

    def set_outfit_mode(self, mode):
        self.outfit_mode = mode
        save_setting("outfit_mode", mode)
        self.refresh_outfit()
        bump_daily("dress")
        self.check_quests()

    # ---------- 寶箱 ----------
    def on_stocks(self, data, force=False):
        if not S["stock_chest"] and not force:
            return
        opened = load_json(STATE_FILE, {}).get("chest_opened_date") or ""
        today = datetime.datetime.now(TW_TZ).strftime("%Y%m%d")
        if (force or (data["date"] == today and data["date"] > opened)) and self.chest is None:
            self.chest = Chest(self, data)
            self.chest.show()

    def on_us_stocks(self, data, force=False, utc_now=None):
        """美股收盤寶箱：最新一個已收盤的交易日、還沒打開過才掉"""
        if not S["us_stock_chest"] and not force:
            return False
        opened = load_json(STATE_FILE, {}).get("us_chest_opened_date") or ""
        latest = data["date"] >= us_expected_session(utc_now) or force
        if latest and (force or data["date"] > opened) and self.us_chest is None:
            self.us_chest = Chest(self, dict(data, market="us"))
            self.us_chest.show()
            self.us_react(data)
            return True
        return False

    def us_react(self, data):
        """美股寶箱進階：大漲大跌特別反應＋台積電開盤換算（只顯示資料，不是投資建議）"""
        lines = []
        big = us_big_moves(data)
        if big:
            up = [x for x in big if x["pct"] > 0]
            down = [x for x in big if x["pct"] < 0]
            names = lambda xs: "、".join(f"{x['name']} {x['pct']:+.1f}%" for x in xs)
            if up:
                lines.append(f"哇！{names(up)}，昨晚大漲！")
                self.set_state("happy", 2.5)
            if down:
                lines.append(f"昨晚{names(down)}，跌比較多…別太擔心，喝口水深呼吸 🍵")
                if not up and self.action("think"):
                    self.do_action("think")
        if S["us_open_hint"]:
            hint = tsmc_open_hint(data)
            if hint:
                lines.append(hint)
        if lines:
            self.speak("\n".join(lines) + "\n（美股寶箱在旁邊，點一下打開）", 18)
        return lines

    # ---------- 寵物買房基金（模擬股票交易遊戲）----------
    def on_house_events(self, events):
        """11:00 紙飛機送來選股卡、10:00 撥算盤結算、週末復盤報告；電腦沒開時補做的交易合成一張卡"""
        trade = ("buy", "rest", "sell", "hold")
        est = [e for e in events if e["type"] in trade and not e.get("live")]
        if est:
            self.house_push(lambda evs=est: self.house_card(CatchupCard(self, evs)))
        live = [e for e in events if e["type"] in trade and e.get("live")]
        quiet = [e for e in live if e["type"] == "hold"] or [e for e in live if e["type"] == "rest"]
        if quiet and not any(e["type"] == "buy" for e in live):
            self.house_bubble(quiet)                       # 續抱、休息：小泡泡說一聲，點了才打開卡片（剛買了股票就只看卡片）
        for e in events:
            t = e["type"]
            if t in trade and not e.get("live"):
                continue
            if t == "sell":
                self.house_push(lambda e=e: self.house_settle(e))
            elif t == "buy":
                self.house_push(lambda e=e: self.house_plane(e))
            elif t == "strategy":
                self.house_push(lambda e=e: self.house_card(StrategyCard(self, e)))
            elif t == "model":
                self.house_push(lambda e=e: self.house_card(ModelCard(self, e)))
            elif t == "report":
                self.house_push(lambda e=e: self.house_report(e))
            elif t == "closed":
                self.speak("今天股市休市，買房基金也休息一天～", 8)
            elif t == "upgrade":
                self.speak("買房基金換新模型了：這次連後來下市的公司也學過，不會只看活到今天的公司。錢和手上的股票都留著\n點我看", 20,
                           on_click=lambda: show_dialog(ModelDialog(self)))
            elif t == "restart":
                self.speak(("買房基金換成新玩法（寵物自己決定什麼時候賣），進度歸零，從 1,000 元重新開始！"
                            if e.get("why") == "upgrade" else "買房基金歸零了，從 1,000 元重新開始蓋房子！") + "\n點我看",
                           15, on_click=lambda: show_dialog(HouseDialog(self)))

        self.phone_worker.tick()                                   # 有買賣的話馬上傳到手機（沒打開就什麼都不做）

    def on_us_events(self, events):
        """美股支線：買賣跳卡片；大盤保險、股息、蓋到下一階段、小報告都用小泡泡說一聲"""
        cards = [e for e in events if e["type"] == "trade"]
        if len(cards) > 3:                                         # 電腦關很久，補做了很多次：看最後一次就好
            cards = cards[-1:]
        for e in cards:
            self.house_push(lambda e=e: self.us_card(e))
        text, page = [], None
        for e in events:
            t = e["type"]
            if t == "open":
                when = us_next(self)
                text.append({"stocks": "美股支線改成只買個股了，不買 ETF！從 1,000 美元重新開始",
                             "broken": "美股支線的存檔壞掉了，收起來從 1,000 美元重新開始"}.get(e.get("why"), "買房基金多了美股支線！從 1,000 美元開始，只買個股，跟台股分開算")
                            + (f"\n第一次看：{when}" if when and not cards and not any(x["type"] == "guard" and x["live"] for x in events) else ""))
            elif t == "guard" and e["live"]:
                names = "、".join(f"{c} {house_us.name_of(c)}" for c in e["wish"])
                text.append(f"美股大盤轉弱，美股支線先不買新的（{house_us.guard_text(e['guard'])}）\n每個交易日會再看一次，現在最看好的是 {names}")
            elif t == "dividend":
                text.append(f"美股支線領到股息 {house_us.usd(e['net'])}（已經扣 30% 稅）")
            elif t == "stage":
                text.append(f"🏠 美股支線的房子蓋到「{house_fund.STAGES[e['stage']][1]}」了！")
            elif t == "goal":
                text.append("🎉 美股支線存到 10 萬美元了！寵物搬進新家！")
            elif t == "broke":
                text.append(f"美股支線剩不到 {house_us.BROKE_BELOW} 美元，算賠光了…第 {e['round']} 輪從 1,000 美元重新開始")
            elif t == "report":
                text.append("美股支線這週的小報告好了")
                page = e["week"]
        if text:
            self.us_bubble("\n".join(text), page)
        self.phone_worker.tick()

    def us_card(self, ev):
        """買進：紙飛機送來；有賣掉的：撥算盤結算"""
        if self.house_busy():
            QTimer.singleShot(60 * 1000, lambda: self.us_card(ev))
            return
        done = lambda: self.house_card(UsTradeCard(self, ev))
        if not self.isVisible() or not ev["live"]:
            done()
            return
        self.house_fx = SettleFx(self, sum(t["pnl"] for t in ev["sold"]), house_fund.stage_of(ev["after"]), done) if ev["sold"] else PaperPlane(self, done)
        self.house_fx.show()

    def us_bubble(self, text, week=None):
        if self.house_busy():
            QTimer.singleShot(60 * 1000, lambda: self.us_bubble(text, week))
            return
        self.speak(text + "\n點我看", 30, on_click=lambda: show_dialog(ReportDialog(self, week, "us")) if week else open_house(self, "us"))

    def set_us_guard(self, on):
        save_setting("us_house_guard", on)
        when, e = us_next(self), house_us.EVIDENCE
        if on:
            self.speak("美股支線的大盤保險打開了：S&P 500 低於平均的時候先不買新的", 8)
        else:
            self.speak("美股支線的大盤保險關掉了，照常買" + (f"（下次看 {when}）" if when else "")
                       + f"\n提醒：美國以前的股價，關掉以後玩 5 年還在賠錢的機會從 {e['me']['lose'] * 100:.0f}% 變 {e['off']['lose'] * 100:.0f}%。它是大空頭才有用的保險，平常有沒有開差不多", 15)

    def set_us_slots(self, n):
        save_setting("us_house_slots", n)
        self.speak(f"好，美股支線最多同時抱 {n} 支！手上的不會馬上賣掉", 8)

    def on_phone_done(self, r):
        """手機通知傳完了：成功就安靜；一直傳不出去才在電腦上說（一天最多一次）"""
        if r["ok"] or r["test"] or self.hatch or self.fs_hidden:
            return
        why = self.phone.should_tell()
        if why:
            self.speak(f"手機通知傳不出去：{why}\n點我看設定", 20, on_click=lambda: show_dialog(PhoneDialog(self)))

    def house_push(self, fn):
        self.house_q.append(fn)
        if not self.house_ui:
            self.house_next()

    def house_next(self):
        if not self.house_q:
            self.house_ui = False
            return
        self.house_ui = True
        fn = self.house_q.pop(0)
        try:
            fn()
        except Exception:
            traceback.print_exc()
            QTimer.singleShot(0, self.house_next)

    def house_card(self, dlg):
        dlg.finished.connect(lambda _: QTimer.singleShot(300, self.house_next))
        keep_open(dlg)
        return dlg

    def house_busy(self):
        """全螢幕（看影片、玩遊戲）或換角色動畫中：先不要跳出來"""
        return self.fs_hidden or self.hatch is not None

    def house_plane(self, ev):
        if self.house_busy():
            QTimer.singleShot(60 * 1000, lambda: self.house_plane(ev))
            return
        if not self.isVisible():
            self.house_card(PickCard(self, ev))
            return
        self.house_fx = PaperPlane(self, lambda: self.house_card(PickCard(self, ev)))
        self.house_fx.show()

    def house_settle(self, ev):
        if self.house_busy():
            QTimer.singleShot(60 * 1000, lambda: self.house_settle(ev))
            return
        if not self.isVisible():
            self.house_card(SellCard(self, ev))
            return
        self.house_fx = SettleFx(self, ev["trade"]["pnl"], house_fund.stage_of(ev["after"]),
                                 lambda: self.house_card(SellCard(self, ev)))
        self.house_fx.show()

    def house_bubble(self, evs):
        """續抱（同時抱 2 支就一起說）、休息：只用小泡泡說一聲，點泡泡才打開卡片"""
        if self.house_busy():
            QTimer.singleShot(60 * 1000, lambda: self.house_bubble(evs))
            return
        ev = evs[0]
        if ev["type"] == "hold":
            text = "\n".join(f"續抱 {e['pos']['code']} {e['pos']['name']}（第 {e['held']} 天，股價 {e.get('chg', 0) * 100:+.1f}%）" for e in evs)
            self.speak(text + "\n點我看為什麼", 30, on_click=lambda: show_dialog(HoldCard(self, ev)) if len(evs) == 1 else
                       [self.house_push(lambda e=e: self.house_card(HoldCard(self, e))) for e in evs])      # 兩支：看完一張再跳下一張
            return
        fav = ev.get("fav")
        if fav and ev.get("why") == "low":
            text = f"今天{'先不買第二支' if ev.get('have') else '空手休息'}～最看好 {fav['code']} {fav['name']}，但平均賺不過手續費和稅\n點我看"
        elif fav and ev.get("why") == "us":
            text = f"美股轉弱，美股保險說今天先不買～最看好的是 {fav['code']} {fav['name']}\n點我看"
        else:
            text = HOUSE_WHY.get(ev.get("why"), "今天買房基金先休息") + "\n點我看"
        self.speak(text, 30, on_click=lambda: show_dialog(PickCard(self, ev)))

    def set_house_strategy(self, key):
        save_setting("house_strategy", key)
        if self.house.lock.acquire(blocking=False):            # 背景正在做事的話，做完存檔時會自己更新
            try:
                self.house.refresh_view()
            finally:
                self.house.lock.release()
        self.speak("買房基金交給寵物自己選賣法～" if key == "auto" else f"買房基金改用「{strat_name(key)}」的賣法", 6)

    def set_house_slots(self, n):
        save_setting("house_slots", n)
        have = len(house_fund.bag(self.house.view))
        if n == 2:                                             # 手上那一支花掉幾乎全部的錢：要等它賣掉才有錢買第二支
            text = "等手上的賣掉以後，再把錢分成兩份，最多同時抱 2 支" if have == 1 and not self.house.vacant() else "把錢分成兩份，最多同時抱 2 支"
        else:
            text = "手上的賣掉以後，一次只抱 1 支" if have else "一次只抱 1 支"
        self.speak(f"好，{text}！", 8)

    def set_house_insurance(self, on):
        save_setting("house_us_insurance", on)
        if on:
            self.house_worker.check()                          # 馬上在背景查 S&P 500
        self.speak("美股保險打開了：S&P 500 低於平均的時候先不買新的" if on else "美股保險關掉了，照平常買", 6)

    def house_report(self, ev):
        if self.house_busy():
            QTimer.singleShot(60 * 1000, lambda: self.house_report(ev))
            return
        self.speak("這週的買房基金復盤報告出爐了！", 8)
        self.house_card(ReportDialog(self, ev.get("week")))

    # ---------- 對話泡泡、喝水、電腦忙碌、快速開啟、say.txt ----------
    def speak(self, text, seconds=7, on_click=None):
        if self.hatch or self.fs_hidden:
            return False
        self.bubble.show_text(text, seconds, on_click)
        return True

    def focusing(self):
        return bool(self.focus and self.focus.get("mode") == "focus")

    def check_chatter(self, now=None):
        """每分鐘呼叫：到時間就提醒喝水，或說一句符合角色個性的話（專注中不打擾）"""
        now = time.time() if now is None else now
        if S["diary_enabled"]:
            update_diary()                                       # 每分鐘把今天的次數寫進日記
        self.refresh_holiday()
        if self.hatch or self.bubble.isVisible() or self.focusing():
            return None
        if self.check_quests():
            return "quest"
        if self.check_music_report():
            return "music_report"
        if self.show_next_video():
            return "video"
        if self.check_holiday():
            return "holiday"
        if self.check_morning():
            return "morning"
        if self.check_sun():
            return "sun"
        if self.check_umbrella():
            return "umbrella"
        if self.check_mood(now):
            return "mood"
        if self.check_word_note():
            return "word_note"
        if self.check_diary_week():
            return "diary"
        if S["water_enabled"] and now >= self.next_water:
            if idle_seconds() > 5 * 60:                          # 人不在電腦前 → 晚一點再提醒
                self.next_water = now + 5 * 60
                return None
            self.next_water = now + float(S["water_minutes"]) * 60
            self.remind_water()
            return "water"
        if S["chatter_enabled"] and now >= self.next_chat:
            self.next_chat = now + float(S["chatter_minutes"]) * 60 * random.uniform(0.7, 1.3)
            if idle_seconds() > 5 * 60:
                return None
            self.speak(chatter_line(self.character))
            if random.random() < 0.5 and self.actions() and self.state in ("idle", "walk"):
                self.do_action(random.choice(self.actions())["id"])   # 說話時順便做個動作
            return "chat"
        return None

    def water_today(self):
        w = load_json(STATE_FILE, {}).get("water", {})
        return w.get("cups", 0) if w.get("date") == datetime.date.today().isoformat() else 0

    def remind_water(self):
        n, goal = self.water_today(), int(S["water_goal"])
        self.speak(f"{char_name(self.character)}：{WATER_LINES.get(self.character, '喝口水吧！')}\n"
                   f"（今天 {n}/{goal} 杯，喝完點我記一杯）", seconds=25, on_click=self.drink)

    def drink(self):
        st = load_json(STATE_FILE, {})
        today = datetime.date.today().isoformat()
        w = st.get("water", {})
        if w.get("date") != today:
            archive_old_day(st)                         # 昨天喝了幾杯先收進寵物日記
            w = {"date": today, "cups": 0}
        w["cups"] += 1
        st["water"] = w
        save_json(STATE_FILE, st)
        n, goal = w["cups"], int(S["water_goal"])
        self.set_state("happy", 1.5)
        if n == goal:
            self.speak(f"今天第 {n} 杯，達成目標了！送你一個禮物～")
            if S["gift_enabled"] and self.locked_items():
                self.check_gift(force=True)
        else:
            self.speak(f"今天第 {n} 杯，好棒！（目標 {goal} 杯）", seconds=5)
        if self.on_status_changed:
            self.on_status_changed()
        self.check_quests()
        return n

    def check_cpu(self):
        if S["cpu_sense"]:
            self.on_cpu(self.cpu_meter.sample())
        elif self.busy:
            self.busy = False

    def on_cpu(self, pct, now=None):
        """CPU 連續兩次超過門檻 → 冒汗、走比較快；降下來就恢復"""
        self.cpu = pct
        if pct is None:
            return
        now = time.time() if now is None else now
        hi = float(S["cpu_busy_percent"])
        self.cpu_hist = (self.cpu_hist + [pct])[-3:]
        if len(self.cpu_hist) >= 2 and all(v >= hi for v in self.cpu_hist[-2:]):
            if not self.busy:
                self.busy = True
                if now >= self.busy_said and not self.focusing() and not self.bubble.isVisible():
                    self.busy_said = now + 30 * 60                   # 30 分鐘內只說一次
                    self.speak(f"{char_name(self.character)}：{BUSY_LINES.get(self.character, '電腦好忙！')}")
        elif all(v < hi - 15 for v in self.cpu_hist[-2:]):
            self.busy = False

    def launch(self, name, target):
        ok = open_target(target)
        if ok:
            self.set_state("happy", 1.2)
            self.speak(f"出發！幫你打開「{name}」", seconds=3)
        else:
            self.speak(f"打不開「{name}」…到設定檔檢查一下 shortcuts 的路徑", seconds=6)
        return ok

    def check_say(self):
        """其他程式寫進 say.txt 的話（例如 MATLAB 跑完模擬）"""
        if not S["say_inbox"] or not SAY_FILE.exists():
            return None
        text, opts = parse_say(read_say_file())
        if not text:
            return None
        self.idle_time = 0
        act = opts.get("action")
        if not (act and self.action(act) and self.do_action(act)):   # #action=shine：做那個動作
            self.set_state("happy", 1.5)                              # 沒寫或不認識的動作：開心跳一下
        self.speak(text, seconds=opts.get("seconds", max(8.0, min(25.0, len(text) * 0.35))))
        return text

    # ---------- Spotify ----------
    def music_playing(self):
        return bool(S["spotify_enabled"] and self.music and self.music.get("playing"))

    def check_music(self, now=None):
        """先看電腦版 Spotify 的視窗；沒在播而且有連結帳號，就問 Spotify（手機在播也知道）"""
        if not S["spotify_enabled"]:
            self.on_music(None)
            return
        now = time.time() if now is None else now
        local = spotify_now_playing()
        if (local and local.get("playing")) or not (self.spotify.is_linked() and S["spotify_api_nowplaying"]):
            self.on_music(local)
            return
        if now >= self.api_poll_at:
            self.api_poll_at = now + 10                              # 最多 10 秒問一次
            self.spotify.now_playing()
        fresh = self.api_music if now - self.api_music_at < 25 else None
        self.on_music(fresh if fresh is not None else local)

    def on_music(self, info):
        """偵測到 Spotify 的播放狀態；換歌時說出歌名（專注中、喝水提醒中不打擾）"""
        self.music = info
        if not (info and info.get("playing")):
            return None
        song = (info["artist"], info["title"])
        if song == self.last_song:                                  # 同一首（包含暫停後繼續播）不重複說
            return None
        self.last_song = song
        if self.focusing() and info.get("title"):
            self.focus_songs = (self.focus_songs + [info["title"]])[-20:]   # 只放記憶體，不寫進檔案
        bump_daily("music")
        self.check_quests()
        if S["spotify_announce"] and not self.focusing() and not self.hatch \
                and not (self.bubble.isVisible() and self.bubble.on_click):
            line = f"♪ {info['title']}" + (f" — {info['artist']}" if info["artist"] else "")
            if random.random() < 0.3:
                line += "\n" + MUSIC_LINES.get(self.character, "")
            if self.spotify.is_linked():
                self.speak(line + "\n（喜歡的話點我收藏 ♥）", seconds=7, on_click=self.like_current_song)
            else:
                self.speak(line, seconds=5)
        if self.on_status_changed:
            self.on_status_changed()
        return "new_song"

    def music_control(self, key):
        if key in ("next", "prev"):                                     # 換歌：轉向那一邊、飄兩個音符
            self.direction = 1 if key == "next" else -1
            self.note_burst(2)
        if self.spotify.is_linked():                                  # 有連結帳號：用 Spotify 官方控制（手機也能控制）
            self.spotify.control(key, self.music_playing())
            if key == "playpause" and self.music:
                self.music = dict(self.music, playing=not self.music.get("playing"))
            self.set_state("happy", 1.0)
            QTimer.singleShot(1500, self.check_music)
            return True
        ok = media_key(key)
        if ok and key == "playpause" and self.music:
            self.music = dict(self.music, playing=not self.music.get("playing"))
        if not ok:
            self.speak("這個功能要在 Windows 上、Spotify 開著的時候才能用", seconds=4)
        else:
            self.set_state("happy", 1.0)
        QTimer.singleShot(1500, self.check_music)                    # 等 Spotify 換好歌再看一次
        return ok

    def focus_music_source(self):
        src = S.get("focus_music_source", "auto")
        has_sp = bool(S["spotify_enabled"] and spotify_uri(S["spotify_focus_playlist"]))
        has_yt = bool(str(S.get("youtube_focus_url") or "").startswith("http"))
        if src == "spotify":
            return "spotify" if has_sp else ""
        if src == "youtube":
            return "youtube" if has_yt else ""
        if src == "none":
            return ""
        return "spotify" if has_sp else ("youtube" if has_yt else "")

    def open_focus_playlist(self, auto=False):
        """打開設定好的專注歌單（auto＝開始專注時自動打開，音樂已經在播就不打擾）"""
        if self.focus_music_source() == "youtube":
            if auto and (not S["spotify_focus_open"] or self.music_playing()):
                return False
            ok = open_target(S["youtube_focus_url"])
            if ok:
                self.speak("幫你打開 YouTube 讀書歌單了 ♪", seconds=5)
            return ok
        if self.focus_music_source() != "spotify":
            return False
        uri = spotify_uri(S["spotify_focus_playlist"])
        if not S["spotify_enabled"] or not uri or (auto and (not S["spotify_focus_open"] or self.music_playing())):
            return False
        if self.spotify.is_linked():                                  # 有連結帳號：直接開始播
            self.pending_play = uri
            self.spotify.play_context(uri)
            return True
        ok = open_target(uri)
        if ok:
            self.speak("幫你打開專注歌單了 ♪ 按播放就開始囉", seconds=5)
        return ok

    def on_spotify_linked(self, ok, msg):
        self.speak(msg, seconds=6)
        if ok:
            self.set_state("happy", 2)
            self.api_poll_at = 0
        if self.on_status_changed:
            self.on_status_changed()

    def on_spotify_result(self, tag, out):
        """背景執行緒做完 Spotify 的工作後回到這裡"""
        if tag == "now":
            if out is not None:
                self.api_music, self.api_music_at = out, time.time()
                if not (self.music and self.music.get("playing") and not self.music.get("uri")):
                    self.on_music(out)
        elif tag == "like":
            if out and out.get("ok"):
                if not self.music_move():                              # 收藏：做專屬的聽歌動作＋冒愛心
                    self.set_state("happy", 1.5)
                for k in range(3):
                    side = -1 if k % 2 == 0 else 1
                    self.hearts.append({"x": side * random.uniform(0.2, 0.3), "y": 0.0, "age": -k * 6,
                                        "drift": side * random.uniform(0.0, 0.002)})
                self.speak(f"♥ 收藏好了：「{out['title']}」", seconds=4)
            else:
                self.speak("收藏失敗：" + ((out or {}).get("why") or "連不到 Spotify"), seconds=5)
        elif tag == "add":
            if out and out.get("ok"):
                self.set_state("happy", 1.5)
                self.speak(f"加進專注歌單了：「{out['title']}」", seconds=4)
            else:
                self.speak("加不進去：" + ((out or {}).get("why") or "連不到 Spotify"), seconds=5)
        elif tag == "play":
            uri, self.pending_play = self.pending_play, ""
            if out and out.get("ok"):
                self.speak("開始播放專注歌單 ♪ 一起加油！", seconds=5)
                QTimer.singleShot(2000, self.check_music)
            elif uri and open_target(uri):                            # 找不到可以播的裝置 → 打開 Spotify
                self.speak("幫你打開 Spotify 了，按播放就開始囉 ♪", seconds=5)
        elif tag == "control":
            if not (out and out.get("ok")):
                media_key((out or {}).get("key", "playpause"))         # 官方控制失敗 → 改用多媒體鍵
        elif tag == "report":
            if out and out.get("ok"):
                show_dialog(MusicReportDialog(self, out))
            else:
                self.speak("音樂報告拿不到，等一下再試試", seconds=5)

    # ---------- 音樂第二彈：專屬聽歌動作、睡前計時、耳朵休息 ----------
    def note_burst(self, n=3):
        for i in range(n):
            side = -1 if i % 2 == 0 else 1
            self.notes.append({"x": side * random.uniform(0.12, 0.34), "y": -0.05 * i, "age": 0,
                               "ch": random.choice("♪♫"), "drift": side * random.uniform(0.001, 0.003)})

    def music_move(self):
        """聽歌時的專屬動作：大蛇丸跟著節拍甩尾巴、小咪前腳踩踩打拍子、齒拿牙刷當麥克風唱歌"""
        aid = MUSIC_MOVES.get(self.character)
        if not aid or not self.action(aid) or not self.do_action(aid):
            return False
        self.note_burst(4 if self.character == "tooth" else 2)
        return True

    def start_sleep_timer(self, minutes):
        """睡前音樂計時：幾分鐘後把音樂暫停、說晚安（0 = 取消）"""
        st = load_json(STATE_FILE, {})
        if minutes:
            self.sleep_end = time.time() + float(minutes) * 60
            st["sleep_timer"] = self.sleep_end
            self.speak(f"好～{float(minutes):g} 分鐘後幫你把音樂關掉，然後說晚安 🌙", 4)
        else:
            self.sleep_end = None
            st.pop("sleep_timer", None)
            self.speak("睡前音樂計時取消了", 3)
        save_json(STATE_FILE, st)
        self.sleep_warned = False
        return self.sleep_end

    def sleep_left(self, now=None):
        if not self.sleep_end:
            return None
        return max(0, int((self.sleep_end - (time.time() if now is None else now) + 59) // 60))

    def check_sleep_timer(self, now=None):
        if not self.sleep_end:
            return None
        now = time.time() if now is None else now
        left = self.sleep_end - now
        if left > 60:
            return None
        if left > 0:
            if self.sleep_warned:
                return None
            self.sleep_warned = True
            if not (self.hatch or self.fs_hidden):
                self.speak("再 1 分鐘就幫你關音樂囉～", 4)
            return "soon"
        self.sleep_end, self.sleep_warned = None, False
        st = load_json(STATE_FILE, {})
        st.pop("sleep_timer", None)
        save_json(STATE_FILE, st)
        paused = self.music_playing()
        if paused:                                          # 只在確定有在播的時候按暫停（不然會變成開始播）
            self.music_control("playpause")
        self.speak(("音樂幫你關掉了。" if paused else "時間到了。") + GOODNIGHT_LINES.get(self.character, "晚安～"), 10)
        if self.state not in ("drag", "fall") and not self.hatch:
            self.set_state("sleep", 6 if self.meta.get("sleep_is_spin") else 12)
        return "goodnight"

    def check_ears(self, now=None):
        """連續聽音樂太久：提醒耳朵休息、音量轉小（暫停 3 分鐘以上重新計時）"""
        mins = float(S["ear_minutes"])
        now = time.time() if now is None else now
        if mins <= 0 or not S["spotify_enabled"]:
            self.music_since = self.music_gap_at = None
            return None
        if not self.music_playing():
            if self.music_since is not None:
                self.music_gap_at = self.music_gap_at or now
                if now - self.music_gap_at >= EAR_PAUSE_RESET:
                    self.music_since = self.music_gap_at = None
            return None
        self.music_gap_at = None
        if self.music_since is None:
            self.music_since = now
            return None
        if now - self.music_since < mins * 60 or self.focusing() or self.hatch or self.fs_hidden \
                or self.bubble.isVisible():
            return None
        self.music_since = now                              # 再過 ear_minutes 分鐘才會再提醒
        self.speak(f"已經連續聽 {mins:g} 分鐘的音樂了，讓耳朵休息一下、音量轉小一點喔", 8)
        return "ears"

    def need_link(self):
        if self.spotify.is_linked():
            return False
        self.speak("要先連結 Spotify 帳號：右鍵 → 音樂（Spotify）→ 連結 Spotify 帳號", seconds=6)
        return True

    def like_current_song(self):
        if not self.need_link():
            self.spotify.like_current()

    def add_to_focus_playlist(self):
        uri = spotify_uri(S["spotify_focus_playlist"])
        if self.need_link():
            return
        if ":playlist:" not in uri:
            self.speak("先把你的專注歌單連結貼到設定檔的 spotify_focus_playlist", seconds=6)
            return
        self.spotify.add_current_to(uri)

    def show_music_report(self):
        if not self.need_link():
            self.spotify.report()

    def open_link_dialog(self):
        show_dialog(SpotifyLinkDialog(self))

    def unlink_spotify(self):
        self.spotify.unlink()
        self.api_music = None
        self.speak("已經取消連結 Spotify 帳號，登入憑證也刪掉了", seconds=5)

    def check_music_report(self, now=None):
        """每週日晚上 8 點後，提醒一次看音樂報告"""
        now = now or datetime.datetime.now()
        if not (self.spotify.is_linked() and S["spotify_weekly_report"] and now.weekday() == 6 and now.hour >= 20):
            return False
        week = "%d-W%02d" % now.isocalendar()[:2]
        st = load_json(STATE_FILE, {})
        if st.get("music_report_week") == week or self.focusing() or self.bubble.isVisible():
            return False
        st["music_report_week"] = week
        save_json(STATE_FILE, st)
        self.speak("這週的音樂報告出爐了 ♪ 點我看", seconds=30, on_click=self.show_music_report)
        return True

    # ---------- YouTube ----------
    def yt_channels(self):
        return [c for c in S.get("youtube_channels") or [] if isinstance(c, (list, tuple)) and c]

    def yt_all_channels(self):
        """要檢查新影片的頻道：自己加的＋（連結帳號後）全部訂閱"""
        out, have = [], set()
        subs = self.yt_subs if (self.ytapi.is_linked() and S["youtube_use_subscriptions"]) else []
        for c in list(self.yt_channels()) + list(subs):
            if c[0] not in have:
                have.add(c[0])
                out.append(list(c))
        return out

    def check_youtube(self):
        """每次最多檢查 YT_MAX_CHANNELS 個頻道，頻道很多時輪流檢查"""
        chans = self.yt_all_channels()
        if not (S["youtube_enabled"] and chans):
            return []
        n = len(chans)
        start = self.yt_rotate % n
        batch = [chans[(start + k) % n][0] for k in range(min(n, YT_MAX_CHANNELS))]
        self.yt_rotate = (start + len(batch)) % n
        self.yt.check(batch)
        return batch

    def on_yt_feeds(self, feeds):
        """比對每個頻道最新的影片；第一次看到的頻道只記下來，不通知（不然會一次跳一大堆）"""
        st = load_json(STATE_FILE, {})
        seen = st.setdefault("yt_seen", {})
        new_all = []
        only = set(S.get("youtube_notify_only") or [])
        for cid, info in feeds.items():
            ids = [v["id"] for v in info.get("videos", [])]
            if not ids:
                continue
            for v in info["videos"][:15]:                        # 每週整理用（只在記憶體裡）
                self.yt_week[v["id"]] = dict(v, cid=cid)
            if cid not in seen:
                seen[cid] = ids[:30]
                continue
            new = [v for v in info["videos"] if v["id"] not in seen[cid]]
            seen[cid] = ([v["id"] for v in new] + seen[cid])[:30]
            if only and cid not in only:                         # 只通知勾選的頻道
                continue
            new_all += new[:3]                                   # 一個頻道一次最多報 3 部
        if self.yt_subs_synced or not self.ytapi.is_linked():
            keep = {c_[0] for c_ in self.yt_all_channels()}
            for cid in [c for c in seen if c not in keep]:
                seen.pop(cid, None)                              # 不追蹤的頻道就不留紀錄
        save_json(STATE_FILE, st)
        new_all.sort(key=lambda v: v.get("published", ""))
        self.yt_queue += new_all
        self.yt_recent = (list(reversed(new_all)) + self.yt_recent)[:10]
        self.show_next_video()
        return len(new_all)

    def show_next_video(self):
        """有新影片就說一部（專注中、全螢幕中、泡泡正在說話時先排隊）"""
        if not self.yt_queue or self.focusing() or self.hatch or self.fs_hidden or self.bubble.isVisible():
            return False
        if in_quiet(S.get("youtube_quiet")):                     # 安靜時段：先排隊，時段結束再說
            return False
        v = self.yt_queue.pop(0)
        self.set_state("happy", 1.5)
        more = f"\n（還有 {len(self.yt_queue)} 部新影片）" if self.yt_queue else ""
        hint = "（點我打開；右鍵 → YouTube 可以按讚、存起來）" if self.ytapi.is_linked() else "（點我打開）"
        self.speak(f"📺 {v['author']} 有新影片！\n{v['title']}\n{hint}{more}", seconds=25,
                   on_click=lambda vid=v["id"]: self.open_video(vid))
        return True

    def check_yt_week(self, now=None):
        """每週（跟單字複習同一天）傍晚 6 點後，說一次「這週有幾部新影片」，點泡泡看整理"""
        now = now or datetime.datetime.now()
        if not (S["youtube_enabled"] and S["youtube_weekly"]) or now.weekday() != int(S["jlpt_quiz_weekday"]) or now.hour < 18:
            return False
        if self.focusing() or self.hatch or self.fs_hidden or self.bubble.isVisible():
            return False
        st = load_json(STATE_FILE, {})
        wk = "%d-W%02d" % now.isocalendar()[:2]
        if st.get("yt_week_said") == wk:
            return False
        vids = week_videos(self.yt_week)
        if not vids:
            return False
        st["yt_week_said"] = wk                                   # 只記「這週說過了」，不記影片
        save_json(STATE_FILE, st)
        n_ch = len({v.get("cid") or v.get("author") for v in vids})
        self.set_state("happy", 1.5)
        self.speak(f"📺 這週追蹤的 {n_ch} 個頻道有 {len(vids)} 部新影片！\n點我看整理", 20,
                   on_click=lambda: show_dialog(YouTubeWeekDialog(self)))
        return True

    def open_video(self, vid):
        open_target(YT_WATCH.format(vid))
        QTimer.singleShot(1500, self.show_next_video)

    # ----- YouTube 帳號 -----
    def yt_need_link(self):
        if self.ytapi.is_linked():
            return False
        self.speak("要先連結 YouTube 帳號：右鍵 → YouTube → 連結 YouTube 帳號", seconds=6)
        return True

    def sync_yt_subs(self):
        if self.ytapi.is_linked():
            self.ytapi.subscriptions()

    def yt_like(self, vid):
        if not self.yt_need_link():
            self.ytapi.like(vid)

    def yt_save(self, vid):
        if not self.yt_need_link():
            self.ytapi.save(vid, str(S.get("youtube_save_playlist") or ""))

    def yt_pick_playlist(self):
        if not self.yt_need_link():
            self.ytapi.playlists()

    def yt_channel_stats(self):
        if not self.yt_need_link():
            self.ytapi.channel_stats()

    def unlink_youtube(self):
        self.ytapi.unlink()
        self.yt_subs, self.yt_subs_synced = [], False
        self.speak("已經取消連結 YouTube 帳號，登入憑證也刪掉了", seconds=5)

    def on_ytapi_linked(self, ok, msg):
        self.speak(msg, seconds=6)
        if ok:
            self.set_state("happy", 2)
            self.sync_yt_subs()
        if self.on_status_changed:
            self.on_status_changed()

    def title_of(self, vid):
        v = next((x for x in self.yt_recent if x["id"] == vid), None)
        return f"「{v['title']}」" if v else "這部影片"

    def on_ytapi_result(self, tag, out):
        if tag == "subs":
            if out is not None:
                self.yt_subs, self.yt_subs_synced = out, True
                if out and S["youtube_use_subscriptions"]:
                    QTimer.singleShot(3000, self.check_youtube)
        elif tag == "like":
            if out and out.get("ok"):
                self.set_state("happy", 1.5)
                self.speak(f"👍 幫你對{self.title_of(out['id'])}按讚了！", seconds=4)
            else:
                self.speak("按讚失敗，等一下再試試", seconds=4)
        elif tag == "save":
            if out and out.get("ok"):
                if out.get("playlist") and out["playlist"] != S.get("youtube_save_playlist"):
                    save_setting("youtube_save_playlist", out["playlist"])
                self.set_state("happy", 1.5)
                self.speak(f"💾 {self.title_of(out['id'])}存進「{YT_SAVE_TITLE}」了", seconds=5)
            else:
                self.speak("存不進去，等一下再試試", seconds=4)
        elif tag == "playlists":
            if out is None:
                self.speak("讀不到你的播放清單，等一下再試試", seconds=4)
            else:
                show_dialog(YouTubePlaylistDialog(self, out))
        elif tag == "stats":
            if not out:
                self.speak("讀不到頻道數據，等一下再試試", seconds=4)
            elif not out.get("has_channel"):
                self.speak("這個帳號還沒有自己的 YouTube 頻道喔", seconds=5)
            else:
                subs = "隱藏" if out["subs"] is None else f"{out['subs']:,}"
                self.speak(f"📊 {out['title']}\n訂閱 {subs}・觀看 {out['views']:,}・影片 {out['videos']}", seconds=10)

    def check_fullscreen(self, active=None):
        """全螢幕看影片、遊戲、簡報時躲起來，結束後回來"""
        if active is None:
            active = bool(S["hide_on_fullscreen"]) and fullscreen_app_active(int(self.winId()))
        if active and not self.fs_hidden and self.isVisible():
            self.fs_hidden = True
            self.hide()
            self.bubble.hide()
            self.badge.hide()
            if self.pond is not None:
                self.pond.hide()
            if self.game is not None:                   # 小遊戲玩到一半：直接結算
                self.stop_game()
        elif not active and self.fs_hidden:
            self.fs_hidden = False
            self.show()
            if self.pond is not None:
                self.pond.show()
            self.update_focus()
            QTimer.singleShot(800, self.show_next_video)
        return self.fs_hidden

    def update_notes(self):
        if self.music_playing() and S["music_dance"] and not self.hatch and self.frame % 22 == 0 \
                and self.state not in ("drag", "fall"):
            side = random.choice((-1, 1))
            self.notes.append({"x": side * random.uniform(0.25, 0.38), "y": 0.0, "age": 0,
                               "ch": random.choice("♪♫"), "drift": side * random.uniform(0.001, 0.003)})
        for n in self.notes:
            n["age"] += 1
            n["y"] += 0.007
            n["x"] += n["drift"]
        self.notes = [n for n in self.notes if n["age"] < 60]

    def paint_notes(self, p):
        if not self.notes:
            return
        color = BUBBLE_COLORS.get(self.character, QColor(120, 120, 140))
        font = QFont("Segoe UI Symbol")
        font.setPixelSize(max(12, int(SIZE * 0.22)))
        font.setBold(True)
        p.save()
        p.setFont(font)
        for n in self.notes:
            p.setOpacity(1.0 if n["age"] < 30 else max(0.0, 1 - (n["age"] - 30) / 30))
            fs = font.pixelSize()
            x = min(SIZE - fs * 0.8, max(0.0, SIZE / 2 + n["x"] * SIZE))   # 不要飄出視窗被切掉
            y = SIZE * 0.25 - n["y"] * SIZE
            p.setPen(QColor(255, 255, 255))
            p.drawText(QPointF(x + 1, y + 1), n["ch"])
            p.setPen(color)
            p.drawText(QPointF(x, y), n["ch"])
        p.restore()

    # ---------- 位置 ----------
    def screen_geo(self):
        scr = self.screen() or QApplication.primaryScreen()
        return scr.availableGeometry()

    def ground_y(self):
        return self.screen_geo().bottom() - SIZE - TOP + 1 - self.mount_lift()

    # ---------- v1.40：明信片、營火說故事、每日三件事、午睡鬧鐘 ----------
    def check_postcard(self, now=None):
        """傍晚 5 點以後寄一張明信片（一天一張）"""
        now = now or datetime.datetime.now()
        if not S["postcards_enabled"] or now.hour < POSTCARD_HOUR or self.hatch:
            return None
        st = load_json(STATE_FILE, {})
        cards = st.get("postcards", [])
        day = now.date().isoformat()
        if cards and cards[-1].get("date") == day:
            return None
        card = {"date": day, "kind": postcard_kind(now.date()), "seed": now.date().toordinal()}
        st["postcards"] = (cards + [card])[-POSTCARD_KEEP:]
        save_json(STATE_FILE, st)
        self.speak(f"寄了一張「{POSTCARD_KINDS[card['kind']]}」的明信片給你！\n（右鍵 → 冒險 → 明信片冊）", 7,
                   on_click=lambda: show_dialog(PostcardDialog(self)))
        self.check_postcard_set(st["postcards"])
        return card

    def check_postcard_set(self, cards=None):
        """v1.47 明信片集滿 5 種風景 → 送一個原創的「冒險相框」配件（只送一次）"""
        cards = load_json(STATE_FILE, {}).get("postcards", []) if cards is None else cards
        kinds = {c.get("kind") for c in cards if isinstance(c, dict)}
        if not set(POSTCARD_KINDS) <= kinds or POSTCARD_PRIZE not in self.acc_items or POSTCARD_PRIZE in self.inventory():
            return False
        self.collect_gift(POSTCARD_PRIZE)
        self.fanfare(self.acc_items[POSTCARD_PRIZE]["pm"],
                     f"明信片集滿 {len(POSTCARD_KINDS)} 種風景了！送你一個「{self.acc_items[POSTCARD_PRIZE]['name']}」\n（右鍵 → 背包 可以拿在手上）")
        return True

    def can_tell_story(self, now=None):
        now = now or datetime.datetime.now()
        return self.campfire is not None or now.hour >= 18 or now.hour < 5

    def tell_story(self, day=None):
        day = day or datetime.date.today()
        text = story_text(day, self.character)
        self.idle_time = 0
        new = save_story(day, self.character, text)               # v1.47 聽過的故事收進故事書
        self.speak("🔥 " + text + ("\n（收進故事書了：右鍵 → 冒險 → 營火故事書）" if new else ""), 14)
        return text

    def check_three(self, now=None):
        """每日三件事：早上提醒寫、傍晚問完成了沒（各一次）"""
        now = now or datetime.datetime.now()
        if not S["three_things_enabled"] or self.hatch:
            return None
        t = three_today(now.date())
        if not t["items"] and 8 <= now.hour < 12 and not t["nudged"]:
            t["nudged"] = True
            save_three(t)
            self.speak("早安！要不要寫下今天最重要的 3 件事？（點我）", 8, on_click=lambda: show_dialog(ThreeThingsDialog(self)))
            return "nudge"
        if t["items"] and now.hour >= THREE_ASK_HOUR and not t["asked"]:
            t["asked"] = True
            save_three(t)
            left = len(t["items"]) - sum(t["done"])
            if left:
                self.speak(f"今天的 3 件事還有 {left} 件沒打勾，完成了嗎？（點我打勾）", 8,
                           on_click=lambda: show_dialog(ThreeThingsDialog(self)))
            else:
                self.speak("今天的事情都做完了，辛苦了！", 5)
            return "ask"
        return None

    def start_nap_alarm(self, minutes=NAP_MINUTES, now=None):
        self.nap_end = (now or time.time()) + minutes * 60
        st = load_json(STATE_FILE, {})
        st["nap_alarm"] = self.nap_end
        save_json(STATE_FILE, st)
        self.speak(f"好，{minutes} 分鐘後叫你起床，安心睡吧～", 4)

    def stop_nap_alarm(self):
        self.nap_end = None
        st = load_json(STATE_FILE, {})
        st.pop("nap_alarm", None)
        save_json(STATE_FILE, st)

    def check_nap_alarm(self, now=None):
        now = now or time.time()
        if self.nap_end and now >= self.nap_end:
            self.stop_nap_alarm()
            self.set_state("happy", 2)
            self.speak(NAP_WAKE.get(self.character, "起床囉！"), 10)
            return True
        return False

    # ---------- 坐騎 ----------
    def mount_lift(self):
        """騎飛行坐騎時離地多高"""
        m = getattr(self, "mount", None)
        return int(SIZE * FLY_LIFT) if m and m.get("kind") == "fly" else 0

    def ride(self, mid, quiet=False):
        """騎上一隻已經收服的坐騎（記在 local_state.json，重新開機也還騎著）"""
        ms = mount_state()
        m = next((x for x in self.mount_catalog if x["id"] == mid), None)
        if not m or mid not in ms["owned"] or not S["mounts_enabled"] or getattr(self, "hatch", None):
            return False
        self.mount = m
        self.mount_pms = load_mount_pixmaps(m)
        if ms["riding"] != mid:
            ms["riding"] = mid
            save_mount_state(ms)
        if not quiet:
            self.munch = None
            self.climb = None
            self.set_state("idle", 1.5)
            self.speak(f"騎上「{m['name']}」了！走路就交給牠囉～", 3)
        return True

    def dismount(self, quiet=True, why=""):
        """從坐騎上下來（拖曳、換角色、累倒時自動下來）"""
        if not self.mount:
            return False
        name = self.mount["name"]
        self.mount, self.mount_pms = None, {}
        ms = mount_state()
        if ms["riding"]:
            ms["riding"] = ""
            save_mount_state(ms)
        if not quiet:
            self.speak(why or f"從「{name}」上下來了，牠在旁邊休息～", 3)
        return True

    def check_mount_arrival(self, day=None):
        """今天有坐騎要送上門嗎？一天最多一隻；已經有一隻在桌面上等你就不再送"""
        if not S["mounts_enabled"] or self.mount_arrival is not None or self.hatch:
            return None
        m = next_mount_due(self.mount_catalog, mount_state(), day)
        if not m:
            return None
        self.mount_arrival = MountArrival(self, m)
        self.mount_arrival.day = day                             # 測試用：固定日期
        self.mount_arrival.show()
        return m

    def claim_mount(self, mid, day=None):
        """點一下收服：冒險風「獲得道具」的演出 → 收進圖鑑 → 自動騎上去一次"""
        day = (day or datetime.date.today()).isoformat()
        ms = mount_state()
        m = next((x for x in self.mount_catalog if x["id"] == mid), None)
        if not m:
            return False
        if ms["last_arrival"] == day and mid not in ms["owned"]:
            return False                                         # 同一天不會收兩隻
        ms["owned"].setdefault(mid, day)
        ms["last_arrival"] = day
        save_mount_state(ms)
        w, self.mount_arrival = self.mount_arrival, None
        if w is not None:
            w.claimed = True
            w.timer.stop()
            w.close()
            w.deleteLater()
        pm = mount_composite(load_mount_pixmaps(m, 64)["idle"][0])
        self.fanfare(pm, f"收服了坐騎「{m['name']}」！\n{MOUNT_LINES.get(self.character, '')}")
        self.ride(mid, quiet=True)
        self.gain_xp("mount")
        return True

    # ---------- v1.50 坐騎小技能（親密度滿 10 顆愛心）----------
    def mount_skill(self):
        return MOUNT_SKILLS.get((self.mount or {}).get("kind"), MOUNT_SKILLS["ground"])

    def mount_skill_ready(self):
        return bool(self.mount) and mount_love(self.mount["id"]) >= MOUNT_LOVE_MAX and not self.hatch

    def use_mount_skill(self, now=None):
        if not self.mount_skill_ready():
            return False
        self.skill_t0 = now or time.time()
        name, _desc = self.mount_skill()
        ms = mount_state()                                       # v1.51 記住用了幾次（滿 10 次變華麗）
        uses = ms.setdefault("skill_uses", {})
        uses[self.mount["id"]] = int(uses.get(self.mount["id"], 0)) + 1
        save_mount_state(ms)
        n = uses[self.mount["id"]]
        extra = ""
        if n == MOUNT_SKILL_FANCY:
            extra = f"\n用了 {MOUNT_SKILL_FANCY} 次，技能升級了！以後會多一圈光"
        self.speak(f"「{self.mount['name']}」使出小技能：{name}！" + ("（華麗版）" if n > MOUNT_SKILL_FANCY else "") + extra, 3)
        return True

    def mount_skill_uses(self, mid=None):
        mid = mid or (self.mount or {}).get("id")
        try:
            return int(mount_state().get("skill_uses", {}).get(mid, 0))
        except (TypeError, ValueError):
            return 0

    def mount_skill_fancy(self):
        """小技能第二段：這隻坐騎的技能用滿 10 次了嗎"""
        return bool(self.mount) and self.mount_skill_uses() >= MOUNT_SKILL_FANCY

    def mount_skill_phase(self, now=None):
        """小技能播到哪裡了（0～1）；沒有在用就是 None"""
        t0 = getattr(self, "skill_t0", 0.0)
        if not t0 or not self.mount:
            return None
        u = ((now or time.time()) - t0) / MOUNT_SKILL_SECS
        return u if 0 <= u <= 1 else None

    def mount_skill_lift(self, now=None):
        """跳高高、飛高高：這一格往上抬多少像素（最多抬到頭頂預留的空間）"""
        u = self.mount_skill_phase(now)
        if u is None or self.mount.get("kind") == "water":
            return 0.0
        if self.mount.get("kind") == "fly":
            return TOP * 0.85 * (math.sin(u * math.pi) ** 0.6)
        return TOP * 0.9 * abs(math.sin(u * math.pi * 2)) * (1 - u * 0.4)     # 地上的：連跳兩下

    # ---------- v1.47 坐騎餵食、騎乘小旅行 ----------
    def mount_speed(self):
        """騎著坐騎時走路的速度：親密度越高跑越快"""
        if not self.mount:
            return 1.0
        return 1.0 + MOUNT_SPEED_PER_LOVE * mount_love(self.mount["id"])

    def feed_left(self, mid, day=None, ms=None):
        day = (day or datetime.date.today()).isoformat()
        ms = mount_state() if ms is None else ms
        fed = ms.get("fed", {})
        used = int(fed.get(mid, 0)) if fed.get("date") == day else 0
        return max(0, MOUNT_FEED_PER_DAY - used)

    def feed_mount(self, mid=None, day=None):
        """拿料理鍋的食材餵坐騎：最愛吃的 +2 顆愛心，其他 +1；一天最多 3 次。回傳餵了哪個食材（沒餵成 → None）"""
        mid = mid or (self.mount["id"] if self.mount else None)
        ms = mount_state()
        m = next((x for x in self.mount_catalog if x["id"] == mid), None)
        if not m or mid not in ms["owned"]:
            return None
        dstr = (day or datetime.date.today()).isoformat()
        if self.feed_left(mid, day, ms) <= 0:
            self.speak(f"「{m['name']}」今天已經吃很飽了，明天再餵吧～", 4)
            return None
        bag = self.adv["bag"]
        have = [k for k in INGREDIENTS if bag.get(k, 0) > 0]
        if not have:
            self.speak("背包裡沒有食材耶…散步時撿一些再來餵牠吧！", 4)
            return None
        fav = [k for k in m.get("food", []) if k in have]
        ing = fav[0] if fav else have[0]
        bag[ing] -= 1
        if bag[ing] <= 0:
            bag.pop(ing, None)
        self.save_adv()
        love = min(MOUNT_LOVE_MAX, mount_love(mid, ms) + (2 if fav else 1))
        ms["love"][mid] = love
        fed = ms["fed"] if ms["fed"].get("date") == dstr else {"date": dstr}
        fed[mid] = int(fed.get(mid, 0)) + 1
        ms["fed"] = fed
        save_mount_state(ms)
        if self.state in ("idle", "walk"):
            self.set_state("happy", 1.2)
        self.speak(f"餵「{m['name']}」吃了{INGREDIENTS[ing]}！" + ("是牠最愛吃的！" if fav else "") +
                   f"\n親密度 {love_hearts(love)}" + ("（滿了！跑得最快）" if love >= MOUNT_LOVE_MAX else ""), 5)
        return ing

    def ride_trip_info(self, day=None):
        """今天騎了幾秒、小旅行拿過了沒"""
        dstr = (day or datetime.date.today()).isoformat()
        tr = mount_state().get("trip", {})
        if tr.get("date") != dstr:
            return 0, False
        return int(tr.get("secs", 0)), bool(tr.get("done"))

    def check_ride_trip(self, now=None, day=None):
        """騎著坐騎散步，一天累積滿 10 分鐘 → 小旅行回來，帶一個隨機食材（一天一次）。每分鐘叫一次"""
        now = time.time() if now is None else now
        last, self.ride_last = getattr(self, "ride_last", None), now
        if not self.mount or not S["mounts_enabled"] or self.hatch or last is None:
            return None
        gap = max(0.0, min(90.0, now - last))                    # 電腦睡著回來不會一次算好幾小時
        dstr = (day or datetime.date.today()).isoformat()
        ms = mount_state()
        tr = ms["trip"] if ms["trip"].get("date") == dstr else {"date": dstr, "secs": 0, "done": False}
        tr["secs"] = int(tr.get("secs", 0) + gap)
        got = None
        if tr["secs"] >= RIDE_TRIP_SECS and not tr.get("done"):
            tr["done"] = True
            got = self.random_ingredient()
        ms["trip"] = tr
        save_mount_state(ms)
        if got:
            self.add_ingredient(got)
            self.fanfare(item_pm(f"ing_{got}", 64),
                         f"騎著「{self.mount['name']}」小旅行回來了！\n路上撿到「{INGREDIENTS[got]}」（右鍵 → 冒險 → 料理鍋）")
        return got

    def paint_mount(self, p, layer):
        """畫坐騎的後面或前面那一層（往左走時左右翻過來）"""
        frames = self.mount_pms.get("move" if self.state in ("walk", "chase") else "idle") or self.mount_pms.get("idle")
        if not frames:
            return
        idx = (self.frame // (5 if self.state in ("walk", "chase") else 18)) % len(frames)
        pm = frames[idx][0 if layer == "back" else 1]
        if pm.isNull():
            return
        p.save()
        if self.direction < 0:
            p.translate(SIZE, 0)
            p.scale(-1, 1)
        p.drawPixmap((SIZE - pm.width()) // 2, SIZE - pm.height(), pm)
        p.restore()

    def mount_bob(self):
        """坐騎這一格往上下移多少（騎在上面的角色跟著動）"""
        st = "move" if self.state in ("walk", "chase") else "idle"
        bob = self.mount.get("bob", {}).get(st) or [0]
        frames = self.mount_pms.get(st) or [None]
        idx = (self.frame // (5 if st == "move" else 18)) % len(frames)
        return bob[idx % len(bob)] * SIZE / 64

    def paint_ridden(self, p, oy=0.0):
        """騎在坐騎上：坐騎後面 → 縮小的角色坐在鞍上 → 坐騎前面（蓋住腿，看起來坐在上面）"""
        m = self.mount
        p.save()
        lift = self.mount_skill_lift()
        if lift:                                                 # v1.50 小技能：跳高高、飛高高
            p.translate(0, -lift)
        if m.get("kind") == "water" and self.mount_skill_phase() is not None:
            self.paint_splash(p, self.mount_skill_phase())       # v1.50 小技能：濺水花
        if self.mount_skill_phase() is not None and self.mount_skill_fancy():
            self.paint_skill_ring(p, self.mount_skill_phase())   # v1.51 小技能第二段：多一圈光
        if m.get("kind") == "fly":                               # 飛行坐騎：在空中慢慢上下浮動
            p.translate(0, SIZE / 64 * 2.5 * math.sin(self.frame * 0.07))
        if m.get("kind") == "water":                             # 水上坐騎：底下有小水波
            self.paint_ripples(p)
        night_glow = self.jelly_glow_on()
        if night_glow:                                           # v1.56 水母夜燈：天黑後光變亮（坐騎後面一圈光暈）
            self.paint_jelly_glow(p, behind=True)
        self.paint_mount(p, "back")
        k = float(m.get("rider_scale", 0.7))
        seat = SIZE * float(m.get("seat", 40)) / 64 + self.mount_bob()
        dx = SIZE * float(m.get("rider_dx", 0)) / 64 * (1 if self.direction > 0 else -1)
        p.save()
        p.translate(SIZE / 2 + dx, seat)
        p.scale(k, k)
        p.translate(-SIZE / 2, -SIZE)
        self.paint_character(p, oy=oy)
        p.restore()
        self.paint_mount(p, "front")
        if self.alpaca_warm_on():                                # v1.58 羊駝毛毯暖呼呼：身上蓋一條小毛毯
            self.paint_alpaca_blanket(p, seat, k, dx)
        if self.chorus_on():                                     # v1.52 坐騎打呼合唱：寵物頭上也冒小哈欠
            self.paint_chorus(p, seat, k, dx)
        if self.steam_on():                                      # v1.54 小火車整點報時：煙囪冒一大團蒸汽
            self.paint_chime_steam(p)
        if night_glow:                                           # v1.56 水母夜燈：旁邊飄幾顆小光點
            self.paint_jelly_glow(p, behind=False)
        if self.lotus_rain_on():                                 # v1.57 荷葉小舟下雨天：葉子上的小水珠變多
            self.paint_lotus_rain(p)
        p.restore()

    # ---------- v1.58 羊駝毛毯暖呼呼 ----------
    def alpaca_warm_on(self):
        """15 度以下騎著捲毛羊駝：身上蓋一條羊駝毛毯，不會冷到發抖"""
        return (bool(S["alpaca_blanket"]) and bool(self.mount) and self.mount.get("id") in ALPACA_WARM_MOUNTS
                and self.temperature is not None and self.temperature < ALPACA_WARM_TEMP)

    def paint_alpaca_blanket(self, p, seat, k, dx):
        """原創的紅橘青綠條紋小毛毯，從肩膀披到腿上，底下一排奶油色流蘇"""
        s = SIZE / 64
        cx = SIZE / 2 + dx
        top, bot = seat - SIZE * k * 0.5, seat + 2 * s
        w = SIZE * k * 0.72
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath(QPointF(cx - w * 0.32, top))
        path.quadTo(QPointF(cx, top - 3 * s), QPointF(cx + w * 0.32, top))
        path.lineTo(QPointF(cx + w / 2, bot))
        path.lineTo(QPointF(cx - w / 2, bot))
        path.closeSubpath()
        p.setPen(QPen(QColor(140, 50, 40), max(1.0, s)))
        p.setBrush(QColor(214, 84, 70))
        p.drawPath(path)
        for n, col in enumerate((QColor(244, 170, 70), QColor(60, 150, 150), QColor(250, 240, 220))):
            y = top + (bot - top) * (0.3 + n * 0.2)
            frac = 0.32 + (0.5 - 0.32) * (y - top) / max(1.0, bot - top)
            p.setPen(QPen(col, max(1.0, 1.4 * s)))
            p.drawLine(QPointF(cx - w * frac + s, y), QPointF(cx + w * frac - s, y))
        p.setPen(QPen(QColor(250, 240, 220), max(1.0, s)))
        x = cx - w / 2 + 2 * s
        while x < cx + w / 2 - s:
            p.drawLine(QPointF(x, bot), QPointF(x, bot + 2 * s))
            x += 3 * s
        p.restore()

    # ---------- v1.57 荷葉小舟下雨天 ----------
    def lotus_rain_on(self):
        """下雨（或雷雨）時騎著荷葉小舟：葉面上多幾顆小水珠滾來滾去"""
        return (bool(S["lotus_rain"]) and bool(self.mount) and self.mount.get("id") in LOTUS_RAIN_MOUNTS
                and self.weather_on() and getattr(self, "sky", None) in ("rain", "storm"))

    def paint_lotus_rain(self, p):
        """六顆原創的小水珠在荷葉兩邊滾來滾去，偶爾一圈小漣漪（雨滴打在葉子上）"""
        s = SIZE / 64
        y0 = SIZE * 50 / 64 + self.mount_bob()
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        for n, (bx, by) in enumerate(((10, 0), (16, 3), (22, -1), (44, 1), (50, -2), (55, 2))):
            x = (bx + 3 * math.sin(self.frame * 0.06 + n * 1.3)) * s
            y = y0 + by * s
            r = (1.6 + 0.5 * (n % 2)) * s
            p.setPen(QPen(QColor(120, 180, 220), max(1.0, 0.6 * s)))
            p.setBrush(QColor(200, 236, 252, 230))
            p.drawEllipse(QPointF(x, y), r, r * 0.85)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255))
            p.drawEllipse(QPointF(x - r * 0.35, y - r * 0.35), r * 0.3, r * 0.3)
        ph = (self.frame % 40) / 40                              # 雨滴打在葉子上的小漣漪
        rx = (20 + (self.frame // 40) * 13 % 28) * s
        p.setPen(QPen(QColor(220, 245, 255, int(220 * (1 - ph))), max(1.0, 0.7 * s)))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(rx, y0 - 2 * s), (1 + 4 * ph) * s, (0.5 + 1.6 * ph) * s)
        p.restore()

    # ---------- v1.57 週末模式 ----------
    def weekend_lazy_on(self, day=None):
        """週六、週日（設定 weekend_lazy 開著）"""
        return bool(S["weekend_lazy"]) and (day or datetime.date.today()).weekday() >= 5

    def weekend_lazy_move(self, day=None, rnd=None):
        """週末偶爾挑一個懶散的動作（躺著、坐著發呆、看書、喝茶）；不是週末或沒抽中 → None"""
        if not self.weekend_lazy_on(day) or (rnd or random).random() >= WEEKEND_LAZY_CHANCE:
            return None
        acts = [a for a in WEEKEND_LAZY_ACTS if self.action(a) and a != self.state]   # v1.58 不要做完又馬上做同一個
        return (rnd or random).choice(acts) if acts else None

    # ---------- v1.57 專注連續天數 ----------
    def focus_streak_now(self):
        """現在連續專注幾天（30 秒內算過就直接用）"""
        if not S["focus_streak"]:
            return 0
        now = time.time()
        if now - self.streak_cache[0] > 30:
            self.streak_cache = (now, focus_streak(load_json(STATE_FILE, {})))
        return self.streak_cache[1]

    def paint_focus_streak(self, p):
        """專注時，連續 2 天以上：頭的左上方一朵原創的像素小火焰＋天數"""
        if not self.focusing() or self.hatch:
            return
        n = self.focus_streak_now()
        if n < FOCUS_STREAK_MIN:
            return
        fx = self.fx_layer()
        q = QPainter(fx)
        flick = (self.frame // 6) % 2
        x0, y0 = 4, 4
        pal = FLAME_PALETTES[streak_color(n)]                    # v1.58 連續 7 天變藍色、30 天變金色
        for yy, (a, b, ci) in enumerate(((3, 3, 0), (2, 4, 1), (2 - flick, 4, 2), (1, 5, 3), (1, 5, 4), (1, 5, 4), (2, 4, 5))):
            for xx in range(a, b + 1):
                q.setPen(QColor(*pal[ci]))
                q.drawPoint(x0 + xx, y0 + yy)
        q.setPen(QColor(255, 244, 180))
        q.drawPoint(x0 + 3, y0 + 4)
        q.end()
        self.draw_fx(p, fx)
        p.save()
        font = QFont("Arial", 1, QFont.Bold)
        font.setPixelSize(max(9, int(SIZE * 0.13)))
        p.setFont(font)
        tx, ty = SIZE * 11 / 64, -TOP + SIZE * 3 / 64
        p.setPen(QColor(60, 40, 30, 200))
        p.drawText(QRectF(tx + 1, ty + 1, SIZE * 0.4, SIZE * 0.16), Qt.AlignLeft | Qt.AlignVCenter, str(n))
        p.setPen(QColor(255, 200, 90))
        p.drawText(QRectF(tx, ty, SIZE * 0.4, SIZE * 0.16), Qt.AlignLeft | Qt.AlignVCenter, str(n))
        p.restore()

    # ---------- v1.57 泡泡飄過 ----------
    def check_float_bubble(self, now=None, rnd=None, day=None):
        """每分鐘看一次：偶爾有一顆大肥皂泡從螢幕下面飄上來（一天最多 3 顆、桌面上一次只有一顆、專注和全螢幕時不出現）"""
        if (not S["float_bubbles"] or self.float_bubble is not None or self.hatch or self.fs_hidden
                or self.focusing() or self.state in ("drag", "fall", "faint")):
            return None
        normal_left = quest_progress("bubble_pop", day=day) < BUBBLE_PER_DAY
        gold_left = bool(S["rare_bubble"]) and quest_progress("gold_bubble", day=day) < RARE_BUBBLE_PER_DAY
        if not normal_left and not gold_left:
            return None
        r = rnd or random
        if r.random() >= BUBBLE_CHANCE:
            return None
        gold = gold_left and r.random() >= 1 - RARE_BUBBLE_CHANCE      # v1.58 稀有泡泡：偶爾是金色的
        if not gold and not normal_left:
            return None
        self.float_bubble = FloatBubble(self, rnd=rnd, gold=gold)
        self.float_bubble.day = day
        self.float_bubble.show()
        return self.float_bubble

    def bump_day(self, key, day=None):
        """今天的次數 +1（day 是測試用的指定日期）"""
        if day is None or day == datetime.date.today():
            bump_daily(key)
        else:
            st = load_json(STATE_FILE, {})
            dd = st.get("daily", {}) if st.get("daily", {}).get("date") == day.isoformat() else {"date": day.isoformat()}
            dd[key] = dd.get(key, 0) + 1
            st["daily"] = dd
            save_json(STATE_FILE, st)

    def pop_float_bubble(self, day=None, gold=False):
        """點破泡泡：晶石 +1（一天最多 3 顆）；v1.58 金色的稀有泡泡 +3（一天最多 1 顆）。回傳得到幾顆晶石"""
        key, cap, g = ("gold_bubble", RARE_BUBBLE_PER_DAY, RARE_BUBBLE_GEMS) if gold else ("bubble_pop", BUBBLE_PER_DAY, BUBBLE_GEMS)
        if quest_progress(key, day=day) >= cap:
            return 0
        self.bump_day(key, day)
        st = load_json(STATE_FILE, {})
        st["gems"] = int(st.get("gems", 0) or 0) + g
        save_json(STATE_FILE, st)
        if self.state in ("idle", "walk") and not self.mount:
            self.set_state("happy", 1.5 if gold else 1.0)
        if S["chatter_enabled"]:
            if gold:
                self.speak(f"哇！是金色的稀有泡泡！晶石 +{g}", 4)
            else:
                self.speak(f"啵！點破一顆泡泡，晶石 +{g}（今天第 {quest_progress('bubble_pop', day=day)} 顆）", 3)
        return g

    # ---------- v1.56 水母夜燈 ----------
    def jelly_glow_on(self, now=None):
        """騎著發光水母、天黑以後（日落後）：光變亮一點、旁邊飄小光點"""
        return (bool(S["jelly_nightlight"]) and bool(self.mount) and self.mount.get("id") in NIGHTLIGHT_MOUNTS
                and self.is_dark(now))

    def paint_jelly_glow(self, p, behind=True):
        """behind：傘後面一圈淡淡的紫色光暈（一亮一暗）；不是 behind：五顆原創的小光點繞著水母慢慢往上飄"""
        s = SIZE / 64
        cx, cy = SIZE / 2, SIZE * 34 / 64 + self.mount_bob()
        pulse = 0.5 + 0.5 * math.sin(self.frame * 0.08)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        if behind:
            for r, a in ((30, 40), (24, 60), (18, 80)):
                p.setBrush(QColor(200, 180, 255, int(a * (0.6 + 0.4 * pulse))))
                p.drawEllipse(QPointF(cx, cy), r * s, r * s * 0.8)
        else:
            for n in range(5):
                ph = (self.frame * 0.6 + n * 37) % 120 / 120
                x = cx + math.sin(n * 1.7 + self.frame * 0.03) * (18 + n * 3) * s
                y = cy + (14 - 40 * ph) * s
                a = int(230 * math.sin(ph * math.pi))
                p.setBrush(QColor(170, 240, 250, a))
                p.drawEllipse(QPointF(x, y), 1.6 * s, 1.6 * s)
                p.setBrush(QColor(255, 255, 255, a))
                p.drawEllipse(QPointF(x, y), 0.7 * s, 0.7 * s)
        p.restore()

    # ---------- v1.54 小火車整點報時 ----------
    def steam_on(self, now=None):
        return bool(self.mount) and (now or time.time()) < getattr(self, "steam_until", 0.0)

    def paint_chime_steam(self, p):
        """煙囪上面「噗～」冒出一大團白色蒸汽，一邊長大一邊往上飄、變淡"""
        u = 1 - max(0.0, getattr(self, "steam_until", 0.0) - time.time()) / STEAM_SECS
        cx = SIZE * (52 / 64 if self.direction > 0 else 12 / 64)
        cy = SIZE * 14 / 64 + self.mount_bob()
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(max(0.0, min(1.0, (1 - u) * 1.8)))
        p.setPen(QPen(QColor(196, 200, 214), max(1.0, SIZE / 64)))
        p.setBrush(QColor(250, 250, 255))
        for n, (dx, dy, k) in enumerate(((0, 0, 1.0), (-0.07, -0.06, 0.8), (0.07, -0.08, 0.85), (0, -0.15, 0.7))):
            r = SIZE * (0.05 + 0.08 * u) * k
            p.drawEllipse(QPointF(cx + dx * SIZE * (1 + u), cy + dy * SIZE * (1 + u) - u * SIZE * 0.18), r, r)
        p.restore()

    def check_train_chime(self, now=None):
        """每分鐘看一次：騎著蒸汽小火車頭、剛過整點（10 分鐘內）而且這個整點還沒報過 → 冒蒸汽、說現在幾點。
        晚上 23 點到早上 8 點不報；專注、全螢幕、換場、拖曳時不報。回傳說的話（沒報 → None）"""
        now = now or datetime.datetime.now()
        if (not S["train_chime"] or not S["mounts_enabled"] or not self.mount or self.mount.get("id") not in CHIME_MOUNTS
                or self.hatch or self.fs_hidden or self.focusing() or self.state in ("drag", "fall", "faint")):
            return None
        if now.minute >= CHIME_WINDOW:
            return None
        qs, qe = CHIME_QUIET
        if now.hour >= qs or now.hour < qe:
            return None
        key = now.strftime("%Y-%m-%d %H")
        if getattr(self, "chime_hour", "") == key:
            return None
        self.chime_hour = key
        self.steam_until = time.time() + STEAM_SECS
        h12 = now.hour % 12 or 12
        part = "早上" if now.hour < 12 else ("下午" if now.hour < 18 else "晚上")
        text = f"嘟嘟～{part} {h12} 點到站了！" + ("記得吃午餐喔～" if now.hour == 12 else "起來動一動吧～" if now.hour % 3 == 0 else "")
        self.speak(text, 4)
        return text

    # ---------- v1.55 車站章集點 ----------
    def stamp_total(self):
        try:
            return int(self.adv.get("stamps_total", 0) or 0)
        except (TypeError, ValueError):
            return 0

    def check_train_stamp(self, day=None):
        """每分鐘看一次：今天第一次騎著蒸汽小火車頭 → 蓋一個原創的車站章；每集滿 7 個送晶石。回傳說的話（沒蓋 → None）"""
        day = day or datetime.date.today()
        if (not S["train_stamps"] or not S["mounts_enabled"] or not self.mount or self.mount.get("id") not in STAMP_MOUNTS
                or self.hatch or self.fs_hidden or self.state in ("drag", "fall", "faint")):
            return None
        if self.adv.get("stamp_day") == day.isoformat():
            return None
        n = self.stamp_total() + 1
        self.adv["stamp_day"] = day.isoformat()
        self.adv["stamps_total"] = n
        self.save_adv()
        self.codex_add("stamp:first")
        station = STATION_NAMES[(n - 1) % len(STATION_NAMES)]
        k = (n - 1) % STAMP_GOAL + 1
        if k == STAMP_GOAL:
            st = load_json(STATE_FILE, {})
            st["gems"] = int(st.get("gems", 0)) + STAMP_GEMS
            save_json(STATE_FILE, st)
            text = f"嘟嘟～抵達「{station}」！\n車站章集滿 {STAMP_GOAL} 個了，晶石 +{STAMP_GEMS}"
            self.fanfare(station_stamp_pm(n, 64), text)
        else:
            text = f"嘟嘟～抵達「{station}」，蓋一個車站章！（{k} / {STAMP_GOAL}）"
            if not self.focusing():
                self.speak(text, 4)
        return text

    # ---------- v1.55 紙條回信 ----------
    def letters_to_reply(self, day=None):
        """今天紙鶴送來幾張紙條還沒回"""
        return max(0, quest_progress("find_letter", day=day) - quest_progress("letter_reply", day=day))

    def reply_letter(self):
        """回一封信：寵物摺一隻小紙鶴，往右上角飛走（只是動畫，不會寄出任何東西）"""
        if self.letters_to_reply() <= 0 or self.hatch or self.reply_crane_on():
            return False
        bump_daily("letter_reply")
        self.reply_until = time.time() + REPLY_SECS
        if self.state in ("idle", "walk"):
            self.set_state("happy", 1.2)
        n = self.letters_replied() + 1                           # v1.56 紙鶴回信收藏：回過幾封收進冒險圖鑑
        self.adv["letters_replied"] = n
        self.save_adv()
        self.codex_add("reply:first")
        self.speak(f"摺好一隻小紙鶴，飛去送回信囉～謝謝你的紙條！（一共回了 {n} 封）", 4)
        if n >= LETTER_GOAL:
            self.check_letter_prize()
        return True

    def letters_replied(self):
        """v1.56 一共回過幾封信給紙鶴（壞掉的數字當 0）"""
        try:
            return max(0, int(self.adv.get("letters_replied", 0) or 0))
        except (TypeError, ValueError):
            return 0

    def check_letter_prize(self):
        """v1.56 回信滿 10 封：送一疊原創的「紙鶴信紙」（只送一次）"""
        if self.letters_replied() < LETTER_GOAL or LETTER_PRIZE not in self.acc_items or LETTER_PRIZE in self.inventory():
            return False
        self.collect_gift(LETTER_PRIZE)
        self.fanfare(self.acc_items[LETTER_PRIZE]["pm"],
                     f"回給紙鶴的信滿 {LETTER_GOAL} 封了！\n送你一疊「{self.acc_items[LETTER_PRIZE]['name']}」（右鍵 → 背包 可以拿在手上）")
        return True

    def reply_crane_on(self, now=None):
        return (now or time.time()) < getattr(self, "reply_until", 0.0)

    def paint_reply_crane(self, p):
        """小紙鶴從寵物手邊拍著翅膀往右上角飛走，越飛越小、越淡"""
        u = 1 - max(0.0, getattr(self, "reply_until", 0.0) - time.time()) / REPLY_SECS
        x = SIZE * (0.62 + 0.42 * u)
        y = SIZE * 0.5 - (SIZE * 0.55 + TOP) * u ** 1.2
        k = SIZE / 64 * (1.0 - 0.45 * u)
        flap = math.sin(u * 40) * 4 * k
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(max(0.0, min(1.0, (1 - u) * 2.5)))
        p.setPen(QPen(QColor(150, 130, 100), max(1.0, 0.8 * k)))
        p.setBrush(QColor(250, 244, 226))
        p.drawPolygon(QPolygonF([QPointF(x - 7 * k, y + 1 * k), QPointF(x + 7 * k, y - 1 * k), QPointF(x + 1 * k, y + 4 * k)]))
        p.setBrush(QColor(236, 228, 206))
        p.drawPolygon(QPolygonF([QPointF(x - 2 * k, y), QPointF(x + 2 * k, y), QPointF(x - 3 * k, y - 7 * k - flap)]))
        p.setBrush(QColor(250, 244, 226))
        p.drawPolygon(QPolygonF([QPointF(x - 1 * k, y + 1 * k), QPointF(x + 3 * k, y + 1 * k), QPointF(x + 2 * k, y - 8 * k + flap)]))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(220, 70, 60))
        p.drawEllipse(QPointF(x + 7 * k, y - 2 * k), 1.0 * k, 1.0 * k)
        p.restore()

    def chorus_on(self, now=None):
        return bool(self.mount) and (now or time.time()) < getattr(self, "chorus_until", 0.0)

    def paint_chorus(self, p, seat, k, dx):
        """跟著打哈欠：寵物頭旁邊冒出一個小小的「呵～」泡泡和兩個慢慢往上飄的 z"""
        u = 1 - max(0.0, getattr(self, "chorus_until", 0.0) - time.time()) / CHORUS_SECS
        hx = SIZE / 2 + dx + SIZE * 0.28 * k * (1 if self.direction > 0 else -1)
        hy = seat - SIZE * k * 0.95
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(max(0.0, min(1.0, (1 - u) * 1.6)))
        p.setPen(QPen(QColor(120, 140, 180), max(1.0, SIZE / 64)))
        p.setBrush(QColor(250, 252, 255, 220))
        r = SIZE * 0.07 * (0.6 + 0.6 * min(1.0, u * 3))
        p.drawEllipse(QPointF(hx, hy), r, r * 0.8)
        p.setPen(QPen(QColor(90, 100, 140), max(1.0, SIZE / 48)))
        for n in range(2):
            zx = hx + SIZE * (0.06 + 0.05 * n) * (1 if self.direction > 0 else -1)
            zy = hy - SIZE * (0.06 + 0.08 * n) - SIZE * 0.08 * u
            z = SIZE * 0.025 * (1 + n * 0.4)
            p.drawLine(QPointF(zx - z, zy - z), QPointF(zx + z, zy - z))
            p.drawLine(QPointF(zx + z, zy - z), QPointF(zx - z, zy + z))
            p.drawLine(QPointF(zx - z, zy + z), QPointF(zx + z, zy + z))
        p.restore()

    def maybe_snore_chorus(self, now=None, rnd=None):
        """v1.52 坐騎打呼合唱：騎著會打呼的坐騎停下來時，寵物偶爾也跟著打一個小哈欠（90 秒內最多一次）"""
        if (not S["snore_chorus"] or not self.mount or self.mount.get("id") not in SNORE_MOUNTS or self.state != "idle"
                or self.hatch or self.focusing()):
            return False
        now = now or time.time()
        if now - getattr(self, "chorus_last", 0.0) < CHORUS_COOLDOWN:
            return False
        if (rnd or random).random() >= CHORUS_CHANCE:
            return False
        self.chorus_last = now
        self.chorus_until = now + CHORUS_SECS
        if S["chatter_enabled"]:
            line = {"gecko": "呼啊～（大烏龜在打呼，大蛇丸也跟著打了個小哈欠）",
                    "cat": "喵啊～（被大烏龜傳染，打了一個小哈欠）",
                    "tooth": "齒不睡覺…可是聽牠打呼，也跟著打了個小哈欠"}.get(self.character, "呼啊～")
            self.speak(line, CHORUS_SECS)
        self.update()
        return True

    # ---------- v1.53 海邊尋寶、紙鶴信差 ----------
    def ride_find_kind(self):
        """現在騎的坐騎會撿到什麼：水上的 → 小貝殼、大紙鶴 → 小紙條、其他 → 沒有"""
        if not self.mount:
            return None
        if self.mount.get("id") in LETTER_MOUNTS:
            return "letter"
        if (self.mount.get("id") in LOTUS_SEED_MOUNTS and S["lotus_seeds"]
                and quest_progress("find_lotus") < RIDE_FINDS["lotus"]["per_day"]):
            return "lotus"                                      # v1.58 荷葉採蓮子：今天還沒採滿就先漂蓮蓬
        if self.mount.get("kind") == "water":
            return "shell"
        return None

    def check_ride_finds(self, now=None, rnd=None, day=None):
        """每分鐘看一次：騎著水上坐騎偶爾漂來小貝殼、騎著大紙鶴偶爾飄下小紙條（一天有上限、桌面上一次只有一個）"""
        kind = self.ride_find_kind()
        if (not kind or not S["mounts_enabled"] or not S[RIDE_FINDS[kind]["setting"]] or self.ride_find is not None
                or self.hatch or self.fs_hidden or self.focusing() or self.state in ("drag", "fall", "faint")):
            return None
        if quest_progress(f"find_{kind}", day=day) >= RIDE_FINDS[kind]["per_day"]:
            return None
        if (rnd or random).random() >= RIDE_FINDS[kind]["chance"]:
            return None
        self.ride_find = RideFind(self, kind)
        self.ride_find.day = day
        self.ride_find.show()
        if S["chatter_enabled"]:
            self.speak({"shell": "咦？水上漂來一個小貝殼！", "lotus": "咦？荷葉旁邊漂來一顆蓮蓬！"}.get(
                kind, f"「{self.mount['name']}」好像帶了一張小紙條回來…"), 4)
        return self.ride_find

    def letter_text(self, day=None):
        """紙鶴信差的小紙條：一半是今天的日語單字，一半是一句小提醒（同一天、同一張都一樣）"""
        day = day or datetime.date.today()
        n = quest_progress("find_letter", day=day)
        rng = random.Random(day.toordinal() * 7 + n)
        words = words_for_day(day) if S["jlpt_enabled"] else []
        if words and rng.random() < 0.5:
            w = rng.choice(words)
            return f"小紙條上寫著：今天的單字「{w['word']}」（{w['reading']}）是「{w['meaning']}」"
        return "小紙條上寫著：" + rng.choice(LETTER_TIPS)

    def collect_ride_find(self, kind, day=None, pattern=None):
        """點一下收下：晶石＋冒險圖鑑；同一個只算一次。回傳得到幾顆晶石
        pattern：v1.54 貝殼收藏冊，這顆貝殼是哪一種花色"""
        w = self.ride_find
        if pattern is None:
            pattern = getattr(w, "pattern", "pink") if w is not None else "pink"
        day = day or (getattr(w, "day", None) if w is not None else None)
        if kind not in RIDE_FINDS or quest_progress(f"find_{kind}", day=day) >= RIDE_FINDS[kind]["per_day"]:
            return 0
        text = self.letter_text(day) if kind == "letter" else ""
        self.bump_day(f"find_{kind}", day)
        if kind == "lotus":                                     # v1.58 荷葉採蓮子：得到食材「蓮子」
            self.add_ingredient("lotus_seed")
            self.codex_add("find:lotus")
            if self.state in ("idle", "walk") and not self.mount:
                self.set_state("happy", 1.2)
            self.speak(f"採到一顆蓮蓬！剝出「蓮子」放進食材袋（今天第 {quest_progress('find_lotus', day=day)} 顆）\n"
                       "丟進料理鍋可以煮蓮子湯（右鍵 → 冒險 → 料理鍋）", 6)
            return 0
        g = RIDE_FINDS[kind]["gems"]
        st = load_json(STATE_FILE, {})
        st["gems"] = int(st.get("gems", 0)) + g
        save_json(STATE_FILE, st)
        self.adv[f"{kind}s"] = int(self.adv.get(f"{kind}s", 0)) + 1
        self.save_adv()
        self.codex_add(f"find:{kind}")
        new_kind = False
        if kind == "shell":                                     # v1.54 貝殼收藏冊：記下花色
            pattern = pattern if pattern in SHELL_KINDS else "pink"
            new_kind = self.codex_add(f"shell:{pattern}")
            sk = self.adv.get("shell_kinds") if isinstance(self.adv.get("shell_kinds"), dict) else {}
            sk[pattern] = int(sk.get(pattern, 0) or 0) + 1
            self.adv["shell_kinds"] = sk
            self.save_adv()
        if self.state in ("idle", "walk"):
            self.set_state("happy", 1.2)
        if kind == "shell":
            nm = SHELL_KINDS[pattern]["name"]
            extra = f"\n新的花色！收進貝殼收藏冊（{len(self.shell_kinds_got())} / {len(SHELL_KINDS)} 種）" if new_kind else ""
            self.speak(f"撿到一個{nm}！晶石 +{g}（今天第 {quest_progress('find_shell', day=day)} 個）{extra}", 5)
            if new_kind:
                self.check_shell_prize()
        else:
            self.speak(f"{text}\n晶石 +{g}（想回信：右鍵 → 坐騎 → 回一封信）", 8)
        return g

    def check_shell_prize(self):
        """v1.55 貝殼收藏冊集齊 4 種花色：送一條原創的「四色貝殼項鍊」（只送一次）"""
        if (len(self.shell_kinds_got()) < len(SHELL_KINDS) or SHELL_PRIZE not in self.acc_items
                or SHELL_PRIZE in self.inventory()):
            return False
        self.collect_gift(SHELL_PRIZE)
        self.fanfare(self.acc_items[SHELL_PRIZE]["pm"],
                     f"貝殼收藏冊 {len(SHELL_KINDS)} 種花色都集齊了！\n送你一條「{self.acc_items[SHELL_PRIZE]['name']}」（右鍵 → 背包 可以戴上）")
        return True

    def shell_kinds_got(self):
        """v1.54 貝殼收藏冊：已經撿過哪幾種花色"""
        cx = self.adv.get("codex", {}) if isinstance(self.adv.get("codex"), dict) else {}
        return [k for k in SHELL_KINDS if f"shell:{k}" in cx]

    def shell_count(self, kind):
        sk = self.adv.get("shell_kinds")
        try:
            return int(sk.get(kind, 0)) if isinstance(sk, dict) else 0
        except (TypeError, ValueError):
            return 0

    # ---------- v1.53 坐騎合照 ----------
    def photo_dir(self):
        """合照存在「圖片」資料夾裡的「大蛇丸合照」（找不到圖片資料夾就放在家目錄）"""
        if PHOTO_DIR_OVERRIDE:
            return Path(PHOTO_DIR_OVERRIDE)
        base = QStandardPaths.writableLocation(QStandardPaths.PicturesLocation) or str(Path.home())
        return Path(base) / "大蛇丸合照"

    def mount_photo(self, mid, folder=None, when=None, bg="paper"):
        """把寵物騎著這隻坐騎的樣子畫成一張 PNG（只畫寵物自己，不截螢幕）。回傳存好的路徑，沒存成功 → None
        bg：v1.54 合照相簿的背景（paper 相紙／meadow 草原／beach 海邊／stars 星空）"""
        ms = mount_state()
        m = next((x for x in self.mount_catalog if x["id"] == mid), None)
        if not m or mid not in ms["owned"]:
            return None
        return self.save_photo(m, folder, when, bg)

    def pet_photo(self, folder=None, when=None, bg="paper"):
        """v1.54 拍照模式：把寵物現在的樣子（騎著坐騎就連坐騎一起）存成一張 PNG。只畫寵物自己，不截螢幕"""
        return self.save_photo(self.mount, folder, when, bg)

    @staticmethod
    def paint_photo_bg(p, w, h, bg):
        """v1.54 合照的背景（全部用程式畫的原創小風景）；回傳字的顏色"""
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        ground = h - SIZE // 3 - 4
        if bg == "meadow":                                    # 草原：淡藍天空、白雲、綠草地、小黃花
            p.fillRect(QRectF(0, 0, w, h), QColor(190, 226, 250))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 240, 150))
            p.drawEllipse(QPointF(w * 0.84, h * 0.16), SIZE * 0.12, SIZE * 0.12)
            p.setBrush(QColor(255, 255, 255))
            for cx, cy in ((w * 0.2, h * 0.14), (w * 0.55, h * 0.1)):
                for dx, r in ((-0.06, 0.06), (0, 0.08), (0.07, 0.055)):
                    p.drawEllipse(QPointF(cx + dx * SIZE, cy), r * SIZE, r * SIZE * 0.8)
            p.setBrush(QColor(140, 204, 110))
            p.drawRect(QRectF(0, ground - SIZE * 0.12, w, h))
            p.setBrush(QColor(110, 180, 90))
            for n in range(9):
                p.drawEllipse(QPointF(w * (n + 0.5) / 9, ground - SIZE * 0.12), SIZE * 0.1, SIZE * 0.035)
            p.setBrush(QColor(255, 220, 90))
            for n in range(7):
                p.drawEllipse(QPointF(w * ((n * 0.37) % 1.0), ground + SIZE * (0.02 + 0.04 * (n % 3))), 2, 2)
            col = QColor(70, 90, 50)
        elif bg == "beach":                                   # 海邊：天空、藍色海、白浪、沙灘、小貝殼
            p.fillRect(QRectF(0, 0, w, h), QColor(200, 232, 252))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(92, 170, 228))
            p.drawRect(QRectF(0, h * 0.42, w, h))
            p.setPen(QPen(QColor(255, 255, 255), 1.5))
            p.setBrush(Qt.NoBrush)
            for n in range(8):
                p.drawArc(QRectF(w * n / 8, h * 0.5, w / 10, 6), 0, 180 * 16)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(244, 224, 176))
            p.drawRect(QRectF(0, ground - SIZE * 0.1, w, h))
            p.setBrush(QColor(250, 196, 206))
            p.drawEllipse(QPointF(w * 0.12, ground + SIZE * 0.06), 4, 3)
            p.drawEllipse(QPointF(w * 0.9, ground + SIZE * 0.02), 3, 2.5)
            col = QColor(90, 70, 50)
        elif bg == "stars":                                   # 星空：深藍夜空、小星星、彎彎的月亮
            p.fillRect(QRectF(0, 0, w, h), QColor(36, 44, 86))
            p.setPen(Qt.NoPen)
            for n in range(28):
                a = 110 + (n * 53) % 140
                p.setBrush(QColor(255, 250, 220, a))
                x, y = w * ((n * 0.618) % 1.0), (h - SIZE // 3) * ((n * 0.371) % 1.0)
                p.drawEllipse(QPointF(x, y), 1.2 + (n % 3) * 0.4, 1.2 + (n % 3) * 0.4)
            p.setBrush(QColor(255, 236, 160))
            p.drawEllipse(QPointF(w * 0.82, h * 0.16), SIZE * 0.09, SIZE * 0.09)
            p.setBrush(QColor(36, 44, 86))
            p.drawEllipse(QPointF(w * 0.82 + SIZE * 0.04, h * 0.16 - SIZE * 0.02), SIZE * 0.08, SIZE * 0.08)
            p.setBrush(QColor(60, 70, 120))
            p.drawRect(QRectF(0, ground - SIZE * 0.08, w, h))
            col = QColor(240, 230, 200)
        else:                                                 # 奶油色的相紙
            p.fillRect(QRectF(0, 0, w, h), QColor(250, 244, 228))
            col = QColor(110, 80, 50)
        p.restore()
        return col

    def save_photo(self, m, folder=None, when=None, bg="paper"):
        """畫一張照片：m＝騎著的坐騎（None＝只有寵物自己），存成 PNG。回傳路徑，存不成 → None"""
        bg = bg if bg in PHOTO_BGS else "paper"
        keep = (self.mount, self.mount_pms, self.state, getattr(self, "skill_t0", 0.0), getattr(self, "chorus_until", 0.0),
                getattr(self, "steam_until", 0.0))
        scale = 3
        w, h = SIZE * 2, SIZE + TOP + SIZE // 3
        img = QImage(w * scale, h * scale, QImage.Format_ARGB32)
        img.fill(QColor(250, 244, 228))
        try:
            self.mount, self.mount_pms = (m, load_mount_pixmaps(m)) if m else (None, {})
            self.state, self.skill_t0, self.chorus_until, self.steam_until = "idle", 0.0, 0.0, 0.0
            p = QPainter(img)
            p.scale(scale, scale)
            col = self.paint_photo_bg(p, w, h, bg)
            p.setPen(QPen(QColor(176, 136, 80), 2))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(3, 3, w - 6, h - 6))
            p.save()
            p.translate((w - SIZE) / 2, TOP * 0.6)
            if m:
                self.paint_ridden(p)
            else:
                self.paint_character(p)
            p.restore()
            font = QFont()
            font.setFamilies(["Microsoft JhengHei", "Noto Sans CJK TC", "PingFang TC"])
            font.setPixelSize(max(9, SIZE // 9))
            p.setFont(font)
            p.setPen(col)
            stamp = (when or datetime.datetime.now()).strftime("%Y-%m-%d")
            p.drawText(QRectF(0, h - SIZE // 3 + 2, w, SIZE // 3 - 6), Qt.AlignCenter,
                       f"{char_name(self.character)}" + (f" ＆ {m['name']}" if m else "") + f"　{stamp}")
            p.end()
        finally:
            (self.mount, self.mount_pms, self.state, self.skill_t0, self.chorus_until, self.steam_until) = keep
        folder = Path(folder) if folder else self.photo_dir()
        name = f"{m['id'] if m else 'photo'}_{self.character}_{(when or datetime.datetime.now()).strftime('%Y%m%d_%H%M%S')}.png"
        try:
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / name
            n = 2
            while path.exists():                              # 同一秒拍兩張：不要蓋掉前一張
                path = folder / name.replace(".png", f"_{n}.png")
                n += 1
            if not img.save(str(path), "PNG"):
                return None
        except OSError:
            return None
        self.speak((f"跟「{m['name']}」的合照存好了！" if m else "喀嚓！照片存好了！") + f"\n在圖片資料夾的「{folder.name}」裡", 5)
        return str(path)

    # ---------- v1.53 倒數日加油 ----------
    def confetti_on(self, now=None):
        return (now or time.time()) < getattr(self, "confetti_until", 0.0)

    def paint_confetti(self, p):
        """倒數日當天：寵物身邊撒下一條一條彎彎的彩帶和小紙片"""
        left = getattr(self, "confetti_until", 0.0) - time.time()
        u = 1 - max(0.0, left) / CONFETTI_SECS
        cols = [QColor(250, 120, 140), QColor(255, 206, 80), QColor(120, 196, 255), QColor(150, 226, 130), QColor(200, 150, 240)]
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(max(0.0, min(1.0, left / 1.5)))
        for n in range(16):
            ph = (self.frame * 0.012 + n * 0.137) % 1.0
            x = SIZE * (0.05 + 0.9 * ((n * 0.383) % 1.0)) + math.sin(self.frame * 0.08 + n) * SIZE * 0.04
            y = -TOP + (SIZE + TOP) * ph
            col = cols[n % len(cols)]
            if n % 3 == 0:                                       # 彩帶：彎彎的一條
                p.setPen(QPen(col, max(1.5, SIZE / 40), Qt.SolidLine, Qt.RoundCap))
                p.setBrush(Qt.NoBrush)
                path = QPainterPath(QPointF(x, y))
                path.cubicTo(QPointF(x + SIZE * 0.05, y + SIZE * 0.04), QPointF(x - SIZE * 0.05, y + SIZE * 0.08),
                             QPointF(x, y + SIZE * 0.12))
                p.drawPath(path)
            else:                                                # 小紙片
                p.setPen(Qt.NoPen)
                p.setBrush(col)
                p.save()
                p.translate(x, y)
                p.rotate(self.frame * 6 + n * 40)
                p.drawRect(QRectF(-SIZE * 0.018, -SIZE * 0.01, SIZE * 0.036, SIZE * 0.02))
                p.restore()
        p.restore()
        return u

    def countdown_cheer(self, ups, today=None):
        """倒數日當天：撒彩帶＋放煙火；剩下最後 10% 的倒數日：回傳「最後衝刺」那一句"""
        if not S["countdown_cheer"]:
            return ""
        today = today or datetime.date.today()
        if any(k == 0 for _, k, _ in ups):
            self.confetti_until = time.time() + CONFETTI_SECS
            self.big_fireworks = False
            self.fireworks = FIREWORK_FRAMES
        sprint = []
        for name, days, date in ups:
            prog = countdown_progress(name, date, today)
            if days > 0 and prog is not None and prog >= 1 - SPRINT_LEFT:
                sprint.append(name)
        return f"「{'」、「'.join(sprint)}」只剩最後一點點了，最後衝刺！" if sprint else ""

    def paint_splash(self, p, u):
        """濺水花：一圈水滴往兩邊噴起來再落下"""
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(140, 200, 245, int(230 * (1 - u))))
        for i in range(8):
            side = -1 if i % 2 else 1
            k = 0.25 + 0.1 * (i // 2)
            x = SIZE / 2 + side * SIZE * (0.15 + 0.4 * u) * (1 + 0.3 * (i // 2))
            y = SIZE - SIZE * k * math.sin(u * math.pi) * 1.4
            p.drawEllipse(QPointF(x, y), SIZE * 0.035, SIZE * 0.045)
        p.restore()

    def paint_skill_ring(self, p, u):
        """小技能第二段：腳底往外擴散一圈金色的光環，旁邊轉著四顆小星星"""
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        a = int(230 * (1 - u))
        p.setPen(QPen(QColor(255, 214, 90, a), max(1.5, SIZE / 32)))
        p.setBrush(QColor(255, 240, 170, a // 4))
        r = SIZE * (0.25 + 0.45 * u)
        p.drawEllipse(QPointF(SIZE / 2, SIZE * 0.95), r, r * 0.3)
        p.setPen(QPen(QColor(255, 236, 150, a), max(1.0, SIZE / 48)))
        for k in range(4):
            ang = u * math.pi * 2 + k * math.pi / 2
            x, y = SIZE / 2 + math.cos(ang) * r, SIZE * 0.6 + math.sin(ang) * r * 0.5
            s_ = SIZE * 0.04
            p.drawLine(QPointF(x - s_, y), QPointF(x + s_, y))
            p.drawLine(QPointF(x, y - s_), QPointF(x, y + s_))
        p.restore()

    def paint_ripples(self, p):
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        for i in range(3):
            ph = ((self.frame * 0.04) + i / 3) % 1.0
            p.setPen(QPen(QColor(90, 170, 230, int(200 * (1 - ph))), max(1.0, SIZE / 64)))
            p.setBrush(Qt.NoBrush)
            w = SIZE * (0.5 + 0.5 * ph)
            p.drawEllipse(QPointF(SIZE / 2, SIZE - SIZE * 0.03), w / 2, SIZE * 0.05 * (0.6 + ph))
        p.restore()

    # ---------- 狀態機 ----------
    def set_state(self, state, seconds=None):
        self.state = state
        self.state_t = 0
        if seconds is None:
            seconds = random.uniform(2, 5)
        self.state_left = int(seconds * FPS)
        if state == "walk":
            self.direction = random.choice([-1, 1])
        elif state == "fall":
            self.fall_from = self.y()                # 從哪裡開始掉（算摔落傷害）

    # ---------- 角色專屬動作 ----------
    def actions(self):
        """目前角色有圖片的專屬動作（meta.json 的 actions）"""
        have = self.variants.get("base") or next(iter(self.variants.values()), {})
        return [a for a in self.meta.get("actions", []) if a.get("id") in have]

    def action(self, aid):
        return next((a for a in self.meta.get("actions", []) if a.get("id") == aid), None)

    def time_move(self, now=None):
        """時間感知：現在這個時段這隻角色比較常做的動作（有圖片的才算）；不是早上或晚上就回傳 None"""
        if not S["time_moves"]:
            return None
        period = time_period(now)
        if not period:
            return None
        have = {a["id"] for a in self.actions()}
        opts = [a for a in TIME_MOVES.get(self.character, {}).get(period, []) if a in have and a != self.state]
        return random.choice(opts) if opts else None

    def do_action(self, aid):
        a = self.action(aid)
        if not a or self.hatch or self.state in ("drag", "fall", "faint"):
            return False
        self.dismount()                                         # 要做動作（躺下、跳舞…）：先下來
        frames = a.get("frames", 4) * a.get("hold", 6)
        if a.get("once"):
            secs = frames / FPS + 0.7
        else:                                                   # 坐椅子、睡午覺這種慢動作：照 meta 寫的秒數
            secs = float(a["secs"]) if a.get("secs") else max(2.0, frames * 3 / FPS)
        self.set_state(aid, secs)
        self.idle_time = 0
        return True

    def choose_next(self):
        if self.state == "faint":
            self.revive()
            return
        if self.mount:                                              # 騎著坐騎：只散步或停下來看看
            if (self.game is not None or self.campfire is not None or self.pond is not None
                    or self.away_since is not None or self.idle_time > SLEEP_AFTER * FPS * self.sleepiness()):
                self.dismount()                                     # 要玩遊戲、休息、睡覺：先下來
            else:
                if self.state != "walk" and random.random() < 0.6:
                    self.set_state("walk", random.uniform(3, 7))
                else:
                    self.set_state("idle", random.uniform(1.5, 4))
                    self.face_cursor()
                    self.maybe_snore_chorus()                       # v1.52 大烏龜打呼時偶爾跟著打哈欠
                return
        if self.game is not None:                                   # 玩小遊戲：追紅點或在旁邊看
            if self.game["kind"] == "laser":
                self.set_state("chase", 99)
            else:
                self.set_state("idle", random.uniform(2, 4))
            return
        if self.campfire is not None:                               # 營火旁邊：繼續休息不亂跑
            self.set_state("idle" if self.meta.get("sleep_is_spin") else "sleep", random.uniform(4, 8))
            return
        if self.pond is not None:                                   # 在釣魚：面向池塘乖乖待著
            self.direction = -self.pond.side
            self.set_state("idle", random.uniform(3, 6))
            return
        if self.focus and self.focus.get("mode") == "focus" and random.random() < 0.75:
            self.set_state("idle", random.uniform(4, 8))             # 專注時安靜待著，不太走動
            return
        if self.away_since is not None:                              # 你不在：齒安靜待著，偶爾轉一圈
            if self.meta.get("sleep_is_spin") and random.random() < 0.15:
                self.set_state("sleep", 2)
            elif self.meta.get("sleep_is_spin"):
                self.set_state("idle", random.uniform(4, 8))
            else:
                self.set_state("sleep")
            return
        tm = self.time_move()
        if tm and random.random() < 0.15 and self.do_action(tm):     # 時間感知：早上、晚上常做的動作
            return
        lazy = self.weekend_lazy_move()
        if lazy and self.do_action(lazy):                            # v1.57 週末模式：比較常躺著、坐著發呆
            return
        acts = self.actions()
        if acts and self.state not in [a["id"] for a in acts] and random.random() < 0.25:
            self.do_action(random.choice(acts)["id"])               # 做一個自己的招牌動作
            return
        if S["mood_enabled"] and random.random() < 0.08 and self.mood()["mood"] >= 80:
            self.set_state("happy", 1.0)                             # 心情很好：偶爾開心跳一下
            return
        if self.music_playing() and S["music_dance"] and random.random() < 0.35:
            if self.action("dance") and random.random() < 0.25 and self.do_action("dance"):
                self.note_burst(2)                                   # v1.28：跟著音樂扭來扭去跳舞
                return
            if random.random() < 0.6 and self.music_move():          # 專屬的聽歌動作
                return
            self.set_state("happy", 1.2)                             # 聽到喜歡的歌跳一下
            return
        if self.busy and random.random() < 0.6:
            self.set_state("walk", random.uniform(2, 4))             # 電腦很忙 → 跟著忙來忙去
            return
        if self.meta.get("sleep_is_spin") and random.random() < 0.2:
            self.set_state("sleep", random.uniform(2, 4))          # 齒：原地轉圈圈
        elif self.idle_time > SLEEP_AFTER * FPS * self.sleepiness() and random.random() < 0.5:
            if self.action("nap") and random.random() < NAP_CHANCE:
                self.do_action("nap")                                # 有時候躺下來蓋被子睡
            else:
                self.set_state("sleep")
        elif self.state == "idle" and random.random() < (0.85 if self.night_owl() else 0.6) * (WEEKEND_WALK if self.weekend_lazy_on() else 1):
            self.set_state("walk", random.uniform(2, 6))
        else:
            self.set_state("idle", random.uniform(1.5, 4))
            self.face_cursor()

    def tick(self):
        self.frame += 1
        self.idle_time += 1
        self.state_t += 1
        if self.frame % 10 == 0:
            self.update_focus()
        if self.bubble.isVisible():
            if self.hatch:
                self.bubble.hide()
            else:
                self.bubble.follow()
        if self.hearts:
            self.update_hearts()
        if self.fan:
            self.fan["t"] += 1
            if self.fan["t"] == 45 and self.fan.get("text"):
                self.speak(self.fan["text"], seconds=4)          # 舉起寶物後才出現對話框
            if self.fan["t"] > 60:
                self.fan = None
        if self.dust:
            self.dust -= 1
        if self.munch:
            self.tick_munch()
        if self.eye_rest:                               # 護眼倒數中
            self.tick_eye_rest()
        if self.frame % (FPS * 10) == 0:                # 每 10 秒：護眼、久坐、便條、網路
            self.check_wellness()
            self.check_notes()
            self.check_network()
            self.check_sleep_timer()
            self.check_ears()
            self.check_nap_alarm()
        if self.frame % (FPS * 60) == FPS * 20:         # 每分鐘：明信片、每日三件事
            self.check_postcard()
            self.check_three()
        if self.frame % (FPS * 60) == FPS * 5:          # 每分鐘：筆電電量
            self.check_battery()
        if self.fireworks:
            self.fireworks -= 1
            if not self.fireworks:
                self.big_fireworks = False
        self.update_notes()
        if self.rewind is not None:                     # 時光倒流中：沿著剛剛的路倒著走回去
            self.tick_rewind()
            return
        if self.frame % FPS == 0:                       # 每秒：打雷、人離開／回來
            self.check_thunder()
            self.check_away()
        if self.frame % 8 == 0:                         # 桌面地圖（拖著走、掉下來的途中也算）
            self.check_map()
        if self.frame % (FPS * PRINT_EVERY_SECS) == 0 and self.mount and self.state in ("walk", "chase"):
            self.add_mount_print()                      # v1.51 坐騎散步足跡
        if self.game is not None and self.game["kind"] == "laser":
            self.tick_laser()
        for k in ("dizzy", "hud_t", "shiver", "cower", "flash", "bond_t"):
            if getattr(self, k):
                setattr(self, k, getattr(self, k) - 1)
        if not self.gliding and self.state != "fall":
            if self.stamina < 1.0:                      # 落地後體力圈慢慢補滿
                self.stamina = min(1.0, self.stamina + 1.0 / (1.5 * FPS))
                self.stam_show = 20
            elif self.stam_show:
                self.stam_show -= 1
        geo = self.screen_geo()
        x, y = self.x(), self.y()
        ground = self.ground_y()

        if self.hatch:                                  # 孵蛋中：停在地上不動
            self.hatch["t"] += 1
            t = self.hatch["t"]
            tr = TRANSITIONS.get(self.hatch.get("kind", "egg"), TRANSITIONS["egg"])
            if t == tr["switch"]:
                self.finish_switch(self.hatch["to"])
            if t >= tr["end"]:
                self.hatch = None
                self.idle_time = 0
                self.set_state("happy", 1.5)
            self.vy = 0
            self.move(int(x), int(ground))
            self.update()
            return

        if self.climb is not None and self.state != "climb":
            self.climb = None                            # 爬到一半被抓走、被摸頭：不爬了
        if self.climb is not None:
            x, y = self.tick_climb(x, y, geo)
        elif self.state == "drag" or (self.state == "sleep" and not self.meta.get("sleep_is_spin")):
            pass
        elif self.state == "fall":
            if self.gliding or (S["glider_enabled"] and self.glide_ok and self.vy > 3):
                self.gliding = True                      # 從高處落下 → 撐開滑翔翼慢慢飄
                if S["hearts_enabled"]:                  # 滑翔會用掉體力，用完就收起來掉下去
                    self.stamina -= self.stamina_drain()
                    self.stam_show = 20
                    if self.stamina <= 0:
                        self.stamina = 0.0
                        self.gliding = self.glide_ok = False
                        self.fall_from = y
                        self.speak("沒力氣了～！", 2)
            if self.gliding:
                self.vy = min(self.vy + GRAVITY * 0.2, SIZE / 64 * (0.9 if self.outfit == "cloak" else 1.3))
                drift = 0.6
                if S["glider_steer"]:                    # 滑鼠在左邊就往左飄、右邊就往右飄
                    cx = QCursor.pos().x() - (x + SIZE / 2)
                    if abs(cx) > SIZE * 0.5:
                        self.direction, drift = (1 if cx > 0 else -1), 1.1
                x = max(geo.left(), min(x + self.direction * SIZE / 64 * drift, geo.right() - SIZE))
            else:
                self.vy += GRAVITY
            y += self.vy
            if y >= ground:
                y, self.vy = ground, 0
                drop = ground - self.fall_from
                hard = not self.gliding and S["hearts_enabled"] and drop >= 0.55 * geo.height()
                if self.gliding or hard:
                    self.dust = 16
                if self.gliding and S["glider_steer"]:
                    self.roll = ROLL_FRAMES              # 滑翔落地：往前翻一個滾
                self.gliding = self.glide_ok = False
                self.set_state("idle", 1)
                if hard:
                    self.landing_damage(drop, geo.height())
                elif S["hearts_enabled"] and int(self.adv["hp"]) <= 0:
                    self.revive()
        else:
            if y < ground - 1:
                self.vy = 0
                self.set_state("fall")
            else:
                y = ground
                if self.roll:                            # 落地翻滾：往前滾一小段
                    self.roll -= 1
                    x = max(geo.left(), min(x + self.direction * SIZE / 64 * 2.2, geo.right() - SIZE))
                if self.state == "walk":
                    x += (self.direction * WALK_SPEED * (1.6 if self.busy else 1) * (1.7 if self.buff_on("speed") else 1)
                          * self.mount_speed())
                    if x <= geo.left():
                        x, self.direction = geo.left(), 1
                        if self.want_climb():
                            self.start_climb(-1, geo)
                    elif x + SIZE >= geo.right():
                        x, self.direction = geo.right() - SIZE, -1
                        if self.want_climb():
                            self.start_climb(1, geo)
                elif self.state == "chase":
                    laser = self.game is not None and self.game["kind"] == "laser"
                    target = (self.game["pos"][0] if laser else QCursor.pos().x()) - SIZE // 2
                    if abs(target - x) > 6:
                        self.direction = 1 if target > x else -1
                        x += self.direction * WALK_SPEED * (2.6 if laser else 2)
                    x = max(geo.left(), min(x, geo.right() - SIZE))
                self.state_left -= 1
                if self.state_left <= 0:
                    self.choose_next()

        self.move(int(x), int(y))
        self.record_trail()
        self.update()

    # ---------- 繪圖 ----------
    def pick_frames(self):
        o = self.outfit
        order = [f"{self.accessory}_{o}", f"base_{o}", self.accessory, "base"] if o != "none" \
            else [self.accessory, "base"]
        order += list(self.variants)
        states = [self.state, FALLBACK.get(self.state), "idle"]
        if self.mount and self.state in ("walk", "chase"):          # 騎著坐騎：走路的是坐騎，角色乖乖坐著
            states = ["idle"]
        if self.state == "faint":                       # 累倒：趴著（齒沒有睡覺圖 → 用嚇到的樣子）
            states = ["fall", "idle"] if self.meta.get("sleep_is_spin") else ["sleep", "idle"]
        for var in order:
            sprites = self.variants.get(var)
            if not sprites:
                continue
            for st in states:
                if st and st in sprites and sprites[st]:     # 用到才讀圖；讀不到（壞掉的圖）就找下一個
                    return sprites[st], st
        return None, None

    def sprite_to_screen(self, pm, x, y, w=0.0, h=0.0):
        sw, sh = self.meta.get("size", [pm.width(), pm.height()])
        scale = pm.width() / sw
        if self.direction < 0:
            x = sw - x - w
        ox = (SIZE - pm.width()) / 2
        oy = SIZE - pm.height()
        return QRectF(ox + x * scale, oy + y * scale, w * scale, h * scale)

    def paintEvent(self, event):
        p = QPainter(self)
        p.translate(0, TOP)                        # 角色畫在下面，上面留空給帽子
        kind = self.hatch.get("kind", "egg") if self.hatch else None
        if kind == "egg" and self.eggs:
            self.paint_hatch(p)
        elif kind and hasattr(self, "paint_trans_" + kind):
            getattr(self, "paint_trans_" + kind)(p)
        else:
            if self.gliding:                               # 滑翔時輕輕左右擺
                p.translate(SIZE / 2, -TOP * 0.6)
                p.rotate(3 * math.sin(self.frame * 0.12))
                p.translate(-SIZE / 2, TOP * 0.6)
            if self.climb is not None:                       # 爬窗簾：身體往牆那邊靠，一拉一拉的
                tilt = self.climb["side"] * (7 + 2 * ((self.frame // 6) % 2))
                p.translate(SIZE / 2, SIZE)
                p.rotate(tilt)
                p.translate(-SIZE / 2, -SIZE)
            if self.shiver and (self.frame // 2) % 2:        # 冷到發抖
                p.translate(SIZE / 64, 0)
            self.paint_fanfare(p, back=True)
            self.paint_rain(p)                             # 雨畫在後面，不會打在臉上
            self.paint_snow(p)
            if self.buff_on("glow"):
                self.paint_glow(p, back=True)
            if self.rewind is not None:                    # 時光倒流：整隻染成金色
                p.drawImage(QPointF(0, -TOP), self.tint(self.char_image(), QColor(255, 206, 110), 120))
            elif self.roll:                                # 落地翻滾：整隻轉一圈
                p.save()
                p.translate(SIZE / 2, SIZE * 0.62)
                p.rotate(self.direction * 360 * (1 - self.roll / ROLL_FRAMES))
                p.translate(-SIZE / 2, -SIZE * 0.62)
                self.paint_character(p)
                p.restore()
            elif self.cower:                               # 打雷：縮成一團
                p.save()
                p.translate(SIZE / 2, SIZE)
                p.scale(1.06, 0.86)
                p.translate(-SIZE / 2, -SIZE)
                self.paint_character(p)
                p.restore()
            elif self.mount:
                self.paint_ridden(p, oy=self.chew_offset())
            else:
                self.paint_character(p, oy=self.chew_offset())
            if self.munch:
                self.paint_munch(p)
            if self.gliding:
                self.paint_glider(p)
            if self.dust:
                self.paint_dust(p)
            if self.buff_on("glow"):
                self.paint_glow(p, back=False)
            if self.dizzy or self.state == "faint":
                self.paint_dizzy(p)
            if self.shiver:
                self.paint_breath(p)
            if self.rewind is not None:
                self.paint_rewind(p)
            self.paint_fanfare(p, back=False)
            self.paint_hearts(p)
            self.paint_notes(p)
            self.paint_hud(p)
            self.paint_focus_streak(p)                     # v1.57 專注連續天數的小火焰
            if self.bond_t:
                self.paint_bond(p)
            self.paint_stamina(p)
            if self.offline:
                self.paint_offline(p)
            if self.fireworks:
                self.paint_fireworks(p)
            if self.confetti_on():                         # v1.53 倒數日當天撒彩帶
                self.paint_confetti(p)
            if self.reply_crane_on():                      # v1.55 紙條回信：小紙鶴飛走
                self.paint_reply_crane(p)
            if self.flash:
                self.paint_flash(p)
        p.end()

    # ---------- 冒險風：獲得寶物、滑翔翼、落地塵土 ----------
    def fanfare(self, pm=None, text=""):
        """拿到寶物：兩手高舉，頭上出現寶物和一圈光芒，接著對話框說拿到了什麼"""
        if self.hatch or self.fs_hidden:
            if text:
                self.say(char_name(self.character), text)
            return False
        self.fan = {"t": 0, "pm": pm, "text": text}
        self.set_state("cheer", 2.2)
        self.idle_time = 0
        return True

    def paint_fanfare(self, p, back):
        f = self.fan
        if not f:
            return
        t = f["t"]
        k = min(1.0, t / 8) * (1 - max(0.0, (t - 44) / 8)) if t < 52 else 0.0   # 對話框出現前淡出
        if k <= 0:
            return
        anchors = self.meta.get("anchors", {})
        head = next(iter(anchors.values()), {}).get("head", [32, 9]) if anchors else [32, 9]
        cx = SIZE / 2
        cy = SIZE * head[1] / 64 - SIZE * 0.2 - SIZE / 64 * 2 * math.sin(t * 0.2)
        p.save()
        p.setOpacity(k)
        if back:                                           # 一圈慢慢轉的光芒
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 214, 100, 200))
            for i in range(8):
                ang = i * math.pi / 4 + t * 0.04
                r0, r1, wd = SIZE * 0.1, SIZE * 0.32, 0.22
                path = QPainterPath()
                path.moveTo(cx + math.cos(ang - wd) * r0, cy + math.sin(ang - wd) * r0)
                path.lineTo(cx + math.cos(ang) * r1, cy + math.sin(ang) * r1)
                path.lineTo(cx + math.cos(ang + wd) * r0, cy + math.sin(ang + wd) * r0)
                path.closeSubpath()
                p.drawPath(path)
            p.setBrush(QColor(255, 248, 220, 170))
            p.drawEllipse(QPointF(cx, cy), SIZE * 0.13, SIZE * 0.13)
        elif f.get("pm") is not None and not f["pm"].isNull():
            sz = SIZE * 0.34
            pm = f["pm"].scaled(int(sz), int(sz), Qt.KeepAspectRatio, Qt.FastTransformation)
            p.drawPixmap(QPointF(cx - pm.width() / 2, cy - pm.height() / 2), pm)
        p.restore()

    def glider_hands(self):
        frames, st = self.pick_frames()
        anc = self.meta.get("anchors", {}).get(f"{st}_0", {}) if st else {}
        hx, hy = anc.get("hand", [52, 30])
        return min(hx, 64 - hx), max(hx, 64 - hx), hy

    def paint_glider(self, p):
        """原創的條紋滑翔翼：米白和青綠相間，中間一條橘色"""
        fx = self.fx_layer()
        q = QPainter(fx)
        lx, rx, hy = self.glider_hands()
        dark = QColor("#3B2F22")
        for x in range(6, 59):
            yt = 4 + int(((x - 32) / 26.0) ** 2 * 7)
            band = (x - 6) // 6
            col = QColor("#E07A3A") if band == 4 else (QColor("#F3EBD3") if band % 2 == 0 else QColor("#2F8F7E"))
            q.fillRect(x, yt, 1, 4, col)
            q.fillRect(x, yt - 1, 1, 1, dark)
            q.fillRect(x, yt + 4, 1, 1, dark)
        q.fillRect(5, 11, 1, 6, dark)
        q.fillRect(59, 11, 1, 6, dark)
        q.setPen(QColor(59, 47, 34, 200))
        q.drawLine(8, 16, int(lx), int(hy + 24))            # 繩子拉到兩隻手
        q.drawLine(56, 16, int(rx), int(hy + 24))
        q.end()
        self.draw_fx(p, fx)

    def paint_dust(self, p):
        fx = self.fx_layer()
        q = QPainter(fx)
        k = self.dust / 16
        q.setPen(Qt.NoPen)
        q.setBrush(QColor(225, 214, 190, int(220 * k)))
        spread = int((1 - k) * 8)
        for sx in (-1, 1):
            q.drawEllipse(QRectF(32 + sx * (16 + spread) - 3, 24 + 58 - 2 - (1 - k) * 3, 6, 4))
            q.drawEllipse(QRectF(32 + sx * (22 + spread) - 2, 24 + 59 - (1 - k) * 4, 4, 3))
        q.end()
        self.draw_fx(p, fx)

    # ---------- 冒險日誌（每日任務）----------
    def check_quests(self, announce=True):
        """看看今天的任務有沒有完成；完成就給晶石，三個都完成再加碼"""
        if not S["quests_enabled"]:
            return []
        st = load_json(STATE_FILE, {})
        today = datetime.date.today()
        q = st.get("quests", {})
        if q.get("date") != today.isoformat():
            q = {"date": today.isoformat(), "ids": daily_quest_ids(today), "done": []}
        newly = []
        for qid in q["ids"]:
            if qid not in q["done"] and qid in QUESTS and quest_progress(qid, st, today) >= QUESTS[qid][2]:
                q["done"].append(qid)
                newly.append(qid)
        gained = (QUEST_REWARD + (3 if self.outfit == "ranger" else 0)) * len([x for x in newly if x in QUESTS])
        if all(x in q["done"] for x in q["ids"]) and "bonus" not in q["done"]:
            q["done"].append("bonus")
            gained += QUEST_BONUS
            newly.append("bonus")
        st["quests"] = q
        if gained:
            st["gems"] = int(st.get("gems", 0)) + gained
        save_json(STATE_FILE, st)
        if newly and announce:
            names = [QUESTS[x][0] for x in newly if x in QUESTS]
            extra = "　今天的任務全部完成！" if "bonus" in newly else ""
            text = f"任務完成：{'、'.join(names) or '全部任務'}\n晶石 +{gained}{extra}"
            if self.fan:                                # 正在舉別的寶物 → 舉完再宣布
                QTimer.singleShot(2600, lambda: self.fanfare(gem_pixmap(64), text))
            else:
                self.fanfare(gem_pixmap(64), text)
        n_q = len([x for x in newly if x in QUESTS])
        if n_q:
            self.gain_xp("quest", n_q)                  # v1.50 冒險者等級
        if "bonus" in newly:
            self.give_key("quests")                     # 今天的任務全部完成 → 一把小鑰匙
        if newly and self.on_status_changed:
            self.on_status_changed()
        return newly

    def buy_item(self, aid):
        """晶石商店：用晶石換一個還沒拿到的配件"""
        st = load_json(STATE_FILE, {})
        have = int(st.get("gems", 0))
        price = self.item_price(aid)
        if aid not in self.shop_items() or have < price:
            return False
        st["gems"] = have - price
        save_json(STATE_FILE, st)
        self.collect_gift(aid)
        it = self.acc_items[aid]
        self.fanfare(it["pm"], f"獲得了「{it['name']}」！")
        return True

    # ---------- 冒險第四彈：商店限定、對話框外框 ----------
    def shop_items(self):
        """晶石商店賣的：還沒拿到的一般配件＋商店限定配件（合成的不賣）"""
        inv = set(self.inventory())
        return [a for a, it in self.acc_items.items() if a not in inv and not it.get("craft") and not it.get("event")]

    def item_price(self, aid):
        return SHOP_SPECIAL_PRICE if self.acc_items.get(aid, {}).get("shop") else SHOP_PRICE

    def frames(self):
        return ["ink"] + [f for f in load_json(STATE_FILE, {}).get("frames", []) if f in BUBBLE_FRAMES and f != "ink"]

    def set_frame(self, fid):
        if fid not in self.frames():
            return False
        save_setting("bubble_frame", fid)
        self.bubble.update()
        return True

    def buy_frame(self, fid):
        if fid not in BUBBLE_FRAMES or fid in self.frames():
            return False
        price = BUBBLE_FRAMES[fid][1]
        st = load_json(STATE_FILE, {})
        have = int(st.get("gems", 0))
        if have < price:
            return False
        st["gems"] = have - price
        st.setdefault("frames", []).append(fid)
        save_json(STATE_FILE, st)
        self.codex_add(f"frame:{fid}")
        save_setting("bubble_frame", fid)
        self.speak(f"換上新的對話框外框「{BUBBLE_FRAMES[fid][0]}」！好看嗎？", 4)
        return True

    # ---------- 算命石 ----------
    def check_fortune(self, now=None, idle=None):
        """每天早上 6 點後第一次在電腦前：桌面邊邊冒出算命石"""
        if not S["fortune_enabled"] or not adventure() or self.fortune is not None:
            return None
        now = now or datetime.datetime.now()
        if now.hour < 6 or self.adv.get("fortune_day") == now.date().isoformat():
            return None
        idle = idle_seconds() if idle is None else idle
        if idle > 300 or self.hatch or self.fs_hidden or self.focusing():
            return None
        self.fortune = FortuneStone(self)
        self.fortune.show()
        return self.fortune

    def read_fortune(self):
        today = datetime.date.today().isoformat()
        first = self.adv.get("fortune_day") != today
        self.adv["fortune_day"] = today
        if first:
            self.adv["fortunes"] = int(self.adv.get("fortunes", 0)) + 1
        self.save_adv()
        if first:
            st = load_json(STATE_FILE, {})
            st["gems"] = int(st.get("gems", 0)) + 2
            save_json(STATE_FILE, st)
            self.codex_add("fortune")
        self.speak(fortune_text() + ("\n（晶石 +2）" if first else ""), 12)
        return first

    # ---------- 節日、筆電電量、網路斷線 ----------
    def refresh_holiday(self, day=None):
        """今天要戴的節日配件（聖誕週的聖誕帽、農曆新年的紅包），要先拿到才會戴"""
        day = day or datetime.date.today()
        aid = HOLIDAY_ITEMS.get(holiday_today(day))
        if S["new_year_hat"] and (day.month, day.day) == (1, 1):   # v1.56 新年第一天：戴新年小紅帽一整天
            aid = NEW_YEAR_HAT
        self.holiday_item = aid if aid in self.acc_items and aid in self.inventory() else None
        return self.holiday_item

    def lunar_hat_on(self, day=None):
        """v1.57 農曆過年（除夕～初五）也戴新年小紅帽：要開著節日和 lunar_hat，而且已經拿到帽子"""
        return (bool(S["holiday_enabled"]) and bool(S["lunar_hat"]) and holiday_today(day) == "lunar"
                and NEW_YEAR_HAT in self.acc_items and NEW_YEAR_HAT in self.inventory())

    def new_year_hat_gift(self):
        """v1.56 1 月 1 日第一次見面：給一頂原創的新年小紅帽（第一次送，之後每年 1/1 自動戴），回傳要多說的話"""
        if not S["new_year_hat"] or NEW_YEAR_HAT not in self.acc_items:
            return ""
        first = self.holiday_gift(NEW_YEAR_HAT) if NEW_YEAR_HAT not in self.inventory() else False
        if first:
            return "\n送你一頂「新年小紅帽」，今天一整天都戴著！（右鍵 → 背包 也找得到）"
        return "\n今天戴上新年小紅帽～"

    def holiday_gift(self, aid, gems=0):
        """節日禮物：第一次給節日配件（舉起來的演出），再加晶石"""
        first = aid in self.acc_items and aid not in self.inventory()
        if first:
            self.collect_gift(aid)
        if gems:
            st = load_json(STATE_FILE, {})
            st["gems"] = int(st.get("gems", 0)) + gems
            save_json(STATE_FILE, st)
        pm = self.acc_items[aid]["pm"] if aid in self.acc_items else gem_pixmap(48)
        self.bubble.hide()
        self.fanfare(pm)
        return first

    def check_holiday(self, now=None, idle=None):
        """節日的第一次見面：聖誕週（送聖誕帽、聖誕節 20 晶石）、跨年倒數＋午夜煙火、農曆新年紅包"""
        if not S["holiday_enabled"]:
            return None
        dt = now or datetime.datetime.now()
        day = dt.date()
        hol = holiday_today(day)
        if hol is None or self.hatch or self.fs_hidden or self.state in ("drag", "fall"):
            return None
        idle = idle_seconds() if idle is None else idle
        if idle > 300:
            return None
        st = load_json(STATE_FILE, {})
        said = st.get("holiday_said", [])
        y = day.year
        if hol == "newyear":
            if day.month == 12:
                key = f"eve{y}" if dt.hour >= 23 else f"last{y}"
            else:
                key = f"fire{y}" if dt.hour == 0 else f"day{y}"
            if key in said or (key == f"day{y}" and f"fire{y}" in said) or (key == f"last{y}" and f"eve{y}" in said):
                return None
            if key.startswith("last"):
                text = f"今天是 {y} 年的最後一天！這一年辛苦了，謝謝你一直陪著我～"
            elif key.startswith("eve"):
                text = f"再 {60 - dt.minute} 分鐘就跨年了！一起倒數吧～"
            else:
                text = f"新年快樂！{y} 年也請多多指教～"
                if key.startswith("fire"):
                    self.fireworks = FIREWORK_FRAMES
                text += self.new_year_hat_gift()                # v1.56 新年第一天：送新年小紅帽
            self.speak(text, 10)
        elif hol == "xmas":
            key = f"xmas{day.isoformat()}"
            if key in said:
                return None
            gems = XMAS_GEMS if day.day == 25 and f"xmasgift{y}" not in said else 0
            if gems:
                said.append(f"xmasgift{y}")
            head = {24: "今天是平安夜！", 25: "聖誕節快樂！", 26: "聖誕週最後一天，聖誕帽今天戴完就收進背包囉～"}.get(
                day.day, f"離聖誕節還有 {25 - day.day} 天！")
            first = self.holiday_gift("santa_hat", gems) if (gems or "santa_hat" not in self.inventory()) else False
            text = head + ("" if day.day == 26 else XMAS_LINES.get(self.character, "聖誕快樂！"))
            if first:
                text += "\n送你一頂「聖誕帽」，聖誕週會自動戴上（背包裡也找得到）"
            if gems:
                text += f"\n聖誕禮物：晶石 +{gems}"
            self.speak(text, 12)
        else:
            k = lunar_offset(day)
            key = f"lunar{day.isoformat()}"
            if key in said:
                return None
            gems = RED_ENVELOPE_GEMS[k]
            first = self.holiday_gift("red_envelope", gems)
            if k == 0:
                self.fireworks = FIREWORK_FRAMES
                line = LUNAR_LINES.get(self.character, "新年快樂！")
            elif k == -1:
                line = "今天除夕，記得吃年夜飯、早點回家團圓～"
            else:
                line = "新年快樂，恭喜發財！"
            text = f"{LUNAR_DAY_NAMES[k]}！{line}\n給你一個紅包：晶石 +{gems}"
            if first:
                text += "\n（紅包會拿在手上到初五）"
            if self.lunar_hat_on(day):                         # v1.57 過年也戴新年小紅帽
                text += "\n新年小紅帽也一起戴上～"
            self.speak(text, 12)
        said.append(key)
        st = load_json(STATE_FILE, {})                     # 送禮物時存過檔，重新讀一次
        st["holiday_said"] = said[-30:]
        save_json(STATE_FILE, st)
        self.refresh_holiday(day)
        if self.state not in ("drag", "fall", "cheer"):
            self.set_state("happy", 2)
        return hol

    def check_battery(self, status=None):
        """筆電沒插電、電量太低時提醒插電；插上電後說謝謝（只讀 Windows 的電量）"""
        warn = float(S["battery_warn"])
        status = battery_status() if status is None else status
        if not status or warn <= 0:
            self.battery = status or None
            return None
        pct, plugged = status
        self.battery = (int(pct), bool(plugged))
        if plugged:
            if not self.batt_warned:
                return None
            self.batt_warned = 0
            if not (self.hatch or self.fs_hidden):
                self.speak("插上電了！謝謝你～充電中⚡", 4)
                if self.state not in ("drag", "fall"):
                    self.set_state("happy", 1.5)
            return "plugged"
        if pct > warn + 5:
            self.batt_warned = 0
        level = 2 if pct <= min(10, warn) else 1 if pct <= warn else 0
        if level <= self.batt_warned or self.hatch or self.fs_hidden:
            return None
        self.batt_warned = level
        self.speak(BATTERY_LOW_LINES.get(self.character, "電量剩 {pct}%，快去插電！").format(pct=int(pct)), 8)
        return "low"

    def check_network(self, online=None):
        """網路斷線：頭上冒「？」；恢復時開心一下（只問 Windows，不會連任何網站）"""
        if not S["net_react"]:
            self.offline, self.net_bad = False, 0
            return None
        online = net_online() if online is None else online
        if online is None:
            return None
        if not online:
            self.net_bad += 1
            if self.net_bad < NET_CHECK_TIMES or self.offline:
                return None
            self.offline = True
            if not (self.hatch or self.fs_hidden or self.focusing()):
                self.speak("網路好像斷了…我在這裡陪你等它回來", 5)
            self.update()
            return "offline"
        self.net_bad = 0
        if not self.offline:
            return None
        self.offline = False
        if not (self.hatch or self.fs_hidden or self.focusing()):
            self.speak("網路回來了！", 3)
            if self.state not in ("drag", "fall"):
                self.set_state("happy", 1.2)
        self.update()
        return "online"

    def paint_snow(self, p):
        """聖誕週：旁邊飄小雪花（下雨時不下雪）"""
        if not (S["holiday_enabled"] and self.holiday_item == "santa_hat") or (
                self.weather_on() and self.sky in ("rain", "storm")):
            return
        p.save()
        s = max(2.0, SIZE / 27)
        span = SIZE + TOP
        for i in range(7):
            x = SIZE * ((i * 0.149 + 0.06) % 1.0) + math.sin(self.frame * 0.05 + i) * SIZE * 0.04
            y = -TOP + (self.frame * SIZE / 140 + i * span * 0.43) % span
            k = s if i % 3 else s * 0.7                        # 大小不一的雪花
            p.fillRect(QRectF(x - k / 2 - 1, y - k / 2 - 1, k + 2, k + 2), QColor(120, 146, 180, 170))
            p.fillRect(QRectF(x - k / 2, y - k / 2, k, k), QColor(255, 255, 255, 245))
        p.restore()

    def paint_offline(self, p):
        """網路斷線：頭上一個會上下晃的「？」"""
        p.save()
        f = QFont(p.font())
        f.setPixelSize(max(12, int(SIZE * 0.24)))
        f.setBold(True)
        p.setFont(f)
        x = SIZE * 0.74
        y = -TOP + f.pixelSize() + 1 + math.sin(self.frame * 0.15) * SIZE * 0.02
        p.setPen(QColor(255, 255, 255))
        p.drawText(QPointF(x + 1, y + 1), "？")
        p.setPen(QColor(110, 86, 60))
        p.drawText(QPointF(x, y), "？")
        p.restore()

    def paint_fireworks(self, p):
        """跨年午夜、初一：頭上放 4 朵原創小煙火（一圈一圈散開的光點）"""
        t = FIREWORK_FRAMES - self.fireworks
        cols = [QColor(255, 206, 80), QColor(255, 120, 150), QColor(120, 196, 255), QColor(150, 226, 130)]
        big = getattr(self, "big_fireworks", False)             # v1.52 大升級：6 朵、更大、每朵多一圈
        s = max(1.5, SIZE / 40) * (1.3 if big else 1.0)
        p.save()
        for b in range(6 if big else 4):
            age = t - b * FPS * (0.75 if big else 1.1)
            life = FPS * 1.6
            if age < 0 or age > life:
                continue
            cx = SIZE * (0.12 + 0.76 * ((b * 0.61) % 1.0)) if big else SIZE * (0.22 + 0.56 * ((b * 0.61) % 1.0))
            cy = -TOP * 0.45 + (b % 2) * SIZE * 0.1
            r = SIZE * (0.34 if big else 0.24) * min(1.0, age / (FPS * 0.6))
            p.setOpacity(max(0.0, 1 - age / life))
            for k in range(14 if big else 10):
                a = k * math.pi * 2 / (14 if big else 10) + b
                for frac in ((1.0, 0.7, 0.4) if big else (1.0, 0.6)):
                    px, py = cx + math.cos(a) * r * frac, cy + math.sin(a) * r * frac + age * 0.05
                    p.fillRect(QRectF(px - s / 2, py - s / 2, s, s), cols[(b + (frac < 1)) % 4])
        p.restore()

    # ---------- 寵物日記、便條 ----------
    def check_diary_week(self, now=None, idle=None):
        """每週日傍晚：告訴你這週的日記整理好了（一週一次）"""
        if not S["diary_enabled"]:
            return None
        dt = now or datetime.datetime.now()
        if dt.weekday() != int(S["diary_weekday"]) % 7 or dt.hour < 17:
            return None
        st = load_json(STATE_FILE, {})
        wk = week_id(dt.date())
        if st.get("diary_week") == wk:
            return None
        idle = idle_seconds() if idle is None else idle
        if idle > 300:
            return None
        st["diary_week"] = wk
        save_json(STATE_FILE, st)
        rows = diary_week(dt.date())
        self.speak(f"這週的寵物日記整理好了！\n{diary_summary_text(rows)}\n（點我打開日記）", 20,
                   on_click=lambda: show_dialog(DiaryDialog(self)))
        if self.state not in ("drag", "fall"):
            self.set_state("happy", 1.5)
        return "diary"

    def check_notes(self, now=None, idle=None):
        """到時間的便條：人在電腦前才拿給你（不在就等你回來）"""
        if not S["notes_enabled"] or self.hatch or self.fs_hidden or self.state in ("drag", "fall"):
            return None
        now = time.time() if now is None else now
        st = load_json(STATE_FILE, {})
        notes = st.get("notes", [])
        due = [n for n in notes if n.get("at", 0) <= now]
        if not due:
            return None
        idle = idle_seconds() if idle is None else idle
        if idle > 60 or (self.bubble.isVisible() and self.bubble.on_click is not None):
            return None
        n = min(due, key=lambda x: x.get("at", 0))
        st["notes"] = [x for x in notes if x is not n]
        save_json(STATE_FILE, st)
        made = datetime.datetime.fromtimestamp(n.get("made", n["at"]))
        self.bubble.hide()
        self.fanfare(item_pm("note", 64))
        self.speak(f"便條來了！（{made:%H:%M} 寫的）\n{n['text']}\n（點我收下）", 60, on_click=lambda: None)
        return n["text"]

    # ---------- 生活陪伴：護眼 20-20-20、久坐提醒、倒數日、日出日落、每日一句 ----------
    def check_wellness(self, now=None, idle=None):
        """每 10 秒：離開座位就重新計時；連續用太久就提醒看遠方或起來走走（專注中、全螢幕不打擾）"""
        now = time.time() if now is None else now
        idle = idle_seconds() if idle is None else idle
        if idle >= EYE_BREAK_IDLE:
            self.eye_since = now
        if idle >= SIT_BREAK_IDLE:
            if now - idle - self.sit_since >= 20 * 60:          # 坐了 20 分鐘以上才離開：算起來走走一次
                bump_daily("stand")
            self.sit_since, self.sit_nag = now, 0
        if not (float(S["eye_minutes"]) > 0 or float(S["sit_minutes"]) > 0):
            return None
        if self.focusing():
            self.eye_since = now                                # 番茄鐘休息時就會休息，專注中不提醒
            return None
        if idle > 60 or self.eye_rest or self.hatch or self.fs_hidden or self.game is not None \
                or self.bubble.isVisible() or self.state in ("drag", "fall", "faint"):
            return None
        sm, em = float(S["sit_minutes"]), float(S["eye_minutes"])
        if sm > 0 and now - self.sit_since >= (sm + self.sit_nag * SIT_AGAIN_MINUTES) * 60:
            self.sit_nag += 1
            self.remind_sit(int((now - self.sit_since) // 60))
            return "sit"
        if em > 0 and now - self.eye_since >= em * 60:
            self.eye_since = now
            self.remind_eyes()
            return "eyes"
        return None

    def remind_sit(self, mins):
        self.speak(f"已經連續用電腦 {mins} 分鐘了！\n{SIT_LINES.get(self.character, '起來走走吧！')}", 20)
        if self.action("stretch"):
            self.do_action("stretch")
        elif self.meta.get("sleep_is_spin"):
            self.set_state("sleep", 2)                          # 齒：原地轉一圈
        else:
            self.set_state("happy", 1.2)

    def remind_eyes(self):
        self.speak(f"眼睛休息一下：\n看看 6 公尺外的地方 {EYE_REST_SECONDS} 秒\n（點我開始倒數）", 30,
                   on_click=self.start_eye_rest)

    def start_eye_rest(self):
        if self.hatch:
            return False
        self.eye_rest = EYE_REST_SECONDS * FPS
        self.eye_since = time.time()
        if self.state not in ("drag", "fall"):
            self.set_state("idle", EYE_REST_SECONDS + 1)
        self.speak(f"看遠方……還有 {EYE_REST_SECONDS} 秒", 2)
        return True

    def tick_eye_rest(self):
        self.eye_rest -= 1
        if self.eye_rest <= 0:
            self.eye_rest = 0
            bump_daily("eyes")
            if self.state not in ("drag", "fall"):
                self.set_state("happy", 1.2)
            self.speak(f"眼睛休息好了！今天護眼 {quest_progress('eyes')} 次", 4)
        elif self.eye_rest % FPS == 0:
            self.speak(f"看遠方……還有 {self.eye_rest // FPS} 秒", 2)

    def check_morning(self, now=None, idle=None):
        """每天第一次見面：說一句鼓勵的話，再告訴你倒數日還剩幾天"""
        dt = now or datetime.datetime.now()
        today = dt.date()
        st = load_json(STATE_FILE, {})
        if dt.hour < 4 or st.get("morning_day") == today.isoformat():
            return None
        idle = idle_seconds() if idle is None else idle
        if idle > 300:
            return None
        lines = []
        weekend = bool(S["weekend_morning"]) and today.weekday() >= 5      # v1.58 週末早晨
        if weekend:
            lines.append(f"{'週六' if today.weekday() == 5 else '週日'}早安～今天不用早起～")
        if S["morning_line"]:
            lines.append(f"{greeting_word(dt.hour)}！{morning_line(today)}")
        ups = [c for c in countdown_items(today) if c[1] >= 0][:3]
        if ups:
            lines.append("倒數日：\n" + "\n".join(countdown_text(n, k) for n, k, _ in ups))
            sprint = self.countdown_cheer(ups, today)           # v1.53 當天撒彩帶放煙火、最後 10% 提醒衝刺
            if sprint:
                lines.append(sprint)
        st["morning_day"] = today.isoformat()
        save_json(STATE_FILE, st)
        if not lines:
            return None
        self.speak("\n".join(lines), 12)
        if any(k == 0 for _, k, _ in ups) and self.state not in ("drag", "fall"):
            self.set_state("happy", 2)
        elif weekend and not self.mount and self.state in ("idle", "walk", "sleep"):
            self.do_action("warmup")                              # 週末早晨：先伸展一下
        return "morning"

    def on_sun(self, sun):
        if not sun or hhmm_min(sun.get("rise")) is None or hhmm_min(sun.get("set")) is None:
            return
        self.sun_times = dict(sun)
        st = load_json(STATE_FILE, {})
        st["last_sun"] = self.sun_times
        save_json(STATE_FILE, st)
        if self.on_status_changed:
            self.on_status_changed()

    def is_dark(self, now=None):
        """天黑了沒（有 Open-Meteo 的日出日落就用，沒有就當作 6 點日出、18 點日落）"""
        dt = now or datetime.datetime.now()
        m = dt.hour * 60 + dt.minute
        sun = self.sun_times or {}
        rise, sset = hhmm_min(sun.get("rise")), hhmm_min(sun.get("set"))
        if rise is None or sset is None:
            return dt.hour < 6 or dt.hour >= 18
        return m < rise or m >= sset

    def night_owl(self, now=None):
        """大蛇丸是夜行性的：天黑後比較有精神"""
        return bool(S["sun_react"]) and self.character == "gecko" and self.is_dark(now)

    def sleepiness(self, now=None):
        """多久才會想睡的倍數：大蛇丸晚上 2 倍（很有精神），白天 0.5 倍（很愛睡）"""
        if not S["sun_react"] or self.character != "gecko":
            return 1.0
        return 2.0 if self.is_dark(now) else 0.5

    def check_sun(self, now=None, idle=None):
        """日落、日出後 30 分鐘內第一次在電腦前：說一聲"""
        if not S["sun_react"] or not self.sun_times:
            return None
        dt = now or datetime.datetime.now()
        m = dt.hour * 60 + dt.minute
        today = dt.date().isoformat()
        st = load_json(STATE_FILE, {})
        said = st.get("sun_said", {})
        for ev in ("set", "rise"):
            t = hhmm_min(self.sun_times.get(ev))
            if t is None or not 0 <= m - t <= 30 or said.get(ev) == today:
                continue
            said[ev] = today
            st["sun_said"] = said
            save_json(STATE_FILE, st)
            idle = idle_seconds() if idle is None else idle
            if idle > 300:
                return None
            head = (f"太陽下山了（日落 {self.sun_times['set']}）" if ev == "set"
                    else f"太陽出來了！（日出 {self.sun_times['rise']}）")
            self.speak(f"{head}\n{SUN_LINES[ev].get(self.character, '')}", 8)
            if ev == "set" and self.character == "gecko" and self.state not in ("drag", "fall"):
                self.set_state("happy", 1.5)
            return ev
        return None

    # ---------- 視線跟著滑鼠、歡迎回來、小咪爬窗簾 ----------
    def cursor_point(self):
        return QCursor.pos()

    def gaze_dx(self):
        """游標在左邊 → -1、右邊 → 1、正前方或太遠 → 0（螢幕上的方向）"""
        if not S["eye_follow"] or self.hatch or self.climb is not None:
            return 0
        c = self.cursor_point()
        ddx = c.x() - (self.x() + SIZE / 2)
        ddy = c.y() - (self.y() + TOP + SIZE * 0.3)
        if abs(ddx) < SIZE * GAZE_NEAR or math.hypot(ddx, ddy) > GAZE_FAR:
            return 0
        return 1 if ddx > 0 else -1

    def gaze_frame(self, pm, st, idx):
        """待機、走路時眼睛往游標那邊看：用原本的小圖移動眼睛，再放大（像素不會糊掉）"""
        dx = self.gaze_dx()
        boxes = EYE_BOXES.get(self.character)
        if not dx or st not in GAZE_STATES or not boxes:
            return pm
        dx *= self.direction                                     # 往左走的時候圖會左右翻
        key = (pm.cacheKey(), dx)
        if key not in self.gaze_cache:
            if len(self.gaze_cache) > 200:
                self.gaze_cache.clear()
            self.gaze_cache[key] = self.make_gaze(pm, st, idx, dx, boxes)
        return self.gaze_cache[key] or pm

    def make_gaze(self, pm, st, idx, dx, boxes):
        src = FRAME_SRC.get(pm.cacheKey())
        base = (self.variants.get("base") or {}).get("idle") or []
        ref_src = FRAME_SRC.get(base[0].cacheKey()) if base else None
        if not src or not ref_src:
            return None
        img = QImage(src).convertToFormat(QImage.Format_ARGB32)
        ref = QImage(ref_src).convertToFormat(QImage.Format_ARGB32)
        dy = int(self.meta.get("dy", {}).get(f"{st}_{idx}", 0))
        out = shift_eyes(img, ref, boxes, dx, dy)
        if out is None:
            return None
        mode = Qt.FastTransformation if PIXEL_ART else Qt.SmoothTransformation
        return QPixmap.fromImage(out).scaled(pm.width(), pm.height(), Qt.KeepAspectRatio, mode)

    def face_cursor(self):
        """待機時游標就在旁邊 → 轉過來看"""
        if not S["eye_follow"] or self.hatch or self.pond is not None:
            return False
        c = self.cursor_point()
        ddx = c.x() - (self.x() + SIZE / 2)
        if SIZE * GAZE_NEAR <= abs(ddx) <= FACE_RANGE and abs(c.y() - (self.y() + TOP + SIZE / 2)) <= FACE_RANGE:
            self.direction = 1 if ddx > 0 else -1
            return True
        return False

    def check_away(self, now=None, idle=None):
        """離開電腦一陣子 → 睡著；回來動一下滑鼠 → 醒來說歡迎回來（只看多久沒動，不看你在做什麼）"""
        mins = float(S["welcome_back"])
        if mins <= 0:
            self.away_since = None
            return None
        now = time.time() if now is None else now
        idle = idle_seconds() if idle is None else idle
        if self.away_since is None:
            if idle < mins * 60 or self.focusing() or self.hatch or self.game is not None or self.munch \
                    or self.state in ("drag", "fall", "climb", "faint"):
                return None
            self.away_since = now - idle
            self.bubble.hide()
            if self.meta.get("sleep_is_spin"):
                self.set_state("idle", random.uniform(4, 8))
            else:
                self.set_state("sleep")
            return "away"
        if idle >= 5:
            return None
        gone = now - self.away_since
        self.away_since = None
        if self.focusing() or self.state in ("drag", "fall", "climb", "faint"):
            return None
        self.idle_time = 0
        if not (self.action("stretch") and self.do_action("stretch")):     # 小咪伸個懶腰
            self.set_state("happy", 1.5)
        self.speak(f"{BACK_LINES.get(self.character, '歡迎回來！')}\n你離開了 {away_text(gone)}", 5)
        return "back"

    def want_climb(self, now=None):
        now = time.time() if now is None else now
        return (S["cat_climb"] and self.character == "cat" and self.climb is None and not self.hatch and not self.mount
                and self.game is None and self.campfire is None and self.pond is None and not self.focusing()
                and self.away_since is None and now >= self.climb_next and random.random() < CLIMB_CHANCE)

    def start_climb(self, side, geo=None, now=None):
        """小咪沿著螢幕邊緣往上爬（爬到螢幕高度的 25%～45%）"""
        geo = geo or self.screen_geo()
        now = time.time() if now is None else now
        self.climb = {"side": side, "goal": self.ground_y() - random.uniform(*CLIMB_RISE) * geo.height(), "hold": 0}
        self.climb_next = now + CLIMB_COOLDOWN
        self.direction = side
        self.set_state("climb", 99)
        self.idle_time = 0

    def tick_climb(self, x, y, geo):
        c = self.climb
        x = geo.left() if c["side"] < 0 else geo.right() - SIZE
        if y > c["goal"]:                                        # 兩手交替：一頓一頓往上
            step = SIZE / 64 * (1.8 if (self.frame // 6) % 2 == 0 else 0.4)
            return x, max(c["goal"], y - step)
        c["hold"] += 1
        if c["hold"] == 1:
            self.speak(random.choice(CLIMB_LINES), 2.5)
        if c["hold"] >= CLIMB_HOLD:                              # 跳下來（不撐滑翔翼）
            self.climb = None
            self.glide_ok = self.gliding = False
            self.vy = 0
            self.set_state("fall")
        return x, y

    # ---------- 餵點心、吃東西動畫、心情與飽足度 ----------
    def mood(self, char=None, now=None):
        return mood_now(load_json(STATE_FILE, {}).get("mood", {}).get(char or self.character), now)

    def change_mood(self, mood=0.0, full=0.0, now=None, char=None):
        """心情、飽足度加減（同時把隨時間下降的部分存起來）"""
        if not S["mood_enabled"]:
            return None
        now = time.time() if now is None else now
        char = char or self.character
        st = load_json(STATE_FILE, {})
        cur = mood_now(st.get("mood", {}).get(char), now)
        cur = {"mood": round(max(0.0, min(100.0, cur["mood"] + mood)), 2),
               "full": round(max(0.0, min(100.0, cur["full"] + full)), 2), "t": now}
        st.setdefault("mood", {})[char] = cur
        save_json(STATE_FILE, st)
        return cur

    def feeds_left(self):
        return max(0, FEED_PER_DAY - int(quest_progress("feed")))

    def feed(self):
        """右鍵 → 餵點心：大蛇丸吃蟋蟀、小咪吃罐罐、齒喝牛奶（一天 3 次）"""
        if not S["feed_enabled"] or self.hatch or self.munch or self.game is not None or self.state in ("drag", "fall"):
            return False
        if self.feeds_left() <= 0:
            self.speak("今天的點心吃完了，明天再給我吧～", 3)
            return False
        key, name, drink = FEED_SNACKS.get(self.character, FEED_SNACKS["gecko"])
        if self.state == "faint":
            self.revive()
        self.bubble.hide()
        self.start_munch(item_pm(key, 48), drink, FEED_LINES.get(self.character, f"{name}好好吃！"))
        bump_daily("feed")
        st = load_json(STATE_FILE, {})
        aff = st.setdefault("affection", {})
        aff[self.character] = aff.get(self.character, 0) + 1
        save_json(STATE_FILE, st)
        self.change_mood(12, 30)
        self.check_quests()
        if self.on_status_changed:
            self.on_status_changed()
        return True

    def start_munch(self, pm, drink=False, line=""):
        self.munch = {"t": 0, "pm": pm, "drink": bool(drink), "line": line, "crumbs": []}
        if self.state not in ("drag", "fall"):
            self.set_state("idle", MUNCH_FRAMES / FPS + 0.3)
        self.idle_time = 0

    def tick_munch(self):
        m = self.munch
        m["t"] += 1
        if not m["drink"] and m["t"] in BITE_AT:                  # 咬一口：掉幾顆碎屑
            for k in range(3):
                m["crumbs"].append({"x": random.uniform(-0.06, 0.06), "y": 0.0, "vy": random.uniform(-0.6, 0.2), "age": 0})
        for c in m["crumbs"]:
            c["age"] += 1
            c["vy"] += 0.25
            c["y"] += c["vy"]
        m["crumbs"] = [c for c in m["crumbs"] if c["age"] < 18]
        if m["t"] < MUNCH_FRAMES:
            return None
        self.munch = None
        for k in range(2):
            side = -1 if k % 2 == 0 else 1
            self.hearts.append({"x": side * random.uniform(0.18, 0.28), "y": 0.0, "age": -k * 6,
                                "drift": side * random.uniform(0.0, 0.002)})
        if self.state not in ("drag", "fall", "faint") and not self.hatch:
            self.set_state("happy", 1.5)
        if m["line"]:
            self.speak(m["line"], 4)
        return "done"

    def chew_offset(self):
        """吃東西時嘴巴一動一動（整隻上下 1 個像素）"""
        if not self.munch or self.munch["drink"]:
            return 0.0
        return SIZE / 64 * ((self.frame // 4) % 2)

    def mouth_point(self):
        """嘴巴大概的位置（眼睛和脖子中間），用來放點心"""
        frames, st = self.pick_frames()
        anc = self.meta.get("anchors", {}).get(f"{st}_0", {}) if st else {}
        ex, ey = anc.get("eyes", [32, 20])
        nx, ny = anc.get("neck", [32, 34])
        sc = SIZE / 64
        drink = bool(self.munch and self.munch["drink"])           # 瓶子比較高：放旁邊一點、低一點，才不會擋到眼睛
        mx, my = (ex + nx) / 2 + (15 if drink else 12), ey + (ny - ey) * 0.55 + (2 if drink else 0)
        if self.direction < 0:
            mx = 64 - mx
        return QPointF(mx * sc, my * sc)

    def paint_munch(self, p):
        m = self.munch
        pm = m["pm"]
        if pm is None or pm.isNull():
            return
        mp = self.mouth_point()
        s = SIZE * 0.26
        rect = QRectF(mp.x() - s / 2, mp.y() - s / 2, s, s)
        p.save()
        if m["drink"]:                                            # 用喝的：瓶子慢慢往嘴巴傾斜
            tilt = min(1.0, m["t"] / 15) * 40
            p.translate(rect.center())
            p.rotate(-self.direction * tilt)
            p.translate(-rect.center())
            if m["t"] > MUNCH_FRAMES - 10:
                p.setOpacity(max(0.0, (MUNCH_FRAMES - m["t"]) / 10))
            p.drawPixmap(rect, pm, QRectF(pm.rect()))
        else:                                                     # 用咬的：靠嘴巴那一邊一口一口不見
            bites = sum(1 for b in BITE_AT if m["t"] >= b)
            if bites < len(BITE_AT):
                eaten = bites / len(BITE_AT)
                keep = QRectF(rect)
                if self.direction > 0:
                    keep.setLeft(rect.left() + rect.width() * eaten)
                else:
                    keep.setRight(rect.right() - rect.width() * eaten)
                p.setClipRect(keep)
                p.drawPixmap(rect, pm, QRectF(pm.rect()))
                p.setClipping(False)
            cs = max(1.5, SIZE / 48)
            for c in m["crumbs"]:
                p.fillRect(QRectF(mp.x() + c["x"] * SIZE - cs / 2, rect.bottom() - s * 0.2 + c["y"], cs, cs),
                           QColor(170, 120, 70, 220))
        p.restore()

    def pick_review_word(self, day=None):
        """要考的單字：錯題本裡錯最多的前 3 個隨機一個；錯題本空的就從以前學過的挑"""
        wrong = wrong_words(3)
        if wrong:
            return random.choice(wrong)[0]
        learned = jlpt_words()[:max(0, jlpt_day_index(day)) * 3]       # 今天以前學過的
        return random.choice(learned) if learned else None

    def check_word_note(self, now=None, idle=None):
        """每天下午一次：寵物舉著便條考你一個單字，點便條看答案"""
        if not (S["word_note"] and S["jlpt_enabled"]) or self.hatch or self.fs_hidden or self.focusing() \
                or self.game is not None or self.state in ("drag", "fall", "climb", "faint"):
            return None
        now = datetime.datetime.now() if now is None else now
        if not (WORD_NOTE_HOURS[0] <= now.hour < WORD_NOTE_HOURS[1]):
            return None
        idle = idle_seconds() if idle is None else idle
        if idle > 60:
            return None
        st = load_json(STATE_FILE, {})
        if st.get("word_note_day") == now.date().isoformat():
            return None
        w = self.pick_review_word(now.date())
        if w is None:
            return None
        st["word_note_day"] = now.date().isoformat()
        save_json(STATE_FILE, st)
        self.bubble.hide()
        self.fanfare(item_pm("note", 64))
        self.speak(f"單字小抽考！\n「{w['word']}」是什麼意思？\n（點我看答案）", 60,
                   on_click=lambda: show_dialog(FlashCardDialog(self, w)))
        return w["word"]

    def check_mood(self, now=None, idle=None):
        """每分鐘：把心情存起來；肚子餓或很無聊時說一聲（餓了 3 小時、無聊 2 小時最多一次）"""
        if not S["mood_enabled"]:
            return None
        now = time.time() if now is None else now
        cur = self.change_mood(0, 0, now)
        if self.hatch or self.fs_hidden or self.focusing() or self.game is not None or self.state in ("drag", "fall"):
            return None
        idle = idle_seconds() if idle is None else idle
        if idle > 300:
            return None
        st = load_json(STATE_FILE, {})
        said = st.setdefault("mood_said", {}).setdefault(self.character, {})
        if S["feed_enabled"] and cur["full"] < HUNGRY_AT and self.feeds_left() > 0 \
                and now - said.get("hungry", 0) >= HUNGRY_AGAIN:
            said["hungry"] = now
            save_json(STATE_FILE, st)
            snack = FEED_SNACKS.get(self.character, FEED_SNACKS["gecko"])[1]
            self.speak(f"肚子有點餓了…想吃{snack}\n（點我餵點心）", 8, on_click=self.feed)
            return "hungry"
        if cur["mood"] < BORED_AT and now - said.get("bored", 0) >= BORED_AGAIN:
            said["bored"] = now
            save_json(STATE_FILE, st)
            play = self.can_play()
            self.speak("好無聊喔…摸摸我的頭，或陪我玩個小遊戲嘛" + ("\n（點我玩小遊戲）" if play else ""), 8,
                       on_click=self.start_game if play else None)
            return "bored"
        return None

    # ---------- 帶傘提醒、點不到模式 ----------
    def rain_chance(self, day=None):
        """今天的降雨機率（跟日出日落一起從 Open-Meteo 讀；不是今天的資料就不算）"""
        sun = self.sun_times or {}
        r = sun.get("rain")
        day = (day or datetime.date.today()).isoformat()
        return int(r) if isinstance(r, (int, float)) and sun.get("date") == day else None

    def check_umbrella(self, now=None, idle=None):
        """今天降雨機率高：早上到傍晚第一次在電腦前時提醒帶傘（一天一次），撐芋頭葉示範 10 分鐘"""
        warn = float(S["rain_warn"])
        dt = now or datetime.datetime.now()
        if warn <= 0 or not 6 <= dt.hour < 21 or self.hatch or self.fs_hidden:
            return None
        chance = self.rain_chance(dt.date())
        if chance is None or chance < warn:
            return None
        st = load_json(STATE_FILE, {})
        today = dt.date().isoformat()
        if st.get("umbrella_day") == today:
            return None
        idle = idle_seconds() if idle is None else idle
        if idle > 300:
            return None
        st["umbrella_day"] = today
        save_json(STATE_FILE, st)
        self.umbrella_until = time.time() + 10 * 60
        self.speak(f"今天降雨機率 {chance}%，出門記得帶傘！\n（我先撐芋頭葉示範一下）", 8)
        if self.state not in ("drag", "fall"):
            self.set_state("happy", 1.5)
        self.update()
        return "umbrella"

    def set_click_through(self, on, quiet=False):
        """點不到模式：滑鼠穿過寵物（要從系統匣的圖示關掉）"""
        on = bool(on)
        save_setting("click_through", on)
        pos, vis = self.pos(), self.isVisible()
        self.setWindowFlag(Qt.WindowTransparentForInput, on)   # 改旗標視窗會先藏起來，要再 show 一次
        self.move(pos)
        if vis:
            self.show()
        if not quiet:
            self.speak("點不到模式：滑鼠會穿過我～\n要關掉請在右下角系統匣的我按右鍵" if on else "點得到我了！", 6 if on else 3)
        return on

    # ---------- 冒險第五彈：小遊戲 ----------
    def game_info(self):
        return MINIGAMES.get(self.character, MINIGAMES["tooth"])

    def can_play(self):
        return (S["minigames_enabled"] and self.game is None and not self.hatch and not self.fs_hidden
                and self.state not in ("drag", "fall", "faint") and self.rewind is None)

    def start_game(self):
        """右鍵 → 冒險 → 小遊戲：每隻角色玩自己的遊戲（齒打蛀牙蟲、大蛇丸抓蟋蟀、小咪追紅點）"""
        if not self.can_play():
            return None
        if self.focusing():
            self.speak("專注中～等休息時間再一起玩吧！", 3)
            return None
        kind, name, how, _unit = self.game_info()
        self.bubble.hide()
        if kind == "laser":
            dot = LaserDot(self)
            pos = QCursor.pos()
            self.game = {"kind": kind, "t": 0, "score": 0, "cool": 0, "dot": dot, "pos": (pos.x(), pos.y())}
            dot.follow(self.game["pos"])
            dot.show()
            self.set_state("chase", 99)
        else:
            board = WhackGame(self, kind)
            self.game = {"kind": kind, "board": board}
            board.show()
            self.direction = 1 if board.x() + board.width() / 2 > self.x() + SIZE / 2 else -1
            self.set_state("idle", 3)
        self.speak(f"{name}！\n{how}（{GAME_SECONDS} 秒）", 3)
        return self.game

    def laser_hit(self, pos=None):
        """紅點有沒有在小咪撲得到的地方（身體範圍，加上頭頂上面一點點）"""
        gx, gy = pos or self.game["pos"]
        x, y = self.x(), self.y() + TOP
        return x + SIZE * 0.1 <= gx <= x + SIZE * 0.9 and y - SIZE * 0.35 <= gy <= y + SIZE * 1.05

    def tick_laser(self):
        g = self.game
        g["t"] += 1
        pos = QCursor.pos()
        g["pos"] = (pos.x(), pos.y())
        dot = g["dot"]
        dot.dim = g["cool"] > 0
        dot.follow(g["pos"])
        if self.fs_hidden:
            self.stop_game()
            return
        if g["cool"]:
            g["cool"] -= 1
        elif self.state in ("chase", "idle", "walk") and self.laser_hit():
            g["score"] += 1                                  # 撲到了！紅點閃一下才能再抓
            g["cool"] = int(FPS * 0.9)
            self.set_state("happy", 0.5)
            self.hearts.append({"x": random.uniform(-0.15, 0.15), "y": 0.0, "age": 0, "drift": 0.0})
        if g["t"] >= GAME_SECONDS * FPS:
            self.stop_game()

    def stop_game(self):
        """提早結束或時間到：收起紅點／遊戲板，算分數"""
        g = self.game
        if g is None:
            return None
        if g["kind"] == "laser":
            g["dot"].close()
            g["dot"].deleteLater()
            return self.finish_game("laser", g["score"])
        g["board"].finish()                                 # 遊戲板會自己呼叫 finish_game
        return None

    def finish_game(self, kind, score):
        """一場小遊戲結束：記最高分、給晶石（一天最多 GAME_GEMS_PER_DAY 顆）"""
        self.game = None
        a = self.adv
        games = a.setdefault("games", {})
        best = int(games.get(kind, 0))
        if score > best:
            games[kind] = int(score)
        a["games_played"] = int(a.get("games_played", 0)) + 1
        today = datetime.date.today().isoformat()
        gg = a.get("game_gems") or {}
        if gg.get("date") != today:
            gg = {"date": today, "n": 0}
        give = min(game_gems(score), GAME_GEMS_PER_DAY - int(gg["n"]))
        gg["n"] = int(gg["n"]) + give
        a["game_gems"] = gg
        self.save_adv()
        if give:
            st = load_json(STATE_FILE, {})
            st["gems"] = int(st.get("gems", 0)) + give
            save_json(STATE_FILE, st)
        bump_daily("game")
        self.change_mood(10)
        unit = next((v[3] for v in MINIGAMES.values() if v[0] == kind), "分")
        name = GAME_NAMES.get(kind, "小遊戲")
        if kind == "laser":
            line = f"{name}結束！{char_name(self.character)}撲到了 {score} 次"
        else:
            line = f"{name}結束！抓到 {score} 分"
        if score > best and best:
            line += "（新紀錄！）"
        if give:
            line += f"\n晶石 +{give}"
        elif game_gems(score):
            line += "\n今天小遊戲的晶石拿完了，明天再來～"
        if self.state not in ("drag", "fall", "faint"):
            if kind == "bugs" and score >= 10 and self.action("shine"):
                self.do_action("shine")                     # 蛀牙蟲打光光：牙齒亮晶晶
                line += "\n牙齒亮晶晶！"
            else:
                self.set_state("happy" if score else "idle", 1.5)
        self.speak(line, 5)
        self.check_quests()
        self.check_achievements()
        if self.on_status_changed:
            self.on_status_changed()
        return give

    # ---------- 冒險第五彈：成就徽章 ----------
    def achv_progress(self, aid):
        a = ACHV_BY_ID[aid]
        try:
            return int(a[5](self)), a[4]
        except Exception:
            return 0, a[4]

    def check_achievements(self):
        """看看有沒有新達成的成就：拿到徽章和晶石，舉起來給你看"""
        if not S["achievements_enabled"] or not adventure() or self.hatch or self.fs_hidden \
                or self.state in ("drag", "fall"):
            return []
        got = self.adv.setdefault("achv", {})
        today = datetime.date.today().isoformat()
        new = []
        for a in ACHIEVEMENTS:
            if a[0] in got:
                continue
            cur, need = self.achv_progress(a[0])
            if cur >= need:
                got[a[0]] = today
                new.append(a)
        if not new:
            return []
        self.save_adv()
        reward = sum(ACHV_GEMS[a[3]] for a in new)
        st = load_json(STATE_FILE, {})
        st["gems"] = int(st.get("gems", 0)) + reward
        save_json(STATE_FILE, st)
        best = max(new, key=lambda a: a[3])
        text = (f"獲得{MEDAL_NAMES[best[3]]}徽章「{best[1]}」！" if len(new) == 1
                else f"一次拿到 {len(new)} 個成就徽章！（{'、'.join(a[1] for a in new[:3])}{'…' if len(new) > 3 else ''}）")
        text += f"\n晶石 +{reward}（右鍵 → 冒險 → 成就徽章）"
        pm = item_pm(f"medal_{MEDALS[best[3]]}", 64)
        if self.focusing():
            self.speak(text, 4)
        elif self.fan:
            QTimer.singleShot(2600, lambda: self.fanfare(pm, text))
        else:
            self.fanfare(pm, text)
        return [a[0] for a in new]

    # ---------- 羈絆愛心（親密度用一排小愛心顯示）----------
    def paint_bond(self, p):
        """摸頭後頭上出現一排羈絆愛心，新的那顆會閃一下"""
        lv, full, part = bond_info(self.affection())
        px = max(1.0, min(SIZE * 0.9 / (BOND_HEARTS * 8), SIZE / 64 * 1.2))
        below = len(self.HEART) * self.hud_size()[1] + 2 if self.hud_t and S["hearts_enabled"] else 0
        x0, y0 = (SIZE - BOND_HEARTS * 8 * px) / 2, -TOP + 2 + below
        col = bond_color(lv)
        p.save()
        p.setOpacity(min(1.0, self.bond_t / 12))
        for i in range(BOND_HEARTS):
            on = i < full
            blink = i == full and (self.frame // 4) % 2 and part > 0
            for r, row in enumerate(_HEART_ROWS):
                for c, ch in enumerate(row):
                    if ch == "1":
                        cc = col if on else (QColor(col.red(), col.green(), col.blue(), 140) if blink else QColor(52, 40, 36, 150))
                        p.fillRect(QRectF(x0 + i * 8 * px + c * px, y0 + r * px, px, px), cc)
        p.restore()

    # ---------- 冒險第二彈：愛心與體力 ----------
    def save_adv(self):
        st = load_json(STATE_FILE, {})
        st["adv"] = self.adv
        save_json(STATE_FILE, st)

    def reload_adv(self):
        self.adv = adv_state()

    def buff_on(self, name, now=None):
        return self.adv["buffs"].get(name, 0) > (now or time.time())

    def max_hp(self):
        return 2 * int(self.adv["hearts"])

    def show_hud(self, seconds=3.0):
        self.hud_t = int(seconds * FPS)

    def hurt(self, halves, why=""):
        """少幾個半顆心：先扣金色愛心；扣光就累倒"""
        if not S["hearts_enabled"] or halves <= 0 or self.state == "faint":
            return False
        a = self.adv
        absorb = min(int(a["extra"]), halves)
        a["extra"] = int(a["extra"]) - absorb
        a["hp"] = max(0, int(a["hp"]) - (halves - absorb))
        self.last_hurt = (time.time(), halves - absorb, absorb)
        self.save_adv()
        self.show_hud()
        if a["hp"] <= 0:
            self.faint()
        else:
            self.dizzy = int(1.6 * FPS)
            self.set_state("idle", 1.6)
            lost = "半顆" if halves == 1 else f"{halves / 2:g} 顆"
            self.speak(why or f"好痛…少了{lost}心\n（點我可以倒轉時間）", 5, on_click=self.start_rewind)
        if self.on_status_changed:
            self.on_status_changed()
        return True

    def heal(self, halves, quiet=False):
        a = self.adv
        before = int(a["hp"])
        a["hp"] = min(self.max_hp(), before + max(0, int(halves)))
        if a["hp"] != before:
            self.save_adv()
            if not quiet:
                self.show_hud()
        return a["hp"] - before

    def faint(self):
        self.dismount()                                         # 累倒：從坐騎上滑下來
        self.adv["hp"] = 0
        self.save_adv()
        self.gliding = self.glide_ok = False
        self.set_state("faint", 12)
        self.speak("累倒了…讓我休息一下下\n（摸摸頭可以叫醒我）", 5, on_click=self.start_rewind)

    def revive(self):
        self.adv["hp"] = max(int(self.adv["hp"]), 2)
        self.save_adv()
        self.show_hud()
        self.set_state("happy", 1.5)
        self.speak("休息好了！再出發吧！", 3)

    def glide_ticks(self):
        return GLIDE_SECONDS * FPS * (1 + 0.3 * int(self.adv["stamina"]))

    def stamina_drain(self):
        k = 1.0 / self.glide_ticks()
        if self.outfit == "cloak":
            k *= 0.6
        if self.buff_on("stamina"):
            k *= 0.5
        return k

    def landing_damage(self, drop, screen_h):
        """沒撐滑翔翼從很高的地方掉下來：超過半個螢幕少半顆心，快一整個螢幕少一顆"""
        if not S["hearts_enabled"] or screen_h <= 0 or drop < 0.55 * screen_h:
            return 0
        dmg = 2 if drop >= 0.85 * screen_h else 1
        self.hurt(dmg)
        return dmg

    def is_cold(self):
        return self.temperature is not None and self.temperature < float(S["cold_temp"])

    def is_hot(self):
        """大太陽或 28 度以上（沙丘頭巾裝的套裝效果）"""
        return self.sky == "sun" or (self.temperature is not None and self.temperature >= HOT_TEMP)

    def find_mult(self, now=None):
        """撿食材、冒光芽的間隔要乘多少：遊俠皮甲 0.7；夜行斗篷天黑後 0.6"""
        if self.outfit == "ranger":
            return 0.7
        if self.outfit == "night" and self.is_dark(now):
            return 0.6
        return 1.0

    COLD_LINES = {"gecko": "守宮是冷血動物，好冷…動作都變慢了，可以幫我換上雪原毛裘嗎？",
                  "cat": "好冷喔…想窩在暖暖的地方，或來一碗香草蘑菇湯",
                  "tooth": "冷到牙齒一直打顫…（我就是牙齒）"}

    def check_life(self, now=None):
        """每分鐘：慢慢恢復愛心、清掉過期的料理效果、天冷沒穿暖會發抖"""
        if not S["hearts_enabled"] or not adventure():
            return
        now = now or time.time()
        a = self.adv
        old = [k for k, t in a["buffs"].items() if t <= now]
        for k in old:
            a["buffs"].pop(k)
        if old:
            self.save_adv()
        if self.state != "faint" and int(a["hp"]) < self.max_hp():
            self.regen_acc += 2.0 if ((self.is_cold() and self.outfit == "snow")
                                      or (self.is_hot() and self.outfit == "dune")) else 1.0
            if self.regen_acc >= float(S["heart_regen_minutes"]):
                self.regen_acc = 0.0
                self.heal(1, quiet=True)
        if (self.is_cold() and self.outfit != "snow" and not self.buff_on("warm", now)
                and not self.alpaca_warm_on()                     # v1.58 蓋著羊駝毛毯就不會冷
                and now - self.cold_said > 20 * 60 and not self.focusing() and not self.hatch
                and self.state not in ("drag", "fall", "faint")):
            self.cold_said = now
            self.shiver = 3 * FPS
            self.speak(self.COLD_LINES.get(self.character, "好冷…"), 6)

    def adventure_minute(self):
        self.check_life()
        self.check_forage()
        self.check_seeds()
        self.check_morning_tune()
        self.check_big_chest()
        self.check_fortune()
        self.check_achievements()
        self.check_yt_week()
        if self.yt_queue:                                         # 安靜時段結束、專注結束後再說新影片
            self.show_next_video()

    # ---------- 食材與料理 ----------
    def random_ingredient(self, month=None):
        month = month or datetime.date.today().month
        w = [ING_WEIGHT[k] * ((2 if month in ING_SEASON[k] else 0.25) if k in ING_SEASON else 1) for k in INGREDIENTS]
        return random.choices(list(INGREDIENTS), weights=w)[0]

    def add_ingredient(self, ing, n=1):
        bag = self.adv["bag"]
        bag[ing] = bag.get(ing, 0) + n
        self.save_adv()
        self.codex_add(f"ing:{ing}")

    def check_forage(self, now=None, idle=None):
        """散步時偶爾撿到食材（離開電腦、專注、全螢幕時不會）"""
        if not S["forage_enabled"] or not adventure():
            return None
        now = now or time.time()
        if now < self.next_forage:
            return None
        idle = idle_seconds() if idle is None else idle
        if self.hatch or self.fs_hidden or self.focusing() or idle > 300 or self.state in ("drag", "fall", "faint"):
            return None
        mult = self.find_mult()
        self.next_forage = now + float(S["forage_minutes"]) * 60 * mult * random.uniform(0.7, 1.3)
        ing = self.random_ingredient()
        lucky = S["fortune_enabled"] and ing == today_fortune()[2]       # 撿到算命石說的幸運食材 → 兩個
        self.add_ingredient(ing, 2 if lucky else 1)
        self.fanfare(item_pm(f"ing_{ing}", 64), f"撿到了「{INGREDIENTS[ing]}」！" + ("今天的幸運食材，多拿一個！" if lucky else "")
                     + "\n（右鍵 → 冒險 → 料理鍋）")
        return ing

    def cook_now(self, pot):
        bag = self.adv["bag"]
        need = {k: pot.count(k) for k in set(pot)}
        if not pot or len(pot) > POT_MAX or any(bag.get(k, 0) < n for k, n in need.items()):
            return None
        dish = cook(pot)
        if dish is None:
            return None
        for k, n in need.items():
            bag[k] -= n
            if bag[k] <= 0:
                bag.pop(k)
        a = self.adv
        a["dishes"].setdefault(dish, []).append(len(pot))     # 記住用了幾個食材（越多效果越強）
        if dish not in a["recipes"]:
            a["recipes"].append(dish)
        made = a.setdefault("dish_made", {})
        before = dish_stars(made.get(dish, 0))
        made[dish] = int(made.get(dish, 0)) + 1
        self.save_adv()
        self.codex_add(f"dish:{dish}")
        bump_daily("cook")
        after = dish_stars(made[dish])
        if after > before and dish not in FAILED_DISHES:          # v1.50 料理升星
            self.speak(f"「{DISHES[dish][0]}」煮得越來越拿手，升到 {'★' * after}！效果會更久", 4)
        self.gain_xp("cook")
        self.check_quests()
        return dish

    def dish_star(self, dish):
        return 0 if dish in FAILED_DISHES else dish_stars(self.adv.get("dish_made", {}).get(dish, 0))

    def buff_minutes(self, dish, n):
        """料理效果幾分鐘：原本最多 30 分鐘，每一星再多 25%"""
        mins = DISHES[dish][3]
        return round(min(30, mins * n) * (1 + DISH_STAR_BONUS * self.dish_star(dish)), 1)

    # ---------- v1.50 冒險者等級 ----------
    def adv_xp_info(self):
        return adv_level(self.adv.get("xp", 0))

    def gain_xp(self, kind, n=1):
        """拿經驗值；升級的話舉起愛心、頭上放小煙火。回傳新的等級（沒升級回傳 None）"""
        if kind not in ADV_XP or not adventure():
            return None
        before = adv_level(self.adv.get("xp", 0))[0]
        self.adv["xp"] = int(self.adv.get("xp", 0)) + ADV_XP[kind] * n
        self.save_adv()
        lv = adv_level(self.adv["xp"])[0]
        if lv <= before:
            return None
        self.fireworks = FIREWORK_FRAMES
        text = f"冒險者等級升到 Lv.{lv}！\n稱號：{adv_title(lv)}"
        got = self.grant_level_rewards(lv)                    # v1.51 每升 5 級送一個限定配件
        if got:
            text += "\n獎勵：" + "、".join(f"「{self.acc_items[a]['name']}」" if a in self.acc_items else a for a in got)
        bonus = self.grant_big_level_gems(before, lv)          # v1.52 Lv.20 以後每升 5 級：30 晶石＋更大的煙火
        if bonus:
            self.big_fireworks = True
            text += f"\n大升級獎勵：晶石 +{bonus}"
        else:
            self.big_fireworks = False
        if self.fan:
            QTimer.singleShot(2600, lambda: self.fanfare(heart_pixmap(64), text))
        else:
            self.fanfare(heart_pixmap(64), text)
        return lv

    @staticmethod
    def big_levels(before, lv):
        """從 before 升到 lv 的途中，經過了哪些「Lv.20 以後每 5 級」的大升級"""
        return [n for n in range(before + 1, lv + 1) if n >= ADV_BIG_LEVEL and (n - ADV_BIG_LEVEL) % ADV_BIG_EVERY == 0]

    def grant_big_level_gems(self, before, lv):
        """v1.52 Lv.20、25、30…每一個大升級送 30 晶石。回傳這次送了幾顆"""
        n = len(self.big_levels(before, lv))
        if not n:
            return 0
        st = load_json(STATE_FILE, {})
        st["gems"] = int(st.get("gems", 0)) + ADV_BIG_GEMS * n
        save_json(STATE_FILE, st)
        return ADV_BIG_GEMS * n

    def grant_level_rewards(self, lv=None):
        """冒險者等級獎勵：到了 Lv.5／10／15 還沒拿過的限定配件，收進背包。回傳這次送了哪些"""
        lv = adv_level(self.adv.get("xp", 0))[0] if lv is None else lv
        inv = set(load_json(STATE_FILE, {}).get("inventory", []))
        got = []
        for need, aid in sorted(ADV_LEVEL_REWARDS.items()):
            if lv >= need and aid not in inv and aid in self.acc_items:
                self.collect_gift(aid)
                got.append(aid)
        return got

    # ---------- v1.50 下班時間感知 ----------
    @staticmethod
    def month_end_text(now, st):
        """v1.54 每個月最後一天：說「這個月辛苦了」，報告這個月專注幾輪、喝水達標幾天（不是最後一天 → 空字串）"""
        if (now.date() + datetime.timedelta(days=1)).day != 1:
            return ""
        ym = now.strftime("%Y-%m")
        fs = st.get("focus_stats") if isinstance(st.get("focus_stats"), dict) else {}
        rounds = 0
        for k, v in fs.items():
            if str(k).startswith(ym) and isinstance(v, dict):
                try:
                    rounds += int(v.get("rounds", 0) or 0)
                except (TypeError, ValueError):
                    pass
        month = now.month
        return (f"{month} 月最後一天，這個月也辛苦了！" + (f"這個月一共專注了 {rounds} 輪，" if rounds else "")
                + "下個月也一起加油～")

    def year_end_text(self, now, st):
        """v1.55 12 月 31 日下班：今年一共專注幾輪、收服幾隻坐騎、找到幾樣新東西（不是 12/31 → 空字串）"""
        if (now.month, now.day) != (12, 31):
            return ""
        y = str(now.year)
        fs = st.get("focus_stats") if isinstance(st.get("focus_stats"), dict) else {}
        rounds = 0
        for k, v in fs.items():
            if str(k).startswith(y) and isinstance(v, dict):
                try:
                    rounds += int(v.get("rounds", 0) or 0)
                except (TypeError, ValueError):
                    pass
        owned = mount_state(st).get("owned", {})
        mounts = sum(1 for d_ in owned.values() if str(d_).startswith(y))
        cx = self.adv.get("codex", {}) if isinstance(self.adv.get("codex"), dict) else {}
        found = sum(1 for d_ in cx.values() if str(d_).startswith(y))
        parts = []
        if rounds:
            parts.append(f"專注了 {rounds} 輪")
        if mounts:
            parts.append(f"收服了 {mounts} 隻坐騎")
        if found:
            parts.append(f"在冒險圖鑑收集了 {found} 樣東西")
        return (f"{y} 年的最後一天！今年一起" + "、".join(parts) + "。" if parts else f"{y} 年的最後一天！") + "謝謝你這一年的陪伴，明年也請多多指教～"

    def check_offwork(self, now=None):
        """每天下班時間以後第一次：伸懶腰說「今天辛苦了」，報告今天專注幾輪、喝幾杯水"""
        hour = int(S.get("offwork_hour") or 0)
        now = now or datetime.datetime.now()
        if not hour or now.hour < hour or self.fs_hidden or self.focusing() or self.hatch:
            return None
        st = load_json(STATE_FILE, {})
        day = now.date().isoformat()
        if st.get("offwork_day") == day:
            return None
        st["offwork_day"] = day
        save_json(STATE_FILE, st)
        rounds = focus_rec(st, day)["rounds"]
        w = st.get("water", {})
        cups = w.get("cups", 0) if w.get("date") == day else 0
        parts = []
        if rounds:
            parts.append(f"專注了 {rounds} 輪")
        if cups:
            parts.append(f"喝了 {cups} 杯水")
        text = "今天辛苦了！" + ("今天" + "、".join(parts) + "，" if parts else "") + "要記得好好休息喔～"
        if now.weekday() == 4:                                      # v1.52 週五下班：說「週末愉快」、頭上放一朵小煙火
            text = text.replace("要記得好好休息喔～", "週末愉快！好好休息兩天～")
            self.big_fireworks = False
            self.fireworks = FIREWORK_FRAMES
        month_end = self.month_end_text(now, st)                     # v1.54 月底下班：這個月辛苦了
        if month_end:
            text += "\n" + month_end
            self.big_fireworks = False
            self.fireworks = FIREWORK_FRAMES
        year_end = self.year_end_text(now, st)                       # v1.55 年底回顧：今年一起做了什麼
        if year_end:
            text += "\n" + year_end
            self.big_fireworks = True
            self.fireworks = FIREWORK_FRAMES
        for aid in ("stretch", "yawn", "shine", "wave"):            # 伸個懶腰（每隻角色挑自己有的動作）
            if self.action(aid) and self.state not in ("drag", "fall", "faint") and not self.mount:
                self.do_action(aid)
                break
        self.speak(text, 10 if year_end else 6)
        return text

    def dish_effect_text(self, dish, n=None):
        lst = self.adv["dishes"].get(dish) or [1]
        n = n or lst[-1]
        name, heal, eff, mins = DISHES[dish]
        parts = []
        if dish in FAILED_DISHES:
            parts.append("恢復半顆心（味道很神秘…）")
        elif heal:
            parts.append(f"恢復 {heal * n / 2:g} 顆心")
        if eff == "hearty":
            parts.append(f"補滿愛心，再加 {max(1, n // 2):g} 顆金色愛心")
        elif eff in BUFFS:
            stars = self.dish_star(dish)
            parts.append(f"{BUFFS[eff]}（{BUFF_DESC[eff]}）{self.buff_minutes(dish, n):g} 分鐘" + (f"（{'★' * stars}）" if stars else ""))
        if self.gold_dish(dish):
            parts.append(f"金框料理多恢復 {GOLD_DISH_HEAL / 2:g} 顆心")
        return "、".join(parts)

    def gold_dish(self, dish):
        """v1.52 滿 3 星的金框料理（失敗的料理不算）"""
        return dish in DISHES and dish not in FAILED_DISHES and self.dish_star(dish) >= DISH_STAR_MAX

    def eat(self, dish):
        a = self.adv
        lst = a["dishes"].get(dish) or []
        if dish not in DISHES or not lst:
            return False
        n = lst[-1]
        text = self.dish_effect_text(dish, n)
        lst.pop()
        if not lst:
            a["dishes"].pop(dish, None)
        name, heal, eff, mins = DISHES[dish]
        self.start_munch(item_pm(f"dish_{dish}", 48))           # 一口一口吃掉的動畫
        fav_ = dish in FAVORITE_DISH.get(self.character, set())
        self.change_mood(-3 if dish in FAILED_DISHES else 12 if fav_ else 6, 20)
        if self.state == "faint":
            a["hp"] = max(int(a["hp"]), 2)
        if dish in FAILED_DISHES:
            self.heal(1)
        elif heal:
            self.heal(heal * n)
        if self.gold_dish(dish):                                # v1.52 金框料理：多 1 顆愛心
            self.heal(GOLD_DISH_HEAL)
        if eff == "hearty":
            a["hp"] = self.max_hp()
            a["extra"] = max(int(a["extra"]), 2 * max(1, n // 2))
            self.show_hud(4)
        elif eff in BUFFS:
            a["buffs"][eff] = time.time() + self.buff_minutes(dish, n) * 60
        self.save_adv()
        self.idle_time = 0
        fav = dish in FAVORITE_DISH.get(self.character, set())
        if self.character == "tooth" and dish in SWEET_DISH and self.action("shiver"):
            self.do_action("shiver")
            line = f"好甜…會蛀牙啦！（還是吃掉了）\n{text}"
        elif dish in FAILED_DISHES:
            self.dizzy = FPS
            self.set_state("idle", 1.5)
            line = f"這是…什麼味道…\n{text}"
        elif fav:
            st = load_json(STATE_FILE, {})
            aff = st.setdefault("affection", {})
            aff[self.character] = aff.get(self.character, 0) + 3
            save_json(STATE_FILE, st)
            self.set_state("happy", 2)
            line = f"「{name}」是我最愛吃的！好幸福～\n{text}（親密度 +3）"
        else:
            self.set_state("happy", 1.5)
            line = f"「{name}」好好吃！\n{text}"
        self.speak(line, 6)
        if self.on_status_changed:
            self.on_status_changed()
        return True

    # ---------- 今日試煉、徽章換能力 ----------
    def trial_done_today(self):
        return self.adv.get("trial_date") == datetime.date.today().isoformat()

    def open_trial(self):
        if self.trial_done_today():
            self.speak("今天的試煉已經完成了，明天再來吧！", 3)
            return None
        dlg = TrialDialog(self)
        if not dlg.qs:
            dlg.deleteLater()
            self.speak("找不到日語單字，試煉石室打不開…", 3)
            return None
        show_dialog(dlg)
        return dlg

    def finish_trial(self, score, total):
        a = self.adv
        a["trial_date"] = datetime.date.today().isoformat()
        passed = total > 0 and score >= max(1, total - 1)
        if passed:
            a["badges"] = int(a["badges"]) + 1
            a["badges_total"] = int(a.get("badges_total", 0)) + 1
        self.save_adv()
        if passed:
            self.codex_add("badge")
        if passed:
            left = BADGES_PER_UPGRADE - a["badges"]
            more = f"（再 {left} 個可以換能力）" if left > 0 else "（可以換能力了！）"
            self.fanfare(item_pm("badge", 64), f"試煉通過！答對 {score}/{total}\n獲得「試煉徽章」{more}")
            if left <= 0:
                QTimer.singleShot(2600, lambda: show_dialog(UpgradeDialog(self)))
        else:
            self.set_state("idle", 2)
            self.speak(f"答對 {score}/{total}，差一點點！明天再來挑戰～", 5)
        return passed

    def upgrade(self, kind):
        a = self.adv
        if int(a["badges"]) < BADGES_PER_UPGRADE:
            return False
        if kind == "heart" and int(a["hearts"]) < MAX_HEARTS:
            a["hearts"] = int(a["hearts"]) + 1
            a["hp"] = 2 * a["hearts"]
            text, pm = f"愛心上限 +1！現在有 {a['hearts']} 顆心", heart_pixmap(64)
        elif kind == "stamina" and int(a["stamina"]) < MAX_STAMINA:
            a["stamina"] = int(a["stamina"]) + 1
            self.stamina = 1.0
            text, pm = f"體力 +1 段！滑翔可以飛更久了（{a['stamina']} 段）", stamina_pixmap(64)
        else:
            return False
        a["badges"] = int(a["badges"]) - BADGES_PER_UPGRADE
        self.save_adv()
        self.show_hud(4)
        self.fanfare(pm, text)
        return True

    # ---------- 迷路的光芽 ----------
    def check_seeds(self, now=None, idle=None):
        if not S["seeds_enabled"] or not adventure() or self.seed is not None:
            return None
        now = now or time.time()
        if now < self.next_seed:
            return None
        idle = idle_seconds() if idle is None else idle
        if self.hatch or self.fs_hidden or self.focusing() or idle > 300 or quest_progress("seed_spawn") >= 6:
            return None
        mult = self.find_mult()
        self.next_seed = now + float(S["seed_minutes"]) * 60 * mult * random.uniform(0.7, 1.3)
        bump_daily("seed_spawn")
        self.seed = GlowSeed(self)
        self.seed.show()
        if S["chatter_enabled"]:
            self.speak("咦？桌面上好像有什麼東西在發光…找找看！", 5)
        return self.seed

    def collect_seed(self):
        a = self.adv
        a["seeds"] = int(a["seeds"]) + 1
        n = a["seeds"]
        ing = self.random_ingredient() if random.random() < 0.5 else None
        if ing:
            a["bag"][ing] = a["bag"].get(ing, 0) + 1
        self.save_adv()
        self.codex_add("seed")
        bump_daily("seed")
        if ing:
            self.codex_add(f"ing:{ing}")
        for k, t in SEED_TITLES:
            if n >= k:
                self.codex_add(f"title:{t}")
        st = load_json(STATE_FILE, {})
        st["gems"] = int(st.get("gems", 0)) + 3
        save_json(STATE_FILE, st)
        title = next((t for k, t in SEED_TITLES if k == n), "")
        text = (f"找到迷路的光芽！（第 {n} 顆）晶石 +3" + (f"\n還撿到「{INGREDIENTS[ing]}」" if ing else "")
                + (f"\n獲得稱號「{title}」！" if title else ""))
        self.fanfare(item_pm("sprout_1", 64), text)
        self.gain_xp("seed")
        self.check_quests()
        return n

    # ---------- 營火 ----------
    def check_campfire(self, now=None):
        now = now or datetime.datetime.now()
        night = now.hour >= 21 or now.hour < 5
        want = (S["campfire_enabled"] and adventure() and night and not self.hatch and not self.fs_hidden
                and self.state in ("sleep", "idle") and self.idle_time > SLEEP_AFTER * FPS)
        if want and self.campfire is None:
            self.campfire = Campfire(self)
            self.campfire.show()
            if S["fishing_enabled"] and self.pond is None:    # 營火旁邊多一個小水池
                self.pond = FishingPond(self)
                self.pond.show()
        elif not want and self.campfire is not None:
            self.campfire.remove()
            self.campfire = None
        elif self.campfire is not None:
            self.campfire.place()
            if self.pond is not None and self.pond.mode == "ready":
                self.pond.place()
        return self.campfire is not None

    # ---------- 時光倒流 ----------
    def record_trail(self):
        if self.rewind is None and not self.hatch:
            self.trail.append((self.x(), self.y(), self.direction))
            if len(self.trail) > FPS * 5:
                del self.trail[0]

    def start_rewind(self):
        if self.rewind is not None or self.hatch or len(self.trail) < FPS // 2 or self.state == "drag":
            return False
        self.rewind, self.trail, self.rewind_t = list(self.trail), [], 0
        self.gliding = self.glide_ok = False
        self.vy = 0
        self.bubble.hide()
        return True

    def tick_rewind(self):
        self.rewind_t += 1
        pos = None
        for _ in range(2):                              # 兩倍速倒帶
            if self.rewind:
                pos = self.rewind.pop()
        if pos:
            self.move(int(pos[0]), int(pos[1]))
            self.direction = pos[2]
        if not self.rewind:
            self.rewind = None
            self.vy = 0
            msg = "時光倒流！回到 5 秒前～"
            lh = self.last_hurt
            if lh and time.time() - lh[0] < 10:          # 剛剛摔傷的那一下不算
                a = self.adv
                a["hp"] = min(self.max_hp(), int(a["hp"]) + lh[1])
                a["extra"] = int(a["extra"]) + lh[2]
                self.last_hurt = None
                self.dizzy = 0
                self.save_adv()
                self.show_hud()
                msg = "時光倒流！剛剛摔的不算～"
            self.set_state("fall" if self.y() < self.ground_y() - 1 else "happy", 1.2)
            self.speak(msg, 3)
        self.update()

    # ---------- 冒險第三彈：冒險圖鑑 ----------
    def codex_add(self, key):
        """第一次拿到某樣東西：記下日期（冒險圖鑑看得到）；以前拿過就不動"""
        cx = self.adv.setdefault("codex", {})
        if key in cx:
            return False
        cx[key] = datetime.date.today().isoformat()
        self.save_adv()
        return True

    def codex_count(self):
        a = self.adv
        cx = a.get("codex", {})
        ings = {k for k in INGREDIENTS if f"ing:{k}" in cx or a["bag"].get(k)}
        dishes = {k for k in a["recipes"] if k in DISHES}
        accs = set(self.inventory())
        titles = {t for n, t in SEED_TITLES if int(a["seeds"]) >= n}
        return len(ings) + len(dishes) + len(accs) + len(titles)

    # ---------- 天氣反應：下雨撐芋頭葉、打雷縮起來、大太陽戴探險帽 ----------
    THUNDER_LINES = {"gecko": "轟隆隆！打雷了…守宮要躲到石頭底下…",
                     "cat": "喵！打雷好可怕…毛都炸起來了",
                     "tooth": "打雷了！嚇得我牙根都在抖…"}

    def weather_on(self):
        return bool(S["weather_react"]) and adventure()

    def on_sky(self, sky):
        old, self.sky = self.sky, sky or ""
        if self.sky not in ("rain", "storm"):
            self.hand_mine = ""                             # 雨停了：下一場雨再撐芋頭葉
        st = load_json(STATE_FILE, {})
        st["last_sky"] = self.sky
        save_json(STATE_FILE, st)
        if self.sky != old and self.weather_on() and self.sky in SKY_NAMES and not self.focusing() and not self.hatch:
            line = {"rain": "下雨了！拿芋頭葉當雨傘～", "storm": "外面在打雷…先撐著芋頭葉躲一下",
                    "sun": "大太陽！戴上探險帽出發～" if self.worn().get("head") == "explorer_hat" else "大太陽！今天很適合出去冒險～"}[self.sky]
            if self.state not in ("drag", "fall", "faint"):
                self.set_state("happy", 1.2)
            self.speak(line, 4)
        if self.on_status_changed:
            self.on_status_changed()
        self.update()

    def worn(self, char=None):
        """實際戴在身上的配件：自己在背包選的優先；空著的位置才照節日、天氣自動戴，親手脫掉的不會自己戴回去。
        只有下雨會先把手上的東西換成芋頭葉雨傘（下雨時自己又換了別的，就聽你的）"""
        char, st = char or self.character, load_json(STATE_FILE, {})
        eq, off = self.equipped(char, st), st.get("auto_off", {}).get(char, [])

        def auto(aid):                                              # 可不可以自動戴
            return aid in self.acc_items and aid not in off and self.acc_items[aid]["slot"] not in eq

        hi = self.holiday_item if S["holiday_enabled"] else None
        if hi and auto(hi):                                         # 節日：聖誕帽／紅包
            eq[self.acc_items[hi]["slot"]] = hi
        if self.lunar_hat_on() and auto(NEW_YEAR_HAT):             # v1.57 過年也戴新年小紅帽（手上照樣拿紅包）
            eq[self.acc_items[NEW_YEAR_HAT]["slot"]] = NEW_YEAR_HAT
        if self.umbrella_until > time.time() and "taro_leaf" in self.acc_items and eq.get("hand") in (None, "red_envelope"):
            eq["hand"] = "taro_leaf"                                # 帶傘提醒：撐芋頭葉示範一下
        if self.weather_on():
            if self.sky in ("rain", "storm") and "taro_leaf" in self.acc_items and eq.get("hand") != "rain_torch" and self.hand_mine != char:
                eq["hand"] = "taro_leaf"
            elif self.sky == "sun" and auto("explorer_hat"):
                eq["head"] = "explorer_hat"
        return eq

    def check_thunder(self, now=None):
        """雷雨時每隔一陣子打一次雷：閃一下、縮起來發抖"""
        now = now or time.time()
        if self.sky != "storm" or not self.weather_on() or now < self.next_thunder:
            return False
        self.next_thunder = now + random.uniform(25, 70)
        if self.hatch or self.fs_hidden or self.rewind is not None or self.state in ("drag", "fall", "faint"):
            return False
        self.flash = 8
        self.cower = self.shiver = int(2.5 * FPS)
        self.set_state("idle", 2.5)
        if now - self.thunder_said > 15 * 60 and not self.focusing():
            self.thunder_said = now
            self.speak(self.THUNDER_LINES.get(self.character, "打雷了…好可怕"), 4)
        return True

    def umbrella_rect(self):
        """芋頭葉在畫面上的位置（雨滴打到葉子就停下來）"""
        if self.worn().get("hand") != "taro_leaf":
            return None
        frames, st = self.pick_frames()
        anc = self.meta.get("anchors", {}).get(f"{st}_0", {}) if st else {}
        hx, hy = anc.get("hand", [52, 30])
        sc = SIZE / 64
        if self.direction < 0:
            hx = 64 - hx
        px, py = self.acc_items["taro_leaf"]["pivot"]
        if self.direction < 0:
            px = 36 - px                                # 圖片左右翻轉後，支點也跟著翻
        left, top = self.clamp_hand_x("taro_leaf", (hx - px) * sc, self.direction < 0), (hy - py) * sc
        return QRectF(left, top, 36 * sc, 15 * sc)

    def clamp_hand_x(self, aid, x, flipped=False):
        """手上拿的東西不要超出視窗（齒的手在最邊邊，不然棒棒糖、紅包會被切掉一半）"""
        it = self.acc_items[aid]
        w = it["pm"].width()
        lo, hi = it.get("cols", (0, w - 1))
        if flipped:
            lo, hi = w - 1 - hi, w - 1 - lo
        return min(max(x, -lo), SIZE - 1 - hi)

    def paint_rain(self, p):
        if self.sky not in ("rain", "storm") or not self.weather_on():
            return
        leaf = self.umbrella_rect()
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(140, 186, 236, 190), max(1.0, SIZE / 80)))
        span = SIZE + TOP
        heavy = 14 if self.sky == "storm" else 9
        for i in range(heavy):
            x = SIZE * ((i * 0.137 + 0.04) % 1.0)
            y = -TOP + (self.frame * SIZE / 22 + i * span * 0.61) % span
            ln = SIZE * 0.07
            stop = leaf.top() if leaf is not None and leaf.left() <= x <= leaf.right() else SIZE
            if y + ln < stop:
                p.drawLine(QPointF(x, y), QPointF(x - ln * 0.25, y + ln))
            elif y < stop + ln:                                   # 打在葉子上（或地上）濺起小水花
                p.drawPoint(QPointF(x - 2, stop - 1))
                p.drawPoint(QPointF(x + 2, stop - 2))
        p.restore()

    def paint_flash(self, p):
        """打雷：頭上一道黃色閃電，整個畫面亮一下"""
        p.save()
        p.setOpacity(self.flash / 8)
        p.fillRect(QRectF(0, -TOP, SIZE, SIZE + TOP), QColor(255, 255, 230, 70))
        x, y, s = SIZE * 0.82, -TOP + 2, SIZE / 64
        bolt = QPainterPath()
        for i, (dx, dy) in enumerate(((0, 0), (-5, 9), (-1, 9), (-6, 19), (4, 7), (0, 7), (5, 0))):
            pt = QPointF(x + dx * s * 1.4, y + dy * s * 1.4)
            bolt.moveTo(pt) if i == 0 else bolt.lineTo(pt)
        bolt.closeSubpath()
        p.setPen(QPen(QColor(150, 110, 20), max(1.0, s)))
        p.setBrush(QColor(255, 222, 70))
        p.drawPath(bolt)
        p.restore()

    # ---------- 合成台 ----------
    def can_craft(self, rid):
        if rid not in CRAFT_RECIPES or rid not in self.acc_items:
            return False
        inv = set(self.inventory())
        return rid not in inv and all(k in inv for k in CRAFT_RECIPES[rid])

    def craft(self, rid):
        if not self.can_craft(rid):
            return False
        st = load_json(STATE_FILE, {})
        have = int(st.get("gems", 0))
        if have < CRAFT_PRICE:
            return False
        st["gems"] = have - CRAFT_PRICE
        save_json(STATE_FILE, st)
        self.collect_gift(rid)
        it = self.acc_items[rid]
        a, b = (self.acc_items[k]["name"] for k in CRAFT_RECIPES[rid])
        self.fanfare(it["pm"], f"{a}＋{b}\n合成出「{it['name']}」！")
        return True

    # ---------- 桌面地圖 ----------
    def today_zones(self):
        m = self.adv.get("map", {})
        return list(m.get("zones", [])) if m.get("date") == datetime.date.today().isoformat() else []

    def check_map(self, pos=None):
        """寵物現在在哪一區：第一次來就點亮；15 區全部點亮給晶石和小鑰匙"""
        if not S["map_enabled"] or not adventure() or self.hatch:
            return None
        geo = self.screen_geo()
        cx, cy = pos if pos is not None else (self.x() + SIZE / 2, self.y() + TOP + SIZE / 2)
        z = map_zone(cx, cy, geo)
        m = self.map_for_day(datetime.date.today().isoformat())
        if z in m["zones"]:
            return None
        m["zones"].append(z)
        new_place = self.codex_add(f"zone:{z}")
        regular = self.bump_zone_streak(z)                       # v1.55 常客徽章：連續 7 天來同一個地方
        self.save_adv()
        bump_daily("map")
        self.check_quests()
        if len(m["zones"]) >= MAP_COLS * MAP_ROWS:
            self.adv["maps_done"] = int(self.adv.get("maps_done", 0)) + 1
            self.save_adv()
            st = load_json(STATE_FILE, {})
            st["gems"] = int(st.get("gems", 0)) + MAP_REWARD
            save_json(STATE_FILE, st)
            text = f"今天的地圖全部點亮了！晶石 +{MAP_REWARD}"
            if self.state in ("drag", "fall"):
                self.speak(text, 4)                     # 還抓在手上：先用說的，不要打斷拖拉
            else:
                self.fanfare(item_pm("map", 64), text)
            self.give_key("map")
        elif new_place and len(m["zones"]) > 1 and not self.focusing() and S["chatter_enabled"]:
            self.speak(f"發現新地點「{MAP_NAMES[z]}」！（右鍵 → 冒險 → 桌面地圖）", 3)
        if regular:
            self.give_regular_badge(z)
        return z

    # ---------- v1.55 常客徽章 ----------
    def bump_zone_streak(self, z, day=None):
        """今天第一次來第 z 區：昨天也來過 → 連續天數 +1，不然從 1 開始。剛好滿 7 天回傳 True（每個地方只送一次）"""
        day = day or datetime.date.today()
        sk = self.adv.get("zone_streak") if isinstance(self.adv.get("zone_streak"), dict) else {}
        rec = sk.get(str(z)) if isinstance(sk.get(str(z)), list) and len(sk.get(str(z))) == 2 else ["", 0]
        last, n = str(rec[0]), int(rec[1] or 0) if str(rec[1]).isdigit() else 0
        if last == day.isoformat():
            return False
        n = n + 1 if last == (day - datetime.timedelta(days=1)).isoformat() else 1
        sk[str(z)] = [day.isoformat(), n]
        self.adv["zone_streak"] = sk
        self.save_adv()
        return n >= REGULAR_DAYS and f"regular:{z}" not in self.adv.get("codex", {})

    def zone_streak(self, z, day=None):
        """第 z 區現在連續來了幾天（昨天或今天有來才算數）"""
        day = day or datetime.date.today()
        rec = (self.adv.get("zone_streak") or {}).get(str(z)) if isinstance(self.adv.get("zone_streak"), dict) else None
        if not isinstance(rec, list) or len(rec) != 2:
            return 0
        if str(rec[0]) not in (day.isoformat(), (day - datetime.timedelta(days=1)).isoformat()):
            return 0
        try:
            return int(rec[1])
        except (TypeError, ValueError):
            return 0

    def best_zone_streak(self, day=None):
        """哪個地方連續最多天：(第幾區, 幾天)；都沒有 → (None, 0)"""
        best = (None, 0)
        for z in range(MAP_COLS * MAP_ROWS):
            n = self.zone_streak(z, day)
            if n > best[1]:
                best = (z, n)
        return best

    def streak_text(self):
        """桌面地圖的說明：現在連續最多天的地方"""
        z, n = self.best_zone_streak()
        if z is None or n < 2:
            return ""
        got = f"regular:{z}" in self.adv.get("codex", {})
        return f"（「{MAP_NAMES[z]}」已經連續 {n} 天" + ("，徽章拿到了）" if got else f"，再 {max(0, REGULAR_DAYS - n)} 天）")

    def give_regular_badge(self, z):
        """連續 7 天來同一個地方：收進冒險圖鑑的「常客徽章」，送晶石"""
        if not self.codex_add(f"regular:{z}"):
            return False
        st = load_json(STATE_FILE, {})
        st["gems"] = int(st.get("gems", 0)) + REGULAR_GEMS
        save_json(STATE_FILE, st)
        text = f"連續 {REGULAR_DAYS} 天都來「{MAP_NAMES[z]}」！\n送你一枚「{MAP_NAMES[z]}常客徽章」，晶石 +{REGULAR_GEMS}"
        if self.check_spot_prize():                              # v1.56 集滿 5 枚：再送「老地方胸章」
            text += f"\n常客徽章集滿 {SPOT_GOAL} 枚了！再送你一枚「{self.acc_items[SPOT_PRIZE]['name']}」（右鍵 → 背包）"
        if self.state in ("drag", "fall"):
            self.speak(text, 5)
        else:
            self.fanfare(item_pm("badge", 64), text)
        return True

    def regular_badges(self):
        """v1.56 拿到幾枚常客徽章"""
        cx = self.adv.get("codex", {}) if isinstance(self.adv.get("codex"), dict) else {}
        return sum(1 for k in cx if str(k).startswith("regular:"))

    def check_spot_prize(self):
        """v1.56 常客徽章集滿 5 枚：送原創的「老地方胸章」配件（只送一次）。有送 → True"""
        if self.regular_badges() < SPOT_GOAL or SPOT_PRIZE not in self.acc_items or SPOT_PRIZE in self.inventory():
            return False
        self.collect_gift(SPOT_PRIZE)
        return True

    def add_mount_print(self, pos=None, day=None):
        """v1.51 坐騎散步足跡：騎著坐騎走過的地方在桌面地圖上留一個記號（地上的腳印、飛的小雲、水上的小浪）。
        存的是螢幕上的比例位置（0～1），一天最多 120 個；回傳這次記下的那一筆"""
        if not S["map_enabled"] or not self.mount or self.hatch:
            return None
        geo = self.screen_geo()
        cx, cy = pos if pos is not None else (self.x() + SIZE / 2, self.y() + TOP + SIZE)
        fx = max(0.0, min(1.0, (cx - geo.left()) / max(1, geo.width())))
        fy = max(0.0, min(1.0, (cy - geo.top()) / max(1, geo.height())))
        m = self.map_for_day((day or datetime.date.today()).isoformat())
        prints = m.setdefault("prints", [])
        if len(prints) >= PRINT_MAX:
            return None
        rec = [round(fx, 3), round(fy, 3), self.mount.get("kind", "ground"), self.direction]
        prints.append(rec)
        self.save_adv()
        return rec

    def today_prints(self):
        m = self.adv.get("map", {})
        return list(m.get("prints", [])) if m.get("date") == datetime.date.today().isoformat() else []

    def map_for_day(self, day):
        """今天的地圖；換日的時候重新起霧，舊的足跡先收進 map_prev（v1.52 足跡回顧看得到昨天的）"""
        m = self.adv.get("map", {})
        if m.get("date") != day:
            if m.get("prints"):
                self.adv["map_prev"] = {"date": m.get("date", ""), "prints": list(m["prints"])}
                self.keep_week_prints(m.get("date", ""), m["prints"], day)    # v1.53 足跡一週回顧
            m = {"date": day, "zones": []}
            self.adv["map"] = m
        return m

    def keep_week_prints(self, date, prints, today):
        """v1.53 換日時把那一天的足跡收進 map_week，只留最近 7 天"""
        try:
            cut = (datetime.date.fromisoformat(str(today)[:10]) - datetime.timedelta(days=PRINT_DAYS - 1)).isoformat()
        except ValueError:
            return
        wk = [w for w in self.adv.get("map_week", []) if isinstance(w, dict) and w.get("date") != date]
        wk.append({"date": date, "prints": list(prints)})
        self.adv["map_week"] = sorted([w for w in wk if str(w.get("date", "")) >= cut], key=lambda w: w["date"])[-PRINT_DAYS:]

    def week_prints(self, today=None):
        """v1.53 最近 7 天的足跡疊在一起：[(fx, fy, 種類, 方向, 幾天前)]（今天 0、昨天 1…）"""
        today = today or datetime.date.today()
        out, seen = [], set()
        srcs = [self.adv.get("map", {}), self.adv.get("map_prev", {})] + list(self.adv.get("map_week", []) or [])
        for src in srcs:
            if not isinstance(src, dict) or src.get("date") in seen:
                continue
            try:
                age = (today - datetime.date.fromisoformat(str(src.get("date", ""))[:10])).days
            except ValueError:
                continue
            if not 0 <= age < PRINT_DAYS:
                continue
            seen.add(src["date"])
            for pr in src.get("prints", []) or []:
                if isinstance(pr, (list, tuple)) and len(pr) >= 4:
                    out.append((pr[0], pr[1], pr[2], pr[3], age))
        return out

    def yesterday_prints(self, today=None):
        """v1.52 足跡回顧：昨天騎坐騎走過的足跡（今天還沒換過地圖的話，昨天的還在 map 裡）"""
        y = ((today or datetime.date.today()) - datetime.timedelta(days=1)).isoformat()
        m = self.adv.get("map", {})
        if m.get("date") == y:
            return list(m.get("prints", []))
        prev = self.adv.get("map_prev", {})
        return list(prev.get("prints", [])) if isinstance(prev, dict) and prev.get("date") == y else []

    # ---------- 釣魚 ----------
    def can_fish(self):
        return quest_progress("fish") < int(S["fish_per_day"])

    def catch_fish(self):
        if not self.can_fish():
            return 0
        n = 2 if random.random() < 0.15 else 1
        self.add_ingredient("fish", n)
        bump_daily("fish")
        self.adv["fish"] = int(self.adv.get("fish", 0)) + n
        self.save_adv()
        self.codex_add("fishing")
        self.fanfare(item_pm("ing_fish", 64), "大豐收！一次釣到 2 條河魚！" if n == 2 else "釣到了「河魚」！")
        self.gain_xp("fish")
        self.check_quests()
        return n

    def toggle_pond(self):
        if self.pond is not None:
            self.pond.remove()
            self.pond = None
            return None
        if not S["fishing_enabled"]:
            return None
        self.pond = FishingPond(self)
        self.pond.show()
        self.direction = -self.pond.side
        self.set_state("idle", 3)
        return self.pond

    # ---------- 角笛小曲 ----------
    def horn_on(self):
        return bool(S["horn_tunes"]) and self.worn().get("neck") in HORNS

    def play_tune(self, kind, quiet=False):
        if kind not in TUNES or not self.horn_on() or self.fs_hidden:
            return False
        name, notes = TUNES[kind]
        try:
            PLAY_SOUND(tune_file(kind), S["horn_volume"])
        except Exception as err:
            print("[角笛] 播放失敗：", err)
        for i in range(len(notes)):                     # 頭上飄出音符
            side = 1 if i % 2 else -1
            self.notes.append({"x": side * random.uniform(0.15, 0.35), "y": -0.05 * i, "age": 0,
                               "ch": "♪♫"[i % 2], "drift": side * 0.002})
        if self.state not in ("drag", "fall", "faint"):
            self.set_state("happy", 1.5)
        if not quiet:
            self.speak(f"♪ 用角笛吹了一段「{name}」", 3)
        return True

    def check_morning_tune(self, now=None, idle=None):
        """早上 6 點後第一次在電腦前：吹一段晨光小曲"""
        now = now or datetime.datetime.now()
        today = now.date().isoformat()
        if now.hour < 6 or self.adv.get("tune_day") == today or not self.horn_on():
            return False
        idle = idle_seconds() if idle is None else idle
        if idle > 120 or self.focusing() or self.hatch:
            return False
        self.adv["tune_day"] = today
        self.save_adv()
        return self.play_tune("morning")

    # ---------- 小鑰匙與每週大寶箱 ----------
    def give_key(self, why):
        """why: quests（任務全部完成）/ map（地圖全部點亮），各一天一把"""
        if not S["weekly_chest"] or not adventure():
            return False
        a = self.adv
        today = datetime.date.today().isoformat()
        kd = a.setdefault("key_days", {})
        if kd.get(why) == today:
            return False
        kd[why] = today
        a["keys"] = int(a.get("keys", 0)) + 1
        a["keys_total"] = int(a.get("keys_total", 0)) + 1
        self.save_adv()
        self.codex_add("key")
        k = a["keys"]
        more = "集滿了！週日會掉下大寶箱" if k >= KEYS_FOR_CHEST else f"再 {KEYS_FOR_CHEST - k} 把就能打開週日的大寶箱"
        text = f"獲得一把小鑰匙！（{k} / {KEYS_FOR_CHEST}）\n{more}"
        if self.fan or self.state in ("drag", "fall"):  # 正在舉寶物或被抓著 → 等一下再舉鑰匙
            QTimer.singleShot(2600, lambda: self.fanfare(item_pm("key", 64), text))
        else:
            self.fanfare(item_pm("key", 64), text)
        self.check_big_chest()
        return True

    def check_big_chest(self, day=None):
        if not S["weekly_chest"] or not adventure() or self.big_chest is not None or self.hatch:
            return None
        day = day or datetime.date.today()
        a = self.adv
        if day.weekday() != 6 or int(a.get("keys", 0)) < KEYS_FOR_CHEST or a.get("chest_week") == week_id(day):
            return None
        self.big_chest = BigChest(self)
        self.big_chest.show()
        if S["chatter_enabled"]:
            self.speak("咚！天上掉下一個好大的寶箱！用小鑰匙打開看看～", 5)
        return self.big_chest

    def open_big_chest(self):
        a = self.adv
        if int(a.get("keys", 0)) < KEYS_FOR_CHEST:
            return None
        a["keys"] = int(a["keys"]) - KEYS_FOR_CHEST
        a["chest_week"] = week_id()
        a["chests"] = int(a.get("chests", 0)) + 1
        ings = [self.random_ingredient() for _ in range(2)]
        for ing in ings:
            a["bag"][ing] = a["bag"].get(ing, 0) + 1
        self.save_adv()
        for ing in ings:
            self.codex_add(f"ing:{ing}")
        self.codex_add("bigchest")
        st = load_json(STATE_FILE, {})
        st["gems"] = int(st.get("gems", 0)) + BIG_CHEST_GEMS
        save_json(STATE_FILE, st)
        locked = self.locked_items()
        aid = random.choice(locked) if locked else None
        if aid:
            self.collect_gift(aid)
        lines = [f"晶石 +{BIG_CHEST_GEMS}", "食材：" + "、".join(INGREDIENTS[i] for i in ings)]
        if aid:
            lines.insert(0, f"配件「{self.acc_items[aid]['name']}」")
        pm = self.acc_items[aid]["pm"] if aid else item_pm("bigchest_open", 64)
        self.fanfare(pm, "打開每週大寶箱！\n" + "\n".join(lines))
        if self.on_status_changed:
            self.on_status_changed()
        return {"gems": BIG_CHEST_GEMS, "item": aid, "ings": ings}

    # ---------- 冒險第二彈的畫面 ----------
    HEART = ["0110110", "1111111", "1111111", "0111110", "0011100", "0001000"]

    def hud_size(self):
        """愛心列有幾顆、一格像素多大（羈絆愛心要排在它下面）"""
        n = int(self.adv["hearts"]) + (int(self.adv["extra"]) + 1) // 2
        return n, max(1.0, min(SIZE * 0.92 / (max(1, n) * 8), SIZE / 64 * 1.6))

    def paint_hud(self, p):
        """愛心列：受傷、補血、升級時在頭上出現幾秒"""
        if not self.hud_t or not S["hearts_enabled"]:
            return
        a = self.adv
        hearts, extra, hp = int(a["hearts"]), int(a["extra"]), int(a["hp"])
        n, px = self.hud_size()
        x0, y0 = (SIZE - n * 8 * px) / 2, -TOP + 2
        p.save()
        p.setOpacity(min(1.0, self.hud_t / 15))
        for i in range(n):
            gold = i >= hearts
            fill = min(2, extra - 2 * (i - hearts)) if gold else max(0, min(2, hp - 2 * i))
            on = QColor(244, 196, 64) if gold else QColor(222, 58, 70)
            for r, row in enumerate(self.HEART):
                for c, ch in enumerate(row):
                    if ch == "1":
                        col = on if (fill == 2 or (fill == 1 and c < 4)) else QColor(52, 40, 36, 170)
                        p.fillRect(QRectF(x0 + i * 8 * px + c * px, y0 + r * px, px, px), col)
            if fill:
                p.fillRect(QRectF(x0 + i * 8 * px + px, y0 + px, px, px), QColor(255, 236, 236))
        p.restore()

    def paint_stamina(self, p):
        """體力圈：滑翔時在旁邊出現，快用完會閃紅色"""
        if not S["hearts_enabled"] or not (self.gliding or self.stam_show):
            return
        r = SIZE * 0.1
        cx = SIZE - r - 3 if self.direction > 0 else r + 3
        cy = SIZE * 0.2
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(1.0 if self.gliding else min(1.0, self.stam_show / 12))
        p.setPen(QPen(QColor(40, 34, 28, 170), r * 0.6))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(cx, cy), r, r)
        low = self.stamina < 0.25 and (self.frame // 4) % 2
        p.setPen(QPen(QColor(232, 84, 64) if low else QColor(240, 204, 92), r * 0.42, Qt.SolidLine, Qt.FlatCap))
        p.drawArc(QRectF(cx - r, cy - r, 2 * r, 2 * r), 90 * 16, int(-360 * 16 * max(0.0, self.stamina)))
        p.restore()

    def head_y(self):
        anchors = self.meta.get("anchors", {})
        head = next(iter(anchors.values()), {}).get("head", [32, 9]) if anchors else [32, 9]
        return SIZE * head[1] / 64

    def paint_dizzy(self, p):
        cy = self.head_y() - SIZE * 0.04
        p.save()
        p.setPen(QPen(QColor(255, 214, 80), max(1.5, SIZE / 50)))
        for i in range(3):
            ang = self.frame * 0.18 + i * 2.09
            x, y, s = SIZE / 2 + math.cos(ang) * SIZE * 0.22, cy + math.sin(ang) * SIZE * 0.06, SIZE * 0.04
            p.drawLine(QPointF(x - s, y), QPointF(x + s, y))
            p.drawLine(QPointF(x, y - s), QPointF(x, y + s))
        p.restore()

    def paint_glow(self, p, back):
        """閃閃發光（吃了蜂蜜燉莓果）：身體周圍一閃一閃的星光"""
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        if back:
            g = QRadialGradient(QPointF(SIZE / 2, SIZE * 0.6), SIZE * 0.55)
            g.setColorAt(0, QColor(255, 240, 170, 70))
            g.setColorAt(1, QColor(255, 240, 170, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(g)
            p.drawEllipse(QPointF(SIZE / 2, SIZE * 0.6), SIZE * 0.55, SIZE * 0.45)
        else:
            p.setPen(QPen(QColor(255, 236, 140), max(1.2, SIZE / 64)))
            for i, (fx, fy) in enumerate(((0.12, 0.4), (0.86, 0.3), (0.2, 0.85), (0.82, 0.78), (0.5, 0.12))):
                k = (self.frame // 5 + i * 3) % 8
                if k < 4:
                    s = SIZE * 0.025 * (1 + (k % 2))
                    x, y = SIZE * fx, SIZE * fy
                    p.drawLine(QPointF(x - s, y), QPointF(x + s, y))
                    p.drawLine(QPointF(x, y - s), QPointF(x, y + s))
        p.restore()

    def paint_breath(self, p):
        """冷到發抖：嘴巴前面冒出白白的霧"""
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        k = (self.frame % 30) / 30
        mx = SIZE * (0.62 if self.direction > 0 else 0.38) + self.direction * k * SIZE * 0.12
        my = SIZE * 0.42 - k * SIZE * 0.08
        p.setBrush(QColor(235, 245, 255, int(170 * (1 - k))))
        p.drawEllipse(QPointF(mx, my), SIZE * (0.03 + 0.04 * k), SIZE * (0.025 + 0.03 * k))
        p.restore()

    def paint_rewind(self, p):
        """時光倒流：金色的圈圈逆時針轉、光點往回飄"""
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        t = self.rewind_t
        p.setPen(QPen(QColor(255, 214, 120, 200), max(1.5, SIZE / 48)))
        r = SIZE * 0.46
        for k in range(3):
            start = int((-t * 12 + k * 120) * 16)
            p.drawArc(QRectF(SIZE / 2 - r, SIZE * 0.55 - r, 2 * r, 2 * r), start, 60 * 16)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 236, 170, 200))
        for i in range(6):
            ph = (t * 2 + i * 9) % 40
            p.drawEllipse(QPointF(SIZE * (0.15 + 0.14 * i), SIZE * 0.9 - ph * SIZE / 50), SIZE / 45, SIZE / 45)
        p.restore()

    def paint_egg(self, p, name, dx=0.0, dy=0.0, scale=1.0, opacity=1.0, rot=0.0):
        pm = self.eggs.get(name)
        if pm is None or opacity <= 0 or scale <= 0:
            return
        w, h = pm.width() * scale, pm.height() * scale
        p.save()
        p.setOpacity(max(0.0, min(1.0, opacity)))
        p.translate(SIZE / 2 + dx, SIZE + dy)           # 以蛋的底部中央為基準
        p.rotate(rot)
        p.drawPixmap(QRectF(-w / 2, -h, w, h), pm, QRectF(pm.rect()))
        p.restore()

    # ---------- 換場動畫共用的小工具 ----------
    def char_image(self, oy=0.0):
        """把目前的角色畫成一張圖（含頭頂空間），方便做溶解、變色"""
        img = QImage(SIZE, SIZE + TOP, QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        q = QPainter(img)
        q.translate(0, TOP)
        self.paint_character(q, oy=oy)
        q.end()
        return img

    @staticmethod
    def tint(img, color, alpha):
        """把角色整隻染上一層顏色（變身前發光用）"""
        if alpha <= 0:
            return img
        q = QPainter(img)
        q.setCompositionMode(QPainter.CompositionMode_SourceAtop)
        c = QColor(color)
        c.setAlpha(max(0, min(255, int(alpha))))
        q.fillRect(img.rect(), c)
        q.end()
        return img

    @staticmethod
    def fx_layer():
        """64 × 88 的像素特效圖層（跟角色同一個像素格子，放大後才會是像素風）"""
        img = QImage(64, 88, QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        return img

    def draw_fx(self, p, img):
        p.drawImage(QRectF(0, -TOP, SIZE, SIZE + TOP), img)       # 不平滑放大 → 保持像素感

    @staticmethod
    def fx_sparkle(q, x, y, r, color):
        q.setPen(color)
        q.drawLine(int(x - r), int(y), int(x + r), int(y))
        q.drawLine(int(x), int(y - r), int(x), int(y + r))
        q.setPen(QColor(255, 255, 255))
        q.drawPoint(int(x), int(y))

    # ---------- 換場 1：煙霧變身 ----------
    PUFFS = [(0, 0, 13), (-13, 5, 9), (13, 5, 9), (-9, -11, 10), (9, -11, 10),
             (-17, 15, 8), (17, 15, 8), (0, -21, 9), (0, 17, 10), (-6, 9, 8), (6, -3, 8)]

    def paint_trans_smoke(self, p):
        t = self.hatch["t"]
        if t < 40:                                      # 舊角色：縮一下、越來越亮
            k = min(1.0, t / 30)
            img = self.tint(self.char_image(), QColor(255, 255, 255), 230 * k)
            p.save()
            p.translate(SIZE / 2, SIZE)
            p.scale(1 + 0.08 * math.sin(t * 0.6) * k, 1 - 0.1 * k)
            p.translate(-SIZE / 2, -SIZE)
            p.drawImage(QPointF(0, -TOP), img)
            p.restore()
        elif t > 46:
            self.paint_character(p)
        fx = self.fx_layer()
        q = QPainter(fx)
        cx, cy = 32, 24 + 38
        puffs = []
        for i, (dx, dy, rmax) in enumerate(self.PUFFS):
            if t < 48:                                  # 煙霧一朵一朵冒出來
                k = max(0.0, min(1.0, (t - 6 - i * 1.6) / 14))
                r, ox, oy = rmax * (1 - (1 - k) ** 2), 0.0, 0.0
            else:                                       # 煙散開、變小
                k = min(1.0, (t - 48) / 34)
                r = rmax * (1 - k) * (1 + 0.25 * k)
                ox, oy = dx * 0.6 * k, (dy * 0.5 - 10) * k
            if r >= 1:
                puffs.append((cx + dx + ox, cy + dy + oy, r))
        q.setPen(Qt.NoPen)
        # 三層：深色外框 → 灰色陰影 → 往左上偏一點的白色亮面，疊起來就是一團像素雲
        for color, grow, shift in ((QColor(112, 104, 128), 1, 0), (QColor(212, 212, 228), 0, 0),
                                   (QColor(248, 246, 252), -1, -1)):
            q.setBrush(color)
            for x, y, r in puffs:
                rr = max(1.0, r + grow)
                q.drawEllipse(QRectF(round(x + shift - rr), round(y + shift - rr), round(rr * 2), round(rr * 2)))
        if 44 <= t < 84:                                # 星星往外飛
            k = (t - 44) / 40
            for i in range(7):
                ang = i * 2 * math.pi / 7 + 0.3
                dist = 8 + 26 * k
                self.fx_sparkle(q, cx + math.cos(ang) * dist, cy - 4 + math.sin(ang) * dist * 0.8,
                                2 if k < 0.6 else 1, QColor(255, 214, 90))
        q.end()
        self.draw_fx(p, fx)

    # ---------- 換場 2：傳送門 ----------
    def paint_trans_portal(self, p):
        t = self.hatch["t"]
        color = BUBBLE_COLORS.get(self.hatch["to"], QColor(120, 120, 220))
        if t < 18:
            rx = 26 * (1 - (1 - t / 18) ** 2)
        elif t < 112:
            rx = 26 + (1.5 * math.sin(t * 0.4) if 60 <= t < 74 else 0)
        else:
            rx = 26 * max(0.0, 1 - (t - 112) / 18)
        cx, cy = 32, 24 + 60
        ry = max(1.0, rx * 0.3)
        glow = 1.0 if 60 <= t < 74 else 0.0

        def portal(front):
            fx = self.fx_layer()
            q = QPainter(fx)
            if rx >= 1:
                q.setPen(Qt.NoPen)
                ring = QColor(color).lighter(130)
                if not front:
                    q.setBrush(QColor(40, 26, 70))
                    q.drawEllipse(QRectF(round(cx - rx), round(cy - ry), round(rx * 2), round(ry * 2)))
                    inner = QColor(255, 255, 255) if glow else QColor(color).darker(150)
                    for j in range(10):                          # 旋轉的漩渦
                        ang = j * 2 * math.pi / 10 + t * 0.22
                        for rad, c in ((0.75, ring), (0.45, inner)):
                            q.setPen(c)
                            q.drawPoint(round(cx + math.cos(ang) * rx * rad), round(cy + math.sin(ang) * ry * rad))
                    q.setPen(Qt.NoPen)
                q.setBrush(Qt.NoBrush)
                q.setPen(QPen(ring, 2))
                rect = QRectF(round(cx - rx), round(cy - ry), round(rx * 2), round(ry * 2))
                if front:
                    q.drawArc(rect, 180 * 16, 180 * 16)          # 前面那一半的光圈蓋在角色上
                else:
                    q.drawArc(rect, 0, 180 * 16)
            if front and (t > 100 or glow):                       # 閃光和星星
                for i in range(5):
                    a = i * 1.3 + t * 0.15
                    self.fx_sparkle(q, cx + math.cos(a) * (rx + 4), cy - 10 - abs(math.sin(a)) * 18, 1,
                                    QColor(255, 236, 140))
            q.end()
            self.draw_fx(p, fx)

        portal(front=False)
        ground = SIZE * 60 / 64
        p.save()
        if t < 18:
            self.paint_character(p)
        elif t < 70:                                    # 舊角色慢慢沉進傳送門
            k = (t - 18) / 42
            p.setClipRect(QRectF(0, -TOP, SIZE, ground + TOP))
            self.paint_character(p, oy=SIZE * 1.05 * k * k)
        elif t < 92:                                    # 新角色從傳送門升上來
            k = (t - 70) / 22
            p.setClipRect(QRectF(0, -TOP, SIZE, ground + TOP))
            self.paint_character(p, oy=SIZE * (1 - k) ** 2)
        elif t < 112:                                   # 跳出來
            self.paint_character(p, oy=-SIZE * 0.22 * math.sin(math.pi * (t - 92) / 20))
        else:
            self.paint_character(p)
        p.restore()
        portal(front=True)

    # ---------- 換場 3：光束傳送 ----------
    def paint_trans_beam(self, p):
        t = self.hatch["t"]
        noise = self.hatch["noise"]
        if t < 12:
            w = 22 * t / 12
        elif t < 96:
            w = 22.0
        else:
            w = 22 * max(0.0, 1 - (t - 96) / 16)
        beam = self.fx_layer()
        q = QPainter(beam)
        if w >= 1:
            q.fillRect(QRectF(round(32 - w / 2), 0, round(w), 87), QColor(120, 220, 255, 70))
            q.fillRect(QRectF(round(32 - w / 6), 0, max(1, round(w / 3)), 87), QColor(220, 248, 255, 90))
            for i in range(6):                                    # 光束裡往上飄的光點
                yy = (87 - (t * 2 + i * 15) % 87)
                q.fillRect(QRectF(round(32 - w / 2 + (i * 7) % max(1, int(w))), yy, 1, 2), QColor(255, 255, 255, 200))
        q.end()
        self.draw_fx(p, beam)

        if t < 56:
            prog = max(0.0, (t - 12) / 38) * 1.12               # 舊角色從上往下溶解
            show = lambda v: v >= prog
            band = lambda v: prog <= v < prog + 0.12
        else:
            prog = max(0.0, (t - 60) / 36) * 1.12               # 新角色從上往下出現
            show = lambda v: v < prog
            band = lambda v: prog - 0.12 <= v < prog
        img = self.char_image()
        bw, bh = SIZE / 16, (SIZE + TOP) / 22
        q = QPainter(img)
        parts = []
        for r in range(22):
            for c in range(16):
                v = 0.72 * r / 21 + 0.28 * noise[r][c]
                rect = QRectF(c * bw, r * bh, bw + 0.5, bh + 0.5)
                if not show(v):
                    q.setCompositionMode(QPainter.CompositionMode_Clear)
                    q.fillRect(rect, Qt.transparent)
                    if t < 56 and prog - 0.2 < v < prog:           # 剛溶解的地方飄出光點
                        parts.append((rect.center().x(), rect.center().y() - (prog - v) * SIZE * 1.4, (prog - v) / 0.2))
                elif band(v):
                    q.setCompositionMode(QPainter.CompositionMode_SourceAtop)
                    q.fillRect(rect, QColor(150, 235, 255, 190))
        q.end()
        p.drawImage(QPointF(0, -TOP), img)
        if parts:
            p.save()
            p.setPen(Qt.NoPen)
            sz = max(1.5, SIZE / 64 * 1.5)
            for x, y, age in parts:
                p.setOpacity(max(0.0, 1 - age))
                p.setBrush(QColor(200, 245, 255))
                p.drawRect(QRectF(x - sz / 2, y - TOP, sz, sz))
            p.restore()

    # ---------- 換場 4：遺跡光陣 ----------
    def paint_trans_ruins(self, p):
        """地上浮現發光的原創幾何光陣 → 舊角色從腳開始化成光點往上飄 → 光柱升起，新角色從光裡出現"""
        t = self.hatch["t"]
        noise = self.hatch["noise"]
        tr = TRANSITIONS["ruins"]
        sw, end = tr["switch"], tr["end"]
        cx, cy = 32, 82
        fade = 1.0 if t < end - 24 else max(0.0, (end - t) / 24)
        pulse = 0.75 + 0.25 * math.sin(t * 0.25)
        draw = min(1.0, t / 20)
        gold = QColor(250, 214, 120, int(230 * fade * pulse))
        mint = QColor(160, 230, 196, int(210 * fade))
        glyph = self.fx_layer()
        q = QPainter(glyph)
        q.setBrush(Qt.NoBrush)
        q.setPen(gold)                                      # 外圈（從上面開始一圈畫出來）
        q.drawArc(QRectF(cx - 28, cy - 5, 56, 10), 90 * 16, int(360 * 16 * draw))
        q.setPen(mint)                                      # 內圈（反方向畫）
        q.drawArc(QRectF(cx - 18, cy - 3, 36, 6), 270 * 16, int(-360 * 16 * draw))
        if draw >= 1:
            q.setPen(gold)                                  # 內圈裡的菱形＋外圈上的 8 個刻度
            q.drawPolygon(QPolygonF([QPointF(cx - 18, cy), QPointF(cx, cy - 3), QPointF(cx + 18, cy), QPointF(cx, cy + 3)]))
            for i in range(8):
                ang = i * math.pi / 4 + t * 0.02
                px_, py_ = cx + 28 * math.cos(ang), cy + 5 * math.sin(ang)
                q.fillRect(QRectF(round(px_) - 1, round(py_), 2, 1), QColor(255, 244, 200, int(240 * fade)))
            q.fillRect(QRectF(cx - 1, cy - 1, 2, 2), QColor(255, 250, 230, int(255 * fade * pulse)))
        q.end()
        self.draw_fx(p, glyph)

        bw, bh = SIZE / 16, (SIZE + TOP) / 22
        if t < sw:                                          # 舊角色：從腳開始化成金色光點
            prog = max(0.0, (t - 12) / 40) * 1.15
            img = self.char_image()
            q = QPainter(img)
            parts = []
            for r in range(22):
                for c in range(16):
                    v = 0.65 * (1 - r / 21) + 0.35 * noise[r][c]
                    rect = QRectF(c * bw, r * bh, bw + 0.5, bh + 0.5)
                    if v < prog:
                        q.setCompositionMode(QPainter.CompositionMode_Clear)
                        q.fillRect(rect, Qt.transparent)
                        if prog - 0.25 < v:
                            parts.append((rect.center().x(), rect.center().y() - (prog - v) * SIZE * 1.6, (prog - v) / 0.25))
                    elif v < prog + 0.1:
                        q.setCompositionMode(QPainter.CompositionMode_SourceAtop)
                        q.fillRect(rect, QColor(255, 220, 140, 170))
            q.end()
            p.drawImage(QPointF(0, -TOP), img)
            if parts:
                p.save()
                p.setPen(Qt.NoPen)
                sz = max(1.5, SIZE / 64 * 1.5)
                for x, y, age in parts[::2]:
                    p.setOpacity(max(0.0, 1 - age))
                    p.setBrush(QColor(255, 232, 160))
                    p.drawRect(QRectF(x - sz / 2, y - TOP, sz, sz))
                p.restore()
        else:                                               # 新角色：從光柱裡慢慢出現，金色慢慢退掉
            k = min(1.0, (t - sw) / 30)
            img = self.tint(self.char_image(), QColor(255, 232, 170), 255 * (1 - k))
            p.save()
            p.setOpacity(min(1.0, (t - sw) / 12))
            p.drawImage(QPointF(0, -TOP), img)
            p.restore()

        start = sw - 18                                     # 光柱：從光陣往上長出來，最後變細消失
        if start <= t < end - 14:
            grow = min(1.0, (t - start) / 10)
            shrink = 1.0 if t < end - 34 else max(0.0, (end - 14 - t) / 20)
            w = 16 * shrink
            h = 86 * grow
            beam = self.fx_layer()
            q = QPainter(beam)
            if w >= 1:
                q.fillRect(QRectF(round(cx - w / 2), round(cy - h), round(w), round(h)), QColor(255, 226, 150, 80))
                q.fillRect(QRectF(round(cx - w / 6), round(cy - h), max(1, round(w / 3)), round(h)), QColor(255, 246, 214, 110))
                for i in range(5):                          # 光柱裡往上飄的小光點
                    yy = cy - (t * 2 + i * 17) % max(1, int(h))
                    q.fillRect(QRectF(round(cx - w / 2 + (i * 5) % max(1, int(w))), yy, 1, 2), QColor(255, 255, 240, 210))
            q.end()
            self.draw_fx(p, beam)

    # ---------- 換場 6：紙箱驚喜（v1.30）----------
    def paint_trans_box(self, p):
        """紙箱從天上掉下來蓋住舊角色 → 搖一搖 → 蓋子彈開，新角色跳出來 → 紙箱倒下淡出"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["box"]["switch"], TRANSITIONS["box"]["end"]
        ground = 86                                         # 特效圖層裡的地面（64 × 88，角色腳在 24 + 62）
        if t < 16:                                          # 掉下來
            k = t / 16
            by = ground - 120 * (1 - k * k)
        else:
            by = ground + (1 if t in (16, 17) else 0)       # 落地的時候壓一下
        wob = 0
        if 26 <= t < sw:                                    # 裡面有東西在動，紙箱左右搖
            wob = round(2 * math.sin((t - 26) * 0.55))
        jump = 0.0
        if t >= sw:                                         # 新角色跳出來
            u = t - sw
            jump = -SIZE * 0.5 * math.sin(math.pi * min(1.0, u / 26)) if u < 26 else 0.0
        if t < 18:
            self.paint_character(p)
        fade = 1.0 if t < end - 22 else max(0.0, (end - t) / 22)
        if fade <= 0:
            self.paint_character(p)
            return
        fx = self.fx_layer()
        q = QPainter(fx)
        q.setOpacity(fade)
        x0, x1, top = 12 + wob, 52 + wob, round(by) - 28
        lean = 0 if t < sw + 28 else min(10, (t - sw - 28) // 2)      # 跳出來之後紙箱往旁邊倒一點
        outline, box, dark, light = QColor(96, 64, 40), QColor(206, 160, 104), QColor(164, 120, 70), QColor(232, 196, 140)
        q.setPen(QPen(outline, 1))
        q.setBrush(box)
        q.drawPolygon(QPolygonF([QPointF(x0 + lean, top), QPointF(x1 + lean, top), QPointF(x1, round(by)), QPointF(x0, round(by))]))
        q.fillRect(QRectF(x0 + 2 + lean, top + 1, x1 - x0 - 3, 2), light)
        q.fillRect(QRectF(30 + wob + lean, top, 4, 10), QColor(236, 222, 176))      # 膠帶
        q.setPen(dark)
        q.drawLine(x0 + 4, round(by) - 5, x0 + 12, round(by) - 5)
        if t < sw:                                          # 蓋子：關著，搖的時候一開一合
            lift = 2 if (wob and (t // 4) % 2) else 0
            q.setPen(QPen(outline, 1))
            q.setBrush(light)
            q.drawRect(QRectF(x0 - 1, top - 3 - lift, (x1 - x0) / 2 + 1, 3))
            q.drawRect(QRectF((x0 + x1) / 2, top - 3 - lift * 0.5, (x1 - x0) / 2 + 1, 3))
        else:                                               # 蓋子往兩邊彈開
            q.setPen(QPen(outline, 1))
            q.setBrush(light)
            q.drawPolygon(QPolygonF([QPointF(x0 + lean, top), QPointF(x0 - 8 + lean, top - 8), QPointF(x0 - 4 + lean, top - 11), QPointF(x0 + 6 + lean, top)]))
            q.drawPolygon(QPolygonF([QPointF(x1 + lean, top), QPointF(x1 + 8 + lean, top - 8), QPointF(x1 + 4 + lean, top - 11), QPointF(x1 - 6 + lean, top)]))
            if t - sw < 24:                                 # 彈出來的星星
                k = (t - sw) / 24
                for i in range(5):
                    a = math.pi + i * math.pi / 4
                    self.fx_sparkle(q, 32 + math.cos(a) * (10 + 22 * k), top - 4 + math.sin(a) * (6 + 20 * k), 1,
                                    QColor(255, 214, 90))
        if 26 <= t < sw and (t // 6) % 3 == 0:              # 「？」小問號
            q.setPen(outline)
            q.drawText(QRectF(x1 - 2, top - 16, 12, 12), Qt.AlignCenter, "?")
        q.end()
        self.draw_fx(p, fx)
        if t >= sw:                                         # 跳出來的新角色站在紙箱前面
            self.paint_character(p, oy=jump)

    # ---------- 換場 7：肥皂泡泡（v1.30）----------
    def paint_trans_bubble(self, p):
        """大泡泡把舊角色包起來飄高高 → 「啵」一聲破掉 → 新角色落下來，小泡泡飄散"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["bubble"]["switch"], TRANSITIONS["bubble"]["end"]
        if t < 18:
            r, rise = 31 * (t / 18) ** 0.6, 0.0
        elif t < sw:
            r, rise = 31.0, min(1.0, (t - 18) / 34)
        else:
            r, rise = 0.0, 0.0
        lift = -SIZE * 0.28 * (rise * rise * (3 - 2 * rise)) + (SIZE / 64 * 1.5 * math.sin(t * 0.3) if 18 <= t < sw else 0)
        if t < sw:
            self.paint_character(p, oy=lift)
        else:                                               # 新角色從泡泡破掉的地方落下來
            u = t - sw
            drop = max(0.0, 1 - u / 16)
            self.paint_character(p, oy=-SIZE * 0.28 * drop * drop)
        fx = self.fx_layer()
        q = QPainter(fx)
        cy = 24 + 34 + lift * 64 / SIZE
        if r >= 1:
            hue = (t * 6) % 360                             # 泡泡表面的彩虹光
            q.setBrush(QColor(210, 236, 255, 46))
            q.setPen(QPen(QColor.fromHsv(hue, 90, 255, 220), 1))
            q.drawEllipse(QRectF(32 - r, cy - r, 2 * r, 2 * r))
            q.setPen(QPen(QColor.fromHsv((hue + 120) % 360, 70, 255, 150), 1))
            q.drawArc(QRectF(32 - r + 2, cy - r + 2, 2 * r - 4, 2 * r - 4), 200 * 16, 80 * 16)
            q.setPen(Qt.NoPen)
            q.setBrush(QColor(255, 255, 255, 220))           # 亮亮的反光
            q.drawEllipse(QRectF(32 - r * 0.55, cy - r * 0.62, max(2.0, r * 0.22), max(2.0, r * 0.14)))
            q.drawRect(QRectF(round(32 + r * 0.45), round(cy - r * 0.35), 2, 2))
        u = t - sw
        if 0 <= u < 26:                                     # 啵！破掉的水珠往外噴
            k = u / 26
            q.setPen(Qt.NoPen)
            for i in range(12):
                a = i * math.pi / 6 + 0.2
                d_ = 20 + 18 * k
                q.setBrush(QColor(170, 214, 244, int(230 * (1 - k))))
                q.drawRect(QRectF(round(32 + math.cos(a) * d_), round(24 + 34 - 18 + math.sin(a) * d_ + 10 * k * k), 2, 2))
            if u < 8:
                q.setPen(QColor(255, 255, 255))
                q.drawText(QRectF(36, 0, 28, 14), Qt.AlignCenter, "啵")
        if u >= 0 and t < end:                              # 小泡泡慢慢飄走
            q.setBrush(Qt.NoBrush)
            for i in range(5):
                age = u - i * 6
                if age < 0:
                    continue
                y = 80 - age * 1.3
                x = 10 + i * 11 + 3 * math.sin(age * 0.2 + i)
                rr = 2 + i % 2
                if y > 2:
                    q.setPen(QColor.fromHsv((i * 60 + t * 4) % 360, 80, 255, max(0, 220 - age * 4)))
                    q.drawEllipse(QRectF(x - rr, y - rr, 2 * rr, 2 * rr))
        q.end()
        self.draw_fx(p, fx)

    # ---------- 換場 8：翻牌（v1.30）----------
    def paint_trans_flip(self, p):
        """角色像一張卡片轉過去（3D 翻面），翻到一半的時候背面就是新角色"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["flip"]["switch"], TRANSITIONS["flip"]["end"]
        spin = sw * 2 - 8                                   # 在 spin 格翻完
        fx = self.fx_layer()
        q = QPainter(fx)
        if t < 10:                                          # 角色後面亮出一張卡片
            k = t / 10
        elif t < spin:
            k = 1.0
        else:
            k = max(0.0, 1 - (t - spin) / 14)
        ang = math.pi * min(1.0, max(0.0, (t - 8) / (spin - 8)))      # 0 → π
        sx = abs(math.cos(ang))
        if k > 0:
            w, h = 50 * sx * k + (1 if k > 0 else 0), 70 * k
            q.setPen(QPen(QColor(120, 84, 50, int(240 * k)), 1))
            q.setBrush(QColor(246, 232, 196, int(220 * k)) if ang < math.pi / 2 else QColor(214, 228, 246, int(220 * k)))
            q.drawRoundedRect(QRectF(32 - w / 2, 87 - h, w, h), 3, 3)
            if w > 8:                                       # 卡片的花邊（簡單的點點，原創）
                q.setPen(QColor(214, 172, 80, int(220 * k)))
                for yy in range(int(90 - h), 84, 4):
                    q.drawPoint(round(32 - w / 2 + 2), yy)
                    q.drawPoint(round(32 + w / 2 - 3), yy)
        q.end()
        self.draw_fx(p, fx)
        if 8 <= t < spin:                                   # 角色跟著卡片一起被壓扁（看起來像轉過去）
            p.save()
            p.translate(SIZE / 2, 0)
            p.scale(max(0.02, sx), 1.0)
            p.translate(-SIZE / 2, 0)
            self.paint_character(p)
            p.restore()
            if abs(ang - math.pi / 2) < 0.35:               # 轉到側面時閃一道光
                fx = self.fx_layer()
                q = QPainter(fx)
                q.fillRect(QRectF(31, 20, 2, 66), QColor(255, 255, 255, 200))
                q.end()
                self.draw_fx(p, fx)
        else:
            self.paint_character(p)
        if spin <= t < spin + 18:                           # 翻好了：星星
            fx = self.fx_layer()
            q = QPainter(fx)
            u = (t - spin) / 18
            for i in range(6):
                a = i * math.pi / 3 + 0.5
                self.fx_sparkle(q, 32 + math.cos(a) * (18 + 12 * u), 56 + math.sin(a) * (20 + 10 * u), 1, QColor(255, 214, 90))
            q.end()
            self.draw_fx(p, fx)

    # ---------- v1.40 換場：營火、地圖卷軸、降落傘 ----------
    def paint_trans_campfire(self, p):
        """營火燒旺一下：腳邊升起一堆小營火，火越燒越旺、冒出一大團煙把角色蓋住，煙散開時換成新角色"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["campfire"]["switch"], TRANSITIONS["campfire"]["end"]
        grow = min(1.0, t / 24) if t < sw else max(0.0, 1 - (t - sw - 20) / 26)       # 火的大小
        smoke = max(0.0, min(1.0, (t - 26) / (sw - 26))) if t < sw else max(0.0, 1 - (t - sw) / 34)
        if t < sw:                                              # 舊角色被火光照得越來越橘
            p.drawImage(QPointF(0, -TOP), self.tint(self.char_image(), QColor(255, 150, 60), 150 * min(1.0, t / 30)))
        else:
            p.save()
            p.setOpacity(min(1.0, (t - sw) / 14))
            self.paint_character(p)
            p.restore()
        fx = self.fx_layer()
        q = QPainter(fx)
        if grow > 0:                                            # 交叉的木柴＋三層火焰（原創，簡單的像素形狀）
            q.setPen(Qt.NoPen)
            q.setBrush(QColor(120, 74, 40))
            q.drawRect(QRectF(22, 84, 20, 3))
            q.setBrush(QColor(92, 56, 30))
            q.drawRect(QRectF(25, 82, 14, 2))
            flick = (t // 3) % 3
            for col, sc in ((QColor(236, 92, 40), 1.0), (QColor(255, 170, 60), 0.66), (QColor(255, 238, 150), 0.36)):
                h = (12 + 10 * grow + flick) * sc * grow
                w = 14 * sc * grow + 2
                path = QPainterPath()
                path.moveTo(32 - w / 2, 83)
                path.quadTo(32 - w / 2 - 1, 83 - h * 0.5, 32 + (flick - 1), 83 - h)
                path.quadTo(32 + w / 2 + 1, 83 - h * 0.5, 32 + w / 2, 83)
                path.closeSubpath()
                q.setBrush(col)
                q.drawPath(path)
            for i in range(4):                                  # 往上飄的火星
                ph = ((t * 0.05) + i * 0.27) % 1.0
                q.fillRect(QRectF(26 + i * 4 + 3 * math.sin(t * 0.2 + i), 78 - 30 * ph * grow, 1, 1),
                           QColor(255, 210, 90, int(255 * (1 - ph) * grow)))
        if smoke > 0:                                           # 一大團煙（越來越濃，換人後往上散開）
            rise = 0 if t < sw else (t - sw) * 0.5
            q.setPen(Qt.NoPen)
            for i, (dx, dy, r) in enumerate(self.PUFFS):
                wob = math.sin(t * 0.15 + i) * 1.5
                g = 200 + (i * 7) % 40
                q.setBrush(QColor(g, g - 6, g - 14, int(235 * smoke)))
                q.drawEllipse(QPointF(32 + dx * (0.6 + 0.4 * smoke) + wob, 52 + dy * 0.9 - rise), r * smoke, r * smoke)
        q.end()
        self.draw_fx(p, fx)

    def paint_trans_scroll(self, p):
        """地圖卷軸：一張羊皮紙地圖從左邊攤開蓋住角色，捲回去的時候已經換人了"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["scroll"]["switch"], TRANSITIONS["scroll"]["end"]
        if t < sw:
            k = min(1.0, max(0.0, (t - 6) / (sw - 16)))          # 攤開到幾成
            left, right = 6.0, 6.0 + 52 * (1 - (1 - k) ** 2)
        else:
            k = min(1.0, max(0.0, (t - sw - 10) / (end - sw - 22)))   # 往右捲回去
            left, right = 6.0 + 52 * k * k, 58.0
        self.paint_character(p)
        if right - left < 1:
            return
        fx = self.fx_layer()
        q = QPainter(fx)
        top, bot = 26, 86
        q.setPen(QPen(QColor(120, 84, 50), 1))
        q.setBrush(QColor(240, 222, 178))
        q.drawRect(QRectF(left, top, right - left, bot - top))
        q.setClipRect(QRectF(left + 1, top + 1, right - left - 1, bot - top - 1))
        q.setPen(QColor(206, 180, 130))                          # 紙的紋路
        for yy in range(top + 6, bot, 9):
            q.drawLine(QPointF(left, yy), QPointF(right, yy + 1))
        q.setPen(Qt.NoPen)                                       # 小山、湖、一條虛線小路、星星（原創的簡單地圖）
        q.setBrush(QColor(140, 160, 104))
        for mx in (16, 24):
            q.drawPolygon([QPointF(mx - 6, 50), QPointF(mx, 40), QPointF(mx + 6, 50)])
        q.setBrush(QColor(120, 170, 200))
        q.drawEllipse(QRectF(36, 64, 14, 8))
        q.setPen(QPen(QColor(150, 70, 50), 1, Qt.DashLine))
        q.drawPolyline([QPointF(14, 78), QPointF(22, 66), QPointF(30, 70), QPointF(40, 56), QPointF(48, 44)])
        self.fx_sparkle(q, 49, 42, 2, QColor(214, 150, 40))
        q.setClipping(False)
        for x in (left, right):                                  # 兩端捲起來的軸
            q.setPen(QPen(QColor(110, 70, 40), 1))
            q.setBrush(QColor(200, 160, 100))
            q.drawRoundedRect(QRectF(x - 2, top - 3, 4, bot - top + 6), 2, 2)
            q.fillRect(QRectF(x - 1, top - 5, 2, 2), QColor(150, 32, 42))
            q.fillRect(QRectF(x - 1, bot + 3, 2, 1), QColor(150, 32, 42))
        q.end()
        self.draw_fx(p, fx)

    def paint_trans_parachute(self, p):
        """降落傘：舊角色往上一跳飛出畫面，新角色撐著條紋降落傘左右搖晃地慢慢飄下來，落地揚起小塵土"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["parachute"]["switch"], TRANSITIONS["parachute"]["end"]
        if t < sw:
            if t < 12:                                           # 蹲一下準備跳
                p.save()
                p.translate(SIZE / 2, SIZE)
                p.scale(1 + 0.06 * t / 12, 1 - 0.1 * t / 12)
                p.translate(-SIZE / 2, -SIZE)
                self.paint_character(p)
                p.restore()
            else:
                u = (t - 12) / max(1, sw - 12)
                p.save()
                p.translate(0, -(SIZE + TOP) * 1.3 * u * u - SIZE * 0.05)
                self.paint_character(p)
                p.restore()
                if t < 22:
                    self.dust = max(1, 16 - (t - 12))
                    self.paint_dust(p)
            return
        land = end - 22                                          # 第幾格落地
        u = min(1.0, (t - sw) / max(1, land - sw))
        fall = (1 - u) * (SIZE + TOP) * 1.2
        sway = math.sin((t - sw) * 0.12) * 6 * (1 - u)
        p.save()
        p.translate(SIZE / 2, SIZE * 0.2 - fall)
        p.rotate(sway)
        p.translate(-SIZE / 2, -SIZE * 0.2)
        self.paint_character(p)
        p.restore()
        if t < land + 10:                                        # 傘（落地後慢慢收起來、淡掉）
            fade = 1.0 if t < land else 1 - (t - land) / 10
            fx = self.fx_layer()
            q = QPainter(fx)
            q.translate(32, 30 - fall * 64 / SIZE)
            q.rotate(sway)
            q.setOpacity(fade)
            q.setPen(QPen(QColor(90, 70, 60), 1))
            q.drawLine(QPointF(-14, -8), QPointF(-6, 6))
            q.drawLine(QPointF(14, -8), QPointF(6, 6))
            q.drawLine(QPointF(0, -8), QPointF(0, 6))
            cols = (QColor(236, 96, 80), QColor(250, 240, 220), QColor(74, 170, 164), QColor(250, 240, 220), QColor(248, 200, 80))
            for i, c in enumerate(cols):                         # 五片條紋的傘面
                path = QPainterPath()
                a0, a1 = math.pi + i * math.pi / 5, math.pi + (i + 1) * math.pi / 5
                path.moveTo(0, -6)
                path.lineTo(16 * math.cos(a0), -8 + 12 * math.sin(a0))
                path.lineTo(16 * math.cos(a1), -8 + 12 * math.sin(a1))
                path.closeSubpath()
                q.setPen(QPen(QColor(110, 60, 50), 0.6))
                q.setBrush(c)
                q.drawPath(path)
            q.end()
            self.draw_fx(p, fx)
        if land <= t < land + 16:
            self.dust = max(1, 16 - (t - land))
            self.paint_dust(p)

    # ---------- v1.47 換場：魔術帽、舞台布幕、星星遮罩 ----------
    def paint_top_hat(self, q, brim_y, tilt=0.0):
        """原創的深紫色魔術帽（64 格座標）：帽冠＋紅色緞帶＋寬帽沿，brim_y＝帽沿在第幾列"""
        q.save()
        q.translate(32, brim_y)
        q.rotate(tilt)
        q.setPen(QPen(QColor(40, 26, 56), 1))
        q.setBrush(QColor(78, 52, 108))
        q.drawRect(QRectF(-17, -48, 34, 46))                  # 帽冠
        q.setPen(Qt.NoPen)
        q.setBrush(QColor(104, 74, 140))
        q.drawRect(QRectF(-14, -46, 5, 42))                   # 亮面
        q.setBrush(QColor(206, 70, 76))
        q.drawRect(QRectF(-17, -12, 34, 6))                   # 紅色緞帶
        q.setBrush(QColor(250, 214, 110))
        q.drawRect(QRectF(8, -12, 4, 6))                      # 小金扣
        q.setPen(QPen(QColor(40, 26, 56), 1))
        q.setBrush(QColor(66, 44, 92))
        q.drawEllipse(QRectF(-27, -5, 54, 8))                 # 帽沿
        q.restore()

    def paint_trans_magic_hat(self, p):
        """魔術帽：一頂原創魔術帽從天上落下蓋住舊角色，左右晃一晃、冒星星，掀起來就換成新角色，帽子飛走"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["magic_hat"]["switch"], TRANSITIONS["magic_hat"]["end"]
        drop, lift = 22, sw + 6                               # 第幾格蓋好、第幾格開始掀
        if t >= lift:
            self.paint_character(p)
        elif t < drop:
            self.paint_character(p)
        fx = self.fx_layer()
        q = QPainter(fx)
        if t < drop:
            brim = -10 + 98 * (1 - (1 - t / drop) ** 2)       # 落下來
            tilt = 0.0
        elif t < lift:
            brim, tilt = 88.0, math.sin((t - drop) * 0.45) * 6 * min(1.0, (lift - t) / 10)
            if (t // 4) % 2 == 0:                             # 帽子旁邊冒出的小星星
                for i in range(3):
                    a = (t * 0.2 + i * 2.1)
                    self.fx_sparkle(q, 32 + math.cos(a) * 26, 50 + math.sin(a) * 10, 2, QColor(250, 214, 110))
        else:
            u = (t - lift) / max(1, end - lift)
            brim, tilt = 88 - 110 * u * u, -20 * u            # 掀起來往上飛走
            for i in range(6):                                 # 彩色紙花
                ph = min(1.0, u * 1.5)
                x = 32 + (i - 2.5) * 9 * ph
                y = 70 - 30 * ph + 40 * ph * ph * (0.5 + 0.1 * i)
                col = (QColor(236, 96, 80), QColor(250, 214, 110), QColor(74, 170, 164))[i % 3]
                q.fillRect(QRectF(x, y, 2, 2), col)
        if brim > -60:
            self.paint_top_hat(q, brim, tilt)
        q.end()
        self.draw_fx(p, fx)

    def paint_trans_stage(self, p):
        """舞台布幕：紅色布幕從兩邊拉上，「謝幕」之後再拉開，站在舞台上的已經是新角色"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["stage"]["switch"], TRANSITIONS["stage"]["end"]
        if t < sw:
            k = min(1.0, t / (sw - 12))
            w = 33 * (1 - (1 - k) ** 2)
        else:
            k = min(1.0, max(0.0, (t - sw - 8) / (end - sw - 20)))
            w = 33 * (1 - k * k)
        self.paint_character(p)
        fx = self.fx_layer()
        q = QPainter(fx)
        q.setPen(Qt.NoPen)
        q.setBrush(QColor(120, 30, 40))                        # 上面的布簾（一直都在）
        q.drawRect(QRectF(0, 20, 64, 5))
        for x in range(0, 64, 8):
            q.drawEllipse(QRectF(x, 22, 8, 6))
        q.fillRect(QRectF(0, 20, 64, 1), QColor(250, 214, 110))
        if w > 0.5:
            for side in (0, 1):
                x0 = 0 if side == 0 else 64 - w
                q.setBrush(QColor(176, 40, 52))
                q.drawRect(QRectF(x0, 25, w, 63))
                q.setPen(QPen(QColor(130, 26, 38), 1))      # 布的皺褶
                n = max(1, int(w // 6))
                for j in range(1, n + 1):
                    xx = x0 + w * j / (n + 1)
                    q.drawLine(QPointF(xx, 26), QPointF(xx + (1 if side else -1), 87))
                q.setPen(Qt.NoPen)
                q.setBrush(QColor(214, 76, 86))
                q.drawRect(QRectF(x0 + (w - 2 if side == 0 else 0), 25, 2, 63))
                ty = 58                                        # 金色綁帶
                q.fillRect(QRectF(x0, ty, w, 2), QColor(250, 214, 110))
        if sw - 6 <= t < sw + 14:                              # 拉上的那一下：上面掉下幾顆金色亮片
            for i in range(5):
                self.fx_sparkle(q, 8 + i * 12, 30 + ((t + i * 5) % 20), 1, QColor(250, 214, 110))
        q.end()
        self.draw_fx(p, fx)

    def star_path(self, cx, cy, r):
        path = QPainterPath()
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rr = r if i % 2 == 0 else r * 0.45
            pt = QPointF(cx + math.cos(a) * rr, cy + math.sin(a) * rr)
            if i == 0:
                path.moveTo(pt)
            else:
                path.lineTo(pt)
        path.closeSubpath()
        return path

    def paint_trans_star_iris(self, p):
        """星星遮罩：一顆星星形狀的窗把舊角色越縮越小到中間，停一下，再從中間放大出新角色"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["star_iris"]["switch"], TRANSITIONS["star_iris"]["end"]
        big = SIZE * 1.6
        if t < sw:
            k = min(1.0, t / (sw - 6))
            r = big * (1 - k) ** 1.6
        else:
            k = min(1.0, max(0.0, (t - sw - 6) / (end - sw - 14)))
            r = big * k ** 1.6
        cx, cy = SIZE / 2, SIZE * 0.55
        if r > 1:
            p.save()
            p.setClipPath(self.star_path(cx, cy, r))
            self.paint_character(p)
            p.restore()
            p.save()
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor(250, 214, 110), max(1.0, SIZE / 40)))
            p.setBrush(Qt.NoBrush)
            p.drawPath(self.star_path(cx, cy, r))
            p.restore()
        if abs(t - sw) < 10:                                   # 縮到最小的時候：中間一顆一閃一閃的小星星
            fx = self.fx_layer()
            q = QPainter(fx)
            self.fx_sparkle(q, 32, 24 + 64 * 0.55, 3 - abs(t - sw) // 4, QColor(250, 214, 110))
            q.end()
            self.draw_fx(p, fx)

    def paint_trans_mosaic(self, p):
        """像素馬賽克：角色越來越糊、變成一顆一顆大方塊，最大的時候換人，再一格一格變清楚"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["mosaic"]["switch"], TRANSITIONS["mosaic"]["end"]
        if t < sw:
            k = min(1.0, t / (sw - 4))
        else:
            k = max(0.0, 1 - (t - sw) / (end - sw - 6))
        block = max(1, int(round(1 + 15 * k * k)))            # 1 → 16 像素一格（64 格的座標）
        img = self.char_image()
        if block <= 1:
            p.drawImage(QPointF(0, -TOP), img)
            return
        w, h = max(1, 64 // block), max(1, 88 // block)
        small = img.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        p.save()
        p.setRenderHint(QPainter.SmoothPixmapTransform, False)
        p.drawImage(QRectF(0, -TOP, SIZE, SIZE + TOP), small)
        p.restore()
        if k > 0.6:                                           # 方塊最大的時候：四周飄出幾個小方塊
            fx = self.fx_layer()
            q = QPainter(fx)
            for i in range(6):
                a = i * 1.05 + t * 0.1
                r = 20 + 10 * k
                col = (QColor(236, 96, 80), QColor(250, 214, 110), QColor(74, 170, 164))[i % 3]
                q.fillRect(QRectF(32 + math.cos(a) * r, 58 + math.sin(a) * r * 0.7, 2, 2), col)
            q.end()
            self.draw_fx(p, fx)

    def paint_bolt(self, q, x, alpha):
        """一道原創的像素閃電（鋸齒狀，從上往下）"""
        if alpha <= 0:
            return
        pts = [(x, 0), (x - 5, 22), (x + 2, 22), (x - 6, 46), (x + 1, 46), (x - 3, 70)]
        for w, col in ((3, QColor(250, 214, 110, alpha)), (1, QColor(255, 255, 240, alpha))):
            q.setPen(QPen(col, w))
            for a, b in zip(pts, pts[1:]):
                q.drawLine(QPointF(*a), QPointF(*b))

    def paint_trans_thunder(self, p):
        """打雷閃光：天上飄來一朵烏雲、轟隆抖兩下 → 一道閃電劈下來、整個畫面閃白 → 新角色站在原地冒小火花"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["thunder"]["switch"], TRANSITIONS["thunder"]["end"]
        shake = (2 if t % 4 < 2 else -2) * SIZE / 64 if sw - 16 <= t < sw else 0
        p.save()
        p.translate(shake, 0)
        if t < sw:
            img = self.tint(self.char_image(), QColor(60, 60, 90), 70 * min(1.0, t / 20))   # 烏雲來了，暗一點
            p.drawImage(QPointF(0, -TOP), img)
        else:
            self.paint_character(p)
        p.restore()
        fx = self.fx_layer()
        q = QPainter(fx)
        cloud_a = int(255 * (min(1.0, t / 14) if t < sw + 10 else max(0.0, 1 - (t - sw - 10) / 24)))
        if cloud_a > 0:                                       # 原創的烏雲（三顆灰色圓）
            q.setPen(Qt.NoPen)
            for dx, dy_, r in ((-10, 2, 7), (0, -2, 9), (10, 2, 7)):
                q.setBrush(QColor(70, 74, 96, cloud_a))
                q.drawEllipse(QPointF(32 + dx, 8 + dy_), r + 1, r * 0.8 + 1)
                q.setBrush(QColor(120, 124, 150, cloud_a))
                q.drawEllipse(QPointF(32 + dx - 1, 7 + dy_), r, r * 0.8)
        if sw - 4 <= t < sw + 8:                              # 閃電劈下來
            self.paint_bolt(q, 36, int(255 * (1 - max(0, t - sw) / 8)))
        if sw + 2 <= t < sw + 30:                             # 新角色身邊的小火花
            u = (t - sw - 2) / 28
            for i in range(6):
                a = i * math.pi / 3 + 0.4
                self.fx_sparkle(q, 32 + math.cos(a) * (12 + 16 * u), 60 + math.sin(a) * (10 + 10 * u),
                                2 if u < 0.5 else 1, QColor(250, 214, 110))
        q.end()
        self.draw_fx(p, fx)
        if sw - 2 <= t < sw + 6:                              # 整片閃白
            p.save()
            p.setOpacity(0.85 * (1 - abs(t - sw - 1) / 5))
            p.fillRect(QRectF(0, -TOP, SIZE, SIZE + TOP), QColor(255, 255, 240))
            p.restore()

    def paint_trans_ink(self, p):
        """墨水滴：上面滴下一滴深藍墨水，落地「啪」一聲擴散成一圈圈漣漪把舊角色蓋住，
        墨水退回成一個小點、往上收回去，站在那裡的已經是新角色"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["ink"]["switch"], TRANSITIONS["ink"]["end"]
        land = 20                                             # 第幾格墨水滴落地
        if t < sw:
            self.paint_character(p)
        else:
            self.paint_character(p, opacity=min(1.0, (t - sw) / 16))
        fx = self.fx_layer()
        q = QPainter(fx)
        q.setPen(Qt.NoPen)
        ink, ink_l = QColor(44, 52, 110), QColor(90, 104, 180)
        if t < land:                                          # 墨水滴往下掉
            y = 2 + 82 * (t / land) ** 2
            q.setBrush(ink)
            q.drawEllipse(QPointF(32, y), 3, 4)
            q.drawPolygon(QPolygonF([QPointF(30, y - 2), QPointF(34, y - 2), QPointF(32, y - 8)]))
        elif t < sw + 4:                                      # 擴散：越來越大的墨水，把角色蓋住
            u = min(1.0, (t - land) / (sw - land - 6))
            r = 6 + 40 * (1 - (1 - u) ** 2)
            q.setBrush(ink)
            q.drawEllipse(QPointF(32, 86 - r * 0.9), r, r)
            q.setBrush(ink_l)
            q.drawEllipse(QPointF(28, 86 - r * 1.2), r * 0.3, r * 0.2)
            for i in range(3):                                # 一圈一圈的漣漪
                rr = r + 3 + i * 4
                q.setPen(QPen(QColor(90, 104, 180, max(0, 200 - i * 60)), 1))
                q.setBrush(Qt.NoBrush)
                q.drawEllipse(QPointF(32, 86 - r * 0.9), rr, rr)
                q.setPen(Qt.NoPen)
        else:                                                 # 收回去：墨水縮小、往上飛走
            u = min(1.0, (t - sw - 4) / (end - sw - 14))
            r = 46 * (1 - u) ** 2
            if r > 0.8:
                q.setBrush(ink)
                q.drawEllipse(QPointF(32, 86 - 46 * 0.9 * (1 - u) - 70 * u * u), r, r)
            for i in range(4):                                # 甩出來的小墨點
                a = i * math.pi / 2 + 0.6
                d_ = 10 + 30 * u
                q.setBrush(QColor(44, 52, 110, int(255 * (1 - u))))
                q.drawEllipse(QPointF(32 + math.cos(a) * d_, 60 + math.sin(a) * d_ * 0.7), 1.5, 1.5)
        q.end()
        self.draw_fx(p, fx)

    # ---------- v1.51 換場：雨傘轉一圈、沙漏、煙火 ----------
    def paint_trans_umbrella(self, p):
        """雨傘轉一圈：一把原創的紅白條紋雨傘從上面降下來、在角色前面「啪」地撐開，轉一整圈把角色擋住，
        收起來往上飛走的時候，後面站的已經是新角色"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["umbrella"]["switch"], TRANSITIONS["umbrella"]["end"]
        down, close = 14, sw + 14                             # 第幾格撐開、第幾格開始收
        if t < sw:
            self.paint_character(p, opacity=max(0.0, 1 - max(0, t - down) / (sw - down)))
        else:
            self.paint_character(p, opacity=min(1.0, (t - sw) / 12))
        fx = self.fx_layer()
        q = QPainter(fx)
        if t < down:
            cy, open_ = -10 + 60 * (t / down), 0.25 + 0.75 * (t / down)
        elif t < close:
            cy, open_ = 50, 1.0
        else:
            u = (t - close) / (end - close)
            cy, open_ = 50 - 80 * u * u, max(0.15, 1 - u * 1.6)
        spin = (t - down) * 360 / (close - down) if t >= down else 0
        rx, ry = 30 * open_, 16 * open_
        q.setPen(Qt.NoPen)
        segs = 8
        for k in range(segs):                                 # 傘面：一片一片紅白相間，轉的時候條紋往旁邊跑
            a0 = (k / segs) * 360 + spin
            col = QColor(222, 70, 70) if k % 2 == 0 else QColor(250, 246, 240)
            q.setBrush(col)
            q.drawPie(QRectF(32 - rx, cy - ry, rx * 2, ry * 2), int(a0 * 16), int(360 / segs * 16))
        q.setBrush(QColor(140, 40, 40))
        q.drawEllipse(QPointF(32, cy), 2, 2)                  # 傘頂的小圓頭
        q.setPen(QColor(150, 40, 40))
        q.setBrush(Qt.NoBrush)
        q.drawEllipse(QRectF(32 - rx, cy - ry, rx * 2, ry * 2))
        q.setPen(QColor(120, 84, 50))                         # 傘柄
        q.drawLine(32, int(cy + ry * 0.2), 32, int(cy + ry + 8))
        q.drawArc(QRectF(28, cy + ry + 5, 5, 5), 180 * 16, 180 * 16)
        if down <= t < close and (t // 4) % 2 == 0:           # 轉的時候甩出來的小水珠
            for k in range(4):
                a = math.radians(spin + k * 90)
                q.setPen(QColor(130, 190, 240))
                q.drawPoint(int(32 + math.cos(a) * (rx + 4)), int(cy + math.sin(a) * (ry + 3)))
        q.end()
        self.draw_fx(p, fx)

    def paint_trans_hourglass(self, p):
        """沙漏：一個原創的木框大沙漏翻過來，上面的沙子一點一點流下去；舊角色跟著變淡，
        沙子流完「叮」一下閃光，換成新角色，沙漏縮小不見"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["hourglass"]["switch"], TRANSITIONS["hourglass"]["end"]
        flip = 12
        if t < sw:
            self.paint_character(p, opacity=max(0.2, 1 - t / sw))
        else:
            self.paint_character(p, opacity=min(1.0, (t - sw) / 10))
        fx = self.fx_layer()
        q = QPainter(fx)
        q.setRenderHint(QPainter.Antialiasing, False)
        scale = 1.0 if t < sw + 20 else max(0.0, 1 - (t - sw - 20) / (end - sw - 20))
        if scale > 0.02:
            q.save()
            q.translate(54, 40)
            q.scale(scale, scale)
            if t < flip:
                q.rotate(180 * (1 - t / flip))
            glass = QColor(220, 240, 250, 180)
            sand = QColor(236, 196, 110)
            q.setPen(QColor(110, 74, 44))
            q.setBrush(QColor(160, 110, 66))
            q.drawRect(-9, -15, 18, 3)                        # 上下兩片木板
            q.drawRect(-9, 12, 18, 3)
            q.setPen(QColor(120, 150, 170))
            q.setBrush(glass)
            q.drawPolygon(QPolygonF([QPointF(-7, -12), QPointF(7, -12), QPointF(1, 0), QPointF(7, 12),
                                     QPointF(-7, 12), QPointF(-1, 0)]))
            u = 0.0 if t < flip else min(1.0, (t - flip) / (sw - flip))
            q.setPen(Qt.NoPen)
            q.setBrush(sand)
            top_h = 10 * (1 - u)                              # 上面剩的沙
            if top_h > 0.5:
                w = 6 * top_h / 10
                q.drawPolygon(QPolygonF([QPointF(-w, -top_h), QPointF(w, -top_h), QPointF(0, -0.5)]))
            bot_h = 10 * u                                    # 下面堆起來的沙
            if bot_h > 0.5:
                q.drawPolygon(QPolygonF([QPointF(-6, 11.5), QPointF(6, 11.5), QPointF(6 - bot_h * 0.3, 11.5 - bot_h),
                                         QPointF(-6 + bot_h * 0.3, 11.5 - bot_h)]))
            if flip <= t < sw:                                # 中間細細流下來的沙
                q.setPen(sand)
                q.drawLine(0, 0, 0, int(11 - bot_h))
            q.restore()
        if sw - 2 <= t < sw + 10:                             # 叮！閃一下
            k = (t - sw + 2) / 12
            self.fx_sparkle(q, 32, 50, 4 + 10 * k, QColor(255, 230, 140))
            self.fx_sparkle(q, 18, 40, 3 + 4 * k, QColor(255, 230, 140))
            self.fx_sparkle(q, 46, 62, 3 + 4 * k, QColor(255, 230, 140))
        q.end()
        self.draw_fx(p, fx)

    def paint_trans_firework(self, p):
        """煙火：舊角色縮小變成一支小沖天炮咻地往上飛，在頭頂炸開成一朵彩色煙火，
        火花慢慢落下來，落到地上的地方站著新角色"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["firework"]["switch"], TRANSITIONS["firework"]["end"]
        rise, boom = 14, 34                                   # 第幾格開始飛、第幾格炸開
        if t < rise:
            k = t / rise
            p.save()
            p.translate(SIZE / 2, SIZE)
            p.scale(1 - 0.6 * k, 1 - 0.6 * k)
            p.translate(-SIZE / 2, -SIZE)
            self.paint_character(p, opacity=1 - 0.5 * k)
            p.restore()
        elif t >= sw:
            self.paint_character(p, opacity=min(1.0, (t - sw) / 14))
        fx = self.fx_layer()
        q = QPainter(fx)
        cx, cy = 32, 20
        cols = [QColor(255, 120, 120), QColor(255, 214, 90), QColor(120, 200, 255), QColor(170, 240, 140), QColor(230, 150, 255)]
        if rise <= t < boom:                                  # 沖天炮往上飛，後面拖著火花
            u = (t - rise) / (boom - rise)
            y = 80 - (80 - cy) * (1 - (1 - u) ** 2)
            q.setPen(Qt.NoPen)
            q.setBrush(QColor(214, 70, 60))
            q.drawRect(int(cx - 1), int(y - 3), 3, 6)
            q.setBrush(QColor(255, 214, 90))
            q.drawPolygon(QPolygonF([QPointF(cx - 1, y - 3), QPointF(cx + 2, y - 3), QPointF(cx + 0.5, y - 6)]))
            for k in range(4):
                q.setPen(QColor(255, 200, 100, max(0, 220 - k * 50)))
                q.drawPoint(int(cx + (k % 2)), int(y + 4 + k * 3))
        elif t >= boom:                                       # 炸開：一圈一圈往外的彩色火花，然後慢慢掉下來
            u = min(1.0, (t - boom) / (end - boom))
            for ring in range(2):
                n = 12 if ring == 0 else 8
                for k in range(n):
                    a = k * 2 * math.pi / n + ring * 0.3
                    r = (22 if ring == 0 else 12) * (1 - (1 - min(1.0, u * 2.5)) ** 2)
                    x = cx + math.cos(a) * r
                    y = cy + math.sin(a) * r + 30 * u * u
                    c = QColor(cols[(k + ring) % len(cols)])
                    c.setAlpha(max(0, int(255 * (1 - u))))
                    if (t + k) % 3:
                        self.fx_sparkle(q, x, y, 1 if u > 0.5 else 2, c)
            if t - boom < 6:                                  # 炸開的那一下：中間一團亮光
                q.setPen(Qt.NoPen)
                q.setBrush(QColor(255, 255, 220, 220 - (t - boom) * 35))
                q.drawEllipse(QPointF(cx, cy), 6, 6)
        q.end()
        self.draw_fx(p, fx)

    # ---------- v1.52 換場：電視雜訊、百葉窗、骰子 ----------
    def paint_trans_tv_static(self, p):
        """電視雜訊：角色外面出現一台原創的木框小電視，畫面開始閃黑白雜訊、上下跳，
        「啪」一聲轉台（中間縮成一條亮線），再打開就是新角色，最後電視框淡掉"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["tv_static"]["switch"], TRANSITIONS["tv_static"]["end"]
        frame_in = min(1.0, t / 10)                           # 電視框淡進來
        frame_out = 1.0 if t < end - 14 else max(0.0, (end - t) / 14)
        img = self.char_image()
        # 雜訊多少：換台前越來越多、換台後越來越少
        noise = min(1.0, max(0.0, (t - 8) / (sw - 16))) if t < sw else max(0.0, 1 - (t - sw) / 26)
        squash = 1.0                                          # 換台的那一下：畫面上下壓成一條線
        if sw - 6 <= t < sw + 6:
            squash = max(0.04, abs(t - sw) / 6)
        p.save()
        p.translate(0, SIZE * 0.55)
        p.scale(1.0, squash)
        p.translate(0, -SIZE * 0.55)
        jump = (SIZE / 64) * (2 if (t // 3) % 2 and 0.2 < noise < 0.9 else 0)
        p.drawImage(QPointF(0, -TOP + jump), img)
        p.restore()
        fx = self.fx_layer()
        q = QPainter(fx)
        rnd = random.Random(t * 7919)                         # 固定的亂數：同一格每次畫都一樣
        if noise > 0:                                         # 黑白雜訊點＋一條往下跑的亮橫線
            n = int(260 * noise)
            for _ in range(n):
                x, y = rnd.randrange(8, 56), rnd.randrange(30, 84)
                g = rnd.choice((30, 90, 170, 240))
                q.fillRect(x, y, 1, 1, QColor(g, g, g, int(230 * noise)))
            ly = 30 + (t * 3) % 54
            q.fillRect(8, ly, 48, 1, QColor(255, 255, 255, int(160 * noise)))
        if sw - 6 <= t < sw + 6:                              # 中間那條亮線
            q.fillRect(4, 56, 56, 1, QColor(255, 255, 255, 230))
            q.fillRect(28, 55, 8, 3, QColor(255, 255, 255, 255))
        a = int(255 * frame_in * frame_out)
        if a > 0:                                             # 原創的木框小電視：兩根天線＋右下兩顆旋鈕
            q.setPen(QPen(QColor(110, 74, 44, a), 2))
            q.setBrush(Qt.NoBrush)
            q.drawRoundedRect(QRectF(6, 28, 52, 58), 5, 5)
            q.setPen(QPen(QColor(150, 150, 160, a), 1))
            q.drawLine(26, 28, 18, 16)
            q.drawLine(38, 28, 46, 14)
            q.setPen(Qt.NoPen)
            q.setBrush(QColor(200, 200, 210, a))
            q.drawEllipse(QPointF(18, 16), 1.5, 1.5)
            q.drawEllipse(QPointF(46, 14), 1.5, 1.5)
            q.setBrush(QColor(236, 196, 110, a))
            q.drawEllipse(QPointF(54, 80), 1.5, 1.5)
            q.drawEllipse(QPointF(49, 80), 1.5, 1.5)
        q.end()
        self.draw_fx(p, fx)

    def paint_trans_blinds(self, p):
        """百葉窗：一片一片的木頭百葉從上往下翻過去，把舊角色蓋住；翻回來的時候，後面站的是新角色"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["blinds"]["switch"], TRANSITIONS["blinds"]["end"]
        slats = 8
        self.paint_character(p)
        fx = self.fx_layer()
        q = QPainter(fx)
        h = 88 / slats
        for k in range(slats):
            if t < sw:                                        # 關起來：上面的先翻
                u = min(1.0, max(0.0, (t - k * 3) / (sw - 3 * slats)))
            else:                                             # 打開：也是上面的先翻
                u = 1 - min(1.0, max(0.0, (t - sw - k * 3) / (end - sw - 3 * slats)))
            if u <= 0:
                continue
            y0 = k * h
            hh = h * u
            q.fillRect(QRectF(2, y0, 60, hh), QColor(214, 178, 128))
            q.fillRect(QRectF(2, y0, 60, min(hh, 1)), QColor(240, 214, 170))
            q.fillRect(QRectF(2, y0 + hh - 1, 60, 1), QColor(150, 110, 70))
        if 0 < t < end - 6:                                   # 兩邊的拉繩
            q.fillRect(QRectF(8, 0, 1, 88), QColor(240, 236, 226))
            q.fillRect(QRectF(55, 0, 1, 88), QColor(240, 236, 226))
            q.fillRect(QRectF(7, 84 if t < sw else 70, 3, 3), QColor(200, 150, 90))
        q.end()
        self.draw_fx(p, fx)

    def paint_trans_dice(self, p):
        """骰子：舊角色跳一下變小不見，一顆原創的大白骰子從上面掉下來滾三圈，每滾一下點數就換；
        停下來那一面畫著新角色的小臉，骰子「啵」一聲變不見，新角色站在那裡"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["dice"]["switch"], TRANSITIONS["dice"]["end"]
        if t < 14:                                            # 舊角色縮小不見
            k = t / 14
            p.save()
            p.translate(SIZE / 2, SIZE)
            p.scale(1 - k, 1 - k)
            p.translate(-SIZE / 2, -SIZE)
            self.paint_character(p, oy=-SIZE * 0.1 * math.sin(k * math.pi), opacity=1 - k)
            p.restore()
        elif t >= sw + 6:
            self.paint_character(p, opacity=min(1.0, (t - sw - 6) / 10))
        fx = self.fx_layer()
        q = QPainter(fx)
        land, stop = 24, sw - 6                               # 第幾格落地、第幾格停下來
        if 8 <= t < sw + 8:
            if t < land:
                u = (t - 8) / (land - 8)
                cx, cy, rot = 32, -10 + 82 * u * u, 0
            elif t < stop:
                u = (t - land) / (stop - land)
                cx = 18 + 14 * u
                cy = 72 - abs(math.sin(u * math.pi * 3)) * 10
                rot = u * 270
            else:
                cx, cy, rot = 32, 72, 0
            size = 18 if t < sw else max(0.0, 18 * (1 - (t - sw) / 8))
            if size > 0.5:
                q.save()
                q.translate(cx, cy - size / 2)
                q.rotate(rot)
                q.setPen(QPen(QColor(120, 110, 100), 1))
                q.setBrush(QColor(252, 250, 244))
                q.drawRoundedRect(QRectF(-size / 2, -size / 2, size, size), size * 0.2, size * 0.2)
                face = 1 + (t // 5) % 6 if t < stop else 0
                q.setPen(Qt.NoPen)
                if face:                                      # 滾動時點數一直換
                    q.setBrush(QColor(214, 70, 70) if face == 1 else QColor(60, 60, 70))
                    pips = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)],
                            4: [(-1, -1), (1, -1), (-1, 1), (1, 1)], 5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],
                            6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)]}[face]
                    for px, py in pips:
                        q.drawEllipse(QPointF(px * size * 0.26, py * size * 0.26), size * 0.08, size * 0.08)
                else:                                         # 停下來：那一面是新角色的小臉（兩顆眼睛＋微笑）
                    q.setBrush(QColor(60, 60, 70))
                    q.drawEllipse(QPointF(-size * 0.2, -size * 0.08), size * 0.07, size * 0.09)
                    q.drawEllipse(QPointF(size * 0.2, -size * 0.08), size * 0.07, size * 0.09)
                    q.setPen(QPen(QColor(60, 60, 70), 1))
                    q.setBrush(Qt.NoBrush)
                    q.drawArc(QRectF(-size * 0.18, -size * 0.05, size * 0.36, size * 0.25), 200 * 16, 140 * 16)
                q.restore()
        if sw - 2 <= t < sw + 12:                             # 啵！
            k = (t - sw + 2) / 14
            for a_ in range(6):
                ang = a_ * math.pi / 3
                self.fx_sparkle(q, 32 + math.cos(ang) * 14 * k, 64 + math.sin(ang) * 10 * k, 2, QColor(255, 220, 120))
        q.end()
        self.draw_fx(p, fx)

    # ---------- v1.53 換場：落葉旋風、掉進洞、種子發芽 ----------
    LEAF_COLS = [QColor(240, 160, 60), QColor(214, 90, 60), QColor(120, 180, 80), QColor(236, 200, 80)]

    def paint_trans_leaf_whirl(self, p):
        """落葉旋風：一陣橘紅綠黃的落葉繞著角色越轉越快，舊角色跟著轉、越縮越小被捲走；
        旋風倒過來轉的時候，新角色從小小的一點轉回原本的大小，葉子往兩邊飛散"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["leaf_whirl"]["switch"], TRANSITIONS["leaf_whirl"]["end"]
        if t < sw:
            k = t / sw                                        # 0 → 1：被捲走
            scale, spin, op = 1 - 0.9 * k ** 1.5, 720 * k ** 2, 1.0 - max(0.0, k - 0.8) * 5
        else:
            k = (t - sw) / (end - sw)                         # 0 → 1：轉回來
            ease = 1 - (1 - min(1.0, k * 1.4)) ** 2
            scale, spin, op = 0.1 + 0.9 * ease, -540 * (1 - ease), min(1.0, k * 4)
        if op > 0:
            p.save()
            p.translate(SIZE / 2, SIZE * 0.6)
            p.rotate(spin)
            p.scale(max(0.01, scale), max(0.01, scale))
            p.translate(-SIZE / 2, -SIZE * 0.6)
            self.paint_character(p, opacity=max(0.0, min(1.0, op)))
            p.restore()
        fx = self.fx_layer()
        q = QPainter(fx)
        whirl = min(1.0, t / 14) if t < sw else max(0.0, 1 - (t - sw) / (end - sw - 8))
        scatter = 0.0 if t < sw + 10 else (t - sw - 10) / (end - sw - 10)
        for n in range(14):
            a = n * 0.45 + (t * 0.22 if t < sw else sw * 0.22 - (t - sw) * 0.16) + n * n * 0.03
            r = (8 + (n % 5) * 4) * (0.6 + 0.4 * whirl) + scatter * 40
            x = 32 + math.cos(a) * r
            y = 62 - (n % 7) * 5 + math.sin(a) * r * 0.35 - scatter * 10 * (n % 3)
            if whirl <= 0 and scatter >= 1:
                continue
            col = QColor(self.LEAF_COLS[n % 4])
            col.setAlpha(int(255 * max(0.0, min(1.0, whirl * 1.5 + (1 - scatter) * 0.3))))
            q.save()
            q.translate(x, y)
            q.rotate(a * 57 + n * 30)
            q.setPen(Qt.NoPen)
            q.setBrush(col)
            q.drawPolygon(QPolygonF([QPointF(-3, 0), QPointF(0, -1.6), QPointF(3, 0), QPointF(0, 1.6)]))
            q.setPen(QColor(110, 70, 40, col.alpha()))
            q.drawLine(QPointF(-3, 0), QPointF(3, 0))
            q.restore()
        if t < sw and whirl > 0.5:                            # 風的線
            q.setPen(QColor(255, 255, 255, 150))
            q.setBrush(Qt.NoBrush)
            for n in range(3):
                rr = 14 + n * 6
                q.drawArc(QRectF(32 - rr, 58 - rr * 0.35 - n * 8, rr * 2, rr * 0.7), int((t * 25 + n * 90) % 360) * 16, 120 * 16)
        q.end()
        self.draw_fx(p, fx)

    def paint_trans_fall_hole(self, p):
        """掉進洞：腳底下冒出一個黑黑的小洞，舊角色「咻」一聲掉下去；洞閉起來以後，
        新角色從天上掉下來，落地彈一下、揚起小塵土"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["fall_hole"]["switch"], TRANSITIONS["fall_hole"]["end"]
        open_, drop0 = 14, 22
        fx = self.fx_layer()
        q = QPainter(fx)
        if t < sw + 6:                                        # 洞：張開 → 停住 → 閉起來
            if t < open_:
                hr = 22 * (t / open_)
            elif t < sw - 4:
                hr = 22
            else:
                hr = max(0.0, 22 * (1 - (t - sw + 4) / 10))
            if hr > 0.5:
                q.setPen(QPen(QColor(110, 80, 50), 1))
                q.setBrush(QColor(30, 24, 30))
                q.drawEllipse(QPointF(32, 86), hr, hr * 0.22)
                q.setPen(QColor(150, 110, 70))
                q.drawArc(QRectF(32 - hr, 86 - hr * 0.22, hr * 2, hr * 0.44), 200 * 16, 140 * 16)
        q.end()
        self.draw_fx(p, fx)
        if t < sw:
            fall = 0.0 if t < drop0 else ((t - drop0) / (sw - 6 - drop0)) ** 2 * SIZE * 1.1
            if t < drop0 and t > open_ - 4:                   # 掉下去前嚇一跳：跳一下
                fall = -SIZE * 0.05 * math.sin((t - open_ + 4) / (drop0 - open_ + 4) * math.pi)
            if fall < SIZE * 1.05:
                p.save()
                p.setClipRect(QRectF(-SIZE, -TOP, SIZE * 3, TOP + SIZE * (86 - 24) / 64 + 1))   # 洞的中線以下看不到
                self.paint_character(p, oy=fall)
                p.restore()
        elif t >= sw + 4:
            u = min(1.0, (t - sw - 4) / 18)                   # 從天上掉下來
            y = -(SIZE + TOP) * (1 - u) ** 2
            if u >= 1:                                        # 落地彈一下
                b = (t - sw - 22) / 10
                y = -SIZE * 0.08 * math.sin(b * math.pi) if b < 1 else 0.0
            self.paint_character(p, oy=y)
            if t >= sw + 22 and t < sw + 36:                  # 小塵土
                fx2 = self.fx_layer()
                q2 = QPainter(fx2)
                k = (t - sw - 22) / 14
                q2.setPen(Qt.NoPen)
                q2.setBrush(QColor(214, 196, 168, int(200 * (1 - k))))
                for side in (-1, 1):
                    q2.drawEllipse(QPointF(32 + side * (14 + 10 * k), 86 - 2 * k), 3 + 3 * k, 2 + 1.5 * k)
                q2.end()
                self.draw_fx(p, fx2)

    def paint_trans_sprout_bloom(self, p):
        """種子發芽：舊角色縮成一顆發光的小種子掉到地上 → 冒出一株芽、長出兩片葉子 →
        頂端的花苞打開成一朵原創的五瓣花，花瓣「啵」一聲飛散，新角色就站在那裡"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["sprout_bloom"]["switch"], TRANSITIONS["sprout_bloom"]["end"]
        shrink, grow, bloom = 14, 36, sw
        if t < shrink:                                        # 舊角色縮小變成種子
            k = t / shrink
            p.save()
            p.translate(SIZE / 2, SIZE * 0.7)
            p.scale(1 - 0.9 * k, 1 - 0.9 * k)
            p.translate(-SIZE / 2, -SIZE * 0.7)
            p.drawImage(QPointF(0, -TOP), self.tint(self.char_image(), QColor(255, 236, 150), int(220 * k)))
            p.restore()
        elif t >= sw:
            k = min(1.0, (t - sw) / 16)
            p.save()
            p.translate(SIZE / 2, SIZE)
            p.scale(0.6 + 0.4 * k, 0.6 + 0.4 * k)
            p.translate(-SIZE / 2, -SIZE)
            self.paint_character(p, opacity=k)
            p.restore()
        fx = self.fx_layer()
        q = QPainter(fx)
        stem_top = 86
        if shrink <= t < sw + 14:
            if t < grow:                                      # 種子落地，芽慢慢長高
                u = (t - shrink) / (grow - shrink)
                sy = 60 + 26 * min(1.0, u * 2.5)
                q.setPen(QPen(QColor(150, 110, 60), 1))
                q.setBrush(QColor(236, 200, 110))
                q.drawEllipse(QPointF(32, sy - 2), 2.5, 2)
                stem_top = 86 - max(0.0, (u - 0.4) / 0.6) * 30
            else:
                stem_top = 56
            alpha = 255 if t < sw + 4 else max(0, int(255 * (1 - (t - sw - 4) / 10)))
            if stem_top < 85:
                q.setPen(QPen(QColor(90, 160, 80, alpha), 2))
                q.drawLine(QPointF(32, 87), QPointF(32, stem_top))
                q.setPen(QPen(QColor(60, 120, 60, alpha), 1))
                q.setBrush(QColor(120, 196, 100, alpha))
                for side, yy in ((-1, 76), (1, 70)):          # 兩片葉子
                    if stem_top < yy:
                        q.drawEllipse(QPointF(32 + side * 5, yy), 4.5, 2.2)
            if t >= grow - 4:                                 # 花苞 → 打開的五瓣花
                o = max(0.0, min(1.0, (t - grow) / (bloom - grow)))
                petal = 2 + 5 * o
                q.setPen(QPen(QColor(200, 90, 120, alpha), 1))
                q.setBrush(QColor(250, 160, 190, alpha))
                for n in range(5):
                    a = n * math.pi * 2 / 5 - math.pi / 2
                    q.drawEllipse(QPointF(32 + math.cos(a) * petal * 0.8, stem_top + math.sin(a) * petal * 0.8), petal * 0.6, petal * 0.6)
                q.setBrush(QColor(250, 220, 90, alpha))
                q.drawEllipse(QPointF(32, stem_top), 1.6 + o, 1.6 + o)
        if sw - 2 <= t < sw + 18:                             # 花瓣飛散＋星光
            k = (t - sw + 2) / 20
            for n in range(8):
                a = n * math.pi / 4 + 0.3
                x, y = 32 + math.cos(a) * 22 * k, 56 + math.sin(a) * 16 * k - 6 * k
                q.setPen(Qt.NoPen)
                q.setBrush(QColor(250, 160, 190, int(255 * (1 - k))))
                q.drawEllipse(QPointF(x, y), 1.6, 1.2)
            self.fx_sparkle(q, 20, 48 - 10 * k, 2, QColor(255, 220, 120))
            self.fx_sparkle(q, 46, 44 - 12 * k, 2, QColor(255, 220, 120))
        q.end()
        self.draw_fx(p, fx)

    # ---------- v1.54 換場：走出走進、鏡子翻轉、氣球飛走 ----------
    def paint_trans_walk_out_in(self, p):
        """走出走進：舊角色一蹦一蹦往右邊走出畫面，揚起小塵土；新角色從左邊一蹦一蹦走進來，停下來揮一下手（跳一下）"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["walk_out_in"]["switch"], TRANSITIONS["walk_out_in"]["end"]
        if t < sw:
            u = min(1.0, t / (sw - 4))
            x = SIZE * 1.15 * u ** 1.6
            dust_x = 32 + 64 * 1.15 * u ** 1.6 - 18
        else:
            u = min(1.0, (t - sw) / (end - sw - 14))
            x = -SIZE * 1.15 * (1 - u) ** 1.6
            dust_x = 32 - 64 * 1.15 * (1 - u) ** 1.6 - 18
        hop = -abs(math.sin(t * 0.45)) * SIZE * 0.05 if u < 1 else 0.0
        if t >= sw and u >= 1:                                # 走到了：開心跳一下
            b = (t - sw - (end - sw - 14)) / 12
            hop = -SIZE * 0.07 * math.sin(min(1.0, b) * math.pi)
        p.save()
        p.translate(x, 0)
        self.paint_character(p, oy=hop)
        p.restore()
        if u < 1:                                             # 腳後跟的小塵土
            fx = self.fx_layer()
            q = QPainter(fx)
            q.setPen(Qt.NoPen)
            for k in range(3):
                age = ((t + k * 5) % 15) / 15
                q.setBrush(QColor(214, 196, 168, int(190 * (1 - age))))
                q.drawEllipse(QPointF(dust_x - age * 8, 86 - age * 3), 2 + age * 3, 1.5 + age * 1.5)
            q.end()
            self.draw_fx(p, fx)

    def paint_trans_mirror_flip(self, p):
        """鏡子翻轉：一面原創的小圓鏡（銅色鏡框、木頭腳架）立在角色前面，鏡子裡映著舊角色；
        鏡面轉一圈，轉回來時鏡子裡變成新角色，然後鏡子縮小不見，新角色站在原地"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["mirror_flip"]["switch"], TRANSITIONS["mirror_flip"]["end"]
        grow, shrink0 = 12, end - 16
        if t < grow:
            k = t / grow
        elif t < shrink0:
            k = 1.0
        else:
            k = max(0.0, 1 - (t - shrink0) / 16)
        if t < grow or t >= shrink0:                          # 鏡子還小的時候，看得到角色本人
            self.paint_character(p, opacity=1.0 - 0.85 * k)
        turn = 0.0 if t < grow else min(1.0, (t - grow) / (shrink0 - grow - 6))
        wx = abs(math.cos(turn * math.pi * 2)) if grow <= t < shrink0 else 1.0
        cx, cy = SIZE / 2, SIZE * 0.5
        rx, ry = SIZE * 0.36 * k * max(0.06, wx), SIZE * 0.46 * k
        if k <= 0.01:
            return
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(96, 64, 40), max(1.5, SIZE / 32)))        # 木頭腳架
        p.drawLine(QPointF(cx - SIZE * 0.2 * k, SIZE), QPointF(cx, cy + ry * 0.9))
        p.drawLine(QPointF(cx + SIZE * 0.2 * k, SIZE), QPointF(cx, cy + ry * 0.9))
        back = (turn % 0.5) > 0.25 if grow <= t < shrink0 else False   # 轉到背面：木頭色的背板
        path = QPainterPath()
        path.addEllipse(QPointF(cx, cy), rx, ry)
        p.setPen(QPen(QColor(150, 104, 44), max(2.0, SIZE / 20)))
        p.setBrush(QColor(150, 110, 70) if back else QColor(214, 232, 244))
        p.drawPath(path)
        if not back and wx > 0.15:                            # 鏡子裡的角色（轉過一半以後就是新角色）
            p.save()
            p.setClipPath(path)
            p.translate(cx, cy)
            p.scale(max(0.06, wx) * 0.78, 0.78)
            p.translate(-cx, -cy)
            img = self.tint(self.char_image(), QColor(220, 240, 255), 60)
            p.setOpacity(0.9)
            p.drawImage(QPointF(0, -TOP + SIZE * 0.12), img)
            p.restore()
            p.setPen(QPen(QColor(255, 255, 255, 200), max(1.0, SIZE / 48)))   # 鏡面的反光
            p.drawLine(QPointF(cx - rx * 0.55, cy - ry * 0.35), QPointF(cx - rx * 0.2, cy - ry * 0.7))
        p.setPen(QPen(QColor(236, 192, 90), max(1.0, SIZE / 64)))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(cx, cy), rx * 0.92, ry * 0.94)
        p.restore()
        if sw - 4 <= t < sw + 10:                             # 換人的瞬間閃一下星光
            fx = self.fx_layer()
            q = QPainter(fx)
            kk = (t - sw + 4) / 14
            for x, y in ((14, 30), (50, 26), (48, 64)):
                self.fx_sparkle(q, x, y - 6 * kk, 2, QColor(255, 220, 120))
            q.end()
            self.draw_fx(p, fx)

    BALLOON_COLS = [QColor(240, 110, 120), QColor(110, 180, 240), QColor(250, 210, 90)]

    def paint_balloons(self, p, ox, oy, sway):
        """三顆原創的小氣球＋細繩（綁在角色的手上方），sway 讓氣球左右晃"""
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        hand = QPointF(ox + SIZE * 0.8, oy + SIZE * 0.62)
        for n, (dx, dy) in enumerate(((-0.2, -0.2), (0.02, -0.3), (0.16, -0.16))):
            bx = ox + SIZE * (0.74 + dx * 0.8) + sway * SIZE * 0.03 * (1 + n % 2)
            by = oy + SIZE * dy
            p.setPen(QPen(QColor(120, 110, 120), max(1.0, SIZE / 96)))
            p.drawLine(hand, QPointF(bx, by + SIZE * 0.085))
            p.setPen(QPen(self.BALLOON_COLS[n].darker(140), max(1.0, SIZE / 64)))
            p.setBrush(self.BALLOON_COLS[n])
            p.drawEllipse(QPointF(bx, by), SIZE * 0.068, SIZE * 0.085)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 170))
            p.drawEllipse(QPointF(bx - SIZE * 0.025, by - SIZE * 0.035), SIZE * 0.018, SIZE * 0.025)
        p.restore()

    def paint_trans_balloon_fly(self, p):
        """氣球飛走：舊角色抓著三顆小氣球，被氣球拉著慢慢飄起來、飛出畫面上方；
        新角色抓著另一串氣球從上面慢慢降下來，落地以後放手，氣球自己飛走"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["balloon_fly"]["switch"], TRANSITIONS["balloon_fly"]["end"]
        sway = math.sin(t * 0.2)
        land = sw + 36
        if t < sw:
            u = max(0.0, (t - 10) / (sw - 10))
            oy = -(SIZE + TOP) * 1.3 * u ** 1.8
            bal_y = oy
        elif t < land:
            u = (t - sw) / (land - sw)
            oy = -(SIZE + TOP) * 1.3 * (1 - u) ** 2
            bal_y = oy
        else:
            oy = 0.0
            if t < land + 8:                                  # 落地彈一下
                oy = -SIZE * 0.04 * math.sin((t - land) / 8 * math.pi)
            bal_y = -(SIZE + TOP) * 1.4 * ((t - land) / (end - land)) ** 1.5   # 放手：氣球自己往上飛走
        p.save()
        p.translate(SIZE * 0.03 * sway if oy < 0 else 0, 0)
        self.paint_character(p, oy=oy)
        p.restore()
        self.paint_balloons(p, 0, bal_y, sway)
    # ---------- v1.55 換場：拍照閃光、蓋印章、翻書頁 ----------
    def paint_trans_photo_flash(self, p):
        """拍照閃光：上面一台原創的小相機對準舊角色，「喀嚓」一聲整個閃一下白光 →
        一張白框的拍立得照片從上面飄下來，照片裡是新角色 → 照片落地淡掉，新角色站在原地"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["photo_flash"]["switch"], TRANSITIONS["photo_flash"]["end"]
        land = sw + 34
        if t < sw:
            self.paint_character(p)
        elif t >= land:
            self.paint_character(p, opacity=min(1.0, (t - land) / 10))
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        if t < sw:                                            # 小相機從上面降下來對準
            k = min(1.0, t / 18)
            cx, cy = SIZE * 0.5, -TOP * 0.6 + (1 - k) * -SIZE * 0.4
            p.setPen(QPen(QColor(80, 60, 50), max(1.0, SIZE / 64)))
            p.setBrush(QColor(246, 236, 210))
            p.drawRoundedRect(QRectF(cx - SIZE * 0.16, cy - SIZE * 0.09, SIZE * 0.32, SIZE * 0.2), 3, 3)
            p.setBrush(QColor(50, 48, 60))
            p.drawEllipse(QPointF(cx, cy + SIZE * 0.01), SIZE * 0.065, SIZE * 0.065)
            p.setBrush(QColor(220, 70, 60))
            p.drawRect(QRectF(cx + SIZE * 0.09, cy - SIZE * 0.13, SIZE * 0.05, SIZE * 0.04))
        if sw - 8 <= t < sw + 8:                              # 喀嚓！整個閃白光
            a = 1 - abs(t - sw) / 8
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 250, int(255 * a)))
            p.drawRect(QRectF(-SIZE * 0.1, -TOP, SIZE * 1.2, SIZE + TOP))
        if sw <= t < land + 12:                               # 拍立得照片飄下來
            u = min(1.0, (t - sw) / (land - sw))
            e = 1 - (1 - u) ** 2
            w, h = SIZE * 0.78, SIZE * 0.92
            cx = SIZE / 2 + math.sin(t * 0.2) * SIZE * 0.06 * (1 - u)
            top = -TOP - h + (SIZE + TOP) * e
            fade = 1.0 if t < land else max(0.0, 1 - (t - land) / 12)
            p.setOpacity(fade)
            p.translate(cx, top + h / 2)
            p.rotate(8 * math.sin(t * 0.15) * (1 - u))
            p.setPen(QPen(QColor(190, 180, 160), max(1.0, SIZE / 64)))
            p.setBrush(QColor(252, 250, 244))
            p.drawRect(QRectF(-w / 2, -h / 2, w, h))
            p.setBrush(QColor(214, 232, 244))
            pic = QRectF(-w / 2 + w * 0.08, -h / 2 + w * 0.08, w * 0.84, w * 0.84)
            p.drawRect(pic)
            img = self.char_image()
            p.drawImage(pic, img, QRectF(0, TOP * 0.6, SIZE, SIZE + TOP * 0.4))
        p.restore()

    def paint_trans_stamp_press(self, p):
        """蓋印章：一個原創的大木頭印章（紅色印面）從上面「咚」一聲蓋下來，把舊角色蓋住，
        抬起來時地上留下紅色的方框印，新角色從印子裡站起來，紅框慢慢淡掉"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["stamp_press"]["switch"], TRANSITIONS["stamp_press"]["end"]
        down0, lift = sw - 16, sw + 10
        if t < down0:
            y = -SIZE * 1.5 + SIZE * 1.5 * (t / down0) ** 2 * 0.6
        elif t < sw:
            y = -SIZE * 0.6 + SIZE * 0.6 * ((t - down0) / (sw - down0)) ** 2
        elif t < lift:
            y = 0.0
        else:
            y = -SIZE * 1.6 * min(1.0, (t - lift) / (end - lift - 10)) ** 1.5
        squash = 1.0
        if t < sw - 4:
            self.paint_character(p)
        elif t >= lift:
            rise = min(1.0, (t - lift) / 14)
            p.save()
            p.translate(SIZE / 2, SIZE)
            p.scale(1.0, 0.6 + 0.4 * rise)
            p.translate(-SIZE / 2, -SIZE)
            self.paint_character(p)
            p.restore()
        else:
            squash = 0.9
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        if t >= sw:                                           # 地上的紅色方框印
            a = 1.0 if t < lift + 20 else max(0.0, 1 - (t - lift - 20) / 20)
            p.setPen(QPen(QColor(210, 60, 60, int(220 * a)), max(2.0, SIZE / 22)))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(SIZE * 0.1, SIZE * 0.16, SIZE * 0.8, SIZE * 0.82), 4, 4)
            p.setPen(QPen(QColor(210, 60, 60, int(160 * a)), max(1.0, SIZE / 48)))
            p.drawRoundedRect(QRectF(SIZE * 0.16, SIZE * 0.22, SIZE * 0.68, SIZE * 0.7), 3, 3)
        if y > -SIZE * 1.6 + 1:                               # 印章：紅色印面＋木頭底座＋圓圓的把手
            p.translate(0, y)
            bw, bh = SIZE * 0.86, SIZE * 0.16 * squash
            p.setPen(QPen(QColor(120, 40, 40), max(1.0, SIZE / 64)))
            p.setBrush(QColor(210, 60, 60))
            p.drawRect(QRectF((SIZE - bw) / 2, SIZE - bh, bw, bh))
            p.setPen(QPen(QColor(96, 64, 40), max(1.0, SIZE / 64)))
            p.setBrush(QColor(176, 126, 80))
            p.drawRect(QRectF((SIZE - bw) / 2 - 2, SIZE - bh - SIZE * 0.18, bw + 4, SIZE * 0.18))
            p.drawRect(QRectF(SIZE * 0.44, SIZE - bh - SIZE * 0.5, SIZE * 0.12, SIZE * 0.32))
            p.setBrush(QColor(196, 146, 96))
            p.drawEllipse(QPointF(SIZE / 2, SIZE - bh - SIZE * 0.56), SIZE * 0.13, SIZE * 0.1)
        p.restore()
        if sw <= t < sw + 8:                                  # 咚！兩邊揚起小塵土
            fx = self.fx_layer()
            q = QPainter(fx)
            q.setPen(Qt.NoPen)
            k = (t - sw) / 8
            q.setBrush(QColor(214, 196, 168, int(200 * (1 - k))))
            for x in (4 - k * 4, 60 + k * 4):
                q.drawEllipse(QPointF(x, 86 - k * 2), 2 + k * 3, 1.5 + k)
            q.end()
            self.draw_fx(p, fx)

    # ---------- v1.56 換場：拼圖、洗衣機、抽籤筒 ----------
    def paint_trans_puzzle(self, p):
        """拼圖：舊角色裂成 4×4 塊原創的拼圖片（每片有凸起的小圓頭），一片一片轉著飛散、變淡；
        換人之後新角色的拼圖片從四面八方飛回來，一片一片拼好，最後閃一下"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["puzzle"]["switch"], TRANSITIONS["puzzle"]["end"]
        img = self.char_image()
        n, cw, ch = 4, SIZE / 4, (SIZE + TOP) / 4
        rnd = random.Random(7)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        for k in range(n * n):
            gx, gy = k % n, k // n
            ang0 = rnd.uniform(0, math.tau)
            spin = rnd.uniform(-200, 200)
            delay = rnd.uniform(0, 0.4)
            if t < sw:                                        # 裂開飛走
                u = max(0.0, min(1.0, (t / sw - delay) / (1 - delay)))
                u = 0.0 if t < 10 else u
            else:                                             # 飛回來拼好
                u = 1 - max(0.0, min(1.0, ((t - sw) / (end - sw - 14) - delay * 0.6) / (1 - delay * 0.6)))
            dist = SIZE * 1.1 * u ** 1.6
            x = gx * cw + math.cos(ang0) * dist
            y = gy * ch - TOP + math.sin(ang0) * dist
            p.save()
            p.setOpacity(max(0.0, 1 - u))
            p.translate(x + cw / 2, y + ch / 2)
            p.rotate(spin * u)
            p.drawImage(QRectF(-cw / 2, -ch / 2, cw, ch), img, QRectF(gx * cw, gy * ch, cw, ch))
            if 0 < u < 1:                                     # 拼圖片的邊線＋凸起的小圓頭
                p.setPen(QPen(QColor(150, 110, 70, 200), max(1.0, SIZE / 96)))
                p.setBrush(Qt.NoBrush)
                p.drawRect(QRectF(-cw / 2, -ch / 2, cw, ch))
                p.setBrush(QColor(236, 210, 160, 200))
                p.drawEllipse(QPointF(cw / 2, 0), cw * 0.12, cw * 0.12)
            p.restore()
        p.restore()
        if end - 14 <= t < end - 4:                           # 拼好了：閃一下
            fx = self.fx_layer()
            q = QPainter(fx)
            k = (t - end + 14) / 10
            for x, y in ((8, 30), (56, 34), (30, 18), (46, 70)):
                self.fx_sparkle(q, x, y, 2 + k * 2, QColor(255, 220, 120))
            q.end()
            self.draw_fx(p, fx)

    def paint_trans_washer(self, p):
        """洗衣機：一台原創的白色小洗衣機（圓圓的玻璃門）降下來把角色罩進去 → 在圓窗裡跟泡泡一起轉圈圈 →
        「叮」一聲門打開，走出來的是新角色，洗衣機往上收走"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["washer"]["switch"], TRANSITIONS["washer"]["end"]
        down, up0 = 14, end - 22
        if t < down:
            k = t / down
        elif t < up0:
            k = 1.0
        else:
            k = max(0.0, 1 - (t - up0) / 18)
        ease = 1 - (1 - k) ** 2
        top_y = -SIZE * 1.5 + (SIZE * 1.5 - SIZE * 0.08) * ease
        bw, bh = SIZE * 0.96, SIZE * 1.02
        cx, cy, r = SIZE / 2, top_y + bh * 0.58, SIZE * 0.36
        spin = 0.0
        if down <= t < up0:
            spin = (t - down) * (24 if abs(t - sw) < 18 else 10)
        inside = down <= t < up0 - 6
        if not inside:
            self.paint_character(p)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        if k > 0:
            p.setPen(QPen(QColor(150, 160, 180), max(1.0, SIZE / 64)))
            p.setBrush(QColor(246, 248, 252))
            p.drawRoundedRect(QRectF(cx - bw / 2, top_y, bw, bh), 8, 8)
            p.setBrush(QColor(214, 220, 232))
            p.drawRect(QRectF(cx - bw / 2, top_y, bw, bh * 0.16))
            for n, col in enumerate((QColor(110, 200, 150), QColor(250, 200, 70))):   # 兩顆小按鈕
                p.setBrush(col)
                p.drawEllipse(QPointF(cx + bw * (0.22 + n * 0.14), top_y + bh * 0.08), SIZE * 0.035, SIZE * 0.035)
            p.setBrush(QColor(90, 100, 120))
            p.drawEllipse(QPointF(cx, cy), r + SIZE * 0.05, r + SIZE * 0.05)
            p.setBrush(QColor(170, 216, 246))
            p.drawEllipse(QPointF(cx, cy), r, r)
            if inside:                                        # 圓窗裡：角色跟泡泡一起轉
                p.save()
                path = QPainterPath()
                path.addEllipse(QPointF(cx, cy), r, r)
                p.setClipPath(path)
                p.translate(cx, cy)
                p.rotate(spin)
                p.scale(0.55, 0.55)
                p.translate(-SIZE / 2, -SIZE * 0.6)
                self.paint_character(p)
                p.restore()
                p.setPen(QPen(QColor(255, 255, 255, 220), max(1.0, SIZE / 80)))
                p.setBrush(QColor(255, 255, 255, 90))
                for n in range(6):
                    a = math.radians(spin * 1.3 + n * 60)
                    p.drawEllipse(QPointF(cx + math.cos(a) * r * 0.65, cy + math.sin(a) * r * 0.65), SIZE * 0.04, SIZE * 0.04)
            p.setPen(QPen(QColor(255, 255, 255, 200), max(1.5, SIZE / 40)))
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(cx - r * 0.7, cy - r * 0.7, r * 1.4, r * 1.4), 110 * 16, 50 * 16)
        p.restore()
        if up0 - 8 <= t < up0 + 6:                            # 叮！
            fx = self.fx_layer()
            q = QPainter(fx)
            for x, y in ((10, 20), (54, 22)):
                self.fx_sparkle(q, x, y, 3, QColor(255, 230, 120))
            q.end()
            self.draw_fx(p, fx)

    def paint_trans_fortune_sticks(self, p):
        """抽籤筒：一個原創的竹籤筒冒出來在角色前面左右搖（喀啦喀啦）→ 掉出一支竹籤，籤上畫著新角色的小臉 →
        籤「咻」地變大發光，光散開以後新角色站在那裡"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["fortune_sticks"]["switch"], TRANSITIONS["fortune_sticks"]["end"]
        appear, drop = 10, sw - 14
        s = SIZE / 64
        if t < drop:
            self.paint_character(p)
        elif t >= sw:
            k = min(1.0, (t - sw) / 16)
            p.save()
            p.setOpacity(k)
            self.paint_character(p)
            p.restore()
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        if t < sw:                                            # 竹籤筒：搖一搖
            k = min(1.0, t / appear)
            shake = math.sin(t * 0.9) * 12 if appear <= t < drop else 0.0
            p.translate(SIZE * 0.5, SIZE * 0.98)
            p.rotate(shake)
            p.scale(k, k)
            w, h = SIZE * 0.34, SIZE * 0.5
            for n in range(5):                                # 筒裡露出來的竹籤
                p.setPen(QPen(QColor(150, 110, 60), max(1.0, s)))
                p.setBrush(QColor(230, 196, 130))
                x = -w * 0.32 + n * w * 0.16
                p.drawRect(QRectF(x - 1.5 * s, -h - (10 + (n * 7) % 9) * s, 3 * s, 14 * s))
                p.setBrush(QColor(210, 70, 60))
                p.drawRect(QRectF(x - 1.5 * s, -h - (10 + (n * 7) % 9) * s, 3 * s, 3 * s))
            p.setPen(QPen(QColor(110, 80, 40), max(1.0, s)))
            p.setBrush(QColor(200, 160, 90))
            p.drawRoundedRect(QRectF(-w / 2, -h, w, h), 3 * s, 3 * s)
            p.setPen(QPen(QColor(150, 110, 60), max(1.0, s)))
            for yy in (0.25, 0.75):
                p.drawLine(QPointF(-w / 2, -h * yy), QPointF(w / 2, -h * yy))
            p.setBrush(QColor(210, 70, 60))
            p.setPen(Qt.NoPen)
            p.drawRect(QRectF(-w / 2, -h * 0.55, w, h * 0.1))
            p.restore()
            p.save()
            p.setRenderHint(QPainter.Antialiasing)
        if drop <= t < sw + 20:                               # 掉出來的那支籤：轉著落下，再變大發光
            u = (t - drop) / (sw + 20 - drop)
            x = SIZE * (0.5 + 0.25 * min(1.0, u * 2))
            y = SIZE * (0.4 + 0.45 * min(1.0, u * 2.2))
            big = 1.0 + 1.8 * max(0.0, (u - 0.5) * 2)
            p.setOpacity(1.0 if u < 0.75 else max(0.0, 1 - (u - 0.75) * 4))
            p.translate(x, y)
            p.rotate(-70 * (1 - min(1.0, u * 2)))
            p.scale(big, big)
            p.setPen(QPen(QColor(150, 110, 60), max(1.0, s)))
            p.setBrush(QColor(240, 214, 150))
            p.drawRect(QRectF(-4 * s, -16 * s, 8 * s, 32 * s))
            p.setBrush(QColor(210, 70, 60))
            p.drawRect(QRectF(-4 * s, -16 * s, 8 * s, 5 * s))
            head = {"gecko": QColor(236, 196, 200), "cat": QColor(40, 36, 44), "tooth": QColor(250, 250, 246)}.get(
                self.hatch.get("to"), QColor(250, 250, 246))
            p.setBrush(head)
            p.drawEllipse(QPointF(0, 2 * s), 3 * s, 3 * s)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(60, 40, 40))
            p.drawEllipse(QPointF(-1.2 * s, 1.5 * s), 0.6 * s, 0.6 * s)
            p.drawEllipse(QPointF(1.2 * s, 1.5 * s), 0.6 * s, 0.6 * s)
            if u > 0.5:                                       # 發光
                p.setBrush(QColor(255, 236, 160, int(160 * (u - 0.5) * 2)))
                p.drawEllipse(QPointF(0, 0), 14 * s, 20 * s)
        p.restore()

    # ---------- v1.57 換場：扭蛋機、跨年倒數、窗簾拉開 ----------
    def paint_gacha_machine(self, p, cx, bottom, turn=0.0, jiggle=0.0):
        """一台原創的小扭蛋機：圓圓的玻璃罩裝著五顏六色的膠囊、紅色機身、白色轉鈕、下面一個出口"""
        s = SIZE / 64
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(cx, bottom)
        w, hb = 30 * s, 22 * s
        p.setPen(QPen(QColor(130, 40, 40), max(1.0, s)))
        p.setBrush(QColor(220, 70, 70))
        p.drawRoundedRect(QRectF(-w / 2, -hb, w, hb), 3 * s, 3 * s)
        p.setBrush(QColor(60, 40, 40))
        p.drawRoundedRect(QRectF(-6 * s, -8 * s, 12 * s, 6 * s), 2 * s, 2 * s)           # 出口
        p.setBrush(QColor(250, 248, 240))                                                  # 轉鈕
        p.drawEllipse(QPointF(0, -15 * s), 4.5 * s, 4.5 * s)
        p.save()
        p.translate(0, -15 * s)
        p.rotate(turn)
        p.setPen(QPen(QColor(130, 40, 40), max(1.5, 1.6 * s)))
        p.drawLine(QPointF(-3.5 * s, 0), QPointF(3.5 * s, 0))
        p.restore()
        r = 15 * s                                                                          # 玻璃罩＋膠囊
        cy = -hb - r + 3 * s
        p.setPen(QPen(QColor(150, 170, 200), max(1.0, s)))
        p.setBrush(QColor(220, 236, 250, 140))
        p.drawEllipse(QPointF(0, cy), r, r)
        cols = [QColor(250, 200, 70), QColor(80, 150, 230), QColor(110, 190, 120), QColor(240, 120, 160), QColor(180, 130, 230)]
        for n, (dx, dy) in enumerate(((-7, 6), (0, 8), (7, 6), (-4, 1), (4, 0), (-8, -2), (8, -3), (0, -5))):
            jx = math.sin(jiggle + n * 1.7) * 1.2 * s
            jy = math.cos(jiggle * 1.3 + n) * 1.2 * s
            p.setPen(QPen(QColor(90, 80, 90), max(1.0, 0.6 * s)))
            p.setBrush(cols[n % len(cols)])
            p.drawEllipse(QPointF(dx * s + jx, cy + dy * s + jy), 3.4 * s, 3.4 * s)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 170))
        p.drawEllipse(QPointF(-6 * s, cy - 7 * s), 3 * s, 2 * s)
        p.setPen(QPen(QColor(130, 40, 40), max(1.0, s)))
        p.setBrush(QColor(220, 70, 70))
        p.drawRect(QRectF(-4 * s, cy - r - 2 * s, 8 * s, 3 * s))
        p.restore()

    def paint_trans_gacha(self, p):
        """扭蛋機：一台原創小扭蛋機從上面掉下來擋在角色前面 → 轉鈕轉兩圈、膠囊喀啦喀啦 →
        掉出一顆膠囊滾到前面 → 膠囊上下打開，新角色從裡面變大跳出來 → 扭蛋機往上收走"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["gacha"]["switch"], TRANSITIONS["gacha"]["end"]
        s = SIZE / 64
        land, drop = 12, 38
        mx, ground = SIZE * 0.5, SIZE
        my = ground - (1 - t / land) ** 2 * SIZE * 1.6 if t < land else ground
        if t < land + 2:                                      # 機器還沒蓋住：舊角色看得到
            self.paint_character(p)
        if t >= sw:                                           # 新角色從膠囊裡變大跳出來
            k = min(1.0, (t - sw) / 18)
            sc = 0.25 + 0.75 * (1 - (1 - k) ** 2)
            hop = math.sin(k * math.pi) * SIZE * 0.12
            p.save()
            p.translate(SIZE * 0.5, SIZE - hop)
            p.scale(sc, sc)
            p.translate(-SIZE * 0.5, -SIZE)
            self.paint_character(p)
            p.restore()
        turn = (t - land) * 14 if land <= t < drop else 0.0
        jig = t * 0.8 if land <= t < drop else 0.0
        if t < sw + 16:                                       # 打開以後扭蛋機慢慢往上收走、變淡
            p.save()
            up = max(0.0, (t - sw) / 16)
            p.setOpacity(1.0 - up)
            self.paint_gacha_machine(p, mx, my - up * up * SIZE * 0.8, turn, jig)
            p.restore()
        if drop <= t < sw + 16:                               # 掉出來的膠囊：滾到前面，再上下打開
            u = min(1.0, (t - drop) / (sw - drop))
            cx = SIZE * 0.5 + SIZE * 0.14 * u
            cy = SIZE - 6 * s - 3 * s * abs(math.sin(u * math.pi * 2))
            spread = max(0.0, (t - sw) / 16) * 10 * s
            p.save()
            p.setRenderHint(QPainter.Antialiasing)
            p.setOpacity(1.0 if t < sw + 8 else max(0.0, 1 - (t - sw - 8) / 8))
            p.translate(cx, cy)
            p.rotate(u * 360 if t < sw else 0)
            p.setPen(QPen(QColor(90, 80, 90), max(1.0, 0.8 * s)))
            p.setBrush(QColor(240, 120, 160))
            p.drawChord(QRectF(-6 * s, -6 * s - spread, 12 * s, 12 * s), 0, 180 * 16)
            p.setBrush(QColor(250, 248, 240))
            p.drawChord(QRectF(-6 * s, -6 * s + spread, 12 * s, 12 * s), 180 * 16, 180 * 16)
            p.restore()
        if sw <= t < sw + 12:                                 # 打開的那一下：小星光
            fx = self.fx_layer()
            q = QPainter(fx)
            for x, y in ((14, 60), (50, 58), (32, 40)):
                self.fx_sparkle(q, x, y, 2 + (t - sw) / 4, QColor(255, 220, 120))
            q.end()
            self.draw_fx(p, fx)

    def paint_trans_countdown(self, p):
        """跨年倒數：頭上「3」「2」「1」三個原創的大數字一個一個掉下來彈一下 →「碰」一聲白光閃一下換人 →
        頭上放幾朵小煙火"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["countdown"]["switch"], TRANSITIONS["countdown"]["end"]
        s = SIZE / 64
        flash = sw - 4
        self.paint_character(p)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        if t < flash:                                         # 數字：每 15 格掉一個
            n = 3 - min(2, t // 15)
            u = (t % 15) / 15
            y = -TOP + SIZE * 0.05 + (1 - min(1.0, u * 2.2)) ** 2 * -SIZE * 0.4 + math.sin(min(1.0, u * 2.2) * math.pi) * -3 * s
            cols = {3: QColor(80, 150, 230), 2: QColor(110, 190, 120), 1: QColor(230, 80, 80)}
            font = QFont("Arial", 1, QFont.Black)
            font.setPixelSize(max(12, int(SIZE * 0.36)))
            p.setFont(font)
            box = QRectF(SIZE * 0.3, y, SIZE * 0.4, SIZE * 0.4)
            p.setPen(QColor(60, 40, 30))
            p.drawText(box.translated(1.5 * s, 1.5 * s), Qt.AlignCenter, str(n))
            p.setPen(cols[n])
            p.drawText(box, Qt.AlignCenter, str(n))
        if flash <= t < sw + 10:                              # 碰！白光
            k = 1 - abs(t - sw) / 10
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 240, int(230 * max(0.0, k))))
            p.drawEllipse(QPointF(SIZE / 2, SIZE * 0.55), SIZE * 0.55, SIZE * 0.6)
        p.restore()
        if t >= sw:                                           # 小煙火：三朵輪流開
            fx = self.fx_layer()
            q = QPainter(fx)
            for n, (x, y, col) in enumerate(((14, 12, QColor(250, 200, 70)), (50, 8, QColor(240, 120, 160)), (32, 4, QColor(120, 200, 250)))):
                age = t - sw - n * 10
                if 0 <= age < 24:
                    r = 2 + age / 3
                    q.setPen(col)
                    for a in range(8):
                        ang = a * math.pi / 4
                        q.drawPoint(int(x + math.cos(ang) * r), int(y + math.sin(ang) * r))
                        if age < 14:
                            q.drawPoint(int(x + math.cos(ang) * r * 0.6), int(y + math.sin(ang) * r * 0.6))
            q.end()
            self.draw_fx(p, fx)

    def paint_trans_curtain(self, p):
        """窗簾拉開：上面降下一根原創的小木頭窗簾桿，兩片青綠色點點窗簾從兩邊拉起來遮住角色 →
        後面換人 → 窗簾往兩邊拉開，站著新角色 → 窗簾桿收上去"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["curtain"]["switch"], TRANSITIONS["curtain"]["end"]
        s = SIZE / 64
        down, closed, opened, up = 10, 28, sw + 20, end - 12
        self.paint_character(p)
        rest = -TOP * 0.85                                    # 窗簾桿停的位置（連帽子一起遮住）
        hang = SIZE - rest                                    # 窗簾的長度：從桿子垂到地上
        if t < down:
            rod_y = rest - hang * (1 - t / down)
        elif t < up:
            rod_y = rest
        else:
            rod_y = rest - hang * ((t - up) / (end - up))
        if t < down:
            k = 0.0
        elif t < closed:
            k = (t - down) / (closed - down)
        elif t < sw + 4:
            k = 1.0
        elif t < opened:
            k = 1 - (t - sw - 4) / (opened - sw - 4)
        else:
            k = 0.0
        k = 1 - (1 - k) ** 2
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        top, bot = rod_y + 2 * s, rod_y + hang
        half = SIZE / 2
        for side in (-1, 1):                                  # 兩片窗簾：收起來時擠在兩邊（窄窄一條）
            wpanel = max(4 * s, half * k)
            x0 = 0 if side < 0 else SIZE - wpanel
            path = QPainterPath()
            path.moveTo(x0, top)
            path.lineTo(x0 + wpanel, top)
            path.lineTo(x0 + wpanel + (2 * s if side < 0 else -2 * s) * math.sin(t * 0.2), bot)
            path.lineTo(x0, bot)
            path.closeSubpath()
            p.setPen(QPen(QColor(30, 100, 100), max(1.0, s)))
            p.setBrush(QColor(60, 150, 150))
            p.drawPath(path)
            p.setPen(QPen(QColor(40, 120, 120), max(1.0, 0.8 * s)))
            folds = max(1, int(wpanel / (8 * s)))
            for f in range(1, folds + 1):                     # 布的皺褶
                fx_ = x0 + wpanel * f / (folds + 1)
                p.drawLine(QPointF(fx_, top + 2 * s), QPointF(fx_, bot - 2 * s))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(250, 240, 220))
            for yy in range(int(top + 6 * s), int(bot), int(10 * s) or 1):     # 奶油色小點點
                for xx in range(int(x0 + 4 * s), int(x0 + wpanel - 2 * s), int(9 * s) or 1):
                    p.drawEllipse(QPointF(xx + (3 * s if (yy // max(1, int(10 * s))) % 2 else 0), yy), 1.2 * s, 1.2 * s)
            p.setPen(QPen(QColor(150, 90, 40), max(1.0, s)))  # 綁窗簾的小繩
            if k < 0.3:
                p.setBrush(QColor(244, 170, 70))
                p.drawEllipse(QPointF(x0 + wpanel / 2, top + SIZE * 0.45), 2 * s, 2 * s)
        p.setPen(QPen(QColor(110, 70, 40), max(1.0, s)))       # 窗簾桿
        p.setBrush(QColor(196, 140, 86))
        p.drawRoundedRect(QRectF(-2 * s, rod_y - 2 * s, SIZE + 4 * s, 4 * s), 2 * s, 2 * s)
        for x in (-2 * s, SIZE + 2 * s):
            p.drawEllipse(QPointF(x, rod_y), 3 * s, 3 * s)
        p.restore()

    # ---------- v1.58 換場：帳篷換人、營火煙圈、毛線球 ----------
    def paint_trans_tent_swap(self, p):
        """帳篷換人：地上「啪」地撐開一頂原創的橘白小帳篷蓋住舊角色 → 帳篷左右晃、冒出小塵土 →
        裡面換人 → 門簾往兩邊收起來 → 帳篷收扁不見，站著新角色"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["tent_swap"]["switch"], TRANSITIONS["tent_swap"]["end"]
        s = SIZE / 64
        pitch, fold = 12, end - 16
        self.paint_character(p)
        if t < pitch:
            hk = min(1.1, t / pitch * 1.25)
        elif t < fold:
            hk = 1.0
        else:
            hk = max(0.0, 1 - (t - fold) / (end - fold))
        if hk <= 0.02:
            return
        openk = min(1.0, max(0.0, (t - sw - 6) / 14))
        tilt = math.sin(t * 0.8) * 3 if pitch <= t < sw else 0.0
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(SIZE / 2, SIZE)
        p.rotate(tilt)
        p.scale(1.0, hk)
        top, wall = -(SIZE + TOP * 0.95), -(SIZE + TOP * 0.1)
        line = QPen(QColor(170, 100, 40), max(1.0, s))
        p.setPen(line)
        p.setBrush(QColor(244, 170, 70))
        half = SIZE / 2 - s
        p.drawPolygon(QPolygonF([QPointF(-half, 0), QPointF(-half, wall), QPointF(0, top), QPointF(half, wall), QPointF(half, 0)]))
        p.setBrush(QColor(250, 240, 220))
        cw = SIZE * 0.17
        p.drawPolygon(QPolygonF([QPointF(-cw, 0), QPointF(-cw, top * 0.88), QPointF(0, top), QPointF(cw, top * 0.88), QPointF(cw, 0)]))
        door = -SIZE * 0.45
        p.setBrush(QColor(80, 56, 44))
        p.drawPolygon(QPolygonF([QPointF(-SIZE * 0.13, 0), QPointF(0, door), QPointF(SIZE * 0.13, 0)]))
        p.setBrush(QColor(236, 214, 180))
        for side in (-1, 1):                                  # 門簾：打開時往兩邊收
            inner = side * SIZE * 0.13 * openk * 0.9
            outer = side * SIZE * 0.15
            p.drawPolygon(QPolygonF([QPointF(inner, 0), QPointF(0, door), QPointF(outer, 0)]))
        p.setPen(QPen(QColor(220, 140, 60), max(1.0, s)))
        for x in (-half + 5 * s, half - 5 * s):
            p.drawLine(QPointF(x, wall + 8 * s), QPointF(x, -4 * s))
        p.restore()
        if pitch <= t < sw and (t // 6) % 2 == 0:               # 裡面有人在動：腳邊冒小塵土
            fx = self.fx_layer()
            q = QPainter(fx)
            x = 8 if (t // 12) % 2 else 56
            q.setPen(Qt.NoPen)
            q.setBrush(QColor(214, 196, 168, 200))
            q.drawEllipse(QPointF(x, 61), 3, 2)
            q.end()
            self.draw_fx(p, fx)
        if sw <= t < sw + 10:
            fx = self.fx_layer()
            q = QPainter(fx)
            self.fx_sparkle(q, 32, 4, 2 + (t - sw) / 4, QColor(255, 220, 120))
            q.end()
            self.draw_fx(p, fx)

    def paint_trans_smoke_ring(self, p):
        """營火煙圈：腳邊升起一小堆原創營火 → 冒出一個大煙圈往上飄、越變越大把角色整個套住 →
        煙裡面換人 → 煙圈往外散開變淡，營火也熄掉"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["smoke_ring"]["switch"], TRANSITIONS["smoke_ring"]["end"]
        s = SIZE / 64
        self.paint_character(p)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        fire = min(1.0, t / 8) if t < end - 14 else max(0.0, (end - t) / 14)
        if fire > 0:                                          # 營火：兩根木柴＋跳動的火焰
            cx, gy = SIZE / 2, SIZE
            p.setPen(QPen(QColor(96, 64, 40), max(1.5, 2 * s)))
            p.drawLine(QPointF(cx - 9 * s, gy - 1 * s), QPointF(cx + 9 * s, gy - 5 * s))
            p.drawLine(QPointF(cx + 9 * s, gy - 1 * s), QPointF(cx - 9 * s, gy - 5 * s))
            fl = (t // 3) % 2
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(244, 150, 60, int(255 * fire)))
            p.drawPolygon(QPolygonF([QPointF(cx - 6 * s, gy - 3 * s), QPointF(cx - fl * s, gy - (16 + fl * 2) * s * fire), QPointF(cx + 6 * s, gy - 3 * s)]))
            p.setBrush(QColor(250, 220, 90, int(255 * fire)))
            p.drawPolygon(QPolygonF([QPointF(cx - 3 * s, gy - 3 * s), QPointF(cx + fl * s, gy - 10 * s * fire), QPointF(cx + 3 * s, gy - 3 * s)]))
        rise0 = 10
        if t >= rise0:                                        # 煙圈：越飄越高、越來越大；到換人的時候整個罩住
            if t < sw:
                k = (t - rise0) / (sw - rise0)
                cy = SIZE * (0.9 - 0.42 * k)
                r = SIZE * (0.1 + 0.5 * k)
                cover = max(0.0, (k - 0.55) / 0.45)
                ring_a = 220
            else:
                k = (t - sw) / (end - sw)
                cy = SIZE * 0.48 - SIZE * 0.15 * k
                r = SIZE * (0.6 + 0.35 * k)
                cover = max(0.0, 1 - k * 2.2)
                ring_a = int(220 * max(0.0, 1 - k))
            if cover > 0:
                p.setPen(Qt.NoPen)
                for n in range(7):                            # 蓬蓬的煙團（好幾顆圓疊在一起）
                    a = n * math.tau / 7 + t * 0.03
                    p.setBrush(QColor(226, 224, 230, int(235 * cover)))
                    p.drawEllipse(QPointF(SIZE / 2 + math.cos(a) * r * 0.45, cy + math.sin(a) * r * 0.55), r * 0.55, r * 0.6)
                p.drawEllipse(QPointF(SIZE / 2, cy), r * 0.7, r * 0.8)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(200, 196, 210, ring_a), max(2.0, r * 0.18)))
            p.drawEllipse(QPointF(SIZE / 2, cy), r, r * 0.55)
            p.setPen(QPen(QColor(245, 244, 248, ring_a), max(1.0, r * 0.06)))
            p.drawEllipse(QPointF(SIZE / 2, cy - r * 0.05), r * 0.9, r * 0.45)
        p.restore()

    def paint_trans_yarn_ball(self, p):
        """毛線球：一條粉紅色的原創毛線從旁邊飛過來，一圈一圈把舊角色纏成一顆大毛線球 →
        毛線球左右滾一滾 → 毛線一圈一圈鬆開，裡面是新角色"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["yarn_ball"]["switch"], TRANSITIONS["yarn_ball"]["end"]
        s = SIZE / 64
        wrap_end, unwrap0 = sw - 12, sw + 12
        if t < wrap_end:
            k = t / wrap_end
        elif t < unwrap0:
            k = 1.0
        else:
            k = max(0.0, 1 - (t - unwrap0) / (end - unwrap0 - 6))
        roll = math.sin((t - wrap_end) * 0.35) * SIZE * 0.07 if wrap_end <= t < unwrap0 else 0.0
        self.paint_character(p)
        if k <= 0:
            return
        cx, cy = SIZE / 2 + roll, SIZE * 0.52
        R = SIZE * 0.5
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        fill = max(0.0, (k - 0.55) / 0.45)
        if fill > 0:
            p.setPen(QPen(QColor(170, 60, 100), max(1.0, s)))
            p.setBrush(QColor(240, 130, 160, int(255 * fill)))
            p.drawEllipse(QPointF(cx, cy), R, R)
        n = int(k * 16)
        spin = roll / (SIZE * 0.07) * 20 if roll else 0.0
        for j in range(n):                                    # 一圈一圈的毛線
            a = j * 23 + spin
            p.save()
            p.translate(cx, cy)
            p.rotate(a)
            p.setPen(QPen(QColor(255, 190, 210) if j % 2 else QColor(220, 100, 140), max(1.2, 1.4 * s)))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(0, 0), R * 0.98, R * (0.25 + 0.05 * (j % 5)))
            p.restore()
        if t < wrap_end or t >= unwrap0:                      # 還在纏／鬆開：一條毛線拉到旁邊
            p.setPen(QPen(QColor(220, 100, 140), max(1.2, 1.4 * s)))
            p.drawLine(QPointF(cx + R * 0.8, cy + R * 0.5), QPointF(SIZE, SIZE - 2 * s))
        p.restore()

    def paint_trans_page_turn(self, p):
        """翻書頁：腳底下攤開一本原創的大書，角色站在書頁上 → 右邊那一頁翻起來從右翻到左，
        把舊角色蓋過去；翻過去以後，新的一頁上站著新角色，書慢慢合起來不見"""
        t = self.hatch["t"]
        sw, end = TRANSITIONS["page_turn"]["switch"], TRANSITIONS["page_turn"]["end"]
        grow, flip0, flip1, close0 = 12, sw - 22, sw + 22, end - 14
        k = min(1.0, t / grow) if t < close0 else max(0.0, 1 - (t - close0) / 14)
        cx, by = SIZE / 2, SIZE * 0.98
        bw, bh = SIZE * 1.0 * k, SIZE * 0.26 * k
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        if k > 0.02:                                          # 攤開的書（深綠色書皮＋奶油色兩頁）
            p.setPen(QPen(QColor(40, 80, 70), max(1.0, SIZE / 64)))
            p.setBrush(QColor(60, 120, 100))
            p.drawRoundedRect(QRectF(cx - bw / 2 - 3, by - bh - 2, bw + 6, bh + 5), 3, 3)
            p.setPen(QPen(QColor(200, 180, 140), max(1.0, SIZE / 96)))
            p.setBrush(QColor(252, 244, 222))
            for side in (-1, 1):
                p.drawRect(QRectF(cx if side > 0 else cx - bw / 2, by - bh, bw / 2, bh))
            p.setPen(QPen(QColor(210, 196, 166), max(1.0, SIZE / 96)))
            for n in range(1, 4):
                y = by - bh + bh * n / 4
                p.drawLine(QPointF(cx - bw * 0.42, y), QPointF(cx - bw * 0.06, y))
                p.drawLine(QPointF(cx + bw * 0.06, y), QPointF(cx + bw * 0.42, y))
        p.restore()
        self.paint_character(p, oy=-bh * 0.6 if t < close0 else -bh * 0.6)
        if flip0 <= t < flip1:                                # 翻起來的大書頁：從右邊翻過來把舊角色整個蓋住，再往左翻過去露出新角色
            u = (t - flip0) / (flip1 - flip0)
            left, right = (SIZE * (1 - 2 * u) * 1.05, SIZE * 1.05) if u < 0.5 else (-SIZE * 0.05, SIZE * (2 - 2 * u))
            top = -TOP * 0.8
            p.save()
            p.setRenderHint(QPainter.Antialiasing)
            curl = SIZE * 0.1 * math.sin(u * math.pi)
            path = QPainterPath(QPointF(right, top))
            path.lineTo(QPointF(left + curl, top))
            path.quadTo(QPointF(left - curl, (top + by) / 2), QPointF(left + curl, by))
            path.lineTo(QPointF(right, by))
            path.closeSubpath()
            p.setPen(QPen(QColor(200, 180, 140), max(1.0, SIZE / 64)))
            p.setBrush(QColor(255, 250, 236) if u < 0.5 else QColor(246, 236, 212))
            p.drawPath(path)
            p.setPen(QPen(QColor(220, 206, 176), max(1.0, SIZE / 96)))   # 書頁上淡淡的字（小橫線）
            for n in range(1, 8):
                y = top + (by - top) * n / 8
                x0, x1 = max(left + curl + 6, 4), min(right - 6, SIZE - 4)
                if x1 > x0:
                    p.drawLine(QPointF(x0, y), QPointF(x1, y))
            p.setPen(QPen(QColor(180, 160, 120, 160), max(1.0, SIZE / 48)))   # 翻起來那一邊的陰影
            p.drawLine(QPointF(left + curl + 2, top + 2), QPointF(left + curl + 2, by - 2))
            p.restore()

    def paint_hatch(self, p):
        t = self.hatch["t"]
        if t < 18:                                       # 舊角色淡出，蛋「啵」一聲變出來
            self.paint_character(p, opacity=1 - t / 18)
            k = t / 18
            self.paint_egg(p, "egg_0", scale=min(1.0, k * 1.25) - max(0.0, k - 0.8) * 1.25)
        elif t < 78:                                     # 左右搖晃
            name = ["egg_1", "egg_0", "egg_2", "egg_0"][((t - 18) // 5) % 4]
            self.paint_egg(p, name)
        elif t < 98:                                     # 出現裂痕
            self.paint_egg(p, "egg_crack_0", dx=(1 if t % 4 < 2 else -1) * SIZE / 64)
        elif t < HATCH_SWITCH:
            self.paint_egg(p, "egg_crack_1", dx=(2 if t % 4 < 2 else -2) * SIZE / 64)
        else:                                            # 破殼而出！
            u = t - HATCH_SWITCH
            rise = max(0.0, 1 - u / 14)
            self.paint_character(p, oy=SIZE * 0.35 * rise)
            fade = 1.0 if u < 40 else 1 - (u - 40) / 20
            self.paint_egg(p, "egg_bottom", opacity=fade)
            if u < 40:
                s64 = SIZE / 64
                self.paint_egg(p, "egg_top", dx=-u * 1.6 * s64, dy=(-u * 2.6 + 0.09 * u * u) * s64,
                               rot=-u * 9, opacity=1 - u / 40)
            if u < 30:                                   # 閃亮亮的小星星
                p.save()
                p.setOpacity(1 - u / 30)
                p.setPen(QPen(QColor(255, 214, 90), max(1.0, SIZE / 64)))
                for k in range(6):
                    ang = k * math.pi / 3 + 0.4
                    r = SIZE * (0.18 + u * 0.012)
                    cx = SIZE / 2 + math.cos(ang) * r
                    cy = SIZE * 0.55 + math.sin(ang) * r * 0.7
                    a = SIZE * 0.04
                    p.drawLine(QPointF(cx - a, cy), QPointF(cx + a, cy))
                    p.drawLine(QPointF(cx, cy - a), QPointF(cx, cy + a))
                p.restore()

    def paint_character(self, p, oy=0.0, opacity=1.0):
        frames, st = self.pick_frames()
        if not frames:
            draw_fallback(p, self.frame)
            return
        p.save()
        p.setOpacity(opacity)
        p.translate(0, oy)
        if self.music_playing() and S["music_dance"] and self.state == "idle":
            p.translate(0, -SIZE / 64 * 1.5 * ((self.frame // 8) % 2))    # 跟著音樂點頭

        act = self.action(st) if st not in STATES else None
        if act:                                         # 專屬動作：照 meta 的速度播，只播一次的停在最後一格
            step = self.state_t // max(1, int(act.get("hold", 6)))
            idx = min(step, len(frames) - 1) if act.get("once") else step % len(frames)
        else:
            idx = (self.frame // 6) % len(frames)
        pm = self.gaze_frame(frames[idx], st, idx)
        if self.direction < 0:
            pm = pm.transformed(QTransform().scale(-1, 1))
        p.drawPixmap((SIZE - pm.width()) // 2, SIZE - pm.height(), pm)

        dy = self.meta.get("dy", {}).get(f"{st}_{idx}", 0)
        p.setRenderHint(QPainter.TextAntialiasing)

        # 項圈上的名字（翻轉之後才畫，所以文字不會左右顛倒）
        key = f"{st}_{idx}"
        tag = self.meta.get("tag_frames", {}).get(key, self.meta.get("tag"))
        collar = char_name(self.character)
        if collar and tag:
            tx, ty, tw, th = tag
            rect = self.sprite_to_screen(pm, tx, ty + dy, tw, th)
            font = QFont()
            font.setFamilies(["Microsoft JhengHei", "Noto Sans CJK TC", "PingFang TC"])
            font.setBold(True)
            size = max(6, int(rect.height() * self.meta.get("tag_font", 0.72)))
            font.setPixelSize(size)
            while size > 6 and QFontMetrics(font).horizontalAdvance(collar) > rect.width() - 2:
                size -= 1
                font.setPixelSize(size)
            p.setFont(font)
            p.setPen(QColor(*self.meta["tag_color"]) if "tag_color" in self.meta else COLLAR_TEXT_COLOR)
            p.drawText(rect, Qt.AlignCenter, collar)

        # 背包裡戴上的配件（跟著每一格動畫的頭、臉、脖子、手的位置）
        anchors = self.meta.get("anchors", {}).get(f"{st}_{idx}")
        if anchors:
            eq = self.worn()
            scale = pm.width() / self.meta.get("size", [64, 64])[0]
            for slot in SLOT_ORDER:
                aid = eq.get(slot)
                if not aid or SLOT_ANCHOR[slot] not in anchors:
                    continue
                it = self.acc_items[aid]
                ipm = it["pm"]
                ax, ay = anchors[SLOT_ANCHOR[slot]]
                px_, py_ = it["pivot"]
                iw = ipm.width() / scale                    # 配件原始寬度（像素圖座標）
                if self.direction < 0:
                    ipm = ipm.transformed(QTransform().scale(-1, 1))
                    ax = self.meta.get("size", [64, 64])[0] - ax
                    px_ = iw - px_
                ox = (SIZE - pm.width()) / 2
                oy = SIZE - pm.height()
                rot = self.meta.get("rot", {}).get(key)
                if rot:                                     # 躺著的動作：配件跟著轉（往左走時圖翻過來，所以反方向轉）
                    p.save()
                    p.translate(ox + ax * scale, oy + ay * scale)
                    p.rotate(-rot * (1 if self.direction > 0 else -1))
                    p.drawPixmap(QPointF(-px_ * scale, -py_ * scale), ipm)
                    p.restore()
                    continue
                x = ox + (ax - px_) * scale
                if slot == "hand":
                    x = self.clamp_hand_x(aid, x, self.direction < 0)
                p.drawPixmap(QPointF(x, oy + (ay - py_) * scale), ipm)

        if self.busy and self.state not in ("drag", "fall", "sleep") and anchors:   # 電腦很忙 → 冒汗
            hx, hy = anchors.get("head", [32, 9])
            bob = (self.frame // 8) % 3
            r = self.sprite_to_screen(pm, hx + 12, hy + 2 + bob, 4, 6)
            drop = QPainterPath()
            drop.moveTo(r.center().x(), r.top())
            drop.quadTo(r.right() + r.width() * 0.2, r.bottom() - r.height() * 0.2, r.center().x(), r.bottom())
            drop.quadTo(r.left() - r.width() * 0.2, r.bottom() - r.height() * 0.2, r.center().x(), r.top())
            p.setPen(QPen(QColor(70, 110, 160), max(1.0, SIZE / 96)))
            p.setBrush(QColor(160, 215, 250))
            p.drawPath(drop)

        zzz = self.meta.get("zzz") if self.state == "sleep" else (act or {}).get("zzz")   # 睡午覺的動作也會飄 z
        if zzz and (self.state == "sleep" or act):
            pt = self.sprite_to_screen(pm, zzz[0], zzz[1] + dy)
            p.setPen(QColor(90, 110, 220))
            for i, fs in enumerate((12, 15, 18)):
                phase = (self.frame * 0.6 + i * 18) % 54
                font = QFont("Arial", 1, QFont.Bold)
                font.setPixelSize(fs)
                p.setFont(font)
                p.drawText(QPointF(pt.x() + i * 8 * (1 if self.direction > 0 else -1),
                                   pt.y() - phase * 0.4), "z")
        p.restore()

    # ---------- 滑鼠互動 ----------
    def mousePressEvent(self, e):
        if self.hatch:
            return
        if e.button() == Qt.LeftButton:
            gp = e.globalPosition().toPoint()
            self.press_pos = gp
            self.drag_offset = gp - self.pos()
            self.idle_time = 0

    def mouseMoveEvent(self, e):
        if not (e.buttons() & Qt.LeftButton):
            self.handle_rub(e.position().x(), e.position().y())
            return
        if self.drag_offset is None:
            return
        gp = e.globalPosition().toPoint()
        if self.state != "drag" and (gp - self.press_pos).manhattanLength() > 5:
            self.state = "drag"
            self.dismount()                                     # 被抓起來：從坐騎上下來
        if self.state == "drag":
            self.move(gp - self.drag_offset)

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or self.drag_offset is None:
            return
        self.drag_offset = None
        if self.state == "drag":
            self.vy = 0
            self.glide_ok = (self.ground_y() - self.y()) > SIZE * 1.2   # 夠高才撐滑翔翼
            self.set_state("fall")
        else:
            self.set_state("happy", 1.5)

    def contextMenuEvent(self, e):
        self.idle_time = 0
        menu = build_menu(self, QApplication.instance().property("updater"))
        menu.exec(e.globalPos())


# ======================= 選單 =======================
def add_adventure_menu(menu, pet):
    """右鍵 → 冒險：愛心、料理鍋、今日試煉、徽章、時光倒流、光芽"""
    am = menu.addMenu("冒險（愛心・料理・試煉）")
    a = pet.adv
    now = time.time()
    if S["hearts_enabled"]:
        info = QAction(f"愛心 {hearts_text(a)}　體力 {a['stamina']} 段", am)
        info.setEnabled(False)
        am.addAction(info)
    lv, cur, need = adv_level(a.get("xp", 0))                    # v1.50 冒險者等級
    lvl = QAction(f"冒險者等級 Lv.{lv}「{adv_title(lv)}」（經驗 {cur} / {need}）", am)
    lvl.triggered.connect(lambda: show_dialog(AdvLevelDialog(pet)))
    am.addAction(lvl)
    buffs = [f"{BUFFS[k]}（剩 {int((t - now) // 60) + 1} 分）" for k, t in a["buffs"].items() if t > now and k in BUFFS]
    if buffs:
        b = QAction("料理效果：" + "、".join(buffs), am)
        b.setEnabled(False)
        am.addAction(b)
    am.addSeparator()
    n_ing = sum(a["bag"].values())
    n_dish = sum(len(v) for v in a["dishes"].values())
    ck = QAction(f"料理鍋（食材 {n_ing} 個、料理 {n_dish} 份）", am)
    ck.triggered.connect(lambda: show_dialog(CookDialog(pet)))
    am.addAction(ck)
    n_star = sum(dish_stars(v) for k, v in a.get("dish_made", {}).items() if k not in FAILED_DISHES)
    dsr = QAction(f"料理星等（煮 {DISH_STAR_EVERY} 次升一星・目前 {n_star} 顆星）", am)
    dsr.triggered.connect(lambda: show_dialog(DishStarDialog(pet)))
    am.addAction(dsr)
    done = pet.trial_done_today()
    tr = QAction("今日試煉（已完成，明天再來）" if done else "今日試煉（3 題日語，拿試煉徽章）", am)
    tr.setEnabled(not done)
    tr.triggered.connect(pet.open_trial)
    am.addAction(tr)
    ready = int(a["badges"]) >= BADGES_PER_UPGRADE
    bd = QAction(f"試煉徽章 {a['badges']} / {BADGES_PER_UPGRADE}" + ("（可以換能力！）" if ready else ""), am)
    bd.setEnabled(ready)
    bd.triggered.connect(lambda: show_dialog(UpgradeDialog(pet)))
    am.addAction(bd)
    rw = QAction("時光倒流（倒轉回 5 秒前的位置）", am)
    rw.setEnabled(len(pet.trail) >= FPS // 2)
    rw.triggered.connect(pet.start_rewind)
    am.addAction(rw)
    title = seed_title(int(a["seeds"]))
    sd = QAction(f"迷路的光芽 {a['seeds']} 顆" + (f"（稱號：{title}）" if title else ""), am)
    sd.setEnabled(False)
    am.addAction(sd)
    # v1.40：明信片冊、營火說故事、猜拳
    am.addSeparator()
    n_pc = len(load_json(STATE_FILE, {}).get("postcards", []))
    pc = QAction(f"明信片冊（{n_pc} 張）", am)
    pc.triggered.connect(lambda: show_dialog(PostcardDialog(pet)))
    am.addAction(pc)
    sty = QAction("營火說故事" if pet.can_tell_story() else "營火說故事（晚上 6 點以後）", am)
    sty.setEnabled(pet.can_tell_story())
    sty.triggered.connect(lambda: pet.tell_story())
    am.addAction(sty)
    sb = QAction(f"營火故事書（{len(stories())} 篇）", am)
    sb.triggered.connect(lambda: show_dialog(StoryBookDialog(pet)))
    am.addAction(sb)
    rp = QAction("猜拳（贏了得晶石）", am)
    rp.triggered.connect(lambda: show_dialog(RpsDialog(pet)))
    am.addAction(rp)
    # 冒險第三彈
    am.addSeparator()
    cx = QAction(f"冒險圖鑑（已收集 {pet.codex_count()} 種）", am)
    cx.triggered.connect(lambda: show_dialog(CodexDialog(pet)))
    am.addAction(cx)
    cr = QAction(f"合成台（兩個配件黏成新配件，{CRAFT_PRICE} 晶石）", am)
    cr.triggered.connect(lambda: show_dialog(CraftDialog(pet)))
    am.addAction(cr)
    if S["map_enabled"]:
        mp = QAction(f"桌面地圖（今天點亮 {len(pet.today_zones())} / {MAP_COLS * MAP_ROWS}）", am)
        mp.triggered.connect(lambda: show_dialog(MapDialog(pet)))
        am.addAction(mp)
    n_cp = sum(1 for x in compass_visits() if x[4] > 0)
    cp = QAction(f"今日小地圖（指南針・今天去過 {n_cp} 個地方）", am)
    cp.triggered.connect(lambda: show_dialog(CompassDialog(pet)))
    am.addAction(cp)
    if S["fishing_enabled"]:
        fs = QAction("收起小水池" if pet.pond is not None else "去釣魚（叫出小水池）", am)
        fs.triggered.connect(pet.toggle_pond)
        am.addAction(fs)
    hm = am.addMenu("吹角笛" if pet.horn_on() else "吹角笛（要先戴上旅人角笛）")
    hm.setEnabled(pet.horn_on())
    for kind, (name, notes) in TUNES.items():
        act = QAction(f"{name}（{len(notes)} 個音）", hm)
        act.triggered.connect(lambda _=False, k=kind: pet.play_tune(k))
        hm.addAction(act)
    if S["minigames_enabled"]:
        gid, gname, _how, unit = pet.game_info()
        best = int(a.get("games", {}).get(gid, 0))
        gm = QAction(f"小遊戲：{gname}" + (f"（最高 {best} 分）" if best else f"（{GAME_SECONDS} 秒）"), am)
        gm.setEnabled(pet.can_play() and not pet.focusing())
        gm.triggered.connect(pet.start_game)
        am.addAction(gm)
    if S["achievements_enabled"]:
        n_ach = len([x for x in ACHIEVEMENTS if x[0] in a.get("achv", {})])
        ac = QAction(f"成就徽章（{n_ach} / {len(ACHIEVEMENTS)}）", am)
        ac.triggered.connect(lambda: show_dialog(AchvDialog(pet)))
        am.addAction(ac)
    if S["weekly_chest"]:
        ky = QAction(f"小鑰匙 {a.get('keys', 0)} / {KEYS_FOR_CHEST}（集滿在週日打開大寶箱）", am)
        ky.setEnabled(False)
        am.addAction(ky)
    if S["fortune_enabled"]:
        read = a.get("fortune_day") == datetime.date.today().isoformat()
        ft = QAction("算命石（再聽一次今天的提示）" if read else "算命石（早上會出現在桌面邊邊）", am)
        ft.setEnabled(read)
        ft.triggered.connect(pet.read_fortune)
        am.addAction(ft)
    if pet.weather_on() and pet.sky in SKY_NAMES:
        wx = QAction(f"天氣：{SKY_NAMES[pet.sky]}", am)
        wx.setEnabled(False)
        am.addAction(wx)
    return am


def build_menu(pet: Pet, updater=None, parent=None):
    menu = QMenu(parent)
    for text, func in (("跳一下", lambda: pet.set_state("happy", 1.5)),
                       ("追滑鼠", lambda: pet.set_state("chase", 8)),
                       ("轉圈圈" if pet.meta.get("sleep_is_spin") else "去睡覺",
                        lambda: pet.set_state("sleep", 4) if pet.meta.get("sleep_is_spin") else pet.set_state("sleep"))):
        act = QAction(text, menu)
        act.triggered.connect(func)
        menu.addAction(act)
    acts = pet.actions()
    for title, group in ((f"{char_name(pet.character)}的招牌動作", [a for a in acts if not a.get("daily")]),
                         ("日常小動作（坐椅子、睡午覺…）", [a for a in acts if a.get("daily")])):
        if not group:
            continue
        act_menu = menu.addMenu(title)
        for a in group:
            qa = QAction(a.get("label", a["id"]), act_menu)
            qa.triggered.connect(lambda _=False, aid=a["id"]: pet.do_action(aid))
            act_menu.addAction(qa)
    menu.addSeparator()

    if S["water_enabled"]:
        water = QAction(f"我喝了一杯水（今天 {pet.water_today()}/{int(S['water_goal'])} 杯）", menu)
        water.triggered.connect(pet.drink)
        menu.addAction(water)
    if S["feed_enabled"]:
        snack = FEED_SNACKS.get(pet.character, FEED_SNACKS["gecko"])[1]
        left = pet.feeds_left()
        fd = QAction(f"餵{snack}（今天還可以 {left} 次）" if left else f"餵{snack}（今天的點心吃完了）", menu)
        fd.setEnabled(left > 0 and not pet.hatch)
        fd.triggered.connect(pet.feed)
        menu.addAction(fd)
    if S["mood_enabled"]:
        cur = pet.mood()
        md = QAction(f"心情：{mood_label(cur['mood'])}（{int(cur['mood'])}）・飽足度 {int(cur['full'])}%", menu)
        md.setEnabled(False)
        menu.addAction(md)
    if S["spotify_enabled"]:
        mu = menu.addMenu("音樂（Spotify）")
        m = pet.music
        now = (f"正在播：{m['title']} — {m['artist']}" if m and m.get("playing") else
               "Spotify 暫停中" if m else "沒有偵測到 Spotify 電腦版")
        info = QAction(now, mu)
        info.setEnabled(False)
        mu.addAction(info)
        mu.addSeparator()
        for label, key in (("播放／暫停", "playpause"), ("下一首", "next"), ("上一首", "prev")):
            qa = QAction(label, mu)
            qa.triggered.connect(lambda _=False, k=key: pet.music_control(k))
            mu.addAction(qa)
        mu.addSeparator()
        op = QAction("打開 Spotify", mu)
        op.triggered.connect(lambda: open_target("spotify:"))
        mu.addAction(op)
        if spotify_uri(S["spotify_focus_playlist"]):
            fp = QAction("播放專注歌單" if pet.spotify.is_linked() else "打開專注歌單", mu)
            fp.triggered.connect(lambda: pet.open_focus_playlist())
        else:
            fp = QAction("設定專注歌單（貼到設定檔的 spotify_focus_playlist）", mu)
            fp.triggered.connect(lambda: os.startfile(str(SETTINGS_FILE)) if hasattr(os, "startfile") else None)
        mu.addAction(fp)
        mu.addSeparator()
        if pet.spotify.is_linked():
            for label, func in (("♥ 收藏這首歌", pet.like_current_song), ("把這首加進專注歌單", pet.add_to_focus_playlist),
                                ("音樂報告（最近常聽）", pet.show_music_report)):
                qa = QAction(label, mu)
                qa.triggered.connect(func)
                mu.addAction(qa)
            un = QAction("取消連結 Spotify 帳號", mu)
            un.triggered.connect(pet.unlink_spotify)
            mu.addAction(un)
        else:
            ln = QAction("連結 Spotify 帳號（Premium）…", mu)
            ln.triggered.connect(pet.open_link_dialog)
            mu.addAction(ln)
        mu.addSeparator()
        sl = mu.addMenu(f"睡前音樂計時（還有 {pet.sleep_left()} 分鐘）" if pet.sleep_end else "睡前音樂計時")
        for mins in SLEEP_TIMER_CHOICES:
            qa = QAction(f"{mins} 分鐘後關音樂、說晚安", sl)
            qa.triggered.connect(lambda _=False, m=mins: pet.start_sleep_timer(m))
            sl.addAction(qa)
        if pet.sleep_end:
            qa = QAction("取消計時", sl)
            qa.triggered.connect(lambda: pet.start_sleep_timer(0))
            sl.addAction(qa)
        em = float(S["ear_minutes"])
        ear = QAction(f"耳朵休息提醒（連續聽 {em if em > 0 else 60:g} 分鐘）", mu, checkable=True)
        ear.setChecked(em > 0)
        ear.triggered.connect(lambda on: save_setting("ear_minutes", 60 if on else 0))
        mu.addAction(ear)
        mu.addSeparator()
        for key, label in (("spotify_announce", "換歌時說出歌名"), ("music_dance", "跟著音樂搖擺、飄音符、做專屬的聽歌動作"),
                           ("spotify_focus_open", "開始專注時打開專注歌單"),
                           ("spotify_pause_on_break", "專注完要休息時暫停音樂")):
            tg = QAction(label, mu, checkable=True)
            tg.setChecked(bool(S[key]))
            tg.triggered.connect(lambda on, k=key: save_setting(k, bool(on)))
            mu.addAction(tg)
    yt = menu.addMenu("YouTube")
    linked = pet.ytapi.is_linked()
    if pet.yt_recent:
        head = QAction("📺 最近的新影片" + ("" if linked else "（點一下打開）"), yt)
        head.setEnabled(False)
        yt.addAction(head)
        for v in pet.yt_recent[:8]:
            title = v["title"] if len(v["title"]) <= 28 else v["title"][:27] + "…"
            label = f"{v['author']}：{title}"
            if linked:                                       # 連結帳號後：打開／按讚／存起來
                vm = yt.addMenu(label)
                for t_, f_ in (("打開", lambda _=False, vid=v["id"]: open_target(YT_WATCH.format(vid))),
                               ("👍 按讚", lambda _=False, vid=v["id"]: pet.yt_like(vid)),
                               (f"💾 存進「{YT_SAVE_TITLE}」", lambda _=False, vid=v["id"]: pet.yt_save(vid))):
                    qa = QAction(t_, vm)
                    qa.triggered.connect(f_)
                    vm.addAction(qa)
            else:
                qa = QAction(label, yt)
                qa.triggered.connect(lambda _=False, vid=v["id"]: open_target(YT_WATCH.format(vid)))
                yt.addAction(qa)
        yt.addSeparator()
    n_ch = len(pet.yt_all_channels())
    chans = QAction(f"追蹤的頻道（{n_ch} 個" + ("，含全部訂閱" if linked and S["youtube_use_subscriptions"] else "")
                    + "）…", yt)
    chans.triggered.connect(lambda: show_dialog(YouTubeChannelsDialog(pet)))
    yt.addAction(chans)
    n_only = len(S.get("youtube_notify_only") or [])
    nt = QAction("新影片通知設定（" + (f"只通知 {n_only} 個頻道" if n_only else "全部頻道")
                 + ("・有安靜時段" if S.get("youtube_quiet") else "") + "）…", yt)
    nt.triggered.connect(lambda: show_dialog(YouTubeNotifyDialog(pet)))
    yt.addAction(nt)
    wk = QAction(f"這週的新影片（{len(week_videos(pet.yt_week))} 部）…", yt)
    wk.triggered.connect(lambda: show_dialog(YouTubeWeekDialog(pet)))
    yt.addAction(wk)
    yt.addSeparator()
    for label, key in (("播放／暫停", "playpause"), ("下一部", "next"), ("上一部", "prev")):
        qa = QAction(label, yt)
        qa.triggered.connect(lambda _=False, k=key: media_key(k) or pet.speak("這個功能要在 Windows 上才能用", 4))
        yt.addAction(qa)
    yt.addSeparator()
    for label, func in (("打開 YouTube", lambda: open_target("https://www.youtube.com/")),
                        ("打開 YouTube Music", lambda: open_target("https://music.youtube.com/")),
                        ("搜尋 YouTube…", lambda: show_dialog(YouTubeSearchDialog(pet))),
                        ("搜尋 YouTube Music…", lambda: show_dialog(YouTubeSearchDialog(pet, music=True)))):
        qa = QAction(label, yt)
        qa.triggered.connect(func)
        yt.addAction(qa)
    if str(S.get("youtube_focus_url") or "").startswith("http"):
        fy = QAction("打開讀書歌單", yt)
        fy.triggered.connect(lambda: open_target(S["youtube_focus_url"]))
    else:
        fy = QAction("設定讀書歌單（貼到設定檔的 youtube_focus_url）", yt)
        fy.triggered.connect(lambda: os.startfile(str(SETTINGS_FILE)) if hasattr(os, "startfile") else None)
    yt.addAction(fy)
    yt.addSeparator()
    if linked:
        for label, func in (("從我的播放清單選讀書歌單…", pet.yt_pick_playlist),
                            ("我的頻道數據", pet.yt_channel_stats),
                            ("重新同步訂閱", pet.sync_yt_subs)):
            qa = QAction(label, yt)
            qa.triggered.connect(func)
            yt.addAction(qa)
        un = QAction("取消連結 YouTube 帳號", yt)
        un.triggered.connect(pet.unlink_youtube)
        yt.addAction(un)
    else:
        ln = QAction("連結 YouTube 帳號…", yt)
        ln.triggered.connect(lambda: show_dialog(YouTubeLinkDialog(pet)))
        yt.addAction(ln)
    yt.addSeparator()
    for key, label in (("youtube_enabled", "新影片通知"), ("youtube_use_subscriptions", "用我的全部訂閱來通知"),
                       ("hide_on_fullscreen", "全螢幕時自動躲起來")):
        if key == "youtube_use_subscriptions" and not linked:
            continue
        tg = QAction(label, yt, checkable=True)
        tg.setChecked(bool(S[key]))
        tg.triggered.connect(lambda on, k=key: save_setting(k, bool(on)))
        yt.addAction(tg)
    shortcuts = [sc for sc in S.get("shortcuts") or [] if isinstance(sc, (list, tuple)) and len(sc) >= 2]
    sc_menu = menu.addMenu("快速開啟")
    for name, target in ((str(sc[0]), sc[1]) for sc in shortcuts):
        qa = QAction(name, sc_menu)
        qa.triggered.connect(lambda _=False, n=name, t=target: pet.launch(n, t))
        sc_menu.addAction(qa)
    if shortcuts:
        sc_menu.addSeparator()
    edit_sc = QAction("新增／修改捷徑（設定檔的 shortcuts）", sc_menu)
    edit_sc.triggered.connect(lambda: os.startfile(str(SETTINGS_FILE)) if hasattr(os, "startfile") else None)
    sc_menu.addAction(edit_sc)

    acc_menu = menu.addMenu("耳機配件")
    group = QActionGroup(acc_menu)
    for mode in ("auto", "overear", "wired", "base"):
        label = ACCESSORY_NAMES[mode]
        if mode == "auto":
            label += f"（目前：{ACCESSORY_NAMES[classify_device(pet.device_name)]}）"
        act = QAction(label, acc_menu, checkable=True)
        act.setChecked(pet.acc_mode == mode)
        act.triggered.connect(lambda _=False, m=mode: pet.set_acc_mode(m))
        group.addAction(act)
        acc_menu.addAction(act)
    acc_menu.addSeparator()
    info = QAction(f"音訊裝置：{pet.device_name or '(偵測不到)'}", acc_menu)
    info.setEnabled(False)
    acc_menu.addAction(info)

    if S["quests_enabled"]:
        st_q = load_json(STATE_FILE, {}).get("quests", {})
        left = len([x for x in st_q.get("ids", []) if x not in st_q.get("done", [])]) \
            if st_q.get("date") == datetime.date.today().isoformat() else 3
        ql = QAction(f"冒險日誌（晶石 {gems()}，今天還有 {left} 個任務）", menu)
        ql.triggered.connect(lambda: show_dialog(QuestDialog(pet)))
        menu.addAction(ql)
    if adventure():
        add_adventure_menu(menu, pet)
    if S["mounts_enabled"]:
        add_mount_menu(menu, pet)
    lv_, full_, _ = bond_info(pet.affection())
    aff = QAction(f"羈絆 Lv.{lv_} " + "♥" * full_ + "♡" * (BOND_HEARTS - full_)
                  + f"（親密度 {pet.affection()}，在頭上來回摸摸可以增加）", menu)
    aff.setEnabled(False)
    menu.addAction(aff)
    ph_menu = menu.addMenu("拍一張照片（存成 PNG）")             # v1.54 拍照模式：只畫寵物自己，不截螢幕
    for k, name in PHOTO_BGS.items():
        qa = QAction(f"背景：{name}", ph_menu)
        qa.setEnabled(pet.hatch is None)
        qa.triggered.connect(lambda _=False, bg=k: pet.pet_photo(bg=bg))
        ph_menu.addAction(qa)
    ch_menu = menu.addMenu("切換角色")
    cg = QActionGroup(ch_menu)
    for c in CHARACTERS:
        if c not in pet.chars:
            continue
        act = QAction(char_name(c), ch_menu, checkable=True)
        act.setChecked(pet.character == c)
        act.setEnabled(pet.hatch is None)
        act.triggered.connect(lambda _=False, cc=c: pet.switch_character(cc))
        cg.addAction(act)
        ch_menu.addAction(act)
    ch_menu.addSeparator()
    tr_menu = ch_menu.addMenu("換場動畫")
    tg = QActionGroup(tr_menu)
    for key, label in [("random", "隨機（每次不一樣）")] + [(k, v["name"]) for k, v in TRANSITIONS.items()]:
        a = QAction(label, tr_menu, checkable=True)
        a.setChecked(S.get("transition_mode", "random") == key)
        a.triggered.connect(lambda _=False, k=key: save_setting("transition_mode", k))
        tg.addAction(a)
        tr_menu.addAction(a)

    fmenu = menu.addMenu("專注模式（番茄鐘）")
    for mins in (S["focus_minutes"], S["focus_long_minutes"]):
        a = QAction(f"開始專注 {round(float(mins))} 分鐘", fmenu)
        a.triggered.connect(lambda _=False, m=mins: pet.start_focus(m))
        fmenu.addAction(a)
    stop = QAction("停止專注", fmenu)
    stop.setEnabled(pet.focus is not None)
    stop.triggered.connect(pet.stop_focus)
    fmenu.addAction(stop)
    fmenu.addSeparator()
    watch = QAction("偵測分心網站／程式", fmenu, checkable=True)
    watch.setChecked(bool(S["focus_watch_apps"]))
    watch.triggered.connect(lambda on: save_setting("focus_watch_apps", bool(on)))
    fmenu.addAction(watch)
    fmenu.addSeparator()
    fs = focus_stats()
    info = QAction(f"今天完成 {fs['rounds']} 輪，共 {fs['minutes']} 分鐘", fmenu)
    info.setEnabled(False)
    fmenu.addAction(info)
    info2 = QAction(f"今天離開座位 {fs.get('away', 0)} 次、分心 {fs.get('distract', 0)} 次", fmenu)
    info2.setEnabled(False)
    fmenu.addAction(info2)
    add_life_menu(menu, pet)
    if S["diary_enabled"]:
        dia = QAction("寵物日記（這週的長條圖）", menu)
        dia.triggered.connect(lambda: show_dialog(DiaryDialog(pet)))
        menu.addAction(dia)
    if S["notes_enabled"]:
        n_notes = len(pending_notes())
        nt = QAction("寫一張便條" + (f"（還有 {n_notes} 張等著）" if n_notes else "（到時間拿給你）"), menu)
        nt.triggered.connect(lambda: show_dialog(NoteDialog(pet)))
        menu.addAction(nt)

    bag = QAction("背包（換配件）", menu)
    bag.triggered.connect(lambda: open_backpack(pet))
    menu.addAction(bag)

    jp_menu = menu.addMenu("日語單字")
    a1 = QAction("今天的單字", jp_menu)
    a1.triggered.connect(lambda: show_dialog(DailyWordsDialog(pet, words_for_day())))
    a2 = QAction("本週複習＋考卷", jp_menu)
    a2.triggered.connect(lambda: pet.show_week_review())
    jp_menu.addAction(a1)
    jp_menu.addAction(a2)
    rw = pet.pick_review_word()
    a3 = QAction("單字小抽考（現在考我一個）", jp_menu)
    a3.setEnabled(rw is not None)
    a3.triggered.connect(lambda: show_dialog(FlashCardDialog(pet, rw)) if rw else None)
    jp_menu.addAction(a3)
    a4 = QAction(f"考卷成績（{len(quiz_scores())} 次）", jp_menu)
    a4.triggered.connect(lambda: show_dialog(ScoreDialog(pet)))
    jp_menu.addAction(a4)
    nw = len(wrong_words())
    a5 = QAction(f"錯題本（{nw} 個單字）", jp_menu)
    a5.triggered.connect(lambda: show_dialog(WrongBookDialog(pet)))
    jp_menu.addAction(a5)
    jp_menu.addSeparator()
    for key, label in (("jp_voice", "「念給我聽」按鈕（Windows 日文語音）"), ("word_note", "每天下午的單字小抽考便條")):
        tg = QAction(label, jp_menu, checkable=True)
        tg.setChecked(bool(S[key]))
        tg.triggered.connect(lambda on, k=key: save_setting(k, bool(on)))
        jp_menu.addAction(tg)
    bank = jlpt_words()
    k = max(0, jlpt_day_index()) * 3
    if bank:
        lvl = bank[min(k, len(bank) - 1)].get("level", "")
        info = QAction(f"目前進度：{lvl}，第 {min(k + 3, len(bank))} 個單字", jp_menu)
        info.setEnabled(False)
        jp_menu.addAction(info)

    out_menu = menu.addMenu("衣服")
    og = QActionGroup(out_menu)
    for mode in ("auto", "short", "long", "none"):
        label = OUTFIT_NAMES[mode]
        if mode == "auto":
            t = f"{pet.temperature:.1f}°C" if pet.temperature is not None else "還沒取得氣溫"
            label += f"（{S['weather_city']} {t}）"
        act = QAction(label, out_menu, checkable=True)
        act.setChecked(pet.outfit_mode == mode)
        act.triggered.connect(lambda _=False, m=mode: pet.set_outfit_mode(m))
        og.addAction(act)
        out_menu.addAction(act)
    out_menu.addSeparator()
    head = QAction("冒險裝備（套裝效果）", out_menu)
    head.setEnabled(False)
    out_menu.addAction(head)
    for mode, bonus in ADVENTURE_OUTFITS.items():
        act = QAction(f"{OUTFIT_NAMES[mode]}：{bonus}", out_menu, checkable=True)
        act.setChecked(pet.outfit_mode == mode)
        act.triggered.connect(lambda _=False, m=mode: pet.set_outfit_mode(m))
        og.addAction(act)
        out_menu.addAction(act)

    cached = load_json(STATE_FILE, {}).get("stock_data")
    if cached:
        again = QAction("再看一次台股收盤", menu)
        again.triggered.connect(lambda: show_dialog(StockDialog(cached, pet_icon_pixmap(pet))))
        menu.addAction(again)
    us_cached = load_json(STATE_FILE, {}).get("us_stock_data")
    if us_cached:
        again_us = QAction("再看一次美股收盤（台積電 ADR、費半）", menu)
        again_us.triggered.connect(lambda: show_dialog(StockDialog(dict(us_cached, market="us"), pet_icon_pixmap(pet))))
        menu.addAction(again_us)
    add_house_menu(menu, pet)
    menu.addSeparator()

    set_menu = menu.addMenu("設定")
    th_menu = set_menu.addMenu("介面風格")
    thg = QActionGroup(th_menu)
    for key, label in (("adventure", "冒險風"), ("classic", "經典（奶油橘）")):
        a = QAction(label, th_menu, checkable=True)
        a.setChecked(S.get("ui_theme", "adventure") == key)
        a.triggered.connect(lambda _=False, k=key: (save_setting("ui_theme", k), pet.bubble.update(), pet.badge.update()))
        thg.addAction(a)
        th_menu.addAction(a)
    fr_menu = set_menu.addMenu("對話框外框（冒險風）")
    frg = QActionGroup(fr_menu)
    for fid in pet.frames():
        a = QAction(BUBBLE_FRAMES[fid][0], fr_menu, checkable=True)
        a.setChecked(S.get("bubble_frame", "ink") == fid)
        a.triggered.connect(lambda _=False, f=fid: pet.set_frame(f))
        frg.addAction(a)
        fr_menu.addAction(a)
    if len(pet.frames()) == 1:
        more = QAction(f"晶石商店可以買更多外框（{FRAME_PRICE} 晶石）", fr_menu)
        more.setEnabled(False)
        fr_menu.addAction(more)
    auto = QAction("開機自動啟動", set_menu, checkable=True)
    auto.setChecked(autostart_enabled())
    auto.triggered.connect(lambda on: set_autostart(on))
    set_menu.addAction(auto)
    for key, label in (("chatter_enabled", "偶爾說說話（對話泡泡）"), ("water_enabled", "喝水提醒"),
                       ("cpu_sense", "電腦忙碌感應（冒汗）"), ("say_inbox", "讓其他程式透過 say.txt 叫我說話"),
                       ("spotify_enabled", "連結 Spotify（偵測正在播的歌）"),
                       ("us_stock_chest", "美股收盤寶箱（台積電 ADR、費半）"),
                       ("glider_enabled", "從高處放開時撐滑翔翼"), ("mounts_enabled", "坐騎（每天最多送 1 隻，可以騎著散步）"),
                       ("quests_enabled", "冒險日誌（每日任務）"),
                       ("hearts_enabled", "愛心與體力（會摔傷、會累）"), ("forage_enabled", "散步時撿食材"),
                       ("seeds_enabled", "桌面上的發光小芽"), ("campfire_enabled", "晚上睡覺時升營火"),
                       ("weather_react", "天氣反應（下雨撐葉子、打雷發抖、大太陽戴帽）"),
                       ("map_enabled", "桌面地圖（走過的地方揭開迷霧）"), ("fishing_enabled", "釣魚小水池"),
                       ("horn_tunes", "戴角笛時吹小曲"), ("weekly_chest", "小鑰匙與每週大寶箱"),
                       ("glider_steer", "滑翔時跟著滑鼠轉方向、落地翻滾"), ("fortune_enabled", "每天早上的算命石"),
                       ("minigames_enabled", "小遊戲（打蛀牙蟲、抓蟋蟀、追紅點）"), ("achievements_enabled", "成就徽章"),
                       ("diary_enabled", "寵物日記（每天的次數、週日總結）"), ("notes_enabled", "便條（到時間拿給你）"),
                       ("holiday_enabled", "節日（聖誕帽、跨年煙火、新年紅包）"), ("net_react", "網路斷線感應"),
                       ("feed_enabled", "餵點心（一天 3 次）"), ("mood_enabled", "心情與飽足度（餓了、無聊會說一聲）"),
                       ("eye_follow", "視線跟著滑鼠"), ("cat_climb", "小咪爬窗簾（走到螢幕邊緣偶爾往上爬）")):
        tg = QAction(label, set_menu, checkable=True)
        tg.setChecked(bool(S[key]))
        tg.triggered.connect(lambda on, k=key: save_setting(k, bool(on)))
        set_menu.addAction(tg)
    ct = QAction("點不到模式（滑鼠穿過寵物；從系統匣圖示關掉）", set_menu, checkable=True)
    ct.setChecked(bool(S["click_through"]))
    ct.triggered.connect(lambda on: pet.set_click_through(on))
    set_menu.addAction(ct)
    if pet.cpu is not None:
        cpu = QAction(f"目前 CPU 使用率 {pet.cpu:.0f}%" + ("（好忙！）" if pet.busy else ""), set_menu)
        cpu.setEnabled(False)
        set_menu.addAction(cpu)
    set_menu.addSeparator()
    if updater is not None:
        chk = QAction("立即檢查更新", set_menu)
        chk.triggered.connect(lambda: updater.check(manual=True))
        set_menu.addAction(chk)
    log = QAction("查看更新紀錄", set_menu)
    log.triggered.connect(lambda: show_full_changelog(pet))
    set_menu.addAction(log)
    opn = QAction("打開設定檔 user_settings.json", set_menu)
    opn.triggered.connect(lambda: os.startfile(str(SETTINGS_FILE)) if hasattr(os, "startfile") else None)
    set_menu.addAction(opn)
    rst = QAction("重新啟動", set_menu)
    rst.triggered.connect(restart_app)
    set_menu.addAction(rst)
    ver = QAction(f"目前版本 v{VERSION}", set_menu)
    ver.setEnabled(False)
    set_menu.addAction(ver)

    menu.addSeparator()
    quit_act = QAction("結束", menu)
    quit_act.triggered.connect(QApplication.quit)
    menu.addAction(quit_act)
    return menu


def add_tray_extras(menu, pet):
    """系統匣選單最上面：點不到模式的開關（寵物點不到的時候只能從這裡關）"""
    first = menu.actions()[0] if menu.actions() else None
    ct = QAction("點不到模式（滑鼠穿過寵物）", menu, checkable=True)
    ct.triggered.connect(lambda on: pet.set_click_through(on))
    menu.insertAction(first, ct)
    if first is not None:
        menu.insertSeparator(first)
    menu.aboutToShow.connect(lambda: ct.setChecked(bool(S["click_through"])))   # 系統匣選單只建一次，打開時更新勾勾
    ct.setChecked(bool(S["click_through"]))
    return ct


def show_dialog(dlg):
    keep_open(dlg)


def open_backpack(pet):
    show_dialog(BackpackDialog(pet))


def pet_icon_pixmap(pet: Pet):
    frames, _ = pet.pick_frames()
    if frames:
        return frames[0]
    pm = QPixmap(SIZE, SIZE)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    draw_fallback(p, 0)
    p.end()
    return pm


def show_full_changelog(pet: Pet):
    changes = LOCAL.get("changes", {})
    vers = sorted(changes.items(), key=lambda x: parse_ver(x[0]), reverse=True)
    keep_open(ChangelogDialog(f"大蛇丸更新紀錄（目前 v{VERSION}）", vers, pet_icon_pixmap(pet)))


# ======================= 主程式 =======================
def log_exception(exc_type, exc, tb):
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    try:
        with open(ERROR_LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("[%Y-%m-%d %H:%M:%S] v") + VERSION + "\n" + text + "\n")
    except OSError:
        pass
    sys.__excepthook__(exc_type, exc, tb)


def file_trouble():
    """設定檔或存檔有問題時要告訴使用者的話；沒問題回傳空字串"""
    out = [f"{n} 格式壞了，先用預設值。原本的內容留在 {broken_copy(n).name}" for n in BROKEN_FILES]
    if BAD_SETTINGS:
        out.append("這些設定填錯了，先用預設值：" + "、".join(BAD_SETTINGS))
    return "\n".join(out)


def main():
    sys.excepthook = log_exception
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # 只允許同時執行一隻
    lock = QLockFile(QDir.tempPath() + "/desktop_pet_orochimaru.lock")
    wait = 8000 if os.environ.get("DESKTOPPET_RESTARTED") == "1" else 300
    if not lock.tryLock(wait):
        print("大蛇丸已經在執行中了")
        return 0

    pet = Pet()
    pet.show()

    tray = QSystemTrayIcon(QIcon(pet_icon_pixmap(pet)), app)
    tray.setToolTip(pet.status_text())
    pet.notify = lambda title, msg: tray.showMessage(title, msg, QIcon(pet_icon_pixmap(pet)), 8000)

    def on_status():
        tray.setToolTip(pet.status_text())
        tray.setIcon(QIcon(pet_icon_pixmap(pet)))
    pet.on_status_changed = on_status
    trouble = file_trouble()
    if trouble:
        QTimer.singleShot(2500, lambda: pet.say("有檔案寫錯了", trouble))

    # 自動更新
    updater = Updater(app)
    app.setProperty("updater", updater)
    updater.updated.connect(lambda v: restart_app())
    updater.status.connect(lambda msg: tray.showMessage("大蛇丸", msg))
    tray_menu = build_menu(pet, updater)
    add_tray_extras(tray_menu, pet)
    tray.setContextMenu(tray_menu)
    if S["click_through"]:
        pet.set_click_through(True, quiet=True)
    tray.activated.connect(lambda r: pet.setVisible(not pet.isVisible())
                           if r == QSystemTrayIcon.DoubleClick else None)
    tray.show()

    if S["auto_update"] and os.environ.get("DESKTOPPET_NO_UPDATE") != "1":
        QTimer.singleShot(5000, updater.check)                       # 開機 5 秒後檢查
        upd_timer = QTimer(app)
        upd_timer.timeout.connect(updater.check)
        upd_timer.start(int(float(S["update_check_hours"]) * 3600 * 1000))

    # 天氣與台股
    fetcher = InfoFetcher(app)
    app.setProperty("fetcher", fetcher)
    fetcher.weather.connect(pet.on_weather)
    fetcher.sky.connect(pet.on_sky)
    fetcher.sun.connect(pet.on_sun)
    fetcher.stocks.connect(pet.on_stocks)
    if os.environ.get("DESKTOPPET_NO_NETWORK") != "1":
        if S["weather_outfit"] or S["weather_react"] or S["sun_react"] or float(S["rain_warn"]) > 0:
            QTimer.singleShot(3000, fetcher.check_weather)
            w_timer = QTimer(app)
            w_timer.timeout.connect(fetcher.check_weather)
            w_timer.start(int(float(S["weather_check_minutes"]) * 60 * 1000))
        if S["stock_chest"]:
            cached = load_json(STATE_FILE, {}).get("stock_data")
            if cached:                                   # 今天的寶箱還沒打開 → 開機就掉下來
                QTimer.singleShot(4000, lambda: pet.on_stocks(cached))
            QTimer.singleShot(8000, fetcher.check_stocks)
            s_timer = QTimer(app)
            s_timer.timeout.connect(fetcher.check_stocks)
            s_timer.start(60 * 1000)
        fetcher.us_stocks.connect(pet.on_us_stocks)
        if S["us_stock_chest"]:
            us_cached = load_json(STATE_FILE, {}).get("us_stock_data")
            if us_cached:                                # 最新的美股寶箱還沒打開 → 開機就掉下來
                QTimer.singleShot(6000, lambda: pet.on_us_stocks(us_cached))
            QTimer.singleShot(10000, fetcher.check_us_stocks)
            us_timer = QTimer(app)
            us_timer.timeout.connect(fetcher.check_us_stocks)
            us_timer.start(5 * 60 * 1000)

    # 寵物買房基金：每分鐘看一次（抓證交所資料、10:00 賣、11:00 買、週末復盤）
    if os.environ.get("DESKTOPPET_NO_NETWORK") != "1":
        QTimer.singleShot(15000, pet.house_worker.check)
        QTimer.singleShot(20000, pet.us_worker.check)              # 美股支線：每天收盤後抓一次股價，美東 10:30 看要不要買賣
        h_timer = QTimer(app)
        h_timer.timeout.connect(pet.house_worker.check)
        h_timer.timeout.connect(pet.us_worker.check)
        h_timer.start(60 * 1000)
        p_timer = QTimer(app)                                    # 手機通知：上次沒傳成功的、每週小報告（沒打開就什麼都不做）
        p_timer.timeout.connect(pet.phone_worker.tick)
        p_timer.start(30 * 1000)

    # 每 30 分鐘的禮物、每天的日語單字
    if os.environ.get("DESKTOPPET_NO_TIMERS") != "1":
        QTimer.singleShot(12000, pet.check_gift)
        g_timer = QTimer(app)
        g_timer.timeout.connect(pet.check_gift)
        g_timer.timeout.connect(pet.check_ride_trip)               # v1.47 騎乘小旅行：每分鐘算一次騎了多久
        g_timer.timeout.connect(pet.check_offwork)                 # v1.50 下班時間感知
        g_timer.timeout.connect(pet.check_ride_finds)              # v1.53 海邊尋寶、紙鶴信差
        g_timer.timeout.connect(pet.check_train_chime)             # v1.54 小火車整點報時
        g_timer.timeout.connect(pet.check_train_stamp)             # v1.55 車站章集點
        g_timer.timeout.connect(pet.check_float_bubble)            # v1.57 泡泡飄過
        g_timer.start(60 * 1000)
        QTimer.singleShot(9000, pet.check_mount_arrival)          # 坐騎送上門：開機後一次，之後每 10 分鐘看一下（一天最多一隻）
        mt_timer = QTimer(app)
        mt_timer.timeout.connect(pet.check_mount_arrival)
        mt_timer.start(10 * 60 * 1000)
        QTimer.singleShot(6000, pet.check_jlpt)
        j_timer = QTimer(app)
        j_timer.timeout.connect(pet.check_jlpt)
        j_timer.start(60 * 1000)
        # 對話泡泡＋喝水提醒（每分鐘看一次）、CPU 忙碌感應（每 3 秒）、say.txt 信箱（每 2 秒）
        c_timer = QTimer(app)
        c_timer.timeout.connect(pet.check_chatter)
        c_timer.start(60 * 1000)
        cpu_timer = QTimer(app)
        cpu_timer.timeout.connect(pet.check_cpu)
        cpu_timer.start(3000)
        say_timer = QTimer(app)
        say_timer.timeout.connect(pet.check_say)
        say_timer.start(2000)
        music_timer = QTimer(app)                     # Spotify 正在播什麼（每 3 秒看一次）
        music_timer.timeout.connect(pet.check_music)
        music_timer.start(3000)
        fs_timer = QTimer(app)                        # 全螢幕時躲起來（每 1.5 秒看一次）
        fs_timer.timeout.connect(pet.check_fullscreen)
        fs_timer.start(1500)
        adv_timer = QTimer(app)                       # 冒險：愛心恢復、撿食材、光芽（每分鐘）
        adv_timer.timeout.connect(pet.adventure_minute)
        adv_timer.start(60 * 1000)
        camp_timer = QTimer(app)                      # 晚上的營火（每 2 秒看一次）
        camp_timer.timeout.connect(pet.check_campfire)
        camp_timer.start(2000)
    if os.environ.get("DESKTOPPET_NO_TIMERS") != "1" and os.environ.get("DESKTOPPET_NO_NETWORK") != "1":
        QTimer.singleShot(12000, pet.sync_yt_subs)    # 連結帳號後同步全部訂閱（每 12 小時）
        sub_timer = QTimer(app)
        sub_timer.timeout.connect(pet.sync_yt_subs)
        sub_timer.start(12 * 3600 * 1000)
        QTimer.singleShot(20000, pet.check_youtube)   # YouTube 新影片（預設每 30 分鐘）
        yt_timer = QTimer(app)
        yt_timer.timeout.connect(pet.check_youtube)
        yt_timer.start(int(max(10.0, float(S["youtube_check_minutes"])) * 60 * 1000))

    # 更新完第一次啟動 → 跳出更新內容
    pend = pending_changes()
    if pend:
        def show_changes():
            dlg = ChangelogDialog(pend[0], pend[1], pet_icon_pixmap(pet))
            dlg.finished.connect(lambda _: mark_seen())
            keep_open(dlg)
            pet.set_state("happy", 2)
        QTimer.singleShot(800, show_changes)

    code = app.exec()
    lock.unlock()
    return code


def cli_say(args):
    """python desktop_pet.py --say "訊息"：讓正在執行的寵物說一句話（寫進 say.txt）"""
    text = " ".join(args).strip()
    if not text:
        print('用法：python desktop_pet.py --say "要說的話"')
        return 1
    SAY_FILE.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--say":
        sys.exit(cli_say(sys.argv[2:]))
    sys.exit(main())
