# main.py — "Sum up 27 November's world news in one image" (make.fun)
# Deterministic, no network, Python standard library only.
# Writes exactly one image to /output/entry.png (1024x1024 PNG).
# Running it twice produces byte-identical output: the pixel buffer is
# built only from the constants below, and the PNG encoder emits no
# timestamps or random data.
#
# All headlines were fact-checked against multiple outlets on
# 2026-11-28 (see README.md for the source list per story).

import os
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- canvas
PAPER = (246, 243, 236)
INK = (22, 20, 28)
PURPLE = (88, 40, 160)
GREY = (90, 86, 96)

px = bytearray(W * H * 3)


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i] = color[0]
        px[i + 1] = color[1]
        px[i + 2] = color[2]


def fill_rect(x, y, w, h, color):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            set_px(xx, yy, color)


def outline_rect(x, y, w, h, color, t=2):
    fill_rect(x, y, w, t, color)
    fill_rect(x, y + h - t, w, t, color)
    fill_rect(x, y, t, h, color)
    fill_rect(x + w - t, y, t, h, color)


def hline(x, y, w, color, t=2):
    fill_rect(x, y, w, t, color)


# ---------------------------------------------------------------- font
# Classic 5x7 bitmap font. Each glyph is 7 rows of 5 bits.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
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
    "X": ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    "Y": ("10001", "01010", "00100", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(x, y, s, scale, color):
    s = s.upper()
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(cx + col * scale, y + row * scale, scale, scale, color)
        cx += 6 * scale
    return cx


def draw_text_center(y, s, scale, color):
    w = text_width(s, scale)
    return draw_text((W - w) // 2, y, s, scale, color)


def wrap(s, scale, max_width):
    words = s.upper().split()
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- content
# Fact-checked 27 November 2026 headlines (see README.md for sources).
DATE_LINE = "FRIDAY 27 NOVEMBER 2026 - ONE DAY. ONE PAGE."
MAIN_KICKER = "NORTH KOREA - NUCLEAR"
MAIN_HEADLINE = ["KIM VOWS MORE", "NUCLEAR WEAPONS"]
MAIN_SUB = ("TOURS NUCLEAR PLANTS DAYS AFTER IGNORING "
            "TRUMP'S OFFER TO MEET HIM")

PANELS = [
    ("TECHNOLOGY - COURTS", "OPENAI COUNTERSUES APPLE",
     "THE CHATGPT MAKER ACCUSES APPLE OF STEALING TRADE SECRETS AND "
     "BLOCKING ITS HARDWARE SUPPLIERS. APPLE SUED OPENAI IN JULY. "
     "BOTH SIDES NOW DENY THE OTHER'S CLAIMS."),
    ("UNITED STATES - WEATHER", "STORM DISRUPTS THANKSGIVING",
     "HEAVY RAIN, WIND AND FLOODING HIT HOLIDAY TRAVEL. ABOUT 400 "
     "FLIGHTS WERE CANCELLED, AND NEW YORK'S MACY'S PARADE WAS "
     "PUT OFF TO SATURDAY."),
    ("GULF - KUWAIT", "DRONE STRIKE IN KUWAIT KILLS TWO ITALIANS",
     "KUWAIT SUMMONED IRAN'S AMBASSADOR AFTER THE DEADLY STRIKE. "
     "IRAN DENIED ANY RESPONSIBILITY FOR THE ATTACK."),
    ("UKRAINE - WAR", "RUSSIA STRIKES; ZELENSKY WARNS OF MORE",
     "RUSSIAN STRIKES KILLED FIVE PEOPLE AND CUT POWER IN UKRAINE. "
     "ZELENSKY WARNED A NEW MASS STRIKE COULD COME WITHIN DAYS."),
]

BIG_NUMBER = "724,000"
BIG_CAPTION = ["US HOMES LEFT WITHOUT", "POWER IN THE STORM"]
ALSO_LINE = ("ALSO: STROBE TALBOTT, FORMER US DEPUTY SECRETARY OF STATE "
             "WHO LED TALKS WITH INDIA AFTER THE POKHRAN TESTS, DIES AT 80.")
SOURCES_LINE = ["COMPILED FROM AP, REUTERS, CNN, NDTV,",
                "AND QATAR TRIBUNE REPORTING."]
FOOTER_LINE = "ONE DAY. ONE PAGE. - 27 NOV 2026"


def draw_panel(x, y, w, kicker, headline, body):
    draw_text(x, y, kicker, 2, PURPLE)
    hy = y + 24
    for line in wrap(headline, 3, w):
        draw_text(x, hy, line, 3, INK)
        hy += 29
    by = hy + 6
    for line in wrap(body, 2, w):
        draw_text(x, by, line, 2, INK)
        by += 20
    return by


def build():
    for i in range(0, W * H * 3, 3):
        px[i], px[i + 1], px[i + 2] = PAPER
    outline_rect(12, 12, W - 24, H - 24, INK, 3)
    outline_rect(20, 20, W - 40, H - 40, INK, 1)

    # Masthead
    draw_text_center(40, "THE WORLD IN ONE PAGE", 7, INK)
    hline(36, 104, W - 72, INK, 5)
    hline(36, 114, W - 72, INK, 1)
    draw_text_center(124, DATE_LINE, 2, GREY)
    hline(36, 148, W - 72, INK, 1)

    # Main story
    draw_text_center(164, MAIN_KICKER, 3, PURPLE)
    draw_text_center(200, MAIN_HEADLINE[0], 10, INK)
    draw_text_center(288, MAIN_HEADLINE[1], 10, INK)
    sy = 378
    for line in wrap(MAIN_SUB, 3, W - 120):
        draw_text_center(sy, line, 3, INK)
        sy += 30
    hline(36, 448, W - 72, INK, 4)

    # Panels: two columns x two rows
    col_w = 460
    lx, rx = 36, 528
    draw_panel(lx, 464, col_w, *PANELS[0])
    draw_panel(rx, 464, col_w, *PANELS[1])
    # vertical divider between the panel rows
    for yy in range(464, 812):
        set_px(512, yy, INK)
    hline(36, 636, W - 72, INK, 1)
    draw_panel(lx, 652, col_w, *PANELS[2])
    draw_panel(rx, 652, col_w, *PANELS[3])

    # Bottom band: big number + also/sources
    hline(36, 824, W - 72, INK, 4)
    draw_text(36, 848, BIG_NUMBER, 6, PURPLE)
    cy = 900
    for line in BIG_CAPTION:
        draw_text(36, cy, line, 2, INK)
        cy += 20
    ay = 844
    for line in wrap(ALSO_LINE, 2, 600):
        draw_text(392, ay, line, 2, INK)
        ay += 20
    ay += 8
    for line in SOURCES_LINE:
        draw_text(392, ay, line, 2, PURPLE)
        ay += 20

    hline(36, 956, W - 72, INK, 1)
    draw_text_center(966, FOOTER_LINE, 2, GREY)


# ---------------------------------------------------------------- PNG out
def chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def encode_png():
    raw = bytearray()
    row_bytes = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += px[y * row_bytes:(y + 1) * row_bytes]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n"
    data += chunk(b"IHDR", ihdr)
    data += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    data += chunk(b"IEND", b"")
    return data


def main():
    build()
    data = encode_png()
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
