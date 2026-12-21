from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import tempfile
import zipfile

import boto3

ROOT = Path(__file__).resolve().parent
SERVER = ROOT / 'servers' / 'survival' / 'files'
MANIFEST = ROOT / 'manifests' / 'survival' / 'calaverita-assets.json'
ASSET_PATHS = (
    'plugins/BetterModel/models',
    'plugins/BetterModel/players',
    'plugins/BetterModel/armors',
    'resourcepack-assets',
    'plugins/BetterModel/build.zip',
    'Calaverita-ResourcePack-26.2.zip',
)


def bucket_client():
    values = {}
    for line in (ROOT / '.env').read_text(encoding='utf-8-sig').splitlines():
        key, sep, value = line.strip().partition('=')
        if sep and key.startswith('MCNET_BUCKET_'):
            values[key] = value.strip().strip('"\'')
    for key in ('ENDPOINT', 'NAME', 'ACCESS_KEY_ID', 'SECRET_ACCESS_KEY', 'REGION'):
        name = 'MCNET_BUCKET_' + key
        if name in os.environ:
            values[name] = os.environ[name]
    required = ['MCNET_BUCKET_' + key for key in ('ENDPOINT', 'NAME', 'ACCESS_KEY_ID', 'SECRET_ACCESS_KEY')]
    if not all(values.get(key) for key in required):
        raise SystemExit('Configure MCNET_BUCKET_* in your private .env before continuing.')
    client = boto3.client(
        's3', endpoint_url=values['MCNET_BUCKET_ENDPOINT'],
        aws_access_key_id=values['MCNET_BUCKET_ACCESS_KEY_ID'],
        aws_secret_access_key=values['MCNET_BUCKET_SECRET_ACCESS_KEY'],
        region_name=values.get('MCNET_BUCKET_REGION') or 'auto',
    )
    return client, values['MCNET_BUCKET_NAME']


def sha256(path: Path) -> str:
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def publish(client, bucket: str) -> None:
    with tempfile.TemporaryDirectory() as temporary:
        archive = Path(temporary) / 'assets.zip'
        with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=5) as bundle:
            for relative in ASSET_PATHS:
                source = SERVER / relative
                if not source.exists():
                    raise FileNotFoundError(source)
                files = sorted(source.rglob('*')) if source.is_dir() else [source]
                for path in files:
                    if path.is_file():
                        bundle.write(path, path.relative_to(SERVER).as_posix())
        digest = sha256(archive)
        key = f'calaverita/assets/{digest}.zip'
        client.upload_file(str(archive), bucket, key, ExtraArgs={'Metadata': {'sha256': digest}})
        remote = client.head_object(Bucket=bucket, Key=key)
        if remote['ContentLength'] != archive.stat().st_size or remote['Metadata'].get('sha256') != digest:
            raise RuntimeError('The uploaded asset bundle could not be verified.')
        manifest = {'key': key, 'sha256': digest, 'size': archive.stat().st_size}
        MANIFEST.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
        print(f'Private asset bundle published: {archive.stat().st_size:,} bytes. Commit the asset manifest.')


def fetch(client, bucket: str) -> None:
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    digest = manifest['sha256']
    if manifest['key'] != f'calaverita/assets/{digest}.zip':
        raise ValueError('Invalid asset bundle key')
    with tempfile.TemporaryDirectory() as temporary:
        archive = Path(temporary) / 'assets.zip'
        client.download_file(bucket, manifest['key'], str(archive))
        if archive.stat().st_size != manifest['size'] or sha256(archive) != digest:
            raise ValueError('Asset bundle does not match the manifest.')
        staging = Path(temporary) / 'staging'
        staging.mkdir()
        with zipfile.ZipFile(archive) as bundle:
            for entry in bundle.infolist():
                if entry.is_dir():
                    continue
                relative = entry.filename
                if not any(relative == root or relative.startswith(root + '/') for root in ASSET_PATHS):
                    raise ValueError(f'Unexpected asset: {relative}')
                target = staging / relative
                if not target.resolve().is_relative_to(staging.resolve()):
                    raise ValueError(f'Invalid asset path: {relative}')
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(entry) as source, target.open('wb') as destination:
                    shutil.copyfileobj(source, destination)
        for relative in ASSET_PATHS:
            if not (staging / relative).exists():
                raise ValueError(f'Missing asset path: {relative}')
        for relative in ASSET_PATHS:
            source, target = staging / relative, SERVER / relative
            if not target.resolve().is_relative_to(SERVER.resolve()) or target.is_symlink():
                raise ValueError(f'Unsafe local asset path: {relative}')
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                # Preserve unrelated local models; replace matching paths from the bundle.
                shutil.copytree(source, target, dirs_exist_ok=True)
            else:
                shutil.copy2(source, target)
    pack = SERVER / 'Calaverita-ResourcePack-26.2.zip'
    pack_tools = runpy.run_path(str(SERVER / 'ActualizarResourcePack.py'))
    pack_tools['publish_to_executableitems'](pack)
    print('BetterModel assets and ExecutableItems resource pack installed.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Transfer the private Calaverita models and resource pack.')
    parser.add_argument('action', choices=['fetch', 'publish'])
    args = parser.parse_args()
    client, bucket = bucket_client()
    (publish if args.action == 'publish' else fetch)(client, bucket)
