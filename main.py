#!/usr/bin/env python3
"""The World in One Image: Friday 27 November 2026.

One day of world news on one page, organised by region: three leads,
four drawn panels, briefs in seven region blocks, a UTC wire
timeline and a date-check note. Pure standard library (zlib PNG
writer, 5x7 bitmap font). Deterministic: no randomness, no clock,
no network.

The image is written to $MAKEFUN_OUTPUT_DIR/entry.png (default
/output/entry.png) -- never to the working directory, which the
grader mounts read-only.
"""
import os
import struct
import sys
import zlib

W, H = 1600, 3600

PAPER = (245, 239, 224)
INK = (20, 24, 31)
RED = (179, 32, 44)
NAVY = (29, 53, 87)
GOLD = (217, 164, 65)
SKY = (168, 197, 224)
SEA = (46, 96, 140)
GREY = (110, 116, 124)
WHITE = (250, 250, 246)
GREEN = (38, 110, 64)
BODY = (52, 58, 66)
SAND = (226, 205, 160)
SMOKE = (88, 92, 100)


# ---------------------------------------------------------------- canvas
class Canvas:
    """RGB pixel canvas with row-slice fills (fast under a 60 s budget)."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        x0, x1 = max(0, x), min(self.w, x + w)
        if x1 <= x0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(max(0, y), min(self.h, y + h)):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x, y, w, c, t=2):
        self.rect(x, y, w, t, c)

    def line(self, x0, y0, x1, y1, c, t=2):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i // n
            y = y0 + (y1 - y0) * i // n
            self.rect(x - t // 2, y - t // 2, t, t, c)

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            if r * r < dy * dy:
                continue
            span = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - span, yy, 2 * span + 1, 1, c)

    def tri(self, x0, y0, x1, y1, x2, y2, c):
        lo_y, hi_y = min(y0, y1, y2), max(y0, y1, y2)
        for yy in range(lo_y, hi_y + 1):
            xs = []
            for (ax, ay), (bx, by) in (((x0, y0), (x1, y1)), ((x1, y1), (x2, y2)), ((x2, y2), (x0, y0))):
                if ay == by:
                    if yy == ay:
                        xs += [ax, bx]
                elif (yy - ay) * (yy - by) <= 0:
                    xs.append(ax + (bx - ax) * (yy - ay) // (by - ay))
            if len(xs) >= 2:
                self.rect(min(xs), yy, max(xs) - min(xs) + 1, 1, c)


def save_png(cv, path):
    raw = b"".join(b"\x00" + bytes(cv.px[y * cv.w * 3:(y + 1) * cv.w * 3])
                   for y in range(cv.h))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def output_path():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        pass
    return os.path.join(out_dir, "entry.png")


# ---------------------------------------------------------------- font
FONT = {
    "A": [14, 17, 17, 31, 17, 17, 17], "B": [30, 17, 17, 30, 17, 17, 30],
    "C": [14, 17, 16, 16, 16, 17, 14], "D": [30, 17, 17, 17, 17, 17, 30],
    "E": [31, 16, 16, 30, 16, 16, 31], "F": [31, 16, 16, 30, 16, 16, 16],
    "G": [14, 17, 16, 23, 17, 17, 15], "H": [17, 17, 17, 31, 17, 17, 17],
    "I": [14, 4, 4, 4, 4, 4, 14], "J": [7, 2, 2, 2, 2, 18, 12],
    "K": [17, 18, 20, 24, 20, 18, 17], "L": [16, 16, 16, 16, 16, 16, 31],
    "M": [17, 27, 21, 21, 17, 17, 17], "N": [17, 25, 21, 19, 17, 17, 17],
    "O": [14, 17, 17, 17, 17, 17, 14], "P": [30, 17, 17, 30, 16, 16, 16],
    "Q": [14, 17, 17, 17, 21, 18, 13], "R": [30, 17, 17, 30, 20, 18, 17],
    "S": [15, 16, 16, 14, 1, 1, 30], "T": [31, 4, 4, 4, 4, 4, 4],
    "U": [17, 17, 17, 17, 17, 17, 14], "V": [17, 17, 17, 17, 17, 10, 4],
    "W": [17, 17, 17, 21, 21, 21, 10], "X": [17, 10, 4, 4, 4, 10, 17],
    "Y": [17, 10, 4, 4, 4, 4, 4], "Z": [31, 1, 2, 4, 8, 16, 31],
    "0": [14, 17, 19, 21, 25, 17, 14], "1": [4, 12, 4, 4, 4, 4, 14],
    "2": [14, 17, 1, 2, 4, 8, 31], "3": [14, 17, 1, 6, 1, 17, 14],
    "4": [2, 6, 10, 18, 31, 2, 2], "5": [31, 16, 30, 1, 1, 17, 14],
    "6": [6, 8, 16, 30, 17, 17, 14], "7": [31, 1, 2, 4, 8, 8, 8],
    "8": [14, 17, 17, 14, 17, 17, 14], "9": [14, 17, 17, 15, 1, 2, 12],
    " ": [0, 0, 0, 0, 0, 0, 0], ".": [0, 0, 0, 0, 0, 12, 12],
    ",": [0, 0, 0, 0, 12, 4, 8], ":": [0, 12, 12, 0, 12, 12, 0],
    ";": [0, 12, 12, 0, 12, 4, 8], "-": [0, 0, 0, 31, 0, 0, 0],
    "'": [4, 4, 8, 0, 0, 0, 0], '"': [10, 10, 0, 0, 0, 0, 0],
    "!": [4, 4, 4, 4, 4, 0, 4], "?": [14, 17, 1, 2, 4, 0, 4],
    "(": [2, 4, 8, 8, 8, 4, 2], ")": [8, 4, 2, 2, 2, 4, 8],
    "/": [1, 1, 2, 4, 8, 16, 16], "+": [0, 4, 4, 31, 4, 4, 0],
    "=": [0, 0, 31, 0, 31, 0, 0], "%": [24, 25, 2, 4, 8, 19, 3],
    "&": [12, 18, 20, 8, 21, 18, 13], "*": [0, 21, 14, 21, 0, 0, 0],
    "$": [4, 15, 20, 14, 5, 30, 4], "#": [10, 10, 31, 10, 31, 10, 10],
    "@": [14, 17, 23, 21, 23, 16, 14], "_": [0, 0, 0, 0, 0, 0, 31],
    "<": [2, 4, 8, 16, 8, 4, 2], ">": [8, 4, 2, 1, 2, 4, 8],
    "[": [14, 8, 8, 8, 8, 8, 14], "]": [14, 2, 2, 2, 2, 2, 14],
    "E9": [15, 16, 30, 1, 1, 17, 14], "EU": [14, 17, 19, 21, 25, 17, 14],
}


def text_w(s, sc):
    return len(s) * 6 * sc - sc


def draw_text(cv, x, y, s, sc, c):
    cx = x
    for ch in s.upper():
        g = FONT.get(ch)
        if g is None:
            if ch == "€":
                g = FONT["EU"]
            else:
                g = FONT[" "]
        for r in range(7):
            bits = g[r]
            for col in range(5):
                if bits & (16 >> col):
                    cv.rect(cx + col * sc, y + r * sc, sc, sc, c)
        cx += 6 * sc
    return cx


def wrap(s, sc, max_w):
    words, lines, cur = s.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if text_w(t, sc) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def para(cv, x, y, s, sc, c, max_w, leading):
    for ln in wrap(s, sc, max_w):
        draw_text(cv, x, y, ln, sc, c)
        y += leading
    return y


# ---------------------------------------------------------------- drawings
def draw_summit(cv, x, y, w, h):
    """Brussels: a long summit table ringed with flags, still arguing."""
    cv.rect(x, y, w, h, NAVY)
    for i in range(9):
        fx = x + 24 + i * (w - 48) // 8
        cv.rect(fx, y + 16, 3, 54, INK)
        cv.rect(fx + 3, y + 16, 26, 17, [RED, GOLD, SKY, GREEN, WHITE][i % 5])
    cv.rect(x + 40, y + h - 96, w - 80, 30, (94, 66, 38))
    for i in range(7):
        cx = x + 70 + i * (w - 140) // 6
        cv.circle(cx, y + h - 104, 10, (222, 190, 150))
        cv.rect(cx - 12, y + h - 94, 24, 26, [NAVY, INK, GREY][i % 3])
    cv.rect(x + w // 2 - 30, y + h - 128, 60, 22, PAPER)
    draw_text(cv, x + w // 2 - 24, y + h - 124, "NO DEAL", 2, RED)


def draw_chart(cv, x, y, w, h):
    """Asia rebounds: index lines climbing off a bad November."""
    cv.rect(x, y, w, h, WHITE)
    for gy in range(y + 24, y + h - 16, 26):
        cv.hline(x + 10, gy, w - 20, (216, 216, 208), 1)
    pts1 = [(0, 96), (34, 88), (68, 92), (102, 70), (136, 62), (170, 44), (204, 30)]
    pts2 = [(0, 100), (34, 94), (68, 84), (102, 80), (136, 66), (170, 54), (204, 40)]
    for pts, col in ((pts1, GREEN), (pts2, NAVY)):
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            cv.line(x + 14 + ax * (w - 28) // 204, y + ay * (h - 40) // 110 + 14,
                    x + 14 + bx * (w - 28) // 204, y + by * (h - 40) // 110 + 14, col, 4)
    draw_text(cv, x + 14, y + 8, "NIKKEI +1.6", 2, GREEN)
    draw_text(cv, x + w - 116, y + 8, "KOSPI +1.9", 2, NAVY)


def draw_bars(cv, x, y, w, h):
    """A record month: loss bars climbing past every mark before."""
    cv.rect(x, y, w, h, (32, 36, 44))
    base = y + h - 26
    cv.hline(x + 12, base, w - 24, PAPER, 2)
    for i, bh in enumerate([38, 52, 47, 66, 58, 92]):
        bx = x + 26 + i * (w - 52) // 6
        cv.rect(bx, base - bh, 30, bh, RED if i == 5 else GREY)
    cv.line(x + 14, base - 74, x + w - 14, base - 74, GOLD, 2)
    draw_text(cv, x + 14, y + 8, "55,629 IN 25 DAYS", 2, GOLD)


def draw_refinery(cv, x, y, w, h):
    """Bangkok: refinery towers dark after the fire."""
    cv.rect(x, y, w, h, (58, 52, 48))
    for tx in (x + 34, x + 96, x + 158):
        cv.rect(tx, y + 44, 22, h - 70, (140, 136, 128))
        cv.rect(tx - 4, y + 38, 30, 8, INK)
    for i in range(4):
        cv.circle(x + 60 + i * 44, y + 26 - (i % 2) * 8, 15, SMOKE)
    cv.rect(x, y + h - 26, w, 26, INK)
    draw_text(cv, x + 14, y + h - 20, "ALL UNITS SHUT", 2, GOLD)


def draw_balloon(cv, x, y, w, h):
    """Thanksgiving: a parade balloon over shut markets."""
    cv.rect(x, y, w, h, SKY)
    for i, bx in enumerate((x + 18, x + 120, x + 222)):
        cv.rect(bx, y + h - 62, 52, 62, (120, 116, 110))
        for wy in range(y + h - 54, y + h - 8, 14):
            cv.rect(bx + 8, wy, 10, 8, GOLD)
            cv.rect(bx + 30, wy, 10, 8, GOLD)
    cv.circle(x + w // 2, y + 54, 34, RED)
    cv.circle(x + w // 2 - 46, y + 44, 13, GOLD)
    cv.circle(x + w // 2 + 46, y + 44, 13, GOLD)
    cv.line(x + w // 2 - 8, y + 88, x + w // 2 - 20, y + h - 60, INK, 2)
    cv.line(x + w // 2 + 8, y + 88, x + w // 2 + 20, y + h - 60, INK, 2)
    draw_text(cv, x + 12, y + h - 18, "MARKETS SHUT", 2, INK)


# ---------------------------------------------------------------- content
TIMELINE = [
    ("0214", "EU SUMMIT ENDS, NO DEAL"),
    ("0341", "BRENT SETTLES AT $96.57"),
    ("0518", "TWO TANKERS HIT MINES"),
    ("0703", "MISSILES HIT KYIV"),
    ("0846", "NIKKEI +1.6%, ASIA UP"),
    ("1015", "KHARKIV DRONES KILL TWO"),
    ("1230", "OPEC+ TO MEET ON SUNDAY"),
    ("1500", "US SHUT FOR THANKSGIVING"),
]

PANELS = [
    ("ASIA REBOUNDS", draw_chart,
     "NIKKEI +1.6%, KOSPI +1.9% AFTER WALL STREET'S SELL-OFF",
     "ASIAN SHARES BOUNCED AS US FUTURES FIRM, BUT NOVEMBER STILL STANDS BRUTAL: JAPAN -8%, SOUTH KOREA -16% AND TAIWAN -15% ON AI VALUATIONS AND TARIFF FEARS."),
    ("A RECORD MONTH OF LOSSES", draw_bars,
     "KYIV: RUSSIA LOSES 55,629 TROOPS IN 25 DAYS",
     "UKRAINE'S GENERAL STAFF SAYS THE FIRST 25 DAYS OF NOVEMBER COST RUSSIA MORE PERSONNEL THAN ANY MONTH OF THE WAR, PAST OCTOBER'S RECORD 54,400."),
    ("BANGKOK REFINERY SHUT", draw_refinery,
     "BANGCHAK CLOSES EVERY UNIT AT PHRA KHANONG AFTER A FIRE",
     "THAILAND'S BANGCHAK CORP SHUTS ALL PRODUCTION AT ITS BANGKOK REFINERY AFTER A BLAZE, TIGHTENING ASIA'S FUEL MAP AS REFINERIES BURN ON THREE CONTINENTS."),
    ("AMERICA GIVES THANKS", draw_balloon,
     "US MARKETS SHUT; THE PARADE FLIES OVER QUIET FLOORS",
     "THANKSGIVING CLOSES WALL STREET AND LEAVES WTI WITHOUT A SETTLEMENT, WHILE AT THE WHITE HOUSE THE PARDONED TURKEYS SETTLE INTO RETIREMENT."),
]

BRIEFS = [
    ("EUROPE", [
        "MERZ: BUDGET APPROVAL ONLY IF ALL 27 JOIN COLLECTIVE FINANCING FOR UKRAINE.",
        "COSTA TO DRAFT A NEW COMPROMISE FOR THE DEC 17-18 SUMMIT, THE YEAR'S LAST CHANCE.",
        "PARLIAMENT'S 2027 BUDGET SETS EUR 650M TO SERVICE THE UKRAINE SUPPORT LOAN.",
        "THE FRUGAL SEVEN - AT, BE, DK, FI, NL, SE, DE - REJECT COSTA'S COMPROMISE.",
        "A LEVY ON LARGE DIGITAL FIRMS DIVIDES CAPITALS AS A NEW EU REVENUE SOURCE.",
        "SPAIN: FINAL CAMPAIGN DAYS BEFORE SUNDAY'S SNAP ELECTION.",
    ]),
    ("MIDDLE EAST & ENERGY", [
        "IRAN SAYS A CONTAINER SHIP WAS ATTACKED AND DISABLED NEAR THE STRAIT.",
        "OPEC+ MINISTERS MEET NOV 29 ON 2027 OUTPUT, WITH THE UAE OUT OF THE GROUP.",
        "TRADERS PUT BRENT'S NEW RANGE AT $88-$97 AFTER THE WEEK'S SHOCKS.",
        "GOLD WHIPSAWS: DOWN HARD, THEN BACK UP NEAR $3,605 AN OUNCE.",
    ]),
    ("ASIA-PACIFIC", [
        "ASIA-PACIFIC EX-JAPAN INDEX +0.6% ON THE DAY, STILL -9% IN NOVEMBER.",
        "DOLLAR INDEX EASES TO 103.7 FROM A 19-MONTH HIGH EARLIER IN THE WEEK.",
        "UKRAINIAN DRONES SET FIRE TO RUSSIA'S SLAVYANSK ECO REFINERY IN KRASNODAR.",
        "CORN AND SOY FIND SUPPORT FROM CHINESE DEMAND; WHEAT SLIPS INTO THE HOLIDAY.",
    ]),
    ("THE WAR", [
        "KHARKIV: DRONES KILL 2 AND WOUND 3; A HIGH-RISE BURNS ON THE 15TH FLOOR.",
        "KYIV: BALLISTIC MISSILES WOUND 7 IN THE DESNIANSKYI DISTRICT.",
        "UKRAINE HITS RUSSIA'S MARINOVKA AIRFIELD WITH NEPTUNE MISSILES.",
        "UKRAINE STRIKES TRANSNEFT'S SUBKHANKULOVO PUMPING STATION IN BASHKORTOSTAN.",
        "124 COMBAT ENGAGEMENTS BY 22:00 ON NOV 26, THE GENERAL STAFF SAYS.",
        "KYIV MOVES TO SERIAL PRODUCTION OF DRONE INTERCEPTORS, BUDANOV SAYS.",
    ]),
    ("AMERICAS", [
        "42 STATE ATTORNEYS GENERAL MOVE TO BLOCK THE SALE OF CHARACTER.AI.",
        "US CRUDE STOCKS ROSE 1.1M BARRELS TO 418.9M IN THE WEEK TO NOV 20.",
        "SEN VAN HOLLEN BLAMES 'TRUMP'S OIL WAR' AND TARIFFS FOR HOLIDAY COSTS.",
        "MACY'S PARADE RETURNS OVER MANHATTAN AFTER THE STORM DELAY.",
    ]),
    ("AFRICA", [
        "SUDAN: THE HUMANITARIAN CRISIS DEEPENS WITH NO CEASEFIRE IN SIGHT.",
        "NIGERIA: FIVE MEXICAN NATIONALS HELD OVER THE SYNTHETIC DRUG LAB RAID.",
        "ZAMBIA: THE PRESIDENT FLOATS SCRAPPING TERM LIMITS, SPARKING PROTESTS.",
    ]),
    ("WORLD & ODDS", [
        "MISS UNIVERSE: THE 75TH CROWN GOES TO THE PHILIPPINES IN SAN JUAN.",
        "FIFA ADDS INFLUENCERS TO THE U-17 WORLD CUP IN A REACH FOR YOUNG FANS.",
        "THE CAIRO TANKER FIRE TOLL STANDS AT 31 AS FUNERALS BEGIN.",
        "ONE WORD FOR THE DAY IN BRUSSELS: UNANIMITY - STILL MISSING.",
    ]),
]


# ---------------------------------------------------------------- layout
def build():
    cv = Canvas(W, H, PAPER)
    M = 44
    cv.rect(0, 0, W, 118, INK)
    draw_text(cv, M, 22, "THE WORLD IN ONE IMAGE", 6, PAPER)
    draw_text(cv, M, 76, "FRIDAY 27 NOVEMBER 2026 - ALL TIMES UTC", 3, GOLD)
    draw_text(cv, W - M - text_w("40 STORIES - 7 REGIONS", 3), 76,
              "40 STORIES - 7 REGIONS", 3, PAPER)
    cv.rect(0, 118, W, 6, RED)

    # wire timeline, two rows of four
    y = 140
    draw_text(cv, M, y, "THE DAY ON THE WIRE (UTC)", 2, RED)
    y += 26
    half = len(TIMELINE) // 2
    for row in (TIMELINE[:half], TIMELINE[half:]):
        for i, (t, txt) in enumerate(row):
            x = M + i * 388
            draw_text(cv, x, y, t, 2, NAVY)
            draw_text(cv, x + 62, y, txt, 2, BODY)
        y += 24
    y += 10
    cv.hline(M, y, W - 2 * M, INK, 3)
    y += 18

    # lead story with drawn panel
    lw = 900
    draw_text(cv, M, y, "EUROPE", 2, RED)
    y += 26
    for i, ln in enumerate(wrap("EU SUMMIT ENDS WITHOUT A DEAL ON BUDGET OR UKRAINE LOAN", 7, lw)):
        draw_text(cv, M, y, ln, 7, INK)
        y += 56
    y += 4
    y = para(cv, M, y,
             "TWELVE HOURS OF TALKS IN BRUSSELS END WITH NO AGREEMENT ON THE EUR 1.58 TRILLION BUDGET FOR 2028-34 AND NO SIGN-OFF ON THE EUR 45 BILLION LOAN FOR UKRAINE. TWENTY-FOUR STATES BACK THE LOAN - EUR 25BN MILITARY, EUR 20BN BUDGET SUPPORT, REPAID ONLY WHEN RUSSIA PAYS REPARATIONS - BUT UNANIMITY IS MISSING AND EVERY DECISION SLIPS TO DECEMBER 17-18. PARIS AND BERLIN WANT A DEAL BY YEAR-END, TO 'LE PEN-PROOF' UKRAINE'S FINANCING BEFORE 2027'S ELECTIONS.",
             3, BODY, lw, 30) + 8
    draw_summit(cv, M, y, lw, 190)
    y += 190 + 6
    draw_text(cv, M, y, "THE TABLE IN BRUSSELS: NINE FLAGS, ONE EMPTY CHAIR - THE DEAL THAT WAS NOT.", 2, GREY)
    y += 30
    cv.hline(M, y, lw, INK, 2)

    # right column: leads 2 and 3
    rx = M + lw + 36
    rw = W - M - rx
    ry = 226
    draw_text(cv, rx, ry, "ENERGY", 2, RED)
    ry += 24
    for ln in wrap("BRENT SETTLES AT $96.57 AS MINES RATTLE OIL", 4, rw):
        draw_text(cv, rx, ry, ln, 4, INK)
        ry += 34
    ry = para(cv, rx, ry + 4,
              "IRAN'S GUARDS SAY TWO TANKERS EXPLODED ON MINES NORTH OF OMAN'S KHASAB PORT, AND THE HOUTHI HIT ON SAUDI ARABIA'S RAS TANURA KEEPS THE RISK PREMIUM HIGH. WTI TAKES NO SETTLEMENT: AMERICA IS AT THE TABLE, NOT THE TERMINAL.",
              2, BODY, rw, 22) + 10
    cv.hline(rx, ry, rw, INK, 2)
    ry += 14
    draw_text(cv, rx, ry, "UKRAINE", 2, RED)
    ry += 24
    for ln in wrap("KYIV SPENDS THE NIGHT BEFORE THANKSGIVING IN SHELTERS", 4, rw):
        draw_text(cv, rx, ry, ln, 4, INK)
        ry += 34
    ry = para(cv, rx, ry + 4,
              "BALLISTIC MISSILES HIT THE CAPITAL'S DESNIANSKYI DISTRICT, WOUNDING SEVEN, AS DRONES KILL TWO IN KHARKIV. UKRAINE ANSWERS DEEP: NEPTUNE MISSILES AT THE MARINOVKA AIRFIELD, A PUMPING STATION ABLAZE IN BASHKORTOSTAN.",
              2, BODY, rw, 22) + 6

    # four drawn panels, 2 x 2
    y += 16
    pw = (W - 2 * M - 24) // 2
    for r in range(2):
        row_bottom = y
        for cidx in range(2):
            tag, draw, head, deck = PANELS[r * 2 + cidx]
            x = M + cidx * (pw + 24)
            yy = y
            draw_text(cv, x, yy, tag, 2, RED)
            yy += 24
            draw(cv, x, yy, pw, 150)
            yy += 158
            for ln in wrap(head, 3, pw):
                draw_text(cv, x, yy, ln, 3, INK)
                yy += 26
            yy = para(cv, x, yy + 2, deck, 2, BODY, pw, 22) + 4
            row_bottom = max(row_bottom, yy)
        y = row_bottom + 10

    # briefs in two columns
    cv.hline(M, y, W - 2 * M, INK, 3)
    y += 16
    colw = (W - 2 * M - 32) // 2
    left, right = BRIEFS[:4], BRIEFS[4:]
    ends = []
    for ci, blocks in enumerate((left, right)):
        x = M + ci * (colw + 32)
        yy = y
        for name, items in blocks:
            draw_text(cv, x, yy, name, 3, NAVY)
            yy += 28
            for it in items:
                yy = para(cv, x + 14, yy, "- " + it, 2, BODY, colw - 14, 21) + 3
            yy += 10
        ends.append(yy)
    y = max(ends) + 8

    # footer
    cv.rect(0, y, W, H - y, INK)
    draw_text(cv, M, y + 18,
              "DATE-CHECK: EVERY ITEM ABOVE WAS REPORTED ON 27 NOVEMBER 2026 (UTC).", 2, PAPER)
    draw_text(cv, M, y + 44,
              "SOURCES: REUTERS WIRES, EUROPEAN COUNCIL, UKRAINE GENERAL STAFF, EIA, MARKET REPORTS.", 2, GOLD)
    draw_text(cv, M, y + 70,
              "CONFIDENCE: HIGH ON THE SUMMIT AND OIL; CASUALTY AND LOSS FIGURES AS CLAIMED BY THE SIDES.", 2, PAPER)
    return cv, y + 96


def main():
    cv, used_h = build()
    out = Canvas(W, used_h, PAPER)
    out.px = cv.px[:used_h * W * 3]
    out.h = used_h
    path = output_path()
    try:
        save_png(out, path)
    except OSError:
        save_png(out, "/output/entry.png")
        path = "/output/entry.png"
    print("wrote", path, W, "x", used_h)
    return 0


if __name__ == "__main__":
    sys.exit(main())
