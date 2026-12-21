"""
Pixel-art desktop pets, front-facing, standing upright (64x64). Original designs based on the user's own pets:
  gecko  大蛇丸 — fat-tailed gecko (pink-lavender, brown bands, ringed fat tail)
  cat    小咪   — black-and-white tuxedo cat (yellow-green eyes, white muzzle/chest/paws)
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
WHISK = (214, 214, 222, 255)

GROUND = 62
COLLAR_RECT = (21, 31, 23, 5)
ZZZ_PT = (46, 6)


def outlined_line(d, pts, color, width):
    d.line(pts, fill=OUT, width=width + 2)
    d.line(pts, fill=color, width=width)


def gecko(state, i, acc, outfit="none", species="gecko"):
    cat = species == "cat"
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
    sway = i % 2 if state == "drag" else 0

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
    if not cat:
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

    # ---------- legs ----------
    LEG = CB if cat else FOOT
    PAW = CW if cat else FOOT

    def leg(x, kind, side):
        top = Y(52)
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
    leg(26, lk[0], -1)
    leg(38, lk[1], +1)

    # ---------- body ----------
    b = breathe
    body_box = (18 - b, Y(30), 46 + b, Y(57))
    bmask = Image.new("L", (N, N), 0)
    ImageDraw.Draw(bmask).ellipse(body_box, fill=255)
    pat = Image.new("RGBA", (N, N), CB if cat else BASE)
    pd = ImageDraw.Draw(pat)
    if cat:
        pd.ellipse((21, Y(33), 29, Y(40)), fill=CBL)    # soft shine on black fur
    if not cat:
      pass
    # brown bands down both sides with white dotted patches (like the photos)
    if not cat:
      pd.rectangle((0, 0, 23, N), fill=BAND)
      pd.rectangle((41, 0, N, N), fill=BAND)
      pd.ellipse((16, Y(38), 24, Y(46)), fill=LIGHT)
      pd.ellipse((40, Y(40), 48, Y(48)), fill=LIGHT)
      pd.ellipse((17, Y(48), 24, Y(54)), fill=LIGHT)
      for x, yy in ((19, 41), (21, 44), (18, 50), (21, 52), (43, 43), (45, 46), (42, 51), (44, 36), (20, 35)):
          pd.point((x, Y(yy)), fill=DOT)
    im.paste(pat, (0, 0), bmask)
    d = ImageDraw.Draw(im)
    if cat:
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

    if cat:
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

        d.point([(30, Y(23)), (34, Y(23))], fill=OUT)        # nostrils
        d.rectangle((16, Y(24), 18, Y(25)), fill=BLUSH)
        d.rectangle((46, Y(24), 48, Y(25)), fill=BLUSH)
        my = Y(27)
        if mouth in ("smile", "tongue"):
            # wide gecko smile
            d.line([(23, my), (25, my + 1), (39, my + 1), (41, my)], fill=OUT)
            d.point([(22, my - 1), (42, my - 1)], fill=OUT)
            if mouth == "tongue":
                d.rectangle((31, my + 2, 33, my + 3), fill=PINKM)
        else:
            d.ellipse((30, my - 1, 34, my + 2), fill=OUT)

    # ---------- collar (name printed on it at runtime) ----------
    cx, cy, cw, ch = COLLAR_RECT
    d.rounded_rectangle((cx, Y(cy), cx + cw - 1, Y(cy) + ch - 1), radius=2, fill=COLLAR_CAT if cat else COLLAR)
    d.line([(cx + 1, Y(cy) + ch - 1), (cx + cw - 2, Y(cy) + ch - 1)], fill=COLLARD_CAT if cat else COLLARD)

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
        outlined_line(d, [s, e, h], CB if cat else FOOT, 3)
        hx, hy = h
        if cat:
            d.ellipse((hx - 1, hy - 1, hx + 1, hy + 1), fill=CW)            # white paw
        d.point([(hx - 1, hy + 1), (hx + 1, hy + 1), (hx + side, hy - 1)], fill=PAW)
        if outfit == "short":                                   # short sleeve over the shoulder
            mid = ((s[0] + e[0]) // 2, (s[1] + e[1]) // 2)
            outlined_line(d, [s, mid], TEE, 4)
        elif outfit == "long":                                  # long sleeve down to the wrist
            wrist = (e[0] + (h[0] - e[0]) * 2 // 3, e[1] + (h[1] - e[1]) * 2 // 3)
            outlined_line(d, [s, e, wrist], KNIT, 3)
            d.point(wrist, fill=KNITL)

    arm(21, arms[0], -1)
    arm(43, arms[1], +1)

    # ---------- accessories ----------
    if acc == "overear":
        CUSH = (246, 232, 214, 255)      # cream padding
        METAL = (196, 200, 210, 255)
        HPD = (196, 96, 24, 255)         # darker orange
        # headband: orange shell with cream padding underneath
        d.arc((10, Y(0), 54, Y(36)), 180, 360, fill=HP, width=3)
        d.arc((12, Y(3), 52, Y(36)), 200, 340, fill=CUSH, width=1)
        d.point([(31, Y(0)), (32, Y(0)), (33, Y(0))], fill=HPA)          # highlight
        for x0, side in ((7, -1), (48, 1)):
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
        for bx in (12, 51):                                              # earbuds
            d.rectangle((bx - 1, Y(21), bx + 1, Y(23)), fill=CABLE)
            d.point((bx, Y(22)), fill=CABLED)
        d.line([(12, Y(24)), (14, Y(30)), (20, Y(36)), (31, Y(41))], fill=CABLE)
        d.line([(51, Y(24)), (49, Y(30)), (43, Y(36)), (33, Y(41))], fill=CABLED)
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
                        rp[x, y] = OUT_CAT if cat else OUT
                        break
    if cat:
        wd = ImageDraw.Draw(res)
        for y0, y1 in ((Y(26), Y(25)), (Y(28), Y(29))):
            wd.line([(20, y0), (11, y1)], fill=WHISK)
            wd.line([(44, y0), (53, y1)], fill=WHISK)
    return res, dy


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


FRAMES = {"idle": 4, "walk": 4, "sleep": 2, "drag": 2, "fall": 2, "happy": 4}

if __name__ == "__main__":
    out = sys.argv[1]
    for species in ("gecko", "cat"):
        meta = {"size": [N, N], "tag": list(COLLAR_RECT), "tag_font": 0.85,
                "tag_color": [255, 236, 205], "zzz": list(ZZZ_PT), "dy": {}}
        for acc in ("base", "overear", "wired"):
            for outfit in ("none", "short", "long"):
                folder = f"{out}/{species}/" + (acc if outfit == "none" else f"{acc}_{outfit}")
                os.makedirs(folder, exist_ok=True)
                for st, n in FRAMES.items():
                    for k in range(n):
                        img, dy = gecko(st, k, acc, outfit, species)
                        img.save(f"{folder}/{st}_{k}.png")
                        meta["dy"][f"{st}_{k}"] = dy
        with open(f"{out}/{species}/meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=1)
    make_chest(f"{out}/items")
    make_egg(f"{out}/items")
