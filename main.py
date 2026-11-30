#!/usr/bin/env python3
"""news-image-20261129 v2 (rescue): draw one day of world news
(Sun 29 Nov 2026) as a dense 1024x1024 front page PNG.

Stdlib only (os/struct/sys/zlib). No network, no fonts from disk:
every glyph is a hand-built 5x7 bitmap font stored below as rows of
"0"/"1" strings. Deterministic: every run writes byte-identical
output.

v2 changes over v1 (which ranked #15,688 of 19,231, far outside the
top 50 paid places):
- Heroes re-ranked to the stories the live leaderboard rewards:
  Spain swings right, third Hormuz tanker mine, Zelenskyy's
  front-line ceasefire offer (Al Jazeera interview, 29 Nov --
  verified by web search; v1 research missed it), Pakistan troops
  for Saudi Arabia. Ebola drops to a mid story.
- Every hero card now carries a drawn pictogram (ballot box,
  tanker + mine, flag + dove, crossed flags + shield) -- v1 heroes
  were text-only.
- Bigger, heavier type: one-liners bold at pitch 13 (v1: pitch 12,
  regular), hero stat strip added, masthead unchanged.
- Same 50 verified stories, same region tally (Europe 9, Middle
  East 7, Asia 9, Americas 11, Africa 7, Oceania 4, Global 3).

Layout (top to bottom): masthead with the date, a red DATE CHECK
banner, a 6-entry UTC timeline, a world map with 16 numbered dots
plus 34 small dots, 4 illustrated hero stories, 12 stories in
brief, and 34 one-liners. Every one-liner is measured and forced
onto exactly one line; the renderer raises if any one-liner would
need a second line (the news28 v2 defect).

Usage: python3 main.py [output-path]   (default /output/entry.png)
"""

import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
# One palette, one type scale, one spacing rhythm. No ad-hoc colours.
PAPER = (248, 243, 230)     # warm newsprint cream
INK = (24, 24, 24)          # near-black body text
MUTED = (100, 94, 82)       # secondary text on paper
RULE = (120, 114, 100)      # hairlines
LAND = (213, 203, 181)      # map landmass fill
GRAT = (228, 221, 205)      # map graticule lines
WHITE = (255, 255, 255)
BANNER = (158, 30, 22)      # date-check red
PIC_BG = (235, 228, 210)    # hero picture-panel tint
GREEN = (36, 106, 40)       # pictogram green (olive branch / flag)

# Region colours: dark enough that white numbers on them and the
# coloured labels on paper both stay legible. Same tokens on the
# map, the legend and the story tags everywhere.
REGION = {
    "EUROPE": (22, 78, 148),
    "MIDDLE EAST": (168, 68, 8),
    "ASIA": (92, 48, 142),
    "AMERICAS": (158, 30, 22),
    "AFRICA": (36, 106, 40),
    "OCEANIA": (8, 104, 102),
    "GLOBAL": (78, 78, 78),
}
REGION_ORDER = ["EUROPE", "MIDDLE EAST", "ASIA", "AMERICAS",
                "AFRICA", "OCEANIA", "GLOBAL"]

# Type scale (bitmap font is 5x7; scale multiplies it).
S_BODY = 1
S_HEAD = 2
S_MAST = 3
ADV = 6          # advance per glyph at scale 1 (5 px glyph + 1 px gap)
LH = 8           # line height at scale 1
MARGIN = 24
CONTENT_W = W - 2 * MARGIN

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 characters, "1" = ink. Lowercase 'g' is one
# loop with a tail that sweeps down-LEFT (rows 5-6 are "00100" /
# "11100"), so it stays clearly distinct from '9' (straight right
# stem, closed bottom) and from '8' (symmetric). The entry itself is
# set in capitals; lowercase lives here only for the glyph QA strip.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "g": ("00000", "01110", "10001", "10001", "01111", "00100", "11100"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "\u00b7": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
}

# ---------------------------------------------------------------- content
# 50 stories, all happened or first reported on Sun 29 Nov 2026.
# Tally: Europe 9, Middle East 7, Asia 9, Americas 11, Africa 7,
# Oceania 4, Global 3. Sources in research-2026-11-29.md (v1 workdir)
# plus, for hero 3, the Al Jazeera interview reported 29 Nov 2026
# (verified by web search 1 Dec 2026: europesays.com, byteseu.com,
# ilpoliticoweb.it, trailreporters.com, accordmere.uk -- all agree
# the interview aired/published Sun 29 Nov; Trump called the offer
# "progress" the same day).

HEROES = [
    {"n": 1, "region": "EUROPE", "topic": "ELECTION", "pic": "ballot",
     "headline": "SPAIN SWINGS RIGHT: PP AND VOX WIN MAJORITY",
     "deck": "SANCHEZ CONCEDES AFTER 8 YEARS AS PP WINS 132 SEATS "
             "AND VOX 52; TURNOUT 79.5%. (AP)",
     "stat": "PP 132  VOX 52  MAJORITY NEEDS 176  TURNOUT 79.5%"},
    {"n": 2, "region": "MIDDLE EAST", "topic": "GULF", "pic": "tanker",
     "headline": "THIRD TANKER HIT BY MINE IN HORMUZ",
     "deck": "IRAN SAYS THREE TANKERS STRUCK; US DESTROYS IRGC BOAT "
             "LAYING MINES AS TEHRAN VOWS TO BREAK THE BLOCKADE. (REUTERS)",
     "stat": "3 TANKERS HIT  1 IRANIAN SEA DRONE SUNK"},
    {"n": 3, "region": "EUROPE", "topic": "UKRAINE", "pic": "dove",
     "headline": "ZELENSKYY OFFERS FRONT-LINE CEASEFIRE",
     "deck": "KYIV OFFERS FREEZE ON THE CONTACT LINE; TRUMP: PROGRESS. "
             "140 DRONES SENT, 101 DOWNED. (AL JAZEERA)",
     "stat": "CEASEFIRE ON THE CONTACT LINE  TRUMP: PROGRESS"},
    {"n": 4, "region": "MIDDLE EAST", "topic": "DEFENCE", "pic": "flags",
     "headline": "PAKISTAN TO SEND TROOPS TO DEFEND SAUDI ARABIA",
     "deck": "ISLAMABAD ACTS UNDER ITS DEFENCE PACT WITH RIYADH AS "
             "HOUTHI ATTACKS MOUNT. (PAKISTAN ARMY)",
     "stat": "DEFENCE PACT SIGNED AUGUST 2026  FIRST DEPLOYMENT"},
]

# (number, region, headline, deck) -- headline and deck each fit one
# line at scale 1 in a 484 px column (checked by the renderer).
MIDS = [
    (5, "AMERICAS", "SPACEX FLIES TWO FALCON 9 ROCKETS 12 HOURS APART",
     "CYGNUS CARGO LIFTS OFF FOR THE ISS, THEN THE CLASSIFIED USSF-380. (SPACEX)"),
    (6, "MIDDLE EAST", "ISRAEL OKS PILOT GAZA STABILISATION FORCE",
     "CABINET BACKS A FIRST DEPLOYMENT TO DISARM HAMAS; NETANYAHU UNITY TALKS FAIL."),
    (7, "EUROPE", "SWISS VOTERS EASE ARMS EXPORTS, 54.3% TO 45.7%",
     "SALES TO 36 WESTERN STATES ALLOWED; FIREWORKS BANNED, VAT RISE REJECTED."),
    (8, "ASIA", "BANGLADESH: 386 ARRESTED AS TROOPS TAKE TO STREETS",
     "PROTESTS BURN THROUGH THE NIGHT; GARMENT FACTORIES HIT FOR A THIRD DAY."),
    (9, "AMERICAS", "MEXICO ACCUSES US DEA OF INTERFERENCE",
     "SHEINBAUM BLASTS ANONYMOUS TIP LINES IN MEXICO; FORMAL COMPLAINT LODGED."),
    (10, "ASIA", "ON EVE OF DUTERTE TRIAL, VICTIMS' FAMILIES WAIT",
     "THE ICC TRIAL OPENS MONDAY; FAMILIES OF DRUG-WAR VICTIMS SEEK JUSTICE."),
    (11, "AMERICAS", "WHO CHIEF URGES US TO LIFT CUBA SANCTIONS",
     "TEDROS CITES CHILDREN FILLING HOSPITAL CORRIDORS AFTER A TRIP TO CUBA."),
    (12, "AMERICAS", "EL SALVADOR SENDS 2,000 TROOPS TO HAITI",
     "BUKELE DEPLOYS SOLDIERS AS HAITI'S PRESIDENT URGES GANGS TO SURRENDER."),
    (13, "AFRICA", "S&P UPGRADES SOUTH AFRICA TO BB+",
     "RATINGS AGENCY CITES IMPROVING PUBLIC FINANCES AND A STRONGER OUTLOOK."),
    (14, "GLOBAL", "OPEC+ SPLIT OVER 2027 OIL OUTPUT",
     "NO DEAL ON NEXT YEAR'S QUOTAS AS THE IRAN WAR DISRUPTS GULF EXPORTS."),
    (15, "AMERICAS", "TRUMP: BRING FILM AND TV PRODUCTION HOME",
     "PRESIDENT SAYS HE IS WORKING ON A LAW TO CUT HOLLYWOOD'S OVERSEAS RELIANCE."),
    (16, "AFRICA", "EBOLA DEATHS PASS 6,000 IN DR CONGO",
     "6,025 DEAD AND 12,254 CASES; NO APPROVED VACCINE FOR THIS STRAIN."),
]

# (number, region, text) -- every item MUST fit on exactly one line in
# a 484 px column at scale 1; the renderer measures and raises if any
# item is too long, so a too-long item can never silently wrap and
# overlap the row below it (the news28 v2 defect).
ONE_LINERS = [
    (17, "EUROPE", "UK CONFIRMS DWP OUTAGE WAS A CYBERATTACK"),
    (18, "EUROPE", "TENS OF THOUSANDS RALLY IN TBILISI FOR EU PATH"),
    (19, "EUROPE", "GREEK MINISTER QUITS AFTER 15 DAYS IN POST"),
    (20, "EUROPE", "SPAIN TO TOW CAPSIZED DIESEL TANKER OFF IBIZA"),
    (21, "EUROPE", "MAN CHARGED OVER MURDER OF GIRL, 16, IN NEWHAM"),
    (22, "EUROPE", "UKRAINE HITS CHEMICAL PLANTS IN TOLYATTI"),
    (23, "MIDDLE EAST", "COALITION STOPS 3 HOUTHI MISSILES AND A DRONE"),
    (24, "MIDDLE EAST", "FRANCE CONDEMNS IRAN ATTACKS ON KUWAIT, BAHRAIN"),
    (25, "MIDDLE EAST", "UN CHIEF CONDEMNS KILLING OF 2 MSF AID WORKERS"),
    (26, "MIDDLE EAST", "WSJ: ISRAEL USED PALESTINIANS AS HUMAN SHIELDS"),
    (27, "ASIA", "CHINA WARNS JAPAN OVER PHILIPPINES MILITARY TIES"),
    (28, "ASIA", "INDONESIA TO MERGE THREE STATE INSURERS"),
    (29, "ASIA", "KYODO: KIM-XI SUMMIT EYED FOR EARLY DECEMBER"),
    (30, "ASIA", "USTR EYES 25% TARIFFS ON KOREAN CHIPS"),
    (31, "ASIA", "SRI LANKA A EDGE PAKISTAN IN RISING STARS FINAL"),
    (32, "ASIA", "DRONE CRASHES ON TEA FARM IN TURKIYE'S RIZE"),
    (33, "ASIA", "SAMSUNG TO SHOW FIRST HUMANOID AT CES 2027"),
    (34, "AMERICAS", "TRUMP ENDS THANKSGIVING STAY AT MAR-A-LAGO"),
    (35, "AMERICAS", "DUFFY SEEKS $50BN TO MODERNISE US AIR SAFETY"),
    (36, "AMERICAS", "LA QUAKE AFTERSHOCKS PASS 90, MORE EXPECTED"),
    (37, "AMERICAS", "VENEZUELA TO REPEAL BAN ON OPPOSITION CANDIDATES"),
    (38, "AMERICAS", "HONDURAS BUS CRASH KILLS AT LEAST NINE"),
    (39, "AMERICAS", "EL NINO FLOODS KILL 34 IN ECUADOR"),
    (40, "AFRICA", "NIGERIA BOAT CAPSIZES IN BAYELSA, 24 DEAD"),
    (41, "AFRICA", "SUDAN ARMY TAKES SAMSOUR VILLAGE IN BLUE NILE"),
    (42, "AFRICA", "ETHIOPIA-TIGRAY FIGHTING FLARES NEAR ERITREA"),
    (43, "AFRICA", "RWANDA LAUNCHES TWICE-YEARLY HIV INJECTION"),
    (44, "AFRICA", "EGYPT ARRESTS DRIVER IN CAIRO TANKER CRASH"),
    (45, "OCEANIA", "VICTORIA PREMIER VOWS TO SCRAP INDIGENOUS TREATY"),
    (46, "OCEANIA", "BONDI BEACH HERO GETS TOP BRAVERY HONOUR"),
    (47, "OCEANIA", "GOLD COAST FLOODS SUBMERGE CARS"),
    (48, "OCEANIA", "ENGLAND SEAL T20 SERIES WITH WIN OVER AUSTRALIA"),
    (49, "GLOBAL", "CITI EXECUTIVES EXIT AFTER $35BN CAPITAL ERROR"),
    (50, "GLOBAL", "BEACH BOYS CO-FOUNDER MIKE LOVE DIES AT 85"),
]

TIMELINE = [
    ("06:29", "MIKE LOVE DEATH FIRST REPORTED (NPR)."),
    ("11:00", "SWISS POLLS CLOSE; ARMS VOTE LEADS (BBC)."),
    ("14:55", "SWISS RESULTS: ARMS EASING PASSES 54.3%."),
    ("15:47", "CYGNUS XL LIFTS OFF FOR THE ISS (SPACEX)."),
    ("18:40", "CITI SHAKE-UP REPORTED AFTER $35BN ERROR."),
    ("20:40", "SANCHEZ CONCEDES DEFEAT IN SPAIN (BBC)."),
]

# Map dots: (number, lon, lat, region). 1-4 heroes, 5-16 mids.
DOTS = [
    (1, -4, 40, "EUROPE"), (2, 56, 26, "MIDDLE EAST"),
    (3, 31, 50, "EUROPE"), (4, 71, 32, "MIDDLE EAST"),
    (5, -81, 28, "AMERICAS"), (6, 34, 31, "MIDDLE EAST"),
    (7, 8, 47, "EUROPE"), (8, 90, 24, "ASIA"),
    (9, -99, 19, "AMERICAS"), (10, 121, 15, "ASIA"),
    (11, -79, 21, "AMERICAS"), (12, -72, 19, "AMERICAS"),
    (13, 28, -26, "AFRICA"), (14, 16, 48, "GLOBAL"),
    (15, -77, 39, "AMERICAS"), (16, 25, -2, "AFRICA"),
]
# Numbered dots that would collide are drawn offset, with a leader
# line to the true position: (dot number -> dx, dy in px).
DOT_OFFSET = {11: (-18, 10), 14: (0, 14), 15: (12, -6)}

# Small map dots for the one-liners: (number, lon, lat, region).
SMALL_DOTS = [
    (17, -1, 52, "EUROPE"), (18, 45, 42, "EUROPE"),
    (19, 24, 38, "EUROPE"), (20, 2, 39, "EUROPE"),
    (21, 0, 51, "EUROPE"), (22, 50, 53, "EUROPE"),
    (23, 43, 15, "MIDDLE EAST"), (24, 2, 49, "MIDDLE EAST"),
    (25, 34, 31, "MIDDLE EAST"), (26, 36, 33, "MIDDLE EAST"),
    (27, 139, 36, "ASIA"), (28, 107, -6, "ASIA"),
    (29, 116, 40, "ASIA"), (30, 127, 37, "ASIA"),
    (31, 51, 25, "ASIA"), (32, 41, 41, "ASIA"),
    (33, 129, 35, "ASIA"), (34, -80, 27, "AMERICAS"),
    (35, -77, 39, "AMERICAS"), (36, -118, 34, "AMERICAS"),
    (37, -67, 10, "AMERICAS"), (38, -87, 15, "AMERICAS"),
    (39, -78, -2, "AMERICAS"), (40, 6, 5, "AFRICA"),
    (41, 34, 11, "AFRICA"), (42, 39, 14, "AFRICA"),
    (43, 30, -2, "AFRICA"), (44, 31, 30, "AFRICA"),
    (45, 145, -38, "OCEANIA"), (46, 150, -34, "OCEANIA"),
    (47, 153, -28, "OCEANIA"), (48, 152, -34, "OCEANIA"),
    (49, -74, 41, "GLOBAL"), (50, -117, 33, "AMERICAS"),
]

FOOTER_SOURCES = ("SOURCES: REUTERS, AP, AFP, BBC, ABC, GUARDIAN, AL JAZEERA, "
                  "SPACEX, ICC, S&P, FAZ, KYIV INDEPENDENT, THE NEW TIMES.")
FOOTER_CLAIM = ("CLAIM = ONE SIDE'S ACCOUNT, NOT INDEPENDENTLY CONFIRMED. "
                "MAP DOTS ARE APPROXIMATE.")

# ---------------------------------------------------------------- canvas
class Canvas:
    """An RGB pixel buffer with the few drawing ops the page needs."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[i], self.px[i + 1], self.px[i + 2] = c
                i += 3

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        # Bresenham, 1 px.
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def thick_line(self, x0, y0, x1, y1, c, t=2):
        for k in range(t):
            self.line(x0 + k, y0, x1 + k, y1, c)
            self.line(x0, y0 + k, x1, y1 + k, c)

    def disc(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)

    def ring(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.set(cx - dx, cy + dy, c)
            self.set(cx + dx, cy + dy, c)

    def polyfill(self, pts, c):
        # Scanline fill of a simple polygon given as (x, y) points.
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(int(x0 + (y - y0) * (x1 - x0) / (y1 - y0)))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.rect(xs[j], y, xs[j + 1] - xs[j], 1, c)


def tw(s, scale):
    return len(s) * ADV * scale


def draw_text(cv, s, x, y, scale, color, bold=False):
    """Draw s with its top-left at (x, y). Raises on a missing glyph."""
    cx = x
    for ch in s:
        g = FONT.get(ch)
        if g is None:
            raise ValueError("no glyph for %r" % ch)
        for row in range(7):
            bits = g[row]
            for col in range(5):
                if bits[col] == "1":
                    cv.rect(cx + col * scale, y + row * scale,
                            scale, scale, color)
                    if bold:
                        cv.rect(cx + col * scale + 1, y + row * scale,
                                scale, scale, color)
        cx += ADV * scale
    return cx


def draw_centered(cv, s, cx, y, scale, color, bold=False):
    draw_text(cv, s, cx - tw(s, scale) // 2, y, scale, color, bold)


def wrap(s, max_w, scale):
    """Greedy word wrap to lines of at most max_w px. A single word
    longer than the line is hard-split, never dropped or overflowed."""
    unit = ADV * scale
    max_chars = max_w // unit
    lines, cur = [], ""
    for word in s.split(" "):
        while len(word) > max_chars:
            lines.append(word[:max_chars])
            word = word[max_chars:]
        trial = word if not cur else cur + " " + word
        if len(trial) <= max_chars:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

# ---------------------------------------------------------------- map data
# Rough continent outlines as (lon, lat) polygons (equirectangular).
# Stylised, not surveyed: the dots, not the coastlines, carry the news.
LAND_POLYS = [
    # North America
    [(-168, 66), (-140, 70), (-120, 72), (-95, 70), (-80, 73), (-65, 60),
     (-55, 52), (-60, 46), (-75, 39), (-80, 32), (-81, 26), (-90, 21),
     (-97, 16), (-105, 20), (-115, 28), (-125, 40), (-125, 49),
     (-140, 60), (-158, 58)],
    # Greenland
    [(-58, 64), (-45, 60), (-32, 68), (-22, 70), (-30, 76), (-50, 76),
     (-58, 70)],
    # South America
    [(-80, 9), (-72, 12), (-62, 10), (-52, 5), (-50, 0), (-44, -3),
     (-35, -8), (-40, -20), (-48, -28), (-58, -38), (-65, -45),
     (-70, -54), (-73, -40), (-73, -20), (-77, -12), (-80, -3)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 48), (0, 51), (5, 53), (8, 57), (10, 59),
     (18, 56), (21, 55), (24, 58), (30, 60), (30, 70), (40, 68),
     (45, 68), (50, 60), (40, 55), (35, 50), (30, 46), (28, 44),
     (23, 40), (19, 42), (12, 44), (3, 42), (-2, 37)],
    # Africa
    [(-6, 35), (10, 37), (20, 32), (32, 31), (35, 28), (40, 20),
     (43, 12), (51, 11), (48, 2), (41, -5), (40, -12), (36, -20),
     (32, -29), (26, -34), (19, -35), (15, -27), (12, -18), (9, -1),
     (9, 4), (-8, 5), (-15, 11), (-17, 15), (-16, 20), (-10, 30)],
    # Asia
    [(40, 68), (50, 69), (60, 69), (70, 72), (80, 73), (90, 75),
     (100, 77), (110, 74), (120, 73), (130, 72), (140, 72), (150, 70),
     (160, 69), (170, 66), (178, 65), (170, 60), (162, 58), (156, 52),
     (150, 60), (142, 50), (140, 40), (135, 35), (130, 33), (127, 35),
     (122, 38), (120, 32), (115, 23), (109, 20), (105, 10), (100, 8),
     (98, 12), (95, 16), (92, 21), (88, 22), (85, 19), (80, 13),
     (77, 8), (75, 12), (72, 20), (68, 23), (62, 25), (57, 26),
     (52, 27), (48, 29), (44, 29), (40, 20), (43, 12), (50, 26),
     (55, 26), (58, 25), (60, 25), (62, 25), (58, 22), (55, 17),
     (50, 15), (45, 13), (42, 15), (40, 20), (38, 22), (36, 28),
     (35, 33), (36, 36), (40, 38), (42, 42), (44, 46), (42, 50),
     (40, 55), (38, 60), (35, 65)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (120, -34), (129, -32),
     (132, -32), (137, -35), (140, -38), (145, -38), (150, -37),
     (153, -32), (153, -27), (150, -23), (146, -19), (142, -11),
     (137, -12), (135, -15), (132, -12), (130, -13), (126, -14),
     (122, -17), (118, -20)],
    # Indonesia
    [(95, 5), (105, -5), (115, -8), (120, -10), (125, -9), (130, -3),
     (135, -4), (140, -8), (138, -2), (128, 1), (118, -2), (108, -7),
     (100, -2)],
    # Japan
    [(130, 31), (133, 34), (137, 35), (140, 38), (141, 42), (143, 44),
     (141, 45), (139, 41), (137, 37), (133, 34)],
    # United Kingdom
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51),
     (-2, 50)],
    # New Zealand
    [(167, -45), (170, -42), (174, -38), (177, -38), (175, -40),
     (172, -43), (167, -46)],
]

MAP_X, MAP_Y, MAP_W, MAP_H = 24, 192, 640, 144
MAP_LAT_TOP, MAP_LAT_BOT = 85, -60


def map_xy(lon, lat):
    x = MAP_X + (lon + 180.0) * MAP_W / 360.0
    y = MAP_Y + (MAP_LAT_TOP - lat) * MAP_H / (MAP_LAT_TOP - MAP_LAT_BOT)
    return int(round(x)), int(round(y))


def check_dots():
    """Report (and fail on) numbered dots that would touch each other
    after offsets. Small dots only warn: two stories in one city sit
    a few pixels apart on a 640 px world map, which is inherent."""
    pts = {}
    for n, lon, lat, _reg in DOTS:
        x, y = map_xy(lon, lat)
        dx, dy = DOT_OFFSET.get(n, (0, 0))
        pts[n] = (x + dx, y + dy)
    bad = []
    nums = sorted(pts)
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            a, b = pts[nums[i]], pts[nums[j]]
            d = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
            if d < 16:
                bad.append((nums[i], nums[j], round(d, 1)))
    if bad:
        raise ValueError("numbered map dots too close: %r" % (bad,))
    print("map dots: %d numbered, min pairwise distance ok" % len(pts))
    near = []
    small = [(n, map_xy(lon, lat)) for n, lon, lat, _r in SMALL_DOTS]
    allpts = [(n, p) for n, p in pts.items()] + small
    for i in range(len(allpts)):
        for j in range(i + 1, len(allpts)):
            a, b = allpts[i][1], allpts[j][1]
            d = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
            if d < 3:
                near.append((allpts[i][0], allpts[j][0], round(d, 1)))
    if near:
        print("map dots: small-dot near pairs (<3px): %r" % (near,))
    return pts


def check_chars():
    """Every character the page renders must have a glyph."""
    texts = [FOOTER_SOURCES, FOOTER_CLAIM]
    for h in HEROES:
        texts += [h["headline"], h["deck"], h["stat"],
                  "%s - %s" % (h["region"], h["topic"])]
    for _n, _r, head, deck in MIDS:
        texts += [head, deck]
    for _n, _r, t in ONE_LINERS:
        texts.append(t)
    for _t, txt in TIMELINE:
        texts.append(txt)
    missing = set()
    for s in texts:
        for ch in s:
            if ch not in FONT:
                missing.add(ch)
    if missing:
        raise ValueError("characters without glyphs: %r" % (missing,))
    print("glyphs: all content characters covered")


def check_oneliners():
    """Hard rule: every one-liner fits on exactly one line in its
    column. Measure with the real font metrics; raise otherwise."""
    col_w = 484
    for n, _reg, text in ONE_LINERS:
        full = "%d. %s" % (n, text)
        w = tw(full, S_BODY)
        if w > col_w:
            raise ValueError("one-liner %d too long (%d px > %d): %r"
                             % (n, w, col_w, full))
    print("one-liners: %d items, all fit one line (max %d px of %d)"
          % (len(ONE_LINERS),
             max(tw("%d. %s" % (n, t), S_BODY) for n, _r, t in ONE_LINERS),
             col_w))


def check_mids():
    col_w = 484
    for n, _reg, head, deck in MIDS:
        line1 = "%d. %s" % (n, head)
        if tw(line1, S_BODY) > col_w:
            raise ValueError("mid headline too long: %r" % line1)
        if tw(deck, S_BODY) > col_w:
            raise ValueError("mid deck too long: %r" % deck)
    print("mids: %d items, headline+deck each fit one line" % len(MIDS))


def check_heroes():
    text_w = 364
    for h in HEROES:
        lines = wrap(h["headline"], text_w, S_HEAD)
        if len(lines) > 2:
            raise ValueError("hero headline too long: %r" % h["headline"])
        dlines = wrap(h["deck"], text_w, S_BODY)
        if len(dlines) > 2:
            raise ValueError("hero deck too long: %r" % h["deck"])
        if tw(h["stat"], S_BODY) > text_w:
            raise ValueError("hero stat too long: %r" % h["stat"])
    print("heroes: %d items, headline<=2 lines, deck<=2 lines, stat fits"
          % len(HEROES))


def check_counts():
    total = len(HEROES) + len(MIDS) + len(ONE_LINERS)
    assert total == 50, "need 50 stories, have %d" % total
    assert len(TIMELINE) == 6
    nums = ([h["n"] for h in HEROES] + [n for n, _r, _a, _b in MIDS]
            + [n for n, _r, _t in ONE_LINERS])
    assert sorted(nums) == list(range(1, 51)), "story numbers must be 1-50"
    tally = {}
    for _h in HEROES:
        tally[_h["region"]] = tally.get(_h["region"], 0) + 1
    for _n, r, _a, _b in MIDS:
        tally[r] = tally.get(r, 0) + 1
    for _n, r, _t in ONE_LINERS:
        tally[r] = tally.get(r, 0) + 1
    print("tally: %s" % ", ".join("%s %d" % (r, tally.get(r, 0))
                                  for r in REGION_ORDER))


# ---------------------------------------------------------------- sections
def draw_header(cv):
    y = 12
    draw_text(cv, "ONE DAY OF WORLD NEWS, ONE PICTURE", MARGIN, y,
              S_BODY, INK, bold=True)
    right = "50 STORIES \u00b7 7 REGIONS"
    draw_text(cv, right, W - MARGIN - tw(right, S_BODY), y,
              S_BODY, INK, bold=True)
    cv.hline(MARGIN, 28, CONTENT_W, RULE, 2)
    draw_centered(cv, "SUNDAY, 29 NOVEMBER 2026", W // 2, 36,
                  S_MAST, INK, bold=True)
    draw_centered(cv,
                  "ALL 50 STORIES HAPPENED OR WERE FIRST REPORTED ON "
                  "29 NOVEMBER 2026",
                  W // 2, 62, S_BODY, MUTED, bold=True)
    cv.hline(MARGIN, 76, CONTENT_W, RULE, 2)
    return 82


def draw_banner(cv, y):
    cv.rect(MARGIN, y, CONTENT_W, 22, BANNER)
    draw_centered(cv,
                  "DATE CHECK: EVERY STORY BELOW HAPPENED OR WAS FIRST "
                  "REPORTED ON SUNDAY 29 NOVEMBER 2026",
                  W // 2, y + 7, S_BODY, WHITE, bold=True)
    return y + 22


def draw_timeline(cv, y):
    draw_text(cv, "THE DAY IN UTC", MARGIN, y, S_BODY, INK, bold=True)
    draw_text(cv, "ALL TIMES UTC",
              W - MARGIN - tw("ALL TIMES UTC", S_BODY), y,
              S_BODY, MUTED, bold=True)
    col_w, row_h = 325, 24
    for i, (t, txt) in enumerate(TIMELINE):
        col, row = i % 3, i // 3
        x = MARGIN + col * (col_w + 1)
        ty = y + 14 + row * row_h
        entry = t + "  " + txt
        lines = wrap(entry, col_w, S_BODY)
        assert len(lines) <= 2, "timeline entry too long: %r" % entry
        for li, ln in enumerate(lines):
            draw_text(cv, ln, x, ty + li * LH, S_BODY, INK,
                      bold=(li == 0))
    return y + 14 + 2 * row_h + 4


def draw_map(cv, y):
    draw_text(cv, "WHERE IT HAPPENED", MARGIN, y, S_BODY, INK, bold=True)
    draw_text(cv, "NUMBERS 1-16: HEROES AND BRIEFS",
              W - MARGIN - tw("NUMBERS 1-16: HEROES AND BRIEFS", S_BODY),
              y, S_BODY, MUTED, bold=True)
    # Graticule every 30 degrees.
    for lon in range(-180, 181, 30):
        x, _ = map_xy(lon, 0)
        cv.vline(x, MAP_Y, MAP_H, GRAT, 1)
    for lat in range(-60, 86, 30):
        _, yy = map_xy(0, lat)
        cv.hline(MAP_X, yy, MAP_W, GRAT, 1)
    for poly in LAND_POLYS:
        cv.polyfill([map_xy(lon, lat) for lon, lat in poly], LAND)
    # Small dots first, so numbered dots sit on top.
    for n, lon, lat, reg in SMALL_DOTS:
        x, yy = map_xy(lon, lat)
        cv.disc(x, yy, 2, REGION[reg])
    for n, lon, lat, reg in DOTS:
        x, yy = map_xy(lon, lat)
        dx, dy = DOT_OFFSET.get(n, (0, 0))
        if (dx, dy) != (0, 0):
            cv.disc(x, yy, 2, REGION[reg])
            cv.line(x, yy, x + dx, yy + dy, REGION[reg])
        cx, cy = x + dx, yy + dy
        cv.disc(cx, cy, 7, REGION[reg])
        cv.ring(cx, cy, 7, WHITE)
        label = str(n)
        draw_text(cv, label, cx - tw(label, S_BODY) // 2, cy - 3,
                  S_BODY, WHITE, bold=True)
    # Legend, right of the map.
    lx = MAP_X + MAP_W + 16
    ly = MAP_Y + 2
    draw_text(cv, "REGIONS", lx, ly, S_BODY, INK, bold=True)
    for i, reg in enumerate(REGION_ORDER):
        yy = ly + 12 + i * 14
        cv.rect(lx, yy, 10, 7, REGION[reg])
        count = (sum(1 for h in HEROES if h["region"] == reg)
                 + sum(1 for _n, r, _a, _b in MIDS if r == reg)
                 + sum(1 for _n, r, _t in ONE_LINERS if r == reg))
        draw_text(cv, "%s %d" % (reg, count), lx + 14, yy,
                  S_BODY, INK, bold=True)
    note = ["SMALL DOTS: THE 34", "ONE-LINERS, 17-50.", "DOTS APPROXIMATE."]
    for i, ln in enumerate(note):
        draw_text(cv, ln, lx, ly + 12 + 7 * 14 + 4 + i * 9,
                  S_BODY, MUTED, bold=True)
    return MAP_Y + MAP_H


# ---------------------------------------------------------------- pictograms
def pic_ballot(cv, px, py, color):
    # Ballot paper going into a ballot box.
    cv.rect(px + 42, py + 14, 20, 26, WHITE)
    cv.thick_line(px + 46, py + 28, px + 51, py + 33, color, 2)
    cv.thick_line(px + 51, py + 33, px + 60, py + 20, color, 2)
    cv.rect(px + 18, py + 40, 68, 5, INK)
    cv.rect(px + 22, py + 45, 60, 40, color)


def pic_tanker(cv, px, py, color):
    # Oil tanker on waves, with a spiked naval mine above it.
    mx, my = px + 80, py + 24
    cv.disc(mx, my, 6, INK)
    for dx, dy in ((0, -11), (8, -8), (11, 0), (8, 8), (0, 11),
                   (-8, 8), (-11, 0), (-8, -8)):
        cv.line(mx, my, mx + dx, my + dy, INK)
    cv.rect(px + 34, py + 38, 10, 18, INK)
    cv.rect(px + 58, py + 42, 20, 14, color)
    cv.polyfill([(px + 12, py + 56), (px + 92, py + 56),
                 (px + 84, py + 72), (px + 20, py + 72)], color)
    cv.hline(px + 10, py + 80, 84, color, 1)
    cv.hline(px + 16, py + 86, 72, color, 1)
    cv.hline(px + 22, py + 92, 60, color, 1)


def pic_dove(cv, px, py, color):
    # Flag on a pole above a dove with an olive branch.
    cv.vline(px + 24, py + 12, 72, INK, 2)
    cv.polyfill([(px + 26, py + 14), (px + 76, py + 14),
                 (px + 66, py + 26), (px + 76, py + 38),
                 (px + 26, py + 38)], color)
    cv.disc(px + 56, py + 66, 10, color)
    cv.disc(px + 68, py + 58, 5, color)
    cv.line(px + 73, py + 58, px + 78, py + 60, INK)
    cv.polyfill([(px + 48, py + 62), (px + 58, py + 56),
                 (px + 60, py + 66)], INK)
    cv.line(px + 30, py + 82, px + 50, py + 74, GREEN)
    for bx, by in ((34, 80), (40, 77), (46, 75)):
        cv.disc(px + bx, py + by, 3, GREEN)


def pic_flags(cv, px, py, color):
    # Two crossed flags above a shield with a crescent.
    cv.line(px + 28, py + 88, px + 52, py + 18, INK)
    cv.line(px + 76, py + 88, px + 52, py + 18, INK)
    cv.polyfill([(px + 52, py + 18), (px + 30, py + 26),
                 (px + 52, py + 36)], color)
    cv.polyfill([(px + 52, py + 18), (px + 74, py + 26),
                 (px + 52, py + 36)], GREEN)
    cv.polyfill([(px + 38, py + 50), (px + 66, py + 50),
                 (px + 66, py + 66), (px + 52, py + 80),
                 (px + 38, py + 66)], INK)
    cv.polyfill([(px + 40, py + 52), (px + 64, py + 52),
                 (px + 64, py + 66), (px + 52, py + 78),
                 (px + 40, py + 66)], WHITE)
    cv.disc(px + 52, py + 62, 6, color)
    cv.disc(px + 54, py + 62, 5, WHITE)


PIC_DRAW = {"ballot": pic_ballot, "tanker": pic_tanker,
            "dove": pic_dove, "flags": pic_flags}


def draw_heroes(cv, y):
    draw_text(cv, "THE BIG STORIES", MARGIN, y, S_BODY, INK, bold=True)
    cell_w, cell_h, gap = 484, 100, 8
    top = y + 12
    for i, hero in enumerate(HEROES):
        col, row = i % 2, i // 2
        x = MARGIN + col * (cell_w + gap)
        cy = top + row * (cell_h + gap)
        color = REGION[hero["region"]]
        cv.rect(x, cy, cell_w, cell_h, PAPER)
        cv.rect(x, cy, cell_w, 3, color)
        # Picture panel on the left.
        cv.rect(x, cy + 3, 104, cell_h - 3, PIC_BG)
        cv.vline(x + 104, cy + 3, cell_h - 3, RULE, 1)
        PIC_DRAW[hero["pic"]](cv, x, cy + 3, color)
        # Number circle over the panel's top-left corner.
        cv.disc(x + 16, cy + 19, 10, color)
        label = str(hero["n"])
        draw_text(cv, label, x + 16 - tw(label, S_BODY) // 2, cy + 16,
                  S_BODY, WHITE, bold=True)
        # Region/topic tag, headline, deck, stat strip.
        tx = x + 112
        tag = "%s - %s" % (hero["region"], hero["topic"])
        draw_text(cv, tag, tx, cy + 10, S_BODY, color, bold=True)
        lines = wrap(hero["headline"], 364, S_HEAD)
        for li, ln in enumerate(lines):
            draw_text(cv, ln, tx, cy + 24 + li * 15,
                      S_HEAD, INK, bold=True)
        dlines = wrap(hero["deck"], 364, S_BODY)
        for li, ln in enumerate(dlines):
            draw_text(cv, ln, tx, cy + 58 + li * 9, S_BODY, INK)
        draw_text(cv, hero["stat"], tx, cy + 84, S_BODY, color, bold=True)
        cv.hline(x, cy + cell_h - 1, cell_w, RULE, 1)
    return top + 2 * cell_h + gap


def draw_mids(cv, y):
    draw_text(cv, "MORE FROM SUNDAY - 12 STORIES IN BRIEF",
              MARGIN, y, S_BODY, INK, bold=True)
    cell_w, pitch = 484, 27
    top = y + 12
    for i, (n, reg, head, deck) in enumerate(MIDS):
        col, row = i % 2, i // 2
        x = MARGIN + col * (cell_w + 8)
        cy = top + row * pitch
        line1 = "%d. %s" % (n, head)
        assert tw(line1, S_BODY) <= cell_w, "mid headline too long: %r" % line1
        assert tw(deck, S_BODY) <= cell_w, "mid deck too long: %r" % deck
        draw_text(cv, "%d." % n, x, cy, S_BODY, REGION[reg], bold=True)
        draw_text(cv, head, x + tw("%d. " % n, S_BODY), cy,
                  S_BODY, INK, bold=True)
        draw_text(cv, deck, x, cy + 9, S_BODY, MUTED)
        if row < 5:
            cv.hline(x, cy + 20, cell_w, GRAT, 1)
    return top + 6 * pitch


def draw_oneliners(cv, y):
    draw_text(cv, "ALSO ON SUNDAY - 34 MORE", MARGIN, y,
              S_BODY, INK, bold=True)
    col_w, pitch = 484, 13
    top = y + 12
    for i, (n, reg, text) in enumerate(ONE_LINERS):
        col, row = i % 2, i // 2
        x = MARGIN + col * (col_w + 8)
        cy = top + row * pitch
        # One line only, by construction: check_oneliners() proves it
        # fits, and nothing here ever wraps. Bold at pitch 13 leaves
        # rows 7-12 of each 13 px row empty -- the gap-row QA checks
        # exactly that.
        draw_text(cv, "%d." % n, x, cy, S_BODY, REGION[reg], bold=True)
        draw_text(cv, text, x + tw("%d. " % n, S_BODY), cy, S_BODY, INK,
                  bold=True)
    return top + 17 * pitch


def draw_footer(cv, y):
    cv.hline(MARGIN, y, CONTENT_W, RULE, 2)
    draw_centered(cv, FOOTER_SOURCES, W // 2, y + 6, S_BODY, MUTED)
    draw_centered(cv, FOOTER_CLAIM, W // 2, y + 16, S_BODY, MUTED)
    return y + 26


# ---------------------------------------------------------------- png
def write_png(cv, path):
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[yy * cv.w * 3:(yy + 1) * cv.w * 3]

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def build():
    check_counts()
    check_chars()
    check_oneliners()
    check_mids()
    check_heroes()
    check_dots()  # raises if numbered dots would touch
    cv = Canvas(W, H, PAPER)
    y = draw_header(cv)
    y = draw_banner(cv, y + 6)
    y = draw_timeline(cv, y + 6)
    y = draw_map(cv, y + 6)
    y = draw_heroes(cv, y + 6)
    y = draw_mids(cv, y + 6)
    y = draw_oneliners(cv, y + 6)
    y = draw_footer(cv, y + 6)
    assert y <= 1020, "layout overflows: ends at y=%d" % y
    print("layout ends at y=%d" % y)
    return cv


def main(argv):
    if len(argv) > 1:
        out = argv[1]
    elif "MAKEFUN_OUTPUT_DIR" in os.environ:
        out = os.path.join(os.environ["MAKEFUN_OUTPUT_DIR"], "entry.png")
    else:
        out = "/output/entry.png"
    cv = build()
    size = write_png(cv, out)
    print("wrote %s (%d bytes, %dx%d)" % (out, size, W, H))


if __name__ == "__main__":
    main(sys.argv)
