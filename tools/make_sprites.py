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
import json, sys, os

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
OUTFITS = ("none", "short", "long", "cloak", "ranger", "snow")
SLEEVE = {"short": TEE, "long": KNIT, "cloak": LINEN, "ranger": KHAKI, "snow": COAT}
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
    sway = i % 2 if state in ("drag", "shiver") else 0

    Y = lambda y: y + dy
    F = lambda y: y + fdy

    # ---------- tail (fat, ringed, out to the left, behind the body) ----------
    ty = tail_dy
    T = Y if fdy else (lambda y: y)
    if cat:
        # long black tail curling up on the left
        pts = [(24, Y(50)), (16, Y(51) + ty), (10, Y(47) + ty), (7, Y(40) + ty), (8, Y(33) + ty), (11, Y(29) + ty)]
        d.line(pts, fill=CB, width=5, joint="curve")
        d.ellipse((8, Y(27) + ty, 14, Y(32) + ty), fill=CB)
        d.line([(9, Y(41) + ty), (9, Y(35) + ty)], fill=CBL)
    if not cat and not tooth:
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
    if not tex and not tooth and outfit == "cloak":
        d.polygon([(18, Y(33)), (46, Y(33)), (52, Y(56)), (12, Y(56))], fill=CAPE)
        d.line([(12, Y(56)), (52, Y(56))], fill=CAPED)
        d.line([(13, Y(54)), (17, Y(36))], fill=CAPEL)            # 內襯從邊邊露出來
        d.line([(51, Y(54)), (47, Y(36))], fill=CAPEL)
    if not tex and not tooth and outfit == "ranger":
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
        if tooth:                                   # two round root-feet
            if kind == "sit":
                d.ellipse((x - 9 + side, Y(48), x + 9 + side, Y(58)), fill=TW)
                return
            foot_y = {"stand": F(62), "lift": F(59), "tuck": Y(58), "dangle": Y(62),
                      "spread": Y(61)}.get(kind, F(62))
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
        elif kind == "tuck":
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

    lk = {"liftL": ("lift", "stand"), "liftR": ("stand", "lift")}.get(legs, (legs, legs))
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
        sm.rectangle((0, Y(51), N, N), fill=0)                 # shirt ends above the hips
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
    elif outfit in ("cloak", "ranger", "snow"):
        L, R = (4, 60) if tooth else (18, 46)          # 身體左右邊
        hem = 54 if outfit == "snow" else 51           # 毛裘比較長
        smask = Image.new("L", (N, N), 0)
        sm = ImageDraw.Draw(smask)
        if tooth:
            smask.paste(bmask, (0, 0))
            sm.rectangle((0, 0, N, Y(34)), fill=0)
        else:
            sm.ellipse(body_box, fill=255)
        sm.rectangle((0, Y(hem), N, N), fill=0)
        main = {"cloak": LINEN, "ranger": LEATH, "snow": COAT}[outfit]
        cloth = Image.new("RGBA", (N, N), main)
        cd = ImageDraw.Draw(cloth)
        cd.line([(0, Y(hem - 1)), (N, Y(hem - 1))], fill={"cloak": LINEND, "ranger": LEATHD, "snow": COATD}[outfit])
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
        else:                                          # 毛領、下擺毛邊
            for x in range(L + 6 if tooth else 21, (R - 5 if tooth else 44), 3):
                d.ellipse((x - 2, Y(35), x + 2, Y(39)), fill=FUR)
                d.point((x, Y(38)), fill=FURD)
            for x in range(L + 6 if tooth else 22, (R - 5 if tooth else 43), 3):
                d.ellipse((x - 2, Y(hem - 3), x + 2, Y(hem + 1)), fill=FUR)
                d.point((x + 1, Y(hem)), fill=FURD)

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
          my = Y(27)
          if eyes == "happy" or mouth == "tongue":                 # big open smile with pink inside
              d.polygon([(25, my - 1), (39, my - 1), (36, my + 4), (32, my + 6), (28, my + 4)], fill=TEYE)
              d.polygon([(27, my + 1), (37, my + 1), (35, my + 4), (32, my + 5), (29, my + 4)], fill=(240, 150, 180, 255))
          elif mouth == "smile":
              d.line([(29, my), (30, my + 1), (34, my + 1), (35, my)], fill=TEYE)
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

        d.point([(30, Y(23)), (34, Y(23))], fill=OUT)        # nostrils
        d.rectangle((16, Y(24), 18, Y(25)), fill=BLUSH)
        d.rectangle((46, Y(24), 48, Y(25)), fill=BLUSH)
        my = Y(27)
        if mouth in ("smile", "tongue", "lick1", "lick2", "chew"):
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
        if cat:                                                 # 手臂比身體亮一點、外框更黑，黑貓的手才看得到
            outlined_line(d, [s, e, h], CARM, 3, OUT_CAT)
        else:
            outlined_line(d, [s, e, h], TW if tooth else FOOT, 4 if tooth else 3)
        hx, hy = h
        if kind == "brush":                                     # 牙刷：粉紅握把＋白色刷頭（刷頭貼在身上）
            outlined_line(d, [(hx + 1, hy + 1), (hx - 7, hy - 2)], (240, 120, 150, 255), 2)
            d.rectangle((hx - 12, hy - 5, hx - 6, hy - 2), fill=OUT)
            d.rectangle((hx - 11, hy - 4, hx - 7, hy - 3), fill=WHITE)
            d.line([(hx - 11, hy - 5), (hx - 7, hy - 5)], fill=(150, 210, 240, 255))
        if cat and (kind.startswith("groom") or kind.startswith("knead")):
            d.ellipse((hx - 2, hy - 2, hx + 2, hy + 2), fill=CW, outline=OUT_CAT)   # 白色肉球手（有外框）
        elif cat:
            d.ellipse((hx - 1, hy - 1, hx + 1, hy + 1), fill=CW)        # white paw
        d.point([(hx - 1, hy + 1), (hx + 1, hy + 1), (hx + side, hy - 1)], fill=PAW)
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
        elif outfit in ("cloak", "snow"):                       # 長袖（毛裘有毛毛袖口）
            wrist = (e[0] + (h[0] - e[0]) * 2 // 3, e[1] + (h[1] - e[1]) * 2 // 3)
            outlined_line(d, [s, e, wrist], SLEEVE[outfit], 3)
            if outfit == "snow":
                d.ellipse((wrist[0] - 2, wrist[1] - 2, wrist[0] + 2, wrist[1] + 2), fill=FUR)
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
        d.line([(32, Y(41)), (33, Y(50)), (42, Y(56)), (50, bottom)], fill=CABLE)
        d.rectangle((50, bottom - 1, 52, bottom), fill=CABLED)          # plug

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
    if cat:
        wd = ImageDraw.Draw(res)
        for y0, y1 in ((Y(26), Y(25)), (Y(28), Y(29))):
            wd.line([(20, y0), (11, y1)], fill=WHISK)
            wd.line([(44, y0), (53, y1)], fill=WHISK)
    res = action_effects(res, state, i, Y, anchors, cat, tooth)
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


def action_effects(res, state, i, Y, anchors, cat, tooth):
    """畫在外框外面的特效（星星、泡泡、汗滴…）"""
    fx = ImageDraw.Draw(res)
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
    return res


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


EVENT_ONLY = {"santa_hat", "red_envelope"}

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
        added = old.get(aid, {}).get("added", "2026-12-21")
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


INGREDIENT_ART = {"mushroom": ing_mushroom, "berry": ing_berry, "herb": ing_herb, "fish": ing_fish,
                  "honey": ing_honey, "potato": ing_potato, "cricket": ing_cricket,
                  "mango": ing_mango, "pineapple": ing_pineapple, "pearl": ing_pearl}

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


FRAMES = {"idle": 4, "walk": 4, "sleep": 2, "drag": 2, "fall": 2, "happy": 4, "cheer": 2}

# 角色專屬動作：(id, 選單名稱, 格數, 每格停幾個 tick(30 FPS), 只播一次)
ACTIONS = {
    "gecko": [("tongue", "吐舌頭舔舔嘴", 4, 6, False),
              ("tail_wiggle", "甩尾巴（發現蟋蟀）", 4, 3, False),
              ("shed", "蛻皮（再把舊皮吃掉）", 4, 16, True)],
    "cat":   [("groom", "舔爪子洗臉", 4, 7, False),
              ("stretch", "伸懶腰打哈欠", 4, 12, True),
              ("knead", "踩踩（呼嚕呼嚕）", 4, 6, False)],
    "tooth": [("brush", "刷牙", 4, 4, False),
              ("shine", "閃亮亮", 4, 5, False),
              ("shiver", "看到糖果發抖", 4, 2, False)],
}

if __name__ == "__main__":
    out = sys.argv[1]
    for species in ("gecko", "cat", "tooth"):
        meta = {"size": [N, N], "tag": list(TOOTH_BAND if species == "tooth" else COLLAR_RECT), "tag_font": 0.85,
                "tag_color": [255, 236, 205], "zzz": list(ZZZ_PT), "dy": {}, "anchors": {}}
        if species == "tooth":
            meta.update({"zzz": None, "sleep_is_spin": True, "tag_frames": {}})
        meta["actions"] = [{"id": a, "label": lb, "frames": n, "hold": h, "once": o}
                           for a, lb, n, h, o in ACTIONS[species]]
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
                for st, _label, n, _hold, _once in ACTIONS[species]:
                    for k in range(n):
                        img, dy, anchors = gecko(st, k, acc, outfit, species)
                        img.save(f"{folder}/{st}_{k}.png")
                        meta["dy"][f"{st}_{k}"] = dy
                        meta["anchors"][f"{st}_{k}"] = anchors
        with open(f"{out}/{species}/meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=1)
    make_chest(f"{out}/items")
    make_egg(f"{out}/items")
    make_gift(f"{out}/items")
    make_capsule(f"{out}/items")
    make_adventure_items(f"{out}/items")
    make_adventure3_items(f"{out}/items")
    make_accessories(f"{out}/accessories")
