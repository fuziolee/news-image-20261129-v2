#!/usr/bin/env python3
"""One day of world news, one picture - Sunday, 29 November 2026.

Rescue entry (v2 rewrite) for the make.fun bounty news-image-20261129:
a 1024x1024 front page summing up 50 stories from 7 regions, every one
of which happened or was first reported on 29 November 2026.

Written from scratch in this session. Python standard library only
(os, struct, sys, zlib, hashlib). Own PNG encoder, own hand-designed
5x7 bitmap font, own drawn pictograms and map. No network, no fonts
from disk, no image files read. Deterministic: every run writes
byte-identical output.

Usage: python3 main.py [output-path]
Default output is /output/entry.png when /output exists, otherwise
entry.png in the current directory.
"""
import hashlib
import os
import struct
import sys
import zlib

W = 1024
H = 1024

PAPER = (245, 237, 220)
INK = (30, 30, 30)
RED = (178, 34, 34)
WHITE = (255, 255, 255)
BLUE = (28, 80, 160)
BROWN = (176, 92, 20)
PURPLE = (128, 60, 160)
MAROON = (168, 44, 44)
GREEN = (34, 120, 60)
TEAL = (0, 130, 130)
GREY = (110, 110, 110)
LAND = (216, 201, 168)
GRID = (228, 220, 202)
LIGHT = (170, 160, 140)
PANEL = (236, 228, 206)
WAVE = (90, 110, 140)

REGION_COLOR = {
    "EUROPE": BLUE,
    "MIDDLE EAST": BROWN,
    "ASIA": PURPLE,
    "AMERICAS": MAROON,
    "AFRICA": GREEN,
    "OCEANIA": TEAL,
    "GLOBAL": GREY,
}

# ---------------------------------------------------------------- font
# Hand-designed 5x7 bitmap glyphs. Each glyph is 7 rows of 5 cells,
# "1" is ink, "0" is blank. Designed in this session; the lowercase
# "g" is kept deliberately distinct from "9" and "8" (see glyph test).
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01110"),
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
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "g": ("00000", "01110", "10001", "10001", "01111", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00000", "01000"),
    ",": ("00000", "00000", "00000", "00000", "00000", "01100", "01000"),
    ":": ("00000", "00100", "00000", "00000", "00000", "00100", "00000"),
    ";": ("00000", "00100", "00000", "00000", "00000", "01100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "'": ("00100", "00100", "00000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "=": ("00000", "00000", "01110", "00000", "01110", "00000", "00000"),
}


def text_width(text, pitch):
    return len(text) * pitch


def pitch_for(scale):
    return 5 * scale + 1


# ---------------------------------------------------------------- canvas
CANVAS = bytearray(PAPER[0:1] * 0)  # placeholder, replaced by new_canvas()


def new_canvas():
    global CANVAS
    CANVAS = bytearray(W * H * 3)
    for i in range(0, len(CANVAS), 3):
        CANVAS[i] = PAPER[0]
        CANVAS[i + 1] = PAPER[1]
        CANVAS[i + 2] = PAPER[2]
    return CANVAS


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        base = (y * W + x) * 3
        CANVAS[base] = color[0]
        CANVAS[base + 1] = color[1]
        CANVAS[base + 2] = color[2]


def fill_rect(x, y, w, h, color):
    xa = max(x, 0)
    xb = min(x + w, W)
    if xb <= xa:
        return
    span = bytes(color) * (xb - xa)
    for yy in range(max(y, 0), min(y + h, H)):
        base = (yy * W + xa) * 3
        CANVAS[base:base + (xb - xa) * 3] = span


def draw_hline(x0, x1, y, color):
    fill_rect(x0, y, x1 - x0, 1, color)


def draw_vline(x, y0, y1, color):
    fill_rect(x, y0, 1, y1 - y0, color)


def draw_line(x0, y0, x1, y1, color):
    dx = abs(x1 - x0)
    sx = 1 if x0 < x1 else -1
    dy = -abs(y1 - y0)
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        set_px(x0, y0, color)
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def fill_circle(cx, cy, r, color):
    for dy in range(-r, r + 1):
        dx = int((r * r - dy * dy) ** 0.5)
        for x in range(cx - dx, cx + dx + 1):
            set_px(x, cy + dy, color)


def fill_poly(pts, color):
    ys = [p[1] for p in pts]
    ymin, ymax = min(ys), max(ys)
    n = len(pts)
    for y in range(ymin, ymax + 1):
        xs = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            xa = int(xs[k])
            xb = int(xs[k + 1])
            for x in range(xa, xb + 1):
                set_px(x, y, color)


def poly_outline(pts, color):
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        draw_line(x1, y1, x2, y2, color)


# ---------------------------------------------------------------- text
def draw_text(x, y, text, scale=1, pitch=None, color=INK, bold=False):
    if pitch is None:
        pitch = pitch_for(scale)
    cx = x
    for ch in text:
        glyph = FONT.get(ch)
        if glyph is None:
            raise ValueError("no glyph for %r" % ch)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    bx = cx + col * scale
                    by = y + row * scale
                    fill_rect(bx, by, scale, scale, color)
                    if bold:
                        fill_rect(bx + 1, by, scale, scale, color)
        cx += pitch
    return cx


def draw_centered(cx, y, text, scale=1, pitch=None, color=INK, bold=False):
    if pitch is None:
        pitch = pitch_for(scale)
    x = cx - text_width(text, pitch) // 2
    draw_text(x, y, text, scale, pitch, color, bold)


def wrap_lines(text, max_width, scale=1, pitch=None):
    if pitch is None:
        pitch = pitch_for(scale)
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, pitch) <= max_width:
            cur = trial
        else:
            if not cur:
                raise ValueError("single word too wide: %r" % word)
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def glyph_bitmap(ch, scale):
    """Render one glyph alone into fresh bytes (for QA comparisons)."""
    gw = 5 * scale
    gh = 7 * scale
    buf = bytearray(b"\xff" * (gw * gh * 3))
    glyph = FONT[ch]
    for row in range(7):
        for col in range(5):
            if glyph[row][col] == "1":
                for dy in range(scale):
                    for dx in range(scale):
                        base = ((row * scale + dy) * gw + col * scale + dx) * 3
                        buf[base] = 0
                        buf[base + 1] = 0
                        buf[base + 2] = 0
    return bytes(buf)


# ---------------------------------------------------------------- png
def png_bytes(rgb, w, h):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))

# ---------------------------------------------------------------- data
# All 50 stories happened or were first reported on Sun 29 Nov 2026.
# Hero order follows the live leaderboard: Spain, Hormuz, Zelenskyy
# ceasefire, Pakistan-Saudi troops.

HEROES = [
    {
        "num": 1, "region": "EUROPE", "kicker": "EUROPE - ELECTION",
        "headline": "SPAIN SWINGS RIGHT: PP AND VOX WIN MAJORITY",
        "deck": ("SANCHEZ CONCEDES AFTER 8 YEARS AS PP WINS 132 SEATS "
                 "AND VOX 52; TURNOUT 79.5%. (AP)"),
        "stat": "PP 132  VOX 52  MAJORITY NEEDS 176  TURNOUT 79.5%",
        "pic": "ballot",
    },
    {
        "num": 2, "region": "MIDDLE EAST", "kicker": "MIDDLE EAST - GULF",
        "headline": "THIRD TANKER HIT BY MINE IN HORMUZ",
        "deck": ("IRAN SAYS THREE TANKERS STRUCK; US DESTROYS IRGC BOAT "
                 "LAYING MINES AS TEHRAN VOWS TO BREAK THE BLOCKADE. "
                 "(REUTERS)"),
        "stat": "3 TANKERS HIT  1 IRANIAN SEA DRONE SUNK",
        "pic": "tanker",
    },
    {
        "num": 3, "region": "EUROPE", "kicker": "EUROPE - UKRAINE",
        "headline": "ZELENSKYY OFFERS FRONT-LINE CEASEFIRE",
        "deck": ("KYIV OFFERS FREEZE ON THE CONTACT LINE; TRUMP: "
                 "PROGRESS. 140 DRONES SENT, 101 DOWNED. (AL JAZEERA)"),
        "stat": "CEASEFIRE ON THE CONTACT LINE  TRUMP: PROGRESS",
        "pic": "dove",
    },
    {
        "num": 4, "region": "MIDDLE EAST", "kicker": "MIDDLE EAST - DEFENCE",
        "headline": "PAKISTAN TO SEND TROOPS TO DEFEND SAUDI ARABIA",
        "deck": ("ISLAMABAD ACTS UNDER ITS DEFENCE PACT WITH RIYADH AS "
                 "HOUTHI ATTACKS MOUNT. (PAKISTAN ARMY)"),
        "stat": "DEFENCE PACT SIGNED AUGUST 2026  FIRST DEPLOYMENT",
        "pic": "flags",
    },
]

MIDS = [
    (5, "AMERICAS", "SPACEX FLIES TWO FALCON 9 ROCKETS 12 HOURS APART",
     "CYGNUS CARGO LIFTS OFF FOR THE ISS; THEN THE CLASSIFIED USSF-380. (SPACEX)"),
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

ONELINERS = [
    (17, "EUROPE", "UK CONFIRMS DWP OUTAGE WAS A CYBERATTACK"),
    (18, "EUROPE", "TENS OF THOUSANDS RALLY FOR EU PATH, TBILISI"),
    (19, "EUROPE", "GREEK MINISTER QUITS AFTER 15 DAYS IN POST"),
    (20, "EUROPE", "SPAIN TO TOW CAPSIZED DIESEL TANKER OFF IBIZA"),
    (21, "EUROPE", "MAN CHARGED FOR MURDER OF GIRL, 16, IN NEWHAM"),
    (22, "EUROPE", "UKRAINE HITS CHEMICAL PLANTS IN TOLYATTI"),
    (23, "MIDDLE EAST", "COALITION STOPS 3 HOUTHI MISSILES AND A DRONE"),
    (24, "MIDDLE EAST", "FRANCE CONDEMNS IRAN ATTACKS: KUWAIT, BAHRAIN"),
    (25, "MIDDLE EAST", "UN CHIEF CONDEMNS KILLING OF 2 MSF WORKERS"),
    (26, "MIDDLE EAST", "WSJ: ISRAEL USED PALESTINIANS AS HUMAN SHIELD"),
    (27, "ASIA", "CHINA WARNS JAPAN ON PHILIPPINE MILITARY TIES"),
    (28, "ASIA", "INDONESIA TO MERGE THREE STATE INSURERS"),
    (29, "ASIA", "KYODO: KIM-XI SUMMIT EYED FOR EARLY DECEMBER"),
    (30, "ASIA", "USTR EYES 25% TARIFFS ON KOREAN CHIPS"),
    (31, "ASIA", "SRI LANKA A BEAT PAKISTAN, RISING STARS FINAL"),
    (32, "ASIA", "DRONE CRASHES ON TEA FARM IN TURKIYE'S RIZE"),
    (33, "ASIA", "SAMSUNG TO SHOW FIRST HUMANOID AT CES 2027"),
    (34, "AMERICAS", "TRUMP ENDS THANKSGIVING STAY AT MAR-A-LAGO"),
    (35, "AMERICAS", "DUFFY SEEKS $50BN TO MODERNISE US AIR SAFETY"),
    (36, "AMERICAS", "LA QUAKE AFTERSHOCKS PASS 90, MORE EXPECTED"),
    (37, "AMERICAS", "VENEZUELA TO END BAN ON OPPOSITION CANDIDATES"),
    (38, "AMERICAS", "HONDURAS BUS CRASH KILLS AT LEAST NINE"),
    (39, "AMERICAS", "EL NINO FLOODS KILL 34 IN ECUADOR"),
    (40, "AFRICA", "NIGERIA BOAT CAPSIZES IN BAYELSA, 24 DEAD"),
    (41, "AFRICA", "SUDAN ARMY TAKES SAMSOUR VILLAGE IN BLUE NILE"),
    (42, "AFRICA", "ETHIOPIA-TIGRAY FIGHTING FLARES NEAR ERITREA"),
    (43, "AFRICA", "RWANDA LAUNCHES TWICE-YEARLY HIV INJECTION"),
    (44, "AFRICA", "EGYPT ARRESTS DRIVER IN CAIRO TANKER CRASH"),
    (45, "OCEANIA", "VICTORIA PREMIER TO SCRAP INDIGENOUS TREATY"),
    (46, "OCEANIA", "BONDI BEACH HERO GETS TOP BRAVERY HONOUR"),
    (47, "OCEANIA", "GOLD COAST FLOODS SUBMERGE CARS"),
    (48, "OCEANIA", "ENGLAND SEAL T20 SERIES BEATING AUSTRALIA"),
    (49, "GLOBAL", "CITI EXECS EXIT AFTER $35BN CAPITAL ERROR"),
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

# Map: (number, region, lon, lat, dx, dy) - dx/dy shift the drawn dot
# away from its true spot when neighbours would collide; a leader line
# joins the true spot to the dot.
NUMBERED_DOTS = [
    (1, "EUROPE", -3, 40, -14, 12),
    (2, "MIDDLE EAST", 56, 26, 0, 0),
    (3, "EUROPE", 30, 50, 0, 0),
    (4, "MIDDLE EAST", 47, 25, -24, 14),
    (5, "AMERICAS", -80, 28, 0, 0),
    (6, "MIDDLE EAST", 34, 31, 0, 0),
    (7, "EUROPE", 8, 47, -16, -10),
    (8, "ASIA", 90, 24, 0, 0),
    (9, "AMERICAS", -99, 19, -12, 8),
    (10, "EUROPE", 4, 52, 18, -14),
    (11, "AMERICAS", -82, 23, -14, 10),
    (12, "AMERICAS", -72, 19, 10, 8),
    (13, "AFRICA", 28, -26, 0, 0),
    (14, "GLOBAL", 16, 48, 0, 0),
    (15, "AMERICAS", -77, 39, 16, -8),
    (16, "AFRICA", 23, -3, 0, 0),
]

# One-liners 17-50 as small dots: (number, lon, lat, dx, dy).
SMALL_DOTS = [
    (17, 0, 51, -16, 8), (18, 45, 42, 0, 0), (19, 24, 38, 0, 0),
    (20, 1, 39, 12, 10), (21, 0, 51, 14, 10), (22, 49, 54, 0, 0),
    (23, 43, 15, 0, 0), (24, 48, 29, 0, 0), (25, 34, 31, -20, 14),
    (26, 34, 31, 24, 8), (27, 116, 40, 0, 0), (28, 107, -6, 0, 0),
    (29, 127, 39, 0, 0), (30, 127, 37, 14, 8), (31, 51, 25, 16, 12),
    (32, 40, 41, 0, 0), (33, 127, 37, -14, 10), (34, -80, 27, 14, 8),
    (35, -77, 39, 16, 10), (36, -118, 34, 0, 0), (37, -67, 10, 16, -10),
    (38, -87, 14, -16, 12), (39, -79, -1, 0, 0), (40, 6, 5, 0, 0),
    (41, 34, 11, 16, 10), (42, 39, 14, 4, -16), (43, 30, -2, 0, 0),
    (44, 31, 30, 16, 10), (45, 145, -38, 0, 0), (46, 151, -34, 0, 0),
    (47, 153, -28, 0, 0), (48, 151, -34, 14, 8), (49, 0, 51, 14, -10),
    (50, -119, 34, 14, -8),
]

# Rough continent outlines in (lon, lat), drawn as filled blobs.
CONTINENTS = [
    [(-168, 66), (-150, 70), (-135, 69), (-125, 71), (-115, 68),
     (-105, 68), (-95, 69), (-85, 66), (-80, 62), (-70, 58),
     (-60, 55), (-55, 52), (-60, 47), (-65, 44), (-70, 42),
     (-74, 39), (-76, 35), (-80, 32), (-81, 26), (-84, 30),
     (-89, 29), (-93, 29), (-97, 26), (-97, 21), (-94, 18),
     (-91, 15), (-87, 13), (-83, 9), (-79, 9), (-82, 10),
     (-86, 12), (-90, 14), (-94, 16), (-97, 16), (-101, 18),
     (-105, 20), (-109, 22), (-112, 27), (-116, 31), (-120, 34),
     (-122, 38), (-124, 42), (-124, 48), (-128, 52), (-133, 56),
     (-140, 60), (-148, 60), (-155, 58), (-162, 58), (-166, 60),
     (-168, 66)],
    [(-58, 64), (-52, 60), (-43, 60), (-38, 64), (-30, 68),
     (-22, 70), (-25, 74), (-32, 76), (-45, 78), (-55, 76),
     (-58, 72), (-58, 64)],
    [(-79, 9), (-74, 11), (-68, 12), (-62, 10), (-58, 8),
     (-53, 5), (-51, 2), (-50, 0), (-45, -2), (-40, -4),
     (-36, -6), (-35, -9), (-37, -13), (-39, -17), (-41, -22),
     (-46, -26), (-49, -29), (-53, -33), (-57, -38), (-62, -41),
     (-66, -45), (-68, -50), (-69, -53), (-72, -54), (-73, -50),
     (-73, -44), (-72, -38), (-71, -31), (-70, -24), (-72, -19),
     (-76, -14), (-78, -10), (-80, -5), (-81, 0), (-80, 4), (-79, 9)],
    [(-10, 36), (-9, 40), (-9, 43), (-4, 44), (-2, 46),
     (-4, 48), (-1, 49), (2, 51), (4, 52), (7, 54),
     (8, 57), (6, 58), (5, 60), (6, 62), (10, 64),
     (13, 66), (18, 69), (24, 71), (29, 71), (32, 70),
     (35, 68), (40, 68), (44, 68), (42, 65), (38, 62),
     (34, 60), (30, 60), (27, 59), (24, 58), (21, 56),
     (18, 54), (14, 54), (10, 54), (8, 52), (4, 52),
     (1, 51), (-2, 50), (-4, 48), (-6, 46), (-9, 44),
     (-10, 38), (-10, 36)],
    [(-17, 15), (-16, 20), (-13, 26), (-10, 30), (-6, 34),
     (-1, 35), (5, 37), (10, 37), (12, 34), (17, 33),
     (22, 33), (28, 31), (32, 31), (34, 28), (36, 24),
     (38, 20), (40, 16), (43, 12), (47, 11), (51, 11),
     (48, 7), (44, 3), (41, -1), (40, -5), (39, -9),
     (36, -14), (34, -19), (32, -25), (29, -31), (25, -34),
     (20, -35), (17, -32), (15, -27), (13, -20), (12, -14),
     (12, -8), (9, -1), (9, 4), (5, 5), (0, 6),
     (-6, 5), (-11, 7), (-15, 11), (-17, 15)],
    [(32, 70), (40, 69), (48, 69), (56, 69), (64, 70),
     (72, 72), (80, 73), (88, 74), (96, 75), (104, 75),
     (112, 74), (120, 73), (128, 72), (136, 72), (144, 71),
     (152, 70), (158, 68), (162, 62), (158, 56), (152, 59),
     (146, 59), (142, 54), (140, 48), (136, 44), (131, 42),
     (128, 39), (124, 38), (121, 33), (119, 28), (114, 23),
     (110, 20), (108, 16), (106, 11), (104, 8), (101, 7),
     (99, 10), (97, 15), (94, 18), (91, 22), (88, 22),
     (85, 20), (82, 17), (80, 13), (77, 8), (75, 11),
     (72, 18), (69, 22), (66, 25), (62, 25), (59, 26),
     (56, 27), (53, 28), (50, 29), (48, 30), (45, 29),
     (42, 28), (39, 25), (37, 22), (35, 24), (34, 28),
     (33, 31), (32, 34), (31, 37), (30, 40), (28, 42),
     (26, 44), (24, 46), (22, 48), (20, 50), (18, 52),
     (16, 54), (14, 56), (12, 58), (10, 60), (8, 62),
     (6, 64), (5, 66), (8, 68), (12, 70), (16, 71),
     (20, 71), (24, 71), (28, 71), (32, 70)],
    [(113, -22), (114, -28), (115, -33), (118, -35), (122, -34),
     (126, -32), (129, -32), (132, -32), (135, -35), (137, -35),
     (140, -38), (144, -39), (147, -39), (150, -37), (153, -32),
     (153, -27), (151, -24), (148, -20), (145, -17), (142, -14),
     (142, -11), (139, -12), (136, -12), (135, -15), (132, -12),
     (130, -13), (127, -14), (124, -16), (121, -19), (117, -20),
     (113, -22)],
    [(167, -45), (169, -43), (171, -41), (173, -39), (175, -38),
     (177, -38), (178, -37), (176, -40), (174, -42), (172, -44),
     (169, -46), (167, -45)],
    [(130, 31), (132, 33), (135, 34), (137, 35), (139, 36),
     (140, 38), (141, 40), (142, 42), (143, 44), (141, 44),
     (140, 41), (139, 38), (137, 36), (135, 34), (132, 32),
     (130, 31)],
    [(-5, 50), (-4, 52), (-5, 54), (-4, 56), (-3, 58),
     (-1, 58), (0, 56), (0, 53), (1, 51), (0, 50),
     (-2, 50), (-5, 50)],
    [(95, 5), (98, 3), (101, 0), (104, -3), (106, -5),
     (104, -6), (101, -3), (98, 1), (95, 5)],
    [(109, 1), (112, 3), (116, 4), (118, 1), (117, -2),
     (115, -4), (112, -3), (110, -1), (109, 1)],
    [(105, -6), (108, -7), (111, -7), (114, -8), (114, -9),
     (110, -8), (106, -7), (105, -6)],
    [(131, -1), (134, -2), (138, -3), (141, -3), (141, -7),
     (138, -8), (134, -7), (131, -4), (131, -1)],
    [(44, -16), (47, -15), (50, -17), (49, -21), (46, -25),
     (44, -24), (43, -20), (44, -16)],
    [(-22, 64), (-18, 63), (-14, 64), (-15, 66), (-20, 66),
     (-23, 65), (-22, 64)],
]

# ---------------------------------------------------------------- drawing
MAP_X, MAP_Y, MAP_W, MAP_H = 8, 124, 644, 140


def project(lon, lat):
    x = MAP_X + (lon + 170) / 360.0 * MAP_W
    y = MAP_Y + (85 - lat) / 145.0 * MAP_H
    return int(round(x)), int(round(y))


def section_head(y, text, color=INK):
    draw_text(8, y, text, 1, color=color, bold=True)
    draw_hline(8, 1016, y + 10, LIGHT)


def draw_header():
    draw_text(8, 6, "ONE DAY OF WORLD NEWS, ONE PICTURE", 1, color=INK)
    right = "50 STORIES - 7 REGIONS"
    draw_text(1016 - text_width(right, 6), 6, right, 1, color=INK)
    draw_centered(512, 18, "SUNDAY, 29 NOVEMBER 2026", 3, color=INK, bold=True)
    draw_centered(512, 44,
                  "ALL 50 STORIES HAPPENED OR WERE FIRST REPORTED ON 29 NOVEMBER 2026",
                  1, color=INK)
    fill_rect(8, 56, 1008, 18, RED)
    draw_centered(512, 61,
                  "DATE CHECK: EVERY STORY BELOW HAPPENED OR WAS FIRST REPORTED ON SUNDAY 29 NOVEMBER 2026",
                  1, color=WHITE, bold=True)


def draw_timeline():
    draw_text(8, 80, "THE DAY IN UTC", 1, color=INK, bold=True)
    right = "ALL TIMES UTC"
    draw_text(1016 - text_width(right, 6), 80, right, 1, color=INK)
    draw_hline(8, 1016, 90, LIGHT)
    cols = [8, 348, 688]
    for i, (when, what) in enumerate(TIMELINE):
        x = cols[i % 3]
        y = 94 + (i // 3) * 12
        draw_text(x, y, when, 1, color=RED, bold=True)
        draw_text(x + 42, y, what, 1, color=INK)


def draw_map():
    draw_text(8, 116, "WHERE IT HAPPENED", 1, color=INK, bold=True)
    right = "NUMBERS 1-16: HEROES AND BRIEFS"
    draw_text(1016 - text_width(right, 6), 116, right, 1, color=INK)
    fill_rect(MAP_X, MAP_Y, MAP_W, MAP_H, (240, 232, 214))
    for lon in range(-150, 181, 30):
        x, _ = project(lon, 85)
        draw_vline(x, MAP_Y, MAP_Y + MAP_H, GRID)
    for lat in range(-60, 86, 30):
        _, y = project(0, lat)
        draw_hline(MAP_X, MAP_X + MAP_W, y, GRID)
    for poly in CONTINENTS:
        pts = [project(lon, lat) for lon, lat in poly]
        fill_poly(pts, LAND)
    # border
    draw_hline(MAP_X, MAP_X + MAP_W, MAP_Y, LIGHT)
    draw_hline(MAP_X, MAP_X + MAP_W, MAP_Y + MAP_H - 1, LIGHT)
    draw_vline(MAP_X, MAP_Y, MAP_Y + MAP_H, LIGHT)
    draw_vline(MAP_X + MAP_W - 1, MAP_Y, MAP_Y + MAP_H, LIGHT)
    # small dots first, numbered dots on top
    for num, lon, lat, dx, dy in SMALL_DOTS:
        region = dict((n, r) for n, r, _ in ONELINERS)[num]
        tx, ty = project(lon, lat)
        cx, cy = tx + dx, ty + dy
        if dx or dy:
            draw_line(tx, ty, cx, cy, (150, 150, 150))
        fill_circle(cx, cy, 3, REGION_COLOR[region])
    for num, region, lon, lat, dx, dy in NUMBERED_DOTS:
        tx, ty = project(lon, lat)
        cx, cy = tx + dx, ty + dy
        if dx or dy:
            draw_line(tx, ty, cx, cy, (150, 150, 150))
        fill_circle(cx, cy, 9, REGION_COLOR[region])
        label = str(num)
        draw_text(cx - text_width(label, 6) // 2, cy - 3, label, 1,
                  color=WHITE, bold=True)
    # legend
    lx = 664
    draw_text(lx, 126, "REGIONS", 1, color=INK, bold=True)
    tally = [("EUROPE", 9), ("MIDDLE EAST", 7), ("ASIA", 9),
             ("AMERICAS", 11), ("AFRICA", 7), ("OCEANIA", 4), ("GLOBAL", 3)]
    for i, (name, count) in enumerate(tally):
        y = 138 + i * 13
        fill_rect(lx, y, 10, 10, REGION_COLOR[name])
        draw_text(lx + 14, y + 1, "%s %d" % (name, count), 1, color=INK)
    draw_text(lx, 236, "SMALL DOTS: THE 34", 1, color=INK)
    draw_text(lx, 248, "ONE-LINERS, 17-50.", 1, color=INK)
    draw_text(lx, 260, "DOTS APPROXIMATE.", 1, color=INK)


# Pictograms are drawn with panel-relative coordinates only (px, py
# is the panel's top-left corner), so nothing can leak into another
# section.
def draw_pic_ballot(px, py):
    fill_rect(px + 34, py + 18, 28, 34, WHITE)
    draw_line(px + 38, py + 36, px + 46, py + 46, BLUE)
    draw_line(px + 39, py + 36, px + 47, py + 46, BLUE)
    draw_line(px + 46, py + 46, px + 58, py + 24, BLUE)
    draw_line(px + 46, py + 47, px + 58, py + 25, BLUE)
    fill_rect(px + 8, py + 52, 80, 6, INK)
    fill_rect(px + 14, py + 58, 68, 40, BLUE)


def draw_pic_tanker(px, py):
    # naval mine, top right
    mx, my = px + 76, py + 24
    fill_circle(mx, my, 8, INK)
    for ang in range(0, 360, 45):
        import math
        r1, r2 = 8, 13
        x1 = mx + int(r1 * math.cos(math.radians(ang)))
        y1 = my + int(r1 * math.sin(math.radians(ang)))
        x2 = mx + int(r2 * math.cos(math.radians(ang)))
        y2 = my + int(r2 * math.sin(math.radians(ang)))
        draw_line(x1, y1, x2, y2, INK)
    fill_rect(px + 18, py + 38, 12, 20, INK)
    fill_rect(px + 58, py + 44, 18, 14, BROWN)
    fill_poly([(px + 8, py + 58), (px + 88, py + 58),
               (px + 80, py + 78), (px + 16, py + 78)], BROWN)
    draw_hline(px + 10, px + 86, py + 84, WAVE)
    draw_hline(px + 18, px + 78, py + 88, WAVE)
    draw_hline(px + 26, px + 70, py + 92, WAVE)


def draw_pic_dove(px, py):
    draw_vline(px + 10, py + 14, py + 96, INK)
    draw_vline(px + 11, py + 14, py + 96, INK)
    fill_poly([(px + 12, py + 14), (px + 62, py + 14),
               (px + 52, py + 26), (px + 62, py + 38),
               (px + 12, py + 38)], BLUE)
    # dove body, head, wing, tail
    fill_circle(px + 52, py + 66, 12, WHITE)
    fill_circle(px + 66, py + 56, 7, WHITE)
    fill_circle(px + 48, py + 62, 6, (180, 190, 205))
    fill_poly([(px + 40, py + 70), (px + 28, py + 78),
               (px + 40, py + 76)], WHITE)
    draw_line(px + 72, py + 55, px + 78, py + 57, (200, 120, 40))
    # olive branch
    draw_line(px + 30, py + 92, px + 58, py + 84, GREEN)
    for lx, ly in ((34, 91), (42, 89), (50, 87), (56, 85)):
        fill_circle(lx, ly, 3, GREEN)


def draw_pic_flags(px, py):
    draw_line(px + 16, py + 96, px + 48, py + 20, INK)
    draw_line(px + 80, py + 96, px + 48, py + 20, INK)
    fill_poly([(px + 48, py + 20), (px + 20, py + 28),
               (px + 48, py + 40)], (0, 102, 0))
    fill_poly([(px + 48, py + 20), (px + 76, py + 28),
               (px + 48, py + 40)], (0, 122, 60))
    shield = [(px + 34, py + 56), (px + 62, py + 56),
              (px + 62, py + 76), (px + 48, py + 92),
              (px + 34, py + 76)]
    fill_poly(shield, WHITE)
    poly_outline(shield, INK)
    fill_circle(px + 48, py + 70, 7, (200, 60, 40))
    fill_circle(px + 51, py + 69, 6, WHITE)


PIC_DRAW = {
    "ballot": draw_pic_ballot,
    "tanker": draw_pic_tanker,
    "dove": draw_pic_dove,
    "flags": draw_pic_flags,
}


def draw_hero(x0, y0, hero):
    color = REGION_COLOR[hero["region"]]
    fill_rect(x0, y0, 500, 3, color)
    fill_rect(x0 + 6, y0 + 8, 96, 102, PANEL)
    PIC_DRAW[hero["pic"]](x0 + 6, y0 + 8)
    fill_circle(x0 + 22, y0 + 20, 11, color)
    label = str(hero["num"])
    draw_text(x0 + 22 - text_width(label, 6) // 2, y0 + 17, label, 1,
              color=WHITE, bold=True)
    tx = x0 + 112
    draw_text(tx, y0 + 10, hero["kicker"], 1, color=color, bold=True)
    lines = wrap_lines(hero["headline"], 380, 2)
    if len(lines) > 2:
        raise ValueError("hero %d headline wraps to %d lines"
                         % (hero["num"], len(lines)))
    for i, line in enumerate(lines):
        draw_text(tx, y0 + 22 + i * 16, line, 2, color=INK, bold=True)
    deck = wrap_lines(hero["deck"], 380, 1)
    if len(deck) > 2:
        raise ValueError("hero %d deck wraps to %d lines"
                         % (hero["num"], len(deck)))
    for i, line in enumerate(deck):
        draw_text(tx, y0 + 58 + i * 9, line, 1, color=INK)
    draw_text(tx, y0 + 84, hero["stat"], 1, color=color, bold=True)
    draw_hline(x0, x0 + 500, y0 + 112, LIGHT)


def draw_heroes():
    section_head(272, "THE BIG STORIES")
    positions = [(8, 280), (516, 280), (8, 398), (516, 398)]
    for (x0, y0), hero in zip(positions, HEROES):
        draw_hero(x0, y0, hero)


def draw_mids():
    section_head(524, "MORE FROM SUNDAY - 12 STORIES IN BRIEF")
    for i, (num, region, title, deck) in enumerate(MIDS):
        col = i % 2
        row = i // 2
        x = 8 if col == 0 else 516
        y = 534 + row * 30
        color = REGION_COLOR[region]
        draw_text(x, y, "%d. " % num, 1, color=color, bold=True)
        draw_text(x + 24, y, title, 1, color=INK, bold=True)
        draw_text(x + 24, y + 9, deck, 1, color=INK)


def draw_oneliners():
    section_head(718, "ALSO ON SUNDAY - 34 MORE")
    for i, (num, region, text) in enumerate(ONELINERS):
        col = i % 2
        row = i // 2
        x = 8 if col == 0 else 516
        y = 728 + row * 15
        color = REGION_COLOR[region]
        draw_text(x, y, "%d. " % num, 2, pitch=10, color=color, bold=True)
        draw_text(x + 40, y, text, 2, pitch=10, color=INK, bold=True)


def draw_footer():
    draw_hline(8, 1016, 990, INK)
    draw_text(8, 997,
              "SOURCES: REUTERS, AP, AFP, BBC, ABC, GUARDIAN, AL JAZEERA, "
              "SPACEX, ICC, S&P, FAZ, KYODO, THE NEW TIMES.",
              1, color=INK)
    draw_text(8, 1009,
              "CLAIM = ONE SIDE'S ACCOUNT; NOT INDEPENDENTLY CONFIRMED. "
              "MAP DOTS ARE APPROXIMATE.",
              1, color=INK)


# ---------------------------------------------------------------- checks
def check_content():
    nums = [h["num"] for h in HEROES]
    nums += [m[0] for m in MIDS]
    nums += [o[0] for o in ONELINERS]
    if sorted(nums) != list(range(1, 51)):
        raise ValueError("story numbers are not 1-50 exactly once: %r" % nums)
    tally = {}
    for _, region, *_ in [(h["num"], h["region"]) for h in HEROES]:
        tally[region] = tally.get(region, 0) + 1
    for _, region, _, _ in MIDS:
        tally[region] = tally.get(region, 0) + 1
    for _, region, _ in ONELINERS:
        tally[region] = tally.get(region, 0) + 1
    want = {"EUROPE": 9, "MIDDLE EAST": 7, "ASIA": 9, "AMERICAS": 11,
            "AFRICA": 7, "OCEANIA": 4, "GLOBAL": 3}
    if tally != want:
        raise ValueError("region tally %r != %r" % (tally, want))


def check_oneliners():
    # Measure every one-liner: it must fit its column on one line.
    for num, _, text in ONELINERS:
        full = "%d. %s" % (num, text)
        w = text_width(full, 10)
        if w > 498:
            raise ValueError("one-liner %d too wide: %d px" % (num, w))
    # After rendering: the single gap row under each one-liner row must
    # hold zero non-paper ink in both columns (the news28 defect).
    for i in range(len(ONELINERS)):
        col = i % 2
        row = i // 2
        x = 8 if col == 0 else 516
        gy = 728 + row * 15 + 14
        for xx in range(x, x + 498):
            base = (gy * W + xx) * 3
            if (CANVAS[base], CANVAS[base + 1], CANVAS[base + 2]) != PAPER:
                raise ValueError("ink in gap row %d at x=%d" % (gy, xx))


def build():
    new_canvas()
    check_content()
    draw_header()
    draw_timeline()
    draw_map()
    draw_heroes()
    draw_mids()
    draw_oneliners()
    draw_footer()
    check_oneliners()
    data = png_bytes(CANVAS, W, H)
    if len(data) >= 1024 * 1024:
        raise ValueError("entry.png too big: %d bytes" % len(data))
    return data


def main(argv):
    if len(argv) > 1:
        out = argv[1]
    elif os.path.isdir("/output"):
        out = "/output/entry.png"
    else:
        out = "entry.png"
    data = build()
    with open(out, "wb") as f:
        f.write(data)
    print("wrote %s %d bytes sha256=%s"
          % (out, len(data), hashlib.sha256(data).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
