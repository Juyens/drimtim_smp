from pathlib import Path
import argparse
import json
import shutil
import zipfile

SERVER = Path(__file__).resolve().parent
SOURCE = SERVER / "resourcepack-assets"
TEXTURES = SERVER / "plugins" / "ExecutableItems" / "__textures__"
OUTPUT = TEXTURES / "Calaverita-ResourcePack-26.2.zip"


def remove_unpacked() -> None:
    """ExecutableItems prefers a folder to a ZIP, so an old one would win."""
    folder = TEXTURES / "ExecutableItems_Pack"
    if folder.is_dir() and not folder.is_symlink():
        shutil.rmtree(folder)


def merge(bettermodel: Path) -> None:
    assets = {}
    with zipfile.ZipFile(bettermodel) as generated:
        for info in generated.infolist():
            if not info.is_dir():
                assets[info.filename] = generated.read(info)

    if "pack.mcmeta" not in assets:
        raise ValueError("BetterModel build has no pack.mcmeta")

    metadata = json.loads(assets["pack.mcmeta"])
    metadata["pack"]["description"] = "Calaverita | Modelos, objetos y casino"
    assets["pack.mcmeta"] = json.dumps(metadata, ensure_ascii=False).encode("utf-8")

    for path in sorted(SOURCE.rglob("*")):
        if not path.is_file():
            continue
        name = path.relative_to(SOURCE).as_posix()
        if not name.startswith("assets/"):
            continue
        data = path.read_bytes()
        if name in assets and assets[name] != data:
            raise ValueError(f"Conflicting pack resource: {name}")
        assets[name] = data

    for name, data in assets.items():
        if name.endswith((".json", ".mcmeta")):
            try:
                json.loads(data)
            except ValueError as error:
                raise ValueError(f"Invalid JSON in {name}") from error

    TEXTURES.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".zip.tmp")
    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(assets.items()):
            archive.writestr(name, data)
    with zipfile.ZipFile(temporary) as archive:
        if archive.testzip():
            raise ValueError("ZIP verification failed")
    temporary.replace(OUTPUT)
    remove_unpacked()
    print(f"{OUTPUT.name}: {len(assets)} files, {OUTPUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Merge BetterModel and Calaverita resource assets.")
    parser.add_argument("--bettermodel", type=Path, default=SERVER / "plugins/BetterModel/build.zip")
    args = parser.parse_args()
    merge(args.bettermodel)
