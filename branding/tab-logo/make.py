"""Builds the animated Drimtim SMP logo shown in the tab list header.

Cycle: SMP rests in red, its red drains and grows through Drimtim as veins, the veins beat twice
and fade, then drops of blood fall on SMP and fill it with red again.

Usage (from the repository root):
    uv run --no-project --with pillow python branding/tab-logo/make.py [server files folder]

Always writes logo.png, preview.gif and animation.yml next to this script. With the server folder
it also writes the font and its texture into resourcepack-assets. animation.yml goes into
plugins/TAB/animations.yml, and the header uses it as:
    <white><font:drimtim:logo>%animation:logo%</font></white>
"""
import heapq
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
DARK = (18, 13, 20)
GRAY = ((255, 255, 255), (198, 198, 206), (100, 100, 110))
RED = ((255, 138, 122), (224, 34, 46), (138, 10, 22))
BLOOD, BRIGHT = (176, 14, 28), (255, 84, 76)
SMP_TOP, SMP_BOTTOM = 16, 25
SMP_CENTER_X = 53
# Column of each drop, in falling order. They land on M, S and P.
DROPS = (53, 41, 62, 53, 41, 62, 53)
BEAT = (0, .2, .5, .8, 1, 1, .85, .7, .55, .42, .3, .2, .1, 0)
# One server tick, the fastest a header can change.
STEP_MS = 50
REST_MS = 3000
FIRST_CHAR = 0xE000
ATLAS_COLUMNS = 12
# Size in the game: the texture stays small and the client enlarges each pixel this many times.
SCALE = 1.25
# The logo hangs from the second header line. The header needs 5 lines for a SCALE of 1.25.
ASCENT = 10


def mix(a, b, t):
    t = max(0, min(1, t))
    return tuple(round(p + (q - p) * t) for p, q in zip(a, b))


def gradient(stops, t):
    t = max(0, min(1, t)) * (len(stops) - 1)
    i = min(int(t), len(stops) - 2)
    return mix(stops[i], stops[i + 1], t - i)


SHAPE = Image.open(HERE.parent / "logo-pixel.png").convert("RGBA")
W, H = SHAPE.size
# The game only takes whole heights, so empty rows below the logo keep the scale exact.
CELL_H = next(h for h in range(H, H + 100) if (h * SCALE).is_integer())


def ink(x, y):
    """True for letter pixels, false for the outline and the background."""
    pixel = SHAPE.getpixel((x, y))
    return bool(pixel[3]) and pixel[:3] != DARK


def paint(smp):
    image = SHAPE.copy()
    for y in range(H):
        for x in range(W):
            if ink(x, y):
                r, g, _, _ = SHAPE.getpixel((x, y))
                color = gradient(smp, (y - 16) / 8) if r > g * 1.4 else gradient(GRAY, (y - 1) / 13)
                image.putpixel((x, y), color + (255,))
    return image


FULL, EMPTY = paint(RED), paint(GRAY)


def grow_veins(seed=8, share=17, rows=15):
    """Maps each vein pixel to the step in which the blood reaches it."""
    near = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
    rng = random.Random(seed)
    left = {(x, y) for y in range(rows) for x in range(W) if ink(x, y)}
    arrival = {}
    while left:
        first = min(left)
        left.remove(first)
        stack, letter = [first], [first]
        while stack:
            x, y = stack.pop()
            for a, b in near:
                q = (x + a, y + b)
                if q in left:
                    left.remove(q)
                    letter.append(q)
                    stack.append(q)
        cells = set(letter)
        weight = {p: rng.uniform(.3, 3) for p in letter}
        low = max(y for _, y in letter)
        # The dots of the i stay clean.
        if low < 5:
            continue
        root = min((p for p in letter if p[1] == low), key=lambda p: abs(p[0] - SMP_CENTER_X) + rng.random())
        cost, parent, queue = {root: 0}, {}, [(0, root)]
        while queue:
            d, p = heapq.heappop(queue)
            if d > cost[p]:
                continue
            for a, b in near:
                q = (p[0] + a, p[1] + b)
                if q not in cells:
                    continue
                total = d + weight[q] * (1.3 if a and b else 1)
                if total < cost.get(q, math.inf):
                    cost[q], parent[q] = total, p
                    heapq.heappush(queue, (total, q))
        tips = [root]
        for _ in range(max(1, round(len(letter) / share))):
            tips.append(max(letter, key=lambda p: min(abs(p[0] - t[0]) + abs(p[1] - t[1]) for t in tips) + rng.random()))
        start = max(0, abs(root[0] - SMP_CENTER_X) - 13) * .45
        for tip in tips:
            path = [tip]
            while path[-1] in parent:
                path.append(parent[path[-1]])
            for i, p in enumerate(reversed(path)):
                arrival[p] = min(arrival.get(p, math.inf), start + i)
    return arrival


VEINS = grow_veins()


def veins(step=math.inf, alpha=1, beat=0):
    image = EMPTY.copy()
    for (x, y), arrives in VEINS.items():
        if arrives <= step:
            age = step - arrives
            color = mix(BRIGHT, mix(BLOOD, BRIGHT, beat), (age - 1) / 3)
            image.putpixel((x, y), mix(EMPTY.getpixel((x, y))[:3], color, alpha * min(1, (age + .5) / 1.5)) + (255,))
    return image


def drain(steps=14):
    """SMP loses its red from the base up."""
    for k in range(1, steps):
        image = FULL.copy()
        level = SMP_BOTTOM + 1 - (SMP_BOTTOM - SMP_TOP + 2) * k / steps
        for y in range(SMP_TOP - 1, H):
            for x in range(W):
                if ink(x, y):
                    # Rows at the edge are blended, so the level moves less than a pixel at a time.
                    gone = y + 1 - level - .7 * math.sin(x * .55 + k * .45)
                    image.putpixel((x, y), mix(FULL.getpixel((x, y)), EMPTY.getpixel((x, y)), gone))
        yield image


def filled(level, wave, hit=None):
    """SMP with red up to the level, and an optional splash (column, radius)."""
    image = EMPTY.copy()
    for y in range(SMP_TOP - 1, H):
        for x in range(W):
            if not ink(x, y):
                continue
            depth = y + 1 - level - .7 * math.sin(x * .55 + wave * .9)
            if depth > 0:
                blood = mix((255, 96, 84, 255), FULL.getpixel((x, y)), depth - 1)
                image.putpixel((x, y), mix(EMPTY.getpixel((x, y)), blood, depth))
            if hit and depth < 1:
                near = hit[1] - abs(x - hit[0] - .5) - abs(y - SMP_TOP - 1)
                if near > 0:
                    image.putpixel((x, y), mix(image.getpixel((x, y)), (224, 34, 46, 255), near))
    return image


def with_drop(image, column, y, height=3.0):
    """A drop of blood. A fractional height fades its lowest row in."""
    for i in range(math.ceil(height)):
        for x in (column, column + 1):
            color = ((255, 140, 125) if i == 1 and x == column else (214, 24, 38)) + (255,)
            under = image.getpixel((x, y + i))
            image.putpixel((x, y + i), color if under[3] == 0 else mix(under, color, height - i))
    return image


def cycle():
    """All the frames after the rest, as (image, steps of STEP_MS)."""
    frames = [(f, 1) for f in drain()]
    end = max(VEINS.values()) + 4
    frames += [(veins(end * k / 36), 1) for k in range(1, 37)]
    frames.append((veins(), 12))
    beat = [a + (b - a) * half for a, b in zip(BEAT, BEAT[1:]) for half in (.5, 1)]
    for _ in range(2):
        frames += [(veins(beat=b), 1) for b in beat] + [(veins(), 12)]
    frames += [(veins(alpha=1 - i / 14), 1) for i in range(1, 14)]
    frames.append((EMPTY, 18))
    level, rise, wave = SMP_BOTTOM + 1.7, (SMP_BOTTOM - SMP_TOP + 4.4) / len(DROPS), 0
    for column in DROPS:
        start = next(y for y in range(H) if ink(column, y) and ink(column + 1, y))
        frames += [(with_drop(filled(level, wave), column, start, .3 * n), 1) for n in range(1, 11)]
        # It falls faster and faster.
        fall, tick = start, 1
        while (fall := start + round(.09 * tick * tick)) < SMP_TOP - 1:
            frames.append((with_drop(filled(level, wave), column, fall), 1))
            tick += 1
        for i, radius in enumerate((1.6, 2.8, 3.8, 3.6, 2.6, 1.4), 1):
            wave += .5
            frames.append((filled(level - rise * i / 6, wave, (column, radius)), 1))
        level -= rise
        frames.append((filled(level, wave), 10))
    frames.pop()
    return frames


def main():
    frames = cycle()
    unique, chars = [], {}
    for image in [FULL] + [f for f, _ in frames]:
        key = image.tobytes()
        if key not in chars:
            chars[key] = chr(FIRST_CHAR + len(unique))
            unique.append(image)
    texts = [chars[FULL.tobytes()]] * (REST_MS // STEP_MS)
    for image, steps in frames:
        texts += [chars[image.tobytes()]] * steps

    escaped = [f'"\\u{ord(c):04X}"' for c in texts]
    rows = [", ".join(escaped[i:i + 16]) for i in range(0, len(escaped), 16)]
    (HERE / "animation.yml").write_text(
        "# Tab list logo. Generated by branding/tab-logo/make.py: each code is a frame of the drimtim:logo font.\n"
        f"logo:\n  change-interval: {STEP_MS}\n  texts: [\n    " + ",\n    ".join(rows) + "\n  ]\n",
        encoding="utf-8", newline="\n")
    FULL.resize((W * 10, H * 10), Image.NEAREST).save(HERE / "logo.png")
    preview = [Image.new("RGB", (W * 6 + 40, H * 6 + 40), (46, 38, 54)) for _ in range(len(frames) + 1)]
    for page, image in zip(preview, [FULL] + [f for f, _ in frames]):
        big = image.resize((W * 6, H * 6), Image.NEAREST)
        page.paste(big, (20, 20), big)
    preview[0].save(HERE / "preview.gif", save_all=True, append_images=preview[1:], loop=0,
                    duration=[REST_MS] + [n * STEP_MS for _, n in frames])
    print(f"{len(unique)} frames, {len(texts)} steps, {len(texts) * STEP_MS / 1000:.1f} s per cycle")

    if len(sys.argv) > 1:
        assets = Path(sys.argv[1]) / "resourcepack-assets/assets/drimtim"
        rows = math.ceil(len(unique) / ATLAS_COLUMNS)
        atlas = Image.new("RGBA", (W * ATLAS_COLUMNS, CELL_H * rows))
        grid = [["\0"] * ATLAS_COLUMNS for _ in range(rows)]
        for i, image in enumerate(unique):
            row, column = divmod(i, ATLAS_COLUMNS)
            atlas.paste(image, (column * W, row * CELL_H))
            grid[row][column] = chr(FIRST_CHAR + i)
        (assets / "textures/font").mkdir(parents=True, exist_ok=True)
        (assets / "font").mkdir(parents=True, exist_ok=True)
        atlas.save(assets / "textures/font/logo.png", optimize=True)
        provider = {"type": "bitmap", "file": "drimtim:font/logo.png", "height": int(CELL_H * SCALE), "ascent": ASCENT,
                    "chars": ["".join(row) for row in grid]}
        (assets / "font/logo.json").write_text(json.dumps({"providers": [provider]}, indent=2) + "\n", encoding="utf-8")
        print("wrote", assets, atlas.size)


if __name__ == "__main__":
    main()
