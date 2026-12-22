"""Builds the scoreboard panels: the rounded backgrounds, the icons and the shader that hides the
background the game draws.

    uv run --no-project --with pillow python branding/scoreboard-panels/make.py servers/survival/files

The panels are one tall character of the drimtim:board font, placed in the first line of the
scoreboard. The other lines are drawn over it, so changing their number means changing PANELS.
The shader is a copy of the one in Minecraft 26.2: check it again when the server is updated.
"""
import json
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent

# Width of the scoreboard text. The panels stick out MARGIN pixels on each side.
WIDTH = 108
MARGIN = 2
# Top and bottom of each panel, in pixels below the first panel.
PANELS = ((0, 39), (45, 66), (71, 85))
PANEL_COLOR = (8, 5, 10, 120)

PANEL, START, END = "\uE000", "\uE001", "\uE002"
# Spaces of 1, 2, 4, 8, 16 and 32 pixels, to center text.
SPACES = {chr(0xE010 + i): 2 ** i for i in range(6)}
ICONS = {
    "\uE020": "rank", "\uE021": "kills", "\uE022": "deaths", "\uE023": "money", "\uE024": "online", "\uE025": "ping",
}

PALETTE = {
    "K": "1A0A0D", "R": "E0222E", "L": "FF6A5E", "r": "7A0F1A", "W": "F2F2F6", "w": "A9A9B5", "g": "62626E",
    "Y": "FFCB45", "y": "B97A18", "H": "FFF0A8",
    "S": "E8B48C", "s": "B97F5C", "G": "55E060", "d": "1F8A35",
}
DRAWINGS = {
    "rank": (
        "....K....",
        "...KWK...",
        "..KWwWK..",
        "KKKWRWKKK",
        "KWWRLRwgK",
        "KKKWRwKKK",
        "..KwgwK..",
        "...KgK...",
        "....K....",
    ),
    "online": (
        "..KKKKK..",
        ".KrrrrrK.",
        ".KrSSSrK.",
        ".KSKSKSK.",
        ".KsSSSsK.",
        "..KsssK..",
        ".KRRRRRK.",
        "KRRrrrRRK",
        "KKKKKKKKK",
    ),
    "ping": (
        "......KKK",
        "......KGK",
        "...KKKKGK",
        "...KGKKGK",
        "KKKKGKKGK",
        "KGKKGKKGK",
        "KGKKGKKGK",
        "KdKKdKKdK",
        "KKKKKKKKK",
    ),
    "kills": (
        "......KKK",
        ".....KWWK",
        "....KWwWK",
        "...KWwWK.",
        "KKKWwWK..",
        "KRKwWK...",
        ".KRKK....",
        "KrKRK....",
        "KKKKK....",
    ),
    "deaths": (
        "..KKKKK..",
        ".KWWWWwK.",
        "KWWWWWWwK",
        "KWKKWKKwK",
        "KWKRWKRwK",
        "KwWWKWwgK",
        ".KwWWwgK.",
        ".KWKwKgK.",
        "..K.K.K..",
    ),
    "money": (
        "..KKKKK..",
        ".KHHYYYK.",
        "KHYYyYYyK",
        "KHYyHYYyK",
        "KYYyYYYyK",
        "KYYyYYYyK",
        "KYYYyYyyK",
        ".KyyyyyK.",
        "..KKKKK..",
    ),
}

VERTEX_SHADER = """#version 330

// Can't moj_import in things used during startup, when resource packs don't exist.
// This is a copy of dynamicimports.glsl and projection.glsl
layout(std140) uniform DynamicTransforms {
    mat4 ModelViewMat;
    vec4 ColorModulator;
    vec3 ModelOffset;
    mat4 TextureMat;
};
layout(std140) uniform Projection {
    mat4 ProjMat;
};

in vec3 Position;
in vec4 Color;

out vec4 vertexColor;

void main() {
    gl_Position = ProjMat * ModelViewMat * vec4(Position, 1.0);

    vertexColor = Color;

    // Drimtim SMP: hide the scoreboard background, which is black with an opacity of 0.3 (76) in the
    // lines and 0.4 (102) in the title. The fragment shader discards what is fully transparent.
    int alpha = int(round(Color.a * 255.0));
    if (Color.rgb == vec3(0.0) && (alpha == 76 || alpha == 102) && gl_Position.x > 0.0) {
        vertexColor.a = 0.0;
    }
}
"""


def panels():
    width, height = WIDTH + 2 * MARGIN, max(bottom for _, bottom in PANELS)
    image = Image.new("RGBA", (width, height))
    for top, bottom in PANELS:
        image.paste(PANEL_COLOR, (0, top, width, bottom))
        for x, y in ((0, 0), (1, 0), (0, 1)):
            for px in (x, width - 1 - x):
                for py in (top + y, bottom - 1 - y):
                    image.putpixel((px, py), (0, 0, 0, 0))
    return image


def icons():
    image = Image.new("RGBA", (9 * len(ICONS), 9))
    for i, name in enumerate(ICONS.values()):
        for y, row in enumerate(DRAWINGS[name]):
            for x, key in enumerate(row):
                if key != ".":
                    image.putpixel((i * 9 + x, y), (*bytes.fromhex(PALETTE[key]), 255))
    return image


def main():
    background, drawings = panels(), icons()
    background.save(HERE / "panels.png")
    drawings.save(HERE / "icons.png")
    if len(sys.argv) < 2:
        return
    assets = Path(sys.argv[1]) / "resourcepack-assets/assets"
    textures = assets / "drimtim/textures/font"
    background.save(textures / "board_panels.png")
    drawings.save(textures / "board_icons.png")
    # The game adds one pixel after each bitmap character. START and END leave the line WIDTH wide.
    advances = {START: -MARGIN, END: WIDTH + MARGIN - (background.width + 1), **SPACES}
    providers = [
        {"type": "space", "advances": advances},
        {"type": "bitmap", "file": "drimtim:font/board_panels.png", "height": background.height, "ascent": 0,
         "chars": [PANEL]},
        {"type": "bitmap", "file": "drimtim:font/board_icons.png", "height": 9, "ascent": 8,
         "chars": ["".join(ICONS)]},
    ]
    (assets / "drimtim/font/board.json").write_text(
        json.dumps({"providers": providers}, indent=2) + "\n", encoding="utf-8")
    shader = assets / "minecraft/shaders/core/gui.vsh"
    shader.parent.mkdir(parents=True, exist_ok=True)
    shader.write_text(VERTEX_SHADER, encoding="utf-8", newline="\n")
    print("wrote", background.size, drawings.size)


if __name__ == "__main__":
    main()
