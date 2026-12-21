"""
Pixel-art fat-tailed gecko, front-facing head, standing upright (64x64).
Tail sticks out to the left; the program mirrors the sprite when walking left.
Output: sprites/base, sprites/overear, sprites/wired, sprites/meta.json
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

GROUND = 62
COLLAR_RECT = (21, 31, 23, 5)
ZZZ_PT = (46, 6)


def outlined_line(d, pts, color, width):
    d.line(pts, fill=OUT, width=width + 2)
    d.line(pts, fill=color, width=width)


def gecko(state, i, acc, outfit="none"):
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
        dy = [0, -3, -4, -1][i]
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
            d.ellipse((x - 3, Y(53), x + 3, Y(57)), fill=FOOT)
            d.line([(x - 2 + side, Y(57)), (x + 2 + side, Y(57))], fill=FOOT)
            return
        d.rectangle((x - 2, top, x + 2, foot_y), fill=FOOT)
        if kind == "dangle":
            d.point([(x - 1, foot_y + 1), (x + 1, foot_y + 1)], fill=FOOT)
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
    pat = Image.new("RGBA", (N, N), BASE)
    pd = ImageDraw.Draw(pat)
    # brown bands down both sides with white dotted patches (like the photos)
    pd.rectangle((0, 0, 23, N), fill=BAND)
    pd.rectangle((41, 0, N, N), fill=BAND)
    pd.ellipse((16, Y(38), 24, Y(46)), fill=LIGHT)
    pd.ellipse((40, Y(40), 48, Y(48)), fill=LIGHT)
    pd.ellipse((17, Y(48), 24, Y(54)), fill=LIGHT)
    for x, yy in ((19, 41), (21, 44), (18, 50), (21, 52), (43, 43), (45, 46), (42, 51), (44, 36), (20, 35)):
        pd.point((x, Y(yy)), fill=DOT)
    im.paste(pat, (0, 0), bmask)
    d = ImageDraw.Draw(im)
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
    d.rounded_rectangle((cx, Y(cy), cx + cw - 1, Y(cy) + ch - 1), radius=2, fill=COLLAR)
    d.line([(cx + 1, Y(cy) + ch - 1), (cx + cw - 2, Y(cy) + ch - 1)], fill=COLLARD)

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
        outlined_line(d, [s, e, h], FOOT, 3)
        hx, hy = h
        d.point([(hx - 1, hy + 1), (hx + 1, hy + 1), (hx + side, hy - 1)], fill=FOOT)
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
                        rp[x, y] = OUT
                        break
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


FRAMES = {"idle": 4, "walk": 4, "sleep": 2, "drag": 2, "fall": 2, "happy": 4}

if __name__ == "__main__":
    out = sys.argv[1]
    meta = {"size": [N, N], "tag": list(COLLAR_RECT), "tag_font": 0.85,
            "tag_color": [255, 236, 205], "zzz": list(ZZZ_PT), "dy": {}}
    for acc in ("base", "overear", "wired"):
        for outfit in ("none", "short", "long"):
            folder = acc if outfit == "none" else f"{acc}_{outfit}"
            os.makedirs(f"{out}/{folder}", exist_ok=True)
            for st, n in FRAMES.items():
                for k in range(n):
                    img, dy = gecko(st, k, acc, outfit)
                    img.save(f"{out}/{folder}/{st}_{k}.png")
                    meta["dy"][f"{st}_{k}"] = dy
    make_chest(f"{out}/items")
    with open(f"{out}/meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
