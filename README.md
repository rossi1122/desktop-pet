# 大蛇丸 & 小咪 & 齒 桌面寵物 🦎🐱🦷

以使用者養的肥尾守宮「大蛇丸」和賓士貓「小咪」為原型的原創像素風桌面寵物，加上使用者自己設計的牙齒角色「齒」（右鍵可切換，會播放孵蛋換場動畫），會在工作列上走來走去、睡覺、被拖曳、跳跳，
還會依照你戴的耳機（耳罩式 / 有線）自動換上橘色耳機。

## 安裝（只需要做一次）
1. 安裝 Python 3（安裝時勾選 **Add python.exe to PATH**）
2. 下載 [`install.bat`](install.bat)，雙擊執行
3. 完成！之後開機會自動啟動

## 自動更新
- 程式開機 5 秒後、以及每 3 小時，會到這個 GitHub 檢查 `version.json`
- 有新版本就自動下載、備份舊版、套用新版、重新啟動
- 更新完會跳出視窗列出更新內容，按「確認」關閉
- 新版本一啟動就出錯時，會自動還原成上一版並跳過該版本

## 個人設定
`C:\DesktopPet\user_settings.json`（右鍵 → 設定 → 打開設定檔）。自動更新不會覆蓋這個檔案。

改壞了也沒關係：格式錯誤時寵物會先用預設值，原本的內容留在 `user_settings.broken.json`，修好以後改回 `user_settings.json` 再重新啟動就可以了。

| 設定 | 說明 |
|---|---|
| `character` | 目前的角色：`gecko`（大蛇丸）/ `cat`（小咪）/ `tooth`（齒） |
| `collar_text` | 大蛇丸項圈上的名字 |
| `cat_name` | 小咪項圈上的名字 |
| `tooth_name` | 齒項圈上的名字 |
| `gift_enabled`、`gift_interval_minutes` | 是否掉禮物、幾分鐘掉一個（預設 30） |
| `jlpt_enabled`、`jlpt_daily_popup` | 日語單字功能、每天是否掉「單字扭蛋」 |
| `jlpt_drop_time` | 單字扭蛋幾點掉下來（預設 `"09:00"`） |
| `mounts_enabled` | 坐騎（預設 `true`）：每天最多送 1 隻坐騎到桌面上，點一下收服就能騎著散步；右鍵 → 坐騎 可以騎上、下來、餵食（親密度越高跑越快）、看坐騎圖鑑；一天騎滿 10 分鐘會帶一個食材回來；親密度滿 10 顆愛心可以使出小技能 |
| `snore_chorus` | 坐騎打呼合唱（預設 `true`）：騎著會打呼的大烏龜停下來時，寵物偶爾也跟著打一個小哈欠（90 秒最多一次）；`false` = 關掉 |
| `beach_finds` | 海邊尋寶（預設 `true`）：騎著水上的坐騎（小帆船、大白鵝）時，螢幕底下偶爾漂來一個小貝殼，點一下得 2 晶石（一天最多 3 個）；`false` = 關掉 |
| `crane_letters` | 紙鶴信差（預設 `true`）：騎著大紙鶴時偶爾飄下一張小紙條，點開是今天的單字或一句小提醒，得 1 晶石（一天最多 2 張）；`false` = 關掉 |
| `countdown_cheer` | 倒數日加油（預設 `true`）：倒數日當天早上撒彩帶、放煙火；有寫開始日的倒數日剩最後 10% 時提醒「最後衝刺」；`false` = 關掉 |
| `train_chime` | 小火車整點報時（預設 `true`）：騎著蒸汽小火車頭時，每個整點煙囪冒一大團蒸汽、說現在幾點（晚上 11 點到早上 8 點不報）；`false` = 關掉 |
| `train_stamps` | 車站章集點（預設 `true`）：每天第一次騎蒸汽小火車頭時蓋一個原創車站章，集滿 7 個送 10 晶石；`false` = 關掉 |
| `new_year_hat` | 新年第一天（預設 `true`）：1 月 1 日第一次見面送一頂原創的新年小紅帽，那天一整天自動戴著（自己脫掉就不會再戴回去）；`false` = 關掉 |
| `jelly_nightlight` | 水母夜燈（預設 `true`）：天黑以後騎發光水母時，牠的光變亮一點、旁邊飄幾顆小光點；`false` = 關掉 |
| `lotus_rain` | 荷葉小舟下雨天（預設 `true`）：下雨時騎荷葉小舟，葉子上的小水珠變多、滾來滾去，還有雨滴打出的小漣漪（只是畫面，要開著天氣）；`false` = 關掉 |
| `lunar_hat` | 過年也戴新年小紅帽（預設 `true`）：農曆除夕到初五，有新年小紅帽的話頭上一起戴著，手上照樣拿紅包；`false` = 過年只拿紅包 |
| `weekend_lazy` | 週末模式（預設 `true`）：週六、週日比較常躺下來、坐著發呆、看書喝茶，比較少走來走去；`false` = 跟平常一樣 |
| `focus_streak` | 專注連續天數（預設 `true`）：連續 2 天以上有完成專注，專注時頭上出現小火焰和天數，每天第一輪完成時說連續第幾天；`false` = 關掉 |
| `float_bubbles` | 泡泡飄過（預設 `true`）：偶爾有一顆大肥皂泡從螢幕下面飄上去，點破得 1 晶石（一天最多 3 顆，專注和全螢幕時不出現）；`false` = 關掉 |
| `rare_bubble` | 稀有泡泡（預設 `true`）：泡泡飄過偶爾是金色的，點破得 3 晶石（一天最多 1 顆）；`false` = 只有普通泡泡 |
| `streak_colors` | 專注火焰變色（預設 `true`）：連續專注 7 天火焰變藍色、30 天變金色（只是畫面）；`false` = 一直是橘色 |
| `lotus_seeds` | 荷葉採蓮子（預設 `true`）：騎荷葉小舟時偶爾漂來一顆蓮蓬，點一下得到食材「蓮子」（一天最多 2 顆，可以煮蓮子湯）；`false` = 關掉 |
| `alpaca_blanket` | 羊駝毛毯暖呼呼（預設 `true`）：15 度以下騎捲毛羊駝，身上多一條小毛毯、不會冷到發抖（要開著天氣功能）；`false` = 關掉 |
| `weekend_morning` | 週末早晨（預設 `true`）：週六、週日第一次見面，寵物做伸展操說「今天不用早起～」；`false` = 關掉 |
| `offwork_hour` | 下班時間感知（預設 `18`）：每天這個時間以後第一次看到你，寵物伸懶腰說「今天辛苦了」，報告今天專注幾輪、喝幾杯水；週五會多說「週末愉快」、頭上放一小段煙火；`0` = 關掉 |
| `postcards_enabled` | 旅行明信片（預設 `true`）：每天傍晚 5 點以後寄一張原創風景明信片，右鍵 → 冒險 → 明信片冊 |
| `three_things_enabled` | 每日三件事（預設 `true`）：早上提醒寫下今天最重要的 3 件事，傍晚 6 點後問你完成了沒 |
| `jp_voice` | 日語單字旁邊的「念給我聽」按鈕（Windows 內建的日文語音，不連網；沒有日文語音要先在 Windows 設定新增「日本語」語音） |
| `word_note` | 單字小抽考：每天下午 2～7 點寵物舉便條考你一個學過的單字（錯題本優先） |
| `focus_minutes`、`focus_long_minutes` | 專注模式的兩種長度（預設 25、50 分鐘） |
| `break_minutes` | 專注完休息幾分鐘（預設 5） |
| `focus_gift` | 專注完是否掉禮物獎勵 |
| `petting_enabled` | 是否開啟摸頭互動（頭上來回摸會冒愛心、增加親密度） |
| `focus_idle_minutes` | 專注時幾分鐘沒動滑鼠鍵盤算「離開座位」並暫停倒數（預設 5，0 = 關閉） |
| `focus_self_review` | 每輪結束是否問「這輪專心嗎？」 |
| `focus_watch_apps`、`focus_distract_words` | 是否偵測分心網站／程式（預設關閉）、要偵測的關鍵字（只比對視窗標題，不記錄） |
| `transition_mode` | 切換角色的換場動畫：`random` 每次隨機 / `egg` 孵蛋 / `smoke` 煙霧變身 / `portal` 傳送門 / `beam` 光束傳送 / `ruins` 遺跡光陣 / `box` 紙箱驚喜 / `bubble` 肥皂泡泡 / `flip` 翻牌 |
| `ui_theme` | 介面風格：`adventure` 冒險風（預設）/ `classic` 原本的奶油橘 |
| `glider_enabled` | 從高處放開時撐滑翔翼 |
| `quests_enabled` | 冒險日誌（每日任務＋晶石） |
| `hearts_enabled`、`heart_regen_minutes` | 愛心與體力（摔落傷害、累倒、滑翔體力圈）、幾分鐘恢復半顆心（預設 5） |
| `cold_temp` | 低於幾度算天冷（預設 15）：冒險風自動穿雪原毛裘，沒穿暖會發抖 |
| `forage_enabled`、`forage_minutes` | 散步時撿食材、大約幾分鐘一個（預設 25） |
| `seeds_enabled`、`seed_minutes` | 桌面上的「迷路的光芽」、大約幾分鐘冒一顆（預設 40，一天最多 6 顆） |
| `campfire_enabled` | 晚上 9 點到早上 5 點睡覺時升營火 |
| `weather_react` | 冒險風的天氣反應：下雨撐芋頭葉、打雷縮起來發抖、大太陽戴探險帽（你自己選了頭飾、或自己脫掉的話，就照你的） |
| `map_enabled` | 桌面地圖（走過的地方揭開迷霧，每天重新起霧） |
| `fishing_enabled`、`fish_per_day` | 釣魚小水池、每天最多釣幾條（預設 10） |
| `horn_tunes`、`horn_volume` | 戴角笛時吹原創小曲、音量 0～1（預設 0.4） |
| `weekly_chest` | 小鑰匙與每週大寶箱（集滿 5 把在週日打開） |
| `glider_steer` | 滑翔時跟著滑鼠方向飄、落地翻滾 |
| `fortune_enabled` | 每天早上的算命石（今天的小提示、幸運色、幸運食材） |
| `bubble_frame` | 冒險風對話框外框：`ink` 深色墨水（預設）/ `parchment` 羊皮紙 / `night` 星夜 / `leaf` 林間葉子 / `ember` 營火餘燼（後四種要在晶石商店買） |
| `minigames_enabled` | 小遊戲：齒打蛀牙蟲、大蛇丸抓蟋蟀、小咪追紅點（右鍵 → 冒險 → 小遊戲，一天最多拿 10 晶石） |
| `eye_follow` | 視線跟著滑鼠：待機、走路時眼睛看向游標，游標停在旁邊會轉身過來看（只看游標位置，不記錄） |
| `time_moves` | 時間感知：早上、晚上比較常做的動作（大蛇丸夜行性：早上打哈欠、晚上精神好） |
| `welcome_back` | 離開電腦幾分鐘就睡覺，回來動一下滑鼠說「歡迎回來」和離開了多久（預設 10，0 = 關閉） |
| `cat_climb` | 小咪爬窗簾：走到螢幕左右邊緣偶爾往上爬一段再跳下來 |
| `feed_enabled` | 餵點心：右鍵 → 餵點心，大蛇丸吃蟋蟀、小咪吃罐罐、齒喝牛奶，一天最多 3 次 |
| `mood_enabled` | 心情與飽足度：摸頭、餵點心、玩小遊戲會變開心；太久沒互動會無聊、肚子餓，寵物偶爾說一聲 |
| `achievements_enabled` | 成就徽章（達成目標拿銅、銀、金徽章和晶石） |
| `eye_minutes` | 護眼 20-20-20：連續用電腦幾分鐘提醒看遠方 20 秒（預設 20，0 = 關閉） |
| `sit_minutes` | 久坐提醒：連續用電腦幾分鐘提醒起來走走（預設 60，0 = 關閉） |
| `countdowns` | 倒數日，例如 `[{"name": "口試", "date": "2027-01-15", "start": "2026-12-24"}]`；`start` 是開始準備的日子，用來畫進度條，可以不寫（右鍵 → 生活提醒 也可以加） |
| `morning_line` | 每天第一次見面說一句鼓勵的話 |
| `sun_react` | 日出日落（Open-Meteo）：大蛇丸天黑後比較有精神，日落時說一聲 |
| `rain_warn` | 帶傘提醒：今天降雨機率（Open-Meteo，同一個天氣網址）到幾 % 以上就提醒帶傘（預設 60，0 = 關閉） |
| `click_through` | 點不到模式：滑鼠穿過寵物、點到後面的東西；要關掉請在系統匣的寵物圖示按右鍵 |
| `diary_enabled` | 寵物日記：每天記下喝水、專注、摸頭、護眼…的「次數」（不記內容），右鍵 → 寵物日記 看這週的長條圖 |
| `diary_weekday` | 每週哪天傍晚（17:00 後）說這週的日記總結（0=週一 … 6=週日，預設週日） |
| `notes_enabled` | 便條：右鍵 → 寫一張便條，10 分鐘後／指定時間寵物拿給你（人不在電腦前就等你回來） |
| `holiday_enabled` | 節日：聖誕週（12/20～12/26）戴聖誕帽、下小雪，聖誕節送 20 晶石；跨年倒數、午夜放煙火；農曆新年除夕到初五每天一個紅包 |
| `battery_warn` | 筆電沒插電、電量低於幾 % 時提醒插電（預設 20，10% 再提醒一次；0 = 關閉；桌機不會有反應） |
| `net_react` | 網路斷線感應：Windows 說沒有網路時頭上冒「？」，恢復時開心一下（不會連任何網站） |
| `ear_minutes` | 耳朵休息提醒：連續聽 Spotify 幾分鐘提醒休息一下、音量轉小（預設 60，0 = 關閉）；睡前音樂計時在 右鍵 → 音樂 → 睡前音樂計時 |
| `stock_drop_time` | 台股寶箱幾點掉下來（預設 `"13:40"`，收盤後 10 分鐘） |
| `jlpt_quiz_weekday` | 每週哪天出複習和考卷（0=週一 … 6=週日，預設週日） |
| `jlpt_quiz_questions` | 考卷題數（預設 10） |
| `size` | 大小（像素），建議 128 / 192 / 256 |
| `accessory_mode` | `auto` 自動偵測 / `overear` / `wired` / `base` |
| `device_rules` | 自訂耳機判斷，例如 `[["WH-1000XM5", "overear"], ["Realtek", "wired"]]` |
| `auto_update` | `true` / `false` 是否自動更新 |
| `update_check_hours` | 幾小時檢查一次更新 |
| `outfit_mode` | `auto` 依溫度 / `short` 短袖 / `long` 長袖 / `none` 不穿 / 冒險裝備 `cloak` 旅人斗篷、`ranger` 遊俠皮甲、`dune` 沙丘頭巾裝、`night` 夜行斗篷、`snow` 雪原毛裘 |
| `weather_city`、`latitude`、`longitude` | 查氣溫的地點（預設台南） |
| `temp_threshold` | 大於等於這個溫度穿短袖，低於穿長袖（預設 20） |
| `stock_chest` | `true` / `false` 是否顯示台股收盤寶箱 |
| `stocks` | 寶箱裡要顯示的股票，例如 `[["0050", "元大台灣50"], ["2330", "台積電"]]` |
| `us_stock_chest` | `true` / `false` 是否顯示美股收盤寶箱 |
| `us_stocks` | 美股寶箱要看的代號（Yahoo Finance 代號，指數前面加 ^），預設 `[["TSM", "台積電 ADR"], ["^SOX", "費城半導體指數"]]` |
| `us_stock_drop_time` | 美股收盤後早上幾點掉寶箱（預設 `"07:30"`） |
| `us_adr_premium` | 台積電 ADR 換算台股價格和溢價 |
| `us_big_move_pct` | 美股寶箱任何一個漲跌超過幾 % 寵物就特別反應（預設 3，0 = 關閉） |
| `us_open_hint` | 美股寶箱掉下來時用台積電 ADR 換算說「今天可能開高／開低」（只是換算，不是投資建議） |
| `house_enabled` | `true` / `false` 寵物買房基金（模擬股票交易遊戲：最多同時抱 2 支股票，有空位的交易日 11:00 選股，之後每個交易日 10:00 照賣法決定續抱還是賣；遊戲幣，不是投資建議） |
| `house_fee_discount` | 手續費折扣，預設 `0.6`（元大 6 折：買 4,750 元收 4 元）；`1` = 不打折 |
| `house_fee_min` | 零股手續費最低幾元（預設 `1`） |
| `house_slippage_pct` | 零股價差 %（預設 `0.1`：買的時候多付、賣的時候少拿這麼多） |
| `house_rest_margin` | 現在的賣法過去十年平均每筆賺不到「買賣成本 × 這個數字」就休息（預設 `1`；平均賺得比成本多很多，所以平常不會因為這個休息） |
| `house_strategy` | 什麼時候賣：`auto`（預設，寵物每週比較 7 種賣法、明顯比較好才換；一開始是 `rank30`）、`rank30`（先抱滿 20 天，之後名次掉出前 3 成才賣）、`rank15`（先抱滿 10 天，之後掉出前 15% 就賣）、`check20`（每 20 天檢查一次，還在前 10% 才續抱）、`hold20`／`hold40`／`hold60`（抱滿 20／40／60 天）、`stop15`（前 3 成續抱＋跌 15% 停損）；右鍵 → 寵物買房基金 → 使用的賣法 也可以選。v1.36 以前的 `hold3`、`guard` 等舊名稱會當成 `auto` |
| `house_slots` | 最多同時抱幾支股票：`2`（預設，錢分成兩份，比較不會大賠）、`1`（一次只抱一支）。改了以後手上的不會馬上賣掉。右鍵 → 寵物買房基金 → 台股支線 → 同時抱幾支 也可以改 |
| `house_us_insurance` | 美股保險（預設 `false`）：S&P 500 低於最近 200 天的平均時，先不買新的股票，手上的照原本的賣法。右鍵 → 寵物買房基金 → 台股支線 → 美股保險 可以打開，也看得到用以前的股價模擬的好處和壞處 |
| `us_house_enabled` | `true` / `false` 買房基金的美股支線（預設 `true`）：跟台股分開的另一份錢，從 1,000 美元開始，只買個股（S&P 500 裡過去半年漲最多的公司），不買 ETF；每個美股交易日美東 10:30（台灣夏天 22:30、冬天 23:30）看一次。遊戲幣，不是投資建議 |
| `us_house_slots` | 美股支線最多同時抱幾支：`2`（預設，以前的成績最好）、`1`、`3`，錢平分。改了以後手上的不會馬上賣掉。右鍵 → 寵物買房基金 → 美股支線 → 同時抱幾支 也可以改 |
| `us_house_guard` | 美股支線的大盤保險（預設 `true`）：S&P 500 低於最近 200 天的平均時，先不買新的股票，手上的照原本的賣法。`false` = 照常買。右鍵 → 寵物買房基金 → 美股支線 → 大盤保險 也可以切換 |
| `us_house_fee_pct`、`us_house_fee_usd` | 美股手續費 %（預設 `0.1`）、每一筆另外收幾美元（預設 `3`：元大複委託查到的說法不一樣，先用比較貴的；你的帳戶沒有收就改成 `0`） |
| `phone_notify` | 買房基金買進、賣出時傳通知到 iPhone（預設 `false`；設定方法看「手機通知（iPhone）」） |
| `phone_weekly` | 手機通知打開時，每週六早上多傳一則小報告（預設 `true`） |
| `chatter_enabled`、`chatter_minutes` | 是否偶爾冒對話泡泡、大約幾分鐘說一次（預設 20） |
| `water_enabled`、`water_minutes`、`water_goal` | 喝水提醒、幾分鐘提醒一次（預設 60）、一天目標幾杯（預設 8） |
| `cpu_sense`、`cpu_busy_percent` | 電腦忙碌感應、CPU 超過幾 % 算很忙（預設 85） |
| `shortcuts` | 右鍵「快速開啟」的清單，格式 `[名稱, 網址或程式路徑]`，路徑用 `/` 就好 |
| `say_inbox` | 是否讓其他程式透過 `say.txt` 叫寵物說話 |

## 連結 Spotify（不用登入）
只要電腦上開著 **Spotify 電腦版**（不是網頁版），寵物就會：
- 換歌時在頭上說出歌名，放音樂時跟著點頭、飄音符
- 右鍵 →「音樂（Spotify）」：看正在播什麼、播放／暫停、下一首、上一首
- 開始專注時打開你的專注歌單：在 Spotify 對歌單按「分享 → 複製歌單連結」，貼到設定檔的 `spotify_focus_playlist`

運作方式：只看 Spotify 自己的視窗標題（播放時是「歌手 - 歌名」），不看其他程式、不存檔、不上傳；播放控制是模擬鍵盤上的多媒體鍵，所以如果同時有 YouTube 之類的在播，也可能被控制到。

| 設定 | 說明 |
|---|---|
| `spotify_enabled` | 是否連結 Spotify |
| `spotify_announce` | 換歌時說出歌名 |
| `music_dance` | 放音樂時跟著點頭、飄音符 |
| `spotify_focus_playlist` | 專注歌單的分享連結 |
| `spotify_focus_open` | 開始專注時，音樂沒在播就打開專注歌單 |
| `spotify_pause_on_break` | 專注完要休息時自動暫停音樂（預設關閉） |

### 連結 Spotify 帳號（Premium，進階）
連結之後可以：收藏正在播的歌（點歌名泡泡）、把歌加進專注歌單、開始專注時直接播放專注歌單、手機在播也知道在播什麼、看音樂報告。

1. 右鍵 → 音樂（Spotify）→ **連結 Spotify 帳號（Premium）…**
2. 按「打開開發者後台」，用你的 Spotify 帳號登入 → **Create app**
3. 名稱和說明隨便填；Redirect URI 填 `http://127.0.0.1:8888/callback` 按 Add；勾選 **Web API**；同意條款後 Save
4. 打開 App → Settings → 複製 **Client ID**，貼到視窗裡，按「連結」
5. 瀏覽器打開 Spotify 授權頁，按「同意」就完成了

登入用的是 Spotify 官方的 PKCE 方式（不需要輸入密碼給寵物），登入憑證只存在你電腦的 `spotify_token.json`，不會上傳、更新也不會覆蓋；右鍵可以隨時「取消連結」。音樂報告只在視窗裡顯示，不會存成檔案。

| 設定 | 說明 |
|---|---|
| `spotify_client_id` | 你的 Spotify App 的 Client ID（連結視窗會自動幫你填） |
| `spotify_redirect_port` | 登入時接收結果用的 port（預設 8888，要跟 Redirect URI 一樣） |
| `spotify_api_nowplaying` | 用手機或其他裝置放歌時，寵物也知道在播什麼 |
| `spotify_weekly_report` | 每週日晚上 8 點後提醒看音樂報告 |

## 連結 YouTube（不用登入）
- **新影片通知**：右鍵 → YouTube → 追蹤的頻道，貼上頻道首頁網址（例如 `https://www.youtube.com/@頻道名稱`）按「加入」。也可以到 [Google Takeout](https://takeout.google.com) 只勾「YouTube 和 YouTube Music」，下載後匯入裡面的 `subscriptions.csv`（最多 40 個頻道）。每 30 分鐘檢查一次，有新影片寵物會跑來告訴你，點泡泡就打開。
- **播放控制**：右鍵 → YouTube → 播放／暫停、上一部、下一部（瀏覽器裡的 YouTube、YouTube Music 都可以）。
- **搜尋**：右鍵 → YouTube → 搜尋 YouTube／YouTube Music。
- **讀書歌單**：把歌單網址貼到設定檔的 `youtube_focus_url`，開始專注時會幫你打開。
- **全螢幕自動躲起來**：全螢幕看影片、玩遊戲、放簡報時寵物會躲起來，結束就回來。

新影片是讀 YouTube 官方公開的頻道 RSS，不用登入、不會讀你的觀看紀錄。YouTube 的 RSS 偶爾會暫時出錯，寵物會安靜地等下次再試。

| 設定 | 說明 |
|---|---|
| `youtube_enabled` | 新影片通知 |
| `youtube_channels` | 追蹤的頻道（用右鍵的視窗管理比較方便） |
| `youtube_check_minutes` | 幾分鐘檢查一次新影片（預設 30，最少 10） |
| `youtube_notify_only` | 新影片只通知這些頻道（頻道 ID 清單，空的 = 全部）；右鍵 → YouTube → 新影片通知設定 可以勾選 |
| `youtube_quiet` | 安靜時段不通知新影片，例如 `"23:00-08:00"`（空的 = 不設定），時段結束後再說 |
| `youtube_weekly` | 每週（跟單字複習同一天）傍晚 6 點後整理這週追蹤頻道的新影片（只在記憶體裡，不存檔） |
| `youtube_focus_url` | 專注時打開的 YouTube／YouTube Music 歌單網址 |
| `focus_music_source` | 專注音樂用哪個：`auto` / `spotify` / `youtube` / `none` |
| `hide_on_fullscreen` | 全螢幕時自動躲起來 |

### 連結 YouTube 帳號（進階）
連結後：新影片通知自動用你全部的訂閱、新影片可以直接按讚或存進私人清單「桌面寵物幫我存的」、從自己的播放清單選讀書歌單、看自己頻道的數據。

1. 右鍵 → YouTube → **連結 YouTube 帳號…**，視窗裡有三個按鈕會直接打開對應的 Google Cloud 頁面
2. ① 建立一個新專案（名稱隨便）
3. ② 啟用 **YouTube Data API v3**
4. ③ 設定登入畫面：應用程式名稱隨便、支援電子郵件選自己；目標對象有「個人」就選個人，只有「內部／外部」就選**外部**，
   建立後到「目標對象」→ 測試使用者 → 新增使用者，加入你看 YouTube 的 Gmail（外部模式每 7 天要重新連結一次，寵物會提醒）
5. 「用戶端」→ 建立用戶端 → 類型選 **電腦版應用程式**（Desktop app），把用戶端 ID 和密碼貼到視窗裡，按「連結」
6. 瀏覽器打開 Google 登入頁，選你的帳號 → 繼續 → 允許

登入憑證只存在你電腦的 `youtube_token.json`，不會上傳、更新也不會覆蓋；右鍵可以隨時「取消連結」。你的訂閱清單只放在記憶體裡，不會存成檔案。觀看紀錄和稍後觀看 YouTube 官方不開放，所以讀不到。

| 設定 | 說明 |
|---|---|
| `youtube_client_id`、`youtube_client_secret` | 連結用的用戶端 ID 和密碼（連結視窗會自動幫你填） |
| `youtube_use_subscriptions` | 連結後用全部訂閱來通知新影片 |
| `youtube_save_playlist` | 「存起來」用的播放清單（第一次會自動建立） |

## 手機通知（iPhone）
寵物買房基金（模擬交易遊戲，台股、美股兩條支線）買進、賣出時，手機會跳出這樣的通知：

> **買進 1234 範例電子**
> 12/23 11:01 成交 46.50 元 × 21 股
> 共花 978 元，現金剩 22 元
> 模擬交易遊戲，不是投資建議

只要設定一次，用的是免費的 [Bark](https://github.com/Finb/Bark) App（不用註冊帳號）：

1. iPhone 到 App Store 裝 **Bark**，打開後允許通知
2. 電腦上右鍵 → 寵物買房基金 → **手機通知**，打開設定視窗
3. 在 Bark 首頁按「复制」右邊的小箭頭，選「**复制Key**」（Copy Key），把代碼傳到電腦，貼進視窗的格子
4. 在 Bark 首頁按「**加密设置**」（Encryption Settings），在 **Key** 打視窗上的 16 個字，其他不用改，按「完成」（Done）
5. 在電腦按「**傳測試通知**」。手機跳出「寵物連上你的手機了」就完成，之後會自動通知

什麼時候會收到：

| 電腦 | 手機 |
|---|---|
| 開著（螢幕關掉、鎖定都可以） | 10:00 賣、11:00 買，大約 1～2 分鐘內 |
| 當天 13:25 以前才打開 | 打開後用當時的股價買賣，接著就通知 |
| 更晚才開、睡眠、關機 | 補做交易以後才通知，會寫明是估計價 |
| 美股支線 | 晚上 10:30（冬天 11:30）買賣，標題前面有「美股・」。午夜以前都會傳，用一般通知，不會打斷勿擾和睡眠模式 |

- 模型一支股票常常抱兩三個月，**一年大約只買賣 4～5 次**，平常手機不會響。所以每週六早上 10 點多傳一則小報告，沒收到就知道寵物停了（整週休市的話不會有）
- 台股的通知晚上 10 點到早上 8 點不會傳（美股是午夜到早上 8 點），等早上再說
- 傳不出去會自己再試；一直傳不出去，電腦上的寵物會告訴你

收不到的時候：

| 看到什麼 | 怎麼辦 |
|---|---|
| 手機寫 `Decryption Failed` | 16 個字沒打對：在視窗按「顯示」，對照 Bark 的「加密设置」重打一次 |
| 「連不到 Bark」 | 在這台電腦的瀏覽器打開 `https://api.day.app/ping`，看不到 `pong` 就是網路擋住了 |
| 「Bark 不認得這個代碼」 | Bark 刪掉重裝會換代碼：重新複製一次再貼上 |
| 電腦說送出去了，手機沒跳 | iPhone 設定 → 通知 → Bark，確認有允許；開專注模式的話要允許 Bark |
| 手機剛好關機或沒網路 | 恢復後通常只會收到最後一則，超過一天就收不到了：打開電腦上的買房基金看 |

隱私：只傳時間、股票、價格、股數、賺賠和基金金額，先在你的電腦加密（AES）才送出去，經過的 Bark 和 Apple 伺服器只看得到亂碼。代碼和密碼只存在你電腦的 `phone_token.json`，不會上傳、更新也不會覆蓋；視窗上可以隨時「取消連結」。代碼等於你手機的門牌，不要貼給別人。

## 讓 MATLAB／Python 跑完時叫寵物通知你
把一句話寫進安裝資料夾裡的 `say.txt`，寵物 2 秒內就會在頭上說出來（讀完會自動刪掉檔案）。最簡單的方法是用 `tools/` 裡的小工具：

MATLAB（`tools/petsay.m`，第一次先把 tools 資料夾加進路徑）：
```matlab
addpath('C:\DesktopPet\tools'); savepath      % 只要做一次
petsay('模擬跑完了！')
petsay(sprintf('誤差 %.3g', err), 'action', 'shine', 'seconds', 10)
```

Python（`tools/petsay.py`）：
```python
import sys
sys.path.insert(0, r"C:\DesktopPet\tools")
from petsay import petsay
petsay("訓練完成，準確率 0.93", action="happy")
```

命令列（批次檔、排程都可以用）：
```
python C:\DesktopPet\tools\petsay.py "備份完成" --action happy --seconds 10
python C:\DesktopPet\desktop_pet.py --say "備份完成"
```

自己寫 `say.txt` 也可以，在文字前面加選項：
- `#action=shine`：順便做一個動作（`happy`，或角色自己的動作：大蛇丸 `tongue`／`tail_wiggle`／`shed`／`bask`／`hide`／`yawn`／`hunt`、小咪 `groom`／`stretch`／`knead`／`loaf`／`belly`／`box`／`scratch`／`puff`、齒 `brush`／`shine`／`shiver`／`floss`／`gargle`／`mirror`／`apple`；三隻都有的日常動作 `chair`／`read`／`dance`／`wave`／`sneeze`／`think`／`exercise`／`look`，睡午覺是 `nap`（齒是 `lounge`）；不認識的動作就開心跳一下）
- `#seconds=10`：泡泡停幾秒（2～60）

```
#action=shine
#seconds=10
模擬跑完了！
```

## 會連線的網路服務
- GitHub（檢查與下載更新）
- [Open-Meteo](https://open-meteo.com/)（氣溫和天氣代碼，不需要帳號）
- 臺灣證券交易所（每日收盤價；寵物買房基金另外讀每日收盤行情、除權除息表、即時行情、每月營收、本益比和淨值比，都是證交所的公開資料；資產總覽開著、股市開盤時，每 30 秒問一次手上股票的股價）
- Yahoo Finance、FRED（美股收盤：台積電 ADR、費城半導體指數、美元兌台幣匯率；買房基金的美股支線讀 S&P 500 指數和 `us_stocks.json` 裡 472 家公司的股價，一天大約問 30 次；美股保險打開之後也讀 S&P 500 的收盤價）
- Spotify（只有在你連結 Spotify 帳號之後：accounts.spotify.com、api.spotify.com）
- YouTube（只有在你追蹤頻道之後：讀公開的頻道 RSS；連結 YouTube 帳號之後：Google 登入和 YouTube Data API）
- Bark（只有在你設定手機通知之後：api.day.app，內容先加密）

其他功能（電腦忙碌感應、離開座位偵測、say.txt、Spotify 正在播放、寵物日記、便條、筆電電量、網路斷線感應）都只在你自己的電腦上運作，不會上傳任何資料；網路斷線感應只問 Windows，不會連任何網站。

## 專案結構
```
desktop_pet.py      主程式
launcher.pyw        啟動器（處理更新後重啟、出錯自動還原）
version.json        版本號與更新內容（更新視窗顯示的就是這裡）
house_fund.py       寵物買房基金（模擬股票交易遊戲）的計算：抓證交所資料、算線索和排名、公司成績、選股、手續費、每週復盤、每天記 7 種學法的準度和 7 種賣法的成績
house_us.py         買房基金的美股支線（另一份錢，1,000 美元開始）的計算：美股交易日、472 家公司的排名、大盤保險、手續費、買賣、股息和分割、每週小報告
us_stocks.json      美股支線可以買的公司：代號、中文名字、做什麼的（只有個別公司，沒有 ETF）
phone_push.py       手機通知：把買賣寫成一則訊息、加密、傳給 Bark，記住傳到哪一筆（代碼和密碼在 phone_token.json，不會 commit）
house_model.json    買房基金的模型：用 2015～2026 年真實股價（包含後來下市的公司）訓練好的 300 棵小決策樹和 2 個小型神經網路，還有十年檢驗的成績
house_fund/         買房基金的本機資料（帳本、證交所資料快取、每週復盤報告 reports/、歸零前的舊紀錄 archive/；美股支線在 us/），不會 commit
docs/HOUSE_FUND_RESEARCH.md  買房基金的模型怎麼訓練、十年檢驗的成績、試過沒用的做法、參考了哪些研究（白話＋出處）
sprites/            角色圖片：gecko/、cat/、tooth/（配件 base/overear/wired × 衣服 無/_short/_long，每個資料夾有基本動作＋招牌動作＋日常小動作，meta.json 記錄動作清單、播幾秒、躺下時轉的角度）、items/（寶箱、蛋、禮物盒、單字扭蛋）
tools/make_sprites.py  產生角色圖片的程式
tools/petsay.py、petsay.m  讓 Python／MATLAB 叫寵物說話（寫進 say.txt）
tools/train_house_model.py  重新訓練買房基金的模型（開發用，要另外裝 numpy、lightgbm；寵物自己不會執行）
tools/exam_house_model.py   檢驗新資料對買房基金的模型有沒有用（開發用，每個月的研究用同一把尺考；寵物自己不會執行）
tests/smoke_test.py    推送前必須通過的自動測試
tests/live_check.py    真的啟動寵物，再故意弄壞它（設定檔壞掉、斷網、同時開兩個…）
jlpt/words.json     日語單字庫（N5 → N4 → … 依序，每天 3 個）
sprites/accessories/  背包配件圖片與 catalog.json
ROADMAP.md          功能清單（每日更新從這裡挑功能）
docs/WINDOWS_CHECKLIST.md  在 Windows 實機上一項一項確認功能的檢查表
docs/PRODUCT.md、DESIGN.md、SECURITY.md  產品、設計、安全的原則（Claude 每次都會先讀）
CLAUDE.md、.claude/skills/verify/  給 Claude 的工作說明和驗證步驟
CHANGELOG.md        更新紀錄
install.bat         Windows 一鍵安裝
```

## 開發者：發布新版本的流程
1. 修改程式 / 圖片（圖片用 `python tools/make_sprites.py sprites` 重新產生）
2. `version.json`：版本號 +1，並在 `changes` 加上這版的更新內容（給使用者看的中文）
3. 更新 `CHANGELOG.md`、`ROADMAP.md`
4. `python tests/smoke_test.py` 和 `python tests/live_check.py` 都必須通過（完整步驟在 `.claude/skills/verify/SKILL.md`）
5. commit 並 push 到 `main`
