"""Builds the animated DTSMP title of the scoreboard.

Cycle: DTSMP rests, veins leave the D and the T and push them apart, the veins thicken into the
missing letters (DrimTimSMP), the letters dry out, and the veins tighten and snap everything shut.

Usage (from the repository root):
    uv run --no-project --with pillow python branding/scoreboard-title/make.py [server files folder]

Always writes title.png, preview.gif and animation.yml next to this script. With the server folder
it also writes the font and its texture into resourcepack-assets. animation.yml goes into
plugins/TAB/animations.yml, and the scoreboard uses it as:
    <white><font:drimtim:title>%animation:title%</font></white>
"""
import heapq
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
DARK = (18, 13, 20)
GRAY = ((255, 255, 255), (220, 220, 226), (169, 169, 179), (116, 116, 126))
RED = ((255, 138, 122), (224, 34, 46), (154, 12, 26))
VEIN, FRESH, DRY = (200, 24, 38), (236, 40, 52), (96, 14, 24)
# One server tick, the fastest a title can change.
STEP_MS = 50
# Texture pixels per game pixel: the letters slide in thirds of a pixel. The game cannot use glyphs
# wider than 256 texture pixels, so this is also the maximum.
DETAIL = 3
CLOSED_MS, OPEN_MS = 3000, 2600
FIRST_CHAR = 0xE000
ATLAS_COLUMNS = 8
# The glyph hangs 3 px below the title row, so the first scoreboard line must be empty.
ASCENT = 6

GLYPHS = {
    "D": "######.. .######. .##..### ###...## .##...## ###...## .##..### .######. ######..",
    "T": "#......# ######## ######## #..##..# ...##... ..####.. ...##... ...##... ..####..",
    "r": "...... ...... ##.##. .##### .##..# .##... .##... ####.. .##...",
    "i": ".##. .##. .... ###. .##. .##. .##. #### .##.",
    "m": "......... ......... ##.##.##. .######## .##.##.## .##.##.## .##.##.## .##.##.## .##.##.##",
    "S": ".####.# ####### ##...## #####.. .#####. ..##### ##...## ####### #.####.",
    "M": "##.....## .##...##. .###.###. .#######. ###.#.##. .##...##. .##...##. ####.#### .##...##.",
    "P": "#######. .####### .##...## ###...## .####### .######. .##..... ####.... .##.....",
}


def cells(word):
    """The pixels of a word, one empty column between letters, and its width."""
    pixels, x = set(), 0
    for letter in word:
        rows = GLYPHS[letter].split()
        pixels |= {(x + i, y) for y, row in enumerate(rows) for i, c in enumerate(row) if c == "#"}
        x += len(rows[0]) + 1
    return pixels, x - 1


WORDS = {word: cells(word) for word in ("D", "T", "rim", "im", "SMP")}
D_W, T_W, RIM_W, IM_W, SMP_W = (WORDS[w][1] for w in ("D", "T", "rim", "im", "SMP"))
FULL_W = D_W + 1 + RIM_W + 1 + T_W + 1 + IM_W + 2 + SMP_W
W, H = FULL_W + 2, 11


def mix(a, b, t):
    t = max(0, min(1, t))
    return tuple(round(p + (q - p) * t) for p, q in zip(a, b))


def gradient(stops, y):
    t = y / 8 * (len(stops) - 1)
    i = min(int(t), len(stops) - 2)
    return mix(stops[i], stops[i + 1], t - i)


def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def gray(y):
    return gradient(GRAY, y)


def blood(y):
    return mix(FRESH, gradient(RED, y), .4)


def draw(opening, capital=lambda x, y: gray(y), hidden=None, web=None, flash=0):
    """One frame. opening goes from 0 (DTSMP) to 1 (DrimTimSMP).

    hidden(word, x, y) is the color of a pixel of the missing letters, or None while it does not
    show. web is the color of the veins that cross the gaps. flash (0 to 1) lights SMP up.
    """
    rim_gap, im_gap = (RIM_W + 1) * opening, (IM_W + 1) * opening
    total = D_W + 1 + rim_gap + T_W + 1 + im_gap + opening + SMP_W
    d_x = (FULL_W - total) / 2
    t_x = d_x + D_W + 1 + rim_gap
    gaps = {"rim": (d_x + D_W + 1, rim_gap), "im": (t_x + T_W + 1, im_gap)}

    # From back to front, as (x, y, color).
    pixels = []
    if web:
        for left, gap in gaps.values():
            for x, dy in BRANCHES:
                if x + abs(dy) < gap:
                    pixels.append((left + x, STRAND[x % len(STRAND)] + dy, mix(web, (90, 8, 20), .35)))
            pixels += [(left + x, STRAND[x % len(STRAND)], web) for x in range(math.ceil(gap))]
    for word, (left, gap) in gaps.items():
        for x, y in WORDS[word][0]:
            color = hidden(word, x, y) if hidden and x < gap else None
            if color:
                pixels.append((left + x, y, color))
    pixels += [(t_x + T_W + 1 + im_gap + opening + x, y, mix(gradient(RED, y), (255, 196, 184), flash)) for x, y in WORDS["SMP"][0]]
    pixels += [(d_x + x, y, capital(x, y)) for x, y in WORDS["D"][0]]
    pixels += [(t_x + x, y, capital(x + 12, y)) for x, y in WORDS["T"][0]]

    image = Image.new("RGBA", (W * DETAIL, H * DETAIL))
    canvas = ImageDraw.Draw(image)
    size = DETAIL - 1
    for x, y, _ in pixels:
        x, y = round(x * DETAIL), y * DETAIL
        canvas.rectangle((x, y, x + 2 * DETAIL + size, y + 2 * DETAIL + size), fill=DARK + (255,))
    for x, y, color in pixels:
        x, y = round(x * DETAIL) + DETAIL, (y + 1) * DETAIL
        canvas.rectangle((x, y, x + size, y + size), fill=color + (255,))
    return image


# Height of the vein at each column of a gap, and its side branches as (column, offset).
STRAND = (4, 4, 3, 3, 4, 5, 5, 4, 4, 3, 4, 5, 4, 4, 5, 5, 4, 3, 3, 4, 4)
BRANCHES = ((3, -1), (3, -2), (8, 1), (8, 2), (9, 3), (13, -1), (14, -2), (14, -3), (17, 1), (18, 2), (5, 1), (6, 2))


def growth(word):
    """Maps each pixel to the moment (0 to 1) in which the blood reaches it, starting at the capital."""
    letters = WORDS[word][0]
    rng = random.Random(9)
    queue, reached = [], {}
    # Sorted so the result does not depend on the iteration order of the set.
    for x, y in sorted(letters):
        if x <= 1:
            heapq.heappush(queue, (abs(y - 4) * .5, (x, y)))
    while len(reached) < len(letters):
        if not queue:
            # Next letter: jump from the closest pixel already reached.
            closest = min(sorted(p for p in letters if p not in reached),
                          key=lambda p: min(abs(p[0] - q[0]) + abs(p[1] - q[1]) * 2 for q in reached))
            heapq.heappush(queue, (max(reached.values()) * .75 + .5, closest))
            continue
        cost, pixel = heapq.heappop(queue)
        if pixel in reached:
            continue
        reached[pixel] = cost
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                near = (pixel[0] + i, pixel[1] + j)
                if near in letters and near not in reached:
                    heapq.heappush(queue, (cost + rng.uniform(.4, 2.2), near))
    last = max(reached.values())
    return {p: cost / last for p, cost in reached.items()}


GROWTH = {word: growth(word) for word in ("rim", "im")}


def veined(amount):
    """Colors of the D and the T with veins showing through them."""
    return lambda x, y: mix(gray(y), (214, 26, 40), amount if (x * 5 + y * 3) % 7 < 2 or y == 4 else 0)


def cycle():
    """All the frames as (image, steps of STEP_MS)."""
    frames = [(draw(0), CLOSED_MS // STEP_MS)]
    frames += [(draw(0, veined(k / 6)), 1) for k in range(1, 7)]
    frames += [(draw(ease(k / 22), veined(1), web=VEIN), 1) for k in range(1, 23)]
    for k in range(1, 29):
        def growing(word, x, y, now=k / 28 * 1.35):
            age = now - GROWTH[word][x, y]
            return None if age < 0 else mix(mix(DARK, (120, 10, 22), age / .08), blood(y), age / .3)
        frames.append((draw(1, veined(1), growing, VEIN if k < 20 else None), 1))
    for k in range(1, 17):
        frames.append((draw(1, veined(1 - k / 16), lambda word, x, y, t=k / 16:
                            mix(blood(y), gray(y), t * 1.12 - .12 * GROWTH[word][x, y])), 1))
    frames.append((draw(1, hidden=lambda word, x, y: gray(y)), OPEN_MS // STEP_MS))
    frames += [(draw(1, hidden=lambda word, x, y, t=k / 10: mix(gray(y), DRY, t)), 1) for k in range(1, 11)]
    # The veins tighten and tremble, still attached to every letter.
    for k in range(1, 9):
        t = k / 8
        frames.append((draw(1 - .012 * t * (k % 2), veined(t), lambda word, x, y, t=t:
                            None if GROWTH[word][x, y] > 1.05 - t * .35 else mix(DRY, VEIN, t * .5), mix(DRY, FRESH, t)), 1))
    # Then they snap: slow for an instant, at full speed when the letters meet.
    for k in range(1, 7):
        t = (k / 7) ** 2.4
        frames.append((draw(1 - t, veined(1), lambda word, x, y, t=t:
                            mix(DRY, VEIN, .5) if GROWTH[word][x, y] < .7 - t else None, FRESH), 1))
    # The letters crash into each other, bounce and settle while the red fades.
    for opening, glow in ((-.05, 1), (-.05, .9), (.05, .7), (.07, .55), (.03, .4), (-.015, .28), (0, .18), (0, .1), (0, .04)):
        frames.append((draw(opening, lambda x, y, glow=glow: mix(gray(y), (255, 70, 66), glow * .75),
                            web=FRESH, flash=glow * .7), 1))
    return frames


def main():
    frames = cycle()
    unique, chars, texts = [], {}, []
    for image, steps in frames:
        key = image.tobytes()
        if key not in chars:
            chars[key] = chr(FIRST_CHAR + len(unique))
            unique.append(image)
        texts += [chars[key]] * steps

    escaped = [f'"\\u{ord(c):04X}"' for c in texts]
    rows = [", ".join(escaped[i:i + 16]) for i in range(0, len(escaped), 16)]
    (HERE / "animation.yml").write_text(
        "# Scoreboard title. Generated by branding/scoreboard-title/make.py: each code is a frame of the drimtim:title font.\n"
        f"title:\n  change-interval: {STEP_MS}\n  texts: [\n    " + ",\n    ".join(rows) + "\n  ]\n",
        encoding="utf-8", newline="\n")
    unique[0].resize((W * 12, H * 12), Image.NEAREST).save(HERE / "title.png")
    pages = []
    for image, _ in frames:
        big = image.resize((W * 6, H * 6), Image.NEAREST)
        page = Image.new("RGB", (W * 6 + 40, H * 6 + 40), (46, 38, 54))
        page.paste(big, (20, 20), big)
        pages.append(page)
    pages[0].save(HERE / "preview.gif", save_all=True, append_images=pages[1:], loop=0,
                  duration=[n * STEP_MS for _, n in frames])
    print(f"{len(unique)} frames, {len(texts)} steps, {len(texts) * STEP_MS / 1000:.1f} s per cycle")

    if len(sys.argv) > 1:
        assets = Path(sys.argv[1]) / "resourcepack-assets/assets/drimtim"
        rows = math.ceil(len(unique) / ATLAS_COLUMNS)
        cell_w, cell_h = unique[0].size
        atlas = Image.new("RGBA", (cell_w * ATLAS_COLUMNS, cell_h * rows))
        grid = [["\0"] * ATLAS_COLUMNS for _ in range(rows)]
        for i, image in enumerate(unique):
            row, column = divmod(i, ATLAS_COLUMNS)
            # The game measures a glyph up to its last visible column. This pixel, too faint to be
            # drawn, gives every frame the same width so the title stays centered.
            image = image.copy()
            corner = (cell_w - 1, cell_h - 1)
            image.putpixel(corner, DARK + (max(1, image.getpixel(corner)[3]),))
            atlas.paste(image, (column * cell_w, row * cell_h))
            grid[row][column] = chr(FIRST_CHAR + i)
        (assets / "textures/font").mkdir(parents=True, exist_ok=True)
        (assets / "font").mkdir(parents=True, exist_ok=True)
        atlas.save(assets / "textures/font/title.png")
        provider = {"type": "bitmap", "file": "drimtim:font/title.png", "height": H, "ascent": ASCENT,
                    "chars": ["".join(row) for row in grid]}
        (assets / "font/title.json").write_text(json.dumps({"providers": [provider]}, indent=2) + "\n", encoding="utf-8")
        print("wrote", assets, atlas.size)


if __name__ == "__main__":
    main()
