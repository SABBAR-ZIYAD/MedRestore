import argparse
import json
from pathlib import Path
import subprocess
import sys

service_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(service_root))
from inference_service.app.worker_models import ModelManifest


def main():
    parser = argparse.ArgumentParser(description='Verify and register inference models in the local Restoration database')
    parser.add_argument('--model-root', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--project', default='medrestore-lab')
    parser.add_argument('--compose-file', type=Path)
    parser.add_argument('--env-file', type=Path)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--default-version', help='DNCNN version to use for automatic restoration')
    args = parser.parse_args()
    manifest = ModelManifest(args.model_root, args.manifest, 'cpu')
    versions = list(manifest.entries)
    if {name for name, _ in versions} != {'DNCNN', 'LIGHT_UNET'}:
        raise SystemExit('Manifest must select DNCNN and LIGHT_UNET')
    default = args.default_version or next(version for name, version in versions if name == 'DNCNN')
    if ('DNCNN', default) not in versions:
        raise SystemExit('Default version must be a DNCNN entry in the manifest')
    for name, version in versions:
        print(f'{name}: {version} ({manifest.image_size(name, version)}x{manifest.image_size(name, version)})', flush=True)
    if args.check:
        return
    repo = service_root.parents[1]
    sql = (service_root / 'scripts' / 'register_models.sql').read_text()
    command = ['docker', 'compose', '-p', args.project]
    if args.env_file:
        command.extend(['--env-file', str(args.env_file.resolve())])
    command.extend(['-f', str(args.compose_file.resolve() if args.compose_file else repo / 'compose.yaml'), 'exec', '-T', 'postgres', 'psql', '-U', 'postgres', '-d', 'restoration_db', '-v', 'ON_ERROR_STOP=1', '-v', f'default_version={default}', '-v', f'models_json={json.dumps([{"model": name, "version": version} for name, version in versions])}'])
    subprocess.run(command, input=sql, text=True, cwd=repo, check=True)


if __name__ == '__main__':
    main()
