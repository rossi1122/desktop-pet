"""
Pixel-art desktop pets, front-facing, standing upright (64x64). Original designs based on the user's own pets:
  gecko  大蛇丸 — fat-tailed gecko (pink-lavender, brown bands, ringed fat tail)
  cat    小咪   — black-and-white tuxedo cat (yellow-green eyes, white muzzle/chest/paws)
  tooth  齒     — the user's own tooth character: one rounded piece, two round root-feet, big black eyes looking up,
                   small smile (big open mouth when happy), round arm nubs; teal name band
Tail sticks out to the left; the program mirrors the sprite when walking left.
Output: sprites/<species>/<accessory>[_<outfit>]/*.png, sprites/<species>/meta.json, sprites/items/*
    python tools/make_sprites.py sprites
"""
from PIL import Image, ImageDraw
import json, math, sys, os

N = 64
OUT   = (64, 38, 40, 255)
BASE  = (228, 206, 214, 255)
LIGHT = (243, 234, 240, 255)
BELLY = (242, 231, 235, 255)
BAND  = (128, 66, 58, 255)
BANDL = (156, 92, 82, 255)
DOT   = (126, 72, 66, 255)
TBLUE = (196, 202, 222, 255)
TBAND = (120, 70, 66, 255)
FOOT  = (232, 200, 202, 255)
EYE   = (34, 24, 24, 255)
EYER  = (150, 112, 112, 255)
WHITE = (255, 255, 255, 255)
PINKM = (214, 120, 132, 255)
BLUSH = (240, 160, 168, 255)
COLLAR  = (196, 46, 54, 255)
COLLARD = (150, 32, 42, 255)
HP  = (240, 128, 36, 255)     # orange headphones
HPA = (255, 196, 120, 255)
HPC = (88, 60, 52, 255)
CABLE  = (240, 240, 244, 255)
CABLED = (176, 176, 188, 255)
# outfits
TEE   = (120, 186, 232, 255)     # short-sleeve T-shirt (light blue)
TEED  = (80, 140, 196, 255)
KNIT  = (66, 84, 140, 255)       # long-sleeve sweater (navy)
KNITD = (46, 60, 108, 255)
KNITL = (120, 136, 190, 255)
# 冒險裝備（原創配色：不用綠色上衣、不用尖帽子、不用任何遊戲裡的紋章）
LINEN  = (232, 218, 184, 255)    # 旅人斗篷：亞麻襯衫
LINEND = (196, 176, 136, 255)
CAPE   = (120, 72, 50, 255)      # 赭褐色斗篷
CAPED  = (86, 50, 36, 255)
CAPEL  = (168, 112, 74, 255)
SCARF  = (186, 58, 48, 255)      # 紅圍巾
SCARFD = (138, 38, 34, 255)
BRONZE = (214, 172, 80, 255)     # 古銅扣環
LEATH  = (170, 112, 64, 255)     # 遊俠皮甲
LEATHD = (122, 76, 42, 255)
LEATHL = (204, 150, 96, 255)
STRAP  = (92, 58, 34, 255)
KHAKI  = (206, 188, 146, 255)
COAT   = (150, 56, 64, 255)      # 雪原毛裘：酒紅大衣＋米白毛邊
COATD  = (108, 36, 46, 255)
FUR    = (246, 238, 224, 255)
FURD   = (214, 202, 184, 255)
WOOD   = (128, 88, 54, 255)
# v1.28 日常動作的道具（全部原創）
WOODL  = (176, 126, 80, 255)     # 椅子：淺木頭
WOODD  = (96, 64, 40, 255)
CUSHN  = (214, 92, 96, 255)      # 椅墊：紅色
CUSHL  = (240, 140, 140, 255)
PILLOW = (246, 246, 252, 255)    # 枕頭
PILLOWS = (206, 214, 236, 255)
BLANKET = {"gecko": ((176, 156, 220, 255), (138, 116, 190, 255)),   # 被子：守宮紫、小咪粉、齒的藍綠
           "cat":   ((240, 160, 186, 255), (204, 116, 148, 255)),
           "tooth": ((120, 206, 196, 255), (70, 160, 152, 255))}
PAPER  = (250, 246, 232, 255)    # 書頁
PAPERS = (220, 212, 190, 255)
BOOKC  = (70, 110, 180, 255)     # 書的封面
BOX    = (206, 160, 104, 255)    # 紙箱
BOXD   = (164, 120, 70, 255)
BOXL   = (232, 196, 140, 255)
TAPE   = (236, 222, 176, 255)
ROPE   = (214, 186, 130, 255)    # 貓抓柱的麻繩
ROPED  = (170, 140, 90, 255)
ROCK   = (150, 136, 124, 255)    # 守宮的躲藏石
ROCKD  = (112, 100, 92, 255)
ROCKL  = (186, 172, 158, 255)
LAMP   = (90, 96, 110, 255)      # 暖燈
GLOW   = (255, 214, 120, 255)
NOTE   = (110, 90, 200, 255)     # 音符
ZCOL   = (96, 116, 220, 255)     # 睡覺的 Z
CRICK  = (140, 96, 50, 255)      # 蟋蟀
CRICKD = (96, 62, 30, 255)
APPLE  = (220, 60, 64, 255)
APPLED = (170, 36, 44, 255)
MIRROR = (200, 228, 246, 255)
HEART  = (240, 100, 140, 255)
# v1.30 新的冒險裝備（原創配色）
SAND   = (232, 206, 152, 255)    # 沙丘頭巾裝：米色長衫＋頭巾
SANDD  = (196, 166, 112, 255)
SANDL  = (248, 232, 196, 255)
TERRA  = (194, 94, 62, 255)      # 赤陶色腰帶
TERRAD = (150, 66, 44, 255)
NIGHT  = (46, 54, 100, 255)      # 夜行斗篷：深藍＋銀色星星扣
NIGHTD = (28, 32, 68, 255)
NIGHTL = (88, 100, 156, 255)
NTUNIC = (70, 80, 120, 255)
SILVER = (214, 220, 236, 255)
TEA    = (236, 236, 228, 255)    # 熱茶杯
TEAD   = (190, 194, 196, 255)
BOWL   = (120, 150, 190, 255)    # 守宮的水盆
BOWLD  = (84, 108, 146, 255)
WATER  = (170, 214, 244, 255)
FLUOR  = (176, 224, 250, 255)    # 塗氟的淡藍色
FRAME_INFO = {}                  # gecko() 每畫一格留下的額外資訊（躺下的角度、左右位移）給 meta 用
OUTFITS = ("none", "short", "long", "cloak", "ranger", "snow", "dune", "night")
SLEEVE = {"short": TEE, "long": KNIT, "cloak": LINEN, "ranger": KHAKI, "snow": COAT, "dune": SAND, "night": NIGHTL}
SHORT_SLEEVE = ("short", "ranger")

# cat (小咪)
CB    = (38, 36, 44, 255)        # black fur
CBL   = (70, 68, 82, 255)        # fur highlight
CW    = (247, 245, 240, 255)     # white fur
CWS   = (222, 220, 216, 255)     # white shade
CPINK = (238, 150, 162, 255)
CIRIS = (198, 210, 84, 255)      # yellow-green eyes
CLID  = (160, 160, 172, 255)     # closed-eye line on black fur
COLLAR_CAT  = (220, 64, 92, 255)
COLLARD_CAT = (168, 40, 66, 255)
OUT_CAT = (18, 16, 22, 255)
CARM  = (58, 56, 70, 255)        # 手臂（比身體亮一點）
WHISK = (214, 214, 222, 255)

# tooth (齒)
TW    = (252, 251, 246, 255)     # ivory
TS    = (212, 224, 238, 255)     # cool shade
TSH   = (255, 255, 255, 255)
TOUT  = (84, 104, 128, 255)
TCOL  = (64, 190, 176, 255)      # teal collar
TCOLD = (40, 148, 138, 255)
TEYE  = (44, 52, 70, 255)
SPARK = (255, 236, 140, 255)

GROUND = 62
COLLAR_RECT = (21, 31, 23, 5)
TOOTH_BAND = (5, 32, 55, 5)     # 齒 is one piece, so the name band wraps around the whole body
ZZZ_PT = (46, 6)


BIG_PAW = ("book", "chin", "rub_nose", "brow", "hold", "to_mouth", "mirror", "clap_in", "clap_out")   # 小咪這些手勢畫大大的白色肉球
LOOK = {"lookL": (-1, 0), "lookR": (1, 0), "lookU": (0, -1)}   # 眼睛往哪邊看
UMB_X, UMB_Y = 50, 11                 # v1.53 拿雨傘轉圈圈：傘面中心（撐在右肩後面）
KITE_POS = [(56, 6), (58, 4), (55, 7), (58, 5)]   # v1.53 放風箏：每一格風箏在哪裡（右上角飄）


def squeeze_eye(d, ex, ey, left, col):
    """用力閉眼（打噴嚏）：左眼 >、右眼 <"""
    s = 1 if left else -1
    d.line([(ex - 3 * s, ey - 3), (ex + 2 * s, ey), (ex - 3 * s, ey + 3)], fill=col)


def outlined_line(d, pts, color, width, out=OUT):
    d.line(pts, fill=out, width=width + 2)
    d.line(pts, fill=color, width=width)


def gecko(state, i, acc, outfit="none", species="gecko", back=False, tex=False):
    """tex=True (tooth only): just the body surface (no limbs, shading, accessories or outline) for the 3D spin."""
    cat = species == "cat"
    tooth = species == "tooth"
    anchors = {}
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    dy, fdy, breathe = 0, 0, 0
    eyes, mouth = "open", "smile"
    arms = ("down", "down")          # (left arm, right arm)
    legs = "stand"
    tail_dy = 0
    bob = 0                          # 翹腳時上面那隻腳晃的高度
    no_tail = False                  # 躺下時尾巴另外畫
    hide_slots = set()               # 被道具擋住的配件位置（這一格不畫那個配件）
    FRAME_INFO.clear()
    if state == "idle":
        breathe = [0, 1, 1, 0][i]
        eyes = "blink" if i == 3 else "open"
        tail_dy = [0, 0, 1, 0][i]
    elif state == "walk":
        legs = ["liftL", "stand", "liftR", "stand"][i]
        arms = [("fwd", "back"), ("down", "down"), ("back", "fwd"), ("down", "down")][i]
        dy = [0, -1, 0, -1][i]
        tail_dy = [0, 1, 0, -1][i]
    elif state == "sleep":
        dy, legs, eyes, breathe = 4, "sit", "closed", i
        arms = ("rest", "rest")
    elif state == "drag":
        legs, arms = "dangle", ("up", "up")
        eyes, mouth = "wide", "o"
        tail_dy = 2
    elif state == "fall":
        legs, arms = "spread", ("up", "up")
        eyes, mouth = "wide", "o"
    elif state == "happy":
        dy = [0, -2, -3, -1][i] if cat else [0, -3, -4, -1][i]
        fdy = dy
        arms = ("down", "down") if i in (0, 3) else ("up", "wave")
        legs = "stand" if i in (0, 3) else "tuck"
        eyes = "happy"
        mouth = "tongue" if i == 2 else "smile"
    elif state == "cheer":           # 拿到寶物：兩手高舉、開心（冒險風「獲得道具」）
        arms = ("up", "up")
        eyes = "happy"
        mouth = "tongue" if i == 1 else "smile"
        dy = [0, -1][i]
    # ----- 角色專屬動作（依照真實習性設計）-----
    elif state == "tongue":          # 大蛇丸：肥尾守宮有眼皮、不舔眼睛，但會吐舌頭舔嘴唇、用舌頭探索
        mouth = ["smile", "lick1", "lick2", "smile"][i]
        eyes = ["open", "open", "half", "blink"][i]
        breathe = [0, 0, 1, 0][i]
    elif state == "tail_wiggle":     # 大蛇丸：發現蟋蟀，壓低身體、尾巴尖快速甩動
        dy = 1
        eyes = "wide"
        arms = ("fwd", "fwd")
        tail_dy = [-3, 3, -2, 3][i]
    elif state == "shed":            # 大蛇丸：蛻皮 → 把舊皮吃掉 → 閃亮新皮
        eyes = ["blink", "open", "half", "happy"][i]
        mouth = ["smile", "smile", "chew", "tongue"][i]
        dy = [0, 0, 0, -1][i]
    elif state == "groom":           # 小咪：舔爪子洗臉、擦耳朵
        arms = ("down", ["groom_mouth", "groom_mouth", "groom_face", "groom_ear"][i])
        eyes = "closed"
        mouth = "tongue" if i == 0 else "smile"
    elif state == "stretch":         # 小咪：伸懶腰＋打哈欠
        arms = [("up", "up"), ("reach", "reach"), ("reach", "reach"), ("up", "up")][i]
        eyes = "closed"
        mouth = ["smile", "yawn", "yawn", "smile"][i]
        dy = [0, -1, -2, -1][i]
        breathe = [0, 1, 1, 0][i]
    elif state == "knead":           # 小咪：前腳左右輪流踩踩，舒服到瞇眼
        arms = [("knead_dn", "knead_up"), ("knead_mid", "knead_mid"),
                ("knead_up", "knead_dn"), ("knead_mid", "knead_mid")][i]
        eyes = "happy"
    elif state == "brush":           # 齒：拿牙刷刷自己
        arms = ("down", "brush")
        eyes = "happy"
        breathe = [0, 1, 0, 1][i]
    elif state == "shine":           # 齒：刷完閃亮亮
        dy = [0, -1, -1, 0][i]
        arms = [("down", "down"), ("down", "wave"), ("down", "wave"), ("down", "down")][i]
        eyes = "happy"
    elif state == "shiver":          # 齒：看到糖果嚇到發抖
        arms = ("up", "up")
        eyes, mouth = "wide", "o"
    # ----- v1.28 日常動作（參考桌面寵物和遊戲角色常見的待機動作，三個角色都有）-----
    elif state == "chair":           # 坐在木頭椅子上翹腳，上面那隻腳一晃一晃
        dy = -5 if tooth else -6
        legs, arms = "crossed", ("rest", "rest")
        bob = [0, -2, 0, -2][i]
        eyes = ["open", "open", "half", "blink"][i]
        breathe = [0, 0, 1, 1][i]
    elif state in ("nap", "lounge"):  # 躺下來：大蛇丸和小咪睡午覺；齒不睡覺，躺著放空聽歌
        arms = ("none", "none")          # 手收在被子裡
        eyes = "closed" if state == "nap" else ["open", "open", "happy", "blink"][i]
        breathe = [0, 1, 1, 0][i]
        no_tail = True
        hide_slots = {"hand", "neck", "head"}   # 頭貼在視窗邊邊，帽子轉過去會被切掉 → 睡覺先脫帽子
    elif state == "read":            # 坐在地上看書，第三格翻頁
        dy, legs = 4, "sit"
        arms = ("book", "book")
        eyes = ["half", "half", "lookR", "blink"][i]
        hide_slots = {"hand"}
    elif state == "dance":           # 左右扭來扭去跳舞
        arms = [("up", "down"), ("wave", "wave"), ("down", "up"), ("wave", "wave")][i]
        legs = ["liftL", "stand", "liftR", "stand"][i]
        dy = [0, -2, 0, -2][i]
        eyes = "happy"
        mouth = "tongue" if i % 2 else "smile"
    elif state == "wave":            # 揮手打招呼
        arms = ("down", "wave")
        eyes = ["happy", "open", "happy", "open"][i]
        mouth = "tongue" if i == 2 else "smile"
        dy = [0, -1, 0, -1][i]
    elif state == "sneeze":          # 哈…哈…哈啾！然後揉揉鼻子
        eyes = ["half", "closed", "squeeze", "blink"][i]
        mouth = ["o", "o", "o", "smile"][i]
        dy = [0, -1, 1, 0][i]
        arms = [("down", "down"), ("down", "down"), ("back", "back"), ("down", "rub_nose")][i]
    elif state == "think":           # 手托下巴想事情，最後想到了（燈泡亮）
        arms = ("down", "chin")
        eyes = ["lookU", "lookU", "half", "wide"][i]
        mouth = ["smile", "o", "smile", "tongue"][i]
        dy = [0, 0, 0, -1][i]
    elif state == "exercise":        # 開合跳做體操
        jump = i % 2 == 0
        arms = ("up", "up") if jump else ("down", "down")
        legs = "spread" if jump else "stand"
        dy = -2 if jump else 0
        eyes = "closed" if i >= 2 else "open"
        mouth = "o" if jump else "smile"
    elif state == "look":            # 手放在額頭上東張西望
        arms = [("down", "brow"), ("down", "brow"), ("down", "down"), ("down", "down")][i]
        eyes = ["lookR", "lookR", "lookL", "lookL"][i]
        dy = [0, -1, 0, 0][i]
    # ----- v1.28 大蛇丸：參考真的肥尾守宮（夜行性、愛躲起來、會曬暖、會抓蟲）-----
    elif state == "bask":            # 趴在暖燈下面曬暖暖
        dy, legs = 3, "sit"
        arms = ("rest", "rest")
        eyes = ["half", "half", "happy", "happy"][i]
        breathe = [0, 1, 1, 0][i]
    elif state == "hide":            # 躲在石頭後面偷看
        dy = [0, 0, 7, 0][i]
        eyes = ["open", "blink", "open", "half"][i]
        hide_slots = {"hand", "neck"}
    elif state == "yawn":            # 打一個大哈欠
        eyes = ["half", "closed", "closed", "blink"][i]
        mouth = ["o", "yawn", "yawn", "smile"][i]
        arms = [("down", "down"), ("up", "up"), ("reach", "reach"), ("down", "down")][i]
        dy = [0, -1, -2, 0][i]
    elif state == "hunt":            # 壓低身體 → 撲！→ 抓到蟋蟀嚼嚼 → 舔嘴巴
        dy = [2, -5, 1, 0][i]
        fdy = dy if i == 1 else 0
        legs = ["stand", "tuck", "stand", "stand"][i]
        arms = [("fwd", "fwd"), ("up", "up"), ("down", "down"), ("down", "down")][i]
        eyes = ["wide", "wide", "happy", "happy"][i]
        mouth = ["smile", "o", "bug", "lick2"][i]
        tail_dy = [-2, 2, 0, 0][i]
    # ----- v1.28 小咪：參考真的貓咪（香箱坐、翻肚子、鑽紙箱、磨爪子、嚇到炸毛）-----
    elif state == "loaf":            # 香箱坐：手腳都收起來，像一條吐司
        dy, legs = 5, "none"
        arms = ("none", "none")
        eyes = ["open", "half", "half", "closed"][i]
        breathe = [0, 1, 1, 0][i]
        hide_slots = {"hand"}
    elif state == "belly":           # 翻肚子：四腳朝天要摸摸
        legs = ["liftL", "stand", "liftR", "stand"][i]
        arms = [("down", "fwd"), ("fwd", "down"), ("down", "fwd"), ("fwd", "down")][i]
        eyes = "happy"
        mouth = "tongue" if i == 2 else "smile"
        tail_dy = [0, 2, 0, -2][i]
        hide_slots = {"head"}            # 頭朝下貼著地板，帽子會跑到地板下面
    elif state == "box":             # 鑽進紙箱：探頭 → 躲下去 → 偷看 → 跳出來
        dy = [6, 17, 11, 3][i]
        legs = "none"
        arms = ("none", "none")
        eyes = ["open", "open", "lookR", "happy"][i]
        hide_slots = {"hand", "neck"}
    elif state == "scratch":         # 抓貓抓柱磨爪子
        arms = [("up", "scratch_hi"), ("up", "scratch_lo"), ("up", "scratch_hi"), ("up", "scratch_lo")][i]
        eyes = ["closed", "happy", "closed", "happy"][i]
        dy = [0, -1, 0, -1][i]
    elif state == "puff":            # 嚇一跳炸毛（全身的毛蓬起來）
        eyes = ["wide", "wide", "wide", "blink"][i]
        mouth = ["o", "o", "o", "smile"][i]
        dy = [-3, 0, 0, 0][i]
        arms = ("down", "down")
        tail_dy = [-2, 0, 0, 0][i]
    # ----- v1.28 齒：愛乾淨又健康的牙齒 -----
    elif state == "floss":           # 用牙線清牙縫，左右拉
        arms = [("floss_hi", "floss_lo"), ("floss_lo", "floss_hi"), ("floss_hi", "floss_lo"), ("floss_lo", "floss_hi")][i]
        eyes = ["closed", "happy", "closed", "happy"][i]
    elif state == "gargle":          # 喝一口水 → 鼓起臉頰 → 咕嚕咕嚕 → 閃亮笑容
        arms = [("down", "to_mouth"), ("down", "hold"), ("down", "hold"), ("down", "hold")][i]
        eyes = ["open", "closed", "closed", "happy"][i]
        mouth = ["smile", "puff", "puff", "smile"][i]
        dy = [0, 0, -1, -1][i]
    elif state == "mirror":          # 拿小鏡子照一照，越看越滿意
        arms = ("down", "mirror")
        eyes = ["open", "happy", "open", "happy"][i]
        mouth = "tongue" if i % 2 else "smile"
    elif state == "apple":           # 啃蘋果（對牙齒好的點心）
        arms = [("down", "hold"), ("down", "to_mouth"), ("down", "hold"), ("down", "hold")][i]
        eyes = ["open", "closed", "happy", "happy"][i]
        mouth = ["smile", "o", "chew", "tongue"][i]
    # ----- v1.30 日常動作：打瞌睡點頭、坐椅子喝熱茶（齒不睡覺 → 坐著放空發呆）-----
    elif state == "doze":            # 坐著打瞌睡：眼皮越來越重 → 頭一點一點 → 驚醒
        legs, arms = "sit", ("rest", "rest")
        dy = [4, 5, 6, 3][i]
        eyes = ["half", "closed", "closed", "wide"][i]
        mouth = ["smile", "smile", "o", "o"][i]
        breathe = [0, 1, 1, 0][i]
    elif state == "zone":            # 齒：坐著放空發呆（眼睛睜著、頭上飄「…」）
        legs, arms = "sit", ("rest", "rest")
        dy = [4, 4, 5, 4][i]
        eyes = ["open", "lookU", "half", "blink"][i]
        mouth = ["smile", "o", "smile", "smile"][i]
    elif state == "tea":             # 坐椅子翹腳：拿著熱茶 → 吹一吹 → 喝一口 → 好舒服
        dy = -5 if tooth else -6
        legs = "crossed"
        arms = [("rest", "hold"), ("rest", "hold"), ("rest", "to_mouth"), ("rest", "hold")][i]
        eyes = ["open", "half", "closed", "happy"][i]
        mouth = ["smile", "o", "smile", "smile"][i]
        hide_slots = {"hand"}
    # ----- v1.30 招牌動作 -----
    elif state == "drink":           # 大蛇丸：在小水盆前面低頭用舌頭舔水
        dy, legs = 3, "sit"
        arms = ("none", "none")
        eyes = ["half", "half", "half", "happy"][i]
        mouth = ["smile", "lap", "smile", "lick2"][i]
        hide_slots = {"hand", "neck"}
    elif state == "slowblink":       # 小咪：對你慢慢眨眼（貓咪說「我喜歡你」）
        eyes = ["open", "half", "closed", "half"][i]
        breathe = [0, 1, 1, 0][i]
    elif state == "fluoride":        # 齒：塗氟 → 全身閃一下淡藍色的光 → 亮晶晶
        arms = [("up", "up"), ("down", "down"), ("down", "down"), ("down", "wave")][i]
        eyes = ["closed", "closed", "happy", "happy"][i]
        dy = [0, 0, -1, 0][i]
    # ----- v1.40 大蛇丸：慢慢眨眼、小聲叫、舌頭點地、尾巴放鬆擺、挖墊材 -----
    elif state == "eyeblink":        # 肥尾守宮有眼皮：上眼皮慢慢闔上再張開
        eyes = ["open", "half", "closed", "half"][i]
        breathe = [0, 1, 1, 0][i]
    elif state == "chirp":           # 小聲叫一下「嘰」
        mouth = ["smile", "o", "o", "smile"][i]
        eyes = ["open", "wide", "wide", "happy"][i]
        dy = [0, -1, -1, 0][i]
    elif state == "tongue_tap":      # 邊走邊低頭用舌頭碰地板（守宮用舌頭聞味道）
        legs = ["liftL", "stand", "liftR", "stand"][i]
        dy = [2, 3, 2, 3][i]
        mouth = ["tongue", "smile", "tongue", "smile"][i]
        eyes = "half" if i % 2 else "open"
    elif state == "tail_sway":       # 放鬆的時候尾巴慢慢左右擺（跟狩獵時的快速抖動不一樣）
        tail_dy = [0, 1, 2, 1][i]
        eyes = ["half", "half", "happy", "half"][i]
        breathe = [0, 1, 1, 0][i]
    elif state == "dig":             # 前腳在墊材上扒扒
        dy = 2
        arms = [("fwd", "down"), ("down", "fwd"), ("fwd", "down"), ("down", "fwd")][i]
        eyes = ["open", "wide", "open", "wide"][i]
    # ----- v1.40 小咪：暴衝、咔咔叫、蹭蹭、看窗外、叼毛線老鼠 -----
    elif state == "zoomies":         # 突然暴衝：原地跑跑跑
        legs = ["liftL", "liftR", "liftL", "liftR"][i]
        arms = [("fwd", "back"), ("back", "fwd"), ("fwd", "back"), ("back", "fwd")][i]
        dy = [-2, 0, -2, 0][i]
        eyes = "wide"
        tail_dy = [-2, 1, -2, 1][i]
    elif state == "chatter":         # 看到窗外的小鳥：下巴抖抖抖「咔咔咔」
        eyes = "lookU"
        mouth = ["o", "chew", "o", "chew"][i]
        tail_dy = [0, 1, 0, -1][i]
    elif state == "rub":             # 蹭蹭：用臉頰蹭過去
        eyes = ["happy", "closed", "happy", "closed"][i]
        dy = [0, 1, 0, 1][i]
        tail_dy = [-1, 0, -1, 0][i]
    elif state == "window":          # 坐著看窗外發呆，尾巴慢慢擺
        legs, arms = "sit", ("rest", "rest")
        dy = 4
        eyes = ["lookU", "lookU", "half", "lookU"][i]
        tail_dy = [0, 1, 2, 1][i]
    elif state == "gift_mouse":      # 叼著毛線老鼠走過來，放在你面前
        mouth = ["smile", "smile", "smile", "tongue"][i]
        eyes = ["open", "open", "happy", "happy"][i]
        legs = ["liftL", "stand", "liftR", "stand"][i]
        dy = [0, -1, 0, 0][i]
    # ----- v1.40 齒：喝牛奶、吃到冰的、看牙醫、牙線跳繩、戴牙套 -----
    elif state == "milk":            # 雙手捧著牛奶盒喝一口
        arms = [("down", "hold"), ("down", "to_mouth"), ("down", "to_mouth"), ("down", "hold")][i]
        eyes = ["open", "closed", "closed", "happy"][i]
        mouth = ["smile", "o", "o", "tongue"][i]
    elif state == "brrr":            # 吃到冰的：牙齒敏感，抖一抖冒冷氣
        eyes = ["squeeze", "squeeze", "wide", "squeeze"][i]
        mouth = "o"
        arms = ("back", "back")
    elif state == "dentist":         # 看牙醫：坐下來張大嘴巴，頭上出現小鏡子
        legs, arms = "sit", ("rest", "rest")
        dy = 4
        eyes = ["open", "wide", "wide", "happy"][i]
        mouth = ["o", "yawn", "yawn", "smile"][i]
    elif state == "rope":            # 拿牙線當跳繩
        dy = [-3, 0, -3, 0][i]
        legs = ["tuck", "stand", "tuck", "stand"][i]
        eyes = ["happy", "open", "happy", "open"][i]
        mouth = "smile"
    elif state == "braces":          # 戴上亮晶晶的矯正線
        eyes = ["open", "happy", "open", "happy"][i]
        mouth = "tongue" if i % 2 else "smile"
        dy = [0, -1, 0, 0][i]
    # ----- v1.47 大蛇丸：暖石頭、看小飛蟲、抖抖身體、舔水滴、吃麵包蟲 -----
    elif state == "warm_rock":       # 趴在溫暖的石頭上，肚子貼著取暖（守宮真的會用肚子吸熱）
        legs, arms = "sit", ("rest", "rest")
        dy = 3
        eyes = ["half", "happy", "happy", "half"][i]
        breathe = [0, 1, 1, 0][i]
        hide_slots = {"hand"}
    elif state == "bug_watch":       # 抬頭看小飛蟲飛來飛去，眼睛跟著轉
        eyes = ["lookU", "lookR", "lookU", "lookL"][i]
        tail_dy = [0, -1, 0, -1][i]
        dy = [0, -1, 0, 0][i]
    elif state == "shake":           # 抖抖身體，把墊材的灰塵甩掉
        eyes = "squeeze"
        mouth = "smile"
        tail_dy = [-2, 2, -2, 2][i]
        arms = [("fwd", "back"), ("back", "fwd"), ("fwd", "back"), ("back", "fwd")][i]
    elif state == "lick_drop":       # 抬頭舔葉子上滴下來的水滴（原創的葉子）
        eyes = ["lookU", "lookU", "half", "happy"][i]
        mouth = ["smile", "smile", "tongue", "lick1"][i]
        dy = [0, -1, -1, 0][i]
    elif state == "mealworm":        # 叼起一條麵包蟲嚼嚼
        dy = [2, 0, 0, 0][i]
        mouth = ["o", "chew", "chew", "lick2"][i]
        eyes = ["wide", "happy", "closed", "happy"][i]
    # ----- v1.47 小咪：撲蝴蝶、坐紙袋、打哈欠露小尖牙、追尾巴、躲窗簾 -----
    elif state == "butterfly":       # 看到原創的小蝴蝶，往上撲
        arms = [("down", "down"), ("up", "up"), ("reach", "reach"), ("down", "down")][i]
        legs = ["stand", "tuck", "tuck", "stand"][i]
        dy = [1, -3, -4, 0][i]
        eyes = ["lookU", "wide", "wide", "happy"][i]
        tail_dy = [0, -2, -2, 0][i]
    elif state == "paper_bag":       # 坐在一個原創的牛皮紙袋上面
        legs, arms = "sit", ("rest", "rest")
        dy = -4
        eyes = ["open", "happy", "half", "happy"][i]
        tail_dy = [0, 1, 2, 1][i]
    elif state == "cat_yawn":        # 打一個大哈欠，露出兩顆小尖牙
        eyes = ["half", "closed", "closed", "half"][i]
        mouth = ["smile", "yawn", "yawn", "smile"][i]
        dy = [0, -1, -1, 0][i]
        breathe = [0, 1, 1, 0][i]
    elif state == "tail_chase":      # 追自己的尾巴轉圈圈
        legs = ["liftL", "liftR", "liftL", "liftR"][i]
        eyes = ["lookL", "lookL", "lookR", "lookR"][i]
        tail_dy = [-3, 2, -3, 2][i]
        dy = [0, -1, 0, -1][i]
    elif state == "curtain":         # 躲在窗簾後面，只露出尾巴（偶爾探頭）
        eyes = ["open", "open", "lookL", "happy"][i]
        tail_dy = [0, 1, 2, 1][i]
        hide_slots = {"hand", "neck", "eyes", "head"}
    # ----- v1.47 齒：口香糖吹泡泡、漱口杯當帽子、牙刷揮一揮、數牙線、打算盤 -----
    elif state == "gum":             # 嚼無糖口香糖，吹一個粉紅泡泡
        mouth = ["chew", "chew", "o", "o"][i]
        eyes = ["open", "happy", "wide", "squeeze"][i]
    elif state == "cup_hat":         # 把漱口杯倒過來戴在頭上
        eyes = ["happy", "open", "happy", "open"][i]
        mouth = "tongue" if i % 2 == 0 else "smile"
        legs = "sit"
        dy = [4, 3, 4, 3][i]                 # 蹲低一點，頭上才放得下杯子
        hide_slots = {"head"}
    elif state == "brush_sword":     # 拿牙刷當小劍揮一揮（原創的牙刷）
        arms = [("down", "up"), ("down", "fwd"), ("down", "down"), ("down", "up")][i]
        eyes = ["open", "wide", "happy", "happy"][i]
        mouth = ["smile", "o", "tongue", "smile"][i]
        legs = ["stand", "liftL", "stand", "stand"][i]
        hide_slots = {"hand"}
    elif state == "floss_count":     # 拿著牙線盒，拉出來看看還剩多少
        arms = [("down", "hold"), ("hold", "hold"), ("hold", "hold"), ("down", "hold")][i]
        eyes = ["open", "lookL", "half", "happy"][i]
        mouth = ["smile", "o", "smile", "smile"][i]
        hide_slots = {"hand"}
    elif state == "abacus":          # 打小算盤數一數牙齒（原創的木頭算盤）
        arms = ("hold", "hold")
        eyes = ["lookL", "half", "lookR", "happy"][i]
        mouth = ["o", "smile", "o", "tongue"][i]
        hide_slots = {"hand"}
    # ----- v1.50 大蛇丸：狩獵前壓低身體抖尾巴尖、窩在苔蘚上睡、用前腳擦嘴、爬上小木頭、晚上看月亮 -----
    elif state == "stalk":           # 狩獵前：身體壓低、盯著前面，尾巴尖小小抖動（真的守宮會這樣）
        dy = [2, 3, 3, 2][i]
        eyes = "wide"
        arms = ("fwd", "fwd")
        tail_dy = [-1, 1, -1, 1][i]
    elif state == "moss_nap":        # 白天窩在一團苔蘚上睡覺（夜行性，白天愛睡）
        legs, arms = "sit", ("rest", "rest")
        dy = 4
        eyes = "closed"
        breathe = [0, 1, 1, 0][i]
        hide_slots = {"hand"}
    elif state == "wipe_mouth":      # 吃完東西用前腳擦擦嘴巴
        arms = [("down", "rub_nose"), ("down", "to_mouth"), ("down", "rub_nose"), ("down", "down")][i]
        eyes = ["half", "closed", "half", "happy"][i]
        mouth = ["smile", "smile", "smile", "tongue"][i]
    elif state == "log_climb":       # 慢慢爬上一根低低的小木頭，再慢慢爬下來（不是爬牆）
        dy = [0, -4, -6, -2][i]
        arms = [("fwd", "fwd"), ("fwd", "down"), ("down", "down"), ("down", "fwd")][i]
        legs = ["liftL", "liftR", "stand", "liftL"][i]
        eyes = ["open", "open", "happy", "open"][i]
    elif state == "moon_gaze":       # 晚上坐著看月亮（夜行性，晚上最有精神）
        legs, arms = "sit", ("rest", "rest")
        dy = 4
        eyes = ["lookU", "lookU", "blink", "lookU"][i]
        tail_dy = [0, 1, 1, 0][i]
    # ----- v1.50 小咪：盯著飄下來的羽毛、尾巴圍住前腳、伸爪勾毛線球、舌頭忘了收、把小杯子推下去 -----
    elif state == "feather":         # 盯著一根飄下來的羽毛，頭跟著左右轉
        eyes = ["lookU", "lookR", "lookL", "wide"][i]
        dy = [0, 0, 0, 1][i]
        tail_dy = [0, 1, -1, 2][i]
    elif state == "tail_wrap":       # 坐好，用尾巴把前腳圍起來（很優雅）
        legs, arms = "sit", ("rest", "rest")
        dy = 4
        eyes = ["open", "half", "half", "happy"][i]
        breathe = [0, 1, 1, 0][i]
    elif state == "yarn_paw":        # 伸出爪子勾一勾毛線球
        arms = [("down", "fwd"), ("down", "reach"), ("down", "fwd"), ("down", "down")][i]
        eyes = ["lookR", "wide", "lookR", "happy"][i]
        dy = [0, -1, 0, 0][i]
    elif state == "blep":            # 舔毛舔到一半發呆，舌頭忘了收回去
        mouth = "tongue"
        eyes = ["open", "half", "open", "blink"][i]
        breathe = [0, 1, 1, 0][i]
    elif state == "push_cup":        # 看著你，把桌上的小杯子慢慢推下去
        arms = [("down", "fwd"), ("down", "fwd"), ("down", "reach"), ("down", "down")][i]
        eyes = ["lookR", "open", "half", "happy"][i]
        mouth = ["smile", "smile", "smile", "tongue"][i]
    # ----- v1.50 齒：牙線盪鞦韆、吃起司、喝白開水、戴墨鏡曬太陽、被蛀牙蟲追 -----
    elif state == "floss_swing":     # 兩條牙線從上面垂下來當鞦韆，坐著盪來盪去
        legs, arms = "sit", ("up", "up")
        dy = [2, 0, 2, 0][i]
        eyes = ["happy", "open", "happy", "open"][i]
        mouth = "tongue" if i % 2 else "smile"
    elif state == "cheese":          # 吃一小塊起司（對牙齒好）
        arms = [("down", "hold"), ("down", "to_mouth"), ("down", "hold"), ("down", "down")][i]
        eyes = ["open", "closed", "happy", "happy"][i]
        mouth = ["smile", "o", "chew", "smile"][i]
    elif state == "water_cup":       # 喝一口白開水把嘴巴沖乾淨
        arms = [("down", "hold"), ("down", "to_mouth"), ("down", "to_mouth"), ("down", "hold")][i]
        eyes = ["open", "closed", "closed", "happy"][i]
        mouth = ["smile", "o", "puff", "smile"][i]
    elif state == "sunbathe":        # 戴上小墨鏡坐著曬太陽（怕熱的牙齒要防曬）
        legs, arms = "sit", ("rest", "rest")
        dy = 4
        eyes = "half"
        mouth = ["smile", "smile", "tongue", "smile"][i]
        hide_slots = {"eyes"}
    elif state == "chased":          # 原創的小蛀牙蟲追過來，齒趕快跑
        legs = ["liftL", "stand", "liftR", "stand"][i]
        arms = [("fwd", "back"), ("up", "up"), ("back", "fwd"), ("up", "up")][i]
        dy = [0, -2, 0, -2][i]
        eyes = "wide"
        mouth = "o"
    # ----- v1.51 大蛇丸：胖尾巴捲到前面抱著打盹、在小水坑邊看倒影、看螢火蟲飛過去 -----
    elif state == "tail_pillow":     # 把胖胖的尾巴捲到前面抱著打盹（肥尾守宮的尾巴存了很多養分）
        legs, arms = "sit", ("rest", "rest")
        dy = 4
        eyes = ["half", "closed", "closed", "closed"][i]
        breathe = [0, 1, 1, 0][i]
        hide_slots = {"hand"}
    elif state == "puddle_look":     # 走到小水坑邊，低頭看水裡的自己
        dy = [0, 2, 2, 1][i]
        eyes = ["lookR", "lookR", "wide", "happy"][i]
        arms = [("down", "down"), ("fwd", "fwd"), ("fwd", "fwd"), ("down", "down")][i]
        mouth = ["smile", "smile", "o", "tongue"][i]
    elif state == "firefly_watch":   # 晚上一隻原創的小螢火蟲飛過去，眼睛跟著轉
        eyes = ["lookL", "lookU", "lookR", "happy"][i]
        tail_dy = [0, 1, 0, 1][i]
        breathe = [0, 0, 1, 1][i]
    # ----- v1.51 小咪：拍逗貓棒、對鏡子裡的自己哈氣、叼著小魚乾跑過去 -----
    elif state == "teaser":          # 拍打從上面垂下來的原創逗貓棒
        arms = [("down", "up"), ("up", "reach"), ("reach", "up"), ("down", "down")][i]
        eyes = ["lookU", "wide", "wide", "happy"][i]
        dy = [0, -2, -3, 0][i]
    elif state == "mirror_hiss":     # 看到鏡子裡的貓，嚇一跳哈氣（其實是自己）
        eyes = ["lookR", "wide", "wide", "happy"][i]
        mouth = ["smile", "o", "o", "smile"][i]
        arms = [("down", "down"), ("up", "down"), ("up", "down"), ("down", "down")][i]
        dy = [0, 1, 1, 0][i]
    elif state == "fish_snack":      # 叼著一條小魚乾，得意地跑過去
        legs = ["liftL", "stand", "liftR", "stand"][i]
        arms = [("fwd", "back"), ("down", "down"), ("back", "fwd"), ("down", "down")][i]
        dy = [0, -1, 0, -1][i]
        eyes = "happy"
    # ----- v1.51 齒：舉小啞鈴（鈣質很多）、晚上不睡覺數星星、吹原創小口琴 -----
    elif state == "dumbbell":        # 一隻手舉小啞鈴，舉起來的時候用力閉眼
        arms = [("down", "hold"), ("down", "to_mouth"), ("down", "hold"), ("down", "to_mouth")][i]
        eyes = ["open", "closed", "open", "happy"][i]
        mouth = ["smile", "puff", "smile", "tongue"][i]
        hide_slots = {"hand"}
    elif state == "star_count":      # 晚上不睡覺，坐著一顆一顆數星星
        legs = "sit"
        arms = [("rest", "up"), ("rest", "wave"), ("rest", "up"), ("rest", "rest")][i]
        dy = 4
        eyes = ["lookU", "lookU", "lookU", "happy"][i]
        mouth = ["o", "smile", "o", "smile"][i]
    elif state == "harmonica":       # 吹一支原創的小口琴（自己亂吹的幾個音）
        arms = ("down", "to_mouth")
        eyes = ["closed", "happy", "closed", "happy"][i]
        breathe = [0, 1, 0, 1][i]
        hide_slots = {"hand"}
    # ----- v1.51 日常動作（三隻都有）：吃便當、澆花 -----
    elif state == "bento":           # 坐著打開原創小便當，夾一口吃
        legs = "sit"
        arms = [("down", "hold"), ("down", "to_mouth"), ("down", "hold"), ("down", "hold")][i]
        dy = 4
        eyes = ["open", "closed", "happy", "happy"][i]
        mouth = ["smile", "o", "chew", "smile"][i]
        hide_slots = {"hand"}
    elif state == "water_plant":     # 拿小澆水壺澆一盆原創盆栽，最後開出一朵花
        arms = [("down", "hold"), ("down", "hold"), ("down", "hold"), ("down", "down")][i]
        eyes = ["lookR", "half", "half", "happy"][i]
        mouth = ["smile", "smile", "smile", "tongue"][i]
        hide_slots = {"hand"}
    # ----- v1.52 大蛇丸：螢火蟲停在尾巴上回頭看、聞到蟋蟀味道舌頭一直點、挖小洞把頭埋進去偷看 -----
    elif state == "firefly_tail":    # 一隻小螢火蟲停在胖尾巴尖上，回頭看一眼（不會轉頭舔，只是看）
        eyes = ["open", "lookL", "lookL", "happy"][i]
        tail_dy = [0, 0, 1, 0][i]
        breathe = [0, 1, 1, 0][i]
    elif state == "cricket_sniff":   # 聞到蟋蟀的味道：舌頭一直往前點、眼睛睜大
        mouth = ["lick1", "lick2", "lick1", "lick2"][i]
        eyes = ["wide", "wide", "lookR", "wide"][i]
        dy = 1
        arms = ("fwd", "fwd")
        tail_dy = [0, -1, 0, 1][i]
    elif state == "dig_peek":        # 用前腳扒出一個小土堆，身體縮下去，只露出眼睛偷看
        dy = [0, 3, 14, 14][i]
        legs = "stand" if i < 2 else "none"
        arms = [("fwd", "fwd"), ("down", "fwd"), ("fwd", "fwd"), ("fwd", "fwd")][i]
        eyes = ["lookR", "half", "lookL", "lookR"][i]
        hide_slots = {"hand", "neck"}
    # ----- v1.52 小咪：把小魚乾藏進紙箱再回頭確認、躲在聖誕襪裡只露頭、窩在暖暖的小筆電上 -----
    elif state == "hide_snack":      # 叼著小魚乾 → 放進旁邊的小紙箱 → 回頭看你有沒有看到 → 安心
        arms = [("down", "hold"), ("down", "fwd"), ("down", "down"), ("down", "down")][i]
        eyes = ["happy", "lookR", "lookL", "happy"][i]
        mouth = ["smile", "smile", "o", "smile"][i]
        dy = [0, 1, 0, 0][i]
    elif state == "stocking":        # 冬天：鑽進一隻大大的紅色聖誕襪，只露出頭
        legs, arms = "none", ("none", "none")
        dy = [8, 6, 6, 7][i]
        eyes = ["open", "happy", "blink", "open"][i]
        hide_slots = {"hand", "neck"}
    elif state == "laptop_nap":      # 窩在暖暖的原創小筆電鍵盤上睡覺（只是動畫，不碰你的鍵盤）
        legs, arms = "none", ("none", "none")
        dy = 6
        eyes = ["half", "closed", "closed", "closed"][i]
        breathe = [0, 1, 1, 0][i]
        hide_slots = {"hand"}
    # ----- v1.52 齒：用牙線釣魚、在小浴缸泡泡澡、跟小蛀牙蟲拔河 -----
    elif state == "floss_fish":      # 牙線當釣魚線，最後釣起一條小魚
        arms = ("down", "hold")
        eyes = ["lookR", "half", "wide", "happy"][i]
        mouth = ["smile", "smile", "o", "tongue"][i]
        hide_slots = {"hand"}
    elif state == "bubble_bath":     # 坐在原創的小白浴缸裡泡泡澡
        legs, arms = "none", ("none", "none")
        dy = 8
        eyes = ["happy", "closed", "happy", "closed"][i]
        breathe = [0, 1, 0, 1][i]
        hide_slots = {"hand", "neck"}
    elif state == "tug_war":         # 抓著牙線跟小蛀牙蟲拔河，最後把牠拉過來
        arms = [("fwd", "fwd"), ("back", "back"), ("back", "back"), ("up", "up")][i]
        eyes = ["wide", "closed", "closed", "happy"][i]
        mouth = ["o", "puff", "puff", "tongue"][i]
        dy = [0, 1, 1, -2][i]
        hide_slots = {"hand"}
    # ----- v1.52 日常動作（三隻都有）：拍手、比讚 -----
    elif state == "clap":            # 兩手在胸前拍拍
        arms = [("clap_out", "clap_out"), ("clap_in", "clap_in"), ("clap_out", "clap_out"), ("clap_in", "clap_in")][i]
        eyes = "happy"
        mouth = ["smile", "o", "smile", "tongue"][i]
        dy = [0, -1, 0, -1][i]
    elif state == "thumbs_up":       # 比一個讚，眨一下眼
        arms = [("down", "down"), ("down", "thumb"), ("down", "thumb"), ("down", "thumb")][i]
        eyes = ["open", "happy", "blink", "happy"][i]
        mouth = ["smile", "smile", "tongue", "smile"][i]
    # ----- v1.53 大蛇丸：螢火蟲停在頭上、從土堆裡鑽出來抖抖土、冬天窩在暖暖包旁邊 -----
    elif state == "firefly_head":    # 一隻小螢火蟲飛過來停在頭頂，眼睛一直往上看（守宮有眼皮，最後慢慢眨一下）
        eyes = ["lookR", "lookU", "lookU", "blink"][i]
        mouth = ["smile", "o", "smile", "smile"][i]
        breathe = [0, 0, 1, 0][i]
    elif state == "dig_out":         # 從小土堆裡慢慢鑽出來，最後左右抖掉身上的土
        dy = [14, 8, 0, 0][i]
        legs = "none" if i < 2 else "stand"
        arms = [("fwd", "fwd"), ("up", "up"), ("down", "down"), ("down", "down")][i]
        eyes = ["half", "open", "squeeze", "happy"][i]
        hide_slots = {"hand", "neck"} if i < 2 else set()
    elif state == "heat_pack":       # 冬天怕冷：窩在原創的暖暖包旁邊，胖尾巴捲到前面
        dy, legs = 4, "sit"
        arms = ("rest", "rest")
        eyes = ["half", "closed", "closed", "half"][i]
        breathe = [0, 1, 1, 0][i]
        no_tail = True
        hide_slots = {"hand"}
    # ----- v1.53 小咪：坐在窗台上看下雪、從聖誕襪裡鑽出來叼鈴鐺、蹲在門口等你 -----
    elif state == "snow_window":     # 坐在窗台上看外面下雪，頭跟著雪花轉
        dy, legs = 4, "sit"
        arms = ("rest", "rest")
        eyes = ["lookU", "lookR", "lookR", "blink"][i]
        breathe = [0, 1, 1, 0][i]
    elif state == "stocking_bell":   # 從大聖誕襪裡鑽出來，嘴裡叼著一顆小金鈴鐺
        legs, arms = ("none", ("none", "none")) if i < 2 else ("stand", ("down", "down"))
        dy = [8, 4, 0, 0][i]
        eyes = ["open", "happy", "happy", "blink"][i]
        mouth = ["smile", "o", "o", "o"][i]
        hide_slots = {"hand", "neck"} if i < 2 else {"neck"}
    elif state == "door_wait":       # 坐在小木門前面等你回家，尾巴左右甩
        dy, legs = 4, "sit"
        arms = ("rest", "rest")
        eyes = ["lookL", "open", "lookL", "blink"][i]
        tail_dy = [-3, 2, -3, 2][i]
    # ----- v1.53 齒：拿放大鏡檢查蛀牙、泡完澡用小毛巾擦乾、把釣到的小魚放回漱口杯 -----
    elif state == "magnify_check":   # 拿原創的小放大鏡上下照自己，沒有蛀牙就開心
        arms = ("down", "hold")
        eyes = ["lookR", "wide", "lookR", "happy"][i]
        mouth = ["o", "o", "smile", "tongue"][i]
        dy = [0, 0, 0, -1][i]
        hide_slots = {"hand"}
    elif state == "towel_dry":       # 兩手拿小毛巾在頭上擦擦擦，最後閃亮亮
        arms = [("up", "up"), ("wave", "wave"), ("up", "up"), ("down", "down")][i]
        eyes = ["closed", "closed", "squeeze", "happy"][i]
        mouth = ["smile", "o", "smile", "tongue"][i]
        hide_slots = {"hand", "head"} if i < 3 else set()
    elif state == "fish_release":    # 把牙線釣到的小魚放回漱口杯，揮手說掰掰
        arms = [("down", "hold"), ("down", "fwd"), ("down", "wave"), ("down", "wave")][i]
        eyes = ["happy", "lookR", "happy", "open"][i]
        mouth = ["smile", "o", "tongue", "smile"][i]
        hide_slots = {"hand"} if i < 2 else set()
    # ----- v1.53 日常動作（三隻都有）：拿雨傘轉圈圈、放風箏 -----
    elif state == "umbrella_spin":   # 撐一把原創的小紙傘在肩上轉圈圈
        arms = ("down", "hold")
        eyes = ["happy", "open", "happy", "blink"][i]
        mouth = ["smile", "tongue", "smile", "smile"][i]
        dy = [0, -1, 0, -1][i]
        hide_slots = {"hand"}
    elif state == "kite":            # 抓著線放一隻原創的菱形小風箏，往前跑兩步
        arms = ("down", "up")
        legs = ["liftL", "stand", "liftR", "stand"][i]
        eyes = ["lookU", "happy", "lookU", "happy"][i]
        mouth = ["o", "smile", "o", "tongue"][i]
        dy = [0, -1, 0, -1][i]
        hide_slots = {"hand"}
    # ----- v1.54 大蛇丸：看雨滴打在小窗戶上、吃完蟋蟀滿足地閉眼、聞小白鵝玩偶嚇一跳 -----
    elif state == "rain_window":     # 坐在窗邊看雨滴一顆一顆打在玻璃上流下來，眼睛跟著水滴（守宮有眼皮，最後慢慢眨眼）
        dy, legs = 4, "sit"
        arms = ("rest", "rest")
        eyes = ["lookU", "lookR", "open", "blink"][i]
        breathe = [0, 1, 1, 0][i]
    elif state == "cricket_content":  # 吃飽蟋蟀：滿足地閉上眼睛、舔一下嘴，胖尾巴尖輕輕抖
        dy, legs = 3, "sit"
        arms = ("rest", "rest")
        eyes = ["happy", "closed", "closed", "happy"][i]
        mouth = ["smile", "tongue", "smile", "smile"][i]
        tail_dy = [0, -1, 1, -1][i]
        breathe = [0, 1, 0, 1][i]
    elif state == "goose_sniff":     # 伸長脖子聞一聞小白鵝玩偶，「嘎」一聲嚇一跳往後跳
        arms = [("fwd", "fwd"), ("fwd", "fwd"), ("up", "up"), ("down", "down")][i]
        eyes = ["lookR", "half", "wide", "open"][i]
        mouth = ["smile", "o", "o", "smile"][i]
        dy = [1, 1, -5, 0][i]
    # ----- v1.54 小咪：拍打窗戶上的雪花、叼著小鈴鐺跑來跑去、門打開了開心跳起來 -----
    elif state == "snow_pat":        # 站在窗戶前面，用前腳拍玻璃上的雪花
        arms = [("down", "up"), ("down", "wave"), ("up", "down"), ("wave", "down")][i]
        eyes = ["lookU", "wide", "lookU", "happy"][i]
        mouth = ["o", "smile", "o", "smile"][i]
        dy = [0, -1, 0, -1][i]
    elif state == "bell_run":        # 叼著小金鈴鐺跑來跑去，鈴鐺叮叮響
        legs = ["liftL", "stand", "liftR", "stand"][i]
        arms = [("fwd", "down"), ("down", "down"), ("down", "fwd"), ("down", "down")][i]
        eyes = ["happy", "open", "happy", "open"][i]
        mouth = "o"
        dy = [0, -2, 0, -2][i]
        hide_slots = {"neck"}
    elif state == "door_greet":      # 門「喀」一聲打開了：耳朵豎起來，開心地跳起來迎接你
        arms = [("down", "down"), ("down", "down"), ("up", "up"), ("wave", "wave")][i]
        eyes = ["lookL", "wide", "happy", "happy"][i]
        mouth = ["smile", "o", "o", "smile"][i]
        dy = [0, 0, -5, -2][i]
    # ----- v1.54 齒：咬蘋果、放大鏡看到小蛀牙蟲嚇一跳、毛巾披在頭上當斗篷跑兩步 -----
    elif state == "apple_bite":      # 拿一顆紅蘋果，咔嚓咬一口（咬完閃亮亮，蘋果對牙齒很好）
        arms = [("down", "hold"), ("down", "to_mouth"), ("down", "hold"), ("down", "hold")][i]
        eyes = ["open", "closed", "happy", "happy"][i]
        mouth = ["smile", "o", "smile", "tongue"][i]
        hide_slots = {"hand"}
    elif state == "magnify_bug":     # 拿放大鏡往地上照，看到一隻小蛀牙蟲，嚇得跳起來
        arms = [("down", "hold"), ("down", "hold"), ("up", "up"), ("down", "down")][i]
        eyes = ["lookR", "lookR", "wide", "wide"][i]
        mouth = ["smile", "o", "o", "o"][i]
        dy = [1, 1, -5, 0][i]
        hide_slots = {"hand"} if i < 2 else set()
    elif state == "towel_cape":      # 小毛巾披在頭上當斗篷，張開手跑兩步，斗篷往後飄
        arms = [("up", "up"), ("wave", "wave"), ("up", "up"), ("wave", "wave")][i]
        legs = ["liftL", "stand", "liftR", "stand"][i]
        eyes = ["happy", "open", "happy", "open"][i]
        mouth = ["smile", "o", "smile", "tongue"][i]
        dy = [0, -1, 0, -1][i]
        hide_slots = {"head"}
    # ----- v1.54 日常動作（三隻都有）：收傘甩甩水、吹泡泡 -----
    elif state == "umbrella_shake":  # 收起小紙傘，拿著左右甩，把水甩乾
        arms = ("down", "hold")
        eyes = ["open", "squeeze", "open", "happy"][i]
        mouth = ["smile", "o", "smile", "smile"][i]
        hide_slots = {"hand"}
    elif state == "bubble_wand":     # 拿原創的小泡泡棒吹出一串泡泡
        arms = [("down", "hold"), ("down", "to_mouth"), ("down", "to_mouth"), ("down", "hold")][i]
        eyes = ["open", "closed", "half", "happy"][i]
        mouth = ["smile", "o", "o", "smile"][i]
        hide_slots = {"hand"}
    # ----- v1.55 大蛇丸：舌頭點小火車玩偶的煙囪、晚上在小石頭之間巡邏、下雨天躲在小屋門口看雨 -----
    elif state == "train_tongue":    # 坐在小火車玩偶旁邊，伸舌頭點一點煙囪（守宮用舌頭探索東西，不舔眼睛）
        dy, legs = 4, "sit"
        arms = ("rest", "rest")
        eyes = ["lookR", "lookR", "half", "happy"][i]
        mouth = ["smile", "o", "o", "smile"][i]
        breathe = [0, 0, 1, 0][i]
    elif state == "night_patrol":    # 晚上精神好（夜行性）：瞳孔放大，在兩顆小石頭之間走來走去巡邏
        legs = ["liftL", "stand", "liftR", "stand"][i]
        arms = [("fwd", "back"), ("down", "down"), ("back", "fwd"), ("down", "down")][i]
        eyes = ["wide", "lookR", "wide", "lookL"][i]
        dy = [0, -1, 0, -1][i]
        tail_dy = [0, 1, 0, -1][i]
    elif state == "rain_door":       # 下雨天躲進小屋門口，只露出頭看雨
        dy = 7
        legs = "none"
        arms = ("none", "none")
        eyes = ["lookU", "open", "lookR", "blink"][i]
        hide_slots = {"hand", "neck"}
    # ----- v1.55 小咪：在紙袋裡鑽來鑽去、小火車玩偶冒煙嚇一跳、逗貓棒玩累了喘氣 -----
    elif state == "bag_dive":        # 鑽進紙袋：探頭 → 整隻鑽進去（袋子沙沙動）→ 再探頭 → 跳出來
        dy = [8, 28, 13, 4][i]
        legs = "none"
        arms = ("none", "none")
        eyes = ["open", "closed", "lookL", "happy"][i]
        hide_slots = {"hand", "neck"}
    elif state == "train_startle":   # 蹲在小火車玩偶旁邊盯著看，煙「噗」一冒就嚇一跳
        legs = "stand" if i == 2 else "sit"
        dy = [4, 4, -5, 3][i]
        arms = [("rest", "rest"), ("rest", "rest"), ("up", "up"), ("rest", "rest")][i]
        eyes = ["lookR", "lookR", "wide", "open"][i]
        mouth = ["smile", "smile", "o", "smile"][i]
        tail_dy = [0, 0, -2, 0][i]
    elif state == "teaser_tired":    # 逗貓棒玩累了：坐下來吐舌頭喘氣，逗貓棒丟在旁邊
        dy, legs = 5, "sit"
        arms = ("rest", "rest")
        eyes = ["half", "closed", "half", "blink"][i]
        mouth = ["tongue", "o", "tongue", "o"][i]
        breathe = [0, 1, 0, 1][i]
    # ----- v1.55 齒：口琴吹完鞠躬、吃完蘋果拿牙線、在漱口杯旁邊餵小魚 -----
    elif state == "harmonica_bow":   # 吹完最後一個音，拿下口琴鞠一個躬，再揮揮手
        arms = [("down", "to_mouth"), ("down", "hold"), ("down", "hold"), ("down", "wave")][i]
        eyes = ["closed", "happy", "closed", "happy"][i]
        mouth = ["smile", "smile", "smile", "tongue"][i]
        dy = [0, 0, 4, -1][i]
        hide_slots = {"hand"} if i < 3 else set()
    elif state == "apple_floss":     # 吃完蘋果（蘋果核放在旁邊），拿牙線把牙縫清一清
        arms = [("down", "hold"), ("floss_hi", "floss_lo"), ("floss_lo", "floss_hi"), ("down", "wave")][i]
        eyes = ["happy", "closed", "closed", "happy"][i]
        mouth = ["smile", "smile", "smile", "tongue"][i]
        hide_slots = {"hand"} if i == 0 else set()
    elif state == "fish_feed":       # 站在漱口杯旁邊，撒一點點飼料，小魚游上來吃
        arms = [("down", "hold"), ("down", "fwd"), ("down", "hold"), ("down", "fwd")][i]
        eyes = ["lookR", "happy", "lookR", "happy"][i]
        mouth = ["smile", "o", "smile", "tongue"][i]
        hide_slots = {"hand"}
    # ----- v1.55 日常動作（三隻都有）：戳破最後一顆泡泡、拿相機拍照 -----
    elif state == "bubble_poke":     # 吹完泡泡，最後一顆大泡泡飄在旁邊，伸手指「啵」一聲戳破
        arms = [("down", "hold"), ("down", "up"), ("down", "up"), ("down", "wave")][i]
        eyes = ["lookU", "lookU", "squeeze", "happy"][i]
        mouth = ["smile", "o", "o", "smile"][i]
        dy = [0, -1, -1, 0][i]
        hide_slots = {"hand"} if i == 0 else set()
    elif state == "camera_snap":     # 拿原創的小相機對著你，喀嚓一聲閃一下（只是動畫，不會截你的螢幕）
        arms = ("down", "to_mouth") if i < 3 else ("down", "wave")
        eyes = ["open", "half", "closed", "happy"][i]
        mouth = ["smile", "smile", "o", "tongue"][i]
        hide_slots = {"hand"} if i < 3 else set()
    # ----- v1.56 大蛇丸：抬頭看水母玩偶的光點、趴在池邊看荷花開、白天頂著小荷葉遮光打盹 -----
    elif state == "jelly_gaze":      # 坐著抬頭看旁邊的發光水母玩偶，眼睛跟著觸手上的光點慢慢移動（瞳孔放大）
        dy, legs = 4, "sit"
        arms = ("rest", "rest")
        eyes = ["lookU", "lookR", "wide", "happy"][i]
        mouth = ["smile", "o", "o", "smile"][i]
        breathe = [0, 1, 0, 1][i]
    elif state == "lotus_watch":     # 趴在小池子邊，看一朵荷花苞慢慢開，開好了開心地笑
        dy, legs = 6, "none"
        arms = ("fwd", "fwd")
        eyes = ["lookR", "lookR", "wide", "happy"][i]
        mouth = ["smile", "smile", "o", "smile"][i]
        tail_dy = [0, 1, 0, 1][i]
    elif state == "leaf_shade":      # 白天太亮（夜行性）：頂一片小荷葉當帽子遮光，瞇著眼慢慢眨
        dy, legs = 4, "sit"
        arms = [("rest", "up"), ("rest", "rest"), ("rest", "rest"), ("rest", "rest")][i]
        eyes = ["half", "closed", "half", "closed"][i]
        breathe = [0, 1, 0, 1][i]
        hide_slots = {"head"}
    # ----- v1.56 小咪：拍水母玩偶的觸手、追自己的影子轉圈、筆電睡到一半被螢幕光照醒 -----
    elif state == "jelly_paw":       # 蹲著盯水母玩偶晃來晃去的觸手，伸前腳拍一下、再拍一下
        dy, legs = 3, "sit"
        arms = [("rest", "rest"), ("rest", "up"), ("rest", "fwd"), ("rest", "up")][i]
        eyes = ["lookR", "wide", "lookR", "wide"][i]
        tail_dy = [0, -1, 0, -1][i]
    elif state == "shadow_chase":    # 地上的影子跟著跑，追著繞圈圈（整隻左右跑）
        legs = ["liftL", "stand", "liftR", "stand"][i]
        arms = [("fwd", "back"), ("down", "fwd"), ("back", "fwd"), ("fwd", "down")][i]
        eyes = ["lookL", "wide", "lookR", "wide"][i]
        dy = [0, -2, 0, -2][i]
        tail_dy = [1, -1, 1, -1][i]
    elif state == "laptop_wake":     # 窩在小筆電上睡覺 → 螢幕亮起來照到臉 → 瞇眼 → 伸手拍一下螢幕
        legs = "none"
        arms = [("none", "none"), ("none", "none"), ("none", "none"), ("none", "fwd")][i]
        dy = 6
        eyes = ["closed", "squeeze", "half", "wide"][i]
        mouth = ["smile", "smile", "o", "o"][i]
        hide_slots = {"hand"}
    # ----- v1.56 齒：牙線跳水板跳進漱口杯、對鏡子練習微笑、用小刷子刷小火車玩偶 -----
    elif state == "floss_dive":      # 站在牙線拉成的跳水板上 → 往下一壓 → 彈起來 → 「噗通」跳進漱口杯只露頭
        dy = [0, 3, -4, 16][i]
        arms = [("up", "up"), ("down", "down"), ("up", "up"), ("none", "none")][i]
        legs = ["stand", "tuck", "tuck", "none"][i]
        eyes = ["open", "closed", "wide", "happy"][i]
        mouth = ["smile", "smile", "o", "tongue"][i]
        hide_slots = {"hand", "neck"} if i == 3 else set()
    elif state == "mirror_smile":    # 對著立鏡練習微笑：歪頭想一想 → 露齒一笑 → 「叮」閃一下
        arms = [("down", "chin"), ("down", "down"), ("down", "thumb"), ("down", "wave")][i]
        eyes = ["lookR", "happy", "squeeze", "happy"][i]
        mouth = ["o", "smile", "tongue", "smile"][i]
    elif state == "brush_train":     # 拿一支小刷子把小火車玩偶刷得亮晶晶
        arms = [("down", "fwd"), ("down", "hold"), ("down", "fwd"), ("down", "wave")][i]
        eyes = ["lookR", "closed", "lookR", "happy"][i]
        mouth = ["smile", "smile", "smile", "tongue"][i]
        hide_slots = {"hand"} if i < 3 else set()
    # ----- v1.56 日常動作（三隻都有）：轉呼拉圈、在小畫板上畫畫 -----
    elif state == "hula_hoop":       # 腰上一個彩色呼拉圈，扭來扭去讓它轉
        arms = ("up", "up")
        eyes = ["happy", "open", "happy", "closed"][i]
        mouth = ["smile", "o", "smile", "tongue"][i]
        dy = [0, -1, 0, -1][i]
    elif state == "paint_easel":     # 站在原創小畫板前面拿畫筆畫畫，最後轉過來秀一張小畫（有太陽和小山）
        arms = [("down", "fwd"), ("down", "hold"), ("down", "fwd"), ("down", "up")][i]
        eyes = ["lookR", "half", "lookR", "happy"][i]
        mouth = ["smile", "o", "smile", "tongue"][i]
        hide_slots = {"hand"} if i < 3 else set()
    # ----- v1.57 大蛇丸：舔荷葉上的水珠、晚上在荷花旁等小飛蟲、裹著羊駝毛毯取暖 -----
    elif state == "drop_lick":       # 守宮會舔水滴喝水：趴低、伸舌頭把荷葉上的水珠舔掉
        dy, legs = 4, "sit"
        arms = ("fwd", "fwd")
        eyes = ["lookR", "lookR", "half", "happy"][i]
        mouth = ["smile", "lick1", "lick2", "smile"][i]
        breathe = [0, 1, 0, 1][i]
    elif state == "bug_wait":        # 夜行性：晚上蹲在荷花旁邊，盯著飛來飛去的小飛蟲，尾巴尖抖一抖，最後一口咬到
        dy = 2
        arms = ("fwd", "fwd")
        eyes = ["lookU", "wide", "lookR", "happy"][i]
        mouth = ["smile", "smile", "o", "chew"][i]
        tail_dy = [0, -2, 2, 0][i]
    elif state == "wool_wrap":       # 冬天怕冷：鑽進羊駝毛毯裡只露出頭，慢慢眨眼（守宮有眼皮）
        dy, legs = 6, "none"
        arms = ("none", "none")
        eyes = ["open", "half", "closed", "half"][i]
        breathe = [0, 1, 0, 1][i]
        hide_slots = {"hand", "neck"}
    # ----- v1.57 小咪：被拉炮嚇一跳、趴在荷葉邊撥水、坐在小帆船頭吹海風 -----
    elif state == "popper_startle":  # 旁邊的拉炮「碰」一聲 → 嚇到跳起來、毛豎起來 → 落地 → 瞪著拉炮
        dy = [0, -5, 0, 0][i]
        legs = ["sit", "tuck", "stand", "stand"][i]
        arms = [("rest", "rest"), ("up", "up"), ("down", "down"), ("down", "fwd")][i]
        eyes = ["lookR", "wide", "wide", "lookR"][i]
        mouth = ["smile", "o", "o", "smile"][i]
        tail_dy = [0, -3, -2, 0][i]
    elif state == "lotus_paddle":    # 趴在小池子邊，伸前腳撥水，撥起小水花
        dy, legs = 6, "none"
        arms = [("fwd", "rest"), ("fwd", "fwd"), ("rest", "fwd"), ("fwd", "fwd")][i]
        eyes = ["lookR", "wide", "lookR", "happy"][i]
        tail_dy = [0, 1, 0, -1][i]
    elif state == "boat_breeze":     # 坐在小帆船的船頭，海風吹過來，瞇著眼好舒服
        dy, legs = 3, "sit"
        arms = ("rest", "rest")
        eyes = ["half", "closed", "half", "happy"][i]
        breathe = [0, 1, 0, 1][i]
        tail_dy = [0, -1, 0, -1][i]
    # ----- v1.57 齒：泡在漱口杯裡游仰式、戴派對帽吹紙捲笛、對著小相機比 YA -----
    elif state == "cup_backstroke":  # 泡在大漱口杯裡，兩隻手輪流往後划（仰式）
        dy, legs = 15, "none"
        arms = [("up", "down"), ("down", "down"), ("down", "up"), ("down", "down")][i]
        eyes = ["happy", "closed", "happy", "closed"][i]
        mouth = ["smile", "tongue", "smile", "tongue"][i]
        hide_slots = {"hand", "neck"}
    elif state == "party_blower":    # 戴尖尖的派對帽，吹紙捲笛：捲起來 → 噗～伸出去 → 縮回來
        arms = [("down", "hold"), ("down", "hold"), ("down", "wave"), ("down", "hold")][i]
        eyes = ["open", "squeeze", "happy", "open"][i]
        mouth = ["o", "o", "o", "smile"][i]
        dy = [0, -1, -2, 0][i]
        hide_slots = {"head"}
    elif state == "peace_photo":     # 對著小相機比 YA：擺好姿勢 → 眨一隻眼 → 喀嚓閃光 → 開心
        arms = [("down", "down"), ("down", "wave"), ("down", "wave"), ("down", "up")][i]
        eyes = ["open", "squeeze", "happy", "happy"][i]
        mouth = ["smile", "tongue", "smile", "tongue"][i]
    # ----- v1.57 日常動作（三隻都有）：拉派對拉炮、跳繩 -----
    elif state == "popper_pull":     # 手拿原創的紅白拉炮 → 拉一下 → 彩色紙花噴出來
        arms = [("down", "hold"), ("down", "fwd"), ("up", "up"), ("down", "wave")][i]
        eyes = ["lookR", "squeeze", "happy", "happy"][i]
        mouth = ["smile", "o", "tongue", "smile"][i]
        hide_slots = {"hand"} if i < 2 else set()
    elif state == "jump_rope":       # 跳繩：繩子甩到頭上 → 跳起來從腳底下過
        dy = [0, -5, 0, -5][i]
        legs = ["stand", "tuck", "stand", "tuck"][i]
        arms = ("fwd", "fwd")
        eyes = ["open", "happy", "open", "happy"][i]
        mouth = ["smile", "tongue", "smile", "o"][i]
        hide_slots = {"hand"}
    # ----- v1.58 大蛇丸：白天鑽進小帳篷只露尾巴睡覺、趴在羊駝玩偶上取暖、晚上看流星 -----
    elif state == "tent_nap":        # 夜行性：白天鑽進小帳篷睡覺，只有胖尾巴露在門外，跟著呼吸一起一伏
        eyes = "closed"
        breathe = [0, 1, 1, 0][i]
        tail_dy = [0, 1, 1, 0][i]
        hide_slots = {"hand", "neck", "eyes", "head"}
    elif state == "alpaca_plush":    # 冬天：趴在大大的羊駝玩偶捲毛上取暖，慢慢眨眼（守宮有眼皮）
        dy, legs = 8, "none"
        arms = ("rest", "rest")
        eyes = ["half", "closed", "closed", "half"][i]
        breathe = [0, 1, 1, 0][i]
        hide_slots = {"hand"}
    elif state == "star_watch":      # 夜行性：晚上坐著抬頭看，一顆流星劃過去，眼睛一亮
        dy, legs = 3, "sit"
        arms = ("rest", "rest")
        eyes = ["lookU", "lookU", "wide", "happy"][i]
        mouth = ["smile", "smile", "o", "smile"][i]
        tail_dy = [0, 0, -1, 0][i]
    # ----- v1.58 小咪：鑽進帳篷門簾只露尾巴、拍飄過去的肥皂泡、把毛線球推下桌 -----
    elif state == "tent_tail":       # 鑽進帳篷門簾裡，只露出尾巴甩來甩去
        tail_dy = [-3, 2, -2, 3][i]
        hide_slots = {"hand", "neck", "eyes", "head"}
    elif state == "bubble_swat":     # 肥皂泡飄過來 → 盯著 → 跳起來用前腳拍 → 啵！破掉愣住
        dy = [0, 0, -4, 0][i]
        legs = ["stand", "stand", "tuck", "stand"][i]
        arms = [("down", "down"), ("down", "fwd"), ("up", "up"), ("down", "down")][i]
        eyes = ["lookU", "wide", "wide", "lookR"][i]
        mouth = ["smile", "smile", "o", "o"][i]
        tail_dy = [0, -2, -3, 0][i]
    elif state == "yarn_push":       # 小桌子上的毛線球：盯著 → 前腳慢慢推 → 掉下去 → 探頭看它掉
        arms = [("down", "down"), ("down", "fwd"), ("down", "fwd"), ("down", "down")][i]
        eyes = ["lookR", "lookR", "half", "lookR"][i]
        mouth = ["smile", "smile", "smile", "o"][i]
        dy = [0, 0, 0, 1][i]
        tail_dy = [0, -1, -2, 0][i]
    # ----- v1.58 齒：喝熱可可留奶泡鬍子趕快擦掉、戴羊駝毛線帽在雪地踩腳印、對流星許願 -----
    elif state == "cocoa_wipe":      # 捧著熱可可喝一口 → 嘴巴上一圈奶泡鬍子 → 怕蛀牙趕快擦 → 乾淨了
        arms = [("down", "hold"), ("down", "hold"), ("down", "rub_nose"), ("down", "down")][i]
        eyes = ["happy", "wide", "squeeze", "happy"][i]
        mouth = ["o", "smile", "smile", "smile"][i]
        hide_slots = {"hand"} if i < 2 else set()
    elif state == "snow_steps":      # 戴羊駝毛線帽在雪地上走，一步一個小腳印
        legs = ["liftL", "stand", "liftR", "stand"][i]
        arms = [("fwd", "back"), ("down", "down"), ("back", "fwd"), ("down", "down")][i]
        dy = [0, -1, 0, -1][i]
        eyes = ["happy", "open", "happy", "lookR"][i]
        hide_slots = {"head"}
    elif state == "star_wish":       # 看到流星 → 雙手合起來閉眼許願 → 許完願開心
        arms = ("fwd", "fwd")
        eyes = ["lookU", "closed", "closed", "happy"][i]
        mouth = ["o", "smile", "smile", "tongue"][i]
    # ----- v1.58 日常動作（三隻都有）：烤棉花糖、伸展操 -----
    elif state == "roast_mallow":    # 蹲在小營火旁邊烤棉花糖 → 烤得金黃 → 吹一吹 → 吃掉
        dy, legs = 4, "sit"
        arms = ("down", "hold")
        eyes = ["lookR", "lookR", "squeeze", "happy"][i]
        mouth = ["smile", "smile", "o", "chew"][i]
        hide_slots = {"hand"}
    elif state == "warmup":          # 伸展操：兩手往上伸 → 往左彎 → 往右彎 → 放下來
        arms = [("up", "up"), ("up", "down"), ("down", "up"), ("down", "down")][i]
        eyes = ["closed", "happy", "happy", "open"][i]
        mouth = ["o", "smile", "smile", "smile"][i]
        dy = [-1, 0, 0, 0][i]
    sway = i % 2 if state in ("drag", "shiver") else 0

    Y = lambda y: y + dy
    F = lambda y: y + fdy

    # ---------- tail (fat, ringed, out to the left, behind the body) ----------
    ty = tail_dy
    T = Y if fdy else (lambda y: y)
    if not tex:
        behind_props(d, state, i, Y, cat, tooth)
    if cat and not no_tail:
        # long black tail curling up on the left
        pts = [(24, Y(50)), (16, Y(51) + ty), (10, Y(47) + ty), (7, Y(40) + ty), (8, Y(33) + ty), (11, Y(29) + ty)]
        puffed = state == "puff" and i in (1, 2)                       # 炸毛時尾巴變粗
        d.line(pts, fill=CB, width=9 if puffed else 5, joint="curve")
        d.ellipse((6, Y(25) + ty, 16, Y(34) + ty) if puffed else (8, Y(27) + ty, 14, Y(32) + ty), fill=CB)
        d.line([(9, Y(41) + ty), (9, Y(35) + ty)], fill=CBL)
    if not cat and not tooth and not no_tail:
      tail = [(24, Y(46)), (17, Y(47)), (11, Y(50) + ty), (6, T(54) + ty), (2, T(58) + ty), (1, T(61)),
            (6, T(62)), (13, T(61)), (19, Y(59)), (26, Y(57))]
      d.polygon(tail, fill=TBLUE)
      tmask = Image.new("L", (N, N), 0)
      ImageDraw.Draw(tmask).polygon(tail, fill=255)
      rings = Image.new("RGBA", (N, N), (0, 0, 0, 0))
      rd = ImageDraw.Draw(rings)
      for x in range(3, 26, 5):
          rd.polygon([(x, 0), (x + 1, 0), (x + 3, N), (x + 2, N)], fill=TBAND)
      im.paste(rings, (0, 0), Image.composite(rings.getchannel("A"), Image.new("L", (N, N), 0), tmask))
      d = ImageDraw.Draw(im)
      for x, yy in ((9, 57), (15, 53), (5, 60)):
          d.point((x, T(yy) + ty), fill=WHITE)

    # ---------- 披在身體後面的東西：斗篷、箭袋 ----------
    lying = state in ("nap", "lounge")                 # 躺著蓋被子：背後的斗篷、箭袋、耳機線都收進被子裡
    if not tex and not tooth and outfit == "cloak" and not lying:
        d.polygon([(18, Y(33)), (46, Y(33)), (52, Y(56)), (12, Y(56))], fill=CAPE)
        d.line([(12, Y(56)), (52, Y(56))], fill=CAPED)
        d.line([(13, Y(54)), (17, Y(36))], fill=CAPEL)            # 內襯從邊邊露出來
        d.line([(51, Y(54)), (47, Y(36))], fill=CAPEL)
    if not tex and not tooth and outfit == "night" and not lying:      # 夜行斗篷：深藍、長到腳邊，上面有小星點
        d.polygon([(17, Y(32)), (47, Y(32)), (54, Y(58)), (10, Y(58))], fill=NIGHT)
        d.line([(10, Y(58)), (54, Y(58))], fill=NIGHTD)
        d.line([(11, Y(56)), (16, Y(35))], fill=NIGHTL)
        d.line([(53, Y(56)), (48, Y(35))], fill=NIGHTL)
        for sx_, sy_ in ((13, 48), (51, 44), (15, 54), (50, 53)):
            d.point((sx_, Y(sy_)), fill=SILVER)
    if not tex and not tooth and outfit == "ranger" and not lying:
        d.polygon([(43, Y(26)), (48, Y(23)), (54, Y(40)), (49, Y(43))], fill=LEATHD)   # 斜背的箭袋
        d.line([(44, Y(27)), (49, Y(24))], fill=LEATHL)
        for fx_, col in ((45, FUR), (47, SCARF), (49, FUR)):           # 露出來的羽毛（原創配色）
            d.line([(fx_, Y(24)), (fx_ - 1, Y(19))], fill=col, width=2)
            d.point((fx_ - 1, Y(18)), fill=col)

    # ---------- legs ----------
    LEG = CB if cat else (TW if tooth else FOOT)
    PAW = CW if cat else (TW if tooth else FOOT)

    def leg(x, kind, side):
        top = Y(52)
        if kind == "none":                          # 腳收起來（香箱坐、躲在紙箱裡）
            return
        if tooth:                                   # two round root-feet
            if kind == "sit":
                d.ellipse((x - 9 + side, Y(48), x + 9 + side, Y(58)), fill=TW)
                return
            foot_y = {"stand": F(62), "lift": F(59), "tuck": Y(58), "dangle": Y(62),
                      "spread": Y(61), "hang": Y(60)}.get(kind, F(62))
            xx = x + (2 * side if kind == "spread" else 0) + (sway * side if kind == "dangle" else 0)
            # a tooth root: wide at the top, getting narrower, rounded tip
            d.polygon([(x - 9, Y(44)), (x + 9, Y(44)), (xx + 6, foot_y - 4), (xx - 6, foot_y - 4)], fill=TW)
            d.ellipse((xx - 6, foot_y - 8, xx + 6, foot_y), fill=TW)
            d.line([(x + 6, Y(47)), (xx + 4, foot_y - 3)], fill=TS)
            return
        if kind == "stand":
            foot_y = F(60)
        elif kind == "lift":
            foot_y = F(58)
        elif kind in ("tuck", "hang"):
            foot_y = Y(58)
        elif kind == "dangle":
            foot_y = Y(61)
            x += sway * side
        elif kind == "spread":
            x += 3 * side
            foot_y = Y(59)
        elif kind == "sit":
            d.ellipse((x - 3, Y(53), x + 3, Y(57)), fill=PAW)
            d.line([(x - 2 + side, Y(57)), (x + 2 + side, Y(57))], fill=PAW)
            return
        d.rectangle((x - 2, top, x + 2, foot_y), fill=LEG)
        if outfit == "dune" and kind != "dangle" and foot_y - 3 > top:     # 沙丘頭巾裝的寬褲（褲管束在腳踝上面）
            d.rectangle((x - 3, top, x + 3, foot_y - 2), fill=SAND)
            d.line([(x - 3, foot_y - 2), (x + 3, foot_y - 2)], fill=TERRA)
            d.line([(x + 2 * side, top + 1), (x + 2 * side, foot_y - 3)], fill=SANDD)
        if cat:
            d.rectangle((x - 2, foot_y - 1, x + 2, foot_y + 1), fill=PAW)   # white socks
        if kind == "dangle":
            d.point([(x - 1, foot_y + 1), (x + 1, foot_y + 1)], fill=PAW)
        elif cat:
            d.line([(x - 3, foot_y + 1), (x + 3, foot_y + 1)], fill=PAW)     # round paw
        else:
            # foot with toes pointing outward
            d.line([(x - 2, foot_y + 1), (x + 2, foot_y + 1)], fill=FOOT)
            d.point([(x + 3 * side, foot_y + 1), (x + 3 * side, foot_y), (x - 3 * side, foot_y + 1)], fill=FOOT)

    lk = {"liftL": ("lift", "stand"), "liftR": ("stand", "lift"),
          "crossed": ("hang", "none")}.get(legs, (legs, legs))       # 翹腳：上面那隻腳等身體畫好再畫在前面
    if not tex:
        leg(22 if tooth else 26, lk[0], -1)
        leg(42 if tooth else 38, lk[1], +1)

    # ---------- body ----------
    b = breathe
    body_box = (18 - b, Y(30), 46 + b, Y(57))
    bmask = Image.new("L", (N, N), 0)
    if tooth:
        # one piece from the cusps down to the roots
        bm = ImageDraw.Draw(bmask)
        bm.ellipse((4 - b, Y(3), 35, Y(28)), fill=255)             # two round cusps with a dip between
        bm.ellipse((29, Y(3), 60 + b, Y(28)), fill=255)
        bm.rounded_rectangle((4 - b, Y(14), 60 + b, Y(42)), radius=15, fill=255)
        bm.ellipse((6 - b, Y(26), 58 + b, Y(52)), fill=255)        # round, chubby lower body
    else:
        ImageDraw.Draw(bmask).ellipse(body_box, fill=255)
    pat = Image.new("RGBA", (N, N), CB if cat else (TW if tooth else BASE))
    pd = ImageDraw.Draw(pat)
    if cat:
        pd.ellipse((21, Y(33), 29, Y(40)), fill=CBL)    # soft shine on black fur
    if tooth:
        if not tex:
            pd.ellipse((50, Y(4), 72, Y(64)), fill=TS)    # light shade down the right side
        pd.line([(32, Y(4)), (32, Y(7))], fill=TS)        # little groove at the dip
    # brown bands down both sides with white dotted patches (like the photos)
    if not cat and not tooth:
      pd.rectangle((0, 0, 23, N), fill=BAND)
      pd.rectangle((41, 0, N, N), fill=BAND)
      pd.ellipse((16, Y(38), 24, Y(46)), fill=LIGHT)
      pd.ellipse((40, Y(40), 48, Y(48)), fill=LIGHT)
      pd.ellipse((17, Y(48), 24, Y(54)), fill=LIGHT)
      for x, yy in ((19, 41), (21, 44), (18, 50), (21, 52), (43, 43), (45, 46), (42, 51), (44, 36), (20, 35)):
          pd.point((x, Y(yy)), fill=DOT)
    im.paste(pat, (0, 0), bmask)
    d = ImageDraw.Draw(im)
    if tooth:
        pass
    elif cat:
        d.ellipse((24, Y(33), 40, Y(56)), fill=CW)           # white chest & belly
        d.line([(27, Y(50)), (37, Y(50))], fill=CWS)
    else:
        d.ellipse((24, Y(36), 40, Y(56)), fill=BELLY)
        for x, yy in ((29, 42), (35, 45), (31, 50)):
            d.point((x, Y(yy)), fill=(226, 208, 215, 255))

    # ---------- clothes ----------
    if outfit in ("short", "long"):
        main, dark = (TEE, TEED) if outfit == "short" else (KNIT, KNITD)
        smask = Image.new("L", (N, N), 0)
        sm = ImageDraw.Draw(smask)
        if tooth:
            smask.paste(bmask, (0, 0))
            sm.rectangle((0, 0, N, Y(34)), fill=0)
        else:
            sm.ellipse(body_box, fill=255)
        sm.rectangle((0, min(Y(51), N), N, N), fill=0)         # shirt ends above the hips
        cloth = Image.new("RGBA", (N, N), main)
        cd = ImageDraw.Draw(cloth)
        cd.line([(0, Y(50)), (N, Y(50))], fill=dark)          # hem
        if outfit == "short":
            cd.rectangle((35, Y(40), 39, Y(43)), fill=TEED)    # little pocket
            cd.line([(35, Y(40)), (39, Y(40))], fill=(170, 215, 245, 255))
        else:
            for x in range(20, 46, 3):                         # knit rib at the hem
                cd.point((x, Y(49)), fill=KNITL)
            cd.line([(32, Y(36)), (32, Y(49))], fill=KNITD)    # cable-knit stripe
        im.paste(cloth, (0, 0), smask)
        d = ImageDraw.Draw(im)
    elif outfit in ("cloak", "ranger", "snow", "dune", "night"):
        L, R = (4, 60) if tooth else (18, 46)          # 身體左右邊
        hem = 54 if outfit in ("snow", "dune") else 51  # 毛裘、沙丘長衫比較長
        smask = Image.new("L", (N, N), 0)
        sm = ImageDraw.Draw(smask)
        if tooth:
            smask.paste(bmask, (0, 0))
            sm.rectangle((0, 0, N, Y(34)), fill=0)
        else:
            sm.ellipse(body_box, fill=255)
        sm.rectangle((0, min(Y(hem), N), N, N), fill=0)
        main = {"cloak": LINEN, "ranger": LEATH, "snow": COAT, "dune": SAND, "night": NTUNIC}[outfit]
        cloth = Image.new("RGBA", (N, N), main)
        cd = ImageDraw.Draw(cloth)
        cd.line([(0, Y(hem - 1)), (N, Y(hem - 1))],
                fill={"cloak": LINEND, "ranger": LEATHD, "snow": COATD, "dune": TERRA, "night": NIGHTD}[outfit])
        if outfit == "dune":                           # 長衫前面的開襟＋下擺一排赤陶色小點
            cd.line([(32, Y(36)), (32, N)], fill=SANDD)
            for x in range(L + 3, R - 2, 3):
                cd.point((x, Y(hem - 3)), fill=TERRA)
        elif outfit == "night":                        # 深色內衫：中間一條銀色滾邊
            cd.line([(32, 0), (32, N)], fill=NIGHTL)
        if outfit == "ranger":                         # 皮甲中間露出卡其色內衣＋交叉綁繩
            cd.rectangle((30, 0, 34, N), fill=KHAKI)
            for yy in range(37, 49, 3):
                cd.line([(30, Y(yy)), (34, Y(yy + 2))], fill=STRAP)
                cd.line([(34, Y(yy)), (30, Y(yy + 2))], fill=STRAP)
            for x in range(L + 2, R - 1, 3):           # 縫線
                cd.point((x, Y(hem - 2)), fill=LEATHL)
        elif outfit == "snow":                         # 大衣中線＋木頭扣子
            cd.line([(32, 0), (32, N)], fill=COATD)
            for yy in (40, 44, 48):
                cd.line([(31, Y(yy)), (34, Y(yy))], fill=WOOD)
        im.paste(cloth, (0, 0), smask)
        d = ImageDraw.Draw(im)
        if outfit == "cloak":
            if tooth:                                  # 齒：斗篷從兩邊肩膀垂下來
                d.polygon([(L, Y(34)), (L + 12, Y(34)), (L + 8, Y(50)), (L + 2, Y(48))], fill=CAPE)
                d.polygon([(R, Y(34)), (R - 12, Y(34)), (R - 8, Y(50)), (R - 2, Y(48))], fill=CAPE)
                d.line([(L + 12, Y(34)), (L + 8, Y(50))], fill=CAPEL)
                d.line([(R - 12, Y(34)), (R - 8, Y(50))], fill=CAPEL)
            else:                                      # 披在肩上的部分
                d.polygon([(17, Y(34)), (25, Y(34)), (21, Y(48)), (17, Y(46))], fill=CAPE)
                d.polygon([(47, Y(34)), (39, Y(34)), (43, Y(48)), (47, Y(46))], fill=CAPE)
                d.line([(25, Y(34)), (21, Y(48))], fill=CAPEL)
                d.line([(39, Y(34)), (43, Y(48))], fill=CAPEL)
            sy = 37 if tooth else 36                   # 紅圍巾＋垂下來的一角
            d.rounded_rectangle((L + 8 if tooth else 22, Y(sy), R - 8 if tooth else 42, Y(sy + 2)), radius=1, fill=SCARF)
            kx = R - 14 if tooth else 37
            d.polygon([(kx - 1, Y(sy + 1)), (kx + 2, Y(sy + 1)), (kx + 3, Y(sy + 10)), (kx + 1, Y(sy + 9)), (kx - 1, Y(sy + 11))], fill=SCARF)
            d.line([(kx + 1, Y(sy + 3)), (kx + 1, Y(sy + 8))], fill=SCARFD)
            d.ellipse((kx - 1, Y(sy), kx + 3, Y(sy + 3)), fill=SCARFD)
            cx_ = L + 10 if tooth else 21               # 肩膀上的古銅扣環
            d.ellipse((cx_ - 2, Y(35), cx_ + 2, Y(39)), fill=BRONZE)
            d.point((cx_ - 1, Y(36)), fill=(255, 236, 170, 255))
            d.line([(L + 13 if tooth else 25, Y(48)), (R - 13 if tooth else 39, Y(48))], fill=CAPED)   # 皮帶
            d.rectangle((31, Y(47), 33, Y(49)), fill=BRONZE)
        elif outfit == "ranger":
            sx0, sy0, sx1, sy1 = (L + 8, 35, R - 8, 49) if tooth else (21, 35, 43, 49)
            d.line([(sx0, Y(sy0)), (sx1, Y(sy1))], fill=STRAP, width=2)          # 斜背帶
            d.rectangle((31, Y(41), 34, Y(44)), fill=BRONZE)
            d.point((32, Y(42)), fill=STRAP)
            d.line([(L + 6 if tooth else 20, Y(49)), (R - 6 if tooth else 44, Y(49))], fill=STRAP, width=2)   # 腰帶
            d.rectangle((31, Y(48), 33, Y(50)), fill=BRONZE)
            px0 = L + 8 if tooth else 19                # 腰包
            d.rectangle((px0, Y(46), px0 + 5, Y(51)), fill=LEATHD)
            d.line([(px0, Y(47)), (px0 + 5, Y(47))], fill=STRAP)
            d.point((px0 + 2, Y(48)), fill=BRONZE)
        elif outfit == "dune":                         # 赤陶色寬腰帶，打結的帶子垂下來
            d.rectangle((L + 6 if tooth else 19, Y(45), R - 6 if tooth else 45, Y(47)), fill=TERRA)
            d.line([(L + 6 if tooth else 19, Y(47)), (R - 6 if tooth else 45, Y(47))], fill=TERRAD)
            kx = L + 12 if tooth else 24
            d.polygon([(kx, Y(46)), (kx + 3, Y(46)), (kx + 2, Y(53)), (kx - 1, Y(52))], fill=TERRA)
            d.line([(kx + 1, Y(48)), (kx + 1, Y(51))], fill=TERRAD)
            d.line([(L + 9 if tooth else 23, Y(36)), (32, Y(41)), (R - 9 if tooth else 41, Y(36))], fill=SANDL)   # 領口
        elif outfit == "night":                        # 斗篷從肩膀披下來，銀色星星扣（四角星，原創）
            if tooth:
                d.polygon([(L, Y(34)), (L + 13, Y(34)), (L + 9, Y(52)), (L + 1, Y(50))], fill=NIGHT)
                d.polygon([(R, Y(34)), (R - 13, Y(34)), (R - 9, Y(52)), (R - 1, Y(50))], fill=NIGHT)
                d.line([(L + 13, Y(34)), (L + 9, Y(52))], fill=NIGHTL)
                d.line([(R - 13, Y(34)), (R - 9, Y(52))], fill=NIGHTL)
                d.point([(L + 5, Y(42)), (R - 5, Y(45))], fill=SILVER)
            else:
                d.polygon([(17, Y(33)), (26, Y(33)), (22, Y(50)), (17, Y(48))], fill=NIGHT)
                d.polygon([(47, Y(33)), (38, Y(33)), (42, Y(50)), (47, Y(48))], fill=NIGHT)
                d.line([(26, Y(33)), (22, Y(50))], fill=NIGHTL)
                d.line([(38, Y(33)), (42, Y(50))], fill=NIGHTL)
            sy_ = Y(37)
            d.line([(29, sy_), (35, sy_)], fill=SILVER)              # 四角星扣
            d.line([(32, sy_ - 3), (32, sy_ + 3)], fill=SILVER)
            d.point([(31, sy_ - 1), (33, sy_ - 1), (31, sy_ + 1), (33, sy_ + 1)], fill=SILVER)
            d.point((32, sy_), fill=WHITE)
        else:                                          # 毛領、下擺毛邊
            for x in range(L + 6 if tooth else 21, (R - 5 if tooth else 44), 3):
                d.ellipse((x - 2, Y(35), x + 2, Y(39)), fill=FUR)
                d.point((x, Y(38)), fill=FURD)
            for x in range(L + 6 if tooth else 22, (R - 5 if tooth else 43), 3):
                d.ellipse((x - 2, Y(hem - 3), x + 2, Y(hem + 1)), fill=FUR)
                d.point((x + 1, Y(hem)), fill=FURD)

    # ---------- 翹腳：右腳跨到左腳上面（坐著的時候大腿在肚子前面，所以畫在衣服上面）----------
    if legs == "crossed" and not tex:
        if tooth:
            fx, fy = 15, Y(53) + bob
            outlined_line(d, [(42, Y(46)), (31, Y(49)), (fx + 3, fy)], TW, 9, TOUT)
            d.ellipse((fx - 5, fy - 5, fx + 5, fy + 4), fill=TW, outline=TOUT)
            d.line([(36, Y(50)), (fx + 4, fy + 3)], fill=TS)
        else:
            fx, fy = 20, Y(55) + bob
            outlined_line(d, [(38, Y(49)), (29, Y(52)), (fx + 2, fy)], LEG, 4, OUT_CAT if cat else OUT)
            if cat:                                           # 白襪子
                d.ellipse((fx - 2, fy - 2, fx + 3, fy + 2), fill=CW, outline=OUT_CAT)
            else:                                             # 守宮的腳趾張開
                d.ellipse((fx - 2, fy - 2, fx + 3, fy + 2), fill=FOOT, outline=OUT)
                d.point([(fx - 3, fy - 2), (fx - 3, fy + 1), (fx - 1, fy + 3)], fill=FOOT)

    if tooth:
        # ---------- face (the body is already drawn as one piece) ----------
      if not back:
          for ex in (26, 38):
              ey = Y(20)
              if eyes == "open":                                   # big black eyes looking up
                  d.ellipse((ex - 3, ey - 4, ex + 3, ey + 4), fill=TEYE)
                  d.rectangle((ex - 1, ey - 3, ex + 1, ey - 2), fill=WHITE)
                  d.point((ex + 1, ey + 2), fill=(120, 130, 150, 255))
              elif eyes == "blink":
                  d.line([(ex - 3, ey), (ex + 3, ey)], fill=TEYE)
              elif eyes == "closed":
                  d.line([(ex - 3, ey + 1), (ex + 3, ey + 1)], fill=TEYE)
                  d.point([(ex - 3, ey), (ex + 3, ey)], fill=TEYE)
              elif eyes == "wide":
                  d.ellipse((ex - 3, ey - 4, ex + 3, ey + 4), fill=TEYE)
                  d.rectangle((ex - 2, ey - 3, ex - 1, ey - 2), fill=WHITE)
              elif eyes == "happy":
                  d.point([(ex - 3, ey + 1), (ex - 2, ey), (ex - 1, ey - 1), (ex, ey - 1),
                           (ex + 1, ey - 1), (ex + 2, ey), (ex + 3, ey + 1)], fill=TEYE)
              elif eyes in LOOK:
                  ox, oy = LOOK[eyes]
                  d.ellipse((ex - 3 + ox, ey - 4 + oy, ex + 3 + ox, ey + 4 + oy), fill=TEYE)
                  hx0 = ex - 1 + 2 * ox
                  d.rectangle((hx0, ey - 3 + oy, hx0 + 1, ey - 2 + oy), fill=WHITE)
              elif eyes == "half":
                  d.chord((ex - 3, ey - 4, ex + 3, ey + 4), 0, 180, fill=TEYE)
                  d.line([(ex - 3, ey), (ex + 3, ey)], fill=TEYE)
              elif eyes == "squeeze":
                  squeeze_eye(d, ex, ey, ex < 32, TEYE)
          my = Y(27)
          if eyes == "happy" or mouth == "tongue":                 # big open smile with pink inside
              d.polygon([(25, my - 1), (39, my - 1), (36, my + 4), (32, my + 6), (28, my + 4)], fill=TEYE)
              d.polygon([(27, my + 1), (37, my + 1), (35, my + 4), (32, my + 5), (29, my + 4)], fill=(240, 150, 180, 255))
          elif mouth == "smile":
              d.line([(29, my), (30, my + 1), (34, my + 1), (35, my)], fill=TEYE)
          elif mouth == "puff":                                    # 嘴裡含著水，臉頰鼓起來
              d.line([(31, my + 1), (33, my + 1)], fill=TEYE)
              for cx_ in (19, 45):
                  d.ellipse((cx_ - 4, my - 4, cx_ + 4, my + 3), fill=(250, 214, 222, 255))
                  d.point((cx_ - 1, my - 2), fill=WHITE)
          elif mouth == "chew":                                    # 嚼嚼
              d.line([(28, my + 1), (30, my), (32, my + 2), (34, my), (36, my + 1)], fill=TEYE)
              d.ellipse((40, my - 3, 46, my + 2), fill=(250, 214, 222, 255))
          else:
              d.ellipse((30, my - 1, 34, my + 3), fill=TEYE)
    elif cat:
        # ---------- head (tuxedo cat) ----------
        for ear, inner in (([(14, Y(16)), (17, Y(3)), (28, Y(9))], [(17, Y(13)), (18, Y(6)), (24, Y(10))]),
                           ([(50, Y(16)), (47, Y(3)), (36, Y(9))], [(47, Y(13)), (46, Y(6)), (40, Y(10))])):
            d.polygon(ear, fill=CB)
            d.polygon(inner, fill=CPINK)
        hb = (13, Y(6), 51, Y(33))
        d.ellipse(hb, fill=CB)
        d.ellipse((22, Y(8), 31, Y(12)), fill=CBL)                     # shine
        # white blaze between the eyes + white muzzle and chin
        d.polygon([(31, Y(9)), (33, Y(9)), (37, Y(22)), (27, Y(22))], fill=CW)
        d.ellipse((19, Y(20), 45, Y(34)), fill=CW)
        d.line([(24, Y(32)), (40, Y(32))], fill=CWS)
        for ex in (23, 41):
            ey = Y(19)
            if eyes == "open":
                d.ellipse((ex - 4, ey - 4, ex + 4, ey + 4), fill=CIRIS)
                d.ellipse((ex - 1, ey - 3, ex + 1, ey + 3), fill=EYE)      # vertical pupil
                d.point([(ex - 2, ey - 2), (ex - 2, ey - 1)], fill=WHITE)
            elif eyes == "blink":
                d.ellipse((ex - 4, ey - 1, ex + 4, ey + 2), fill=CIRIS)
                d.line([(ex - 4, ey), (ex + 4, ey)], fill=EYE)
            elif eyes == "closed":
                d.line([(ex - 3, ey + 1), (ex + 3, ey + 1)], fill=CLID)
                d.point([(ex - 4, ey), (ex + 4, ey)], fill=CLID)
            elif eyes == "wide":
                d.ellipse((ex - 5, ey - 5, ex + 5, ey + 5), fill=CIRIS)
                d.ellipse((ex - 3, ey - 3, ex + 3, ey + 3), fill=EYE)      # big round pupils
                d.rectangle((ex - 2, ey - 3, ex - 1, ey - 2), fill=WHITE)
            elif eyes == "happy":
                d.point([(ex - 3, ey + 1), (ex - 2, ey), (ex - 1, ey - 1), (ex, ey - 1),
                         (ex + 1, ey - 1), (ex + 2, ey), (ex + 3, ey + 1)], fill=CLID)
            elif eyes in LOOK:
                ox, oy = LOOK[eyes]
                d.ellipse((ex - 4, ey - 4, ex + 4, ey + 4), fill=CIRIS)
                d.ellipse((ex - 1 + 2 * ox, ey - 3 + oy, ex + 1 + 2 * ox, ey + 3 + oy), fill=EYE)
                d.point((ex - 2 + ox, ey - 2), fill=WHITE)
            elif eyes == "half":                                  # 瞇瞇眼（快睡著）
                d.chord((ex - 4, ey - 4, ex + 4, ey + 4), 0, 180, fill=CIRIS)
                d.rectangle((ex - 1, ey, ex + 1, ey + 3), fill=EYE)
                d.line([(ex - 4, ey), (ex + 4, ey)], fill=CLID)
            elif eyes == "squeeze":
                squeeze_eye(d, ex, ey, ex < 32, CLID)
        d.polygon([(30, Y(23)), (34, Y(23)), (32, Y(25))], fill=CPINK)   # nose
        d.rectangle((22, Y(27), 24, Y(28)), fill=BLUSH)
        d.rectangle((40, Y(27), 42, Y(28)), fill=BLUSH)
        my = Y(26)
        if mouth in ("smile", "tongue"):
            d.point([(32, my), (31, my + 1), (30, my + 1), (29, my), (33, my + 1), (34, my + 1), (35, my)],
                    fill=(70, 50, 56, 255))                             # ω mouth
            if mouth == "tongue":
                d.rectangle((31, my + 2, 33, my + 3), fill=PINKM)
        elif mouth == "yawn":                                           # 打哈欠：嘴巴張大
            d.ellipse((29, my - 1, 35, my + 6), fill=(70, 50, 56, 255))
            d.ellipse((30, my + 2, 34, my + 5), fill=CPINK)
        else:
            d.ellipse((31, my, 33, my + 3), fill=(70, 50, 56, 255))
    else:
        # ---------- head (front view, wide gecko head) ----------
        hb = (13, Y(5), 51, Y(33))
        d.ellipse(hb, fill=BASE)
        hmask = Image.new("L", (N, N), 0)
        ImageDraw.Draw(hmask).ellipse(hb, fill=255)
        hp = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        hd = ImageDraw.Draw(hp)
        hd.rectangle((0, 0, 16, N), fill=BAND)             # brown on both sides of the head
        hd.rectangle((48, 0, N, N), fill=BAND)
        hd.ellipse((24, Y(2), 40, Y(9)), fill=BANDL)        # brown cap on top
        im.paste(hp, (0, 0), Image.composite(hp.getchannel("A"), Image.new("L", (N, N), 0), hmask))
        d = ImageDraw.Draw(im)
        d.ellipse((25, Y(9), 37, Y(13)), fill=LIGHT)         # forehead highlight
        for x, yy in ((21, 11), (43, 11), (27, 15), (37, 15), (19, 15), (45, 15)):
            d.point((x, Y(yy)), fill=DOT)
        # stripes from the eyes outward
        d.line([(14, Y(20)), (17, Y(20))], fill=BANDL, width=2)
        d.line([(47, Y(20)), (50, Y(20))], fill=BANDL, width=2)

        # eyes (big, dark, gecko style); pupils glance toward the walking direction (+x)
        for ex in (23, 41):
            ey = Y(19)
            if eyes == "open":
                d.ellipse((ex - 4, ey - 4, ex + 4, ey + 4), fill=EYER)
                d.ellipse((ex - 3, ey - 3, ex + 3, ey + 3), fill=EYE)
                d.rectangle((ex - 1, ey - 2, ex, ey - 1), fill=WHITE)
                d.point((ex + 2, ey + 2), fill=WHITE)
            elif eyes == "blink":
                d.ellipse((ex - 4, ey - 4, ex + 4, ey + 4), fill=EYER)
                d.line([(ex - 3, ey), (ex + 3, ey)], fill=EYE)
            elif eyes == "closed":
                d.line([(ex - 3, ey + 1), (ex + 3, ey + 1)], fill=EYE)
                d.point([(ex - 4, ey), (ex + 4, ey)], fill=EYE)
            elif eyes == "wide":
                d.ellipse((ex - 5, ey - 5, ex + 5, ey + 5), fill=EYER)
                d.ellipse((ex - 4, ey - 4, ex + 4, ey + 4), fill=EYE)
                d.rectangle((ex - 2, ey - 3, ex - 1, ey - 2), fill=WHITE)
            elif eyes == "happy":
                d.point([(ex - 3, ey + 1), (ex - 2, ey), (ex - 1, ey - 1), (ex, ey - 1),
                         (ex + 1, ey - 1), (ex + 2, ey), (ex + 3, ey + 1)], fill=EYE)
            elif eyes == "half":                                    # 眼皮半閉（守宮真的有眼皮）
                d.ellipse((ex - 4, ey - 4, ex + 4, ey + 4), fill=EYER)
                d.chord((ex - 3, ey - 3, ex + 3, ey + 3), 0, 180, fill=EYE)
                d.line([(ex - 4, ey - 1), (ex + 4, ey - 1)], fill=BANDL)
                d.point((ex - 1, ey + 1), fill=WHITE)
            elif eyes in LOOK:
                ox, oy = LOOK[eyes]
                d.ellipse((ex - 4, ey - 4, ex + 4, ey + 4), fill=EYER)
                d.ellipse((ex - 3 + ox, ey - 3 + oy, ex + 3 + ox, ey + 3 + oy), fill=EYE)
                d.rectangle((ex - 1 + 2 * ox, ey - 2 + oy, ex + 2 * ox, ey - 1 + oy), fill=WHITE)
            elif eyes == "squeeze":
                squeeze_eye(d, ex, ey, ex < 32, EYE)

        d.point([(30, Y(23)), (34, Y(23))], fill=OUT)        # nostrils
        d.rectangle((16, Y(24), 18, Y(25)), fill=BLUSH)
        d.rectangle((46, Y(24), 48, Y(25)), fill=BLUSH)
        my = Y(27)
        if mouth == "yawn":                                         # 大哈欠：嘴巴張好大
            d.ellipse((26, my - 3, 38, my + 6), fill=OUT)
            d.ellipse((28, my, 36, my + 5), fill=PINKM)
            d.line([(29, my - 2), (35, my - 2)], fill=WHITE)
        elif mouth == "lap":                                        # 舌頭伸下去舔水盆裡的水
            d.line([(23, my), (25, my + 1), (39, my + 1), (41, my)], fill=OUT)
            d.line([(32, my + 1), (32, 45)], fill=PINKM, width=2)
            d.point([(31, 46), (33, 46)], fill=(176, 84, 100, 255))
        elif mouth == "bug":                                        # 嘴巴叼著蟋蟀，腳露在外面
            d.line([(23, my), (25, my + 1), (39, my + 1), (41, my)], fill=OUT)
            d.ellipse((36, my - 1, 42, my + 3), fill=CRICK)
            d.line([(41, my + 1), (45, my - 2), (47, my + 2)], fill=CRICKD)
            d.line([(39, my + 3), (41, my + 6)], fill=CRICKD)
        elif mouth in ("smile", "tongue", "lick1", "lick2", "chew"):
            # wide gecko smile
            d.line([(23, my), (25, my + 1), (39, my + 1), (41, my)], fill=OUT)
            d.point([(22, my - 1), (42, my - 1)], fill=OUT)
            if mouth == "tongue":
                d.rectangle((31, my + 2, 33, my + 3), fill=PINKM)
            elif mouth == "lick1":                                  # 舌頭吐出來
                d.rectangle((31, my + 1, 33, my + 4), fill=PINKM)
                d.point([(32, my + 4)], fill=(176, 84, 100, 255))
            elif mouth == "lick2":                                  # 舌頭往上舔嘴唇
                d.line([(32, my + 1), (35, my + 1), (38, my - 1), (39, my - 3)], fill=PINKM, width=2)
                d.point((39, my - 4), fill=(176, 84, 100, 255))
            elif mouth == "chew":                                   # 嘴裡叼著舊皮
                d.polygon([(29, my + 1), (35, my + 1), (36, my + 5), (34, my + 4), (32, my + 7),
                           (30, my + 4), (28, my + 5)], fill=(244, 244, 248, 255))
                d.line([(30, my + 3), (34, my + 3)], fill=(214, 214, 224, 255))
        else:
            d.ellipse((30, my - 1, 34, my + 2), fill=OUT)

    # ---------- 沙丘頭巾（包在頭頂，一角垂在右邊）----------
    if outfit == "dune":
        wmask = Image.new("L", (N, N), 0)
        wm = ImageDraw.Draw(wmask)
        if tooth:
            wmask.paste(bmask, (0, 0))
            wm.rectangle((0, Y(13), N, N), fill=0)
            wm.rectangle((0, 0, N, Y(5)), fill=0)
        else:
            wm.ellipse((13, Y(6) if cat else Y(5), 51, Y(33)), fill=255)
            wm.rectangle((0, Y(13), N, N), fill=0)
        wrap = Image.new("RGBA", (N, N), SAND)
        wd_ = ImageDraw.Draw(wrap)
        for k_, yy in enumerate(range(-2, 16, 4)):                 # 一圈一圈纏起來的布紋
            wd_.line([(0, Y(yy) + 4), (N, Y(yy))], fill=SANDD)
            wd_.line([(0, Y(yy) + 5), (N, Y(yy) + 1)], fill=SANDL)
        wd_.line([(0, Y(12)), (N, Y(12))], fill=TERRA)
        im.paste(wrap, (0, 0), wmask)
        d = ImageDraw.Draw(im)
        tx = 56 if tooth else 47                                    # 垂下來的一角
        d.polygon([(tx - 3, Y(9)), (tx + 1, Y(8)), (tx + 4, Y(18)), (tx + 1, Y(20)), (tx - 1, Y(14))], fill=SAND)
        d.line([(tx, Y(10)), (tx + 2, Y(17))], fill=SANDD)
    # ---------- collar (name printed on it at runtime) ----------
    cx, cy, cw, ch = TOOTH_BAND if tooth else COLLAR_RECT
    d.rounded_rectangle((cx, Y(cy), cx + cw - 1, Y(cy) + ch - 1), radius=2, fill=COLLAR_CAT if cat else (TCOL if tooth else COLLAR))
    d.line([(cx + 1, Y(cy) + ch - 1), (cx + cw - 2, Y(cy) + ch - 1)], fill=COLLARD_CAT if cat else (TCOLD if tooth else COLLARD))

    # ---------- arms ----------
    def arm(sx, kind, side):
        s = (sx, Y(38))
        if kind == "down":
            e, h = (sx + 3 * side, Y(42)), (sx + 4 * side, Y(46))
        elif kind == "fwd":
            e, h = (sx + 3 * side, Y(41)), (sx + 5 * side, Y(43))
        elif kind == "back":
            e, h = (sx + 2 * side, Y(42)), (sx + 2 * side, Y(47))
        elif kind == "rest":
            e, h = (sx + 1 * side, Y(42)), (sx - 2 * side, Y(46))
        elif kind == "up":
            e, h = (sx + 4 * side, Y(35)), (sx + 6 * side + sway * side, Y(30))
        elif kind == "wave":
            e, h = (sx + 4 * side, Y(35)), (sx + (6 + i % 2) * side, Y(29))
        elif kind == "groom_mouth":                             # 爪子舉到嘴邊舔
            e, h = (sx + 4 * side, Y(33)), (sx - 6 * side, Y(28))
        elif kind == "groom_face":                              # 用爪子抹臉
            e, h = (sx + 4 * side, Y(31)), (sx - 3 * side, Y(20))
        elif kind == "groom_ear":                               # 擦到耳朵後面
            e, h = (sx + 5 * side, Y(28)), (sx + 1 * side, Y(12))
        elif kind == "reach":                                   # 手舉高伸懶腰
            e, h = (sx + 5 * side, Y(31)), (sx + 8 * side, Y(23))
        elif kind in ("knead_up", "knead_mid", "knead_dn"):     # 在肚子前面踩踩
            yy = {"knead_up": 43, "knead_mid": 45, "knead_dn": 47}[kind]
            e, h = (sx + 1 * side, Y(yy - 4)), (sx - 5 * side, Y(yy))
        elif kind == "brush":                                   # 拿牙刷左右刷
            h = [(50, Y(45)), (46, Y(47)), (50, Y(45)), (54, Y(43))][i]
            e = (sx + 2 * side, Y(42))
        # ----- v1.28 新的手勢 -----
        elif kind == "none":                                    # 手收起來（香箱坐、紙箱）
            return (sx, Y(44))
        elif kind == "book":                                    # 兩手捧著書
            if tooth:
                e, h = (sx - 5 * side, Y(44)), (sx - 12 * side, Y(43))
            else:
                e, h = (sx + 2 * side, Y(43)), (sx - 3 * side, Y(43))
        elif kind == "chin":                                    # 手托下巴
            e, h = ((sx + 3 * side, Y(37)), (55, Y(30))) if tooth else ((sx + 4 * side, Y(40)), (37, Y(31)))
        elif kind == "rub_nose":                                # 揉鼻子
            e, h = ((sx + 3 * side, Y(36)), (54, Y(27))) if tooth else ((sx + 3 * side, Y(36)), (35, Y(25)))
        elif kind == "brow":                                    # 手放在額頭上眺望
            e, h = ((sx + 4 * side, Y(30)), (57, Y(17))) if tooth else ((sx + 5 * side, Y(30)), (40, Y(14)))
        elif kind == "hold":                                    # 拿著東西在胸前
            e, h = ((sx + 2 * side, Y(44)), (sx - 6 * side, Y(41))) if tooth else ((sx + 3 * side, Y(43)), (sx - 2 * side, Y(40)))
        elif kind == "to_mouth":                                # 拿到嘴邊
            e, h = ((sx + 3 * side, Y(40)), (42, Y(30))) if tooth else ((sx + 4 * side, Y(37)), (37, Y(30)))
        elif kind == "mirror":                                  # 舉著小鏡子
            e, h = ((sx + 2 * side, Y(42)), (48, Y(36))) if tooth else ((sx + 5 * side, Y(36)), (48, Y(30)))
        elif kind in ("scratch_hi", "scratch_lo"):              # 抓貓抓柱
            e = (sx + 5 * side, Y(32) if kind == "scratch_hi" else Y(36))
            h = (53, Y(22)) if kind == "scratch_hi" else (54, Y(30))
        elif kind in ("floss_hi", "floss_lo"):                  # 拉牙線
            e = (sx + 3 * side, Y(33) if kind == "floss_hi" else Y(36))
            h = (sx + 4 * side, Y(25) if kind == "floss_hi" else Y(31))
        elif kind in ("clap_in", "clap_out"):                   # v1.52 拍手：兩手在胸前合起來／張開一點
            hx_ = 32 + (2 if kind == "clap_in" else 7) * side
            h = (hx_, Y(37) if kind == "clap_in" else Y(35))
            e = ((sx + hx_) // 2 + (2 * side if tooth else 0), Y(42) if tooth else Y(41))
        elif kind == "thumb":                                   # v1.52 比讚：手往前伸、大拇指朝上
            e, h = ((sx + 2 * side, Y(40)), (sx - 4 * side, Y(35))) if tooth else ((sx + 4 * side, Y(39)), (sx + 6 * side, Y(35)))
        if cat:                                                # 手臂比身體亮一點、外框更黑，黑貓的手才看得到
            outlined_line(d, [s, e, h], CARM, 3, OUT_CAT)
        else:
            outlined_line(d, [s, e, h], TW if tooth else FOOT, 4 if tooth else 3)
        hx, hy = h
        if kind == "brush":                                     # 牙刷：粉紅握把＋白色刷頭（刷頭貼在身上）
            outlined_line(d, [(hx + 1, hy + 1), (hx - 7, hy - 2)], (240, 120, 150, 255), 2)
            d.rectangle((hx - 12, hy - 5, hx - 6, hy - 2), fill=OUT)
            d.rectangle((hx - 11, hy - 4, hx - 7, hy - 3), fill=WHITE)
            d.line([(hx - 11, hy - 5), (hx - 7, hy - 5)], fill=(150, 210, 240, 255))
        if cat and (kind.startswith(("groom", "knead", "scratch")) or kind in BIG_PAW):
            d.ellipse((hx - 2, hy - 2, hx + 2, hy + 2), fill=CW, outline=OUT_CAT)   # 白色肉球手（有外框）
        elif cat:
            d.ellipse((hx - 1, hy - 1, hx + 1, hy + 1), fill=CW)        # white paw
        d.point([(hx - 1, hy + 1), (hx + 1, hy + 1), (hx + side, hy - 1)], fill=PAW)
        if kind == "thumb":                                     # v1.52 豎起來的大拇指（有外框才看得清楚）
            tcol = CW if cat else (TW if tooth else FOOT)
            d.rectangle((hx - 2, hy - 6, hx + 1, hy - 1), fill=OUT_CAT if cat else (TOUT if tooth else OUT))
            d.rectangle((hx - 1, hy - 5, hx, hy - 1), fill=tcol)
        if outfit == "short":                                   # short sleeve over the shoulder
            mid = ((s[0] + e[0]) // 2, (s[1] + e[1]) // 2)
            outlined_line(d, [s, mid], TEE, 4)
        elif outfit == "long":                                  # long sleeve down to the wrist
            wrist = (e[0] + (h[0] - e[0]) * 2 // 3, e[1] + (h[1] - e[1]) * 2 // 3)
            outlined_line(d, [s, e, wrist], KNIT, 3)
            d.point(wrist, fill=KNITL)
        elif outfit == "ranger":                                # 卡其短袖＋手腕的皮護腕
            mid = ((s[0] + e[0]) // 2, (s[1] + e[1]) // 2)
            outlined_line(d, [s, mid], KHAKI, 4)
            w0 = (e[0] + (h[0] - e[0]) // 3, e[1] + (h[1] - e[1]) // 3)
            w1 = (e[0] + (h[0] - e[0]) * 3 // 4, e[1] + (h[1] - e[1]) * 3 // 4)
            outlined_line(d, [w0, w1], STRAP, 3)
        elif outfit in ("cloak", "snow", "dune", "night"):      # 長袖（毛裘有毛毛袖口）
            wrist = (e[0] + (h[0] - e[0]) * 2 // 3, e[1] + (h[1] - e[1]) * 2 // 3)
            outlined_line(d, [s, e, wrist], SLEEVE[outfit], 3)
            if outfit == "snow":
                d.ellipse((wrist[0] - 2, wrist[1] - 2, wrist[0] + 2, wrist[1] + 2), fill=FUR)
            elif outfit == "dune":
                d.point(wrist, fill=TERRA)
            elif outfit == "night":
                d.point(wrist, fill=SILVER)
            else:
                d.point(wrist, fill=LINEND)
        return h

    if tex:
        return im, dy, {}
    arm(6 if tooth else 21, arms[0], -1)
    anchors["hand"] = list(arm(58 if tooth else 43, arms[1], +1))
    anchors["head"] = [32, Y(9)]
    anchors["eyes"] = [32, Y(20) if tooth else Y(19)]
    anchors["head"] = [32, Y(10) if tooth else Y(9)]
    anchors["neck"] = [32, Y(35)]

    # ---------- 蛻皮：舊皮是一層灰白的膜（項圈不算皮）----------
    if state == "shed" and i < 3:
        m = im.getchannel("A").point(lambda a: 255 if a else 0)
        md = ImageDraw.Draw(m)
        cx0, cy0, cw0, ch0 = COLLAR_RECT
        md.rectangle((cx0, Y(cy0), cx0 + cw0, Y(cy0) + ch0), fill=0)
        if i == 1:
            md.rectangle((0, 0, N, Y(13)), fill=0)               # 頭頂先脫掉了
        elif i == 2:
            md.rectangle((0, 0, N, Y(44)), fill=0)               # 只剩下半身還有舊皮
        old = Image.alpha_composite(im, Image.new("RGBA", (N, N), (246, 246, 252, 140)))
        im = Image.composite(old, im, m)
        d = ImageDraw.Draw(im)
        if i == 1:                                               # 頭頂翹起來的一片皮
            d.polygon([(25, Y(6)), (29, Y(1)), (33, Y(3)), (36, Y(0)), (38, Y(6))], fill=(244, 244, 250, 255))
            d.line([(28, Y(4)), (35, Y(3))], fill=(214, 214, 226, 255))
        elif i == 2:                                             # 下半身的皮邊緣捲起來
            d.line([(18, Y(44)), (46, Y(44))], fill=(214, 214, 226, 255))

    # ---------- accessories ----------
    if acc == "overear":
        CUSH = (246, 232, 214, 255)      # cream padding
        METAL = (196, 200, 210, 255)
        HPD = (196, 96, 24, 255)         # darker orange
        # headband: orange shell with cream padding underneath
        band = (4, Y(-1), 60, Y(38)) if tooth else (10, Y(0), 54, Y(36))
        d.arc(band, 180, 360, fill=HP, width=3)
        d.arc((band[0] + 2, band[1] + 3, band[2] - 2, band[3]), 200, 340, fill=CUSH, width=1)
        d.point([(31, Y(0)), (32, Y(0)), (33, Y(0))], fill=HPA)          # highlight
        for x0, side in (((1, -1), (54, 1)) if tooth else ((7, -1), (48, 1))):
            cx = x0 + 4
            d.rectangle((cx - 1, Y(13), cx + 1, Y(15)), fill=METAL)     # small metal slider
            d.ellipse((x0, Y(14), x0 + 9, Y(28)), fill=HP)             # round, thick ear cup
            d.ellipse((x0 + 1, Y(15), x0 + 8, Y(27)), fill=HP)
            d.arc((x0 + 1, Y(15), x0 + 8, Y(27)), 100, 250, fill=HPA)   # shine
            d.ellipse((x0 + 3, Y(18), x0 + 6, Y(23)), fill=HPD)         # center emblem (plain dot)
            d.point((x0 + 4, Y(19)), fill=HPA)
            inner = x0 + 9 if side < 0 else x0 - 1                      # cushion toward the head
            d.line([(inner, Y(16)), (inner, Y(26))], fill=CUSH, width=2)
    elif acc == "wired":
        for bx in ((5, 59) if tooth else (12, 51)):                       # earbuds
            d.rectangle((bx - 1, Y(21), bx + 1, Y(23)), fill=CABLE)
            d.point((bx, Y(22)), fill=CABLED)
        lx, rx = (5, 59) if tooth else (12, 51)
        d.line([(lx, Y(24)), (lx + 2, Y(30)), (20, Y(36)), (31, Y(41))], fill=CABLE)
        d.line([(rx, Y(24)), (rx - 2, Y(30)), (43, Y(36)), (33, Y(41))], fill=CABLED)
        bottom = GROUND - 1 if not fdy else Y(61)
        if not lying:
            d.line([(32, Y(41)), (33, Y(50)), (42, Y(56)), (50, bottom)], fill=CABLE)
            d.rectangle((50, bottom - 1, 52, bottom), fill=CABLED)      # plug

    # ---------- 擋在前面或拿在手上的道具（畫在外框之前，所以也會有外框）----------
    im = front_props(im, state, i, Y, anchors, cat, tooth)

    # ---------- auto outline ----------
    src = im.load()
    res = im.copy()
    rp = res.load()
    for y in range(N):
        for x in range(N):
            if src[x, y][3] == 0:
                for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + ddx, y + ddy
                    if 0 <= xx < N and 0 <= yy < N and src[xx, yy][3] > 0:
                        rp[x, y] = OUT_CAT if cat else (TOUT if tooth else OUT)
                        break
    if cat and not (state == "box" and Y(29) >= 39) and state not in ("curtain", "tent_tail"):           # 躲在紙箱裡：鬍鬚被箱子擋住
        wd = ImageDraw.Draw(res)
        for y0, y1 in ((Y(26), Y(25)), (Y(28), Y(29))):
            wd.line([(20, y0), (11, y1)], fill=WHISK)
            wd.line([(44, y0), (53, y1)], fill=WHISK)
    res = action_effects(res, state, i, Y, anchors, cat, tooth)
    if state in LIE_STATES:                                     # 躺下來：整張圖轉過去
        res = lie_down(res, anchors, state, i, species)
    for k in hide_slots:
        anchors.pop(k, None)
    return res, dy, anchors


def sparkle(d, x, y, r=2, color=SPARK):
    """四角小星星"""
    d.line([(x - r, y), (x + r, y)], fill=color)
    d.line([(x, y - r), (x, y + r)], fill=color)
    d.point((x, y), fill=WHITE)


def bubble(d, x, y, r=2):
    """泡泡（刷牙泡沫）"""
    d.ellipse((x - r, y - r, x + r, y + r), fill=WHITE, outline=TOUT)
    d.point((x - r + 1, y - r + 1), fill=(200, 232, 250, 255))


def candy(d, cx, cy):
    """原創的包裝糖果：粉紅圓糖＋兩邊扭轉的包裝紙"""
    d.polygon([(cx - 7, cy - 3), (cx - 3, cy), (cx - 7, cy + 3)], fill=(255, 196, 214, 255), outline=TOUT)
    d.polygon([(cx + 7, cy - 3), (cx + 3, cy), (cx + 7, cy + 3)], fill=(255, 196, 214, 255), outline=TOUT)
    d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(240, 90, 130, 255), outline=TOUT)
    d.line([(cx - 1, cy - 2), (cx + 1, cy + 2)], fill=WHITE)


LIE_STATES = {"nap": 90, "lounge": 90, "belly": 180}   # 躺下的動作：整張圖轉幾度（逆時針）


def pixel_heart(d, x, y, col=None):
    """5x4 的小愛心"""
    col = col or HEART
    d.point([(x, y), (x + 1, y), (x + 3, y), (x + 4, y)], fill=col)
    d.line([(x, y + 1), (x + 4, y + 1)], fill=col)
    d.line([(x + 1, y + 2), (x + 3, y + 2)], fill=col)
    d.point((x + 2, y + 3), fill=col)
    d.point((x + 1, y + 1), fill=WHITE)


def music_note(d, x, y, col=NOTE):
    """小音符 ♪"""
    d.line([(x + 2, y), (x + 2, y + 5)], fill=col)
    d.line([(x + 2, y), (x + 4, y + 1)], fill=col)
    d.ellipse((x, y + 4, x + 2, y + 6), fill=col)


def exclaim(d, x, y, col):
    d.line([(x, y), (x, y + 4)], fill=col, width=2)
    d.rectangle((x, y + 6, x + 1, y + 7), fill=col)


def sweat(d, x, y):
    d.polygon([(x + 1, y), (x + 3, y + 3), (x + 2, y + 5), (x, y + 5), (x - 1, y + 3)], fill=(160, 215, 250, 255),
              outline=(70, 110, 160, 255))
    d.point((x + 1, y + 2), fill=WHITE)


def toy_train(d, x, gy, puff=0):
    """v1.55 原創的小火車玩偶：墨綠色圓筒車身、奶油色小駕駛座、黑煙囪、三個紅色小輪子（x＝左邊，gy＝輪子底下）"""
    G, GD = (52, 120, 92, 255), (30, 80, 62, 255)
    for k in range(puff):                                    # 煙囪冒出來的白煙（越上面越大）
        cx, cy, r = x + 11 - k * 2, gy - 18 - k * 4, 2 + k
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(250, 250, 255, 255), outline=(190, 196, 214, 255))
    d.rectangle((x + 9, gy - 15, x + 12, gy - 9), fill=(52, 48, 56, 255), outline=(24, 22, 28, 255))
    d.rounded_rectangle((x + 4, gy - 11, x + 16, gy - 3), radius=3, fill=G, outline=GD)
    d.line([(x + 10, gy - 10), (x + 10, gy - 4)], fill=(236, 192, 90, 255))
    d.rectangle((x, gy - 13, x + 6, gy - 3), fill=(246, 230, 196, 255), outline=(150, 120, 90, 255))
    d.rectangle((x, gy - 13, x + 6, gy - 12), fill=(210, 66, 60, 255))
    for wx in (x + 3, x + 9, x + 14):
        d.ellipse((wx - 2, gy - 4, wx + 2, gy), fill=(210, 66, 60, 255), outline=(140, 36, 36, 255))
    d.point((x + 16, gy - 8), fill=(255, 220, 110, 255))


def plush_jelly(d, cx, top, i=0, glow=0):
    """v1.56 原創的水母玩偶（小）：淡紫色圓傘、兩顆小眼睛、四條胖胖的布觸手，觸手尖的光點輪流亮（glow＝第幾條最亮）"""
    JL_, JLD_, JLL_ = (214, 196, 246, 255), (130, 100, 190, 255), (240, 232, 255, 255)
    d.chord((cx - 7, top, cx + 7, top + 12), 180, 360, fill=JL_, outline=JLD_)
    d.line([(cx - 6, top + 6), (cx + 6, top + 6)], fill=JLD_)
    d.point([(cx - 3, top + 3), (cx + 2, top + 3)], fill=(60, 40, 90, 255))
    d.point((cx - 4, top + 2), fill=JLL_)
    for k, x in enumerate((cx - 5, cx - 2, cx + 1, cx + 4)):
        sw = 1 if (k + i) % 2 else -1
        d.line([(x, top + 7), (x + sw, top + 10), (x, top + 13)], fill=JLD_)
        d.point((x, top + 13), fill=(170, 240, 250, 255) if k == glow % 4 else JLL_)


def behind_props(d, state, i, Y, cat, tooth):
    """畫在角色後面的道具（椅子、暖燈、貓抓柱）"""
    if state in ("chair", "tea"):                            # 原創的木頭椅子＋紅色椅墊
        if tooth:
            xl, xr, seat, top = 1, 62, Y(51), Y(8)
        else:
            xl, xr, seat, top = 9, 55, Y(54), Y(13)
        for x in (xl, xr - 3):                               # 椅背的兩根柱子＋圓頭
            d.rectangle((x, top, x + 3, seat), fill=WOOD)
            d.line([(x + 1, top + 2), (x + 1, seat - 1)], fill=WOODL)
            d.ellipse((x - 1, top - 4, x + 4, top + 1), fill=WOODL)
        d.rectangle((xl, top + 3, xr, top + 6), fill=WOOD)   # 椅背的橫木
        d.rectangle((xl, top + 15, xr, top + 17), fill=WOOD)
        d.rectangle((xl - 1, seat - 2, xr + 1, seat), fill=CUSHN)          # 椅墊
        d.line([(xl, seat - 2), (xr, seat - 2)], fill=CUSHL)
        d.rectangle((xl - 1, seat + 1, xr + 1, seat + 3), fill=WOODL)      # 椅面
        d.line([(xl - 1, seat + 3), (xr + 1, seat + 3)], fill=WOODD)
        for x in (xl, xr - 2):                               # 椅腳
            d.rectangle((x, seat + 4, x + 2, GROUND), fill=WOOD)
        d.line([(xl + 2, GROUND - 4), (xr - 2, GROUND - 4)], fill=WOODD)
    elif state == "bask":                                    # 原創的立燈：燈罩朝下，暖暖的光
        d.ellipse((50, 59, 63, 63), fill=LAMP)
        d.rectangle((57, 9, 58, 60), fill=LAMP)
        d.line([(57, 9), (54, 5)], fill=LAMP, width=2)
        d.polygon([(44, 7), (50, 1), (57, 5), (52, 11)], fill=(214, 90, 70, 255))   # 紅色燈罩
        d.line([(45, 7), (50, 2)], fill=(240, 140, 110, 255))
        d.ellipse((45, 7, 51, 12), fill=GLOW)                 # 燈泡
        d.point((47, 9), fill=WHITE)
        for k, (x0, y0, x1, y1) in enumerate(((44, 13, 38, 19), (48, 14, 46, 21), (41, 10, 34, 13))):
            if (k + i) % 2 == 0:                              # 光線一閃一閃
                d.line([(x0, y0), (x1, y1)], fill=GLOW)
    elif state == "window":                                  # 原創的小窗戶：藍天、白雲、木頭窗框
        d.rectangle((40, 1, 63, 24), fill=(150, 200, 240, 255), outline=WOODD)
        d.ellipse((44, 6 + i % 2, 52, 11 + i % 2), fill=WHITE)
        d.ellipse((49, 4 + i % 2, 56, 10 + i % 2), fill=WHITE)
        d.line([(51, 1), (51, 24)], fill=WOOD, width=2)
        d.line([(40, 12), (63, 12)], fill=WOOD, width=2)
        d.rectangle((38, 24, 63, 26), fill=WOODL)
    elif state == "rain_window":                             # v1.54 下雨天的小窗戶：灰藍色天空、雨滴打在玻璃上流下來
        d.rectangle((36, 1, 63, 30), fill=(120, 140, 166, 255), outline=WOODD)
        for k, (x, y0) in enumerate(((40, 2), (45, 10), (53, 4), (59, 14), (42, 18), (56, 20))):
            yy = 2 + (y0 + i * 4 + k) % 24
            d.line([(x, yy), (x, yy + 3)], fill=(210, 230, 250, 255))       # 雨滴往下流的水痕
            d.point((x, yy + 4), fill=WHITE)
        d.line([(50, 1), (50, 30)], fill=WOOD, width=2)
        d.line([(36, 15), (63, 15)], fill=WOOD, width=2)
        d.rectangle((33, 30, 63, 33), fill=WOODL, outline=WOODD)
    elif state == "snow_pat":                                # v1.54 小咪站著拍的窗戶：深藍色天空、雪花，玻璃上黏了幾片雪花
        d.rectangle((34, 4, 63, 40), fill=(54, 70, 120, 255), outline=WOODD)
        for k, (x, y) in enumerate(((38, 6), (45, 13), (54, 8), (60, 18), (41, 24), (52, 28), (58, 34))):
            yy = 5 + (y + i * 3) % 34
            d.point((x, yy), fill=WHITE)
        for k, (x, y) in enumerate(((40, 30), (47, 20), (56, 26))):     # 黏在玻璃上的大雪花（被拍到的那片會掉下去）
            if k == i % 3 and i >= 1:
                y += 4
            d.point([(x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], fill=(236, 244, 255, 255))
            d.point([(x - 2, y - 2), (x + 2, y + 2), (x - 2, y + 2), (x + 2, y - 2)], fill=(200, 216, 246, 255))
        d.line([(49, 4), (49, 40)], fill=WOOD, width=2)
        d.line([(34, 22), (63, 22)], fill=WOOD, width=2)
        d.rectangle((32, 40, 63, 43), fill=WOODL, outline=WOODD)
    elif state == "door_greet":                              # v1.54 原創的小木門（左邊）：一開始關著，第二格開始打開、門縫透出暖暖的光
        d.rectangle((1, 14, 22, 63), fill=(255, 236, 170, 255) if i >= 1 else WOOD, outline=WOODD)
        if i == 0:
            d.pieslice((1, 4, 22, 24), 180, 360, fill=WOOD, outline=WOODD)
            d.line([(11, 6), (11, 63)], fill=WOODD)
            d.ellipse((16, 38, 19, 41), fill=(236, 196, 90, 255), outline=(160, 120, 40, 255))
        else:                                                # 打開的門板斜斜的（變窄），後面是亮亮的屋子
            d.pieslice((1, 4, 22, 24), 180, 360, fill=(255, 236, 170, 255), outline=WOODD)
            w_ = [0, 9, 6, 6][i]
            d.polygon([(1, 14), (1 + w_, 10), (1 + w_, 60), (1, 63)], fill=WOOD, outline=WOODD)
            d.point((w_ - 1, 38), fill=(236, 196, 90, 255))
        d.rectangle((0, 61, 24, 63), fill=(180, 150, 110, 255))
    elif state == "towel_cape":                              # v1.54 披在頭上的淺藍條紋小毛巾，往後飄（跑起來會鼓起來）
        flap = [0, 3, 1, 4][i]
        pts = [(22, Y(8)), (42, Y(8)), (46 + flap, Y(40)), (8 - flap, Y(44))]
        d.polygon(pts, fill=(170, 214, 240, 255), outline=(90, 140, 180, 255))
        for k in range(4):
            x0 = 24 + k * 5
            d.line([(x0, Y(10)), (x0 - 8 + k * 4 - flap, Y(42))], fill=(250, 250, 255, 255))
    elif state == "hula_hoop":                               # v1.56 呼拉圈後半圈（被身體擋住的那一半）
        cy_ = Y(46) if not tooth else Y(44)
        tl = [0, 2, 0, -2][i]
        d.arc((4, cy_ - 5 + tl, 60, cy_ + 5 - tl), 180, 360, fill=(200, 160, 80, 255), width=2)
    elif state == "shadow_chase":                            # v1.56 地上的影子：跟角色反方向晃，看起來在追它
        sx = [10, 0, -10, 0][i]
        d.ellipse((18 + sx, 58, 46 + sx, 63), fill=(60, 50, 70, 120))
    elif state == "laptop_wake":                             # v1.56 小筆電的螢幕立在後面：第二格開始亮起來
        on = i >= 1
        d.rectangle((10, Y(20), 54, 56), fill=(120, 126, 140, 255), outline=(70, 76, 90, 255))
        d.rectangle((13, Y(23), 51, 53), fill=(200, 236, 255, 255) if on else (50, 56, 70, 255))
        if on:
            for k in range(3):
                d.line([(17, Y(28) + k * 5), (38 - k * 6, Y(28) + k * 5)], fill=(130, 180, 220, 255))
    elif state == "lotus_watch":                             # v1.56 後面的小池子：藍色水面＋一片荷葉
        d.ellipse((0, 46, 63, 63), fill=(110, 180, 230, 255), outline=(70, 130, 190, 255))
        d.ellipse((6, 50, 22, 56), fill=(96, 176, 96, 255), outline=(52, 116, 60, 255))
    elif state == "lotus_paddle":                            # v1.57 後面的小池子＋一片荷葉（右邊）
        d.ellipse((0, 46, 63, 63), fill=(110, 180, 230, 255), outline=(70, 130, 190, 255))
        d.ellipse((42, 50, 60, 57), fill=(96, 176, 96, 255), outline=(52, 116, 60, 255))
        d.line([(51, 53), (58, 51)], fill=(150, 214, 130, 255))
    elif state == "bug_wait":                                # v1.57 夜裡：右上角一彎小月亮
        d.ellipse((50, 0, 60, 10), fill=(255, 236, 160, 255))
        d.ellipse((53, -2, 63, 8), fill=(0, 0, 0, 0))
    elif state == "boat_breeze":                             # v1.57 小帆船的帆（藍白條紋，在角色後面被風吹鼓）
        bulge = [0, 2, 1, 2][i]
        d.line([(10, 8), (10, 52)], fill=WOODD, width=2)
        d.polygon([(12, 10), (12, 46), (30 + bulge, 46), (20 + bulge, 26)], fill=(248, 248, 252, 255), outline=(70, 110, 160, 255))
        for y in (18, 30, 40):
            d.line([(12, y), (12 + (y - 8) // 2 + bulge, y)], fill=(90, 140, 200, 255), width=2)
        d.polygon([(10, 4), (16, 6), (10, 9)], fill=(250, 200, 70, 255))
    elif state == "jump_rope" and i in (0, 2):               # v1.57 繩子甩到頭上（在身體後面）
        ty = Y(-2) if not tooth else Y(-1)
        lx, rx = (6, 58) if tooth else (12, 52)
        d.line([(lx, Y(44)), (lx - 2, Y(20)), (18, ty + 4), (32, ty), (46, ty + 4), (rx + 2, Y(20)), (rx, Y(44))],
               fill=(230, 90, 110, 255), width=1, joint="curve")
    elif state == "alpaca_plush":                            # v1.58 羊駝玩偶的長脖子和頭（右邊）
        PL, PLD, PLO = (246, 236, 218, 255), (214, 196, 170, 255), (170, 150, 120, 255)
        d.rounded_rectangle((48, 22, 58, 52), radius=4, fill=PL, outline=PLO)
        for ex in (49, 57):
            d.polygon([(ex - 2, 16), (ex, 9), (ex + 2, 16)], fill=(236, 220, 196, 255), outline=PLO)
        d.rounded_rectangle((45, 14, 63, 27), radius=5, fill=(236, 220, 196, 255), outline=PLO)
        for cx in (48, 52, 56):
            d.ellipse((cx - 3, 11, cx + 3, 17), fill=(255, 250, 240, 255), outline=PLO)
        d.rectangle((59, 19, 60, 21), fill=(40, 30, 30, 255))
        d.point((62, 23), fill=(90, 60, 60, 255))
        d.ellipse((55, 23, 58, 25), fill=(244, 190, 190, 255))
        d.arc((49, 30, 53, 34), 90, 270, fill=PLD)
        d.arc((49, 38, 53, 42), 90, 270, fill=PLD)
    elif state in ("star_watch", "star_wish"):               # v1.58 夜空：右上角一彎小月亮
        d.ellipse((50, 0, 60, 10), fill=(255, 236, 160, 255))
        d.ellipse((53, -2, 63, 8), fill=(0, 0, 0, 0))
    elif state == "roast_mallow":                            # v1.58 營火後面的兩根小木柴
        d.line([(46, 63), (60, 55)], fill=WOODD, width=2)
        d.line([(62, 63), (48, 55)], fill=WOOD, width=2)
    elif state == "night_patrol":                            # v1.55 夜裡：右上角一彎原創的小月亮，兩邊各一顆小石頭
        d.ellipse((52, 0, 62, 10), fill=(255, 236, 160, 255))
        d.ellipse((55, -2, 65, 8), fill=(0, 0, 0, 0))
    elif state == "rain_door":                               # v1.55 原創的小木屋：門裡面暗暗的（角色在門口）
        d.rectangle((7, 8, 56, 63), fill=(70, 50, 40, 255))
        d.rectangle((10, 11, 53, 63), fill=(96, 70, 52, 255))
    elif state == "snow_window":                             # v1.53 晚上的小窗戶：深藍色天空、雪花一片片往下飄、窗台
        d.rectangle((36, 1, 63, 30), fill=(54, 70, 120, 255), outline=WOODD)
        for k, (x, y) in enumerate(((40, 3), (46, 9), (55, 5), (60, 13), (43, 18), (52, 21), (58, 25), (39, 26))):
            yy = 2 + (y + i * 3) % 27
            d.point((x, yy), fill=WHITE)
            if k % 2:
                d.point([(x - 1, yy), (x + 1, yy), (x, yy - 1), (x, yy + 1)], fill=(220, 230, 250, 255))
        d.line([(50, 1), (50, 30)], fill=WOOD, width=2)
        d.line([(36, 15), (63, 15)], fill=WOOD, width=2)
        d.rectangle((36, 27, 63, 30), fill=(240, 244, 255, 255))       # 窗框下緣積的一點雪
        d.rectangle((33, 30, 63, 33), fill=WOODL, outline=WOODD)
    elif state == "door_wait":                               # v1.53 原創的小木門（左邊）：圓頂、兩片木板、金色門把
        d.rectangle((1, 14, 22, 63), fill=WOOD, outline=WOODD)
        d.pieslice((1, 4, 22, 24), 180, 360, fill=WOOD, outline=WOODD)
        d.line([(11, 6), (11, 63)], fill=WOODD)
        for yy in (24, 40, 56):
            d.line([(3, yy), (20, yy)], fill=WOODL)
        d.ellipse((16, 38, 19, 41), fill=(236, 196, 90, 255), outline=(160, 120, 40, 255))
        d.rectangle((0, 61, 24, 63), fill=(180, 150, 110, 255))          # 門口的小腳踏墊
    elif state == "umbrella_spin" and not tooth:             # v1.53 原創的小紙傘：八片紅白輪流，轉的時候顏色往前跑一格
        paper_umbrella(d, i)
    elif state == "warm_rock":                            # v1.47 扁扁的暖石頭（守宮趴在上面用肚子取暖）
        d.ellipse((4, 54, 60, 66), fill=ROCK)
        d.ellipse((10, 55, 34, 59), fill=ROCKL)
        d.line([(14, 62), (22, 63)], fill=(120, 110, 104, 255))
        d.line([(40, 61), (50, 62)], fill=(120, 110, 104, 255))
        for k, x in enumerate((12, 30, 48)):                 # 石頭表面暖暖的橘色光
            if (k + i) % 2 == 0:
                d.point([(x, 57), (x + 1, 57)], fill=(250, 176, 96, 255))
    elif state == "paper_bag":                               # v1.47 原創的牛皮紙袋（小咪坐在上面）
        d.polygon([(8, 52), (56, 52), (58, 63), (6, 63)], fill=(206, 166, 112, 255))
        d.line([(8, 52), (56, 52)], fill=(236, 204, 150, 255))
        for x in (14, 50):                                   # 紙袋的折痕
            d.line([(x, 53), (x - 1, 62)], fill=(176, 136, 86, 255))
        d.line([(7, 58), (57, 58)], fill=(186, 146, 94, 255))
        d.point([(28, 60), (36, 60)], fill=(160, 120, 72, 255))
    elif state == "moss_nap":                                # v1.50 一團軟軟的綠色苔蘚（守宮窩在上面睡）
        d.ellipse((6, 54, 58, 65), fill=(92, 140, 70, 255))
        d.ellipse((10, 54, 30, 59), fill=(126, 176, 92, 255))
        d.ellipse((36, 55, 52, 59), fill=(126, 176, 92, 255))
        for x in range(9, 56, 5):                             # 苔蘚的小芽
            d.point((x, 54 + (x // 5) % 2), fill=(160, 204, 110, 255))
    elif state == "log_climb":                               # v1.50 一根低低的原創小木頭（橫躺在地上）
        d.rectangle((6, 55, 56, 63), fill=WOOD)
        d.line([(6, 55), (56, 55)], fill=WOODL)
        d.line([(10, 59), (30, 59)], fill=WOODD)
        d.line([(36, 61), (50, 61)], fill=WOODD)
        d.ellipse((52, 54, 60, 63), fill=WOODL, outline=WOODD)     # 切口的年輪
        d.ellipse((55, 57, 57, 60), fill=WOOD)
        d.point([(20, 54), (21, 53)], fill=(110, 170, 90, 255))     # 長出來的小葉子
    elif state == "floss_swing":                             # v1.50 兩條牙線從上面垂下來，下面一塊小木板
        sw_ = [-2, 0, 2, 0][i]
        for x in (14, 50):
            d.line([(x, 0), (x + sw_, Y(52))], fill=(70, 190, 160, 255))
        d.rectangle((12 + sw_, Y(52), 52 + sw_, Y(54)), fill=WOODL, outline=WOODD)
    elif state == "chased":                                  # v1.50 原創的小蛀牙蟲（黑色小圓蟲＋兩根觸角）從後面追過來
        bx = [2, 6, 4, 8][i]
        d.ellipse((bx, 52, bx + 9, 61), fill=(46, 40, 50, 255))
        d.line([(bx + 6, 52), (bx + 9, 48)], fill=(46, 40, 50, 255))
        d.line([(bx + 4, 52), (bx + 5, 48)], fill=(46, 40, 50, 255))
        d.point([(bx + 6, 55), (bx + 8, 55)], fill=(250, 90, 90, 255))
        for k in range(3):
            d.point((bx + 1 + k * 3, 61 + (i + k) % 2), fill=(46, 40, 50, 255))
    elif state == "puddle_look":                             # v1.51 地上一攤小水坑（後面那一半）
        d.ellipse((30, 57, 63, 64), fill=(120, 180, 226, 255), outline=(80, 130, 180, 255))
    elif state == "hide_snack":                              # v1.52 右邊一個打開的小紙箱（後面那一片蓋子）
        d.polygon([(48, 50), (62, 50), (60, 44), (50, 44)], fill=(214, 170, 110, 255), outline=(150, 110, 64, 255))
    elif state == "water_plant":                             # v1.51 原創的小盆栽：陶土盆＋兩片葉子（最後開花）
        px = 54
        d.polygon([(px - 7, 54), (px + 7, 54), (px + 5, 63), (px - 5, 63)], fill=(204, 110, 70, 255), outline=(140, 70, 44, 255))
        d.rectangle((px - 8, 52, px + 8, 55), fill=(220, 128, 84, 255), outline=(140, 70, 44, 255))
        hgt = [0, 1, 2, 4][i]
        d.line([(px, 52), (px, 44 - hgt)], fill=(80, 146, 64, 255))
        d.ellipse((px - 7, 45 - hgt, px - 1, 49 - hgt), fill=(120, 190, 90, 255), outline=(80, 146, 64, 255))
        d.ellipse((px + 1, 46 - hgt, px + 7, 50 - hgt), fill=(120, 190, 90, 255), outline=(80, 146, 64, 255))
        if i == 3:                                           # 開出一朵小黃花
            for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                d.ellipse((px + ox - 2, 40 - hgt + oy - 2, px + ox + 2, 40 - hgt + oy + 2), fill=(255, 236, 120, 255))
            d.point((px, 40 - hgt), fill=(230, 150, 60, 255))
    elif state == "scratch":                                 # 原創的貓抓柱：麻繩纏起來的柱子
        d.rectangle((44, 58, 63, 63), fill=WOOD)
        d.line([(44, 58), (63, 58)], fill=WOODL)
        d.rectangle((48, 10, 58, 58), fill=ROPE)
        for y in range(12, 58, 3):
            d.line([(48, y), (58, y - 2)], fill=ROPED)
        d.rectangle((46, 7, 60, 10), fill=WOODL)
        d.line([(46, 10), (60, 10)], fill=WOODD)


def camp_tent(d, i, flap=False):
    """v1.58 原創的橘白小帳篷：兩邊直直的布牆（左牆在 x=10，讓尾巴露在外面）、尖尖的屋頂、
    中間一片奶油色、下面一個深咖啡色的門；flap=True 時門簾一晃一晃（小咪在裡面動）"""
    O, ORG, CRM, DARK = (170, 100, 40, 255), (244, 170, 70, 255), (250, 240, 220, 255), (90, 62, 48, 255)
    d.polygon([(10, 63), (10, 16), (37, -6), (63, 16), (63, 63)], fill=ORG, outline=O)
    d.polygon([(26, 63), (26, 3), (37, -6), (48, 3), (48, 63)], fill=CRM, outline=O)
    d.line([(10, 16), (37, -6), (63, 16)], fill=(200, 120, 50, 255))
    sway = ([0, 2, -1, 2][i] if flap else 0)
    d.polygon([(31, 63), (37, 40), (43, 63)], fill=DARK)
    d.polygon([(30 + sway, 63), (37, 40), (34 + sway, 63)], fill=(236, 214, 180, 255), outline=O)
    d.polygon([(44 + sway, 63), (37, 40), (40 + sway, 63)], fill=(236, 214, 180, 255), outline=O)
    for x in (14, 58):                                       # 營繩的小木釘
        d.rectangle((x, 61, x + 1, 63), fill=(150, 100, 60, 255))
    d.line([(18, 30), (18, 58)], fill=(220, 140, 60, 255))
    d.line([(56, 30), (56, 58)], fill=(220, 140, 60, 255))


def front_props(im, state, i, Y, anchors, cat, tooth):
    """擋在角色前面、或拿在手上的道具"""
    d = ImageDraw.Draw(im)
    out = OUT_CAT if cat else (TOUT if tooth else OUT)
    skin = CW if cat else (TW if tooth else FOOT)
    hx, hy = anchors.get("hand", (32, 40))
    if state == "read":                                      # 打開的書（封面藍色），第三格翻頁
        x0, x1, y0 = (18, 46, Y(36)) if tooth else (21, 43, Y(36))
        mid = (x0 + x1) // 2
        d.rectangle((x0, y0, x1, y0 + 11), fill=BOOKC, outline=out)
        d.rectangle((x0 + 2, y0 + 1, mid - 1, y0 + 9), fill=PAPER)
        d.rectangle((mid + 1, y0 + 1, x1 - 2, y0 + 9), fill=PAPER)
        d.line([(mid, y0 + 1), (mid, y0 + 10)], fill=PAPERS)
        for yy in range(y0 + 3, y0 + 9, 2):                  # 書上的字（小橫線）
            d.line([(x0 + 4, yy), (mid - 3, yy)], fill=PAPERS)
            if i != 2:
                d.line([(mid + 3, yy), (x1 - 4, yy)], fill=PAPERS)
        if i == 2:                                           # 正在翻的那一頁
            d.polygon([(mid, y0 + 9), (mid, y0 - 3), (mid + 6, y0 - 5), (mid + 6, y0 + 7)], fill=PAPER, outline=out)
        hands = ((18, Y(43)), (46, Y(43))) if tooth else ((24, Y(43)), (40, Y(43)))
        for x, y in hands:                                   # 手指抓著書的兩邊
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=skin, outline=out)
    elif state == "hide":                                    # 原創的躲藏石，上面長一株小草
        d.ellipse((2, 26, 62, 82), fill=ROCK)
        d.ellipse((8, 30, 30, 44), fill=ROCKL)
        d.line([(40, 40), (44, 48), (42, 56)], fill=ROCKD)
        d.line([(16, 52), (22, 56)], fill=ROCKD)
        d.line([(53, 30), (52, 24)], fill=(90, 160, 80, 255))
        d.ellipse((48, 22, 53, 26), fill=(120, 190, 100, 255))
        d.ellipse((52, 24, 57, 28), fill=(120, 190, 100, 255))
    elif state == "box":                                     # 原創的紙箱：兩片蓋子往外翻、中間一條膠帶
        d.polygon([(9, 39), (1, 31), (6, 28), (15, 39)], fill=BOXL)
        d.polygon([(55, 39), (63, 31), (58, 28), (49, 39)], fill=BOXL)
        d.rectangle((9, 39, 55, 63), fill=BOX)
        d.rectangle((9, 39, 55, 41), fill=BOXL)
        d.line([(9, 42), (55, 42)], fill=BOXD)
        d.rectangle((30, 39, 34, 49), fill=TAPE)
        d.line([(14, 58), (22, 58)], fill=BOXD)
        if i == 3:                                           # 兩隻白手搭在箱子邊
            for x in (24, 40):
                d.ellipse((x - 3, 36, x + 3, 41), fill=CW, outline=OUT_CAT)
    elif state == "loaf":                                    # 香箱坐：白色小手收在胸口下面
        for x in (27, 37):
            d.ellipse((x - 3, 58, x + 3, 62), fill=CW, outline=OUT_CAT)
    elif state == "floss":                                   # 牙線：從左手拉到兩個牙尖中間再到右手
        lh = (2, Y(25)) if i % 2 == 0 else (2, Y(31))
        rh = (62, Y(31)) if i % 2 == 0 else (62, Y(25))
        d.line([lh, (32, Y(6)), rh], fill=(70, 190, 160, 255))           # 薄荷綠的牙線
        d.point((32, Y(6)), fill=(150, 230, 210, 255))
    elif state == "gargle":                                  # 藍色漱口杯
        cx, cy = (hx - 2, hy - 6) if i == 0 else (hx - 1, hy - 5)
        d.polygon([(cx - 4, cy - 4), (cx + 4, cy - 4), (cx + 3, cy + 4), (cx - 3, cy + 4)], fill=(110, 170, 230, 255), outline=out)
        d.line([(cx - 3, cy - 3), (cx + 3, cy - 3)], fill=(200, 236, 255, 255))
        d.line([(cx - 2, cy - 1), (cx - 2, cy + 2)], fill=WHITE)
    elif state == "mirror":                                  # 小鏡子：粉紅框＋會反光
        mx, my = hx + 1, hy - 9
        d.line([(hx, hy), (mx, my + 4)], fill=(240, 150, 180, 255), width=2)
        d.ellipse((mx - 5, my - 5, mx + 5, my + 5), fill=(240, 150, 180, 255), outline=out)
        d.ellipse((mx - 3, my - 3, mx + 3, my + 3), fill=MIRROR)
        g = [(-2, 1), (0, -1), (-2, 1), (0, -1)][i]
        d.line([(mx + g[0], my + g[1] + 1), (mx + g[0] + 2, my + g[1] - 1)], fill=WHITE)
    elif state == "apple":                                   # 原創的紅蘋果，越咬越小
        ax, ay = (hx - 1, hy - 5) if i != 1 else (hx - 1, hy - 4)
        layer = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.ellipse((ax - 5, ay - 4, ax + 5, ay + 5), fill=APPLE)
        ld.point((ax - 3, ay - 2), fill=(255, 170, 170, 255))
        ld.line([(ax - 4, ay + 4), (ax + 3, ay + 4)], fill=APPLED)
        mask = layer.getchannel("A")
        bites = {2: [(ax - 9, ay - 3, ax - 2, ay + 3)], 3: [(ax - 9, ay - 3, ax - 2, ay + 3), (ax - 4, ay - 8, ax + 2, ay - 2)]}
        for box in bites.get(i, []):                          # 咬掉的地方露出果肉
            flesh = Image.new("RGBA", (N, N), (0, 0, 0, 0))
            ImageDraw.Draw(flesh).ellipse(box, fill=(252, 240, 200, 255))
            layer.paste(flesh, (0, 0), Image.composite(flesh.getchannel("A"), Image.new("L", (N, N), 0), mask))
        ld = ImageDraw.Draw(layer)
        ld.line([(ax, ay - 4), (ax + 1, ay - 7)], fill=WOOD)  # 梗＋葉子
        ld.ellipse((ax + 1, ay - 8, ax + 4, ay - 6), fill=(110, 180, 90, 255))
        im = Image.alpha_composite(im, layer)
    elif state == "tea":                                     # 白色馬克杯，裡面是熱茶
        cx, cy = (hx - 1, hy - 5) if i != 2 else (hx, hy - 3)
        d.rectangle((cx - 4, cy - 4, cx + 3, cy + 4), fill=TEA, outline=out)
        d.line([(cx - 3, cy - 3), (cx + 2, cy - 3)], fill=(176, 120, 70, 255))     # 茶的顏色
        d.arc((cx + 2, cy - 2, cx + 7, cy + 3), 270, 90, fill=out)                  # 杯子把手
        d.line([(cx - 3, cy + 1), (cx + 2, cy + 1)], fill=(214, 92, 96, 255))       # 杯子上的紅線
        d.line([(cx - 3, cy - 2), (cx - 3, cy + 3)], fill=WHITE)
        d.ellipse((cx - 6, cy + 2, cx - 2, cy + 6), fill=skin, outline=out)        # 抓著杯子的手
    elif state == "drink":                                   # 原創的淺藍色小水盆
        d.ellipse((14, 42, 50, 50), fill=BOWLD, outline=out)
        d.rectangle((16, 46, 48, 58), fill=BOWL)
        d.ellipse((16, 54, 48, 62), fill=BOWL, outline=out)
        d.line([(14, 46), (16, 58)], fill=out)
        d.line([(50, 46), (48, 58)], fill=out)
        d.ellipse((17, 43, 47, 49), fill=WATER)
        d.line([(20, 51), (44, 51)], fill=(150, 180, 214, 255))
        if i in (1, 3):                                      # 舔水的時候水面起漣漪
            d.arc((26, 44, 38, 48), 0, 360, fill=WHITE)
        d.point([(22, 45), (23, 45)], fill=WHITE)
    elif state == "hunt" and i in (0, 1):                    # 原創的小蟋蟀
        cx, cy = (55, 59) if i == 0 else (57, 50)
        d.ellipse((cx - 3, cy - 2, cx + 3, cy + 1), fill=CRICK)
        d.line([(cx - 1, cy), (cx + 2, cy - 3), (cx + 4, cy + 1)], fill=CRICKD)     # 大大的後腳
        d.line([(cx - 3, cy - 1), (cx - 6, cy - 4)], fill=CRICKD)                    # 觸角
        d.line([(cx - 3, cy - 1), (cx - 5, cy - 5)], fill=CRICKD)
        d.point((cx - 2, cy - 1), fill=WHITE)
    elif state == "puff" and i in (1, 2):                    # 炸毛：身體四周冒出尖尖的毛
        spikes = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        sd = ImageDraw.Draw(spikes)
        for cx, cy, rx, ry, a0, a1 in ((32, Y(19), 20, 15, 160, 380), (32, Y(44), 15, 14, -60, 240)):
            for a in range(a0, a1, 22):
                if 60 < a % 360 < 120:                       # 下面（腳那邊）不長
                    continue
                ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                base1 = (cx + (rx - 1) * math.cos(math.radians(a - 9)), cy + (ry - 1) * math.sin(math.radians(a - 9)))
                base2 = (cx + (rx - 1) * math.cos(math.radians(a + 9)), cy + (ry - 1) * math.sin(math.radians(a + 9)))
                tip = (cx + (rx + 4) * ca, cy + (ry + 4) * sa)
                sd.polygon([base1, tip, base2], fill=CB)
        im = Image.alpha_composite(spikes, im)
    # ----- v1.47 新動作拿在手上或擋在前面的道具 -----
    elif state == "mealworm" and i < 3:                      # 原創的麵包蟲：黃褐色一節一節，越嚼越短
        my = Y(28)
        n = [5, 4, 2][i]
        x0 = 34 if i else 38
        for k in range(n):
            d.ellipse((x0 + k * 3, my - 1 + (k % 2), x0 + k * 3 + 3, my + 2 + (k % 2)), fill=(214, 170, 90, 255))
            d.point((x0 + k * 3 + 1, my + (k % 2)), fill=(170, 120, 60, 255))
    elif state == "curtain":                                 # 原創的條紋窗簾：蓋住小咪，只露出左邊的尾巴
        top_x = 19 if i < 2 else 32                          # 後兩格拉開一點點偷看
        d.rectangle((8, 0, 63, 2), fill=WOODD)               # 窗簾桿
        for x0 in range(10, 60, 4):
            d.ellipse((x0, 0, x0 + 2, 3), fill=(214, 172, 80, 255))
        d.polygon([(top_x, 3), (63, 3), (63, 63), (19, 63), (min(top_x, 26) - 2, 34)], fill=(236, 208, 168, 255))
        for x in range(max(top_x + 4, 18), 63, 6):           # 布的皺褶
            d.line([(x, 4), (x - 1, 62)], fill=(210, 178, 132, 255))
        for x in range(max(top_x + 2, 16), 63, 12):          # 淡紅色條紋
            d.line([(x, 4), (x, 62)], fill=(226, 150, 140, 255), width=2)
        d.rectangle((22, 40, 63, 44), fill=(200, 92, 86, 255))   # 綁窗簾的布條
    elif state == "cup_hat":                                 # 倒過來戴在頭上的藍色漱口杯
        cx, top = 32, max(0, Y(-4))
        d.polygon([(cx - 7, top), (cx + 7, top), (cx + 9, top + 9), (cx - 9, top + 9)], fill=(110, 170, 230, 255), outline=out)
        d.line([(cx - 8, top + 7), (cx + 8, top + 7)], fill=(70, 130, 200, 255))
        d.line([(cx - 5, top + 2), (cx - 6, top + 6)], fill=WHITE)
    elif state == "brush_sword":                             # 牙刷舉起來當劍（粉紅握把＋白色刷毛，原創形狀）
        tip = [(hx - 3, hy - 14), (hx - 13, hy - 8), (hx - 14, hy + 3), (hx - 3, hy - 14)][i]
        outlined_line(d, [(hx, hy), tip], (240, 120, 150, 255), 2, out)
        tx, ty = tip
        d.rectangle((tx - 2, ty - 2, tx + 2, ty + 2), fill=WHITE, outline=out)
        d.point((tx, ty), fill=(150, 210, 240, 255))
    elif state == "floss_count":                             # 薄荷綠的牙線盒，拉出一段線
        bx, by = hx - 2, hy - 3
        d.rectangle((bx - 4, by - 3, bx + 4, by + 3), fill=(150, 230, 210, 255), outline=out)
        d.line([(bx - 3, by - 1), (bx + 3, by - 1)], fill=WHITE)
        if i in (1, 2):                                      # 另一隻手拉出來的線
            d.line([(bx - 4, by - 2), (12, Y(41))], fill=(70, 190, 160, 255))
    elif state == "abacus":                                  # 原創的木頭小算盤，珠子會左右撥
        x0, x1, y0, y1 = 10, 54, Y(36), Y(48)
        d.rectangle((x0, y0, x1, y1), fill=(240, 226, 196, 255), outline=WOODD)
        d.rectangle((x0, y0, x1, y0 + 1), fill=WOOD)
        d.rectangle((x0, y1 - 1, x1, y1), fill=WOOD)
        cols = ((236, 96, 80, 255), (248, 200, 80, 255), (74, 170, 164, 255))
        for r, yy in enumerate((y0 + 3, y0 + 6, y0 + 9)):
            d.line([(x0 + 1, yy), (x1 - 1, yy)], fill=WOODD)
            moved = (i + r) % 4
            for k in range(4):
                bx = x0 + 3 + k * 4 + (14 if k < moved else 0)
                d.ellipse((bx, yy - 1, bx + 3, yy + 1), fill=cols[r])
        for x, y in ((12, Y(41)), (52, Y(41))):
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=skin, outline=out)
    # ----- v1.50 新動作的道具 -----
    elif state == "tail_wrap" and cat:                       # 黑色尾巴從後面繞過來，圍住兩隻前腳
        pts = [(14, Y(56)), (22, Y(59)), (34, Y(59)), (44, Y(56)), (47, Y(52) + [0, 0, 1, 0][i])]
        outlined_line(d, pts, CB, 5, OUT_CAT)
        d.point((46, Y(52)), fill=CBL)
    elif state == "yarn_paw":                                # 原創的粉紅毛線球，被勾得滾來滾去
        bx = [54, 52, 56, 55][i]
        by = 56
        d.ellipse((bx - 6, by - 6, bx + 6, by + 6), fill=(240, 150, 176, 255), outline=(180, 80, 110, 255))
        d.arc((bx - 4, by - 5, bx + 6, by + 3), 120, 300, fill=(200, 100, 130, 255))
        d.arc((bx - 6, by - 2, bx + 4, by + 6), 300, 100, fill=(200, 100, 130, 255))
        d.line([(bx - 5, by + 4), (bx - 12, 63)], fill=(200, 100, 130, 255))
    elif state == "push_cup":                                # 原創的白色小馬克杯，推到邊邊 → 掉下去
        cx_, cy_, tilt = [(54, 50, 0), (56, 50, 0), (59, 52, 1), (60, 60, 2)][i]
        if tilt < 2:
            d.rectangle((48, 56, 63, 63), fill=WOODL)                 # 桌子的一角
            d.line([(48, 56), (63, 56)], fill=WOODD)
        top = cy_ - 6 + tilt
        d.polygon([(cx_ - 3 - tilt, top), (cx_ + 3 - tilt, top - tilt), (cx_ + 3 + tilt, cy_ + 5), (cx_ - 3 + tilt, cy_ + 5 + tilt)],
                  fill=WHITE, outline=out)
        d.line([(cx_ - 2, top + 2), (cx_ + 2, top + 2)], fill=(120, 180, 220, 255))
        if i == 3:
            d.point([(56, 62), (63, 61), (58, 60)], fill=(140, 200, 245, 255))   # 灑出來的水
    elif state == "cheese" and i < 3:                        # 一小塊黃色起司（三角形，有洞）
        cx_, cy_ = hx - 2, hy - 4
        w_ = [7, 7, 4][i]
        d.polygon([(cx_ - w_, cy_ + 3), (cx_ + w_, cy_ + 3), (cx_ + w_, cy_ - 3)], fill=(250, 212, 90, 255), outline=out)
        d.point([(cx_ + 2, cy_ + 1), (cx_ + 4, cy_ - 1)], fill=(214, 166, 50, 255))
    elif state == "water_cup":                               # 透明的小水杯，裡面是白開水
        cx_, cy_ = hx - 2, hy - 4
        d.rectangle((cx_ - 3, cy_ - 4, cx_ + 3, cy_ + 4), fill=(220, 240, 250, 255), outline=out)
        lvl = [0, 2, 4, 4][i]
        d.rectangle((cx_ - 2, cy_ - 1 + lvl, cx_ + 2, cy_ + 3), fill=(140, 200, 245, 255))
        d.point((cx_ - 2, cy_ - 3), fill=WHITE)
    elif state == "sunbathe":                                # 原創的小墨鏡（圓圓兩片＋細細的鏡架）
        ex, ey = anchors.get("eyes", (32, Y(20)))
        for gx in (ex - 7, ex + 7):
            d.ellipse((gx - 5, ey - 3, gx + 5, ey + 4), fill=(40, 44, 60, 255), outline=out)
            d.point((gx - 2, ey - 1), fill=(150, 170, 210, 255))
        d.line([(ex - 2, ey), (ex + 2, ey)], fill=out)
    # ----- v1.51 新動作的道具 -----
    elif state == "tail_pillow" and not cat and not tooth:   # 胖胖的尾巴捲到前面（有一圈一圈的條紋）
        pts = [(10, Y(50)), (16, Y(58)), (30, Y(60)), (42, Y(58)), (46, Y(53))]
        outlined_line(d, pts, BASE, 7, OUT)
        for x in (18, 28, 38):
            d.line([(x, Y(57)), (x + 1, Y(61))], fill=BAND)
        d.point((45, Y(52)), fill=LIGHT)
    elif state == "tail_pillow":                             # 小咪、齒沒有胖尾巴：抱一個軟軟的小枕頭
        d.rounded_rectangle((14, Y(50), 50, Y(60)), radius=4, fill=PILLOW, outline=PILLOWS)
        d.line([(18, Y(55)), (46, Y(55))], fill=PILLOWS)
    elif state == "puddle_look":                             # 水坑前面那一半＋水裡的倒影（淡淡的笑臉）
        d.chord((30, 57, 63, 64), 0, 180, fill=(140, 196, 236, 255), outline=(80, 130, 180, 255))
        rx = 48
        d.ellipse((rx - 5, 58, rx + 5, 63), fill=(196, 206, 226, 255) if not cat else (120, 120, 140, 255))
        d.point([(rx - 2, 60), (rx + 2, 60)], fill=out)
        if i in (1, 2):
            d.line([(36, 61), (40, 61)], fill=WHITE)
    elif state == "teaser":                                  # 原創的逗貓棒：細竹竿從上面垂下一條線＋粉紅羽毛
        tx = [44, 38, 26, 46][i]
        ty = [18, 10, 12, 22][i]
        d.line([(63, 0), (56, 4)], fill=WOODL, width=2)
        d.line([(56, 4), (tx, ty)], fill=(120, 120, 130, 255))
        d.ellipse((tx - 3, ty, tx + 3, ty + 7), fill=(246, 140, 176, 255), outline=(190, 80, 120, 255))
        d.line([(tx, ty + 1), (tx, ty + 6)], fill=(255, 210, 226, 255))
    elif state == "mirror_hiss":                             # 原創的立鏡：木框，裡面有一隻黑白的影子
        d.rectangle((52, Y(26), 63, Y(58)), fill=WOODL, outline=WOODD)
        d.rectangle((54, Y(28), 63, Y(56)), fill=(200, 226, 240, 255))
        d.ellipse((55, Y(36), 63, Y(48)), fill=(46, 46, 56, 255))
        d.ellipse((57, Y(41), 62, Y(48)), fill=WHITE)
        d.line([(55, Y(30)), (58, Y(27) + 1)], fill=WHITE)
        d.rectangle((50, 60, 63, 63), fill=WOODD)
    elif state == "fish_snack":                              # 嘴巴叼著一條銀色小魚乾
        ex, ey = anchors.get("eyes", (32, Y(19)))
        mx, my = ex + 4, ey + 9
        d.polygon([(mx - 8, my), (mx + 6, my - 2), (mx + 6, my + 2)], fill=(196, 206, 220, 255), outline=(110, 120, 140, 255))
        d.polygon([(mx + 6, my), (mx + 10, my - 3), (mx + 10, my + 3)], fill=(170, 180, 200, 255), outline=(110, 120, 140, 255))
        d.point((mx - 6, my), fill=(40, 40, 50, 255))
    elif state == "dumbbell":                                # 原創的小啞鈴：藍色的兩顆圓頭＋銀色把手
        d.line([(hx - 6, hy), (hx + 6, hy)], fill=(190, 196, 210, 255), width=2)
        for bx in (hx - 7, hx + 7):
            d.ellipse((bx - 3, hy - 4, bx + 3, hy + 4), fill=(90, 140, 220, 255), outline=out)
    elif state == "harmonica":                               # 原創的小口琴：銀色長方形＋一排小洞
        d.rectangle((hx - 9, hy - 3, hx + 3, hy + 2), fill=(214, 220, 232, 255), outline=out)
        d.line([(hx - 8, hy - 2), (hx + 2, hy - 2)], fill=WHITE)
        for k in range(5):
            d.point((hx - 7 + k * 2, hy), fill=(90, 96, 110, 255))
    elif state == "bento":                                   # 原創的小便當：紅色盒子裡有白飯、玉子燒、青菜；手上一雙筷子
        bx, by = 32, Y(48)
        d.rectangle((bx - 11, by - 4, bx + 11, by + 5), fill=(200, 60, 60, 255), outline=out)
        d.rectangle((bx - 9, by - 3, bx + 9, by + 3), fill=(250, 250, 244, 255))
        rice = [9, 6, 6, 4][i]
        d.rectangle((bx + 1, by - 2, bx + 8, by + 2), fill=(255, 218, 110, 255))
        d.rectangle((bx - 8, by - 2, bx - 8 + rice, by + 2), fill=(255, 255, 255, 255), outline=(230, 230, 220, 255))
        d.point([(bx - 5, by), (bx + 6, by - 1)], fill=(110, 180, 90, 255))
        d.line([(hx - 1, hy - 6), (hx + 2, hy + 4)], fill=WOODD)
        d.line([(hx + 1, hy - 6), (hx + 4, hy + 4)], fill=WOODD)
    # ----- v1.52 新動作的道具 -----
    elif state == "dig_peek":                                # 扒出來的小土堆（越扒越高），擋住縮下去的身體
        hgt = [0, 3, 10, 10][i]
        if hgt:
            top = 63 - hgt - 8
            d.chord((6, top, 58, 63 + hgt), 180, 360, fill=(150, 110, 74, 255), outline=(96, 66, 42, 255))
            d.rectangle((6, (top + 63 + hgt) // 2, 58, 63), fill=(150, 110, 74, 255))
            for x, y in ((14, 2), (26, 0), (40, 3), (50, 1)):
                d.point((x, (top + 63 + hgt) // 2 - 2 + y), fill=(186, 146, 104, 255))
            d.point([(10, 63), (54, 62)], fill=(120, 84, 54, 255))
        if i == 1:                                           # 扒起來的小土塊
            for x, y in ((50, 56), (54, 53), (58, 57)):
                d.rectangle((x, y, x + 1, y + 1), fill=(150, 110, 74, 255))
    elif state == "hide_snack":                              # 小紙箱前面那一片＋小魚乾（先叼在手上，第二格放進去）
        d.rectangle((48, 50, 62, 62), fill=(222, 182, 120, 255), outline=(150, 110, 64, 255))
        d.line([(49, 54), (61, 54)], fill=(190, 146, 90, 255))
        d.polygon([(48, 50), (44, 46), (50, 44)], fill=(232, 194, 134, 255), outline=(150, 110, 64, 255))   # 前面翻開的蓋子
        if i == 0:
            fx_, fy_ = hx, hy
        elif i == 1:
            fx_, fy_ = 55, 48
        else:
            fx_, fy_ = 55, 51                                # 只露出一點點尾巴
        if i < 2:
            d.polygon([(fx_ - 5, fy_), (fx_ + 4, fy_ - 2), (fx_ + 4, fy_ + 2)], fill=(196, 206, 220, 255), outline=(110, 120, 140, 255))
            d.polygon([(fx_ + 4, fy_), (fx_ + 7, fy_ - 2), (fx_ + 7, fy_ + 2)], fill=(170, 180, 200, 255), outline=(110, 120, 140, 255))
        else:
            d.polygon([(fx_, fy_ - 1), (fx_ + 3, fy_ - 3), (fx_ + 3, fy_ + 1)], fill=(170, 180, 200, 255), outline=(110, 120, 140, 255))
            d.rectangle((48, 50, 62, 52), fill=(222, 182, 120, 255), outline=(150, 110, 64, 255))
    elif state == "stocking":                                # 原創的紅色大聖誕襪：白色毛毛襪口、腳跟一塊綠色補丁
        top = Y(29)
        d.rounded_rectangle((13, top, 51, 64), radius=6, fill=(206, 56, 60, 255), outline=(120, 30, 36, 255))
        d.ellipse((40, 52, 63, 64), fill=(206, 56, 60, 255), outline=(120, 30, 36, 255))   # 襪子前面的腳尖
        d.rectangle((40, 53, 50, 63), fill=(206, 56, 60, 255))
        d.rounded_rectangle((11, top - 3, 53, top + 4), radius=3, fill=(250, 250, 246, 255), outline=(190, 190, 200, 255))
        for x in range(14, 51, 4):
            d.point((x, top + (x // 4) % 2), fill=(220, 220, 230, 255))
        d.ellipse((18, 54, 26, 61), fill=(80, 160, 90, 255), outline=(50, 110, 60, 255))
        d.line([(30, top + 10), (34, top + 14), (38, top + 10)], fill=(240, 120, 120, 255))     # 一道小折線花紋
    elif state == "laptop_nap":                              # 原創的灰色小筆電：螢幕往後倒，鍵盤在身體下面
        d.polygon([(8, 58), (56, 58), (60, 63), (4, 63)], fill=(170, 176, 190, 255), outline=(90, 96, 110, 255))
        for x in range(10, 55, 4):
            d.point([(x, 60), (x + 2, 61)], fill=(110, 116, 130, 255))
        d.point((32, 62), fill=(120, 200, 140, 255) if i % 2 else (80, 140, 100, 255))   # 小小的指示燈一閃一閃
    elif state == "floss_fish":                              # 牙線釣竿：從手上拉一條線到前面的漱口杯，最後釣起小魚
        cx_ = 54
        d.rectangle((cx_ - 6, 52, cx_ + 6, 63), fill=(200, 230, 250, 255), outline=(90, 130, 170, 255))
        d.rectangle((cx_ - 5, 55, cx_ + 5, 62), fill=(120, 190, 240, 255))
        end = [(cx_, 58), (cx_ + 1, 59), (cx_, 52), (hx + 6, hy + 10)][i]
        d.line([(hx, hy), (hx + 8, hy - 6), end], fill=(70, 190, 160, 255))
        if i == 1:                                           # 有魚咬了：水面一圈小波紋
            d.arc((cx_ - 5, 54, cx_ + 5, 58), 0, 180, fill=WHITE)
        if i >= 2:                                           # 原創的小橘魚
            fx_, fy_ = end
            d.ellipse((fx_ - 3, fy_, fx_ + 3, fy_ + 5), fill=(250, 150, 70, 255), outline=(170, 80, 40, 255))
            d.polygon([(fx_ - 2, fy_ + 5), (fx_ + 2, fy_ + 5), (fx_, fy_ + 8)], fill=(250, 150, 70, 255))
            d.point((fx_ + 1, fy_ + 2), fill=OUT)
    elif state == "bubble_bath":                             # 原創的小白浴缸＋金色小腳，水面一圈泡泡
        d.rounded_rectangle((2, Y(40), 62, 61), radius=8, fill=(250, 250, 255, 255), outline=(150, 160, 190, 255))
        d.line([(6, Y(43)), (58, Y(43))], fill=(214, 220, 240, 255))
        for x in (8, 52):
            d.rectangle((x, 61, x + 4, 63), fill=(230, 190, 80, 255), outline=(160, 120, 40, 255))
        for k, x in enumerate(range(4, 62, 7)):
            r = 3 + (k + i) % 2
            d.ellipse((x - r, Y(40) - r, x + r, Y(40) + r), fill=(240, 248, 255, 255), outline=(170, 200, 230, 255))
            d.point((x - 1, Y(40) - 1), fill=WHITE)
    elif state == "tug_war":                                 # 牙線從兩手拉到右下角的小蛀牙蟲（最後被拉過來）
        bx = [54, 53, 52, 46][i]
        d.line([(hx, hy), (bx + 2, 56)], fill=(70, 190, 160, 255), width=1)
        d.ellipse((bx, 52, bx + 9, 61), fill=(46, 40, 50, 255), outline=(20, 16, 24, 255))
        d.line([(bx + 3, 52), (bx + 1, 48)], fill=(46, 40, 50, 255))
        d.line([(bx + 6, 52), (bx + 7, 48)], fill=(46, 40, 50, 255))
        d.point([(bx + 3, 55), (bx + 6, 55)], fill=(250, 90, 90, 255) if i < 3 else (250, 250, 250, 255))
        for k in range(3):
            d.point((bx + 1 + k * 3, 61 + (i + k) % 2), fill=(46, 40, 50, 255))
    # ----- v1.53 新動作的道具 -----
    elif state == "dig_out":                                 # 小土堆越變越矮（身體鑽出來了），最後只剩一點點
        hgt = [10, 6, 1, 0][i]
        top = 63 - hgt - 8
        d.chord((6, top, 58, 63 + hgt), 180, 360, fill=(150, 110, 74, 255), outline=(96, 66, 42, 255))
        d.rectangle((6, (top + 63 + hgt) // 2, 58, 63), fill=(150, 110, 74, 255))
        for x, y in ((14, 2), (26, 0), (40, 3), (50, 1)):
            d.point((x, (top + 63 + hgt) // 2 - 2 + y), fill=(186, 146, 104, 255))
    elif state == "heat_pack" and not cat and not tooth:     # 胖尾巴捲到前面＋旁邊一個原創的暖暖包（橘色小袋子、波浪紋）
        pts = [(12, Y(52)), (16, Y(58)), (28, Y(60)), (38, Y(58)), (40, Y(53))]
        outlined_line(d, pts, BASE, 7, OUT)
        for x in (19, 28):
            d.line([(x, Y(57)), (x + 1, Y(61))], fill=BAND)
        d.point((39, Y(52)), fill=LIGHT)
        d.rounded_rectangle((44, 48, 61, 62), radius=3, fill=(250, 170, 90, 255), outline=(176, 96, 44, 255))
        d.rectangle((44, 48, 61, 51), fill=(250, 214, 140, 255), outline=(176, 96, 44, 255))
        for k, yy in enumerate((54, 58)):
            d.line([(47, yy), (49, yy - 1), (51, yy), (53, yy - 1), (55, yy), (57, yy - 1)], fill=(214, 110, 60, 255))
    elif state == "stocking_bell":                           # 大聖誕襪：先鑽在裡面，後來倒在旁邊；嘴裡叼著小金鈴鐺
        if i < 2:
            top = Y(29)
            d.rounded_rectangle((13, top, 51, 64), radius=6, fill=(206, 56, 60, 255), outline=(120, 30, 36, 255))
            d.ellipse((40, 52, 63, 64), fill=(206, 56, 60, 255), outline=(120, 30, 36, 255))
            d.rectangle((40, 53, 50, 63), fill=(206, 56, 60, 255))
            d.rounded_rectangle((11, top - 3, 53, top + 4), radius=3, fill=(250, 250, 246, 255), outline=(190, 190, 200, 255))
            d.ellipse((18, 54, 26, 61), fill=(80, 160, 90, 255), outline=(50, 110, 60, 255))
        else:                                                # 鑽出來了：扁扁的襪子倒在右邊地上
            d.rounded_rectangle((40, 55, 63, 63), radius=3, fill=(206, 56, 60, 255), outline=(120, 30, 36, 255))
            d.rectangle((40, 55, 45, 63), fill=(250, 250, 246, 255), outline=(190, 190, 200, 255))
        if i >= 1:                                           # 小金鈴鐺（叼在嘴巴下面）
            bx, by = 32, Y(29) if not cat else Y(25)
            d.ellipse((bx - 3, by, bx + 3, by + 6), fill=(244, 200, 70, 255), outline=(170, 120, 30, 255))
            d.line([(bx - 2, by + 4), (bx + 2, by + 4)], fill=(170, 120, 30, 255))
            d.point((bx, by + 5), fill=(90, 60, 20, 255))
            d.point((bx - 1, by + 1), fill=(255, 246, 200, 255))
    elif state == "magnify_check":                           # 原創的小放大鏡：銅色圓框＋淡藍鏡片＋木頭握把，往身上照
        lx, ly = [(hx - 6, hy - 10), (hx - 8, hy - 16), (hx - 9, hy - 6), (hx - 6, hy - 12)][i]
        d.line([(hx, hy), (lx + 3, ly + 3)], fill=WOODD, width=3)
        d.ellipse((lx - 6, ly - 6, lx + 6, ly + 6), fill=(214, 236, 250, 170), outline=(176, 120, 60, 255))
        d.ellipse((lx - 5, ly - 5, lx + 5, ly + 5), outline=(226, 176, 96, 255))
        d.point([(lx - 2, ly - 3), (lx - 3, ly - 2)], fill=WHITE)
    elif state == "towel_dry" and i < 3:                     # 淺藍色條紋小毛巾在頭上左右擦
        sh = [-3, 3, -2][i]
        top = Y(2)
        d.rounded_rectangle((12 + sh, top, 52 + sh, top + 10), radius=4, fill=(170, 214, 240, 255), outline=(90, 140, 180, 255))
        for x in range(16 + sh, 50 + sh, 6):
            d.line([(x, top + 2), (x, top + 8)], fill=(250, 250, 255, 255))
        d.rectangle((10 + sh, top + 7, 14 + sh, top + 16), fill=(170, 214, 240, 255), outline=(90, 140, 180, 255))
        d.rectangle((50 + sh, top + 7, 54 + sh, top + 16), fill=(170, 214, 240, 255), outline=(90, 140, 180, 255))
    elif state == "fish_release":                            # 漱口杯在右下角，小橘魚從手上跳回水裡
        cx_ = 54
        d.rectangle((cx_ - 6, 52, cx_ + 6, 63), fill=(200, 230, 250, 255), outline=(90, 130, 170, 255))
        d.rectangle((cx_ - 5, 55, cx_ + 5, 62), fill=(120, 190, 240, 255))
        fx_, fy_ = [(hx, hy - 2), (cx_ - 1, 46), (cx_ + 1, 57), (cx_ + 2, 58)][i]
        if i < 2:
            d.ellipse((fx_ - 3, fy_, fx_ + 3, fy_ + 5), fill=(250, 150, 70, 255), outline=(170, 80, 40, 255))
            d.polygon([(fx_ - 2, fy_ + 5), (fx_ + 2, fy_ + 5), (fx_, fy_ + 8)], fill=(250, 150, 70, 255))
            d.point((fx_ + 1, fy_ + 2), fill=OUT)
        else:                                                # 魚在杯子裡游，只看到小尾巴和泡泡
            d.polygon([(fx_ - 2, fy_), (fx_ + 2, fy_ - 2), (fx_ + 2, fy_ + 2)], fill=(250, 150, 70, 255))
            d.arc((cx_ - 5, 53, cx_ + 5, 57), 0, 180, fill=WHITE)
    # ----- v1.54 新動作的道具 -----
    elif state == "goose_sniff":                             # 地上一隻原創的小白鵝玩偶（嚇一跳的那格，玩偶也歪一下）
        gx, gy = 52, 63
        tilt = 1 if i == 2 else 0
        d.ellipse((gx - 9, gy - 10, gx + 7, gy), fill=(252, 252, 255, 255), outline=(150, 156, 180, 255))
        d.line([(gx + 3, gy - 8), (gx + 5 + tilt, gy - 18)], fill=(252, 252, 255, 255), width=4)
        d.ellipse((gx + 1 + tilt, gy - 24, gx + 9 + tilt, gy - 16), fill=(252, 252, 255, 255), outline=(150, 156, 180, 255))
        d.polygon([(gx + 8 + tilt, gy - 21), (gx + 12 + tilt, gy - 19), (gx + 8 + tilt, gy - 18)], fill=(244, 160, 60, 255))
        d.point((gx + 6 + tilt, gy - 21), fill=(30, 30, 40, 255))
        d.line([(gx + 1, gy - 11), (gx + 7, gy - 12)], fill=(120, 190, 236, 255), width=2)
    elif state == "bell_run":                                # 嘴裡叼著小金鈴鐺（紅色小繩子）
        bx, by = 32, (Y(25) if cat else Y(29))
        d.line([(bx - 3, by - 1), (bx + 3, by - 1)], fill=(206, 56, 60, 255))
        d.ellipse((bx - 3, by, bx + 3, by + 6), fill=(244, 200, 70, 255), outline=(170, 120, 30, 255))
        d.line([(bx - 2, by + 4), (bx + 2, by + 4)], fill=(170, 120, 30, 255))
        d.point((bx, by + 5), fill=(90, 60, 20, 255))
        d.point((bx - 1, by + 1), fill=(255, 246, 200, 255))
    elif state == "apple_bite":                              # 紅蘋果＋小葉子；咬過以後缺一口（白白的果肉）
        ax, ay = hx, hy - 4
        d.ellipse((ax - 6, ay - 6, ax + 6, ay + 6), fill=(214, 60, 60, 255), outline=(130, 30, 34, 255))
        d.point([(ax - 3, ay - 3), (ax - 2, ay - 4)], fill=(255, 190, 180, 255))
        d.line([(ax, ay - 6), (ax + 1, ay - 9)], fill=WOODD)
        d.ellipse((ax + 1, ay - 10, ax + 5, ay - 7), fill=(110, 180, 80, 255))
        if i >= 1:                                           # 咬掉的一口
            d.chord((ax - 9, ay - 5, ax - 1, ay + 3), 270, 90, fill=(250, 240, 200, 255), outline=(200, 170, 120, 255))
    elif state == "magnify_bug":                             # 放大鏡往右下角照，地上一隻原創的小黑蟲（兩根觸角、亮亮的小眼睛）
        bug_x = [50, 52, 56, 60][i]
        d.ellipse((bug_x - 3, 58, bug_x + 3, 63), fill=(46, 40, 50, 255))
        d.line([(bug_x + 2, 58), (bug_x + 4, 55)], fill=(46, 40, 50, 255))
        d.line([(bug_x, 58), (bug_x + 1, 55)], fill=(46, 40, 50, 255))
        d.point([(bug_x + 1, 59), (bug_x + 2, 59)], fill=(250, 250, 250, 255))
        if i < 2:
            lx, ly = 48, 54
            d.line([(hx, hy), (lx - 4, ly - 4)], fill=WOODD, width=3)
            d.ellipse((lx - 6, ly - 6, lx + 6, ly + 6), fill=(214, 236, 250, 150), outline=(176, 120, 60, 255))
            d.point([(lx - 2, ly - 3), (lx - 3, ly - 2)], fill=WHITE)
        else:                                                # 嚇到把放大鏡丟在地上
            d.ellipse((30, 58, 40, 63), fill=(214, 236, 250, 150), outline=(176, 120, 60, 255))
            d.line([(40, 61), (46, 62)], fill=WOODD, width=2)
    elif state == "umbrella_shake":                          # 收起來的小紙傘（紅白摺起來細細一根），左右甩
        sw_ = [-4, 4, -4, 0][i]
        tip = (hx + 4 + sw_, hy + 18)
        d.line([(hx, hy), tip], fill=WOODD, width=1)
        d.polygon([(hx + 1, hy + 2), (hx + 4, hy + 3), tip, (hx - 1 + sw_ // 2, hy + 8)], fill=(240, 120, 120, 255), outline=(150, 70, 70, 255))
        d.line([(hx + 1, hy + 5), (tip[0] - 1, tip[1] - 3)], fill=(252, 236, 210, 255))
        d.arc((hx - 3, hy - 5, hx + 1, hy), 180, 360, fill=WOODD)
    elif state == "towel_cape":                              # 毛巾蓋在頭頂（前面這一截），齒太大隻，往後飄的那一角也畫在前面
        flap = [0, 3, 1, 4][i]
        x0, x1, top = (8, 56, Y(1)) if tooth else (14, 50, Y(3) if cat else Y(5))
        d.rounded_rectangle((x0, top, x1, top + 7), radius=3, fill=(170, 214, 240, 255), outline=(90, 140, 180, 255))
        for x in range(x0 + 4, x1 - 2, 6):
            d.line([(x, top + 2), (x, top + 5)], fill=(250, 250, 255, 255))
        if tooth:
            d.polygon([(x0 + 2, top + 5), (x0 + 8, top + 6), (max(0, x0 - 6 - flap), top + 26), (0, top + 20)],
                      fill=(170, 214, 240, 255), outline=(90, 140, 180, 255))
    elif state == "bubble_wand":                             # 原創的泡泡棒：細細的粉紅棒子＋圓圈
        rx, ry = (hx + 3, hy - 6) if i in (1, 2) else (hx + 2, hy - 7)
        d.line([(hx, hy), (rx, ry + 3)], fill=(236, 140, 180, 255), width=1)
        d.ellipse((rx - 3, ry - 3, rx + 3, ry + 3), outline=(236, 140, 180, 255))
        d.ellipse((rx - 2, ry - 2, rx + 2, ry + 2), fill=(220, 240, 255, 120))
    # ----- v1.55 新動作的道具 -----
    elif state == "train_tongue":                            # 右邊一個小木箱，上面放著小火車玩偶；舌頭伸過去點煙囪
        d.rectangle((47, 46, 63, 63), fill=WOODL, outline=WOODD)
        d.line([(47, 54), (63, 54)], fill=WOOD)
        toy_train(d, 47, 46, puff=1 if i == 2 else 0)
        if i in (1, 2):                                      # 粉紅色的小舌頭（第二格伸出去、第三格點到煙囪）
            ex, ey = anchors.get("eyes", (32, Y(19)))
            mx, my = ex + 8, ey + 8
            tip = (52, 33) if i == 1 else (57, 31)
            d.line([(mx, my), tip], fill=(236, 120, 140, 255), width=2)
            d.point(tip, fill=(250, 170, 186, 255))
    elif state == "night_patrol":                            # 兩邊各一顆小石頭（巡邏的兩個端點），走到哪邊眼睛就看哪邊
        for x0 in (0, 53):
            d.ellipse((x0, 54, x0 + 10, 63), fill=ROCK, outline=ROCKD)
            d.ellipse((x0 + 2, 56, x0 + 5, 58), fill=ROCKL)
    elif state == "rain_door":                               # 小屋的門框、屋頂和下半截的門（擋住身體，只露出頭）
        RF, RFD = (190, 90, 70, 255), (130, 56, 44, 255)
        d.polygon([(0, 10), (32, -2), (63, 10), (63, 14), (0, 14)], fill=RF, outline=RFD)
        d.line([(4, 12), (59, 12)], fill=RFD)
        for x0 in (2, 54):                                   # 兩邊的門柱
            d.rectangle((x0, 14, x0 + 7, 63), fill=WOOD, outline=WOODD)
        d.rectangle((2, Y(32), 61, 63), fill=WOODL, outline=WOODD)    # 下半截的小門
        d.line([(3, Y(32) + 6), (60, Y(32) + 6)], fill=WOOD)
        d.ellipse((50, Y(32) + 10, 53, Y(32) + 13), fill=(236, 196, 90, 255))
    elif state == "bag_dive":                                # 原創的牛皮紙袋（上緣皺皺的），鑽進去的那格袋子鼓起來左右晃
        sh = [0, 2, -1, 0][i]
        BG, BGD, BGL = (214, 176, 124, 255), (160, 122, 76, 255), (236, 204, 156, 255)
        top = 36
        pts = [(8 + sh, top + 2), (14 + sh, top - 1), (20 + sh, top + 2), (26 + sh, top), (32 + sh, top + 3), (38 + sh, top),
               (44 + sh, top + 2), (50 + sh, top - 1), (56 + sh, top + 2), (57 + sh, 63), (7 + sh, 63)]
        if i == 1:                                           # 整隻鑽進去：袋子鼓鼓的
            pts = [(x + (2 if x > 32 else -2), y) for x, y in pts]
        d.polygon(pts, fill=BG, outline=BGD)
        d.line([(10 + sh, top + 5), (54 + sh, top + 5)], fill=BGL)
        d.line([(20 + sh, top + 10), (18 + sh, 60)], fill=BGD)
        d.line([(44 + sh, top + 10), (46 + sh, 60)], fill=BGD)
        if i == 3:                                           # 兩隻白手搭在袋子邊
            for x in (24, 40):
                d.ellipse((x - 3, top - 3, x + 3, top + 2), fill=CW, outline=OUT_CAT)
    elif state == "train_startle":                           # 地上的小火車玩偶，第三格煙囪「噗」冒一大團煙
        toy_train(d, 46, 63, puff=3 if i == 2 else (1 if i == 3 else 0))
    elif state == "teaser_tired":                            # 玩累了：逗貓棒丟在地上，粉紅羽毛垂著
        d.line([(62, 57), (40, 62)], fill=WOODL, width=2)
        d.line([(40, 62), (34, 60)], fill=(120, 120, 130, 255))
        d.ellipse((29, 56, 35, 62), fill=(246, 140, 176, 255), outline=(190, 80, 120, 255))
    elif state == "harmonica_bow":                           # 原創的小口琴（拿在嘴邊 → 拿下來鞠躬）
        if i < 3:
            ox, oy = (hx - 9, hy - 3) if i == 0 else (hx - 6, hy - 1)
            d.rectangle((ox, oy, ox + 12, oy + 5), fill=(214, 220, 232, 255), outline=out)
            d.line([(ox + 1, oy + 1), (ox + 11, oy + 1)], fill=WHITE)
            for k in range(5):
                d.point((ox + 2 + k * 2, oy + 3), fill=(90, 96, 110, 255))
    elif state == "apple_floss":                             # 吃剩的蘋果核（第一格拿在手上，之後放在地上）＋薄荷綠牙線
        ax, ay = (hx, hy - 4) if i == 0 else (6, 57)
        d.rectangle((ax - 2, ay - 4, ax + 2, ay + 4), fill=(250, 240, 200, 255), outline=(200, 170, 120, 255))
        d.ellipse((ax - 4, ay - 7, ax + 4, ay - 3), fill=(214, 60, 60, 255), outline=(130, 30, 34, 255))
        d.ellipse((ax - 4, ay + 3, ax + 4, ay + 7), fill=(214, 60, 60, 255), outline=(130, 30, 34, 255))
        d.line([(ax, ay - 7), (ax + 1, ay - 10)], fill=WOODD)
        d.point([(ax - 1, ay - 1), (ax + 1, ay + 1)], fill=(110, 70, 40, 255))
        if i in (1, 2):
            lh = (2, Y(25)) if i == 1 else (2, Y(31))
            rh = (62, Y(31)) if i == 1 else (62, Y(25))
            d.line([lh, (32, Y(6)), rh], fill=(70, 190, 160, 255))
            d.point((32, Y(6)), fill=(150, 230, 210, 255))
    elif state == "fish_feed":                               # 右下角的漱口杯，小橘魚游上來張嘴吃；手上一小撮飼料
        cx_ = 54
        d.rectangle((cx_ - 7, 50, cx_ + 7, 63), fill=(200, 230, 250, 255), outline=(90, 130, 170, 255))
        d.rectangle((cx_ - 6, 53, cx_ + 6, 62), fill=(120, 190, 240, 255))
        if i in (1, 3):                                      # 魚頭冒出水面張嘴
            d.ellipse((cx_ - 3, 51, cx_ + 3, 57), fill=(250, 150, 70, 255), outline=(170, 80, 40, 255))
            d.point((cx_ + 1, 53), fill=OUT)
            d.point((cx_ - 1, 51), fill=(120, 40, 30, 255))
        else:
            d.polygon([(cx_ - 3, 58), (cx_ + 1, 56), (cx_ + 1, 60)], fill=(250, 150, 70, 255))
        d.arc((cx_ - 6, 51, cx_ + 6, 55), 0, 180, fill=WHITE)
        if i in (0, 2):                                      # 手上捏著一撮飼料
            d.point([(hx, hy - 1), (hx + 1, hy - 2), (hx - 1, hy - 2)], fill=(200, 140, 70, 255))
    elif state == "bubble_poke" and i == 0:                  # 第一格還拿著泡泡棒
        rx, ry = hx + 2, hy - 7
        d.line([(hx, hy), (rx, ry + 3)], fill=(236, 140, 180, 255), width=1)
        d.ellipse((rx - 3, ry - 3, rx + 3, ry + 3), outline=(236, 140, 180, 255))
    elif state == "camera_snap" and i < 3:                   # 原創的小相機：奶油色機身、黑色鏡頭、紅色快門鍵
        cx_, cy_ = hx - 3, hy - 1
        d.rectangle((cx_ - 8, cy_ - 5, cx_ + 6, cy_ + 4), fill=(246, 236, 210, 255), outline=out)
        d.rectangle((cx_ - 8, cy_ - 5, cx_ + 6, cy_ - 3), fill=(120, 96, 80, 255))
        d.ellipse((cx_ - 5, cy_ - 4, cx_ + 3, cy_ + 4), fill=(50, 48, 60, 255), outline=out)
        d.ellipse((cx_ - 3, cy_ - 2, cx_ + 1, cy_ + 2), fill=(110, 150, 200, 255))
        d.point((cx_ - 2, cy_ - 1), fill=WHITE)
        d.rectangle((cx_ + 3, cy_ - 7, cx_ + 5, cy_ - 5), fill=(220, 70, 60, 255))
    # ----- v1.56 新動作的道具 -----
    elif state == "jelly_gaze":                              # 右邊小木箱上坐著水母玩偶，觸手的光點一條一條輪流亮
        d.rectangle((48, 50, 63, 63), fill=WOODL, outline=WOODD)
        d.line([(48, 56), (63, 56)], fill=WOOD)
        plush_jelly(d, 55, 36, i, glow=i)
    elif state == "lotus_watch":                             # 池子前緣＋右邊的荷花苞：一格一格開
        d.arc((0, 46, 63, 63), 20, 160, fill=(70, 130, 190, 255))
        d.line([(52, 62), (52, 50)], fill=(80, 140, 70, 255), width=2)
        lotus_flower(d, 52, 51, open_=[0.0, 0.3, 0.7, 1.0][i])
    elif state == "leaf_shade":                              # 頭上頂一片小荷葉（第一格手還扶著）
        ax, ay = anchors.get("head", (32, Y(9)))
        d.ellipse((ax - 15, ay - 6, ax + 15, ay + 3), fill=(96, 176, 96, 255), outline=(52, 116, 60, 255))
        d.ellipse((ax - 12, ay - 5, ax + 12, ay), fill=(150, 214, 130, 255))
        for k in range(5):
            d.line([(ax, ay - 2), (ax - 12 + k * 6, ay - 4 + abs(k - 2))], fill=(178, 230, 160, 255))
        d.point((ax, ay - 2), fill=(52, 116, 60, 255))
    elif state == "jelly_paw":                               # 水母玩偶吊在右上角的小繩子上，被拍到就晃
        swing = [0, 2, -2, 3][i]
        d.line([(56, 0), (56 + swing, 20)], fill=(160, 150, 170, 255))
        plush_jelly(d, 56 + swing, 20, i, glow=i + 1)
    elif state == "laptop_wake":                             # 筆電的鍵盤（跟窩筆電一樣），睡醒那格手拍在螢幕上
        d.polygon([(8, 58), (56, 58), (60, 63), (4, 63)], fill=(170, 176, 190, 255), outline=(90, 96, 110, 255))
        for x in range(10, 55, 4):
            d.point([(x, 60), (x + 2, 61)], fill=(110, 116, 130, 255))
        d.point((32, 62), fill=(120, 200, 140, 255))
    elif state == "floss_dive":                              # 左邊拉直的牙線跳水板（被壓彎）、右下角的大漱口杯
        bend = [0, 3, -1, 0][i]
        d.line([(0, 50), (16, 50 + bend), (34, 49)], fill=(70, 190, 160, 255), width=2)
        d.rectangle((0, 48, 3, 63), fill=WOODL, outline=WOODD)
        if i == 3:                                           # 整隻泡進杯子：杯子在前面，水花
            d.rectangle((10, 40, 54, 63), fill=(200, 230, 250, 200), outline=(90, 130, 170, 255))
            d.rectangle((11, 44, 53, 62), fill=(120, 190, 240, 220))
            d.arc((12, 41, 52, 47), 0, 180, fill=WHITE)
        else:
            d.rectangle((40, 52, 62, 63), fill=(200, 230, 250, 255), outline=(90, 130, 170, 255))
            d.rectangle((41, 55, 61, 62), fill=(120, 190, 240, 255))
    elif state == "mirror_smile":                            # 右邊的立鏡（木框），鏡子裡有一個白白的牙齒影子
        d.rectangle((50, Y(18), 63, Y(56)), fill=WOODL, outline=WOODD)
        d.rectangle((52, Y(20), 63, Y(54)), fill=(206, 230, 244, 255))
        d.rounded_rectangle((54, Y(28), 63, Y(48)), radius=3, fill=(250, 250, 255, 255), outline=(150, 170, 200, 255))
        d.line([(53, Y(22)), (57, Y(20))], fill=WHITE)
        d.rectangle((48, 60, 63, 63), fill=WOODD)
    elif state == "brush_train":                             # 地上的小火車玩偶＋手上的小刷子（刷頭在火車上前後移）
        toy_train(d, 44, 63, puff=0)
        if i < 3:
            bx = [hx + 2, hx + 5, hx + 1][i]
            d.line([(hx, hy), (bx + 3, hy + 5)], fill=(240, 120, 150, 255), width=2)
            d.rectangle((bx + 2, hy + 5, bx + 7, hy + 7), fill=WHITE, outline=out)
    elif state == "hula_hoop":                               # 呼拉圈前半圈（後半圈在 hula_back）：紅黃藍一段一段
        cy_ = Y(46) if not tooth else Y(44)
        tl = [0, 2, 0, -2][i]
        cols = [(230, 80, 80, 255), (250, 200, 70, 255), (80, 150, 230, 255)]
        for k in range(6):
            d.arc((4, cy_ - 5 + tl, 60, cy_ + 5 - tl), k * 30, k * 30 + 30, fill=cols[k % 3], width=2)
    elif state == "paint_easel":                             # 右邊的小畫板（木架子）＋手上的畫筆；最後一格秀出畫好的小畫
        if i < 3:
            d.line([(50, 40), (46, 63)], fill=WOODD, width=2)
            d.line([(58, 40), (62, 63)], fill=WOODD, width=2)
            d.rectangle((44, 26, 63, 46), fill=(250, 246, 232, 255), outline=WOODD)
            if i >= 1:
                d.ellipse((55, 29, 60, 34), fill=(250, 200, 70, 255))
            if i >= 2:
                d.polygon([(45, 45), (51, 36), (57, 45)], fill=(110, 180, 110, 255))
            d.line([(hx, hy), (hx + 5, hy - 5)], fill=WOODL, width=1)
            d.point((hx + 5, hy - 6), fill=[(230, 80, 80, 255), (250, 200, 70, 255), (110, 180, 110, 255)][i])
        else:                                                # 舉起來給你看：藍天、黃太陽、綠山
            d.rectangle((40, 4, 62, 22), fill=(190, 224, 250, 255), outline=WOODD)
            d.ellipse((54, 6, 59, 11), fill=(250, 200, 70, 255))
            d.polygon([(41, 21), (48, 12), (54, 21)], fill=(110, 180, 110, 255))
            d.polygon([(50, 21), (56, 15), (61, 21)], fill=(90, 160, 100, 255))
    # ----- v1.57 新動作的道具 -----
    elif state == "drop_lick":                               # 右邊一片斜斜的荷葉，葉子上一顆水珠，被舔一次小一點
        d.line([(56, 63), (54, 50)], fill=(80, 140, 70, 255), width=2)
        d.ellipse((40, 44, 63, 54), fill=(96, 176, 96, 255), outline=(52, 116, 60, 255))
        d.ellipse((43, 45, 60, 51), fill=(150, 214, 130, 255))
        r = [3, 2, 1, 0][i]
        if r:
            d.ellipse((47 - r, 47 - r, 47 + r, 47 + r // 2 + 1), fill=(190, 230, 250, 255), outline=(120, 180, 220, 255))
            d.point((46, 46 - r // 2), fill=WHITE)
    elif state == "bug_wait":                                # 右邊一朵粉紅小荷花（站在小池邊）
        d.ellipse((40, 58, 63, 63), fill=(110, 180, 230, 255), outline=(70, 130, 190, 255))
        d.line([(53, 60), (53, 48)], fill=(80, 140, 70, 255), width=2)
        lotus_flower(d, 53, 49, open_=1.0)
    elif state == "wool_wrap":                               # 裹在身上的羊駝毛毯：紅、橘、青綠條紋＋流蘇
        top = Y(34) if not tooth else Y(36)
        d.rounded_rectangle((8, top, 56, 63), radius=6, fill=(214, 84, 70, 255), outline=(140, 50, 40, 255))
        for k, col in enumerate(((244, 170, 70, 255), (60, 150, 150, 255), (250, 240, 220, 255))):
            y = top + 5 + k * 6
            if y < 62:
                d.line([(10, y), (54, y)], fill=col, width=2)
        for x in range(10, 56, 3):
            d.point((x, 62), fill=(250, 240, 220, 255))
        d.polygon([(8, top + 2), (20, top - 2), (24, top + 6)], fill=(214, 84, 70, 255), outline=(140, 50, 40, 255))   # 毯子角拉上來
    elif state == "popper_startle":                          # 右下角地上的拉炮，第二格「碰」噴出紙花
        d.polygon([(48, 62), (60, 54), (62, 60)], fill=(250, 246, 236, 255), outline=(150, 40, 40, 255))
        d.line([(52, 60), (59, 56)], fill=(220, 70, 70, 255), width=2)
    elif state == "lotus_paddle":                            # 池子前緣
        d.arc((0, 46, 63, 63), 20, 160, fill=(70, 130, 190, 255))
    elif state == "boat_breeze":                             # 船頭：原木色的小船身擋住下半身，藍色水面
        d.rectangle((0, 58, 63, 63), fill=(92, 170, 228, 255))
        d.polygon([(2, Y(46)), (62, Y(46)), (56, 61), (8, 61)], fill=(196, 140, 86, 255), outline=WOODD)
        d.line([(4, Y(49)), (60, Y(49))], fill=(150, 100, 60, 255))
        d.line([(3, Y(46)), (61, Y(46))], fill=(230, 190, 130, 255))
    elif state == "cup_backstroke":                          # 角色泡在前面的大漱口杯裡（只露頭和划水的手）
        d.rectangle((6, 40, 58, 63), fill=(200, 230, 250, 200), outline=(90, 130, 170, 255))
        d.rectangle((7, 44, 57, 62), fill=(120, 190, 240, 220))
        d.arc((8, 41, 56, 47), 0, 180, fill=WHITE)
        d.line([(9, 48), (9, 60)], fill=(230, 245, 255, 255))
    elif state == "party_blower":                            # 頭上尖尖的派對帽＋嘴邊的紙捲笛（伸出去多長每格不一樣）
        ax, ay = anchors.get("head", (32, Y(10)))
        d.polygon([(ax - 7, ay + 2), (ax, ay - 14), (ax + 7, ay + 2)], fill=(80, 150, 230, 255), outline=out)
        for k in range(3):
            y = ay - 10 + k * 4
            d.line([(ax - 2 - k, y + 2), (ax + 2 + k, y)], fill=(250, 200, 70, 255))
        d.ellipse((ax - 2, ay - 17, ax + 2, ay - 13), fill=(230, 80, 80, 255))
        ex, ey = anchors.get("eyes", (32, Y(20)))
        mx, my = ex + 2, ey + 7
        ln = [3, 12, 18, 6][i]
        d.line([(mx, my), (mx + ln, my)], fill=(230, 80, 80, 255), width=2)
        for x in range(mx + 2, mx + ln, 4):
            d.point((x, my), fill=(250, 220, 120, 255))
        if ln < 10:                                          # 捲起來的那一圈
            d.ellipse((mx + ln - 1, my - 2, mx + ln + 3, my + 2), outline=(230, 80, 80, 255))
        else:
            d.rectangle((mx + ln, my - 2, mx + ln + 2, my + 1), fill=(250, 200, 70, 255))
    elif state == "peace_photo":                             # 右邊三腳架上的小相機（原創）；手比 YA
        d.line([(56, 40), (52, 62)], fill=WOODD)
        d.line([(56, 40), (60, 62)], fill=WOODD)
        d.line([(56, 40), (56, 62)], fill=WOODD)
        d.rectangle((49, 30, 63, 40), fill=(70, 76, 90, 255), outline=(30, 34, 44, 255))
        d.ellipse((50, 31, 58, 39), fill=(40, 44, 56, 255), outline=(150, 160, 180, 255))
        d.point((53, 33), fill=WHITE)
        d.rectangle((59, 28, 62, 30), fill=(220, 70, 60, 255))
        if i in (1, 2):                                      # YA：兩根手指
            d.line([(hx - 1, hy - 1), (hx - 3, hy - 6)], fill=out, width=2)
            d.line([(hx + 1, hy - 1), (hx + 3, hy - 6)], fill=out, width=2)
            d.line([(hx - 1, hy - 2), (hx - 3, hy - 5)], fill=skin)
            d.line([(hx + 1, hy - 2), (hx + 3, hy - 5)], fill=skin)
    elif state == "popper_pull":                             # 手上的紅白拉炮，拉開以後只剩空殼
        if i < 2:
            d.polygon([(hx - 2, hy + 2), (hx + 7, hy - 8), (hx + 10, hy - 4)], fill=(250, 246, 236, 255), outline=(150, 40, 40, 255))
            d.line([(hx + 1, hy - 1), (hx + 7, hy - 5)], fill=(220, 70, 70, 255), width=2)
            pull = [0, 3][i]
            d.line([(hx - 2, hy + 2), (hx - 4 - pull, hy + 5 + pull)], fill=(200, 180, 150, 255))
    elif state == "jump_rope":                               # 兩手握著繩子把手；跳起來時繩子從腳底下過（在前面）
        lx, rx = (6, 58) if tooth else (12, 52)
        for x in (lx, rx):
            d.rectangle((x - 1, Y(40), x + 1, Y(46)), fill=WOODL, outline=WOODD)
        if i in (1, 3):
            d.line([(lx, Y(46)), (lx + 4, 60), (32, 63), (rx - 4, 60), (rx, Y(46))],
                   fill=(230, 90, 110, 255), width=1, joint="curve")
    # ----- v1.58 新動作的道具 -----
    elif state in ("tent_nap", "tent_tail"):                 # 原創的橘白小帳篷（牆在 x=10，尾巴露在左邊外面）
        camp_tent(d, i, flap=state == "tent_tail")
    elif state == "alpaca_plush":                            # 羊駝玩偶一團一團的捲毛身體，擋住下半身
        PL, PLD, PLO = (246, 236, 218, 255), (214, 196, 170, 255), (170, 150, 120, 255)
        d.ellipse((4, 42, 62, 70), fill=PL, outline=PLO)
        for k in range(8):
            cx = 9 + k * 6.5
            cy = 46 + abs(k - 3.5) * 0.8
            d.arc((cx - 3, cy - 3, cx + 3, cy + 3), 180, 360, fill=PLD)
        for cx, cy in ((14, 54), (24, 57), (36, 58), (48, 55)):
            d.arc((cx - 2, cy - 2, cx + 2, cy + 2), 0, 180, fill=PLD)
        d.polygon([(18, 44), (40, 44), (42, 52), (16, 52)], fill=(214, 84, 70, 255), outline=(140, 50, 40, 255))
        d.line([(17, 48), (41, 48)], fill=(244, 170, 70, 255))
        d.line([(17, 50), (41, 50)], fill=(60, 150, 150, 255))
    elif state == "yarn_push":                               # 右邊一張小木桌，桌上一顆粉紅毛線球：被推 → 掉下去 → 在地上彈一下
        d.rectangle((46, 44, 63, 46), fill=WOODL, outline=WOODD)
        d.line([(50, 47), (50, 63)], fill=WOODD, width=2)
        d.line([(61, 47), (61, 63)], fill=WOODD, width=2)
        bx, by = [(54, 39), (57, 39), (62, 48), (60, 58)][i]
        d.ellipse((bx - 4, by - 4, bx + 4, by + 4), fill=(240, 130, 160, 255), outline=(170, 60, 100, 255))
        d.arc((bx - 3, by - 3, bx + 2, by + 2), 200, 330, fill=(255, 190, 210, 255))
        d.line([(bx - 2, by + 2), (bx + 3, by - 2)], fill=(200, 90, 130, 255))
        if i >= 2:                                           # 毛線一路拉回桌上
            d.line([(54, 44), (bx - 2, by - 3)], fill=(240, 130, 160, 255))
    elif state == "cocoa_wipe":                              # 手上一杯熱可可；喝完嘴巴上一圈咖啡色奶泡鬍子，擦一半、擦乾淨
        if i < 2:
            d.rectangle((hx - 3, hy - 7, hx + 4, hy + 1), fill=(250, 246, 236, 255), outline=out)
            d.rectangle((hx - 2, hy - 6, hx + 3, hy - 5), fill=(150, 100, 70, 255))
            d.arc((hx + 3, hy - 5, hx + 7, hy - 1), 270, 90, fill=out)
        ex, ey = anchors.get("eyes", (32, Y(20)))
        if i in (1, 2):
            w = 7 if i == 1 else 4
            d.chord((ex - w, ey + 5, ex + w, ey + 10), 0, 180, fill=(150, 100, 70, 255))
            for x in range(ex - w + 2, ex + w - 1, 3):
                d.point((x, ey + 9), fill=(250, 236, 220, 255))
    elif state == "snow_steps":                              # 地上一層白雪、身後留下的小腳印、頭上的羊駝毛線帽
        d.rectangle((0, 60, 63, 63), fill=(246, 250, 255, 255))
        d.line([(0, 60), (63, 60)], fill=(200, 214, 236, 255))
        for k in range(i + 1):                               # 走越久腳印越多
            fx_ = 6 + k * 5
            d.ellipse((fx_, 61, fx_ + 2, 62), fill=(196, 210, 232, 255))
        ax, ay = anchors.get("head", (32, Y(10)))
        ay = max(ay, 16)                                     # 齒的頭很高：帽子往下戴一點，才不會被切掉
        d.chord((ax - 12, ay - 10, ax + 12, ay + 12), 180, 360, fill=(246, 236, 218, 255), outline=(170, 150, 120, 255))
        for cx in (ax - 6, ax, ax + 6):
            d.arc((cx - 2, ay - 6, cx + 2, ay - 2), 0, 270, fill=(214, 196, 170, 255))
        d.rectangle((ax - 12, ay - 1, ax + 12, ay + 1), fill=(214, 84, 70, 255), outline=(140, 50, 40, 255))
        d.ellipse((ax - 3, ay - 15, ax + 3, ay - 9), fill=(255, 250, 240, 255), outline=(170, 150, 120, 255))
    elif state == "roast_mallow":                            # 右下角的小營火＋手上的樹枝和棉花糖（越烤越金黃，吃掉就沒了）
        fl = i % 2
        d.polygon([(48, 62), (54, 48 - fl), (60, 62)], fill=(244, 150, 60, 255))
        d.polygon([(51, 62), (54, 53 + fl), (57, 62)], fill=(250, 220, 90, 255))
        d.line([(hx, hy), (hx + 10, hy - 4)], fill=(130, 90, 60, 255), width=1)
        if i < 3:
            col = [(255, 252, 244, 255), (240, 200, 130, 255), (220, 160, 90, 255)][i]
            tx, ty = hx + 11, hy - 5
            d.rounded_rectangle((tx - 2, ty - 2, tx + 2, ty + 2), radius=1, fill=col, outline=(150, 110, 70, 255))
    elif state == "umbrella_spin":                           # 傘柄：從手上斜斜撐到肩膀後面的傘（傘面在 behind_props；齒太大隻，傘面畫在前面）
        d.line([(hx, hy), (UMB_X, UMB_Y + 2)], fill=WOODD, width=2)
        if tooth:
            paper_umbrella(d, i)
        d.arc((hx - 3, hy - 1, hx + 1, hy + 4), 0, 180, fill=WOODD)            # 彎彎的傘柄尾巴
    elif state == "kite":                                    # 風箏線：從舉高的手拉到右上角的風箏（風箏在 action_effects）
        kx, ky = KITE_POS[i]
        d.line([(hx, hy), ((hx + kx) // 2 + 2, (hy + ky) // 2 + 3), (kx, ky + 6)], fill=(140, 140, 160, 255))
    elif state == "water_plant" and i < 3:                   # 原創的綠色小澆水壺（往盆栽那邊傾斜）
        tilt = [0, 2, 3][i]
        d.ellipse((hx - 6, hy - 4 + tilt, hx + 4, hy + 5), fill=(110, 190, 150, 255), outline=out)
        d.line([(hx + 3, hy), (hx + 10, hy - 4 + tilt * 2)], fill=(110, 190, 150, 255), width=2)
        d.arc((hx - 7, hy - 8, hx + 1, hy + 2), 180, 300, fill=out)
    return im


def lie_down(res, anchors, state, i, species):
    """躺下來：把站著的圖轉過去，再加上枕頭、被子（翻肚子只轉 180 度）"""
    deg = LIE_STATES[state]
    cat, tooth = species == "cat", species == "tooth"
    FRAME_INFO["rot"] = deg
    if deg == 180:                                           # 翻肚子：四腳朝天
        sx, sy = 0, -2
        rot = res.transpose(Image.ROTATE_180)
        out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        out.paste(rot, (sx, sy))
        for k, (x, y) in list(anchors.items()):
            anchors[k] = [N - 1 - x + sx, N - 1 - y + sy]
        d = ImageDraw.Draw(out)
        for k, (x, y) in enumerate(((3, 24), (55, 40), (6, 44))):
            if (k + i) % 2 == 0:
                pixel_heart(d, x, y - (i % 2))
        return out
    sx, sy = (0, 1) if tooth else (2, 5)
    rot = res.transpose(Image.ROTATE_90)                     # 逆時針轉：頭在左邊、腳在右邊
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    pl = (0, 47, 26, 62) if tooth else (0, 49, 30, 62)       # 枕頭
    d.rounded_rectangle(pl, radius=5, fill=PILLOW, outline=TOUT)
    d.line([(pl[0] + 4, pl[1] + 4), (pl[2] - 4, pl[1] + 4)], fill=PILLOWS)
    shifted = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    shifted.paste(rot, (sx, sy))
    out = Image.alpha_composite(out, shifted)
    for k, (x, y) in list(anchors.items()):
        anchors[k] = [y + sx, N - 1 - x + sy]
    d = ImageDraw.Draw(out)
    main, dark = BLANKET[species]
    lift = 1 if i in (1, 2) else 0                           # 呼吸：被子一起一伏
    bx0 = 30 if tooth else 31
    top = (2 if tooth else 19) - lift + (1 if tooth and lift else 0)
    blanket = [(bx0, top + 4), (bx0 + 6, top), (52, top + 1), (60, top + 5), (63, top + 12), (63, GROUND),
               (bx0 - 2, GROUND)]
    d.polygon(blanket, fill=main, outline=dark)
    d.line([(bx0, top + 4), (bx0 - 2, GROUND)], fill=WHITE, width=3)          # 被子反摺的白邊
    for x in range(bx0 + 6, 62, 6):                          # 被子上的小點點
        for y in range(top + 6 + (x // 6) % 2 * 3, GROUND - 2, 6):
            d.point([(x, y), (x + 1, y)], fill=dark)
    d.line([(bx0 - 2, GROUND), (63, GROUND)], fill=dark)
    if not tooth:                                            # 尾巴從被子下面露出來
        if cat:
            d.line([(58, GROUND - 2), (61, GROUND - 8), (59, GROUND - 13)], fill=CB, width=4)
            d.ellipse((56, GROUND - 16, 61, GROUND - 11), fill=CB, outline=OUT_CAT)
        else:
            d.polygon([(56, GROUND - 7), (62, GROUND - 6), (63, GROUND), (55, GROUND)], fill=TBLUE, outline=OUT)
            d.line([(58, GROUND - 6), (59, GROUND)], fill=TBAND)
            d.line([(61, GROUND - 6), (62, GROUND)], fill=TBAND)
    if state == "lounge":                                    # 齒：躺著哼歌（睡午覺的 Z 是程式畫的，往左走才不會反過來）
        for k, (x, y) in enumerate(((40, 2), (50, 4))):
            if (k + i) % 2 == 0:
                music_note(d, x, y)
    return out


def paper_umbrella(d, i):
    """v1.53 原創的小紙傘：八片紅白輪流，轉的時候顏色往前跑一格"""
    r = 13
    for k in range(8):
        a0 = 180 + k * 22.5
        d.pieslice((UMB_X - r, UMB_Y - 9, UMB_X + r, UMB_Y + 9), a0, a0 + 22.5,
                   fill=[(240, 120, 120, 255), (252, 236, 210, 255)][(k + i) % 2], outline=(150, 70, 70, 255))
    d.line([(UMB_X - r, UMB_Y), (UMB_X + r, UMB_Y)], fill=(150, 70, 70, 255))
    for x in (UMB_X - r, UMB_X - r // 2, UMB_X, UMB_X + r // 2, UMB_X + r):   # 傘骨尾端的小圓點
        d.point((x, UMB_Y + 1), fill=(150, 70, 70, 255))
    d.rectangle((UMB_X - 1, UMB_Y - 11, UMB_X, UMB_Y - 9), fill=WOODD)


def firefly(fx, x, y, i):
    """v1.51 原創的小螢火蟲：深色小身體＋一閃一閃的黃綠色尾巴光"""
    glow = (220, 250, 120, 120 if i % 2 else 200)
    fx.ellipse((x - 3, y - 2, x + 3, y + 4), fill=glow)
    fx.point([(x, y), (x, y - 1)], fill=(60, 50, 40, 255))
    fx.point((x, y + 1), fill=(250, 255, 170, 255))


def action_effects(res, state, i, Y, anchors, cat, tooth):
    """畫在外框外面的特效（星星、泡泡、汗滴…）"""
    fx = ImageDraw.Draw(res)
    hx, hy = anchors.get("hand", (32, 40))
    if state == "tail_wiggle" and i in (1, 3):                  # 尾巴甩動的線
        fx.line([(2, 48), (5, 46)], fill=OUT)
        fx.line([(7, 45), (9, 44)], fill=OUT)
    elif state == "shed" and i == 3:                            # 換上新皮，閃閃發亮
        for x, y in ((9, Y(10)), (55, Y(8)), (58, Y(40)), (6, Y(36))):
            sparkle(fx, x, y)
    elif state == "knead" and i in (1, 3):                      # 呼嚕呼嚕
        for k, x in enumerate((53, 57)):
            yy = Y(4) - k * 2
            fx.point([(x, yy), (x + 1, yy - 1), (x + 2, yy), (x + 3, yy - 1)], fill=CLID)
    elif state == "brush":                                      # 牙膏泡泡
        hx, hy = anchors["hand"]
        spots = [((hx - 12, hy - 7), (hx - 5, hy - 8)), ((hx - 13, hy - 6), (hx - 8, hy - 9), (hx - 4, hy - 7)),
                 ((hx - 11, hy - 8), (hx - 6, hy - 6)), ((hx - 12, hy - 8), (hx - 7, hy - 9), (hx - 9, hy - 2))][i]
        for k, (x, y) in enumerate(spots):
            bubble(fx, x, y, 2 if k % 2 == 0 else 1)
    elif state == "shine":                                      # 一道光從身上滑過＋星星
        gx = [14, 28, 42, 56][i]
        body = (TW[:3], TS[:3])
        px = res.load()
        for y in range(N):                                      # 身體先蒙上一層淡淡的冷色，光才看得出來
            for x in range(N):
                if px[x, y][:3] in body:
                    px[x, y] = (226, 236, 250, 255) if px[x, y][:3] == TW[:3] else (198, 214, 236, 255)
        tinted = ((226, 236, 250), (198, 214, 236))
        for y in range(Y(2), Y(54)):
            x0 = gx - (y - Y(2)) // 3
            for x in range(x0 - 3, x0 + 2):
                if 0 <= x < N and px[x, y][:3] in tinted:
                    px[x, y] = (255, 250, 214, 255) if x in (x0 - 3, x0 + 1) else WHITE
        stars = [((58, Y(6)), (3, Y(40))), ((61, Y(14)), (6, Y(4)), (60, Y(46))),
                 ((57, Y(4)), (2, Y(24))), ((60, Y(30)), (5, Y(8)))][i]
        for k, (x, y) in enumerate(stars):
            sparkle(fx, x, y, 3 if k == 0 else 2)
    elif state == "shiver":
        fx.ellipse((55, Y(6), 59, Y(11)), fill=(150, 210, 245, 255), outline=TOUT)   # 冷汗
        fx.point((56, Y(8)), fill=WHITE)
        dx = -1 if i % 2 == 0 else 1                            # 整隻左右抖
        moved = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        moved.paste(res, (dx, 0))
        res = moved
        for k in anchors:
            anchors[k] = [anchors[k][0] + dx, anchors[k][1]]
        fx = ImageDraw.Draw(res)
        for x in ((1, 2) if i % 2 == 0 else (61, 62)):          # 發抖的線
            fx.line([(x, Y(20)), (x, Y(25))], fill=TOUT)
        candy(fx, 55, 58)                                       # 讓齒害怕的糖果
    # ----- v1.28 新動作的特效 -----
    out = OUT_CAT if cat else (TOUT if tooth else OUT)
    hx, hy = anchors.get("hand", (40, 40))
    if state == "dance":                                        # 音符飄來飄去
        for k, (x, y) in enumerate(((4, Y(8)), (55, Y(4)), (58, Y(28)))):
            if (k + i) % 2 == 0:
                music_note(fx, x, y - i % 2)
    elif state == "wave":                                       # 揮手的小弧線
        if i % 2 == 0:
            fx.line([(hx + 3, hy - 4), (hx + 5, hy - 2)], fill=out)
            fx.line([(hx + 4, hy - 7), (hx + 7, hy - 4)], fill=out)
    elif state == "sneeze":
        if i == 1:                                              # 鼻子癢癢
            for x in (46, 49, 52):
                fx.point((x, Y(14)), fill=out)
        elif i == 2:                                            # 哈啾！噴出去的小水滴
            for x, y in ((44, Y(26)), (49, Y(23)), (51, Y(28)), (56, Y(25)), (47, Y(31)), (58, Y(30))):
                fx.rectangle((x, y, x + 1, y + 1), fill=(130, 190, 240, 255))
                fx.point((x, y), fill=WHITE)
            fx.line([(44, Y(20)), (49, Y(18))], fill=out)
            fx.line([(45, Y(32)), (50, Y(34))], fill=out)
    elif state == "think":
        if i < 3:                                               # 頭上冒出想法泡泡，裡面是「…」（左右對稱，往左走也不會反）
            by = i % 2
            fx.ellipse((50, by, 61, by + 9), fill=WHITE, outline=out)
            fx.point([(48, by + 10), (47, by + 12)], fill=out)
            fx.point([(x, by + 5) for x in range(53, 53 + 2 * (i + 1), 2)], fill=out)
        else:                                                   # 想到了！小燈泡亮起來
            fx.ellipse((51, 1, 59, 9), fill=GLOW, outline=out)
            fx.rectangle((53, 9, 57, 11), fill=(170, 176, 190, 255), outline=out)
            fx.point((54, 4), fill=WHITE)
            for x0, y0, x1, y1 in ((49, 1, 47, 0), (61, 1, 63, 0), (49, 6, 47, 7), (61, 6, 63, 7)):
                fx.line([(x0, y0), (x1, y1)], fill=GLOW)
    elif state == "exercise" and i >= 2:                        # 流汗了
        sweat(fx, 54, Y(8))
    elif state == "look" and i in (1, 3):
        x = 56 if i == 1 else 4
        for k in range(3):
            fx.point((x + k * 2 * (1 if i == 1 else -1), Y(12)), fill=out)
    elif state == "bask":                                       # 暖呼呼的熱氣
        for k, x in enumerate((20, 28)):
            yy = Y(3) - (i + k) % 2
            fx.point([(x, yy), (x + 1, yy - 1), (x + 2, yy), (x + 3, yy - 1)], fill=(240, 150, 90, 255))
    elif state == "yawn" and i == 2:                            # 打哈欠打到流眼淚
        fx.point([(46, Y(20)), (46, Y(21))], fill=(130, 190, 240, 255))
    elif state == "hunt":
        if i == 0:
            exclaim(fx, 52, Y(0), out)
        elif i == 1:                                            # 撲過去的速度線
            for y in (Y(30), Y(38), Y(46)):
                fx.line([(1, y), (6, y)], fill=out)
    elif state == "loaf" and i in (1, 3):                       # 呼嚕呼嚕
        for k, x in enumerate((53, 57)):
            yy = Y(4) - k * 2
            fx.point([(x, yy), (x + 1, yy - 1), (x + 2, yy), (x + 3, yy - 1)], fill=CLID)
    elif state == "box" and i == 3:
        for x, y in ((6, 22), (58, 20), (4, 6)):
            sparkle(fx, x, y)
    elif state == "scratch":                                    # 柱子上的抓痕＋飛出來的麻繩屑
        for k, (x, y) in enumerate(((50, 14), (53, 17), (56, 15), (51, 26), (55, 29))):
            if k <= 2 + i % 2:
                fx.line([(x, y), (x + 1, y + 4)], fill=(250, 240, 210, 255))
        if i % 2:
            fx.point([(60, 20), (62, 24), (61, 29)], fill=ROPE)
    elif state == "puff":
        if i == 0:
            exclaim(fx, 55, max(1, Y(1)), out)
    elif state == "floss" and i % 2:
        sparkle(fx, 32, Y(1) if Y(1) > 2 else 2)
        sparkle(fx, 55, Y(6), 1)
    elif state == "gargle":
        if i == 2:                                              # 咕嚕咕嚕的泡泡
            for k, (x, y, r) in enumerate(((47, Y(9), 3), (54, Y(4), 2), (42, Y(3), 2), (58, Y(12), 1))):
                bubble(fx, x, max(r, y), r)
        elif i == 3:
            for x, y in ((55, Y(6)), (8, Y(4)), (60, Y(34))):
                sparkle(fx, x, max(2, y))
    elif state == "mirror" and i % 2:
        sparkle(fx, hx + 7, hy - 15)
        sparkle(fx, hx - 4, hy - 13, 1)
    elif state == "apple" and i == 3:
        pixel_heart(fx, 52, max(0, Y(2)))
    # ----- v1.30 新動作的特效 -----
    elif state == "doze":
        if i in (1, 2):                                         # 頭上飄小 z（左右對稱的 z 不會被翻反）
            zx, zy = 50, max(1, Y(4) - i * 2)
            fx.line([(zx, zy), (zx + 3, zy)], fill=ZCOL)
            fx.line([(zx + 3, zy), (zx, zy + 3)], fill=ZCOL)
            fx.line([(zx, zy + 3), (zx + 3, zy + 3)], fill=ZCOL)
            if i == 2:                                          # 鼻涕泡泡
                fx.ellipse((40, Y(24), 46, Y(30)), outline=(150, 200, 240, 255), fill=(220, 240, 255, 255))
                fx.point((42, Y(26)), fill=WHITE)
        elif i == 3:                                            # 驚醒！
            exclaim(fx, 54, max(1, Y(0)), out)
            for x0 in (6, 56):
                fx.line([(x0, Y(14)), (x0 + 2, Y(12))], fill=out)
    elif state == "zone":                                       # 頭上飄一朵小雲＋「…」
        by = 1 + i % 2
        fx.ellipse((46, by, 60, by + 7), fill=WHITE, outline=out)
        fx.point([(x, by + 3) for x in range(49, 49 + 2 * (1 + i % 3), 2)], fill=out)
    elif state == "tea" and i in (0, 1, 3):                     # 熱氣（吹的時候往旁邊飄）
        cx = hx - (0 if i != 1 else -3)
        for k in range(2):
            x0 = cx - 2 + k * 3
            y0 = hy - 11 - (i + k) % 2
            fx.line([(x0, y0), (x0 + 1, y0 - 2), (x0, y0 - 4)], fill=(220, 220, 230, 255))
        if i == 1:                                              # 呼～吹一吹
            for y in (Y(28), Y(30)):
                fx.point([(hx - 8, y), (hx - 6, y)], fill=out)
        if i == 3:
            pixel_heart(fx, 52, max(0, Y(1)))
    elif state == "drink" and i in (1, 3):                      # 濺起來的小水滴
        for x, y in ((24, 40), (40, 39), (20, 37), (44, 36)):
            fx.point((x, y), fill=WATER)
            fx.point((x, y - 1), fill=WHITE)
    elif state == "slowblink" and i in (2, 3):                  # 慢慢眨眼 → 冒出小愛心
        pixel_heart(fx, 52, max(0, Y(3) - (i - 2) * 2))
        if i == 3:
            pixel_heart(fx, 7, max(0, Y(6)))
    elif state == "fluoride":
        px = res.load()
        if i in (1, 2):                                         # 全身蒙上一層淡藍色的氟
            for y in range(N):
                for x in range(N):
                    if px[x, y][:3] in (TW[:3], TS[:3], TSH[:3]):
                        px[x, y] = FLUOR if px[x, y][:3] != TS[:3] else (140, 196, 232, 255)
        if i == 0:                                              # 一滴一滴的藍色凝膠掉下來
            for x, y in ((20, 1), (32, 0), (44, 2)):
                fx.ellipse((x - 1, y, x + 1, y + 3), fill=(110, 180, 236, 255))
        else:
            stars = [((58, Y(8)), (5, Y(30))), ((60, Y(20)), (4, Y(6)), (58, Y(44))), ((57, Y(4)), (6, Y(18)))][i - 1]
            for k, (x, y) in enumerate(stars):
                sparkle(fx, x, max(2, y), 3 if k == 0 else 2)
    # ----- v1.40 新動作的特效 -----
    elif state == "chirp" and i in (1, 2):                      # 小小的聲音弧線（嘰）
        for k in range(i):
            fx.arc((50 + k * 3, Y(12) - 3 - k, 56 + k * 3, Y(12) + 3 + k), -50, 50, fill=out)
    elif state == "tongue_tap" and i in (0, 2):                 # 舌頭碰到的地方冒出小點點
        fx.point([(44, 62), (47, 61), (50, 62)], fill=(214, 120, 132, 255))
    elif state == "dig":                                        # 扒起來的墊材碎屑
        for k, (x, y) in enumerate(((10, 58), (6, 54), (14, 52), (54, 57), (58, 53), (50, 51))):
            if (k + i) % 2 == 0:
                fx.rectangle((x, y - i % 2, x + 1, y + 1 - i % 2), fill=(176, 130, 80, 255))
    elif state == "zoomies":                                    # 速度線
        for k, y in enumerate((Y(30), Y(40), Y(50))):
            x = 1 + (k + i) % 2 * 2
            fx.line([(x, y), (x + 5, y)], fill=out)
    elif state == "chatter":                                    # 窗外飛過的原創小鳥（藍色圓圓的）
        bx, by = 50 + i * 2, 4 + (i % 2)
        fx.ellipse((bx, by, bx + 7, by + 5), fill=(110, 160, 220, 255), outline=out)
        fx.point((bx + 5, by + 1), fill=out)
        fx.polygon([(bx + 7, by + 2), (bx + 9, by + 3), (bx + 7, by + 4)], fill=(240, 180, 80, 255))
        fx.line([(bx + 2, by + (0 if i % 2 else 3)), (bx + 4, by + 2)], fill=(70, 110, 170, 255))
        if i % 2:
            fx.line([(40, Y(20)), (43, Y(18))], fill=out)
            fx.line([(41, Y(23)), (44, Y(23))], fill=out)
    elif state == "rub":                                        # 蹭蹭的弧線＋小愛心
        if i % 2:
            fx.arc((52, Y(10), 60, Y(22)), -60, 60, fill=out)
        if i == 3:
            pixel_heart(fx, 6, max(0, Y(4)))
    elif state == "gift_mouse":                                 # 原創的毛線老鼠：灰色毛線球身體＋粉紅耳朵＋尾巴
        mx, my = (36, Y(24)) if i < 3 else (46, 56)
        fx.ellipse((mx, my, mx + 9, my + 6), fill=(170, 170, 182, 255), outline=out)
        fx.line([(mx + 2, my + 2), (mx + 6, my + 4)], fill=(140, 140, 156, 255))
        fx.ellipse((mx + 6, my - 2, mx + 9, my + 1), fill=(240, 170, 180, 255), outline=out)
        fx.line([(mx, my + 3), (mx - 4, my + 5)], fill=(200, 80, 90, 255))
        if i == 3:
            pixel_heart(fx, 52, 46)
    elif state == "milk":                                       # 原創的小牛奶盒
        mx, my = hx - 3, hy - 8
        fx.rectangle((mx, my, mx + 6, my + 9), fill=WHITE, outline=TOUT)
        fx.polygon([(mx, my), (mx + 3, my - 3), (mx + 6, my)], fill=(230, 236, 246, 255), outline=TOUT)
        fx.rectangle((mx + 1, my + 3, mx + 5, my + 6), fill=(110, 160, 226, 255))
        if i == 3:
            sparkle(fx, 56, Y(6))
    elif state == "brrr":                                       # 冒出的冷氣＋小雪花
        for k, (x, y) in enumerate(((4, Y(10)), (58, Y(16)), (8, Y(30)), (56, Y(36)))):
            if (k + i) % 2 == 0:
                fx.point([(x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], fill=(150, 210, 245, 255))
        fx.ellipse((34 + i, Y(30) - i, 40 + i, Y(34) - i), fill=(230, 244, 252, 200))
    elif state == "dentist":                                    # 頭上的小鏡子（原創的長柄圓鏡）
        mx = 44 + (i % 2) * 2
        fx.line([(mx, 12), (mx + 6, 2)], fill=(150, 156, 170, 255), width=1)
        fx.ellipse((mx - 4, 10, mx + 1, 15), fill=MIRROR, outline=TOUT)
        if i == 3:
            sparkle(fx, 56, 6)
    elif state == "rope":                                       # 牙線跳繩：一下在腳下、一下在頭上
        if i % 2 == 0:
            fx.line([(6, 63), (32, 63), (58, 63)], fill=(96, 200, 186, 255))
            fx.line([(6, 62), (6, Y(36))], fill=(96, 200, 186, 255))
            fx.line([(58, 62), (58, Y(36))], fill=(96, 200, 186, 255))
        else:
            fx.arc((4, 0, 60, 30), 180, 360, fill=(96, 200, 186, 255))
            fx.line([(4, 15), (6, Y(36))], fill=(96, 200, 186, 255))
            fx.line([(60, 15), (58, Y(36))], fill=(96, 200, 186, 255))
    elif state == "braces":                                     # 矯正線：一條銀色的線＋一顆一顆小方塊
        y = Y(40)
        fx.line([(16, y), (48, y)], fill=SILVER)
        for x in range(18, 48, 6):
            fx.rectangle((x, y - 1, x + 2, y + 1), fill=(180, 190, 206, 255), outline=TOUT)
        sparkle(fx, [20, 32, 44, 26][i], y - 2, 2)
    # ----- v1.47 新動作的特效 -----
    elif state == "warm_rock":                                  # 暖暖的熱氣往上飄
        for k, x in enumerate((8, 54)):
            yy = 50 - (i + k * 2) % 4 * 2
            fx.point([(x, yy), (x + 1, yy - 1), (x, yy - 2), (x + 1, yy - 3)], fill=(250, 186, 110, 255))
        if i in (1, 2):
            pixel_heart(fx, 52, max(0, Y(2)))
    elif state == "bug_watch":                                  # 原創的小飛蟲：灰色小點＋一閃一閃的翅膀
        bx, by = [(32, 2), (50, 6), (34, 1), (14, 6)][i]
        fx.rectangle((bx, by + 1, bx + 1, by + 2), fill=(70, 60, 60, 255))
        fx.point([(bx - 1, by), (bx + 2, by)] if i % 2 else [(bx - 1, by + 1), (bx + 2, by + 1)], fill=(200, 220, 240, 255))
        px, py = [(14, 6), (32, 2), (50, 6), (32, 2)][i]       # 剛剛飛過的路線（虛線）
        fx.point([(px + (bx - px) * k // 4, py + (by - py) * k // 4) for k in (1, 2, 3)], fill=(180, 170, 170, 255))
    elif state == "shake":                                      # 甩出來的灰塵
        for k, (x, y) in enumerate(((3, Y(30)), (60, Y(28)), (5, Y(46)), (58, Y(48)), (10, Y(14)), (54, Y(12)))):
            if (k + i) % 2 == 0:
                fx.rectangle((x, y, x + 1, y + 1), fill=(196, 176, 150, 255))
    elif state == "lick_drop":                                  # 原創的綠葉子，水滴慢慢滴下來
        fx.polygon([(36, 0), (54, 2), (46, 7)], fill=(110, 180, 90, 255), outline=(60, 120, 60, 255))
        fx.line([(38, 1), (50, 3)], fill=(150, 210, 120, 255))
        dy_ = [6, 9, 13, None][i]
        if dy_ is not None:
            fx.ellipse((43, dy_, 46, dy_ + 4), fill=(140, 200, 245, 255), outline=(70, 130, 200, 255))
            fx.point((44, dy_ + 1), fill=WHITE)
        else:
            sparkle(fx, 48, Y(18), 2, (140, 200, 245, 255))
    elif state == "mealworm" and i == 3:                        # 吃完了，好滿足
        pixel_heart(fx, 50, max(0, Y(6)))
    elif state == "butterfly":                                  # 原創的小蝴蝶：淡紫色＋黃色圓點翅膀
        bx, by = [(46, 14), (40, 2), (34, 0), (52, 10)][i]
        flap = i % 2
        for wx in (bx - 4, bx + 2):
            fx.ellipse((wx, by - flap, wx + 4, by + 4 - flap), fill=(196, 170, 236, 255), outline=(110, 80, 150, 255))
        fx.point([(bx - 2, by + 1), (bx + 5, by + 1)], fill=(248, 210, 96, 255))
        fx.line([(bx + 1, by), (bx + 1, by + 4)], fill=(70, 50, 70, 255))
        if i == 3:
            fx.point([(48, 6), (56, 4)], fill=(196, 170, 236, 255))
    elif state == "cat_yawn" and i in (1, 2):                   # 兩顆小尖牙
        my = Y(26)
        fx.line([(30, my), (30, my + 1)], fill=WHITE)
        fx.line([(34, my), (34, my + 1)], fill=WHITE)
        if i == 2:
            fx.point([(44, Y(4)), (46, Y(3)), (48, Y(4))], fill=(150, 150, 170, 255))
    elif state == "tail_chase":                                 # 轉圈圈的弧線
        fx.arc((2, Y(34), 62, Y(64)), [200, 290, 20, 110][i], [260, 350, 80, 170][i], fill=OUT_CAT)
    elif state == "curtain" and i == 3:
        exclaim(fx, 22, max(0, Y(0)), OUT_CAT)
    elif state == "gum" and i >= 2:                             # 粉紅色泡泡越吹越大，最後一格啵一聲
        my = Y(29)
        r = 4 if i == 2 else 8
        fx.ellipse((32 - r, my - r + 2, 32 + r, my + r + 2), fill=(250, 170, 200, 220), outline=(220, 110, 150, 255))
        fx.point((32 - r // 2, my - r // 2 + 2), fill=WHITE)
    elif state == "brush_sword" and i == 1:                     # 揮下去的弧線
        fx.arc((28, Y(14), 62, Y(50)), 200, 300, fill=(150, 210, 240, 255))
    elif state == "brush_sword" and i == 2:
        sparkle(fx, 56, Y(20), 2)
    elif state == "floss_count" and i == 2:                     # 想一想：還夠用嗎？
        for k in range(3):
            fx.point((44 + k * 3, max(0, Y(4))), fill=TOUT)
    elif state == "abacus" and i == 3:
        sparkle(fx, 56, Y(8), 2)
    # ----- v1.50 新動作的特效 -----
    elif state == "stalk" and i in (1, 3):                      # 尾巴尖小小抖動的線
        fx.line([(1, 50), (3, 49)], fill=OUT)
        fx.line([(2, 53), (4, 53)], fill=OUT)
    elif state == "moss_nap":                                   # 頭上飄一個小小的 z
        zx, zy = 48 + i % 2, max(0, Y(6) - i)
        fx.line([(zx, zy), (zx + 3, zy)], fill=OUT)
        fx.line([(zx + 3, zy), (zx, zy + 3)], fill=OUT)
        fx.line([(zx, zy + 3), (zx + 3, zy + 3)], fill=OUT)
    elif state == "wipe_mouth" and i == 3:
        sparkle(fx, 44, Y(24), 2)
    elif state == "log_climb" and i == 2:                       # 爬到上面了！
        pixel_heart(fx, 50, max(0, Y(4)))
    elif state == "moon_gaze":                                  # 原創的黃色彎月＋一閃一閃的小星星
        fx.ellipse((46, 1, 58, 13), fill=(250, 226, 130, 255))
        fx.ellipse((49, -1, 61, 11), fill=(0, 0, 0, 0))
        for k, (x, y) in enumerate(((36, 4), (60, 16), (42, 12))):
            if (k + i) % 2 == 0:
                sparkle(fx, x, y, 1, (250, 236, 170, 255))
        firefly(fx, [8, 14, 20, 14][i], [30, 26, 30, 34][i], i)     # v1.51 優化：旁邊多一隻飛來飛去的螢火蟲
    elif state == "feather":                                    # 原創的白色羽毛慢慢飄下來
        fx_x, fx_y = [(30, 0), (46, 4), (18, 8), (36, 14)][i]
        fx.line([(fx_x - 3, fx_y + 4), (fx_x + 3, fx_y - 1)], fill=(150, 150, 170, 255))
        fx.ellipse((fx_x - 3, fx_y - 2, fx_x + 3, fx_y + 3), fill=(250, 250, 255, 255), outline=(170, 170, 190, 255))
    elif state == "tail_wrap" and i == 3:
        pixel_heart(fx, 50, max(0, Y(4)))
    elif state == "blep" and i in (1, 2):                       # 發呆：頭上三個小點
        for k in range(3):
            fx.point((44 + k * 3, max(0, Y(4))), fill=OUT_CAT)
    elif state == "push_cup" and i == 3:
        exclaim(fx, 50, max(0, Y(2)), OUT_CAT)
    elif state == "floss_swing" and i in (0, 2):                # 盪起來的風
        x0 = 4 if i == 0 else 56
        fx.line([(x0, Y(30)), (x0 + 3, Y(30))], fill=TOUT)
        fx.line([(x0, Y(36)), (x0 + 2, Y(36))], fill=TOUT)
    elif state == "cheese" and i == 3:
        pixel_heart(fx, 52, max(0, Y(4)))
    elif state == "water_cup" and i == 3:
        sparkle(fx, 54, Y(14), 2, (140, 200, 245, 255))
    elif state == "sunbathe":                                   # 原創的小太陽（圓圓的，光芒一閃一閃）
        fx.ellipse((50, 0, 60, 10), fill=(255, 214, 90, 255), outline=(240, 160, 60, 255))
        for k, (a, b, c, e) in enumerate(((47, 5, 45, 5), (55, 12, 55, 14), (48, 11, 46, 13), (62, 8, 63, 9))):
            if (k + i) % 2 == 0:
                fx.line([(a, b), (c, e)], fill=(250, 200, 80, 255))
    elif state == "chased":                                     # 嚇到冒汗
        sweat(fx, 50, max(0, Y(10)))
    # ----- v1.51 新動作的特效 -----
    elif state == "tail_pillow":                                 # 頭上飄一個小小的 z
        zx, zy = 48 + i % 2, max(0, Y(6) - i)
        fx.line([(zx, zy), (zx + 3, zy)], fill=OUT)
        fx.line([(zx + 3, zy), (zx, zy + 3)], fill=OUT)
        fx.line([(zx, zy + 3), (zx + 3, zy + 3)], fill=OUT)
    elif state == "puddle_look" and i == 3:
        pixel_heart(fx, 52, max(0, Y(4)))
    elif state == "firefly_watch":                               # 原創的小螢火蟲：黃綠色亮亮的尾巴
        bx, by = [(10, 10), (30, 2), (52, 10), (58, 4)][i]
        firefly(fx, bx, by, i)
    elif state == "teaser" and i in (1, 2):
        exclaim(fx, 12, max(0, Y(4)), OUT_CAT)
    elif state == "mirror_hiss" and i in (1, 2):                 # 生氣的小線條
        for k in range(3):
            fx.line([(4 + k * 3, max(0, Y(6)) + k), (6 + k * 3, max(0, Y(3)) + k)], fill=OUT_CAT)
    elif state == "mirror_hiss" and i == 3:                      # 發現是自己，有點不好意思
        sweat(fx, 50, max(0, Y(10)))
    elif state == "fish_snack" and i % 2:
        sparkle(fx, 58, Y(20), 1)
    elif state == "dumbbell" and i in (1, 3):                    # 用力！
        sweat(fx, 50, max(0, Y(8)))
    elif state == "star_count":                                  # 夜空的小星星一顆一顆亮起來
        for k, (x, y) in enumerate(((7, 6), (19, 3), (47, 4), (58, 11))):
            if k <= i:
                sparkle(fx, x, y, 2, (250, 214, 90, 255))
    elif state == "harmonica":                                   # 飄出來的小音符（原創的短短幾個音，沒有現成的曲子）
        nx, ny = [(10, 18), (8, 12), (12, 16), (6, 10)][i]
        fx.line([(nx + 2, ny - 5), (nx + 2, ny)], fill=TOUT)
        fx.ellipse((nx - 1, ny - 1, nx + 2, ny + 2), fill=TOUT)
        fx.line([(nx + 2, ny - 5), (nx + 4, ny - 4)], fill=TOUT)
    elif state == "bento" and i == 3:
        pixel_heart(fx, 52, max(0, Y(4)))
    elif state == "water_plant" and i in (1, 2):                 # 澆出來的水滴
        for k in range(3):
            fx.point((58 + (k % 2), 36 + k * 3 + i), fill=(120, 190, 240, 255))
    elif state == "water_plant" and i == 3:
        sparkle(fx, 56, 30, 2)
    # ----- v1.52 新動作的特效 -----
    elif state == "firefly_tail":                                # 小螢火蟲飛過來，停在胖尾巴的尖端
        bx, by = [(14, 30), (6, 44), (3, 53), (3, 53)][i]
        firefly(fx, bx, by, i)
        if i == 3:
            pixel_heart(fx, 50, max(0, Y(4)))
    elif state == "cricket_sniff":                               # 右下角一隻原創的小蟋蟀＋飄過來的味道（彎彎的線）
        cx_, cy_ = [58, 57, 58, 56][i], 59
        fx.ellipse((cx_ - 4, cy_ - 2, cx_ + 3, cy_ + 2), fill=(120, 84, 50, 255), outline=(70, 46, 26, 255))
        fx.line([(cx_ - 1, cy_ - 2), (cx_ - 4, cy_ - 6)], fill=(70, 46, 26, 255))
        fx.line([(cx_ + 1, cy_ + 2), (cx_ + 4, cy_ + 4)], fill=(70, 46, 26, 255))
        for k in range(2):
            yy = 46 + k * 4 + (i % 2)
            fx.line([(52, yy), (50, yy - 1), (48, yy), (46, yy - 1)], fill=(170, 200, 150, 255))
    elif state == "dig_peek" and i == 3:
        exclaim(fx, 50, 14, OUT)
    elif state == "hide_snack" and i == 2:                       # 回頭看：有沒有被發現？
        sweat(fx, 12, max(0, Y(10)))
    elif state == "hide_snack" and i == 3:
        sparkle(fx, 56, 42, 2)
    elif state == "stocking":                                    # 外面飄著小雪花
        for k, (x, y) in enumerate(((6, 8), (58, 14), (10, 30), (56, 34))):
            if (k + i) % 2 == 0:
                sparkle(fx, x, y + i, 1, (230, 240, 255, 255))
    elif state == "laptop_nap":                                  # 頭上飄一個小小的 z
        zx, zy = 48 + i % 2, max(0, Y(6) - i)
        fx.line([(zx, zy), (zx + 3, zy)], fill=OUT_CAT)
        fx.line([(zx + 3, zy), (zx, zy + 3)], fill=OUT_CAT)
        fx.line([(zx, zy + 3), (zx + 3, zy + 3)], fill=OUT_CAT)
    elif state == "floss_fish" and i == 3:
        sparkle(fx, 10, 16, 2)
        pixel_heart(fx, 50, max(0, Y(2)))
    elif state == "bubble_bath":                                 # 一顆一顆往上飄的泡泡
        for k, (x, y) in enumerate(((10, 24), (52, 18), (20, 12), (46, 6))):
            bubble(fx, x, y - i * 2 + (k % 2) * 3, 2 if k % 2 else 3)
    elif state == "tug_war" and i in (1, 2):                     # 用力拉！
        sweat(fx, 6, max(0, Y(8)))
    elif state == "tug_war" and i == 3:
        sparkle(fx, 32, 4, 2)
    elif state == "clap" and i % 2:                              # 拍手的小亮線
        for a, b, c, e in ((26, Y(31), 24, Y(28)), (38, Y(31), 40, Y(28)), (32, Y(30), 32, Y(27))):
            fx.line([(a, max(0, b)), (c, max(0, e))], fill=(250, 200, 80, 255))
    elif state == "thumbs_up" and i in (1, 3):
        sparkle(fx, 56, max(0, Y(24)), 2)
    # ----- v1.53 新動作的特效 -----
    elif state == "firefly_head":                               # 小螢火蟲從右邊飛過來，停在頭頂正中間
        bx, by = [(56, 10), (40, 2), (32, 2), (32, 2)][i]
        firefly(fx, bx, max(2, by), i)
        if i == 3:
            pixel_heart(fx, 50, max(0, Y(8)))
    elif state == "dig_out" and i in (2, 3):                    # 抖抖抖：土屑往兩邊噴
        for k, (x, y) in enumerate(((8, 40), (56, 38), (4, 50), (60, 48), (12, 30), (52, 28))):
            if (k + i) % 2 == 0:
                fx.rectangle((x, Y(y), x + 1, Y(y) + 1), fill=(150, 110, 74, 255))
        if i == 3:
            for x, y in ((6, Y(28)), (58, Y(26))):
                fx.line([(x, y), (x, y + 4)], fill=OUT)
    elif state == "heat_pack":                                  # 暖暖包冒出彎彎的熱氣
        for k, x in enumerate((48, 53, 58)):
            yy = 42 - ((i + k) % 3) * 3
            fx.line([(x, yy), (x + 1, yy - 2), (x, yy - 4), (x + 1, yy - 6)], fill=(250, 190, 120, 255))
    elif state == "snow_window" and i == 2:
        sparkle(fx, 44, 8, 1, (230, 240, 255, 255))
    elif state == "stocking_bell" and i in (2, 3):              # 鈴鐺叮叮響（兩條小線）
        by = Y(25) if cat else Y(29)
        for side in (-1, 1):
            fx.line([(32 + side * 6, by + 2), (32 + side * 8, by)], fill=(244, 200, 70, 255))
        if i == 3:
            sparkle(fx, 54, max(0, Y(10)), 2)
    elif state == "door_wait" and i in (1, 3):                  # 尾巴甩動的小線
        fx.line([(4, Y(30)), (6, Y(28))], fill=OUT_CAT)
    elif state == "magnify_check" and i == 3:                   # 沒有蛀牙！閃亮亮
        for x, y in ((8, Y(10)), (56, Y(6)), (6, Y(40))):
            sparkle(fx, x, max(0, y), 2)
    elif state == "towel_dry" and i < 3:                        # 甩出來的小水滴
        for k, (x, y) in enumerate(((6, 14), (58, 10), (4, 26), (60, 24))):
            if (k + i) % 2 == 0:
                fx.ellipse((x - 1, Y(y) - 1, x + 1, Y(y) + 2), fill=(120, 190, 240, 255))
    elif state == "towel_dry" and i == 3:
        for x, y in ((10, Y(8)), (54, Y(4)), (58, Y(36)), (6, Y(34))):
            sparkle(fx, x, max(0, y))
    elif state == "fish_release" and i >= 2:                    # 杯子裡冒泡泡
        for k in range(2):
            bubble(fx, 52 + k * 4, 46 - ((i + k) % 2) * 3, 1 + k)
    elif state == "umbrella_spin" and i % 2:                    # 轉圈圈的小弧線
        fx.arc((UMB_X - 18, UMB_Y - 12, UMB_X + 11, UMB_Y + 10), 200, 250, fill=(150, 70, 70, 255))
    elif state == "kite":                                       # 原創的菱形小風箏：黃藍兩色，尾巴三個小蝴蝶結
        kx, ky = KITE_POS[i]
        fx.polygon([(kx, ky - 6), (kx + 5, ky), (kx, ky + 6), (kx - 5, ky)], fill=(250, 210, 80, 255), outline=(150, 110, 40, 255))
        fx.polygon([(kx, ky - 6), (kx + 5, ky), (kx, ky)], fill=(110, 170, 230, 255))
        fx.polygon([(kx, ky), (kx - 5, ky), (kx, ky + 6)], fill=(110, 170, 230, 255))
        fx.line([(kx, ky + 6), (kx - 2 + i % 2, ky + 10), (kx + 1, ky + 14)], fill=(150, 110, 40, 255))
        for k, (x, y) in enumerate(((kx - 2 + i % 2, ky + 10), (kx + 1, ky + 14))):
            fx.point([(x - 1, y), (x + 1, y)], fill=(240, 110, 110, 255))
    # ----- v1.54 新動作的特效 -----
    elif state == "rain_window" and i == 3:
        sparkle(fx, 46, 6, 1, (220, 236, 255, 255))
    elif state == "cricket_content":                            # 尾巴尖輕輕抖（兩條小線）＋滿足的小愛心
        if i in (1, 3):
            for k, (x, y) in enumerate(((3, Y(46)), (5, Y(52)))):
                fx.line([(x, y), (x - 2, y + 1)], fill=OUT)
        if i == 2:
            pixel_heart(fx, 50, max(0, Y(10)))
    elif state == "goose_sniff" and i == 2:                     # 嚇一跳：頭上一個「！」、往後的速度線
        fx.rectangle((48, max(0, Y(2)), 49, max(0, Y(2)) + 5), fill=(220, 70, 60, 255))
        fx.rectangle((48, max(0, Y(2)) + 7, 49, max(0, Y(2)) + 8), fill=(220, 70, 60, 255))
        for yy in (30, 38, 46):
            fx.line([(2, Y(yy)), (7, Y(yy))], fill=OUT)
    elif state == "snow_pat" and i in (1, 3):
        sparkle(fx, 44 if i == 1 else 56, 14, 1, (230, 240, 255, 255))
    elif state == "bell_run" and i in (0, 2):                   # 鈴鐺叮叮響
        by = Y(25) if cat else Y(29)
        for side in (-1, 1):
            fx.line([(32 + side * 6, by + 2), (32 + side * 8, by)], fill=(244, 200, 70, 255))
    elif state == "door_greet" and i >= 2:
        pixel_heart(fx, 46, max(0, Y(6)))
        if i == 3:
            pixel_heart(fx, 54, max(0, Y(14)))
    elif state == "apple_bite" and i == 1:                      # 咔嚓！果肉小碎屑
        for x, y in ((hx - 10, hy - 8), (hx - 12, hy - 3), (hx - 9, hy + 1)):
            fx.point((x, y), fill=(250, 240, 200, 255))
        fx.line([(hx - 14, hy - 10), (hx - 11, hy - 8)], fill=OUT)
        fx.line([(hx - 15, hy - 5), (hx - 12, hy - 5)], fill=OUT)
    elif state == "apple_bite" and i == 3:
        sparkle(fx, 10, max(0, Y(10)), 2)
    elif state == "magnify_bug" and i >= 2:                     # 嚇到冒冷汗
        for x, y in ((10, Y(12)), (54, Y(10))):
            fx.ellipse((x - 1, max(0, y) - 1, x + 1, max(0, y) + 2), fill=(120, 190, 240, 255))
        if i == 2:
            fx.rectangle((31, max(0, Y(-4)), 32, max(0, Y(-4)) + 4), fill=(220, 70, 60, 255))
    elif state == "towel_cape":                                 # 跑起來的速度線
        for yy in (34, 42, 50):
            if (yy // 8 + i) % 2 == 0:
                fx.line([(1, Y(yy)), (5, Y(yy))], fill=(150, 190, 220, 255))
    elif state == "umbrella_shake" and i < 3:                   # 甩出來的水珠
        side = -1 if i % 2 == 0 else 1
        for k, (dx_, dy_) in enumerate(((8, 6), (11, 12), (7, 16))):
            x, y = hx + 4 + side * dx_, hy + dy_
            fx.ellipse((x - 1, y - 1, x + 1, y + 2), fill=(120, 190, 240, 255))
    elif state == "bubble_wand" and i >= 1:                     # 一串泡泡往右上飄
        for k in range(i + 1):
            bubble(fx, hx + 6 + k * 5, max(2, hy - 10 - k * 6 - i), 1 + (k + i) % 3)
    # ----- v1.55 新動作的特效 -----
    elif state == "train_tongue" and i == 3:                    # 點到煙囪：小火車「嘟」冒一顆小音符
        music_note(fx, 54, 18)
    elif state == "night_patrol":                               # 夜裡一閃一閃的小星星
        for k, (x, y) in enumerate(((6, 6), (22, 2), (40, 8))):
            if (k + i) % 2 == 0:
                sparkle(fx, x, y, 1, (255, 246, 200, 255))
    elif state == "rain_door":                                  # 門外的雨：斜斜的雨絲一條一條往下，地上一小攤水
        for k, (x, y0) in enumerate(((4, 16), (14, 26), (50, 20), (60, 32), (8, 40), (56, 44))):
            yy = 14 + (y0 + i * 6 + k * 3) % 40
            fx.line([(x, yy), (x - 1, yy + 3)], fill=(150, 200, 240, 255))
        fx.ellipse((18, 61, 46, 63), fill=(150, 200, 240, 200))
    elif state == "bag_dive" and i in (1, 2):                   # 沙沙沙：袋子旁邊的小線條
        for side, x in ((-1, 4), (1, 60)):
            fx.line([(x, 44 + i * 2), (x + side * 3, 42 + i * 2)], fill=OUT)
            fx.line([(x, 50 + i * 2), (x + side * 3, 50 + i * 2)], fill=OUT)
    elif state == "bag_dive" and i == 3:
        sparkle(fx, 10, max(0, Y(8)), 2)
        sparkle(fx, 54, max(0, Y(4)), 2)
    elif state == "train_startle" and i == 2:                   # 嚇一跳：頭上一個紅色「！」
        exclaim(fx, 52, max(0, Y(2)), (220, 70, 60, 255))
    elif state == "teaser_tired":                               # 喘氣：頭邊兩滴汗、嘴巴旁邊呼呼的小線
        sweat(fx, 10, max(0, Y(10)))
        if i in (0, 2):
            fx.line([(50, Y(28)), (54, Y(27))], fill=OUT)
            fx.line([(51, Y(31)), (55, Y(31))], fill=OUT)
    elif state == "harmonica_bow" and i == 0:
        music_note(fx, 6, max(0, Y(6)))
        music_note(fx, 54, max(0, Y(2)))
    elif state == "harmonica_bow" and i == 3:                   # 鞠躬完：觀眾拍手的小愛心
        pixel_heart(fx, 6, max(0, Y(8)))
        pixel_heart(fx, 52, max(0, Y(4)))
    elif state == "apple_floss" and i == 3:
        sparkle(fx, 10, max(0, Y(10)), 2)
        sparkle(fx, 54, max(0, Y(14)), 1)
    elif state == "fish_feed" and i in (0, 2):                  # 飼料一顆一顆掉進杯子
        for k in range(3):
            fx.point((50 + k * 3, 44 + (k * 2 + i) % 6), fill=(200, 140, 70, 255))
    elif state == "fish_feed" and i in (1, 3):                  # 小魚吃到了，冒泡泡
        bubble(fx, 58, 46, 1)
        bubble(fx, 61, 41, 1)
    elif state == "bubble_poke":                                # 最後一顆大泡泡：飄著 → 手指碰到 → 「啵」破掉 → 小水珠和星光
        bx, by = min(57, hx + 4), max(5, hy - 16)
        if i <= 1:
            fx.ellipse((bx - 5, by - 5, bx + 5, by + 5), fill=(220, 240, 255, 90), outline=(150, 190, 230, 255))
            fx.arc((bx - 3, by - 4, bx + 2, by + 1), 180, 270, fill=WHITE)
        elif i == 2:
            for a in range(8):
                ang = a * math.pi / 4
                x0, y0 = bx + math.cos(ang) * 3, by + math.sin(ang) * 3
                x1, y1 = bx + math.cos(ang) * 7, by + math.sin(ang) * 7
                fx.line([(x0, y0), (x1, y1)], fill=(150, 190, 230, 255))
        else:
            sparkle(fx, bx, by, 2)
            for x, y in ((bx - 4, by + 4), (bx + 4, by + 3)):
                fx.point((x, y), fill=(150, 190, 230, 255))
    elif state == "camera_snap" and i == 2:                     # 喀嚓！閃光燈一閃（白色的光芒）
        cx_, cy_ = hx - 4, hy - 1
        for a in range(8):
            ang = a * math.pi / 4
            fx.line([(cx_ + math.cos(ang) * 6, cy_ + math.sin(ang) * 6), (cx_ + math.cos(ang) * 12, cy_ + math.sin(ang) * 12)],
                    fill=(255, 250, 210, 255))
        fx.ellipse((cx_ - 4, cy_ - 4, cx_ + 4, cy_ + 4), fill=(255, 255, 240, 180))
    elif state == "camera_snap" and i == 3:
        sparkle(fx, 54, max(0, Y(6)), 2)
    # ----- v1.56 新動作的特效 -----
    elif state == "jelly_gaze":                                 # 水母玩偶觸手的光點往上飄成小光球
        for k in range(2):
            y = 34 - ((i * 5 + k * 9) % 18)
            fx.point((50 + k * 8, y), fill=(170, 240, 250, 255))
            fx.point((50 + k * 8, y - 1), fill=(220, 250, 255, 200))
        if i == 3:
            pixel_heart(fx, 6, max(0, Y(8)))
    elif state == "lotus_watch" and i == 3:                     # 荷花開好了：小星光
        sparkle(fx, 58, 34, 2)
        sparkle(fx, 44, 40, 1)
    elif state == "leaf_shade":                                 # 白天的太陽光（右上角）被葉子擋住
        fx.ellipse((54, 0, 63, 9), fill=(255, 226, 120, 255))
        if i % 2:
            for x, y in ((50, 4), (52, 11), (58, 13)):
                fx.point((x, y), fill=(255, 226, 120, 255))
    elif state == "jelly_paw" and i in (1, 3):                  # 拍到了：小小的晃動線
        fx.line([(48, 24), (46, 22)], fill=OUT_CAT)
        fx.line([(48, 30), (45, 30)], fill=OUT_CAT)
    elif state == "shadow_chase" and i in (1, 3):               # 跑起來的速度線
        for y in (44, 50):
            fx.line([(2, y), (7, y)], fill=OUT)
            fx.line([(57, y + 2), (62, y + 2)], fill=OUT)
    elif state == "laptop_wake" and i >= 1:                     # 螢幕的光照在臉上；最後一格嚇一跳
        if i == 3:
            exclaim(fx, 52, max(0, Y(2)), (220, 70, 60, 255))
        else:
            for k in range(3):
                fx.point((20 + k * 12, Y(14) - k % 2), fill=(220, 244, 255, 255))
    elif state == "floss_dive" and i == 2:                      # 彈起來：腳下的小彈跳線
        fx.line([(26, 62), (30, 58)], fill=OUT)
        fx.line([(38, 62), (34, 58)], fill=OUT)
    elif state == "floss_dive" and i == 3:                      # 噗通！水花往兩邊濺
        for x, y in ((8, 36), (4, 30), (56, 34), (60, 28), (14, 30), (50, 30)):
            fx.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(150, 210, 250, 255))
    elif state == "mirror_smile" and i == 2:                    # 叮！牙齒閃一下
        sparkle(fx, 40, max(0, Y(18)), 3, (255, 255, 255, 255))
        sparkle(fx, 58, max(0, Y(30)), 2)
    elif state == "mirror_smile" and i == 3:
        pixel_heart(fx, 8, max(0, Y(6)))
    elif state == "brush_train" and i in (0, 2):                # 刷出來的小泡泡
        bubble(fx, 50, 44, 1)
        bubble(fx, 56, 40, 1)
    elif state == "brush_train" and i == 3:                     # 刷得亮晶晶
        sparkle(fx, 50, 46, 2)
        sparkle(fx, 60, 40, 1)
    elif state == "hula_hoop":                                  # 轉起來的弧線
        fx.arc((0, Y(40), 8, Y(52)), 90, 270, fill=OUT)
        fx.arc((56, Y(40), 63, Y(52)), 270, 90, fill=OUT)
    elif state == "paint_easel" and i == 3:
        sparkle(fx, 36, 6, 2)
        music_note(fx, 6, max(0, Y(6)))
    # ----- v1.57 新動作的特效 -----
    elif state == "drop_lick" and i == 3:                       # 水珠喝光了：小星光
        sparkle(fx, 48, 40, 2, (190, 230, 250, 255))
    elif state == "bug_wait":                                   # 一隻原創的小飛蟲繞著荷花飛，最後一格被咬到（不見了）
        if i < 3:
            bx, by = [(50, 30), (42, 24), (36, 30)][i]
            fx.point([(bx, by), (bx + 1, by)], fill=(60, 50, 40, 255))
            fx.point([(bx, by - 1), (bx + 1, by - 1)], fill=(220, 236, 255, 255))
        else:
            pixel_heart(fx, 8, max(0, Y(6)))
        if i in (1, 2):                                         # 尾巴尖抖動的小線
            fx.line([(3, 50), (6, 48)], fill=OUT)
    elif state == "wool_wrap" and i in (1, 3):                  # 暖呼呼：頭上冒一點熱氣
        for x in (24, 40):
            fx.point([(x, max(0, Y(2))), (x + 1, max(0, Y(0))), (x, max(0, Y(-2)))], fill=(255, 220, 200, 255))
    elif state == "popper_startle" and i == 1:                  # 碰！紙花噴出來＋驚嚇的豎線
        for x, y, col in ((50, 44, (230, 80, 80, 255)), (54, 38, (80, 150, 230, 255)), (58, 46, (250, 200, 70, 255)),
                          (46, 40, (80, 190, 140, 255)), (60, 40, (230, 80, 80, 255))):
            fx.rectangle((x, y, x + 1, y + 1), fill=col)
        exclaim(fx, 8, max(0, Y(0)), (220, 70, 60, 255))
        for x in (14, 50):
            fx.line([(x, max(0, Y(4))), (x, max(0, Y(8)))], fill=OUT_CAT)
    elif state == "popper_startle" and i == 2:
        sweat(fx, 46, max(0, Y(10)))
    elif state == "lotus_paddle" and i in (1, 3):               # 撥起來的小水花
        for x, y in ((40, 46), (44, 42), (48, 45), (36, 43)):
            fx.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(150, 210, 250, 255))
    elif state == "boat_breeze":                                # 海風：左邊吹過來的風線
        off = i % 2 * 3
        for y in (14, 24):
            fx.line([(56 - off, y), (62 - off, y)], fill=(150, 190, 230, 255))
        if i == 3:
            music_note(fx, 56, max(0, Y(4)))
    elif state == "cup_backstroke":                             # 划水的水花（左右輪流）
        x0 = 8 if i in (0, 1) else 52
        for dx, y in ((0, 38), (3, 35), (-3, 36)):
            fx.ellipse((x0 + dx - 1, y - 1, x0 + dx + 1, y + 1), fill=(150, 210, 250, 255))
    elif state == "party_blower" and i == 2:                    # 噗～：紙捲笛前端的小紙花
        sparkle(fx, 60, max(0, Y(24)), 2)
        music_note(fx, 6, max(0, Y(4)))
    elif state == "peace_photo" and i == 2:                     # 喀嚓！相機閃光
        fx.ellipse((50, 26, 62, 38), fill=(255, 255, 240, 200))
        sparkle(fx, 56, 24, 3, (255, 255, 255, 255))
    elif state == "peace_photo" and i == 3:
        pixel_heart(fx, 8, max(0, Y(6)))
    elif state == "popper_pull" and i >= 2:                     # 彩色紙花噴出來、慢慢飄下
        fall = (i - 2) * 6
        for k, (x, y) in enumerate(((44, 6), (50, 2), (56, 8), (40, 12), (60, 14), (48, 16), (54, 20))):
            col = [(230, 80, 80, 255), (80, 150, 230, 255), (250, 200, 70, 255), (80, 190, 140, 255)][k % 4]
            fx.rectangle((x, y + fall, x + 1, y + fall + 1), fill=col)
        if i == 2:
            fx.line([(hx + 2, hy - 4), (hx + 8, hy - 14)], fill=(250, 200, 70, 255))
            fx.line([(hx + 4, hy - 2), (hx + 12, hy - 8)], fill=(80, 150, 230, 255))
    elif state == "jump_rope" and i in (1, 3):                  # 跳起來：腳底下的小彈跳線
        fx.line([(24, 62), (27, 59)], fill=OUT)
        fx.line([(40, 62), (37, 59)], fill=OUT)
    # ----- v1.58 新動作的特效 -----
    elif state == "tent_nap":                                   # 帳篷頂上飄小小的 z
        zx = 46 + i
        fx.line([(zx, 6), (zx + 3, 6), (zx, 9), (zx + 3, 9)], fill=(120, 130, 190, 255))
        if i in (1, 2):
            fx.line([(zx + 5, 1), (zx + 7, 1), (zx + 5, 3), (zx + 7, 3)], fill=(120, 130, 190, 255))
    elif state == "tent_tail" and i in (1, 3):                  # 尾巴甩動的小線
        fx.line([(1, 30), (4, 28)], fill=OUT_CAT)
    elif state in ("star_watch", "star_wish") and i < 3:        # 一顆流星從右上往左下劃過去（拖一條光尾巴）
        sx, sy = [(50, 14), (36, 20), (22, 26)][i]
        for k in range(1, 6):
            fx.point((sx + k * 2, sy - k), fill=(255, 240, 180, max(60, 240 - k * 36)))
        sparkle(fx, sx, sy, 2, (255, 244, 180, 255))
    elif state == "star_watch" and i == 3:
        pixel_heart(fx, 8, max(0, Y(6)))
    elif state == "star_wish" and i == 3:                       # 許完願：小星光
        for x, y in ((10, 8), (54, 14), (8, 30)):
            sparkle(fx, x, y, 2, (255, 236, 140, 255))
    elif state == "alpaca_plush" and i in (1, 2):               # 暖呼呼：頭上冒一點熱氣
        for x in (22, 36):
            fx.point([(x, max(0, Y(4))), (x + 1, max(0, Y(2))), (x, max(0, Y(0)))], fill=(255, 220, 200, 255))
    elif state == "bubble_swat":                                # 一顆原創的肥皂泡飄過來，拍到就「啵」
        if i < 3:
            bx, by = [(54, 10), (44, 8), (36, 2)][i]
            fx.ellipse((bx - 4, by - 4 + 4, bx + 4, by + 4 + 4), outline=(170, 200, 250, 255))
            fx.point((bx - 2, by + 2), fill=WHITE)
        else:
            for x, y in ((30, 4), (42, 4), (36, 0), (36, 10)):
                fx.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(190, 225, 250, 255))
            exclaim(fx, 52, max(0, Y(2)), (80, 130, 220, 255))
    elif state == "yarn_push" and i == 3:                       # 掉到地上「咚」
        fx.line([(56, 61), (54, 59)], fill=OUT_CAT)
        fx.line([(63, 60), (63, 57)], fill=OUT_CAT)
    elif state == "cocoa_wipe" and i == 0:                      # 熱可可的熱氣
        for x in (hx - 1, hx + 2):
            fx.point([(x, hy - 9), (x + 1, hy - 11), (x, hy - 13)], fill=(230, 220, 220, 255))
    elif state == "cocoa_wipe" and i == 3:                      # 擦乾淨了：閃亮
        sparkle(fx, 44, max(0, Y(26)), 2)
        sparkle(fx, 18, max(0, Y(10)), 2)
    elif state == "snow_steps":                                 # 小雪花慢慢飄
        for k, (x, y) in enumerate(((8, 4), (22, 14), (52, 8), (58, 24), (4, 26))):
            yy = (y + i * 3) % 40
            fx.point([(x, yy), (x - 1, yy), (x + 1, yy), (x, yy - 1), (x, yy + 1)], fill=(236, 244, 255, 255))
    elif state == "roast_mallow" and i == 2:                    # 吹一吹：嘴巴前面的小風線
        fx.line([(46, max(0, Y(24))), (50, max(0, Y(23)))], fill=(200, 210, 230, 255))
        fx.line([(46, max(0, Y(27))), (51, max(0, Y(27)))], fill=(200, 210, 230, 255))
    elif state == "roast_mallow" and i == 3:
        pixel_heart(fx, 8, max(0, Y(6)))
    elif state == "warmup" and i == 0:                          # 伸展：頭上的小星光
        sparkle(fx, 32, 1, 2)
    shift = SHIFT.get(state, [0, 0, 0, 0])[i]
    if shift:                                                   # 整隻左右晃（跳舞、炸毛發抖）
        moved = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        moved.paste(res, (shift, 0))
        res = moved
        for k in anchors:
            anchors[k] = [anchors[k][0] + shift, anchors[k][1]]
        FRAME_INFO["shift"] = shift
    return res


SHIFT = {"warmup": [0, -2, 2, 0], "shadow_chase": [-4, 0, 4, 0], "hula_hoop": [-1, 1, -1, 1], "train_tongue": [0, 2, 3, 0], "bell_run": [-3, 0, 3, 0], "towel_cape": [-2, 0, 2, 0], "dig_out": [0, 0, -2, 2], "dance": [-2, 0, 2, 0], "puff": [0, -1, 1, 0], "zoomies": [-3, 0, 3, 0], "rub": [0, 2, 3, 1],
         "brrr": [-1, 1, -1, 1], "shake": [-1, 1, -1, 1], "tail_chase": [-2, 0, 2, 0],
         "floss_swing": [-2, 0, 2, 0], "chased": [2, 3, 4, 3]}         # 這些動作每一格整張圖往左右移幾格


SPIN_FRAMES = 12


def spin_frames(acc, outfit):
    """齒 doesn't sleep — it turns around in place like a 3D object.

    The body is treated as a solid of revolution: every row is a circle whose radius comes from the
    front silhouette. The front picture is wrapped onto the front half, the back picture onto the back
    half, then simple lighting is applied. Roots, arms and ear cups are separate pieces that orbit the
    vertical axis and are drawn behind or in front of the body depending on their depth.
    """
    import math as _m
    front = gecko("idle", 0, "base", outfit, "tooth", tex=True)[0]
    backv = gecko("idle", 0, "base", outfit, "tooth", back=True, tex=True)[0]
    fp, bp = front.load(), backv.load()
    rows = {}
    for y in range(N):
        xs = [x for x in range(N) if fp[x, y][3] > 0]
        if xs:
            rows[y] = ((xs[0] + xs[-1] + 1) / 2, (xs[-1] - xs[0] + 1) / 2)

    sleeve = SLEEVE.get(outfit)
    CUSH = (246, 232, 214, 255)

    def shade(c, k):
        return (min(255, int(c[0] * k)), min(255, int(c[1] * k)), min(255, int(c[2] * k)), c[3])

    out = []
    for f in range(SPIN_FRAMES):
        th = 2 * _m.pi * f / SPIN_FRAMES
        ct, st_ = _m.cos(th), _m.sin(th)
        img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        parts_back, parts_front = [], []

        def root(off):
            u, z = off * ct, -off * st_
            x = round(32 + u)
            col = TW if z >= 0 else shade(TW, 0.86)

            def draw():
                d.polygon([(x - 9, 44), (x + 9, 44), (x + 6, 58), (x - 6, 58)], fill=col, outline=TOUT)
                d.ellipse((x - 6, 54, x + 6, 62), fill=col, outline=TOUT)
                d.polygon([(x - 8, 45), (x + 8, 45), (x + 5, 57), (x - 5, 57)], fill=col)
            return z, draw

        def arm(side):
            ra = 29
            u, z = side * ra * ct, -side * ra * st_
            x = 32 + u
            col = TW if z >= 0 else shade(TW, 0.86)

            def draw():
                d.ellipse((round(x) - 3, 37, round(x) + 3, 48), fill=col, outline=TOUT)
                if sleeve:
                    d.ellipse((round(x) - 3, 37, round(x) + 3, 42 if outfit in SHORT_SLEEVE else 45),
                              fill=sleeve if z >= 0 else shade(sleeve, 0.86), outline=TOUT)
            return z, draw, (round(x), 46)

        def cup(side):
            rc = 30
            u, z = side * rc * ct, -side * rc * st_
            x = round(32 + u)
            w = max(2, round(4 * abs(st_) + 2))          # a disc: thin when seen edge-on

            def draw():
                d.ellipse((x - w, 13, x + w, 28), fill=HP, outline=TOUT)
                if w > 2:
                    d.ellipse((x - w + 2, 16, x + w - 2, 25), fill=HPA if z >= 0 else HPC)
            return z, draw

        def bud(side):
            rc = 28
            u, z = side * rc * ct, -side * rc * st_
            x = round(32 + u)

            def draw():
                d.rectangle((x - 1, 21, x + 1, 23), fill=CABLE, outline=CABLED)
            return z, draw

        pieces = [root(-10), root(10)]
        arm_l, arm_r = arm(-1), arm(1)
        pieces += [arm_l[:2], arm_r[:2]]
        if acc == "overear":
            pieces += [cup(-1), cup(1)]
        elif acc == "wired":
            pieces += [bud(-1), bud(1)]
        for z, draw in sorted(pieces, key=lambda p: p[0]):
            if z < 0:
                draw()

        # ---- body: wrap the front/back pictures around the rows ----
        ip = img.load()
        for y, (c, r) in rows.items():
            for x in range(int(c - r), int(c + r) + 1):
                if not 0 <= x < N:
                    continue
                sx = max(-1.0, min(1.0, (x + 0.5 - c) / r))
                a = _m.asin(sx)
                b_ = (a - th + _m.pi) % (2 * _m.pi) - _m.pi
                if abs(b_) <= _m.pi / 2:
                    tx, src = c + r * _m.sin(b_) - 0.5, fp
                else:
                    tx, src = c - r * _m.sin(b_) - 0.5, bp
                tx = min(N - 1, max(0, round(tx)))
                col = src[tx, y]
                if col[3] == 0:
                    # the dip between the two cusps is a groove running front-to-back:
                    # you only see the gap from the front or the back, not from the side
                    if abs(ct) > 0.7:
                        continue
                    col = TW
                k = 0.80 + 0.22 * _m.cos(a + 0.55)        # light from the front-left
                ip[x, y] = shade(col, k)

        for z, draw in sorted(pieces, key=lambda p: p[0]):
            if z >= 0:
                draw()
        if acc == "overear":                               # headband over the top
            rx = max(1.5, 30 * abs(ct))
            d.arc((32 - rx, -1, 32 + rx, 38), 180, 360, fill=HP, width=3)
            if rx > 4:
                d.arc((32 - rx + 2, 2, 32 + rx - 2, 38), 200, 340, fill=CUSH, width=1)

        img = add_outline(img, TOUT)

        # anchors for accessories at this angle
        anchors = {"head": [32, 10], "hand": list(arm_r[2])}
        r_eye = rows.get(20, (32, 20))[1]
        r_neck = rows.get(35, (32, 25))[1]
        if ct > 0.35:
            anchors["eyes"] = [round(32 + r_eye * st_ * 0.85), 20]
        if ct > 0.2:
            anchors["neck"] = [round(32 + r_neck * st_ * 0.85), 35]
        bx, by, bw, bh = TOOTH_BAND
        tag = [round(32 + r_neck * st_ * 0.9 - bw * ct / 2), by, round(bw * ct), bh] if ct > 0.6 else None
        out.append((img, anchors, tag))
    return out


def add_outline(img, color, size=None):
    w, h = img.size
    src = img.load(); res = img.copy(); rp = res.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] == 0:
                for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + ddx, y + ddy
                    if 0 <= xx < w and 0 <= yy < h and src[xx, yy][3] > 0:
                        rp[x, y] = color
                        break
    return res


def make_capsule(folder):
    """Original 'word capsule' (32x32) that drops at 9:00 with today's Japanese words.
    Pastel-blue lid, cream base, a little sakura sticker; opens to show a paper slip."""
    os.makedirs(folder, exist_ok=True)
    LID, LIDD, LIDL = (140, 196, 242, 255), (104, 160, 214, 255), (214, 236, 255, 255)
    BASE_, BASED = (252, 244, 226, 255), (226, 212, 186, 255)
    SAK, SAKD = (255, 176, 200, 255), (236, 120, 156, 255)
    PAPER, INK = (255, 255, 250, 255), (90, 80, 110, 255)
    for kind in ("closed", "open"):
        g = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(g)
        # bottom half
        d.chord((5, 6, 27, 28), 0, 180, fill=BASE_)
        d.arc((7, 8, 25, 26), 30, 150, fill=BASED)
        if kind == "closed":
            d.chord((5, 6, 27, 28), 180, 360, fill=LID)
            d.arc((8, 9, 24, 25), 200, 260, fill=LIDL, width=2)        # shine
            d.line([(5, 17), (27, 17)], fill=LIDD)                       # seam
            # sakura sticker
            import math as _m
            for k in range(5):
                a = -_m.pi / 2 + k * 2 * _m.pi / 5
                x, y = 20 + 2.6 * _m.cos(a), 11 + 2.6 * _m.sin(a)
                d.ellipse((x - 1.6, y - 1.6, x + 1.6, y + 1.6), fill=SAK)
            d.point((20, 11), fill=SAKD)
        else:
            # lid popped up and tilted, paper slip coming out
            d.polygon([(9, 2), (13, 12), (19, 12), (16, 2)], fill=PAPER)
            d.line([(12, 5), (15, 5)], fill=INK); d.line([(12, 8), (16, 8)], fill=INK)
            d.chord((1, -4, 21, 14), 170, 350, fill=LID)
            d.line([(1, 6), (21, 2)], fill=LIDD)
            d.line([(5, 17), (27, 17)], fill=BASED)
            for x, y in ((24, 6), (27, 11), (22, 2), (6, 14)):
                d.point((x, y), fill=SPARK)
        add_outline(g, (70, 70, 96, 255)).save(f"{folder}/capsule_{kind}.png")


def make_gift(folder):
    """Original wrapped present (32x32) that drops every 30 minutes."""
    os.makedirs(folder, exist_ok=True)
    BOX, BOXD, RIB, RIBD = (124, 214, 190, 255), (84, 176, 154, 255), (244, 110, 150, 255), (200, 70, 110, 255)
    for kind in ("closed", "open"):
        g = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(g)
        d.rectangle((6, 16, 25, 29), fill=BOX)
        d.rectangle((6, 26, 25, 29), fill=BOXD)
        d.rectangle((14, 16, 17, 29), fill=RIB)
        if kind == "closed":
            d.rectangle((4, 11, 27, 16), fill=BOX)
            d.line([(4, 16), (27, 16)], fill=BOXD)
            d.rectangle((14, 11, 17, 16), fill=RIB)
            d.ellipse((8, 5, 16, 12), fill=RIB); d.ellipse((15, 5, 23, 12), fill=RIB)   # bow
            d.ellipse((10, 7, 14, 10), fill=RIBD); d.ellipse((17, 7, 21, 10), fill=RIBD)
            d.rectangle((14, 8, 17, 12), fill=RIB)
        else:
            d.polygon([(2, 6), (22, 2), (24, 7), (4, 11)], fill=BOX)                    # lid flying off
            d.polygon([(11, 4), (14, 4), (16, 9), (13, 9)], fill=RIB)
            d.rectangle((8, 13, 23, 16), fill=(255, 248, 210, 255))
            for x, y in ((10, 9), (20, 8), (26, 12), (6, 13)):
                d.point((x, y), fill=SPARK)
        add_outline(g, (70, 60, 70, 255)).save(f"{folder}/gift_{kind}.png")


# ---------- accessories (32x32 each; pivot = pixel that lands on the character's anchor) ----------
ACC_OUT = (60, 48, 52, 255)


def acc_img():
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def acc_knit_beanie():
    im, d = acc_img()
    d.chord((5, 6, 27, 30), 180, 360, fill=(236, 104, 70, 255))
    for x in range(8, 26, 3):
        d.line([(x, 10), (x, 17)], fill=(210, 80, 56, 255))
    d.rectangle((5, 16, 26, 20), fill=(250, 236, 214, 255))
    d.ellipse((13, 1, 19, 7), fill=(250, 236, 214, 255))
    return im, (16, 19), "head", "毛線帽"


def acc_straw_hat():
    im, d = acc_img()
    d.ellipse((1, 15, 30, 21), fill=(236, 204, 120, 255))
    d.chord((8, 5, 24, 26), 180, 360, fill=(240, 212, 132, 255))
    d.rectangle((8, 13, 23, 15), fill=(214, 70, 70, 255))
    for x in range(4, 29, 4):
        d.point((x, 18), fill=(206, 170, 90, 255))
    return im, (16, 19), "head", "草帽"


def acc_party_hat():
    im, d = acc_img()
    d.polygon([(16, 2), (24, 20), (8, 20)], fill=(130, 170, 240, 255))
    d.line([(12, 13), (20, 9)], fill=(255, 220, 90, 255), width=2)
    d.line([(10, 18), (23, 13)], fill=(255, 130, 170, 255), width=2)
    d.ellipse((13, 0, 19, 5), fill=(255, 220, 90, 255))
    return im, (16, 20), "head", "派對帽"


def acc_flower_crown():
    im, d = acc_img()
    d.arc((3, 12, 29, 24), 180, 360, fill=(90, 160, 80, 255), width=2)
    for x, c in ((5, (255, 160, 190, 255)), (11, (255, 230, 120, 255)), (16, (255, 255, 255, 255)),
                 (21, (255, 160, 190, 255)), (27, (255, 230, 120, 255))):
        y = 17 - (3 if 9 < x < 24 else 0)
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=c)
        d.point((x, y), fill=(240, 150, 60, 255))
    return im, (16, 19), "head", "花圈"


def acc_little_crown():
    im, d = acc_img()
    d.polygon([(7, 19), (7, 9), (11, 14), (16, 6), (21, 14), (25, 9), (25, 19)], fill=(250, 204, 70, 255))
    d.rectangle((7, 16, 25, 19), fill=(226, 170, 40, 255))
    for x, c in ((11, (230, 70, 90, 255)), (16, (80, 160, 240, 255)), (21, (230, 70, 90, 255))):
        d.rectangle((x - 1, 17, x, 18), fill=c)
    d.point([(16, 7), (7, 10), (25, 10)], fill=(255, 245, 180, 255))
    return im, (16, 19), "head", "小皇冠"


def acc_round_glasses():
    im, d = acc_img()
    for cx in (7, 25):
        d.ellipse((cx - 6, 10, cx + 6, 22), outline=(110, 70, 50, 255), width=2)
        d.point((cx - 3, 13), fill=(255, 255, 255, 255))
    d.line([(13, 15), (19, 15)], fill=(110, 70, 50, 255), width=1)
    return im, (16, 16), "face", "圓框眼鏡"


def acc_sunglasses():
    im, d = acc_img()
    for cx in (7, 25):
        d.rounded_rectangle((cx - 6, 11, cx + 6, 20), radius=3, fill=(40, 40, 52, 255))
        d.line([(cx - 4, 13), (cx - 1, 13)], fill=(150, 160, 200, 255))
    d.line([(13, 13), (19, 13)], fill=(40, 40, 52, 255), width=2)
    return im, (16, 16), "face", "墨鏡"


def acc_star_necklace():
    im, d = acc_img()
    d.line([(8, 0), (16, 8)], fill=(240, 200, 80, 255))
    d.line([(24, 0), (16, 8)], fill=(240, 200, 80, 255))
    pts = []
    import math as _m
    for k in range(10):
        r = 5 if k % 2 == 0 else 2
        a = -_m.pi / 2 + k * _m.pi / 5
        pts.append((16 + r * _m.cos(a), 13 + r * _m.sin(a)))
    d.polygon(pts, fill=(255, 220, 80, 255))
    return im, (16, 0), "neck", "星星項鍊"


def acc_bow_tie():
    im, d = acc_img()
    d.polygon([(16, 4), (8, 0), (8, 9)], fill=(214, 60, 80, 255))
    d.polygon([(16, 4), (24, 0), (24, 9)], fill=(214, 60, 80, 255))
    d.rectangle((14, 2, 18, 6), fill=(170, 40, 60, 255))
    return im, (16, 0), "neck", "領結"


def acc_bell():
    im, d = acc_img()
    d.ellipse((11, 2, 21, 12), fill=(250, 204, 70, 255))
    d.line([(12, 8), (20, 8)], fill=(200, 150, 40, 255))
    d.rectangle((15, 9, 17, 11), fill=(120, 80, 30, 255))
    d.point((13, 4), fill=(255, 245, 190, 255))
    return im, (16, 1), "neck", "小鈴鐺"


def acc_balloon():
    im, d = acc_img()
    d.ellipse((14, 0, 27, 14), fill=(240, 80, 90, 255))
    d.point([(17, 3), (17, 4), (18, 3)], fill=(255, 200, 200, 255))
    d.polygon([(19, 14), (22, 14), (20, 16)], fill=(200, 60, 70, 255))
    d.line([(20, 16), (17, 22), (19, 27), (16, 31)], fill=(120, 120, 130, 255))
    return im, (16, 31), "hand", "氣球"


def acc_bubble_tea():
    im, d = acc_img()
    d.polygon([(10, 12), (22, 12), (20, 28), (12, 28)], fill=(226, 196, 160, 255))
    d.rectangle((10, 10, 22, 12), fill=(250, 250, 250, 255))
    for x, y in ((13, 25), (16, 26), (19, 25), (14, 22), (18, 23)):
        d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(60, 40, 40, 255))
    d.line([(17, 10), (20, 2)], fill=(240, 110, 140, 255), width=2)
    return im, (12, 20), "hand", "珍珠奶茶"


def acc_ice_cream():
    im, d = acc_img()
    d.polygon([(11, 14), (21, 14), (16, 30)], fill=(222, 170, 100, 255))
    d.line([(13, 17), (19, 23)], fill=(190, 140, 80, 255))
    d.line([(19, 17), (14, 24)], fill=(190, 140, 80, 255))
    d.ellipse((9, 4, 23, 16), fill=(255, 170, 200, 255))
    d.point([(13, 7), (18, 9), (15, 12)], fill=(255, 255, 255, 255))
    return im, (16, 26), "hand", "冰淇淋"


def acc_fish_plush():
    im, d = acc_img()
    d.ellipse((8, 10, 24, 22), fill=(110, 180, 240, 255))
    d.polygon([(23, 16), (30, 10), (30, 22)], fill=(90, 160, 220, 255))
    d.point((12, 14), fill=(40, 40, 60, 255))
    d.line([(15, 12), (15, 20)], fill=(150, 205, 250, 255))
    return im, (10, 18), "hand", "小魚玩偶"


def acc_toothbrush():
    im, d = acc_img()
    d.line([(10, 28), (22, 6)], fill=(120, 200, 230, 255), width=3)
    d.rectangle((19, 2, 26, 6), fill=(250, 250, 250, 255))
    for x in range(20, 26, 2):
        d.line([(x, 0), (x, 2)], fill=(150, 220, 200, 255))
    return im, (13, 22), "hand", "牙刷"


def acc_lollipop():
    im, d = acc_img()
    d.line([(16, 14), (16, 30)], fill=(250, 250, 250, 255), width=2)
    d.ellipse((8, 0, 24, 16), fill=(255, 140, 180, 255))
    d.arc((11, 3, 21, 13), 0, 300, fill=(255, 255, 255, 255), width=2)
    return im, (16, 27), "hand", "棒棒糖"


def acc_sunflower():
    im, d = acc_img()
    d.line([(16, 12), (16, 30)], fill=(90, 160, 80, 255), width=2)
    d.ellipse((17, 20, 23, 24), fill=(90, 160, 80, 255))
    for k in range(8):
        import math as _m
        a = k * _m.pi / 4
        x, y = 16 + 6 * _m.cos(a), 8 + 6 * _m.sin(a)
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 210, 60, 255))
    d.ellipse((12, 4, 20, 12), fill=(150, 90, 50, 255))
    return im, (16, 27), "hand", "向日葵"


# ---------- 冒險配件（全部原創：寬帽沿圓頂帽、黃銅護目鏡、角笛、火把、芋頭葉、提燈）----------
def acc_explorer_hat():
    im, d = acc_img()
    d.ellipse((1, 15, 30, 22), fill=(122, 82, 50, 255))                # 寬帽沿
    d.chord((7, 3, 25, 27), 180, 360, fill=(150, 104, 64, 255))        # 圓頂（不是尖的）
    d.rectangle((7, 12, 24, 15), fill=(70, 46, 30, 255))               # 帽帶
    d.rectangle((19, 12, 21, 15), fill=(214, 172, 80, 255))
    d.line([(10, 8), (14, 5)], fill=(190, 144, 98, 255))
    d.line([(4, 19), (27, 19)], fill=(100, 66, 40, 255))
    return im, (16, 19), "head", "皮革探險帽"


def acc_goggles():
    im, d = acc_img()
    d.line([(0, 15), (31, 15)], fill=(70, 46, 30, 255), width=2)        # 皮帶
    for cx in (8, 24):
        d.ellipse((cx - 6, 9, cx + 6, 21), fill=(196, 150, 70, 255))    # 黃銅框
        d.ellipse((cx - 4, 11, cx + 4, 19), fill=(236, 176, 86, 255))   # 琥珀色鏡片
        d.line([(cx - 2, 13), (cx, 12)], fill=(255, 240, 200, 255))
    d.line([(14, 15), (18, 15)], fill=(150, 108, 50, 255), width=2)
    return im, (16, 15), "face", "旅行護目鏡"


def acc_horn():
    im, d = acc_img()
    d.line([(8, 0), (14, 8)], fill=(120, 84, 50, 255))                  # 掛繩
    d.line([(24, 0), (18, 8)], fill=(120, 84, 50, 255))
    d.line([(9, 11), (13, 13), (19, 14)], fill=(236, 224, 196, 255), width=3)   # 彎彎的角笛
    d.ellipse((18, 9, 26, 18), fill=(236, 224, 196, 255))
    d.ellipse((20, 11, 24, 16), fill=(150, 120, 90, 255))
    d.line([(13, 11), (13, 15)], fill=(214, 172, 80, 255), width=2)     # 古銅箍
    d.point((8, 11), fill=(120, 84, 50, 255))
    return im, (16, 0), "neck", "旅人角笛"


def acc_torch():
    im, d = acc_img()
    d.line([(15, 31), (17, 13)], fill=(120, 80, 46, 255), width=3)      # 木柄
    d.rectangle((13, 11, 20, 14), fill=(214, 196, 150, 255))            # 纏布
    d.line([(13, 12), (20, 13)], fill=(170, 150, 110, 255))
    d.polygon([(11, 11), (13, 5), (16, 0), (18, 4), (21, 3), (22, 11)], fill=(240, 120, 40, 255))   # 火焰
    d.polygon([(14, 11), (15, 6), (17, 3), (19, 7), (19, 11)], fill=(255, 214, 90, 255))
    d.point((17, 8), fill=(255, 250, 220, 255))
    return im, (16, 24), "hand", "火把"


def acc_taro_leaf():
    """芋頭葉雨傘：台灣小朋友下雨天會拿芋頭葉擋雨"""
    im = Image.new("RGBA", (36, 58), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.line([(18, 12), (17, 57)], fill=(120, 168, 92, 255), width=2)     # 長長的葉柄
    d.polygon([(1, 9), (6, 3), (14, 0), (22, 0), (30, 3), (35, 9), (30, 13), (18, 14), (6, 13)],
              fill=(92, 156, 82, 255))                                 # 大大的心形葉子
    d.polygon([(16, 13), (18, 9), (20, 13)], fill=(0, 0, 0, 0))
    for x in (6, 12, 24, 30):                                          # 葉脈
        d.line([(18, 10), (x, 4 if 8 < x < 28 else 7)], fill=(142, 196, 112, 255))
    d.point([(10, 3), (11, 3)], fill=(170, 214, 140, 255))
    return im, (17, 53), "hand", "芋頭葉雨傘"


def acc_lantern():
    im, d = acc_img()
    d.arc((11, 0, 21, 8), 180, 360, fill=(70, 50, 40, 255), width=2)    # 提把
    d.rectangle((11, 4, 21, 6), fill=(70, 50, 40, 255))
    d.rectangle((12, 6, 20, 16), fill=(255, 214, 120, 255))             # 暖暖的燈光
    d.rectangle((14, 8, 18, 14), fill=(255, 246, 210, 255))
    d.line([(12, 6), (12, 16)], fill=(70, 50, 40, 255))
    d.line([(20, 6), (20, 16)], fill=(70, 50, 40, 255))
    d.rectangle((11, 16, 21, 18), fill=(70, 50, 40, 255))
    return im, (16, 2), "hand", "提燈"


# ---------- 合成台做出來的配件（兩個配件黏在一起，全部原創）----------
def acc_rain_torch():
    """防雨火把：火把上面撐一小片芋頭葉，下雨也不會熄"""
    im, d = acc_img()
    d.line([(15, 31), (17, 15)], fill=(120, 80, 46, 255), width=3)      # 木柄
    d.rectangle((13, 13, 20, 16), fill=(214, 196, 150, 255))            # 纏布
    d.line([(13, 14), (20, 15)], fill=(170, 150, 110, 255))
    d.polygon([(12, 13), (14, 9), (16, 6), (18, 8), (21, 7), (21, 13)], fill=(240, 120, 40, 255))   # 小火焰
    d.polygon([(14, 13), (16, 9), (18, 10), (19, 13)], fill=(255, 214, 90, 255))
    d.line([(17, 6), (19, 3)], fill=(120, 168, 92, 255))                # 小葉柄
    d.polygon([(8, 4), (12, 1), (18, 0), (24, 0), (29, 3), (25, 5), (17, 5), (11, 6)], fill=(92, 156, 82, 255))
    d.line([(12, 3), (26, 2)], fill=(142, 196, 112, 255))               # 葉脈
    return im, (16, 24), "hand", "防雨火把"


def acc_lamp_goggles():
    """探照燈護目鏡：護目鏡皮帶中間裝一盞小提燈"""
    im, d = acc_img()
    d.line([(0, 17), (31, 17)], fill=(70, 46, 30, 255), width=2)
    for cx in (8, 24):
        d.ellipse((cx - 6, 11, cx + 6, 23), fill=(196, 150, 70, 255))
        d.ellipse((cx - 4, 13, cx + 4, 21), fill=(236, 176, 86, 255))
        d.line([(cx - 2, 15), (cx, 14)], fill=(255, 240, 200, 255))
    d.rectangle((13, 5, 19, 12), fill=(70, 50, 40, 255))                # 小燈罩
    d.rectangle((14, 6, 18, 11), fill=(255, 230, 150, 255))             # 燈光
    d.point((15, 7), fill=(255, 252, 230, 255))
    d.line([(14, 4), (18, 4)], fill=(70, 50, 40, 255))
    for x, y in ((11, 3), (21, 3), (16, 1)):                            # 光線
        d.point((x, y), fill=(255, 236, 150, 255))
    return im, (16, 17), "face", "探照燈護目鏡"


def acc_sunflower_hat():
    """向日葵探險帽：皮革探險帽的帽帶插一朵向日葵"""
    im, d = acc_img()
    d.ellipse((1, 15, 30, 22), fill=(122, 82, 50, 255))
    d.chord((7, 3, 25, 27), 180, 360, fill=(150, 104, 64, 255))
    d.rectangle((7, 12, 24, 15), fill=(70, 46, 30, 255))
    d.line([(4, 19), (27, 19)], fill=(100, 66, 40, 255))
    import math as _m
    for k in range(8):
        a = k * _m.pi / 4
        x, y = 22 + 3.5 * _m.cos(a), 10 + 3.5 * _m.sin(a)
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(255, 210, 60, 255))
    d.ellipse((20, 8, 24, 12), fill=(150, 90, 50, 255))
    d.line([(10, 8), (14, 5)], fill=(190, 144, 98, 255))
    return im, (16, 19), "head", "向日葵探險帽"


def acc_bell_horn():
    """鈴鐺角笛：旅人角笛的掛繩上多一顆小鈴鐺"""
    im, d = acc_img()
    d.line([(8, 0), (14, 8)], fill=(120, 84, 50, 255))
    d.line([(24, 0), (18, 8)], fill=(120, 84, 50, 255))
    d.line([(9, 11), (13, 13), (19, 14)], fill=(236, 224, 196, 255), width=3)
    d.ellipse((18, 9, 26, 18), fill=(236, 224, 196, 255))
    d.ellipse((20, 11, 24, 16), fill=(150, 120, 90, 255))
    d.line([(13, 11), (13, 15)], fill=(214, 172, 80, 255), width=2)
    d.ellipse((6, 15, 12, 21), fill=(250, 204, 70, 255))                # 小鈴鐺
    d.line([(7, 18), (11, 18)], fill=(200, 150, 40, 255))
    d.point((9, 20), fill=(120, 80, 30, 255))
    d.point((7, 16), fill=(255, 245, 190, 255))
    return im, (16, 0), "neck", "鈴鐺角笛"


def acc_fish_balloon():
    """小魚氣球：小魚玩偶的形狀吹成氣球"""
    im, d = acc_img()
    d.ellipse((9, 1, 25, 13), fill=(110, 180, 240, 255))
    d.polygon([(9, 7), (3, 2), (3, 12)], fill=(90, 160, 220, 255))      # 尾巴
    d.point((21, 5), fill=(40, 40, 60, 255))
    d.line([(16, 3), (16, 11)], fill=(150, 205, 250, 255))
    d.point([(19, 3), (20, 3)], fill=(220, 240, 255, 255))
    d.polygon([(16, 13), (19, 13), (17, 15)], fill=(80, 150, 210, 255))
    d.line([(17, 15), (15, 21), (18, 26), (16, 31)], fill=(120, 120, 130, 255))
    return im, (16, 31), "hand", "小魚氣球"


def acc_flower_straw_hat():
    """花朵草帽：草帽的帽沿圍一圈小花"""
    im, d = acc_img()
    d.ellipse((1, 15, 30, 21), fill=(236, 204, 120, 255))
    d.chord((8, 5, 24, 26), 180, 360, fill=(240, 212, 132, 255))
    d.rectangle((8, 13, 23, 15), fill=(214, 70, 70, 255))
    for x, c in ((5, (255, 160, 190, 255)), (11, (255, 255, 255, 255)), (21, (255, 230, 120, 255)),
                 (27, (255, 160, 190, 255))):
        d.ellipse((x - 2, 15, x + 2, 19), fill=c)
        d.point((x, 17), fill=(240, 150, 60, 255))
    d.point([(9, 9), (10, 8)], fill=(250, 232, 170, 255))
    return im, (16, 19), "head", "花朵草帽"


# ---------- 晶石商店限定配件（不會從禮物盒掉出來）----------
def acc_acorn_hat():
    """橡實帽：圓圓的橡實殼帽，頂端一根小梗"""
    im, d = acc_img()
    d.chord((5, 6, 27, 30), 180, 360, fill=(150, 98, 52, 255))
    for x in range(7, 26, 3):                                          # 殼上的格紋
        d.line([(x, 9 if 9 < x < 23 else 13), (x + 2, 18)], fill=(118, 74, 38, 255))
    d.line([(6, 14), (26, 14)], fill=(118, 74, 38, 255))
    d.rectangle((5, 17, 27, 19), fill=(186, 132, 76, 255))             # 帽緣
    d.rectangle((15, 2, 17, 6), fill=(96, 64, 36, 255))                # 小梗
    d.point([(11, 9), (12, 8)], fill=(204, 154, 98, 255))
    return im, (16, 19), "head", "橡實帽"


def acc_compass_necklace():
    """指南針項鍊：黃銅圓殼、紅白指針（不是眼睛）"""
    im, d = acc_img()
    d.line([(9, 0), (14, 9)], fill=(120, 84, 50, 255))
    d.line([(23, 0), (18, 9)], fill=(120, 84, 50, 255))
    d.ellipse((10, 8, 22, 20), fill=(214, 172, 80, 255))
    d.ellipse((12, 10, 20, 18), fill=(246, 238, 214, 255))
    d.polygon([(16, 11), (17, 14), (15, 14)], fill=(214, 64, 56, 255))   # 指北（紅）
    d.polygon([(16, 17), (17, 14), (15, 14)], fill=(110, 116, 126, 255))
    d.rectangle((15, 6, 17, 8), fill=(170, 130, 60, 255))
    d.point((12, 11), fill=(255, 240, 200, 255))
    return im, (16, 0), "neck", "指南針項鍊"


def acc_map_scroll():
    """地圖卷軸：捲起來的羊皮紙，用紅繩綁著"""
    im, d = acc_img()
    d.rectangle((6, 14, 26, 21), fill=(236, 220, 176, 255))
    d.ellipse((3, 13, 9, 22), fill=(214, 196, 150, 255))
    d.ellipse((23, 13, 29, 22), fill=(214, 196, 150, 255))
    d.ellipse((25, 15, 27, 20), fill=(186, 164, 120, 255))
    d.line([(10, 16), (20, 16)], fill=(206, 186, 140, 255))
    d.rectangle((15, 13, 17, 22), fill=(196, 64, 56, 255))             # 紅繩
    d.line([(16, 22), (14, 26)], fill=(196, 64, 56, 255))
    d.line([(16, 22), (19, 25)], fill=(196, 64, 56, 255))
    return im, (16, 18), "hand", "地圖卷軸"


def acc_santa_hat():
    """聖誕帽：紅色軟帽尖往旁邊垂下來，白色毛邊和白毛球（聖誕週限定）"""
    im, d = acc_img()
    RED, REDD, WHITE, SHADE = (214, 52, 58, 255), (168, 34, 44, 255), (252, 250, 246, 255), (214, 220, 228, 255)
    d.polygon([(6, 17), (9, 8), (15, 3), (22, 3), (27, 7), (29, 12), (26, 11), (24, 9), (25, 17)], fill=RED)
    d.line([(10, 9), (15, 5)], fill=(236, 96, 96, 255))                # 亮面
    d.line([(20, 7), (23, 16)], fill=REDD)                             # 皺褶
    d.rounded_rectangle((4, 15, 27, 20), radius=2, fill=WHITE)         # 白色毛邊
    for x in range(6, 26, 4):
        d.point((x, 19), fill=SHADE)
    d.ellipse((25, 10, 31, 16), fill=WHITE)                            # 白毛球
    d.point((29, 14), fill=SHADE)
    return im, (16, 19), "head", "聖誕帽"


def acc_red_envelope():
    """紅包：紅色信封、金色邊條和圓形金紋（農曆新年限定）"""
    im, d = acc_img()
    RED, REDD, GOLD, GOLDD = (210, 40, 46, 255), (160, 24, 34, 255), (250, 204, 80, 255), (206, 150, 40, 255)
    d.rectangle((9, 8, 23, 29), fill=RED)
    d.polygon([(9, 8), (23, 8), (16, 14)], fill=REDD)                  # 封口
    d.line([(9, 8), (16, 14), (23, 8)], fill=GOLDD)
    d.ellipse((12, 17, 20, 25), fill=GOLD)                             # 金色圓紋
    d.ellipse((14, 19, 18, 23), fill=RED)
    d.rectangle((15, 20, 17, 22), fill=GOLD)
    d.line([(10, 27), (22, 27)], fill=GOLDD)
    return im, (16, 22), "hand", "紅包"


# ---------- v1.30 新配件（全部原創）----------
def acc_sprout_hat():
    """小芽髮夾：頭頂冒出兩片嫩葉"""
    im, d = acc_img()
    d.line([(16, 19), (16, 10)], fill=(96, 150, 70, 255), width=2)
    d.polygon([(16, 11), (8, 6), (5, 9), (9, 13), (15, 13)], fill=(130, 200, 90, 255))
    d.polygon([(16, 9), (23, 3), (27, 5), (24, 10), (17, 11)], fill=(150, 214, 100, 255))
    d.line([(8, 9), (14, 12)], fill=(96, 160, 70, 255))
    d.line([(24, 6), (18, 10)], fill=(110, 176, 80, 255))
    d.ellipse((12, 17, 20, 21), fill=(150, 110, 70, 255))               # 小土堆髮夾
    return im, (16, 19), "head", "小芽髮夾"


def acc_bandana():
    """探險方巾：深藍色方巾綁在頭上，後面兩個結尾巴"""
    im, d = acc_img()
    d.chord((5, 7, 27, 31), 180, 360, fill=(60, 96, 170, 255))
    d.rectangle((5, 17, 27, 19), fill=(44, 72, 134, 255))
    for x, y in ((10, 12), (16, 10), (22, 12), (13, 15), (19, 15)):     # 白色小點點
        d.point((x, y), fill=(236, 240, 250, 255))
    d.polygon([(26, 15), (31, 13), (30, 18)], fill=(60, 96, 170, 255))  # 綁起來的結
    d.polygon([(26, 17), (30, 22), (27, 23)], fill=(44, 72, 134, 255))
    return im, (16, 19), "head", "探險方巾"


def acc_headlamp():
    """頭燈：彈性帶＋圓圓的燈，晚上探險用"""
    im, d = acc_img()
    d.arc((4, 8, 28, 32), 180, 360, fill=(70, 70, 80, 255), width=3)
    d.rectangle((11, 11, 21, 18), fill=(240, 196, 60, 255))
    d.ellipse((13, 12, 19, 17), fill=(255, 250, 210, 255))
    d.point((15, 13), fill=(255, 255, 255, 255))
    for x0, y0, x1, y1 in ((10, 8, 7, 5), (16, 7, 16, 3), (22, 8, 25, 5)):   # 光
        d.line([(x0, y0), (x1, y1)], fill=(255, 236, 150, 255))
    return im, (16, 20), "head", "探險頭燈"


def acc_star_clip():
    """星星髮夾：金色五角星＋小緞帶"""
    im, d = acc_img()
    pts = []
    for k in range(10):
        r = 7 if k % 2 == 0 else 3
        a = -math.pi / 2 + k * math.pi / 5
        pts.append((20 + r * math.cos(a), 11 + r * math.sin(a)))
    d.polygon(pts, fill=(252, 210, 70, 255))
    d.point((19, 9), fill=(255, 250, 210, 255))
    d.polygon([(12, 16), (8, 13), (8, 19)], fill=(240, 120, 150, 255))
    d.polygon([(12, 16), (16, 13), (16, 19)], fill=(240, 120, 150, 255))
    return im, (16, 19), "head", "星星髮夾"


def acc_monocle():
    """單片眼鏡：金框掛在右眼，細鏈子垂下來"""
    im, d = acc_img()
    d.ellipse((19, 9, 31, 21), outline=(200, 160, 60, 255), width=2)
    d.point([(22, 12), (23, 12)], fill=(255, 255, 255, 255))
    for k in range(5):
        d.point((25 - k, 22 + k * 2), fill=(200, 160, 60, 255))
    return im, (16, 16), "face", "單片眼鏡"


def acc_heart_glasses():
    """愛心眼鏡：粉紅愛心鏡框"""
    im, d = acc_img()
    for cx in (7, 25):
        d.polygon([(cx - 6, 12), (cx - 3, 9), (cx, 12), (cx + 3, 9), (cx + 6, 12), (cx, 20)], fill=(240, 110, 150, 255))
        d.polygon([(cx - 4, 12), (cx - 3, 11), (cx, 13), (cx + 3, 11), (cx + 4, 12), (cx, 17)], fill=(255, 190, 210, 255))
    d.line([(13, 13), (19, 13)], fill=(240, 110, 150, 255))
    return im, (16, 16), "face", "愛心眼鏡"


def acc_knit_scarf():
    """毛線圍巾：紅白條紋，一端垂在胸前"""
    im, d = acc_img()
    d.rounded_rectangle((4, 0, 28, 6), radius=3, fill=(214, 70, 64, 255))
    for x in range(7, 27, 5):
        d.line([(x, 1), (x, 5)], fill=(250, 240, 230, 255))
    d.rectangle((19, 4, 24, 20), fill=(214, 70, 64, 255))
    for y in (8, 14):
        d.line([(19, y), (24, y)], fill=(250, 240, 230, 255), width=2)
    for x in range(19, 25, 2):                                         # 流蘇
        d.line([(x, 21), (x, 23)], fill=(214, 70, 64, 255))
    return im, (16, 0), "neck", "毛線圍巾"


def acc_pearl_necklace():
    """珍珠項鍊：一圈白珍珠，中間一顆粉紅色"""
    im, d = acc_img()
    for k in range(9):
        a = math.pi * (0.1 + 0.8 * k / 8)
        x, y = 16 - 11 * math.cos(a), 1 + 7 * math.sin(a)
        col = (250, 200, 214, 255) if k == 4 else (248, 246, 240, 255)
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=col)
        d.point((x - 1, y - 1), fill=(255, 255, 255, 255))
    return im, (16, 0), "neck", "珍珠項鍊"


def acc_tea_mug():
    """熱茶馬克杯：冒著熱氣"""
    im, d = acc_img()
    d.rectangle((9, 14, 21, 27), fill=(244, 240, 228, 255))
    d.line([(10, 15), (20, 15)], fill=(176, 120, 70, 255))
    d.arc((19, 17, 26, 24), 270, 90, fill=(200, 196, 186, 255), width=2)
    d.rectangle((9, 20, 21, 22), fill=(110, 170, 120, 255))
    for x in (12, 17):
        d.line([(x, 12), (x + 1, 9), (x, 6)], fill=(220, 220, 230, 255))
    return im, (15, 22), "hand", "熱茶馬克杯"


def acc_hiking_pole():
    """登山杖：木頭杖身、皮革握把、底下尖尖的"""
    im, d = acc_img()
    d.line([(18, 2), (12, 31)], fill=(150, 104, 60, 255), width=2)
    d.rectangle((15, 8, 19, 14), fill=(110, 70, 40, 255))
    d.line([(17, 2), (21, 4)], fill=(200, 60, 56, 255), width=2)         # 手腕繩
    d.point((12, 31), fill=(160, 160, 170, 255))
    return im, (17, 11), "hand", "登山杖"


# ----- v1.40 配件：騎坐騎和冒險用的小東西 -----
def acc_riding_helmet():
    """騎乘小頭盔：圓圓的藍綠色安全帽＋帽簷＋下巴帶"""
    im, d = acc_img()
    d.chord((6, 6, 26, 30), 180, 360, fill=(74, 170, 164, 255))
    d.arc((9, 9, 23, 25), 200, 260, fill=(150, 220, 210, 255), width=2)
    d.rectangle((4, 17, 28, 19), fill=(44, 122, 122, 255))
    d.line([(13, 6), (13, 17)], fill=(248, 210, 96, 255))
    d.line([(19, 6), (19, 17)], fill=(248, 210, 96, 255))
    return im, (16, 19), "head", "騎乘小頭盔"


def acc_carrot_clip():
    """紅蘿蔔髮夾：送給兔子坐騎的點心"""
    im, d = acc_img()
    d.polygon([(10, 12), (22, 8), (24, 13), (12, 19)], fill=(240, 140, 60, 255))
    for x in (14, 18):
        d.line([(x, 11), (x + 1, 15)], fill=(206, 104, 40, 255))
    d.polygon([(22, 8), (27, 3), (25, 9)], fill=(110, 180, 90, 255))
    d.polygon([(23, 10), (29, 8), (25, 12)], fill=(90, 160, 74, 255))
    return im, (14, 18), "head", "紅蘿蔔髮夾"


def acc_bunny_ears():
    """毛絨兔耳朵髮箍（奶油色，原創）"""
    im, d = acc_img()
    d.arc((5, 14, 27, 26), 180, 360, fill=(180, 150, 130, 255), width=2)
    for x0 in (8, 18):
        d.ellipse((x0, 1, x0 + 6, 18), fill=(250, 242, 226, 255))
        d.ellipse((x0 + 2, 4, x0 + 4, 15), fill=(244, 176, 186, 255))
    return im, (16, 19), "head", "毛絨兔耳髮箍"


def acc_wind_goggles():
    """防風騎乘眼鏡：橘色鏡片＋皮帶"""
    im, d = acc_img()
    d.rectangle((2, 14, 30, 17), fill=(122, 76, 42, 255))
    for x0 in (6, 17):
        d.ellipse((x0, 11, x0 + 9, 20), fill=(150, 156, 170, 255))
        d.ellipse((x0 + 1, 12, x0 + 8, 19), fill=(246, 170, 80, 255))
        d.point((x0 + 3, 14), fill=(255, 240, 200, 255))
    return im, (16, 15), "face", "防風騎乘眼鏡"


def acc_star_patch():
    """星星眼罩：冒險家的小眼罩（深藍底、黃色星星）"""
    im, d = acc_img()
    d.line([(2, 12), (30, 14)], fill=(40, 40, 60, 255))
    d.ellipse((17, 11, 26, 20), fill=(40, 52, 96, 255))
    d.polygon([(21, 12), (22, 15), (25, 15), (22, 17), (23, 19), (21, 17), (19, 19), (20, 17), (17, 15), (20, 15)],
              fill=(248, 210, 96, 255))
    return im, (16, 16), "face", "星星眼罩"


def acc_saddle_bell():
    """坐騎小鈴鐺項圈：藍綠色布條＋金色鈴鐺"""
    im, d = acc_img()
    d.rectangle((6, 0, 26, 3), fill=(74, 170, 164, 255))
    d.ellipse((12, 3, 20, 11), fill=(240, 200, 80, 255))
    d.line([(13, 8), (19, 8)], fill=(180, 130, 40, 255))
    d.point((16, 10), fill=(120, 80, 30, 255))
    d.point((14, 5), fill=(255, 248, 200, 255))
    return im, (16, 0), "neck", "坐騎鈴鐺項圈"


def acc_travel_cape():
    """旅行短披肩：紅色、古銅扣子"""
    im, d = acc_img()
    d.polygon([(5, 0), (27, 0), (30, 9), (2, 9)], fill=(176, 64, 56, 255))
    d.line([(2, 9), (30, 9)], fill=(130, 40, 36, 255))
    d.ellipse((14, 1, 18, 5), fill=(214, 172, 80, 255))
    return im, (16, 0), "neck", "旅行短披肩"


def acc_reins():
    """小韁繩：皮革繩圈（騎坐騎時拿在手上）"""
    im, d = acc_img()
    d.arc((6, 6, 26, 26), 0, 360, fill=(122, 76, 42, 255), width=2)
    d.arc((7, 7, 25, 25), 200, 250, fill=(204, 150, 96, 255))
    d.rectangle((14, 22, 19, 27), fill=(214, 172, 80, 255))
    return im, (16, 24), "hand", "小韁繩"


def acc_carrot_snack():
    """一根大紅蘿蔔：拿在手上，隨時可以餵坐騎"""
    im, d = acc_img()
    d.polygon([(12, 12), (19, 12), (16, 30)], fill=(240, 140, 60, 255))
    for y in (16, 21, 25):
        d.line([(14, y), (17, y)], fill=(206, 104, 40, 255))
    d.polygon([(15, 12), (11, 3), (16, 8), (19, 2), (18, 12)], fill=(110, 180, 90, 255))
    return im, (15, 18), "hand", "大紅蘿蔔"


def acc_whistle_flag():
    """小旗子：插著三角旗的短竿（原創的藍綠色旗面＋星星）"""
    im, d = acc_img()
    d.line([(10, 3), (12, 31)], fill=(150, 104, 60, 255), width=2)
    d.polygon([(11, 3), (26, 8), (11, 13)], fill=(74, 170, 164, 255))
    d.point((16, 8), fill=(248, 210, 96, 255))
    d.point([(15, 8), (17, 8), (16, 7), (16, 9)], fill=(248, 210, 96, 255))
    return im, (11, 20), "hand", "旅行小旗"


# ----- v1.47 配件：雲朵、牧場、說故事、相框 -----
def acc_cloud_hat():
    """雲朵小帽：三顆白雲疊在一起，底下一條淡藍帶子"""
    im, d = acc_img()
    for box in ((5, 9, 17, 20), (13, 4, 27, 18), (20, 10, 30, 20)):
        d.ellipse(box, fill=(250, 252, 255, 255))
    d.ellipse((9, 7, 15, 11), fill=(255, 255, 255, 255))
    d.rectangle((5, 17, 29, 20), fill=(150, 200, 240, 255))
    d.line([(7, 16), (27, 16)], fill=(214, 226, 240, 255))
    return im, (17, 20), "head", "雲朵小帽"


def acc_wool_earmuffs():
    """捲毛耳罩：奶油色捲捲毛的兩顆耳罩＋木頭色頭帶"""
    im, d = acc_img()
    d.arc((4, 4, 28, 30), 180, 360, fill=(150, 104, 60, 255), width=2)
    for x0 in (1, 23):
        d.ellipse((x0, 14, x0 + 8, 24), fill=(250, 240, 220, 255))
        for k in range(3):
            d.point((x0 + 2 + k * 2, 17 + k % 2 * 3), fill=(226, 210, 184, 255))
    return im, (16, 18), "head", "捲毛耳罩"


def acc_raindrop_clip():
    """雨滴髮夾：淡藍色的水滴形狀，亮亮的反光"""
    im, d = acc_img()
    d.polygon([(16, 6), (21, 15), (11, 15)], fill=(130, 196, 240, 255))
    d.ellipse((11, 12, 21, 22), fill=(130, 196, 240, 255))
    d.line([(14, 14), (14, 18)], fill=(230, 246, 255, 255))
    d.rectangle((9, 22, 23, 24), fill=(214, 220, 236, 255))
    return im, (16, 23), "head", "雨滴髮夾"


def acc_rainbow_glasses():
    """彩虹邊框眼鏡：圓圓的鏡框分成好幾段顏色（原創配色）"""
    im, d = acc_img()
    cols = ((236, 96, 80, 255), (248, 170, 70, 255), (248, 214, 90, 255), (110, 190, 110, 255), (100, 160, 230, 255), (160, 120, 220, 255))
    for x0 in (4, 18):
        for k, c in enumerate(cols):
            d.arc((x0, 10, x0 + 10, 20), k * 60, k * 60 + 60, fill=c, width=2)
        d.ellipse((x0 + 2, 12, x0 + 8, 18), fill=(230, 244, 252, 120))
    d.line([(14, 14), (18, 14)], fill=(160, 120, 220, 255))
    return im, (16, 15), "face", "彩虹眼鏡"


def acc_cloud_scarf():
    """雲朵圍脖：軟軟的白色雲朵繞一圈"""
    im, d = acc_img()
    for x0 in (4, 10, 16, 22):
        d.ellipse((x0, 0, x0 + 8, 8), fill=(250, 252, 255, 255))
    d.ellipse((12, 4, 20, 12), fill=(244, 248, 255, 255))
    d.line([(6, 7), (26, 7)], fill=(214, 226, 240, 255))
    return im, (16, 1), "neck", "雲朵圍脖"


def acc_moon_pendant():
    """月亮小項鍊：細細的銀鍊子＋淡黃色彎月"""
    im, d = acc_img()
    d.line([(7, 0), (16, 5)], fill=(214, 220, 236, 255))
    d.line([(25, 0), (16, 5)], fill=(214, 220, 236, 255))
    d.ellipse((12, 4, 21, 13), fill=(250, 226, 130, 255))
    d.ellipse((15, 3, 23, 11), fill=(0, 0, 0, 0))
    d.point((14, 9), fill=(255, 248, 210, 255))
    return im, (16, 0), "neck", "彎月項鍊"


def acc_hay_bundle():
    """一束牧草：綁著紅繩的乾草，餵坐騎用"""
    im, d = acc_img()
    for k, x in enumerate(range(10, 23, 2)):
        d.line([(16, 27), (x, 4 + k % 3 * 2)], fill=(226, 196, 100, 255) if k % 2 else (200, 170, 80, 255))
    d.rectangle((13, 18, 19, 20), fill=(200, 70, 60, 255))
    return im, (16, 22), "hand", "一束牧草"


def acc_story_book():
    """營火故事書：紅色封面、燙金的小火苗圖案（原創）"""
    im, d = acc_img()
    d.rectangle((8, 8, 24, 28), fill=(176, 64, 56, 255))
    d.rectangle((9, 9, 10, 27), fill=(130, 40, 36, 255))
    d.line([(24, 9), (24, 27)], fill=(250, 240, 220, 255))
    d.polygon([(17, 12), (20, 18), (17, 21), (14, 18)], fill=(248, 200, 80, 255))
    d.point((17, 17), fill=(255, 240, 180, 255))
    d.line([(12, 24), (21, 24)], fill=(214, 172, 80, 255))
    return im, (16, 20), "hand", "營火故事書"


def acc_cotton_cloud():
    """雲朵棉花糖：插在木棒上的一朵粉藍棉花糖"""
    im, d = acc_img()
    d.line([(16, 16), (16, 31)], fill=(176, 126, 80, 255), width=2)
    for box, c in (((7, 4, 19, 16), (214, 230, 250, 255)), ((13, 2, 26, 15), (246, 214, 230, 255)), ((10, 9, 22, 19), (236, 240, 255, 255))):
        d.ellipse(box, fill=c)
    return im, (16, 22), "hand", "雲朵棉花糖"


def acc_knit_set():
    """毛線球與棒針：藍綠色毛線球插著兩根木頭棒針"""
    im, d = acc_img()
    d.line([(8, 6), (20, 22)], fill=(176, 126, 80, 255), width=2)
    d.line([(24, 5), (14, 22)], fill=(176, 126, 80, 255), width=2)
    d.ellipse((9, 14, 25, 29), fill=(74, 170, 164, 255))
    for k in range(3):
        d.arc((11 + k, 16 + k, 23 - k, 27 - k), 200, 340, fill=(44, 122, 122, 255))
    d.line([(10, 26), (4, 30)], fill=(74, 170, 164, 255))
    return im, (16, 22), "hand", "毛線球與棒針"


def acc_photo_frame():
    """冒險相框：明信片集滿 5 種風景送的木頭相框，裡面是小山和太陽（原創）"""
    im, d = acc_img()
    d.rectangle((5, 6, 27, 26), fill=(176, 126, 80, 255))
    d.rectangle((8, 9, 24, 23), fill=(170, 214, 244, 255))
    d.polygon([(8, 23), (14, 14), (19, 20), (21, 17), (24, 23)], fill=(120, 170, 100, 255))
    d.ellipse((18, 10, 22, 14), fill=(250, 220, 110, 255))
    for x, y in ((5, 6), (27, 6), (5, 26), (27, 26)):
        d.point((x, y), fill=(214, 172, 80, 255))
    return im, (16, 22), "hand", "冒險相框"


# ----- v1.50 航海小物（配合今天的藍白小帆船，全部原創）-----
def acc_sailor_cap():
    """水手小帽：白色圓頂＋深藍帽緣，前面一個黃色小船錨"""
    im, d = acc_img()
    d.ellipse((6, 6, 26, 20), fill=(250, 250, 255, 255))
    d.rectangle((6, 14, 26, 20), fill=(250, 250, 255, 255))
    d.rectangle((5, 18, 27, 21), fill=(44, 70, 130, 255))
    d.line([(9, 9), (14, 7)], fill=(255, 255, 255, 255))
    d.line([(16, 11), (16, 16)], fill=(240, 196, 70, 255))                 # 小船錨
    d.arc((13, 13, 19, 18), 0, 180, fill=(240, 196, 70, 255))
    d.line([(14, 12), (18, 12)], fill=(240, 196, 70, 255))
    return im, (16, 21), "head", "水手小帽"


def acc_starfish_clip():
    """海星髮夾：橘色的五角海星，身上有小白點"""
    im, d = acc_img()
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        r = 9 if k % 2 == 0 else 4
        pts.append((16 + r * math.cos(a), 14 + r * math.sin(a)))
    d.polygon(pts, fill=(246, 140, 80, 255))
    d.point([(16, 10), (12, 14), (20, 14), (14, 18), (18, 18)], fill=(255, 226, 190, 255))
    d.rectangle((10, 23, 22, 25), fill=(214, 220, 236, 255))
    return im, (16, 24), "head", "海星髮夾"


def acc_paper_boat_hat():
    """紙船帽：用報紙摺成的小船形狀帽子（淡米色＋一條藍線）"""
    im, d = acc_img()
    d.polygon([(4, 20), (28, 20), (24, 14), (16, 4), (8, 14)], fill=(244, 238, 220, 255))
    d.line([(16, 5), (16, 19)], fill=(214, 204, 180, 255))
    d.rectangle((4, 18, 28, 21), fill=(226, 218, 196, 255))
    d.line([(6, 17), (26, 17)], fill=(110, 160, 220, 255))
    return im, (16, 21), "head", "紙船帽"


def acc_dive_mask():
    """潛水面鏡：一大片淡藍鏡片＋橘色的框和帶子"""
    im, d = acc_img()
    d.line([(0, 14), (31, 14)], fill=(70, 70, 80, 255), width=2)            # 帶子
    d.rounded_rectangle((5, 8, 27, 21), radius=5, fill=(246, 150, 70, 255))
    d.rounded_rectangle((7, 10, 25, 19), radius=4, fill=(180, 224, 246, 200))
    d.line([(9, 11), (13, 11)], fill=(255, 255, 255, 255))
    d.rectangle((15, 18, 17, 21), fill=(246, 150, 70, 255))                # 鼻子的地方
    return im, (16, 14), "face", "潛水面鏡"


def acc_anchor_pendant():
    """船錨項鍊：細細的銀鍊子掛一個小船錨"""
    im, d = acc_img()
    d.arc((5, -6, 27, 16), 20, 160, fill=(200, 206, 220, 255))
    d.line([(16, 15), (16, 26)], fill=(90, 110, 150, 255), width=2)
    d.ellipse((14, 12, 18, 16), outline=(90, 110, 150, 255))
    d.line([(12, 18), (20, 18)], fill=(90, 110, 150, 255))
    d.arc((10, 20, 22, 28), 0, 180, fill=(90, 110, 150, 255), width=2)
    return im, (16, 8), "neck", "船錨項鍊"


def acc_shell_necklace():
    """貝殼項鍊：一串小貝殼，中間一顆粉紅色扇貝"""
    im, d = acc_img()
    d.arc((4, -4, 28, 18), 20, 160, fill=(200, 170, 130, 255))
    for x, y in ((8, 11), (24, 11), (12, 14), (20, 14)):
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(250, 240, 226, 255))
    d.pieslice((10, 13, 22, 25), 180, 360, fill=(246, 176, 190, 255))
    d.rectangle((14, 19, 18, 21), fill=(246, 176, 190, 255))
    for x in (13, 16, 19):
        d.line([(16, 19), (x, 14)], fill=(220, 130, 150, 255))
    return im, (16, 8), "neck", "貝殼項鍊"


def acc_life_ring():
    """救生圈：紅白相間的小救生圈套在脖子上"""
    im, d = acc_img()
    d.ellipse((3, 6, 29, 24), fill=(250, 250, 255, 255))
    for a0 in (0, 90, 180, 270):
        d.pieslice((3, 6, 29, 24), a0, a0 + 45, fill=(226, 70, 70, 255))
    d.ellipse((10, 11, 22, 19), fill=(0, 0, 0, 0))
    d.arc((3, 6, 29, 24), 200, 250, fill=(255, 255, 255, 255))
    return im, (16, 12), "neck", "救生圈"


def acc_spyglass():
    """小望遠鏡：銅色的伸縮望遠鏡，前面的鏡片亮亮的"""
    im, d = acc_img()
    d.line([(6, 24), (14, 18)], fill=(150, 100, 60, 255), width=4)
    d.line([(14, 18), (22, 12)], fill=(214, 172, 80, 255), width=5)
    d.line([(22, 12), (27, 8)], fill=(214, 172, 80, 255), width=6)
    d.ellipse((25, 4, 30, 10), fill=(180, 224, 246, 255))
    d.line([(15, 15), (17, 19)], fill=(150, 110, 50, 255))
    return im, (8, 23), "hand", "小望遠鏡"


def acc_ship_wheel():
    """小船舵：木頭圓圈＋八根把手（原創的簡單造型）"""
    im, d = acc_img()
    c = (16, 16)
    for k in range(8):
        a = k * math.pi / 4
        d.line([c, (16 + 13 * math.cos(a), 16 + 13 * math.sin(a))], fill=(150, 100, 60, 255), width=2)
    d.ellipse((6, 6, 26, 26), outline=(176, 126, 80, 255), width=3)
    d.ellipse((13, 13, 19, 19), fill=(214, 172, 80, 255))
    return im, (16, 28), "hand", "小船舵"


def acc_message_bottle():
    """漂流瓶：淡青色的玻璃瓶，裡面捲著一張小紙條"""
    im, d = acc_img()
    d.rounded_rectangle((10, 10, 22, 28), radius=4, fill=(190, 236, 236, 200))
    d.rectangle((13, 5, 19, 10), fill=(190, 236, 236, 200))
    d.rectangle((13, 3, 19, 6), fill=(196, 150, 96, 255))
    d.rectangle((13, 15, 19, 23), fill=(250, 240, 210, 255))               # 捲起來的紙條
    d.line([(14, 17), (18, 17)], fill=(200, 170, 120, 255))
    d.line([(14, 20), (17, 20)], fill=(200, 170, 120, 255))
    d.line([(11, 12), (11, 20)], fill=(255, 255, 255, 255))
    return im, (16, 27), "hand", "漂流瓶"


# ----- v1.51 慢慢來的森林小物（配合今天的會打呼的大烏龜，全部原創）-----
def acc_turtle_cap():
    """烏龜殼小帽：抹茶綠的圓頂，上面一格一格的淡色花紋，前面一圈奶油色帽緣"""
    im, d = acc_img()
    d.chord((5, 6, 27, 30), 180, 360, fill=(112, 168, 96, 255), outline=(70, 120, 64, 255))
    for cx, cy in ((11, 13), (16, 10), (21, 13)):
        d.regular_polygon((cx, cy, 3), 6, fill=(164, 206, 132, 255))
    d.rounded_rectangle((3, 17, 29, 21), radius=2, fill=(214, 186, 120, 255), outline=(170, 140, 84, 255))
    return im, (16, 21), "head", "烏龜殼小帽"


def acc_eggshell_hat():
    """蛋殼帽：孵出來剩下的上半片蛋殼，鋸齒邊、奶油色配綠點點"""
    im, d = acc_img()
    d.chord((6, 2, 26, 34), 180, 360, fill=(250, 242, 220, 255), outline=(120, 96, 70, 255))
    zig = [(6 + k * 2.5, 18 + (2 if k % 2 else 0)) for k in range(9)]
    d.polygon([(6, 17)] + zig + [(26, 17)], fill=(250, 242, 220, 255))
    d.line(zig, fill=(120, 96, 70, 255))
    for x, y in ((11, 9), (19, 7), (21, 13)):
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(140, 196, 120, 255))
    return im, (16, 19), "head", "蛋殼帽"


def acc_clover_clip():
    """四葉草髮夾：四片圓圓的綠葉子＋細細的莖"""
    im, d = acc_img()
    for ox, oy in ((-4, -4), (4, -4), (-4, 4), (4, 4)):
        d.ellipse((16 + ox - 4, 14 + oy - 4, 16 + ox + 4, 14 + oy + 4), fill=(100, 180, 90, 255), outline=(60, 130, 60, 255))
    d.point((16, 14), fill=(220, 240, 180, 255))
    d.line([(16, 18), (20, 26)], fill=(60, 130, 60, 255))
    return im, (16, 24), "head", "四葉草髮夾"


def acc_daisy_clip():
    """小白花髮夾：烏龜殼上那朵小白花的放大版"""
    im, d = acc_img()
    for k in range(8):
        a = k * math.pi / 4
        x, y = 16 + 7 * math.cos(a), 14 + 7 * math.sin(a)
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 252, 240, 255), outline=(200, 196, 180, 255))
    d.ellipse((12, 10, 20, 18), fill=(250, 206, 80, 255), outline=(214, 160, 48, 255))
    return im, (16, 24), "head", "小白花髮夾"


def acc_sleep_mask():
    """打呼眼罩：深藍色的軟眼罩，上面畫兩條閉起來的彎彎眼睛"""
    im, d = acc_img()
    d.line([(0, 14), (31, 14)], fill=(60, 70, 110, 255), width=2)
    d.rounded_rectangle((4, 9, 28, 20), radius=5, fill=(70, 90, 150, 255), outline=(40, 50, 90, 255))
    d.arc((7, 11, 14, 17), 20, 160, fill=(240, 240, 255, 255))
    d.arc((18, 11, 25, 17), 20, 160, fill=(240, 240, 255, 255))
    return im, (16, 14), "face", "打呼眼罩"


def acc_leaf_glasses():
    """葉子眼鏡：兩片葉子形狀的綠框眼鏡"""
    im, d = acc_img()
    for x0 in (3, 17):
        d.polygon([(x0, 14), (x0 + 6, 9), (x0 + 12, 14), (x0 + 6, 19)], fill=(200, 236, 190, 170), outline=(70, 140, 70, 255))
        d.line([(x0 + 2, 14), (x0 + 10, 14)], fill=(110, 180, 100, 255))
    d.line([(15, 13), (17, 13)], fill=(70, 140, 70, 255))
    return im, (16, 14), "face", "葉子眼鏡"


def acc_pebble_necklace():
    """圓石項鍊：麻繩串著三顆河邊撿的圓石頭"""
    im, d = acc_img()
    d.arc((4, -4, 28, 18), 20, 160, fill=(190, 160, 110, 255))
    for x, y, c in ((10, 13, (170, 170, 180, 255)), (16, 16, (140, 150, 170, 255)), (22, 13, (190, 176, 160, 255))):
        d.ellipse((x - 3, y - 2, x + 3, y + 3), fill=c, outline=(90, 90, 100, 255))
        d.point((x - 1, y - 1), fill=(240, 240, 245, 255))
    return im, (16, 8), "neck", "圓石項鍊"


def acc_moss_scarf():
    """苔蘚圍巾：毛茸茸的綠色圍巾，尾端有兩個小果實"""
    im, d = acc_img()
    d.rounded_rectangle((3, 8, 29, 15), radius=3, fill=(110, 160, 80, 255), outline=(70, 116, 54, 255))
    d.rectangle((19, 14, 24, 26), fill=(110, 160, 80, 255), outline=(70, 116, 54, 255))
    for x in range(5, 28, 3):
        d.point((x, 9 + x % 2), fill=(160, 204, 110, 255))
    d.ellipse((18, 25, 21, 28), fill=(220, 70, 80, 255))
    d.ellipse((22, 25, 25, 28), fill=(220, 70, 80, 255))
    return im, (16, 11), "neck", "苔蘚圍巾"


def acc_dandelion():
    """蒲公英：細長的莖頂著一顆白色絨毛球"""
    im, d = acc_img()
    d.line([(10, 30), (18, 12)], fill=(90, 150, 70, 255), width=2)
    for k in range(12):
        a = k * math.pi / 6
        d.line([(19, 9), (19 + 7 * math.cos(a), 9 + 7 * math.sin(a))], fill=(230, 232, 240, 255))
        d.point((19 + 7 * math.cos(a), 9 + 7 * math.sin(a)), fill=(255, 255, 255, 255))
    d.ellipse((17, 7, 21, 11), fill=(200, 196, 150, 255))
    return im, (11, 28), "hand", "蒲公英"


def acc_garden_trowel():
    """小鏟子：木頭把手＋圓圓的銀色鏟面（挖土種小花用）"""
    im, d = acc_img()
    d.line([(6, 28), (14, 18)], fill=(176, 126, 80, 255), width=4)
    d.line([(14, 18), (17, 14)], fill=(150, 150, 160, 255), width=2)
    d.polygon([(16, 12), (24, 4), (28, 8), (20, 16)], fill=(206, 212, 224, 255), outline=(110, 116, 130, 255))
    d.line([(18, 12), (24, 6)], fill=(240, 244, 250, 255))
    return im, (8, 26), "hand", "小鏟子"


# v1.51 冒險者等級獎勵（每升 5 級送一個，商店買不到）
def acc_traveler_star():
    """旅人星章（Lv.5）：深藍緞帶下掛一顆金色五角星（原創）"""
    im, d = acc_img()
    d.polygon([(11, 4), (21, 4), (19, 14), (16, 12), (13, 14)], fill=(60, 90, 160, 255), outline=(36, 56, 110, 255))
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        r = 8 if k % 2 == 0 else 3.5
        pts.append((16 + r * math.cos(a), 21 + r * math.sin(a)))
    d.polygon(pts, fill=(250, 206, 80, 255), outline=(180, 130, 40, 255))
    d.point((14, 19), fill=(255, 246, 200, 255))
    return im, (16, 6), "neck", "旅人星章"


def acc_laurel_wreath():
    """月桂頭環（Lv.10）：兩條綠葉枝交叉成一圈，前面一顆小紅果"""
    im, d = acc_img()
    for side in (-1, 1):
        for k in range(5):
            a = 0.35 + k * 0.32                             # 從前面往兩邊、往上排的葉子
            x, y = 16 + side * 12 * math.sin(a), 22 - 10 * (1 - math.cos(a))
            d.ellipse((x - 3, y - 2, x + 3, y + 2), fill=(100, 170, 80, 255), outline=(60, 120, 50, 255))
    d.ellipse((14, 21, 18, 25), fill=(220, 70, 70, 255))
    return im, (16, 22), "head", "月桂頭環"


def acc_golden_compass():
    """金色羅盤（Lv.15）：亮晶晶的金色圓殼，指針一紅一白（原創，沒有任何圖騰）"""
    im, d = acc_img()
    d.ellipse((6, 8, 26, 28), fill=(240, 200, 90, 255), outline=(170, 120, 40, 255))
    d.ellipse((9, 11, 23, 25), fill=(250, 246, 230, 255))
    d.polygon([(16, 12), (18, 18), (14, 18)], fill=(214, 70, 60, 255))
    d.polygon([(16, 24), (18, 18), (14, 18)], fill=(200, 200, 210, 255))
    d.rectangle((14, 4, 18, 8), fill=(240, 200, 90, 255), outline=(170, 120, 40, 255))
    return im, (16, 26), "hand", "金色羅盤"


# ----- v1.52 紙和文具小物（配合今天的紙鶴坐騎，全部原創）-----
def acc_crane_clip():
    """紙鶴髮夾：一隻小小的奶油色摺紙鶴，翅膀上兩個水藍色小圓點"""
    im, d = acc_img()
    PAP, PAPD, DOT = (250, 238, 226, 255), (214, 190, 180, 255), (120, 180, 230, 255)
    d.polygon([(8, 20), (16, 16), (24, 20), (16, 24)], fill=PAP, outline=PAPD)          # 身體
    d.polygon([(10, 19), (17, 18), (6, 6)], fill=PAP, outline=PAPD)                     # 後面的翅膀
    d.polygon([(14, 19), (22, 18), (20, 4)], fill=PAP, outline=PAPD)                    # 前面的翅膀
    d.line([(23, 20), (28, 12)], fill=PAPD, width=2)                                    # 脖子
    d.polygon([(27, 12), (30, 14), (27, 14)], fill=PAP, outline=PAPD)                   # 頭
    d.line([(9, 20), (4, 14)], fill=PAPD, width=2)                                      # 尾巴
    d.point([(9, 10), (19, 9)], fill=DOT)
    return im, (16, 24), "head", "紙鶴髮夾"


def acc_origami_crown():
    """摺紙小皇冠：一張金黃色的紙摺成三個尖角，中間一道摺痕"""
    im, d = acc_img()
    d.polygon([(4, 24), (4, 12), (10, 18), (16, 8), (22, 18), (28, 12), (28, 24)], fill=(250, 214, 96, 255), outline=(190, 140, 40, 255))
    d.line([(16, 9), (16, 23)], fill=(226, 180, 70, 255))
    d.line([(5, 21), (27, 21)], fill=(226, 180, 70, 255))
    d.point([(4, 12), (16, 8), (28, 12)], fill=(255, 250, 220, 255))
    return im, (16, 23), "head", "摺紙小皇冠"


def acc_plane_clip():
    """紙飛機髮夾：一架白色的小紙飛機，機翼上一條藍線"""
    im, d = acc_img()
    d.polygon([(4, 18), (28, 10), (14, 22)], fill=(252, 252, 255, 255), outline=(150, 160, 190, 255))
    d.polygon([(14, 22), (28, 10), (16, 26)], fill=(220, 226, 240, 255), outline=(150, 160, 190, 255))
    d.line([(8, 18), (24, 12)], fill=(100, 150, 220, 255))
    return im, (16, 22), "head", "紙飛機髮夾"


def acc_reading_glasses():
    """半月形讀書眼鏡：兩片下半圓的細金框鏡片，看書的時候戴"""
    im, d = acc_img()
    for x0 in (4, 18):
        d.chord((x0, 8, x0 + 10, 20), 0, 180, fill=(220, 236, 250, 160), outline=(190, 150, 70, 255))
        d.line([(x0, 14), (x0 + 10, 14)], fill=(190, 150, 70, 255))
    d.line([(14, 14), (18, 14)], fill=(190, 150, 70, 255))
    d.point([(7, 16), (21, 16)], fill=(255, 255, 255, 255))
    return im, (16, 14), "face", "半月讀書眼鏡"


def acc_paper_star_necklace():
    """紙星星項鍊：細線串著五顆用紙條摺的胖胖小星星（粉、黃、藍輪流）"""
    im, d = acc_img()
    d.arc((3, -6, 29, 18), 20, 160, fill=(170, 150, 130, 255))
    cols = [(250, 170, 190, 255), (250, 220, 110, 255), (140, 196, 240, 255), (250, 220, 110, 255), (250, 170, 190, 255)]
    for k, (x, y) in enumerate(((6, 11), (11, 15), (16, 17), (21, 15), (26, 11))):
        d.regular_polygon((x, y, 3), 5, fill=cols[k], outline=(150, 120, 110, 255))
    return im, (16, 8), "neck", "紙星星項鍊"


def acc_washi_scarf():
    """和紙風圍巾：奶油色的布印著水藍色小圓點（跟紙鶴同一種花色）"""
    im, d = acc_img()
    d.rounded_rectangle((3, 8, 29, 15), radius=3, fill=(250, 238, 226, 255), outline=(190, 170, 160, 255))
    d.rectangle((7, 14, 12, 27), fill=(250, 238, 226, 255), outline=(190, 170, 160, 255))
    for x, y in ((6, 11), (12, 10), (18, 12), (24, 10), (9, 19), (10, 24)):
        d.point([(x, y), (x + 1, y)], fill=(120, 180, 230, 255))
    d.line([(7, 27), (12, 27)], fill=(120, 180, 230, 255))
    return im, (16, 11), "neck", "和紙圍巾"


def acc_paper_fan():
    """小紙扇：竹骨撐開的半圓紙扇，扇面畫一道淡淡的山"""
    im, d = acc_img()
    d.pieslice((2, 2, 30, 30), 200, 340, fill=(250, 244, 230, 255), outline=(170, 130, 90, 255))
    for k in range(6):
        a = math.radians(200 + k * 28)
        d.line([(16, 16), (16 + 13 * math.cos(a), 16 + 13 * math.sin(a))], fill=(206, 186, 160, 255))
    d.line([(9, 9), (14, 6), (18, 8), (23, 5)], fill=(130, 170, 210, 255))
    d.line([(16, 16), (16, 28)], fill=(170, 130, 90, 255), width=2)
    return im, (16, 26), "hand", "小紙扇"


def acc_pinwheel():
    """紙風車：四片彩色的紙葉子繞著中間的小釘子，插在木棍上"""
    im, d = acc_img()
    d.line([(16, 14), (16, 31)], fill=(176, 126, 80, 255), width=2)
    cols = [(240, 110, 110, 255), (250, 210, 90, 255), (110, 190, 140, 255), (110, 160, 230, 255)]
    for k in range(4):
        a = math.radians(k * 90)
        b = math.radians(k * 90 + 70)
        d.polygon([(16, 12), (16 + 11 * math.cos(a), 12 + 11 * math.sin(a)), (16 + 8 * math.cos(b), 12 + 8 * math.sin(b))],
                  fill=cols[k], outline=(110, 90, 80, 255))
    d.ellipse((14, 10, 18, 14), fill=(250, 250, 250, 255), outline=(110, 90, 80, 255))
    return im, (16, 29), "hand", "紙風車"


def acc_quill_pen():
    """羽毛筆：長長的白羽毛，筆尖沾一點深藍色墨水"""
    im, d = acc_img()
    d.polygon([(8, 28), (24, 4), (28, 6), (14, 26)], fill=(250, 250, 255, 255), outline=(170, 176, 200, 255))
    d.line([(9, 28), (26, 5)], fill=(190, 196, 214, 255))
    for k in range(4):
        y = 10 + k * 4
        d.line([(26 - k * 3, y - 4), (27 - k * 3, y - 2)], fill=(210, 214, 230, 255))
    d.line([(6, 31), (9, 27)], fill=(50, 60, 110, 255), width=2)
    return im, (9, 28), "hand", "羽毛筆"


def acc_little_pencil():
    """小鉛筆：黃色筆身、粉紅橡皮擦、削尖的木頭筆尖"""
    im, d = acc_img()
    d.line([(8, 26), (24, 8)], fill=(250, 206, 80, 255), width=5)
    d.line([(9, 25), (23, 9)], fill=(255, 230, 140, 255))
    d.polygon([(5, 27), (9, 31), (3, 31)], fill=(232, 196, 150, 255), outline=(150, 110, 70, 255))
    d.point((4, 30), fill=(60, 60, 70, 255))
    d.line([(24, 8), (27, 5)], fill=(240, 150, 170, 255), width=5)
    d.line([(23, 9), (25, 7)], fill=(200, 200, 210, 255), width=5)
    return im, (8, 27), "hand", "小鉛筆"


# ----- v1.53 池塘邊小物（配合今天的大白鵝坐騎，全部原創）-----
def acc_frog_clip():
    """小青蛙髮夾：圓滾滾的綠色小青蛙，兩顆大眼睛、粉紅腮紅"""
    im, d = acc_img()
    G, GD, GL = (110, 196, 110, 255), (60, 130, 66, 255), (170, 226, 150, 255)
    d.ellipse((7, 12, 25, 26), fill=G, outline=GD)
    for ex in (10, 22):
        d.ellipse((ex - 4, 6, ex + 4, 14), fill=G, outline=GD)
        d.ellipse((ex - 2, 8, ex + 2, 12), fill=(255, 255, 255, 255))
        d.point((ex, 10), fill=(30, 30, 40, 255))
    d.ellipse((11, 17, 21, 24), fill=GL)
    d.line([(13, 19), (16, 21), (19, 19)], fill=GD)
    d.point([(9, 18), (23, 18)], fill=(250, 160, 170, 255))
    return im, (16, 25), "head", "小青蛙髮夾"


def acc_lotus_hat():
    """荷葉帽：一大片翻過來的綠荷葉當帽子，葉脈從中間散開，頂上一小根梗"""
    im, d = acc_img()
    d.chord((2, 10, 30, 32), 180, 360, fill=(96, 176, 106, 255), outline=(50, 112, 60, 255))
    d.line([(2, 21), (30, 21)], fill=(50, 112, 60, 255))
    for x in (6, 11, 16, 21, 26):
        d.line([(16, 12), (x, 20)], fill=(140, 206, 140, 255))
    d.line([(16, 11), (17, 5)], fill=(70, 140, 70, 255), width=2)
    d.arc((2, 18, 30, 24), 0, 180, fill=(70, 140, 80, 255))
    return im, (16, 21), "head", "荷葉帽"


def acc_dragonfly_clip():
    """蜻蜓髮夾：細長的水藍色身體，四片透明的翅膀閃閃發亮"""
    im, d = acc_img()
    W, WO = (220, 240, 255, 170), (140, 180, 220, 255)
    for (x0, y0, x1, y1) in ((4, 10, 15, 15), (17, 10, 28, 15), (5, 15, 15, 19), (17, 15, 27, 19)):
        d.ellipse((x0, y0, x1, y1), fill=W, outline=WO)
    d.line([(16, 8), (16, 28)], fill=(60, 150, 200, 255), width=2)
    d.ellipse((13, 5, 19, 11), fill=(60, 150, 200, 255), outline=(30, 90, 140, 255))
    d.point([(14, 7), (18, 7)], fill=(255, 255, 255, 255))
    for y in (18, 21, 24):
        d.point((16, y), fill=(160, 220, 250, 255))
    return im, (16, 20), "head", "蜻蜓髮夾"


def acc_goose_feather():
    """鵝毛髮飾：一根軟軟的大白羽毛斜插在頭上，羽軸是淡淡的橘色"""
    im, d = acc_img()
    d.polygon([(10, 28), (6, 14), (12, 4), (20, 2), (18, 14), (13, 27)], fill=(252, 252, 255, 255), outline=(180, 186, 204, 255))
    d.line([(11, 28), (16, 4)], fill=(240, 170, 90, 255))
    for k in range(4):
        y = 8 + k * 5
        d.line([(15 - k, y), (9 - k // 2, y + 2)], fill=(214, 220, 236, 255))
    d.ellipse((8, 24, 14, 30), fill=(240, 170, 90, 255), outline=(180, 110, 50, 255))   # 小小的橘色夾子
    return im, (11, 27), "head", "鵝毛髮飾"


def acc_bubble_glasses():
    """泡泡眼鏡：兩顆圓圓的透明肥皂泡當鏡片，邊緣有一點彩虹光"""
    im, d = acc_img()
    for cx in (9, 23):
        d.ellipse((cx - 6, 8, cx + 6, 20), fill=(230, 244, 255, 120), outline=(150, 196, 236, 255))
        d.arc((cx - 6, 8, cx + 6, 20), 200, 260, fill=(250, 170, 200, 255))
        d.arc((cx - 6, 8, cx + 6, 20), 20, 70, fill=(180, 230, 150, 255))
        d.point([(cx - 2, 11), (cx - 3, 12)], fill=(255, 255, 255, 255))
    d.line([(15, 14), (17, 14)], fill=(150, 196, 236, 255))
    return im, (16, 14), "face", "泡泡眼鏡"


def acc_wave_scarf():
    """波浪圍巾：水藍色的布上一道一道白色小浪，尾巴是深藍色"""
    im, d = acc_img()
    d.rounded_rectangle((3, 8, 29, 15), radius=3, fill=(120, 190, 236, 255), outline=(60, 120, 180, 255))
    d.rectangle((20, 14, 25, 27), fill=(60, 120, 190, 255), outline=(40, 90, 150, 255))
    for x in range(5, 27, 5):
        d.arc((x, 9, x + 5, 14), 180, 360, fill=(255, 255, 255, 255))
    d.line([(21, 20), (24, 20)], fill=(150, 200, 240, 255))
    return im, (16, 11), "neck", "波浪圍巾"


def acc_lotus_seed_necklace():
    """蓮蓬項鍊：細繩掛著一個小小的綠色蓮蓬，上面一個一個小洞"""
    im, d = acc_img()
    d.arc((5, -4, 27, 14), 20, 160, fill=(150, 120, 90, 255))
    d.pieslice((9, 6, 23, 26), 180, 360, fill=(150, 200, 110, 255), outline=(80, 130, 60, 255))
    d.line([(9, 16), (23, 16)], fill=(80, 130, 60, 255))
    d.polygon([(12, 16), (20, 16), (17, 22), (15, 22)], fill=(120, 170, 90, 255), outline=(80, 130, 60, 255))
    for x, y in ((12, 12), (16, 10), (20, 12), (14, 14), (18, 14)):
        d.point((x, y), fill=(70, 110, 50, 255))
    return im, (16, 8), "neck", "蓮蓬項鍊"


def acc_cattail():
    """香蒲：池塘邊長的植物，長長的梗上一根咖啡色的小熱狗形穗"""
    im, d = acc_img()
    d.line([(14, 31), (17, 2)], fill=(110, 170, 90, 255), width=2)
    d.rounded_rectangle((13, 6, 19, 18), radius=3, fill=(150, 96, 56, 255), outline=(96, 60, 36, 255))
    d.line([(15, 8), (15, 16)], fill=(186, 130, 84, 255))
    d.line([(14, 28), (8, 16)], fill=(130, 190, 100, 255), width=2)     # 旁邊一片細長的葉子
    d.line([(15, 26), (23, 18)], fill=(130, 190, 100, 255))
    return im, (14, 28), "hand", "香蒲"


def acc_pond_net():
    """小撈網：竹子長柄＋圓圓的網框，網子裡撈到一片小葉子"""
    im, d = acc_img()
    d.line([(6, 30), (18, 14)], fill=(200, 170, 100, 255), width=2)
    d.ellipse((14, 2, 30, 16), fill=(240, 246, 250, 120), outline=(110, 140, 170, 255))
    for x in range(17, 29, 3):
        d.line([(x, 3), (x, 15)], fill=(190, 206, 220, 255))
    for y in range(5, 15, 3):
        d.line([(15, y), (29, y)], fill=(190, 206, 220, 255))
    d.ellipse((20, 9, 25, 12), fill=(110, 190, 110, 255))
    return im, (8, 28), "hand", "小撈網"


def acc_goose_toy():
    """小白鵝玩偶：白白胖胖的布偶，橘色嘴巴、脖子上一條水藍色緞帶"""
    im, d = acc_img()
    d.ellipse((6, 16, 26, 30), fill=(252, 252, 255, 255), outline=(170, 176, 196, 255))
    d.line([(20, 20), (22, 8)], fill=(252, 252, 255, 255), width=5)
    d.ellipse((18, 3, 27, 11), fill=(252, 252, 255, 255), outline=(170, 176, 196, 255))
    d.polygon([(26, 6), (31, 8), (26, 9)], fill=(244, 160, 60, 255), outline=(190, 100, 40, 255))
    d.point((23, 6), fill=(30, 30, 40, 255))
    d.line([(18, 15), (24, 15)], fill=(120, 190, 236, 255), width=2)
    d.arc((8, 18, 20, 28), 200, 300, fill=(214, 220, 236, 255))
    return im, (16, 27), "hand", "小白鵝玩偶"


# ----- v1.54 鐵道小物（配合今天的蒸汽小火車頭坐騎，全部原創）-----
def acc_conductor_cap():
    """列車長帽：深藍色的圓頂帽，黑色帽簷，正中間一顆金色的圓形車輪徽章"""
    im, d = acc_img()
    NV, NVD = (52, 72, 130, 255), (30, 44, 86, 255)
    d.chord((5, 6, 27, 26), 180, 360, fill=NV, outline=NVD)
    d.rectangle((5, 15, 27, 20), fill=NV, outline=NVD)
    d.line([(6, 18), (26, 18)], fill=(236, 192, 90, 255))
    d.polygon([(4, 20), (28, 20), (30, 24), (2, 24)], fill=(40, 36, 44, 255), outline=(20, 18, 24, 255))
    d.ellipse((13, 9, 19, 15), fill=(236, 192, 90, 255), outline=(170, 124, 44, 255))
    d.line([(16, 10), (16, 14)], fill=(170, 124, 44, 255))
    d.line([(14, 12), (18, 12)], fill=(170, 124, 44, 255))
    d.line([(9, 9), (12, 8)], fill=(90, 110, 170, 255))
    return im, (16, 22), "head", "列車長帽"


def acc_ticket_clip():
    """車票髮夾：一張奶油色的小車票，紅色的邊條，右邊剪了一個小洞"""
    im, d = acc_img()
    d.polygon([(6, 12), (26, 8), (28, 18), (8, 22)], fill=(250, 240, 214, 255), outline=(170, 140, 100, 255))
    d.line([(7, 15), (27, 11)], fill=(210, 70, 64, 255), width=2)
    for k in range(3):
        d.line([(10 + k * 4, 18 - k), (12 + k * 4, 18 - k)], fill=(140, 120, 100, 255))
    d.ellipse((21, 14, 24, 17), fill=(0, 0, 0, 0), outline=(170, 140, 100, 255))
    d.rectangle((12, 21, 20, 24), fill=(200, 200, 214, 255), outline=(120, 120, 140, 255))   # 小小的銀色夾子
    return im, (16, 23), "head", "車票髮夾"


def acc_chimney_hat():
    """小煙囪帽：一頂像火車煙囪的黑色小筒帽，上面一圈金邊，頂上飄一朵白煙"""
    im, d = acc_img()
    d.ellipse((17, 0, 27, 8), fill=(250, 250, 255, 255), outline=(190, 196, 214, 255))
    d.ellipse((12, 3, 19, 9), fill=(250, 250, 255, 255), outline=(190, 196, 214, 255))
    d.rectangle((10, 10, 22, 13), fill=(52, 48, 56, 255), outline=(24, 22, 28, 255))
    d.line([(11, 12), (21, 12)], fill=(236, 192, 90, 255))
    d.rectangle((12, 13, 20, 23), fill=(52, 48, 56, 255), outline=(24, 22, 28, 255))
    d.line([(14, 15), (14, 21)], fill=(100, 96, 108, 255))
    d.rectangle((8, 22, 24, 25), fill=(52, 48, 56, 255), outline=(24, 22, 28, 255))
    return im, (16, 24), "head", "小煙囪帽"


def acc_headlight_glasses():
    """車燈眼鏡：兩片圓圓的暖黃色鏡片，像火車頭的燈一樣亮亮的，金色鏡框"""
    im, d = acc_img()
    for cx in (9, 23):
        d.ellipse((cx - 6, 8, cx + 6, 20), fill=(255, 226, 120, 170), outline=(170, 124, 44, 255))
        d.ellipse((cx - 3, 11, cx + 1, 15), fill=(255, 250, 220, 220))
    d.line([(15, 13), (17, 13)], fill=(170, 124, 44, 255), width=2)
    for x in (2, 29):                                       # 鏡片旁邊的小光芒
        d.point((x, 9), fill=(255, 220, 110, 255))
    return im, (16, 14), "face", "車燈眼鏡"


def acc_soot_mustache():
    """煤灰小鬍子：開火車沾到的一撇捲捲的灰黑色小鬍子貼紙"""
    im, d = acc_img()
    G = (70, 66, 76, 255)
    d.ellipse((8, 14, 16, 19), fill=G)
    d.ellipse((16, 14, 24, 19), fill=G)
    d.arc((3, 11, 10, 18), 90, 270, fill=G, width=2)
    d.arc((22, 11, 29, 18), 270, 90, fill=G, width=2)
    d.point([(11, 15), (19, 15)], fill=(120, 116, 128, 255))
    return im, (16, 15), "face", "煤灰小鬍子"


def acc_pocket_watch():
    """懷錶項鍊：細細的金鍊子掛著一個圓圓的金色懷錶，指針指著 3 點"""
    im, d = acc_img()
    d.arc((5, -4, 27, 14), 20, 160, fill=(214, 170, 70, 255))
    d.ellipse((10, 11, 22, 23), fill=(236, 192, 90, 255), outline=(150, 108, 40, 255))
    d.ellipse((12, 13, 20, 21), fill=(252, 248, 236, 255), outline=(190, 150, 70, 255))
    d.line([(16, 17), (16, 14)], fill=(60, 50, 50, 255))
    d.line([(16, 17), (19, 17)], fill=(60, 50, 50, 255))
    d.rectangle((15, 8, 17, 11), fill=(236, 192, 90, 255), outline=(150, 108, 40, 255))
    return im, (16, 8), "neck", "懷錶項鍊"


def acc_rail_scarf():
    """鐵道格紋領巾：紅色和深藍色的小格子，前面打一個三角形的結"""
    im, d = acc_img()
    R, NV = (206, 70, 64, 255), (52, 72, 130, 255)
    d.rounded_rectangle((3, 8, 29, 14), radius=3, fill=R, outline=(130, 40, 40, 255))
    d.polygon([(10, 12), (22, 12), (16, 26)], fill=R, outline=(130, 40, 40, 255))
    for x in range(5, 28, 4):
        d.line([(x, 9), (x, 13)], fill=NV)
    for x, y in ((14, 15), (18, 15), (16, 19)):
        d.rectangle((x - 1, y, x, y + 1), fill=NV)
    return im, (16, 11), "neck", "鐵道格紋領巾"


def acc_signal_lamp():
    """紅綠信號燈：鐵道員提的小方燈，一邊紅色一邊綠色的玻璃，上面一個提把"""
    im, d = acc_img()
    d.arc((9, 2, 23, 14), 180, 360, fill=(60, 60, 70, 255), width=2)
    d.rectangle((9, 8, 23, 26), fill=(60, 60, 70, 255), outline=(30, 30, 36, 255))
    d.rectangle((11, 11, 15, 22), fill=(230, 80, 70, 255))
    d.rectangle((17, 11, 21, 22), fill=(110, 210, 120, 255))
    d.point([(12, 12), (18, 12)], fill=(255, 255, 255, 255))
    d.rectangle((8, 26, 24, 28), fill=(40, 40, 48, 255))
    return im, (16, 4), "hand", "紅綠信號燈"


def acc_ticket_punch():
    """剪票夾：銀色的小夾子，前端剪出星星形狀的洞，旁邊掉下一顆小紙屑"""
    im, d = acc_img()
    S_, SD = (206, 210, 222, 255), (120, 124, 140, 255)
    d.polygon([(6, 28), (18, 10), (21, 12), (10, 29)], fill=S_, outline=SD)
    d.polygon([(10, 29), (22, 14), (24, 17), (13, 29)], fill=S_, outline=SD)
    d.rectangle((18, 6, 26, 14), fill=S_, outline=SD)
    d.point([(22, 9), (21, 10), (23, 10), (22, 11)], fill=SD)
    d.point((27, 18), fill=(250, 240, 214, 255))
    return im, (8, 27), "hand", "剪票夾"


def acc_toy_train():
    """小火車玩偶：軟軟的墨綠色小火車頭布偶，紅色的輪子，煙囪冒一顆小白球"""
    im, d = acc_img()
    d.ellipse((18, 2, 25, 9), fill=(250, 250, 255, 255), outline=(190, 196, 214, 255))
    d.rectangle((19, 9, 23, 15), fill=(52, 48, 56, 255))
    d.rounded_rectangle((10, 14, 28, 24), radius=4, fill=(52, 120, 92, 255), outline=(30, 80, 62, 255))
    d.rectangle((3, 10, 12, 24), fill=(246, 230, 196, 255), outline=(150, 120, 90, 255))
    d.rectangle((3, 10, 12, 12), fill=(210, 66, 60, 255))
    d.line([(18, 15), (18, 23)], fill=(236, 192, 90, 255))
    for x in (8, 16, 24):
        d.ellipse((x - 3, 22, x + 3, 28), fill=(210, 66, 60, 255), outline=(140, 36, 36, 255))
    d.ellipse((26, 17, 29, 20), fill=(255, 220, 110, 255))
    return im, (14, 26), "hand", "小火車玩偶"


# ----- v1.55 夜海發光小物（配合今天的發光水母坐騎，全部原創）-----
JL, JLD, JLL = (214, 196, 246, 255), (130, 100, 190, 255), (240, 232, 255, 255)
JGLOW = (170, 240, 250, 255)


def acc_jelly_cap():
    """水母小帽：一頂淡紫色的圓圓水母傘帽，傘緣一圈波浪邊，底下垂兩條短短的小觸手"""
    im, d = acc_img()
    d.chord((5, 4, 27, 30), 180, 360, fill=JL, outline=JLD)
    for x in range(7, 27, 4):
        d.ellipse((x - 2, 15, x + 2, 19), fill=(186, 162, 236, 255), outline=JLD)
    d.ellipse((9, 7, 15, 11), fill=JLL)
    for x in (10, 22):
        d.line([(x, 19), (x - 1, 22), (x, 25)], fill=JLD)
        d.point((x, 23), fill=JGLOW)
    d.point((16, 9), fill=(244, 160, 206, 255))
    return im, (16, 19), "head", "水母小帽"


def acc_glow_antenna():
    """螢光觸角髮箍：一條細細的紫色髮箍，上面兩根彎彎的觸角，尖端各一顆會發光的水藍色小球"""
    im, d = acc_img()
    d.arc((4, 12, 28, 34), 200, 340, fill=JLD, width=2)
    for x0, x1 in ((11, 7), (21, 25)):
        d.line([(x0, 15), (x0 + (x1 - x0) // 2, 9), (x1, 5)], fill=JLD, width=1)
        d.ellipse((x1 - 3, 2, x1 + 3, 8), fill=JGLOW, outline=(80, 170, 190, 255))
        d.point((x1 - 1, 4), fill=(255, 255, 255, 255))
    return im, (16, 18), "head", "螢光觸角髮箍"


def acc_moon_jelly_clip():
    """月亮水母髮夾：一隻小小的半透明水母，傘上有四葉草一樣的粉紅花紋，夾在耳朵旁邊"""
    im, d = acc_img()
    d.chord((8, 6, 24, 24), 180, 360, fill=(230, 236, 252, 230), outline=(140, 150, 200, 255))
    for x, y in ((13, 11), (19, 11), (16, 9), (16, 13)):
        d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(244, 160, 206, 255))
    for x in (11, 15, 19, 22):
        d.line([(x, 15), (x - 1, 19), (x, 22)], fill=(170, 180, 220, 255))
    d.rectangle((12, 23, 20, 25), fill=(200, 200, 214, 255), outline=(120, 120, 140, 255))
    return im, (16, 24), "head", "月亮水母髮夾"


def acc_glow_blush():
    """螢光腮紅貼：臉頰兩邊各三顆水藍色、會亮的小圓點貼紙"""
    im, d = acc_img()
    for cx in (6, 26):
        for dx, dy in ((-2, 0), (2, -1), (0, 3)):
            d.ellipse((cx + dx - 1, 16 + dy - 1, cx + dx + 1, 16 + dy + 1), fill=JGLOW)
        d.point((cx - 2, 15), fill=(255, 255, 255, 255))
    return im, (16, 16), "face", "螢光腮紅貼"


def acc_dive_goggles():
    """潛水小蛙鏡：兩片橢圓形的水藍色鏡片，粉紫色的鏡框和綁帶，鏡片上一道反光"""
    im, d = acc_img()
    d.line([(0, 14), (31, 14)], fill=(186, 140, 210, 255), width=2)
    for cx in (9, 23):
        d.ellipse((cx - 7, 8, cx + 7, 20), fill=(150, 214, 240, 200), outline=(150, 90, 170, 255))
        d.line([(cx - 4, 11), (cx - 2, 10)], fill=(255, 255, 255, 255))
    d.rectangle((15, 12, 17, 15), fill=(150, 90, 170, 255))
    return im, (16, 14), "face", "潛水小蛙鏡"


def acc_jelly_pendant():
    """水母墜子項鍊：細細的銀鍊子，掛著一顆淡紫色的小水母，觸手尖端亮亮的"""
    im, d = acc_img()
    d.arc((5, -4, 27, 14), 20, 160, fill=(200, 204, 220, 255))
    d.chord((10, 10, 22, 22), 180, 360, fill=JL, outline=JLD)
    d.point((13, 13), fill=JLL)
    for x in (12, 16, 20):
        d.line([(x, 16), (x - 1, 19), (x, 22)], fill=JLD)
        d.point((x, 22), fill=JGLOW)
    return im, (16, 8), "neck", "水母墜子項鍊"


def acc_tentacle_scarf():
    """觸手波浪圍巾：淡紫色的軟圍巾，下緣一圈像水母裙邊的波浪，尾巴垂兩條小觸手"""
    im, d = acc_img()
    d.rounded_rectangle((3, 8, 29, 14), radius=3, fill=JL, outline=JLD)
    for x in range(5, 28, 4):
        d.ellipse((x - 2, 12, x + 2, 16), fill=(186, 162, 236, 255), outline=JLD)
    for x in (20, 24):
        d.line([(x, 16), (x + 1, 20), (x, 24), (x + 1, 27)], fill=JLD, width=2)
        d.point((x + 1, 27), fill=JGLOW)
    return im, (16, 11), "neck", "觸手波浪圍巾"


def acc_glow_bead_choker():
    """螢光珠珠項圈：一圈小圓珠，水藍、粉紅、淡紫輪流排，中間一顆大一點的亮珠子"""
    im, d = acc_img()
    cols = [JGLOW, (244, 160, 206, 255), JL]
    for k in range(9):
        t = k / 8
        x, y = 4 + 24 * t, 5 + 8 * math.sin(math.pi * t)
        if k == 4:
            continue
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=cols[k % 3], outline=JLD)
    d.ellipse((13, 11, 19, 17), fill=JGLOW, outline=(80, 170, 190, 255))
    d.point((15, 12), fill=(255, 255, 255, 255))
    return im, (16, 8), "neck", "螢光珠珠項圈"


def acc_bubble_lantern():
    """泡泡提燈：一根小木棒吊著一顆圓圓的大泡泡，泡泡裡面有一點水藍色的光"""
    im, d = acc_img()
    d.line([(16, 2), (16, 10)], fill=(150, 104, 64, 255), width=2)
    d.line([(10, 2), (22, 2)], fill=(150, 104, 64, 255), width=2)
    d.ellipse((7, 10, 25, 28), fill=(220, 240, 255, 110), outline=(130, 180, 220, 255))
    d.ellipse((12, 15, 20, 23), fill=(170, 240, 250, 200))
    d.ellipse((14, 17, 18, 21), fill=(240, 255, 255, 255))
    d.arc((9, 12, 17, 20), 180, 270, fill=(255, 255, 255, 255))
    return im, (16, 3), "hand", "泡泡提燈"


def acc_plush_jelly():
    """水母玩偶：軟軟的淡紫色水母布偶，大大的笑臉，四條胖胖的布觸手"""
    im, d = acc_img()
    d.chord((5, 4, 27, 28), 180, 360, fill=JL, outline=JLD)
    d.ellipse((9, 7, 15, 11), fill=JLL)
    d.point([(12, 12), (20, 12)], fill=(60, 40, 90, 255))
    d.arc((13, 11, 19, 16), 20, 160, fill=(60, 40, 90, 255))
    d.point([(10, 14), (22, 14)], fill=(244, 160, 206, 255))
    for x in (9, 14, 18, 23):
        d.line([(x, 16), (x - 1, 22), (x, 28)], fill=JLD, width=3)
        d.line([(x, 17), (x - 1, 22), (x, 27)], fill=JL, width=1)
    return im, (16, 26), "hand", "水母玩偶"


def acc_four_shell_necklace():
    """四色貝殼項鍊（貝殼收藏冊集齊 4 種花色才送）：細繩串著粉紅、奶油、薄荷、珍珠白四顆小扇貝"""
    im, d = acc_img()
    d.arc((3, -6, 29, 16), 20, 160, fill=(170, 130, 90, 255))
    cols = [((250, 196, 206, 255), (200, 110, 130, 255)), ((250, 232, 190, 255), (190, 150, 90, 255)),
            ((190, 236, 214, 255), (90, 160, 130, 255)), ((246, 246, 255, 255), (150, 150, 190, 255))]
    for k, (fill, line) in enumerate(cols):
        x, y = 7 + k * 6, 13 + (1 if k in (1, 2) else 0)
        d.pieslice((x - 3, y - 3, x + 3, y + 4), 180, 360, fill=fill, outline=line)
        d.rectangle((x - 1, y, x + 1, y + 2), fill=fill, outline=line)
        d.line([(x, y - 2), (x, y)], fill=line)
    d.point((26, 13), fill=(255, 255, 255, 255))
    return im, (16, 8), "neck", "四色貝殼項鍊"


# ----- v1.56 跨年派對小物（全部原創）＋三個集滿才送的配件 -----
GOLD, GOLDD, GOLDL = (240, 196, 80, 255), (170, 120, 40, 255), (255, 232, 150, 255)


def acc_party_cone():
    """金色派對帽：一頂尖尖的金色圓錐小帽，斜斜的紅色條紋，頂端一顆蓬蓬的紅毛球"""
    im, d = acc_img()
    d.polygon([(8, 22), (16, 3), (24, 22)], fill=GOLD, outline=GOLDD)
    for y in (9, 14, 19):
        d.line([(16 - (y - 3) // 2.4, y + 1), (16 + (y - 3) // 2.4, y - 2)], fill=(220, 70, 70, 255), width=2)
    d.ellipse((13, 0, 19, 6), fill=(230, 80, 80, 255), outline=(150, 40, 40, 255))
    d.line([(8, 22), (24, 22)], fill=GOLDL)
    return im, (16, 21), "head", "金色派對帽"


def acc_confetti_clip():
    """彩帶髮夾：一個小金夾子上冒出三條捲捲的彩帶（紅、藍、黃）和幾片小紙花"""
    im, d = acc_img()
    d.rectangle((12, 18, 20, 22), fill=GOLD, outline=GOLDD)
    for k, (col, x0) in enumerate((((230, 80, 80, 255), 13), ((80, 150, 230, 255), 16), ((250, 200, 70, 255), 19))):
        pts = [(x0, 18), (x0 - 2 + k, 14), (x0 + 1, 11), (x0 - 1 + k * 2, 7), (x0 + k, 4)]
        d.line(pts, fill=col, width=2)
    for x, y, col in ((8, 9, (230, 80, 80, 255)), (24, 8, (80, 190, 140, 255)), (25, 14, (250, 200, 70, 255)), (7, 15, (80, 150, 230, 255))):
        d.rectangle((x, y, x + 1, y + 1), fill=col)
    return im, (16, 22), "head", "彩帶髮夾"


def acc_mandarin_clip():
    """小橘子髮夾：一顆圓圓的小橘子（過年大吉的感覺），頂上兩片綠葉"""
    im, d = acc_img()
    d.ellipse((9, 10, 23, 23), fill=(250, 150, 50, 255), outline=(190, 90, 30, 255))
    d.ellipse((12, 12, 16, 15), fill=(255, 200, 120, 255))
    for x, y in ((14, 18), (19, 15), (18, 20)):
        d.point((x, y), fill=(220, 120, 40, 255))
    d.polygon([(16, 10), (11, 5), (15, 7)], fill=(80, 160, 80, 255), outline=(40, 110, 50, 255))
    d.polygon([(16, 10), (22, 6), (18, 9)], fill=(80, 160, 80, 255), outline=(40, 110, 50, 255))
    d.point((16, 9), fill=(110, 80, 40, 255))
    return im, (16, 22), "head", "小橘子髮夾"


def acc_star_party_glasses():
    """星星派對眼鏡：兩片金色星星形狀的鏡框，中間藍色的小鏡片，鏡腳有一點亮粉"""
    im, d = acc_img()
    for cx in (9, 23):
        pts = []
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5
            r = 7 if k % 2 == 0 else 3.5
            pts.append((cx + math.cos(a) * r, 15 + math.sin(a) * r))
        d.polygon(pts, fill=GOLD, outline=GOLDD)
        d.ellipse((cx - 2, 13, cx + 2, 17), fill=(140, 200, 250, 255))
        d.point((cx - 1, 14), fill=WHITE)
    d.line([(14, 14), (18, 14)], fill=GOLDD)
    d.point([(1, 12), (30, 12)], fill=GOLDL)
    return im, (16, 15), "face", "星星派對眼鏡"


def acc_glitter_dots():
    """金色亮片貼：眼睛下面兩邊各一排三顆小小的金色亮片"""
    im, d = acc_img()
    for cx in (6, 26):
        for k in range(3):
            x, y = cx - 4 + k * 3, 18 + (1 if k == 1 else 0)
            d.rectangle((x, y, x + 1, y + 1), fill=GOLD)
            d.point((x, y), fill=GOLDL)
    return im, (16, 16), "face", "金色亮片貼"


def acc_streamer_scarf():
    """彩帶圍巾：一條紅色軟圍巾，上面捲著藍黃兩色的派對彩帶，尾巴飄出來"""
    im, d = acc_img()
    d.rounded_rectangle((4, 6, 28, 12), radius=3, fill=(220, 70, 70, 255), outline=(150, 40, 40, 255))
    for x in range(6, 28, 6):
        d.line([(x, 6), (x + 3, 12)], fill=(80, 150, 230, 255))
        d.line([(x + 2, 6), (x + 5, 12)], fill=(250, 200, 70, 255))
    d.polygon([(20, 11), (25, 11), (24, 22), (19, 21)], fill=(220, 70, 70, 255), outline=(150, 40, 40, 255))
    d.line([(21, 19), (24, 19)], fill=(250, 200, 70, 255))
    return im, (16, 9), "neck", "彩帶圍巾"


def acc_red_bell_cord():
    """紅繩鈴鐺項圈：一條編起來的紅繩，中間掛一顆小金鈴鐺和一個小結"""
    im, d = acc_img()
    for k in range(13):
        t = k / 12
        x, y = 4 + 24 * t, 6 + 6 * math.sin(math.pi * t)
        d.point((round(x), round(y)), fill=(210, 50, 50, 255))
        d.point((round(x), round(y) + 1), fill=(160, 30, 30, 255))
    d.ellipse((12, 11, 20, 19), fill=GOLD, outline=GOLDD)
    d.line([(13, 16), (19, 16)], fill=GOLDD)
    d.point((16, 18), fill=(110, 70, 20, 255))
    d.point((14, 13), fill=GOLDL)
    return im, (16, 8), "neck", "紅繩鈴鐺項圈"


def acc_party_popper():
    """拉炮：一個紅白條紋的小圓錐，口子噴出彩色紙花和彩帶"""
    im, d = acc_img()
    d.polygon([(8, 28), (13, 16), (19, 22)], fill=(250, 246, 236, 255), outline=(150, 40, 40, 255))
    d.line([(10, 24), (15, 20)], fill=(220, 70, 70, 255), width=2)
    d.line([(12, 26), (17, 22)], fill=(220, 70, 70, 255))
    d.line([(8, 28), (5, 31)], fill=(200, 180, 150, 255))
    for x, y, col in ((18, 12, (230, 80, 80, 255)), (23, 9, (80, 150, 230, 255)), (26, 15, (250, 200, 70, 255)),
                      (21, 5, (80, 190, 140, 255)), (28, 6, (230, 80, 80, 255)), (15, 8, (250, 200, 70, 255))):
        d.rectangle((x, y, x + 1, y + 1), fill=col)
    d.line([(16, 18), (20, 13), (24, 14), (27, 10)], fill=(80, 150, 230, 255))
    return im, (12, 24), "hand", "拉炮"


def acc_sparkler():
    """仙女棒：一根細細的灰色鐵棒，頂端一團金色的小火花往外噴"""
    im, d = acc_img()
    d.line([(12, 30), (19, 12)], fill=(140, 140, 150, 255), width=1)
    d.line([(19, 12), (20, 9)], fill=(90, 80, 80, 255), width=2)
    cx, cy = 21, 8
    for k in range(10):
        a = k * math.pi / 5
        r = 6 if k % 2 == 0 else 4
        d.line([(cx, cy), (cx + math.cos(a) * r, cy + math.sin(a) * r)], fill=GOLD if k % 2 else GOLDL)
    d.ellipse((cx - 1, cy - 1, cx + 1, cy + 1), fill=WHITE)
    return im, (14, 26), "hand", "仙女棒"


def acc_countdown_clock():
    """跨年小鬧鐘：圓圓的紅色鬧鐘，兩根指針都指著 12 點，頂上兩個小鈴"""
    im, d = acc_img()
    for x in (9, 23):
        d.ellipse((x - 3, 5, x + 3, 10), fill=GOLD, outline=GOLDD)
    d.ellipse((7, 8, 25, 26), fill=(220, 70, 70, 255), outline=(150, 40, 40, 255))
    d.ellipse((10, 11, 22, 23), fill=(250, 248, 240, 255), outline=(150, 40, 40, 255))
    for a in range(12):
        ang = a * math.pi / 6
        d.point((round(16 + math.cos(ang) * 5), round(17 + math.sin(ang) * 5)), fill=(150, 140, 130, 255))
    d.line([(16, 17), (16, 12)], fill=OUT, width=1)
    d.line([(16, 17), (17, 13)], fill=(220, 70, 70, 255))
    d.line([(11, 26), (9, 29)], fill=(150, 40, 40, 255))
    d.line([(21, 26), (23, 29)], fill=(150, 40, 40, 255))
    return im, (16, 26), "hand", "跨年小鬧鐘"


def acc_new_year_hat():
    """新年小紅帽（1 月 1 日送）：一頂圓圓的紅色毛線小帽，帽緣一圈白色，頂上一顆金色小毛球和一片小梅花"""
    im, d = acc_img()
    d.chord((6, 6, 26, 30), 180, 360, fill=(220, 60, 60, 255), outline=(140, 30, 30, 255))
    d.rounded_rectangle((5, 16, 27, 21), radius=2, fill=(250, 246, 236, 255), outline=(170, 150, 140, 255))
    for x in range(9, 25, 4):
        d.line([(x, 9), (x, 15)], fill=(190, 40, 40, 255))
    d.ellipse((13, 2, 19, 8), fill=GOLD, outline=GOLDD)
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        d.point((round(22 + math.cos(a) * 2), round(12 + math.sin(a) * 2)), fill=(255, 190, 210, 255))
    d.point((22, 12), fill=GOLD)
    return im, (16, 20), "head", "新年小紅帽"


def acc_letter_paper():
    """紙鶴信紙（回信滿 10 封送）：一疊奶油色的小信紙，上面印一隻水藍色的小紙鶴，綁一條紅繩"""
    im, d = acc_img()
    d.rectangle((9, 9, 25, 27), fill=(236, 228, 206, 255), outline=(150, 130, 100, 255))
    d.rectangle((7, 7, 23, 25), fill=(250, 244, 226, 255), outline=(150, 130, 100, 255))
    for y in (17, 20, 23):
        d.line([(9, y), (21, y)], fill=(214, 200, 170, 255))
    d.polygon([(10, 13), (18, 11), (14, 15)], fill=(140, 200, 240, 255), outline=(80, 140, 190, 255))
    d.polygon([(13, 12), (15, 12), (12, 8)], fill=(140, 200, 240, 255), outline=(80, 140, 190, 255))
    d.point((18, 11), fill=(220, 70, 60, 255))
    d.line([(7, 16), (23, 16)], fill=(220, 70, 60, 255))
    return im, (15, 24), "hand", "紙鶴信紙"


def acc_old_spot_pin():
    """老地方胸章（集滿 5 枚常客徽章送）：一枚圓形的古銅色胸章，裡面一張小小的羊皮紙地圖和一個紅色的「我在這裡」圖釘"""
    im, d = acc_img()
    d.ellipse((7, 4, 25, 22), fill=(190, 130, 70, 255), outline=(120, 76, 40, 255))
    d.ellipse((10, 7, 22, 19), fill=(244, 228, 190, 255), outline=(150, 110, 60, 255))
    d.line([(11, 15), (15, 12), (18, 14), (21, 10)], fill=(150, 120, 80, 255))
    d.point([(13, 9), (19, 17)], fill=(110, 170, 110, 255))
    d.ellipse((14, 9, 18, 13), fill=(220, 70, 60, 255), outline=(140, 30, 30, 255))
    d.line([(16, 13), (16, 16)], fill=(90, 80, 80, 255))
    for x in (10, 22):
        d.polygon([(x - 2, 20), (x + 2, 20), (x, 27)], fill=(70, 130, 170, 255), outline=(40, 80, 120, 255))
    return im, (16, 6), "neck", "老地方胸章"


# ----- v1.57 草原露營小物（全部原創，跟羊駝一起出發）-----
CAMP_R, CAMP_RD, CAMP_O, CAMP_T, CAMP_C = (214, 84, 70, 255), (140, 50, 40, 255), (244, 170, 70, 255), (60, 150, 150, 255), (250, 240, 220, 255)


def acc_alpaca_beanie():
    """羊駝毛線帽：奶油色的捲毛毛線帽，兩邊垂下織花耳罩和小流蘇，頂上一顆蓬蓬的捲毛球"""
    im, d = acc_img()
    d.chord((6, 6, 26, 28), 180, 360, fill=(246, 236, 218, 255), outline=(170, 150, 120, 255))
    for x, y in ((10, 12), (15, 9), (20, 10), (23, 15), (12, 16), (18, 14)):
        d.arc((x - 2, y - 2, x + 2, y + 2), 0, 270, fill=(214, 196, 170, 255))
    d.rectangle((6, 16, 26, 19), fill=CAMP_R, outline=CAMP_RD)
    for x in range(8, 26, 4):
        d.point((x, 17), fill=CAMP_O)
    for x in (6, 23):                                            # 兩邊的耳罩＋流蘇
        d.rectangle((x, 19, x + 3, 24), fill=(246, 236, 218, 255), outline=(170, 150, 120, 255))
        d.line([(x + 1, 25), (x + 1, 28)], fill=CAMP_R)
        d.line([(x + 2, 25), (x + 2, 27)], fill=CAMP_O)
    d.ellipse((12, 1, 20, 8), fill=(255, 250, 240, 255), outline=(170, 150, 120, 255))
    d.arc((13, 2, 17, 6), 90, 360, fill=(214, 196, 170, 255))
    return im, (16, 19), "head", "羊駝毛線帽"


def acc_tent_clip():
    """小帳篷髮夾：一頂三角形的橘白條紋小帳篷，門簾捲起來，旁邊插一面青綠小旗"""
    im, d = acc_img()
    d.polygon([(6, 24), (16, 8), (26, 24)], fill=CAMP_O, outline=(170, 100, 40, 255))
    d.polygon([(11, 24), (16, 8), (21, 24)], fill=CAMP_C, outline=(170, 100, 40, 255))
    d.polygon([(14, 24), (16, 16), (18, 24)], fill=(110, 80, 60, 255))
    d.line([(16, 8), (16, 3)], fill=(110, 80, 60, 255))
    d.polygon([(16, 3), (22, 5), (16, 7)], fill=CAMP_T)
    d.line([(4, 24), (28, 24)], fill=(110, 150, 80, 255))
    return im, (16, 23), "head", "小帳篷髮夾"


def acc_camp_flag_clip():
    """營地三角旗髮夾：一串小小的三角彩旗（紅、橘、青綠、奶油）掛在一條細繩上"""
    im, d = acc_img()
    d.line([(4, 10), (16, 14), (28, 10)], fill=(150, 120, 90, 255))
    for k, col in enumerate((CAMP_R, CAMP_O, CAMP_T, CAMP_C, CAMP_R)):
        x = 6 + k * 5
        y = 10 + (4 - abs(k - 2) * 2) if k != 2 else 14
        d.polygon([(x - 2, y), (x + 2, y), (x, y + 6)], fill=col, outline=(120, 90, 70, 255))
    d.rectangle((14, 18, 18, 21), fill=(170, 170, 180, 255), outline=(110, 110, 120, 255))
    return im, (16, 20), "head", "營地三角旗髮夾"


def acc_camp_specs():
    """露營圓框眼鏡：咖啡色的木紋圓框，右邊鏡腳上停一片小綠葉"""
    im, d = acc_img()
    for cx in (10, 22):
        d.ellipse((cx - 6, 10, cx + 6, 21), fill=(220, 240, 250, 120), outline=(130, 90, 60, 255))
        d.arc((cx - 5, 11, cx + 5, 20), 200, 250, fill=WHITE)
    d.line([(16, 14), (16, 14)], fill=(130, 90, 60, 255))
    d.line([(15, 14), (17, 14)], fill=(130, 90, 60, 255))
    d.polygon([(27, 10), (31, 7), (30, 12)], fill=(110, 180, 100, 255), outline=(60, 120, 60, 255))
    return im, (16, 15), "face", "露營圓框眼鏡"


def acc_cocoa_mustache():
    """熱可可鬍子：喝完熱可可，嘴巴上留下一圈咖啡色的奶泡小鬍子（兩邊翹起來）"""
    im, d = acc_img()
    d.chord((8, 13, 24, 21), 0, 180, fill=(150, 100, 70, 255))
    d.ellipse((6, 13, 11, 17), fill=(150, 100, 70, 255))
    d.ellipse((21, 13, 26, 17), fill=(150, 100, 70, 255))
    for x in (10, 14, 18, 22):
        d.point((x, 17), fill=(250, 236, 220, 255))
    d.point((12, 18), fill=(200, 150, 110, 255))
    return im, (16, 16), "face", "熱可可鬍子"


def acc_tassel_scarf():
    """羊駝流蘇圍巾：紅色底的織毯圍巾，橘色和青綠色的菱形花紋，尾巴一排奶油色流蘇"""
    im, d = acc_img()
    d.rounded_rectangle((4, 5, 28, 12), radius=3, fill=CAMP_R, outline=CAMP_RD)
    for x in range(7, 27, 6):
        d.polygon([(x, 8), (x + 2, 6), (x + 4, 8), (x + 2, 10)], fill=CAMP_O if (x // 6) % 2 else CAMP_T)
    d.rectangle((19, 11, 24, 21), fill=CAMP_R, outline=CAMP_RD)
    d.line([(20, 15), (23, 15)], fill=CAMP_O)
    for x in range(19, 25):
        d.line([(x, 22), (x, 24)], fill=CAMP_C)
    return im, (16, 8), "neck", "羊駝流蘇圍巾"


def acc_wood_beads():
    """營火木珠項鍊：一串大大小小的原木色圓珠，中間一顆刻了小火焰圖案的扁木牌"""
    im, d = acc_img()
    for k in range(9):
        t = k / 8
        x, y = 5 + 22 * t, 6 + 6 * math.sin(math.pi * t)
        r = 2 if k % 2 else 1
        d.ellipse((x - r, y - r, x + r, y + r), fill=(196, 140, 86, 255), outline=(120, 80, 50, 255))
    d.rounded_rectangle((12, 11, 20, 20), radius=2, fill=(214, 164, 110, 255), outline=(120, 80, 50, 255))
    d.polygon([(16, 13), (18, 17), (16, 18), (14, 17)], fill=(230, 110, 60, 255))
    d.point((16, 16), fill=(250, 200, 80, 255))
    return im, (16, 8), "neck", "營火木珠項鍊"


def acc_marshmallow_stick():
    """烤棉花糖串：一根細樹枝，串著兩顆烤得金黃的棉花糖，最上面那顆有一點焦"""
    im, d = acc_img()
    d.line([(9, 30), (21, 10)], fill=(130, 90, 60, 255), width=2)
    d.line([(14, 22), (11, 20)], fill=(130, 90, 60, 255))
    for cx, cy, col in ((19, 14, (240, 200, 130, 255)), (22, 8, (220, 160, 90, 255))):
        d.rounded_rectangle((cx - 3, cy - 3, cx + 3, cy + 3), radius=2, fill=col, outline=(150, 110, 70, 255))
        d.point((cx - 1, cy - 1), fill=(255, 248, 236, 255))
    d.point((23, 6), fill=(110, 70, 40, 255))
    return im, (12, 25), "hand", "烤棉花糖串"


def acc_thermos_cup():
    """露營保溫杯：青綠色的小保溫瓶，杯蓋倒過來當杯子，冒出兩條熱氣"""
    im, d = acc_img()
    d.rounded_rectangle((10, 12, 20, 29), radius=2, fill=CAMP_T, outline=(30, 100, 100, 255))
    d.rectangle((10, 18, 20, 20), fill=CAMP_C)
    d.rectangle((11, 9, 19, 12), fill=(170, 170, 180, 255), outline=(110, 110, 120, 255))
    d.line([(12, 14), (12, 26)], fill=(120, 200, 200, 255))
    for x in (13, 17):
        d.line([(x, 7), (x + 1, 5), (x, 3)], fill=(220, 220, 230, 255))
    return im, (15, 24), "hand", "露營保溫杯"


def acc_camp_kettle():
    """營火小水壺：一個圓圓的古銅色小水壺，提把拱起來，壺嘴冒著一團小蒸汽"""
    im, d = acc_img()
    d.ellipse((7, 14, 25, 29), fill=(200, 140, 80, 255), outline=(120, 76, 40, 255))
    d.ellipse((10, 16, 16, 20), fill=(240, 196, 130, 255))
    d.arc((9, 6, 23, 20), 180, 360, fill=(80, 70, 70, 255), width=2)
    d.polygon([(24, 20), (30, 15), (29, 18), (25, 23)], fill=(200, 140, 80, 255), outline=(120, 76, 40, 255))
    d.ellipse((27, 9, 31, 13), fill=(240, 240, 248, 255))
    d.ellipse((25, 6, 28, 9), fill=(240, 240, 248, 255))
    d.rectangle((14, 13, 18, 14), fill=(120, 76, 40, 255))
    return im, (16, 15), "hand", "營火小水壺"


# ----- v1.58 星空鯨魚小物（全部原創，跟迷你空中鯨一起來）-----
SKY_B, SKY_BD, SKY_N, SKY_S = (124, 152, 222, 255), (60, 64, 110, 255), (52, 62, 120, 255), (250, 214, 90, 255)


def _tiny_star(d, x, y, col=None):
    d.point([(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)], fill=col or SKY_S)


def acc_whale_clip():
    """小鯨魚髮夾：一隻長春花藍的小鯨魚，頭頂噴出一小撮水花，水花頂端一顆黃星星"""
    im, d = acc_img()
    d.ellipse((6, 14, 26, 26), fill=SKY_B, outline=SKY_BD)
    d.chord((8, 19, 25, 26), 0, 180, fill=(244, 238, 224, 255))
    d.polygon([(8, 19), (2, 13), (4, 12), (10, 17)], fill=SKY_B, outline=SKY_BD)
    d.rectangle((21, 18, 22, 19), fill=(30, 30, 50, 255))
    d.line([(18, 14), (18, 8)], fill=(170, 220, 250, 255), width=2)
    d.point([(15, 9), (21, 9)], fill=(190, 230, 255, 255))
    _tiny_star(d, 18, 5)
    return im, (16, 24), "head", "小鯨魚髮夾"


def acc_meteor_band():
    """流星髮箍：深藍色細髮箍，右邊一顆黃色大星星，後面拖三條彩色的光尾巴"""
    im, d = acc_img()
    d.arc((4, 8, 28, 32), 190, 350, fill=SKY_N, width=2)
    for k, col in enumerate(((250, 170, 90, 255), (240, 130, 170, 255), (140, 190, 250, 255))):
        d.line([(8, 11 + k * 2), (18, 8 + k * 2)], fill=col)
    d.polygon([(22, 4), (24, 8), (28, 8), (25, 11), (26, 15), (22, 12), (18, 15), (19, 11), (16, 8), (20, 8)],
              fill=SKY_S, outline=(180, 130, 40, 255))
    return im, (16, 18), "head", "流星髮箍"


def acc_star_specs():
    """星座眼鏡：深藍色的圓框，鏡片上點著幾顆小星星、用細線連成小星座"""
    im, d = acc_img()
    for cx in (10, 22):
        d.ellipse((cx - 6, 10, cx + 6, 21), fill=(40, 50, 100, 150), outline=SKY_N)
    d.line([(15, 14), (17, 14)], fill=SKY_N)
    for pts in (((7, 13), (10, 17), (13, 14)), ((19, 17), (22, 13), (25, 16))):
        d.line(list(pts), fill=(200, 210, 250, 255))
        for x, y in pts:
            d.point((x, y), fill=SKY_S)
    return im, (16, 15), "face", "星座眼鏡"


def acc_moon_sticker():
    """彎月臉貼：臉頰上貼一彎小小的金色月亮，旁邊兩顆小星星"""
    im, d = acc_img()
    d.ellipse((18, 12, 26, 20), fill=SKY_S)
    d.ellipse((21, 11, 28, 18), fill=(0, 0, 0, 0))
    _tiny_star(d, 27, 20, (255, 240, 180, 255))
    _tiny_star(d, 16, 11, (255, 240, 180, 255))
    d.point((6, 17), fill=SKY_S)
    return im, (16, 16), "face", "彎月臉貼"


def acc_whale_scarf():
    """鯨尾圍巾：長春花藍的毛線圍巾，點著黃色小星星，垂下來的那一端做成兩片圓圓的鯨魚尾鰭"""
    im, d = acc_img()
    d.rounded_rectangle((4, 5, 28, 12), radius=3, fill=SKY_B, outline=SKY_BD)
    for x in (9, 16, 23):
        _tiny_star(d, x, 8)
    d.rectangle((19, 11, 24, 20), fill=SKY_B, outline=SKY_BD)
    d.ellipse((15, 19, 21, 24), fill=SKY_B, outline=SKY_BD)
    d.ellipse((22, 19, 28, 24), fill=(92, 116, 196, 255), outline=SKY_BD)
    return im, (16, 8), "neck", "鯨尾圍巾"


def acc_star_sand():
    """星砂瓶項鍊：一條細繩掛著一個小玻璃瓶，裡面裝著金黃色的星砂和一顆小星星，木頭瓶塞"""
    im, d = acc_img()
    d.line([(6, 4), (16, 12), (26, 4)], fill=(150, 120, 90, 255))
    d.rectangle((14, 11, 18, 13), fill=(196, 140, 86, 255), outline=(120, 80, 50, 255))
    d.rounded_rectangle((12, 13, 20, 24), radius=2, fill=(220, 236, 250, 170), outline=(120, 150, 190, 255))
    d.rectangle((13, 19, 19, 23), fill=(246, 206, 100, 255))
    _tiny_star(d, 16, 16)
    d.point((14, 15), fill=WHITE)
    return im, (16, 8), "neck", "星砂瓶項鍊"


def acc_comet_pin():
    """彗星胸針：一顆銀白色的小彗星，後面拖著一條藍紫色漸層的尾巴"""
    im, d = acc_img()
    for k, col in enumerate(((120, 110, 220, 255), (140, 160, 240, 255), (180, 210, 250, 255))):
        d.line([(6 + k * 3, 6 + k), (16, 14)], fill=col, width=2)
    d.ellipse((14, 11, 21, 18), fill=(250, 250, 255, 255), outline=(150, 160, 200, 255))
    d.point((16, 13), fill=SKY_S)
    return im, (16, 14), "neck", "彗星胸針"


def acc_telescope():
    """觀星小望遠鏡：深藍色的小望遠鏡，金色的銅環，鏡頭朝右上"""
    im, d = acc_img()
    d.polygon([(8, 26), (22, 10), (26, 14), (12, 30)], fill=SKY_N, outline=(30, 36, 80, 255))
    d.line([(13, 21), (17, 25)], fill=(230, 180, 80, 255), width=2)
    d.line([(19, 14), (23, 18)], fill=(230, 180, 80, 255), width=2)
    d.ellipse((21, 7, 29, 15), fill=(200, 220, 250, 255), outline=(30, 36, 80, 255))
    d.point((24, 10), fill=WHITE)
    return im, (11, 26), "hand", "觀星小望遠鏡"


def acc_star_lantern():
    """許願星星燈：一根小木棍上掛著一盞星星形狀的奶油色紙燈，裡面亮著暖黃的光"""
    im, d = acc_img()
    d.line([(10, 30), (18, 6)], fill=(130, 90, 60, 255), width=2)
    d.line([(18, 6), (22, 8), (22, 12)], fill=(120, 100, 80, 255))
    cx, cy = 22, 19
    d.polygon([(cx, cy - 7), (cx + 2, cy - 2), (cx + 7, cy - 2), (cx + 3, cy + 1), (cx + 5, cy + 7),
               (cx, cy + 3), (cx - 5, cy + 7), (cx - 3, cy + 1), (cx - 7, cy - 2), (cx - 2, cy - 2)],
              fill=(255, 240, 190, 255), outline=(200, 150, 60, 255))
    d.ellipse((cx - 2, cy - 1, cx + 2, cy + 3), fill=(255, 210, 90, 255))
    return im, (11, 27), "hand", "許願星星燈"


def acc_star_scroll():
    """星圖卷軸：一卷深藍色的星圖，攤開一半，上面畫著小星星和連線，兩頭是木頭捲軸"""
    im, d = acc_img()
    d.rectangle((8, 10, 24, 24), fill=SKY_N, outline=(30, 36, 80, 255))
    d.line([(11, 20), (15, 14), (19, 17), (22, 12)], fill=(160, 170, 230, 255))
    for x, y in ((11, 20), (15, 14), (19, 17), (22, 12)):
        d.point((x, y), fill=SKY_S)
    for x in (7, 25):
        d.rectangle((x - 1, 8, x + 1, 26), fill=(196, 140, 86, 255), outline=(120, 80, 50, 255))
    return im, (10, 22), "hand", "星圖卷軸"


NEW_ADDED = {k: "2026-12-22" for k in ("sprout_hat", "bandana", "headlamp", "star_clip", "monocle", "heart_glasses",
                                        "knit_scarf", "pearl_necklace", "tea_mug", "hiking_pole")}
NEW_ADDED.update({k: "2026-12-23" for k in ("riding_helmet", "carrot_clip", "bunny_ears", "wind_goggles", "star_patch",
                                          "saddle_bell", "travel_cape", "reins", "carrot_snack", "whistle_flag")})
NEW_ADDED.update({k: "2026-12-24" for k in ("cloud_hat", "wool_earmuffs", "raindrop_clip", "rainbow_glasses", "cloud_scarf",
                                          "moon_pendant", "hay_bundle", "story_book", "cotton_cloud", "knit_set",
                                          "photo_frame")})
NEW_ADDED.update({k: "2026-12-25" for k in ("sailor_cap", "starfish_clip", "paper_boat_hat", "dive_mask", "anchor_pendant",
                                          "shell_necklace", "life_ring", "spyglass", "ship_wheel", "message_bottle")})
NEW_ADDED.update({k: "2026-12-26" for k in ("turtle_cap", "eggshell_hat", "clover_clip", "daisy_clip", "sleep_mask",
                                          "leaf_glasses", "pebble_necklace", "moss_scarf", "dandelion", "garden_trowel",
                                          "traveler_star", "laurel_wreath", "golden_compass")})
NEW_ADDED.update({k: "2026-12-27" for k in ("crane_clip", "origami_crown", "plane_clip", "reading_glasses", "paper_star_necklace",
                                          "washi_scarf", "paper_fan", "pinwheel", "quill_pen", "little_pencil")})
NEW_ADDED.update({k: "2026-12-28" for k in ("frog_clip", "lotus_hat", "dragonfly_clip", "goose_feather", "bubble_glasses",
                                          "wave_scarf", "lotus_seed_necklace", "cattail", "pond_net", "goose_toy")})
NEW_ADDED.update({k: "2026-12-29" for k in ("conductor_cap", "ticket_clip", "chimney_hat", "headlight_glasses", "soot_mustache",
                                          "pocket_watch", "rail_scarf", "signal_lamp", "ticket_punch", "toy_train")})
NEW_ADDED.update({k: "2026-12-30" for k in ("jelly_cap", "glow_antenna", "moon_jelly_clip", "glow_blush", "dive_goggles",
                                          "jelly_pendant", "tentacle_scarf", "glow_bead_choker", "bubble_lantern", "plush_jelly",
                                          "four_shell_necklace")})
NEW_ADDED.update({k: "2026-12-31" for k in ("party_cone", "confetti_clip", "mandarin_clip", "star_party_glasses", "glitter_dots",
                                          "streamer_scarf", "red_bell_cord", "party_popper", "sparkler", "countdown_clock",
                                          "new_year_hat", "letter_paper", "old_spot_pin")})
NEW_ADDED.update({k: "2027-01-01" for k in ("alpaca_beanie", "tent_clip", "camp_flag_clip", "camp_specs", "cocoa_mustache",
                                          "tassel_scarf", "wood_beads", "marshmallow_stick", "thermos_cup", "camp_kettle")})
NEW_ADDED.update({k: "2027-01-02" for k in ("whale_clip", "meteor_band", "star_specs", "moon_sticker", "whale_scarf",
                                          "star_sand", "comet_pin", "telescope", "star_lantern", "star_scroll")})

EVENT_ONLY = {"santa_hat", "red_envelope", "photo_frame", "four_shell_necklace",   # v1.55 貝殼收藏冊集齊送
              "new_year_hat", "letter_paper", "old_spot_pin",      # v1.56 新年第一天、回信滿 10 封、常客徽章滿 5 枚
              "traveler_star", "laurel_wreath", "golden_compass"}   # v1.51：冒險者等級 Lv.5／10／15 的獎勵     # photo_frame：明信片集滿 5 種風景才送

SHOP_ONLY = {"acorn_hat", "compass_necklace", "map_scroll"}

CRAFTED = {"rain_torch", "lamp_goggles", "sunflower_hat", "bell_horn", "fish_balloon", "flower_straw_hat"}

ACCESSORIES = {
    "knit_beanie": acc_knit_beanie, "straw_hat": acc_straw_hat, "party_hat": acc_party_hat,
    "flower_crown": acc_flower_crown, "little_crown": acc_little_crown,
    "round_glasses": acc_round_glasses, "sunglasses": acc_sunglasses,
    "star_necklace": acc_star_necklace, "bow_tie": acc_bow_tie, "bell": acc_bell,
    "balloon": acc_balloon, "bubble_tea": acc_bubble_tea, "ice_cream": acc_ice_cream,
    "fish_plush": acc_fish_plush, "toothbrush": acc_toothbrush, "lollipop": acc_lollipop,
    "sunflower": acc_sunflower,
    "explorer_hat": acc_explorer_hat, "goggles": acc_goggles, "horn": acc_horn,
    "torch": acc_torch, "taro_leaf": acc_taro_leaf, "lantern": acc_lantern,
    # 合成台
    "rain_torch": acc_rain_torch, "lamp_goggles": acc_lamp_goggles, "sunflower_hat": acc_sunflower_hat,
    "bell_horn": acc_bell_horn, "fish_balloon": acc_fish_balloon, "flower_straw_hat": acc_flower_straw_hat,
    # 晶石商店限定
    "acorn_hat": acc_acorn_hat, "compass_necklace": acc_compass_necklace, "map_scroll": acc_map_scroll,
    # 節日限定
    "santa_hat": acc_santa_hat, "red_envelope": acc_red_envelope,
    # v1.30
    "sprout_hat": acc_sprout_hat, "bandana": acc_bandana, "headlamp": acc_headlamp, "star_clip": acc_star_clip,
    "monocle": acc_monocle, "heart_glasses": acc_heart_glasses, "knit_scarf": acc_knit_scarf,
    "pearl_necklace": acc_pearl_necklace, "tea_mug": acc_tea_mug, "hiking_pole": acc_hiking_pole,
    # v1.40
    "riding_helmet": acc_riding_helmet, "carrot_clip": acc_carrot_clip, "bunny_ears": acc_bunny_ears,
    "wind_goggles": acc_wind_goggles, "star_patch": acc_star_patch, "saddle_bell": acc_saddle_bell,
    "travel_cape": acc_travel_cape, "reins": acc_reins, "carrot_snack": acc_carrot_snack, "whistle_flag": acc_whistle_flag,
    # v1.47
    "cloud_hat": acc_cloud_hat, "wool_earmuffs": acc_wool_earmuffs, "raindrop_clip": acc_raindrop_clip,
    "rainbow_glasses": acc_rainbow_glasses, "cloud_scarf": acc_cloud_scarf, "moon_pendant": acc_moon_pendant,
    "hay_bundle": acc_hay_bundle, "story_book": acc_story_book, "cotton_cloud": acc_cotton_cloud, "knit_set": acc_knit_set,
    "photo_frame": acc_photo_frame,
    # v1.50 航海小物
    "sailor_cap": acc_sailor_cap, "starfish_clip": acc_starfish_clip, "paper_boat_hat": acc_paper_boat_hat,
    "dive_mask": acc_dive_mask, "anchor_pendant": acc_anchor_pendant, "shell_necklace": acc_shell_necklace,
    "life_ring": acc_life_ring, "spyglass": acc_spyglass, "ship_wheel": acc_ship_wheel, "message_bottle": acc_message_bottle,
    # v1.51 慢慢來的森林小物＋冒險者等級獎勵
    "turtle_cap": acc_turtle_cap, "eggshell_hat": acc_eggshell_hat, "clover_clip": acc_clover_clip, "daisy_clip": acc_daisy_clip,
    "sleep_mask": acc_sleep_mask, "leaf_glasses": acc_leaf_glasses, "pebble_necklace": acc_pebble_necklace,
    "moss_scarf": acc_moss_scarf, "dandelion": acc_dandelion, "garden_trowel": acc_garden_trowel,
    "traveler_star": acc_traveler_star, "laurel_wreath": acc_laurel_wreath, "golden_compass": acc_golden_compass,
    # v1.52 紙和文具小物
    "crane_clip": acc_crane_clip, "origami_crown": acc_origami_crown, "plane_clip": acc_plane_clip,
    "reading_glasses": acc_reading_glasses, "paper_star_necklace": acc_paper_star_necklace, "washi_scarf": acc_washi_scarf,
    "paper_fan": acc_paper_fan, "pinwheel": acc_pinwheel, "quill_pen": acc_quill_pen, "little_pencil": acc_little_pencil,
    # v1.53 池塘邊小物
    "frog_clip": acc_frog_clip, "lotus_hat": acc_lotus_hat, "dragonfly_clip": acc_dragonfly_clip,
    "goose_feather": acc_goose_feather, "bubble_glasses": acc_bubble_glasses, "wave_scarf": acc_wave_scarf,
    "lotus_seed_necklace": acc_lotus_seed_necklace, "cattail": acc_cattail, "pond_net": acc_pond_net, "goose_toy": acc_goose_toy,
    # v1.54 鐵道小物
    "conductor_cap": acc_conductor_cap, "ticket_clip": acc_ticket_clip, "chimney_hat": acc_chimney_hat,
    "headlight_glasses": acc_headlight_glasses, "soot_mustache": acc_soot_mustache, "pocket_watch": acc_pocket_watch,
    "rail_scarf": acc_rail_scarf, "signal_lamp": acc_signal_lamp, "ticket_punch": acc_ticket_punch, "toy_train": acc_toy_train,
    # v1.55 夜海發光小物
    "jelly_cap": acc_jelly_cap, "glow_antenna": acc_glow_antenna, "moon_jelly_clip": acc_moon_jelly_clip,
    "glow_blush": acc_glow_blush, "dive_goggles": acc_dive_goggles, "jelly_pendant": acc_jelly_pendant,
    "tentacle_scarf": acc_tentacle_scarf, "glow_bead_choker": acc_glow_bead_choker, "bubble_lantern": acc_bubble_lantern,
    "plush_jelly": acc_plush_jelly, "four_shell_necklace": acc_four_shell_necklace,
    # v1.56 跨年派對小物
    "party_cone": acc_party_cone, "confetti_clip": acc_confetti_clip, "mandarin_clip": acc_mandarin_clip,
    "star_party_glasses": acc_star_party_glasses, "glitter_dots": acc_glitter_dots, "streamer_scarf": acc_streamer_scarf,
    "red_bell_cord": acc_red_bell_cord, "party_popper": acc_party_popper, "sparkler": acc_sparkler,
    "countdown_clock": acc_countdown_clock, "new_year_hat": acc_new_year_hat, "letter_paper": acc_letter_paper,
    "old_spot_pin": acc_old_spot_pin,
    # v1.57 草原露營小物
    "alpaca_beanie": acc_alpaca_beanie, "tent_clip": acc_tent_clip, "camp_flag_clip": acc_camp_flag_clip,
    "camp_specs": acc_camp_specs, "cocoa_mustache": acc_cocoa_mustache, "tassel_scarf": acc_tassel_scarf,
    "wood_beads": acc_wood_beads, "marshmallow_stick": acc_marshmallow_stick, "thermos_cup": acc_thermos_cup,
    "camp_kettle": acc_camp_kettle,
    # v1.58 星空鯨魚小物
    "whale_clip": acc_whale_clip, "meteor_band": acc_meteor_band, "star_specs": acc_star_specs,
    "moon_sticker": acc_moon_sticker, "whale_scarf": acc_whale_scarf, "star_sand": acc_star_sand,
    "comet_pin": acc_comet_pin, "telescope": acc_telescope, "star_lantern": acc_star_lantern,
    "star_scroll": acc_star_scroll,
}


def make_accessories(folder):
    """Draw every accessory and write catalog.json (the backpack reads this)."""
    os.makedirs(folder, exist_ok=True)
    old = {}
    cat_file = f"{folder}/catalog.json"
    if os.path.exists(cat_file):
        old = {x["id"]: x for x in json.load(open(cat_file, encoding="utf-8"))}
    catalog = []
    for aid, fn in ACCESSORIES.items():
        img, pivot, slot, name = fn()
        add_outline(img, ACC_OUT).save(f"{folder}/{aid}.png")
        added = old.get(aid, {}).get("added", NEW_ADDED.get(aid, "2026-12-21"))
        entry = {"id": aid, "name": name, "slot": slot, "pivot": list(pivot), "added": added}
        if aid in CRAFTED:
            entry["craft"] = True                                      # 只能在合成台做出來（不會出現在禮物和商店）
        if aid in SHOP_ONLY:
            entry["shop"] = True                                       # 只能在晶石商店買（不會從禮物盒掉出來）
        if aid in EVENT_ONLY:
            entry["event"] = True                                      # 節日送的（不會從禮物盒掉出來、商店也不賣）
        catalog.append(entry)
    with open(cat_file, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=1)


def make_chest(folder):
    """Original pixel-art treasure chest (32x32): closed / open."""
    os.makedirs(folder, exist_ok=True)
    WOOD, WOODD, WOODL = (156, 96, 52, 255), (110, 64, 34, 255), (190, 128, 74, 255)
    GOLD, GOLDD, GOLDL = (246, 196, 62, 255), (196, 140, 30, 255), (255, 236, 150, 255)
    COIN = (255, 214, 80, 255)
    for kind in ("closed", "open"):
        c = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        # base box
        d.rectangle((4, 16, 27, 29), fill=WOOD)
        for y in (20, 24):
            d.line([(5, y), (26, y)], fill=WOODD)
        d.line([(5, 17), (26, 17)], fill=WOODL)
        d.rectangle((4, 16, 6, 29), fill=GOLD)
        d.rectangle((25, 16, 27, 29), fill=GOLD)
        if kind == "closed":
            d.rounded_rectangle((4, 7, 27, 16), radius=4, fill=WOOD)
            d.line([(7, 9), (24, 9)], fill=WOODL)
            d.line([(5, 13), (26, 13)], fill=WOODD)
            d.rectangle((4, 8, 6, 16), fill=GOLD)
            d.rectangle((25, 8, 27, 16), fill=GOLD)
            d.line([(4, 16), (27, 16)], fill=GOLDD)
            d.rectangle((14, 13, 17, 19), fill=GOLD)           # lock
            d.point((15, 16), fill=WOODD)
            d.point((14, 13), fill=GOLDL)
        else:
            # lid tilted back
            d.polygon([(5, 3), (26, 3), (27, 9), (4, 9)], fill=WOODD)
            d.line([(6, 4), (25, 4)], fill=WOOD)
            d.rectangle((4, 3, 6, 9), fill=GOLD)
            d.rectangle((25, 3, 27, 9), fill=GOLD)
            # glowing inside with coins
            d.rectangle((7, 10, 24, 16), fill=(255, 244, 190, 255))
            for x, y in ((9, 13), (13, 12), (17, 13), (21, 12), (11, 15), (19, 15), (15, 14)):
                d.ellipse((x - 2, y - 1, x + 1, y + 2), fill=COIN, outline=GOLDD)
            d.rectangle((14, 16, 17, 19), fill=GOLD)
            for x, y in ((8, 1), (16, 0), (23, 1), (12, 2)):
                d.point((x, y), fill=GOLDL)
        d.point([(5, 28), (26, 28), (5, 18), (26, 18)], fill=GOLDL)
        # outline
        src = c.load(); res = c.copy(); rp = res.load()
        for y in range(32):
            for x in range(32):
                if src[x, y][3] == 0:
                    for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        xx, yy = x + ddx, y + ddy
                        if 0 <= xx < 32 and 0 <= yy < 32 and src[xx, yy][3] > 0:
                            rp[x, y] = (70, 40, 26, 255)
                            break
        res.save(f"{folder}/chest_{kind}.png")


def make_egg(folder):
    """Original pixel-art egg for the hatching transition (64x64)."""
    os.makedirs(folder, exist_ok=True)
    SHELL, SHELLD, SHELLL = (252, 246, 230, 255), (226, 214, 190, 255), (255, 255, 248, 255)
    SPOT1, SPOT2 = (250, 176, 120, 255), (130, 206, 196, 255)
    EOUT = (96, 72, 60, 255)
    box = (17, 22, 47, 61)
    zig = [(17, 41)] + [(x, 38 if k % 2 == 0 else 44) for k, x in enumerate(range(20, 46, 4))] + [(47, 41)]

    def outline(img, color=EOUT):
        src = img.load(); res = img.copy(); rp = res.load()
        for y in range(N):
            for x in range(N):
                if src[x, y][3] == 0:
                    for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        xx, yy = x + ddx, y + ddy
                        if 0 <= xx < N and 0 <= yy < N and src[xx, yy][3] > 0:
                            rp[x, y] = color
                            break
        return res

    def egg(crack=0):
        e = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(e)
        d.ellipse(box, fill=SHELL)
        d.chord(box, 20, 160, fill=SHELLD)
        d.ellipse((18, 24, 46, 59), fill=SHELL)
        d.ellipse((22, 27, 29, 36), fill=SHELLL)                  # shine
        for (x, y, r), c in (((36, 30, 3), SPOT1), ((25, 46, 3), SPOT2), ((39, 50, 2), SPOT1),
                             ((30, 38, 2), SPOT2), ((41, 40, 2), SPOT2), ((28, 55, 2), SPOT1)):
            d.ellipse((x - r, y - r, x + r, y + r), fill=c)
        if crack >= 1:
            d.line(zig[2:6], fill=EOUT)
        if crack >= 2:
            d.line(zig, fill=EOUT)
            d.line([(30, 41), (29, 34)], fill=EOUT)
            d.line([(38, 38), (40, 33)], fill=EOUT)
        return outline(e)

    whole = egg()
    whole.save(f"{folder}/egg_0.png")
    for name, ang in (("egg_1", 12), ("egg_2", -12)):
        whole.rotate(ang, resample=Image.NEAREST, center=(32, 60)).save(f"{folder}/{name}.png")
    egg(1).save(f"{folder}/egg_crack_0.png")
    egg(2).save(f"{folder}/egg_crack_1.png")
    # split into bottom (stays) and top (flies away) along the zigzag
    plain = egg()
    m = Image.new("L", (N, N), 0)
    ImageDraw.Draw(m).polygon(zig + [(N, 41), (N, N), (0, N), (0, 41)], fill=255)
    bottom = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    bottom.paste(plain, (0, 0), m)
    top = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    top.paste(plain, (0, 0), Image.eval(m, lambda v: 255 - v))
    outline(bottom).save(f"{folder}/egg_bottom.png")
    outline(top).save(f"{folder}/egg_top.png")


# ======================= 冒險道具（全部原創像素圖）=======================
INK = (60, 44, 36, 255)


def _canvas(w=24, h=24):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def ing_mushroom():
    im, d = _canvas()
    d.rectangle((9, 12, 14, 20), fill=(240, 228, 200, 255))
    d.chord((3, 3, 21, 21), 180, 360, fill=(166, 110, 70, 255))
    for x, y in ((8, 7), (14, 6), (17, 10)):
        d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(236, 210, 170, 255))
    d.line([(4, 12), (20, 12)], fill=(130, 82, 52, 255))
    return im


def ing_berry():
    im, d = _canvas()
    for x, y in ((8, 14), (15, 14), (11, 9)):
        d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(208, 50, 62, 255))
        d.point((x - 2, y - 2), fill=(255, 190, 190, 255))
    d.polygon([(11, 5), (16, 1), (19, 4), (14, 6)], fill=(96, 160, 80, 255))
    return im


def ing_herb():
    im, d = _canvas()
    d.line([(12, 22), (12, 6)], fill=(90, 140, 70, 255), width=2)
    for (x0, y0, x1, y1) in ((3, 6, 12, 12), (12, 2, 21, 8), (4, 13, 12, 19), (12, 10, 20, 16)):
        d.ellipse((x0, y0, x1, y1), fill=(116, 178, 92, 255))
        d.line([((x0 + x1) // 2 - 2, (y0 + y1) // 2), ((x0 + x1) // 2 + 2, (y0 + y1) // 2)], fill=(160, 210, 130, 255))
    return im


def ing_fish():
    im, d = _canvas()
    d.ellipse((2, 7, 17, 17), fill=(126, 164, 192, 255))
    d.polygon([(16, 12), (22, 6), (22, 18)], fill=(100, 138, 168, 255))
    d.line([(5, 14), (14, 14)], fill=(200, 220, 232, 255))
    d.point((6, 10), fill=INK)
    d.line([(10, 8), (11, 16)], fill=(104, 140, 168, 255))
    return im


def ing_honey():
    im, d = _canvas()
    d.rounded_rectangle((5, 8, 19, 21), radius=4, fill=(236, 170, 50, 255))
    d.rectangle((6, 4, 18, 8), fill=(214, 196, 150, 255))               # 布蓋子
    d.line([(6, 8), (18, 8)], fill=(150, 100, 50, 255))
    d.line([(8, 11), (8, 17)], fill=(255, 220, 130, 255))
    d.polygon([(13, 8), (15, 8), (14, 12)], fill=(236, 170, 50, 255))   # 蜂蜜滴下來
    return im


def ing_potato():
    im, d = _canvas()
    d.ellipse((2, 7, 22, 18), fill=(160, 64, 84, 255))                  # 紅皮地瓜
    d.ellipse((15, 8, 22, 17), fill=(250, 200, 90, 255))                # 切口是黃色的
    d.line([(1, 12), (3, 12)], fill=(120, 50, 60, 255))
    d.point([(7, 10), (10, 14), (12, 9)], fill=(120, 46, 64, 255))
    return im


def ing_cricket():
    im, d = _canvas()
    d.ellipse((6, 10, 18, 16), fill=(96, 70, 44, 255))
    d.ellipse((3, 10, 9, 15), fill=(80, 56, 36, 255))
    d.line([(4, 11), (1, 3)], fill=(80, 56, 36, 255))                   # 觸角
    d.line([(5, 11), (5, 2)], fill=(80, 56, 36, 255))
    d.line([(14, 15), (20, 20), (22, 15)], fill=(80, 56, 36, 255))      # 大後腿
    d.line([(9, 15), (8, 20)], fill=(80, 56, 36, 255))
    d.point((5, 12), fill=(250, 240, 200, 255))
    return im


def ing_mango():
    im, d = _canvas()
    d.ellipse((3, 6, 20, 21), fill=(246, 176, 52, 255))                 # 黃澄澄的芒果
    d.ellipse((5, 7, 13, 14), fill=(250, 206, 90, 255))
    d.chord((3, 6, 20, 21), 300, 60, fill=(226, 104, 60, 255))          # 一邊紅紅的
    d.line([(11, 6), (13, 2)], fill=(110, 80, 46, 255))
    d.polygon([(13, 3), (19, 1), (17, 5)], fill=(96, 160, 80, 255))
    d.point((7, 9), fill=(255, 236, 170, 255))
    return im


def ing_pineapple():
    im, d = _canvas()
    d.ellipse((5, 9, 18, 22), fill=(236, 186, 60, 255))
    for y in range(11, 21, 3):                                          # 鳳梨格紋
        d.line([(6, y), (17, y + 2)], fill=(196, 140, 40, 255))
        d.line([(6, y + 2), (17, y)], fill=(196, 140, 40, 255))
    d.polygon([(11, 9), (8, 1), (11, 4), (12, 0), (13, 4), (16, 1), (13, 9)], fill=(86, 150, 72, 255))
    d.point((8, 12), fill=(255, 226, 140, 255))
    return im


def ing_pearl():
    im, d = _canvas()
    d.chord((3, 8, 20, 22), 0, 180, fill=(220, 210, 190, 255))          # 小碗裝一碗珍珠
    for x, y in ((7, 13), (11, 12), (15, 13), (9, 10), (13, 10)):
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(74, 46, 34, 255))
        d.point((x - 1, y - 1), fill=(170, 130, 100, 255))
    d.line([(5, 18), (18, 18)], fill=(240, 232, 216, 255))
    return im


def ing_lotus_seed():
    """v1.58 蓮子：一顆翠綠色的小蓮蓬（上面一個一個小洞），旁邊滾出兩顆奶油色的蓮子"""
    im, d = _canvas()
    d.line([(12, 22), (10, 14)], fill=(80, 140, 70, 255), width=2)
    d.chord((3, 2, 21, 18), 180, 360, fill=(120, 180, 100, 255), outline=(60, 110, 60, 255))
    d.rectangle((4, 9, 20, 11), fill=(100, 160, 86, 255))
    for x, y in ((8, 7), (12, 5), (16, 7), (10, 9), (14, 9)):
        d.point((x, y), fill=(60, 96, 56, 255))
    for x in (16, 20):
        d.ellipse((x - 2, 17, x + 2, 21), fill=(246, 236, 206, 255), outline=(190, 170, 120, 255))
    return im


INGREDIENT_ART = {"mushroom": ing_mushroom, "berry": ing_berry, "herb": ing_herb, "fish": ing_fish,
                  "honey": ing_honey, "potato": ing_potato, "cricket": ing_cricket,
                  "mango": ing_mango, "pineapple": ing_pineapple, "pearl": ing_pearl, "lotus_seed": ing_lotus_seed}

# 料理圖示：(盛裝方式, 食物顏色們, 有沒有冒煙)
DISH_ART = {
    "skewer":        ("stick", [(166, 110, 70), (166, 110, 70), (166, 110, 70)], True),
    "roast_fish":    ("plate", [(196, 150, 100)], True),
    "herb_fish":     ("plate", [(196, 150, 100), (116, 178, 92)], True),
    "soup":          ("bowl",  [(170, 120, 74), (116, 178, 92)], True),
    "honey_potato":  ("plate", [(244, 170, 60), (250, 200, 90)], True),
    "roast_potato":  ("plate", [(160, 64, 84), (250, 200, 90)], True),
    "berry_honey":   ("bowl",  [(208, 50, 62), (236, 170, 50)], False),
    "roast_berry":   ("stick", [(208, 50, 62), (208, 50, 62), (208, 50, 62)], True),
    "honey_candy":   ("plate", [(244, 190, 70), (255, 220, 120)], False),
    "herb_tea":      ("cup",   [(150, 190, 110)], True),
    "roast_cricket": ("stick", [(96, 70, 44), (96, 70, 44)], True),
    "big_pot":       ("bowl",  [(208, 50, 62), (116, 178, 92), (244, 170, 60), (166, 110, 70)], True),
    "mixed":         ("plate", [(208, 120, 80), (116, 178, 92), (240, 210, 150)], True),
    "dubious":       ("plate", [(70, 52, 80)], False),
    # 冒險第五彈：台灣水果和珍珠、不同顏色的失敗料理
    "mango_slice":     ("plate", [(246, 176, 52), (250, 206, 90)], False),
    "roast_pineapple": ("stick", [(236, 186, 60), (246, 210, 90), (236, 186, 60)], True),
    "brown_pearl":     ("bowl",  [(120, 74, 44), (74, 46, 34), (74, 46, 34), (74, 46, 34)], False),
    "pineapple_cake":  ("cake",  [(214, 150, 70), (246, 200, 90)], False),
    "mango_ice":       ("ice",   [(248, 244, 236), (246, 176, 52)], False),
    "pearl_tea":       ("tea",   [(196, 150, 104), (74, 46, 34)], False),
    "fruit_plate":     ("plate", [(246, 176, 52), (236, 186, 60), (208, 50, 62)], False),
    "dubious_green":   ("plate", [(80, 130, 70)], False),
    "dubious_purple":  ("plate", [(120, 60, 140)], False),
    "dubious_gold":    ("plate", [(170, 136, 40)], False),
    "lotus_soup":      ("bowl",  [(244, 236, 206), (120, 180, 100)], True),      # v1.58 蓮子湯
}
FAIL_SMOKE = {(70, 52, 80): (140, 110, 160, 200), (80, 130, 70): (150, 200, 130, 200),
              (120, 60, 140): (200, 150, 220, 200), (170, 136, 40): (230, 210, 130, 200)}


def dish_icon(kind, foods, steam):
    im, d = _canvas()
    foods = [f + (255,) for f in foods]
    if kind == "plate":
        d.ellipse((1, 14, 22, 22), fill=(246, 242, 232, 255))
        d.ellipse((4, 15, 19, 20), fill=(226, 220, 206, 255))
        for k, c in enumerate(foods):
            x = 6 + k * 4
            d.ellipse((x - 1, 9 + (k % 2) * 2, x + 8 - len(foods) * 2, 18), fill=c)
    elif kind == "bowl":
        d.chord((2, 4, 21, 22), 0, 180, fill=(196, 120, 76, 255))
        d.ellipse((2, 9, 21, 15), fill=foods[0])
        for k, c in enumerate(foods[1:]):
            d.ellipse((6 + k * 4, 10, 9 + k * 4, 13), fill=c)
        d.line([(5, 17), (18, 17)], fill=(220, 150, 100, 255))
    elif kind == "cup":
        d.rounded_rectangle((5, 9, 17, 21), radius=3, fill=(246, 242, 232, 255))
        d.ellipse((6, 9, 16, 12), fill=foods[0])
        d.arc((14, 11, 21, 18), 270, 90, fill=(246, 242, 232, 255), width=2)
    elif kind == "cake":                                               # 方方的酥餅
        d.ellipse((1, 15, 22, 22), fill=(246, 242, 232, 255))
        for x0 in (4, 12):
            d.rectangle((x0, 9, x0 + 7, 17), fill=foods[0])
            d.rectangle((x0 + 1, 10, x0 + 6, 11), fill=foods[1])
            d.point((x0 + 3, 14), fill=(246, 200, 90, 255))
    elif kind == "ice":                                                # 一座小冰山，上面放水果丁
        d.chord((3, 14, 20, 23), 0, 180, fill=(140, 180, 210, 255))
        d.chord((4, 3, 19, 25), 180, 360, fill=foods[0])
        for x, y in ((8, 8), (13, 7), (11, 11), (15, 11), (7, 12)):
            d.rectangle((x - 1, y - 1, x + 1, y + 1), fill=foods[1])
    elif kind == "tea":                                                # 高高的杯子、吸管、杯底的珍珠
        d.rectangle((6, 6, 16, 22), fill=(236, 240, 244, 255))
        d.rectangle((7, 8, 15, 21), fill=foods[0])
        for x in (8, 11, 14):
            d.ellipse((x - 1, 18, x + 1, 20), fill=foods[1])
        d.line([(12, 1), (13, 8)], fill=(226, 104, 90, 255), width=2)
    else:                                                              # 串燒
        d.line([(3, 21), (20, 4)], fill=(196, 160, 110, 255), width=2)
        for k, c in enumerate(foods):
            x, y = 7 + k * 4, 17 - k * 4
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=c)
    if kind == "plate" and foods[0][:3] in FAIL_SMOKE:                 # 失敗的料理：冒出怪顏色的煙
        for x, y in ((8, 6), (13, 3), (16, 7)):
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=FAIL_SMOKE[foods[0][:3]])
    elif steam:
        for x in (8, 13):
            d.line([(x, 7), (x + 1, 5), (x, 3), (x + 1, 1)], fill=(255, 255, 255, 200))
    return im


def make_adventure_items(folder):
    os.makedirs(folder, exist_ok=True)
    for k, fn in INGREDIENT_ART.items():
        add_outline(fn(), INK).save(f"{folder}/ing_{k}.png")
    for k, (kind, foods, steam) in DISH_ART.items():
        add_outline(dish_icon(kind, foods, steam), INK).save(f"{folder}/dish_{k}.png")
    # 營火：石頭圍一圈、交叉的木柴、跳動的火焰（4 格）
    for f in range(4):
        im, d = _canvas(32, 32)
        for x in (5, 11, 17, 23):
            d.ellipse((x - 1, 25, x + 6, 30), fill=(150, 146, 140, 255))
        d.line([(7, 27), (24, 20)], fill=(120, 80, 46, 255), width=3)
        d.line([(7, 20), (24, 27)], fill=(104, 68, 40, 255), width=3)
        sway = [0, 1, 0, -1][f]
        tip = [3, 1, 4, 2][f]
        d.polygon([(9, 24), (11, 15), (14 + sway, 8), (16 + sway, tip), (19, 10), (22, 16), (23, 24)], fill=(240, 120, 40, 255))
        d.polygon([(12, 24), (14, 17), (16 + sway, tip + 7), (19, 17), (20, 24)], fill=(255, 200, 80, 255))
        d.polygon([(14, 24), (16 + sway, tip + 13), (18, 24)], fill=(255, 246, 200, 255))
        for x, y in (((8, 6), (24, 9)), ((10, 9), (21, 4)), ((25, 6), (7, 3)), ((22, 2), (11, 7)))[f]:
            d.point((x, y), fill=(255, 200, 90, 255))
        add_outline(im, INK).save(f"{folder}/campfire_{f}.png")
    # 料理鍋：鐵鍋放在石頭上，下面有火（2 格）
    for f in range(2):
        im, d = _canvas(32, 32)
        d.polygon([(10, 30), (16, 25 - f), (22, 30)], fill=(240, 120, 40, 255))
        d.chord((4, 6, 28, 30), 0, 180, fill=(58, 56, 64, 255))
        d.rectangle((3, 16, 29, 18), fill=(80, 78, 88, 255))
        d.ellipse((6, 13, 26, 19), fill=(214, 180, 120, 255))
        for x, y in (((10, 15), (18, 16)), ((14, 14), (21, 15)))[f]:
            d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(250, 226, 170, 255))
        d.line([(8, 22), (12, 24)], fill=(100, 98, 110, 255))
        add_outline(im, INK).save(f"{folder}/cookpot_{f}.png")
    # 迷路的光芽：小小的兩片葉子、頂端一顆會發光的芽（2 格）
    for f in range(2):
        im, d = _canvas(16, 16)
        if f:
            d.ellipse((3, 0, 13, 9), fill=(255, 246, 170, 110))
        d.line([(8, 15), (8, 7)], fill=(110, 160, 80, 255))
        d.ellipse((2, 8, 8, 12), fill=(126, 190, 96, 255))
        d.ellipse((8, 7, 14, 11), fill=(126, 190, 96, 255))
        d.ellipse((6, 2, 10, 7), fill=(255, 236, 120, 255) if f else (240, 214, 100, 255))
        d.point((7, 3), fill=WHITE)
        add_outline(im, (70, 90, 50, 255)).save(f"{folder}/sprout_{f}.png")
    # 試煉徽章：一塊圓角石板，上面一圈發光的螺旋紋（原創，不是任何遊戲的眼睛紋章）
    im, d = _canvas()
    d.rounded_rectangle((3, 2, 20, 21), radius=5, fill=(120, 132, 138, 255))
    d.rounded_rectangle((5, 4, 18, 19), radius=4, fill=(96, 108, 116, 255))
    import math as _m
    pts = [(11.5 + (0.6 * a) * _m.cos(a), 11.5 + (0.6 * a) * _m.sin(a)) for a in [k * 0.35 for k in range(1, 30)]]
    d.line(pts, fill=(110, 230, 210, 255), width=1)
    d.point((11, 11), fill=(220, 255, 250, 255))
    add_outline(im, INK).save(f"{folder}/badge.png")


def make_adventure3_items(folder):
    """冒險第三彈：小鑰匙、每週大寶箱、釣魚池塘、圖鑑、地圖、合成台（全部原創）"""
    os.makedirs(folder, exist_ok=True)
    BRZ, BRZD, BRZL = (214, 160, 70, 255), (150, 100, 40, 255), (255, 228, 150, 255)
    # 小鑰匙：圓圈把手＋兩個齒
    im, d = _canvas()
    d.ellipse((2, 3, 11, 12), fill=BRZ)
    d.ellipse((5, 6, 8, 9), fill=(0, 0, 0, 0))
    d.rectangle((10, 6, 21, 9), fill=BRZ)
    d.rectangle((16, 9, 17, 13), fill=BRZ)
    d.rectangle((19, 9, 21, 12), fill=BRZ)
    d.line([(11, 7), (20, 7)], fill=BRZL)
    d.point((4, 5), fill=BRZL)
    d.line([(10, 9), (21, 9)], fill=BRZD)
    add_outline(im, INK).save(f"{folder}/key.png")
    # 每週大寶箱：深紅木頭＋鐵條＋圓形古銅大鎖（32x32）
    WOOD, WOODD, WOODL = (132, 52, 48, 255), (90, 32, 32, 255), (172, 80, 70, 255)
    IRON, IRONL = (110, 114, 124, 255), (170, 176, 186, 255)
    for kind in ("closed", "open"):
        im, d = _canvas(32, 32)
        d.rectangle((2, 15, 29, 30), fill=WOOD)
        for y in (20, 25):
            d.line([(3, y), (28, y)], fill=WOODD)
        d.line([(3, 16), (28, 16)], fill=WOODL)
        for x in (2, 9, 22, 28):
            d.rectangle((x, 15, x + 1, 30), fill=IRON)
            d.point((x, 17), fill=IRONL)
        if kind == "closed":
            d.rounded_rectangle((2, 5, 29, 15), radius=5, fill=WOOD)
            d.line([(5, 7), (26, 7)], fill=WOODL)
            for x in (2, 9, 22, 28):
                d.rectangle((x, 6, x + 1, 15), fill=IRON)
            d.ellipse((12, 11, 19, 18), fill=BRZ)                     # 圓形大鎖
            d.rectangle((15, 14, 16, 16), fill=INK)
            d.point((13, 12), fill=BRZL)
        else:
            d.polygon([(3, 1), (28, 1), (29, 8), (2, 8)], fill=WOODD)
            for x in (3, 9, 22, 27):
                d.rectangle((x, 1, x + 1, 8), fill=IRON)
            d.rectangle((5, 9, 26, 15), fill=(255, 244, 196, 255))
            for x, y in ((8, 12), (12, 11), (16, 12), (20, 11), (24, 12), (10, 14), (18, 14), (14, 13), (22, 14)):
                d.ellipse((x - 2, y - 1, x + 1, y + 2), fill=(255, 214, 80, 255), outline=(196, 140, 30, 255))
            d.ellipse((12, 14, 19, 21), fill=BRZ)
            for x, y in ((6, 0), (16, 0), (25, 0)):
                d.point((x, y), fill=BRZL)
        add_outline(im, (60, 26, 24, 255)).save(f"{folder}/bigchest_{kind}.png")
    # 釣魚池塘：石頭圍一圈、藍色水面、蘆葦（48x20，兩格水波）
    for f in range(2):
        im, d = _canvas(48, 20)
        d.ellipse((1, 4, 46, 19), fill=(150, 146, 140, 255))
        d.ellipse((4, 6, 43, 17), fill=(84, 150, 196, 255))
        d.ellipse((8, 8, 39, 15), fill=(104, 170, 214, 255))
        for x, y in (((12, 10), (28, 13)), ((16, 12), (32, 10)))[f]:
            d.line([(x, y), (x + 5, y)], fill=(200, 232, 250, 255))
        for x in (3, 12, 24, 36, 44):
            d.point((x, 17 if 6 < x < 40 else 12), fill=(120, 116, 110, 255))
        d.line([(42, 9), (41, 1)], fill=(110, 150, 70, 255), width=1)      # 蘆葦
        d.line([(44, 10), (45, 3)], fill=(110, 150, 70, 255), width=1)
        d.rectangle((40, 0, 41, 3), fill=(140, 100, 60, 255))
        add_outline(im, INK).save(f"{folder}/pond_{f}.png")
    # 冒險圖鑑：羊皮紙書＋葉子書籤
    im, d = _canvas()
    d.rectangle((3, 3, 20, 21), fill=(150, 96, 56, 255))
    d.rectangle((5, 4, 19, 20), fill=(240, 226, 190, 255))
    d.line([(12, 4), (12, 20)], fill=(190, 160, 120, 255))
    for y in (8, 11, 14):
        d.line([(6, y), (10, y)], fill=(170, 140, 100, 255))
        d.line([(14, y), (18, y)], fill=(170, 140, 100, 255))
    d.polygon([(15, 0), (18, 0), (18, 7), (16, 5), (15, 7)], fill=(92, 156, 82, 255))
    add_outline(im, INK).save(f"{folder}/codex.png")
    # 桌面地圖：攤開的羊皮紙，虛線小路和一顆星星記號
    im, d = _canvas()
    d.polygon([(2, 5), (8, 3), (15, 5), (21, 3), (21, 19), (15, 21), (8, 19), (2, 21)], fill=(236, 220, 176, 255))
    d.line([(8, 3), (8, 19)], fill=(206, 186, 140, 255))
    d.line([(15, 5), (15, 21)], fill=(206, 186, 140, 255))
    for x, y in ((4, 17), (6, 15), (8, 14), (10, 12), (12, 11), (14, 9)):
        d.point((x, y), fill=(150, 90, 60, 255))
    d.polygon([(17, 6), (18, 8), (20, 8), (18, 9), (19, 11), (17, 10), (15, 11), (16, 9), (14, 8), (16, 8)], fill=(214, 80, 70, 255))
    d.ellipse((3, 5, 7, 8), fill=(126, 180, 110, 255))
    add_outline(im, INK).save(f"{folder}/map.png")
    # 合成台：木頭小桌子＋一罐膠水＋小槌子
    im, d = _canvas()
    d.rectangle((2, 12, 21, 14), fill=(170, 116, 70, 255))
    d.rectangle((4, 15, 6, 22), fill=(130, 84, 48, 255))
    d.rectangle((17, 15, 19, 22), fill=(130, 84, 48, 255))
    d.rectangle((5, 6, 10, 11), fill=(236, 230, 214, 255))              # 膠水罐
    d.rectangle((5, 5, 10, 6), fill=(214, 172, 80, 255))
    d.line([(7, 8), (8, 8)], fill=(200, 120, 90, 255))
    d.line([(13, 11), (18, 4)], fill=(140, 96, 56, 255), width=2)       # 小槌子
    d.rectangle((15, 2, 21, 5), fill=(120, 124, 134, 255))
    add_outline(im, INK).save(f"{folder}/craft.png")
    # 算命石：長了青苔的圓石頭，上面刻三顆小點連成的星座（不是眼睛），2 格（第 2 格微微發光）
    for f in range(2):
        im, d = _canvas()
        d.ellipse((3, 5, 20, 21), fill=(128, 138, 150, 255))
        d.ellipse((5, 7, 18, 18), fill=(150, 160, 172, 255))
        d.chord((3, 14, 20, 23), 0, 180, fill=(112, 124, 136, 255))
        d.ellipse((4, 4, 11, 9), fill=(118, 170, 96, 255))              # 青苔
        d.point([(12, 5), (13, 5)], fill=(118, 170, 96, 255))
        glow = (190, 240, 255, 255) if f else (96, 180, 200, 255)
        for x, y in ((8, 12), (12, 10), (15, 14)):
            d.point((x, y), fill=glow)
        d.line([(8, 12), (12, 10)], fill=(110, 150, 170, 255))
        d.line([(12, 10), (15, 14)], fill=(110, 150, 170, 255))
        im = add_outline(im, INK)
        if f:                                                          # 發光的光暈放在外框後面
            halo, hd = _canvas()
            hd.ellipse((0, 2, 23, 23), fill=(200, 236, 255, 80))
            im = Image.alpha_composite(halo, im)
        im.save(f"{folder}/fortune_{f}.png")
    make_adventure5_items(folder)


def make_adventure5_items(folder):
    """冒險第五彈：成就徽章（銅、銀、金、還沒拿到）、小遊戲的蛀牙蟲（全部原創）"""
    tiers = {"bronze": ((196, 128, 70), (236, 180, 120), (150, 90, 50)),
             "silver": ((176, 186, 200), (232, 238, 246), (120, 130, 146)),
             "gold":   ((232, 184, 60), (255, 236, 150), (176, 130, 30)),
             "locked": ((96, 90, 84), (126, 120, 112), (70, 64, 60))}
    for name, (base, light, dark) in tiers.items():
        im, d = _canvas()
        ribbon = (70, 120, 160, 255) if name != "locked" else (80, 80, 84, 255)
        d.polygon([(6, 0), (11, 0), (13, 8), (9, 9)], fill=ribbon)        # 兩條緞帶從上面垂下來
        d.polygon([(17, 0), (12, 0), (10, 8), (14, 9)], fill=(200, 76, 70, 255) if name != "locked" else (96, 96, 100, 255))
        d.ellipse((3, 7, 20, 23), fill=base + (255,))
        d.ellipse((6, 10, 17, 20), fill=dark + (255,))
        d.ellipse((7, 11, 16, 19), fill=base + (255,))
        if name == "locked":
            d.line([(10, 12), (13, 12), (13, 14), (11, 15), (11, 16)], fill=light + (255,))     # 問號
            d.point((11, 18), fill=light + (255,))
        else:                                                          # 中間一顆四角星
            d.polygon([(11, 11), (12, 14), (15, 15), (12, 16), (11, 19), (10, 16), (7, 15), (10, 14)], fill=light + (255,))
        d.point((6, 11), fill=light + (255,))
        add_outline(im, INK).save(f"{folder}/medal_{name}.png")
    # 蛀牙蟲：圓滾滾的紫色小蟲，頭上兩根小角、拿著一根小鑽子；金色的是稀有的
    for kind, body, light in (("bug", (124, 92, 150), (170, 140, 196)), ("bug_gold", (226, 176, 50), (255, 230, 140))):
        for f in range(2):
            im, d = _canvas(20, 20)
            d.polygon([(6, 6), (5, 1), (8, 5)], fill=body + (255,))
            d.polygon([(13, 6), (14, 1), (11, 5)], fill=body + (255,))
            d.ellipse((3, 4, 16, 17), fill=body + (255,))
            d.ellipse((5, 6, 10, 10), fill=light + (255,))
            for x in (7, 12):                                          # 生氣的小眼睛
                d.point((x, 10), fill=(255, 255, 255, 255))
                d.point((x, 11), fill=INK)
            d.line([(6, 8), (8, 9)], fill=INK)
            d.line([(13, 8), (11, 9)], fill=INK)
            d.line([(8, 14), (11, 14)], fill=INK)
            for x in (5, 9, 13):                                       # 小短腿（兩格輪流動）
                d.line([(x, 16), (x + (1 if f else -1), 18)], fill=INK)
            d.line([(16, 9), (19, 5 if f else 7)], fill=(150, 150, 160, 255))     # 小鑽子
            add_outline(im, INK).save(f"{folder}/{kind}_{f}.png")
    # 倒數日：撕頁小月曆，上面一條紅色、兩個小圓環，頁面上圈起一天
    im, d = _canvas()
    d.rectangle((3, 5, 20, 21), fill=(250, 246, 236, 255))
    d.rectangle((3, 5, 20, 9), fill=(200, 76, 70, 255))
    for x in (7, 16):
        d.rectangle((x, 2, x + 1, 6), fill=(120, 124, 134, 255))
    for r in range(3):
        for c in range(4):
            d.rectangle((5 + c * 4, 11 + r * 3, 6 + c * 4, 12 + r * 3), fill=(176, 168, 150, 255))
    d.ellipse((12, 13, 18, 19), outline=(200, 76, 70, 255))
    d.line([(4, 20), (19, 20)], fill=(226, 218, 200, 255))
    add_outline(im, INK).save(f"{folder}/calendar.png")
    # 寵物日記：綠色封面的小本子，封面上一個小腳印，旁邊夾一條緞帶
    im, d = _canvas()
    d.rectangle((5, 3, 19, 21), fill=(60, 120, 96, 255))
    d.rectangle((5, 3, 7, 21), fill=(44, 92, 74, 255))                  # 書背
    d.rectangle((18, 4, 19, 20), fill=(240, 232, 212, 255))             # 書頁
    d.ellipse((10, 10, 15, 15), fill=(236, 226, 196, 255))              # 腳印的肉球
    for x, y in ((9, 8), (12, 7), (15, 8)):
        d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(236, 226, 196, 255))
    d.polygon([(14, 21), (16, 21), (16, 23), (15, 22), (14, 23)], fill=(200, 76, 70, 255))
    add_outline(im, INK).save(f"{folder}/diary.png")
    # 便條：黃色的小紙條，上面幾條字的線，頂端一根紅色圖釘
    im, d = _canvas()
    d.polygon([(4, 5), (20, 4), (20, 21), (5, 21)], fill=(250, 222, 110, 255))
    d.polygon([(15, 21), (20, 16), (20, 21)], fill=(226, 190, 80, 255))     # 折角
    for y in (10, 13, 16):
        d.line([(7, y), (17 if y < 16 else 13, y)], fill=(170, 140, 70, 255))
    d.ellipse((10, 2, 14, 6), fill=(208, 60, 60, 255))
    d.point((11, 3), fill=(255, 190, 190, 255))
    add_outline(im, INK).save(f"{folder}/note.png")
    # 小咪的罐罐：打開的小鐵罐，蓋子翻起來，標籤上一條小魚（原創）
    im, d = _canvas()
    d.rectangle((4, 11, 19, 20), fill=(186, 196, 206, 255))             # 罐身
    d.rectangle((4, 13, 19, 18), fill=(84, 150, 196, 255))              # 藍色標籤
    d.ellipse((7, 14, 13, 17), fill=(250, 244, 230, 255))               # 標籤上的小魚
    d.polygon([(13, 15), (16, 13), (16, 18)], fill=(250, 244, 230, 255))
    d.point((8, 15), fill=(60, 90, 120, 255))
    d.ellipse((4, 8, 19, 13), fill=(150, 160, 172, 255))                # 罐口
    d.ellipse((6, 9, 17, 12), fill=(232, 150, 130, 255))                # 裡面的肉泥
    d.point([(9, 10), (13, 10)], fill=(246, 186, 168, 255))
    d.polygon([(15, 9), (21, 2), (22, 5), (18, 10)], fill=(200, 208, 218, 255))   # 翻起來的蓋子
    d.line([(4, 20), (19, 20)], fill=(150, 160, 172, 255))
    add_outline(im, INK).save(f"{folder}/snack_can.png")
    # 齒的牛奶：小玻璃瓶，藍色瓶蓋和標籤
    im, d = _canvas()
    d.rounded_rectangle((7, 8, 17, 22), radius=3, fill=(250, 250, 246, 255))   # 瓶身（牛奶）
    d.rectangle((9, 3, 15, 8), fill=(244, 244, 240, 255))               # 瓶頸
    d.rectangle((8, 1, 16, 3), fill=(70, 120, 200, 255))                # 瓶蓋
    d.rectangle((7, 13, 17, 18), fill=(110, 160, 226, 255))             # 標籤
    d.polygon([(12, 14), (14, 17), (10, 17)], fill=(250, 250, 246, 255))  # 標籤上的白色奶滴
    d.line([(9, 9), (9, 12)], fill=(255, 255, 255, 255))                # 玻璃反光
    d.line([(16, 19), (16, 21)], fill=(214, 218, 222, 255))
    add_outline(im, INK).save(f"{folder}/snack_milk.png")


# ======================= 坐騎（v1.40 開始，每天加 1 隻）=======================
# 每隻坐騎畫成 64×64、面向右邊（往左走時程式會左右翻過來），分兩層：
#   back：整隻坐騎（畫在角色後面）；front：蓋在角色前面的部分（頭、前腳、角色腿上那一截身體），角色看起來就像坐在上面
# seat：角色腳底踩在第幾列（64 格的座標），rider_dx：角色往左右挪幾格，rider_scale：騎上去時角色縮成多大
MOUNT_OUT = (88, 62, 58, 255)


def _mount_canvas():
    return Image.new("RGBA", (N, N), (0, 0, 0, 0))


def mount_chubby_bunny(state, i):
    """圓滾滾大兔：奶油色的胖兔子，背上鋪一條藍綠色小毯子。移動時一蹦一蹦。
    回傳 (整隻的圖, 前景部件的圖, 這一格整隻往上下移幾格)"""
    FUR, FURD, FURL = (250, 242, 226, 255), (222, 204, 180, 255), (255, 252, 244, 255)
    PINK, NOSE = (244, 176, 186, 255), (226, 112, 132, 255)
    RUG, RUGD, TRIM = (74, 170, 164, 255), (44, 122, 122, 255), (248, 210, 96, 255)
    hop = state == "move"
    dy = [0, -3, -5, -2][i] if hop else 0
    full, front = _mount_canvas(), _mount_canvas()
    d, f = ImageDraw.Draw(full), ImageDraw.Draw(front)
    y = dy
    ear_tilt = (1 if (state == "idle" and i == 1) else 0) + (1 if hop and i in (1, 2) else 0)

    def parts(dr):
        """頭、耳朵、前腳：兩張圖都要畫（前景那張蓋在角色前面）"""
        # 前腳：蹦起來時往前伸
        fx = 46 + (4 if hop and i in (1, 2) else 0)
        fy = 56 + y - (2 if hop and i == 2 else 0)
        dr.ellipse((fx - 4, fy, fx + 4, fy + 7), fill=FUR, outline=MOUNT_OUT)
        dr.line([(fx - 1, fy + 5), (fx - 1, fy + 6)], fill=FURD)
        dr.line([(fx + 1, fy + 5), (fx + 1, fy + 6)], fill=FURD)
        # 耳朵（後面那隻先畫、顏色深一點）
        for ex, top, col in ((46, 4, FURD), (52, 2, FUR)):
            tx = ex - ear_tilt * 2
            dr.polygon([(ex - 3, 26 + y), (tx - 3, top + 6 + y), (tx, top + y), (tx + 3, top + 6 + y), (ex + 3, 26 + y)],
                       fill=col, outline=MOUNT_OUT)
            dr.line([(tx, top + 4 + y), (ex, 23 + y)], fill=PINK, width=2)
        # 頭
        dr.ellipse((39, 20 + y, 62, 44 + y), fill=FUR, outline=MOUNT_OUT)
        dr.ellipse((42, 22 + y, 52, 30 + y), fill=FURL)                     # 頭上的亮面
        blink = state == "idle" and i == 1
        if blink:
            dr.line([(52, 31 + y), (55, 31 + y)], fill=MOUNT_OUT)
        else:
            dr.rectangle((53, 29 + y, 55, 32 + y), fill=(50, 36, 40, 255))
            dr.point((53, 29 + y), fill=WHITE)
        dr.ellipse((49, 35 + y, 54, 38 + y), fill=(248, 190, 196, 255))     # 腮紅
        wig = 1 if (state == "idle" and i == 0) else 0
        dr.rectangle((60, 34 + y + wig, 61, 35 + y + wig), fill=NOSE)        # 鼻子動來動去
        dr.line([(58, 38 + y), (60, 39 + y)], fill=MOUNT_OUT)               # 小嘴巴

    # 尾巴：圓圓一球
    d.ellipse((1, 38 + y, 12, 49 + y), fill=FURL, outline=MOUNT_OUT)
    # 後腳：蹦起來時往後踢
    kick = 4 if hop and i in (1, 2) else 0
    d.ellipse((6 - kick, 56 + y - (1 if kick else 0), 26 - kick, 63 + y - (1 if kick else 0)), fill=FURD, outline=MOUNT_OUT)
    # 身體
    d.ellipse((4, 30 + y, 52, 63 + y), fill=FUR, outline=MOUNT_OUT)
    d.ellipse((8, 46 + y, 30, 62 + y), fill=FURD)                         # 大腿
    d.arc((8, 46 + y, 30, 62 + y), 180, 300, fill=MOUNT_OUT)
    d.ellipse((12, 33 + y, 30, 40 + y), fill=FURL)                         # 背上的亮面
    # 背上的小毯子（角色坐在這裡）
    d.polygon([(13, 35 + y), (38, 35 + y), (40, 47 + y), (11, 47 + y)], fill=RUG, outline=RUGD)
    d.line([(12, 46 + y), (39, 46 + y)], fill=TRIM)
    for tx in range(14, 39, 4):
        d.point((tx, 48 + y), fill=TRIM)
    parts(d)
    parts(f)
    return full, front, dy


def mount_cloud_sheep(state, i):
    """雲朵綿羊（v1.47，飛的）：身體是一大朵軟綿綿的白雲，深灰色的小臉和四隻小短腳懸在雲下面。
    飄著走的時候小腳輪流踢、尾巴後面掉下一點一點的雲屑。回傳 (整隻的圖, 前景部件的圖, 這一格往上下移幾格)"""
    CLOUD, CLOUDS, CLOUDL = (246, 249, 255, 255), (206, 216, 236, 255), (255, 255, 255, 255)
    FACE, FACEL, HOOF = (92, 88, 108, 255), (122, 118, 140, 255), (60, 56, 72, 255)
    OUTC = (120, 132, 168, 255)
    move = state == "move"
    dy = [0, -1, -2, -1][i] if move else [0, -1][i]
    full, front = _mount_canvas(), _mount_canvas()
    d, f = ImageDraw.Draw(full), ImageDraw.Draw(front)
    y = dy
    # 掉下來的小雲屑（只有飄著走的時候）
    if move:
        for k, (x0, y0) in enumerate(((4, 50), (10, 56), (2, 58), (14, 61))):
            if (k + i) % 2 == 0:
                yy = y0 + (i % 2)
                d.ellipse((x0, yy, x0 + 3 + k % 2, yy + 2), fill=CLOUD, outline=CLOUDS)
    # 四隻小短腳（懸在雲下面，走的時候前後踢）
    kicks = [(-1, 1, 1, -1), (0, 0, 0, 0), (1, -1, -1, 1), (0, 0, 0, 0)][i] if move else (0, 0, 0, 0)
    for k, lx in enumerate((14, 22, 34, 42)):
        kx = lx + kicks[k]
        d.line([(lx, 46 + y), (kx, 54 + y)], fill=FACE, width=3)
        d.rectangle((kx - 1, 54 + y, kx + 1, 56 + y), fill=HOOF)

    def cloud_body(dr, tops=True):
        """一團一團的圓組成的雲朵身體（tops=False 只畫下半部，給前景用）"""
        puffs = [(4, 30, 20, 46), (12, 24, 30, 42), (24, 22, 42, 40), (34, 28, 50, 46), (10, 34, 46, 50), (2, 36, 16, 48)]
        for b in puffs:
            dr.ellipse((b[0] - 1, b[1] - 1 + y, b[2] + 1, b[3] + 1 + y), fill=OUTC)
        for b in puffs:
            dr.ellipse((b[0], b[1] + y, b[2], b[3] + y), fill=CLOUD)
        dr.ellipse((12, 42 + y, 46, 50 + y), fill=CLOUDS)                     # 底下的陰影
        dr.ellipse((14, 41 + y, 44, 47 + y), fill=CLOUD)
        if tops:
            for b in ((15, 26, 22, 30), (27, 24, 34, 28), (6, 33, 11, 37)):    # 亮亮的頂端
                dr.ellipse((b[0], b[1] + y, b[2], b[3] + y), fill=CLOUDL)

    def head(dr):
        """深灰色的小臉＋頭上一小撮雲毛＋往兩邊翹的耳朵"""
        hx = 50
        bobh = 1 if (state == "idle" and i == 1) else 0
        hy = 26 + y + bobh
        dr.polygon([(hx - 3, hy + 3), (hx - 10, hy + 1), (hx - 4, hy + 7)], fill=FACE, outline=OUTC)   # 後面那隻耳朵
        dr.ellipse((hx - 5, hy, hx + 9, hy + 16), fill=FACE, outline=OUTC)
        dr.ellipse((hx - 2, hy + 2, hx + 3, hy + 6), fill=FACEL)                                # 臉上的亮面
        dr.polygon([(hx + 6, hy + 3), (hx + 13, hy + 2), (hx + 8, hy + 7)], fill=FACE, outline=OUTC)   # 前面那隻耳朵
        dr.ellipse((hx - 4, hy - 4, hx + 4, hy + 3), fill=CLOUD, outline=OUTC)                   # 頭頂的雲毛
        dr.ellipse((hx + 1, hy - 3, hx + 8, hy + 3), fill=CLOUD, outline=OUTC)
        dr.ellipse((hx - 2, hy - 2, hx + 6, hy + 2), fill=CLOUD)
        blink = state == "idle" and i == 1
        if blink:
            dr.line([(hx + 3, hy + 8), (hx + 5, hy + 8)], fill=CLOUDL)
        else:
            dr.rectangle((hx + 3, hy + 7, hx + 4, hy + 9), fill=(250, 250, 255, 255))
            dr.point((hx + 4, hy + 8), fill=(30, 28, 40, 255))
        dr.ellipse((hx + 4, hy + 11, hx + 7, hy + 13), fill=(240, 170, 190, 255))               # 小腮紅
        dr.point([(hx + 7, hy + 14), (hx + 8, hy + 14)], fill=(50, 46, 60, 255))                # 微笑

    cloud_body(d)
    head(d)
    # 小尾巴：一小朵雲
    d.ellipse((0, 30 + y, 7, 37 + y), fill=CLOUD, outline=OUTC)
    # 前景：頭＋雲朵前緣的一團毛（角色坐進雲裡）
    head(f)
    f.ellipse((33, 30 + y, 47, 44 + y), fill=OUTC)
    f.ellipse((34, 31 + y, 46, 43 + y), fill=CLOUD)
    f.ellipse((36, 32 + y, 41, 35 + y), fill=CLOUDL)
    return full, front, dy


def mount_sailboat(state, i):
    """小帆船（v1.50，水上的）：原木色的小船身＋一條白色腰線，桅杆上掛藍白條紋的三角帆，
    頂端一面小黃旗。划水的時候船身前後搖、帆被風吹得鼓起來、船尾留下白色浪花。
    回傳 (整隻的圖, 前景部件的圖, 這一格往上下移幾格)"""
    WOODH, WOODHD, WOODHL = (196, 128, 74, 255), (140, 86, 48, 255), (226, 170, 110, 255)
    STRIPE, SAILW, SAILB, SAILBD = (250, 246, 236, 255), (250, 250, 255, 255), (88, 150, 220, 255), (56, 108, 180, 255)
    MAST, FLAG, FLAGD = (120, 80, 50, 255), (250, 206, 80, 255), (214, 160, 48, 255)
    SEA, SEAL, FOAM = (92, 170, 228, 255), (150, 206, 244, 255), (255, 255, 255, 255)
    OUTB = (92, 60, 44, 255)
    move = state == "move"
    dy = [0, -1, 0, 1][i] if move else [0, 1][i]
    full, front = _mount_canvas(), _mount_canvas()
    d, f = ImageDraw.Draw(full), ImageDraw.Draw(front)
    y = dy
    # 桅杆＋三角帆（往船頭那邊鼓起來，走的時候鼓得更大）
    mx = 40
    d.rectangle((mx - 1, 4 + y, mx + 1, 47 + y), fill=MAST, outline=OUTB)
    belly = (3 if move and i in (1, 2) else 1) if move else (1 if i == 0 else 0)
    sail = [(mx + 2, 7 + y), (mx + 2, 40 + y), (61, 40 + y), (mx + 12 + belly, 22 + y)]
    d.polygon(sail, fill=SAILW, outline=SAILBD)
    for k, yy in enumerate(range(12, 40, 6)):                 # 藍白條紋
        x_end = mx + 2 + int((yy - 7) * (19 / 33)) + (belly if 16 < yy < 30 else 0)
        d.rectangle((mx + 3, yy + y, min(60, x_end), yy + 2 + y), fill=SAILB)
    d.line([(mx + 2, 40 + y), (61, 40 + y)], fill=SAILBD)
    # 小後帆（船尾那邊，比較小、淡藍色）
    d.polygon([(mx - 2, 14 + y), (mx - 2, 40 + y), (mx - 14 - belly, 40 + y)], fill=SAILW, outline=SAILBD)
    d.line([(mx - 4, 22 + y), (mx - 4, 39 + y)], fill=SAILB)
    # 頂端的小黃旗（往後飄，每一格擺動不一樣）
    wav = [0, 1, 0, -1][i] if move else [0, 1][i]
    d.polygon([(mx, 2 + y), (mx - 9, 4 + y + wav), (mx, 7 + y)], fill=FLAG, outline=FLAGD)
    d.ellipse((mx - 1, 1 + y, mx + 1, 3 + y), fill=FLAGD)

    def hull(dr):
        """船身：上面寬、下面窄，船頭翹起來；白色腰線＋一個圓圓的小窗"""
        top, bot = 46 + y, 57 + y
        pts = [(4, top - 2), (62, top - 5), (55, bot), (12, bot)]
        dr.polygon(pts, fill=WOODH, outline=OUTB)
        dr.line([(6, top - 1), (60, top - 4)], fill=WOODHL)           # 船緣的亮面
        dr.line([(7, top + 3), (59, top + 1)], fill=STRIPE, width=2)   # 白色腰線
        for x in range(14, 54, 8):                                     # 木板的接縫
            dr.line([(x, top + 6), (x + 1, bot - 1)], fill=WOODHD)
        dr.ellipse((46, top + 4, 50, top + 8), fill=SEAL, outline=OUTB)  # 小圓窗
        dr.point((47, top + 5), fill=FOAM)

    def waves(dr):
        """船底的水和小浪（走的時候浪花往後跑）"""
        sh = (i * 3) % 6 if move else (i * 2)
        dr.rectangle((0, 58 + y, 63, 63), fill=SEA)
        for x in range(-6 + sh, 66, 6):
            dr.arc((x, 55 + y, x + 6, 61 + y), 200, 340, fill=SEAL)
        if move:                                                        # 船尾的白色浪花
            for k, (fx_, fy_) in enumerate(((2, 56), (6, 59), (0, 61))):
                if (k + i) % 2 == 0:
                    dr.rectangle((fx_, fy_ + y, fx_ + 2, fy_ + 1 + y), fill=FOAM)
            dr.point([(62, 56 + y), (63, 57 + y)], fill=FOAM)          # 船頭切開的水花

    hull(d)
    waves(d)
    # 前景：船緣那一條木頭（角色坐進船裡，腳被船身蓋住；船身下半部由 mount_layers 切給前景）
    f.line([(4, 44 + y), (62, 41 + y)], fill=OUTB)
    f.line([(5, 45 + y), (61, 42 + y)], fill=WOODHL)
    return full, front, dy


def mount_snore_turtle(state, i):
    """會打呼的大烏龜（v1.51，地上的）：圓圓的抹茶綠大殼，殼上一格一格的淡色花紋，殼頂長出幾株小草和一朵小白花；
    奶茶色的頭和四隻短短的腳。待機的時候閉著眼睛打呼，鼻子冒出一顆會變大的鼻涕泡泡；
    走路很慢，四隻腳輪流往前踏。回傳 (整隻的圖, 前景部件的圖, 這一格往上下移幾格)"""
    SHELL, SHELLD, SHELLL = (112, 168, 96, 255), (70, 120, 64, 255), (164, 206, 132, 255)
    RIM, RIMD = (214, 186, 120, 255), (170, 140, 84, 255)
    SKIN, SKIND, SKINL = (222, 196, 150, 255), (180, 150, 106, 255), (242, 222, 186, 255)
    GRASS, GRASSD, PETAL = (120, 190, 90, 255), (80, 146, 64, 255), (255, 252, 240, 255)
    BUBBLE, BUBBLEL = (200, 230, 250, 220), (255, 255, 255, 255)
    move = state == "move"
    dy = [0, -1, 0, -1][i] if move else 0
    full, front = _mount_canvas(), _mount_canvas()
    d, f = ImageDraw.Draw(full), ImageDraw.Draw(front)
    y = dy
    # 四隻短腳（後面那兩隻顏色深一點，走路時前後輪流踏）
    steps = [(2, -2, -2, 2), (0, 0, 0, 0), (-2, 2, 2, -2), (0, 0, 0, 0)][i] if move else (0, 0, 0, 0)
    for k, (lx, col) in enumerate(((14, SKIND), (40, SKIND), (8, SKIN), (34, SKIN))):
        sx = lx + steps[k]
        lift = 1 if (move and steps[k] > 0) else 0
        d.rounded_rectangle((sx, 50 + y - lift, sx + 9, 62 + y - lift), radius=3, fill=col, outline=MOUNT_OUT)
        for t in range(3):                                          # 小小的指甲
            d.point((sx + 2 + t * 3, 61 + y - lift), fill=RIMD)
    # 小尾巴
    d.polygon([(4, 50 + y), (-1 + 1, 54 + y), (6, 54 + y)], fill=SKIN, outline=MOUNT_OUT)

    def head(dr):
        """頭：往前伸，走路時一伸一縮；打呼時閉著眼睛"""
        hx = 46 + ([0, 1, 2, 1][i] if move else 0)
        hy = 36 + y + (0 if move else [0, 1][i])
        dr.rounded_rectangle((hx - 6, hy + 6, hx + 4, hy + 14), radius=3, fill=SKIN, outline=MOUNT_OUT)   # 脖子
        dr.ellipse((hx - 2, hy, hx + 13, hy + 13), fill=SKIN, outline=MOUNT_OUT)
        dr.ellipse((hx + 1, hy + 2, hx + 7, hy + 6), fill=SKINL)
        if move:
            dr.rectangle((hx + 7, hy + 4, hx + 9, hy + 7), fill=(50, 40, 36, 255))
            dr.point((hx + 7, hy + 4), fill=WHITE)
        else:                                                       # 閉眼睛打呼：一條彎彎的線
            dr.arc((hx + 5, hy + 3, hx + 10, hy + 8), 20, 160, fill=MOUNT_OUT)
        dr.ellipse((hx + 3, hy + 8, hx + 7, hy + 10), fill=(240, 176, 160, 255))        # 腮紅
        dr.line([(hx + 8, hy + 10), (hx + 11, hy + 10)], fill=MOUNT_OUT)               # 嘴巴
        dr.point((hx + 12, hy + 6), fill=SKIND)                                          # 鼻孔
        if not move:                                                # 鼻涕泡泡：一格小、一格大
            r = [2, 4][i]
            bx, by = hx + 13, hy - 1 - r
            dr.ellipse((bx - r, by - r, bx + r, by + r), fill=BUBBLE, outline=(120, 170, 210, 255))
            dr.point((bx - r // 2, by - r // 2), fill=BUBBLEL)

    # 殼：圓圓的大圓頂＋下面一圈奶油色的殼邊
    d.chord((4, 26 + y, 54, 66 + y), 180, 360, fill=SHELL, outline=MOUNT_OUT)
    d.ellipse((12, 29 + y, 30, 35 + y), fill=SHELLL)                                       # 殼上的亮面
    for cx_, cy_ in ((18, 40), (30, 37), (42, 40), (24, 46), (36, 46)):                    # 一格一格的花紋
        d.regular_polygon((cx_, cy_ + y, 4), 6, fill=SHELLL, outline=SHELLD)
    d.rounded_rectangle((2, 45 + y, 56, 51 + y), radius=3, fill=RIM, outline=MOUNT_OUT)     # 殼邊
    for x in range(8, 54, 6):
        d.line([(x, 46 + y), (x, 50 + y)], fill=RIMD)
    # 殼頂的小草和一朵小白花（角色就坐在草上）
    for gx, h in ((14, 5), (18, 7), (22, 4), (34, 6), (38, 4)):
        sway = (i % 2) if move else 0
        d.line([(gx, 29 + y), (gx + sway, 29 - h + y)], fill=GRASS)
        d.point((gx + sway, 29 - h + y), fill=GRASSD)
    d.line([(28, 28 + y), (28, 23 + y)], fill=GRASSD)
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        d.point((28 + ox, 22 + oy + y), fill=PETAL)
    d.point((28, 22 + y), fill=(250, 206, 80, 255))
    head(d)
    head(f)
    return full, front, dy


def mount_paper_crane(state, i):
    """大紙鶴（v1.52，飛的）：一張奶油色的大和紙摺成的紙鶴，翅膀上印著水藍色小圓點，每一面都看得到摺痕。
    飛的時候大翅膀上下拍、尾巴後面飄下一點紙屑；停下來時翅膀慢慢張開收起。
    回傳 (整隻的圖, 前景部件的圖, 這一格往上下移幾格)"""
    PAP, PAPS, PAPD = (250, 240, 228, 255), (230, 210, 200, 255), (200, 176, 166, 255)
    DOT, OUTP, RED = (120, 180, 230, 255), (150, 112, 108, 255), (226, 96, 96, 255)
    move = state == "move"
    dy = [0, -2, -1, 1][i] if move else [0, -1][i]
    full, front = _mount_canvas(), _mount_canvas()
    d, f = ImageDraw.Draw(full), ImageDraw.Draw(front)
    y = dy
    # 翅膀尖端的位置：拍翅膀時上→平→下→平；待機時慢慢張開收起
    tip_far = [(36, 4), (44, 20), (40, 56), (44, 20)][i] if move else [(38, 8), (40, 12)][i]
    tip_near = [(22, 2), (12, 22), (18, 58), (12, 22)][i] if move else [(20, 6), (16, 10)][i]

    def wing(dr, tip, col, shade):
        """一片翅膀：從身體上緣（20～40）拉到尖端的大三角形，中間一條摺痕，上面幾顆小圓點"""
        tx, ty = tip
        base_l, base_r = (20, 40 + y), (40, 40 + y)
        dr.polygon([base_l, (tx, ty + y), base_r], fill=col, outline=OUTP)
        mid = ((base_l[0] + base_r[0]) // 2, 40 + y)
        dr.polygon([mid, (tx, ty + y), base_r], fill=shade)
        dr.line([mid, (tx, ty + y)], fill=PAPD)
        dr.line([base_l, (tx, ty + y), base_r], fill=OUTP)
        for k in (0.35, 0.6):                                       # 和紙上的水藍色小圓點
            px = int(base_l[0] + (tx - base_l[0]) * k + 3)
            py = int(40 + y + (ty - 40) * k)
            dr.ellipse((px - 1, py - 1 + y - y, px + 1, py + 1), fill=DOT)

    # 掉下來的小紙屑（只有飛的時候）
    if move:
        for k, (x0, y0) in enumerate(((4, 46), (8, 54), (2, 58))):
            if (k + i) % 2 == 0:
                d.rectangle((x0, y0 + i % 2, x0 + 2, y0 + 1 + i % 2), fill=PAPS, outline=OUTP)
    wing(d, tip_far, PAPS, PAPD)                                    # 後面那片翅膀（顏色深一點）
    # 尾巴：細長的三角形往左上翹
    d.polygon([(16, 42 + y), (2, 24 + y), (22, 45 + y)], fill=PAP, outline=OUTP)
    d.line([(18, 43 + y), (3, 25 + y)], fill=PAPD)
    # 身體：菱形，中間一條摺痕
    d.polygon([(14, 42 + y), (30, 35 + y), (46, 42 + y), (30, 50 + y)], fill=PAP, outline=OUTP)
    d.polygon([(30, 35 + y), (46, 42 + y), (30, 50 + y)], fill=PAPS)
    d.line([(30, 35 + y), (30, 50 + y)], fill=PAPD)
    d.line([(14, 42 + y), (30, 35 + y), (46, 42 + y), (30, 50 + y), (14, 42 + y)], fill=OUTP)

    def neck(dr):
        """脖子往右上伸，頭往前彎；頭頂一小點紅色（原創的小記號）"""
        dr.polygon([(40, 44 + y), (52, 16 + y), (46, 43 + y)], fill=PAP, outline=OUTP)
        dr.line([(43, 43 + y), (52, 17 + y)], fill=PAPD)
        nod = 1 if (not move and i == 1) else 0
        dr.polygon([(51, 16 + y), (62, 22 + y + nod), (54, 21 + y)], fill=PAP, outline=OUTP)
        dr.point((53, 18 + y), fill=RED)
        dr.point((56, 20 + y + nod), fill=(60, 50, 50, 255))           # 小眼睛（一個點）

    neck(d)
    wing(d, tip_near, PAP, PAPS)                                    # 前面那片翅膀
    # 前景：脖子和頭（角色坐在背上，看起來被翅膀和脖子圍著）
    neck(f)
    return full, front, dy


def mount_white_goose(state, i):
    """大白鵝（v1.53，水上的）：白白胖胖的大鵝浮在水上，灰白色的翅膀收在身體兩邊，
    橘色的嘴巴和額頭上一顆小小的橘色圓包，脖子上綁一條水藍色小緞帶（原創的記號）。
    游泳的時候脖子一伸一縮、水底下的橘色腳掌輪流划；停下來時輕輕上下浮、偶爾眨眼。
    回傳 (整隻的圖, 前景部件的圖, 這一格往上下移幾格)"""
    W, WS, WD = (252, 252, 255, 255), (224, 228, 240, 255), (186, 192, 212, 255)
    OUTG = (110, 116, 140, 255)
    BEAK, BEAKD = (246, 160, 60, 255), (190, 104, 40, 255)
    RIB, RIBD = (120, 196, 240, 255), (70, 140, 200, 255)
    SEA, SEAL, FOAM = (92, 170, 228, 255), (150, 206, 244, 255), (255, 255, 255, 255)
    move = state == "move"
    dy = [0, 1, 0, 1][i] if move else [0, 1][i]
    full, front = _mount_canvas(), _mount_canvas()
    d, f = ImageDraw.Draw(full), ImageDraw.Draw(front)
    y = dy
    stretch = [0, 3, 0, -2][i] if move else 0                   # 脖子往前伸（+）／縮回來（-）

    # 水底下的腳掌（淡淡的橘色，划水時前後換）
    if move:
        for k, fx_ in enumerate((22, 32)):
            off = (3 if (k + i) % 2 else -3)
            d.polygon([(fx_ + off - 3, 60), (fx_ + off + 3, 60), (fx_ + off, 57)], fill=(246, 190, 130, 255))
    # 尾巴：往左上翹的幾根羽毛
    d.polygon([(10, 42 + y), (1, 31 + y), (6, 32 + y), (4, 28 + y), (12, 34 + y), (16, 40 + y)], fill=W, outline=OUTG)
    d.line([(5, 32 + y), (11, 39 + y)], fill=WD)
    # 身體：一大顆白白的橢圓（下半部沉在水裡）
    d.ellipse((4, 34 + y, 50, 62 + y), fill=W, outline=OUTG)
    d.ellipse((10, 50 + y, 46, 60 + y), fill=WS)                 # 肚子下面的陰影
    d.ellipse((12, 36 + y, 30, 42 + y), fill=(255, 255, 255, 255))
    # 翅膀：灰白色、一層一層的羽毛線
    d.chord((10, 38 + y, 42, 56 + y), 160, 360, fill=WS, outline=WD)
    for k in range(4):
        x = 16 + k * 6
        d.arc((x - 4, 42 + y, x + 4, 52 + y), 20, 160, fill=WD)
    d.polygon([(10, 46 + y), (4, 42 + y), (14, 44 + y)], fill=WS, outline=WD)   # 翅膀尖往後翹

    def neck_head(dr):
        """脖子從身體前面往上彎，頭往前；額頭上一顆小橘包、橘色嘴巴、黑眼睛、水藍色緞帶"""
        nx = 44 + stretch
        hx, hy = 50 + stretch, 12 + y + (1 if not move and i == 1 else 0)
        pts = []                                                                        # 脖子：沿著彎彎的曲線排一串圓（比較圓滑）
        for k in range(13):
            t = k / 12
            px = (1 - t) ** 2 * 40 + 2 * (1 - t) * t * (nx + 4) + t * t * (hx - 1)
            py = (1 - t) ** 2 * (46 + y) + 2 * (1 - t) * t * (30 + y) + t * t * (hy + 6)
            pts.append((px, py, 4.6 - 1.2 * t))
        for px, py, r in pts:
            dr.ellipse((px - r - 1, py - r - 1, px + r + 1, py + r + 1), fill=OUTG)
        for px, py, r in pts:
            dr.ellipse((px - r, py - r, px + r, py + r), fill=W)
        for px, py, r in pts[3:10]:
            dr.point((int(px - r + 1), int(py)), fill=WS)                               # 脖子左邊一條淡淡的陰影
        dr.ellipse((hx - 6, hy - 2, hx + 8, hy + 10), fill=W, outline=OUTG)
        dr.ellipse((hx + 5, hy - 3, hx + 9, hy + 1), fill=BEAK, outline=BEAKD)          # 額頭的小橘包
        dr.polygon([(hx + 7, hy + 2), (hx + 14, hy + 4), (hx + 13, hy + 6), (hx + 7, hy + 7)], fill=BEAK, outline=BEAKD)
        dr.line([(hx + 8, hy + 5), (hx + 13, hy + 5)], fill=BEAKD)
        if not move and i == 1:                                                         # 眨眼
            dr.line([(hx + 2, hy + 3), (hx + 4, hy + 3)], fill=(40, 40, 50, 255))
        else:
            dr.rectangle((hx + 2, hy + 2, hx + 3, hy + 3), fill=(30, 30, 40, 255))
            dr.point((hx + 2, hy + 2), fill=(255, 255, 255, 255))
        dr.point((hx + 1, hy + 6), fill=(250, 190, 200, 255))                          # 小腮紅
        by = 32 + y                                                                     # 脖子上的水藍色小緞帶＋蝴蝶結
        dr.line([(nx - 4, by), (nx + 4, by - 1)], fill=RIB, width=2)
        dr.polygon([(nx - 2, by), (nx - 6, by - 3), (nx - 6, by + 3)], fill=RIB, outline=RIBD)
        dr.polygon([(nx - 2, by), (nx + 1, by + 5), (nx - 4, by + 5)], fill=RIB, outline=RIBD)

    neck_head(d)

    # 水面：藍色的水＋往後跑的小浪，游的時候身邊有白色浪花
    sh = (i * 3) % 6 if move else i * 2
    d.rectangle((0, 56 + y, 63, 63), fill=SEA)
    for x in range(-6 + sh, 66, 6):
        d.arc((x, 53 + y, x + 6, 59 + y), 200, 340, fill=SEAL)
    if move:
        for k, (fx_, fy_) in enumerate(((52, 54), (56, 56), (0, 55), (4, 58))):
            if (k + i) % 2 == 0:
                d.rectangle((fx_, fy_ + y, fx_ + 2, fy_ + 1 + y), fill=FOAM)
    # 前景：脖子和頭（角色坐在背上，鵝的脖子在前面）＋翅膀前緣一點點羽毛
    neck_head(f)
    f.arc((10, 38 + y, 42, 56 + y), 180, 250, fill=WD)
    return full, front, dy


def mount_steam_train(state, i):
    """蒸汽小火車頭（v1.54，地上跑的載具）：墨綠色的圓筒車身配金色銅環，前面一盞圓圓的黃燈、
    胖胖的黑煙囪冒白煙，後面是奶油色的小駕駛座（沒有屋頂，角色坐在裡面），底下三個紅色大輪子。
    跑的時候輪子的輻條轉、連桿前後推、煙一團一團往後飄；停下來時輕輕冒一小縷煙（原創設計，沒有臉）。
    回傳 (整隻的圖, 前景部件的圖, 這一格往上下移幾格)"""
    GRN, GRND, GRNL = (52, 120, 92, 255), (30, 80, 62, 255), (96, 168, 132, 255)
    BRASS, BRASSD = (236, 192, 90, 255), (170, 124, 44, 255)
    CAB, CABD = (246, 230, 196, 255), (190, 160, 118, 255)
    RED, REDD = (210, 66, 60, 255), (140, 36, 36, 255)
    BLK, BLKL = (52, 48, 56, 255), (96, 92, 104, 255)
    LAMP, LAMPL = (255, 220, 110, 255), (255, 248, 210, 255)
    SMOKE, SMOKED = (248, 248, 252, 255), (196, 200, 214, 255)
    OUTT = (60, 44, 40, 255)
    move = state == "move"
    dy = [0, -1, 0, 0][i] if move else 0
    full, front = _mount_canvas(), _mount_canvas()
    d, f = ImageDraw.Draw(full), ImageDraw.Draw(front)
    y = dy

    # 煙：跑的時候一團一團往後飄（越後面越大越淡），停著時一小縷往上
    if move:
        for k in range(3):
            u = ((i + k * 1.4) % 4) / 4
            sx, sy = 52 - int(u * 30), 12 - int(u * 8) + y
            r = 3 + int(u * 5)
            col = SMOKE if u < 0.6 else (236, 238, 246, 255)
            d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=col, outline=SMOKED)
    else:
        for k, (sx, sy, r) in enumerate(((52, 12, 3), (50 - i, 6, 4))):
            d.ellipse((sx - r, sy - r + y, sx + r, sy + r + y), fill=SMOKE, outline=SMOKED)
    # 煙囪：上面寬一點的黑色筒子＋一圈金邊
    d.rectangle((48, 16 + y, 56, 30 + y), fill=BLK, outline=OUTT)
    d.rectangle((46, 14 + y, 58, 18 + y), fill=BLK, outline=OUTT)
    d.line([(47, 17 + y), (57, 17 + y)], fill=BRASS)
    d.line([(50, 20 + y), (50, 28 + y)], fill=BLKL)
    # 車身（圓筒鍋爐）：墨綠色、亮面、三圈金色銅環
    d.rounded_rectangle((22, 28 + y, 60, 48 + y), radius=8, fill=GRN, outline=OUTT)
    d.line([(26, 31 + y), (56, 31 + y)], fill=GRNL, width=2)
    for x in (32, 42, 52):
        d.line([(x, 29 + y), (x, 47 + y)], fill=BRASS, width=2)
        d.point((x, 33 + y), fill=(255, 236, 170, 255))
    # 前面的小圓頂（汽包）
    d.chord((34, 22 + y, 44, 34 + y), 180, 360, fill=BRASS, outline=BRASSD)
    # 車頭的圓燈（一閃一閃）
    glow = (i % 2 == 0)
    d.ellipse((56, 32 + y, 63, 39 + y), fill=LAMP, outline=BRASSD)
    d.ellipse((58, 33 + y, 60, 35 + y), fill=LAMPL if glow else LAMP)
    # 車底的長條底盤＋前面的排障器（斜斜的紅色擋板）
    d.rectangle((4, 47 + y, 60, 51 + y), fill=BLK, outline=OUTT)
    d.polygon([(58, 47 + y), (63, 47 + y), (63, 53 + y), (56, 56 + y)], fill=RED, outline=REDD)
    for x in (59, 61):
        d.line([(x, 49 + y), (x - 1, 54 + y)], fill=REDD)
    # 輪子：一個小的在前、兩個大的在後；輻條每格轉一點，連桿前後推
    turn = i if move else 0
    wheels = ((20, 55, 7), (36, 55, 7), (52, 57, 5))

    def wheel(dr, cx, cy, r):
        dr.ellipse((cx - r, cy - r, cx + r, cy + r), fill=RED, outline=OUTT)
        dr.ellipse((cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2), outline=REDD)
        for k in range(3):
            a = math.radians(turn * 30 + k * 60)
            dx_, dy_ = math.cos(a) * (r - 1), math.sin(a) * (r - 1)
            dr.line([(cx - dx_, cy - dy_), (cx + dx_, cy + dy_)], fill=REDD)
        dr.ellipse((cx - 1, cy - 1, cx + 1, cy + 1), fill=BRASS)

    def rod(dr):
        a = math.radians(turn * 90)
        ox, oy_ = math.cos(a) * 3, math.sin(a) * 3
        dr.line([(20 + ox, 55 + y + oy_), (36 + ox, 55 + y + oy_)], fill=(200, 200, 210, 255), width=2)
        dr.point([(20 + int(ox), 55 + y + int(oy_)), (36 + int(ox), 55 + y + int(oy_))], fill=BRASSD)

    # 駕駛座：後面一片高高的椅背，前面一個奶油色的小箱子（沒有屋頂），紅色上緣、一扇小圓窗
    d.rectangle((2, 24 + y, 7, 48 + y), fill=CAB, outline=OUTT)
    d.rectangle((2, 24 + y, 7, 27 + y), fill=RED, outline=OUTT)

    def cab(dr):
        dr.rectangle((4, 36 + y, 25, 48 + y), fill=CAB, outline=OUTT)
        dr.rectangle((4, 36 + y, 25, 38 + y), fill=RED, outline=OUTT)
        dr.line([(6, 46 + y), (14, 46 + y)], fill=CABD)
        dr.ellipse((17, 40 + y, 22, 45 + y), fill=(170, 214, 240, 255), outline=OUTT)
        dr.point((18, 41 + y), fill=WHITE)

    cab(d)
    for cx, cy, r in wheels:
        wheel(d, cx, cy + y, r)
    rod(d)
    # 跑的時候車輪旁邊噴一點白色蒸汽
    if move and i in (1, 3):
        d.ellipse((8, 54 + y, 14, 59 + y), fill=SMOKE, outline=SMOKED)
    # 前景：駕駛座前面那片牆（蓋住角色的腿），看起來角色坐在駕駛座裡
    cab(f)
    return full, front, dy


def mount_glow_jelly(state, i):
    """發光水母（v1.55，飛的）：圓圓的淡紫色大傘（半透明、亮亮的），傘上一圈粉紅色的花紋、前面兩顆小眼睛和腮紅，
    傘緣一圈波浪小裙邊，底下垂著四條軟軟的觸手，觸手上的小光點一閃一閃。待機時傘一縮一放（像在呼吸），
    飄著走的時候傘用力一收往前推、觸手往後飄（原創設計）。回傳 (整隻的圖, 前景部件的圖, 這一格往上下移幾格)"""
    BELL, BELLD, BELLL = (214, 196, 246, 235), (150, 120, 206, 255), (240, 232, 255, 245)
    RIM, PINK, GLOW = (186, 162, 236, 240), (244, 160, 206, 255), (170, 240, 250, 255)
    TENT, TENTD = (200, 180, 240, 220), (150, 120, 206, 255)
    OUTJ = (110, 84, 170, 255)
    move = state == "move"
    dy = [0, -2, -3, -1][i] if move else [0, -1][i]
    squash = [0, 2, 1, -1][i] if move else [0, 1][i]          # 傘縮一下（變扁變寬）
    full, front = _mount_canvas(), _mount_canvas()
    d, f = ImageDraw.Draw(full), ImageDraw.Draw(front)
    y = dy
    # 淡淡的光暈
    d.ellipse((2, 14 + y, 62, 54 + y), fill=(200, 240, 255, 50))
    # 觸手：四條波浪線，飄著走時往後（左邊）飄；上面的小光點輪流亮
    for k, x0 in enumerate((20, 28, 36, 44)):
        pts = []
        for n in range(7):
            yy = 44 + n * 3 + y
            sway = math.sin((n * 0.9) + i * 1.6 + k) * (1.5 if not move else 1.0)
            drift = -(n * (0.9 if move else 0.2))
            pts.append((x0 + sway + drift, yy))
        d.line(pts, fill=TENTD, width=3, joint="curve")
        d.line(pts, fill=TENT, width=1)
        for n in (2, 5):
            px, py = pts[n]
            on = (n + k + i) % 2 == 0
            d.point((round(px), round(py)), fill=GLOW if on else BELLL)
    # 傘：半個橢圓＋傘緣的波浪裙邊
    top, bot = 20 + y + squash, 46 + y
    l, r = 8 - squash, 56 + squash

    def bell(dr):
        dr.chord((l, top, r, bot + (bot - top)), 180, 360, fill=BELL, outline=OUTJ)
        for n in range(8):                                    # 波浪小裙邊
            cx = l + 4 + n * (r - l - 8) / 7
            dr.ellipse((cx - 4, bot - 3, cx + 4, bot + 3), fill=RIM, outline=OUTJ)
        dr.line([(l + 2, bot - 1), (r - 2, bot - 1)], fill=RIM)
        dr.ellipse((l + 8, top + 3, l + 20, top + 9), fill=BELLL)     # 亮面
        for n in range(4):                                    # 傘上一圈粉紅色的小花紋
            cx = l + 12 + n * (r - l - 24) / 3
            dr.ellipse((cx - 2, bot - 9, cx + 2, bot - 5), fill=PINK)
        ex = r - 12                                           # 小眼睛（面向右邊）＋腮紅
        blink = state == "idle" and i == 1
        if blink:
            dr.line([(ex - 1, bot - 13), (ex + 1, bot - 13)], fill=OUTJ)
            dr.line([(ex + 5, bot - 13), (ex + 7, bot - 13)], fill=OUTJ)
        else:
            dr.rectangle((ex - 1, bot - 15, ex, bot - 13), fill=(60, 40, 90, 255))
            dr.rectangle((ex + 5, bot - 15, ex + 6, bot - 13), fill=(60, 40, 90, 255))
            dr.point([(ex - 1, bot - 15), (ex + 5, bot - 15)], fill=WHITE)
        dr.point([(ex - 3, bot - 11), (ex + 8, bot - 11)], fill=(250, 170, 200, 255))
        dr.line([(ex + 2, bot - 11), (ex + 3, bot - 11)], fill=OUTJ)

    bell(d)
    # 頂上一顆會亮的小光球
    glow = i % 2 == 0
    cx = (l + r) // 2
    d.ellipse((cx - 2, top - 4, cx + 2, top), fill=GLOW if glow else BELLL, outline=OUTJ)
    if move and i in (1, 2):                                  # 往前推的時候後面冒兩顆小泡泡
        for bx, by in ((4, 40 + y), (1, 34 + y)):
            d.ellipse((bx, by, bx + 3, by + 3), outline=(180, 220, 250, 255))
    # 前景：只有臉（傘的下半截由 mount_layers 從 seat 往下切出來蓋住角色的腿，看起來坐在傘頂上）
    return full, front, dy


def lotus_flower(dr, cx, by, open_=1.0, col=None):
    """原創的粉紅小荷花：三層花瓣（外層兩片、中間兩片、最中間一片）＋黃色花心；open_ 0～1 越大開越大"""
    P, PD, PL = col or ((248, 170, 200, 255), (200, 100, 140, 255), (255, 214, 230, 255))
    spread = 2 + int(4 * open_)
    for dx in (-spread, spread):                                  # 外層兩片往兩邊開
        dr.polygon([(cx, by), (cx + dx * 2, by - 4), (cx + dx, by - 9)], fill=P, outline=PD)
    for dx in (-spread // 2 - 1, spread // 2 + 1):
        dr.polygon([(cx, by), (cx + dx * 2, by - 7), (cx + dx // 2, by - 11)], fill=PL, outline=PD)
    dr.polygon([(cx - 2, by), (cx, by - 12), (cx + 2, by)], fill=P, outline=PD)
    if open_ > 0.5:
        dr.ellipse((cx - 2, by - 4, cx + 2, by - 1), fill=(250, 214, 90, 255), outline=(200, 150, 50, 255))


def mount_lotus_boat(state, i):
    """荷葉小舟（v1.56，水上的）：一大片圓圓的翠綠色荷葉當船，葉緣一圈往上捲起來像船邊，
    葉面上一條一條從中心放射出去的淺綠葉脈、兩顆滾來滾去的小水珠；船尾插一朵粉紅色的小荷花，
    船頭一個小小的捲邊。划水的時候葉子前後輕輕搖、小水珠往後滾、後面拖一串小波紋（原創設計）。
    回傳 (整隻的圖, 前景部件的圖, 這一格往上下移幾格)"""
    LF, LFD, LFL, LFV = (96, 176, 96, 255), (52, 116, 60, 255), (150, 214, 130, 255), (178, 230, 160, 255)
    STEM = (80, 140, 70, 255)
    SEA, SEAL, FOAM = (92, 170, 228, 255), (150, 206, 244, 255), (255, 255, 255, 255)
    DROP, DROPL = (190, 230, 250, 255), (255, 255, 255, 255)
    move = state == "move"
    dy = [0, 1, 0, 1][i] if move else [0, 1][i]
    tilt = [0, -1, 0, 1][i] if move else 0                      # 船頭一點點上下
    full, front = _mount_canvas(), _mount_canvas()
    d, f = ImageDraw.Draw(full), ImageDraw.Draw(front)
    y = dy
    # 船尾的小荷花（插在葉子後面，花莖從葉面冒出來）
    sway = [0, 1, 0, -1][i] if move else [0, 1][i]
    d.line([(10, 47 + y), (9 + sway, 36 + y)], fill=STEM, width=2)
    lotus_flower(d, 9 + sway, 37 + y, open_=1.0)
    # 葉子後半圈（看得到的葉面）：扁扁的大橢圓
    top, bot = 42 + y, 58 + y
    d.ellipse((3, top + tilt, 61, bot - tilt), fill=LF, outline=LFD)
    d.ellipse((7, top + 2 + tilt, 57, bot - 5 - tilt), fill=LFL)
    # 葉脈：從中心往外放射的淺綠線
    cx, cy = 32, (top + bot) // 2 - 1
    for k in range(9):
        a = math.pi + k * math.pi / 8
        d.line([(cx, cy), (cx + math.cos(a) * 24, cy + math.sin(a) * 6 + tilt * (1 if k > 4 else -1))], fill=LFV)
    d.ellipse((cx - 2, cy - 1, cx + 2, cy + 1), fill=LFD)
    # 小缺口（荷葉的特徵）：船頭那邊切一個小 V 字
    d.polygon([(58, top + 4 + tilt), (62, top + 2 + tilt), (61, top + 7 + tilt)], fill=(0, 0, 0, 0))
    d.line([(58, top + 4 + tilt), (61, top + 7 + tilt)], fill=LFD)
    # 兩顆小水珠（走的時候往後滾）
    roll = (i * 3) % 9 if move else 0
    for bx, by_ in ((44 - roll, cy - 2), (22 - roll // 2, cy + 1)):
        d.ellipse((bx - 2, by_ - 2, bx + 2, by_ + 1), fill=DROP, outline=(120, 180, 220, 255))
        d.point((bx - 1, by_ - 1), fill=DROPL)
    # 水面：藍色的水＋往後跑的小浪，划的時候後面一串白色小浪花
    sh = (i * 3) % 6 if move else i * 2
    d.rectangle((0, 57 + y, 63, 63), fill=SEA)
    for x in range(-6 + sh, 66, 6):
        d.arc((x, 54 + y, x + 6, 60 + y), 200, 340, fill=SEAL)
    if move:
        for k, (fx_, fy_) in enumerate(((0, 55), (4, 58), (8, 56), (60, 56))):
            if (k + i) % 2 == 0:
                d.rectangle((fx_, fy_ + y, fx_ + 2, fy_ + 1 + y), fill=FOAM)
    # 前景：葉緣往上捲起來的那一圈（擋住角色的腳，看起來坐在葉子裡）＋船頭的小捲邊
    f.arc((3, top - 3 + tilt, 61, bot + 1 - tilt), 10, 170, fill=LFD, width=2)
    f.arc((4, top - 1 + tilt, 60, bot - tilt), 15, 165, fill=LF, width=2)
    f.arc((5, top + tilt, 59, bot - 1 - tilt), 20, 160, fill=LFL)
    f.ellipse((55, top + 6 + tilt, 61, top + 11 + tilt), fill=LF, outline=LFD)
    f.point((58, top + 8 + tilt), fill=LFV)
    return full, front, dy


def mount_alpaca(state, i):
    """捲毛羊駝（v1.57，地上的）：奶油色、一團一團捲捲的毛，長長的脖子往上伸，頭頂一撮蓬蓬的瀏海，
    兩隻尖尖的耳朵、黑豆眼、小小的嘴巴（停下來會嚼一嚼）。背上鋪一條紅、橘、青綠條紋的織毯，兩邊垂下流蘇。
    走路時四隻細腿一前一後交替，脖子跟著點頭（原創設計）。回傳 (整隻的圖, 前景部件的圖, 這一格往上下移幾格)"""
    WOOL, WOOLD, WOOLL = (246, 236, 218, 255), (214, 196, 170, 255), (255, 250, 240, 255)
    FACE, FACED, HOOF = (236, 220, 196, 255), (196, 172, 140, 255), (110, 84, 70, 255)
    RED, REDD, ORG, TEAL, CRM = (214, 84, 70, 255), (140, 50, 40, 255), (244, 170, 70, 255), (60, 150, 150, 255), (250, 240, 220, 255)
    move = state == "move"
    dy = [0, -1, 0, -1][i] if move else 0
    nod = [0, 2, 0, 2][i] if move else [0, 1][i]
    full, front = _mount_canvas(), _mount_canvas()
    d, f = ImageDraw.Draw(full), ImageDraw.Draw(front)
    y = dy

    def curls(dr, box, n, col):
        """沿著橢圓上緣畫一排小捲毛"""
        x0, y0, x1, y1 = box
        for k in range(n):
            t = (k + 0.5) / n
            cx = x0 + (x1 - x0) * t
            cy = y0 + (y1 - y0) / 2 - (y1 - y0) / 2 * math.sin(math.pi * t) + 1
            dr.arc((cx - 2, cy - 2, cx + 2, cy + 2), 180, 360, fill=col)

    def neck_head(dr):
        """脖子＋頭（兩張圖都要畫，頭蓋在角色前面）"""
        hy = nod + y
        dr.rounded_rectangle((42, 18 + hy, 53, 44 + y), radius=4, fill=WOOL, outline=MOUNT_OUT)
        for yy in range(22, 42, 5):                                 # 脖子上的捲毛
            dr.arc((43, yy + hy - 2, 47, yy + hy + 2), 90, 270, fill=WOOLD)
        # 耳朵
        for ex in (45, 52):
            dr.polygon([(ex - 2, 9 + hy), (ex, 2 + hy), (ex + 2, 9 + hy)], fill=FACE, outline=MOUNT_OUT)
            dr.line([(ex, 5 + hy), (ex, 8 + hy)], fill=(230, 170, 170, 255))
        # 頭（長長的臉往右）
        dr.rounded_rectangle((42, 8 + hy, 61, 22 + hy), radius=6, fill=FACE, outline=MOUNT_OUT)
        dr.ellipse((52, 14 + hy, 62, 23 + hy), fill=FACE, outline=MOUNT_OUT)      # 嘴巴那一團
        dr.rectangle((53, 15 + hy, 60, 21 + hy), fill=FACE)
        # 頭頂蓬蓬的瀏海
        for cx in (44, 48, 52):
            dr.ellipse((cx - 3, 5 + hy, cx + 3, 11 + hy), fill=WOOLL, outline=MOUNT_OUT)
        dr.rectangle((43, 9 + hy, 54, 10 + hy), fill=WOOLL)
        # 眼睛（停著的第二格眨眼）
        if state == "idle" and i == 1:
            dr.line([(50, 14 + hy), (52, 14 + hy)], fill=MOUNT_OUT)
        else:
            dr.rectangle((50, 13 + hy, 52, 15 + hy), fill=(40, 30, 30, 255))
            dr.point((50, 13 + hy), fill=WHITE)
        dr.ellipse((47, 17 + hy, 50, 19 + hy), fill=(244, 190, 190, 255))       # 腮紅
        dr.point([(60, 17 + hy), (59, 17 + hy)], fill=(90, 60, 60, 255))          # 鼻孔
        chew = 1 if (state == "idle" and i == 1) else 0                         # 嚼一嚼
        dr.line([(57, 20 + hy), (59 - chew, 21 + hy), (61, 20 + hy)], fill=MOUNT_OUT)

    # 尾巴：一小團捲毛
    d.ellipse((1, 34 + y, 9, 42 + y), fill=WOOLL, outline=MOUNT_OUT)
    # 四隻細腿（後面那兩隻顏色深一點）：走路時一前一後
    sw = [-2, 0, 2, 0][i] if move else 0
    for lx, s_, col in ((14, -sw, WOOLD), (40, sw, WOOLD), (20, sw, WOOL), (46, -sw, WOOL)):
        d.polygon([(lx - 2, 50 + y), (lx + 2, 50 + y), (lx + 2 + s_, 60), (lx - 1 + s_, 60)], fill=col, outline=MOUNT_OUT)
        d.rectangle((lx - 1 + s_, 60, lx + 2 + s_, 62), fill=HOOF)
    # 身體：一大團捲毛
    body = (5, 30 + y, 52, 54 + y)
    d.ellipse(body, fill=WOOL, outline=MOUNT_OUT)
    curls(d, (7, 30 + y, 50, 40 + y), 9, WOOLD)
    for cx, cy in ((12, 46), (20, 49), (30, 50), (40, 48), (46, 44)):         # 肚子的捲毛
        d.arc((cx - 2, cy - 2 + y, cx + 2, cy + 2 + y), 0, 180, fill=WOOLD)
    d.ellipse((12, 32 + y, 26, 37 + y), fill=WOOLL)
    # 背上的織毯（角色坐在這裡）：紅底、橘和青綠條紋，兩邊垂流蘇
    d.polygon([(14, 32 + y), (38, 32 + y), (40, 46 + y), (12, 46 + y)], fill=RED, outline=REDD)
    for k, col in enumerate((ORG, TEAL, CRM)):
        yy = 36 + k * 3 + y
        d.line([(13, yy), (39, yy)], fill=col)
    for tx in range(13, 40, 3):
        d.line([(tx, 47 + y), (tx, 48 + y)], fill=CRM)
    neck_head(d)
    neck_head(f)
    return full, front, dy


def mount_sky_whale(state, i):
    """迷你空中鯨（v1.58，飛的）：一隻小小的長春花藍色鯨魚在空中游，肚子是奶油色、有一條一條的摺紋，
    背上點著幾顆黃色小星星斑點，鋪一塊深藍色的星星鞍墊；尾巴往上翹成兩片圓圓的尾鰭，
    游的時候尾鰭上下擺、胸鰭一划一划；停下來時頭頂噴一小撮亮晶晶的水花（原創設計）。
    回傳 (整隻的圖, 前景部件的圖, 這一格往上下移幾格)"""
    BODY, BODYD, BODYL = (124, 152, 222, 255), (92, 116, 196, 255), (168, 192, 240, 255)
    BELLY, BELLYD = (244, 238, 224, 255), (212, 202, 184, 255)
    NAVY, NAVYD, STAR = (52, 62, 120, 255), (30, 36, 80, 255), (250, 214, 90, 255)
    OUTW = (60, 64, 110, 255)
    move = state == "move"
    dy = [0, -1, -2, -1][i] if move else [0, -1][i]
    full, front = _mount_canvas(), _mount_canvas()
    d, f = ImageDraw.Draw(full), ImageDraw.Draw(front)
    y = dy
    flk = [0, -3, 0, 3][i] if move else [0, -1][i]           # 尾鰭上下擺

    def fin(dr):
        """靠近我們這一邊的胸鰭（游的時候一划一划）"""
        tip = [(28, 62), (32, 63), (36, 62), (32, 60)][i] if move else (31, 61)
        dr.polygon([(34, 52 + y), (42, 53 + y), (tip[0], tip[1] + y)], fill=BODYD, outline=OUTW)
        dr.line([(36, 54 + y), (tip[0] + 2, tip[1] + y - 2)], fill=BODY)

    def spout(dr):
        """頭頂噴出來的一小撮水花（停下來的第二格最高；游的時候小小的）"""
        h = (9 if (not move and i == 1) else 4) if (not move or i in (1, 3)) else 0
        if not h:
            return
        bx = 48
        dr.line([(bx, 31 + y), (bx, 31 + y - h)], fill=(170, 220, 250, 255), width=2)
        for dx_, dy_ in ((-3, -h + 1), (3, -h + 1), (-5, -h + 4), (5, -h + 4)):
            dr.point((bx + dx_, 31 + y + dy_), fill=(190, 230, 255, 255))
        dr.point((bx, 31 + y - h - 1), fill=STAR)

    # 尾巴：身體左邊往上翹的尾柄＋兩片圓圓的尾鰭
    d.polygon([(14, 38 + y), (4, 30 + y + flk // 2), (8, 28 + y + flk // 2), (18, 46 + y)], fill=BODY, outline=OUTW)
    d.ellipse((0, 20 + y + flk, 9, 28 + y + flk), fill=BODY, outline=OUTW)
    d.ellipse((6, 18 + y + flk, 15, 26 + y + flk), fill=BODYD, outline=OUTW)
    d.point((4, 23 + y + flk), fill=BODYL)
    # 身體：圓滾滾的，頭在右邊比較大
    d.ellipse((8, 30 + y, 62, 60 + y), fill=BODY, outline=OUTW)
    d.chord((12, 40 + y, 61, 60 + y), 0, 180, fill=BELLY)            # 奶油色的肚子
    for k in range(5):                                             # 肚子的摺紋
        x0 = 22 + k * 7
        d.line([(x0, 52 + y), (x0 + 4, 58 + y)], fill=BELLYD)
    d.arc((8, 30 + y, 62, 60 + y), 0, 180, fill=OUTW)
    d.ellipse((20, 32 + y, 40, 37 + y), fill=BODYL)                  # 背上的亮面
    for sx, sy in ((14, 40), (50, 35), (56, 40), (18, 45)):         # 黃色小星星斑點
        d.point([(sx, sy + y - 1), (sx - 1, sy + y), (sx, sy + y), (sx + 1, sy + y), (sx, sy + y + 1)], fill=STAR)
    # 臉：小眼睛、腮紅、微笑
    blink = not move and i == 1
    if blink:
        d.line([(50, 43 + y), (53, 43 + y)], fill=OUTW)
    else:
        d.rectangle((51, 42 + y, 53, 44 + y), fill=(30, 30, 50, 255))
        d.point((51, 42 + y), fill=WHITE)
    d.ellipse((53, 46 + y, 57, 48 + y), fill=(244, 170, 190, 255))
    d.arc((50, 44 + y, 61, 52 + y), 20, 110, fill=OUTW)
    # 背上的深藍色星星鞍墊（角色坐在這裡）
    d.polygon([(19, 33 + y), (41, 33 + y), (43, 44 + y), (17, 44 + y)], fill=NAVY, outline=NAVYD)
    cx_, cy_ = 30, 38 + y
    d.polygon([(cx_, cy_ - 3), (cx_ + 1, cy_ - 1), (cx_ + 3, cy_ - 1), (cx_ + 1, cy_ + 1), (cx_ + 2, cy_ + 3),
               (cx_, cy_ + 2), (cx_ - 2, cy_ + 3), (cx_ - 1, cy_ + 1), (cx_ - 3, cy_ - 1), (cx_ - 1, cy_ - 1)], fill=STAR)
    for tx in range(19, 42, 3):
        d.point((tx, 45 + y), fill=STAR)
    fin(d)
    spout(d)
    fin(f)
    spout(f)
    return full, front, dy


MOUNTS = [
    # id, 名字, 種類（ground 地上／fly 飛行／water 水上）, seat, rider_dx, rider_scale, 加入日期, 出現方式, 出現方式名稱, 介紹, 畫圖函式
    {"id": "chubby_bunny", "name": "圓滾滾大兔", "kind": "ground", "seat": 40, "rider_dx": -6, "rider_scale": 0.7,
     "added": "2026-12-23", "arrival": "run_in", "arrival_name": "從遠方蹦蹦跳跳跑過來",
     "desc": "奶油色的胖兔子，背上鋪著藍綠色小毯子。走路一蹦一蹦，載著你慢慢散步。",
     "food": ["potato", "berry", "herb"],              # v1.47 坐騎餵食：最愛吃的食材（料理鍋裡的食材）
     "draw": mount_chubby_bunny},
    {"id": "cloud_sheep", "name": "雲朵綿羊", "kind": "fly", "seat": 36, "rider_dx": -6, "rider_scale": 0.68,
     "added": "2026-12-24", "arrival": "cloud_drift", "arrival_name": "雲朵飄過來散開",
     "desc": "身體是一大朵軟綿綿的雲，深灰色的小臉、四隻小短腳懸在下面。載著你在空中慢慢飄，邊走邊掉小雲屑。",
     "food": ["herb", "honey", "berry"],
     "draw": mount_cloud_sheep},
    {"id": "sailboat", "name": "藍白小帆船", "kind": "water", "seat": 50, "rider_dx": -10, "rider_scale": 0.62,
     "added": "2026-12-25", "arrival": "bottle_ship", "arrival_name": "漂流瓶漂過來，小船從瓶子裡變出來",
     "desc": "原木色的小船身配藍白條紋的三角帆，桅杆頂有一面小黃旗。載著你在桌面上划水，船尾留下白色浪花。",
     "food": ["fish", "pineapple", "honey"],
     "draw": mount_sailboat},
    {"id": "snore_turtle", "name": "會打呼的大烏龜", "kind": "ground", "seat": 30, "rider_dx": -6, "rider_scale": 0.64,
     "added": "2026-12-26", "arrival": "egg_hatch", "arrival_name": "從一顆大蛋孵出來",
     "desc": "圓圓的抹茶綠大殼上長著小草和一朵小白花，奶茶色的頭和四隻短短的腳。停下來就閉眼打呼、冒鼻涕泡泡，載著你慢慢散步。",
     "food": ["herb", "berry", "mango"],
     "draw": mount_snore_turtle},
    {"id": "paper_crane", "name": "大紙鶴", "kind": "fly", "seat": 40, "rider_dx": -4, "rider_scale": 0.62,
     "added": "2026-12-27", "arrival": "pop_book", "arrival_name": "從一本攤開的大書裡跳出來",
     "desc": "一張奶油色的大和紙摺成的紙鶴，翅膀上印著水藍色小圓點，頭頂一點紅。載著你在空中慢慢拍翅膀，邊飛邊飄下小紙屑。",
     "food": ["berry", "honey", "pineapple"],
     "draw": mount_paper_crane},
    {"id": "white_goose", "name": "大白鵝", "kind": "water", "seat": 48, "rider_dx": -8, "rider_scale": 0.6,
     "added": "2026-12-28", "arrival": "ripple_leap", "arrival_name": "從水面一圈一圈的藍色波紋裡躍出來",
     "desc": "白白胖胖的大鵝，額頭上一顆小橘包，脖子綁著水藍色小緞帶。載著你在桌面上游泳，脖子一伸一縮，腳掌在水底下划呀划。",
     "food": ["herb", "potato", "pearl"],
     "draw": mount_white_goose},
    {"id": "steam_train", "name": "蒸汽小火車頭", "kind": "ground", "seat": 44, "rider_dx": -12, "rider_scale": 0.6,
     "added": "2026-12-29", "arrival": "rail_track", "arrival_name": "鐵軌一節一節鋪過來，小火車頭沿著軌道開進來",
     "desc": "墨綠色的圓筒車身配金色銅環，車頭一盞圓圓的黃燈、胖胖的黑煙囪，底下三個紅色大輪子。載著你「噗噗」開過桌面，煙一團一團往後飄。",
     "food": ["potato", "mango", "honey"],
     "draw": mount_steam_train},
    {"id": "glow_jelly", "name": "發光水母", "kind": "fly", "seat": 29, "rider_dx": -2, "rider_scale": 0.6,
     "added": "2026-12-30", "arrival": "soap_bubble", "arrival_name": "裝在一顆大肥皂泡裡飄下來，落地「啵」一聲破掉",
     "desc": "淡紫色的大傘軟軟亮亮的，傘上一圈粉紅小花紋、兩顆小眼睛，底下四條觸手上的小光點一閃一閃。載著你在空中慢慢飄，傘一縮一放。",
     "food": ["berry", "pearl", "honey"],
     "draw": mount_glow_jelly},
    {"id": "lotus_boat", "name": "荷葉小舟", "kind": "water", "seat": 48, "rider_dx": -2, "rider_scale": 0.6,
     "added": "2026-12-31", "arrival": "bud_bloom", "arrival_name": "從一朵大花苞裡一片一片開出來",
     "desc": "一大片圓圓的翠綠荷葉當船，葉緣捲起來像船邊，葉面上兩顆小水珠滾來滾去，船尾插著一朵粉紅小荷花。載著你在桌面上慢慢划，後面拖一串小浪花。",
     "food": ["herb", "fish", "pearl"],
     "draw": mount_lotus_boat},
    {"id": "curly_alpaca", "name": "捲毛羊駝", "kind": "ground", "seat": 38, "rider_dx": -6, "rider_scale": 0.64,
     "added": "2027-01-01", "arrival": "tent_pop", "arrival_name": "從一頂小帳篷裡鑽出來",
     "desc": "奶油色的捲捲毛一團一團的，長長的脖子、頭頂一撮蓬蓬的瀏海，背上鋪著紅橘青綠條紋的織毯、兩邊垂著流蘇。載著你慢慢散步，走一步點一下頭，停下來就嚼一嚼。",
     "food": ["herb", "potato", "pineapple"],
     "draw": mount_alpaca},
    {"id": "sky_whale", "name": "迷你空中鯨", "kind": "fly", "seat": 40, "rider_dx": -4, "rider_scale": 0.6,
     "added": "2027-01-02", "arrival": "star_fall", "arrival_name": "跟著一串流星落下來，最後一顆變成坐騎",
     "desc": "一隻小小的長春花藍色鯨魚，肚子是奶油色的摺紋，背上點著黃色小星星、鋪一塊深藍色的星星鞍墊。載著你在空中慢慢游，尾鰭上下擺，停下來就從頭頂噴一小撮亮晶晶的水花。",
     "food": ["fish", "berry", "pearl"],
     "draw": mount_sky_whale},
]
MOUNT_FRAMES = {"idle": 2, "move": 4}


def mount_layers(m, state, i):
    """整隻坐騎 → (後面那層, 前面那層, 這一格往上下移幾格)。前面那層＝前景部件＋角色腿上那一截身體"""
    full, parts, dy = m["draw"](state, i)
    cut = m["seat"] - 4 + dy                     # 角色腳底附近往下的身體蓋在角色前面（看起來坐進毯子裡）
    front = _mount_canvas()
    front.paste(full.crop((0, cut, N, N)), (0, cut))
    front.alpha_composite(parts)
    return full, front, dy


def make_mounts(folder):
    """畫每一隻坐騎，寫 catalog.json（寵物的坐騎圖鑑、送坐騎都看這個）"""
    os.makedirs(folder, exist_ok=True)
    catalog = []
    for m in MOUNTS:
        sub = f"{folder}/{m['id']}"
        os.makedirs(sub, exist_ok=True)
        bob = {}
        for st, n in MOUNT_FRAMES.items():
            bob[st] = []
            for k in range(n):
                back, front, dy = mount_layers(m, st, k)
                back.save(f"{sub}/{st}_back_{k}.png")
                front.save(f"{sub}/{st}_front_{k}.png")
                bob[st].append(dy)
        entry = {k: v for k, v in m.items() if k != "draw"}
        entry["ride"] = N - m["seat"]             # 騎乘高度：角色離地面幾格
        entry["frames"] = dict(MOUNT_FRAMES)
        entry["bob"] = bob
        catalog.append(entry)
    with open(f"{folder}/catalog.json", "w", encoding="utf-8") as fh:
        json.dump(catalog, fh, ensure_ascii=False, indent=1)


FRAMES = {"idle": 4, "walk": 4, "sleep": 2, "drag": 2, "fall": 2, "happy": 4, "cheer": 2}

# 角色專屬動作：(id, 選單名稱, 格數, 每格停幾個 tick(30 FPS), 只播一次)
ACTIONS = {
    "gecko": [("tongue", "吐舌頭舔舔嘴", 4, 6, False),
              ("tail_wiggle", "甩尾巴（發現蟋蟀）", 4, 3, False),
              ("shed", "蛻皮（再把舊皮吃掉）", 4, 16, True),
              ("bask", "趴在暖燈下曬暖暖", 4, 16, False),
              ("hide", "躲在石頭後面偷看", 4, 14, False),
              ("yawn", "打一個大哈欠", 4, 12, True),
              ("hunt", "撲蟋蟀", 4, 12, True),
              ("drink", "在小水盆喝水", 4, 10, False),
              ("eyeblink", "慢慢眨眼（有眼皮喔）", 4, 10, True),          # v1.40
              ("chirp", "小聲叫「嘰」", 4, 8, True),
              ("tongue_tap", "用舌頭點地探索", 4, 9, False),
              ("tail_sway", "尾巴放鬆慢慢擺", 4, 14, False),
              ("dig", "挖墊材扒扒", 4, 5, False),
              ("warm_rock", "趴在暖石頭上肚子取暖", 4, 16, False),       # v1.47
              ("bug_watch", "抬頭看小飛蟲", 4, 10, False),
              ("shake", "抖抖身體甩灰塵", 4, 3, False),
              ("lick_drop", "舔葉子滴下來的水", 4, 12, True),
              ("mealworm", "吃麵包蟲嚼嚼", 4, 12, True),
              ("stalk", "狩獵前壓低身體、尾巴尖抖抖", 4, 4, False),     # v1.50
              ("moss_nap", "窩在苔蘚上睡覺（白天）", 4, 18, False),
              ("wipe_mouth", "用前腳擦擦嘴巴", 4, 10, True),
              ("log_climb", "慢慢爬上小木頭再爬下來", 4, 16, True),
              ("moon_gaze", "晚上坐著看月亮", 4, 18, False),
              ("tail_pillow", "把胖尾巴捲到前面抱著打盹", 4, 18, False),     # v1.51
              ("puddle_look", "在小水坑邊看自己的倒影", 4, 14, True),
              ("firefly_watch", "看螢火蟲飛過去", 4, 12, False),
              ("firefly_tail", "螢火蟲停在尾巴上，回頭看一眼", 4, 14, True),     # v1.52
              ("cricket_sniff", "聞到蟋蟀味道，舌頭一直點", 4, 6, False),
              ("dig_peek", "挖一個小土堆躲進去偷看", 4, 16, True),
              ("firefly_head", "螢火蟲停在頭上，眼睛往上看", 4, 14, True),     # v1.53
              ("dig_out", "從土堆裡鑽出來抖抖土", 4, 12, True),
              ("heat_pack", "冬天窩在暖暖包旁邊，尾巴捲起來", 4, 18, False),
              ("rain_window", "看雨滴打在小窗戶上", 4, 18, False),             # v1.54
              ("cricket_content", "吃飽蟋蟀，滿足地閉眼抖尾巴", 4, 14, True),
              ("goose_sniff", "聞一聞小白鵝玩偶，嚇一跳", 4, 14, True),
              ("train_tongue", "用舌頭點一點小火車玩偶的煙囪", 4, 14, True),   # v1.55
              ("night_patrol", "晚上精神好，在小石頭之間巡邏", 4, 8, False),
              ("rain_door", "下雨天躲在小屋門口看雨", 4, 16, False),
              ("jelly_gaze", "抬頭看水母玩偶的小光點", 4, 16, False),        # v1.56
              ("lotus_watch", "趴在池子邊看荷花慢慢開", 4, 18, True),
              ("leaf_shade", "白天太亮，頂一片小荷葉遮光打盹", 4, 18, False),
              ("drop_lick", "舔荷葉上的水珠喝水", 4, 14, True),             # v1.57
              ("bug_wait", "晚上在荷花旁邊等小飛蟲", 4, 14, True),
              ("wool_wrap", "冬天怕冷，裹著羊駝毛毯取暖", 4, 18, False),
              ("tent_nap", "白天鑽進小帳篷睡覺，只露出尾巴", 4, 18, False),   # v1.58
              ("alpaca_plush", "趴在羊駝玩偶的捲毛上取暖", 4, 18, False),
              ("star_watch", "晚上抬頭看流星劃過去", 4, 14, True)],
    "cat":   [("groom", "舔爪子洗臉", 4, 7, False),
              ("stretch", "伸懶腰打哈欠", 4, 12, True),
              ("knead", "踩踩（呼嚕呼嚕）", 4, 6, False),
              ("loaf", "香箱坐", 4, 18, False),
              ("belly", "翻肚子要摸摸", 4, 9, False),
              ("box", "鑽進紙箱", 4, 20, True),
              ("scratch", "磨爪子", 4, 6, False),
              ("puff", "嚇一跳炸毛", 4, 9, True),
              ("slowblink", "慢慢眨眼（喜歡你）", 4, 14, True),
              ("zoomies", "暴衝（跑跑跑）", 4, 3, False),                # v1.40
              ("chatter", "看到小鳥咔咔叫", 4, 5, False),
              ("rub", "蹭蹭", 4, 8, False),
              ("window", "看窗外發呆", 4, 18, False),
              ("gift_mouse", "叼毛線老鼠來送你", 4, 12, True),
              ("butterfly", "撲蝴蝶", 4, 8, True),                       # v1.47
              ("paper_bag", "坐在紙袋上", 4, 16, False),
              ("cat_yawn", "打哈欠露出小尖牙", 4, 12, True),
              ("tail_chase", "追自己的尾巴轉圈", 4, 4, False),
              ("curtain", "躲在窗簾後面只露尾巴", 4, 16, False),
              ("feather", "盯著飄下來的羽毛", 4, 12, False),           # v1.50
              ("tail_wrap", "坐好用尾巴圍住前腳", 4, 18, False),
              ("yarn_paw", "伸爪子勾毛線球", 4, 8, False),
              ("blep", "舔毛到一半舌頭忘了收", 4, 16, True),
              ("push_cup", "把桌上的小杯子推下去", 4, 14, True),
              ("teaser", "拍打垂下來的逗貓棒", 4, 7, False),             # v1.51
              ("mirror_hiss", "對鏡子裡的自己哈氣", 4, 12, True),
              ("fish_snack", "叼著小魚乾跑過去", 4, 5, False),
              ("hide_snack", "把小魚乾藏進紙箱，回頭確認", 4, 14, True),       # v1.52
              ("stocking", "躲在聖誕襪裡只露頭", 4, 16, False),
              ("laptop_nap", "窩在暖暖的小筆電上睡覺", 4, 18, False),
              ("snow_window", "坐在窗台上看下雪", 4, 18, False),              # v1.53
              ("stocking_bell", "從聖誕襪裡鑽出來，叼一顆小鈴鐺", 4, 14, True),
              ("door_wait", "蹲在門口等你，尾巴左右甩", 4, 10, False),
              ("snow_pat", "拍打窗戶上的雪花", 4, 8, False),                  # v1.54
              ("bell_run", "叼著小鈴鐺跑來跑去", 4, 5, False),
              ("door_greet", "門打開了，開心地跳起來迎接你", 4, 14, True),
              ("bag_dive", "在紙袋裡鑽來鑽去", 4, 14, True),                 # v1.55
              ("train_startle", "小火車玩偶冒煙，嚇一跳", 4, 14, True),
              ("teaser_tired", "逗貓棒玩累了，坐下來喘氣", 4, 12, False),
              ("jelly_paw", "用前腳拍水母玩偶的觸手", 4, 8, False),          # v1.56
              ("shadow_chase", "追著自己的影子轉圈圈", 4, 5, False),
              ("laptop_wake", "窩筆電睡到一半被螢幕光照醒", 4, 16, True),
              ("popper_startle", "被拉炮的聲音嚇一跳", 4, 12, True),          # v1.57
              ("lotus_paddle", "趴在池子邊用前腳撥水", 4, 10, False),
              ("boat_breeze", "坐在小帆船頭吹海風", 4, 16, False),
              ("tent_tail", "鑽進帳篷門簾裡，只露出尾巴甩來甩去", 4, 8, False),   # v1.58
              ("bubble_swat", "跳起來拍飄過去的肥皂泡", 4, 10, True),
              ("yarn_push", "把毛線球從桌上推下去，看著它掉", 4, 14, True)],
    "tooth": [("brush", "刷牙", 4, 4, False),
              ("shine", "閃亮亮", 4, 5, False),
              ("shiver", "看到糖果發抖", 4, 2, False),
              ("floss", "用牙線清牙縫", 4, 8, False),
              ("gargle", "漱口咕嚕咕嚕", 4, 14, True),
              ("mirror", "照鏡子", 4, 12, False),
              ("apple", "啃蘋果", 4, 14, True),
              ("fluoride", "塗氟亮晶晶", 4, 12, True),
              ("milk", "喝牛奶補鈣", 4, 12, True),                       # v1.40
              ("brrr", "吃到冰的發抖", 4, 3, False),
              ("dentist", "看牙醫張大嘴巴", 4, 14, False),
              ("rope", "用牙線跳繩", 4, 5, False),
              ("braces", "戴牙套亮晶晶", 4, 10, False),
              ("gum", "嚼無糖口香糖吹泡泡", 4, 12, True),                # v1.47
              ("cup_hat", "漱口杯當帽子", 4, 10, False),
              ("brush_sword", "拿牙刷當劍揮一揮", 4, 8, True),
              ("floss_count", "數牙線還剩多少", 4, 14, True),
              ("abacus", "打小算盤數牙齒", 4, 10, False),
              ("floss_swing", "用牙線盪鞦韆", 4, 8, False),            # v1.50
              ("cheese", "吃一小塊起司", 4, 12, True),
              ("water_cup", "喝白開水沖一沖", 4, 12, True),
              ("sunbathe", "戴小墨鏡曬太陽", 4, 16, False),
              ("chased", "被蛀牙蟲追著跑", 4, 4, False),
              ("dumbbell", "舉小啞鈴（鈣質很多）", 4, 10, False),           # v1.51
              ("star_count", "晚上不睡覺數星星", 4, 16, False),
              ("harmonica", "吹原創的小口琴", 4, 9, False),
              ("floss_fish", "用牙線釣魚", 4, 14, True),                      # v1.52
              ("bubble_bath", "在小浴缸裡泡泡澡", 4, 14, False),
              ("tug_war", "跟小蛀牙蟲拔河", 4, 12, True),
              ("magnify_check", "拿放大鏡檢查有沒有蛀牙", 4, 14, True),         # v1.53
              ("towel_dry", "泡完澡用小毛巾擦乾", 4, 8, True),
              ("fish_release", "把小魚放回漱口杯，揮手說再見", 4, 14, True),
              ("apple_bite", "咬一口蘋果，咔嚓", 4, 14, True),                # v1.54
              ("magnify_bug", "放大鏡看到小蛀牙蟲，嚇一跳", 4, 14, True),
              ("towel_cape", "毛巾披在頭上當斗篷跑兩步", 4, 6, False),
              ("harmonica_bow", "口琴吹完鞠一個躬", 4, 14, True),             # v1.55
              ("apple_floss", "吃完蘋果拿牙線清一清", 4, 12, True),
              ("fish_feed", "在漱口杯旁邊餵小魚", 4, 12, False),
              ("floss_dive", "牙線當跳水板，噗通跳進漱口杯", 4, 12, True),   # v1.56
              ("mirror_smile", "對著鏡子練習微笑，叮一下", 4, 14, True),
              ("brush_train", "用小刷子把小火車玩偶刷亮亮", 4, 10, False),
              ("cup_backstroke", "泡在漱口杯裡游仰式", 4, 10, False),        # v1.57
              ("party_blower", "戴派對帽吹紙捲笛", 4, 10, True),
              ("peace_photo", "對著小相機比 YA 拍照", 4, 14, True),
              ("cocoa_wipe", "喝熱可可留下奶泡鬍子，趕快擦乾淨", 4, 14, True),   # v1.58
              ("snow_steps", "戴羊駝毛線帽在雪地上踩腳印", 4, 8, False),
              ("star_wish", "對著流星雙手合十許願", 4, 16, True)],
}

# v1.28 日常動作：三個角色都有（參考 Shimeji、VPet 這類桌面寵物和遊戲角色的待機動作）
# 齒不睡覺，所以「躺下來睡午覺」換成「躺著放空聽歌」
DAILY_ACTIONS = [("chair", "坐椅子翹腳", 4, 12, False),
                 ("nap", "躺下來睡午覺", 4, 16, False),
                 ("read", "坐著看書", 4, 18, False),
                 ("dance", "扭來扭去跳舞", 4, 6, False),
                 ("wave", "揮手打招呼", 4, 7, False),
                 ("sneeze", "打噴嚏", 4, 10, True),
                 ("think", "托著下巴想事情", 4, 20, True),
                 ("exercise", "開合跳做體操", 4, 7, False),
                 ("look", "東張西望", 4, 14, False),
                 ("doze", "坐著打瞌睡點頭", 4, 16, False),        # v1.30
                 ("tea", "坐椅子喝熱茶", 4, 16, False),
                 ("bento", "坐著吃便當", 4, 14, False),            # v1.51
                 ("water_plant", "澆一盆小盆栽", 4, 14, True),
                 ("clap", "拍拍手", 4, 6, False),                 # v1.52
                 ("thumbs_up", "比一個讚", 4, 12, True),
                 ("umbrella_spin", "撐小紙傘轉圈圈", 4, 8, False),       # v1.53
                 ("kite", "放一隻小風箏", 4, 8, False),
                 ("umbrella_shake", "收傘甩甩水", 4, 8, True),              # v1.54
                 ("bubble_wand", "拿泡泡棒吹泡泡", 4, 12, False),
                 ("bubble_poke", "戳破最後一顆泡泡", 4, 12, True),          # v1.55
                 ("camera_snap", "拿小相機幫你拍照，喀嚓", 4, 12, True),
                 ("hula_hoop", "轉呼拉圈", 4, 5, False),                  # v1.56
                 ("paint_easel", "在小畫板上畫畫，秀給你看", 4, 16, True),
                 ("popper_pull", "拉一下派對拉炮，紙花噴出來", 4, 12, True),   # v1.57
                 ("jump_rope", "跳繩", 4, 6, False),
                 ("roast_mallow", "蹲在小營火旁邊烤棉花糖", 4, 16, True),   # v1.58
                 ("warmup", "做伸展操", 4, 12, False)]
DAILY_SWAP = {"tooth": {"nap": ("lounge", "躺著放空聽歌"), "doze": ("zone", "坐著放空發呆")}}
# 會一直重複播的動作要播幾秒（沒寫的照格數算）
ACTION_SECS = {"chair": 10, "nap": 14, "lounge": 10, "read": 10, "dance": 5, "wave": 3, "exercise": 5,
               "bask": 10, "hide": 7, "loaf": 12, "belly": 6, "scratch": 4, "floss": 5, "mirror": 5,
               "doze": 8, "zone": 7, "tea": 8, "drink": 5,
               "tongue_tap": 5, "tail_sway": 7, "dig": 4, "zoomies": 3, "chatter": 4, "rub": 4, "window": 10,
               "brrr": 3, "dentist": 6, "rope": 5, "braces": 5,
               "warm_rock": 10, "bug_watch": 5, "shake": 2, "paper_bag": 8, "tail_chase": 3, "curtain": 7,
               "cup_hat": 5, "abacus": 5,
               "stalk": 3, "moss_nap": 10, "moon_gaze": 8, "feather": 5, "tail_wrap": 8, "yarn_paw": 4,
               "floss_swing": 5, "sunbathe": 8, "chased": 3,
               "tail_pillow": 10, "firefly_watch": 5, "teaser": 4, "fish_snack": 3, "dumbbell": 5, "star_count": 8,
               "harmonica": 5, "bento": 8,
               "cricket_sniff": 4, "stocking": 8, "laptop_nap": 10, "bubble_bath": 8, "clap": 3,
               "heat_pack": 10, "snow_window": 10, "door_wait": 6, "umbrella_spin": 5, "kite": 5,
               "rain_window": 10, "snow_pat": 5, "bell_run": 4, "towel_cape": 4, "bubble_wand": 6,
               "night_patrol": 6, "rain_door": 10, "teaser_tired": 6, "fish_feed": 6,
               "jelly_gaze": 7, "leaf_shade": 10, "jelly_paw": 4, "shadow_chase": 3, "brush_train": 5, "hula_hoop": 4,
               "wool_wrap": 10, "lotus_paddle": 5, "boat_breeze": 8, "cup_backstroke": 5, "jump_rope": 4,
               "tent_nap": 12, "alpaca_plush": 10, "tent_tail": 5, "snow_steps": 5, "warmup": 5}
ACTION_ZZZ = {"nap": (22, 14)}        # 這些動作頭上要飄 z（程式畫，跟睡覺一樣）
TAG_COLOR = {"gecko": COLLAR, "cat": COLLAR_CAT, "tooth": TCOL}


def all_actions(species):
    """這個角色的全部動作：自己的招牌動作＋日常動作"""
    acts = [(a, lb, n, h, o, False) for a, lb, n, h, o in ACTIONS[species]]
    for a, lb, n, h, o in DAILY_ACTIONS:
        a, lb = DAILY_SWAP.get(species, {}).get(a, (a, lb))
        acts.append((a, lb, n, h, o, True))
    return acts


def tag_after(img, species, dy):
    """項圈（名字）這一格還看得到嗎？看不到 → None；整隻左右移過 → 名字跟著移"""
    x, y, w, h = TOOTH_BAND if species == "tooth" else COLLAR_RECT
    if FRAME_INFO.get("rot"):
        return None
    x += FRAME_INFO.get("shift", 0)
    col, px, hit = TAG_COLOR[species], img.load(), 0
    for yy in range(y + dy, y + dy + h):
        for xx in range(x, x + w):
            if 0 <= xx < N and 0 <= yy < N and px[xx, yy] == col:
                hit += 1
    if hit < w * h * 0.55:
        return None
    return [x, y, w, h]

if __name__ == "__main__":
    out = sys.argv[1]
    for species in ("gecko", "cat", "tooth"):
        meta = {"size": [N, N], "tag": list(TOOTH_BAND if species == "tooth" else COLLAR_RECT), "tag_font": 0.85,
                "tag_color": [255, 236, 205], "zzz": list(ZZZ_PT), "dy": {}, "anchors": {}}
        if species == "tooth":
            meta.update({"zzz": None, "sleep_is_spin": True, "tag_frames": {}})
        meta["actions"] = []
        for a, lb, n, h, o, daily in all_actions(species):
            info = {"id": a, "label": lb, "frames": n, "hold": h, "once": o}
            if a in ACTION_SECS:
                info["secs"] = ACTION_SECS[a]
            if a in ACTION_ZZZ:
                info["zzz"] = list(ACTION_ZZZ[a])
            if daily:
                info["daily"] = True
            meta["actions"].append(info)
        meta.setdefault("tag_frames", {})
        meta["rot"] = {}
        for acc in ("base", "overear", "wired"):
            for outfit in OUTFITS:
                folder = f"{out}/{species}/" + (acc if outfit == "none" else f"{acc}_{outfit}")
                os.makedirs(folder, exist_ok=True)
                for st, n in FRAMES.items():
                    if species == "tooth" and st == "sleep":
                        for k, (img, anchors, tag) in enumerate(spin_frames(acc, outfit)):
                            img.save(f"{folder}/sleep_{k}.png")
                            meta["dy"][f"sleep_{k}"] = 0
                            meta["anchors"][f"sleep_{k}"] = anchors
                            meta["tag_frames"][f"sleep_{k}"] = tag
                        continue
                    for k in range(n):
                        img, dy, anchors = gecko(st, k, acc, outfit, species)
                        img.save(f"{folder}/{st}_{k}.png")
                        meta["dy"][f"{st}_{k}"] = dy
                        meta["anchors"][f"{st}_{k}"] = anchors
                for st, _label, n, _hold, _once, _daily in all_actions(species):
                    for k in range(n):
                        img, dy, anchors = gecko(st, k, acc, outfit, species)
                        img.save(f"{folder}/{st}_{k}.png")
                        key = f"{st}_{k}"
                        meta["dy"][key] = dy
                        meta["anchors"][key] = anchors
                        if FRAME_INFO.get("rot"):
                            meta["rot"][key] = FRAME_INFO["rot"]
                        if acc == "base" and outfit == "none":       # 名字的位置照最基本的造型算
                            tag = tag_after(img, species, dy)
                            if tag != list(meta["tag"]):
                                meta["tag_frames"][key] = tag
        with open(f"{out}/{species}/meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=1)
    make_chest(f"{out}/items")
    make_egg(f"{out}/items")
    make_gift(f"{out}/items")
    make_capsule(f"{out}/items")
    make_adventure_items(f"{out}/items")
    make_adventure3_items(f"{out}/items")
    make_accessories(f"{out}/accessories")
    make_mounts(f"{out}/mounts")
