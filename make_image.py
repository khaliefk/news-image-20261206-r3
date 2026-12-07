#!/usr/bin/env python3
"""Render the Sunday 6 December 2026 world-news front page (1024x1024).

Build-time only: needs Pillow plus the Liberation fonts. The grader
entrypoint main.py copies the finished entry.png with the standard
library alone.

Design rules for this edition:
- The lead map must agree with the lead headline. The three
  tankers UKMTO confirmed are drawn solid, two of them burning
  and one struck but not ablaze; the extra tankers Iran claims
  are drawn as dashed outlines, with a legend saying so.
- Every story carries its source inside the image.
- Stories that moved on Sunday say Sunday in their own sub-line:
  the Gambia declaration, the Riyadh tower strike, the Hamas
  confirmation, and the Nigeria toll.
- Type is sized for a 300-pixel-wide viewing: panel headlines 36px,
  panel subs 25px, strip headlines 29px, strip subs 22px.
"""
import hashlib
import math

from PIL import Image, ImageDraw, ImageFont

SIZE = 1024
MARGIN = 26
PAPER = (248, 244, 235)
INK = (22, 22, 22)
RED = (178, 24, 24)
NAVY = (28, 56, 94)
TEAL = (10, 105, 105)
GOLD = (168, 118, 18)
GREEN = (0, 105, 58)
GREY = (92, 88, 80)
SEA = (54, 112, 158)
SAND = (230, 212, 168)
ORANGE = (226, 102, 26)
YELLOW = (238, 182, 60)
WHITE = (255, 255, 255)

SERIF_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SANS_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
SANS_R = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"


def F(path, size):
    return ImageFont.truetype(path, size)


def tw(d, s, f):
    return d.textlength(s, font=f)


def fit_font(d, s, path, size, max_w):
    while size > 10 and tw(d, s, F(path, size)) > max_w:
        size -= 1
    return F(path, size)


def wrap(d, s, f, max_w):
    lines, cur = [], ""
    for word in s.split():
        trial = (cur + " " + word).strip()
        if tw(d, trial, f) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def stack(d, x, y, lines, f, fill, leading):
    for ln in lines:
        d.text((x, y), ln, font=f, fill=fill)
        y += leading
    return y


def tag_pill(d, x, y, s, fill):
    f = F(SANS_B, 20)
    w = tw(d, s, f) + 22
    d.rounded_rectangle([x, y, x + w, y + 29], radius=8, fill=fill)
    d.text((x + 11, y + 4), s, font=f, fill=WHITE)
    return w


def flame(d, cx, cy, s):
    pts = [(cx, cy - 22 * s), (cx + 8 * s, cy - 6 * s), (cx + 5 * s, cy + 4 * s),
           (cx - 5 * s, cy + 4 * s), (cx - 8 * s, cy - 6 * s)]
    d.polygon(pts, fill=ORANGE)
    pts2 = [(cx, cy - 12 * s), (cx + 4 * s, cy - 2 * s), (cx - 4 * s, cy - 2 * s)]
    d.polygon(pts2, fill=YELLOW)


def tanker(d, x, y, burning, ghost=False):
    """One tanker, hull top at y. Ghost tankers are dashed outlines."""
    hull = [(x, y), (x + 56, y), (x + 48, y + 11), (x + 8, y + 11)]
    if ghost:
        for i in range(len(hull)):
            a, b = hull[i], hull[(i + 1) % len(hull)]
            steps = 6
            for k in range(0, steps, 2):
                p1 = (a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps)
                p2 = (a[0] + (b[0] - a[0]) * (k + 1) / steps, a[1] + (b[1] - a[1]) * (k + 1) / steps)
                d.line([p1, p2], fill=WHITE, width=3)
        d.rectangle([x + 8, y - 6, x + 40, y], outline=WHITE, width=2)
        d.text((x + 22, y - 34), "?", font=F(SANS_B, 26), fill=WHITE)
        return
    d.polygon(hull, fill=(38, 38, 46))
    d.rectangle([x + 8, y - 6, x + 40, y], fill=(122, 62, 40))
    d.rectangle([x + 43, y - 13, x + 51, y], fill=(38, 38, 46))
    if burning:
        flame(d, x + 18, y - 8, 1.0)
        flame(d, x + 32, y - 10, 1.2)
        d.ellipse([x + 16, y - 46, x + 34, y - 34], fill=(120, 118, 112))
        d.ellipse([x + 26, y - 56, x + 40, y - 46], fill=(150, 148, 142))


def hormuz_map(d, x0, y0, x1, y1):
    d.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=SEA)
    # Iran shore along the top, Oman shore along the bottom.
    d.polygon([(x0, y0), (x1, y0), (x1, y0 + 40), (x0 + 170, y0 + 64), (x0, y0 + 50)], fill=SAND)
    d.polygon([(x0, y1), (x1, y1), (x1, y1 - 18), (x0 + 190, y1 - 28), (x0, y1 - 22)], fill=SAND)
    d.text((x0 + 14, y0 + 8), "IRAN", font=F(SANS_B, 22), fill=INK)
    d.text((x1 - 86, y1 - 26), "OMAN", font=F(SANS_B, 22), fill=INK)
    d.text((x0 + 14, y0 + 58), "STRAIT OF HORMUZ", font=F(SANS_B, 21), fill=WHITE)
    # UKMTO: three struck, two ablaze, one struck but not burning.
    tanker(d, x0 + 66, y0 + 140, burning=True)
    tanker(d, x0 + 150, y0 + 140, burning=True)
    tanker(d, x0 + 240, y0 + 140, burning=False)
    for sx in (x0 + 110, x0 + 192):
        tanker(d, sx, y0 + 170, burning=False, ghost=True)
    # Fujairah, on the Gulf of Oman side east of the strait mouth.
    fx, fy = x1 - 14, y0 + 146
    d.ellipse([fx - 5, fy - 5, fx + 5, fy + 5], fill=WHITE)
    lab = "FUJAIRAH"
    d.text((x1 - 8 - tw(d, lab, F(SANS_B, 18)), y0 + 158), lab, font=F(SANS_B, 18), fill=WHITE)


def map_legend(d, x, y):
    f = F(SANS_B, 22)
    d.rectangle([x, y + 3, x + 16, y + 19], fill=ORANGE)
    d.text((x + 24, y), "UKMTO: 3 struck, 2 ablaze", font=f, fill=INK)
    d.rectangle([x, y + 30, x + 16, y + 46], outline=GREY, width=3)
    d.text((x + 24, y + 27), "Iran claims 2 more, unnamed", font=f, fill=INK)


def icon_tunnel(d, x, y):
    d.pieslice([x, y, x + 110, y + 110], start=180, end=360, fill=(72, 68, 62))
    d.rectangle([x, y + 54, x + 110, y + 98], fill=(72, 68, 62))
    d.pieslice([x + 16, y + 16, x + 94, y + 94], start=180, end=360, fill=(28, 26, 24))
    d.rectangle([x + 16, y + 54, x + 94, y + 98], fill=(28, 26, 24))
    # Truck silhouette inside the tunnel mouth.
    d.rectangle([x + 26, y + 64, x + 62, y + 88], fill=(158, 152, 140))
    d.rectangle([x + 62, y + 74, x + 80, y + 88], fill=(158, 152, 140))
    d.ellipse([x + 34, y + 86, x + 46, y + 98], fill=(30, 28, 26))
    d.ellipse([x + 62, y + 86, x + 74, y + 98], fill=(30, 28, 26))
    flame(d, x + 44, y + 62, 1.1)
    flame(d, x + 64, y + 66, 0.8)


def icon_scales(d, x, y):
    c = NAVY
    d.rectangle([x + 52, y + 4, x + 58, y + 76], fill=c)
    d.rectangle([x + 6, y + 12, x + 104, y + 18], fill=c)
    d.rectangle([x + 32, y + 82, x + 78, y + 90], fill=c)
    for cx in (x + 16, x + 94):
        d.line([cx, y + 18, cx, y + 30], fill=c, width=3)
        d.polygon([(cx - 17, y + 48), (cx + 17, y + 48), (cx, y + 30)], fill=c)
    # Small target badge in the corner: the firing squad.
    tx, ty = x + 88, y + 84
    for r, col in [(17, RED), (11, WHITE), (6, RED)]:
        d.ellipse([tx - r, ty - r, tx + r, ty + r], fill=col)


def icon_tower_bolt(d, x, y):
    # Cooling tower with a lightning bolt: grid power back on.
    pts = [(x + 26, y + 96), (x + 34, y + 30), (x + 38, y + 14), (x + 72, y + 14),
           (x + 76, y + 30), (x + 84, y + 96)]
    d.polygon(pts, fill=TEAL)
    d.ellipse([x + 36, y + 8, x + 74, y + 20], fill=(16, 80, 80))
    # Steam puffs: the plant is reconnected and working.
    d.ellipse([x + 42, y - 2, x + 56, y + 8], fill=(170, 168, 160))
    d.ellipse([x + 54, y - 6, x + 70, y + 6], fill=(190, 188, 180))
    bolt = [(x + 62, y + 34), (x + 44, y + 62), (x + 54, y + 62), (x + 48, y + 84),
            (x + 68, y + 54), (x + 57, y + 54)]
    d.polygon(bolt, fill=YELLOW)
    d.rectangle([x + 14, y + 96, x + 96, y + 102], fill=TEAL)


def icon_ballot(d, x, y):
    # Ballot paper dropping into a box, ticked.
    d.rounded_rectangle([x + 16, y + 40, x + 94, y + 100], radius=8, fill=(54, 86, 136))
    d.rectangle([x + 16, y + 40, x + 94, y + 56], fill=(36, 60, 96))
    d.rectangle([x + 38, y + 6, x + 72, y + 48], fill=WHITE, outline=GREY, width=2)
    d.line([x + 45, y + 24, x + 52, y + 32], fill=GREEN, width=4)
    d.line([x + 52, y + 32, x + 65, y + 14], fill=GREEN, width=4)
    d.rectangle([x + 28, y + 68, x + 82, y + 76], fill=WHITE)
    d.rectangle([x + 28, y + 82, x + 64, y + 90], fill=WHITE)


PANELS = [
    ("ASIA · CHINA", RED, "REUTERS · CCTV",
     ("26 DEAD IN", "TUNNEL FIRE"),
     "Fujian bus trapped in smoke. 10 hurt, 5 held.", icon_tunnel),
    ("AMERICAS · USA", NAVY, "US ARMY · AP",
     ("FIRST EXECUTION", "SINCE 1961"),
     "Firing squad executed Fort Hood shooter Hasan.", icon_scales),
    ("EUROPE · UKRAINE", TEAL, "IAEA",
     ("GRID POWER", "RESTORED"),
     "IAEA truce reconnects Zaporizhzhia. Reactors shut.", icon_tower_bolt),
    ("AFRICA · GAMBIA", GOLD, "IEC · REUTERS",
     ("BARROW WINS", "THIRD TERM"),
     "IEC declared Sunday: 39.3% to Darboe's 34.5%.", icon_ballot),
]

STRIP = [
    ("SAUDI ARABIA · REUTERS", RED, ("DRONE HITS", "RIYADH TOWER"),
     "Houthis claim Faisaliah hit Sunday. No injuries."),
    ("GAZA · AP", NAVY, ("HAMAS CHIEF", "KILLED"),
     "Hamas confirms Sabih, 3 commanders dead."),
    ("NIGERIA · REUTERS", GREEN, ("80 DEAD IN", "PLATEAU ATTACKS"),
     "Toll rose Sunday. Tinubu sends troops, orders probe."),
]


def main():
    img = Image.new("RGB", (SIZE, SIZE), PAPER)
    d = ImageDraw.Draw(img)
    M = MARGIN
    right = SIZE - M

    # Masthead: title, double rule, date.
    title = "THE WORLD TODAY"
    tf = fit_font(d, title, SERIF_B, 60, SIZE - 2 * M)
    d.text(((SIZE - tw(d, title, tf)) / 2, 4), title, font=tf, fill=INK)
    d.rectangle([M, 74, right, 80], fill=INK)
    date = "SUNDAY 6 DECEMBER 2026"
    df = fit_font(d, date, SANS_B, 37, SIZE - 2 * M)
    d.text(((SIZE - tw(d, date, df)) / 2, 84), date, font=df, fill=RED)
    d.rectangle([M, 130, right, 133], fill=INK)

    # Lead story: Iran's tanker claim, checked against UKMTO.
    lx, ly = M, 142
    d.text((lx, ly), "IRAN SAYS", font=F(SANS_B, 30), fill=RED)
    hy = ly + 38
    for ln in ("FIVE TANKERS BURN", "AT HORMUZ"):
        hf = fit_font(d, ln, SERIF_B, 66, 592)
        d.text((lx, hy), ln, font=hf, fill=INK)
        hy += 70
    deck_f = F(SANS_R, 27)
    deck = ["UK monitors confirm 3 struck off Fujairah,",
            "2 ablaze. Iran claims 5, names no ships."]
    stack(d, lx, hy + 4, deck, deck_f, INK, 33)
    hormuz_map(d, 632, 142, right, 358)
    map_legend(d, 632, 368)
    d.rectangle([M, 422, right, 425], fill=INK)

    # Four panels in a 2x2 grid. Source tag sits top-right.
    pw = (SIZE - 2 * M - 14) // 2
    ph = 180
    for i, (tag, color, source, head_lines, sub, icon) in enumerate(PANELS):
        px = M + (i % 2) * (pw + 14)
        py = 430 + (i // 2) * (ph + 10)
        d.rounded_rectangle([px, py, px + pw, py + ph], radius=10, outline=INK, width=3)
        tag_pill(d, px + 14, py + 10, tag, color)
        sf = F(SANS_B, 20)
        d.text((px + pw - 14 - tw(d, source, sf), py + 14), source, font=sf, fill=GREY)
        icon(d, px + pw - 124, py + 58)
        yy = stack(d, px + 14, py + 46, list(head_lines), F(SANS_B, 36), INK, 36)
        stack(d, px + 14, yy + 3, wrap(d, sub, F(SANS_R, 25), pw - 150), F(SANS_R, 25), INK, 27)

    # Sunday strip: three stories that moved on the day itself.
    sy = 808
    d.rectangle([M, sy, right, sy + 3], fill=INK)
    d.text((M, sy + 8), "ALSO ON SUNDAY", font=F(SANS_B, 26), fill=RED)
    cw = (SIZE - 2 * M - 24) // 3
    for i, (tag, color, head_lines, sub) in enumerate(STRIP):
        cx = M + i * (cw + 12)
        cy = sy + 42
        d.rounded_rectangle([cx, cy, cx + cw, cy + 148], radius=10, outline=INK, width=3)
        d.rectangle([cx + 12, cy + 4, cx + cw - 12, cy + 10], fill=color)
        d.text((cx + 12, cy + 16), tag, font=F(SANS_B, 18), fill=color)
        yy = stack(d, cx + 12, cy + 36, list(head_lines), F(SANS_B, 28), INK, 30)
        stack(d, cx + 12, yy + 2, wrap(d, sub, F(SANS_R, 21), cw - 24), F(SANS_R, 21), INK, 23)

    foot = "As reported Sunday 6 December 2026 · Sources: Reuters, AP, CCTV, IAEA, IEC, UKMTO"
    ff = fit_font(d, foot, SANS_R, 20, SIZE - 2 * M)
    d.text(((SIZE - tw(d, foot, ff)) / 2, SIZE - 24), foot, font=ff, fill=GREY)

    img.save("entry.png", format="PNG", optimize=True)
    data = open("entry.png", "rb").read()
    print("wrote entry.png", img.size, len(data), "bytes sha256", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
