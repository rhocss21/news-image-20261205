#!/usr/bin/env python3
"""news-image-20261205: Saturday 5 December 2026 broadsheet, drawn with stdlib only.
Writes /output/entry.png (1024x1024). Deterministic: no time, no random, no network.
Layout: masthead, 6-stat banner, 3 vector leads, WIB timeline, 10 mediums,
world map + 26-item digest, DATE CHECK + HOW SURE footer.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---- palette ---------------------------------------------------------------
INK = (18, 22, 30)
PAPER = (250, 246, 236)
NAVY = (16, 32, 64)
NAVY2 = (24, 48, 92)
RED = (178, 34, 34)
TEAL = (14, 110, 110)
GOLD = (198, 142, 32)
GREEN = (34, 120, 60)
SKY = (135, 190, 220)
SKY2 = (200, 225, 240)
SAND = (222, 196, 140)
BROWN = (110, 72, 40)
GREY = (120, 124, 132)
LGREY = (228, 228, 224)
WHITE = (255, 255, 255)
CREAM = (244, 232, 200)
ORANGE = (214, 110, 30)
PURPLE = (96, 60, 140)
PINK = (220, 120, 150)

# ---- 5x7 bitmap font (uppercase + digits + punctuation) -------------------
# Each glyph: 7 rows of 5 bits, '#' = ink.
_G = {}
def _g(ch, rows):
    _G[ch] = rows
_g('A', ["01110","10001","10001","11111","10001","10001","10001"])
_g('B', ["11110","10001","10001","11110","10001","10001","11110"])
_g('C', ["01110","10001","10000","10000","10000","10001","01110"])
_g('D', ["11110","10001","10001","10001","10001","10001","11110"])
_g('E', ["11111","10000","10000","11110","10000","10000","11111"])
_g('F', ["11111","10000","10000","11110","10000","10000","10000"])
_g('G', ["01110","10001","10000","10111","10001","10001","01111"])
_g('H', ["10001","10001","10001","11111","10001","10001","10001"])
_g('I', ["01110","00100","00100","00100","00100","00100","01110"])
_g('J', ["00111","00010","00010","00010","00010","10010","01100"])
_g('K', ["10001","10010","10100","11000","10100","10010","10001"])
_g('L', ["10000","10000","10000","10000","10000","10000","11111"])
_g('M', ["10001","11011","10101","10101","10001","10001","10001"])
_g('N', ["10001","11001","10101","10011","10001","10001","10001"])
_g('O', ["01110","10001","10001","10001","10001","10001","01110"])
_g('P', ["11110","10001","10001","11110","10000","10000","10000"])
_g('Q', ["01110","10001","10001","10001","10101","10010","01101"])
_g('R', ["11110","10001","10001","11110","10100","10010","10001"])
_g('S', ["01111","10000","10000","01110","00001","00001","11110"])
_g('T', ["11111","00100","00100","00100","00100","00100","00100"])
_g('U', ["10001","10001","10001","10001","10001","10001","01110"])
_g('V', ["10001","10001","10001","10001","10001","01010","00100"])
_g('W', ["10001","10001","10001","10101","10101","10101","01010"])
_g('X', ["10001","10001","01010","00100","01010","10001","10001"])
_g('Y', ["10001","10001","01010","00100","00100","00100","00100"])
_g('Z', ["11111","00001","00010","00100","01000","10000","11111"])
_g('0', ["01110","10001","10011","10101","11001","10001","01110"])
_g('1', ["00100","01100","00100","00100","00100","00100","01110"])
_g('2', ["01110","10001","00001","00110","01000","10000","11111"])
_g('3', ["11111","00010","00100","00010","00001","10001","01110"])
_g('4', ["00010","00110","01010","10010","11111","00010","00010"])
_g('5', ["11111","10000","11110","00001","00001","10001","01110"])
_g('6', ["00110","01000","10000","11110","10001","10001","01110"])
_g('7', ["11111","00001","00010","00100","01000","01000","01000"])
_g('8', ["01110","10001","10001","01110","10001","10001","01110"])
_g('9', ["01110","10001","10001","01111","00001","00010","01100"])
_g(' ', ["00000","00000","00000","00000","00000","00000","00000"])
_g('.', ["00000","00000","00000","00000","00000","00000","01100"])
_g(',', ["00000","00000","00000","00000","00000","00100","01000"])
_g(':', ["00000","00100","00000","00000","00000","00100","00000"])
_g(';', ["00000","00100","00000","00000","00000","00100","01000"])
_g('-', ["00000","00000","00000","11111","00000","00000","00000"])
_g("'", ["00100","00100","00000","00000","00000","00000","00000"])
_g('(', ["00010","00100","01000","01000","01000","00100","00010"])
_g(')', ["01000","00100","00010","00010","00010","00100","01000"])
_g('/', ["00001","00010","00010","00100","01000","01000","10000"])
_g('%', ["11001","11010","00010","00100","01000","01011","10011"])
_g('$', ["00100","01111","10100","01110","00101","11110","00100"])
_g('&', ["01100","10010","10100","01000","10101","10010","01101"])
_g('+', ["00000","00000","00100","01110","00100","00000","00000"])
_g('=', ["00000","00000","11111","00000","11111","00000","00000"])
_g('?', ["01110","10001","00001","00010","00100","00000","00100"])
_g('!', ["00100","00100","00100","00100","00100","00000","00100"])
_g('[', ["01110","01000","01000","01000","01000","01000","01110"])
_g(']', ["01110","00010","00010","00010","00010","00010","01110"])

def text_w(s, sc):
    return len(s) * 6 * sc - sc

def wrap(s, maxw, sc):
    """Greedy word wrap to pixel width maxw; returns list of lines."""
    words = s.split(' ')
    lines, cur = [], ''
    for wd in words:
        t = wd if not cur else cur + ' ' + wd
        if text_w(t, sc) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines

# ---- canvas -----------------------------------------------------------------
class Canvas:
    def __init__(self):
        self.px = bytearray(PAPER * W * H)
        self.panel = None
        self.counts = {}
        self.colours = {}

    def begin(self, name):
        self.panel = name
        self.counts[name] = 0
        self.colours[name] = set()

    def _hit(self, c):
        if self.panel is not None:
            self.counts[self.panel] += 1
            self.colours[self.panel].add(c)

    def set(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.px[i:i + 3] = bytes(c)

    def _fill(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        for yy in range(y0, y1):
            base = (yy * W + x0) * 3
            row = bytes(c) * (x1 - x0)
            self.px[base:base + len(row)] = row

    def rect(self, x, y, w, h, c):
        self._hit(c)
        self._fill(x, y, w, h, c)

    def hline(self, x, y, w, c):
        self.rect(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.rect(x, y, 1, h, c)

    def frame(self, x, y, w, h, c, t=1):
        self.rect(x, y, w, t, c)
        self.rect(x, y + h - t, w, t, c)
        self.rect(x, y, t, h, c)
        self.rect(x + w - t, y, t, h, c)

    def circle(self, cx, cy, r, c):
        self._hit(c)
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) * (yy - cy)) ** 0.5) if abs(yy - cy) <= r else 0
            self._fill(cx - dx, yy, dx * 2 + 1, 1, c)

    def ring(self, cx, cy, r, c, t=2):
        self._hit(c)
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - t < d <= r:
                    self.set(xx, yy, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        self._hit(c)
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self._fill(x - t // 2, y - t // 2, t, t, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def tri(self, x0, y0, x1, y1, x2, y2, c):
        self._hit(c)
        ys = sorted([y0, y1, y2])
        for yy in range(max(0, ys[0]), min(H, ys[2] + 1)):
            xs = []
            for (ax, ay, bx, by) in ((x0, y0, x1, y1), (x1, y1, x2, y2), (x2, y2, x0, y0)):
                if ay == by:
                    continue
                if min(ay, by) <= yy <= max(ay, by):
                    xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
            if len(xs) >= 2:
                self._fill(int(min(xs)), yy, int(max(xs) - min(xs)) + 1, 1, c)

    def text(self, x, y, s, c, sc=1):
        self._hit(c)
        s = s.upper()
        cx = x
        for ch in s:
            g = _G.get(ch, _G['?'])
            for r in range(7):
                row = g[r]
                for cc in range(5):
                    if row[cc] == '1':
                        self._fill(cx + cc * sc, y + r * sc, sc, sc, c)
            cx += 6 * sc
        return cx

    def text_c(self, x, y, w, s, c, sc=1):
        tw = text_w(s, sc)
        self.text(x + max(0, (w - tw) // 2), y, s, c, sc)

    def png_bytes(self):
        raw = bytearray()
        stride = W * 3
        for yy in range(H):
            raw.append(0)
            raw += self.px[yy * stride:(yy + 1) * stride]
        comp = zlib.compress(bytes(raw), 6)
        def chunk(tag, data):
            out = struct.pack('>I', len(data)) + tag + data
            out += struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
            return out
        ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
        return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
                + chunk(b'IDAT', comp) + chunk(b'IEND', b''))

# ---- scene helpers ----------------------------------------------------------
def sky(cv, x, y, w, h, c1, c2):
    cv.rect(x, y, w, h // 2, c1)
    cv.rect(x, y + h // 2, w, h - h // 2, c2)

def sun(cv, x, y, r, c=GOLD):
    cv.circle(x, y, r, c)
    cv.ring(x, y, r + 3, c)

def person(cv, x, y, hgt, shirt, skin=(222, 184, 150)):
    cv.circle(x, y, max(3, hgt // 6), skin)
    cv.rect(x - hgt // 6, y + hgt // 6, hgt // 3, hgt // 2, shirt)
    cv.rect(x - hgt // 6, y + hgt // 6 + hgt // 2, hgt // 7, hgt // 3, INK)
    cv.rect(x + hgt // 6 - hgt // 7, y + hgt // 6 + hgt // 2, hgt // 7, hgt // 3, INK)

def building(cv, x, y, w, h, c, win=WHITE):
    cv.rect(x, y, w, h, c)
    for wy in range(y + 6, y + h - 4, 12):
        for wx in range(x + 5, x + w - 5, 12):
            cv.rect(wx, wy, 5, 7, win)

# ---- lead scenes ------------------------------------------------------------
def scene_reko(cv, x, y, w, h):
    sky(cv, x, y, w, h, (240, 200, 120), SAND)
    sun(cv, x + w - 30, y + 22, 12)
    cv.tri(x, y + h - 40, x + 90, y + 18, x + 180, y + h - 40, BROWN)
    cv.tri(x + 120, y + h - 40, x + 220, y + 8, x + w, y + h - 40, (150, 100, 60))
    cv.rect(x, y + h - 42, w, 42, (196, 150, 90))
    building(cv, x + 14, y + h - 78, 52, 40, (120, 90, 60))
    building(cv, x + 76, y + h - 66, 44, 28, (90, 70, 50))
    cv.rect(x + 132, y + h - 88, 70, 50, (70, 70, 74))
    cv.rect(x + 146, y + h - 100, 42, 14, (70, 70, 74))
    cv.rect(x + 150, y + h - 112, 8, 12, (70, 70, 74))
    cv.rect(x + 176, y + h - 112, 8, 12, (70, 70, 74))
    # fence + truck + figures
    for fx in range(x + 8, x + w - 8, 18):
        cv.vline(fx, y + h - 30, 16, INK)
    cv.hline(x + 8, y + h - 28, w - 16, INK)
    cv.rect(x + w - 92, y + h - 34, 56, 14, RED)
    cv.rect(x + w - 92, y + h - 46, 26, 12, RED)
    cv.circle(x + w - 80, y + h - 18, 5, INK)
    cv.circle(x + w - 50, y + h - 18, 5, INK)
    person(cv, x + 30, y + h - 52, 22, TEAL)
    person(cv, x + 52, y + h - 52, 22, NAVY2)
    person(cv, x + 96, y + h - 52, 22, ORANGE)
    cv.circle(x + w - 34, y + 26, 8, WHITE)

def scene_btc(cv, x, y, w, h):
    cv.rect(x, y, w, h, (12, 18, 34))
    for gy in range(y + 14, y + h - 8, 18):
        cv.hline(x + 6, gy, w - 12, (40, 52, 80))
    for gx in range(x + 18, x + w - 8, 26):
        cv.vline(gx, y + 6, h - 12, (40, 52, 80))
    # falling chart line with candles
    pts = [(x + 10, y + 22), (x + 52, y + 34), (x + 94, y + 30), (x + 136, y + 52),
           (x + 178, y + 48), (x + 220, y + 78), (x + 262, y + 96), (x + w - 12, y + h - 22)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.line(ax, ay, bx, by, RED, 3)
    for (px, py) in pts[1:-1]:
        cv.circle(px, py, 4, GOLD)
    cv.circle(x + 34, y + h - 34, 22, GOLD)
    cv.ring(x + 34, y + h - 34, 22, ORANGE, 3)
    cv.text(x + 27, y + h - 42, 'B', WHITE, 2)
    cv.rect(x + w - 96, y + 10, 84, 16, RED)
    cv.text(x + w - 92, y + 13, '-14.5% 24H', WHITE, 1)
    cv.rect(x + w - 96, y + 30, 84, 16, (30, 60, 40))
    cv.text(x + w - 92, y + 33, 'FEAR 6/100', (140, 220, 140), 1)
    cv.text(x + 64, y + h - 16, '$50,000 BROKEN', (255, 120, 120), 1)

def scene_bolton(cv, x, y, w, h):
    sky(cv, x, y, w, h, SKY2, SKY)
    cv.circle(x + w - 36, y + 24, 11, GOLD)
    cv.rect(x + 30, y + 34, w - 60, 66, (210, 205, 190))
    cv.tri(x + 22, y + 34, x + w // 2, y + 8, x + w - 22, y + 34, RED)
    cv.rect(x + 30, y + 96, w - 60, 8, GREY)
    for cx in range(x + 44, x + w - 44, 34):
        cv.rect(cx, y + 44, 12, 52, WHITE)
        cv.rect(cx, y + 40, 16, 5, WHITE)
    cv.rect(x + w // 2 - 14, y + 66, 28, 34, NAVY)
    cv.rect(x + 20, y + h - 26, w - 40, 6, GREY)
    cv.rect(x + 26, y + h - 18, w - 52, 6, LGREY)
    person(cv, x + 52, y + h - 56, 24, NAVY2)
    person(cv, x + w - 60, y + h - 56, 24, TEAL)
    # scales of justice
    cv.vline(x + w // 2, y + h - 52, 30, GOLD)
    cv.hline(x + w // 2 - 22, y + h - 50, 44, GOLD)
    cv.tri(x + w // 2 - 26, y + h - 50, x + w // 2 - 14, y + h - 50, x + w // 2 - 20, y + h - 38, GOLD)
    cv.tri(x + w // 2 + 14, y + h - 50, x + w // 2 + 26, y + h - 50, x + w // 2 + 20, y + h - 38, GOLD)
    cv.text(x + 10, y + h - 14, '6 MONTHS', RED, 1)

# ---- medium scenes ----------------------------------------------------------
def scene_chess(cv, x, y, w, h):
    cv.rect(x, y, w, h, CREAM)
    bs, ox, oy = 6, x + 8, y + 4
    for r in range(8):
        for c in range(8):
            if (r + c) % 2 == 0:
                cv.rect(ox + c * bs, oy + r * bs, bs, bs, INK)
    cv.frame(ox - 2, oy - 2, bs * 8 + 4, bs * 8 + 4, BROWN, 2)
    cv.circle(ox + 12, oy + 10, 4, WHITE)
    cv.circle(ox + 36, oy + 22, 4, INK)
    cv.circle(ox + 24, oy + 34, 4, WHITE)
    cv.circle(ox + 42, oy + 10, 4, GOLD)
    cv.text(x + 70, y + 10, 'GAME 9', RED, 1)
    cv.text(x + 70, y + 24, 'DRAW', INK, 1)
    cv.text(x + 70, y + 38, '41 MOVES', INK, 1)

def scene_vote(cv, x, y, w, h):
    sky(cv, x, y, w, h, SKY2, (250, 220, 150))
    cv.rect(x, y + h - 14, w, 14, GREEN)
    cv.rect(x + 24, y + 14, 44, 28, (150, 90, 40))
    cv.circle(x + 46, y + 14, 13, (150, 90, 40))
    cv.rect(x + 40, y + 20, 12, 8, WHITE)
    cv.circle(x + 92, y + 20, 5, GOLD)
    cv.circle(x + 112, y + 14, 4, RED)
    cv.circle(x + 124, y + 26, 4, TEAL)
    cv.rect(x + 96, y + 32, 40, 6, WHITE)
    person(cv, x + 150, y + h - 26, 14, NAVY2)
    person(cv, x + 172, y + h - 26, 14, PURPLE)

def scene_hasan(cv, x, y, w, h):
    sky(cv, x, y, w, h, (60, 60, 80), (120, 120, 150))
    cv.rect(x + w // 2 - 20, y + 6, 40, h - 16, (200, 195, 180))
    cv.tri(x + w // 2 - 26, y + 6, x + w // 2, y - 4, x + w // 2 + 26, y + 6, RED)
    cv.circle(x + w // 2, y + 20, 11, WHITE)
    cv.line(x + w // 2, y + 20, x + w // 2, y + 12, INK, 2)
    cv.line(x + w // 2, y + 20, x + w // 2 + 6, y + 22, INK, 2)
    cv.rect(x + w // 2 - 8, y + 36, 16, 10, NAVY)
    for wx in range(x + 14, x + w - 14, 26):
        cv.rect(wx, y + h - 12, 14, 8, (90, 90, 100))

def scene_korea(cv, x, y, w, h):
    cv.rect(x, y, w, h, (16, 28, 52))
    cv.hline(x + 8, y + 14, w - 16, (40, 60, 90))
    cv.hline(x + 8, y + 28, w - 16, (40, 60, 90))
    cv.hline(x + 8, y + 42, w - 16, (40, 60, 90))
    # falling chart
    cv.line(x + 10, y + 8, x + 34, y + 16, RED, 2)
    cv.line(x + 34, y + 16, x + 58, y + 14, RED, 2)
    cv.line(x + 58, y + 14, x + 82, y + 30, RED, 2)
    cv.line(x + 82, y + 30, x + 104, y + 44, RED, 2)
    cv.circle(x + 10, y + 8, 3, GOLD)
    cv.circle(x + 34, y + 16, 3, GOLD)
    cv.circle(x + 58, y + 14, 3, GOLD)
    cv.circle(x + 82, y + 30, 3, GOLD)
    cv.circle(x + 104, y + 44, 3, GOLD)
    # warning triangle
    cv.tri(x + 122, y + 42, x + 146, y + 42, x + 134, y + 12, GOLD)
    cv.text(x + 131, y + 26, '!', INK, 1)
    # bars bottom right
    cv.rect(x + 152, y + 34, 8, 12, (30, 140, 90))
    cv.rect(x + 164, y + 28, 8, 18, RED)
    cv.rect(x + 176, y + 38, 8, 8, (30, 140, 90))

def scene_kennedy(cv, x, y, w, h):
    cv.rect(x, y, w, h, (40, 20, 40))
    cv.rect(x + 14, y + 8, w - 28, h - 16, (120, 30, 30))
    cv.rect(x + 30, y + 14, 14, h - 28, GOLD)
    cv.rect(x + w - 44, y + 14, 14, h - 28, GOLD)
    cv.rect(x + 56, y + 10, w - 112, 8, GOLD)
    cv.circle(x + w // 2, y + 22, 7, GOLD)
    cv.rect(x + 60, y + h - 16, w - 120, 5, (200, 180, 120))
    person(cv, x + 60, y + h - 30, 12, WHITE)
    person(cv, x + w - 66, y + h - 30, 12, WHITE)

def scene_huang(cv, x, y, w, h):
    cv.rect(x, y, w, h, (16, 28, 52))
    cv.rect(x + 40, y + 20, 110, 20, (20, 90, 60))
    cv.rect(x + 52, y + 25, 86, 10, (30, 140, 90))
    for px in range(x + 58, x + 130, 12):
        cv.rect(px, y + 27, 6, 6, GOLD)
    cv.circle(x + 170, y + 18, 8, WHITE)
    cv.rect(x + 20, y + h - 16, w - 40, 5, LGREY)
    cv.rect(x + 30, y + h - 11, w - 60, 4, GREY)

def scene_holiday(cv, x, y, w, h):
    cv.rect(x, y, w, h, (30, 16, 44))
    cv.circle(x + w // 2, y + 26, 18, INK)
    cv.ring(x + w // 2, y + 26, 18, GOLD, 2)
    cv.ring(x + w // 2, y + 26, 11, GOLD, 2)
    cv.circle(x + w // 2, y + 26, 4, RED)
    cv.rect(x + 20, y + h - 18, 8, 12, (200, 200, 200))
    cv.circle(x + 24, y + h - 20, 6, (220, 220, 220))
    cv.rect(x + w - 28, y + h - 18, 8, 12, (200, 200, 200))
    cv.circle(x + w - 24, y + h - 20, 6, (220, 220, 220))

def scene_deputies(cv, x, y, w, h):
    sky(cv, x, y, w, h, SKY2, SAND)
    cv.rect(x, y + h - 14, w, 14, GREY)
    cv.rect(x + 24, y + 26, 110, 16, NAVY2)
    cv.rect(x + 44, y + 14, 56, 12, NAVY2)
    cv.rect(x + 50, y + 17, 18, 7, SKY)
    cv.rect(x + 74, y + 17, 18, 7, SKY)
    cv.rect(x + 142, y + 28, 26, 10, RED)
    cv.circle(x + 48, y + h - 14, 5, INK)
    cv.circle(x + 112, y + h - 14, 5, INK)
    cv.circle(x + 30, y + 10, 4, RED)
    cv.circle(x + 42, y + 10, 4, (80, 140, 255))
    person(cv, x + 168, y + h - 28, 14, TEAL)

def scene_ice(cv, x, y, w, h):
    sky(cv, x, y, w, h, SKY2, SKY)
    cv.rect(x + 16, y + 12, 56, 30, (140, 140, 150))
    cv.rect(x + 22, y + 18, 8, 8, WHITE)
    cv.rect(x + 40, y + 18, 8, 8, WHITE)
    cv.rect(x + 58, y + 18, 8, 8, WHITE)
    cv.rect(x + 100, y + 20, 48, 22, (110, 110, 120))
    cv.rect(x + 108, y + 26, 8, 8, WHITE)
    cv.rect(x + 126, y + 26, 8, 8, WHITE)
    cv.rect(x, y + h - 12, w, 12, GREY)
    cv.circle(x + w // 2, y + 22, 11, GOLD)
    cv.rect(x + w // 2 - 2, y + 26, 4, 8, NAVY)
    person(cv, x + 40, y + h - 28, 14, NAVY2)
    person(cv, x + 150, y + h - 28, 14, ORANGE)

def scene_sydney(cv, x, y, w, h):
    sky(cv, x, y, w, h, SKY2, (250, 220, 140))
    sun(cv, x + w - 24, y + 14, 8)
    cv.rect(x, y + h - 14, w, 14, (40, 110, 160))
    # harbour bridge arc
    for ax in range(x + 8, x + w - 8, 4):
        yy = y + 30 - int(12 * (1 - ((ax - (x + w // 2)) / (w // 2.0)) ** 2))
        cv.rect(ax, yy, 4, 2, INK)
    cv.vline(x + 14, y + 22, 18, INK)
    cv.vline(x + w - 16, y + 22, 18, INK)
    # opera house sails
    cv.tri(x + 20, y + h - 14, x + 44, y + 22, x + 68, y + h - 14, WHITE)
    cv.tri(x + 52, y + h - 14, x + 84, y + 16, x + 116, y + h - 14, (240, 240, 240))
    cv.tri(x + 100, y + h - 14, x + 128, y + 24, x + 156, y + h - 14, WHITE)
    cv.rect(x + 20, y + h - 17, 136, 3, BROWN)

# ---- world map --------------------------------------------------------------
def scene_map(cv, x, y, w, h, pins):
    cv.rect(x, y, w, h, (190, 215, 235))
    cv.rect(x, y + h - 18, w, 18, (60, 130, 180))
    # schematic continents (rects + triangles, labelled)
    cv.rect(x + 18, y + 22, 52, 34, (120, 160, 90))      # N America
    cv.rect(x + 30, y + 58, 34, 26, (110, 150, 85))      # S America
    cv.rect(x + 96, y + 18, 34, 30, (150, 170, 100))     # Europe
    cv.rect(x + 92, y + 50, 44, 40, (200, 170, 90))      # Africa
    cv.rect(x + 146, y + 14, 84, 42, (190, 150, 90))     # Asia
    cv.rect(x + 146, y + 58, 44, 22, (170, 140, 90))     # SE Asia
    cv.rect(x + 216, y + 76, 52, 22, (200, 180, 110))    # Oceania
    cv.text(x + 22, y + 10, 'USA', INK, 1)
    cv.text(x + 98, y + 6, 'EU', INK, 1)
    cv.text(x + 98, y + 94, 'AFR', INK, 1)
    cv.text(x + 168, y + 4, 'ASIA', INK, 1)
    cv.text(x + 224, y + 102, 'AUS', INK, 1)
    for (num, px, py) in pins:
        cv.circle(x + px, y + py, 7, RED)
        cv.ring(x + px, y + py, 7, WHITE, 1)
        cv.text_c(x + px - 7, y + py - 3, 14, str(num), WHITE, 1)

# ---- data -------------------------------------------------------------------
LEADS = [
    ("1 - PAKISTAN", scene_reko, RED,
     ["HOSTAGES AT REKO DIQ", "MINE CAMP ATTACKED"],
     "MILITANTS HIT BARRICK'S COPPER-GOLD CAMP IN BALOCHISTAN AND TOOK 3-4 HOSTAGES, INCLUDING FOREIGNERS. TROOPS ARE TRYING TO FREE THEM.",
     "REUTERS - 5 DEC"),
    ("2 - MARKETS", scene_btc, NAVY2,
     ["BITCOIN BELOW $50,000", "LOWEST SINCE AUG 2024"],
     "BITCOIN FELL TO $45,449 BY 07:01 WIB SATURDAY, ITS FIRST TIME BELOW $50,000 SINCE AUGUST 2024. $2.81BN OF LEVERAGED BETS BURNED IN 24H.",
     "WSJ - DECRYPT - 5 DEC"),
    ("3 - USA", scene_bolton, TEAL,
     ["BOLTON GETS 6 MONTHS", "FOR CLASSIFIED NOTES"],
     "THE EX-NATIONAL SECURITY ADVISER WAS JAILED FOR MISHANDLING CLASSIFIED NOTES FROM HIS MEMOIR. PROSECUTORS WANTED 5 YEARS; HE MUST ALSO PAY $2.25M.",
     "AP - WSJ - 5 DEC ASIA"),
]

MEDIUMS = [
    (scene_chess, ["GUKESH DRAWS", "GAME 9"], ["41 MOVES. SCORE", "3.5-5.5. REST TODAY."], False),
    (scene_vote, ["GAMBIA VOTES", "TODAY"], ["1.15M VOTERS. 7", "CANDIDATES. MARBLES."], True),
    (scene_hasan, ["HASAN EXECUTION", "DUE TODAY"], ["COURT REFUSES HALT.", "FIRING SQUAD, SAT."], True),
    (scene_korea, ["KOREA CRYPTO", "PANIC"], ["BTC TAGGED 'DANGER' ON UPBIT.", "FEAR 6/100. DOWN 62% FROM OCT"], False),
    (scene_kennedy, ["KENNEDY CENTER", "CLOSES 2 YEARS"], ["JUDGE ALLOWS SHUT.", "HONORS STILL MONDAY."], False),
    (scene_huang, ["HUANG FACES HOUSE", "PANEL 10 DEC"], ["CLASSIFIED HEARING.", "AFTER SENATE GRILLING."], False),
    (scene_holiday, ["BILLIE HOLIDAY", "PARDONED"], ["TRUMP, POSTHUMOUS.", "DRUG CONVICTION."], False),
    (scene_deputies, ["4 TEXAS DEPUTIES", "SHOT"], ["SUSPECT DEAD IN", "STANDOFF, HOUSTON."], False),
    (scene_ice, ["ICE SHOOTS MAN", "IN TEXAS"], ["POLICE CONFIRM", "SHOOTING, FRIDAY."], False),
    (scene_sydney, ["SYDNEY COOLS", "TO 27C"], ["AFTER 41.1C PEAK.", "WBBL FINAL TONIGHT."], False),
]

DIGEST = [
    "14 SPICEJET GROUNDS FLIGHTS 5-10 DEC",
    "15 TRUMP TO ARIZONA FOR AI JOBS",
    "16 AI STOCKS DRAG WALL ST DOWN",
    "17 GAZA RAINS FLOOD CAMPS",
    "18 MITSOTAKIS IN ABU DHABI - DUE",
    "19 KING PHILIPPE ENDS LEBANON VISIT",
    "20 INDIA-CANADA TRADE TALKS END",
    "21 N. CYPRUS VOTES SUNDAY - DUE",
    "22 BABIS TO VIETNAM SUNDAY - DUE",
    "23 WBBL FINAL TONIGHT - DUE",
    "24 CHELSEA V LIVERPOOL - DUE",
    "25 WWC PLAYOFFS TODAY - DUE",
    "26 KRAMPUS RUNS IN SALZBURG - DUE",
    "27 FEAR AND GREED 6/100",
    "28 SANTA CLAUS IN SINGAPORE - DUE",
    "29 KASHMIR RAINS END DRY SPELL",
    "30 VANCE MEETS QATARI, EMIRATI ENVOYS",
    "31 TRUMP DEFENDS HUANG",
    "32 SYRIA WON'T PAY ASSAD-ERA DEBTS",
    "33 GAGAN NARANG TAKES IOA HELM",
    "34 SMAT FINAL SET: ANDHRA V BARODA",
    "35 WORLD SOIL DAY + VOLUNTEER DAY",
    "36 FED MEETS 8-9 DEC - DUE",
]

STATS = [
    ("3-4", "HOSTAGES"),
    ("$45,449", "BITCOIN 07:01 WIB"),
    ("6 MONTHS", "BOLTON JAIL"),
    ("1,146,474", "GAMBIA VOTERS"),
    ("3.5-5.5", "CHESS SCORE"),
    ("$2.81BN", "LIQUIDATED 24H"),
]

TIMELINE = [
    "02:33 BOLTON SENTENCED", "06:35 REKO DIQ REPORTED",
    "07:01 BTC BELOW $50K", "15:00 GAMBIA POLLS OPEN",
    "15:20 WBBL FINAL",
]

PINS = [(1, 160, 26), (2, 70, 112), (3, 30, 30), (4, 112, 26), (5, 104, 64),
        (6, 24, 46), (7, 208, 30), (8, 58, 32), (9, 52, 46), (10, 238, 86),
        (11, 188, 40), (12, 140, 26), (13, 196, 52)]

DATECHECK_L = ["KIM RETURNS HOME - 4 DEC", "MONASH BREACH - 4 DEC",
               "WILSON SWORN IN - 4 DEC", "KYIV MOURNING, 13 DEAD - 4 DEC"]
DATECHECK_R = ["GAZA FORCE - 3 DEC GMT", "TSMC DUE - 4 DEC",
               "RBI TO 6% - 4 DEC", "SAROV BLAST, 5 DEAD - 4 DEC",
               "BUFFETT BURIED - 3 DEC"]

# ---- layout -----------------------------------------------------------------
def build():
    cv = Canvas()
    cv.rect(0, 0, W, H, PAPER)
    # masthead
    cv.rect(8, 8, 1008, 88, NAVY)
    cv.rect(8, 8, 1008, 4, GOLD)
    cv.text_c(8, 16, 1008, "SATURDAY 5 DECEMBER 2026", WHITE, 4)
    cv.text_c(8, 62, 1008, "36 STORIES - 10 REGIONS - ONE DAY - EVERY STORY DATED", GOLD, 2)
    # stat banner
    for i, (val, lab) in enumerate(STATS):
        x = 8 + i * 168
        cv.rect(x, 100, 166, 48, NAVY2 if i % 2 == 0 else TEAL)
        cv.frame(x, 100, 166, 48, GOLD, 1)
        cv.text_c(x, 108, 166, val, WHITE, 2)
        cv.text_c(x, 130, 166, lab, GOLD, 1)
    # leads
    for i, (kick, fn, kc, heads, summ, chip) in enumerate(LEADS):
        x = 8 + i * 342
        cv.begin("lead%d" % (i + 1))
        cv.frame(x, 152, 324, 300, INK, 2)
        cv.rect(x + 2, 154, 320, 20, kc)
        cv.text(x + 10, 159, kick, WHITE, 1)
        fn(cv, x + 2, 174, 320, 148)
        yy = 328
        for ln in heads:
            cv.text(x + 10, yy, ln, INK, 2)
            yy += 16
        for ln in wrap(summ, 308, 1):
            cv.text(x + 10, yy, ln, INK, 1)
            yy += 10
        cv.rect(x + 10, 420, 304, 22, LGREY)
        cv.text(x + 16, 427, chip, RED, 1)
    # timeline
    cv.panel = None
    cv.rect(8, 456, 1008, 36, CREAM)
    cv.frame(8, 456, 1008, 36, INK, 1)
    cv.text(16, 461, "THE DAY, HOUR BY HOUR (WIB)", RED, 1)
    items = " / ".join(TIMELINE)
    cv.text_c(8, 476, 1008, items, INK, 1)
    # mediums
    for i, (fn, heads, summ, due) in enumerate(MEDIUMS):
        r, c = divmod(i, 5)
        x = 8 + c * 202
        y = 496 + r * 124
        cv.begin("med%d" % (i + 1))
        cv.frame(x, y, 196, 116, INK, 1)
        fn(cv, x + 1, y + 1, 194, 56)
        if due:
            cv.rect(x + 152, y + 4, 40, 14, RED)
            cv.text(x + 158, y + 7, "DUE", WHITE, 1)
        yy = y + 60
        for ln in heads:
            if ln:
                cv.text(x + 6, yy, ln, INK, 2)
                yy += 15
        for ln in summ:
            cv.text(x + 6, yy, ln, INK, 1)
            yy += 9
    # map + digest
    cv.begin("map")
    cv.frame(8, 740, 300, 196, INK, 1)
    cv.rect(9, 741, 298, 18, NAVY)
    cv.text(16, 746, "THE WORLD IN ONE PAGE", WHITE, 1)
    scene_map(cv, 9, 759, 298, 176, PINS)
    cv.panel = None
    cv.frame(316, 740, 700, 196, INK, 1)
    cv.rect(317, 741, 698, 18, NAVY)
    cv.text(324, 746, "THE REST OF THE DAY - NUMBERED", WHITE, 1)
    for i, ln in enumerate(DIGEST):
        col, row = divmod(i, 13)
        cv.text(324 + col * 348, 764 + row * 13, ln, INK, 1)
    # footer: DATE CHECK + HOW SURE
    cv.frame(8, 940, 620, 76, RED, 2)
    cv.rect(10, 942, 616, 18, RED)
    cv.text(16, 947, "DATE CHECK - LEFT OUT ON PURPOSE", WHITE, 1)
    for i, ln in enumerate(DATECHECK_L):
        cv.text(16, 964 + i * 11, ln, INK, 1)
    for i, ln in enumerate(DATECHECK_R):
        cv.text(322, 964 + i * 11, ln, INK, 1)
    cv.text(16, 1006, "DATES: FIRST REPORT IN ASIA (WIB)", RED, 1)
    cv.frame(636, 940, 380, 76, INK, 1)
    cv.rect(637, 941, 378, 18, NAVY)
    cv.text(644, 946, "HOW SURE", WHITE, 1)
    cv.text(644, 964, "CONFIRMED - WIRE-REPORTED FACT", INK, 1)
    cv.text(644, 975, "REPORTED - SINGLE WIRE REPORT", INK, 1)
    cv.text(644, 986, "DUE - SCHEDULED TODAY, NOT DONE", INK, 1)
    cv.text(644, 997, "SOURCES: REUTERS AP WSJ COINDESK HINDU", INK, 1)
    cv.text(644, 1006, "IRLKOREA FINNHUB BOM CRICBUZZ DIARY", INK, 1)
    return cv

def main():
    cv = build()
    os.makedirs("/output", exist_ok=True)
    data = cv.png_bytes()
    with open("/output/entry.png", "wb") as f:
        f.write(data)
    for name in sorted(cv.counts):
        print("PANEL %s elements=%d colours=%d" % (name, cv.counts[name], len(cv.colours[name])))
    print("WROTE /output/entry.png bytes=%d" % len(data))

if __name__ == "__main__":
    main()
