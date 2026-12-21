from pathlib import Path
import argparse
import json
import tempfile
import zipfile

SERVER = Path(__file__).resolve().parent
SOURCE = SERVER / "resourcepack-assets"
OUTPUT = SERVER / "Calaverita-ResourcePack-26.2.zip"


def publish_to_executableitems(pack: Path) -> None:
    textures = SERVER / "plugins" / "ExecutableItems" / "__textures__"
    textures.mkdir(parents=True, exist_ok=True)
    destination = textures / "ExecutableItems_Pack"
    if destination.resolve().parent != textures.resolve() or destination.is_symlink():
        raise ValueError("Unexpected ExecutableItems pack directory")

    with tempfile.TemporaryDirectory(prefix="calaverita-pack-", dir=textures) as work:
        staging = Path(work) / "new"
        staging.mkdir()
        with zipfile.ZipFile(pack) as archive:
            for entry in archive.infolist():
                if not entry.is_dir():
                    target = staging / entry.filename
                    if not target.resolve().is_relative_to(staging.resolve()):
                        raise ValueError(f"Unsafe ZIP entry: {entry.filename}")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.read(entry))
        previous = Path(work) / "previous"
        if destination.exists():
            destination.rename(previous)
        try:
            staging.rename(destination)
        except OSError:
            if previous.exists():
                previous.rename(destination)
            raise

    print("ExecutableItems self-host source updated.")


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

    temporary = OUTPUT.with_suffix(".zip.tmp")
    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(assets.items()):
            archive.writestr(name, data)
    with zipfile.ZipFile(temporary) as archive:
        if archive.testzip():
            raise ValueError("ZIP verification failed")
    temporary.replace(OUTPUT)
    publish_to_executableitems(OUTPUT)
    print(f"{OUTPUT.name}: {len(assets)} files, {OUTPUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Merge BetterModel and Calaverita resource assets.")
    parser.add_argument("--bettermodel", type=Path, default=SERVER / "plugins/BetterModel/build.zip")
    args = parser.parse_args()
    merge(args.bettermodel)
