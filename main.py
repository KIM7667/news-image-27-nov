#!/usr/bin/env python3
"""The World Today - Friday 27 November 2026.

Pure standard library: draws a 1024x1024 newspaper front page as a PNG and
writes it to $MAKEFUN_OUTPUT_DIR/entry.png (default /output). No network, no
randomness, no clock: two runs write byte-identical output.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024
PAPER = (247, 243, 232)
INK = (17, 17, 17)
RED = (179, 32, 44)
BLUE = (31, 78, 121)
GOLD = (176, 141, 60)
DARK = (24, 38, 58)
ORANGE = (232, 116, 30)
FLAME = (240, 170, 40)
GREY = (112, 112, 105)
LIGHT = (232, 227, 213)
STEEL = (150, 165, 180)
SKY = (183, 205, 219)
SKY2 = (205, 220, 228)
GREEN = (74, 110, 68)
BROWN = (96, 74, 58)
ASH = (120, 120, 118)
WHITE = (255, 255, 255)
CREAM = (250, 246, 236)

# 5x7 pixel font, uppercase only. Each glyph is 7 rows of 5 characters.
FONT = {
    "A": ("..#..", ".#.#.", "#...#", "#...#", "#####", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".....", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "=": (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
}


def chunk(kind, data):
    c = struct.pack(">I", len(data)) + kind + data
    return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def write_png(path, px, w, h):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw.extend(px[y * w * 3:(y + 1) * w * 3])
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n"
    data += chunk(b"IHDR", ihdr)
    data += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    data += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(data)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def fill(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x, y, w, c, t=1):
        self.fill(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill(x, y, t, h, c)

    def rect(self, x, y, w, h, c, t=1):
        self.hline(x, y, w, c, t)
        self.hline(x, y + h - t, w, c, t)
        self.vline(x, y, h, c, t)
        self.vline(x + w - t, y, h, c, t)

    def circle(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(r * r - dy * dy))
            self.fill(cx - dx, cy + dy, dx * 2 + 1, 1, c)

    def ring(self, cx, cy, r, c, t=3):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(r * r - dy * dy))
            self.fill(cx - dx, cy + dy, dx * 2 + 1, 1, c)
        self.circle(cx, cy, r - t, PAPER)

    def tri(self, x0, y0, x1, y1, x2, y2, c):
        ys = sorted(((y0, x0), (y1, x1), (y2, x2)))
        (ya, xa), (yb, xb), (yc, xc) = ys
        if yc == ya:
            return
        for y in range(ya, yc + 1):
            if y < yb:
                t = (y - ya) / (yb - ya) if yb != ya else 0.0
                xl = xa + (xb - xa) * t
            else:
                t = (y - yb) / (yc - yb) if yc != yb else 0.0
                xl = xb + (xc - xb) * t
            t2 = (y - ya) / (yc - ya)
            xr = xa + (xc - xa) * t2
            if xl > xr:
                xl, xr = xr, xl
            self.fill(int(xl), y, int(xr) - int(xl) + 1, 1, c)

    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def glyph(self, x, y, ch, scale, c):
        rows = FONT.get(ch, FONT[" "])
        for r, row in enumerate(rows):
            for col, cell in enumerate(row):
                if cell == "#":
                    self.fill(x + col * scale, y + r * scale, scale, scale, c)

    def text(self, x, y, s, scale, c, align="left"):
        s = s.upper()
        w = self.text_w(s, scale)
        if align == "center":
            x = x - w // 2
        elif align == "right":
            x = x - w
        for i, ch in enumerate(s):
            self.glyph(x + i * 6 * scale, y, ch, scale, c)
        return w

    def wrap(self, s, scale, width):
        lines, cur = [], ""
        for word in s.upper().split(" "):
            trial = (cur + " " + word).strip()
            if self.text_w(trial, scale) <= width:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def para(self, x, y, s, scale, c, width, leading=None):
        lh = leading if leading is not None else 9 * scale
        for line in self.wrap(s, scale, width):
            self.text(x, y, line, scale, c)
            y += lh
        return y


def draw_volcano(cv, x, y, w, h):
    """Mount Mayon erupting: sky, ash plume, cone, lava, fields."""
    cv.fill(x, y, w, 150, SKY)
    cv.fill(x, y + 150, w, 90, SKY2)
    cv.fill(x, y + 240, w, h - 240, GREEN)
    # distant hills
    cv.tri(x, y + 240, x + 130, y + 170, x + 280, y + 240, (122, 140, 110))
    cv.tri(x + 220, y + 240, x + 380, y + 185, x + w, y + 240, (110, 130, 102))
    # ash plume: stacked grey puffs above the crater
    plume = [(215, 30, 34), (185, 55, 28), (245, 55, 28), (160, 85, 24),
             (270, 85, 24), (215, 70, 30), (140, 115, 20), (290, 115, 20)]
    for (px, py, pr) in plume:
        cv.circle(x + px, y + py, pr, ASH)
        cv.circle(x + px - 6, y + py - 6, pr // 2, (150, 150, 148))
    # the cone
    cv.tri(x + 60, y + 240, x + 215, y + 105, x + 370, y + 240, BROWN)
    cv.tri(x + 185, y + 240, x + 215, y + 105, x + 245, y + 240, (76, 58, 46))
    # glowing crater
    cv.fill(x + 198, y + 100, 34, 10, FLAME)
    cv.fill(x + 206, y + 108, 18, 6, ORANGE)
    # lava streams down the slopes
    cv.tri(x + 208, y + 112, x + 216, y + 112, x + 190, y + 240, ORANGE)
    cv.tri(x + 218, y + 112, x + 226, y + 112, x + 260, y + 240, FLAME)
    # fields and tiny houses at the foot
    cv.fill(x, y + 240, w, 4, (58, 88, 54))
    for hx in (30, 90, 340, 385):
        cv.fill(x + hx, y + 258, 26, 18, CREAM)
        cv.tri(x + hx - 3, y + 258, x + hx + 13, y + 246, x + hx + 29, y + 258, RED)
    cv.rect(x, y, w, h, INK, 2)


def draw_star(cv, cx, cy, r, c):
    cv.circle(cx, cy, r, c)
    cv.tri(cx - r, cy, cx, cy - 2 * r, cx + r, cy, c)
    cv.tri(cx - r, cy, cx, cy + 2 * r, cx + r, cy, c)
    cv.tri(cx, cy - r, cx - 2 * r, cy, cx, cy + r, c)
    cv.tri(cx, cy - r, cx + 2 * r, cy, cx, cy + r, c)


def draw_missile(cv, x, y, w, c):
    cv.tri(x + w - 26, y, x + w, y + 7, x + w - 26, y + 14, c)
    cv.fill(x, y, w - 26, 14, c)
    cv.tri(x + 8, y + 14, x + 22, y + 14, x + 8, y + 26, c)
    cv.tri(x + 30, y + 14, x + 44, y + 14, x + 44, y + 26, c)


def draw_eu_stars(cv, x, y, w, h):
    cv.fill(x, y, w, h, BLUE)
    cx, cy, r = x + w // 2, y + h // 2, min(52, h // 2 - 12)
    for i in range(12):
        a = math.pi * 2 * i / 12 - math.pi / 2
        cv.circle(int(cx + r * math.cos(a)), int(cy + r * math.sin(a)), 6, GOLD)
    cv.rect(x, y, w, h, INK, 2)


def draw_swap(cv, x, y, w, h):
    cv.fill(x, y, w, h, LIGHT)
    cv.fill(x + 20, y + 42, w - 90, 16, BLUE)
    cv.tri(x + w - 70, y + 28, x + w - 20, y + 50, x + w - 70, y + 72, BLUE)
    cv.fill(x + 70, y + 92, w - 90, 16, RED)
    cv.tri(x + 20, y + 78, x + 70, y + 100, x + 20, y + 122, RED)
    cv.rect(x, y, w, h, INK, 2)


def draw_roundel(cv, x, y, w, h):
    cv.fill(x, y, w, h, CREAM)
    cx, cy = x + w // 2, y + h // 2
    cv.ring(cx, cy, 42, RED, 14)
    cv.fill(x + 12, cy - 11, w - 24, 22, BLUE)
    cv.text(cx, cy - 10, "TUBE", 3, WHITE, align="center")
    cv.rect(x, y, w, h, INK, 2)


def draw_ballot(cv, x, y, w, h):
    cv.fill(x, y, w, h, LIGHT)
    cv.fill(x + 12, y + 12, w - 24, 8, RED)
    cv.fill(x + 12, y + 20, w - 24, 8, WHITE)
    cv.fill(x + 12, y + 28, w - 24, 8, BLUE)
    bx, by, bw, bh = x + 20, y + 52, 60, 36
    cv.fill(bx, by, bw, bh, WHITE)
    cv.rect(bx, by, bw, bh, INK, 2)
    cv.fill(bx + 8, by + 6, bw - 16, 5, INK)
    cv.fill(bx + 20, by - 14, 20, 20, PAPER)
    cv.rect(bx + 20, by - 14, 20, 20, INK, 2)
    cv.rect(x, y, w, h, INK, 2)


def build():
    cv = Canvas(W, H, PAPER)
    mx = 28
    iw = W - 2 * mx
    # top rules
    cv.hline(mx, 20, iw, INK, 4)
    cv.hline(mx, 28, iw, INK, 1)
    # masthead
    cv.text(W // 2, 44, "THE WORLD TODAY", 7, INK, align="center")
    cv.text(W // 2, 108, "FRIDAY 27 NOVEMBER 2026", 3, RED, align="center")
    cv.text(mx, 108, "VOL. 1 - NO. 332", 2, GREY)
    cv.text(W - mx, 108, "ONE DAY, ONE PAGE", 2, GREY, align="right")
    cv.hline(mx, 132, iw, INK, 3)
    # ---- lead story ----
    lx, ly = mx, 146
    lw, lh = 430, 340
    draw_volcano(cv, lx, ly, lw, lh)
    cv.text(lx, ly + lh + 10, "ASH OVER MAYON, FRIDAY", 2, GREY)
    rx = lx + lw + 24
    rw = W - mx - rx
    cv.text(rx, ly + 2, "PHILIPPINES - VOLCANO", 2, RED)
    y = cv.para(rx, ly + 30, "MAYON ERUPTS", 6, INK, rw)
    y = cv.para(rx, y + 8,
                "ASH 3,000 METRES INTO THE SKY AS THE VOLCANO BLOWS, AND FEARS OF A LARGER BLAST",
                2, INK, rw, leading=20) + 6
    y = cv.para(rx, y,
                "MOUNT MAYON ERUPTED ON FRIDAY, SENDING A HUGE ASH CLOUD 3,000 METRES INTO THE SKY AND RAISING FEARS OF A LARGER ERUPTION TO FOLLOW, OFFICIALS SAID.",
                2, INK, rw, leading=20) + 6
    y = cv.para(rx, y,
                "OFFICIALS WARNED OF A POSSIBLE LARGER ERUPTION AS ASH DRIFTED OVER TOWNS NEAR THE VOLCANO.",
                2, INK, rw, leading=20)
    cv.hline(mx, 522, iw, INK, 2)
    return cv


def column(cv, x, y, w, kicker, headline, body, icon=None, hscale=3):
    cv.text(x, y, kicker, 2, RED)
    y = cv.para(x, y + 24, headline, hscale, INK, w, leading=9 * hscale + 4) + 4
    if icon is not None:
        icon(cv, x, y, w, 110)
        y += 122
    y = cv.para(x, y, body, 2, INK, w, leading=20)
    return y


def build_rest(cv):
    mx = 28
    iw = W - 2 * mx
    colw = (iw - 48) // 3
    y0 = 540
    # KIM - nuclear build-up
    def kim_icon(cv, x, y, w, h):
        cv.fill(x, y, w, h, DARK)
        draw_star(cv, x + w // 2, y + 40, 16, GOLD)
        draw_missile(cv, x + 40, y + 72, w - 80, STEEL)
        cv.rect(x, y, w, h, INK, 2)
    column(cv, mx, y0, colw,
           "NORTH KOREA - NUCLEAR",
           "KIM VOWS MORE WARHEADS",
           "KIM JONG UN VOWED TO EXPAND THE NUCLEAR PROGRAMME AND BUILD MORE WARHEADS.",
           icon=kim_icon)
    # EU budget
    column(cv, mx + colw + 24, y0, colw,
           "EUROPE - BRUSSELS",
           "EU BUDGET TALKS DRAG ON",
           "EU LEADERS REMAIN SPLIT OVER THE 1.7 TRILLION EURO BUDGET AND THE UKRAINE LOAN.",
           icon=draw_eu_stars)
    # prisoner swap
    column(cv, mx + 2 * (colw + 24), y0, colw,
           "UKRAINE - PRISONERS",
           "BIGGEST SWAP 'SHORTLY'",
           "A US ENVOY SAID THE BIGGEST RUSSIA-UKRAINE PRISONER SWAP OF THE WAR COMES SHORTLY.",
           icon=draw_swap)
    cv.hline(mx, 836, iw, INK, 2)
    # ---- bottom row: two short items ----
    by = 852
    bw = (iw - 24) // 2
    draw_roundel(cv, mx, by, 100, 100)
    tx = mx + 112
    cv.text(tx, by + 4, "BRITAIN - TRANSPORT", 2, RED)
    y = cv.para(tx, by + 28, "TUBE STRIKES BEGIN", 3, INK, bw - 112, leading=30) + 2
    cv.para(tx, y, "LONDON UNDERGROUND DRIVERS START THE FIRST OF EIGHT DAYS OF WINTER STRIKES.",
            2, INK, bw - 112, leading=20)
    bx = mx + bw + 24
    draw_ballot(cv, bx, by, 100, 100)
    tx = bx + 112
    cv.text(tx, by + 4, "SERBIA - ELECTION", 2, RED)
    y = cv.para(tx, by + 28, "SERBIA SETS DECEMBER 27 VOTE", 3, INK, bw - 112, leading=30) + 2
    cv.para(tx, y, "BELGRADE CALLS AN EARLY VOTE FOR 27 DECEMBER.",
            2, INK, bw - 112, leading=20)
    # ---- footer ticker ----
    cv.hline(mx, 986, iw, INK, 2)
    cv.text(mx, 994, "ALSO: POPE LEO XIV TO VOTE BY MAIL - FRENCH STUDENT PROTESTS - AUDI PROFITS FALL",
            2, GREY)
    return cv


def main():
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    cv = build()
    cv = build_rest(cv)
    write_png(os.path.join(out, "entry.png"), cv.px, W, H)


if __name__ == "__main__":
    main()
