#!/usr/bin/env python3
"""The example signs: pixel art for the 64x16 strip, starring a small steel-blue robot.

Run:   python3 doorsign.py make            -> signs/<name>.gif for every sign here and in my_signs.py
       python3 doorsign.py make on_air     -> just that one
Then:  python3 doorsign.py sheet on_air    -> a PNG of its frames, to check the animation
       python3 doorsign.py show on_air     -> onto the strip

Your own signs go in my_signs.py (see CLAUDE.md), which can use everything in this file.
"""
import math
import sys

from PIL import Image

from doorsign import H, MS, ROOT, SIGN_DIR, W, config, save

# ---------- things you might change ----------
# The contact card at the end of Gone For The Day. Put your own in config.json, not here:
#   "away_email": ["YOUR.NAME@", "EXAMPLE.COM"], "away_phone": "555.0100"
PLACEHOLDER_EMAIL, PLACEHOLDER_PHONE = ["YOUR.NAME@", "EXAMPLE.COM"], "555.0100"
AWAY_EMAIL = config().get("away_email", PLACEHOLDER_EMAIL)    # one page, two small lines; each must fit 64 px (the script checks)
AWAY_PHONE = config().get("away_phone", PLACEHOLDER_PHONE)
EMAIL_SECS, PHONE_SECS = 6, 5                                 # how long each of those pages stays up

K, WHITE = (0, 0, 0), (255, 255, 255)
PAL = {
    "M": (110, 150, 215), "m": (50, 80, 140),      # robot steel, darker joints
    "g": (95, 95, 110), "W": WHITE, "K": K,
    "Y": (255, 210, 0), "O": (255, 120, 0), "R": (255, 0, 0), "r": (110, 0, 0),
    "B": (0, 110, 255), "C": (0, 220, 255), "N": (0, 255, 80),
    "D": (170, 85, 20), "d": (95, 45, 8), "T": (220, 190, 140),
}
GREEN, AMBER, YELLOW, CYAN, RED = PAL["N"], (255, 170, 0), PAL["Y"], PAL["C"], PAL["R"]

# ---------- fonts ----------
def _font(s):
    return {line.split()[0]: line.split()[1:] for line in s.strip().splitlines()}

# BIG: bold condensed, 7 rows drawn double-height = 14 px tall. Space is a 1 px glyph.
BIG = _font("""
A 011110 110011 110011 111111 110011 110011 110011
B 111110 110011 110011 111110 110011 110011 111110
C 011110 110011 110000 110000 110000 110011 011110
D 111100 110110 110011 110011 110011 110110 111100
E 1111 1100 1100 1110 1100 1100 1111
F 11111 11000 11000 11110 11000 11000 11000
G 011110 110011 110000 110111 110011 110011 011110
H 110011 110011 110011 111111 110011 110011 110011
I 11 11 11 11 11 11 11
J 00011 00011 00011 00011 00011 11011 01110
K 110011 110110 111100 111000 111100 110110 110011
L 11000 11000 11000 11000 11000 11000 11111
M 1100011 1110111 1111111 1101011 1100011 1100011 1100011
N 110011 111011 111011 111111 110111 110111 110011
O 011110 110011 110011 110011 110011 110011 011110
P 111110 110011 110011 111110 110000 110000 110000
Q 011110 110011 110011 110011 110111 110110 011011
R 111110 110011 110011 111110 111100 110110 110011
S 011110 110011 110000 011110 000011 110011 011110
T 111111 001100 001100 001100 001100 001100 001100
U 110011 110011 110011 110011 110011 110011 011110
V 110011 110011 110011 110011 110011 011110 001100
W 1100011 1100011 1100011 1101011 1111111 1110111 1100011
X 110011 110011 011110 001100 011110 110011 110011
Y 110011 110011 110011 011110 001100 001100 001100
Z 111111 000011 000110 001100 011000 110000 111111
0 01110 11011 11011 11011 11011 11011 01110
1 011 111 011 011 011 011 011
2 01110 11011 00011 00110 01100 11000 11111
3 11110 00011 00011 01110 00011 00011 11110
4 00011 00111 01111 11011 11111 00011 00011
5 11111 11000 11110 00011 00011 11011 01110
6 01110 11000 11000 11110 11011 11011 01110
7 11111 00011 00011 00110 00110 01100 01100
8 01110 11011 11011 01110 11011 11011 01110
9 01110 11011 11011 01111 00011 00011 01110
@ 0111110 1100011 1101111 1101011 1101111 1100000 0111110
. 00 00 00 00 00 00 11
- 0000 0000 0000 1111 0000 0000 0000
_ 00000 00000 00000 00000 00000 00000 11111
! 11 11 11 11 11 00 11
""")
BIG[" "] = ["0"] * 7

# SMALL: classic 5x7.
SMALL = _font("""
A 01110 10001 10001 11111 10001 10001 10001
B 11110 10001 10001 11110 10001 10001 11110
C 01110 10001 10000 10000 10000 10001 01110
D 11110 10001 10001 10001 10001 10001 11110
E 11111 10000 10000 11110 10000 10000 11111
F 11111 10000 10000 11110 10000 10000 10000
G 01110 10001 10000 10111 10001 10001 01110
H 10001 10001 10001 11111 10001 10001 10001
I 111 010 010 010 010 010 111
J 00111 00010 00010 00010 00010 10010 01100
K 10001 10010 10100 11000 10100 10010 10001
L 10000 10000 10000 10000 10000 10000 11111
M 10001 11011 10101 10101 10001 10001 10001
N 10001 11001 10101 10011 10001 10001 10001
O 01110 10001 10001 10001 10001 10001 01110
P 11110 10001 10001 11110 10000 10000 10000
Q 01110 10001 10001 10001 10101 10010 01101
R 11110 10001 10001 11110 10100 10010 10001
S 01111 10000 10000 01110 00001 00001 11110
T 11111 00100 00100 00100 00100 00100 00100
U 10001 10001 10001 10001 10001 10001 01110
V 10001 10001 10001 10001 10001 01010 00100
W 10001 10001 10001 10101 10101 11011 10001
X 10001 10001 01010 00100 01010 10001 10001
Y 10001 10001 01010 00100 00100 00100 00100
Z 11111 00001 00010 00100 01000 10000 11111
0 01110 10001 10011 10101 11001 10001 01110
1 010 110 010 010 010 010 111
2 01110 10001 00001 00010 00100 01000 11111
3 11110 00001 00001 01110 00001 00001 11110
4 00010 00110 01010 10010 11111 00010 00010
5 11111 10000 11110 00001 00001 10001 01110
6 00110 01000 10000 11110 10001 10001 01110
7 11111 00001 00010 00100 01000 01000 01000
8 01110 10001 10001 01110 10001 10001 01110
9 01110 10001 10001 01111 00001 00010 01100
@ 01110 10001 10111 10101 10111 10000 01110
. 0 0 0 0 0 0 1
- 000 000 000 111 000 000 000
! 1 1 1 1 1 0 1
/ 001 001 010 010 010 100 100
""")
SMALL[" "] = ["00"] * 7

# TINY: 3x5, for fitting a whole email address on one page. O is round so it differs from 0 (and see gaps()).
TINY = _font("""
A 010 101 111 101 101
B 110 101 110 101 110
C 011 100 100 100 011
D 110 101 101 101 110
E 111 100 110 100 111
F 111 100 110 100 100
G 011 100 101 101 011
H 101 101 111 101 101
I 111 010 010 010 111
J 001 001 001 101 010
K 101 101 110 101 101
L 100 100 100 100 111
M 101 111 111 101 101
N 110 101 101 101 101
O 010 101 101 101 010
P 110 101 110 100 100
Q 010 101 101 111 011
R 110 101 110 101 101
S 011 100 010 001 110
T 111 010 010 010 010
U 101 101 101 101 111
V 101 101 101 101 010
W 101 101 111 111 101
X 101 101 010 101 101
Y 101 101 010 010 010
Z 111 001 010 100 111
0 111 101 101 101 111
1 010 110 010 010 111
2 111 001 111 100 111
3 111 001 111 001 111
4 101 101 111 001 001
5 111 100 111 001 111
6 111 100 111 101 111
7 111 001 001 001 001
8 111 101 111 101 111
9 111 101 111 001 111
@ 01110 10101 10111 10000 01110
. 0 0 0 0 1
- 000 000 111 000 000
_ 000 000 000 000 111
""")


def gaps(t, font):
    """Pixels after each letter: 1 - except TINY tucks a full stop against a round letter.
    ponytail: one kerning rule, not a kerning table; that single pixel is what lets the email's second line fit."""
    return [0 if font is TINY and a == "." and font[b][-1][0] == "0" else 1 for a, b in zip(t, t[1:])] + [0]


def width(t, font=BIG):
    return sum(len(font[ch][0]) for ch in t) + sum(gaps(t, font))


# ---------- sprites ('.' = see-through, letters = PAL colours) ----------
HEAD = [".....R.....",      # antenna light
        "..MMMMMMM..",
        ".mKKKKKKKm.",      # black visor; the glowing eyes are drawn in code so they can look around and blink
        ".mKKKKKKKm.",
        "..MMMMMMM..",
        "..MMmmmMM..",      # speaker grille (lights up when it talks)
        "..MMMMMMM.."]
BODY = ["....mmm....",
        "..MMMMMMM..",
        "..MMYMmmM..",
        "..MMMMMMM.."]      # feet are drawn in code so it can walk
_L = [(1, 8, "m"), (0, 9, "m"), (0, 10, "Y")]                       # left arm hanging down, yellow gripper
ARMS = {
    "down": _L + [(9, 8, "m"), (10, 9, "m"), (10, 10, "Y")],
    "wave1": _L + [(9, 8, "m"), (10, 7, "m"), (10, 6, "Y")],
    "wave2": _L + [(9, 8, "m"), (10, 8, "m"), (10, 7, "Y")],
    "up": [(1, 8, "m"), (0, 7, "m"), (0, 6, "Y"), (9, 8, "m"), (10, 7, "m"), (10, 6, "Y")],
    "shh": _L + [(9, 8, "m"), (8, 7, "m"), (7, 6, "m"), (6, 5, "Y")],
    "point": _L + [(9, 8, "m"), (10, 8, "m"), (11, 8, "Y")],
    "knock": [(1, 8, "m"), (0, 8, "m"), (-1, 8, "Y"), (9, 8, "m"), (10, 9, "m"), (10, 10, "Y")],
    "lwave": [(1, 8, "m"), (0, 7, "m"), (0, 6, "Y"), (9, 8, "m"), (10, 9, "m"), (10, 10, "Y")],
    "sneak1": [(1, 8, "m"), (0, 7, "Y"), (9, 8, "m"), (10, 7, "Y")],      # tiptoe: hands held up
    "sneak2": [(1, 8, "m"), (0, 8, "Y"), (9, 8, "m"), (10, 8, "Y")],
}
MIC = [".WWW.", "WgWgW", "WWWWW", "WgWgW", "WWWWW", ".WWW.", "..g..", ".ggg.", "..g..", "..g..", "..g..", ".ggg."]
NOTE = [".YY", ".Y.", ".Y.", "YY.", "YY."]
CARD = ["WWWWWWWWWWW",
        "WWBBWWWWWWW",
        "WWBBWKKKKKW",
        "WBBBBWWWWWW",
        "WBBBBWKKKWW",
        "WWWWWWWWWWW",
        "WKKKKKKKKKW",
        "WWWWWWWWWWW"]
HAND = ["......YYYY.....",
        ".....YYYYYYYYYY",
        ".....YYYYYYYYYY",
        "BBB.YYYYYYOO...",
        "BBBYYYYYYYYY...",
        "BBBYYYYYYOOO...",
        "BBB.YYYYYYYY...",
        ".....YYYYOO....",
        "......YYYYY...."]
CLOCK = ["...WWWWW...",
         "..W.....W..",
         ".W.......W.",
         "W.........W",
         "W.........W",
         "W.........W",
         "W.........W",
         "W.........W",
         ".W.......W.",
         "..W.....W..",
         "...WWWWW..."]


# ---------- drawing ----------
class Cv:
    """One 64x16 frame. Everything goes through dot(), so clipping lives in one place."""

    def __init__(self, bg=K):
        self.im = Image.new("RGB", (W, H), bg)
        self.px = self.im.load()
        self.clip = (0, 0, W, H)

    def dot(self, x, y, c):
        x0, y0, x1, y1 = self.clip
        if x0 <= x < x1 and y0 <= y < y1:
            self.px[x, y] = c

    def box(self, x, y, w, h, c):
        for j in range(h):
            for i in range(w):
                self.dot(x + i, y + j, c)

    def blit(self, rows, x, y):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != ".":
                    self.dot(x + i, y + j, PAL[ch])

    def text(self, t, x, y, c, font=BIG, dy=None):
        """c is a colour or a function (x, y) -> colour; dy(n) nudges letter n vertically."""
        sy = 2 if font is BIG else 1
        for n, (ch, gap) in enumerate(zip(t, gaps(t, font))):
            oy = y + (dy(n) if dy else 0)
            for j, row in enumerate(font[ch]):
                for i, bit in enumerate(row):
                    if bit == "1":
                        for k in range(sy):
                            px, py = x + i, oy + j * sy + k
                            self.dot(px, py, c(px, py) if callable(c) else c)
            x += len(font[ch][0]) + gap

    def centered(self, t, y, c, font=BIG, x0=0, x1=W, **kw):
        self.text(t, x0 + (x1 - x0 - width(t, font)) // 2, y, c, font, **kw)


def bot(cv, x, y, arms="down", look=0, blink=False, sing=False, step=0):
    """Front-view robot, 11 wide x 12 tall. look: -1/0/1 shifts the eyes; blink half-closes them;
    step 1/2 lifts one foot for walking."""
    cv.blit(HEAD, x, y)
    for ex in (3, 6):
        cv.box(x + ex + look, y + (3 if blink else 2), 2, 1 if blink else 2, CYAN)
    if sing:
        cv.box(x + 4, y + 5, 3, 1, YELLOW)
    cv.blit(BODY, x, y + 7)
    for fx in ((2, 7), (2,), (7,))[step]:
        cv.box(x + fx, y + 11, 2, 1, PAL["m"])
    for dx, dy, ch in ARMS[arms]:
        cv.dot(x + dx, y + dy, PAL[ch])


def bubble(cv, x, y, w, h, tail):
    """White speech bubble; tail -1 hangs off the left, +1 off the right."""
    cv.box(x + 1, y, w - 2, h, WHITE)
    cv.box(x, y + 1, w, h - 2, WHITE)
    tx = x - 1 if tail < 0 else x + w
    cv.dot(tx, y + h - 3, WHITE)
    cv.dot(tx, y + h - 2, WHITE)
    cv.dot(tx + tail, y + h - 2, WHITE)


def shimmer(base, band, hi=WHITE):
    """Colour function: a diagonal highlight stripe at x+y == band over a base colour."""
    return lambda x, y: hi if 0 <= x + y - band < 5 else base


def dim(c, k):
    return tuple(int(v * k) for v in c)


def wipe(a, b, n=5):
    """Yellow bar sweeps left to right, replacing frame a with frame b."""
    out = []
    for k in range(1, n + 1):
        x = W * k // (n + 1)
        im = a.copy()
        im.paste(b.crop((0, 0, x, H)), (0, 0))
        im.paste(YELLOW, (x, 0, min(x + 2, W), H))
        out.append(im)
    return out


def zoom(im, cx, cy, z):
    w, h = W / z, H / z
    x0, y0 = min(max(cx - w / 2, 0), W - w), min(max(cy - h / 2, 0), H - h)
    return im.resize((W, H), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h))


DOOR_X = 2                                              # doorway is x=2..12, y=2..14


def door(c, slab=11, rattle=0):
    """The office door at the left, plus the floor. slab = how much of the 11 px door still covers
    the doorway: 11 is shut, 1 is wide open."""
    is_open = slab < 11
    c.box(0, 15, W, 1, (50, 50, 60))                                      # floor
    if is_open:
        c.box(0, 15, 24, 1, (200, 150, 0))                                # light spilling out
    x0 = DOOR_X + rattle
    c.box(x0 - 1, 1, 13, 14, YELLOW if is_open else PAL["T"])             # frame lights up when open
    c.box(x0, 2, 11, 13, K)                                               # dark inside so the robot stands out
    c.box(x0, 2, slab, 13, PAL["D"])                                      # the door itself, hinged left
    if slab >= 5:
        c.box(x0 + 2, 4, slab - 4, 4, PAL["d"])
        c.box(x0 + 2, 10, slab - 4, 4, PAL["d"])
        c.box(x0 + slab - 2, 8, 1, 2, YELLOW)                             # knob


# ---------- the signs ----------
def come_on_in():
    def scene(slab=11, bx=None, by=3, arms="down", step=0, knocks=0, rattle=0, word=None, wy=1, blink=False):
        c = Cv()
        door(c, slab, rattle)
        for n in range(knocks):
            c.text("KNOCK", 31 + n * 3, n * 8, (YELLOW, WHITE)[n], SMALL)
        if word:
            c.centered(word, wy, GREEN, x0=17)
        if bx is not None:
            bot(c, bx, by, arms, step=step, blink=blink)
        return c.im

    def words(i):
        c = Cv()
        hop = i // 2 % 16                                                 # a wave runs through the letters
        c.centered("COME ON IN", 1, shimmer(GREEN, i * 5 % 120 - 20), dy=lambda n: -1 if n == hop else 0)
        return c.im

    f = [scene(bx=x, by=3 - i % 2, step=1 + i % 2) for i, x in enumerate(range(60, 15, -4))]   # robot walks up
    f += [scene(bx=16)]
    f += [scene(bx=16, arms=arm, knocks=k, rattle=r) for k, r, arm in                           # knock knock
          [(0, 0, "knock"), (1, 1, "knock"), (1, 0, "down"), (1, 0, "down"),
           (1, 0, "knock"), (2, 1, "knock"), (2, 0, "down"), (2, 0, "down"), (2, 0, "down")]]
    f += [scene(slab=w, bx=16) for w in (8, 5, 2, 1)]                                           # door swings open
    f += [scene(slab=1, bx=16, arms="up")] * 3
    f += [scene(slab=1, bx=x, by=3 - i % 2, step=1 + i % 2) for i, x in enumerate((12, 8, 4, 2))]   # ...and in it goes
    for word in ("COME", "ON IN!", "COME", "ON IN!"):                                           # waving you in
        f += [scene(slab=1, bx=2, arms=("wave1", "wave2")[k // 2 % 2], word=word, wy=(4, 0, 1)[min(k, 2)],
                    blink=k == 6) for k in range(10)]
    f += wipe(f[-1], words(0))
    f += [words(i) for i in range(30)]
    f += wipe(f[-1], scene())
    return f


def in_a_meeting():
    def table(i, who):
        c = Cv()
        c.box(15, 11, 34, 2, PAL["D"])
        c.box(17, 13, 2, 3, PAL["d"])
        c.box(45, 13, 2, 3, PAL["d"])
        c.box(21, 9, 2, 2, WHITE)                                         # coffee mugs, with steam
        c.box(41, 9, 2, 2, WHITE)
        c.dot(21 + i // 3 % 2, 7, PAL["g"])
        c.dot(41 + (i + 2) // 3 % 2, 7, PAL["g"])
        talk = i % 4 < 2
        bot(c, 2, 4 - ("L" in who and talk), look=1, sing="L" in who and talk)
        bot(c, 51, 4 - ("R" in who and talk), look=-1, sing="R" in who and talk)
        for side, bx, tail in (("L", 15, -1), ("R", 36, 1)):
            if side in who:
                bubble(c, bx, 0, 13, 7, tail)
                for d in range(i // 2 % 4):
                    c.box(bx + 2 + d * 3, 3, 2, 2, K)
        return c.im

    def words(i):
        c = Cv()
        glow = 0.87 + 0.13 * math.sin(i * math.pi / 12)
        c.centered("IN A MEETING", 1, dim(AMBER, glow))
        pos = i * 3 % (W + 10) - 10                                       # "busy" scanner, top and bottom
        for d in range(10):
            c.dot(pos + d, 0, RED)
            c.dot(W - 1 - pos - d, 15, RED)
        return c.im

    def shh(i):
        c = Cv()
        bot(c, 4, 4, "shh", blink=i in (6, 7))
        c.text("SHHH"[: 1 + min(i // 2, 3)], 24, 1, CYAN)
        return c.im

    f = []
    for who, n in (("L", 10), ("R", 10), ("L", 8), ("LR", 8)):
        f += [table(len(f) + i, who) for i in range(n)]
    f += wipe(f[-1], words(0))
    f += [words(i) for i in range(48)]
    f += [shh(i) for i in range(16)]
    return f


def on_air():
    BX, s = 24, "ON AIR"                                                  # lightbox is x=24..63

    def frame(i, lit):
        c = Cv()
        red = dim(RED, 0.85 + 0.15 * math.sin(i * math.pi / 8)) if lit else K
        c.box(BX + 1, 0, 38, 16, PAL["r"])
        c.box(BX, 1, 40, 14, PAL["r"])
        if lit:
            c.box(BX + 1, 0, 38, 16, red)
            c.box(BX, 1, 40, 14, red)
        else:
            c.box(BX + 1, 1, 38, 14, K)
        c.centered(s, 1, WHITE if lit else PAL["r"], x0=BX, x1=W)
        beat = lit and i % 8 < 4
        bot(c, 0, 4 - beat, sing=lit and i % 4 < 2)
        c.blit(MIC, 13, 4)
        if lit:
            for n, col in ((0, "Y"), (9, "C")):                           # two notes drifting up
                t = (i + n) % 18
                c.blit([r.replace("Y", col) for r in NOTE], 19 + (0, 1, 1, 0)[t // 3 % 4], 12 - t)
        return c.im

    flicker = [0, 0, 0, 0, 0, 1, 1, 0, 0]                                 # one blink as it warms up - kept slow on purpose
    return [frame(i, lit) for i, lit in enumerate(flicker + [1] * 62)]


def be_right_back():
    HAND_DIRS = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))

    def stand(arms="down", look=0, bang=False):
        c = Cv()
        bot(c, 14, 4, arms, look=look)
        if bang:
            c.text("!", 28, 0, YELLOW, SMALL)
        return c.im

    def dash(bx):
        c = Cv()
        for row in (6, 9, 12):                                            # speed lines
            c.box(bx - 12, row, 10, 1, PAL["g"])
        bot(c, bx, 4, "sneak1", look=1, step=1)
        return c.im

    def words(word, col, tick, wy=1, bx=None, arms="down"):
        c = Cv()
        c.blit(CLOCK, 1, 2)                                               # ticking clock where the robot stood
        dx, dy = HAND_DIRS[tick % 8]
        for r in range(4):
            c.dot(6 + dx * r, 7 + dy * r, YELLOW)
        c.centered(word, wy, col, x0=14)
        if bx is not None:
            bot(c, bx, 4, arms, look=-1)
        return c.im

    f = [stand()] * 4 + [stand(look=1)] * 3 + [stand("up", bang=True)] * 4    # "oh!"
    f += [dash(x) for x in (18, 28, 42, 60)]                                  # zoom - gone
    tick = 0
    for word, col in (("BE RIGHT", CYAN), ("BACK", WHITE)) * 2:
        f += [words(word, col, tick, 4), words(word, col, tick, 0)]
        for _ in range(4):
            f += [words(word, col, tick)] * 3
            tick += 1
    f += [words("BACK", WHITE, tick, bx=x) for x in (62, 57, 54)]             # leans back in from the right
    for k in range(4):
        f += [words("BACK", WHITE, tick + k // 2, bx=54, arms=("lwave", "knock")[k % 2])] * 2
    f += [words("BACK", WHITE, tick + 2, bx=x) for x in (58, 63)]             # ...and away again
    return f


def gone_for_day():
    def office(slab=11, bx=None, by=3, clip=None, puff=None, dash=False, word=None, wy=1, col=WHITE, **kw):
        c = Cv()
        door(c, slab)
        if puff is not None:                                              # dust from a tiptoe step
            c.dot(puff - 1, 14, PAL["g"])
            c.dot(puff - 3, 13, PAL["g"])
        if dash:
            for row in (5, 8, 11):
                c.box(bx - 12, row, 10, 1, PAL["g"])
        if word:
            c.centered(word, wy, col, x0=15)
        if bx is not None:
            if clip:
                c.clip = clip
            bot(c, bx, by, **kw)
            c.clip = (0, 0, W, H)
        return c.im

    gap = (DOOR_X + 6, 2, DOOR_X + 11, 15)                                # door ajar: a 5 px crack to peek through

    def peek(**kw):
        return office(6, bx=DOOR_X + 3, clip=gap, **kw)

    f = [office()] * 5                                                    # quiet office door...
    f += [office(8)] + [peek()] * 3 + [peek(look=1)] * 4 + [peek(look=-1)] * 4 + [peek(blink=True)] + [peek()] * 2
    f += [office(8)] + [office()] * 4                                     # ...ducks back in
    f += [office(8)] + [peek(look=1)] * 3                                 # one more look
    f += [office(3, bx=DOOR_X), office(1, bx=DOOR_X)]                     # coast is clear
    x = DOOR_X
    for n in range(7):                                                    # tiptoe out: lift, land, lift, land
        if n == 4:                                                        # the door bangs shut behind him - freeze!
            f += [office(1, bx=x, look=-1)] * 3 + [office(5, bx=x, look=-1)]
            f += [office(bx=x, arms="up", look=-1)] * 4
            f += [office(bx=x, arms="shh")] * 8
        slab = 1 if n < 4 else 11
        f += [office(slab, bx=x + 2, by=2, arms="sneak1", step=1 + n % 2, look=1)] * 2
        x += 4
        f += [office(slab, bx=x, arms="sneak2", look=1, puff=x)] * 2
    for arms in ("wave1", "wave2") * 2:                                   # a quick wave goodbye...
        f += [office(bx=x, arms=arms)] * 2
    f += [office(bx=bx, arms="sneak1", step=1, look=1, dash=True) for bx in (x + 6, x + 18, x + 32)]   # ...and he's off
    for word, col in (("GONE", CYAN), ("FOR THE", WHITE), ("DAY", YELLOW)):
        f += [office(word=word, wy=4, col=col), office(word=word, wy=0, col=col)] + [office(word=word, col=col)] * 8

    def pointing(card_y, hand_x=None, bx=None):
        c = Cv()
        c.blit(CARD, 27, card_y)
        if hand_x is not None:
            c.blit(HAND, hand_x, 4)
        if bx is not None:
            bot(c, bx, 4, "knock", look=-1)
        return c.im

    f += [pointing(cy) for cy in (-6, 1, 5, 4)]                           # a contact card drops in
    f += [pointing(4, hx, bx) for hx, bx in ((-10, 62), (-4, 56), (2, 52))]   # hand from the left, robot pops back in
    f += [pointing(4, 2 + d, 52) for d in (0, 4, 8, 4, 8)]                # "that's him!" poke, poke
    last = f[-1]
    f += [zoom(last, 32, 8, z) for z in (1.5, 2.2, 3.5, 6, 12)]           # zoom into the card
    f += [Cv(WHITE).im]

    for sec in range(EMAIL_SECS):                                         # the whole email on one page, held still
        c = Cv()
        for row, line in enumerate(AWAY_EMAIL):
            c.centered(line, 2 + row * 7, (WHITE, CYAN)[row], TINY)
        c.box(0, 15, W * (sec + 1) // EMAIL_SECS, 1, PAL["m"])            # bar along the bottom: time left on this page
        f += [c.im] * 10
    for sec in range(PHONE_SECS):                                         # then the number, big
        c = Cv()
        c.centered(AWAY_PHONE, 1, (GREEN, (150, 255, 180))[sec % 2])
        f += [c.im] * 10
    return f


SIGNS = {"come_on_in": come_on_in, "in_a_meeting": in_a_meeting, "on_air": on_air,
         "be_right_back": be_right_back, "gone_for_day": gone_for_day}


if __name__ == "__main__":
    args = sys.argv[1:]
    docs = "--docs" in args                 # the README's pictures: 8x size, and never anyone's real contact details
    if docs:
        AWAY_EMAIL, AWAY_PHONE = PLACEHOLDER_EMAIL, PLACEHOLDER_PHONE
    elif (ROOT / "my_signs.py").exists():
        import my_signs
        SIGNS.update(my_signs.SIGNS)
    wanted = [a for a in args if a != "--docs"] or list(SIGNS)
    unknown = [n for n in wanted if n not in SIGNS]
    if unknown:
        sys.exit(f"No drawn sign called {', '.join(unknown)}. Drawn signs: {', '.join(SIGNS)}")
    # The check: every headline must physically fit on the strip.
    for t, room, font in [("COME ON IN", W, BIG), ("IN A MEETING", W, BIG), ("BE RIGHT", W - 14, BIG),
                          (AWAY_PHONE, W, BIG)] + [(line, W, TINY) for line in AWAY_EMAIL]:
        assert width(t, font) <= room, f"'{t}' is {width(t, font)} px wide, only {room} px available - shorten or split it"
    out = ROOT / "docs" if docs else SIGN_DIR
    out.mkdir(exist_ok=True)
    for name in wanted:
        frames = SIGNS[name]()
        assert all(im.size == (W, H) for im in frames) and any(im.getbbox() for im in frames), name
        gif = out / f"{name}.gif"
        stored, colours = save(gif, frames, 8 if docs else 1)
        print(f"{name}: {len(frames) * MS / 1000:.1f}s loop, {stored} stored frames, {colours} colours, {gif.stat().st_size / 1024:.0f} KB")
